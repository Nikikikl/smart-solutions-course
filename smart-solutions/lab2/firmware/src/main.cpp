#include "build_mode.h"
#if !BENCH_MODE
#include <Arduino.h>
#include <atomic>
#include <ArduinoJson.h>
#include <DNSServer.h>
#include <M5Unified.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <esp_system.h>
#include <time.h>

#include "actuator_bench.h"  // decimalOperationId
#include "normal_actuators.h"
#include "persistent_state.h"
#include "display_image_job.h"
#include "display_image_renderer.h"
#include "post_office_ca.h"
#include "post_office_client.h"
#include "post_office_model.h"
#include "post_office_settings.h"
#include "pressure_model.h"
#include "pressure_settings.h"
#include "station_bridge.h"
#include "web_page.h"

namespace {

constexpr uint16_t kDnsPort = 53;
constexpr char kSetupSsid[] = "Lab2AtomSetup";
constexpr int kPressureSampleCount = actuator::NormalActuators::adcSamples;
constexpr size_t kServerResponseExcerptLength = 200;

WebServer webServer(80);
DNSServer dnsServer;
Preferences wifiPreferences;
postoffice::SettingsStore settingsStore;
postoffice::PersistentState persistentState;
postoffice::StationBridge stationBridge;
postoffice::PostOfficeClient postOfficeClient;
postoffice::DisplayImageJob displayImageJob;
postoffice::Settings settings;
pressure::SettingsStore pressureSettingsStore;
pressure::Calibration pressureCalibration;
bool pressureSensorConfirmed = false;  // RAM only; local confirmation expires at reboot.
String serialLine;
bool discardSerialLine = false;
bool accessPointActive = false;
bool wifiRecoveryActive = false;
bool stationAttemptActive = false;
uint32_t stationAttemptStartedMs = 0;
uint32_t nextStationRetryAtMs = 0;

struct LocalKey {
  uint32_t generation;
  char value[129];
};
QueueHandle_t localKeys = nullptr;
std::atomic<bool> setupRequested{false};
std::atomic<uint32_t> visibleApproval{0};
std::atomic<uint32_t> clickedApproval{0};
std::atomic<uint32_t> keyTargetGeneration{1};
uint32_t serialGeneration = 0;
uint32_t pressedApproval = 0;
actuator::OperationId localClearTicket = 0;

struct StationWifi {
  String ssid;
  String password;
};

enum class SetupKind { Network, Pressure, Bearer, ActuatorTest };
actuator::NormalActuators actuators;
struct SetupChange {
  SetupKind kind = SetupKind::Network;
  postoffice::Settings office;
  StationWifi wifi;
  bool wifiChanged = false;
  pressure::Calibration calibration;
  bool sensorConfirmed = false;
  String key;
  actuator::NormalActuators::Test actuatorTest = actuator::NormalActuators::Test::Valve;
  actuator::Tick actuatorMs = 0;
};

postoffice::SetupApproval approval;
SetupChange staged;
const char* setupStatus = "idle";
bool manualSetupAp = false;
String setupPassword;
String setupToken;
uint32_t passwordShownAt = 0;
bool passwordVisible = false;
constexpr char kSetupHeader[] = "X-Local-Setup";
constexpr char kKeyCommand[] = "$SET_ATOM_KEY ";

void logLine(const String& message) {
  // Never pass Wi-Fi passwords or the Atom API key to this function.
  const String line = "# " + message + "\n";
  Serial.write(reinterpret_cast<const uint8_t*>(line.c_str()), line.length());
}

void handleWifiEvent(arduino_event_id_t event, arduino_event_info_t info) {
  switch (event) {
    case ARDUINO_EVENT_WIFI_STA_START:
      logLine("Wi-Fi event: STA start");
      break;
    case ARDUINO_EVENT_WIFI_STA_CONNECTED:
      logLine("Wi-Fi event: STA associated");
      break;
    case ARDUINO_EVENT_WIFI_STA_GOT_IP:
      logLine("Wi-Fi event: STA got IP " + WiFi.localIP().toString());
      break;
    case ARDUINO_EVENT_WIFI_STA_DISCONNECTED: {
      const uint8_t reason = info.wifi_sta_disconnected.reason;
      const char* reasonName =
          WiFi.disconnectReasonName(static_cast<wifi_err_reason_t>(reason));
      logLine("Wi-Fi event: STA disconnected; reason=" + String(reason) +
              (reasonName[0] == '\0' ? "" : " (" + String(reasonName) + ")"));
      break;
    }
    default:
      break;
  }
}

String jsonString(const String& value) {
  JsonDocument document;
  document.set(value);
  String output;
  serializeJson(document, output);
  return output;
}

String deviceId() {
  const uint64_t mac = ESP.getEfuseMac();
  char value[32];
  snprintf(value, sizeof(value), "atom-%04lx%08lx", (unsigned long)(mac >> 32),
           (unsigned long)mac);
  return String(value);
}

void showStatus(const String& heading, const String& detail) {
  if (visibleApproval.load() != 0) return;
  localdisplay::showStatus(heading.c_str(), detail.c_str());
}

String randomSetupSecret() {
  char value[25];
  snprintf(value, sizeof(value), "%08lx%08lx%08lx",
           static_cast<unsigned long>(esp_random()), static_cast<unsigned long>(esp_random()),
           static_cast<unsigned long>(esp_random()));
  return String(value);
}

StationWifi loadStationWifi() {
  if (!wifiPreferences.isKey("station-v2")) {
    return {wifiPreferences.getString("ssid", ""), wifiPreferences.getString("pass", "")};
  }
  JsonDocument config;
  if (deserializeJson(config, wifiPreferences.getString("station-v2")) != DeserializationError::Ok) return {};
  return {config["ssid"] | "", config["pass"] | ""};
}

bool saveStationWifi(const StationWifi& wifi) {
  JsonDocument config;
  config["ssid"] = wifi.ssid;
  config["pass"] = wifi.password;
  String serialized;
  serializeJson(config, serialized);
  return !serialized.isEmpty() &&
         wifiPreferences.putString("station-v2", serialized) == serialized.length();
}

bool startProtectedAccessPoint() {
  setupPassword = wifiPreferences.getString("setupPass", "");
  if (setupPassword.length() != 24) {
    setupPassword = randomSetupSecret();
    if (setupPassword.length() != 24 ||
        wifiPreferences.putString("setupPass", setupPassword) != setupPassword.length()) {
      WiFi.softAPdisconnect(true);
      return false;
    }
  }
  if (!WiFi.softAP(kSetupSsid, setupPassword.c_str())) {
    WiFi.softAPdisconnect(true);
    return false;
  }
  if (setupToken.isEmpty()) setupToken = randomSetupSecret();
  dnsServer.start(kDnsPort, "*", WiFi.softAPIP());
  return true;
}

void openLocalSetup() {
  if (approval.active(millis())) return;  // keep the pending proposal visible
  if (!accessPointActive) {
    const bool stationEnabled = (WiFi.getMode() & WIFI_STA) != 0;
    WiFi.mode(stationEnabled ? WIFI_AP_STA : WIFI_AP);
    accessPointActive = startProtectedAccessPoint();
  }
  manualSetupAp = accessPointActive;
  if (accessPointActive) {
    const String detail = WiFi.softAPIP().toString() + "\n" +
                          setupPassword.substring(0, 12) + "\n" + setupPassword.substring(12);
    localdisplay::showStatus("Setup Wi-Fi password", detail.c_str(), true);
    passwordShownAt = millis();
    passwordVisible = true;
  } else {
    showStatus("Setup unavailable", "AP start failed");
  }
}

bool isSetupClient() {
  if (!accessPointActive || webServer.client().localIP() != WiFi.softAPIP()) return false;
  const String host = WiFi.softAPIP().toString();
  const String suppliedHost = webServer.hostHeader();
  const String origin = webServer.header("Origin");
  return (suppliedHost == host || suppliedHost == host + ":80") &&
         (origin.isEmpty() || origin == "http://" + host);
}

bool requireLocalSetup() {
  if (isSetupClient() && !setupToken.isEmpty() && webServer.header(kSetupHeader) == setupToken) return true;
  webServer.send(403, "application/json", "{\"error\":\"connect_to_setup_wifi\"}");
  return false;
}

bool jobInProgress() {
  return !persistentState.activeJobId().isEmpty();
}

bool stageSetup(SetupChange change, const String& preview) {
  if (jobInProgress() || !approval.stage(millis())) return false;
  staged = std::move(change);
  passwordVisible = false;
  setupStatus = "pending";
  const String detail = "Tap for request " + String(approval.generation()) + "\n" + preview;
  localdisplay::showStatus("Approve settings", detail.c_str(), true);
  visibleApproval.store(approval.generation());
  return true;
}

void sendSetupStaged() {
  webServer.send(202, "application/json", "{\"pending\":" + String(approval.generation()) + "}");
}

void startSetupAccessPoint(bool enableRecovery) {
  WiFi.disconnect(false, false);  // keep saved credentials for the next reboot
  WiFi.mode(enableRecovery ? WIFI_AP_STA : WIFI_AP);
  dnsServer.stop();
  accessPointActive = startProtectedAccessPoint();
  wifiRecoveryActive = enableRecovery;
  stationAttemptActive = false;
  nextStationRetryAtMs = millis() + postoffice::kWifiStaRetryIntervalMs;
  logLine("Wi-Fi setup AP active");
  showStatus("Setup AP", WiFi.softAPIP().toString());
}

void startStoredStationAttempt(bool keepSetupAccessPoint) {
  const StationWifi wifi = loadStationWifi();
  if (wifi.ssid.isEmpty()) {
    startSetupAccessPoint(false);
    return;
  }
  WiFi.mode(keepSetupAccessPoint && accessPointActive ? WIFI_AP_STA : WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(wifi.ssid.c_str(), wifi.password.c_str());
  stationAttemptActive = true;
  stationAttemptStartedMs = millis();
  logLine(keepSetupAccessPoint ? "Wi-Fi recovery: STA retry started"
                               : "Wi-Fi STA connecting to configured SSID");
  if (!keepSetupAccessPoint) showStatus("Wi-Fi connecting", wifi.ssid);
}

bool timerReached(uint32_t nowMs, uint32_t deadlineMs) {
  return static_cast<int32_t>(nowMs - deadlineMs) >= 0;
}

void finishWifiRecovery() {
  wifiRecoveryActive = false;
  stationAttemptActive = false;
  if (!manualSetupAp) {
    dnsServer.stop();
    WiFi.softAPdisconnect(true);
    WiFi.mode(WIFI_STA);
    accessPointActive = false;
  }
  logLine("Wi-Fi recovery: STA connected");
}

void startNetwork() {
  const String ssid = loadStationWifi().ssid;
  if (postoffice::wifiStartupMode(!ssid.isEmpty()) ==
      postoffice::WifiStartupMode::StationAttempt) {
    accessPointActive = false;
    wifiRecoveryActive = false;
    startStoredStationAttempt(false);
    return;
  }

  startSetupAccessPoint(false);
}

String wifiModeName() {
  if (accessPointActive) return "ap";
  if (WiFi.status() == WL_CONNECTED) return "sta_connected";
  return "sta_connecting";
}

void handleRoot() {
  webServer.send_P(200, "text/html", LAB2_INDEX_HTML);
}

void handleSettingsGet() {
  settings = settingsStore.load();
  JsonDocument document;
  document["ssid"] = loadStationWifi().ssid;
  if (isSetupClient()) {
    document["setup_token"] = setupToken;
    document["setup_request"] = approval.generation();
    document["setup_status"] = setupStatus;
    document["lab3_state"] = actuators.stateText();
    document["lab3_valve_available"] = actuators.available(actuator::NormalActuators::Test::Valve);
    document["lab3_uv_available"] = actuators.available(actuator::NormalActuators::Test::Uv);
    document["lab3_uv_max_ms"] = actuators.uvMaxMs();
  }
  webServer.sendHeader("Cache-Control", "no-store");
  document["server_url"] = settings.serverUrl;
  document["poll_interval_ms"] = settings.pollIntervalMs;
  document["dev_http"] = settings.allowDevHttp;
  document["atom_key_configured"] = !settings.atomKey.isEmpty();
  document["wifi_mode"] = wifiModeName();
  document["post_office_status"] = postOfficeClient.statusText();
  // Wi-Fi password and Atom key are intentionally never returned.
  String response;
  serializeJson(document, response);
  webServer.send(200, "application/json", response);
}

void handleSettingsPost() {
  if (!requireLocalSetup()) return;
  if (webServer.hasArg("atom_key")) {
    webServer.send(400, "application/json", "{\"error\":\"key_requires_local_usb\"}");
    return;
  }
  postoffice::Settings candidate = settingsStore.load();
  const String oldUrl = candidate.serverUrl;
  candidate.serverUrl = webServer.arg("server_url");
  candidate.serverUrl.trim();
  candidate.allowDevHttp = webServer.arg("dev_http") == "1";
  if (candidate.serverUrl != oldUrl &&
      (!persistentState.activeJobId().isEmpty() || persistentState.pendingResult().present)) {
    webServer.send(409, "application/json", "{\"error\":\"active_job_or_result\"}");
    return;
  }
  if (!postoffice::canRetainAtomKey(oldUrl.c_str(), candidate.serverUrl.c_str())) candidate.atomKey = "";

  const String interval = webServer.arg("poll_interval_ms");
  bool numeric = !interval.isEmpty() && interval.length() <= 5;
  for (size_t i = 0; i < interval.length(); ++i) {
    numeric &= interval[i] >= '0' && interval[i] <= '9';
  }
  if (!numeric) {
    webServer.send(400, "application/json", "{\"error\":\"poll_interval_required\"}");
    return;
  }
  candidate.pollIntervalMs = interval.toInt();
  const postoffice::ConfigInput input{candidate.serverUrl.c_str(), candidate.atomKey.c_str(),
                                      candidate.pollIntervalMs, candidate.allowDevHttp};
  const postoffice::ConfigResult validation = postoffice::validateConfig(input, false);
  if (!validation.ok()) {
    webServer.send(400, "application/json",
                   "{\"error\":" + jsonString(validation.reason) + "}");
    return;
  }
  const StationWifi current = loadStationWifi();
  StationWifi proposed = current;
  const String ssid = webServer.arg("ssid");
  const String wifiPassword = webServer.arg("wifi_pass");
  const auto passwordAction = postoffice::wifiPasswordChange(
      !ssid.isEmpty(), ssid == current.ssid, !wifiPassword.isEmpty(), webServer.arg("wifi_open") == "1");
  if (ssid.length() > 32 || wifiPassword.length() > 64 ||
      passwordAction == postoffice::WifiPasswordChange::Reject) {
    webServer.send(400, "application/json", "{\"error\":\"choose_new_wifi_password_or_open_network\"}");
    return;
  }
  if (!ssid.isEmpty()) proposed.ssid = ssid;
  if (passwordAction == postoffice::WifiPasswordChange::Set) proposed.password = wifiPassword;
  if (passwordAction == postoffice::WifiPasswordChange::Clear) proposed.password = "";

  SetupChange change;
  change.office = candidate;
  change.office.atomKey = "";  // use the currently bound key only at commit time
  change.wifi = proposed;
  change.wifiChanged = proposed.ssid != current.ssid || proposed.password != current.password;
  String preview = candidate.serverUrl;
  if (change.wifiChanged) preview = "Wi-Fi: " + proposed.ssid + "\n" + preview;
  if (!stageSetup(std::move(change), preview)) {
    webServer.send(409, "application/json", "{\"error\":\"setup_or_job_pending\"}");
    return;
  }
  sendSetupStaged();
}

void handleActuatorTest() {
  if (!requireLocalSetup()) return;
  using Test = actuator::NormalActuators::Test;
  const String kind = webServer.arg("kind");
  const auto test = kind == "valve" ? Test::Valve : Test::Uv;
  const auto ms = actuator::decimalOperationId(webServer.arg("ms").c_str());
  if (webServer.args() != 2 || (kind != "valve" && kind != "uv")) {
    webServer.send(400, "application/json", "{\"error\":\"invalid_actuator_test\"}");
    return;
  }
  if (!actuators.available(test)) {
    webServer.send(409, "application/json", "{\"error\":\"hardware_unconfirmed\"}");
    return;
  }
  if (!actuators.validDuration(test, ms)) {
    webServer.send(400, "application/json", "{\"error\":\"ms_range\"}");
    return;
  }
  SetupChange change;
  change.kind = SetupKind::ActuatorTest;
  change.actuatorTest = test;
  change.actuatorMs = static_cast<actuator::Tick>(ms);
  const String preview = String(test == Test::Valve ? "Klapp " : "UV ") +
                         String(change.actuatorMs) + " ms";
  if (!stageSetup(std::move(change), preview)) {
    webServer.send(409, "application/json", "{\"error\":\"setup_or_job_pending\"}");
    return;
  }
  sendSetupStaged();
}

void handlePostOfficeTest() {
  if (!requireLocalSetup()) return;
  // Deliberately calls only /health; it cannot claim or execute a job.
  int httpStatus = -1;
  String serverResponse;
  const String result = postOfficeClient.testConnection(&httpStatus, &serverResponse);
  const bool ok = result == "health_ok";
  JsonDocument document;
  document["result"] = result;
  if (httpStatus > 0) {
    document["http_status"] = httpStatus;
  } else {
    document["http_status"] = nullptr;
  }
  // Show what the server answered, but only when it is the post-office health
  // answer ({"ok":..,"service":"lab2-post-office"}); the page has no login, so
  // a body from any other configured host is never echoed (no SSRF readout).
  JsonDocument health;
  const bool knownHealth = ok &&
      deserializeJson(health, serverResponse) == DeserializationError::Ok &&
      health["service"].is<const char*>() &&
      String(health["service"].as<const char*>()) == "lab2-post-office";
  if (!knownHealth) serverResponse = "";
  String excerpt;
  for (size_t index = 0; index < serverResponse.length() &&
                         excerpt.length() < kServerResponseExcerptLength;
       ++index) {
    const char character = serverResponse[index];
    excerpt += (character >= 0x20 && character < 0x7f) ? character : ' ';
  }
  document["server_response"] = excerpt;
  String response;
  serializeJson(document, response);
  webServer.send(ok ? 200 : 503, "application/json", response);
}

void handlePressureSettingsGet() {
  pressureCalibration = pressureSettingsStore.load();
  JsonDocument document;
  document["calibrated"] = pressureCalibration.calibrated;
  document["sensor_confirmed"] = pressureSensorConfirmed;
  document["adc_pin"] = "G5";
  if (pressureCalibration.calibrated) {
    document["volts_per_count"] = pressureCalibration.voltsPerCount;
    document["voltage_offset_v"] = pressureCalibration.voltageOffsetV;
    document["kpa_per_volt"] = pressureCalibration.kpaPerVolt;
    document["pressure_offset_kpa"] = pressureCalibration.pressureOffsetKpa;
  } else {
    document["volts_per_count"] = nullptr;
    document["voltage_offset_v"] = nullptr;
    document["kpa_per_volt"] = nullptr;
    document["pressure_offset_kpa"] = nullptr;
  }
  document["source"] = pressureSettingsStore.hasStoredCalibration()
                           ? "saved"
                           : "data_acquisition_lab2_default";
  const pressure::Calibration defaults = pressure::dataAcquisitionLab2Calibration();
  JsonObject defaultValues = document["defaults"].to<JsonObject>();
  defaultValues["volts_per_count"] = defaults.voltsPerCount;
  defaultValues["voltage_offset_v"] = defaults.voltageOffsetV;
  defaultValues["kpa_per_volt"] = defaults.kpaPerVolt;
  defaultValues["pressure_offset_kpa"] = defaults.pressureOffsetKpa;
  String response;
  serializeJson(document, response);
  webServer.send(200, "application/json", response);
}

void handlePressureSettingsPost() {
  if (!requireLocalSetup()) return;
  const String sensorConfirmedValue = webServer.arg("sensor_confirmed");
  if (!sensorConfirmedValue.isEmpty() && sensorConfirmedValue!="0" && sensorConfirmedValue!="1") {
    webServer.send(400,"application/json","{\"error\":\"invalid_sensor_confirmation\"}");
    return;
  }
  const String calibratedValue = webServer.arg("pressure_calibrated");
  if (calibratedValue != "0" && calibratedValue != "1") {
    webServer.send(400, "application/json",
                   "{\"error\":\"malformed_pressure_settings\"}");
    return;
  }
  pressure::Calibration candidate;
  candidate.calibrated = calibratedValue == "1";
  if (candidate.calibrated) {
    const pressure::CalibrationResult parsed = pressure::parseCalibration(
        webServer.arg("volts_per_count").c_str(),
        webServer.arg("voltage_offset_v").c_str(),
        webServer.arg("kpa_per_volt").c_str(),
        webServer.arg("pressure_offset_kpa").c_str(), &candidate);
    if (!parsed.ok()) {
      webServer.send(400, "application/json",
                     "{\"error\":" + jsonString(parsed.reason) + "}");
      return;
    }
  }
  SetupChange change;
  change.kind = SetupKind::Pressure;
  change.calibration = candidate;
  change.sensorConfirmed = sensorConfirmedValue == "1";
  const String preview = String(candidate.calibrated ? "Enable calibration" : "Disable calibration") +
                        "\n" + (change.sensorConfirmed ? "Confirm sensor" : "Sensor unconfirmed");
  if (!stageSetup(std::move(change), preview)) {
    webServer.send(409, "application/json", "{\"error\":\"setup_or_job_pending\"}");
    return;
  }
  sendSetupStaged();
}

void handlePressureTest() {
  pressureCalibration = pressureSettingsStore.load();
  const pressure::Reading reading =
      pressure::convertSensorReading(actuators.readPressure(), pressureCalibration, pressureSensorConfirmed);
  JsonDocument document;
  document["status"] = reading.status;
  document["sample_count"] = kPressureSampleCount;
  document["raw_adc"] = reading.rawAdc;
  document["calibrated"] = pressureCalibration.calibrated;
  document["sensor_confirmed"] = pressureSensorConfirmed;
  if (reading.voltageAvailable) {
    document["voltage_v"] = reading.voltageV;
  } else {
    document["voltage_v"] = nullptr;
  }
  if (reading.pressureAvailable) {
    document["pressure_kpa"] = reading.pressureKpa;
  } else {
    document["pressure_kpa"] = nullptr;
  }
  String response;
  serializeJson(document, response);
  const bool safeResponse = reading.ok() ||
                            reading.code == pressure::ReadingCode::NotCalibrated ||
                            reading.code == pressure::ReadingCode::SensorUnconfirmed;
  webServer.send(safeResponse ? 200 : 503, "application/json", response);
}

void handleState() {
  const postoffice::PendingResult pending = persistentState.pendingResult();
  JsonDocument document;
  document["device_id"] = deviceId();
  document["wifi"] = wifiModeName();
  document["post_office"] = postOfficeClient.statusText();
  document["active_job_id"] = persistentState.activeJobId();
  document["pending_result_id"] = pending.present ? pending.jobId : "";
  document["pressure_available"] = false;
  document["pressure_calibrated"] = pressureCalibration.calibrated;
  document["pressure_sensor_confirmed"] = pressureSensorConfirmed;
  document["pressure"] = nullptr;
  String response;
  serializeJson(document, response);
  webServer.send(200, "application/json", response);
}

const char* applySetupChange() {
  if (staged.kind == SetupKind::ActuatorTest) {
    const bool started = !jobInProgress() &&
        actuators.startConfirmed(staged.actuatorTest, staged.actuatorMs);
    return started ? "lab3_test_started" : "lab3_test_refused";
  }
  if (staged.kind == SetupKind::Pressure) {
    if (!pressureSettingsStore.save(staged.calibration)) return "storage_failed";
    pressureCalibration = staged.calibration;
    pressureSensorConfirmed = staged.sensorConfirmed;
    return "saved";
  }
  auto candidate = settingsStore.load();
  if (staged.kind == SetupKind::Bearer) {
    if (candidate.serverUrl != staged.office.serverUrl ||
        !postoffice::canSendAtomBearer(candidate.serverUrl.c_str())) return "server_changed";
    candidate.atomKey = staged.key;
  } else {
    const bool changedUrl = candidate.serverUrl != staged.office.serverUrl;
    if (changedUrl && (jobInProgress() || persistentState.pendingResult().present)) return "job_pending";
    if (postoffice::canRetainAtomKey(candidate.serverUrl.c_str(), staged.office.serverUrl.c_str())) {
      staged.office.atomKey = candidate.atomKey;
    }
    candidate = staged.office;
  }
  if (!settingsStore.save(candidate)) return "storage_failed";
  if (settings.serverUrl != candidate.serverUrl) keyTargetGeneration.fetch_add(1);
  settings = candidate;
  postOfficeClient.configure(settings);
  if (staged.wifiChanged) {
    if (!saveStationWifi(staged.wifi)) return "office_saved_wifi_failed";
    return "saved_wifi_restart";
  }
  return "saved";
}

void serviceSetup(uint32_t now) {
  if (passwordVisible && now - passwordShownAt >= 30000) {
    passwordVisible = false;
    showStatus("Setup", "Hold button for password");
  }
  if (visibleApproval.load() != 0 && !approval.active(now)) {
    visibleApproval.store(0);
    approval.clear();
    staged = {};
    setupStatus = "expired";
    showStatus("Setup expired", "Submit again");
  }
  const uint32_t clicked = clickedApproval.exchange(0);
  if (clicked != 0 && approval.confirm(clicked, millis())) {
    visibleApproval.store(0);
    setupStatus = applySetupChange();
    staged = {};
    showStatus("Setup", setupStatus);
  }
  if (setupRequested.exchange(false)) openLocalSetup();

  LocalKey item{};
  if (!localKeys || xQueueReceive(localKeys, &item, 0) != pdTRUE) return;
  const auto candidate = settingsStore.load();
  if (item.generation != keyTargetGeneration.load() ||
      !postoffice::canSendAtomBearer(candidate.serverUrl.c_str())) {
    logLine("local key rejected; save the HTTPS URL first");
    return;
  }
  SetupChange change;
  change.kind = SetupKind::Bearer;
  change.office.serverUrl = candidate.serverUrl;
  change.key = item.value;
  if (!stageSetup(std::move(change), "Replace Atom key\n" + candidate.serverUrl)) {
    logLine("local key request busy");
  }
}

void networkTask(void*) {
  bool lastConnected = false;
  for (;;) {
    serviceSetup(millis());
    webServer.handleClient();
    if (accessPointActive) dnsServer.processNextRequest();
    const uint32_t nowMs = millis();
    const bool connected = WiFi.status() == WL_CONNECTED;
    if (connected != lastConnected) {
      logLine(connected ? "Wi-Fi connected" : "Wi-Fi disconnected");
      if (connected) {
        stationAttemptActive = false;
      } else if (lastConnected && !wifiRecoveryActive) {
        stationAttemptActive = true;
        stationAttemptStartedMs = nowMs;
      }
      lastConnected = connected;
    }

    const postoffice::WifiRecoveryAction action = postoffice::wifiRecoveryAction(
        wifiRecoveryActive, stationAttemptActive, connected,
        nowMs - stationAttemptStartedMs, timerReached(nowMs, nextStationRetryAtMs));
    if (action == postoffice::WifiRecoveryAction::EnterFallback) {
      logLine("Wi-Fi STA timeout; final status=" +
              String(static_cast<int>(WiFi.status())));
      logLine("Wi-Fi STA timeout; starting setup AP with periodic STA recovery");
      startSetupAccessPoint(true);
      lastConnected = false;
    } else if (action == postoffice::WifiRecoveryAction::StartRetry) {
      startStoredStationAttempt(true);
    } else if (action == postoffice::WifiRecoveryAction::RetryTimedOut) {
      logLine("Wi-Fi recovery: STA retry timed out; final status=" +
              String(static_cast<int>(WiFi.status())));
      WiFi.disconnect(false, false);
      stationAttemptActive = false;
      nextStationRetryAtMs = nowMs + postoffice::kWifiStaRetryIntervalMs;
    } else if (action == postoffice::WifiRecoveryAction::RetrySucceeded) {
      finishWifiRecovery();
    }

    postOfficeClient.tick(nowMs, !approval.active(nowMs));
    vTaskDelay(1);
  }
}

void pollSerialStationBoundary() {
  for (int budget = 0; budget < 512 && Serial.available(); ++budget) {
    const char character = static_cast<char>(Serial.read());
    if (character == '\n' || character == '\r') {
      if (!discardSerialLine && !serialLine.isEmpty()) {
        if (serialLine.startsWith(kKeyCommand)) {
          const String value = serialLine.substring(sizeof(kKeyCommand) - 1);
          bool valid = !value.isEmpty() && value.length() < sizeof(LocalKey::value);
          for (size_t i = 0; i < value.length(); ++i) {
            valid &= value[i] >= '!' && value[i] <= '~';
          }
          if (localKeys && serialGeneration && valid) {
            LocalKey item{};
            item.generation = serialGeneration;
            value.toCharArray(item.value, sizeof(item.value));
            if (xQueueSend(localKeys, &item, 0) != pdTRUE) logLine("local key request busy");
          } else {
            logLine("local key rejected");
          }
        } else {
          JsonDocument command;
          if (!deserializeJson(command, serialLine) &&
              actuators.command(command, jobInProgress() || visibleApproval.load() != 0)) {
            serialLine = "";
            continue;
          }
          const postoffice::PendingResult before = persistentState.pendingResult();
          if (displayImageJob.handleStationResult(persistentState, [&] {
                return stationBridge.handleResultLine(serialLine, persistentState);
              })) {
            const postoffice::PendingResult after = persistentState.pendingResult();
            if (!before.present && after.present) logLine("local station result queued");
          }
        }
      }
      serialLine = "";
      discardSerialLine = false;
    } else if (!discardSerialLine) {
      if (character < 0x20 || serialLine.length() >= 512) {
        serialLine = "";
        discardSerialLine = true;
        continue;
      }
      if (serialLine.isEmpty()) serialGeneration = keyTargetGeneration.load();
      serialLine += character;
    }
  }
}

}  // namespace

void setup() {
  auto config = M5.config();
  M5.begin(config);
  M5.Display.setRotation(0);
  // Default HWCDC TX ring is 256 bytes; logs plus a job line overflow it.
  Serial.setTxBufferSize(4096);
  Serial.begin(115200);
  Serial.setTxTimeoutMs(50);
  actuators.begin();

  wifiPreferences.begin("wifi", false);  // compatible with Lab 1 keys
  settingsStore.begin();
  pressureSettingsStore.begin();
  persistentState.begin();
  stationBridge.begin();
  settings = settingsStore.load();
  pressureCalibration = pressureSettingsStore.load();
  postOfficeClient.begin(deviceId(), persistentState, stationBridge, POST_OFFICE_ROOT_CA,
                        &displayImageJob);
  postOfficeClient.configure(settings);

  WiFi.onEvent(handleWifiEvent);
  startNetwork();
  configTime(0, 0, "pool.ntp.org", "time.nist.gov");

  localKeys = xQueueCreate(1, sizeof(LocalKey));
  const char* headers[] = {kSetupHeader, "Origin"};
  webServer.collectHeaders(headers, 2);
  webServer.on("/", HTTP_GET, handleRoot);
  webServer.on("/settings", HTTP_GET, handleSettingsGet);
  webServer.on("/settings", HTTP_POST, handleSettingsPost);
  webServer.on("/state", HTTP_GET, handleState);
  webServer.on("/test/post-office", HTTP_POST, handlePostOfficeTest);
  webServer.on("/lab3/preview", HTTP_POST, handleActuatorTest);
  webServer.on("/pressure/settings", HTTP_GET, handlePressureSettingsGet);
  webServer.on("/pressure/settings", HTTP_POST, handlePressureSettingsPost);
  webServer.on("/test/pressure", HTTP_POST, handlePressureTest);
  webServer.onNotFound([]() {
    if (accessPointActive) handleRoot();
    else webServer.send(404, "application/json", "{\"error\":\"not_found\"}");
  });
  webServer.begin();

  xTaskCreatePinnedToCore(networkTask, "lab2-net", 12288, nullptr, 1, nullptr, 0);
  logLine("Lab 2 foundation ready; real station/hardware validation TODO");
}

void loop() {
  M5.update();
  if (M5.BtnA.wasHold()) setupRequested.store(true);
  if (M5.BtnA.wasPressed()) {
    pressedApproval = visibleApproval.load();
    localClearTicket = actuators.localPress();
  }
  if (M5.BtnA.wasClicked()) {
    if (pressedApproval != 0) clickedApproval.store(pressedApproval);
    else if (localClearTicket && !visibleApproval.load()) actuators.localClick(localClearTicket);
    pressedApproval = 0;
    localClearTicket = 0;
  }
  actuators.service();
  static bool alarmShown = false;
  const bool alarm = strcmp(actuators.stateText(), "ALARM_LOCKED") == 0;
  if (alarm && !alarmShown) showStatus("Alarm", "Check hardware; tap to clear");
  if (!alarm && alarmShown) showStatus("Alarm cleared", "Check Station before restart");
  alarmShown = alarm;
  pollSerialStationBoundary();
  displayImageJob.processPending(persistentState, localdisplay::render);
  // Future Lab 1 display/button and pump work remains on core 1.
  delay(2);
}
#endif  // !BENCH_MODE
