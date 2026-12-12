# Findings worth sharing beyond ncaa14-nx

A ledger for the end of the night: each finding that matters to the base, Renut, the SDK, other XDK 2.0.21250 titles,
or only to NCAA Football 14. The day-by-day detail is in ncaa14-notes.md; this file says what, the symptom, the proof
and the commit.

Tags: **BASE-TOOL** (the base's post-codegen or porting tools), **RENUT** (the renderer), **SDK** (ReXGlue / rexglue.exe),
**XDK-21250** (anything built with XDK 2.0.21250 / D3D9LTCG), **NCAA-ONLY**.

Status: *fixed* (committed), *fixed, not committed*, *open*.

---

## 1. post_codegen run twice breaks the generated code: tail_calls.py's output is never taken back out

- **Tag:** BASE-TOOL. **Status:** fixed (ab9bc250). Handoff: `D:\ncaa14\out\handoff-tail-calls-restore.md`.
- **What:** `tools/tail_calls.py`, the last step of post_codegen.py, rewrites `sub_X(ctx, base); return;` into
  `REX_MUSTTAIL return sub_X(ctx, base);`. The other post-codegen steps restore their own earlier output before they
  analyse again, but nothing restored this one. On a second post_codegen run over the same tree (normal after a hook
  remap), the liveness analyses read each of the 12,029 musttail lines as a call that falls through to the next label.
- **Symptom:** both renderers stopped about 6 s into boot with a call to guest address 0 (lr 836499D0). The pool
  constructor 83649FF8 → 83649F00 returned 1 instead of the object, because 83649F00's `r3 = r31` before its
  restgprlr tail had become `REX_DEAD_DEF(r3, ...)`: its LiveOut had lost r3.
- **Found / verified:**
  - Runs out/pc_runs/boot1_xenos, boot2_emulated, boot3_emulated.
  - Temporary raw hooks on 83649FF8 / 83649968 showed the 1 being returned. The generated 83649F00 had the dead def.
  - After the fix, a fresh codegen plus post_codegen (post_codegen_5, exit 0) gave: 12,029 tail calls back, none
    followed by a stray `return;`, 83649F00 keeps `ctx.r3.u64 = ctx.r31.u64`, built_ptr_scan 0, hook_bypass_check 0
    bypassed, direct_calls --check 0.
  - Boot went on to the title screen (boot9_vulkan, boot10_vulkan).
- **Fix:** `tail_calls.py --restore` (the musttail form back into a call and a `return;`). post_codegen.py runs it
  first among its restores, even with BANJO_GEN_TAIL_CALLS=0.
- **Related:** a build reruns codegen and post_codegen only when `codegen.build.stamp` is older than the xex,
  `app/config/*.toml`, `overrides.toml`, `renut_config.toml`, `renut_manifest.toml` or `rexglue.exe`, or after an
  interrupted codegen step. tools/*.py and app/src do not trigger it. The memory peak is `lr_preserve.py
  --assume-indirect --rewrite` (more than 6.4 GB private); Claude Code's background memory stop ended two runs there.

## 2. Renut's record heap is too big for NCAA: guest physical memory runs out in game

- **Tag:** RENUT (the default), NCAA-ONLY (the value). **Status:** fixed in the port's default (2026-12-09): the cvar's
  default is 16 in app/src/renut_engine/gpu/guest/guest_records.cpp, as ncaa14_switch_defaults.toml already had for the
  Switch. Until then every PC run without a toml or the key ran out (menu2, rv1, verify_bulk2/3); in verify_bulk2/3 a
  texture whose allocation failed was then written to guest 0x60004, inside the store cards (finding 26).
- **What:** Renut keeps its records in a guest-physical o1heap of `renut_record_heap_mb` (default 64 MiB). NCAA uses
  nearly all of its physical memory itself, so 64 MiB leaves too little for the game's own D3D allocations.
- **Symptom:** after the menus, `PhysicalHeap::Alloc unable to alloc physical memory in parent heap` /
  `MmAllocatePhysicalMemoryEx failed ... range 0xe0000000-0xffcfffff` / `D3D: N bytes of physical memory not available`.
- **Found / verified:** out/pc_runs/menu2/menu2.log (default 64 MiB): 462 "physical memory not available" lines, the
  first at 01:24:39. out/pc_runs/heap16/heap16.log (`--renut_record_heap_mb=16`, "Record heap: 16 MiB"): 0.
- **To do:** measure the heap's high-water mark in a full game before choosing the default. The base could size the
  heap from what the title leaves free instead of a fixed 64.

## 3. NCAA's engine writes shader float constants into the ring, not the device: Renut never sees them

- **Tag:** RENUT (the mechanism: any game that writes constants with its own SET_SHADER_CONSTANTS / LOAD_ALU_CONSTANT
  packets), NCAA-ONLY (the addresses). **Status:** fixed (3389a7d3), verified in out/pc_runs/const1.
- **What:**
  - NCAA sets most constants through a "constant slot" layer inside the D3D library's address range. The slot table
    is at *(0x83E92824), 16 bytes a slot: +4 the first register, +12 bit 0 vertex / bit 1 pixel. The device is taken
    from the object at *(0x83E927A0).
  - `82468ED8(slot, data, count)` reserves a SET_SHADER_CONSTANTS packet (type 3, opcode 0x56) with 82468680 and
    memcpy's the vectors into the ring.
  - `82469020(slot, address, count)` writes LOAD_ALU_CONSTANT (opcode 0x2F) through 82468FA0, so the GPU loads the
    registers from memory: GPU-loaded constant buffers.
  - Neither writes the device's constant shadow or its m_Pending bits.
  - Renut's draws, recorded and immediate, take float constants only from the device shadow under m_Pending[0] / [1].
    Base Renut has no support for either packet, and `KeepConstantF4Pending` assumes the original wrote the shadow.
- **Symptom:** the PC main menu draws correctly (its UI uses SetVertexShaderConstantF), but the in-game 3D scene is
  grey.
- **Found / verified:**
  - D3D12 RenderDoc capture (finding 5), event 1530 (DrawIndexedInstanced, 104,808 indices): post-VS positions all
    (0,0,0,0), vertex buffers valid, VS cbuffer0 only 26 of 256 floats nonzero.
  - Temporary diagnostics in the DrawIndexedVertices and RunCommandBuffer hooks (out/pc_runs/cdiag1, cdiag2): the
    recording device (A64C0000) had 16-17 of 1,024 VS float words nonzero at the big draws, the run device (A69D0000)
    32 of 1,024.
  - An immediate scan of the D3D range for PM4 headers found the only two `ori 0x2F00` sites: 8246D134 (D3D's own
    literal-constant flush, which Renut replaces) and 82468FEC (the slot load). The slot set's packet is 0xC000_5600.
- **Fix (app code):** raw hooks on 82468ED8 and 82469020 in `gpu/d3d/hooks/state.cpp`. The original runs first, so
  the ring is the same as before. The same registers are then copied into the device the slot code chose, and their
  groups are marked pending. Plus `direct_calls.py --redo` (13 files) and hook_bypass_check (337 hooked, 0 bypassed).
- **Verified:** const1 (Vulkan, the same route): the Skills Trainer stadium draws where heap16 showed flat grey; the
  run device's VS float shadow 162-165 of 1,024 words nonzero at RunCommandBuffer (32 before). The players and
  skinned meshes still missing then: finding 6.
- **Not exact:** 82468ED8's packet is reserved for the count rounded up to 4 registers, but only count registers are
  copied. On the console the remaining registers get whatever the ring memory held; the mirror leaves them alone.

## 4. XDK 2.0.21250 with D3D9LTCG: where Katamari's hook signatures go wrong

- **Tag:** XDK-21250, BASE-TOOL (the signature matcher). **Status:** fixed (7e0775c7 the map, 857964c1 the shader and
  declaration fixes).
- **What:**
  - LTCG inlines much of D3D. Present (in sub_8244BD98), BeginRingBig / BeginRingManual and CBlocker_Check have no
    function of their own. The draws are LTCG clones over one inlined dirty-state flush.
  - The private device layout moves by region against Katamari's: `out/renut_map/ncaa_device_offsets.txt`, 172 line
    edits. The device is 0x6080 bytes.
  - BeginCommandBuffer (824A5B98) is the seven-argument form from before title update 3 (persist tags r7). It gets a
    wrapper.
  - BeginIndexedVertices is 824A2038, bound raw.
- **Symptoms, in order:**
  - Black screen, "vertex shader A3A662F0 is not one the renderer knows", 16 draws dropped, 0 pipelines (boot4_vulkan).
    The map had CreateVertexShader and CreatePixelShader swapped, and their XGRegister calls with them. 82499C70
    copies the container to +0x368 (the vertex object) and 82499A50 to +0x28 (the pixel one). The two bodies differ
    only in that offset, so the matcher could not tell them apart.
  - Then "vertex declaration B5D13450" unknown: CreateVertexDeclaration had no counterpart placed. NCAA's is 82441B38:
    it counts the 12-byte elements up to stream 0xFF, allocates 56 + 12n bytes with 82441AA0 and initialises in place
    with 824419B0, which writes Common 0x00100005.
- **Found / verified:**
  - Temporary diagnostics showed the VS slot (0x3310) holding a PixelShader record, every CreatePixelShader getting a
    vertex container (bit 0 set) and every CreateVertexShader a pixel one.
  - After the fix: title screen at 30 s and the Play Now team select at 90 s, 0 draws dropped, 0 fatal (boot9_vulkan,
    boot10_vulkan).
- **For the base:** a matcher check that pairs functions differing only in an object offset, and flags them for a
  hand look.
- **Also (finding 3):** in this XDK a game can sit its own constant layer inside the D3D range. An address in the
  D3D range does not make a function part of D3D.

## 5. A RenderDoc capture of a Renut PC run: the D3D12 back end, not Vulkan

- **Tag:** RENUT (tooling). **Status:** committed (3389a7d3, `tools/rdc_capture_pc.ps1`).
- **What:** Vulkan captures need RenderDoc's layer registered system-wide, which is a system change that is not
  allowed here; the capture reported FAILED. Renut's D3D12 back end (`--renut_gpu_backend=d3d12`) captures with no
  registration.
  - `renderdoccmd capture -d <exe dir> renut.exe ... --banjo_renderdoc_game_s=N --renut_gpu_backend=d3d12` captures 3
    frames at N seconds into `app/out/pc/capturas/rdc`.
  - The script stops only its own renut.exe, found by path and start time.
- **Found / verified:** out/pc_runs/rdc2 (D3D12, GTX 1060): banjo_capture.rdc opens and replays.
  - Analysis runs headless as `qrenderdoc.exe --python script.py`.
  - Scripts must catch every exception and end with `os._exit(0)`, or the UI waits forever.
  - Outputs: pass list, per-event post-VS positions, constant buffers (the evidence in finding 3).
- **Note:** what D3D12 shows is Renut's translation, so a fault confirmed on D3D12 needs one Vulkan run as well
  before it counts as general.

## 6. A recording on a device of its own claims every float constant: the engine's own registers must stay out

- **Tag:** RENUT (any game that records on its own device and loads per-mesh constants into the title ring before
  RunCommandBuffer), XDK-21250 (the GPU-owned-constant pattern), NCAA-ONLY (the switch). **Status:** fixed, verified
  (out/pc_runs/owned1), commit 930828ee.
- **What:**
  - NCAA records each mesh's draws once, on a no-hardware device (A64C0000), with inherit tags 0.
  - Each frame, per mesh, it loads the mesh's matrices with the slot layer (finding 3) into the title device and runs
    the buffer. A histogram over 700,000 slot calls: all on the title device, none while recording. The bones are
    slot 5 (c0, 32-152 registers), the per-draw block slot 0 (c156, 36), plus c192, c204, c208, c212, c232, c244.
  - BeginCommandBuffer sets m_Pending to NOT(inherit tags), so with tags 0 every float group is dirty. The original
    D3D does the same, and its draw flush (8246A718) writes pending groups from the shadow. So on the console those
    registers must be GPU-owned (the XDK's GpuOwn*ShaderConstantF: D3D never sends them).
  - Renut's first recorded op takes set.vs (every group), and the replay copies them over the running device's image,
    which held the right matrices. Every replayed skinned draw got the recording device's empty c0-c151 and c156-c191.
- **Symptom:** the stadium (immediate draws) drew, but the players, the backdrop and every other replayed mesh did
  not. In the D3D12 capture rdc3, 242 of the frame's 414 draws had all post-VS positions 0. Event 336's constants
  were exactly the recording device's: c152-c155 and c212-c217, nothing else.
- **Found / verified:**
  - "draw sources: 79,548 immediate, 157,784 replayed" in 10 s.
  - The slot histogram (hist1), with the recording device never recording at a slot call (ring1).
  - First-op logs (owned1): 23 of 24 first ops claim 060007FB instead of FFFFFFFFFE0007FF.
  - owned1's screenshots: QB #10, the centre, a defender, #4 and the stadium backdrop drawn.
- **Fix (app code):**
  - `hooks/state.cpp` collects the groups the slot code loads, as the "owned" groups.
  - `D3DDevice_BeginCommandBuffer_hook` (`hooks/device.cpp`) clears those groups from the recording's pending words,
    behind `ncaa14_owned_constants`, on by default.
  - A register the game really sets while recording still marks itself pending through the guest's own D3D code.
- **Ruled out:**
  - `banjo_renut_replay_inherits=true` (inherit1, rdc4): no change, the same 242 zero draws. The replay already
    starts from the running image, and the first op's groups overwrite it.
  - Keeping the float pending words as they were before Begin: no change either.
- **Limit:** a recording made before the engine's first slot load still claims every group. That happened once in
  owned1, at boot (probably a front-end buffer). Seeding the owned set from the slot table at boot would close it.

## 7. The field texture is built on the GPU, resolved, then compressed by the CPU: Renut never writes it back

- **Tag:** RENUT (resolve readback), NCAA-ONLY (the field). **Status:** fixed (the user chose readback). The first
  version, whole-texture copies of level 0, is commit 8c33f00e; the rect readback below is commit 14df6486 (see
  finding 8 onward).
- **What:**
  - At the start of a game, NCAA renders the field into a 1024x2048 k_8_8_8_8 target (A69E1470). It resolves that
    into texture B5CF3830, with mip levels 1-3 by rects, plus a 1024x256 surface (A6ABA030) at (1024,0).
  - The field draw samples a 1024x2048 **BC1** texture, not that 8888 one. Something between the resolve and the draw
    makes the DXT1 copy, presumably the CPU reading the resolved memory and compressing it (to confirm: the
    compressor's address).
  - Renut keeps resolve results on the host GPU and does not write them back to guest memory (only
    `sasrt_renut_resolve_readback`'s 1x1 float textures). So the CPU compresses zeros.
- **Symptom:** the playing field is black in a game (the crowd, players, posts, sky and HUD draw), in every exhibition
  so far.
- **Found / verified:**
  - D3D12 capture rdc5 (gameplay, 215 s): a field pixel's history ends at event 14055 (189 indices, pixel shader
    output 0,0,0). Its textures include BC1 1024x2048, BC1 512x512 and BC3 256x512, all exactly 0 (min = max = 0),
    with no writes in the capture.
  - fieldtrace1 (`banjo_renut_diag_resolve_trace`): the resolve chain above, once per game.
- **Fix (app code, `render/draw.cpp`, `ncaa14_resolve_readback`, on):**
  - Every resolve into a 2D k_8_8_8_8 destination at 1x has its own rect copied to a readback buffer (48 MB a frame
    slot), any level. When the slot completes, the rect is written into the guest level's layout: tiled offsets,
    the packed tail and the fetch's endian swap.
  - Red and blue are exchanged back where the destination's view exchanges them (`view_swap_red_blue`). Without
    that, Alabama's crimson came out purple.
  - Left out: screen-derived sizes (1280x720 and its halvings), and a destination resolved in each of the last 60
    frames (the GPU's own every-frame targets, like the crowd's, about 1 MB a frame). The CPU reads neither.
  - Cost, logged every 10 s ("resolve readback bytes"):
    - Run lf1: about 82 MB while a game loads, the most in one frame 18.9 MB.
    - In play, bursts as players' composites are made again (158 MB in one 10 s window, 287 KB a frame on average).
    - 1.16 GB over the first 16,000 frames. Worth measuring on the Switch.
- **Verified:** the user confirmed the field, the turf, the bench players and the stadium (2026-12-08).

## 8. A resolve into level n landed in level 0's top-left corner: the crowd flickered

- **Tag:** RENUT (any game that resolves into a destination's smaller levels). **Status:** fixed (`ncaa14_resolve_levels`,
  on; commit 14df6486).
- **What:**
  - A colour resolve destination got one host level, and every resolve path wrote at the level's coordinates into
    level 0.
  - NCAA resolves its crowd textures every frame: 2048x256 with levels 0-3, and 512x512 with levels 0-4. Each
    smaller level overwrote level 0's corner, so the stands changed colour from frame to frame.
- **Fix:**
  - `textures.cpp` Create: a 2D destination at 1x gets its fetch's levels.
  - `draw.cpp`'s colour resolve copies a level-n resolve into level n: directly when single-sampled, through the
    staging image when multisampled, and converting through the staging image when the destination keeps another
    format.
  - plume's Vulkan framebuffer takes a level-0 view of a multi-level colour attachment (`plume_vulkan.cpp`
    `colorLevelViews`). Before, the attachment's view covered every level, which Vulkan rejects. deko3d already uses
    mipLevelOffset.
- **Left, then fixed (2026-12-09, build 45, `ncaa14_resolve_levels_convert`, on):** a level resolve into a destination
  kept in another host format was left out and counted: NCAA's 256x256 (7 levels) and 64x64 (5 levels) 8_8_8_8
  targets, kept R16G16B16A16_UNORM on the PC (the log's "format 11 / 20" is host 11 R16G16B16A16_UNORM against the
  surface's 20 R8G8B8A8_UNORM, not a float format), 84 level resolves a load. The converting path draws into a
  staging image first (ResolveStagingLocked, a shared scratch target), and DrawResolveCopy refuses a destination not
  marked as a colour target: GetScratchTarget created it with RENDER_TARGET but left `render_target` false.
  textures.cpp marks it now. f_left (build 46): 16,384 level resolves copied, 0 left out; the user watched the run:
  "looks exactly as its supposed to". On the Switch ("Game" precision) those targets are 8-bit, so this path never
  ran there.
- **Verified:** the user: "the crowd looks good now".

## 9. A fence completes once the render thread has recorded the work, not once the GPU ran it

- **Tag:** RENUT, SDK (mirrors rexglue-sdk 3dcc18b, "resolve readback exact and fence-ordered", which defers guest
  fence writes in Xenia). **Status:** fixed (`ncaa14_fence_waits_readbacks`, on; commit 14df6486).
- **What:**
  - Renut's QueueFenceCompletion completed a guest fence when the render thread reached it.
  - A CPU waiting on that fence, to compress the resolved memory, could read it before the host GPU had copied the
    rect back.
- **Fix:** `SettleReadbacksForFence` (`draw.cpp`), called from `render_thread.cpp` after SettleExportsForFence. Before
  the fence completes, any pending rect readbacks are submitted, waited for and written into guest memory.
  - Run fw1: 1,320 such waits in a game.
- **Note:** it did not change the jersey numbers (finding 10 was their cause), but it orders the readback the way the
  console does.

## 10. XenosRecomp did not translate getGradients: its destination kept its old value

- **Tag:** RENUT (XenosRecomp; any game whose shaders use getGradients), XDK-21250 (the shader compiler emits it for
  ddx/ddy pairs). **Status:** fixed (`shader_recompiler.cpp`; `RENUT_RECOMP_GRADIENTS=0` in the translator's
  environment leaves it out as before; commit 14df6486). The shader cache is made again; codegen is not rerun.
- **What:**
  - ShaderRecompiler::recompile(TextureFetchInstruction) returned early for every fetch opcode except tfetch,
    getWeights and getCompTexLOD. getGradients wrote nothing, so its destination kept what the register held.
  - NCAA's jersey shader (hash 07e2a9512a74fdd0) takes the number's alpha times 1 - sat(|gradient| sum): a fade with
    screen-space size. On the 360 that is near 1 close up. Here the register held the atlas UVs, (0.347, 0.333) at a
    pixel of a "5", so the alpha was 0.32.
- **Symptom:**
  - Jersey numbers faint for most teams.
  - Digits near the atlas's top-left (0, 1) looked crisp: Alabama's "10".
  - Digits further in looked faded, and the lower-right parts of a digit faded most ("unfinished" numbers).
- **Found / verified:** D3D12 capture rdc10_coin, RenderDoc pixel debugging of event 912 at (463,335): `_2434` =
  sat(|_2265| + |_2267|) = 0.68, and `_2265` / `_2267` are the atlas fetch's UVs.
- **Fix:** getGradients writes (ddx_coarse(s.x), ddy_coarse(s.x), ddx_coarse(s.y), ddy_coarse(s.y)), as Xenia's DXBC
  and SPIR-V translators do, and zeros in a vertex shader. setGradientsH/V (register gradients) are still not
  translated.

## 11. A multi-level resolve destination's levels the CPU writes stayed black

- **Tag:** RENUT. **Status:** fixed (`ncaa14_resolve_levels_from_memory`, on; commit 14df6486).
- **What:**
  - With finding 8, a destination has its guest levels, but only the levels a resolve wrote have content.
  - NCAA's 512x512 jersey number mask is resolved into level 0 only. Its levels 1-4 were zeros in captures rdc9 and
    rdc10; on the console they are whatever guest memory holds.
- **Fix:** `HostTexture::levels_resolved` marks each level a resolve wrote. When the texture is sampled,
  `FillUnresolvedLevelsLocked` (`textures.cpp`) fills the others from guest memory, at most once a frame and only when
  a hash of their bytes changed. The texels come untiled, with the fetch's endian swap and red/blue as in the view.
- **Note:** the mask is sampled with a -10 LOD bias, so this was not the numbers' cause (finding 10). It makes those
  levels the console's.

## 12. The "exponent adjust ... which Renut does not apply" line was stale

- **Tag:** RENUT (tooling). **Status:** fixed (commit 14df6486).
- **What:** `sasrt_renut_texture_exp_adjust` (on by default) applies the fetch's exponent adjust: draw.cpp puts dword 3
  bits 13-18 into the texture index's bits 20-25. The 10 s line still said Renut ignores it. It now says whether it
  is applied, at info level.
- **Note:** rexglue-sdk 3dcc18b fixed the same field for Xenia's SPIR-V translator (word 3, not word 4). Renut already
  reads word 3.

## 13. A Switch build without NVK still linked zlib

- **Tag:** BASE-TOOL. **Status:** fixed (this commit).
- **What:** with `REXGLUE_SWITCH_NVK=OFF`, two places still linked `z` unconditionally:
  - plume's no-NVK branch (`app/thirdparty/plume/CMakeLists.txt`);
  - the no-NVK `rex::nvk` interface library (`sdk/cmake/rexglue_switch.cmake`).
  A devkitPro without the switch-zlib portlib stopped the link at `cannot find -lz`.
- **Fix:** both link `z` only when `portlibs/switch/lib/libz.a` exists, as they already did for zstd. Nothing in the
  link needed zlib: no undefined references after the change.

## 14. Stock Ryubing rejects the current-process pseudo-handle in the guest memory calls

- **Tag:** SDK (emulator only). **Status:** fixed in the emulator: ryubing-nx patch 1 (findings 15).
- **What:**
  - A homebrew NRO in Ryujinx has no loader, so `envGetOwnProcessHandle()` is invalid. guest_memory_switch.cpp
    `Proc()` then passes `CUR_PROCESS_HANDLE` (0xFFFF8001) to `svcMapProcessCodeMemory`, `svcMapProcessMemory` and
    `svcSetProcessMemoryPermission`.
  - Ryubing 1.4.0 (D:\ncaa14\tools\ryubing) answers InvalidHandle (0xE401), so the first commit fails and
    `Memory::Initialize` cannot take the XEX range. Ryujinx logs `MapProcessCodeMemory() = InvalidHandle`.
  - Katamari's notes ran on "the user's patched Ryubing", which accepts the pseudo-handle.
- **Tried, then reverted** (runs menu2-menu10): a real handle by sending the pseudo-handle to the process itself as an
  IPC copy handle.
  - Sync request, server end on its own thread: the thread start deadlocked while the first commit held the guest
    memory lock (made before the lock, it ran).
  - Async request with a user buffer, one thread.
  - Both deliver a fixed `00000000 0000080C 0 0` to the server end, with no copy handles, even with the server header
    cleared. Ryubing does not carry guest-to-guest messages as HOS does.
- **Console:** not affected. hbloader gives the real handle.

## 15. ryubing-nx: the emulator for the Switch ports, patch 1 (the process pseudo-handle)

- **Tag:** TOOLING. **Status:** built. `D:\devtools\ryubing-nx`: Ryubing 1.4.0 from the official repo
  (git.ryujinx.app/ryubing/ryujinx, tag 1.4.0), branch `nx-ports`, one commit per patch (the list is in
  `docs/nx-ports.md` in that repo).
  - Setup: .NET SDK 10.0.303 in `dotnet\` (Microsoft's signed dotnet-install.ps1). NuGet packages and caches, the
    CLI's home and NuGet's user config all under the folder (`build.ps1`), nothing on C:.
  - Build: 2 min 36 s from clean, 49 s after a patch, 0 warnings.
  - `tools/run_ryujinx.ps1` uses it by default; `-Stock` runs the stock 1.4.0.
- **Patch 1 (commit c5b92ae):** SetProcessMemoryPermission, Map/UnmapProcessMemory and Map/UnmapProcessCodeMemory
  resolve the current-process pseudo-handle (`GetKProcess`, as Ryubing's other process syscalls already do).
  - Fixes findings 14: run nx1 passed guest memory setup and ran the game's code.
  - **Upstream:** yes. An accuracy fix: HOS's kernel accepts the pseudo-handle in these calls.

## 16. A negative D-form displacement from a near-null pointer read below the guest window on the Switch

- **Tag:** SDK (codegen template and the Switch views; the console too). **Status:** fixed (this commit).
- **What:**
  - With `dform_disp_split` (renut_config.toml), the Switch's D-form address is `base + zext(reg) + disp`, with no
    32-bit wrap. The template said a crossing of 2^32 "is a guest fault anyway".
  - On the 360 (and the PC form, `(u32)(reg + disp)`) it is not: `lwz r9,-4(r9)` from r9 near 0 reads 0xFFFFxxxx.
    NCAA's `sub_8247E128` does this: an array's last entry, read before its count is tested.
  - Ryujinx run nx1 faulted in the page below the window (0xD535FF000, window at 0xD53600000), 85 s in.
  - On the console the same access misses every handler (the window's fault-in, MMIO, SEH) and ends in the fatal
    crash.
- **Fix:** `REX_ADDR_D` wraps a negative displacement at 32 bits. d is always a literal, so the choice folds at
  compile time; a positive displacement keeps the split form.
  - Changed identically in sdk/resources/templates/codegen/pch_h.inja and app/generated/renut_pch.h, so codegen and
    post_codegen were not rerun.
  - The PC form is unchanged. The other direction (a positive displacement from 0xFFFFxxxx+) still does not wrap.
- **Second part, the page that address reaches:**
  - Run nx2 then faulted at base + 0xFFFFF000: guest 0xFFFFF000, the last page of the 0xE0000000 view.
  - That view starts 4 KB into physical memory (the 360's offset; map_info's 0x100001000), so its last page lay one
    page past physical memory's end, with no backing. The console's handler commits physical memory only inside it,
    so this was a crash there too.
  - The 360 and the PC wrap it to physical page 0.
  - Fix: `MapFileView` (sdk/src/core/memory_switch.cpp) maps a view that runs past physical memory's end in two
    parts, the overhang from physical 0. The log says "the view at ... wraps: its last 0x1000 bytes from physical 0".
- **Checked:** run nx3 (Ryujinx, 300 s): no fault. Intros, title, attract mode and the first-run Favourite Team
  screen.

## 17. The rect readback read CPU-uncached memory on the Switch, a texel at a time

- **Tag:** NCAA-ONLY (this port's `ncaa14_resolve_readback`, findings 7). **Status:** fixed; the install checked on
  PC (`ncaa14_readback_verify`), the console speed to measure in run 2.
- **What:**
  - Console run 1: the windows of 15-19 fps in play are exactly those with 118-195 MB of resolve readback in 10 s
    (the players' composites made again); the windows without it run 28-33 fps.
  - In them `CompleteRectReadbacksLocked` is 10-20 % of the render thread's samples (profiler reports 11 and 14), and
    the game's main thread waits for it: fence waits (LockResource -> BlockOnFence) and Swap's frames-ahead limit,
    15-26 % of its time.
  - The readback buffer was made without `HOST_CACHED`, so plume's deko3d back end gave it CPU-uncached memory, and
    the install read it 4 bytes at a time, with the tiling formula, the red/blue exchange and the endian switch per
    texel.
- **Fix (app code, render/draw.cpp):**
  - The buffer is `HOST_CACHED`, as the memexport readback is; deko3d's `map(readRange)` drops the range's cache lines
    first, so the reads see the GPU's writes.
  - The install writes 4 texels from a multiple of 4 as one 16-byte store (in the 360's 2D tiling at 4 bytes a texel
    they are contiguous: `x & 3` moves only bits 2-3 of the offset), one `TiledOffset2D` a group; linear rows at
    once; the exchange and the endian swap chosen once a rect (template arguments).
  - `ncaa14_readback_verify` (off) reads every installed texel back and compares it with the old texel-by-texel
    formula. The 10 s readback line now gives the install's ms (the last 10 s and the most in a frame).

## 18. The deko3d colour hand-over left out the rect readback: no facemasks, pale night helmets

- **Tag:** NCAA-ONLY (the interaction of this port's readback with the base's deko3d hand-over). **Status:** fix in,
  but the helmet colour is NOT fixed by it in the emulator (nx14: the fix ran, 864 hand-overs refused, and the night
  helmets stay salmon/pale as in nx9). The facemasks are not judged yet. Console run 2 decides whether the emulator
  differs.
- **What:**
  - Console run 1 and the emulator (nx9): no facemasks on either team, day and night; the helmets pale at night. The
    PC draws crimson helmets and grey facemasks.
  - `banjo_deko3d_color_handover` (deko3d only) leaves a whole resolve into a same-size, single-level texture in the
    target's image instead of copying it: 3200 such resolves a 10 s window on the console, none on the PC.
  - `HandOverResolveLocked` returns before `QueueResolveReadbackLocked`, so a destination it took never reached guest
    memory, and NCAA's CPU made its DXT textures from what the memory held before. It already refused the 1x1
    readback's destinations (`detail::ReadbackDestination`), not the rect readback's. With `renut_handover_seed_dest`
    the first resolve into a destination is drawn (and read back), the later ones handed over: right once, stale
    after.
- **Fix:** the hand-over refuses a destination the rect readback would read back (`RectReadbackWantedLocked`: a 2D
  8_8_8_8 one at 1x, not a screen size, not resolved in each of the last 60 frames). It is copied and read back as on
  the PC. A destination the hand-over takes keeps its every-frame streak, so the crowd's targets stay handed over. The
  count is in the 10 s readback line ("colour hand-overs refused for them").

## 19. PC test runs on D3D12 by mistake: black jerseys, empty stands, half-black turf

- **Tag:** TOOLING. **Status:** fixed (tools/run_pc.ps1).
- **What:**
  - rv2 and rv3base (2026-12-08 evening) showed Alabama in black jerseys, empty stands and half-black turf. rv3base
    was the build without findings 17-18, so the change was not the cause.
  - `renut_gpu_backend` defaults to "d3d12" and run_pc.ps1 passed no back end. gr2 and the user's 14:47 game passed
    `--renut_gpu_backend=vulkan`. Line 5 of each log tells them apart ("Renderer: D3D12" against "Renderer: Vulkan").
  - Renut's D3D12 back end is this port's RenderDoc path only (finding 5). What it gets wrong on NCAA is not looked
    into.
- **Fix:** run_pc.ps1 takes `-Backend` (default vulkan) and passes `--renut_gpu_backend`.

## 20. Run 1's profiling keys freeze the patched Ryubing

- **Tag:** TOOLING. **Status:** found; not fixed (an emulator limit, not a console one).
- **What:**
  - With `banjo_cpu_profiler = true`, `banjo_stall_watch_seconds = 5`, `renut_gpu_profile = 10.0` and
    `banjo_show_fps = true` (run 1's and run 2's console toml), the game stops drawing in Ryujinx. The process stays
    alive and its capture thread keeps ticking.
    - nx10 (with run 2's thread keys): no first frame in 200 s.
    - nx11 (without them): one frame at about 20 s, then 0 fps.
    - nx13 (nx12 plus these four keys, PRMT off): no frame. rex_profile.log stops after its first reports.
  - nx12 (the same NRO, 6b72176d, with nx9's toml and run 2's thread keys, no profiling keys): 60 fps, the attract
    mode plays.
  - On the console the same keys ran a whole session (run 1). Which of the four does it is not separated; the CPU
    profiler, which samples every registered thread every 2 ms, is the likely one.
- **Rule:** emulator runs leave these keys out. Console packages may keep them.

## 21. A guest work item called with its callback already cleared (82A233B8): an intermittent crash in play on the PC

- **Tag:** NCAA-ONLY. **Status:** guarded (build 50, `ncaa14_null_call_skip_lrs`, default "82A233B8"): the race
  itself is not fixed. Not hit in build 50's 7 PC runs (thr7-thr14), so the guard is built but not yet seen working.
- **What:**
  - off1 (build 32, 2026-12-08 22:14, at 213 s in play) and rv2 (19:25): `[bad call] target 00000000 lr 82A233B8`,
    then `[FATAL] Call to invalid or unregistered function at guest address 0x00000000`. Two of about ten PC runs on
    the gr2 route; the same site both times.
  - The code (renut_recomp.142.cpp, the function around 82A23300): after a 64-bit compare-and-swap on the item's
    state it calls the item's function at +8 with +12 and r27, then stores 0 into +8. The function was already 0:
    the item ran twice, or was cleared while queued. A race between guest threads on a lock-free structure.
  - Candidates: the reservation emulation (ldarx/stdcx as a 64-bit compare-and-swap of the value is open to ABA), or
    host scheduling of a guest race the 360 never loses. Not seen yet on the Switch or in the emulator.
  - 2026-12-09 (prof2, build 49, at about 170 s: a third time, the same site). The code read: the only caller,
    sub_82A23798, pops a 64-bit slot whose high word is a counter it increments on every pop and whose low word is
    the item (a tagged pointer: a value compare-and-swap cannot be fooled there, the counter differs). sub_82A23300
    then bumps the item's own 64-bit state (high word: bit 0 a cancel flag, +2 a run count), calls +8 if not
    cancelled, and stores 0 into +8. So the item was not popped twice through the ABA hole; more likely it was armed
    and queued again while its first run was still going, and the first run's store of 0 landed before the second
    run read +8. That is a guest race the 360's timing seldom loses, not a reservation bug. Not fixed: a fix would
    have to change the game's own ordering (for example the store of 0 made conditional on the run count it saw),
    which needs the arming side read first. The `[bad call]` line's ctr is stale (the recompiled bctrl calls through
    r11 without updating ctx.ctr): 8247E820 is the previous item's function, not the failing one.
- **Guard (2026-12-09, build 50; sdk/src/system/function_dispatcher.cpp, `ncaa14_null_call_skip_lrs`):** a call to
  guest address 0 whose return address is in the list (hex, comma-separated; "82A233B8" by default, "" turns it
  off) returns at once instead of the fatal trap. That is what the second run would have done had it read +8 after
  the first run's store of 0 a moment later: nothing (+8 is 0, so there is nothing to call). The caller then stores
  0 into +8 again and goes on. Logged as `[bad call] a call to 0 at lr ... skipped` at the 1st, 2nd, 4th, 8th...
  time. Only an exact target of 0 from a listed site is skipped; every other bad call still stops the game.

## 22. The Switch's "Game" post-processing precision read back NCAA's night map: pale night helmets

- **Tag:** NCAA-ONLY (the rect readback is this port's; the precision key is Renut's). **Status:** fix in (build
  34, `ncaa14_readback_post_targets`, default false); the PC checked; the Switch pending.
- **What:**
  - `renut_post_process_precision` is "High" by default (the PC) and "Game" in app/ncaa14_switch_defaults.toml.
    At "High" every single-sampled 8_8_8_8 colour target of half the screen or less is R16G16B16A16_UNORM
    (graphics_options.cpp SurfaceColorFormat), so its resolve destinations take that format and the rect readback
    (finding 17's, RGBA8 only) never takes them. At "Game" they stay RGBA8 and are read back.
  - Among them a night 256x256 map: two destinations resolved in turn (pages 0D9A6 and 0D60E), then a 7-level chain
    (levels 1-6 into a header whose memory is the first one's). Read back into guest memory, the field players'
    night helmets came out pale white-pink (the sideline players' right).
  - The PC at "Game": game1 and game3 pale; game2 (256x256, 1x1 and 32x32 left out, `ncaa14_readback_skip_sizes`)
    right; game4 (256x256 only left out) right; game5 (1x1 and 32x32 only) pale.
  - The emulator's readback list had exactly these extra destinations (256x256 levels 0-6, 1x1, 32x32) against the
    PC's (nx20 against race1). The race test (`ncaa14_resolve_waits_readback`) did not change the emulator (nx20).
  - Why the readback spoils it (an install or alias fault, or the texture taken again from guest memory) is not
    found. Only the GPU reads these maps; the CPU's composites come from larger targets.
- **Fix:** a resolve whose source is such a target is not rect-read-back, whatever the precision: what the PC at
  "High" does. `ncaa14_readback_post_targets = true` reads them back as before. The resolve itself and the
  hand-over refusal are unchanged (they are still copied on the host, as on the PC).
- **Not explained by it:** the missing facemasks in the emulator and on the console (the PC at "Game" kept them), and
  the PC's own intermittent white helmets at "High" (dl_pc, cap30).

## 23. deko3d left the missing-input stream's elements a constant zero: no facemasks on the Switch

- **Tag:** RENUT (Renut's zero stream on slot 16; plume deko3d's 16 vertex buffers). **Status:** fixed (build 24,
  `ncaa14_deko3d_zero_stream_slot`, default true); the emulator checked (nx26, the user: facemasks back).
- **What:**
  - Renut feeds every vertex shader input a declaration lacks from a stride-0 stream on slot 16 (kZeroStreamSlot =
    kMaxVertexStreams), holding (0, 0, 0, 1) since keflings_renut_missing_input_w1. deko3d has vertex buffers 0-15
    only; plume's pipeline builder leaves an element on slot 16 or above a constant zero (`isFixed`, asura-nx's
    vtxSlotBound) and setVertexBuffers drops a bind there. So on deko3d a missing input read (0, 0, 0, 0).
  - NCAA's close-up facemask (vs C5AB1B2272004AFF, ps 122D40AC9A02BA85) is skinned: position = the four blend weights
    times four bone matrices. Its declaration (stride 24: SNORM16 position, normal, half texcoord, 8_8_8_8 indices,
    all bone 19) has no BLENDWEIGHT0. With (0, 0, 0, 1) the weights pick bone 19; with zeros every position is 0 and
    the draw covers no pixel. Bumper, clips and chinstrap are other draws.
  - Found by: skipping pixel shaders on the PC until the facemask went (fm3-fm8); the draw is issued on the Switch
    with the PC's raster words, vertex layout, first vertices and constants (nx24, `ncaa14_diag_force_ps`, the
    stream dump with its elements); drawn with the depth test ALWAYS it still showed nothing (nx25); the PC with
    `keflings_renut_missing_input_w1 = false` lost its facemasks the same way (fm11).
  - Not it: the depth bias (none: mode control 00018002, both offsets off), the depth mode (deko3d 0..1), the depth
    format (nx23, 32-bit float), the fast path (nx24, every draw on the full path), the 8 alpha-to-coverage shaders.
- **Fix:** on deko3d the layout's zero stream (HostVertexLayout::zero_slot) is the highest of streams 0-15 the
  layout leaves free (slot 16 when all are used); the pipeline takes the slot from its elements (so a layout decoded
  from the pipeline list has it too) and both bind paths bind the zero view there. The PC keeps slot 16 (pixel
  identical). The layout hashes change (slotIndex is hashed): pipeline lists made by earlier builds no longer match
  and are rebuilt; a console package needs its list made again.

## 24. The helmet shell's reflection map compressed from memory the GPU never wrote: pale shells after slow loads

- **Tag:** NCAA-ONLY (the rect readback and finding 22's rule are this port's). **Status:** fixed (build 49,
  `ncaa14_post_dest_zero`, default true); the PC checked with the stalled-read repro; the Switch checked in the emulator
  (nx27, Switch build 26: a night and a day Exhibition).
- **What:**
  - The close-up helmet shell (ps 008DE787CF1D391A) samples a reflection cube, `envMapSampler` (fetch 6: 256x256
    DXT5, 7 levels), and adds env.rgb squared times a Fresnel term. NCAA makes that cube on the CPU, by compressing
    the memory of a 256x256 environment render (finding 22's pair and 7-level chain).
  - The port never puts that render into guest memory. On the PC at "High" its destination is R16G16B16A16, which no
    rect readback takes. On the Switch ("Game"), finding 22's rule leaves it out. So the CPU compressed whatever the
    memory held.
  - After a fast load that memory was fresh zeros: no reflection, crimson shells. After a slow load it held an earlier
    allocation's leftovers (d_slow: 10 of 16 pages one uniform opaque light grey, 565 EF5D). Every shell reflected
    light grey: pale pink to white. The load's speed decided only what that memory held before.
  - The evidence: `[pstex]`'s whole-level hashes (t6 the same in every crimson load and different in every pale one,
    across opponents), `ncaa14_diag_dump_fetch` and a DXT5 decode of the cube, no file read or memexport into it, and
    the env render read back (`renut_post_process_precision = Game`, `ncaa14_readback_post_targets = true`): the cube
    then holds a real stadium environment.
  - Ruled out on the way: the I/O completion order (`ncaa14_io_complete_after_iosb`), the store cards (0 textures
    changed under clean cards), the sampled hash, the readback streak rule, the readback race, a stale host copy.
- **Fix:** a resolve into a post-processing target's destination that is not read back (64x64 or more, not of the
  screen's size or a halving, not resolved every frame) queues a zero rect instead, installed when a readback would
  land, and fences wait for it the same way. Fast loads are pixel-identical (the memory was zeros already). z_slow
  and z_gslow (the 10 ms stalled-read repro, at "High" and "Game"): crimson shells in the tunnel and on the field;
  the cube all zero in all three runs.
- **Switch (nx27, the emulator, Switch build 26):** Time of Day set in the game's own options. 8:00 PM, Auburn at
  Alabama: the tunnel and the field have Alabama crimson with grey facemasks, Auburn white with its stripe and navy
  facemasks (its real helmet). 12:30 PM, LSU at Alabama: the tunnel, the Impact Player close-up and the field have
  crimson and gold, facemasks on. The zero rects were queued at both loads. The emulator's loads are slow (the case
  that made nx26 white).
- **Not done (the user's decision, 2026-12-09):** the faithful look (the env render read back and compressed: the
  stadium reflection the console's own picture has) is wanted, but after the speed work (finding 26) shows results.
  Until then the default stays: crimson shells, no reflection. The readback version (g_on:
  `renut_post_process_precision = Game`, `ncaa14_readback_post_targets = true`) looked pinkish-grey. Why:
  - The shell adds env.rgb squared times a Fresnel term to its crimson base.
  - The cube read back holds the whole environment, and most of it is a bright grey night sky.
  - So the sheen is nearly uniform light grey over every shell, and over crimson that reads as pink.

  Not settled: whether that strength is right. To check when the work is taken up:
  - the readback's colour conversion against a Xenos resolve of that target (format, gamma, exponent bias): a
    brighter-than-real environment gives a stronger sheen;
  - the 7-level chain whose levels 1-6 resolve into memory that aliases the first destination (finding 22): read back
    in the wrong order, the CPU compresses a mix of levels;
  - a reference picture of the Xbox 360's own close-up shells.

## 25. A timed input script cannot follow the emulator's menus: presses sent live instead

- **Tag:** SDK (rexglue's input_script; any port's test routes). **Status:** added (Switch build 26,
  `input_script_live`, default empty).
- **What:** an `input_script` route is timed in seconds from the first pad read. In the emulator, the menus' timing
  varies from run to run: nx18 and nx19's main menu took no press until about 170 s, so the presses before then were
  lost and the rest of the route went to the wrong screens (the Skills Trainer, Ultimate Team).
- **Added:** `input_script_live = "<file>"`. The file is read twice a second. Each new line is an `input_script` list
  whose times count from when the line is read (`0:A@3r` presses A now, held for 3 of the game's pad reads). While it
  is set, user 0 has a pad, as with `input_script`. With the run's captures every 4 s, each press is sent only after
  the newest capture shows the screen it is meant for (nx27: 45 lines, none missed, no screen skipped). In Ryujinx
  the file is on the SD's host folder (`sdmc:/switch/ncaa14-nx/live_input.txt`); tools are scratch scripts, not
  committed.

## 26. NCAA's game time is counted in ticks of fixed-rate loops: a loop that cannot keep its rate is slow motion

- **Tag:** NCAA-ONLY (the game's own design; the port's part is only how much CPU it gets). **Status:** found
  (2026-12-09, PC); the console's failing condition found (run 3: the 30 Hz loop starved of CPU); the lead fix a 30 fps cap (PC proxy), console test pending. Measured with `ncaa14_loop_report` (build 51, default on: a log line only).
- **What:**
  - NCAA runs four `GameKernel::Loop` objects (pointers at 83E48430, 34, 38, 3C; the timer module 82AAF808-82AB02A8,
    the vtables at 8201CDF4, 8201DF40, 8201CE40, 8201CE8C). Each ticks when its timer says a period has passed
    (tick 82AB0158, wait 82AB01D8: 1 ms sleeps while 2 ms or more remain) and hands its step a dt by its mode (+44:
    0 the fixed period, 1 the elapsed time, 2 elapsed capped at +80). The catch-up debt (+96) is capped at one period,
    so a loop that falls behind does not catch up: the time is lost.
  - The loops (PC, normal play): 83E48430 mode 0 at 60 Hz; 83E48434 mode 1 at 65 Hz (the render loop, the thread
    that calls Swap); 83E48438 mode 0 at 30 Hz, **the game's simulation** (corrected 2026-12-09: its step is
    sub_824F9EA8 -> sub_82B68A20 -> sub_82835178 -> sub_82B656B0, the F8000174 thread of prof4 and stk1, 71-80 % of
    that thread on the PC; sub_824F9EA8 is the gate's producer, below); 83E4843C mode 1 at 60 Hz. All tick at their
    rate (59.9-60.2, 59.7, 30, 60 a second). In the menus the game sets the third loop to 60 Hz.
  - The render loop's step gets a fixed dt whatever its timer measures: sub_8250F6B0 latches the first frame's dt
    (+220 of the subobject at +176, flag +224) and writes latched x scale (+216, 1.0) into the timer's +116 every
    frame (found with a hardware write watch). 15.82-15.92 ms on the PC, depending on the run.
  - One logical core (loop6, as aff1): the 60 Hz sim 23-41 ticks a second, the 30 Hz loop 20-29, the render loop
    40-54. The game clock 0.6-0.8x and the play clock 0.65-0.79x: what the console shows.
  - A render-loop throttle (loop5, 27-45 ticks a second) and a 22 ms render delay (loop2: the render loop 35 a
    second, the other three at their rates): the clocks keep real time (loop5's captures).
  - Setting the 60 Hz and 30 Hz loops to mode 2 from outside (loop7, loop8, scratch setword.py; dt then the real
    elapsed time, 30-46 ms) on one core did not bring the clocks back (0.6-0.8x): the game counts ticks, not dt.
  - The 30 Hz loop and the render loop are paired through a gate (the object at 83E488EC):
    the 30 Hz loop's ready check (824F0B48 > 82B4E528) passes when the gate's counter +0 is above 0 (or
    its elapsed time reaches a threshold), the render loop's (824F09E8 > 82B4E5F0) on counter +4. So the 30 Hz loop
    ticks at most about once per render frame.
  - The emulator (nx28, Switch build 27, in the game): the 60 Hz sim 44-57 ticks a second, the render loop 7-24,
    **the 30 Hz loop 3-20, at or under the render loop's rate**; nx27's game clock was 0.23x. In the menus all four
    keep their rates (the third loop's rate field reads 60 there).
  - Every run fits "game time = the 30 Hz loop's ticks / 30": cap20 (render 20, 0.67x), thr12 and loop5 (render
    about 30, 1.0x), loop2 (render 35, the 30 Hz loop 30.0-30.2, 1.0x), one core (the 30 Hz loop itself starved,
    20-29: 0.65-0.79x), the emulator (3-20: about 0.23x).
- **So:** game time runs at real speed only while the render loop makes at least 30 frames a second **and** the 30 Hz
  loop gets the CPU for its own steps. The emulator fails the first (GPU-bound at 7-24 frames). The console at 36-47
  frames and 0.36x must fail the second (CPU), or both: its `ncaa14_loop_report` lines will say which. A timing
  patch (more catch-up ticks, or dt) does not help a loop whose step costs more than its period; the fixes are the
  steps' and the frame's cost (hot functions, PGO, the GPU path) and thread placement.
- **The gate (2026-12-09):** the 30 Hz step sub_824F9EA8 starts by clearing +0 (82B4E5A8) and setting +4 (82B4E5C8);
  the render step sets +0 at its end (8250F7AC, 82B4E698) and clears +4 (8250F6D4). The ready checks wait on them
  (or 0.1 s, 82033E18) only while the gate's +12 is set; in PC play it reads 0 (scratch gate.py), so the loops are
  not in lockstep there.
- **Console run 3 (2026-12-09, Switch build 27, handheld, four cores; out/console_runs/run3):** one launch; the night
  game at CPU 1785 MHz, the day game at 1963 (the log's clocks), GPU 768, memory 1600.
  - **The frame rate holds, the 30 Hz loop is starved.** In play: night 1785, 22 windows: 40.5 fps, the 30 Hz loop
    17.4 ticks a second (0.58x; 10.3-28.0); day 1963, 18 windows: 42.8 fps, 20.9 (0.70x; 12.7-29.0). The 60 Hz and
    the fourth loop keep 58-60, the render loop's latched dt 15.82 ms. The user's stopwatch: 10 play-clock seconds in
    18-24 s at both clocks.
  - The main loop ("NCAA swap", alone on core 0) is 90-100 % busy in play (21-22 ms of CPU a frame). The simulation's
    thread (1137, "XT@82FFA450#3DD") runs 34-56 % with no idle sleeps (menus: 551 short sleeps a second). The more
    the main loop works, the less the simulation gets: swap 96-100 % -> the sim thread 34-40 %, the 30 Hz loop 10-14;
    swap 69-83 % -> 53-56 %, 25-28. 1963 MHz bought more frames (45-50 fps), not more game time.
  - The main loop's samples: 45-49 % NCAA's own D3D-layer code (sub_8244xxxx-8249xxxx, flat: the top, sub_8246B6C8,
    4.5 %), 17-18 % Renut's capture (CaptureDelta, QueueDraw, SetStreamSource, SetTexture), 14-15 % other game code.
- **The 30 fps cap (cap1, PC, build 51, `--frame_cap=30`, the process on one logical core for 120 s of live play, as
  loop6/aff1):** the 30 Hz loop 25.7-30.1 ticks a second (mostly 29.6-30.1; 0.86-1.00x) where loop6 (uncapped, one
  core) had 20-29 (0.65-0.79x). The cap gives the main loop's spare frames to the simulation. Console test next
  (`frame_cap = "30"`, a toml key: no build); a presentation setting, so it is the user's decision for release.
- **Console run 4 (2026-12-09, Switch build 29, 1785 MHz handheld; out/console_runs/run4):**
  - Launch 1 (`frame_cap = "30"`, night): 28-30 fps in play, the 30 Hz loop 16.7-27.7 ticks a second (mean about
    21: 0.70x; run 3 at 1785: 0.58x). The user: slow motion reduced a lot but still there, about 75 %; menus less
    responsive at 30 than at 60.
  - (Corrected in finding 31: the sampler's "running" means it ran at some point in a 2 ms sample; its real CPU in
    run 6 was about 55 % of a core, so it is held off its core, not CPU-bound.)
    With the cap the simulation's thread ("NCAA sim", now named) is CPU-bound in its own code: 88 % of its samples
    running, 86 % of those outside system calls; its job spin-waits (sub_82488530 -> sub_82A21FC0) about 6 % of its
    time; asleep ahead of its tick 0.9 s in 30 s. 80 % of its samples are game code, 4.7 % the register save /
    restore helpers, and flat: the top 200 functions 51 %, the top 500 73 % (the main loop's: 78 % and 93 %).
    About 32 ms of CPU a tick against the 33.3 ms period: it needs its code about a quarter faster.
  - Launch 2 (the cap plus "NCAA sim" at 0x2E on cores 2-3): boot 1 froze at the title's START, boot 2 in the day
    game's opening; boot 3 played (0.75-0.95x, mean about 0.86x). Boot 2's last report: the simulation's thread 83 %
    of its samples in sched_yield from sub_82A21FC0 <- sub_82488530 <- sub_8355EFC0 (a wait for a job's counter),
    its 30 Hz loop at 0 ticks while the render loop kept 30 frames. **A priority inversion:** the spin-wait yields
    (sched_yield gives the core only to threads of its own priority) and the job it waits for sits with a worker at
    0x3B behind it on cores 2-3 (cores 0-1 held by the main loop and the render thread). Raising the simulation above
    its workers is unsafe; not used again.
  - The cap in play only: `ncaa14_play_frame_cap` (build 30; default 0): the cap while the 30 Hz loop runs at 30 Hz,
    none in the menus (60 Hz there).
- **Next, the simulation's code (2026-12-09):** this port had no machine copies (app/src/cpu/hot/localized_bulk.txt
  empty). The bulk list from runs 3 and 4 (out/hot_profiles: banjo_profiler.log play reports converted to the SDK
  sampler's form by banjo2rex.py; tools/switch_hot_bulk.py's default rules): 4,439 functions (1,885 small and 461 tiny
  leaves left out); BANJO_HOT_SHARD_COUNT 12 -> 36 (about 1.7 GB a compile at -j4); app/config/hot_functions.txt the
  300 hottest (hot_layout). post_codegen in full; then the PC verify run (the copies against the originals) and the
  Switch build (copies in place). post_codegen_6: 4,436 copies in 36 shards, 3 left out (switch bodies the tool does
  not know). [TOOLING] `switch-cpu-profile.py --hot-list` writes bare addresses (82BBCF00) and hot_layout.py matches
  the definitions' names (sub_82BBCF00), so its first run declared 0 of the 300 hot. The list now carries the sub_
  prefix; hot_layout.py run again on its own: 300 declared.
- **PC build 52, the verify runs (copies hooked, every call guarded):** verify_bulk1 (400 s) never left the loading
  screen (the guard makes the game far slower): 1,916 copies reached, 0 differences. verify_bulk2 (900 s, A every 15
  s, into play): 3,661 of 4,436 reached, 647 million calls compared, **3 differences**, each repeated over the guard's
  3 passes, each copy switched off:
  - sub_82A82A58 (a float to a float16 through a stack vector, then its 2 bytes stored): the copy wrote 00 00 for 1.0
    (3C 00). [BASE-TOOL] tools/ssasr_native_gen.py's raw rewrite (an lvx and a later stvx of the same register
    copied as bytes, run on every copy by ssasr_copy_rewrites.py) ends a span at a write of the register, but knew the
    element views u8 / u32 / f32 / u16 (stores) only: a vpkd3d128's `v.u16[n] =` and a vctsxs's
    `store((m128i*)v.s32, ...)` did not end it, and the stvx stored the loaded bytes. 8 spans in 5 copies:
    sub_8246B6C8 and sub_83231880 (the 3rd and 2nd hottest), sub_82506AF0, sub_82A82A58, sub_833224C0. Fixed:
    every view (u8 s8 u16 s16 u32 s32 u64 s64 f32 f64) ends a span. None of these copies ever reached the console
    (build 29 had none).
  - sub_8245AEE0 (vector maths, 80 bytes out): one float stored with the other sign bit (FF.. for 7F..), as a NaN's
    sign: the guard takes that as the same in registers, not in memory. Left out of the list (pixel-identical first).
  - sub_82FF6A00 (memcpy, the hottest function; 202,968 bytes): one byte at +66,987 differs (99 for 00) after 6.9
    million equal calls; the first 66,986 bytes equal, no vector or stack rewrite in it. First read here as a race;
    **wrong**, see verify_bulk3 below: the destination is in the store cards, after a failed physical allocation.
- **post_codegen_7 (19:11-20:03), the fixed rewrite:** 4,435 copies in 36 shards (3 left out), 2,477 vector copies
  as bytes (2,484 before: the 7 spans a write now ends, of 8; the eighth's copy, sub_8245AEE0, is out of the list),
  hot_layout 300 of 300. A scan of every copy for a raw store after a write of its register in the same span: none.
  [TOOLING] PC build 53 stopped at once: clang's precompiled header had recorded renut_pch.h with an older time than
  the file's (18:02 against 18:04:44, a write around build 52's start, most likely the hand-run hot_layout.py), and
  ninja does not rebuild a .pch for that. The fix: delete app/out/pc/CMakeFiles/renut_recomp.dir/cmake_pch.hxx.pch
  (build 54). Run a post_codegen step by hand only before a build starts, never while one runs.
- **verify_bulk3 (PC build 54, 900 s into play):** 3,664 of 4,435 copies reached, 648 million calls compared, 1
  difference: sub_82B736F0 with the same inputs as verify_bulk2's sub_82FF6A00 (to 0x60004 from 0xBE85BBE0, about
  200 KB; the first difference at +66,667, last time +66,987). Two different functions on the same copy at the same
  depth. **Corrected (2026-12-09 night): not a race, and not "the copies pass".** Both runs had no toml, so Renut's
  record heap took its default 64 MiB and guest physical memory ran out (454 "physical memory not available" in each,
  the heap "free 0 pages", finding 2). Just before each difference D3D failed a 206,640 / 202,968-byte allocation,
  AllocPhysical returned 0 and the game copied the texture to 0 + 0x60004. Guest bytes 0-0xFFFFF are the store cards
  (page P's card at guest P), so every thread's card marks (zero bytes) land in the copy while the guard compares it:
  verify_bulk3's original=0x00 is such a card clear. The copy is not at fault; the exhausted heap and the null-based
  write are real bugs (finding 2, now fixed in the port's default). The guard now says so when a differing byte is
  in the cards. These runs did not see the run5 crash (finding 27): that was the Switch's exception return.
- **verify_bulk4 (PC build 55, the 16 MiB default, verify_bulk3's route, 2026-12-09 22:40-22:55):** "Record heap: 16
  MiB", 0 "physical memory not available", 3,601 of 4,435 copies reached, 683 million calls compared, **0
  differences** (1,355 differed once and not when repeated, the guard's usual category for memory another thread
  changed between passes; 321,268 NaN-sign-only register matches).
- **The simulation's system calls (run 4's reports 4-7, 42,710 "NCAA sim" samples; not in the copies batch):** 13.6 %
  of its samples, in four kinds:
  - svcSleepThread 7.7 %: the job spin-wait's yields (sched_yield <- rex::thread::MaybeYield <- sub_82A21FC0 <-
    sub_82488530, from sub_8355EFC0, sub_83BBD188, sub_830D46D8 and sub_830F2B38; about 45 % of the system-call
    samples, 6 % of the thread), and the loop timer's sleep ahead of a tick (KeDelayExecutionThread <- sub_83080C80 <-
    sub_82AB01D8; 27-40 % of the system-call samples in three of the four reports; idle, mostly in the menus).
  - svcArbitrateUnlock / svcSignalProcessWideKey 5.0 %: the simulation waking other threads (mutex releases with
    waiters, condition signals: its hand-over of jobs to the workers).
  - Event waits (NtWaitForSingleObjectEx <- sub_824B9FB0 <- sub_82B6E310 <- sub_82A235E0) about 1 %.
  - svcCancelSynchronization 0.6 %, svcWaitForAddress 0.3 %.
- **The spin-wait itself:** sub_82488530(waiter, 0, 0, -1) loops while the high word of the 64-bit word at
  [waiter+4] equals [waiter+8] (a generation saved when the wait began); each pass calls sub_82A21FC0 with no
  predicate and no sleep, whose `or r31,r31,r31` (the Xenon's low-priority hint) the codegen's spin_hint_yield makes
  rex_spin_hint -> MaybeYield (16 sched_yield calls within 20 us each, then 100 us sleeps: switch_yield_backoff).
  A completed job adds 1 to that high word in sub_82A23798 (ldarx / stdcx. on [r3], tail call to sub_82A23300).
  The same loop runs jobs itself while it waits when byte [[waiter+4]+16]+4000 is set (sub_82A23410 /
  sub_82A25220), and after a long wait calls the function at 83E9058C, if there is one.
- **Can it block instead?** Yes, without changing what the game computes: a hook on sub_82A23798 that wakes the
  address after the original's store, and a hook on sub_82488530 that, when the wait has no predicate and does not
  run jobs itself, sleeps on the word (svcWaitForAddress, with a short timeout as a safety net for a writer the hook
  does not cover) until the high word moves, then calls the original (which then finds the condition met). A blocked
  thread holds no core, so this cannot cause run 4's priority inversion. Not done yet:
  - Both functions are in the copies list. A hook keeps a function out of the copies only when post_codegen sees it,
    so this needs the next post_codegen (to batch with PGO's).
  - The gain is bounded by the yield's share, about 6 % of the thread. It helps only where a yield gives the core to
    another thread for a whole time slice, or where the worker it waits for shares its core. The simulation's own
    code (80 % of its samples) stays the main cost.
  - Still to read at run time: whether the job-running flag and the long-wait function are in use in NCAA.

## 27. A linker veneer in the Switch exception return clobbered x16: run5 crashed after the EA SPORTS video

- **Tag:** SDK (sdk/src/core/exception_handler_switch.cpp: any port whose image grows past 128 MB). **Status:** fixed
  (0b2ed3c6), Switch build 31 to verify; tools/check_exc_veneers.py checks every Switch link (tools/build_switch.bat).
- **What:** the exception entry ended with `bl svcReturnFromException`. ReturnFromException takes x0-x8, lr, sp, pc and
  pstate from the exception frame but x9-x28 from the registers live at the svc. Build 30's machine copies grew the
  image so that libnx's svc stubs (0x865a16c) were beyond a bl's reach from the entry (0x55f718); the linker routed the
  call through `__svcReturnFromException_veneer` (`adrp x16; add x16; br x16`), so every resumed fault (a watched-page
  read emulated through the shadow, a lazily committed physical page) returned with x16 = the stub's address. Run 4's
  image was small enough for a direct bl; the emulator did not show it.
- **Symptom:** console run5, both launches: after the EA SPORTS logo, a fault in sub_82B736F0 (memcpy's copy) at
  `ldr w8,[x1,w25,uxtw]`, guest 0xBFE00000 ("Unhandled guest physical read fault ... region BFE00000+1F0000"), for a
  40 KB memcpy(0xE57F5000, 0xBF564094, 0x9FD8) under the intro video's decoder (sub_836BF558 <- sub_8369F978).
- **Found / verified:** x16 is that copy's 128-byte block counter. The dumps' x16 (image+0x8648DF0 / +0x8648DEE)
  are 0x865a16c minus 70,524 / 70,526 decrements: x16 was set to the stub's address once by a resume, then counted down
  9 MB past the 40 KB copy until the source left mapped memory. objdump of build 30: `55fa6c: bl 7f01af0
  <__svcReturnFromException_veneer>`; run 4's: `22524c: bl 773f0ac <svcReturnFromException>`. svcGetInfo (x9-x21
  saved around it) and svcBreak (never returns) had veneers too, harmless there.
- **Fix:** the entry issues `svc 0x28` / `svc 0x29` / `svc 0x26` itself; nothing on the fault/resume path branches to
  a far symbol. check_exc_veneers.py fails the build when __libnx_exception_entry or RexResumeFromException branch out
  of themselves, or RexExceptionReturnEntry to anything but __libnx_exception_handler (it flags run4's and run5's ELFs).
  The other hand-written assembly (fiber_switch.cpp's swap and entry, resume_ctx.h) keeps no value in x16/x17 across a
  branch. Not a copy-tool error: the copies only made the image big enough.
- **Lesson (the user's):** treat every difference the copy verify finds as a real bug until proven otherwise. The
  memcpy difference was first written off as a race (finding 26); it was not this crash, but it was a real bug too
  (finding 2's exhausted heap). Find the cause, look for the same mistake elsewhere, fix the tool, and re-verify before
  the next console package.

## 28. Builds 31-33 in the emulator: the title screen ignores START after the attract video (open, possibly intermittent)

- **Tag:** open, parked (the user's decision, 2026-12-10). **What it is:** an uptime cutoff. With the copies on, the
  title ignores START after about 3 minutes; before that it takes it. Probably an old issue that the slower boots
  expose, not caused by the copies. **Status:** all work and tests on it stopped (the user: "Stop all work on the
  title START issue now"). The user checks the title on the console in run6. It is fixed later, as its own task,
  only if it shows up on real hardware. As a precaution, run6 ships with the bisect's final 9 suspects off (see the
  end of this entry).
- **What:** on the "PRESS START" screen the game reads START (input_script logs each press as seen by its GetState
  reads) and does not leave the screen; after about 30 s it goes back to the attract videos. A and the D-pad act on
  the attract video and in the menus (nx33).
- **Runs (emulator, live presses):**
  - Build 26/27 (no machine copies): nx27, nx28 took START (holds 200 and 278 ms; nx28's first, 38 ms, did not).
  - Build 29 (console run 4's NRO, no copies, no play cap): nx38 took the first START (3 reads over 259 ms).
  - Build 31 (copies in place, exception-return fix): nx32 (play cap 30) 4 presses ignored; nx33 (cap off) took the
    first one (3 reads over 303 ms); nx34 (cap 30) 3 ignored, including 30-read holds of 414-416 ms; nx35
    (frame_cap = "30", run 4's setting) ignored.
  - Build 32 (the play cap armed only after the first menu): nx36 hung at boot (0 draws, no guest thread after 23 s;
    not seen before or in nx37); nx37 (an uncapped boot) ignored a 44 ms press, a 418 ms one and a train of 16
    400 ms presses every 2 s across the whole title window.
  - The play cap is not the cause (nx37). Hold length alone is not (the 400 ms trains).
  - With the copies the game reads the pad about 6 times as often: 3 reads in 25-50 ms (build 29: 259 ms), 30 reads in
    about 416 ms (about 70 a second against 12).
- **PC:** live_copies2 (PC build 55, the copies hooked and running, no guard): START at 26 s, the main menu and the
  team select as scripted. So the copies' logic works under clang with hooks; the guard (verify_bulk4, 0
  differences) compares most of these calls only up to their first call (90 % "not comparable"), so a copy whose
  error comes after a call is not ruled out by it.
- **Candidates:** sub_836527C8 (the only caller of the XamInputGetState thunk sub_83080088, 718 instructions, in the
  copies list) and its callers (sub_83653488); what is specific to the Switch build (in place: no hooks, the copies
  inlinable; GCC instead of clang).
- **Build 33 (the copies hooked, IN_PLACE=OFF, no guard forms):** nx39 (banjo_cpu_native_bulk = false) took START
  (3 reads over 255 ms, the main menu at 314 s); with the copies on START is ignored as in place. So the hooked form
  fails on the Switch too: a bulk copy compiled by GCC, not the in-place form. nx40 (the pad path off:
  sub_836527C8, sub_83652608, sub_83652118) still ignored START: those three are not it.
- **Bisect (2026-12-10, nx41 on):** the scratchpad's bisect_start.py runs build 33 with only half of the candidates
  on (each other copy off by its key). It sends START on each title capture and A on the attract video. A step is bad
  if six title captures go by with no main menu (compared by the menu's fixed bottom bar), good if a menu appears.
  Log: out/bisect_start.log. nx41-nx49 narrowed 4,438 copies to 9: 82DF1B88, 82E07570, 82460A38, 82C34C20,
  82A24450, 82468D00, 82BE0A68, 83B80318, 83B9ED30.
- **The bug needs minutes of uptime:** with every copy on, START from the end of the boot's loading screen (nx56,
  about 83 s) reached the main menu at 100 s. So did START on the title after skipping the first attract video with
  A (nx57, the title at 128 s, the menu at 141 s). The failing runs press START on the title at about 230-390 s (the
  second natural title near 290 s, or after skipping back with A). So the copies break START only after something
  builds up over time (the attract loop, a counter, a timer), not from boot. Steps nx51-nx55 used the early START
  and are void. The bisect went back to the 9 copies with the original timing (nx58 on).
- **It ended inconclusive, pointing to an intermittent issue.** From nx45 (bad, 138 copies on, 76 of them running),
  nx46-nx61 all reached the menu (69 down to 1 copy on). nx62 (only sub_83B9ED30 on) ignored START, but its log
  shows that copy never ran ("1927 of 4435 reached, 0 on"). nx61 (only sub_83B80318 on) also ran no copy and
  reached the menu at 318 s. Two runs with no machine copy running gave opposite results. So the issue does not
  show every time, and the later steps cannot single out a copy. What stays true:
  - Every run with all copies on and the late START failed: nx32, nx34, nx35, nx37 in place; nx41 hooked.
  - nx33 (in place) took START once.
  - nx39 (copies off by banjo_cpu_native_bulk = false) took it.
  - Build 29 (no copies, nx38) took it.
  - Early START (from the end of the loading screen, or on the title after the first attract video) always worked,
    even with every copy on (nx56, nx57).
  - The trigger is the title after a few minutes: about 230-390 s.
- **The Switch guard build (app/out/switch-guard, 2026-12-10):**
  - **swg1** (the dense guard: the first 4,000 calls of each thread, then 1 in 64) loaded until about 390 s, and its
    first title (about 404 s) ignored START for 8 minutes. The guard compared 5.26 million calls over 1,757 copies
    and found 0 differences (13 that did not repeat). So the bug is invisible to the guard, and the trigger looks like
    uptime rather than the attract loop (that title came straight after loading).
  - **swg2, scripted** (the first 200 calls, then 1 in 64): loading ended at 156 s, and START from then on reached
    the main menu at 181 s.
  - **swg2, the user's run** (driven with a Pro Controller, no input script): START skipped the intro videos, but
    the title (196 s) ignored it, went to the attract video at 270 s and came back at 328 s. The user: "the start
    button registers but not for the start menu ... It works for the intro video sequence but not for the get into
    the main menu button". The guard saw 1,759 copies over 1.49 million calls, 0 differences. So a real controller
    shows it too, and the title's START handling stops working after about 3 minutes of uptime with the copies on.
    START on the title at 128 s (nx57) and at about 181 s (swg2 scripted) worked; at 196 s and later it did not.
- **Not done (the user's decision):** narrowing the 138 again, and repeat runs to measure the failure rate. Open
  questions:
  - whether a build with no copies at all ever fails late;
  - whether the hooked dispatch itself (the bulk keys on but the copy off) changes the timing.
- **Precaution in the shipping list:** the 9 copies the bisect ended on are off in localized_bulk.txt ("off
  findings-28 suspect"): 82DF1B88, 82E07570, 82460A38, 82C34C20, 82A24450, 82468D00, 82BE0A68, 83B80318,
  83B9ED30. Their console samples total 2,981 of 783,802 guest-code samples (0.4 %).
- Ryujinx gives the NRO no log folder, so the stall watchdog's on-demand dump (stall_dump) is off there; the CPU
  sampler records no stacks in the emulator.

## 29. Copies ship only if verified: what the guard can see (rule of 2026-12-10)

- **Tag:** TOOLING (the copy list). **Status:** applied (2026-12-10, at level `all`): 948 copies ship, 26.6 % of
  the guest-code samples; see the result below and finding 30.
- **Rule (the user's, after finding 28):** a copy ships only if it was verified. (1) Leave out every copy that makes
  system or import calls (the guard cannot check past them). (2) Leave out the copies the verify route never reached,
  or extend the route (menus, Dynasty, Road to Glory, saves). (3) Where possible, run the guard on the Switch build
  itself (emulator or console), so GCC and the in-place form are checked, not only the PC's clang.
- **Rule 1, from the copies' headers** (each n_X.h lists its "real calls", where a guarded call stops, with the
  reason; the scratchpad's copy_rules.py, out/copy_rules.tsv). Sample counts come from the console profiles run3 and
  run4: 783,802 samples in guest code. The list's 4,438 copies hold 724,141 of them (92.4 %).

  | class | copies | share of guest-code samples |
  |---|---|---|
  | no real call (every path compared whole) | 1,949 | 47.5 % |
  | real calls only into app hooks, non-generated functions or too-large call trees | 254 | 13.1 % |
  | an indirect call (its target unknown) | 1,758 | 23.7 % |
  | a system/import call, direct or under a callee (Xam/Ke imports, the time base, setjmp/longjmp, host memory, MMIO) | 477 | 8.1 % |

  Rule 1 leaves 3,961 copies (84.3 %). If indirect calls count too (their targets may be imports, and the guard stops
  there all the same), 2,203 copies remain (60.6 %). Only the 1,949 copies with no real call (47.5 %) are compared
  over every path.
- **Rule 2:** verify_bulk4's route reached 3,601 of 4,435 copies, but no run so far logged them one by one. The next
  PC verify sets banjo_hot_bulk_lines = true ("[hot] bulk reached sub_X: N compared, M not comparable") so
  copy_rules.py can apply the rule per copy.
- **The guard never compares past a real call** (banjo_hot_guest.cpp, THE GUARD): at an indirect call, an import or
  a hooked function, both forms stop and only their stores before the stop are compared. So no run can compare an
  excluded copy past its calls. What a run can show is per copy: how many guarded calls ran whole, and how many
  stopped at a real call (M).
- **The user's decision (2026-12-10):** use the least strict level that is still fully verified, not the strictest
  by default (the strictest keeps 47.4 %). So tools/copy_ship_rules.py measures rule 2: in every source (PC verify
  runs, the Switch guard run) a copy needs at least 100 guarded calls compared whole and none stopped at a real call
  (M = 0). Its new level `all` (the default with logs) lets a copy of any class in on that measurement. The report
  shows each class's count, share and measured pass, and each level's result.
- **Rule 3:** tools/build_switch_guard.bat builds app/out/switch-guard (guard forms ON, copies hooked; no codegen
  rerun). In the emulator the dense guard is slow, but it compares GCC's code.
- **Result (2026-12-10).** Measuring: the PC routes pc1 (Play Now: Skills Trainer, then an Exhibition with plays
  simmed) and pc3 (Dynasty: a new coach, recruiting board, depth chart, advance to week 3 with games simmed, then a
  Dynasty game). Both ran with the guard on 4000 calls of each thread, then 1 in 16. Checking: the Switch guard runs
  swg1-swg3 (3,503 copies reached, 10.3 million calls compared, 0 differences; out/switch_guard_source.txt). The user's
  decision: the PC measures and the Switch checks.

  | level | ships | share |
  |---|---|---|
  | whole (no real call) | 838 | 25.6 % |
  | indirect | 851 | 25.8 % |
  | sys | 927 | 26.5 % |
  | all (used) | 948 | 26.6 % |

  Excluded copies the PC routes did compare whole on every call, never stopping at a call: 13 of class other, 76
  indirect, 21 sys. Why the other copies fail, by share of the samples: 53 % stopped at a call or an atomic on some
  of their calls (1,403 indirect, 204 other, 480 none at atomics, 387 sys under 100 whole; another 513 with 100 or
  more whole calls but some stops). 10.6 % were never reached (444). 0.4 % were reached under 100 times (45). 1.1 %
  had a guard difference (16 copies, finding 30). More routes can add at most the 11 % never or seldom reached. The
  53 % needs a guard that compares past calls and atomics (a continuation of both forms after the call), which does
  not exist yet. app/src/cpu/hot/localized_bulk.txt: 3,481 copies marked "off unverified", plus the 9 finding-28
  suspects; 948 on.

## 30. PC verify routes: 16 guard differences, and the game crashes in play with or without the bulk copies

- **Tag:** NCAA-ONLY (the copies), open. **Status:** the 16 copies fail the ship rule (finding 29) and are off; the
  crashes are open.
- **Guard differences (pc1, pc3; each turned its copy off for the rest of the run):**
  - sub_83BA01A0: register v2 differs after 4 compared calls (copy 0x39b190b3, original 0x39b5148c). A real
    numeric difference, cause not found; the copy holds 28 inlined callees.
  - 15 copies: one byte at a lane's top (+12 of a 16-byte range, +44, +60, +188), 0x7f against 0xff, three passes in
    a row. 830D3BC0, 83B8F480, 83B96180, 83B963F8, 83B96610, 83B97D78, 83B99D80, 83BA0598, 83BDD730, 83BDF6C8,
    83BE01D8, 83BE05C0, 83BE1508, 83BE34A0, 83C18D48. Most likely a stored NaN that differs only in its sign: the
    guard already treats that as equal in registers (banjo_cpu_verify_nan_sign: the sign of a NaN an operation makes
    is the compiler's choice), but compares memory byte for byte. Not proven (the full lane was not logged), so the
    copies stay off.
- **Crashes in play on the PC (all three runs that reached a game):**
  - pc1 (bulk copies on, 06:24): `[bad call] target 00000E40 lr 82BD3970`. In sub_82BD3888 (a 16-byte allocator,
    a bulk copy), called by sub_82BE7040 with r3 = [this+12] = 0.
  - pc2 (`--banjo_cpu_native_bulk=false`, no guard, 06:37, an Exhibition at the play call): `[bad call] target
    00000000 lr 82B2C970`. In sub_82B2C928 the member [r4+624] is 0, so the object is 0x10, its vtable word 0, and
    the virtual call at +36 goes to 0. No bulk copy is involved.
  - pc3 (bulk copies on, 07:02, a Dynasty game just after kickoff): a host access violation (c0000005) in renut.exe
    at +0x5a8d44 = sub_82BE7040 (renut_recomp.7.cpp:13159), in its stores to the block sub_82BD3888 returned. The
    same pair as pc1. The guard compared 48,011 calls of sub_82BD3888 in pc3 with no difference.
  - So the PC game crashes in play even with the bulk copies off (pc2). pc1 and pc3 have the same object with its
    allocator pointer cleared, which looks like the object-lifetime races of finding 21 (a cleared pointer used by
    another thread) rather than a wrong copy. The dense guard also slows the threads a great deal, which changes the
    timing. sub_82BD3888 does not ship anyway (sys class: it stopped at RtlLeaveCriticalSection under a callee).
    Build 50's 7 PC runs played without a crash, so something since then makes it more likely, or the routes differ
    (these routes press A into plays).
- **pc4 (PC build 56, the 948 shipping copies, the default light guard: 64 calls a thread, then 1 in 4096; 10:06-10:26):**
  an Exhibition (Miss St at Alabama) from 321 s to the 1200 s limit, about 15 minutes of play with A pressed every
  4 s (real snaps for most of it; near the end a kick's help box kept reopening). No crash, no bad call. So the crash
  in play is intermittent, and the shipping set did not cause it in 15 minutes. The title took START at 321 s of
  uptime (the driver missed the loading screen and pressed nothing before): the title-START cutoff of finding 28 did
  not show on the PC.
  - Two more differences, in shipping copies: sub_83B9B790 (+12 of a 17-byte range, copy 0x7f, original 0xff) and
    sub_83B98E20 (+28 of 32, 0xff against 0x7f), the same lane-byte pattern, after 11,569 and 12,095 clean compared
    calls in pc1/pc3 (the Switch: about 216 each). The input that makes it is rare. Both are off (14401e59), 946 copies
    on; post_codegen 9 and Switch build 35 take them out, and run6 waits for build 35.
  - The likely cause, not proven: the copies are made of the same generated statements, but the compiler may swap
    the operands of a commutative float operation, and when both operands are NaNs, x86 returns the first one's NaN
    (and its sign). Neither form is then the 360's own NaN. Showing it needs the guard to log the whole lane (a NaN
    in both forms would settle it).
- **A slip (2026-12-10, PC build 56):** the first PC build attempt printed vcvars' "vswhere.exe is not recognized"
  and kept going, while I started a second one, so two PC builds ran in app/out/pc at once (each -j2). A third run
  alone afterwards found nothing to do (ninja: no work to do), so the build folder is consistent. The scratch wrapper
  now puts the VS Installer folder on PATH.

## 31. Console run 6: the simulation gets about 55 % of a core; the copies ran 8 % faster than the originals

- **Tag:** NCAA-ONLY (thread scheduling of the game's own job system) and TOOLING (the sampler's "running"). **Status:**
  measured (2026-12-10, out/console_runs/run6, Switch build 35, handheld, the forwarder, four cores); the next package
  (thread placement, the blocking job wait, PGO training) in progress.
- **The user's report:** title START worked at once and after the attract video and 3-4 minutes (so finding 28 is
  the emulator's); menus fine; no crash; slow motion back in play, at 1785 MHz and with the overclock (the log reads
  1963.5 MHz for the boot the user set to "1935"); no shine on night helmets; some audio buffering in the attract
  videos (parked by the user).
- **The 30 Hz loop in play (the cap at 30 fps, `ncaa14_play_frame_cap = 30`):** boot 1 (1785 MHz, 41 windows of 10 s)
  21.6 ticks a second, **0.72x** (15.4-29.7); boot 2 (1963.5 MHz, 18 windows) 25.0, **0.83x** (20.0-30.0). Run 4
  launch 1 (the same cap, no copies, 1785) had 21.9 in the same reckoning: the copies made no visible difference.
- **The copies on the console (per 30 Hz tick, the "NCAA sim" thread's samples; run 4 launch 1 blocks 4-8 against run
  6 boot 1 blocks 5-16, scratch cmp_r4_r6.py):** the functions the 946 copies replace 7.31 ms a tick in run 4 and 6.72
  in run 6 (**0.92: 8 % faster**; in place, a copy's samples carry the bare `sub_` name or its `banjo::hot` clone,
  and callees inlined into a copy show as 0); everything else 24.24 against 24.52; all 38.49 against 37.54 (0.98).
  In run 4's profile the 946 cover 19.0 % of the simulation thread's samples (23.2 % of its game code); the full list
  of 4,435 would cover 74.2 % (90.5 %). At 8 % faster, even all of them would buy about 6 %.
- **The correction to finding 26 (run 4: "CPU-bound in its own code, 88 % of its samples running"):** the sampler
  (app/src/profiler/cpu_profiler_switch.cpp) counts a thread as running in a 2 ms sample when its CPU time moved at
  all since the last one, not when it ran the whole interval. The thread's real CPU time (rex_profile's per-thread
  "CPU %", svcGetInfo's thread tick count): **"NCAA sim" 54.2 % of a core in boot 1's capped play, 56.5 % in boot
  2's.** So a tick costs 25.1 ms of CPU at 1785 MHz and 22.6 at 1963.5 (the clock ratio, 0.91), under the 33.3 ms
  period, yet each tick takes 46 ms (1785) of wall time. The simulation is held off its core about 20 ms a tick, not
  short of speed: given a core to itself it would tick about 39 times a second.
- **Where it waits (its system-call samples, boot 1):** the game loop timer's sleep (KeDelayExecutionThread <-
  sub_83080C80 <- sub_82AB01D8 <- sub_82AAFB80 <- sub_824F7358) 22 %; the job spin-wait's yields (MaybeYield <-
  sub_82A21FC0 <- sub_82488530, from sub_8355EFC0, sub_830D46D8, sub_83BBD188, sub_830F2B38) about 52 %; an event wait
  (NtWaitForSingleObjectEx <- sub_824B9FB0 <- sub_82B6E310 <- sub_82A235E0) 10.5 %. Every guest thread runs at 0x3B,
  and Horizon time-slices a core's threads of one priority in 10 ms slices: each yield can hand the core to a worker
  for a slice. The sampler skips a thread's idle samples (only the frame thread's are kept), so where the 20 ms go is
  not yet measured; the next package's job-wait line says how much of it the job wait is.
- **The process:** about 300 % of 400 % CPU in play; core 3 (the system's) 0.6 % idle; "NCAA swap" 55-77 % on core 0
  alone, "renut render" 35-69 % on core 1; 44,500 yields a second process-wide.
- **The plan (the user, 2026-12-10):** run 4 launch 2's placement made safe: "NCAA sim" on cores 2-3 (0xC) at the job
  threads' priority (no inversion); the blocking job wait (`ncaa14_job_wait_block`, app/src/ncaa14_keys.cpp: hooks on
  sub_82488530 and sub_82A23798, the wait only when it is the plain one, svcWaitForAddress on the counter's high word
  with a 1 ms safety timeout, a 10 s report line); PGO training.
- **post_codegen 11 (17:03-17:54) and Switch build 36 (17:54-18:07):** the five hooks seen (5,008 hooked addresses
  respected, hook_bypass_check 0 bypassed); the four hooked functions that were bulk entries (sub_82488530,
  sub_82A23798, sub_82AAFC10, sub_82AB01D8) were off copies, so 946 copies still ship; check_exc_veneers clean.
  [TOOLING] An earlier `python tools/post_codegen.py --help` ran the real thing (the script takes no options) and a
  60 s timeout cut it off mid-way; post_codegen 10 was then stopped by me to add the census hooks, and 11 ran in full.
- **nx65 (Ryujinx, build 36, run 7's toml; 18:08-18:13, stopped at 97 % memory 281 s in, in the game):** the main
  menu at 91 s, the game loaded, no hang, no bad call. Two results:
  - **The blocking job wait never applies in NCAA's play:** every job wait in play is in the run-jobs-while-waiting
    mode (byte 4000 of the job system set: 1,477-10,108 waits per 10 s, 0 of the plain kind), so the hook leaves all
    of them to the original (0 blocked). In that mode the waiter takes and runs queued jobs itself between yields; a
    block there would stop it taking new jobs. Finding 26's "up to 6 %" from blocking is not available as built;
    the key stays on in run 7 only for its count of the console's waits.
  - **The time base:** the port's guest time base is 50,000,000 Hz and runs at real time (1.0000x over each 10 s),
    but NCAA's loop timer converts it with its own constant, 20.050125 ns a tick (the double at 0x820E4D38: the
    360's 49.875 MHz), not KeQueryPerformanceFrequency's 50 MHz, so the game's timers run 0.25 % fast. [BASE-TOOL]
    Real, but too small and the wrong way to be the slow motion. The close-wait Sleep (0x820E4D30) is 0 ms, so a
    wait under 2 ms before a tick spins on NtYieldExecution (in the menus about 900 yields a second); Sleep(1) took
    1.66 ms in Ryujinx. In emulator play the simulation's timer wait ran about 6 times a second, every one "due and
    ready" with no sleep (the emulator is GPU-bound); the console run decides.

## 32. Console run 7: the simulation never sleeps while behind; its job wait's yields give its core away (run 8's fix)

- **Tag:** NCAA-ONLY (the game's job wait and loop timer under Horizon's scheduler). **Status:** measured (2026-12-10,
  out/console_runs/run7, Switch build 36 and the PGO training build, handheld, 1785 MHz, the forwarder); the fix
  ships in run 8 (out/console_pkg/run8), not yet run on the console.
- **The user's report:** boot 1 (build 36, "NCAA sim" placed on cores 2-3) froze on a pass at 4:15 of the game
  clock, the audio still playing; boot 2 (the same NRO and toml) played a quarter and a half, offense and defense, no
  freeze; the training boot ran slower, no freeze. Replays of a play in the commentary run at full speed: only live
  play is slow.
- **The freeze (renut_001.log, about 20:02:35):** the 30 Hz loop (00126EB0) went to 0 ticks a window while the frame
  loop kept 30 fps; the simulation spun in sub_82488530 called from sub_8355EFC0, in the run-jobs mode (about 6,600
  waits per 10 s) while the workers sat in event waits. The same signature as run 4 launch 2's freeze. Boots with the
  sim placed: 3 frozen of 6; unplaced: 0 of 4. Parked by the user ("skip the deadlock for now"); run 8 drops the
  placement, so it should not come back. Open: the lost wake-up itself is not understood.
- **Speed:** boot 2 (placed, capped play) 0.72x, the same as run 6's unplaced 0.72x: the placement bought nothing.
  The training boot 0.47x (instrumented code).
- **The loop-timer census (boot 2, the capped-play windows, scratch census_sum.py):**
  - The time base: guest/real 1.0000x in all 52 windows. The clock the game compares against is right.
  - Sleep(1) on the console: 35,857 of the sim's sleeps, asked 35,857 ms, slept 38,676 (1.08x, late 79 us each). The
    sleeps are accurate.
  - "Due, refused" (the ready gate saying no): 0 calls. The gate never holds the step back.
  - The sim slept (2 ms or more to go) in only 23 of 54 windows, the ones where it was ahead (between plays and in the
    huddle). In the other 31 every timer call was "due and ready": it was behind and did not sleep at all.
  - **So the simulation does not sleep while behind.** Finding 31's "held off its core about 20 ms a tick" is not
    the timer.
- **Where the time goes in the slowest live windows (about 16 ticks a second):** the sim's own CPU 45-57 % of a core,
  the process about 310 of 400 %; the timer's sleeps under 25 ms a second; 200-570 job-wait yields a second. Every
  guest thread runs at 0x3B, so each yield in sub_82A21FC0 (MaybeYield) hands the sim's core to a ready worker of the
  same priority for up to a 10 ms slice, and the sim waits for its slice back even when its job is done.
- **The fix in run 8:** "NCAA sim" one step above its workers, priority 0x3A (`switch_thread_priorities`, still
  below "NCAA swap" 0x2E, the renderer 0x2C and audio 0x2B), no core placement (mask 0xF), and the PGO-optimised
  build (profile: run 7's training stream, 867 .gcda; `-DBANJO_PGO=use -DBANJO_SWITCH_LTO=ON`). A yield of a
  higher-priority thread is a no-op against lower ones, so the sim keeps its core until it really blocks. Evidence:
  run 4 launch 2's raised-priority boot averaged 0.86x (0.75-0.95); its freezes go with the placement (run 7: placed
  3 of 6 froze, unplaced 0 of 4), not with the priority. Risk: a worker the sim spins on could starve if it shares
  the sim's core; the job wait's yield backoff sleeps 100 us after 16 quick yields, which lets it in.
- **Expected:** about 0.85-0.95x in live play at 1785 MHz (the priority about +0.1-0.15x as in run 4 launch 2; PGO
  about 10-15 % less CPU a tick). Not a sure 1.0x: the sim still waits for its workers' jobs.
- **The build (Switch build 37, the PGO-use build; 20:4x-21:55, app/out/switch-pgo-use):** exit 0, check_exc_veneers
  clean; `-fprofile-use` on all 968 compiled files, no missing-profile or coverage-mismatch warning (the 4
  "mismatching definition" notes are LTO's -Wodr on the two Vulkan header copies, as in the generate build). NRO md5
  9a084a5a8627a8e859455f4b79a352f5. Memory peaked about 81 % in the link.
- **nx67 (Ryujinx, build 37, out/emu_nx67.toml, run 8's thread keys; 21:56-22:01):** the main menu at 103 s,
  Exhibition loaded to the coin toss, no hang or bad call (the 52 `cache:\` path errors as nx65). "NCAA sim" named at
  priority 0x3a (mask 0x7: the system core excluded). The step census works (about 30 steps a second in the menus;
  in the game load 24-57 a second, steps of 8-40 ms). The memory watcher stopped Ryujinx at 99 % at the run's end,
  after the script's last check; the toml was put back. No snap was run in the emulator; the console decides.

## 33. Console run 8: 0.96-0.99x in play; a particle draw reads a block already back in the pool (2 crashes of 3)

- **Tag:** NCAA-ONLY (the game's particle blocks; exposed by run 8's build or its thread priority, not yet split).
  **Status:** speed measured (2026-12-11, out/console_runs/run8, build 37, handheld, the forwarder); the crash
  located, guarded in run 9 (`ncaa14_particle_guard`), its cause open.
- **The user's report:** launches 1 and 2 crashed starting a game (one before the intro cut-scenes, one during; in
  one the "continue (A)" prompt before the game glitched just before). Launch 3 went to the skills trainer first: full
  speed and smooth; then a game, "it feels like 1, a few stutters and slight slow mo in the busiest times"; then a
  snow game at 1963 MHz, a little better than the old overclocked day game. Small graphical glitches; snow on the
  field flickers.
- **Speed (the 30 Hz loop in capped play, scratch speed_segments.py):** skills trainer 29.8 ticks a second, **0.99x**
  (17 windows, 16 of them >= 29); the game at 1785 MHz 28.8, **0.96x** (23 windows, min 26.1); the snow game at
  1963.5 MHz 29.5, **0.98x** (min 28.4). Run 7 boot 2 0.73x (min 15.7), run 6 0.73x / 0.85x (1963.5). Expected was
  0.85-0.95x: the priority step did more than run 4's 0.86x suggested.
- **The crash (both launches; rex_crash.log holds both, renut_002.log the guest side):** a read of guest
  0x03000050/0x03000070 (past the committed virtual memory) at image+0x6dd678 in `__imp__sub_8247F690` (the original,
  not a copy), on "NCAA swap" (the main loop's render step: sub_824FF6F8 <- ... <- sub_8247E820 <- sub_82477D10).
  sub_8247F690 turns a list of particle record blocks into vertices (list +4 the block array, +8 the count; a block is
  256 records of 64 bytes, at +16384 the first live record, at +16388 the live count; the allocator sub_82480F18 keeps
  first + count <= 256, and new blocks come from the shared 16 KB pool sub_82A113B0). The record pointer is block +
  first * 64 (rlwinm 6,0,25), so a garbage first lands up to 64 MB away: the block was back in the pool and reused (or
  released) while the render drew it. Garbage that stays in memory draws garbage vertices first: the user's glitched
  prompt before one crash fits, and maybe the snow flicker (snow is particles).
- **The particle data is double-buffered:** sub_82477D10 draws buffer [index] (a table at +360), then flips the index
  (index + 1 mod 2) and hands it to sub_82454E40, a plain slot store plus listener calls, no lock. Whatever keeps the
  update side off the buffer being drawn is timing or a sync not yet found.
- **New in run 8:** no earlier console run (3-7, about 20 boots) crashed there. Run 8 changed two things: the LTO+PGO
  build (build 36 had no LTO) and "NCAA sim" at 0x3A. The guest barriers compile to `dmb` with memory clobbers in both
  (REX_GUEST_LWSYNC / SYNC / EIEIO), so LTO does not drop them. Which change exposes it is not yet known.
- **Run 9's guard (app/src/ncaa14_keys.cpp, REX_HOOK_RAW(sub_8247F690), on by default):** before the draw, every
  block of the list is checked (its 16 KB and header readable, BaseHeap::QueryRangeAccess; first and count within
  0..256); if one fails, that draw is skipped (the caller ignores the result) and counted, the first 12 with the
  block's header. Valid lists draw as before. It stops this crash; it cannot catch a reused block whose header looks
  valid, so a glitch can remain until the cause is found.
- **Where the blocks are freed (read after the first guard was written):** sub_82A113B0 appends a block (16,400
  bytes from the game heap, the object at 0x826904E8, vtable +4; header zeroed) to the list the draw reads (+0 the
  current block, +4 the array, +8 the count, +12 the capacity). sub_82A11498 frees every block with no live record
  (vtable +12) and then closes the gaps in the array; sub_82A0B860 frees the last one. The particle update
  sub_82489270 (reached only through a pointer: its thread is not known from the code) calls both. A free between
  the draw's read of a block pointer and its reads of that block hands the draw another object's memory.
- **Run 9's lock (with the guard, ncaa14_particle_guard; post_codegen 13):** REX_HOOK_RAW on sub_82A11498 and
  sub_82A0B860 takes a host lock (std::recursive_timed_mutex) around the free, waiting as long as needed; the draw
  takes the same lock for its check and the draw, waiting at most 2 ms and otherwise not drawing that list in that
  frame. A draw never waits on the game's threads, so they cannot wait in a circle. The first 4 frees log which
  thread frees (the simulation's, the render's, another); the 10 s line counts frees, frees that had to wait for a
  draw (the race itself), and draws not made. The guard's check stays behind the lock as a second line.
- **A third free path, and the hooks checked (2026-12-11, nx68):** the emulator run nx68 (build 38, the lock on
  sub_82A11498 and sub_82A0B860) logged no particle-guard line in 285 s (stopped there by the 99 % memory watch,
  not a crash). objdump of build 38 showed why that was
  not a bypass: LTO inlined both hooks into their callers, and the callers of `__imp__sub_82A11498` /
  `__imp__sub_82A0B860` are those inlined hooks (pthread_mutex_lock and the recursive_timed_mutex calls in place).
  The free sites in the menus and the boot simply had not run. Reading the other callers of the block pool found
  sub_82A0B910, which frees every block of a list (a teardown path; when it runs is not yet traced): the same lock
  now covers it (REX_HOOK_RAW(sub_82A0B910), post_codegen 14: 5012 hooked addresses respected, one more).

## 34. Console runs 8-9: crt0 reaches the exception entry through a veneer; every resumed fault loses x16

- **Tag:** BASE (the SDK's Switch exception entry; any port whose image passes 128 MB). **Status:** found 2026-12-11
  (3 of 3 launches of run 9 and run 9b test A, build 39); fixed in build 40 (the entry in .crt0), run 10; a two-way test
  (run 9b) packaged.
- **The crash:** Main XThread (F8000020), before the EA SPORTS screen: a read of guest 0x03000000 in the Fast hot
  copy of sub_83081DF8 (image+0xdb6b30, an unrolled 1 KB-a-turn vector copy; called from sub_836A11C8 <-
  sub_826DC590 <- ... the resource translator, "ddsTex:'WHITE_CO..." on the stack: a DDS texture loaded into
  physical memory 0xB5778000). The copy's source pointer reached 0x02FFFF20 with at least 0x400 bytes left, about
  3.7 MB past the file data at 0x02C70100. The same registers in all three launches.
- **Why the fault was not answered:** on a console the views are mapped lazily (RexGmFaultIn on the data abort;
  Ryujinx maps eagerly, EagerViews). RexGmFaultIn answers only for a committed chunk; the host region from guest
  0x03000000 to 0x30000000 was wholly unmapped and no "AllocFixed: could not commit" line was logged, so the guest
  never committed 0x03000000: the copy's source or length was wrong, not the mapping.
- **Run 8's particle crash read 0x03000050/0x03000070, the same boundary.** Finding 33's freed-block reading may be
  wrong; the two could be one bug (a size or pointer read too early). Open.
- **What changed:** runs 1-8 all ran with banjo_cpu_profiler = true; run 9 was the first with it off (the sampler
  pauses every registered thread about 760 times a second: timing). The build also changed (build 39: post_codegen
  13/14, all 36 hot shards recompiled for the 946-copy list). nx68/nx69 (Ryujinx, profiler off, build 38/39) start
  and play, but the emulator differs (eager views, its own timing).
- **Run 9b (out/console_pkg/run9b):** A = build 39 with the profiler on; B = build 37 (run 8's) with the profiler
  off. A starts and B crashes: the profiler hides an older startup bug. A crashes: build 39 is at fault.
- **Run 9b test A (build 39, the profiler on) crashed the same way:** not the profiler. No "particle guard" line in
  run 9's logs: none of the three hooked frees ran before the crash, so the lock is not the cause either.
- **The cause (x16 in the dump):** in the faulting loop x16 is the copy's byte counter (`sub x16, x16, #0x400`,
  `cmp w16, #0x3ff`), and the crash dump has x16 = image+0x89064cc, the address of `__libnx_exception_entry`.
  Horizon has no EL0 vector table: a user exception enters the module at _start (crt0), which dispatches on x0/x1 and
  reaches the entry with a plain `b` (_start+0x8c). With the entry 137 MB into the image, past a b's 128 MB reach,
  the linker put `____libnx_exception_entry_veneer` (adrp x16 / add x16 / br x16) between them. The entry copies the
  live x9-x28 into the dump, so it saved the veneer's x16, and the resume (RexResumeFromException loads x0-x29 from the
  dump) handed it back. Every resumed fault (on a console: every first touch of a guest chunk in a view, every read of
  a watched page) clobbers x16; a crash needs code that keeps a live value in x16 across one. Finding 27 fixed the
  same thing on the way out (`bl svcReturnFromException`); the way in was never checked.
- **Since build 30 at least:** build 37's ELF (run 8) has the same veneer. Run 8's two crashes (finding 33) read the
  same boundary and are very probably this, not a freed particle block; build 39's code happened to keep x16 live in
  the startup texture copy, at a fault, every time. The emulator cannot show it (no data aborts delivered to the
  homebrew: EagerViews maps every chunk up front, so these faults never happen there).
- **The fix (build 40):** the entry's asm block (with RexExceptionReturnEntry) in section
  .text.unlikely.rex_exc_entry. switch.ld puts *(.text.unlikely .text.unlikely.*) right after KEEP (*(.crt0)) (the
  map: 0x4a8-0x292fc; .text.hot ends under 15 MB), so the b from crt0 is direct whatever the object order.
  RexExceptionReturnEntry's bl to the C handler may become a veneer, which is harmless (the registers are already in
  the dump). First try, .crt0 itself: libnx's crt0 comes from libnx.a, pulled in after this object, so the entry went
  ahead of it and _start moved to 0x378 (an image that would not start); the extended check failed that link
  (EXIT 1), and its NRO was set aside unused (renut_bad_crt0.nro).
- **The check (tools/check_exc_veneers.py, after every Switch build):** now walks the whole path: _start at the
  module's start; a direct b from crt0 to the entry within 128 MB; no branch leaving the entry or
  RexResumeFromException; only the C handler's call from RexExceptionReturnEntry; and no veneer into the entry, the
  return entry or RexResumeTrap from anywhere in the image. Inside/outside is decided by address, not objdump's
  label (near the image's start the labels are TLS symbols with small values). Builds 37 and 39 fail it (4 problems
  each); the .crt0 link fails it (_start at 0x378).
- **The particle hooks (asked: do they keep every register?):** they did not run before the crash. ParticleFree reads
  ctx.r3 and ctx.lr, writes no ctx field, and calls the original with the same ctx; the draw hook does the same with
  r4. The three frees are a particle block list's own functions (callers: sub_82489270, sub_82A0C4E8, sub_82A11188,
  sub_82A14BF0, sub_82A10FB8, sub_82A18828, sub_82A1D378), not a general heap; none is on the crash's stack.

## 35. PC verify pc5 (post_codegen 14's code): six more lane-byte differences in shipping copies

- **Tag:** NCAA-ONLY (the copies). **Status:** 2026-12-11, PC build 57 (post_codegen 14's tree, the guard forms on);
  the six marked off in app/src/cpu/hot/localized_bulk.txt, post_codegen 15 and Switch build 41 take them out.
- **pc5** (scratch pc_route.py, route playnow, 1200 s, the dense guard: 4000 calls a thread, then 1 in 16, a line per
  reached bulk copy): menu at 32 s, Play Now and the game to the end, no crash, no bad call. 4,296 of 4,431 bulk
  copies reached, 128.4 million calls compared, 13,117 not comparable (stopped at the same stores in both forms), 113
  differed once and not when repeated, 139,879 register results differing only in a NaN's sign (taken as the same),
  and **6 differences**, each three passes in a row, each turning its copy off for the rest of the run.
- **All six the finding-30 pattern:** one byte at a lane's top in memory, 0x7f against 0xff (one 0xff against 0x7f):
  sub_83B98480 (+12 of 16, 88 instructions, no callees, after 4,130 clean calls), sub_83B986C0 (+12 of 16, same
  inputs as 83B98480, 4,329), sub_83B9D738 (+28 of 172, 4,617), sub_83B9BB00 (+12 of 17, 5,518), sub_83B99128 (+28 of
  32, 5,478), sub_83B9C700 (+12 of 17, 7,945). The likely reading is a stored NaN whose sign is the compiler's choice
  (finding 30), not proven: the guard compares memory byte for byte and does not log the whole lane. sub_83B98480 has
  no callees, so the difference is in its own statements.
- **Not new:** the six were on since post_codegen 9 (runs 6-10); post_codegen 13 and 14 did not change them or the list.
  pc4's light guard (64 calls a thread, then 1 in 4096) did not reach the rare input; pc5's dense one did. They are not
  finding 34's crash. By the rule (every guard difference is a bug until proven), they ship off: 940 copies on.
- **Next for the family (83B9xxxx, 8 off now):** have the guard log the whole 16-byte lane in both forms; a NaN in both
  would prove the sign reading, and the copies could come back with the NaN sign canonicalised.

## 36. Console run 10: no crash, the snow flicker gone; 0.96x; what the stutters are

- **Tag:** NCAA-ONLY. **Status:** 2026-12-11 18:40-19:16, build 40 (finding 34's fix), 1785 MHz handheld, the
  forwarder, the profiler off, one launch (two games, about 33 minutes of play). out/console_runs/run10.
- **The user:** no crashes; still stutters in busy moments and now and then in play; no snow glitches.
- **Finding 34 confirmed on the console:** no crash in 36 minutes (run 9: every start; run 8: 2 of 3 launches). The
  snow flicker (finding 33) is gone too, so it was very probably the same x16 clobbering, not the particle race.
- **The particle lock's lines:** the frees (sub_82A11498 from LR 8248988C) run on the render step's own thread, the
  same thread as the draw ("the render's thread"): there was no cross-thread race. Finding 33's reading was wrong;
  the lock costs a lock per free and could go in a later build.
- **Speed (scratch speed_segments.py):** 0.96x in both games (28.8 game ticks a second; windows down to 24.5, the
  lowest 10 % at 26.5), 0.98x in the last segment. Run 8 (profiler on) was 0.96x: turning the profiler off gained
  nothing measurable.
- **The stutters (scratch stutter_windows.py, the frame pacing reports, play only):** 85 of 200 windows have a 99th
  percentile over 50 ms (at the 30 fps cap, one frame that takes two). Of 391 frames over 50 ms among each window's
  5 longest: 66 % have no wait on the renderer at all (the main loop's own time, mean 77 ms, up to 193 ms; render
  thread 7 ms and GPU 15 ms in them), 26 % are the main loop waiting on GPU fences (mean 80 ms; GPU frames of 56 ms,
  with 200-340 MB of readback in those windows), 8 % the Swap frames-ahead limit (the render thread behind).
  Readback volume alone does not predict a stutter window (40 % of windows either way).
- **Next measurement:** run 11 with the profiler on and banjo_slow_frame_profile_ms = 50 (never used yet: samples
  the main loop only in frames over the threshold), to see what the main loop runs in the 66 %; and the fence
  waits' source (which guest waits, and whether they follow readbacks).

## 37. Run 11's build (41): fences wait for their readbacks without the render thread; the default.xex check

- **Tag:** BASE (the fence part: any port with resolve readbacks and ncaa14_fence_waits_readbacks), NCAA-ONLY (the
  xex check, the particle code). **Status:** 2026-12-11, build 41 (post_codegen 15). Console run 11 is its test.
- **The fence waits (finding 36's 26 %):** since 2026-12-08 every D3D fence queued while resolve readbacks were pending
  made the render thread install them first (SettleRectReadbacksLocked: submit the open list, wait for the GPU, copy
  the texels). That is a GPU wait in the middle of a frame on every such fence: the GPU idles while the render thread
  records the rest, and everything queued behind the fence waits too. In run 10's stutter windows the GPU frames were
  56 ms with 200-340 MB of readbacks a 10 s window.
- **The change (ncaa14_fence_readbacks_async, on):**
  - Each readback is numbered (draw.cpp g_rect_queued_serial). Installing a slot's list raises the highest number
    installed; slots install oldest first.
  - A fence queued after readbacks not yet installed carries the last number. It waits in render_thread.cpp's pending
    fences (in order, beside the guest callbacks they already waited for) and is written once its readbacks are in.
    Normally that happens at the frame's regular completion, while the render thread goes on recording.
  - A thread that waits for a fence while one is held (BlockOnFence → WaitForFenceProgress) queues one settle: the old
    wait, behind the work already queued.
  - So does the render thread after 4 ms with no work and a fence held. That covers a game that polls the fence word
    another way.
  - The texels and the fence word land in the same order as before (the texels first), so this is pixel-identical.
    Only the moment changes.
  - The 10 s readback line counts the fences held, and the early installs (for a waiting thread, for the idle render
    thread). Run 11 shows whether the game blocks on these fences at once (then the gain is small) or later.
  - false: the old settle at every fence.
- **The particle guard and lock are removed** (finding 34: their crashes were the veneer; finding 36: no cross-thread
  free). The four functions run as the generated originals (DEFINE_REX_FUNC's weak alias, no codegen rerun).
- **Finding 35's six copies off:** post_codegen 15 (EXIT 0, 5012 hooked addresses respected; hook_bypass_check 0 of
  346), 940 copies on.
- **The default.xex check (ncaa14_xex_check, on):** at start, after the image loads and before the game runs
  (renut_app.h OnPostLoadXexImage), game_root's default.xex is measured and SHA-1 hashed (libnx's hardware SHA-1;
  TinySHA1 on the PC). It must be 31,870,976 bytes with SHA-1 f2d268ae652c92bb5650a7d9c2d227f325a409c7 (the disc's
  0.0.0.2). Any other file stops the start with the system error dialog, which says what was found and what to do;
  false starts anyway. A stand-in alone (default.xex.lz4b) is not checked (logged). It logs the time taken (expected
  about 0.4 s from the SD card).

## 38. The CPU sampler stops the game in Ryujinx (any form); run 11's profiler is for the console only

- **Tag:** BASE (app/src/profiler/cpu_profiler_switch.cpp: a test-method limit, not a game bug).
  **Status:** 2026-12-11. Build 42 keeps a precaution in the slow-frame report (below).
- **Seen:** emulator run nx71 (build 41, run 11's toml with banjo_cpu_profiler = true and banjo_slow_frame_profile_ms
  = 50) never drew a frame: the capture thread logged "no game image" for 13 minutes. The 30 Hz simulation loop
  stepped idle; the render thread's last item was the first colour resolve.
- **Not the readbacks:** nx72, the same with ncaa14_fence_readbacks_async = false, hung the same way (with no readback
  queued, the async code behaves as the old code anyway). nx73, nx71 without the two profiler keys (async on): menu
  at 90 s, Exhibition, still running at 300 s; 128 fences held for readbacks, 47 installed early for a waiting
  thread, 13 for the idle render thread.
- **The sampler, in any form:** the sampler pauses each thread it samples (svcSetThreadActivity Paused,
  svcGetThreadContext3, Runnable); in Ryujinx a thread paused while blocked in a wait does not run again. With the
  slow-frame report the main thread is paused at every sample even when waiting, so nx71 hung at its first frames.
  Build 42 (nx74: slow-frame report on, the precaution in) drew the loading screens and stopped at 41 s; nx75 (build
  42, the plain profiler, no slow-frame report) drew nothing. So no profiler run can be checked in the emulator.
  The console ran the same sampler in runs 1-9 with no hang, so run 11 keeps it on.
- **The precaution (build 42):** a frame thread that has not run since the last sample is counted as a waiting sample
  without being paused (no callers for it). The slow-frame report keeps the main thread's running samples in slow
  frames, the part finding 36's 66 % (long frames with no renderer wait) needs; it loses where it waits. The
  slow-frame report had never run in this port, so the console keeps only the pauses it ran in runs 1-9. Restoring the
  wait callers is one line, for a later run if the waits need them.

## 39. Run 11's crash: a virtual call through a dead object (sub_830D8748), and the relaxed guest compare-and-swap

- **Tag:** NCAA-ONLY (the site), BASE (the memory-ordering keys: any rexglue port on the A57). **Status:** 2026-12-12,
  build 43 (run 12): guarded at the site, the compare-and-swap fully ordered; the root cause is not proven.
- **Seen:** console run 11 (build 42), about 12 minutes into a game, on the main loop thread during the render step:
  abort() from rex::runtime::InvalidFunctionTrap, lr 830D87B8. rex_crash.log has the host and guest stacks, but not
  the target: the logger's `[bad call]` line never reached the file before the abort.
- **The code (renut_recomp.46.cpp, sub_830D8748):** a loop over a vector of object pointers ([r3] begin, [r3+4] end,
  the end read again each pass). For each it loads the object's vtable and calls the slot at +16 with f1, f2, r6-r9,
  then stores 1 into the object's bytes +40 and +41. The call's result is not used. One element's slot held no
  registered function, so the object was dead (freed and reused) or the vector was read while another thread changed
  it: an object-lifetime race like findings 21 and 30.
- **The cache: device** (cache:\tempxml\playNNNNN.xml fails "device not found" about a second before) is not it: the
  same failures run through every console run, run 10 too, which did not crash. Xenia does not mount cache: by
  default either.
- **Why the Switch may lose such races more often:** the base's CPU keys ran the game's lwarx/stwcx. as relaxed
  exclusives (`blur_guest_cas_relaxed`), with no `dmb ish` after them (`banjo_cpu_guest_cas_no_barrier`), and lwsync
  as `dmb ishld` + `dmb ishst` (`blur_guest_fences_split`). That is exact for the PowerPC architecture, but the game's
  own interlocked code has no barriers: NCAA's list push (82A22508) stores node->next with a plain store, then
  publishes the node with stwcx. and no lwsync between them. The in-order Xenon seldom if ever reorders the two; an
  out-of-order A57 with a relaxed stxr need not, so another core can pop the node and read a stale next. That is
  how a list hands out an item twice or a freed one. The PC (x86: in-order stores, a full-barrier cmpxchg) cannot lose
  that one, yet its crashes (findings 21, 30) show guest races of other kinds there too. deadpool-nx turned the same
  keys off for Deadpool.
- **Build 43:**
  - app/ncaa14_switch_defaults.toml: `blur_guest_cas_relaxed = false` (ldaxr/stlxr), `banjo_cpu_guest_cas_no_barrier
    = false` (the trailing `dmb ish` back, also on the SDK's own atomics), `blur_guest_fences_split = false` (a full
    `dmb ish` for lwsync and eieio). Run-time keys: no codegen. It costs CPU time; the main loop had about half of
    each frame free in run 11 (the frame limiter's 450-620 ms a second).
  - sdk/src/system/function_dispatcher.cpp, `ncaa14_bad_call_skip_lrs` (default "830D87B8"): at a listed return
    address, a call to ANY invalid target is skipped and logged, as findings 21's null-call skip. Only for sites whose
    code after the call uses nothing the call produced. Not 82B2C970 or 82BD3970 (finding 30): their code goes on
    through the same null pointer, so a skip only moves the crash.
  - Every bad call now also goes to stderr, whose last 8 KB rex_crash.log carries with every log off, so the next
    crash report names the target.
- **Run 11's stutters (tools/switch-cpu-profile.py on banjo_profiler.log, build 42's ELF):** in play the game held
  30 fps with the frame limiter waiting 450-620 ms a second. The stutters are single frames of 60-150 ms, 2-15 per
  30 s. In those frames: up to 45 % (report 18) the main thread waiting in LockResource → BlockOnFence for a fence
  held behind resolve readbacks (findings 37: such a wait queues a settle, which waits for the GPU); up to 75 %
  (report 22) the main thread not running, where build 42's precaution records no callers. Run 11 also carried the
  sampler (every thread paused every 2 ms), the slow-frame report, the GPU profile, the timer census, a capture every
  10 s and full logging; run 12 has none of them.
- **Emulator, build 43 (2026-12-12; out/emu_runs/nx77-nx82, START every 3 s from 60 s, scratchpad emu_timed.py):**
  - nx80, the stock game: an Exhibition, no bad call.
  - nx78, Revamped's four archives (fe2ig and stream stock) and its 24 packages: as the loading screen closed
    (62 s), `[bad call] target 0 lr 82AAFBF8`. That is sub_82AAFB80, a game loop thread's run function: it calls the
    loop object's exit hook (vtable +28) and returns 0. The object had been destroyed, its vtable word 0. Added to
    ncaa14_bad_call_skip_lrs (run 12's toml; the source default for the next build).
  - nx79 (the same, guarded): two such threads skipped there (objects 00126EB0 and 001270B0), then a third null call
    at 83676050 (sub_83675D48, a vtable +68 call on object 001315F8, whose vtable word was also 0) stopped it. A
    group of objects in one low heap range was torn down while threads still used them.
  - nx81, the four archives without the packages: an Exhibition (Revamped's names on the scorebug), no bad call.
    nx82, the stock archives with the packages (24 installed and read in place): an Exhibition, no bad call.
  - So the packages need Revamped's own qkl_fe2ig and qkl_stream; with the stock ones the game tears down at the
    first loading screen's end. A data mismatch, not the port's loader. Run 12 carries the four archives and no
    packages. The full set waits for the two archives, which only a browser can download.
  - Correction (the user downloaded qkl_fe2ig and qkl_stream): nx83, all six archives with the 24 packages, and
    nx84, all six without packages, both stop exactly as nx79 did: the two 82AAFBF8 skips (objects 00126EB0 and
    001270B0), then the null call at 83676050 on 001315F8 (guest backtrace 83676050 ← 83677BF0 ← 8366FF24 ←
    83675824 … ← 82AAFBC4, a loop thread's loop body). So it is not the packages nor a missing-archive mismatch:
    Revamped's fe2ig/stream alone reach it, as its four archives do with the packages. The same addresses every
    run (deterministic). No out-of-memory sign: host memory under 99 % throughout, the Switch heap 1.7 GB free at
    its last reading, no failed allocation logged; the game's own 512 MB was not measured. On a real Xbox 360 the
    mod with its packages works, so a port (or emulator) fault on the path the mod's data takes; not confirmed on
    the console. Run 12 (four archives, stock fe2ig/stream, no packages) stays the most of Revamped that runs.
  - nx85 (six archives, no packages, 83676050 and 83676068 added to the skip list): 83676068 skipped (object
    00131318), then the next null call at 8366168C on 00130A40 (r26, the caller's own object). The whole group is
    dead; guarding call by call only moves the stop. Not added to any toml. Run 13 (the user's request) carries
    the six archives anyway, to see whether the console does the same.
