# Run inside qrenderdoc: qrenderdoc.exe --python rdc_passes.py   (paths below)
# Lists the capture's passes (runs of draws into the same outputs), copies between them, and saves each colour target
# as it is after its last pass (PNG), for finding where the in-game scene goes missing.
import os
import renderdoc as rd

CAP = r'D:\ncaa14\ncaa14-nx\app\out\pc\capturas\rdc\banjo_capture.rdc'
OUT = r'D:\ncaa14\tmp\claude\8ec81d623034f044\cd053bf8-0882-4a3c-95be-b6f8d9678058\scratchpad\rdc_out'
os.makedirs(OUT, exist_ok=True)
log = open(os.path.join(OUT, 'cmp.txt'), 'w')


def p(*a):
    log.write(' '.join(str(x) for x in a) + '\n')
    log.flush()


try:
    rd.InitialiseReplay(rd.GlobalEnvironment(), [])
except Exception as e:  # already initialised inside qrenderdoc
    p('init:', e)
cap = rd.OpenCaptureFile()
res = cap.OpenFile(CAP, '', None)
p('open:', res)
ctrl = None
if res == rd.ResultCode.Succeeded:
    res, ctrl = cap.OpenCapture(rd.ReplayOptions(), None)
    p('replay:', res)
if ctrl:
    textures = {t.resourceId: t for t in ctrl.GetTextures()}
    names = {r.resourceId: r.name for r in ctrl.GetResources()}

    def tname(rid):
        t = textures.get(rid)
        if not t:
            return str(rid)
        return '%s %dx%d %s' % (names.get(rid, str(rid)), t.width, t.height, t.format.Name())


    actions = []

    def walk(a):
        for c in a:
            actions.append(c)
            walk(c.children)

    walk(ctrl.GetRootActions())
    try:
        import struct
        for ev in (326, 1373):
            ctrl.SetFrameEvent(ev, True)
            st = ctrl.GetPipelineState()
            refl = st.GetShaderReflection(rd.ShaderStage.Vertex)
            p('event', ev, 'vs cbuffers', len(refl.constantBlocks) if refl else None)
            for i, cb in enumerate(refl.constantBlocks if refl else []):
                desc = st.GetConstantBlock(rd.ShaderStage.Vertex, i, 0).descriptor
                p(' cb', i, cb.name, 'size', cb.byteSize, 'res', desc.resource, 'off', desc.byteOffset, 'len', desc.byteSize)
                if desc.resource != rd.ResourceId.Null():
                    data = ctrl.GetBufferData(desc.resource, desc.byteOffset, cb.byteSize)
                    vals = struct.unpack_from('<%df' % (len(data) // 4), data)
                    nz = sum(1 for v in vals if v != 0.0)
                    regs = [r for r in range(len(vals)//4) if any(vals[4*r+k] != 0.0 for k in range(4))]
                    p('   nonzero floats', nz, 'of', len(vals), 'registers', regs)
                    for r in regs:
                        if r >= 150: p('     c%d' % r, ['%.4g' % v for v in vals[4*r:4*r+4]])
            ins = st.GetVertexInputs()
            p('vertex inputs', len(ins))
            try:
                import re
                targets = ctrl.GetDisassemblyTargets(True)
                dis = ctrl.DisassembleShader(st.GetGraphicsPipelineObject(), refl, targets[0])
                used = sorted(set(re.findall(r'cb\d+\[\d+\]', dis)), key=lambda s: (s.split('[')[0], int(s.split('[')[1][:-1])))
                p('  vs uses', len(used), used[:60])
                open(os.path.join(OUT, 'vs_%d.txt' % ev), 'w').write(dis)
            except Exception as e:
                p('  dis error', e)
            for vi in ins[:6]:
                p('  input', vi.name, vi.format.Name(), 'slot', vi.vertexBuffer, 'off', vi.byteOffset)
            vbs = st.GetVBuffers()
            for i, vb in enumerate(vbs[:4]):
                if vb.resourceId != rd.ResourceId.Null():
                    data = ctrl.GetBufferData(vb.resourceId, vb.byteOffset, 64)
                    p('  vb', i, 'stride', vb.byteStride, 'bytes', data[:48].hex())
    except Exception:
        import traceback
        p(traceback.format_exc())
    ctrl.Shutdown()
cap.Shutdown()
p('done')
log.close()
os._exit(0)
