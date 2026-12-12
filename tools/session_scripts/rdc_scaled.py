# Run inside qrenderdoc: qrenderdoc.exe --python rdc_passes.py   (paths below)
# Lists the capture's passes (runs of draws into the same outputs), copies between them, and saves each colour target
# as it is after its last pass (PNG), for finding where the in-game scene goes missing.
import os
import renderdoc as rd

CAP = r'D:\ncaa14\ncaa14-nx\app\out\pc\capturas\rdc\banjo_capture.rdc'
OUT = r'D:\ncaa14\tmp\claude\8ec81d623034f044\cd053bf8-0882-4a3c-95be-b6f8d9678058\scratchpad\rdc_out'
os.makedirs(OUT, exist_ok=True)
log = open(os.path.join(OUT, 'scaled.txt'), 'w')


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


    want = [(1876, 'R16G16B16A16_FLOAT', 1280), (1899, 'R10G10B10A2_UNORM', 1280)]
    for ev, fmt, w in want:
        ctrl.SetFrameEvent(ev, True)
        st = ctrl.GetPipelineState()
        for o in st.GetOutputTargets():
            rid = o.resource
            t = textures.get(rid)
            if not t or t.width != w or t.format.Name() != fmt:
                continue
            mn, mx = ctrl.GetMinMax(rid, rd.Subresource(), rd.CompType.Typeless)
            p('event', ev, fmt, 'min', list(mn.floatValue)[:4], 'max', list(mx.floatValue)[:4])
            top = max(list(mx.floatValue)[:3]) or 1.0
            s = rd.TextureSave()
            s.resourceId = rid
            s.destType = rd.FileType.PNG
            s.alpha = rd.AlphaMapping.Discard
            s.comp.blackPoint = min(list(mn.floatValue)[:3])
            s.comp.whitePoint = top
            fn = os.path.join(OUT, 'scaled%05d_%s.png' % (ev, fmt))
            p('saved', fn, ctrl.SaveTexture(s, fn), 'white point', top)
    ctrl.Shutdown()
cap.Shutdown()
p('done')
log.close()
os._exit(0)
