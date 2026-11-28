#pragma once

#include <cstdio>
#include <string>

#include <ArduinoJson.h>

#include "actuator_bench.h"

namespace lab3 {

// DA3 proposal at da24512. Capture only the JSON frames for the chosen
// boot_id and operation_id. The importer assigns drop_id on the computer.
inline void encodeRecord(JsonDocument& doc, const char* boot, actuator::BenchRecord row) {
  char id[21];
  snprintf(id, sizeof(id), "%llu", static_cast<unsigned long long>(row.id));
  doc["boot_id"] = boot;
  doc["operation_id"] = std::string(id);
  doc["t_ms"] = row.time;
  doc["source_kind"] = "synthetic";
  switch (row.event) {
    case actuator::BenchEvent::Sample:
      doc["event"] = "sample";
      doc["seq"] = row.value;
      doc["adc"] = 1024;  // Fixture code, never an ADC reading.
      doc["missed"] = 0;
      doc["config"] = "raw";
      break;
    case actuator::BenchEvent::DispenseStart:
      doc["event"] = "dispense_start";
      doc["pulse_ms"] = row.value;
      break;
    case actuator::BenchEvent::DispenseEnd: doc["event"] = "dispense_end"; break;
    case actuator::BenchEvent::Alarm:
      doc["event"] = "alarm";
      doc["why"] = "comparator";
      break;
  }
}

inline actuator::Result receiveDispense(actuator::BenchActuator& model, const char* line) {
  JsonDocument doc;
  if (deserializeJson(doc, line, DeserializationOption::NestingLimit(1))
      || !doc.is<JsonObject>() || doc.size() != 4) return actuator::Result::Blocked;
  const auto command = doc["cmd"].as<JsonString>();
  const auto boot = doc["boot_id"].as<JsonString>();
  const auto id = doc["operation_id"].as<JsonString>();
  if (command.size() != 8 || strcmp(command.c_str(), "dispense") != 0
      || !boot.c_str() || boot.size() != std::strlen(boot.c_str())
      || !id.c_str() || id.size() != std::strlen(id.c_str())
      || !doc["ms"].is<actuator::Tick>()) {
    return actuator::Result::Blocked;
  }
  return model.dispense(boot.c_str(), actuator::decimalOperationId(id.c_str()),
                        doc["ms"].as<actuator::Tick>());
}

}  // namespace lab3
