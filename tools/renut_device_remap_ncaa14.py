"""ncaa14-nx: move Renut's device offsets and guest addresses from Katamari's XDK (2.0.5632) to NCAA Football 14's
(2.0.21250). Evidence per value: out/renut_map/ncaa_device_offsets.txt (and docs/ncaa14-notes.md, "Renut's renderer at
NCAA's addresses").

Each entry names a file under app/src/renut_engine/gpu, a substring that picks exactly one line, and the literal
replacements made in that line's code (the part before its first //; comments keep their history). The line then gets
a "ncaa14-nx: OLD->NEW" tag. A line the anchor does not find once, or a literal not in its code, stops the script before
anything is written. Run once: a second run finds the new values, not the old ones, and stops.

Regions (Katamari -> NCAA): < 0x2A80 same; 0x2A80-0x2ABF +0x80; the private render state field by field; 0x2F93-0x33A3
+0x180; 0x3474-0x3487 +0x1A0; 0x34A4-0x3A87 +0x1AC; 0x4098-0x4143 +0x1B0; 0x5404-0x543F +0x1B4; 0x54A8 -> 0x5CF0;
0x56E4-0x56FB +0x848 (0x5F2C, 0x5F30, 0x5F48); the device 0x5700 -> 0x6080.

usage: python -I tools/renut_device_remap_ncaa14.py [--dry-run]
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GPU = os.path.join(ROOT, 'app', 'src', 'renut_engine', 'gpu')

E = {}  # file -> [(anchor, [(old, new), ...])]


def e(path, anchor, *pairs):
    E.setdefault(path, []).append((anchor, list(pairs)))


H = 'd3d/d3d.h'
e(H, 'kDeviceAllocSize = 0x5700', ('0x5700', '0x6080'))
e(H, 'kDeviceOffsetCreationThreadId = 10888', ('10888', '11016'))
e(H, 'kDeviceOffsetIsTitleProcess = 10892', ('10892', '11020'))
e(H, 'kDeviceOffsetBehaviorFlags = 22264', ('22264', '24392'))
e(H, 'kDeviceOffsetVertexDeclaration = 0x2E24', ('0x2E24', '0x2FD0'))
e(H, 'kDeviceOffsetIndexBuffer = 0x308C', ('0x308C', '0x320C'))
e(H, 'kDeviceOffsetRenderTargets = 0x3090', ('0x3090', '0x3210'))
e(H, 'kDeviceOffsetDepthStencil = 0x30A0', ('0x30A0', '0x3220'))
e(H, 'kDeviceOffsetStreamSources = 0x30A4', ('0x30A4', '0x3224'))
e(H, 'kDeviceOffsetStreamStrides = 0x30E8', ('0x30E8', '0x3268'))
e(H, 'kDeviceOffsetTextures = 0x30F8', ('0x30F8', '0x3278'))
e(H, 'kDeviceOffsetPixelShader = 0x318C', ('0x318C', '0x330C'))
e(H, 'kDeviceOffsetVertexShader = 0x3190', ('0x3190', '0x3310'))
e(H, 'kDeviceOffsetViewport = 0x3160', ('0x3160', '0x32E0'))
e(H, 'kDeviceOffsetPredication = 0x319C', ('0x319C', '0x331C'))
e(H, 'kDeviceOffsetCommandBuffer = 13492', ('13492', '13920'))
e(H, 'kDeviceSnapshotSize = 0x31A0', ('0x31A0', '0x3320'))
e(H, 'kDeviceOffsetVerticesRingEnd = 0x3474', ('0x3474', '0x3614'))
e(H, 'kDeviceOffsetSwapCount = 0x4098', ('0x4098', '0x4248'))
e(H, 'kDeviceOffsetFenceTag = 0x2A9C', ('0x2A9C', '0x2B1C'))
e(H, 'kDeviceOffsetSwapFenceTag = 0x2AB0', ('0x2AB0', '0x2B30'))
e(H, 'kDeviceOffsetPresentFenceTag = 0x3A44', ('0x3A44', '0x3BF0'))
e(H, 'kDeviceOffsetSwapFlags = 0x2ABD', ('0x2ABD', '0x2B3D'))

N = 'd3d/d3d_native.h'
# The private render state: Katamari 0x2DF4+0x108 (the declaration - 0x30 to HighPrecisionBlend's end); NCAA's
# declaration 0x2FD0 - 0x30 to HighPrecisionBlend 0x3078 + 16: the same 5 chunks, 17 in all.
e(N, 'constexpr uint64_t kStateTagChunks', ('TouchBits(0x2DF4, 0x108)', 'TouchBits(0x2FA0, 0xE8)'))
e(N, 'constexpr u32 FenceCompletion = 0x2A90', ('0x2A90', '0x2B10'))
e(N, 'constexpr u32 FenceTag = 0x2A9C', ('0x2A9C', '0x2B1C'))
e(N, 'constexpr u32 FenceNoWrite = 0x5404', ('0x5404', '0x55B8'))
e(N, 'constexpr u32 FenceRingBits = 0x3A30', ('0x3A30', '0x3BDC'))
e(N, 'constexpr u32 CommandBufferTagMask = 0x2AA0', ('0x2AA0', '0x2B20'))
e(N, 'constexpr u32 TilePredication = 0x2AB4', ('0x2AB4', '0x2B34'))
e(N, 'constexpr u32 RunPredication = 0x2AB8', ('0x2AB8', '0x2B38'))
e(N, 'constexpr u32 Flags = 0x2ABC', ('0x2ABC', '0x2B3C'))
e(N, 'constexpr u32 Flags1 = 0x2ABD', ('0x2ABD', '0x2B3D'))
e(N, 'constexpr u32 Flags2 = 0x2ABE', ('0x2ABE', '0x2B3E'))
e(N, 'constexpr u32 Flags3 = 0x2ABF', ('0x2ABF', '0x2B3F'))
e(N, 'constexpr u32 ScissorRect = 0x317C', ('0x317C', '0x32FC'))
e(N, 'constexpr u32 IndexBuffer = 0x308C', ('0x308C', '0x320C'))
e(N, 'constexpr u32 RenderTargets = 0x3090', ('0x3090', '0x3210'))
e(N, 'constexpr u32 DepthStencil = 0x30A0', ('0x30A0', '0x3220'))
e(N, 'constexpr u32 StreamSources = 0x30A4', ('0x30A4', '0x3224'))
e(N, 'constexpr u32 StreamStrides = 0x30E8', ('0x30E8', '0x3268'))
e(N, 'constexpr u32 Textures = 0x30F8', ('0x30F8', '0x3278'))
e(N, 'constexpr u32 Predication = 0x319C', ('0x319C', '0x331C'))
e(N, 'constexpr u32 RunPredicationState = 0x31A0', ('0x31A0', '0x3320'))
e(N, 'constexpr u32 PredicationSet = 0x31A4', ('0x31A4', '0x3324'))
e(N, 'constexpr u32 TilingSurfaces = 0x31B0', ('0x31B0', '0x3330'))
e(N, 'constexpr u32 TileCount = 0x31C4', ('0x31C4', '0x3344'))
e(N, 'constexpr u32 TileRects = 0x31C8', ('0x31C8', '0x3348'))
e(N, 'constexpr u32 TileOrigins = 0x32B8', ('0x32B8', '0x3438'))
e(N, 'constexpr u32 TilingExtent = 0x3374', ('0x3374', '0x34F4'))
e(N, 'constexpr u32 CommandBuffer = 0x34B4', ('0x34B4', '0x3660'))
e(N, 'constexpr u32 SideBuffer = 0x4140', ('0x4140', '0x42F0'))
e(N, 'constexpr u32 AutoDepthStencil = 0x39D0', ('0x39D0', '0x3B7C'))
e(N, 'constexpr u32 AutoFrontBuffer = 0x39D4', ('0x39D4', '0x3B80'))
e(N, 'constexpr u32 AutoBackBuffer = 0x39D8', ('0x39D8', '0x3B84'))

S = 'd3d/d3d_native_state.cpp'
e(S, 'constexpr u32 kBlendState = 0x2E40', ('0x2E40', '0x2FF8'))
e(S, 'constexpr u32 kBlendFlags = 0x2E44', ('0x2E44', '0x2FFC'))
e(S, 'constexpr u32 kScissorTestEnable = 0x2E48', ('0x2E48', '0x3000'))
e(S, 'constexpr u32 kColorWriteEnable = 0x2E4C', ('0x2E4C', '0x3004'))
e(S, 'constexpr u32 kZEnable = 0x2E5C', ('0x2E5C', '0x3014'))
e(S, 'constexpr u32 kStencilEnable = 0x2E60', ('0x2E60', '0x3018'))
e(S, 'constexpr u32 kPointSpriteEnable = 0x2E64', ('0x2E64', '0x301C'))
e(S, 'constexpr u32 kPointSize = 0x2E6C', ('0x2E6C', '0x3024'))
e(S, 'constexpr u32 kPointSizeMin = 0x2E70', ('0x2E70', '0x3028'))
e(S, 'constexpr u32 kPointSizeMax = 0x2E74', ('0x2E74', '0x302C'))
e(S, 'constexpr u32 kHighPrecisionBlend = 0x2EF4', ('0x2EF4', '0x3078'))
e(S, 'constexpr u32 kPresentInterval = 0x3504', ('0x3504', '0x36B0'))
e(S, 'constexpr u32 kMaxAnisotropy = 0x2E8C', ('0x2E8C', '0x2A70'))
e(S, 'constexpr u32 kMaxMipLevel = 0x2EA6', ('0x2EA6', '0x3044'))
e(S, 'constexpr u32 kMinMipLevel = 0x2EC0', ('0x2EC0', '0x305E'))
e(S, 'constexpr u32 kZFilter = 0x2EDA', ('0x2EDA', '0x2A8A'))
e(S, 'constexpr u32 kStreamDeclStrides = 0x2E30', ('0x2E30', '0x2FE8'))
e(S, 'constexpr u32 kGprAllocation = 0x2AA8', ('0x2AA8', '0x2B28'))
e(S, 'constexpr u32 kScreenExtentQueryMode = 0x2AA4', ('0x2AA4', '0x2B24'))
e(S, 'constexpr u32 kRenderStateTable = 0x82AD8E48', ('0x82AD8E48', '0x83E46C20'))
e(S, 'constexpr u32 kSamplerStateTable = 0x82AD9308', ('0x82AD9308', '0x83E470E0'))
e(S, '!device.B(0x2F93) && TilingBoundSurfaces(device)', ('0x2F93', '0x3113'))
e(S, 'device.W(0x336C), 18, 14)', ('0x336C', '0x34EC'))
e(S, 'constexpr u32 kFormatTable = 0x820FA9D0', ('0x820FA9D0', '0x82003170'))
e(S, 'constexpr u32 kExportCount = 0x34A8', ('0x34A8', '0x3654'))
e(S, 'constexpr u32 kExportNanVertexDone = 0x34AC', ('0x34AC', '0x3658'))
e(S, 'constexpr u32 kExportFlags = 0x34B0', ('0x34B0', '0x365C'))

D = 'd3d/hooks/device.cpp'
e(D, 'constexpr u32 kDeviceOffsetFlags = 10940', ('10940', '11068'))
e(D, 'constexpr u32 kDeviceOffsetFlags2 = 10941', ('10941', '11069'))
e(D, 'constexpr u32 kDeviceOffsetFenceCompletion = 10896', ('10896', '11024'))
e(D, 'constexpr u32 kDeviceOffsetInKickOff = 13216', ('13216', '13600'))
e(D, 'constexpr u32 kDeviceOffsetSideBuffer = 16704', ('16704', '17136'))
e(D, 'constexpr u32 kDeviceOffsetsMinusOne[] = {21532, 21536, 14912}',
  ('21532', '21968'), ('21536', '21972'), ('14912', '15340'))
e(D, 'constexpr u32 kDeviceOffsetGlobalQword = 10880', ('10880', '11008'))
e(D, 'constexpr u32 kGlobalQwordVa = 0x82AD93F8', ('0x82AD93F8', '0x83E472F0'))
e(D, 'constexpr u32 kDeviceOffsetCriticalSection0 = 14920', ('14920', '15348'))
e(D, 'constexpr u32 kDeviceOffsetCriticalSection1 = 14948', ('14948', '15376'))
e(D, 'constexpr u32 kDeviceOffsetPerfFrequency = 21560', ('21560', '21996'))
e(D, 'constexpr u32 kDeviceOffsetTitleMinusOne = 21672', ('21672', '23792'))
e(D, 'constexpr u32 kVdGlobalDeviceImportSlot = 0x82000750', ('0x82000750', '0x820008FC'))
e(D, 'constexpr u32 kDeviceOffsetGammaRamp = 0x3A84', ('0x3A84', '0x3C30'))
e(D, 'constexpr u32 kDeviceOffsetScalerParameters = 0x3584', ('0x3584', '0x3730'))
e(D, 'constexpr u32 kDeviceOffsetGammaUpdateFlags = 0x412C', ('0x412C', '0x42DC'))
e(D, 'd.SetQ(0x2E28, 0x00000000FFFFFFFFull)', ('0x2E28', '0x2FD8'))
e(D, 'd.SetW(0x2AA4, 0xE);', ('0x2AA4', '0x2B24'))
e(D, 'const u32 present_interval = d.W(0x3504)', ('0x3504', '0x36B0'))
e(D, 'const u32 behavior_flags2 = d.W(0x56F8)', ('0x56F8', '0x5F48'))
e(D, 'd.SetW(0x2F98, 5);', ('0x2F98', '0x3118'))
e(D, 'd.SetW(0x2F9C, 1);', ('0x2F9C', '0x311C'))
e(D, 'd.SetW(0x3088, 2);', ('0x3088', '0x3208'))
e(D, 'd.SetW(0x2FD0, 0x2A23B9);', ('0x2FD0', '0x3150'))
e(D, 'd.SetH(0x2FCC, 0);', ('0x2FCC', '0x314C'))
e(D, 'd.SetH(0x2FCE, 0);', ('0x2FCE', '0x314E'))
e(D, 'd.SetB(0x2FD4, 0);', ('0x2FD4', '0x3154'))
e(D, 'd.SetB(0x2FD5, 0);', ('0x2FD5', '0x3155'))
e(D, 'd.SetB(0x2FD6, 0);', ('0x2FD6', '0x3156'))
e(D, 'd.SetW(0x2FDC, ~0u);', ('0x2FDC', '0x315C'))
e(D, 'd.SetW(0x2FE0, 0);', ('0x2FE0', '0x3160'))
e(D, 'd.SetW(0x2FD8, 0x00FF0000);', ('0x2FD8', '0x3158'))
e(D, 'd.SetW(0x2FB0, 1);', ('0x2FB0', '0x3130'))
e(D, 'd.SetW(0x2FB4, 0);', ('0x2FB4', '0x3134'))
e(D, 'd.SetW(0x2FC8, 0);', ('0x2FC8', '0x3148'))
e(D, 'd.SetW(d3d::kDeviceOffsetVertexDeclaration, d.va + 0x2F98)', ('0x2F98', '0x3118'))
e(D, 'd.SetW(0x3504, present_interval)', ('0x3504', '0x36B0'))
e(D, 'const u32 flags2 = d.W(0x56F8)', ('0x56F8', '0x5F48'))
e(D, 'd.SetW(0x56F8, (behavior_flags2 & 1)', ('0x56F8', '0x5F48'))
e(D, 'd.SetW(0x540C, u32(mode.display_width))', ('0x540C', '0x55C0'))
e(D, 'd.SetW(0x5414, u32(mode.display_width))', ('0x5414', '0x55C8'))
e(D, 'd.SetW(0x5418, u32(i64(float(mode.refresh_rate)', ('0x5418', '0x55CC'))
e(D, 'd.SetW(0x5410, u32(mode.display_height))', ('0x5410', '0x55C4'))
e(D, 'd.SetW(0x34D0 + i * 4, p[i])', ('0x34D0', '0x367C'))
e(D, 'd.SetW(0x3510, (front_format & 0x3F)', ('0x3510', '0x36BC'))
e(D, 'd.SetW(16688, 0);', ('16688', '17120'))
e(D, 'd.SetW(0x3330 + i * 4, (y / tile_height)', ('0x3330', '0x34B0'))
e(D, 'd.SetW(0x336C, pitch);', ('0x336C', '0x34EC'))
e(D, 'd.SetW(0x3370, ((unit + width - 1) / unit) * unit)', ('0x3370', '0x34F0'))
e(D, '(d.W(0x2E44) & 0xE0000) != 0x40000', ('0x2E44', '0x2FFC'))
e(D, 'd.SetW(0x3A38, 8);', ('0x3A38', '0x3BE4'))
e(D, 'd.SetW(0x3A2C, 0);', ('0x3A2C', '0x3BD8'))
e(D, 'd.SetW(0x3A28, bw(kBufferAllocatorSize))', ('0x3A28', '0x3BD4'))
e(D, 'for (u32 offset = 0x34B8; offset <= 0x34CC; offset += 4)', ('0x34B8', '0x3664'), ('0x34CC', '0x3678'))
e(D, 'd.SetW(0x337C, 0);', ('0x337C', '0x34FC'))
e(D, 'd.SetW(0x31A8, 2);', ('0x31A8', '0x3328'))
e(D, 'd.SetW(0x3198, native::Extract(d.W(native::off::DepthControl), 4, 3))', ('0x3198', '0x3318'))
e(D, 'if (d.W(0x3370) != (d.W(native::off::SurfaceInfo) & 0x3FFF))', ('0x3370', '0x34F0'))
e(D, 'constexpr u32 kDeviceOffsetOwnerThread = 0x2A88', ('0x2A88', '0x2B08'))
e(D, 'constexpr u32 kDeviceCapsVa = 0x820FC1F8', ('0x820FC1F8', '0x82003A98'))
e(D, 'mode[0] = d.W(0x34D0);', ('0x34D0', '0x367C'))
e(D, 'mode[1] = d.W(0x34D4);', ('0x34D4', '0x3680'))
e(D, 'mode[2] = d.W(0x5418);', ('0x5418', '0x55CC'))
e(D, 'mode[3] = d.W(0x34D8);', ('0x34D8', '0x3684'))
e(D, 'const u32 pending = d.W(0x56E4);', ('0x56E4', '0x5F2C'))
e(D, 'if (pending && !(d.W(0x56E8) & 0x80000000u))', ('0x56E8', '0x5F30'))
e(D, 'd.SetW(0x56E8, d.W(0x56E8) | 0x80000000u);', ('0x56E8', '0x5F30'))

R = 'd3d/hooks/draw.cpp'
e(R, 'constexpr u32 kFullViewport = 0x820FAEB4', ('0x820FAEB4', '0x820015D0'))
e(R, 'd.SetW(0x337C, flags);', ('0x337C', '0x34FC'))
e(R, 'std::memcpy(d.bytes + 0x3380, color, 16);', ('0x3380', '0x3500'))
e(R, 'std::memset(d.bytes + 0x3380, 0, 16);', ('0x3380', '0x3500'))
e(R, 'd.SetF(0x3390, clear_z);', ('0x3390', '0x3510'))
e(R, 'd.SetW(0x3394, clear_stencil);', ('0x3394', '0x3514'))
e(R, 'd.SetW(0x31AC, target ? target', ('0x31AC', '0x332C'))
e(R, 'd.SetW(0x31A8, 2);', ('0x31A8', '0x3328'))
e(R, 'const u32 surface = d.W(0x31AC);', ('0x31AC', '0x332C'))
e(R, 'dest_x, dest_y, 0, 0, device + 0x3380,', ('0x3380', '0x3500'))
e(R, 'd.F(0x3390), d.W(0x3394), 0);', ('0x3390', '0x3510'), ('0x3394', '0x3514'))
e(R, 'd.SetW(0x31AC, 0);', ('0x31AC', '0x332C'))
e(R, 'native::Swap(device, front_buffer, device + 0x3530)', ('0x3530', '0x36DC'))

e('d3d/hooks/resource.cpp', 'constexpr u32 kFormatTable = 0x820FA9D0', ('0x820FA9D0', '0x82003170'))
e('d3d/hooks/resource.cpp', 'constexpr u32 kHiZOwnerVa = 0x8315E830', ('0x8315E830', '0x83F668AC'))

T = 'd3d/hooks/state.cpp'
e(T, 'what, f(0x3160), f(0x3164), f(0x3168), f(0x316C), i32(d.W(0x317C))',
  ('0x3160', '0x32E0'), ('0x3164', '0x32E4'), ('0x3168', '0x32E8'), ('0x316C', '0x32EC'), ('0x317C', '0x32FC'),
  ('0x3180', '0x3300'), ('0x3184', '0x3304'))
e(T, 'i32(d.W(0x3188)), d.W(0x2E48)', ('0x3188', '0x3308'), ('0x2E48', '0x3000'))

W = 'render/draw.h'
e(W, 'constexpr u32 kDeviceOwnDeclarationBegin = 0x2F98', ('0x2F98', '0x3118'), ('0x2F98', '0x3118'))
e(W, 'if (at < 0x2DF8)', ('0x2DF8', '0x2FA4'))
e(W, 'if (at < 0x2EF8)', ('0x2EF8', '0x307C'))
e(W, 'if (at < 0x317C)', ('0x317C', '0x32FC'))

e('render/draw.cpp', 'constexpr u32 kDeviceDeclarationOffset = 0x2F98', ('0x2F98', '0x3118'))
e('backend/queued.cpp', 'constexpr u32 kDeltaPrivateUnreadBegin = 10880, kDeltaPrivateUnreadEnd = 11776',
  ('11776', '12224'))


def main():
    dry = '--dry-run' in sys.argv
    out = {}
    errors = []
    count = 0
    for path, entries in E.items():
        full = os.path.join(GPU, path)
        with open(full, 'r', encoding='utf-8', newline='') as f:
            lines = f.read().split('\n')
        for anchor, pairs in entries:
            hits = [i for i, l in enumerate(lines) if anchor in l]
            if len(hits) != 1:
                errors.append(f'{path}: anchor {anchor!r} found {len(hits)} times')
                continue
            i = hits[0]
            line = lines[i]
            cut = line.find('//')
            code, comment = (line, '') if cut < 0 else (line[:cut], line[cut:])
            tags = []
            for old, new in pairs:
                pat = re.compile(r'(?<![0-9A-Za-z_])' + re.escape(old) + r'(?![0-9A-Za-z_])')
                if not pat.search(code):
                    errors.append(f'{path}:{i + 1}: {old} not in the code of {line.strip()!r}')
                    continue
                code = pat.sub(new, code, count=1)
                tags.append(f'{old}->{new}')
            tag = 'ncaa14-nx: ' + ', '.join(tags)
            if comment:
                lines[i] = code + comment + '; ' + tag
            else:
                lines[i] = code.rstrip() + '  // ' + tag
            count += 1
        out[full] = lines
    if errors:
        print('\n'.join(errors))
        print(f'{len(errors)} errors: nothing written')
        return 1
    if not dry:
        for full, lines in out.items():
            with open(full, 'w', encoding='utf-8', newline='') as f:
                f.write('\n'.join(lines))
    print(f'{count} lines {"would change" if dry else "changed"} in {len(out)} files')
    return 0


if __name__ == '__main__':
    sys.exit(main())
