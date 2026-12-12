# Run inside qrenderdoc: qrenderdoc.exe --python rdc_passes.py   (paths below)
# Lists the capture's passes (runs of draws into the same outputs), copies between them, and saves each colour target
# as it is after its last pass (PNG), for finding where the in-game scene goes missing.
import os
import renderdoc as rd

CAP = r'D:\ncaa14\ncaa14-nx\app\out\pc\capturas\rdc\banjo_capture.rdc'
OUT = r'D:\ncaa14\tmp\claude\8ec81d623034f044\cd053bf8-0882-4a3c-95be-b6f8d9678058\scratchpad\rdc_out'
os.makedirs(OUT, exist_ok=True)
log = open(os.path.join(OUT, 'passes.txt'), 'w')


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
    p('actions:', len(actions))
    cur, count, first = None, 0, 0
    last_event_of = {}
    for a in actions:
        f = a.flags
        if f & rd.ActionFlags.Drawcall or f & rd.ActionFlags.Clear or f & rd.ActionFlags.Dispatch:
            outs = tuple(o for o in a.outputs if o != rd.ResourceId.Null())
            key = (outs, a.depthOut)
            for o in outs:
                last_event_of[o] = a.eventId
            if key != cur:
                if cur is not None:
                    p('  %5d draws, events %d-%d' % (count, first, prev))
                cur, count, first = key, 0, a.eventId
                p('pass @%d -> %s | depth %s' % (a.eventId, ', '.join(tname(o) for o in outs) or '-',
                                                 tname(a.depthOut) if a.depthOut != rd.ResourceId.Null() else '-'))
            count += 1
            prev = a.eventId
        elif f & (rd.ActionFlags.Copy | rd.ActionFlags.Resolve | rd.ActionFlags.Present):
            if cur is not None:
                p('  %5d draws, events %d-%d' % (count, first, prev))
                cur = None
            p('%s @%d %s: %s -> %s' % ('present' if f & rd.ActionFlags.Present else 'copy', a.eventId,
                                       a.customName or a.GetName(ctrl.GetStructuredFile()),
                                       tname(a.copySource), tname(a.copyDestination)))
    if cur is not None:
        p('  %5d draws, events %d-%d' % (count, first, prev))
    # each colour target as it is right after the last draw into it
    for rid, ev in sorted(last_event_of.items(), key=lambda kv: kv[1]):
        t = textures.get(rid)
        if not t or t.width < 64:
            continue
        ctrl.SetFrameEvent(ev, True)
        s = rd.TextureSave()
        s.resourceId = rid
        s.destType = rd.FileType.PNG
        s.alpha = rd.AlphaMapping.Discard
        fn = os.path.join(OUT, 'ev%05d_%s.png' % (ev, str(int(rid))))
        r = ctrl.SaveTexture(s, fn)
        p('saved', fn, tname(rid), r)
    ctrl.Shutdown()
cap.Shutdown()
p('done')
log.close()
os._exit(0)
