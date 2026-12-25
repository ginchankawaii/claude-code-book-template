"""Render frames of blend/town.blend as a resumable PNG sequence.

  python3 scripts/render.py --frames 0-719 [--out frames] [--percent 100]
                            [--samples 40] [--step 1] [--force]
Existing files are skipped, so an interrupted render can simply be restarted.
Cut 7 (black, text only) and the blackout of cut 2 are produced in assemble.sh.
"""
import argparse
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import layout as L  # noqa: E402
import anim  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--frames', default='0-719')
ap.add_argument('--out', default=os.path.join(ROOT, 'frames'))
ap.add_argument('--percent', type=int, default=67)
ap.add_argument('--samples', type=int, default=0)
ap.add_argument('--step', type=int, default=1)
ap.add_argument('--force', action='store_true')
ap.add_argument('--list', default='')
a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])

bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, 'blend', 'town.blend'))
scene = bpy.context.scene
anim.register()
scene.render.resolution_percentage = a.percent
os.makedirs(a.out, exist_ok=True)
if a.list:
    frames = [int(x) for x in a.list.split(',')]
else:
    f0, f1 = (int(x) for x in a.frames.split('-'))
    frames = list(range(f0, f1 + 1, a.step))
SAMPLES = {1: 8, 2: 8, 3: 20, 4: 8, 5: 8, 6: 9}
t_all = time.time()
done = 0
for f in frames:
    shot = L.shot_of(f)
    if shot == 7 or L.BLACKOUT2[0] <= f <= L.BLACKOUT2[1]:
        continue
    path = os.path.join(a.out, f'f{f:04d}.png')
    if os.path.exists(path) and not a.force:
        continue
    scene.cycles.samples = a.samples or SAMPLES[shot]
    scene.frame_set(f)
    anim.apply(scene, f)
    scene.render.filepath = path + '.tmp.png'
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    os.replace(path + '.tmp.png', path)
    done += 1
    print(f'FRAME {f} shot {shot} {time.time() - t0:.1f}s', flush=True)
print(f'DONE {done} frames in {time.time() - t_all:.0f}s', flush=True)
