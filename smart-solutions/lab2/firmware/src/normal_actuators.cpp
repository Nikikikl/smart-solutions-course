#include "build_mode.h"
#if !BENCH_MODE
#include "normal_actuators.h"

#include <driver/gpio.h>
#include <driver/timer.h>
#include <esp_intr_alloc.h>
#include <esp_mac.h>
#include <esp_system.h>
#include <esp_timer.h>
#include <soc/gpio_reg.h>

namespace actuator {
namespace {
constexpr int kValvePin = 2;
constexpr int kUvPin = 6;
constexpr int kComparatorPin = 7;
constexpr Tick kValveMaxMs = 2000;  // DA3_VALVE_V1
constexpr Tick kSamplePeriodMs = 10;
constexpr Tick kUsbLostMs = 100;
constexpr uint8_t kTargetMac[] = {0xB4, 0x3A, 0x45, 0xBC, 0xB1, 0x34};

// Define these only after the hardware and its safe levels are confirmed.
#ifndef LAB3_COMPARATOR_ACTIVE_LEVEL
#define LAB3_COMPARATOR_ACTIVE_LEVEL -1
#endif
#ifndef LAB3_UV_ACTIVE_LEVEL
#define LAB3_UV_ACTIVE_LEVEL -1
#endif
#ifndef LAB3_UV_INTERLOCK_PIN
#define LAB3_UV_INTERLOCK_PIN -1
#endif
#ifndef LAB3_UV_INTERLOCK_PERMIT_LEVEL
#define LAB3_UV_INTERLOCK_PERMIT_LEVEL -1
#endif
#ifndef LAB3_UV_MAX_MS
#define LAB3_UV_MAX_MS 0
#endif
constexpr int kComparatorActive = LAB3_COMPARATOR_ACTIVE_LEVEL;
constexpr int kUvActive = LAB3_UV_ACTIVE_LEVEL;
constexpr int kInterlockPin = LAB3_UV_INTERLOCK_PIN;
constexpr int kInterlockPermit = LAB3_UV_INTERLOCK_PERMIT_LEVEL;
constexpr Tick kUvMaxMs = LAB3_UV_MAX_MS;
constexpr bool logicLevel(int level) { return level == LOW || level == HIGH; }
static_assert(kComparatorActive == -1 || logicLevel(kComparatorActive), "Invalid comparator level");
static_assert(kUvMaxMs <= 0x7fffffffU, "Invalid UV limit");
static_assert(kUvMaxMs == 0 || (logicLevel(kUvActive) && logicLevel(kInterlockPermit) &&
              kInterlockPin >= 0 && kInterlockPin < 32 && kInterlockPin != kValvePin &&
              kInterlockPin != kUvPin && kInterlockPin != kComparatorPin &&
              kInterlockPin != NormalActuators::adcPin), "UV requires a confirmed independent interlock");

inline void IRAM_ATTR writePin(int pin, bool high) {
  if (high) REG_WRITE(GPIO_OUT_W1TS_REG, 1UL << pin);
  else REG_WRITE(GPIO_OUT_W1TC_REG, 1UL << pin);
}

inline bool IRAM_ATTR comparatorActive() {
  return bool(REG_READ(GPIO_IN_REG) & (1UL << kComparatorPin)) == kComparatorActive;
}

void emit(JsonDocument& event) {
  String line;
  serializeJson(event, line);
  line += '\n';
  Serial.write(reinterpret_cast<const uint8_t*>(line.c_str()), line.length());
}

void reply(const char* type, const char* why = nullptr) {
  JsonDocument event;
  event["ev"] = type;
  event["t"] = millis();
  if (why) event["why"] = why;
  emit(event);
}

const char* reason(Result result) {
  switch (result) {
    case Result::InvalidDuration: return "ms_range";
    case Result::Busy: return "busy";
    case Result::TimerUnavailable: return "timer_unavailable";
    default: return "local_unlock_required";
  }
}
}  // namespace

NormalActuators* NormalActuators::owner_ = nullptr;
NormalActuators::NormalActuators() : model_(*this, {{1, kValveMaxMs}, {1, kUvMaxMs}}) {}

void NormalActuators::begin() {
  bootNonce_ = esp_random();
  pinMode(adcPin, INPUT);
  analogReadResolution(12);
  analogSetPinAttenuation(adcPin, ADC_11db);
  uint8_t mac[6]{};
  if (logicLevel(kComparatorActive) && esp_read_mac(mac, ESP_MAC_WIFI_STA) == ESP_OK &&
      memcmp(mac, kTargetMac, sizeof(mac)) == 0) {
    writePin(kValvePin, LOW);
    pinMode(kValvePin, OUTPUT);
    pinMode(kComparatorPin, INPUT);
    // Timer 0 is group 0 / timer 0 in Arduino's DA3 timer API. Register
    // callbacks with error reporting and keep both handlers in IRAM.
    timer_ = timerBegin(0, 80, true);
    if (timer_) {
      timerStop(timer_);
      timerAlarmDisable(timer_);
      owner_ = this;
      const auto irqPin = static_cast<gpio_num_t>(kComparatorPin);
      const auto edge = kComparatorActive == HIGH ? GPIO_INTR_POSEDGE : GPIO_INTR_NEGEDGE;
      hardware_ = timer_isr_callback_add(TIMER_GROUP_0, TIMER_0, timerInterrupt, nullptr,
                                         ESP_INTR_FLAG_IRAM) == ESP_OK &&
          gpio_install_isr_service(ESP_INTR_FLAG_IRAM) == ESP_OK &&
          gpio_set_intr_type(irqPin, edge) == ESP_OK &&
          gpio_isr_handler_add(irqPin, comparatorInterrupt, nullptr) == ESP_OK;
      if (!hardware_) {
        timerEnd(timer_);
        timer_ = nullptr;
      } else if (kUvMaxMs != 0) {
        writePin(kUvPin, !kUvActive);
        pinMode(kUvPin, OUTPUT);
        pinMode(kInterlockPin, INPUT);
        portENTER_CRITICAL(&interruptMux_);
        uvHardware_ = true;
        portEXIT_CRITICAL(&interruptMux_);
      }
    }
  }
  samplerAvailable_ = xTaskCreatePinnedToCore(
      sampleTask, "da3-adc", 3072, this, 2, nullptr, xPortGetCoreID()) == pdPASS;
  JsonDocument event;
  event["ev"] = "ready";
  event["fw"] = "DA3_VALVE_V1";
  event["relay_pin"] = kValvePin;
  event["adc_pin"] = adcPin;
  event["max_ms"] = kValveMaxMs;
  event["physical_outputs"] = hardware_;
  emit(event);
}

Tick NormalActuators::nowMs() const { return millis(); }

bool IRAM_ATTR NormalActuators::timerInterrupt(void*) {
  auto& self = *owner_;
  portENTER_CRITICAL_ISR(&self.interruptMux_);
  if (self.armed_) {
    writePin(kValvePin, LOW);
    if (self.uvHardware_) writePin(kUvPin, !kUvActive);
    self.pulseEndUs_ = esp_timer_get_time();
    self.output_ = Output::Off;
    self.expired_ = true;
    self.armed_ = false;
  }
  portEXIT_CRITICAL_ISR(&self.interruptMux_);
  return false;
}

void IRAM_ATTR NormalActuators::comparatorInterrupt(void*) {
  auto& self = *owner_;
  portENTER_CRITICAL_ISR(&self.interruptMux_);
  writePin(kValvePin, LOW);
  if (self.uvHardware_) writePin(kUvPin, !kUvActive);
  self.output_ = Output::Off;
  self.tripped_ = true;
  self.armed_ = false;
  portEXIT_CRITICAL_ISR(&self.interruptMux_);
}

bool NormalActuators::armOneShot(OperationId id, Tick durationMs) {
  if (!timer_ || !events_.expectTimeout(id)) return false;
  timerStop(timer_);
  timerAlarmDisable(timer_);
  timerWrite(timer_, 0);
  timerAlarmWrite(timer_, uint64_t(durationMs) * 1000, false);
  portENTER_CRITICAL(&interruptMux_);
  expired_ = false;
  pulseStartUs_ = 0;
  const bool safe = !tripped_ && !comparatorActive();
  armed_ = safe;
  portEXIT_CRITICAL(&interruptMux_);
  if (!safe) return false;
  timerAlarmEnable(timer_);
  timerStart(timer_);
  return true;
}

void NormalActuators::disarmOneShot(OperationId id) {
  events_.forgetTimeout(id);
  portENTER_CRITICAL(&interruptMux_);
  armed_ = false;
  portEXIT_CRITICAL(&interruptMux_);
  if (!timer_) return;
  timerStop(timer_);
  timerAlarmDisable(timer_);
}

void NormalActuators::setOutput(Output output) {
  if (!hardware_) return;
  portENTER_CRITICAL(&interruptMux_);
  if (output != Output::Off && (!armed_ || tripped_ || comparatorActive())) output = Output::Off;
  if (output == Output::Uv && (!uvHardware_ || digitalRead(kInterlockPin) != kInterlockPermit)) {
    output = Output::Off;
  }
  pulseStartUs_ = output == Output::Off ? pulseStartUs_ : esp_timer_get_time();
  writePin(kValvePin, output == Output::Valve);
  if (uvHardware_) writePin(kUvPin, output == Output::Uv ? kUvActive : !kUvActive);
  output_ = output;
  portEXIT_CRITICAL(&interruptMux_);
}

void NormalActuators::serviceEvents() {
  if (!hardware_) return;
  portENTER_CRITICAL(&interruptMux_);
  const bool trip = tripped_;
  const bool expired = expired_;
  const int64_t elapsed = pulseStartUs_ ? pulseEndUs_ - pulseStartUs_ : 0;
  tripped_ = expired_ = false;
  portEXIT_CRITICAL(&interruptMux_);

  const bool active = comparatorActive();
  if (trip) events_.postComparatorLevel(1, true);
  events_.postComparatorLevel(1, active);
  const bool valveEnded = expired && !trip && !active && model_.state() == State::Dispensing;
  if (expired) events_.postTimeout(1, operation_);
  events_.deliver(1, model_);
  model_.setUvLocalPermission(uvHardware_ && digitalRead(kInterlockPin) == kInterlockPermit);
  if (valveEnded) {
    JsonDocument event;
    event["ev"] = "dispense_end";
    event["t"] = millis();
    event["n"] = operation_;
    event["ms"] = pulseMs_;
    event["fw_us"] = elapsed;
    emit(event);
  }
  const bool alarm = model_.state() == State::AlarmLocked;
  if (alarm && !alarmObserved_) {
    alarmObserved_ = true;
    ++alarmId_;
    alarmPending_ = true;
    announceState();
  } else if (!alarm) {
    alarmObserved_ = false;
  }
}

bool NormalActuators::available(Test test) const {
  return test == Test::Valve ? hardware_ : uvHardware_ && hardware_;
}

uint32_t NormalActuators::uvMaxMs() const { return kUvMaxMs; }

bool NormalActuators::validDuration(Test test, OperationId ms) const {
  return ms >= 1 && ms <= (test == Test::Valve ? kValveMaxMs : kUvMaxMs);
}

const char* NormalActuators::stateText() {
  std::lock_guard<std::mutex> guard(mutex_);
  switch (model_.state()) {
    case State::Dispensing: return "DISPENSING";
    case State::UvActive: return "UV_ACTIVE";
    case State::Idle: return "IDLE";
    case State::AlarmLocked: return "ALARM_LOCKED";
    default: return "BOOT_BLOCKED";
  }
}

Result NormalActuators::start(Test test, Tick ms, bool usb) {
  serviceEvents();
  if (!available(test)) return Result::Blocked;
  if (!validDuration(test, ms)) return Result::InvalidDuration;
  const auto id = operation_ + 1;
  if (test == Test::Uv) model_.uvLocalButton(false, 0, ms);
  const auto result = test == Test::Valve ? model_.dispense(id, ms)
                                        : model_.uvLocalButton(true, id, ms);
  if (result != Result::Accepted) return result;
  operation_ = id;
  pulseMs_ = ms;
  usbPulse_ = usb;
  portENTER_CRITICAL(&interruptMux_);
  const bool started = pulseStartUs_ != 0;
  portEXIT_CRITICAL(&interruptMux_);
  if (!started) {
    serviceEvents();
    model_.cancel();
    return Result::Blocked;
  }
  if (test == Test::Valve) {
    JsonDocument event;
    event["ev"] = "dispense_start";
    event["t"] = millis();
    event["n"] = operation_;
    event["ms"] = ms;
    emit(event);
  }
  return result;
}

bool NormalActuators::startConfirmed(Test test, Tick ms) {
  std::lock_guard<std::mutex> guard(mutex_);
  return start(test, ms, false) == Result::Accepted;
}

OperationId NormalActuators::localPress() {
  std::lock_guard<std::mutex> guard(mutex_);
  serviceEvents();
  switch (model_.state()) {
    case State::Dispensing:
    case State::UvActive:
      model_.cancel();
      reply("stopped", "button");
      return 0;
    case State::BootBlocked:
    case State::AlarmLocked:
      return hardware_ && !comparatorActive() ? OperationId(alarmId_) + 1 : 0;
    default: return 0;
  }
}

void NormalActuators::localClick(OperationId ticket) {
  std::lock_guard<std::mutex> guard(mutex_);
  serviceEvents();
  const auto state = model_.state();
  if (hardware_ && ticket == OperationId(alarmId_) + 1 &&
      (state == State::BootBlocked || state == State::AlarmLocked)) {
    portENTER_CRITICAL(&interruptMux_);
    const bool safe = !tripped_ && !comparatorActive();
    portEXIT_CRITICAL(&interruptMux_);
    if (safe) {
      model_.clearLocalButton(false);
      if (model_.clearLocalButton(true) == Result::Accepted) {
        serviceEvents();
        announceState();
      }
    }
  }
}

void NormalActuators::announceState() {
  const bool alarm = model_.state() == State::AlarmLocked;
  JsonDocument event;
  event["ev"] = alarm || alarmPending_ ? "alarm" : "actuator_state";
  event["t"] = millis();
  if (alarm || alarmPending_) {
    event["why"] = "comparator";
    event["alarm_id"] = alarmId_;
    event["boot"] = bootNonce_;
  }
  event["alarm"] = alarm || alarmPending_;
  event["ready"] = hardware_ && model_.state() != State::BootBlocked && !alarm && !alarmPending_;
  emit(event);
  lastAnnouncement_ = millis();
}

void NormalActuators::service() {
  std::lock_guard<std::mutex> guard(mutex_);
  serviceEvents();
  const Tick now = millis();
  if (!Serial) {
    if (!usbDown_) usbDownSince_ = now;
    usbDown_ = true;
    if (usbPulse_ && now - usbDownSince_ >= kUsbLostMs && model_.state() == State::Dispensing) {
      model_.cancel();
    }
  } else {
    usbDown_ = false;
    if (now - lastAnnouncement_ >= 1000) announceState();
  }
}

bool NormalActuators::command(const JsonDocument& document, bool jobPending) {
  if (!document["cmd"].is<const char*>()) return false;
  const char* cmd = document["cmd"].as<const char*>();
  if (strcmp(cmd, "stream") == 0) {
    std::lock_guard<std::mutex> guard(streamMutex_);
    const bool requested = document["on"] | false;
    if (requested && !samplerAvailable_) {
      reply("rejected", "adc_unavailable");
      return true;
    }
    streaming_ = requested;
    sequence_ = missed_ = 0;
    nextSample_ = millis();
    reply(streaming_ ? "stream_on" : "stream_off");
    return true;
  }
  std::lock_guard<std::mutex> guard(mutex_);
  serviceEvents();
  if (strcmp(cmd, "dispense") == 0) {
    if (!document["ms"].is<uint32_t>()) reply("rejected", "ms_missing");
    else if (!validDuration(Test::Valve, document["ms"].as<uint32_t>())) reply("rejected", "ms_range");
    else if (jobPending) reply("rejected", "busy");
    else if (!hardware_) reply("rejected", "hardware_unconfirmed");
    else {
      auto result = start(Test::Valve, document["ms"].as<uint32_t>(), true);
      if (result != Result::Accepted) reply("rejected", reason(result));
    }
  } else if (strcmp(cmd, "stop") == 0) {
    model_.cancel();
    reply("stopped");
  } else if (strcmp(cmd, "alarm_ack") == 0) {
    if (document["boot"].is<uint32_t>() && document["alarm_id"].is<uint32_t>() &&
        document["boot"].as<uint32_t>() == bootNonce_ &&
        document["alarm_id"].as<uint32_t>() == alarmId_) {
      alarmPending_ = false;
    }
  } else if (strcmp(cmd, "clear") == 0) {
    reply("rejected", "local_confirmation_required");
  } else if (strcmp(cmd, "uv") == 0) {
    reply("rejected", uvHardware_ ? "local_confirmation_required" : "uv_not_in_this_firmware");
  } else {
    reply("rejected", "unknown_cmd");
  }
  return true;
}

void NormalActuators::sampleTask(void* instance) {
  auto& self = *static_cast<NormalActuators*>(instance);
  for (;;) {
    self.sample();
    vTaskDelay(pdMS_TO_TICKS(1) ? pdMS_TO_TICKS(1) : 1);
  }
}

namespace {
int readAdc() {
  uint32_t sum = 0;
  for (int i = 0; i < NormalActuators::adcSamples; ++i) {
    sum += analogRead(NormalActuators::adcPin);
  }
  return sum / NormalActuators::adcSamples;
}
}  // namespace

int NormalActuators::readPressure() {
  std::lock_guard<std::mutex> guard(streamMutex_);
  return readAdc();
}

void NormalActuators::sample() {
  std::lock_guard<std::mutex> guard(streamMutex_);
  const Tick now = millis();
  if (!streaming_ || int32_t(now - nextSample_) < 0) return;
  const Tick skipped = (now - nextSample_) / kSamplePeriodMs;
  missed_ += skipped;
  nextSample_ += (skipped + 1) * kSamplePeriodMs;
  const int adc = readAdc();
  portENTER_CRITICAL(&interruptMux_);
  const bool valve = output_ == Output::Valve;
  portEXIT_CRITICAL(&interruptMux_);
  char line[112];
  const int size = snprintf(line, sizeof(line),
      "{\"t\":%lu,\"adc\":%lu,\"valve\":%d,\"seq\":%lu,\"missed\":%lu}\n",
      (unsigned long)now, (unsigned long)adc, valve,
      (unsigned long)sequence_++, (unsigned long)missed_);
  if (size > 0 && size < int(sizeof(line)) &&
      (Serial.availableForWrite() < size ||
       Serial.write(reinterpret_cast<const uint8_t*>(line), size) != size)) ++missed_;
}

}  // namespace actuator
#endif
