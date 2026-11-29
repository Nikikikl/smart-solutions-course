#include "post_office_settings.h"
#include <ArduinoJson.h>

namespace postoffice {

bool SettingsStore::begin() {
  return preferences_.begin("postoffice", false);
}

Settings SettingsStore::load() const {
  Settings settings;
  if (preferences_.isKey("config-v2")) {
    JsonDocument config;
    if (deserializeJson(config, preferences_.getString("config-v2")) != DeserializationError::Ok) {
      return settings;
    }
    settings.serverUrl = config["url"] | "";
    settings.atomKey = config["key"] | "";
    settings.pollIntervalMs = config["poll_ms"] | kDefaultPollIntervalMs;
    settings.allowDevHttp = config["http_health"] | false;
  } else {
    // Legacy stores did not bind the key and URL in one write. Provision
    // the key again locally before using this URL for authenticated jobs.
    settings.serverUrl = preferences_.getString("server", "");
    settings.pollIntervalMs = preferences_.getUInt("pollMs", kDefaultPollIntervalMs);
    settings.allowDevHttp = preferences_.getBool("devHttp", false);
  }
  if (!canSendAtomBearer(settings.serverUrl.c_str())) settings.atomKey = "";
  return settings;
}

bool SettingsStore::save(const Settings& settings) {
  const ConfigInput input{settings.serverUrl.c_str(), settings.atomKey.c_str(),
                          settings.pollIntervalMs, settings.allowDevHttp};
  if (!validateConfig(input, false).ok()) return false;
  JsonDocument config;
  config["url"] = settings.serverUrl;
  config["key"] = canSendAtomBearer(settings.serverUrl.c_str()) ? settings.atomKey : String();
  config["poll_ms"] = settings.pollIntervalMs;
  config["http_health"] = settings.allowDevHttp;
  String serialized;
  serializeJson(config, serialized);
  // Commit the URL and its associated credential in one NVS value. Old keys
  // cannot become paired with new URLs if a store is interrupted.
  if (serialized.isEmpty() || preferences_.putString("config-v2", serialized) != serialized.length()) {
    return false;
  }
  if (preferences_.isKey("atomKey")) preferences_.remove("atomKey");
  return true;
}

}  // namespace postoffice
