# NCAA Football 14 port (ncaa14-nx): notes

The port's running record: what is done, what is broken, the next step and the disk total, so a later session can
start from this page alone. Game-specific fixes are recorded here with their evidence.

## Decisions (2026-12-07, made without asking, as the session prompt said)

| What | Decision | Why |
|---|---|---|
| Stop time | 07:00 on 2026-12-08 | The session started at 06:37 on 2026-12-07; "until 7:00 am" for an overnight session can only mean the next morning |
| Port folder | `D:\ncaa14\ncaa14-nx`, a new git repo from the base's tracked files (renut_nx_ultimate_base 5b725ac4, "Port 590"), not its history | the prompt |
| Commit identity | `ncaa14-nx <ncaa14-nx@users.noreply.github.com>`, repo-local | The prompt asks for the user's GitHub noreply address, which this machine does not have (no `gh`, the global git email is a personal one, which must not go in commits). Before any push, set the real noreply and re-author: `git rebase --root --exec "git commit --amend --no-edit --reset-author"` |
| Line endings | `core.autocrlf false`, `core.safecrlf false` (repo-local; the user's instruction, 2026-12-07) | The base's working tree is the form its build uses (16,907 CRLF files, 5,352 LF, all equal to the base's blobs except 124 VS project files the CMake build never reads). The first commit ran under the global `autocrlf=true` and stored 16,510 CRLF files as LF; the second commit stores every file as it is on disk |
| Title update / DLC | none | the prompt: the update (default.xexp) moves every address; NCAAFootball14Recomp and College Football Revamped target 0.0.0.2 |
| Ryujinx data | `D:\ncaa14\ryu-data\ncaa14` used directly | the prompt's machine section (overrides "make it from katamari's") |

## The game (2026-12-07)

- `D:\ncaa14\game\default.xex`: 31,870,976 bytes, SHA-1 `f2d268ae652c92bb5650a7d9c2d227f325a409c7` (checked), title
  **454109B6** (alternate 454109B8), media 25ACE521, version 0.0.0.2, disc 1/1; PE name `ncaa.exe`; base
  `0x82000000`, entry `0x824B5F90`, image size `0x01F90000` (33 MB); encryption 1, compression 1.
- XDK: **2.0.21250** (XAPILIB 2.0.21250.6, XBOXKRNL, XAUDIO2, XAPOBA, XMP, XMCORE, XHV2, XGRAPHC, D3DX9, XPARTY, XCAM,
  NUISP, NUIAUD, XNET, XONLINE at 21250.0), **D3D9LTCG** (Direct3D linked with link-time code generation: constant
  arguments dropped, docs/xdk-notes.md), LIBCMT 2.0.11886, compiler C1/C2 16.0.11886, LINK 10.0.11886. Imports:
  xam.xex 284 records, xboxkrnl.exe 427 (version 2.0.21250.0, min 2.0.16202.0).
  The nearest XDK in xdk-notes.md is 2.0.20871 (asura-nx, also LTCG). Pac-Man CE DX's title update is 2.0.21250 too
  (pacman-nx).
- Files: `data/` (941 MB, one folder `xenon`), `qkl_*.AST` archives (boot 75 MB, cache 448 MB, fe2ig 3.4 GB,
  interface 322 MB, misc 225 MB, stream 1.4 GB), `nuisp1033`, `nxeart`, `$SystemUpdate`. 6.7 GB in all.

## Toolchain check (2026-12-07, before step 1)

Every path in `tools\pc_env.bat` and `tools\build_switch.bat` exists: VS 18 Build Tools (vcvars64, the bundled CMake and
Ninja), `C:\Python314`, `C:\devkitPro\msys2\clang64` (clang **23.1.6**; the base was built with clang 22), devkitA64
(GCC 16.1.0), libnx, deko3d (`C:\devkitPro\libnx\lib\libdeko3d.a`, its usual place), elf2nro, uam. The Mesa/NVK SDK
that `build_switch.bat` names is not there: this port is deko3d only (NVK not linked), as the prompt asks.

Note: MSYS2's `usr\bin` is on PATH and has a `cmd` that shadows Windows' cmd.exe in PowerShell: run batch files
through `$env:SystemRoot\System32\cmd.exe`.

## Disk

| When | D:\ncaa14 total |
|---|---|
| 2026-12-07 06:40, start | 16.7 GB of 200 GB |

## Progress log

- 2026-12-07 15:30: the PC restarted during the session. Nothing was half-done: the host rexglue.exe build had linked
  (791/791, `sdk/out/win-amd64/rexglue.exe`, 07:00), the repo had only the new untracked game-layer files.
- 2026-12-07 16:00: step 1, Katamari's pieces out, NCAA's game layer in (commit "Step 1: NCAA Football 14's game
  layer in place of Beautiful Katamari's"). See "Katamari's pieces" and "Code generation".

## Katamari's pieces (2026-12-07)

Removed: `src/cpu/katamari_stage_diag.cpp`, `src/cpu/katamari_wmv_ffmpeg.cpp` (its WMV hook at Katamari's addresses),
`app/katamari_switch*.toml`, `tools/make_katamari_tomls.py`, `dist/switch/katamari-nx/`, `pgo/`, `pgo-inplace/`,
`tools/switch/icon/katamari_icon.jpg`, Katamari's 18 hand-written natives (`cpu/hot/banjo_hand_natives.h`, their
`katamari_hand_*` keys in `cpu/banjo_hot_guest.cpp`), the hot lists (`cpu/hot/hand.txt`, `localized.txt`,
`localized_bulk.txt`, `app/indirect_promotions.txt`: headers only), the DLC pack list (`katamari_dlc_unlock_packs`,
dmc_devil-nx's title gate) in `renut_engine/dlc_install.cpp` (the installer itself stays, game-agnostic).

Kept under new names: `src/katamari_keys.cpp` -> `src/port_keys.cpp` (the keys of base files not built here, the frame
cap: the kept files read them; categories "Port/..."); `KATAMARI_BUILTIN_CONFIG` -> `NCAA14_BUILTIN_CONFIG`
(`src/ncaa14_builtin_config.h.in`, `app/ncaa14_switch_defaults.toml` + `app/ncaa14_switch.toml`, the player's
`ncaa14.toml`; the two tomls are written at the Switch step); `tools/make_ncaa14_tomls.py` (its `apply()` for
make_emu_toml.py / make_test_toml.py; the package's tomls later). Game menu: the MSAA default is off (Katamari had 4x).

Added: `src/ncaa14_keys.cpp` (the starter kit's: holds loading -> pregame until the in-game services request drained).
CMake: `RENUT_GAME_NAME "NCAA Football 14"`, `REX_SWITCH_FALLBACK_EXE "/switch/ncaa14-nx/ncaa14-nx.nro"`, NRO author
"ncaa14-nx", version 0.1.0, icon `tools/switch/icon/ncaa14_icon.jpg` when there is one (none yet: devkitPro's default).

Scripts: `tools/build_host.bat` / `cfg_host.bat` pointed at the port's own `sdk` and `out/host` (they named "D:/Banjo
kazooie port/..."); the job counts capped at 4 (`build_pc.bat` was -j 14, `build_host*.bat` -j 14, `build_switch.bat`
and `build_switch_release.bat` JOBS=10; `JOBS` env overrides). The Ryujinx / RenderDoc scripts are repointed when
first used.

Data addresses in `renut_engine/gpu/d3d/hooks/resource.cpp`: `kGameNoLargePagesVa` = 0x83EE0AB0 (NCAA's XPhysicalAlloc
sub_83081BA0: `lis r11,0x83EE; lwz r11,2736(r11); cmpwi cr6,r11,0; beq; rlwinm r5,r5,0,3,1`, then the
MmAllocatePhysicalMemoryEx import at 0x83DB0F00; XPhysicalFree sub_83081C28). `kHiZOwnerVa` waits for NCAA's
CreateSurface / D3DResource_Destroy (the D3D hook remap); `kFormatTable` (0x820FA9D0, Katamari's GPU format table) too.
Both are read only by Renut's hooks, which are not registered for the first boot.

## Code generation (2026-12-07)

- Config: `app/renut_config.toml` (the five NCAA lists, the base's no-audit keys, the diet keys off until audited).
  setjmp 0x839D95C0 / longjmp 0x839D9190 by shape (28 / 112 bl callers).
- The vtable list's 0x830005DC is a zero padding word ("not in any code region"): removed from the port's copy.
- Scratch codegen out/cg1 (the five lists, empty overrides), exit 0 in 63 s: REX_CODE_BASE 0x82440000, size
  0x1971BFC; 138,255 functions registered, 87,523 .pdata functions; .text 0x82440000-0x83DB1BFC, .data
  0x83DC0000-0x83F684B0. "bdz at 82CBD404 branches outside function to 82CBD7FC": benign (a ctr loop's exit into
  sub_82CBD7FC, a declared branch target: a tail call). sub_83BF1F30 is 2,364,912 bytes of C++ (its .pdata: 0x10174
  bytes, an 11,040-byte frame), in its own renut_recomp file: watch its compile memory.
- built_ptr_scan: 10 callbacks built in code, all real (listings in overrides.toml with their evidence).
- switch_check: truncated 0, wrong targets 0, missed 0, odd 0; NCAAFootball14Recomp's two staged switch tables
  (0x827E395C on r11, 19 cases; 0x82689F88 on r5, 46 cases) are generated correctly without its list, so
  ncaa14_switch_tables.toml is not used.
- Side effects of a codegen (the base SDK's): it writes `D:\ncaa14\cache\vfs_index_game.bin` and
  `D:\ncaa14\game\achievements\names.toml`. Left in place (not deleted: outside the port's folders).
- Game files: BGFA (EA BIG) archives `qkl_*.AST` (6 files, 6,139 MB), SBKS speech sample banks
  (`data/xenon/speech/{TV,PA,PCHAT}/samplebanks_dat.sbs`, 986 MB), PIRS packages in `$SystemUpdate` (3, 13 MB),
  an XMNP manifest, default.xex.
