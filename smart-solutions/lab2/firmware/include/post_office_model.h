#pragma once

#include <stddef.h>
#include <stdint.h>

namespace postoffice {

constexpr size_t kMaxJobId = 80;
constexpr size_t kMaxJobType = 24;
constexpr size_t kMaxRoutine = 32;
constexpr size_t kMaxImageId = 16;
constexpr uint32_t kDefaultPollIntervalMs = 1000;  // software default, not a measurement
constexpr uint32_t kMinPollIntervalMs = 250;
constexpr uint32_t kMaxPollIntervalMs = 60000;
constexpr uint32_t kWifiStaTimeoutMs = 15000;  // setup fallback, not a measurement
constexpr uint32_t kWifiStaRetryIntervalMs = 20000;

enum class WifiStartupMode {
  SetupAccessPoint,
  StationAttempt,
};

WifiStartupMode wifiStartupMode(bool hasStoredSsid);
bool shouldFallbackToSetupAccessPoint(bool stationConnected, uint32_t elapsedMs,
                                      uint32_t timeoutMs = kWifiStaTimeoutMs);

enum class WifiRecoveryAction {
  None,
  EnterFallback,
  StartRetry,
  RetryTimedOut,
  RetrySucceeded,
};

WifiRecoveryAction wifiRecoveryAction(bool fallbackActive, bool stationAttemptActive,
                                      bool stationConnected, uint32_t attemptElapsedMs,
                                      bool retryTimerExpired,
                                      uint32_t timeoutMs = kWifiStaTimeoutMs);

struct Job {
  char id[kMaxJobId + 1] = {0};
  char type[kMaxJobType + 1] = {0};
  char letter = 0;
  char routine[kMaxRoutine + 1] = {0};
  char imageId[kMaxImageId + 1] = {0};
  int64_t expiresEpoch = 0;
  bool hasDirectMotionData = false;
};

enum class ValidationCode {
  Ok,
  MissingId,
  InvalidId,
  UnknownJob,
  InvalidLetter,
  InvalidRoutine,
  InvalidImage,
  DirectMotionNotAllowed,
  InvalidExpiration,
  ClockUnavailable,
  Expired,
};

struct ValidationResult {
  ValidationCode code;
  const char* reason;
  bool ok() const { return code == ValidationCode::Ok; }
};

ValidationResult validateJob(const Job& job, int64_t nowEpoch, bool clockAvailable);

struct ConfigInput {
  const char* serverUrl;
  const char* atomKey;
  uint32_t pollIntervalMs;
  bool allowDevHttp;
};

enum class ConfigCode {
  Ok,
  MissingServerUrl,
  InvalidServerUrl,
  HttpRequiresDevMode,
  MissingAtomKey,
  InvalidPollInterval,
};

struct ConfigResult {
  ConfigCode code;
  const char* reason;
  bool ok() const { return code == ConfigCode::Ok; }
};

ConfigResult validateConfig(const ConfigInput& config, bool requireAtomKey = true);
bool canSendAtomBearer(const char* url);
bool canRetainAtomKey(const char* currentUrl, const char* newUrl);

enum class WifiPasswordChange { Keep, Set, Clear, Reject };
WifiPasswordChange wifiPasswordChange(bool hasSsid, bool sameSsid, bool hasPassword, bool open);

class SetupApproval {
 public:
  static constexpr uint32_t kDurationMs = 120000;
  bool stage(uint32_t now);
  bool confirm(uint32_t generation, uint32_t now);
  void clear() { pending_ = false; }
  bool active(uint32_t now) const { return pending_ && now - openedAt_ < kDurationMs; }
  uint32_t generation() const { return generation_; }

 private:
  uint32_t generation_ = 0;
  uint32_t openedAt_ = 0;
  bool pending_ = false;
};

class ClaimGuard {
 public:
  bool canPoll() const;
  bool start(const char* jobId);
  bool queueResult(const char* jobId);
  bool acknowledgeResult(const char* jobId);
  bool isDuplicate(const char* jobId) const;
  void restore(const char* activeJobId, const char* pendingResultId);
  const char* activeJobId() const { return activeJobId_; }
  const char* pendingResultId() const { return pendingResultId_; }

 private:
  char activeJobId_[kMaxJobId + 1] = {0};
  char pendingResultId_[kMaxJobId + 1] = {0};
};

}  // namespace postoffice
