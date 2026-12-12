ncaa14-nx: NCAA Football 14 (Xbox 360, title 454109B6) on the Nintendo Switch
==============================================================================

DRAFT (updated 2026-12-12 after console runs 12-14): only the version number is filled in at the release.

A static recompilation of the Xbox 360 game's code to native ARM code for the Switch, with a Direct3D-level renderer
on deko3d (the Switch's own graphics API). It is not an emulator: the game's PowerPC code was translated ahead of
time, and the Xbox 360's system and graphics calls are answered by native code.

You need your own copy of the game (the disc, version 0.0.0.2). This package holds no game files and no game data:
only the recompiled program, its settings and these texts. INSTALL.txt has the steps.

EXPERIMENTAL AND UNFINISHED. Now and then the game crashes or shows a random bug, and it sometimes freezes with the
audio still playing. Restarting the game fixes it. If it happens often, please report it (INSTALL.txt, "Reporting a
problem").

State
-----
- The game plays on a real Switch: handheld, 1785 MHz CPU, four cores through a forwarder. Console runs 12-14
  (2026-12-12) played for hours with no crash; the tester called them "phenomenal".
- Speed: the game's own 30 frames a second in play, with an occasional single-frame hitch in busy moments. The first
  time a stadium, time of day or weather appears, its new shader variants may stutter briefly; they are cached.
- College Football Revamped (V21, the 2022-23 season mod) works: all six of its archives and its 24 uniform packs
  (INSTALL.txt, "College Football Revamped"). You download the mod yourself; nothing of it comes with this package.
- Not supported: online play (no network), title updates.
- Known issues: occasional crashes and random bugs; freezes where the picture stops and the audio goes on; single
  frame stutters in busy moments. A restart fixes the first two.
- Emulators: in Ryujinx the port runs the stock game, but with Revamped it stops as the first loading screen closes
  (an emulator timing difference: the same files run on the console). Play Revamped on a Switch.

Credits
-------
This port stands on the work of many projects and people:

- ReXGlue SDK by Tom Clay, with portions from Xenia (Ben Vanik and the Xenia contributors): the recompiler and the
  Xbox 360 runtime. BSD-3-Clause.
- reNut by masterspike52: the Direct3D-level renderer this port's renderer comes from (its author permits its reuse in
  these ports).
- XenosRecomp by hedge-dev and contributors: the Xbox 360 shader translator. MIT.
- renut_nx_ultimate_base, banjo-nx (Banjo-Kazooie: Nuts & Bolts), katamari-nx, sa2-nx, futari-nx and the other Switch
  ports by ChanseyIsTheBest: the base this port was cut from, with the fixes and optimisations collected from every
  port before it (docs/ultimate-fixes.md in the source credits each one and its port).
- nfsmw-nx by StevensND: the Switch layer of the SDK, the profiling and PGO method. NFSMW Recompiled by
  madelrandel-blip: the recompilation project these ports started from. masseffect-nx by NebadasSwifty: the app's
  structure.
- NetherSX2_nx by NaGaa95: the four-core layout (MIT).
- Ridge Racer 6's, Sonic & All-Stars Racing Transformed's, Blur's, Sleeping Dogs', Devil May Cry's, Gears', Project
  Gotham Racing 3's and the other ports whose fixes the base carries (THIRD_PARTY_NOTICES.md lists them).
- NCAAFootball14Recomp: a reference for the 0.0.0.2 image.
- College Football Revamped by the CFBR team (github.com/cfbrevamped): the mod the port was tested with. Not
  included: get it from them.
- plume (MIT), uam (zlib, MIT, MPL-2.0), deko3d and libnx (switchbrew, devkitPro: zlib, ISC), devkitA64, Dear ImGui
  (MIT), LZ4 (BSD-2-Clause), ZXC (BSD-3-Clause), FFmpeg and libmspack (LGPL-2.1), fmt and spdlog (MIT), xxHash
  (BSD-2-Clause), toml++ (MIT), glslang, SPIRV-Tools and the other libraries listed with their licences in
  THIRD_PARTY_NOTICES.md.

Licence
-------
The port's own code is GPL-3.0 (LICENSE); the SDK's Switch layer is BSD-3-Clause and the shader translator's changes
MIT, as their folders say. The source of this exact build is published with it (source_<commit>.tgz). FFmpeg and
libmspack are LGPL: the source and docs/building.md have everything needed to rebuild and relink the NRO with a
modified version of either.

NCAA Football 14 is a trademark of Electronic Arts; NCAA is a trademark of the National Collegiate Athletic
Association. Nintendo Switch is a trademark of Nintendo; Xbox 360 a trademark of Microsoft. This project is not
affiliated with or endorsed by any of them, and it does not include or distribute any of the game's files.
