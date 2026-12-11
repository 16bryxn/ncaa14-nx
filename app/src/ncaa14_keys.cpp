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

#include <chrono>
#include <cstring>
#include <mutex>
#include <string>

#include <rex/chrono/clock.h>
#include <rex/cvar.h>
#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/memory/utils.h>
#include <rex/platform.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>
#if REX_PLATFORM_SWITCH
#include <switch.h>  // svcWaitForAddress / svcSignalToAddress (the job wait), armGetSystemTick
#endif

REX_EXTERN(__imp__sub_82836FD0);  // load-flow step that requests in-game services
REX_EXTERN(__imp__sub_82837750);  // the step that drains that request
REX_EXTERN(__imp__sub_824F9EA8);  // loading-state transition into pregame
REX_EXTERN(__imp__sub_82488530);  // the job system's wait on a job counter (spins on sub_82A21FC0)
REX_EXTERN(__imp__sub_82A23798);  // a job's completion: +1 on the counter's high word
REX_EXTERN(__imp__sub_82AB01D8);  // the game loop timer's wait before a tick (sleeps or yields)
REX_EXTERN(__imp__sub_82AAFC10);  // the loop timer's time to the next tick (ns, from the time base)
REX_EXTERN(__imp__sub_824F0B48);  // the 30 Hz loop's ready check (the gate at 83E488EC)
REX_EXTERN(__imp__sub_8247F690);  // the particle draw: one list of 16 KB record blocks into a vertex buffer
REX_EXTERN(__imp__sub_82A11498);  // a block list's compaction: frees the blocks with no live record
REX_EXTERN(__imp__sub_82A0B860);  // a block list's pop: frees the last block
REX_EXTERN(__imp__sub_82A0B910);  // a block list's clear: frees every block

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

// ncaa14-nx (2026-12-10, console run 6; docs/findings.md 26 and 31): the job wait blocks instead of spinning. The
// simulation waits for its jobs in sub_82488530(waiter, pred, arg, timeout): while the high word of the 64-bit counter
// at [waiter+4] still equals the generation at [waiter+8] it calls sub_82A21FC0, which, with no predicate and no
// timeout, only yields (the Xenon's low-priority hint: MaybeYield, sched_yield) and, past a time limit, calls the
// function at 83E9058C if there is one (whose 0 ends the wait). A job's completion (sub_82A23798) adds 1 to that high
// word (a reserved 64-bit store) and passes the old low word to sub_82A23300. Each yield of the simulation gives its
// core to a peer at its priority for up to a 10 ms slice. With ncaa14_job_wait_block the hook below sleeps on the
// counter's high word (svcWaitForAddress, wait-if-equal) until it moves, and only then runs the original, which finds
// the job done and returns as before; the completion's hook wakes the sleepers after the original's store. The wait
// blocks only when it is the plain one: no predicate, no timeout, no long-wait function, and the job system not in
// its run-jobs-while-waiting mode (byte 4000 of [[waiter+4]+16]); any other wait runs the original unchanged. A
// writer the completion hook does not see is caught by the sleep's timeout (ncaa14_job_wait_timeout_us). Timing
// only: the guest's memory and results are the original's. Switch only (elsewhere the hooks call the originals).
REXCVAR_DEFINE_BOOL(ncaa14_job_wait_block, false, "NCAA14",
                    "Switch: NCAA's job wait (sub_82488530) sleeps on the job counter until a job completes, instead of "
                    "yielding in a loop (timing only). false: the original spin")
    .lifecycle(::rex::cvar::Lifecycle::kInitOnly);
REXCVAR_DEFINE_INT32(ncaa14_job_wait_timeout_us, 1000, "NCAA14",
                     "Switch, ncaa14_job_wait_block: the longest one sleep on the job counter lasts before it looks "
                     "again (a safety net for a completion the hook does not see), in microseconds")
    .range(50, 20000)
    .lifecycle(::rex::cvar::Lifecycle::kInitOnly);

#if REX_PLATFORM_SWITCH
namespace ncaa14 {
std::atomic<uint32_t> g_job_sleepers{0};
struct JobWaitStats {
  std::atomic<uint64_t> blocked{0}, sleeps{0}, woken{0}, timed_out{0}, errors{0}, asleep_us{0};
  std::atomic<uint64_t> skip_args{0}, skip_callback{0}, skip_jobs{0}, wakes_sent{0};
};
JobWaitStats g_job_wait;
std::atomic<int64_t> g_job_wait_last_report_ms{0};
uint32_t g_job_wait_first_error = 0;

static int64_t SteadyMs() {
  return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch())
      .count();
}

static void JobWaitReport() {
  const int64_t now = SteadyMs();
  int64_t last = g_job_wait_last_report_ms.load(std::memory_order_relaxed);
  if (last == 0) {
    g_job_wait_last_report_ms.compare_exchange_strong(last, now);
    return;
  }
  if (now - last < 10000 || !g_job_wait_last_report_ms.compare_exchange_strong(last, now))
    return;
  auto take = [](std::atomic<uint64_t>& v) { return v.exchange(0, std::memory_order_relaxed); };
  const uint64_t blocked = take(g_job_wait.blocked), sleeps = take(g_job_wait.sleeps),
                 woken = take(g_job_wait.woken), timed_out = take(g_job_wait.timed_out),
                 errors = take(g_job_wait.errors), asleep = take(g_job_wait.asleep_us),
                 skip_args = take(g_job_wait.skip_args), skip_callback = take(g_job_wait.skip_callback),
                 skip_jobs = take(g_job_wait.skip_jobs), wakes = take(g_job_wait.wakes_sent);
  const double s = double(now - last) / 1000.0;
  REXLOG_INFO("[ncaa14] job waits (ncaa14_job_wait_block), {:.1f} s: {} blocked ({:.1f} ms asleep a second; {} sleeps: "
              "{} woken, {} timed out, {} refused{}), not blocked: {} with a predicate or timeout, {} with the "
              "long-wait function set, {} in the run-jobs mode; {} wakes sent",
              s, blocked, double(asleep) / 1000.0 / s, sleeps, woken, timed_out, errors,
              g_job_wait_first_error ? fmt::format(" (the first: result {:#x})", g_job_wait_first_error) : "",
              skip_args, skip_callback, skip_jobs, wakes);
}

// Before the original: sleeps until the job counter's high word moves, or returns at once when the wait is not the
// plain one (the original then runs as before).
static void JobWaitBlock(uint8_t* base, uint32_t waiter, uint32_t pred, uint32_t timeout) {
  static const bool on = REXCVAR_GET(ncaa14_job_wait_block);
  if (!on) return;
  JobWaitReport();
  const uint32_t counter = GuestU32(base, waiter + 4);
  if (counter == 0) return;
  if (pred != 0 || int32_t(timeout) >= 0) {
    g_job_wait.skip_args.fetch_add(1, std::memory_order_relaxed);
    return;
  }
  if (GuestU32(base, 0x83E9058C) != 0) {
    g_job_wait.skip_callback.fetch_add(1, std::memory_order_relaxed);
    return;
  }
  const uint32_t system = GuestU32(base, counter + 16);
  if (system == 0 || base[system + 4000] != 0) {
    g_job_wait.skip_jobs.fetch_add(1, std::memory_order_relaxed);
    return;
  }
  const uint32_t generation = GuestU32(base, waiter + 8);
  volatile uint32_t* word = reinterpret_cast<volatile uint32_t*>(base + counter);  // the high word, big-endian
  uint32_t raw = *word;
  if (__builtin_bswap32(raw) != generation) return;  // already done
  static const int64_t timeout_ns = int64_t(REXCVAR_GET(ncaa14_job_wait_timeout_us)) * 1000;
  g_job_wait.blocked.fetch_add(1, std::memory_order_relaxed);
  const uint64_t start = armGetSystemTick();
  for (int pass = 0; pass < 100000; ++pass) {
    g_job_sleepers.fetch_add(1, std::memory_order_seq_cst);
    raw = *word;
    if (__builtin_bswap32(raw) != generation) {
      g_job_sleepers.fetch_sub(1, std::memory_order_relaxed);
      break;
    }
    const Result rc = svcWaitForAddress((void*)word, ArbitrationType_WaitIfEqual, (s64)(s32)raw, timeout_ns);
    g_job_sleepers.fetch_sub(1, std::memory_order_relaxed);
    g_job_wait.sleeps.fetch_add(1, std::memory_order_relaxed);
    if (R_SUCCEEDED(rc)) {
      g_job_wait.woken.fetch_add(1, std::memory_order_relaxed);
    } else if (R_VALUE(rc) == KERNELRESULT(TimedOut)) {
      g_job_wait.timed_out.fetch_add(1, std::memory_order_relaxed);
    } else if (R_VALUE(rc) == KERNELRESULT(InvalidState)) {
      // The value had changed before the kernel looked (wait-if-equal's "not equal"): the job is done.
      g_job_wait.woken.fetch_add(1, std::memory_order_relaxed);
    } else {
      // The kernel cannot wait on this word (its page not readable to it, say): leave the wait to the original.
      if (g_job_wait.errors.fetch_add(1, std::memory_order_relaxed) == 0 && g_job_wait_first_error == 0)
        g_job_wait_first_error = rc;
      break;
    }
  }
  g_job_wait.asleep_us.fetch_add(armTicksToNs(armGetSystemTick() - start) / 1000, std::memory_order_relaxed);
}

// After the completion's store: wakes whoever sleeps on that counter (only when someone sleeps anywhere).
static void JobWaitWake(uint8_t* base, uint32_t counter) {
  std::atomic_thread_fence(std::memory_order_seq_cst);
  if (g_job_sleepers.load(std::memory_order_seq_cst) == 0) return;
  svcSignalToAddress((void*)(base + counter), SignalType_Signal, 0, -1);
  g_job_wait.wakes_sent.fetch_add(1, std::memory_order_relaxed);
}
}  // namespace ncaa14
#endif

// ncaa14-nx (2026-12-10, console run 7 -> run 8; docs/findings.md 32): the step census (with ncaa14_timer_census):
// each 30 Hz step's host time against its thread's own CPU time, and the same for the job waits inside it, so a live
// play's step splits into its own work, the jobs it ran or spun on while waiting, and the time it was off its core.
// Defined with the timer census below.
namespace ncaa14 {
thread_local bool t_runs_sim_step = false;  // this thread has run the 30 Hz loop's step (the loop-timer census)
struct CensusMark {
  uint64_t wall = 0, cpu = 0;
  bool on = false;
};
CensusMark CensusBegin();
void CensusEndStep(const CensusMark& mark);
void CensusEndJobWait(const CensusMark& mark);
}  // namespace ncaa14

REX_HOOK_RAW(sub_82488530) {
  const ncaa14::CensusMark mark = ncaa14::t_runs_sim_step ? ncaa14::CensusBegin() : ncaa14::CensusMark{};
#if REX_PLATFORM_SWITCH
  ncaa14::JobWaitBlock(base, ctx.r3.u32, ctx.r4.u32, ctx.r6.u32);
#endif
  __imp__sub_82488530(ctx, base);
  if (mark.on) ncaa14::CensusEndJobWait(mark);
}

REX_HOOK_RAW(sub_82A23798) {
#if REX_PLATFORM_SWITCH
  const uint32_t counter = ctx.r3.u32;
#endif
  __imp__sub_82A23798(ctx, base);
#if REX_PLATFORM_SWITCH
  ncaa14::JobWaitWake(base, counter);
#endif
}

REX_HOOK_RAW(sub_82836FD0) {
  __imp__sub_82836FD0(ctx, base);
  if (ncaa14::OrderingDisabled()) return;
  if ((ctx.r3.u32 & 0xFF) != 0) {
    ncaa14::g_ingame_services_requested.store(true, std::memory_order_release);
  }
}

REX_HOOK_RAW(sub_824F9EA8) {
  ncaa14::t_runs_sim_step = true;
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
  const ncaa14::CensusMark mark = ncaa14::CensusBegin();
  __imp__sub_824F9EA8(ctx, base);
  if (mark.on) ncaa14::CensusEndStep(mark);
}

// ncaa14-nx (2026-12-10, console run 7; docs/findings.md 31): the loop-timer census. Run 6's simulation spent about 20
// ms a tick off its core, and the loop timer's sleep was the largest of its waits. NCAA's loop timer waits in
// sub_82AB01D8(timer) before each tick: it asks sub_82AAFC10 for the time to the next tick (ns: the period +64 less
// the debt +96 and the time since the last tick +88, from the time base, mftb, scaled by the double at 0x820E4D38);
// 2 ms or more to go: Sleep(1); under 2 ms: Sleep(the word at 0x820E4D30); due: the timer's ready
// check (vtable +32; the 30 Hz loop's is sub_824F0B48, the gate at 83E488EC), and if it refuses, Sleep(that word)
// again. Sleep(n) is KeDelayExecutionThread for n ms, Sleep(0) NtYieldExecution. The timer is the loop object itself
// (the loop report's +64 period, +88, +96). For each call this records what the timer said (sub_82AAFC10's answer,
// the ready check's), the delays and yields inside (the SDK's per-thread totals: the interval asked against the host
// time it took), the call's host time, and the guest time base across it; every 10 s one line per kind of call for
// the simulation's thread (the thread that runs the 30 Hz step) and one for the others, and a line on the time base
// itself: the port's guest tick frequency, the game's own ticks-to-ns factor, and guest time against host time over
// the 10 s. Timing only: the guest sees the same calls and results.
REXCVAR_DEFINE_BOOL(ncaa14_timer_census, false, "NCAA14",
                    "Census of NCAA's loop-timer waits (sub_82AB01D8): what the timer said, the sleeps asked against "
                    "the time they took on this machine, the guest time base against real time; a log line every 10 "
                    "s. Timing only")
    .lifecycle(::rex::cvar::Lifecycle::kInitOnly);

extern "C" void RexDelayCensusRead(uint64_t* delays, int64_t* last_asked_100ns, int64_t* asked_100ns_sum,
                                   uint64_t* delay_ns_sum, uint64_t* yields, uint64_t* yield_ns_sum);

namespace ncaa14 {
thread_local int64_t t_timer_remaining = 0;
thread_local uint32_t t_timer_remaining_seq = 0;
thread_local int t_ready_result = -1;
thread_local uint32_t t_ready_seq = 0;

enum TimerClass { kAhead, kClose, kDueRefused, kDueReady, kNoReading, kTimerClasses };
constexpr const char* kTimerClassNames[kTimerClasses] = {
    "2 ms or more to go (Sleep 1)", "under 2 ms to go (Sleep of 820E4D30)", "due, the ready check refused",
    "due and ready", "no time reading"};
constexpr int kBuckets = 10;
constexpr uint64_t kBucketUs[kBuckets - 1] = {100, 500, 1000, 1500, 2000, 3000, 5000, 10000, 20000};
struct TimerClassStats {
  std::atomic<uint64_t> calls{0}, delays{0}, asked_us{0}, delay_us{0}, yields{0}, yield_us{0}, wall_us{0},
      max_wall_us{0}, guest_us{0}, gate_flag{0}, remaining_us_sum{0};
  std::atomic<uint64_t> wall_hist[kBuckets]{};  // each call's host time
  std::atomic<uint64_t> late_hist[kBuckets]{};  // each call with a delay: the delays' host time less the time asked
};
TimerClassStats g_timer[2][kTimerClasses];  // [0] the simulation's thread, [1] every other thread
std::atomic<uint32_t> g_timer_sim_object{0};
std::atomic<int64_t> g_timer_last_report_ns{0};
std::atomic<uint64_t> g_timer_last_guest_ticks{0};

static uint64_t TimerNowNs() {
  return uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(
                      std::chrono::steady_clock::now().time_since_epoch())
                      .count());
}
static int Bucket(uint64_t us) {
  int b = 0;
  while (b < kBuckets - 1 && us >= kBucketUs[b]) ++b;
  return b;
}
static uint64_t GuestU64(uint8_t* base, uint32_t address) {
  return (uint64_t(GuestU32(base, address)) << 32) | GuestU32(base, address + 4);
}
static double GuestF64(uint8_t* base, uint32_t address) {
  const uint64_t bits = GuestU64(base, address);
  double value;
  memcpy(&value, &bits, sizeof(value));
  return value;
}
static std::string Histogram(std::atomic<uint64_t> (&hist)[kBuckets]) {
  std::string out;
  for (int b = 0; b < kBuckets; ++b) {
    const uint64_t n = hist[b].exchange(0, std::memory_order_relaxed);
    out += fmt::format("{}{}{}: {}", b ? ", " : "", b < kBuckets - 1 ? "<" : ">=",
                       b < kBuckets - 1 ? kBucketUs[b] : kBucketUs[kBuckets - 2], n);
  }
  return out;
}

// The step census (declared above the job wait's hook).
struct StepStats {
  std::atomic<uint64_t> steps{0}, step_wall_ns{0}, step_cpu_ns{0}, longest_step_ns{0};
  std::atomic<uint64_t> waits{0}, wait_wall_ns{0}, wait_cpu_ns{0};
};
StepStats g_step;
static uint64_t SelfCpuNs() {
#if REX_PLATFORM_SWITCH
  u64 ticks = 0;
  if (R_FAILED(svcGetInfo(&ticks, InfoType_ThreadTickCount, threadGetCurHandle(), UINT64_MAX))) return 0;
  return armTicksToNs(ticks);
#else
  return 0;  // the PC: not measured
#endif
}
CensusMark CensusBegin() {
  static const bool on = REXCVAR_GET(ncaa14_timer_census);
  CensusMark mark;
  if (!on) return mark;
  mark.on = true;
  mark.wall = TimerNowNs();
  mark.cpu = SelfCpuNs();
  return mark;
}
void CensusEndStep(const CensusMark& mark) {
  const uint64_t wall = TimerNowNs() - mark.wall, cpu = SelfCpuNs() - mark.cpu;
  g_step.steps.fetch_add(1, std::memory_order_relaxed);
  g_step.step_wall_ns.fetch_add(wall, std::memory_order_relaxed);
  g_step.step_cpu_ns.fetch_add(cpu, std::memory_order_relaxed);
  uint64_t longest = g_step.longest_step_ns.load(std::memory_order_relaxed);
  while (wall > longest && !g_step.longest_step_ns.compare_exchange_weak(longest, wall, std::memory_order_relaxed)) {}
}
void CensusEndJobWait(const CensusMark& mark) {
  g_step.waits.fetch_add(1, std::memory_order_relaxed);
  g_step.wait_wall_ns.fetch_add(TimerNowNs() - mark.wall, std::memory_order_relaxed);
  g_step.wait_cpu_ns.fetch_add(SelfCpuNs() - mark.cpu, std::memory_order_relaxed);
}

static void StepCensusReport(double s) {
  auto take = [](std::atomic<uint64_t>& v) { return v.exchange(0, std::memory_order_relaxed); };
  const uint64_t steps = take(g_step.steps), wall = take(g_step.step_wall_ns), cpu = take(g_step.step_cpu_ns),
                 longest = take(g_step.longest_step_ns), waits = take(g_step.waits),
                 wait_wall = take(g_step.wait_wall_ns), wait_cpu = take(g_step.wait_cpu_ns);
  if (steps == 0) return;
  const double n = double(steps);
  REXLOG_INFO("[ncaa14] sim steps (ncaa14_timer_census), {:.1f} s: {} steps ({:.1f}/s), a step {:.2f} ms of host time "
              "and {:.2f} ms of its thread's CPU ({:.0f} % on a core; the longest {:.1f} ms); its job waits {:.1f} a "
              "step, {:.2f} ms of host time and {:.2f} ms of CPU a step (running jobs or spinning); the rest of the "
              "step {:.2f} ms host, {:.2f} ms CPU; off its core in a step {:.2f} ms (in job waits {:.2f})",
              s, steps, n / s, double(wall) / n / 1e6, double(cpu) / n / 1e6, wall ? 100.0 * double(cpu) / double(wall) : 0.0,
              double(longest) / 1e6, double(waits) / n, double(wait_wall) / n / 1e6, double(wait_cpu) / n / 1e6,
              double(wall - std::min(wall, wait_wall)) / n / 1e6, double(cpu - std::min(cpu, wait_cpu)) / n / 1e6,
              double(wall - std::min(wall, cpu)) / n / 1e6, double(wait_wall - std::min(wait_wall, wait_cpu)) / n / 1e6);
}

static void TimerCensusReport(uint8_t* base) {
  const int64_t now = int64_t(TimerNowNs());
  int64_t last = g_timer_last_report_ns.load(std::memory_order_relaxed);
  if (last == 0) {
    if (g_timer_last_report_ns.compare_exchange_strong(last, now))
      g_timer_last_guest_ticks.store(rex::chrono::Clock::QueryGuestTickCount(), std::memory_order_relaxed);
    return;
  }
  if (now - last < 10'000'000'000LL || !g_timer_last_report_ns.compare_exchange_strong(last, now)) return;
  const double s = double(now - last) / 1e9;
  const uint64_t guest_ticks = rex::chrono::Clock::QueryGuestTickCount();
  const uint64_t guest_delta = guest_ticks - g_timer_last_guest_ticks.exchange(guest_ticks, std::memory_order_relaxed);
  const uint64_t freq = rex::chrono::Clock::guest_tick_frequency();
  const double game_scale = GuestF64(base, 0x820E4D38);  // the game's ns a time-base tick
  const uint32_t close_sleep = GuestU32(base, 0x820E4D30);
  const uint32_t loop30 = GuestU32(base, 0x83E48438);
  const uint32_t sim_object = g_timer_sim_object.load(std::memory_order_relaxed);
  REXLOG_INFO("[ncaa14] time base (ncaa14_timer_census), {:.2f} s of host time: guest ticks {} at the port's {} Hz = "
              "{:.4f} s ({:.4f}x real time); the game's factor {:.6f} ns a tick (0x820E4D38; 1e9 / the port's "
              "frequency = {:.6f}), so the game's timers count {:.4f} s; the close-wait Sleep is {} ms "
              "(0x820E4D30); the 30 Hz loop object {:08X} (the sim's timer waits on {:08X}): period {} ns, "
              "debt {} ns, since the last tick {} ns",
              s, guest_delta, freq, freq ? double(guest_delta) / double(freq) : 0.0,
              freq ? double(guest_delta) / double(freq) / s : 0.0, game_scale, freq ? 1e9 / double(freq) : 0.0,
              double(guest_delta) * game_scale / 1e9, close_sleep, loop30, sim_object,
              loop30 ? int64_t(GuestU64(base, loop30 + 64)) : 0, loop30 ? int64_t(GuestU64(base, loop30 + 96)) : 0,
              loop30 ? int64_t(GuestU64(base, loop30 + 88)) : 0);
  StepCensusReport(s);
  for (int who = 0; who < 2; ++who) {
    for (int k = 0; k < kTimerClasses; ++k) {
      TimerClassStats& t = g_timer[who][k];
      const uint64_t calls = t.calls.exchange(0, std::memory_order_relaxed);
      if (calls == 0) {
        for (auto& h : t.wall_hist) h.store(0, std::memory_order_relaxed);
        for (auto& h : t.late_hist) h.store(0, std::memory_order_relaxed);
        continue;
      }
      auto take = [](std::atomic<uint64_t>& v) { return v.exchange(0, std::memory_order_relaxed); };
      const uint64_t delays = take(t.delays), asked = take(t.asked_us), delay = take(t.delay_us),
                     yields = take(t.yields), yield = take(t.yield_us), wall = take(t.wall_us),
                     max_wall = take(t.max_wall_us), guest = take(t.guest_us), gate = take(t.gate_flag),
                     remaining = take(t.remaining_us_sum);
      const std::string wall_hist = Histogram(t.wall_hist);
      const std::string late_hist = Histogram(t.late_hist);
      REXLOG_INFO("[ncaa14] loop timer waits ({}), {:.1f} s, {}: {} calls ({:.1f}/s), {:.1f} ms in them a second "
                  "(mean {:.0f} us, longest {} us; mean time to go {:.0f} us); {} sleeps asked {:.1f} ms in all, "
                  "took {:.1f} ms (late {:.0f} us a sleep); {} yields took {:.1f} ms; guest time over host time "
                  "in them {:.4f}{}; each call's host time (us) {}; each sleeping call's lateness (us) {}",
                  who ? "other threads" : "the simulation's thread", s, kTimerClassNames[k], calls,
                  double(calls) / s, double(wall) / 1000.0 / s, double(wall) / double(calls), max_wall,
                  double(remaining) / double(calls), delays, double(asked) / 1000.0, double(delay) / 1000.0,
                  delays ? (double(delay) - double(asked)) / double(delays) : 0.0, yields, double(yield) / 1000.0,
                  wall ? double(guest) / double(wall) : 0.0,
                  k == kDueRefused ? fmt::format("; the gate's +12 set in {} of them", gate) : std::string(),
                  wall_hist, late_hist);
    }
  }
}

static void TimerCensusAdd(uint8_t* base, uint32_t timer, uint32_t remaining_seq, uint32_t ready_seq,
                           const uint64_t (&before)[4], const uint64_t (&after)[4], int64_t asked_100ns_delta,
                           uint64_t wall_ns, uint64_t guest_ticks) {
  const int who = t_runs_sim_step ? 0 : 1;
  if (who == 0) g_timer_sim_object.store(timer, std::memory_order_relaxed);
  const uint64_t delays = after[0] - before[0], delay_ns = after[1] - before[1];
  const uint64_t yields = after[2] - before[2], yield_ns = after[3] - before[3];
  int k = kNoReading;
  int64_t remaining = 0;
  if (t_timer_remaining_seq != remaining_seq) {
    remaining = t_timer_remaining;
    if (remaining >= 2'000'000) k = kAhead;
    else if (remaining > 0) k = kClose;
    else if (t_ready_seq != ready_seq) k = t_ready_result == 0 ? kDueRefused : kDueReady;
    else k = (delays || yields) ? kDueRefused : kDueReady;
  }
  TimerClassStats& t = g_timer[who][k];
  t.calls.fetch_add(1, std::memory_order_relaxed);
  const uint64_t wall_us = wall_ns / 1000;
  t.wall_us.fetch_add(wall_us, std::memory_order_relaxed);
  uint64_t max = t.max_wall_us.load(std::memory_order_relaxed);
  while (wall_us > max && !t.max_wall_us.compare_exchange_weak(max, wall_us, std::memory_order_relaxed)) {}
  t.wall_hist[Bucket(wall_us)].fetch_add(1, std::memory_order_relaxed);
  if (remaining > 0) t.remaining_us_sum.fetch_add(uint64_t(remaining) / 1000, std::memory_order_relaxed);
  const uint64_t freq = rex::chrono::Clock::guest_tick_frequency();
  if (freq) t.guest_us.fetch_add(guest_ticks * 1'000'000 / freq, std::memory_order_relaxed);
  if (delays) {
    const uint64_t asked_us = uint64_t(asked_100ns_delta > 0 ? asked_100ns_delta : 0) / 10;
    t.delays.fetch_add(delays, std::memory_order_relaxed);
    t.asked_us.fetch_add(asked_us, std::memory_order_relaxed);
    t.delay_us.fetch_add(delay_ns / 1000, std::memory_order_relaxed);
    const int64_t late = int64_t(delay_ns / 1000) - int64_t(asked_us);
    t.late_hist[Bucket(late > 0 ? uint64_t(late) : 0)].fetch_add(1, std::memory_order_relaxed);
  }
  if (yields) {
    t.yields.fetch_add(yields, std::memory_order_relaxed);
    t.yield_us.fetch_add(yield_ns / 1000, std::memory_order_relaxed);
  }
  if (k == kDueRefused && GuestU32(base, 0x83E488EC + 12) != 0) t.gate_flag.fetch_add(1, std::memory_order_relaxed);
}
}  // namespace ncaa14

REX_HOOK_RAW(sub_82AAFC10) {
  __imp__sub_82AAFC10(ctx, base);
  ncaa14::t_timer_remaining = int64_t(ctx.r3.u64);
  ++ncaa14::t_timer_remaining_seq;
}

REX_HOOK_RAW(sub_824F0B48) {
  __imp__sub_824F0B48(ctx, base);
  ncaa14::t_ready_result = int(ctx.r3.u32 & 0xFF);
  ++ncaa14::t_ready_seq;
}

REX_HOOK_RAW(sub_82AB01D8) {
  static const bool on = REXCVAR_GET(ncaa14_timer_census);
  if (!on) {
    __imp__sub_82AB01D8(ctx, base);
    return;
  }
  ncaa14::TimerCensusReport(base);
  const uint32_t timer = ctx.r3.u32;
  uint64_t before[4], after[4];
  int64_t last_asked, asked_before, asked_after;
  RexDelayCensusRead(&before[0], &last_asked, &asked_before, &before[1], &before[2], &before[3]);
  const uint32_t remaining_seq = ncaa14::t_timer_remaining_seq, ready_seq = ncaa14::t_ready_seq;
  const uint64_t guest0 = rex::chrono::Clock::QueryGuestTickCount();
  const uint64_t host0 = ncaa14::TimerNowNs();
  __imp__sub_82AB01D8(ctx, base);
  const uint64_t host1 = ncaa14::TimerNowNs();
  const uint64_t guest1 = rex::chrono::Clock::QueryGuestTickCount();
  RexDelayCensusRead(&after[0], &last_asked, &asked_after, &after[1], &after[2], &after[3]);
  ncaa14::TimerCensusAdd(base, timer, remaining_seq, ready_seq, before, after, asked_after - asked_before,
                         host1 - host0, guest1 - guest0);
}

// ncaa14-nx (2026-12-11, console run 8; docs/findings.md 33): the particle draw's guard. sub_8247F690 (on the main
// loop's thread, from the render step sub_824FF6F8) turns a list of particle record blocks into vertices: the list
// {+4 the block array, +8 the block count}; a block is 256 records of 64 bytes, then at +16384 the first live
// record and at +16388 how many (the allocator sub_82480F18 keeps first + count <= 256; blocks come from the shared
// 16 KB pool, sub_82A113B0). Run 8 crashed twice in it at the start of a game: a block's header held garbage (a
// block already back in the pool and reused, or its pages released), so the record pointer ran past the guest's
// committed memory (0x0300xxxx). The guard checks every block of the list before the draw: its 16 KB and header
// readable, first and count within 0..256; if one is not, that draw is skipped (nothing is drawn for that list in
// that frame; the caller does not use the result) and counted. Valid lists draw as before (pixel-identical).
REXCVAR_DEFINE_BOOL(ncaa14_particle_guard, true, "NCAA14",
                    "Skip a particle draw (sub_8247F690) whose record blocks are not readable or whose headers are out "
                    "of range, instead of crashing; logs each kind once and a count every 10 s");

namespace ncaa14 {
std::atomic<uint64_t> g_particle_draws{0}, g_particle_skipped{0};
std::atomic<uint32_t> g_particle_details{0};
std::atomic<int64_t> g_particle_last_report_ms{0};
std::atomic<uint64_t> g_particle_frees{0}, g_particle_frees_waited{0}, g_particle_draws_busy{0};

static bool GuestReadable(uint32_t low, uint32_t high) {
  auto* memory = REX_KERNEL_MEMORY();
  if (!memory) return false;
  auto* heap = memory->LookupHeap(low);
  if (!heap || memory->LookupHeap(high) != heap) return false;
  return heap->QueryRangeAccess(low, high) != rex::memory::PageAccess::kNoAccess;
}

// 0: the list is fine. Otherwise why not, with the block's index and what was read.
struct ParticleListCheck {
  int why = 0;  // 1 list unreadable, 2 too many blocks, 3 block array unreadable, 4 block unreadable, 5 bad header
  uint32_t count = 0, index = 0, block = 0, first = 0, live = 0;
};

static ParticleListCheck CheckParticleList(uint8_t* base, uint32_t list) {
  ParticleListCheck c;
  if (list == 0 || !GuestReadable(list, list + 11)) return c.why = 1, c;
  const uint32_t array = GuestU32(base, list + 4);
  c.count = GuestU32(base, list + 8);
  if (int32_t(c.count) <= 0) return c;  // the draw does nothing for an empty list
  if (c.count > 4096) return c.why = 2, c;
  if (!GuestReadable(array, array + c.count * 4 - 1)) return c.why = 3, c;
  for (uint32_t i = 0; i < c.count; ++i) {
    c.index = i;
    c.block = GuestU32(base, array + i * 4);
    if (c.block == 0 || c.block > 0xFFFFFFFFu - 16392 || !GuestReadable(c.block, c.block + 16391)) return c.why = 4, c;
    c.first = GuestU32(base, c.block + 16384);
    c.live = GuestU32(base, c.block + 16388);
    if (c.first > 256 || c.live > 256 || c.first + c.live > 256) return c.why = 5, c;
  }
  return c;
}

static void ParticleGuardReport() {
  const int64_t now = std::chrono::duration_cast<std::chrono::milliseconds>(
      std::chrono::steady_clock::now().time_since_epoch()).count();
  int64_t last = g_particle_last_report_ms.load(std::memory_order_relaxed);
  if (last == 0) {
    g_particle_last_report_ms.compare_exchange_strong(last, now);
    return;
  }
  if (now - last < 10000 || !g_particle_last_report_ms.compare_exchange_strong(last, now)) return;
  const uint64_t draws = g_particle_draws.exchange(0, std::memory_order_relaxed);
  const uint64_t skipped = g_particle_skipped.exchange(0, std::memory_order_relaxed);
  const uint64_t busy = g_particle_draws_busy.exchange(0, std::memory_order_relaxed);
  const uint64_t frees = g_particle_frees.exchange(0, std::memory_order_relaxed);
  const uint64_t waited = g_particle_frees_waited.exchange(0, std::memory_order_relaxed);
  if (skipped == 0 && busy == 0 && waited == 0) return;  // a line only when the guard or the lock acted
  REXLOG_WARN("[ncaa14] particle guard (ncaa14_particle_guard), {:.1f} s: {} of {} particle draws skipped (a record "
              "block unreadable or its header out of range), {} not drawn while a free held the lists; {} block "
              "frees, {} of them waited for a draw",
              double(now - last) / 1000.0, skipped, draws, busy, frees, waited);
}
}  // namespace ncaa14

// ncaa14-nx (2026-12-11, console run 8; docs/findings.md 33): the particle lists' lock. A particle list's blocks are
// freed by sub_82A11498 (frees the blocks with no live record, then closes the gaps in the array) and sub_82A0B860
// (frees the last block), from the particle update sub_82489270 (reached through a pointer, on whichever thread runs
// it), and sub_82A0B910 (frees all of a list's blocks: a teardown), while the main loop's render step draws the same
// lists (sub_8247F690). A block freed mid-draw goes back to the game heap and is reused: the draw then reads another
// object's bytes as its header (run 8's two crashes; glitched vertices when the garbage stays in memory). The lock keeps the two apart: the frees take it and wait (a draw never
// waits on the game's threads, so they cannot wait in a circle); the draw waits for it at most 2 ms, and past
// that the list is not drawn in that frame. Recursive, so a free reached from inside a draw on the same thread passes.
// On with ncaa14_particle_guard. Counted in the guard's 10 s line; the first frees say which thread frees.
namespace ncaa14 {
std::recursive_timed_mutex g_particle_lists;
std::atomic<uint32_t> g_particle_free_notes{0};
thread_local bool t_draws_particles = false;  // this thread has run the particle draw (the render step)

static void ParticleFree(PPCContext& ctx, uint8_t* base, const char* what, void (*original)(PPCContext&, uint8_t*)) {
  static const bool on = REXCVAR_GET(ncaa14_particle_guard);
  if (!on) {
    original(ctx, base);
    return;
  }
  const uint32_t list = ctx.r3.u32;
  std::unique_lock<std::recursive_timed_mutex> hold(g_particle_lists, std::try_to_lock);
  if (!hold.owns_lock()) {
    g_particle_frees_waited.fetch_add(1, std::memory_order_relaxed);
    hold.lock();
  }
  g_particle_frees.fetch_add(1, std::memory_order_relaxed);
  if (g_particle_free_notes.fetch_add(1, std::memory_order_relaxed) < 4)
    REXLOG_INFO("[ncaa14] particle guard: {} (list {:08X}) on {} (caller LR {:08X})", what, list,
                t_runs_sim_step ? "the simulation's thread" : t_draws_particles ? "the render's thread" : "another thread",
                uint32_t(ctx.lr));
  original(ctx, base);
}
}  // namespace ncaa14

REX_HOOK_RAW(sub_82A11498) { ncaa14::ParticleFree(ctx, base, "freeing a list's empty blocks", __imp__sub_82A11498); }
REX_HOOK_RAW(sub_82A0B860) { ncaa14::ParticleFree(ctx, base, "freeing a list's last block", __imp__sub_82A0B860); }
REX_HOOK_RAW(sub_82A0B910) { ncaa14::ParticleFree(ctx, base, "freeing all of a list's blocks", __imp__sub_82A0B910); }

REX_HOOK_RAW(sub_8247F690) {
  static const bool on = REXCVAR_GET(ncaa14_particle_guard);
  if (!on) {
    __imp__sub_8247F690(ctx, base);
    return;
  }
  ncaa14::ParticleGuardReport();
  ncaa14::g_particle_draws.fetch_add(1, std::memory_order_relaxed);
  ncaa14::t_draws_particles = true;
  // A free under way: wait for it (frees are short), at most 2 ms; past that this list is not drawn in this frame.
  std::unique_lock<std::recursive_timed_mutex> hold(ncaa14::g_particle_lists, std::chrono::milliseconds(2));
  if (!hold.owns_lock()) {
    ncaa14::g_particle_draws_busy.fetch_add(1, std::memory_order_relaxed);
    return;
  }
  const ncaa14::ParticleListCheck c = ncaa14::CheckParticleList(base, ctx.r4.u32);
  if (c.why == 0) {
    __imp__sub_8247F690(ctx, base);
    return;
  }
  ncaa14::g_particle_skipped.fetch_add(1, std::memory_order_relaxed);
  if (ncaa14::g_particle_details.fetch_add(1, std::memory_order_relaxed) < 12) {
    static const char* const kWhy[] = {"", "the list unreadable", "too many blocks", "the block array unreadable",
                                       "a block unreadable", "a block header out of range"};
    REXLOG_WARN("[ncaa14] particle guard: draw skipped, {} (list {:08X}, {} blocks; block {} at {:08X}: first {} "
                "live {}; caller LR {:08X})",
                kWhy[c.why], ctx.r4.u32, c.count, c.index, c.block, c.first, c.live, uint32_t(ctx.lr));
  }
}
