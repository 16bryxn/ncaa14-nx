# qrenderdoc.exe --python rdc_field.py : which draws write a field pixel of the main scene target, what textures they
# sample (saved as PNG) and which events write those textures (render target, copy, resolve).
import os, struct
import renderdoc as rd

CAP = os.environ.get('RDC_CAP', 'D:/ncaa14/ncaa14-nx/app/out/pc/capturas/rdc/banjo_capture.rdc')
OUT = r'D:\ncaa14\tmp\claude\8ec81d623034f044\cd053bf8-0882-4a3c-95be-b6f8d9678058\scratchpad\rdc_out'
PIXELS = [tuple(int(v) for v in s.split(',')) for s in os.environ.get('RDC_PIXELS', '300,620 640,640 1000,560 640,330').split()]
TAG = os.environ.get('RDC_TAG', 'field')
log = open(os.path.join(OUT, os.environ.get('RDC_TAG', 'field') + '.txt'), 'w')


def p(*a):
    log.write(' '.join(str(x) for x in a) + '\n')
    log.flush()


try:
    try:
        rd.InitialiseReplay(rd.GlobalEnvironment(), [])
    except Exception as e:
        p('init:', e)
    cap = rd.OpenCaptureFile()
    cap.OpenFile(CAP, '', None)
    res, ctrl = cap.OpenCapture(rd.ReplayOptions(), None)
    p('replay:', res)
    textures = {t.resourceId: t for t in ctrl.GetTextures()}
    names = {r.resourceId: r.name for r in ctrl.GetResources()}
    sf = ctrl.GetStructuredFile()

    def tdesc(rid):
        t = textures.get(rid)
        return '%s %dx%d %s mips %d' % (rid, t.width, t.height, t.format.Name(), t.mips) if t else str(rid)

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
    # the main scene target: the 1280x720 colour target drawn into by most draws
    count = {}
    for x in draws:
        for o in x.outputs:
            if o != rd.ResourceId.Null():
                t = textures.get(o)
                if t and t.width == 1280 and t.height == 720:
                    count[o] = count.get(o, 0) + 1
    p('targets', [(tdesc(k), v) for k, v in sorted(count.items(), key=lambda kv: -kv[1])][:6])
    main = max(count, key=count.get)
    p('main', tdesc(main))
    ctrl.SetFrameEvent(int(os.environ.get('RDC_FRAME_EV', end - 1)), True)
    s = rd.TextureSave(); s.resourceId = main; s.destType = rd.FileType.PNG; s.alpha = rd.AlphaMapping.Discard
    s.comp.blackPoint = 0.0; s.comp.whitePoint = float(os.environ.get('RDC_WHITE', '8'))
    ctrl.SaveTexture(s, os.path.join(OUT, TAG + '_frame.png'))
    for k in count:
        t8 = textures.get(k)
        if 'R8G8B8A8' in t8.format.Name():
            s2 = rd.TextureSave(); s2.resourceId = k; s2.destType = rd.FileType.PNG; s2.alpha = rd.AlphaMapping.Discard
            ctrl.SaveTexture(s2, os.path.join(OUT, '%s_frame8_%s.png' % (TAG, str(k).split('::')[-1])))
    seen = set()
    for (x, y) in PIXELS:
        hist = ctrl.PixelHistory(main, x, y, rd.Subresource(0, 0, 0), rd.CompType.Typeless)
        p('--- pixel', x, y, 'modifications', len(hist))
        for m in hist:
            if not (start < m.eventId < end):
                continue
            a = by_ev.get(m.eventId)
            nm = a.GetName(sf) if a else '?'
            p('  ev', m.eventId, nm[:60], 'pre', ['%.3f' % v for v in m.preMod.col.floatValue[:3]],
              'post', ['%.3f' % v for v in m.postMod.col.floatValue[:3]], 'shader', ['%.3f' % v for v in m.shaderOut.col.floatValue[:4]],
              'passed', m.Passed())
            seen.add(m.eventId)
    for ev in sorted(seen)[:int(os.environ.get('RDC_MAXEV', '12'))]:
        ctrl.SetFrameEvent(ev, True)
        st = ctrl.GetPipelineState()
        a = by_ev.get(ev)
        p('=== event', ev, a.GetName(sf)[:60] if a else '', 'indices', a.numIndices if a else 0,
          'ps', st.GetShader(rd.ShaderStage.Pixel))
        try:
            ros = st.GetReadOnlyResources(rd.ShaderStage.Pixel)
            for r in ros:
                rid = r.descriptor.resource
                if rid == rd.ResourceId.Null():
                    continue
                p('   ps texture slot', r.access.index, tdesc(rid))
                t = textures.get(rid)
                if t and t.width >= 64:
                    mn, mx = ctrl.GetMinMax(rid, rd.Subresource(), rd.CompType.Typeless)
                    p('      min', ['%.3f' % v for v in mn.floatValue[:4]], 'max', ['%.3f' % v for v in mx.floatValue[:4]])
                    try:
                        s = rd.TextureSave()
                        s.resourceId = rid
                        s.destType = rd.FileType.PNG
                        s.alpha = rd.AlphaMapping.Discard
                        ctrl.SaveTexture(s, os.path.join(OUT, '%s_ev%d_%s.png' % (TAG, ev, str(rid).split('::')[-1])))
                    except Exception as e:
                        p('      save error', e)
                    uses = ctrl.GetUsage(rid)
                    writes = [(u.eventId, str(u.usage)) for u in uses if u.usage in (
                        rd.ResourceUsage.ColorTarget, rd.ResourceUsage.CopyDst, rd.ResourceUsage.ResolveDst,
                        rd.ResourceUsage.Clear, rd.ResourceUsage.CPUWrite, rd.ResourceUsage.GenMips)]
                    p('      writes (all frames)', writes[:20], 'of', len(writes))
        except Exception as e:
            import traceback
            p('   ros error', traceback.format_exc())
    ctrl.Shutdown()
    cap.Shutdown()
except Exception:
    import traceback
    p(traceback.format_exc())
p('done')
log.close()
os._exit(0)
