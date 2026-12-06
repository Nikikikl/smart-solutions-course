#pragma once

#include <Arduino.h>
#include <ArduinoJson.h>
#include <mutex>

#include "actuator_events.h"

namespace actuator {

class NormalActuators final : private Io {
 public:
  static constexpr int adcPin = 5;
  static constexpr int adcSamples = 8;
  enum class Test { Valve, Uv };

  NormalActuators();
  void begin();
  void service();
  OperationId localPress();
  void localClick(OperationId ticket);
  bool command(const JsonDocument& document, bool jobPending);
  bool validDuration(Test test, OperationId ms) const;
  bool available(Test test) const;
  bool startConfirmed(Test test, Tick ms);
  const char* stateText();
  uint32_t uvMaxMs() const;
  int readPressure();

 private:
  Tick nowMs() const override;
  bool armOneShot(OperationId id, Tick durationMs) override;
  void disarmOneShot(OperationId id) override;
  void setOutput(Output output) override;

  static bool IRAM_ATTR timerInterrupt(void*);
  static void IRAM_ATTR comparatorInterrupt(void*);
  static void sampleTask(void* instance);
  void serviceEvents();
  Result start(Test test, Tick ms, bool usb);
  void sample();
  void announceState();

  std::mutex mutex_;
  std::mutex streamMutex_;
  portMUX_TYPE interruptMux_ = portMUX_INITIALIZER_UNLOCKED;
  hw_timer_t* timer_ = nullptr;
  bool hardware_ = false;
  bool uvHardware_ = false;
  bool armed_ = false;
  bool expired_ = false;
  bool tripped_ = false;
  Output output_ = Output::Off;
  int64_t pulseStartUs_ = 0;
  int64_t pulseEndUs_ = 0;
  OperationId operation_ = 0;
  Tick pulseMs_ = 0;
  bool usbPulse_ = false;
  bool usbDown_ = false;
  Tick usbDownSince_ = 0;
  bool streaming_ = false;
  Tick nextSample_ = 0;
  uint32_t sequence_ = 0;
  uint32_t missed_ = 0;
  Tick lastAnnouncement_ = 0;
  bool alarmObserved_ = false;
  uint32_t alarmId_ = 0;
  uint32_t bootNonce_ = 0;
  bool alarmPending_ = false;
  bool samplerAvailable_ = false;
  Model model_;
  EventInbox events_{1};  // One model and inbox for the lifetime of this boot.
  static NormalActuators* owner_;

};

}  // namespace actuator
