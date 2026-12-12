# qrenderdoc.exe --python rdc_mips.py : save every mip of the listed textures (RGB and alpha separately) at event RDC_EV,
# with min/max per mip. RDC_IDS = "17356 17354 16708".
import os
import renderdoc as rd

CAP = os.environ.get('RDC_CAP', 'D:/ncaa14/ncaa14-nx/app/out/pc/capturas/rdc/banjo_capture.rdc')
OUT = r'D:\ncaa14\tmp\claude\8ec81d623034f044\cd053bf8-0882-4a3c-95be-b6f8d9678058\scratchpad\rdc_out'
IDS = os.environ.get('RDC_IDS', '17356 17354 16708').split()
EV = int(os.environ.get('RDC_EV', '1270'))
TAG = os.environ.get('RDC_TAG', 'mips')
log = open(os.path.join(OUT, TAG + '.txt'), 'w')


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
    ctrl.SetFrameEvent(EV, True)
    names = {r.resourceId: r.name for r in ctrl.GetResources()}
    for t in ctrl.GetTextures():
        short = str(t.resourceId).split('::')[-1]
        size = '%dx%d' % (t.width, t.height)
        if short not in IDS and size not in os.environ.get('RDC_SIZES', '').split():
            continue
        if size in os.environ.get('RDC_SIZES', '').split() and 'fmt' in names.get(t.resourceId, '') and os.environ.get('RDC_FMT', '') and ('fmt ' + os.environ['RDC_FMT'] + ' ') not in names.get(t.resourceId, ''):
            continue
        p(short, names.get(t.resourceId, ''), '%dx%d' % (t.width, t.height), t.format.Name(), 'mips', t.mips)
        for m in range(min(t.mips, int(os.environ.get('RDC_MAXMIP', '99')))):
            sub = rd.Subresource(m, 0, 0)
            mn, mx = ctrl.GetMinMax(t.resourceId, sub, rd.CompType.Typeless)
            p('  mip', m, 'min', ['%.3f' % v for v in mn.floatValue[:4]], 'max', ['%.3f' % v for v in mx.floatValue[:4]])
            for chan, mapping in (('rgb', rd.AlphaMapping.Discard), ('a', None)):
                s = rd.TextureSave()
                s.resourceId = t.resourceId
                s.mip = m
                s.destType = rd.FileType.PNG
                if mapping is None:
                    s.channelExtract = 3
                else:
                    s.alpha = mapping
                try:
                    ctrl.SaveTexture(s, os.path.join(OUT, '%s_%s_m%d_%s.png' % (TAG, short, m, chan)))
                except Exception as e:
                    p('   save error', e)
    ctrl.Shutdown()
    cap.Shutdown()
except Exception:
    import traceback
    p(traceback.format_exc())
p('done')
log.close()
os._exit(0)
