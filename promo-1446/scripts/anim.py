"""Per-frame procedural animation for all seven cuts.

register() installs a frame_change handler; apply(scene, frame) can also be
called directly. No keyframes are stored: every motion is a function of the
frame number, so any frame can be rendered on its own (resumable renders).
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import layout as L  # noqa: E402

DATA_DIR = os.path.join(os.path.dirname(HERE), 'data')
_flood = None
_last_shot = None


def flood_data():
    global _flood
    if _flood is None:
        p = os.path.join(DATA_DIR, 'flood.npz')
        _flood = np.load(p) if os.path.exists(p) else False
    return _flood


def sn(t, seed):
    return L.smooth_noise(t, seed)


def place_camera(cam, pos, target, lens, shake_deg, t, seed=1.0, jitter=0.0, freq=1.0):
    pos = Vector(pos)
    if jitter:
        pos = pos + Vector((sn(t * freq * 1.3, seed + 5), sn(t * freq * 1.1, seed + 6), sn(t * freq * 1.7, seed + 7))) * jitter
    q = (Vector(target) - pos).to_track_quat('-Z', 'Y')
    a = math.radians(shake_deg)
    q = q @ Quaternion((1, 0, 0), a * sn(t * freq, seed)) @ Quaternion((0, 1, 0), a * sn(t * freq * 0.9, seed + 1)) \
        @ Quaternion((0, 0, 1), a * 0.5 * sn(t * freq * 0.7, seed + 2))
    cam.rotation_mode = 'QUATERNION'
    cam.location = pos
    cam.rotation_quaternion = q
    cam.data.lens = lens


def set_water(level, mud, band_y, t):
    sea = bpy.data.objects['Sea']
    sea.location.z = level
    for name in ('sea', 'flood'):
        nt = bpy.data.materials[name].node_tree
        nt.nodes['mud'].outputs[0].default_value = mud
        nt.nodes['band_y'].outputs[0].default_value = band_y
        nt.nodes['ripple'].inputs['W'].default_value = t * 0.35
        if 'foamnoise' in nt.nodes:
            nt.nodes['foamnoise'].inputs['W'].default_value = t * 1.2


def set_sky(strength, fog_density, fog_strength):
    w = bpy.context.scene.world.node_tree
    w.nodes['Background'].inputs['Strength'].default_value = strength
    fg = bpy.data.node_groups['Fog']
    fg.nodes['density'].outputs[0].default_value = fog_density
    fg.nodes['fogcol'].inputs['Strength'].default_value = fog_strength


def show(prefix, on):
    for ob in bpy.data.objects:
        if ob.name.startswith(prefix):
            ob.hide_render = not on
            ob.hide_viewport = not on


def boats(level, t, drift=0.0):
    for i, (bx, by, hd, ln) in enumerate(L.BOATS):
        ob = bpy.data.objects[f'Boat{i:02d}']
        yaw = math.radians(hd - 90)
        x, y = bx, by
        if drift > 0 and i < 8:               # moored boats ride up over the flooded apron
            y = by + drift * (5.0 + 1.3 * ((i * 37) % 5))
            x = bx + drift * (((i * 53) % 7) - 3) * 1.2
            yaw += drift * (((i * 29) % 9) - 4) * 0.12
        ob.location = (x, y, level + 0.04 * math.sin(t * 1.3 + i))
        ob.rotation_euler = (0.03 * math.sin(t * 1.1 + i * 2), 0.02 * math.sin(t * 0.9 + i), yaw)


def quake_intensity(tl):
    """Shaking strength over the 6 s of cut 2 (the real ~160 s is abridged by a blackout)."""
    b0 = (L.BLACKOUT2[0] - L.SHOTS[2][0]) / L.FPS
    b1 = (L.BLACKOUT2[1] + 1 - L.SHOTS[2][0]) / L.FPS
    if tl < b0:
        x = min(1.0, max(0.0, (tl - 0.5) / (b0 - 0.5)))
        return 0.5 * x * x * (3 - 2 * x)
    if tl < b1:
        return 0.75
    return 1.0


def people_walk(t):
    for i in range(14):
        root = bpy.data.objects[f'Person{i:02d}']
        v = root['speed']
        y = 63.0 + i * 5.0 + (i % 3) * 1.1 + v * t
        x = root['xoff'] * (0.85 if y > L.STAIR_Y0 else 1.0)
        if y >= L.STAIR_Y1:
            y = L.STAIR_Y1 + 0.5
        on_stairs = y > L.STAIR_Y0
        z = float(L.stair_z(y)) if on_stairs else float(L.town_ground(y)) + 0.05
        ph = root['phase'] + t * 2 * math.pi * (1.75 + 0.2 * (i % 3))
        root.location = (x, y, z + 0.025 * abs(math.sin(ph)))
        root.rotation_euler = (math.radians(-9 if on_stairs else -3), 0, 0.03 * math.sin(ph))
        for k, s in enumerate((1, -1)):
            leg = bpy.data.objects[f'PersonLeg{i:02d}_{k}']
            leg.rotation_euler = (s * 0.5 * math.sin(ph) - (0.25 if on_stairs else 0.0), 0, 0)


def people_stand(t):
    spots = [(-6.6, 155.35, 0.1), (-5.5, 155.5, -0.15), (4.2, 155.4, 0.05), (6.9, 155.6, 0.2)]
    for k, (x, y, yaw) in enumerate(spots):
        i = 14 + k
        root = bpy.data.objects[f'Person{i:02d}']
        root.location = (x, y, L.PLAT_Z)
        root.rotation_euler = (0, 0, math.pi + yaw + 0.02 * math.sin(t * 0.7 + k))
        for j in range(2):
            bpy.data.objects[f'PersonLeg{i:02d}_{j}'].rotation_euler = (0, 0, 0)


def reset_street():
    for i in range(len(L.MAIN_POLES)):
        bpy.data.objects[f'Pole{i}'].rotation_euler = (0, 0, 0)
    for ob in bpy.data.objects:
        if ob.name.startswith('Wire'):
            ob.rotation_quaternion = Quaternion(ob['base_quat'])
        if ob.name.startswith('Tile'):
            ob.location = ob['base']
            ob.rotation_euler = (0, 0, 0)
    bpy.data.objects['SignHanging'].rotation_euler = (0, 0, 0)
    bpy.data.objects['Mirror'].rotation_euler = (0, 0, 0)


def apply(scene, frame=None):
    global _last_shot
    f = scene.frame_current if frame is None else frame
    shot = L.shot_of(f)
    t = f / L.FPS
    tl = (f - L.SHOTS[shot][0]) / L.FPS
    cam = scene.camera
    cam.data.dof.use_dof = False

    show('Gull', shot == 1)
    show('CarStreet', shot == 2)
    show('Flood', shot == 6)
    show('Debris', shot == 6)
    show('BreakwaterFoam', shot == 5)
    for i in range(18):
        vis = (shot == 4)
        for nm in (f'PersonBody{i:02d}', f'PersonLeg{i:02d}_0', f'PersonLeg{i:02d}_1'):
            bpy.data.objects[nm].hide_render = not vis
            bpy.data.objects[nm].hide_viewport = not vis
    if shot != 2 and _last_shot != shot:
        reset_street()
    _last_shot = shot

    if shot == 1:
        set_sky(1.0, 0.0006, 1.0)
        set_water(0.0, 0.0, -5000.0, t)
        boats(0.0, t)
        zc = float(L.terrain(236.0, 6.0)) + 7.0
        place_camera(cam, (236.0 - tl * 0.5, 6.0, zc), (-25.0, 40.0, 2.0), 30.0, 0.12, t, seed=1.0)
        for i in range(7):
            ob = bpy.data.objects[f'Gull{i}']
            u = tl + i * 1.9
            cx, cy, cz = 120.0 - i * 22.0, -25.0 + (i % 3) * 16.0, 24.0 + (i % 4) * 4.0
            rad = 16.0 + (i % 3) * 7.0
            ang = u * (0.42 + 0.05 * (i % 2)) * (1 if i % 2 else -1) + i
            ob.location = (cx + rad * math.cos(ang), cy + rad * math.sin(ang), cz + 1.2 * math.sin(u * 0.8))
            ob.rotation_euler = (0, 0.25 * (1 if i % 2 else -1), ang + (math.pi if i % 2 else 0))
            ob.scale = (1.5, 1.5, 1.5 * math.sin(u * 2 * math.pi * 2.6))
    elif shot == 2:
        set_sky(0.95, 0.0009, 1.0)
        set_water(0.0, 0.0, -5000.0, t)
        boats(0.0, t)
        I = quake_intensity(tl)
        zg = float(L.town_ground(55.2))
        place_camera(cam, (-1.2, 55.2, zg + 1.5), (0.7, 20.0, zg + 2.2), 27.0, 0.25 + 2.3 * I, t, seed=2.0,
                     jitter=0.012 + 0.07 * I, freq=1.0 + 3.2 * I)
        for i in range(len(L.MAIN_POLES)):
            ob = bpy.data.objects[f'Pole{i}']
            ob.rotation_euler = (math.radians(1.6) * I * math.sin(t * 8.2 + i), math.radians(2.0) * I * math.sin(t * 7.1 + 2 * i), 0)
        k = 0
        for ob in bpy.data.objects:
            if ob.name.startswith('Wire'):
                k += 1
                ang = 0.75 * I * math.sin(t * (4.6 + 0.37 * (k % 5)) + k * 1.7) + 0.12 * I * math.sin(t * 11 + k)
                ob.rotation_quaternion = Quaternion(ob['base_quat']) @ Quaternion((1, 0, 0), ang)
        bpy.data.objects['SignHanging'].rotation_euler = (0.5 * I * math.sin(t * 9.5), 0, 0.05 * I * math.sin(t * 7))
        bpy.data.objects['Mirror'].rotation_euler = (math.radians(4) * I * math.sin(t * 10.3), math.radians(5) * I * math.sin(t * 9.1 + 1), 0)
        car = bpy.data.objects['CarStreet']
        b = car['base']
        car.location = (b[0], b[1], b[2] + 0.02 * I * math.sin(t * 13))
        car.rotation_euler = (math.radians(3.2) * I * math.sin(t * 11.5), math.radians(0.8) * I * math.sin(t * 12.7 + 1), math.radians(-90))
        b1 = (L.BLACKOUT2[1] + 1 - L.SHOTS[2][0]) / L.FPS
        for i in range(9):
            ob = bpy.data.objects[f'Tile{i}']
            base = ob['base']
            t0 = b1 + 0.15 + ((i * 5) % 9) * 0.2
            tau = tl - t0
            if tau <= 0:
                ob.location = (base[0], base[1], base[2] + 0.004 * I * math.sin(t * 30 + i))
                ob.rotation_euler = (0, 0, 0)
            else:
                z = base[2] - 0.5 * 9.8 * tau * tau - 0.3 * tau
                gz = ob['ground']
                x = base[0] + 0.9 * tau
                if z <= gz:
                    tg = (-0.3 + math.sqrt(0.09 + 2 * 9.8 * (base[2] - gz))) / 9.8
                    ob.location = (base[0] + 0.9 * tg + 0.05 * (i % 3), base[1] + 0.07 * ((i % 4) - 1.5), gz)
                    ob.rotation_euler = (0.05 * (i % 2), 0.0, 0.8 * i)
                else:
                    ob.location = (x, base[1], z)
                    ob.rotation_euler = (3.5 * tau + i, 5.0 * tau, 0.6 * i)
    elif shot == 3:
        set_sky(0.6, 0.0, 1.0)
        ox, oy, oz = L.INTERIOR_ORIGIN
        tx, ty = ox + 1.75, oy + 1.25
        place_camera(cam, (ox + 2.62 - 0.03 * tl, oy + 2.55, oz + 0.82), (tx - 0.12, ty - 0.02, oz + 0.47), 42.0, 0.2, t, seed=3.0)
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = 1.56
        cam.data.dof.aperture_fstop = 2.2
        lamp = bpy.data.objects['RoomLamp']
        lamp.rotation_euler = (math.radians(5.5) * math.sin(t * 5.2) * math.exp(-tl * 0.15),
                               math.radians(3.5) * math.sin(t * 4.6 + 1.0) * math.exp(-tl * 0.15), 0)
    elif shot == 4:
        set_sky(0.8, 0.0012, 0.85)
        set_water(0.3, 0.1, -5000.0, t)
        boats(0.3, t)
        zg = float(L.town_ground(44.0))
        place_camera(cam, (-1.9, 44.0 + 0.25 * tl, zg + 1.55), (0.6, 120.0, 17.0), 45.0, 0.35, t, seed=4.0, jitter=0.01)
        people_walk(tl)
        people_stand(t)
    elif shot == 5:
        later = f >= L.DISSOLVE5
        set_sky(0.72, 0.0008, 0.8)
        if not later:
            level = 1.42 + 0.015 * tl
            set_water(level, 0.3, -230.0 + 8.0 * tl, t)
            boats(level, t)
        else:
            level = 3.55 + 0.02 * tl
            set_water(level, 0.85, 400.0, t)
            boats(level, t, drift=1.0)
        bpy.data.objects['BreakwaterFoam'].location.z = max(level, 0.0) + 0.05
        place_camera(cam, (0.95, 154.25, L.PLAT_Z + 1.62), (0.0, -20.0, 0.0), 32.0, 0.3, t, seed=5.0)
    elif shot == 6:
        set_sky(0.7, 0.0013, 0.78)
        d = flood_data()
        fi = f - L.SHOTS[6][0]
        level = 5.6
        if d:
            fi = min(fi, d['z'].shape[0] - 1)
            level = float(d['level'][fi])
            fl = bpy.data.objects['Flood']
            me = fl.data
            co = d['xy']
            arr = np.empty((co.shape[0], 3), dtype=np.float32)
            arr[:, :2] = co
            arr[:, 2] = d['z'][fi].astype(np.float32).ravel()
            me.vertices.foreach_set('co', arr.ravel())
            me.attributes['foam'].data.foreach_set('value', (d['foam'][fi].astype(np.float32).ravel() / 255.0))
            me.update()
            for i in range(d['debris'].shape[1]):
                ob = bpy.data.objects.get(f'Debris{i:02d}')
                if ob is None:
                    break
                x, y, z, yaw = d['debris'][fi, i]
                ob.location = (x, y, z)
                ob.rotation_euler = (0.08 * math.sin(t * 2 + i), 0.08 * math.cos(t * 1.7 + i), yaw)
        set_water(level, 1.0, 400.0, t)
        boats(level, t, drift=1.0)
        place_camera(cam, (0.95, 154.25, L.PLAT_Z + 1.62), (0.2, 29.0 + 0.4 * tl, 2.5), 100.0, 0.07, t, seed=6.0)
    else:
        set_sky(0.0, 0.0, 0.0)


def _handler(scene, *args):
    apply(scene)


def register():
    hs = bpy.app.handlers.frame_change_post
    for h in list(hs):
        if getattr(h, '__name__', '') == '_handler':
            hs.remove(h)
    hs.append(_handler)
