#pragma once

#include <limits>

#include "actuator_model.h"

namespace actuator {

// Setup-page preview only. Own it on the NORMAL web task. The transport must
// deliver a fresh physical approval before calling startConfirmed.
class NormalPreview final : private Io {
 public:
  enum class Test { Valve, Uv };
  static bool validDuration(Test test, OperationId ms) {
    const auto bounds = limits();
    const auto range = test == Test::Valve ? bounds.valve : bounds.uv;
    return ms >= range.minMs && ms <= range.maxMs;
  }

  void update(Tick now) {
    now_ = now;
    model_.serviceTime();
  }

  State state() const { return model_.state(); }

  Result startConfirmed(Test test, Tick ms, Tick now) {
    update(now);
    if (!validDuration(test, ms)) return Result::InvalidDuration;
    if (lastId_ == std::numeric_limits<OperationId>::max()) return Result::ReplayedId;
    if (state() == State::BootBlocked) {
      model_.setComparatorActive(false);  // Synthetic safe input.
      model_.clearLocalButton(false);
      model_.clearLocalButton(true);
    }
    const auto id = lastId_ + 1;
    Result result = Result::Blocked;
    if (test == Test::Valve) {
      result = model_.dispense(id, ms);
    } else {
      model_.setUvLocalPermission(true);
      model_.uvLocalButton(false, 0, ms);
      result = model_.uvLocalButton(true, id, ms);
    }
    if (result == Result::Accepted) lastId_ = id;
    return result;
  }

 private:
  static constexpr Limits limits() {
    return {{1, 2000}, {10, 1000}};  // DA3_VALVE_V1 contract; BENCH-only UV limits.
  }

  Tick nowMs() const override { return now_; }
  bool armOneShot(OperationId, Tick) override { return true; }  // Model clock only.
  void disarmOneShot(OperationId) override {}
  void setOutput(Output) override {}  // No physical outputs in NORMAL preview.

  Tick now_ = 0;
  OperationId lastId_ = 0;
  Model model_{*this, limits()};
};

}  // namespace actuator
