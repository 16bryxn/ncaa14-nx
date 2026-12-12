# qrenderdoc.exe --python rdc_dbg.py : the frame (before the main target's last clear) as <tag>_frame.png, and for each
# pixel of RDC_PIXELS its history and, for draws whose pixel shader is RDC_PS (or every draw if unset), a shader debug
# trace: the value of every variable named in RDC_VARS (comma list; the Sample results of the disassembly) and the
# texture each Sample used.
import os
import renderdoc as rd

CAP = os.environ.get('RDC_CAP', 'D:/ncaa14/ncaa14-nx/app/out/pc/capturas/rdc/rdc10_coin.rdc')
OUT = r'D:\ncaa14\tmp\claude\8ec81d623034f044\cd053bf8-0882-4a3c-95be-b6f8d9678058\scratchpad\rdc_out'
PIXELS = [tuple(int(v) for v in s.split(',')) for s in os.environ.get('RDC_PIXELS', '').split()]
TAG = os.environ.get('RDC_TAG', 'dbg')
VARS = [v for v in os.environ.get('RDC_VARS', '').split(',') if v]
MAXSTEPS = int(os.environ.get('RDC_MAXSTEPS', '400000'))
log = open(os.path.join(OUT, TAG + '.txt'), 'w')


def p(*a):
    log.write(' '.join(str(x) for x in a) + '\n')
    log.flush()


def val(v):
    try:
        n = min(4, v.columns or 4)
        return ['%.4f' % v.value.f32v[i] for i in range(n)] + ['u%d' % v.value.u32v[i] for i in range(n)]
    except Exception:
        return str(v)


try:
    try:
        rd.InitialiseReplay(rd.GlobalEnvironment(), [])
    except Exception as e:
        p('init:', e)
    cap = rd.OpenCaptureFile()
    cap.OpenFile(CAP, '', None)
    res, ctrl = cap.OpenCapture(rd.ReplayOptions(), None)
    p('replay:', res, 'api', ctrl.GetAPIProperties().pipelineType)
    textures = {t.resourceId: t for t in ctrl.GetTextures()}
    names = {r.resourceId: r.name for r in ctrl.GetResources()}
    sf = ctrl.GetStructuredFile()
    actions = []

    def walk(a):
        for c in a:
            actions.append(c)
            walk(c.children)

    walk(ctrl.GetRootActions())
    by_ev = {a.eventId: a for a in actions}
    presents = [x.eventId for x in actions if (x.flags & rd.ActionFlags.Present)]
    start, end = presents[0], presents[1]
    draws = [x for x in actions if (x.flags & rd.ActionFlags.Drawcall) and start < x.eventId < end]
    count = {}
    for x in draws:
        for o in x.outputs:
            t = textures.get(o)
            if t and t.width == 1280 and t.height == 720:
                count[o] = count.get(o, 0) + 1
    main = max(count, key=count.get)
    clears = [u.eventId for u in ctrl.GetUsage(main) if u.usage == rd.ResourceUsage.Clear and start < u.eventId < end]
    frame_ev = int(os.environ.get('RDC_FRAME_EV', '0')) or ((clears[-1] - 1) if clears else end - 1)
    p('main', main, 'clears', clears[-3:], 'frame ev', frame_ev)
    ctrl.SetFrameEvent(frame_ev, True)
    s = rd.TextureSave(); s.resourceId = main; s.destType = rd.FileType.PNG; s.alpha = rd.AlphaMapping.Discard
    s.comp.blackPoint = 0.0; s.comp.whitePoint = float(os.environ.get('RDC_WHITE', '1'))
    ctrl.SaveTexture(s, os.path.join(OUT, TAG + '_frame.png'))
    want_ps = os.environ.get('RDC_PS', '')
    for (x, y) in PIXELS:
        hist = ctrl.PixelHistory(main, x, y, rd.Subresource(0, 0, 0), rd.CompType.Typeless)
        p('--- pixel', x, y)
        evs = []
        for m in hist:
            if not (start < m.eventId <= frame_ev):
                continue
            a = by_ev.get(m.eventId)
            p('  ev', m.eventId, (a.GetName(sf) if a else '?')[:50], 'pre', ['%.3f' % v for v in m.preMod.col.floatValue[:3]],
              'post', ['%.3f' % v for v in m.postMod.col.floatValue[:3]],
              'shader', ['%.3f' % v for v in m.shaderOut.col.floatValue[:4]], 'passed', m.Passed())
            if m.Passed() and m.eventId not in evs:
                evs.append(m.eventId)
        for ev in evs:
            ctrl.SetFrameEvent(ev, False)
            st = ctrl.GetPipelineState()
            ps = st.GetShader(rd.ShaderStage.Pixel)
            if want_ps and str(ps).split('::')[-1] != want_ps:
                continue
            p('=== debug ev', ev, 'ps', ps)
            for r in st.GetReadOnlyResources(rd.ShaderStage.Pixel):
                rid = r.descriptor.resource
                if rid != rd.ResourceId.Null():
                    t = textures.get(rid)
                    p('   slot', r.access.index, rid, names.get(rid, '')[:70],
                      '%dx%d %s' % (t.width, t.height, t.format.Name()) if t else '')
            inputs = rd.DebugPixelInputs()
            trace = ctrl.DebugPixel(x, y, inputs)
            if trace.debugger is None:
                p('   no debugger')
                continue
            last = {}
            steps = 0
            while steps < MAXSTEPS:
                states = ctrl.ContinueDebug(trace.debugger)
                if not states:
                    break
                for stt in states:
                    steps += 1
                    for c in stt.changes:
                        nm = c.after.name
                        if not VARS or nm in VARS:
                            if nm not in last:
                                last[nm] = val(c.after)
                            else:
                                last[nm] = val(c.after)
            p('   steps', steps)
            for nm in (VARS or sorted(last)):
                if nm in last:
                    p('   ', nm, last[nm])
            ctrl.FreeTrace(trace)
    ctrl.Shutdown()
    cap.Shutdown()
except Exception:
    import traceback
    p(traceback.format_exc())
p('done')
log.close()
os._exit(0)
