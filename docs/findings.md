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

- **Tag:** RENUT (the default), NCAA-ONLY (the value). **Status:** open. The fix is a command-line value; it is not yet
  the port's default.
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

- **Tag:** RENUT (resolve readback), NCAA-ONLY (the field). **Status:** open. Waiting for the user's decision before
  any new readback path, as the session prompt asks.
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
