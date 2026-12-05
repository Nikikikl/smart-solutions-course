#pragma once

#include <Arduino.h>
#include <ArduinoJson.h>
#include <M5Unified.h>
#include <WebServer.h>
#include <esp_random.h>

#include "lab3_bench_protocol.h"
#if defined(LAB4_PERSISTENCE)
#include "lab4_flash_events.h"
#endif

namespace lab3 {
inline const char* stateName(actuator::State state) {
  switch (state) {
    case actuator::State::BootBlocked: return "BOOT_BLOCKED";
    case actuator::State::Idle: return "IDLE";
    case actuator::State::Dispensing: return "DISPENSING_MOCK";
    case actuator::State::UvActive: return "UV_MOCK";
    case actuator::State::AlarmLocked: return "ALARM_LOCKED";
  }
  return "BLOCKED";
}

class BenchRuntime final : private actuator::BenchSink {
 public:
  void begin(WebServer& server) {
    for (unsigned i = 0; i < 4; ++i) {
      snprintf(boot_ + 8 * i, 9, "%08lx", static_cast<unsigned long>(esp_random()));
    }
#if defined(LAB4_PERSISTENCE)
    flash_.begin();
#endif
    Serial.printf("# LAB3 BENCH boot_id=%s source_kind=synthetic\n", boot_);
    server.on("/lab3/state", HTTP_GET, [this, &server]() {
      JsonDocument doc;
      char next[21];
      snprintf(next, sizeof(next), "%llu", static_cast<unsigned long long>(model_.nextId()));
      doc["boot_id"] = boot_;
      doc["next_id"] = next;
      doc["state"] = stateName(model_.state());
      doc["valve_ms"] = valveMs_;
      doc["uv_ms"] = uvMs_;
      doc["physical_outputs"] = false;
      String response;
      serializeJson(doc, response);
      server.sendHeader("Cache-Control", "no-store");
      server.send(200, "application/json", response);
    });
    server.on("/lab3/settings", HTTP_POST, [this, &server]() {
      if (server.header("X-Lab3-Bench") != "1") {
        server.send(403, "text/plain", "forbidden");
        return;
      }
      const auto valve = actuator::decimalOperationId(server.arg("valve").c_str());
      const auto uv = actuator::decimalOperationId(server.arg("uv").c_str());
      if (!durationValid(valve) || !durationValid(uv) || server.args() != 2) {
        server.send(400, "text/plain", "invalid_settings");
        return;
      }
      valveMs_ = static_cast<actuator::Tick>(valve);
      uvMs_ = static_cast<actuator::Tick>(uv);
      server.send(200, "text/plain", "saved_ram_only");
    });
    server.on("/lab3/valve", HTTP_POST, [this, &server]() {
      if (server.header("X-Lab3-Bench") != "1" || server.args() != 2) {
        server.send(403, "text/plain", "forbidden");
        return;
      }
#if defined(LAB4_PERSISTENCE)
      server.send(423, "text/plain", "lab4_requires_keyed_usb_command");
      return;
#endif
      const auto id = actuator::decimalOperationId(server.arg("operation_id").c_str());
      const auto result = model_.dispense(server.arg("boot_id").c_str(), id, valveMs_);
      const bool accepted = result == actuator::Result::Accepted;
      server.send(accepted ? 202 : 409, "text/plain", accepted ? "mock_accepted" : "mock_denied");
    });
    static const char* headers[] = {"X-Lab3-Bench"};
    server.collectHeaders(headers, 1);
  }

  static const char* panel() {
    return R"HTML(
<section><h2>Lab 3 BENCH</h2><p>Sünteetiline katse. Füüsilised väljundid on keelatud.</p>
<p>Atomil vabasta ja vajuta nuppu. Blokeeritud olekus kinnitab see ohutu
algseisu. Vabas olekus käivitab uus vajutus UV simulatsiooni.</p>
<label>Klapi impulss (ms) <input id="valve" type="number" min="10" max="1000" value="20"></label>
<label>UV kestus (ms) <input id="uv" type="number" min="10" max="1000" value="100"></label>
<button id="save">Salvesta RAM-i</button><button id="lab3-valve-test">Klapi näidisimpulss</button>
<pre id="state"></pre><p id="result" role="status"></p>
<script>
const field = id => document.getElementById(id);
let lastState;
async function post(path, values = {}) {
  try {
    const r = await fetch('/lab3/' + path, {method:'POST', headers:{'X-Lab3-Bench':'1'},
      body:new URLSearchParams(values)});
    field('result').textContent = await r.text();
  } catch { field('result').textContent = 'Ühendus puudub'; }
}
async function status() {
  try {
    lastState = await (await fetch('/lab3/state', {cache:'no-store'})).json();
    field('state').textContent = JSON.stringify(lastState, null, 2);
  } catch { lastState = null; field('state').textContent = 'Ühendus puudub'; }
}
field('save').onclick = () => post('settings', {valve:field('valve').value, uv:field('uv').value});
field('lab3-valve-test').onclick = () => {
  if (lastState) post('valve', {boot_id:lastState.boot_id, operation_id:lastState.next_id});
};
status(); setInterval(status, 1000);
</script></section>)HTML";
  }

  void tick(bool pressed) {
    model_.update(millis());
    // On a held boot button, wait for the first observed release.
    model_.localButton(pressed, uvMs_);
    const auto state = model_.state();
    if (!displayReady_ || shown_ != state) {
      displayReady_ = true;
      shown_ = state;
      M5.Display.fillRect(0, 98, 128, 30, TFT_BLACK);
      M5.Display.setCursor(0, 98);
      M5.Display.println("LAB3 MOCK");
      M5.Display.println(stateName(state));
    }
    for (unsigned i = 0; i < 64 && Serial.available() > 0; ++i) {
      const char c = static_cast<char>(Serial.read());
      if (c == '\n') {
        if (!overflow_ && length_) {
          buffer_[length_] = '\0';
#if defined(LAB4_PERSISTENCE)
          receiveLab4(buffer_);
#else
          receiveDispense(model_, buffer_);
#endif
        }
        length_ = 0;
        overflow_ = false;
      } else if (c == '\0' || length_ == sizeof(buffer_) - 1) {
        overflow_ = true;
      } else if (!overflow_) {
        buffer_[length_++] = c;
      }
    }
  }

 private:
  static bool durationValid(actuator::OperationId ms) {
    return ms >= actuator::BenchActuator::minMs && ms <= actuator::BenchActuator::maxMs;
  }

#if defined(LAB4_PERSISTENCE)
  void emitEvent(const lab4::Event& event) {
    JsonDocument doc;
    doc["event_id"] = event.id();
    doc["team"] = event.team;
    doc["station_id"] = event.station;
    doc["cycle"] = event.cycle;
    doc["boot_id"] = event.boot;
    doc["operation_id"] = event.operation;
    doc["result"] = event.result;
    doc["source_kind"] = "synthetic";
    serializeJson(doc, Serial);
    Serial.println();
  }

  void receiveLab4(const char* line) {
    JsonDocument doc;
    if (deserializeJson(doc, line, DeserializationOption::NestingLimit(1)) || !doc.is<JsonObject>())
      return;
    const std::string command = doc["cmd"] | "";
    if (command == "lab4_list") {
      std::vector<lab4::Event> events;
      if (!queue_.pending(events)) Serial.println("# LAB4 storage_fault");
      for (const auto& event : events) emitEvent(event);
      return;
    }
    if (command == "lab4_ack" && doc.size() == 5 && doc["cycle"].is<uint64_t>()) {
      const bool accepted = queue_.acknowledge(doc["event_id"] | "", doc["team"] | "",
                                               doc["station_id"] | "", doc["cycle"].as<uint64_t>());
      Serial.println(accepted ? "# LAB4 event_ack" : "# LAB4 ack_denied");
      return;
    }
    if (command != "lab4_start" || doc.size() != 7 || !doc["cycle"].is<uint64_t>() ||
        !doc["ms"].is<actuator::Tick>() || pending_.cycle) return;
    lab4::Event candidate{doc["team"] | "", doc["station_id"] | "", doc["boot_id"] | "",
                          doc["operation_id"] | "", "completed", doc["cycle"].as<uint64_t>()};
    if (candidate.boot != boot_ || !queue_.canStart(candidate)) {
      Serial.println("# LAB4 start_denied");
      return;
    }
    pending_ = candidate;
    if (model_.dispense(boot_, lab4::decimal(candidate.operation), doc["ms"].as<actuator::Tick>())
        != actuator::Result::Accepted) {
      pending_ = {};
      Serial.println("# LAB4 start_denied");
    }
  }

  lab4::FlashEvents flash_;
  lab4::Queue queue_{flash_};
  lab4::Event pending_;
#endif

  void record(actuator::BenchRecord row) override {
#if defined(LAB4_PERSISTENCE)
    if (pending_.cycle && row.id == lab4::decimal(pending_.operation) &&
        (row.event == actuator::BenchEvent::DispenseEnd || row.event == actuator::BenchEvent::Alarm)) {
      pending_.result = row.event == actuator::BenchEvent::Alarm ? "aborted" : "completed";
      const auto result = queue_.save(pending_);
      if (result != lab4::Save::Stored && result != lab4::Save::Duplicate) {
        Serial.println("# LAB4 event_not_persisted");
        return;
      }
      emitEvent(pending_);
      pending_ = {};
    }
#endif
    JsonDocument doc;
    encodeRecord(doc, boot_, row);
    serializeJson(doc, Serial);
    Serial.println();
  }

  char boot_[33]{};
#if defined(LAB4_PERSISTENCE)
  char buffer_[384]{};
#else
  char buffer_[192]{};
#endif
  size_t length_ = 0;
  bool overflow_ = false, displayReady_ = false;
  actuator::Tick valveMs_ = 20, uvMs_ = 100;
  actuator::State shown_ = actuator::State::BootBlocked;
  actuator::BenchActuator model_{boot_, *this};
};
}  // namespace lab3
