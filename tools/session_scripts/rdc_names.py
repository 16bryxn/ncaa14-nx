# qrenderdoc.exe --python rdc_names.py : names of the resources in RDC_IDS (and every texture's name, to names.txt)
import os
import renderdoc as rd

CAP = os.environ.get('RDC_CAP', r'D:\ncaa14\ncaa14-nx\app\out\pc\capturas\rdc\banjo_capture.rdc')
OUT = r'D:\ncaa14\tmp\claude\8ec81d623034f044\cd053bf8-0882-4a3c-95be-b6f8d9678058\scratchpad\rdc_out'
IDS = os.environ.get('RDC_IDS', '').split()
log = open(os.path.join(OUT, 'names.txt'), 'w')
try:
    rd.InitialiseReplay(rd.GlobalEnvironment(), [])
    cap = rd.OpenCaptureFile()
    cap.OpenFile(CAP, '', None)
    res, ctrl = cap.OpenCapture(rd.ReplayOptions(), None)
    log.write('replay %s\n' % res)
    textures = {t.resourceId: t for t in ctrl.GetTextures()}
    for r in ctrl.GetResources():
        rid = str(r.resourceId).split('::')[-1]
        t = textures.get(r.resourceId)
        if rid in IDS or t:
            log.write('%s%s %s %s\n' % ('* ' if rid in IDS else '', rid, r.name,
                                         '%dx%d %s mips %d' % (t.width, t.height, t.format.Name(), t.mips) if t else ''))
    ctrl.Shutdown()
    cap.Shutdown()
except Exception:
    import traceback
    log.write(traceback.format_exc())
log.write('done\n')
log.close()
os._exit(0)
