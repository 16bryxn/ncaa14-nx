# Continuing ncaa14-nx

For anyone who picks this port up: where it stands, how it is built and tested, what is still wrong, and where the
evidence for every decision is. Written 2026-12-12, when development paused after console runs 12-14.

## Where it stands

**Experimental and unfinished.** NCAA Football 14 (Xbox 360, title 454109B6, disc version 0.0.0.2) plays on a real
Switch for hours at a time, stock or with College Football Revamped V21 (its six archives and its 24 uniform packs).
But it is not finished:

- **Occasional crashes and random bugs.** Not often, and a restart of the game fixes them, but they happen.
- **Freezes where the audio keeps playing.** The picture stops while the music or crowd goes on. Not investigated
  yet: no log of one exists (the play builds have logging off). Start here: turn logs on (`log_level = "info"`,
  `log_file_writer = true`), reproduce one, and look at what the main thread and the render thread were doing.
  A freeze with live audio usually means the game's main or render thread is waiting on something that never comes
  (a fence, an event, a lock) while the audio threads keep running.
- **Stutters.** The game holds its 30 fps, with single frames of 60-150 ms now and then. findings.md 36-39 measured
  them: up to 45 % the main thread waiting on a GPU fence held behind a resolve readback (LockResource ->
  BlockOnFence), up to 75 % the main thread not scheduled at all. Not fixed.
- **Three call sites are guarded, not fixed** (`ncaa14_bad_call_skip_lrs` and `ncaa14_null_call_skip_lrs`, findings
  21 and 39): a game call through a destroyed object is skipped where the result is unused. The objects die early
  for a reason not yet found. findings 39 suspects guest memory ordering (the game's lock-free lists published with
  no barrier on an out-of-order ARM core): the guest compare-and-swap is fully ordered again since build 43, and
  runs 12-14 had no crash at those sites.
- **Emulator only:** in Ryujinx, Revamped stops as the first loading screen closes (a whole group of objects freed
  while threads still use them, findings 39 nx83-nx85). The same files run on the console, so it is a timing
  difference, but it means Revamped cannot be tested in the emulator.
- **Not supported:** online play, title updates (the update's default.xexp moves every address).

## What it is

A ReXGlue static recompilation: the game's PowerPC code is translated ahead of time to C++, compiled for the Switch's
ARM cores; Xbox 360 system calls are answered by the SDK (`sdk/`, a ReXGlue/Xenia fork), and Direct3D calls by
Renut, a Direct3D-level renderer on deko3d (`app/src/renut_engine/`). It was cut from renut_nx_ultimate_base
(the README's "the base"), which collects the fixes of the earlier Switch ports.

## Repository map

| Where | What |
|---|---|
| `app/` | the port: CMake project, game layer (`src/ncaa14_keys.cpp`, `src/port_keys.cpp`), Renut, tomls (`ncaa14_switch_defaults.toml` is compiled into the NRO), codegen config (`renut_config.toml`, `renut_manifest.toml`) |
| `app/generated/` | the generated C++ (git-ignored: made from the game) |
| `app/out/<build>/` | build folders (git-ignored): `switch-pgo-use` (the play builds), `switch-release`, `switch-pgo-gen`, PC builds |
| `sdk/` | the ReXGlue SDK fork: kernel, XAM, filesystem, the Switch layer, the function dispatcher (`src/system/function_dispatcher.cpp`, the bad-call guards) |
| `tools/` | codegen, post_codegen and its passes, shader tools, build scripts, release packager (`package_release_ncaa14.py`), emulator runner (`run_ryujinx.ps1`) |
| `tools/session_scripts/` | the last sessions' working scripts (emulator drivers, build wrappers, log analysis); see its README |
| `pgo-inplace/` | the PGO profile (console training run 7) the play builds use |
| `docs/ncaa14-notes.md` | the running record: every build, run and decision, in order |
| `docs/findings.md` | 39 numbered findings: each bug, its evidence, its fix |
| `docs/revamped-plan.md` | how Revamped was integrated |
| `docs/release/` | the release README and INSTALL drafts |
| `docs/building.md` | the base's build guide (written for Beautiful Katamari; the steps are the same, the names differ) |

## Building

You need your own extracted copy of the game (disc 0.0.0.2, default.xex SHA-1
`f2d268ae652c92bb5650a7d9c2d227f325a409c7`). Nothing made from it is committed.

Tools (Windows): Visual Studio Build Tools (CMake, Ninja), LLVM clang (MSYS2 clang64), Python 3, devkitPro
(devkitA64, libnx, deko3d, uam, elf2nro). `tools/pc_env.bat` and `tools/build_switch.bat` name the paths; edit them
for your machine. MSYS2's `usr\bin` has a `cmd` that shadows Windows' cmd.exe: run batch files through
`%SystemRoot%\System32\cmd.exe`.

Order (docs/building.md has the detail):
1. `tools\build_host.bat`: the host code generator (`sdk/out/win-amd64/rexglue.exe`).
2. Code generation: `powershell -ExecutionPolicy Bypass -File tools/codegen.ps1` in `app/`, then
   `python tools/post_codegen.py` **in full** (about 45 min). It has no `--help`: any call is a full run. Never run it
   twice on the same tree (findings 1) and never under a timeout; if stopped, regenerate and run it again in full.
3. The Switch build, through a wrapper that sets the environment (an inline `set` in `cmd /c` fails silently):
   `tools/session_scripts/build_switch_pgo_use_j2.bat` (PGO use, LTO, copies in place: the play builds) or
   `build_switch_release_j2.bat` (the release NRO, no built-in game shaders). Edit the paths inside. A PGO-use build
   takes 60-80 min at `-j2`; LTO needs about 10 GB of RAM.
4. After every Switch build: `check_exc_veneers` must be clean (findings 27, 34; the build log says).

Build 43 (commit 820cd9c6) is the NRO of console runs 12-14.

## Testing

- **Emulator:** Ryujinx (Ryubing with this port's patch, findings 14-15), through `tools/run_ryujinx.ps1`. Menus can
  be driven with `tools/session_scripts/emu_timed.py` (timed button presses) or `emu_play.py` (a screen classifier
  for the stock menus). The CPU sampler / profiler keys stop the game in Ryujinx (findings 38): emulator runs only
  without them. Revamped does not get past the first loading screen there.
- **Console:** handheld, 1785 MHz CPU, started from a Sphaira forwarder (four cores). A console run package is the
  NRO, a toml and a README (`out/console_pkg/runN/`, git-ignored); logs come back from `sdmc:/switch/ncaa14-nx/logs`.
  With logging off, a crash still writes `logs/rex/rex_crash.log` (the last 8 KB of stderr, host and guest
  backtraces); `ncaa14-nx.elf` of the same build maps its addresses.
- **Verification:** every machine copy of a hot function ships only if the guard build saw it match the original
  (findings 29-30, 35). Every guard difference is a real bug until proven otherwise.

## The open work, in the order worth doing

1. The audio-keeps-playing freezes (above): logs from one first.
2. Why objects die while threads still use them (findings 21, 39): the guards hide it.
3. The stutters: the fence waits behind resolve readbacks (findings 36-37: `ncaa14_fence_readbacks_async`).
4. The release (docs/release/): a release build of the current commit (the packager refuses a dirty tree or an NRO
   older than HEAD), the shader tool's full check (601 shader containers) on a stock and on a Revamped game folder
   (whether Revamped needs its own `deko3d_glsl.bin`), an emulator start of the release NRO, then
   `python tools/package_release_ncaa14.py --version X`, which checks for game files and personal details.

## Rules the project kept

- No game data, keys or firmware in the repository, a release or a log: the packager checks names and text.
- Commits under a GitHub noreply address; nothing published before a personal-details check.
- One heavy job at a time (a build, a code generation or an emulator run); builds at `-j2` on a 16 GB machine.
- Pixel-identical to the Xbox 360 by default; anything that changes the picture is a key, off by default.
