# Session scripts

The working scripts of the sessions that took ncaa14-nx from the first boot to console runs 12-14, copied here from
a temporary folder on 2026-12-12 so they are not lost. They are as they were used: most have the build machine's
paths written in (`D:/ncaa14/...`, and a temporary folder they import their neighbours from); edit those before use.

The useful ones:

| Script | What |
|---|---|
| `build_switch_pgo_use_j2.bat` | the play builds (PGO use, LTO, copies in place, -j2): `app/out/switch-pgo-use` |
| `build_switch_release_j2.bat` | the release NRO: `app/out/switch-release` |
| `build_switch_pgo_gen_j2.bat`, `build_pgo_gen.bat` | the PGO training build |
| `build_pc_j2.bat`, `build_host_now.bat`, `cfg_host_now.bat` | the PC build and the host code generator |
| `emu_drive.py` | Ryujinx launch, live input (`live_input.txt`), stop and clean-up, used by the drivers below |
| `emu_timed.py` | `python emu_timed.py NAME TOML SECONDS BUILD [START_AT] [MENU_AT]`: START every 3 s, then PLAY NOW -> Exhibition |
| `emu_play.py`, `emu_check.py`, `emu_smoke.py` | screen-classifier drivers for the stock menus |
| `stfs_list.py` | lists the files inside Xbox 360 packages (CON/LIVE): what Revamped's packs hold |
| `stutter_windows.py`, `main_waits.py`, `thread_busy.py`, `thread_cpu.py`, `speed_segments.py` | console log analysis (frame pacing, waits, thread time) |
| `fn_of.py`, `sym.py` | map a crash address to its function with the build's ELF |
| `toml_diff.py` | compare two tomls key by key |
| `rdc_*.py` | RenderDoc capture analysis (PC runs) |
