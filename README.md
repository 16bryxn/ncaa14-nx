<h1 align=center>ncaa14-nx</h1>

<p align=center>NCAA Football 14 (Xbox 360) on the Nintendo Switch: a static recompilation with a Direct3D-level renderer on deko3d.</p>

> [!WARNING]
> **Experimental and unfinished.** The game plays on a real Switch for hours at a time, stock or with College Football
> Revamped, but now and then it crashes or shows a random bug, and it sometimes freezes with the audio still playing.
> Restarting the game fixes it. See "Known issues" below and [docs/CONTINUING.md](docs/CONTINUING.md).

The game's PowerPC code is translated ahead of time to native ARM code (ReXGlue); the Xbox 360's system calls are
answered by the SDK, and its Direct3D calls by Renut, a renderer on deko3d. It is not an emulator. It was cut from
renut_nx_ultimate_base, which collects the fixes of the earlier Switch ports of Xbox 360 games.

You need your own copy of the game (the disc, version 0.0.0.2). This repository holds no game files and no code
generated from a game.

## State

- **Plays on the console:** handheld, 1785 MHz CPU, four cores through a Sphaira forwarder. Console runs 12-14
  (2026-12-12): hours of play, exhibition and beyond.
- **Speed:** the game's own 30 frames a second, with an occasional single-frame hitch; new shader variants stutter
  briefly the first time they appear, then are cached.
- **College Football Revamped V21 works:** its six archives and its 24 uniform packs, installed as on the Xbox 360
  (the archives in `game_root/`, the packs in `dlc/`). Get the mod from the CFBR team; it is not included.
- **Not supported:** online play, title updates.

## Known issues

- Occasional crashes and random bugs; a restart fixes them.
- Freezes where the picture stops and the audio goes on. Not investigated yet (no log of one).
- Single-frame stutters in busy moments (the main thread waiting on GPU fences behind readbacks, findings 36-39).
- Three game call sites go through objects that were already destroyed; the port skips those calls
  (`ncaa14_bad_call_skip_lrs`), which hides a cause not yet found.
- In the Ryujinx emulator, Revamped stops as the first loading screen closes (a timing difference: the same files
  run on the console).

## Installing

[docs/release/INSTALL.txt](docs/release/INSTALL.txt): the SD card layout, making the shaders from your own game on a
PC, the forwarder, Revamped. No release has been published yet.

## Building and continuing it

[docs/CONTINUING.md](docs/CONTINUING.md) is the place to start: the repository map, the build order, how it was
tested, the open work in order, and where the evidence is. [docs/ncaa14-notes.md](docs/ncaa14-notes.md) is the full
running record and [docs/findings.md](docs/findings.md) the 39 findings (each bug, its evidence and its fix).
[docs/building.md](docs/building.md) is the base's build guide, written for Beautiful Katamari: the steps are the same.

## Documentation

| Page | What it is |
| --- | --- |
| [docs/CONTINUING.md](docs/CONTINUING.md) | **This port:** where it stands, building, testing, the open work |
| [docs/ncaa14-notes.md](docs/ncaa14-notes.md) | **This port:** the running record of every build, run and decision |
| [docs/findings.md](docs/findings.md) | **This port:** the 39 findings |
| [docs/revamped-plan.md](docs/revamped-plan.md) | **This port:** College Football Revamped |
| [docs/release/](docs/release/) | **This port:** the release README and INSTALL drafts |
| [docs/README.md](docs/README.md) | The index: where to start for each task, and what each page is |
| [docs/building.md](docs/building.md) | Building, code generation, the shaders, the Switch builds, PGO, the installer, tests |
| [docs/porting-a-360-game-prompt.md](docs/porting-a-360-game-prompt.md) | Starting a new port from the base: the order of work and the rules |
| [docs/ultimate-fixes.md](docs/ultimate-fixes.md) | Every fix the base took, with its source, evidence, tests and switch |
| [docs/changelog.md](docs/changelog.md) | One line per port |
| [docs/off-by-default.md](docs/off-by-default.md) | The switches that are off by default, and why |
| [docs/optimising-functions.md](docs/optimising-functions.md) | The hot-function method: machine copies and hand-written natives (Katamari's numbers) |
| [docs/hand-and-machine-optimising-guide.md](docs/hand-and-machine-optimising-guide.md) | sasrt-nx's guide to the same, with its later tools |
| [docs/sasrt-batch-cc2.md](docs/sasrt-batch-cc2.md) | The machine copies' register liveness and stack forwarding, and the calling-convention traps |
| [docs/xdk-notes.md](docs/xdk-notes.md) | What ports at later XDKs met |
| [docs/katamari-notes.md](docs/katamari-notes.md), [docs/codegen-crash-fixes.md](docs/codegen-crash-fixes.md) | katamari-nx's notes and crash fixes: the worked example |
| [renut-nx's docs](https://github.com/ChanseyIsTheBest/renut-nx/tree/master/docs) | The method docs the base was built on: the renderer guide, the enhancements reference, deko3d, PGO and LTO |

## Credits

- **ChanseyIsTheBest** — the ports and renut_nx_ultimate_base, which this port was cut from.
- **NCAAFootball14Recomp** — a reference for the 0.0.0.2 image.
- **College Football Revamped** (the CFBR team, github.com/cfbrevamped) — the mod this port was tested with (not included).
- **NetherSX2_nx** by NaGaa95 — the four-core layout (MIT).
- **[Tom Clay](https://github.com/rexglue/rexglue-sdk)** — the ReXGlue SDK, built on the work of the
  **[Xenia](https://xenia.jp)** team.
- **reNut and [masterspike52](https://github.com/masterspike52/reNut)** — reNut's Direct3D-level renderer (reused with its
  author's permission); reNut's own contributors are credited in [app/README.md](app/README.md).
- **[StevensND](https://github.com/StevensND/nfsmw-nx)** — nfsmw-nx: the Switch layer of the SDK and much of the method.
- **[nebadasSwifty](https://github.com/nebadasSwifty/masseffect-nx)** — masseffect-nx.
- **[hedge-dev](https://github.com/hedge-dev/XenosRecomp)** — XenosRecomp, the Xenos shader translator.
- **[plume](https://github.com/renderbag/plume)** (from UnleashedRecomp), **[deko3d](https://github.com/devkitPro/deko3d)**
  and **[uam](https://github.com/devkitPro/uam)** by fincs, with SwitchWakerHD's uam patches.
- **[devkitPro](https://devkitpro.org) and [switchbrew](https://github.com/switchbrew/libnx)** — devkitA64 and libnx.
- **[KhronosGroup](https://github.com/KhronosGroup/SPIRV-Cross)** — SPIRV-Cross.
- The ports whose fixes are here: [renut-nx](https://github.com/ChanseyIsTheBest/renut-nx),
  [katamari-nx](https://github.com/ChanseyIsTheBest/katamari-nx), [kameo-nx](https://github.com/ChanseyIsTheBest/kameo-nx),
  [bangaio-nx](https://github.com/ChanseyIsTheBest/bangaio-nx), [pacman-nx](https://github.com/ChanseyIsTheBest/pacman-nx),
  [keflings-nx](https://github.com/ChanseyIsTheBest/keflings-nx), [sa2-nx](https://github.com/ChanseyIsTheBest/sa2-nx),
  [futari-nx](https://github.com/ChanseyIsTheBest/futari-nx),
  [feedingfrenzy-nx](https://github.com/ChanseyIsTheBest/feedingfrenzy-nx), the Halo 3, Viva Piñata, Ridge Racer 6, Sonic &
  All-Stars Racing Transformed, Blur and Feeding Frenzy 2 ports, [dishonored-nx](https://github.com/cznn999/dishonored-nx)
  (cznn999), mk9-nx (Thorhax), ds3-nx (VasilkovND) and LostOdysseyRecomp.
- The other libraries listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Legal

No affiliation with Microsoft, Nintendo, Electronic Arts or the NCAA. NCAA Football 14 is a trademark of Electronic
Arts; NCAA is a trademark of the National Collegiate Athletic Association. This repository contains no game files and no code
generated from a game. Users must provide their own legally obtained copy, and everything made from it (`app/generated/`,
the shaders) is made on their own computer. Running homebrew requires custom firmware, which violates Nintendo's ToS and can
get a console banned — your call.

Source code is provided under the GPL-3.0 License (see [LICENSE](LICENSE)), like the ports it builds on. The SDK keeps its
BSD-3-Clause license (see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
