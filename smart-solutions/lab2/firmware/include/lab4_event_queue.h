#pragma once

#include <array>
#include <cstdint>
#include <limits>
#include <string>
#include <vector>

namespace lab4 {

struct Event {
  std::string team, station, boot, operation, result;
  uint64_t cycle = 0;

  std::string id() const { return boot + "-" + operation; }
};

enum class Read { Missing, Present, Fault };
enum class Save { Stored, Duplicate, Full, Fault };

class Storage {
 public:
  virtual ~Storage() = default;
  virtual Read read(unsigned slot, std::string& bytes) = 0;
  virtual bool write(unsigned slot, const std::string& bytes) = 0;
  virtual bool erase(unsigned slot) = 0;
};

inline bool identifier(const std::string& value) {
  if (value.empty() || value.size() > 64) return false;
  const auto alnum = [](char c) {
    return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9');
  };
  if (!alnum(value.front())) return false;
  for (char c : value) {
    if (!alnum(c) && c != '_' && c != '-' && c != '.') return false;
  }
  return true;
}

inline uint64_t decimal(const std::string& value) {
  uint64_t result = 0;
  if (value.empty()) return 0;
  for (char c : value) {
    if (c < '0' || c > '9' || result > (std::numeric_limits<uint64_t>::max() - (c - '0')) / 10)
      return 0;
    result = result * 10 + c - '0';
  }
  return result;
}

inline uint32_t checksum(const std::string& bytes) {
  uint32_t crc = ~uint32_t{0};
  for (unsigned char c : bytes) {
    crc ^= c;
    for (unsigned i = 0; i < 8; ++i) crc = (crc >> 1) ^ (crc & 1 ? 0xedb88320U : 0U);
  }
  return ~crc;
}

inline bool valid(const Event& e) {
  return e.cycle && e.cycle <= std::numeric_limits<int64_t>::max() && identifier(e.team) &&
         identifier(e.station) && identifier(e.boot) && decimal(e.operation) && identifier(e.id()) &&
         (e.result == "completed" || e.result == "aborted");
}

inline std::string pack(const Event& e) {
  const auto body = e.team + "|" + e.station + "|" + std::to_string(e.cycle) + "|" +
                    e.boot + "|" + e.operation + "|" + e.result;
  return body + "|" + std::to_string(checksum(body));
}

inline bool unpack(const std::string& bytes, Event& result) {
  if (bytes.size() > 300) return false;
  std::array<std::string, 7> parts;
  size_t start = 0;
  for (size_t i = 0; i < parts.size(); ++i) {
    const auto end = bytes.find('|', start);
    if ((end == std::string::npos) != (i == parts.size() - 1)) return false;
    parts[i] = bytes.substr(start, end - start);
    start = end + 1;
  }
  result = {parts[0], parts[1], parts[3], parts[4], parts[5], decimal(parts[2])};
  return valid(result) && pack(result) == bytes;
}

class Queue {
 public:
  static constexpr unsigned capacity = 8;
  explicit Queue(Storage& storage) : storage_(storage) {}

  bool canStart(const Event& event) {
    std::vector<Entry> entries;
    if (!valid(event) || !load(entries) || entries.size() >= capacity) return false;
    for (const auto& row : entries) {
      const auto& e = row.event;
      if (e.id() == event.id() || (e.team == event.team && e.station == event.station &&
                                  e.cycle == event.cycle)) return false;
    }
    return true;
  }

  Save save(const Event& event) {
    std::vector<Entry> entries;
    if (!valid(event) || !load(entries)) return Save::Fault;
    std::array<bool, capacity> used{};
    for (const auto& row : entries) {
      used[row.slot] = true;
      const auto& e = row.event;
      if (e.id() == event.id() || (e.team == event.team && e.station == event.station &&
                                  e.cycle == event.cycle))
        return pack(e) == pack(event) ? Save::Duplicate : Save::Fault;
    }
    for (unsigned slot = 0; slot < capacity; ++slot) {
      if (!used[slot]) {
        const auto bytes = pack(event);
        std::string verified;
        return storage_.write(slot, bytes) && storage_.read(slot, verified) == Read::Present &&
               verified == bytes ? Save::Stored : Save::Fault;
      }
    }
    return Save::Full;
  }

  bool pending(std::vector<Event>& result) {
    std::vector<Entry> entries;
    if (!load(entries)) return false;
    result.clear();
    for (const auto& row : entries) result.push_back(row.event);
    return true;
  }

  bool acknowledge(const std::string& id, const std::string& team,
                   const std::string& station, uint64_t cycle) {
    std::vector<Entry> entries;
    if (!identifier(id) || !identifier(team) || !identifier(station) || !cycle || !load(entries))
      return false;
    for (const auto& row : entries) {
      const auto& e = row.event;
      if (e.id() == id) {
        if (e.team != team || e.station != station || e.cycle != cycle) return false;
        return storage_.erase(row.slot);
      }
    }
    return true;
  }

 private:
  struct Entry { unsigned slot; Event event; };
  bool load(std::vector<Entry>& entries) {
    for (unsigned slot = 0; slot < capacity; ++slot) {
      std::string bytes;
      const auto status = storage_.read(slot, bytes);
      if (status == Read::Missing) continue;
      Event event;
      if (status == Read::Fault || !unpack(bytes, event)) return false;
      entries.push_back({slot, event});
    }
    return true;
  }
  Storage& storage_;
};

}  // namespace lab4
