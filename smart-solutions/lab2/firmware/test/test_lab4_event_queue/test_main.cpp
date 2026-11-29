#include <algorithm>
#include <unity.h>

#include "lab4_event_queue.h"

using namespace lab4;

struct HostStorage : Storage {
  enum Fault { None, Before, During, After } fault = None;
  std::array<std::string, Queue::capacity> slots{};
  std::string temporary;

  Read read(unsigned slot, std::string& bytes) override {
    bytes = slots.at(slot);
    return bytes.empty() ? Read::Missing : Read::Present;
  }
  bool write(unsigned slot, const std::string& bytes) override {
    if (fault == Before) return false;
    temporary = bytes;
    if (fault == During) {
      temporary.resize(bytes.size() / 2);
      return false;
    }
    slots.at(slot) = temporary;
    temporary.clear();
    return fault != After;
  }
  bool erase(unsigned slot) override {
    slots.at(slot).clear();
    return true;
  }
};

Event event(uint64_t cycle) { return {"example", "station", "boot", std::to_string(cycle), "completed", cycle}; }

void partial_and_lost_ack() {
  HostStorage disk;
  for (auto fault : {HostStorage::Before, HostStorage::During, HostStorage::After}) {
    disk.fault = fault;
    Queue writer(disk);
    TEST_ASSERT_TRUE(writer.save(event(1)) == Save::Fault);
    Queue restarted(disk);
    std::vector<Event> found;
    TEST_ASSERT_TRUE(restarted.pending(found));
    TEST_ASSERT_EQUAL_UINT(fault == HostStorage::After ? 1 : 0, found.size());
  }
  Queue restarted(disk);
  TEST_ASSERT_FALSE(restarted.canStart(event(1)));
  TEST_ASSERT_TRUE(restarted.save(event(1)) == Save::Duplicate);
  TEST_ASSERT_FALSE(restarted.acknowledge("boot-1", "example", "other", 1));
  TEST_ASSERT_TRUE(restarted.acknowledge("boot-1", "example", "station", 1));
  Queue after_ack(disk);
  TEST_ASSERT_TRUE(after_ack.acknowledge("boot-1", "example", "station", 1));
  std::vector<Event> found;
  TEST_ASSERT_TRUE(after_ack.pending(found));
  TEST_ASSERT_TRUE(found.empty());
}

void capacity_and_corruption() {
  HostStorage disk;
  Queue queue(disk);
  for (auto i = 1u; i <= Queue::capacity; ++i)
    TEST_ASSERT_TRUE(queue.save(event(i)) == Save::Stored);
  TEST_ASSERT_FALSE(queue.canStart(event(100)));
  TEST_ASSERT_TRUE(queue.save(event(100)) == Save::Full);
  std::vector<Event> found;
  TEST_ASSERT_TRUE(queue.pending(found));
  TEST_ASSERT_EQUAL_UINT(Queue::capacity, found.size());
  disk.slots[0][0] = 'x';
  TEST_ASSERT_FALSE(queue.pending(found));
  TEST_ASSERT_FALSE(queue.canStart(event(100)));
  TEST_ASSERT_TRUE(queue.save(event(100)) == Save::Fault);
}

void setUp() {}
void tearDown() {}
int main() {
  UNITY_BEGIN();
  RUN_TEST(partial_and_lost_ack);
  RUN_TEST(capacity_and_corruption);
  return UNITY_END();
}
