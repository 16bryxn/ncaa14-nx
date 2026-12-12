# qrenderdoc.exe --python rdc_ps.py : the pixel shader of event RDC_EV (disassembly), its bound resources and its
# constant buffers' first registers, into rdc_out/ps_<ev>.txt.
import os
import renderdoc as rd

CAP = os.environ.get('RDC_CAP', 'D:/ncaa14/ncaa14-nx/app/out/pc/capturas/rdc/banjo_capture.rdc')
OUT = 'D:/ncaa14/tmp/claude/8ec81d623034f044/cd053bf8-0882-4a3c-95be-b6f8d9678058/scratchpad/rdc_out'
EV = int(os.environ.get('RDC_EV', '1270'))
log = open(os.path.join(OUT, 'ps_%d.txt' % EV), 'w')
try:
    rd.InitialiseReplay(rd.GlobalEnvironment(), [])
    cap = rd.OpenCaptureFile()
    cap.OpenFile(CAP, '', None)
    res, ctrl = cap.OpenCapture(rd.ReplayOptions(), None)
    log.write('replay %s\n' % res)
    ctrl.SetFrameEvent(EV, True)
    st = ctrl.GetPipelineState()
    for stage in (rd.ShaderStage.Vertex, rd.ShaderStage.Pixel):
        refl = st.GetShaderReflection(stage)
        if not refl:
            continue
        log.write('==== stage %s shader %s entry %s\n' % (stage, st.GetShader(stage), refl.entryPoint))
        targets = ctrl.GetDisassemblyTargets(True)
        log.write('targets %s\n' % (list(targets),))
        pipe = st.GetGraphicsPipelineObject()
        for t in targets[:1]:
            log.write(ctrl.DisassembleShader(pipe, refl, t))
            log.write('\n')
        for i, cb in enumerate(refl.constantBlocks):
            try:
                bind = st.GetConstantBlock(stage, i, 0)
                vars = ctrl.GetCBufferVariableContents(pipe, refl.resourceId, stage, refl.entryPoint, i,
                                                       bind.descriptor.resource, bind.descriptor.byteOffset,
                                                       bind.descriptor.byteSize)
                log.write('-- cbuffer %d %s (%d vars)\n' % (i, cb.name, len(vars)))

                def dump(vs, pre=''):
                    for v in vs:
                        if v.members:
                            dump(v.members, pre + v.name + '.')
                        else:
                            vals = [v.value.f32v[k] for k in range(v.columns * max(1, v.rows))]
                            log.write('   %s%s = %s\n' % (pre, v.name, ' '.join('%.4f' % x for x in vals[:16])))
                dump(vars)
            except Exception as e:
                log.write('cbuffer %d error %s\n' % (i, e))
    ctrl.Shutdown()
    cap.Shutdown()
except Exception:
    import traceback
    log.write(traceback.format_exc())
log.write('done\n')
log.close()
os._exit(0)
