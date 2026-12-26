# Renders one frame on the GPU and reports the time. Run through run_test.bat.
import bpy, os, time
here = os.path.dirname(os.path.abspath(__file__))
prefs = bpy.context.preferences.addons['cycles'].preferences
used = None
for kind in ('OPTIX', 'CUDA'):
    try:
        prefs.compute_device_type = kind
        prefs.refresh_devices() if hasattr(prefs, 'refresh_devices') else prefs.get_devices()
    except Exception as ex:
        print(kind, 'unavailable:', ex); continue
    if any(d.type == kind for d in prefs.devices):
        for d in prefs.devices: d.use = (d.type == kind)
        used = kind; break
sc = bpy.context.scene
sc.cycles.device = 'GPU' if used else 'CPU'
sc.render.use_persistent_data = True
names = [d.name for d in prefs.devices if d.use] if used else ['CPU only (GPU not found)']
lines = ['Blender ' + bpy.app.version_string, 'Device: %s %s' % (used, names)]
for i in (1, 2):   # second pass shows the per-frame time once the scene is loaded
    sc.render.filepath = os.path.join(here, 'result_%d.png' % i)
    t = time.time()
    try:
        bpy.ops.render.render(write_still=True); lines.append('Render %d: %.1f sec' % (i, time.time() - t))
    except Exception as ex:
        lines.append('Render %d FAILED: %s' % (i, ex)); break
open(os.path.join(here, 'result.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
print('\n'.join(['', '=' * 40] + lines + ['=' * 40]))
