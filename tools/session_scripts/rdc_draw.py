# Run inside qrenderdoc: qrenderdoc.exe --python rdc_passes.py   (paths below)
# Lists the capture's passes (runs of draws into the same outputs), copies between them, and saves each colour target
# as it is after its last pass (PNG), for finding where the in-game scene goes missing.
import os
import renderdoc as rd

CAP = r'D:\ncaa14\ncaa14-nx\app\out\pc\capturas\rdc\banjo_capture.rdc'
OUT = r'D:\ncaa14\tmp\claude\8ec81d623034f044\cd053bf8-0882-4a3c-95be-b6f8d9678058\scratchpad\rdc_out'
os.makedirs(OUT, exist_ok=True)
log = open(os.path.join(OUT, 'draw.txt'), 'w')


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
        draws = [x for x in actions if (x.flags & rd.ActionFlags.Drawcall) and 315 <= x.eventId <= 1876]
        draws.sort(key=lambda x: -x.numIndices)
        for x in draws[:3] + [d for d in draws if d.eventId in (400, 401)][:1]:
            ev = x.eventId
            ctrl.SetFrameEvent(ev, True)
            st = ctrl.GetPipelineState()
            p('--- event', ev, x.GetName(ctrl.GetStructuredFile()), 'indices', x.numIndices, 'instances', x.numInstances)
            vp = st.GetViewport(0)
            p('viewport', vp.x, vp.y, vp.width, vp.height, vp.minDepth, vp.maxDepth)
            sc = st.GetScissor(0)
            p('scissor', sc.x, sc.y, sc.width, sc.height, sc.enabled)
            d3 = ctrl.GetD3D12PipelineState()
            ds = d3.outputMerger.depthStencilState
            p('depth enable', ds.depthEnable, 'write', ds.depthWrites, 'func', ds.depthFunction, 'stencil', ds.stencilEnable)
            rs = d3.rasterizer.state
            p('cull', rs.cullMode, 'fill', rs.fillMode, 'frontCCW', rs.frontCCW, 'depthClip', rs.depthClip)
            bl = d3.outputMerger.blendState.blends
            if bl:
                p('blend0 enable', bl[0].enabled, 'mask', bl[0].writeMask, 'src', bl[0].colorBlend.source, 'dst', bl[0].colorBlend.destination)
            try:
                mesh = ctrl.GetPostVSData(0, 0, rd.MeshDataStage.VSOut)
                p('postvs vertices', mesh.numIndices, 'stride', mesh.vertexByteStride, 'posIndex', mesh.vertexResourceId)
                data = ctrl.GetBufferData(mesh.vertexResourceId, mesh.vertexByteOffset, mesh.vertexByteStride * 6)
                for i in range(min(6, len(data) // max(1, mesh.vertexByteStride))):
                    off = i * mesh.vertexByteStride
                    p('  pos', struct.unpack_from('<4f', data, off))
            except Exception as e:
                p('postvs error', e)
        for ev in (316, 1876):
            ctrl.SetFrameEvent(ev, True)
            dt = ctrl.GetPipelineState().GetDepthTarget().resource
            if dt != rd.ResourceId.Null():
                mn, mx = ctrl.GetMinMax(dt, rd.Subresource(), rd.CompType.Typeless)
                p('depth at', ev, tname(dt), 'min', list(mn.floatValue)[:2], 'max', list(mx.floatValue)[:2])

    except Exception:
        import traceback
        p(traceback.format_exc())
    ctrl.Shutdown()
cap.Shutdown()
p('done')
log.close()
os._exit(0)
