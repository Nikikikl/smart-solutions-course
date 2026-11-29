#pragma once

#include <Arduino.h>
#include <LittleFS.h>

#include "lab4_event_queue.h"

namespace lab4 {

class FlashEvents final : public Storage {
 public:
  void begin() {
    mounted_ = LittleFS.begin(false);
    if (mounted_ && !LittleFS.exists("/lab4")) mounted_ = LittleFS.mkdir("/lab4");
  }

  Read read(unsigned slot, std::string& bytes) override {
    return readPath(path(slot), bytes);
  }

  bool write(unsigned slot, const std::string& bytes) override {
    if (!mounted_) return false;
    const auto name = path(slot);
    const auto temporary = name + ".tmp";
    if (LittleFS.exists(name.c_str())) return false;
    if (LittleFS.exists(temporary.c_str()) && !LittleFS.remove(temporary.c_str())) return false;
    auto file = LittleFS.open(temporary.c_str(), FILE_WRITE);
    if (!file) return false;
    const auto actual = file.write(reinterpret_cast<const uint8_t*>(bytes.data()), bytes.size());
    file.flush();
    file.close();
    std::string check;
    return actual == bytes.size() && readPath(temporary, check) == Read::Present && check == bytes &&
           LittleFS.rename(temporary.c_str(), name.c_str());
  }

  bool erase(unsigned slot) override {
    return mounted_ && LittleFS.remove(path(slot).c_str());
  }

 private:
  static std::string path(unsigned slot) { return "/lab4/event-" + std::to_string(slot); }

  Read readPath(const std::string& name, std::string& bytes) {
    if (!mounted_) return Read::Fault;
    if (!LittleFS.exists(name.c_str())) return Read::Missing;
    auto file = LittleFS.open(name.c_str(), FILE_READ);
    if (!file || file.isDirectory() || file.size() > 300) return Read::Fault;
    bytes.resize(file.size());
    return file.read(reinterpret_cast<uint8_t*>(&bytes[0]), bytes.size()) == bytes.size()
               ? Read::Present : Read::Fault;
  }

  bool mounted_ = false;
};

}  // namespace lab4
