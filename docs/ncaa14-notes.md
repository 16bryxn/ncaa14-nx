# NCAA Football 14 port (ncaa14-nx): notes

The port's running record: what is done, what is broken, the next step and the disk total, so a later session can
start from this page alone. Game-specific fixes are recorded here with their evidence.

## Decisions (2026-12-07, made without asking, as the session prompt said)

| What | Decision | Why |
|---|---|---|
| Stop time | 07:00 on 2026-12-08 | The session started at 06:37 on 2026-12-07; "until 7:00 am" for an overnight session can only mean the next morning |
| Port folder | `D:\ncaa14\ncaa14-nx`, a new git repo from the base's tracked files (renut_nx_ultimate_base 5b725ac4, "Port 590"), not its history | the prompt |
| Commit identity | `16bryxn <179869508+16bryxn@users.noreply.github.com>` (the user, 2026-12-12; until then the placeholder `ncaa14-nx <ncaa14-nx@users.noreply.github.com>`) | The user's GitHub noreply address. The 79 earlier commits were re-authored with `git filter-branch --env-filter` (names and emails only: dates, messages and trees unchanged; backup bundle out/git_backup_before_reauthor.bundle) |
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
| 2026-12-07 15:40, before the real codegen | 18.1 GB |
| 2026-12-07 16:50, before the first PC build (Renut off) | 18.7 GB |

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

### The real codegen (2026-12-07 15:45)

- `tools/codegen.ps1` in app/: exit 0, 51 s, 833 files (the same two notes as the scratch run). `post_codegen.py` in
  full: exit 0, about 45 min, 847 generated files, no error. Then `built_ptr_scan.py`: 0 candidates (138,263
  functions registered); `hook_bypass_check.py`: 364 hooked addresses, 0 bypassed; `direct_calls.py --check`: 0
  still convertible.
- `hook_collisions.py --only-starts`: 17 hooks at a function start of this game: the 5 of ncaa14_keys.cpp (meant) and
  12 of Renut's (BANJO_RENUT_HOOK / _UNHOOKED_ at Katamari addresses: registered nothing until the remap; with
  `BANJO_RENUT_RENDERER` OFF not compiled at all). `me/me_ring_wait.cpp`'s N&B hook is under
  `KATAMARI_BANJO_ADDRESS_HOOKS` (0).

### Calling-convention censuses (step 2, 2026-12-07)

- `cc_entry_census.py`: 617 functions read a vector register on entry (v64-v127 in ctx by design; v1 the argument).
  Pointer-reached functions reading v0 / v32-v63 on entry: ONE, sub_82482098 (v61, v62, v63). Read by hand: with
  `r4 >= *(r3+280)` it takes `bge 0x82482100` past its `lvx128 v61,r0,r8` and stores v61 into the object
  (`stvx128 v61,r10,r9`); on the Xbox 360 that path stores whatever the caller left in the volatile v61 as well
  (the out-of-range index path), and v62's lanes are all rewritten by four `vrlimi128` before use. Value-independent:
  the default (SASRT_REG_LIVENESS_EXIT_ABI on) stays.
- `cc_exit_census.py`: 66 of 104,881 indirect call sites. Located with a scratch copy of the census
  (`out/renut_map/tools/cc_exit_where.py`): 57 are reads by `nand`, `vslo128` and `vrfip128`, which the census's
  defuse does not know (it answers "every register"); with their real operands none reads an EXIT_DEAD register. The
  other 9 are the debug trap `twi 31,r0,22` (Katamari's 6 were the same). All value-independent: no generator change.
  (reg_liveness itself takes an unknown form as reading everything, the safe direction.)

## Renut's renderer at NCAA's addresses (2026-12-07, prepared during the first PC build)

Read-only tools in `out/renut_map/tools/` (git-ignored, the listing is the game's): `nc.py` (callers / callees /
summary over the codegen listing), `peek.py`, `grepfn.py`, `devfields.py`, `disphist.py` (device displacements by
offset: op kinds and functions), `getter_offsets.py`. The D3D library is 0x82440000-0x824B3000 (XDK 2.0.21250, LTCG:
many calls inlined; the draws are LTCG clones over one inlined dirty-state flush).

Hooks: `tools/renut_hook_map_ncaa14.txt` (82 hand entries, Katamari sub -> NCAA sub, each from NCAA's code: callers,
shape, the device fields it touches) and `tools/renut_state_map_ncaa14.txt` (222 render / sampler state setters, from
InitializeApiState's two tables at 0x83E46C20 / 0x83E470E0). `tools/renut_hook_remap_ncaa14.py` rewrites the
BANJO_RENUT_* lines (dry run: 78 hand, 222 state, 68 left unhooked: Katamari-only addresses, the functions LTCG
inlined in NCAA (Present in sub_8244BD98, BeginRingBig / BeginRingManual, CBlocker_Check), pure layout helpers
(LevelLayout, FindTextureSize, GetMaxMipLevels, ...: the native code computes the same), the getters and the
Katamari widescreen / photo hooks). Widescreen.cpp's and photo_capture.cpp's data addresses are Katamari's but only
their (now unhooked) hooks read them.

Device layout: `out/renut_map/ncaa_device_offsets.txt` (Katamari -> NCAA, with the instruction each value was read
from). NCAA's public part is N&B's (0x2B00, MaxAnisotropy 0x2A70 / ZFilter 0x2A8A as d3d.h's struct already has
them); the private part moves by region: 0x2A80-0x2ABF +0x80, the private render state field by field (declaration
0x2FD0, StreamDeclStrides 0x2FE8 from SetStreamSource's `lbz 12264(r11)`, BlendState 0x2FF8 ... HighPrecisionBlend
0x3078), 0x2F93-0x33A3 +0x180 (own declaration 0x3118, tiling and clear values: BeginTiling 824B1FB0 stores TileCount
13124, Flags 13564, the clear colour / Z / stencil 13568 / 13584 / 13588), 0x3474 +0x1A0, 0x34A4-0x3A87 +0x1AC
(Swap's `addi r10,r31,14044`, the gamma ramp `addi 15408` in SetGammaRamp), 0x4098-0x4143 +0x1B0, 0x5404-0x543F
+0x1B4, then the tail (0x5CF0, 0x5F2C / 0x5F30 / 0x5F48); the device 0x6080 bytes. The snapshot ends at 0x3320 (32
bytes in its last chunk: TakeLastChunk's case). `tools/renut_device_remap_ncaa14.py` makes the 172 line edits
(dry run clean); kStateTagChunks keeps 17 chunks (0x2780+0x300, 0x2FA0+0xE8); queued.cpp's private unread range is
SA2's 10880-12224 (SA2's declaration is NCAA's 12240).

Risks to check in the first Renut boot: CreateDevice's flag bits (NCAA's type-2 path sets 0x20 in Flags1 at 11069
like Katamari's; the native CreateDevice follows Katamari's), CubeTexture_LockRect's face (r4) which the `_unused`
lock forms ignore, the second Surface_UnlockRect copy 824A1018 (not hooked), and the draw clones the hand map does not
name (824A2038, 824A6108, 824A6CF8, 82471718, 82472200: the clear quad), which run the original code.

Found after the dry runs (2026-12-07 17:30-17:50), applied with the remap:
- NCAA records and replays command buffers (Katamari never did: its three hooks were unhooked). BeginCommandBuffer
  824A5B98 (the game's sub_836BC1C8), EndCommandBuffer 824A6108 (sub_836B3220), RunCommandBuffer 82471718 (the engine's
  sub_824679E8: RunCommandBuffer(obj->device, buffer, 0); a type-10 buffer goes on to 824A6CF8). Begin is the form
  before title update 3: seven arguments (dev, buffer, flags, inherit tags, persist tags r7, rects r8, count r9), the
  persist tags (when given) copied to the buffer's +0x40 instead of the inherit copy: a wrapper,
  `D3DDevice_BeginCommandBuffer_persist_hook`. SetCommandBufferPredication is not in the image.
- BeginIndexedVertices is 824A2038 (sets the stream 0 stride from r9 / 4 at +12904, INDEX32 from r8 bit 2, the
  VerticesRingEnd 13844..13856 stores): the base's raw `sub_BeginIndexedVertices` handler binds there. Its caller
  8248B5E0 is reached by pointer.
- InsertCallback has no function of its own (the ring helper 82443898's callers are all hooked or replaced), nor
  CBlocker_Check. The draw-flush clones are all covered: 82472200 is ClearF's (hooked) quad.
- CreateDevice's no-hardware path (type 2) sets Flags1 0x20 (writes nowhere) where the native code sets 0x02 (immediate
  fences); NCAA's one CreateDevice caller makes the title device, so the difference matters only to a recording device.
- Input: XamInputGetState's one wrapper 83080088 <- 836527C8 <- 83653488 <- 826D7800 (by pointer) / 82A36130. Which
  thread reads it against the one that swaps is for the first Renut run (banjo_late_input delays the first read after
  each Swap on whatever thread it is).

## Shader containers (step 3's census, 2026-12-07)

`tools/ncaa14_shader_scan.py`: the image has none; the archives (BGFA1.05) keep their entries as whole zlib streams
(EA's zlib 1.2.5.f-ea), often a BGFA archive again: every zlib stream inflated and scanned, to 4 levels, unaligned.
qkl_boot.AST holds them (264 vertex + 389 pixel containers, 587 distinct); qkl_misc.AST 15 more copies; qkl_fe2ig
(3.4 GB, 10 GiB inflated) and qkl_interface none. zlib streams cover 66-99 % of each archive; the rest is scanned as it
is (raw entries; another compression, the image names "lzx" and "chunkref", would be missed: the runs' shader_capture
folders, added with renut_shader_dump.py --dumps, catch what is). Written to out/renut_shader_dump (git-ignored: game
data), which the PC Renut build compiles.

### The remap applied (2026-12-07 17:55)

- `renut_hook_remap_ncaa14.py`: 82 hand + 222 state hooks, 65 left unhooked; reruns are no-ops now (a remapped line
  names its Katamari function in its tag, which a rerun reads back). `renut_device_remap_ncaa14.py`: 172 lines.
  BeginIndexedVertices bound by hand (draw.cpp, `BANJO_RENUT_HOOK_RAW(sub_824A2038)`), the persist-tags Begin wrapper
  in device.cpp.
- glslangValidator (`tools/build_glslang.bat`, now -j 4): the first build stopped at the EDRAM shaders without it.
- Argument registers (`tools/ncaa14_hook_arg_reads.py`, the base's arg_regs_compare.py needs Katamari's generated tree,
  which the base does not ship): 11 flagged, all read by hand and fine. SetStreamSource reads r8 and SetTexture r6 past
  their parameters: LTCG passes the dirty mask the caller computed (`or r11,r11,r8` into m_Pending), which the native
  setters compute themselves. ClearF, SetPWLGamma, Lock2DSurface pass their other arguments on untouched (the scan
  stops at the first branch); Lock3DSurface does not read r7 (flags) but its wrapper 824A0C30 passes it; UnlockResource
  reads r5 after a branch; the float SetViewport reads f1-f6 (`fmr`, which the scan does not decode); Resolve,
  SubresourceLayout and SetTextureHeader take stack arguments.
- hook_bypass_check before post_codegen: the new hooks' direct `__imp__` calls (InitializeApiState, the command buffers,
  tiling, ...), as expected: post_codegen in full again.
- DXC (Renut's XenosRecomp links dxcompiler): the repo's `app/thirdparty/reblue-XenosRecomp/thirdparty/dxc-bin` has
  only the headers (its .gitignore keeps `bin/` and `x64/` out). Fetched as the session prompt allows: Microsoft's
  release v1.10.2611 (`dxc_2026_11_26.zip`, 32,522,444 bytes) into `D:\ncaa14\ref\dxc_2026_11_26`, the DLLs and dxc.exe
  Authenticode-signed by Microsoft Corporation (checked); its `bin/x64` and `lib/x64` copied into dxc-bin (ignored by
  git, so a fresh clone needs the same copy).

### First PC runs and the boot crash (2026-12-07 18:30-19:30)

- Link fixes: two Renut imports still named Katamari functions (`GuestGetCurrentThreadId` is NCAA's 82449E48,
  `GameXMemFree` 82493620); the queued backend's delta read set is 38 chunks; a stray brace in banjo_hand_natives.h.
- Runs (out/pc_runs/boot1_xenos, boot2_emulated, boot3_emulated): both renderers stopped about 6 s in with a call to
  guest 0 at lr 836499D0. Diagnostic raw hooks on 83649FF8 / 83649968 (removed again) showed the pool constructor
  83649FF8 -> 83649F00 returning 1 instead of the object, and 82C2BF10 then refilling "object 1".
- Cause, a post-codegen bug: the generated 83649F00 had `REX_DEAD_DEF(r3, ctx.r3.u64 = ctx.r31.u64)` before its
  restgprlr tail. post_codegen.py ran twice on this tree (before and after the remap), and it never took
  tools/tail_calls.py's `REX_MUSTTAIL return sub_X(ctx, base);` (its last step) back out, so the second run's analyses
  read every one of the 12,029 as a call falling through to the next label. 83649FF8 is `beq; b 0x83649F00;
  loc: li r3,0; blr`, so 83649F00's LiveOut lost r3. Fixed: `tail_calls.py --restore`, first of post_codegen's
  restores; then a fresh codegen and post_codegen in full. Handoff for the base: D:\ncaa14\out\handoff-tail-calls-restore.md.
- 2026-12-07 ~20:15: the fresh codegen ran (49.5 s, exit 0), and post_codegen_3 was underway, past localize_native,
  when Claude Code stopped it because the PC was low on memory. app/generated is half processed. Do not build from it:
  rerun `python tools/post_codegen.py` in full, or the codegen and then post_codegen, when memory allows.
- 2026-12-07 20:32: post_codegen_4, the rerun the user asked for, was stopped by Claude Code for low memory at the same
  point as post_codegen_3: right after localize_native, which makes the next step, `lr_preserve.py --assume-indirect
  --rewrite` (a whole-program proof), the likely peak. Free commit memory was 26 GB before and after; the once-a-minute
  check never saw it below 6 GB, so the peak is short. The first full run (15:45) got through. app/generated is half
  processed again: no build from it.
- 2026-12-07 21:00-21:45: post_codegen_5, which the user ran outside Claude Code, exit 0. Checks: 12,029 tail calls
  back, none followed by a stray `return;`; 83649F00 keeps `ctx.r3.u64 = ctx.r31.u64`; built_ptr_scan 0 candidates;
  hook_bypass_check 334 hooked, 0 bypassed; direct_calls --check 0 convertible.
- 21:54: the incremental build (build_pc_5) re-ran codegen and post_codegen itself. The app's codegen step lists the
  post-codegen tools as dependencies, and tail_calls.py / post_codegen.py had changed since codegen.stamp. Claude Code
  stopped the build's shell for low memory, but its ninja tree carried on; stopped by ID at 22:3x, at that point inside
  `lr_preserve.py --assume-indirect --rewrite` with 6.4 GB private and growing (the memory peak, as suspected).
  app/generated is a fresh codegen with a partial post_codegen: the next build re-runs both. Lesson: after changing a
  post-codegen tool, run the build itself (outside Claude Code), not post_codegen by hand.

### PC main menu on Renut Vulkan (2026-12-08 01:00-02:00)

- build_pc_6 (run by the user outside Claude Code): codegen + post_codegen in full, then the compile, exit 0. Checks
  as before: all clean (334 hooked, 0 bypassed).
- boot4_vulkan: no crash for 120 s, audio decoding, but black. 16 draws dropped, "vertex shader A3A662F0 is not one
  the renderer knows"; pipelines 0 built.
- Diagnostics (temporary, removed): the VS slot (0x3310) held a registered record of kind PixelShader, and every
  CreatePixelShader got a vertex container (bit 0 set) and every CreateVertexShader a pixel one. **The map had the
  creates swapped**: 82499C70 memsets and copies the container to +0x368 (the vertex object), 82499A50 copies it to
  +0x28 (the pixel one); the XGRegister calls they make follow (82499B78 vertex, 82499A18 pixel). Both bodies are the
  same code apart from that offset, so the signature matcher could not tell them apart. Bindings swapped in shader.cpp
  and tools/renut_hook_map_ncaa14.txt.
- Next run: "vertex declaration B5D13450" (Common 0x00100005, in the game's own physical memory): CreateVertexDeclaration
  had no counterpart placed. NCAA's is **82441B38** (count the 12-byte elements to stream 0xFF, allocate 56 + 12n with
  82441AA0, init in place with 824419B0, which writes Common 0x00100005); its one caller 82441BB8. Bound by hand
  (BANJO_RENUT_HOOK) + `direct_calls.py --redo` (2 files) + hook_bypass_check: 335 hooked, 0 bypassed.
- boot9_vulkan / boot10_vulkan: **title screen at 30 s, the Play Now team select at 90 s**, 0 draws dropped, 0 fatal.
  Milestone 1 (PC main menu) reached.
- The build's codegen step reruns codegen + post_codegen only when codegen.build.stamp is older than one of its inputs
  (the xex, app/config/*.toml, overrides.toml, renut_config.toml, renut_manifest.toml, rexglue.exe) or after the step
  was interrupted; not for tools/*.py or app/src. build_pc_5's rerun came from the manifest and rexglue.exe (18:38).

### In game: the grey scene (2026-12-08 01:30-02:20)

- menu1 / menu2: into the Play Now submenu and on (`--input_script="26:START,60:A,70:A,...,106:A"`, Nike Skills
  Trainer). menu2 ran out of guest physical memory after the menus (462 "physical memory not available"):
  `--renut_record_heap_mb=16` (heap16) has none. Not the port's default yet (docs/findings.md 2).
- In game the 3D scene is grey. sync32 (`asura_renut_view_sync_32bpp`) was worse. trace1's resolve trace shows the
  scene in an FP16 target resolved through an R10G10B10A2 view (dmc_renut_view_sync_write_seq to try once the scene
  draws).
- RenderDoc on Renut's D3D12 back end (Vulkan needs a registered layer): `tools/rdc_capture_pc.ps1`, rdc1 / rdc2.
  Event 1530 (104,808 indices): post-VS positions all 0, valid vertex buffers, VS cbuffer0 26 of 256 floats.
- Diagnostics in DrawIndexedVertices / RunCommandBuffer (cdiag1 / cdiag2, temporary): the recording device's VS float
  shadow 16-17 of 1,024 words nonzero at the big draws, the run device's 32.
- Cause: NCAA's engine writes constants by slot straight into the ring: 82468ED8 (SET_SHADER_CONSTANTS, opcode 0x56,
  through 82468680) and 82469020 (LOAD_ALU_CONSTANT from memory, through 82468FA0). Neither touches the device, and
  Renut reads constants only from the device. Fix: raw hooks mirroring them into the chosen device with their groups
  pending (state.cpp), `direct_calls.py --redo` (13 files), hook_bypass_check 337 hooked / 0 bypassed. Details in
  docs/findings.md 3. build_pc_7 (no codegen rerun: the stamp is 23:50, newer than its inputs).
- const1 (build_pc_7, Vulkan, the same route, 150 s): **the Skills Trainer's stadium draws** (the black turf, the volt
  end zone and numbers, posts, nets, stands: that field's own look), 0 memory failures, 0 dropped. The run device's VS
  float shadow 162-165 of 1,024 words nonzero at its RunCommandBuffer (32 before): the slot writes land on the title
  device and the recorded draws inherit them. Still missing: the player model (his ring, the ball and his blob shadow
  draw). The diagnostics are removed.
- 02:20-03:10, the missing players (docs/findings.md 6): rdc3 (D3D12) had 242 of 414 draws with zero positions, all
  replayed from recorded command buffers ("158,240 replayed" in 10 s). NCAA records each mesh once on A64C0000 (inherit
  tags 0, so every float group dirty at Begin) and loads its constants by slot into the title device before each run.
  Tried and dropped: banjo_renut_replay_inherits (inherit1, rdc4) and keeping the pending float words through Begin;
  neither changed a draw. Fix: the slot-loaded groups as the engine's own (GPU-owned) registers, out of a recording's
  dirty groups at Begin (`ncaa14_owned_constants`, on). owned1: **the players draw**, and the stadium backdrop.
- The run script failed to move inherit1's screenshots out of app/out/pc/capturas (moved by hand by timestamp).
- Seen in passing: "1304 texture binds with a fetch exponent adjust ... which Renut does not apply" (a picture
  question for later).

### Exhibition: kickoff on PC (2026-12-08 03:10-03:30)

- Route: `26:START,60:A,66:RIGHT,70:A,85:A,...` (Play Now, Exhibition, LSU at Alabama, then random teams; time and
  weather "system clock"). exh1 / exh2: team select, game settings, loading, tunnel cutscene, the pregame show, coin
  toss, **kickoff and plays from scrimmage** (1st quarter 5:00 to 4:28), 0 memory failures, 0 dropped draws.
- The field is black: docs/findings.md 7 (the field built on the GPU, resolved, then compressed by the CPU; Renut does
  not write resolves back). Asked the user before building a readback path (the session prompt's rule).

### The picture glitches (2026-12-08 03:30-06:00)

- The user chose readback for the field. In order (docs/findings.md 7-12):
  - The rect readback of 2D 8_8_8_8 resolves into guest memory: field, turf, players' composites. Red/blue exchanged
    as the view does (Alabama was purple), screen-size and 60-frame-streak destinations left out. The first rule
    tried (repeats in two frames) dropped number pieces, and the second (any target a draw sampled) made Auburn
    crimson: both replaced by the streak rule.
  - Level resolves into level n, not level 0's corner (the crowd's flicker), with plume Vulkan's level-0 attachment
    view.
  - Fence-ordered readback (SettleReadbacksForFence).
  - The jersey numbers: XenosRecomp's missing getGradients (findings 10). Found by RenderDoc pixel debugging
    (scratchpad rdc_dbg.py: DebugPixel / ContinueDebug, every variable's last value; the DXIL names match the
    disassembly from rdc_ps.py).
  - The CPU-made levels of multi-level targets from guest memory (findings 11).
- The user confirmed: the field, the turf, the bench players, the crowd, the stadium colours.
- Ruled out for the stadium colours: the exponent adjust (applied already; only the log line was stale, findings 12).
- Runs: rb1-rb3, fl1, lv1, lv2, fw1, dg1, lf1 (out/pc_runs). Captures rdc7-rdc10 (app/out/pc/capturas/rdc; game data,
  never committed).
- Builds: build_pc_19-26. None reran codegen or post_codegen. build_pc_26 rebuilt XenosRecomp and the shader cache.
- Checks of the numbers fix: gr1 (Auburn at Alabama) and gr2 (Florida at Alabama, a scripted kickoff: `206:RSDOWN@1.2,207.3:RSUP@0.4`). The numbers are crisp near and far, front and back.
- **A full quarter:** q1 (26 min; A every 2 s and a kick every 90 s) went through the first half and into the 3rd
  quarter with no crash. 56-57 fps, 1 % lows 14-25 fps. Readback 7.3 GB over 88,078 frames (in 4,224 of them).
  The only errors are `cache:` device-not-found (tempxml, xml, highlight, video): the game's cache partition is not
  mounted.

## Switch (2026-12-08 07:00-)

- switch-libopus 1.3-2 installed with devkitPro's pacman (the user's go-ahead; no other packages, no dependencies).
  No Mesa / NVK download: the build is configured with `-DREXGLUE_SWITCH_NVK=OFF`, so Renut runs on deko3d only
  (BANJO_SWITCH_NO_VULKAN, app/cmake/banjo_renut_gpu.cmake).
- The shader tools banjo_renut_gpu.cmake needs (out/deko3d_tools, not committed):
  - spirv-cross: RenderDoc 1.46's plugins/spirv copy (Vulkan SDK 1.4.357) at out/deko3d_tools/spirv-cross-build.
  - uam 1.1.0: built from app/thirdparty/uam with devkitPro's msys2 clang64, at out/deko3d_tools/uam-build.
- Switch shaders (tools/switch_shaders.ps1 with `--jobs 4 --uam-timeout 300`): 601 shaders, 601 compiled, 0 failed
  (vs 222, ps 379). app/out/renut_switch: deko3d_glsl.bin 1.27 MB, shader_cache_switch.cpp, spirv_cache.zst.
- The tomls: app/ncaa14_switch_defaults.toml (built in, NCAA14_BUILTIN_CONFIG) is Katamari's with the Katamari-only
  keys removed (katamari_*, the native subs, fur shells, portrait, forwarder id, the handheld/docked heights) and
  `renut_record_heap_mb = 16` added, as on the PC. MSAA and SMAA keys are left out, so the base Switch defaults
  apply (MSAA off, SMAA on, 720p). app/ncaa14_switch.toml is the player's file next to the NRO.
- Configure: a stale partial folder from 03:26 moved to app/out/switch_stale_0326. Configured cleanly with NVK
  off (out/cfg_switch.cmd, out/cfg_switch_1.log). `plume: NVK driver /lib/libvulkan.a` is only a status line:
  PLUME_SWITCH_NVK_LINK is OFF and build.ninja links no libvulkan, so nothing else needs NVK_SDK.
- The emulator's SD: the NRO reads `sdmc:/switch/ncaa14-nx/game_root` (renut_app.h OnConfigurePaths) and its
  settings from `ncaa14.toml` next to it. The game was copied there from D:\ncaa14\game (robocopy, 6.68 GB, game
  data: never committed).
- Build: build_switch_1 compiled all 1430 steps, then the link stopped at `cannot find -lz`. Two unconditional zlib
  links in the no-NVK branches (docs/findings.md 13); fixed, build_switch_3 links. `app/out/switch/renut.nro`
  147 MB. No build reran codegen or post_codegen.
- Ryujinx (Ryubing 1.4.0, `tools/run_ryujinx.ps1` with out/emu_menu_test.toml: logging on, a capture every 10 s,
  Start then A; the SD's toml put back after each run).
  - What works: menu1 boots deko3d (Tegra X1), the 1280x720 swapchain, the image heap and uam's self-test.
  - Where it stops: setup at guest memory. Stock Ryubing rejects the current-process pseudo-handle
    (docs/findings.md 14).
  - The IPC handle workaround (menu2-menu10) did not work and was reverted. The NRO in app/out/switch is rebuilt
    from the committed source (build_switch_15).
  - Main menu not reached in the emulator: it needs the patched Ryubing Katamari used (not on this machine).
- Runs one at a time, 24.5 GB of free commit memory before each. Never the console.

## Open: choppy frames in a snow night game (the user's PC play, 2026-12-08 14:47-14:54)

- The user reports: the picture is right, but frames are choppy in a snow game at night. Log out/pc_play/renut.log.
- In play (14:52-14:54): 49-60 fps, 1 % lows 13-37 fps, frames spread 11-23 ms even at 60 fps on average.
  - Render thread 4-7 ms a frame, GPU about 4.5 ms: both under budget, so the uneven frames are the game thread's own
    CPU work.
  - Spikes of 130-240 ms on top: 3-20 new pipelines per 10 s (snow and night shaders, not in the day runs), and
    readback of 80-330 MB per 10 s.
- Before kickoff: freezes up to 10 s (14:51:44-14:51:54, with 120 pipelines built and the render thread idle):
  loading.
- The day run q1 had similar 1 % lows (14-25 fps).
- Next step, if wanted: a CPU profile of a snow night game; pipeline builds and readback separated from game-thread
  time.

## Switch in the patched emulator (2026-12-08 15:20-17:25)

- ryubing-nx patch 1 (findings 15) and two port fixes (findings 16: negative D-form displacements and the
  0xE0000000 view's last page). Both port fixes would have crashed the console too.
- Runs nx1-nx9, `tools/run_ryujinx.ps1` (the patched Ryubing by default):
  - nx3: intros, title, attract mode, Favourite Team.
  - nx4 and nx6: the Nike Skills Trainer. Scripted taps were missed at the main menu; `@3r` presses (held for 3
    controller reads) are the reliable form.
  - nx5: Exhibition, Auburn at Alabama, to the kickoff at about 597 s. No kick input, so it stayed there.
  - nx9: the user played by hand, a night Exhibition through kickoff and plays.
  - **No Switch-only crash** from boot to gameplay. About 11-30 fps in the emulator.
- The picture in the emulator:
  - **Dark night stands (nx5):** Ryubing's missing PRMT. With `banjo_deko3d_uam_prmt = false` (nx9) the night
    stadium, lights and crowd draw. The console runs PRMT in hardware.
  - **Open: helmets light or pink and no facemasks, both teams (nx9).** The PC draws crimson helmets with grey
    facemasks. Either an emulator gap (vertex colours' red/blue order, 3D texture copies) or a deko3d bug.
    Time-boxed: the console run decides.
- Console test package: out/console_pkg/run1 (README.txt there; NRO of commit 2746ed5e, the prebuilt DKSH cache
  from the emulator's pipeline list, the test toml). Logs come back to out/console_runs/run1.

## Console run 1 (2026-12-08 18:19-18:35; handheld, sys-clk global profile 1785/768/1600)

- The user: menus 60 fps; in play the overlay about 30, but **the game plays in slow motion while players move**;
  night stands lit; helmets pale and **no facemasks** at night (as in the emulator); a day game had the right helmet
  colours but no facemasks either; no crash. So the facemasks and the night helmets are real deko3d-build bugs.
- Measured clocks (clkrst, rex_profile.log): CPU 1785, **GPU 614.4** (not the 768 set), memory 1600; SoC 42 C. The
  log says handheld throughout (appletGetOperationMode; npad handheld). The app's apm asks for 0x92220008 (GPU 460,
  EMC 1331) at start and gives the memory up to sys-clk after 3 tries.
- 10 s reports in play (two games, 18:21:43-18:29:24 and 18:30:34-18:33:04): 22-31 game frames a second (mean about
  26), render thread busy 20-26 ms a frame, GPU 16-18 ms (27-31 ms in the slow windows). Slow windows (15-19 fps)
  are exactly the ones with 118-195 MB of resolve readback in 10 s; windows without readback run 28-33 fps.
- CPU (rex_profile.log, real CPU time): the process may use 3 cores (mask 0x7) and uses **all three: 290-303 %** in
  play. 7-8 threads at 10 % or more: renut render 56-74 % (core 1, priority 0x2C, above the game's 0x3B), the two
  XT@82FFA450#673 game threads 45-70 % each, #B4A 20-40 %, three workers (#906, #B0A, #8C7) 15-25 % each.
- The thread that calls D3DDevice_Swap and records the draws (the sampling profiler's "main"; NCAA's main loop):
  75-88 % of its samples working in play, so mostly CPU-bound, but its real CPU share is 50-60 %: the cores are
  oversubscribed and it waits for one. In the readback windows it is also blocked 15-26 % (reports 6, 11, 17, 20):
  fence waits in LockResource -> BlockOnFence (the game locking the composite it just resolved) and Swap's
  frames-ahead limit (the render thread behind). Its own spin waits (sub_82488530 -> sub_82A21FC0) are 2-3 %.
- The render thread in the readback windows: `CompleteRectReadbacksLocked` 20 % of its samples (report 11), 10 %
  (report 14). Cause: the rect readback buffer was made without HOST_CACHED, so deko3d gave CPU-uncached memory and the
  install read up to 19 MB a frame from it 4 bytes at a time (findings 17).
- The game's frame pacing: the PC plays at about 60 fps (presentation interval 1). If NCAA advances its simulation a
  fixed step per frame, about 26 fps on the Switch is about half speed while frames still present, which is what the
  user saw. Not measured yet: run 2 captures the HUD clock every 2 s to compare game seconds with real ones.
- Emulator route lesson: `A@3r` presses held through a loading screen land on the Play Now carousel and pick the
  Trainer before the scripted RIGHT (nx4, nx6-nx8). Timed presses (`@0.2`) are dropped by loading screens instead.

### The readback and hand-over fixes on PC (2026-12-08 19:10-19:40; findings 17, 18)

- build_pc_27 (all 413 generated files recompiled: the PCH header changed at 15:30 for findings 16; codegen and
  post_codegen did not rerun; rexglue.exe relinked, which is not a codegen input) and build_pc_28.
- rv1: the gr2 route without `--renut_record_heap_mb=16`: guest physical memory ran out at the game's load (792
  "physical memory not available", then a guest access violation), the known PC case (findings 2), not this change.
- rv2 (the gr2 route, `--ncaa14_readback_verify=true --renut_record_heap_mb=16`, 300 s, a night game, Mississippi
  State at Alabama): 274 million installed texels checked, **0 differ**; no memory errors; the field draws.
- In rv2 Alabama's jerseys were black with crimson sleeves and the stands empty. rv3base (build_pc_29, this change
  stashed) showed the same black jerseys, empty stands and half-black turf, but had facemasks. **Cause: both runs were
  on D3D12.** run_pc.ps1 passes no back end and `renut_gpu_backend` defaults to "d3d12"; gr2 and the user's 14:47 game
  had `--renut_gpu_backend=vulkan` ("Renderer: Vulkan" against "Renderer: D3D12" at line 5 of each log). Neither
  tonight's change nor the night caused it. D3D12 stays the RenderDoc back end only (findings 5); every PC picture
  check passes `--renut_gpu_backend=vulkan`. rv2's verify (0 of 274M differ) still holds for the install code, which
  does not depend on the back end.

### rv4 on Vulkan, the thread placement, console package run2 (2026-12-08 19:36-20:10)

- rv4 (build_pc_30, findings 17-18 in; the gr2 route on Vulkan, `--ncaa14_readback_verify=true`): 175 million
  installed texels checked, **0 differ**. Alabama crimson, the crowd full, the field's logo, lines and numbers right,
  the coin toss close-ups right. The log's errors are the usual `cache:` paths (as gr2).
- The main loop's thread: run 1's two busiest guest threads are both "XT@82FFA450#673..." (82FFA450 is the CRT's
  thread wrapper; the suffix is a host address that differs each run; the Switch keeps 15 characters). No name prefix
  picks it out, so `D3DDevice_Swap_hook` names the thread that swaps "NCAA swap" (`NcaaPlaceSwapThread`, hooks/device.cpp,
  RexSwitchPerfSetThreadName: that thread only, no other re-masked; banjo_renut_core_layout's re-masking hung
  Ryujinx). Another thread swapping 30 times in a row takes the name over, and the old one becomes "NCAA was swap".
- Run 2's toml: `switch_thread_cores = "NCAA swap=0x1,NCAA was swap=0xF"`,
  `switch_thread_priorities = "NCAA swap=0x2E,NCAA was swap=0x3B"`, `banjo_system_core = 2` (the workers may use
  core 3; audio, the mixer and compiles stay pinned there), `banjo_forwarder_program_id = "05EB4072539DB000"`.
  That id is what Sphaira's Install Forwarder gives sdmc:/switch/ncaa14-nx/ncaa14-nx.nro (sha256 of the path twice;
  the same formula gives banjo-nx's 05D6EA1333487000), and the NRO also accepts any Sphaira forwarder of itself.
  Run 1 started through title takeover (as 010086901543E000): three cores, no NPDM.
- What run 2 measures: the "NCAA swap" row's CPU % (run 1: 50-64 %, working 75-88 % of its samples), the process
  core mask in the "[banjo] system core" line (0xF), the scoreboard clock in the 2 s captures against real time.
- Emulator checks of the run 2 NRO (6b72176d), all 200-240 s:
  - nx10: run 2's toml. No first frame.
  - nx11: run 2's toml without the thread keys. Froze after one frame.
  - nx12: nx9's toml (PRMT off) plus the thread keys. 60 fps. `[ncaa14] the swapping thread 0034804F named "NCAA
    swap" (change 1): core mask 0x1, priority 0x2e`, at 7 s, no later change.
  - nx13: nx12 plus the profiling keys. Froze.
  - Conclusion: the profiling keys freeze the emulator (findings 20). The build and the thread change are fine. The
    package is unchanged: its toml keeps the profiling keys, which ran on the console in run 1.
- nx14 (the user played by hand; run 2's NRO, nx12's toml; 7 min, 16 captures): a night Exhibition, Florida at
  Alabama, through the kickoff.
  - **The helmets are still wrong.** Florida's are salmon (blue on the PC) and Alabama's pale grey-pink (crimson on the
    PC), as in nx9. The facemasks are too small to judge in the captures.
  - Finding 18's fix did run: 864 colour hand-overs refused for the rect readback, 807 MB in 3183 rects read back. So
    the hand-over was not the cause of the helmet colour, or not the only one; an emulator gap is not ruled out.
  - Console run 1 had pale helmets only at night (right by day), so the night lighting path is the lead (a texture or
    shader input the night uses and the day does not), not the uniform composites.

## Console run 2 (2026-12-08 20:43-20:55; handheld, 1785/768/1600, the forwarder: four cores)

- The user's report: night helmets pale and no facemasks, as in the emulator; day helmets right; slow motion in live
  plays with the audio stuttering, cutscenes and the coin toss at full speed; input answers at once; the fps counter
  about 30, as in run 1.
- The forwarder (Sphaira, 05EB4072539DB000) gave `process cores 0xF`; "NCAA swap" was placed on core 0 (0x2E).
- The main loop ("NCAA swap", the profiler's "main") is at 80 % of its core (run 1: 50-60 %) and busy in 96 % of its
  samples (Swap, D3D recording, the game's sub_8246xxxx). Game frames (Swaps) in play 33-47 a second (run 1: 20-30).
  The four cores 300-340 % of 400 %.
- Game speed from the 2 s captures (the scoreboard against real time): kickoff return 0.36x, pre-snap play clock
  0.48x and 0.54x, between plays 0.64x, at 36-47 game frames a second. It is slow before the snap too.
- The PC capped at 30 fps (cap30, cap30b: `--frame_cap=30`, 30.0 fps in the log) plays at full speed (the user
  watching). So NCAA does not step its time per frame. On the Switch the game frames outnumber the simulation's steps,
  so the simulation is on a schedule of its own; the "XT@82FFA450#E95" threads (about 50 % of a core each) spend most
  of their waits in KeDelayExecutionThread (sub_83080C80 <- sub_824FF6F8 / sub_83080D10). Open: a step that
  oversleeps, or one that waits for the main loop. Next: what the game's Sleep asks for against what it gets, per
  thread.
- The audio: 161 client requests without data in a 10 s window of play (the game makes its sound in game time).
- The helmets on the PC at night, 30 fps (cap30b, Florida at Alabama): Florida orange with a blue stripe, Alabama
  crimson, grey facemasks. The emulator's nx14 (the same teams): Florida salmon, Alabama pale grey-pink: both teams
  lightened toward white, at night only. The user saw wrong field helmets in the first cap30 window (no capture of it;
  cap30b, the same settings, was right).
- nx15 (`ncaa14_readback_streak_frames = 0`, a key new in build 20, default 60 as before): 0 readbacks left out for
  the streak, 2.3 GB read back. The user: the helmets still faded, still no facemasks. The streak rule is not it.
- The PC and deko3d make the same host formats from the same guest formats (DXT1, DXT2_3, DXT4_5, DXN as BC5, 8,
  8_8_8_8); plume deko3d maps BC5 and the view swizzles. Only three Switch-toml keys differ from the code defaults the
  PC runs (banjo_deko3d_skin_once, banjo_deko3d_eager_kicks, banjo_renut_host_mips), and none of them can act here
  (Banjo's fur list, latency, above 1x only). So it is one of deko3d's own paths.
- nx16: the likeliest deko3d keys off at once (alpha_spec, early_z, zcull, vs_outputs, early_hoist, txq_constants,
  draw_resolves, color_handover), the bisect's start.
- nx16 (those eight off): the user: no change. Cleared.
- nx17: nx16 plus texture_skip, vtx_dedupe, push_constants, tess_spec, depth_compression, depth_handover,
  depth_read_layout, discard_clears, resolve_keeps_target, scanout_handover, skin_once, msaa_positions off and
  banjo_gpu_blend_skip off. Left for later: the uam keys (only prmt, gvn, uniform_branches and wide_rows are in the
  DKSH cache's flavour; const_selects, select_arms, early_discards and dual_issue_pass are not, so a cached shader
  keeps them whatever the toml says), and the ones that are exact by design (strip_restart, vs_kill_and, native_16bit).
- nx17: the user: no change (still no facemasks, the helmets still faded). Every deko3d key that can be switched
  without a fresh DKSH cache is cleared, as is the streak rule. What is left runs on deko3d whatever the toml says:
  the shaders' GLSL path (the package and uam) and plume's deko3d code.
- Next: the draw log (`banjo_renut_diag_draw_log_s` / `_until_s` / `_every`: every draw of one frame in N, both
  back ends) in night play on the PC (dl_pc) and in the emulator, diffed by vertex/pixel shader; then
  `renut_diag_ps_constants` ([psconst], [pstex]) on the shaders that differ.
- Run 2's clocks (the user: a Mariko overclock): CPU 1785 MHz, GPU 614.4 MHz, memory 1600 MHz in every 10 s report
  (sys-clk's 768 for the GPU did not take: 614.4 the whole run, as in run 1). Slow motion with the CPU at 1785 MHz
  and four cores.

## The race test (2026-12-08 21:55-)

- The user, separately from run 2: with the console overclocked (about 1938 MHz CPU, 768 GPU, 1600 memory) live
  plays are still slow motion, at about 43 fps.
- dl_pc (the draw log on; the same binary as rv4): facemasks, but every on-field helmet white, both teams; the
  sideline players' helmets right. So on the PC it differs from load to load: rv4 right, cap30 wrong (no capture),
  cap30b right, dl_pc wrong. The two wrong were the slower set-ups (30 fps; the draw log writing every draw).
- The idea: NCAA's CPU reads the composites' memory after the resolve with no D3D sync (no fence: every fence path
  goes through QueueFenceCompletion, which installs the pending readbacks; NCAA has no InsertCallback). On the
  console the GPU is done by then. Renut's readback lands when the frame's GPU work is done, a frame or two later;
  the slower the GPU and render thread, the more often the CPU reads first. The Switch, always wrong, has the
  slowest.
- The test key (build 31/32, PC; build 21, Switch): `ncaa14_resolve_waits_readback` (default false). Each resolve
  into a texture outside a command buffer makes the game's thread wait until the render thread has played it and
  installed every pending readback. Build 31 aborted at its first resolve: the wait was queued with
  render_thread::Queue, which runs with State().mutex held, and SettleReadbacksNow takes it again (std::mutex
  locked twice: abort). Build 32 queues it with QueueUnlocked, as QueueFenceCompletion does.
- PC runs on the gr2 route, build 32:
  - race1 (on): right (Florida orange, Alabama crimson, grey facemasks). 3605 of 296001 resolves found readbacks
    pending and installed them. About 60 fps in play: the wait costs little on the PC.
  - race2 (on): right (LSU at Alabama). race3 (on): the route stuck on the kickoff's help; no close-up.
  - off1 (off): crashed in play at 213 s (finding 21). off2 (off): right (Tennessee at Alabama).
  - So on the PC, with the wait on, right in 2 of 2; with it off, right in 4 of 6 loads so far. Not decisive on the
    PC; the emulator, where it is always wrong, decides.
- nx18 (build 21, out/emu_nx18.toml): nx12's keys plus the wait, scripted to a night Exhibition.
  - nx18: the script missed: the title came at 90-121 s, the main menu at 136 s; the A presses at 142 and 154 were
    not taken, the focus moved to Ultimate Team ("connection failed"), and the A presses that followed went Play Now,
    then the Nike Skills Trainer (its RIGHT had been spent at the title). The trainer's helmets are crimson with
    facemasks, but nx4's trainer (before any of the fixes) was crimson too: the trainer does not tell. The wait ran:
    250001 resolves waited, 9144 found readbacks pending. Inconclusive.
  - nx19: nx18's keys, the script remade from nx18's timeline with `@3r` presses (never missed), plus
    `ncaa14_delay_census_s = 10` (build 21's delay census, the slow motion).
- nx20 (the user, by hand, build 21, the wait on): "facemasks missing, helmet colour still wrong; half coloured and
  half faded". The race is not it on the Switch.

## The night helmets: the Switch's post-processing precision (2026-12-08 23:00 - 2026-12-09 00:10; finding 22)

- nx20's readback list against race1's: the emulator alone read back a 256x256 with levels 0-6, a 1x1 and a 32x32.
  On the PC the same 256x256 header (B5CF32F0) is R16G16B16A16_UNORM: `renut_post_process_precision` is "High" on the
  PC and "Game" in app/ncaa14_switch_defaults.toml (the earlier "only three keys differ" check compared the SD toml,
  not the baked defaults).
- PC at "Game", gr2 route: game1, game3 pale field helmets (facemasks kept); game2 (`ncaa14_readback_skip_sizes =
  "256x256,1x1,32x32"`, build 33) right; game4 ("256x256") right; game5 ("1x1,32x32") pale.
- Fix (builds 34-35): `ncaa14_readback_post_targets` (default false). A destination a small 8-bit post-processing
  target resolves into (IsLowPrecisionPostTarget's test on the source surface) is marked, and none of its levels is
  rect-read-back. game6 (build 34, the source test alone): levels 1-6 still read back (resolved from a larger
  target), still pale. game7 (build 35, the mark): the readback set the same as race1's (33 kinds), crimson and
  orange helmets with facemasks.
- The delay census on the PC (game2, in play): the game's delaying threads poll (1 ms asked, about 1.8 ms got,
  microseconds of work between); none is a step-then-fixed-sleep loop.
- nx21 (build 22, the fix, census on; 2026-12-09 05:00-06:00): nobody played; the attract loop ran the full hour.
  The mark worked (a 32x32 post target's destination B5FD1190 not read back). The attract clips are day games:
  Texas A&M helmets maroon with facemasks (captura_040_0605s). The night Exhibition is still unchecked on Switch.
- The delay census on the emulator (attract play): the same polling threads as the PC (1 ms asked, about 1.22 ms
  got), the main thread 5 ms, others 10 ms and 50 ms; one thread (F8000174) works 2.6-3.9 ms between its delays
  (24-32 % asleep). No fixed-sleep step loop here either.

## The facemasks (2026-12-09 01:00-)

- nx22 (build 22, the user, a night Exhibition, Tennessee at Alabama): the field helmets crimson at night (finding
  22's fix holds on Switch), but no facemask cage on anyone (bumper, side clips and chinstrap drawn). The attract
  loop's facemasks (nx21) are pre-rendered video: they tell nothing.
- The facemask's draw, found on the PC with `banjo_renut_diag_skip_shaders` on the gr2 route's Impact Player close-up
  (the user watching each run): fm3, the 8 alpha-to-coverage pixel shaders: the crowd gone, facemasks kept; fm4,
  ps 61E1981DE57F607B: the heads (face skin); fm5, ps C421BCD41E14350A: not it; fm6, ps 7074A4E273F854B0: not it;
  fm7, ps 008DE787CF1D391A: the helmet shell in cutscenes (the field players' far models use other shaders); fm8,
  **ps 122D40AC9A02BA85 (vs C5AB1B2272004AFF): the close-up facemask** (some bench players kept theirs: other models).
- Its state (fm2's draw log): triangle list, 3114-6234 indices a player, colour 1280x720 R16G16B16A16_FLOAT, depth
  A69E0370 (guest D24S8), dc 00700716 (depth on, write on, LESS; the rest of the player LEQUAL), blend off, a2c 0.
  Drawn first in each player's group, before the shell (draws 484, shell 486-487).
- Depth checks: the bias conversion is the same on both back ends (SetDrawDepthBias; deko3d's dkCmdBufSetDepthBias
  doubles the constant for the hardware register itself, so it takes Vulkan's units); deko3d's depth mode is 0..1
  (DkDeviceFlags_DepthZeroToOne). The format differed (PC D32_FLOAT_S8_UINT, deko3d 24-bit unorm through
  banjo_deko3d_depth24); nx23 (`banjo_deko3d_depth24 = false`, host format 33 as on the PC): the user: helmet colours
  right, visors drawn, still no facemasks. Not the depth format.
- With the draw log on, the PC's helmets were white (fm1, as dl_pc). Not the full path: the PC takes it for every
  draw (FastDrawLocked is deko3d-only); the white helmets come and go from load to load (fm11, nx25 white; nx22-nx24
  crimson): still open.
- nx24 (build 23, `ncaa14_diag_force_ps`, the stream dump, ps constants; every draw on the full path): the draw is
  issued, its raster words, layout, first vertices and constants the PC's; still no facemasks (not the fast path).
  nx25 (flag d, the depth test ALWAYS): still none. The vertex shader skins by BLENDWEIGHT0, which the declaration
  lacks; deko3d read the zero stream (slot 16) as a constant zero. fm11 (the PC, missing inputs as zeros): no
  facemasks. Finding 23; build 24 fixes it; nx26 (the user): facemasks back; helmet shells white, both teams.

## The white helmet shells (2026-12-09 03:00-)

- After the facemask fix (24d04629): nx26 white shells, both teams (nx25, before it, too; nx22-nx24 crimson). The PC
  does it from load to load (dl_pc, fm1, fm11 white). The shell is ps 008DE787CF1D391A (fm7).
- hc1 (white, Florida at Alabama) against hc2 (crimson, LSU at Alabama), `renut_diag_ps_constants =
  008DE787CF1D391A:0-255`: the same texture formats and sizes; the team ones are t3 (1024x512 DXT5, one per team) and
  t4/t5 (256x4096 DXT5): CPU-made (no resolve makes DXT). The constants differ in the camera block and in c239/c241/
  c244 (atlas coordinates, so possibly only another team's draw logged first). At the load (frame 8362) the game
  resolves 1024x2048 targets that are read back: the composites the CPU makes the team textures from.
- So the race idea again (the CPU reading a composite before its readback lands): the A/B, 12 gr2 loads, the wait
  (`ncaa14_resolve_waits_readback`) on and off in turn (ab_on1..6, ab_off1..6).
- The A/B came out 12 of 12 crimson, but it judged the Impact Player close-up. Every gr2 load also plays the tunnel
  cutscene (the shell's ps 008DE787CF1D391A), and there the A/B loads were right too: Alabama crimson, Florida orange
  (ab_on1 captura at 137 s). hc2 (the same keys as hc1) reached the tunnel at 137 s, crimson.
- The white loads are the slow ones: hc1 and fm11 reached the tunnel at about 185 s (menus and the load about 45 s
  late; many `[io] SLOW` reads, 64-byte reads of the qkl_*.AST archives taking 10-25 ms: a cold file cache), white;
  rp_w1a at 165 s, pale pink (crimson washed toward white). Fast loads (tunnel 137-154 s): crimson, 15 of 15 (rp_ps2
  with hc1's keys, rp_w1b with fm11's, the A/B, sd_off1, wh1). The keys don't matter; the load's speed does. The
  emulator is slower still: white more often.
- `masseffect_io_us_per_kb = 100` (sd_off1, the SD's bandwidth) slowed the load to 154 s, still crimson: it adds
  bandwidth, not the seek stalls of the white loads. No forced repro yet.
- Suspect: Renut's sampled hash. A tiled texture the CPU writes is checked (when its store cards show a write) by
  SampleHash, its ends (256 bytes) and eight 64-byte probes: about 1 KB of a 680 KB 1024x512 DXT5 mip chain. A write
  elsewhere keeps the hash, no upload, the old texels stay. A texture the GPU first samples while the CPU is still
  making it (a slow load) would keep its part-made state.
- Build 38: `ncaa14_texture_whole_hash` (default true): with the cards on, such a texture is hashed whole (the hash
  only runs when the cards show a write). Build 39-40: `ncaa14_diag_whole_hash_misses` logs the textures whose whole
  hash changed while the sampled one stayed. wh1 (a fast load): 512+ misses from 131 s (the tunnel) on one texture,
  B64BBA20 (64x64, 73,728 bytes), several times a second: a dynamic texture whose updates Renut had been skipping.
- wh2 (fast): misses only on B64BBA20 and a 64x32 8_8_8_8 texture; none on the helmet textures (1024x512, 256x4096).
- The slow loads' common mark: no game image for the first 20-25 s (hc1, fm11, rp_ps1 first capture at 23 s; the
  fast ones at 2 s). The guest's own threads start late (hc1: 10 s after launch): the whole process slow at first (a
  cold executable?). The route then drifts (the input script is timed).
- **A repro**: build 41's `ncaa14_io_read_fixed_us` (sdk xboxkrnl_io.cpp, diagnostic: every NtReadFile sleeps that
  long after the read, whatever its size; a seek's stall). wh3 (3 ms): tunnel 150 s, crimson. **wh4 (10 ms): tunnel
  175 s, pale pink shells; wh5 (20 ms): tunnel 211 s, pale to white**, both with `ncaa14_texture_whole_hash` on and no
  misses on the helmet textures: the sampled hash is not it. Slow reads alone make it.
- The repro bisected (10 ms stalls; one key changed each time): r10a (the same): pale again, tunnel 175 s, and still
  pale at the Impact Player (231 s, about 55 s after the load and the streaming are done): the close-up models' shells
  pale pink, the far bench players' (low-detail models, other textures) crimson. r10w (`ncaa14_resolve_waits_readback`
  on: 262,001 resolves waited, 3,333 readbacks installed early): pale. r10c (`banjo_renut_store_cards = false`): pale.
  Not the readback race, not the cards, not the sampled hash (wh4: the whole hash, the cards on).
- In the stalled loads the game is still reading during the tunnel (wh4: 575 reads in the 15 s around it, 253 after).
- r10u (`ncaa14_diag_reupload_at_s = 212`, build 42: every CPU-written tiled texture uploaded again from guest memory
  at its next bind after 212 s; 256+ re-uploads logged at that time): still pale at the Impact Player (239 s). **Guest
  memory holds the pale texture: the game made it so**; Renut shows what the game wrote.
- The I/O completion order (build 43): XFile::Read told the file's completion ports and signalled the file before
  NtReadFile wrote the status block and set the event (NT does the status block first). `ncaa14_io_complete_after_iosb`
  (default true) moves the notice after them. The 10 ms stall sat in that window (after the read), so the repro might
  have been that race: r10o (the fix on, stall after): pale; r10b (`ncaa14_io_read_stall_before`, the stall inside the
  read as a slow device, fix on): pale; r10bx (stall before, fix off): pale. Not the order: late data itself. The
  order fix stays (NT's semantics; no picture change seen).
- `ncaa14_texture_whole_hash` now defaults false (it changes the picture: B64BBA20's updates; not the helmet fix).
- Builds 44-46 (2026-12-09 05:20-06:00), the shell's textures by content: `[pstex]` gained each fetch's base-level
  hash of guest memory (`whole`), the host texture's state, and (build 47) the file reads that landed in it.
  - lc_ok/lc_pale, p45_ok/p45_pale: the CPU-made team textures (t3 1024x512, t4/t5 256x4096 DXT5) have the same bytes
    in a crimson and a pale load. Two fetches differ: t1 (a 512x512 8_8_8_8 composite the GPU makes in the load and
    is read back) and t6 (256x256 DXT5, 7 levels, from guest memory, not a resolve).
  - The opponent was a confound: the timed input script lands its presses elsewhere when the menus are slow, so a slow
    run plays another opponent (p45: Ole Miss, Auburn, Mississippi State; fast: LSU). The older runs settle it: wh1
    (fast, Florida) crimson, hc1 (slow, Florida) white; rp_ps2 (fast, Auburn) crimson, r10a (slow, Auburn) pale.
    f_left (build 46, fast, Mississippi State; the user watched it: "looks exactly as its supposed to") crimson.
  - **t6 is the same in every crimson load** (whole 33B202D302B65CAA: p45_ok LSU, f_left Mississippi State) **and
    different in every pale one** (p45_pale 5A954439..., p45_ver D9515BF0..., p45_st0 288428FE..., the last
    Mississippi State as f_left). A texture the matchup does not change, whose guest bytes come out wrong after a
    slow load: the lead.
  - Ruled out: the readback streak rule (p45_st0, `ncaa14_readback_streak_frames = 0`: pale; the held streaks are
    the 2048x256 crowd textures only); the store cards (p45_ver, `banjo_renut_store_cards_verify`: 0 textures changed
    under clean cards; pale).
- Finding 8's "left" (the float-format destinations' small levels): DrawResolveCopy refused the staging image of a
  converting level resolve, because GetScratchTarget made a colour target without marking it one (render_target
  false). Marked now (`ncaa14_resolve_levels_convert`, default true; build 45). Those destinations are NCAA's 256x256
  (7 levels) and 64x64 (5 levels) 8_8_8_8 targets, kept R16G16B16A16_UNORM on the PC (84 level resolves left out a
  load before).
- Builds 47-48 (2026-12-09 06:00-07:30), what t6 is:
  - The shell shader's samplers by name (renut_gpu/early_alpha_hlsl/ps_008de787cf1d391a.hlsl): t0 playerDeg, t1
    SamplerShadow, t2 selfShadowMap, t3 baseColor, t4/t5 front/back, **t6 envMapSampler (a cube, 256x256 DXT5, 7
    levels)**, t7 blurryEnvMap (64x64 cube), t8 sparkle, t9 ventHoles (3D), t10 prideStickerLayout. The shader adds
    env.rgb squared times a Fresnel term and gHelmetNightSpecControls.y (isMatteFinish takes the blurry one).
  - `ncaa14_diag_dump_fetch = 6:PATH` (build 48) and scratchpad dxt5_tiled.py (Xenos 2D tiling, 16-bit swap, DXT5):
    d_fast's env cube face 0 is all zero bytes (no reflection: crimson); d_slow's has 10 of 16 pages of one uniform
    opaque light-grey block (565 EF5D, about 239,235,239) and 6 pages of zeros: an earlier allocation's leftovers,
    not a render. w_slow/w_fast (`vivapinata_edram_clear_overlap = false`): the same.
  - No file read lands in it ([pstex] `file`: 0 reads), no memexport (0 MB), and it is not a resolve destination:
    the CPU makes it. g_on/g_off (`renut_post_process_precision = Game`, `ncaa14_readback_post_targets = true`, fast
    loads): the env render is read back and the cube holds a real stadium environment (field, stands, sky; about
    3,500 distinct blocks): **the CPU compresses the 256x256 environment render's memory into the env cube**. With it
    the close-up shells take a grey sky sheen (pinkish), as finding 22 saw at "Game".
  - So the chain: the game renders a 256x256 environment target (a pair, then a 7-level chain, finding 22's), resolves
    it, and its CPU compresses that memory into the shell's reflection cube. The port never puts that render in guest
    memory (the PC: the destination is R16G16B16A16 at "High" and no rect readback takes it; the Switch: finding 22's
    rule). The CPU compresses what the memory held: zeros after a fast load (crimson), stale grey after a slow one
    (pale to white). The load's speed decides only which allocation the memory had before.
- nx27 (Switch build 26 = finding 24's fix + `input_script_live`, out/emu_nx27.toml; 2026-12-09 13:15-13:45), driven
  one press at a time from the newest capture (out/emu_runs/nx27/live_input.txt holds the 45 lines sent):
  - Exhibition, Auburn at Alabama, Time and Weather set to 8:00 PM. Tunnel (captures 0610-0628 s): Alabama crimson,
    grey facemasks; Auburn white with the orange and navy stripe, navy facemasks (Auburn's real helmet is white). Field
    (0779 s) and the pre-snap close-up (0925 s): the same. Zero rects queued at the load (8 log lines at 13:24).
  - Quit, Exhibition again, LSU at Alabama at 12:30 PM. Tunnel (1458-1500 s): crimson and gold, facemasks. Impact
    Player (1668 s): crimson, facemasks. Field (1659 s): crimson and gold.
  - The slow motion as seen: the game clock went 4:59 to 4:56 over about 13-17 s of the kick return (both games).

## The slow motion, measured on the PC (2026-12-09 07:50-)

- cap20 (build 49, `--frame_cap=20`, the sd.sh route): 19.8 fps; the play-call screen's play clock 24 to 06 over 27 s,
  0.67x = 20/30. The frame-locked parts (menus, pre-snap) advance at most 1/30 s a frame.
- prof1 (`banjo_pc_profile_s=10`, uncapped): live play 53-57 fps even on the PC (game frames 17.4-18.7 ms). Busy
  shares in play: F8000178 90-100 %, F8000174 72-82 %, the three job workers F80000E8/EC/F0 35-65 % (19-20 % of that
  in their event wait), F8000140 30-64 %, renut render 35-86 %, Audio Worker c0 and F80001CC about 10 % each.
- The delay census in play (PC): F8000174 works about 7 ms between 1 ms delays (about 110 a second, 20 % asleep);
  Main XThread sleeps 5 ms in a loop (asleep 100 %); F8000108, F8000168, F8000170 poll at 1 ms (asleep 98-100 %).
- prof4 (stack sampling of the running PC build, 250 samples a second, 95 s of play; scratch stack_sampler.py and a
  fix to tools/pc_thread_stacks.py's SYMBOL_INFO size, which had made every lookup fail):
  - F8000178, the render loop: sub_824FF6F8 > sub_8250F7D0 99 % > the frame's work item sub_8247E820 82 % (the same
    function as finding 21's crash item) > sub_82465E30 72 % > sub_82463140 71 % (the scene's recording); Swap's
    frames-ahead wait 13 %.
  - F8000174: sub_824FF6F8 > sub_824F9EA8 > sub_82835178 > sub_82B656B0 71 % (> sub_82B65DC0 49 %, sub_82B64A28 47 %,
    sub_8352B890 35 %); its 1 ms delays (sub_82AB01D8 > sub_83080D10 > KeDelayExecutionThread) 26 %.
  - The workers: sub_82A256B0 > sub_82A25300 > the job runner sub_82A238B0 31-39 % (sub_830FC9B8 / 830F9868 /
    830D7360 19 %); F8000140: sub_82BE6E90 26 %.
- thr1 (F8000174 suspended 14 ms of every 20 ms from 262 s, scratch throttle.py): the whole game fell to about 20 fps
  (the render loop waits for F8000174 every frame), yet the live play's game clock ran at about 1.0x (5:00 at 279 s,
  4:53 at 285 s); only the play-call screen's play clock slowed (30 to 05 over 37 s, 0.68x, as cap20). So a low frame
  rate does not make live plays slow on the PC, and the console's 0.36x at 36-47 fps must come from something else.
- aff3 (the whole process held to logical cores 0 and 2 from 245 s, scratch affinity.py): 57-60 fps in play. The
  busy shares above are mostly polling that gives way.
- aff1 (one logical core from 245 s): 36-49 fps (the console's 33-47), and the live play slow: the game clock 4:56 at
  280 s to 4:49 at 290 s (0.7x), the pre-snap play clock 25 to 09 over 21 s (0.76x). This is the console's symptom
  on the PC: game time slower than real time at about 40 frames a second. Since thr1 (the render loop at 20 fps
  through F8000174) kept real time, some other starved thread sets the game's speed.
- prof2 and aff2 stopped at finding 21's crash (lr 82A233B8, at 170 s and 210 s): 2 of 8 PC runs today.
- Build 50 (the finding 21 guard) and threads throttled one at a time during live play (scratch throttle_fn.py,
  suspended 15 of every 20 ms from 250 s for 90 s; a route with A presses to 335 s):
  - thr7 F800013C (found by sub_82BE6E90 on its stack): 59-60 fps, the live play 1.0x (4:36 at 304 s to 4:19 at 320 s).
  - thr8: no thread named "GPU VSync": the game never registers a vblank callback (renut's CreateDevice replaces the
    device init), so there is no guest vblank. thr9 rex::thread::TimerQueue: 1.0x. thr10 Kernel Dispatch: 1.0x.
  - thr11 the host audio output (SDLAudioP31) and the XMA Decoder together: 1.0x.
  - thr12 the render loop F8000178 itself (12 of 20 ms): 30-33 fps, the live play 1.0x (4:41 at 295 s to 4:25 at
    312 s) and the pre-snap play clock 1.0x. The frames' waits: none in Swap's frames-ahead limit.
  - thr13 renut render (12 of 20 ms): 58-60 fps (it is busy about 5 ms a frame), 1.0x.
  - The guest clock (mftb and KeQueryPerformanceCounter: sdk/src/core/clock.cpp) and KeTimeStampBundle's tick
    (QueryGuestUptimeMillis on a 1 ms timer) are both real time; nothing in the port pauses them.
- What the slow runs have in common: aff1's slowest frames are 69 of 89 ms in Swap's frames-ahead wait (the game
  thread waiting for the render thread to finish the previous frame); the emulator (nx27) waits there 300-770 ms a
  second. thr1 and thr12, slow on the CPU side, never wait there and keep real time.
- thr14 (`--rr6_diag_render_delay_ms=22`: each frame's render work starts 22 ms late, no CPU starvation): 33-39 fps,
  every frame waiting 21-27 ms in the frames-ahead limit, and the pre-snap play clock 15 to 05 over 17 s: 0.59x,
  that is 1/60 s a frame at 35 fps. thr12 at 31 fps without those waits ran 1.0x. So **the game loses time when it
  is held in Swap's frames-ahead wait (renderer-bound), not when its own threads are slow.** The frame limiter's
  sleep in the same Swap hook (cap20) is counted (0.67x = 1/30 a frame at 20 fps), so it is not "time inside Swap
  is not counted"; something the game sees differs while the previous frame is unfinished. Not found yet.
- 2026-12-09 late morning: the game's four GameKernel::Loop objects found (finding 26). Scratch tools: loops.py
  (reads them from the PC process: guest base 1<<36 there), loopfast.py, watch.py (a hardware write watch through
  the debug API), setword.py, scale.py. Runs loop1-loop8 (build 50) and lp1 (build 51, `ncaa14_loop_report`).
  - loop1 (normal): the four loops at 59.9 / 59.7 / 30.1 / 60.0 ticks a second.
  - loop2/loop3/loop4 (`--rr6_diag_render_delay_ms=22`): the render loop 35 a second, its integer dt 28-30 ms but
    its float dt 15.86 ms every tick; the others at their rates. loop4's watch: sub_82AAFCD0 writes the real dt,
    then sub_8250F6B0 the latched one, 194 times in 6 s.
  - loop5 (the render loop throttled 12 of 20 ms, 27-45 ticks a second): the scale stays 1.0, the latch 15.917 ms;
    the clocks real time (the play clock 16 to 04 over 12 s, the game clock 4:37 to 4:25 over 13 s).
  - loop6 (one core): the 60 Hz loop 23-41, the 30 Hz 20-29, the render loop 40-54 ticks a second.
  - loop7 (one core, the 60 Hz loop in mode 2) and loop8 (both fixed loops in mode 2): still 0.6-0.8x.
  - thr14's 0.59x was measured over the kickoff tutorial's "Snap the Ball" prompts: not a clean measurement, and the
    loops in loop2 (the same delay) kept their rates. The "frames-ahead wait" lead above is withdrawn.
- nx28 (Switch build 27: the finding 21 guard and `ncaa14_loop_report`; live presses as nx27, Tennessee at Alabama,
  a kickoff return): the four loops at their rates in the menus; in the game the 60 Hz sim 44-57 ticks a second,
  the render loop 7-24, the 30 Hz loop 3-20 (finding 26). No `[bad call]` line. Stopped at 1030 s (its own process;
  the SD's toml put back, live_input.txt emptied).

## Console package run3 (2026-12-09 afternoon)

- The user's decision on the helmets: speed first; the default stays (crimson shells, no reflection); proper
  reflections come right after the speed work shows results (finding 24's "Not done" has why the readback version
  looked pinkish-grey and what to check).
- out/console_pkg/run3 (README.txt there): Switch build 27's NRO (md5 2065ee23...; code as b661672d), run 2's toml plus
  `ncaa14_loop_report = true` and captures every 10 s (at most 150 a launch), ncaa14-nx.elf (app/out/switch/renut).
- A fresh DKSH cache (finding 23 changed the vertex layouts): tools/pipeline_list_merge.py of the emulator SD's list
  (1291 records, through nx28) and console runs 2 and 1 (83 and 0 new): 1374 records; tools/deko3d_variant_cache.py
  `--generic --shipped-only` with run 2's and nx27/nx28's renut logs as `--runtime-log`, no `--merge` (PRMT on, the
  console's flavour): 1515 variants, 0 failed, 9.0 MB; tools/deko3d_cache_index.py wrote and checked the .idx.
  Inputs in out/deko3d_cache_in3, log out/deko3d_cache_3.log. The GLSL (out/deko3d_shaders/glsl_opt) is the one the
  NRO's deko3d_glsl.bin was made from (2026-12-08 06:26), the tag uam110-sw8-bnx6 as kCacheTag.
- The README asks to delete the SD's old pipeline_list.bin (run 2's layouts) and plans two launches: pass A at
  1785 MHz (sys-clk), pass B at 1963 MHz (Horizon OC), each a night Exhibition after the slow first load and a day
  one, handheld. Logs: renut_001.log (A) and renut_002.log (B); the loop lines follow each 10 s "[renut] ... game
  frames" line. Results come back to out/console_runs/run3.

## Console run 3 results and the speed work (2026-12-09 evening)

- Run 3 came back (out/console_runs/run3): one launch (the forwarder, handheld). The user: helmets right and facemasks
  on, night and day (a shine on the day shells, none at night); slow motion at 1785 and at 1963 MHz; the stopwatch
  10 play-clock seconds in 18-24 s at both; fps 30-33 at 1785 and 45-50 at 1963 by the overlay. The log's clocks: the
  menus at 1963, the night game at 1785, the day game at 1963 (the user switched Horizon OC mid-session).
- The console kept the prebuilt DKSH cache byte for byte: no shader compiled on the console in a whole session.
- The loop report: findings 26 ("Console run 3"). The frame rate holds (40-43 fps in play); the 30 Hz loop (the
  game's simulation, corrected in finding 26: sub_824F9EA8's loop) gets 17-21 ticks a second; the main loop at
  90-100 % of core 0, and the simulation's thread gets less the more the main loop works.
- PC tools: scratch loopread.py (the loop lines with the 10 s frame line), gate.py (the gate; the guest base is in
  the log's "Guest memory arena mapped" line and differs per run: 1<<32 in stk1), stack_sampler.py over all "XT@"
  threads (stk1: the simulation is F8000174, 80 % in sub_824F9EA8).
- cap1 (PC, `--frame_cap=30`, one logical core 200-320 s): the 30 Hz loop 0.86-1.00x (loop6 uncapped: 0.65-0.79x).
- Switch build 28 (no codegen: app/src/ncaa14_keys.cpp only): the 30 Hz loop's thread is named "NCAA sim" in
  sub_824F9EA8's hook, so switch_thread_cores / _priorities can place it. nx29 (out/emu_nx29.toml, `frame_cap = "30"`):
  "NCAA sim" named at 7 s (mask 0x7, 0x3B: the emulator's first launch), 30.0 fps in the menus, the usual errors only.
- Console package run4 (out/console_pkg/run4): launch 1 the cap; launch 2 the cap plus "NCAA sim" on cores 2-3 at
  0x2E.

## Console run 4 results, the machine copies, console package run5 (2026-12-09 evening)
- Run 4 (finding 26): the cap alone about 0.70x at 1785 MHz; launch 2's freezes a priority inversion (the sim raised
  above the workers it spin-waits on); the sim CPU-bound in its own code. Its system calls (13.6 %) are its job
  spin-wait's yields (about 6 %), the loop timer, and waking workers; the spin-wait can block (sub_82488530 /
  sub_82A23798), kept for the next post_codegen.
- The machine copies: post_codegen_6 (4,436), PC build 52, verify_bulk1 (loading only) and verify_bulk2 (play: 3
  differences, two copy-tool bugs in tools/ssasr_native_gen.py's raw rewrite and a NaN sign); post_codegen_7 (4,435),
  PC build 53 (stale PCH) and 54, verify_bulk3 (one difference, first read as a race; see the next section).
- Switch build 30 (copies in place, ncaa14_play_frame_cap). nx30 (out/emu_nx30.toml): 4,435 copies in place, the cap
  on at boot (intro videos) and off from the first menu (59.9 fps), the usual 19 errors.
- Console package run5 (out/console_pkg/run5): build 30, `ncaa14_play_frame_cap = 30`, run 4's launch-1 placement.

## Console run5 crash, its cause, and the verify difference (2026-12-09 night)

- Run5 crashed in both launches right after the EA SPORTS logo: memcpy's copy (sub_82B736F0) read guest 0xBFE00000,
  9 MB past a 40 KB copy under the intro video's decoder. Cause (findings 27): the copies grew the image past a bl's
  128 MB reach, so the exception entry's `bl svcReturnFromException` went through a linker veneer that sets x16, and
  every resumed fault came back with x16 clobbered (memcpy's block counter). Fixed in the SDK with direct `svc`
  instructions; tools/check_exc_veneers.py now runs after every Switch build. Run5's package is not to be used.
- The PC verify's memcpy differences (verify_bulk2/3) were not a race, as first written: guest physical memory ran out
  (no toml, record heap 64 MiB, findings 2) and a texture went to guest 0x60004, inside the store cards. The port's
  default is now 16 MiB on every platform; the guard names a difference in the cards.
- PC build 55 and verify_bulk4 (22:40-22:55): 16 MiB record heap, no allocation failures, 0 differences in 683
  million compared calls.
- Next: Switch build 31 (no codegen or post_codegen), the veneer
  check, an emulator run, then console package run6. The PGO training build waits until then.

## Build 31/32 in the emulator, the START problem (2026-12-10 00:00-)

- Switch build 31 (the exception-return fix): check_exc_veneers clean; the entry has `svc #0x29` / `svc #0x28`.
  nx31 (360 s, no presses): as nx30, the usual 19 errors, 59.9 fps in the menus. nx32-nx35: boot and intro videos
  every time, no fault; nx33 reached the first game's load (Tennessee at Alabama) when its 600 s ran out.
- The title screen ignores START with builds 31/32 (findings 28): nx32, nx34, nx35, nx37; nx33 took one. Build 29
  (nx38, run 4's NRO staged as app/out/run4nro) took it at once. The PC with the copies running (live_copies2) did too.
- Switch build 32: ncaa14_play_frame_cap armed only after the first menu (the cap is for play; not the START cause).
  nx36 hung at boot (0 draws), nx37 the same toml booted normally.
- Live-press helpers (scratch): nextcap.sh waits for the next capture on the SD; the live file is copied into each
  run's folder and emptied after it (the reader replays a non-empty file from its first line).
- Build 33 (copies hooked): nx39 (bulk off) took START, nx40 (the pad path off) did not. The bisect of the bulk copies
  ran nx41-nx62 (scratch bisect_start.py, out/bisect_start.log). It ended inconclusive: nx61 and nx62 each ran no copy
  and gave opposite results, so the issue is intermittent. Stopped there (the user's call). The 9 last suspects are
  off in the shipping list, and the user tests title START on the console in run6 (at once and after the attract
  video).
- Emulator runs: START from the end of the boot's LOADING screen (about 75 s) skips the intro videos and the title,
  and the main menu shows near 100 s (the user's tip; scratch emu_drive.py). This doesn't work for the title-START
  bug itself, which shows only on a title after a few minutes (nx56, nx57).
- Main menu layout (nx51): PLAY NOW (selected at start), ULTIMATE TEAM; DYNASTY, 2013 SEASON, XBOX LIVE, MY NCAA
  LEGACY; ROAD TO GLORY, TEAM MANAGEMENT, SETTINGS, EA SPORTS EXTRAS.

- Ship rule applied (2026-12-10, findings 29, 30): tools/copy_ship_rules.py with the PC routes pc1 and pc3 measuring and
  the Switch guard runs checking. 948 copies ship (26.6 % of the console profiles' guest-code samples); 3,481 marked
  off unverified plus the 9 finding-28 suspects. 16 copies had guard differences on the PC (15 one lane byte
  0x7f/0xff, likely a NaN's sign; sub_83BA01A0 a real v2 difference).
- PC routes (scratch pc_route.py NAME SECONDS manual, steered through out/pc_live_input.txt with pcsend.sh). Dynasty
  offline: DYNASTY tile, "Continue To View Offline Dynasty Files Only" (DOWN, A), NEW DYNASTY (RIGHT, A), CREATE NEW
  COACH (A), OFFLINE DYNASTY (A), the coach screen (START), BEGIN DYNASTY (A), Alabama head coach (A), sign (A).
  Hub: SET UP RECRUITING BOARD, ..., START SEASON (6th). Advance week: DOWN x3 on the week hub, RIGHT on the timeline
  for more weeks.
- The PC game crashes in play: pc1 and pc3 (copies on) in sub_82BE7040 / sub_82BD3888 (an allocator object cleared),
  pc2 (bulk copies off) in sub_82B2C928 (a null member, a virtual call to 0). Finding 30. Map a host crash offset with
  C:/devkitPro/msys2/clang64/bin/llvm-symbolizer.exe --obj=app/out/pc/renut.exe --relative-address 0xOFFSET (the
  offset from the Windows Application log's APPCRASH event).
- post_codegen_8 (07:07-07:58) applied the ship list: 948 bulk copies default on, 3,487 off (3 of the list's 3,490
  left out by the generator). Switch build 34 (08:00-09:10, IN_PLACE=ON, -j2; scratch build_switch_inplace_j2.bat,
  since `set` inline in `cmd //c` from Git Bash did not reach the script): 0 errors, check_exc_veneers clean, NRO
  158.7 MB. nx63 (out/emu_nx63.toml): "948 copies are their generated functions (948 of them bulk), 3487 marked off
  stay generated"; loading gone at 75 s, the main menu at 92 s with START, PLAY NOW -> EXHIBITION, the game loaded
  and the coin toss shown at 219 s. Stopped there by the memory rule (physical 88 %, Ryujinx 10.3 GB), so no snaps in
  the emulator. One [error] line (the delta layout guard), no bad call, no fatal.
- PC build 56 (948 copies) and pc4: 15 minutes of an Exhibition, no crash; the title took START at 321 s; two lane-byte
  differences in shipping copies (sub_83B9B790, sub_83B98E20), turned off (14401e59). post_codegen_9 (10:27-11:18):
  946 on, 3,489 off. Switch build 35 (11:19-11:31, only the copy shards rebuilt): 0 errors, check_exc_veneers clean,
  NRO md5 8081ed02fc2bcb14804cd89af2255856. nx64 (out/emu_nx64.toml): 946 copies in place, the main menu at 105 s,
  the Exhibition's first snap at 423 s (a pass in the air); stopped there by the memory watch at 97 % physical (the
  user's limit since 09:20). No bad call, no fatal.
- Console package run6 (out/console_pkg/run6): build 35, run5's toml settings, README with the title-START check (at
  once and after the attract video) and the play routine. Not yet run on the console.

## Console run 6 results, run 7's package (2026-12-10 16:00-19:40)

- Run 6 (out/console_runs/run6, two boots): findings 31. 0.72x at 1785, 0.83x at 1963.5 (the user's "1935"); title
  START fine both times; the simulation thread at about 55 % of a core in play (rex_profile's thread CPU), so it
  waits about 20 ms a tick; the copies 8 % faster per tick on the console, 2 % of the whole.
- Scratch tools (not committed): cmp_r4_r6.py (per-tick cost of the sim thread's functions, run 4 against run 6),
  syntax_check.py / run_cmd_syntax.py (`ninja -t commands <obj>` plus -fsyntax-only: the switch folder's
  compile_commands.json has only 42 entries), emu_smoke.py (boot another build folder: `-Build <folder>`).
- Code (e61626ea): ncaa14_job_wait_block and ncaa14_timer_census (app/src/ncaa14_keys.cpp), the SDK's delay census
  (RexDelayCensusRead). post_codegen 11 (17:03-17:54), Switch build 36 (17:54-18:07, veneers clean).
- nx65 (build 36, out/emu_nx65.toml): menu 91 s, play reached, stopped at 97 % memory at 281 s; the job wait never
  blocks (all of NCAA's play waits run jobs themselves); the game's timer factor is the 360's 49.875 MHz against the
  port's 50 MHz (0.25 % fast).
- The PGO training build: app/out/switch-pgo-gen already existed (configured 2026-12-09 21:59: generate, LTO on, in
  place, 4 LTRANS jobs); 19:14-19:29 counting the link (peak about 57 % memory). nx66 (the training NRO, the menus,
  364 s): its first stream at 2 minutes (14 MB). [TOOLING] The streams carry the absolute path of pgo-inplace/, so
  pgo_merge.py's second argument only names where it checks: the test merge wrote 867 .gcda files into the real
  pgo-inplace/, moved out to the scratchpad (pgo-inplace_emu_test_nx66) so the console's counts merge alone.
- Console package run7 (out/console_pkg/run7): launch 1 build 36 (md5 04d72faff097b7bac7e88a2ac6ea5579), launch 2
  the training NRO (TRAINING_NRO, md5 cc8c2474d5d4790c0854b5a81ceff2ec); one toml for both (the placement
  "NCAA sim=0xC" at 0x3B, the job wait and the census on). Run 8: merge the console's streams, the PGO-use build.

## Console run 7 results, run 8's package (2026-12-10 20:00-)

- Run 7 (out/console_runs/run7, three boots): finding 32. Boot 1 froze in play (the placed sim spinning in the job
  wait); boot 2 0.72x, no freeze; the training boot 0.47x. The census: time base 1.0000x, Sleep(1) 1.08x, no refused
  steps, the sim never sleeps when behind. The user parked the freeze ("skip the deadlock for now").
- PGO: run 7's console stream (out/console_runs/run7/pgo/banjo_pgo_1.stream, 19.5 MB) merged into pgo-inplace/ (867
  .gcda). The step census (per-step host and CPU time, job waits per step; ncaa14_timer_census) added to
  app/src/ncaa14_keys.cpp before the build; it needs no post_codegen (the hooks existed).
- Build: app/out/switch-pgo-use (`-DBANJO_PGO=use -DBANJO_SWITCH_LTO=ON`, in place, -j2; scratch
  build_switch_pgo_use_j2.bat), log out/switch_build_pgo_use_1.log. Memory stop limit raised to 99 % by the user.
- Run 8's toml: run 7's without the placement, "NCAA sim" at 0x3A (fallback launch: 0x3B).

## The speed plan (the user, 2026-12-10)

In this order, measuring after each step, stopping as soon as live play reaches 1.0x:
1. Run 8: the priority fix ("NCAA sim" at 0x3A) plus the PGO build. The user runs it and brings back the files.
   Expected about 0.9x at 1785 MHz (0.85-0.95): about +0.14x from the priority (run 4 launch 2's 0.86x against 0.72x),
   about +0.04-0.05x from PGO (finding 32).
2. Trim Renut's per-draw capture cost on the main loop ("NCAA swap"), and smooth the readback bursts.
3. Only if still short: broaden the verified copies (the 946 of 4,435; findings 29-31).
4. Overclock as the last margin (run 6: 0.83x at 1963.5 MHz against 0.72x at 1785).
- Build 37 (the PGO-use build, 21:55, md5 9a084a5a8627a8e859455f4b79a352f5) and nx67 (coin toss reached, sim at 0x3a,
  no hang): finding 32. Scratch emu_play.py (emu_check.py with a build folder). Package out/console_pkg/run8: the
  NRO, its ELF (app/out/switch-pgo-use/renut), the toml (sim 0x3A, no placement) and FALLBACK_TOML (sim 0x3B).

## Console run 8 results, run 9's package (2026-12-11 00:10-)

- Run 8 (out/console_runs/run8, three launches): finding 33. 0.99x skills trainer, 0.96x game at 1785 (min 26.1
  ticks), 0.98x snow game at 1963.5. Launches 1-2 crashed in the particle draw sub_8247F690 starting a game.
- Scratch tools: speed_segments.py (30 Hz ticks per capped segment of a renut log), thread_cpu.py (rex_profile's
  thread CPU over blocks by index: its "==== N s" is the window length, not the time), fn_of.py (guest function of
  an address, from codegen.partition.json). switch-cpu-profile.py needs devkitA64's bin on PATH (aarch64-none-elf-nm).
  banjo_profiler.log holds all launches of a run: a launch starts at each "CPU profiler: sampling" line.
- For step 2 (run 8, the game at 1785, reports 15-21 of the log):
  - The slowest windows: a step 28.8 ms of the sim's CPU plus 6.9 ms off its core (3.1 of it in job waits), against
    33.3 ms. Threads above the sim: "NCAA swap" 44.5 % (core 0 only), "renut render" 30.4 % (0x2C), the CPU
    profiler's sampler 10-12 % (0x1E, mask 0x7, about 760 wakes a second: off in run 9), "renut stage" 7 %, audio 6.6 %.
  - "NCAA swap" (the profiler's "main"): its system calls are mostly waits (the 30 fps cap's sleep via
    sub_8244D7F0, the present wait sub_8244C270); Renut's capture on it: MarkedDelta 1.7 %, CaptureDeferred 0.8 %,
    SetTexture 0.9 % of its running samples, plus BaseHeap::AllocRange 2.9 % (a guest heap allocation per frame or
    draw: find the caller) and memcpy 2.2 %.
  - "renut render": 60 % of its running samples wait for work; FastDrawLocked 7.4 %, PushFloatConstants 3.6 %,
    FillTextures 1.8 %, Replay 1.7 %, ConvertVertices 1.2 %, PagesClean 1.1 %, CaptureFrameLocked 0.5 % (the
    every-10-s captures).
  - Readbacks: 27-72 MB every 10 s in play, the most 18.9 MB in a frame; installing them 23-114 ms per 10 s, the
    most 4.5 ms in a frame (CompleteRectReadbacksLocked 0.6 % of renut render): the bursts to smooth.
- Run 9: post_codegen 12 (the guard, 00:2x-01:12) and 13 (the lock: sub_82A11498, sub_82A0B860), then the PGO-use
  build; the toml as run 8 plus ncaa14_particle_guard, banjo_cpu_profiler off.
- Build 38 (post_codegen 13, 02:05-02:51, clean) and nx68 (Ryujinx, out/emu_nx68.toml: run 8's emulator toml plus
  the guard, the profiler off): menu at 109 s, Exhibition, play; stopped by the 99 % memory watch at 285 s (not a
  crash: the log runs on to the stop); no particle line. objdump: the hooks inlined by LTO, not bypassed;
  sub_82A0B910 (frees all of a list's blocks) found and hooked: post_codegen 14 (03:12-), build 39 (finding 33).
- College Football Revamped (overnight research only, nothing in the port changed): docs/revamped-plan.md. The
  downloads (official MediaFire links of the team's guide; qkl_fe2ig and qkl_stream behind a browser check, not
  fetched) and the DLC unpacked are in D:\ncaa14\ref\revamped (2.9 GB, game data: never committed).
- Build 39 (post_codegen 14, 03:12-04:11: 5012 hooked addresses respected, hook_bypass_check 0 bypassed; the build
  04:11-04:52, 6 steps, EXIT 0, check_exc_veneers clean, no profile warnings). objdump: the three free hooks
  tail-call ParticleFree with their originals; the only direct calls of an original (sub_82A0B860's, twice in
  sub_82A11188) are ParticleFree inlined there, one behind the guard's off switch and one inside the lock; nothing
  calls the originals of sub_82A11498 or sub_82A0B910 directly; the guest table maps all four addresses to the hooks.
- nx69 (build 39, out/emu_nx68.toml): menu at 110 s, Exhibition, the stadium intro rendered right at 239 s; stopped by
  the 99 % memory watch at 300 s; no crash, and no particle line again (no block was freed in the menus and the
  pre-game in the emulator, so the lock is untested under contention there: the console run tells).
- Run 9's package: out/console_pkg/run9, build 39's NRO (md5 a8bf80a7d9f497b1d72f4622e6efec5b) and ELF.
- Run 9 (16:10, out/console_runs/run9): every launch crashed 1.7 s in (finding 34). Run 9b packaged: test A build 39
  with the profiler on, test B build 37 with the profiler off.
- Revamped: qkl_fe2ig and qkl_stream still to fetch; the browser tools were not available, so the user downloads
  them in a browser into D:\ncaa14\ref\revamped\xbox360_release\files.
- Run 9b test A (build 39, the profiler on) crashed the same way. The cause: crt0's b to the exception entry through a
  veneer that clobbers x16 (finding 34). Build 40 (18:03, only exception_handler_switch.cpp and the link): the entry
  in .text.unlikely.rex_exc_entry, crt0's b direct (0x2799c); the extended tools/check_exc_veneers.py clean. A first
  link with the entry in .crt0 put it ahead of libnx's crt0 (_start at 0x378): the check failed it, its NRO set aside
  as app/out/switch-pgo-use/renut_bad_crt0.nro, never packaged. nx70: menu at 92 s, Exhibition, stopped by the
  memory watch at 184 s. Run 9c (the toml test) not needed. Run 10's package: out/console_pkg/run10, build 40 (md5
  6c2943e4357ec749b06de1bdd8574cd6), run 9's settings.
- Run 10 (build 40, 18:40-19:16): no crash, no snow flicker; 0.96x; stutters 66 % main loop CPU, 26 % GPU fence
  waits, 8 % render thread behind (finding 36). Scratch stutter_windows.py (frame pacing per 10 s window).
- Build 41 (2026-12-11, post_codegen 15 at 20:03): the fences wait for their readbacks without the render thread
  (ncaa14_fence_readbacks_async), the particle guard and lock removed, finding 35's six copies off, the default.xex
  check (ncaa14_xex_check) (finding 37). Log out/switch_build_pgo_use_6.log; emulator boot nx71 (out/emu_nx71.toml).
- Emulator nx71 (build 41, run 11's toml) hung before its first frame; nx72 (async off) the same; nx73 (no profiler
  keys) menu at 90 s, Exhibition, running at 300 s, 128 fences held for readbacks (47 installed early for a waiting
  thread, 13 for the idle render thread). The CPU sampler stops the game in Ryujinx (finding 38).
- Build 42 (2026-12-11, no codegen rerun): finding 38's fix (a waiting frame thread counted, not paused); the release
  NRO stops with a message when deko3d_glsl.bin is missing or not this build's (banjo_renut_deko3d.cpp
  ReleasePackageProblem, renut_app.h); ncaa14_keys.cpp StopWithMessage. Log out/switch_build_pgo_use_7.log.
- Emulator nx74 (build 42, profiler and slow-frame report on): loading screens, stopped at 41 s; nx75 (build 42, the
  plain profiler): no frame. No profiler run can be checked in the emulator (finding 38); the console ran the
  sampler in runs 1-9. nx76: build 42 without the profiler keys.
- Console run 11 (build 42, 2026-12-11 22:58-23:18): crashed about 12 minutes into a game, a virtual call through a
  dead object in sub_830D8748 (finding 39). Logs in out/console_runs/run11.
- Release build 1 (2026-12-11 22:54 - 12-12 00:15, app/out/switch-release, log out/switch_build_release_1.log): PGO
  use, LTO, no built-in game shaders; check_exc_veneers clean. Its shader-tool and emulator checks are still to do.
- Build 43 (2026-12-12, no codegen rerun; log out/switch_build_pgo_use_8.log): finding 39's guard
  (ncaa14_bad_call_skip_lrs "830D87B8"), bad calls to stderr, the ordered guest compare-and-swap keys in the built-in
  defaults, ncaa14_loop_report off there, banjo_show_fps off by default in the code (the user: no FPS counter).
- College Football Revamped for run 12 (the user, 2026-12-12: "add the modern mod for run 12. ncaa 14 revamped",
  with the user's own game files where the download was missing): the four downloaded archives (docs/revamped-plan.md)
  over the stock ones, qkl_fe2ig and qkl_stream stock, the 24 packages (Oregon #1) in dlc/. Emulator test folder
  sdmc:/switch/ncaa14-revamped-test (hard links into D:\ncaa14\game and ref\revamped; nothing copied), toml
  out/emu_nx77_revamped.toml (game_data_root and renut_dlc_folder pointed at it). The emulator's user data backed up
  to out/emu_userdata_backup_renut first (the package headers get installed there).
- Emulator nx77 (Revamped, renut_dlc_folder set to the test folder's dlc): no package registered there (the
  silent "no files" return of InstallPackages; the console's default dlc folder was used from nx78 on), and the
  screen classifier knows none of Revamped's screens, so emu_play.py never pressed START: scratchpad emu_timed.py
  (timed presses) from nx78. nx78-nx82 in finding 39. The emulator SD restored after nx82: no packages in dlc/,
  the user data from out/emu_userdata_backup_renut, its toml put back by run_ryujinx.ps1; the hard-linked test
  folder sdmc:/switch/ncaa14-revamped-test kept (no space used).
- Run 12's package (out/console_pkg/run12): build 43's NRO (md5 aee73e00cec993a9d436b54e7228694a), a toml with no
  FPS counter, no logs, the forwarder id and both guard sites; Revamped's four archives in game_root/ (hard links;
  never committed or shared). No packages.
- Run 12 on the console (2026-12-12): the user called it phenomenal and made it the final run; they keep playing
  it. No logs come back unless it crashes (the toml has logging off; rex_crash.log still keeps the last 8 KB of
  stderr and the guard/trap lines on a crash).
- Emulator nx83 (Revamped's six archives with the packages), nx84 (six, no packages), nx85 (six, two more skips):
  all stop at the first loading screen's end (findings 39). Emulator SD restored after nx83 (packages out of dlc/,
  the run's headers and installed.txt moved to out/emu_runs/nx83/userdata_after); the test folder's game_root now
  links Revamped's fe2ig and stream.
- Run 13's package (out/console_pkg/run13, the user's request: "pack it in final release with those files in"):
  run 12 plus Revamped's qkl_fe2ig and qkl_stream (hard links; never committed or shared), same NRO and toml.
  The README says plainly it crashed in the emulator and how to go back to run 12 (the stock two from D:\ncaa14\game).
- Run 13 on the console (2026-12-12): opened with no crash (the user), where the emulator stopped every time at
  the first loading screen's end with the same six archives (nx84, nx85). So that stop is the emulator's.
- The packages' contents (scratchpad stfs_list.py, an STFS file table reader): uniforms. 23 packs of helmets,
  jerseys, pants, gloves, socks and shoes (*_big.ast), one *_Pack1_MixAndMatch.xml per team; Big 12 #1 the
  largest (258 pieces); SEC #2 one field (Arkansas); the three Oregon packs each 163 pieces (pick one).
- Run 14's package (out/console_pkg/run14, the user: "yes make run 14"): run 13 plus Revamped's 24 packages in dlc/
  (the 23 conference packs and Oregon #1; hard links, 831 MB; never committed or shared). deadpool_dlc_enabled is on
  by default, so run 12's toml loads them. The way back: delete dlc/, renut/0000000000000000/454109B6/Headers/00000002
  and renut/installed.txt (with dlc/ gone the installer returns early, and stale headers would still list the DLC).

## Paused (2026-12-12)

- Run 14 on the console: "it is running phenomenal" (the user), who keeps playing it. Known from the user: now and
  then a crash or a random bug, and freezes with the audio still playing; a reboot fixes them (no logs: logging off).
- For GitHub (the user: "let it be known this port is technically experimental ... so its unfinished"): README.md
  rewritten as this port's front page (experimental warning, state, known issues), docs/CONTINUING.md (the hand-over
  for anyone who continues it), docs/release/README.txt and INSTALL.txt updated (runs 12-14, Revamped's install,
  the save folder; the LZ4 section removed; one [OPEN] left: whether Revamped needs its own shader package).
- The temporary folder's scripts copied to tools/session_scripts/ (README inside): the build wrappers, the emulator
  drivers, the log analysis.
- Outside the repo: D:\ncaa14\RESUME-HERE.txt (where things are and how to resume) and D:\ncaa14\CLEANUP-PLAN.txt
  (about 86 GB safe and 13 GB optional to delete, hard links counted; nothing deleted: the user said only log it).

| When | D:\ncaa14 total |
|---|---|
| 2026-12-12, paused | about 136 GB (out\pc_runs 41 GB, out\emu_runs 14 GB, app\out 21 GB, ryu-data 15 GB) |
| 2026-12-12, after the cleanup | about 57 GB (D: free 87 GB -> 166 GB) |
- Shader check (2026-12-12, the user: "do the release build and the shader check"): tools/ncaa14_shader_scan.py over
  the stock qkl_boot + qkl_misc: 601 containers; over all six of Revamped V21's archives: the same 601 (same XXH3
  names, so the same bytes), none in cache, fe2ig, interface or stream; over the 26 uniform packs: none. Then
  tools/ncaa14_switch_shaders.py on D:\ncaa14\game and on the Revamped test folder: both exit 0 in 112 s, 601 shaders,
  and the two deko3d_glsl.bin are identical (md5 d74cc8106a90b5f1a7f8e804f5298a06, 1,344,284 bytes). INSTALL.txt's
  [OPEN] line settled: one shader file for stock and Revamped.
- Release build 2 (2026-12-12 06:09-06:51, app/out/switch-release, log out/switch_build_release_2.log): the current
  sources (11 objects rebuilt, then the LTO link), BANJO_RENUT_RELEASE_SHADERS on; check_exc_veneers clean; NRO md5
  f86821efa74af10473b6bb3c3b2bf42b.
- Emulator nx86 (release build 2 with the shader tool's deko3d_glsl.bin, the DKSH caches moved aside: a player's first
  start): "installed GLSL package ... 601 shaders", shader prep 601 of 601 in 240.5 s, 0 failed, "601 shaders from the
  installed package, 0 of this build's own"; menus drawn (Play Now). Stopped at 434 s by the 99 % memory rule
  (Ryujinx at 9 GB). The emulator SD's caches put back; nx86's own in out/emu_runs/nx86/sd_after.
- Commits re-authored as 16bryxn (Decisions). History scanned for personal details: only third-party copyright
  lines and documentation example addresses (Mesa, FFmpeg, CLI11, inja).
- tools/package_release_ncaa14.py: known third-party strings allowed by exact match (devkitPro's toolchain build path
  in libstdc++/newlib, the Karla font's copyright, FFmpeg's mailing list) and its own pattern descriptions; the NRO
  must be newer than the last commit of anything it is built from (docs, README, session scripts and the packager
  excluded).
- Release 0.1.0 packaged (2026-12-12 07:06, commit 54a3e5f2; not published): out/release/ncaa14-nx-0.1.0/ (every
  packager check passed), ncaa14-nx-0.1.0.zip (171.7 MB, sha256 77a08412...8242), ncaa14-nx-0.1.0-debug.elf (sha256
  7d607378...7538), GBATEMP_POST.txt (the user's GBAtemp thread, BBCode, for them to paste after the GitHub release).
  Publishing waits for the user: a GitHub repository 16bryxn/ncaa14-nx, the push, the release with the zip and the ELF.
- Published (2026-12-12, the user made the empty repository): `main` pushed to github.com/16bryxn/ncaa14-nx, tag
  v0.1.0 at 54a3e5f2 (the packaged commit). The GitHub release itself (the zip, the debug ELF, the notes in
  out/release/GITHUB_RELEASE_NOTES.md) and the GBAtemp thread are the user's to post (no gh CLI here).
- GitHub release v0.1.0 published (2026-12-12) with the user's own gh login (the user installed GitHub CLI and signed
  in): https://github.com/16bryxn/ncaa14-nx/releases/tag/v0.1.0, pre-release; both uploads' SHA-256 checked against
  out/release/SHA256_RELEASE_ASSETS.txt. The GBAtemp thread (out/release/GBATEMP_POST.txt) is the user's to post.
- Cleanup (2026-12-12, the user: "now go ahead with the cleanup"), D:\ncaa14\CLEANUP-PLAN.txt: deleted out\pc_runs,
  out\emu_runs, out\cg1, out\console_pkg\run1-run11 (run9b, run9c), out\console_runs, app\out\{switch-pgo-gen,
  switch-guard, switch, build32, run4nro, switch_stale_0326, pc\capturas}, the emulator SD's game_root and the
  hard-linked test folder, Revamped's DLC.rar (unpacked already). D: free 87 GB -> 166 GB. sys\tmp (a VS installer
  cache) refused ("Access to the path is denied": administrator files) and was left; app\out\switch-release and the
  temporary folder remain. Before an emulator run: re-create the emulator SD's game_root as hard links to D:\ncaa14\game.
- Second trim (2026-12-12, the user: "delete the revamped files, and the no loss the first table"): deleted
  D:\ncaa14\ref\revamped (the six archives, dlc_unpacked, the download pages), out\console_pkg\run13 and run14,
  run12's game_root (its hard links to Revamped's four archives; run12's NRO, toml, ELF and README kept), the
  temporary folder's scan links, app\out\switch-release, out\release (the published files are on GitHub) and the
  re-author backup bundle. 10.3 GB freed; D: free 184 GB. Revamped is now only on the user's SD card: testing it
  again needs the user to download it again (browser).
