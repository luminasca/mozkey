#ifndef MOZC_SESSION_ZENZ_CLIENT_FACTORY_H_
#define MOZC_SESSION_ZENZ_CLIENT_FACTORY_H_

#include <memory>

#if defined(__APPLE__)
#include <TargetConditionals.h>
#endif

#if defined(__linux__) || (defined(__APPLE__) && TARGET_OS_OSX)
#include <sys/types.h>
#endif

namespace mozc {
namespace session {

class ZenzClient;

// Creates the platform transport used by ZenzLiveCorrector.
//
// Windows uses the named-pipe client.
// macOS and Linux use a local Unix-domain socket client.
// Other platforms retain the unavailable named-pipe fallback.
std::unique_ptr<ZenzClient> CreateZenzClient();

#if defined(__linux__) || (defined(__APPLE__) && TARGET_OS_OSX)
namespace internal {

// Starts the asynchronous waitpid() reaper for a child owned by
// this process. Callers must pass only a positive PID returned
// by a successful child spawn.
void ReapScorerAsync(pid_t pid);

}  // namespace internal
#endif

}  // namespace session
}  // namespace mozc

#endif  // MOZC_SESSION_ZENZ_CLIENT_FACTORY_H_
