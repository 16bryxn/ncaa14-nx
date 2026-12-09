// ncaa14-nx: NCAA Football 14's game-flow fixes, moved from NCAAFootball14Recomp
// (LegendaryDoors, BSD-3-Clause: src/ncaafootball14_app.h, v0.1.1) to the ultimate
// base's name-based hooks. The base replaces a function by defining sub_<address>
// (REX_HOOK_RAW) instead of calling FunctionDispatcher::SetFunction at start, and
// tools/post_codegen.py's direct_calls step sends the game's calls through it.
// After adding this file, run post_codegen.py in full and check
// tools/hook_bypass_check.py reports 0 bypassed.
//
// Addresses are the disc's default.xex (0.0.0.2, SHA-1
// f2d268ae652c92bb5650a7d9c2d227f325a409c7), never the title update.
//
// What it fixes (NCAAFootball14Recomp's finding): a mascot game can reach the
// loading -> pregame transition before the queued in-game services request has
// been drained, and pregame then crashes. The first hook notes that the request
// was made; the second holds the transition (up to ~10 s of loading frames) until
// the drain step reports done and the GameIDMgr singleton exists.
//
// The desktop port's other start-up settings are deliberately NOT carried over:
//   - readback_resolve = "fast" is a Xenia GPU cvar; Renut has no such key. The
//     daylight field relight it fixed needs a Renut readback (docs/ncaa14-notes.md).
//   - mnk_mode = true (keyboard and mouse default) does not apply on the Switch.
//   - gpu_plugin = "xenos" / the ImGui launcher: Renut and the SD folder replace them.

#include <atomic>
#include <cstdint>
#include <cstdlib>

#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/memory/utils.h>
#include <rex/platform.h>

REX_EXTERN(__imp__sub_82836FD0);  // load-flow step that requests in-game services
REX_EXTERN(__imp__sub_82837750);  // the step that drains that request
REX_EXTERN(__imp__sub_824F9EA8);  // loading-state transition into pregame

namespace ncaa14 {

constexpr uint32_t kFlowDrainReceiverPtr = 0x83DD1A38;
constexpr uint32_t kGameIdMgrPtr = 0x83E51888;
constexpr uint32_t kMaxTransitionDeferrals = 300;  // about 10 s of loading frames

std::atomic<bool> g_ingame_services_requested{false};
std::atomic<uint32_t> g_transition_deferrals{0};

// NCAA14_PREGAME_CONTROL=1 in the environment (PC build only) restores the
// unordered behaviour, as REX_NCAA_PREGAME_CONTROL did in the desktop port.
static bool OrderingDisabled() {
  static const bool disabled = std::getenv("NCAA14_PREGAME_CONTROL") != nullptr;
  return disabled;
}

static uint32_t GuestU32(uint8_t* base, uint32_t address) {
  return rex::memory::load_and_swap<uint32_t>(base + address);
}

}  // namespace ncaa14

#if REX_PLATFORM_SWITCH
// ncaa14-nx (2026-12-09, console run 3; docs/findings.md 26): sub_824F9EA8 is also the step of NCAA's 30 Hz
// GameKernel loop (83E48438), the game's simulation, whose ticks are game time. Its thread is one of several named
// "XT@82FFA450#...", so no switch_thread_cores / switch_thread_priorities prefix picks it out; here the thread that runs
// the step takes the profiler name "NCAA sim" (as hooks/device.cpp's NcaaPlaceSwapThread does for "NCAA swap"), which
// applies those keys' "NCAA sim=..." entries to it alone. Another thread running the step 30 times in a row takes the
// name over (the old one becomes "NCAA was sim"). Without entries for those names only the profiler's row name
// changes. Timing only.
extern "C" void RexSwitchPerfSetThreadName(uint32_t handle, const char* name);
extern "C" unsigned RexSwitchCurrentThreadHandle(void);
extern "C" unsigned RexSwitchCurrentThreadCoreMask(void);
extern "C" int RexSwitchCurrentThreadPriority(void);
namespace ncaa14 {
static void PlaceSimThread() {
  // One thread runs the step at a time (the loop's own thread), so plain statics, as NcaaPlaceSwapThread.
  static unsigned placed = 0, candidate = 0, streak = 0, changes = 0;
  const unsigned self = RexSwitchCurrentThreadHandle();
  if (self == 0 || self == placed) {
    candidate = 0;
    return;
  }
  if (placed != 0) {
    if (self != candidate) {
      candidate = self;
      streak = 0;
    }
    if (++streak < 30) return;
    RexSwitchPerfSetThreadName(placed, "NCAA was sim");
  }
  RexSwitchPerfSetThreadName(self, "NCAA sim");
  ++changes;
  if (changes <= 8)
    REXLOG_INFO("[ncaa14] the 30 Hz loop's thread {:08X} named \"NCAA sim\" (change {}): core mask {:#x}, "
                "priority {:#x}{}",
                self, changes, RexSwitchCurrentThreadCoreMask(), RexSwitchCurrentThreadPriority(),
                placed != 0 ? " (the thread before now \"NCAA was sim\")" : "");
  placed = self;
  candidate = 0;
  streak = 0;
}
}  // namespace ncaa14
#endif

REX_HOOK_RAW(sub_82836FD0) {
  __imp__sub_82836FD0(ctx, base);
  if (ncaa14::OrderingDisabled()) return;
  if ((ctx.r3.u32 & 0xFF) != 0) {
    ncaa14::g_ingame_services_requested.store(true, std::memory_order_release);
  }
}

REX_HOOK_RAW(sub_824F9EA8) {
#if REX_PLATFORM_SWITCH
  ncaa14::PlaceSimThread();
#endif
  if (!ncaa14::OrderingDisabled() &&
      ncaa14::g_ingame_services_requested.load(std::memory_order_acquire)) {
    // Keep running the drain step the loading state ran every frame, so that
    // entering pregame does not stop the queue being serviced.
    const uint32_t receiver = ncaa14::GuestU32(base, ncaa14::kFlowDrainReceiverPtr);
    uint32_t drained = 1;
    if (receiver != 0) {
      const auto saved_r3 = ctx.r3;
      const auto saved_r4 = ctx.r4;
      const auto saved_f1 = ctx.f1;
      const auto saved_lr = ctx.lr;
      ctx.r3.u32 = receiver;
      __imp__sub_82837750(ctx, base);
      drained = ctx.r3.u32 & 0xFF;
      ctx.r3 = saved_r3;
      ctx.r4 = saved_r4;
      ctx.f1 = saved_f1;
      ctx.lr = saved_lr;
    }
    const bool constructed = ncaa14::GuestU32(base, ncaa14::kGameIdMgrPtr) != 0;
    if (drained != 0 && constructed) {
      const uint32_t deferred = ncaa14::g_transition_deferrals.exchange(0);
      ncaa14::g_ingame_services_requested.store(false, std::memory_order_release);
      if (deferred != 0) {
        REXLOG_INFO("[pregame] in-game services ready; transition proceeds after {} deferred frame(s)",
                    deferred);
      }
    } else {
      const uint32_t deferred = ncaa14::g_transition_deferrals.fetch_add(1) + 1;
      if (deferred == 1) {
        REXLOG_INFO("[pregame] holding loading->pregame until in-game services are up "
                    "(drained={} GameIDMgr constructed={})",
                    drained, constructed ? 1 : 0);
      }
      if (deferred <= ncaa14::kMaxTransitionDeferrals) {
        ctx.r3.u32 = 0;
        return;
      }
      REXLOG_ERROR("[pregame] in-game services still absent after {} deferred frames; proceeding",
                   deferred - 1);
      ncaa14::g_transition_deferrals.store(0);
      ncaa14::g_ingame_services_requested.store(false, std::memory_order_release);
    }
  }
  __imp__sub_824F9EA8(ctx, base);
}
