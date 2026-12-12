# qrenderdoc.exe --python rdc_vsall.py : every draw of the capture with its post-VS clip-space spread (first 64
# vertices), the colour target, and a flag for draws whose positions are all zero / not finite.
import os, struct, math
import renderdoc as rd

CAP = r'D:\ncaa14\ncaa14-nx\app\out\pc\capturas\rdc\banjo_capture.rdc'
OUT = r'D:\ncaa14\tmp\claude\8ec81d623034f044\cd053bf8-0882-4a3c-95be-b6f8d9678058\scratchpad\rdc_out'
os.makedirs(OUT, exist_ok=True)
log = open(os.path.join(OUT, 'vsall.txt'), 'w')


def p(*a):
    log.write(' '.join(str(x) for x in a) + '\n')
    log.flush()


try:
    try:
        rd.InitialiseReplay(rd.GlobalEnvironment(), [])
    except Exception as e:
        p('init:', e)
    cap = rd.OpenCaptureFile()
    res = cap.OpenFile(CAP, '', None)
    res, ctrl = cap.OpenCapture(rd.ReplayOptions(), None)
    p('replay:', res)
    textures = {t.resourceId: t for t in ctrl.GetTextures()}
    actions = []

    def walk(a):
        for c in a:
            actions.append(c)
            walk(c.children)

    walk(ctrl.GetRootActions())
    draws = [x for x in actions if (x.flags & rd.ActionFlags.Drawcall)]
    p('draws', len(draws), 'events', draws[0].eventId if draws else 0, '-', draws[-1].eventId if draws else 0)
    # first frame only: up to the first Present
    presents = [x.eventId for x in actions if (x.flags & rd.ActionFlags.Present)]
    start = presents[0] if presents else 0
    end = presents[1] if len(presents) > 1 else 1 << 30
    p("presents", presents)
    p('first present', end)
    for x in draws:
        if x.eventId < start:
            continue
        if x.eventId > end:
            break
        ctrl.SetFrameEvent(x.eventId, True)
        st = ctrl.GetPipelineState()
        outs = [o.resource for o in st.GetOutputTargets() if o.resource != rd.ResourceId.Null()]
        t = textures.get(outs[0]) if outs else None
        tgt = '%dx%d %s' % (t.width, t.height, t.format.Name()) if t else '-'
        vs = st.GetShader(rd.ShaderStage.Vertex)
        line = 'ev %5d n %6d inst %d vs %s tgt %s' % (x.eventId, x.numIndices, x.numInstances, vs, tgt)
        try:
            mesh = ctrl.GetPostVSData(0, 0, rd.MeshDataStage.VSOut)
            n = min(64, mesh.numIndices)
            data = ctrl.GetBufferData(mesh.vertexResourceId, mesh.vertexByteOffset, mesh.vertexByteStride * n)
            xs, ys, ws = [], [], []
            bad = 0
            for i in range(min(n, len(data) // max(1, mesh.vertexByteStride))):
                v = struct.unpack_from('<4f', data, i * mesh.vertexByteStride)
                if not all(math.isfinite(c) for c in v):
                    bad += 1
                    continue
                if v[3] != 0:
                    xs.append(v[0] / v[3]); ys.append(v[1] / v[3])
                ws.append(v[3])
            flag = ''
            if not ws or all(w == 0 for w in ws):
                flag = ' ZERO'
            if bad:
                flag += ' NAN%d' % bad
            if xs:
                line += ' ndc x %.2f..%.2f y %.2f..%.2f w %.2f..%.2f%s' % (min(xs), max(xs), min(ys), max(ys), min(ws), max(ws), flag)
            else:
                line += flag
        except Exception as e:
            line += ' postvs error %s' % e
        p(line)
    ctrl.Shutdown()
    cap.Shutdown()
except Exception:
    import traceback
    p(traceback.format_exc())
p('done')
log.close()
os._exit(0)
