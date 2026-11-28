#pragma once

#include <algorithm>
#include <cstring>
#include <limits>

#include "actuator_events.h"

namespace actuator {

inline OperationId decimalOperationId(const char* text) {
  if (!text || *text < '1' || *text > '9') return 0;
  OperationId value = 0;
  for (; *text; ++text) {
    if (*text < '0' || *text > '9') return 0;
    const auto digit = static_cast<unsigned>(*text - '0');
    if (value > (std::numeric_limits<OperationId>::max() - digit) / 10) return 0;
    value = value * 10 + digit;
  }
  return value;
}

enum class BenchEvent { Sample, DispenseStart, DispenseEnd, Alarm };

struct BenchRecord {
  BenchEvent event;
  OperationId id;
  Tick time;
  unsigned value;  // Sample sequence number or requested pulse length.
};

class BenchSink {
 public:
  virtual ~BenchSink() = default;
  virtual void record(BenchRecord record) = 0;
};

// Explicitly synthetic. No pins, real ADC, hardware timer or ISR integration.
class BenchActuator final : private Io {
 public:
  static constexpr Tick minMs = 10, maxMs = 1000, samplePeriod = 10;

  BenchActuator(const char* boot, BenchSink& sink, bool allowTimer = true)
      : boot_(boot), sink_(sink), allowTimer_(allowTimer), model_(*this, {{minMs, maxMs}, {minMs, maxMs}}) {
    model_.setUvLocalPermission(true);  // Synthetic permission; the button remains mandatory.
  }

  State state() const { return model_.state(); }
  Output output() const { return output_; }
  OperationId nextId() const {
    return nextId_ == std::numeric_limits<OperationId>::max() ? 0 : nextId_ + 1;
  }

  Result dispense(const char* boot, OperationId id, Tick ms) {
    if (!boot || std::strcmp(boot, boot_) != 0 || id == 0) return Result::Blocked;
    if (captureId_) return Result::Busy;
    const auto result = model_.dispense(id, ms);
    if (result == Result::Accepted) {
      nextId_ = id;
      captureId_ = id;
      captureStart_ = now_;
      pulse_ = ms;
      seq_ = 0;
      emitSamples(0);
      sink_.record({BenchEvent::DispenseStart, id, now_, ms});
    }
    return result;
  }

  Result dispenseNext(Tick ms) {
    return nextId() == 0 ? Result::ReplayedId : dispense(boot_, nextId(), ms);
  }

  // These levels come from the enclosure button in BENCH, never the transport.
  void localButton(bool pressed, Tick uvMs) {
    if (!pressed) {
      buttonReleased_ = true;
      model_.clearLocalButton(false);
      model_.uvLocalButton(false, 0, uvMs);
      return;
    }
    if (!buttonReleased_) return;
    buttonReleased_ = false;
    if (state() == State::BootBlocked || state() == State::AlarmLocked) {
      model_.clearLocalButton(true);
      return;
    }
    if (captureId_ || nextId_ == std::numeric_limits<OperationId>::max()) return;
    if (model_.uvLocalButton(true, nextId_ + 1, uvMs) == Result::Accepted) ++nextId_;
  }

  void update(Tick now, bool comparator = false) {
    now_ = now;
    inbox_.postComparatorLevel(1, comparator);
    if (timerId_ && static_cast<Tick>(now_ - timerStart_) >= timerMs_) {
      inbox_.postTimeout(1, timerId_);
    }
    inbox_.deliver(1, model_);
    if (!captureId_) return;
    const auto elapsed = now_ - captureStart_;
    if (!ended_) {
      const auto eventAt = std::min(elapsed, pulse_);
      emitSamples(eventAt);
      if (state() != State::Dispensing) {
        sink_.record({state() == State::AlarmLocked ? BenchEvent::Alarm : BenchEvent::DispenseEnd,
                      captureId_, captureStart_ + eventAt, 0});
        // Keep at least one sample after each terminal event for DA3 replay.
        finalSample_ = (eventAt / samplePeriod + 1) * samplePeriod;
        ended_ = true;
      }
    }
    if (ended_) {
      emitSamples(std::min(elapsed, finalSample_));
      if (elapsed >= finalSample_) {
        captureId_ = 0;
        ended_ = false;
      }
    }
  }

 private:
  Tick nowMs() const override { return now_; }
  bool armOneShot(OperationId id, Tick ms) override {
    if (!allowTimer_ || !inbox_.expectTimeout(id)) return false;
    timerStart_ = now_;
    timerMs_ = ms;
    timerId_ = id;
    return true;
  }
  void disarmOneShot(OperationId id) override {
    inbox_.forgetTimeout(id);
    if (id == timerId_) timerId_ = 0;
  }
  void setOutput(Output output) override { output_ = output; }

  void emitSamples(Tick through) {
    while (seq_ * samplePeriod <= through) {
      sink_.record({BenchEvent::Sample, captureId_, captureStart_ + seq_ * samplePeriod, seq_});
      ++seq_;
    }
  }

  const char* boot_;
  BenchSink& sink_;
  const bool allowTimer_;
  Tick now_ = 0, timerStart_ = 0, timerMs_ = 0, captureStart_ = 0, pulse_ = 0, finalSample_ = 0;
  OperationId timerId_ = 0, captureId_ = 0, nextId_ = 0;
  unsigned seq_ = 0;
  bool ended_ = false, buttonReleased_ = false;
  Output output_ = Output::Off;
  EventInbox inbox_{1};
  Model model_;
};

}  // namespace actuator
