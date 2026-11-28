#include <unity.h>
#include <vector>

#include "actuator_bench.h"

using namespace actuator;

namespace {
struct Capture : BenchSink {
  std::vector<BenchRecord> rows;
  void record(BenchRecord row) override { rows.push_back(row); }
};

void unlock(BenchActuator& bench) {
  bench.update(100);
  bench.localButton(false, 20);
  bench.localButton(true, 20);
}

void local_only_uv_and_fresh_button() {
  Capture sink;
  BenchActuator bench("boot", sink);
  bench.update(100);
  bench.localButton(true, 20);
  TEST_ASSERT_TRUE(bench.state() == State::BootBlocked);
  unlock(bench);
  bench.localButton(true, 20);
  TEST_ASSERT_TRUE(bench.output() == Output::Off);
  bench.localButton(false, 20);
  bench.localButton(true, 9);
  bench.localButton(true, 20);
  TEST_ASSERT_TRUE(bench.output() == Output::Off);
  bench.localButton(false, 20);
  bench.localButton(true, 20);
  TEST_ASSERT_TRUE(bench.output() == Output::Uv);
  bench.update(120);
  bench.localButton(true, 20);
  TEST_ASSERT_TRUE(bench.output() == Output::Off);
  TEST_ASSERT_TRUE(sink.rows.empty());
}

void boot_binding_timing_and_replay() {
  Capture sink;
  BenchActuator bench("boot", sink);
  unlock(bench);
  const auto maxId = std::numeric_limits<OperationId>::max();
  TEST_ASSERT_EQUAL_UINT64(maxId, decimalOperationId("18446744073709551615"));
  TEST_ASSERT_EQUAL_UINT64(0, decimalOperationId("18446744073709551616"));
  TEST_ASSERT_EQUAL_UINT64(0, decimalOperationId("01"));
  TEST_ASSERT_TRUE(bench.dispense("old", maxId, 25) == Result::Blocked);
  TEST_ASSERT_TRUE(bench.dispense("boot", maxId, 1001) == Result::InvalidDuration);
  TEST_ASSERT_TRUE(bench.dispense("boot", maxId, 25) == Result::Accepted);
  TEST_ASSERT_TRUE(bench.dispense("boot", maxId, 25) == Result::Busy);
  bench.update(124);
  TEST_ASSERT_TRUE(bench.output() == Output::Valve);
  bench.update(130);
  TEST_ASSERT_TRUE(bench.output() == Output::Off);
  TEST_ASSERT_TRUE(bench.dispense("boot", maxId, 25) == Result::ReplayedId);
  TEST_ASSERT_EQUAL_UINT(6, sink.rows.size());
  TEST_ASSERT_TRUE(sink.rows[0].event == BenchEvent::Sample);
  TEST_ASSERT_TRUE(sink.rows[1].event == BenchEvent::DispenseStart);
  TEST_ASSERT_EQUAL_UINT(25, sink.rows[1].value);
  TEST_ASSERT_TRUE(sink.rows[4].event == BenchEvent::DispenseEnd);
  TEST_ASSERT_EQUAL_UINT(125, sink.rows[4].time);
  TEST_ASSERT_EQUAL_UINT(130, sink.rows[5].time);
  for (const auto& row : sink.rows) TEST_ASSERT_EQUAL_UINT64(maxId, row.id);
}

void timer_failure_emits_nothing() {
  Capture sink;
  BenchActuator bench("boot", sink, false);
  unlock(bench);
  TEST_ASSERT_TRUE(bench.dispenseNext(20) == Result::TimerUnavailable);
  TEST_ASSERT_TRUE(bench.output() == Output::Off);
  TEST_ASSERT_TRUE(sink.rows.empty());
}

void comparator_wins_and_clear_stays_local() {
  Capture sink;
  BenchActuator bench("boot", sink);
  unlock(bench);
  TEST_ASSERT_TRUE(bench.dispenseNext(20) == Result::Accepted);
  bench.update(120, true);
  TEST_ASSERT_TRUE(bench.state() == State::AlarmLocked);
  TEST_ASSERT_TRUE(bench.output() == Output::Off);
  bench.localButton(false, 20);
  bench.localButton(true, 20);
  TEST_ASSERT_TRUE(bench.state() == State::AlarmLocked);
  bench.update(130);
  TEST_ASSERT_TRUE(bench.dispenseNext(20) == Result::Blocked);
  TEST_ASSERT_TRUE(sink.rows[4].event == BenchEvent::Alarm);
  TEST_ASSERT_TRUE(sink.rows.back().event == BenchEvent::Sample);
  bench.localButton(true, 20);
  TEST_ASSERT_TRUE(bench.state() == State::AlarmLocked);
  bench.localButton(false, 20);
  bench.localButton(true, 20);
  TEST_ASSERT_TRUE(bench.state() == State::Idle);
}
}  // namespace

void setUp() {}
void tearDown() {}

int main() {
  UNITY_BEGIN();
  RUN_TEST(local_only_uv_and_fresh_button);
  RUN_TEST(boot_binding_timing_and_replay);
  RUN_TEST(timer_failure_emits_nothing);
  RUN_TEST(comparator_wins_and_clear_stays_local);
  return UNITY_END();
}
