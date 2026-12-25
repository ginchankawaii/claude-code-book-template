"""Build the fictional port town and save blend/town.blend.

Run:  python3 scripts/build_scene.py
Everything is generated procedurally; textures and sky are CC0 files from
Poly Haven in assets/ (see ASSETS.md).
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import layout as L  # noqa: E402

ASSETS = os.path.join(ROOT, 'assets')
OUT = os.path.join(ROOT, 'blend', 'town.blend')

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
COLL = scene.collection


# ---------------------------------------------------------------- materials
def _img(name):
    return bpy.data.images.load(os.path.join(ASSETS, name), check_existing=True)


def mat_tex(name, tex, scale, tint=(1, 1, 1), use_attr=False, rough_mul=1.0, bump=0.6, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    def tex_node(suffix, colorspace):
        n = nt.nodes.new('ShaderNodeTexImage')
        n.image = _img(f'{tex}_{suffix}.jpg')
        n.image.colorspace_settings.name = colorspace
        n.projection = 'BOX'
        n.projection_blend = 0.25
        nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
        return n
    d = tex_node('diff', 'sRGB')
    r = tex_node('rough', 'Non-Color')
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0
    nt.links.new(d.outputs['Color'], mix.inputs['A'])
    if use_attr:
        at = nt.nodes.new('ShaderNodeAttribute')
        at.attribute_name = 'Col'
        nt.links.new(at.outputs['Color'], mix.inputs['B'])
    else:
        mix.inputs['B'].default_value = (*tint, 1)
    nt.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    ml = nt.nodes.new('ShaderNodeMath')
    ml.operation = 'MULTIPLY'
    ml.inputs[1].default_value = rough_mul
    ml.use_clamp = True
    nt.links.new(r.outputs['Color'], ml.inputs[0])
    nt.links.new(ml.outputs[0], b.inputs['Roughness'])
    # bump from the roughness map (tangent-space normal maps break on box-projected faces)
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = min(1.0, bump * 0.5)
    bp.inputs['Distance'].default_value = 0.02
    nt.links.new(d.outputs['Color'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = metallic
    return m


def mat_plain(name, color, rough=0.6, metallic=0.0, emission=None, strength=1.0, use_attr=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    if use_attr:
        at = nt.nodes.new('ShaderNodeAttribute')
        at.attribute_name = 'Col'
        nt.links.new(at.outputs['Color'], b.inputs['Base Color'])
    if emission:
        b.inputs['Emission Color'].default_value = (*emission, 1)
        b.inputs['Emission Strength'].default_value = strength
    return m


M = {}
M['asphalt'] = mat_tex('asphalt', 'asphalt_02', 0.22, tint=(0.62, 0.62, 0.64))
M['concrete'] = mat_tex('concrete', 'concrete_wall_008', 0.2, tint=(0.8, 0.8, 0.8))
M['quay'] = mat_tex('quay', 'concrete_floor_worn_001', 0.18, tint=(0.75, 0.75, 0.74))
M['roof'] = mat_tex('roof', 'grey_roof_tiles_02', 0.45, use_attr=True, rough_mul=0.9, bump=1.0)
M['plaster'] = mat_tex('plaster', 'painted_plaster_wall', 0.3, use_attr=True, bump=0.35)
M['iron'] = mat_tex('iron', 'corrugated_iron_02', 0.35, tint=(0.55, 0.6, 0.62), metallic=0.3)
M['wood'] = mat_tex('wood', 'wood_planks_grey', 0.9, tint=(0.75, 0.6, 0.45))
M['glass'] = mat_plain('glass', (0.03, 0.035, 0.04), rough=0.08)
M['frame'] = mat_plain('frame', (0.55, 0.55, 0.53), rough=0.5)
M['line'] = mat_plain('line', (0.75, 0.75, 0.72), rough=0.7)
M['pole'] = mat_plain('pole', (0.42, 0.42, 0.41), rough=0.8)
M['wire'] = mat_plain('wire', (0.03, 0.03, 0.03), rough=0.6)
M['metal'] = mat_plain('metal', (0.45, 0.47, 0.48), rough=0.45, metallic=0.8)
M['paint'] = mat_plain('paint', (1, 1, 1), rough=0.45, use_attr=True)
M['tyre'] = mat_plain('tyre', (0.02, 0.02, 0.02), rough=0.9)
M['cloth'] = mat_plain('cloth', (1, 1, 1), rough=0.95, use_attr=True)
M['tree'] = mat_plain('tree', (1, 1, 1), rough=0.95, use_attr=True)
M['foamline'] = mat_plain('foamline', (0.42, 0.44, 0.44), rough=0.8)

# winter hillside: leaf litter texture, darkened / varied with noise
m = mat_tex('hill', 'forest_leaves_03', 0.07, tint=(0.34, 0.29, 0.22), bump=0.8)
nt = m.node_tree
b = nt.nodes['Principled BSDF']
noise = nt.nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value = 0.03
noise.inputs['Detail'].default_value = 6
tcn = nt.nodes.new('ShaderNodeTexCoord')
nt.links.new(tcn.outputs['Object'], noise.inputs['Vector'])
mixh = nt.nodes.new('ShaderNodeMix')
mixh.data_type = 'RGBA'
mixh.blend_type = 'MULTIPLY'
ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color = (0.45, 0.42, 0.36, 1)
ramp.color_ramp.elements[1].color = (1.0, 0.95, 0.85, 1)
nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
src = b.inputs['Base Color'].links[0].from_socket
nt.links.new(src, mixh.inputs['A'])
nt.links.new(ramp.outputs['Color'], mixh.inputs['B'])
mixh.inputs['Factor'].default_value = 1.0
nt.links.new(mixh.outputs['Result'], b.inputs['Base Color'])
M['hill'] = m


def water_material(name, with_foam):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.06
    tc = nt.nodes.new('ShaderNodeTexCoord')
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    # animated ripples (W is driven per frame from anim.py)
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.name = 'ripple'
    n1.noise_dimensions = '4D'
    n1.inputs['Scale'].default_value = 0.35
    n1.inputs['Detail'].default_value = 5
    n1.inputs['Roughness'].default_value = 0.6
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 2.2, 1.0)
    nt.links.new(geo.outputs['Position'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], n1.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.name = 'bump'
    bump.inputs['Strength'].default_value = 0.35
    bump.inputs['Distance'].default_value = 0.6
    nt.links.new(n1.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    # base colour: clean sea -> muddy water, mixed by the 'mud' value node
    mud = nt.nodes.new('ShaderNodeValue')
    mud.name = 'mud'
    mud.outputs[0].default_value = 0.0
    col = nt.nodes.new('ShaderNodeMix')
    col.data_type = 'RGBA'
    col.inputs['A'].default_value = (0.018, 0.032, 0.036, 1)
    col.inputs['B'].default_value = (0.17, 0.135, 0.09, 1) if with_foam else (0.075, 0.062, 0.045, 1)
    nt.links.new(mud.outputs[0], col.inputs['Factor'])
    last = col.outputs['Result']
    # offshore disturbance band (cut 5): rougher, darker water seaward of band_y
    band = nt.nodes.new('ShaderNodeValue')
    band.name = 'band_y'
    band.outputs[0].default_value = -5000.0
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Position'], sep.inputs['Vector'])
    sub = nt.nodes.new('ShaderNodeMath')
    sub.operation = 'SUBTRACT'
    nt.links.new(band.outputs[0], sub.inputs[0])
    nt.links.new(sep.outputs['Y'], sub.inputs[1])      # >0 seaward of the band front
    wob = nt.nodes.new('ShaderNodeTexNoise')
    wob.inputs['Scale'].default_value = 0.012
    nt.links.new(geo.outputs['Position'], wob.inputs['Vector'])
    wadd = nt.nodes.new('ShaderNodeMath')
    wadd.operation = 'MULTIPLY_ADD'
    wadd.inputs[1].default_value = 60.0
    wadd.inputs[2].default_value = -30.0
    nt.links.new(wob.outputs['Fac'], wadd.inputs[0])
    sub2 = nt.nodes.new('ShaderNodeMath')
    sub2.operation = 'ADD'
    nt.links.new(sub.outputs[0], sub2.inputs[0])
    nt.links.new(wadd.outputs[0], sub2.inputs[1])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.0
    mr.inputs['From Max'].default_value = 25.0
    nt.links.new(sub2.outputs[0], mr.inputs['Value'])
    # foam line right at the front
    fl = nt.nodes.new('ShaderNodeMapRange')
    fl.inputs['From Min'].default_value = 0.0
    fl.inputs['From Max'].default_value = 16.0
    fl.inputs['To Min'].default_value = 1.0
    fl.inputs['To Max'].default_value = 0.0
    nt.links.new(sub2.outputs[0], fl.inputs['Value'])
    gt = nt.nodes.new('ShaderNodeMath')
    gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = 0.0
    nt.links.new(sub2.outputs[0], gt.inputs[0])
    flm = nt.nodes.new('ShaderNodeMath')
    flm.operation = 'MULTIPLY'
    nt.links.new(fl.outputs['Result'], flm.inputs[0])
    nt.links.new(gt.outputs[0], flm.inputs[1])
    dark = nt.nodes.new('ShaderNodeMix')
    dark.data_type = 'RGBA'
    dark.inputs['B'].default_value = (0.022, 0.02, 0.017, 1)
    nt.links.new(mr.outputs['Result'], dark.inputs['Factor'])
    nt.links.new(last, dark.inputs['A'])
    last = dark.outputs['Result']
    rough_base = nt.nodes.new('ShaderNodeMapRange')
    rough_base.inputs['To Min'].default_value = 0.06
    rough_base.inputs['To Max'].default_value = 0.22
    nt.links.new(mr.outputs['Result'], rough_base.inputs['Value'])
    foam_fac = flm.outputs[0]
    if with_foam:
        at = nt.nodes.new('ShaderNodeAttribute')
        at.attribute_name = 'foam'
        fn = nt.nodes.new('ShaderNodeTexNoise')
        fn.name = 'foamnoise'
        fn.noise_dimensions = '4D'
        fn.inputs['Scale'].default_value = 1.6
        fn.inputs['Detail'].default_value = 4
        nt.links.new(geo.outputs['Position'], fn.inputs['Vector'])
        fm = nt.nodes.new('ShaderNodeMath')
        fm.operation = 'MULTIPLY_ADD'      # foam * (0.6 + noise) - 0.25
        fa = nt.nodes.new('ShaderNodeMath')
        fa.operation = 'ADD'
        fa.inputs[1].default_value = 0.55
        nt.links.new(fn.outputs['Fac'], fa.inputs[0])
        nt.links.new(at.outputs['Fac'], fm.inputs[0])
        nt.links.new(fa.outputs[0], fm.inputs[1])
        fm.inputs[2].default_value = -0.22
        fm.use_clamp = True
        foam_fac = fm.outputs[0]
    fmix = nt.nodes.new('ShaderNodeMix')
    fmix.data_type = 'RGBA'
    fmix.inputs['B'].default_value = (0.62, 0.60, 0.55, 1)
    nt.links.new(foam_fac, fmix.inputs['Factor'])
    nt.links.new(last, fmix.inputs['A'])
    nt.links.new(fmix.outputs['Result'], b.inputs['Base Color'])
    rmix = nt.nodes.new('ShaderNodeMix')
    rmix.data_type = 'FLOAT'
    nt.links.new(foam_fac, rmix.inputs['Factor'])
    nt.links.new(rough_base.outputs['Result'], rmix.inputs['A'])
    rmix.inputs['B'].default_value = 0.65
    nt.links.new(rmix.outputs['Result'], b.inputs['Roughness'])
    return m


M['sea'] = water_material('sea', False)
M['flood'] = water_material('flood', True)


# ------------------------------------------------------------- mesh builder
class MB:
    def __init__(self):
        self.v, self.f, self.c = [], [], []

    def quad(self, p0, p1, p2, p3, col=(1, 1, 1)):
        n = len(self.v)
        self.v += [tuple(p0), tuple(p1), tuple(p2), tuple(p3)]
        self.f.append((n, n + 1, n + 2, n + 3))
        self.c.append(col)

    def tri(self, p0, p1, p2, col=(1, 1, 1)):
        n = len(self.v)
        self.v += [tuple(p0), tuple(p1), tuple(p2)]
        self.f.append((n, n + 1, n + 2))
        self.c.append(col)

    def box(self, x0, x1, y0, y1, z0, z1, col=(1, 1, 1), bottom=False):
        a, b_, c, d = (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)
        e, f, g, h = (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)
        self.quad(a, b_, f, e, col)
        self.quad(b_, c, g, f, col)
        self.quad(c, d, h, g, col)
        self.quad(d, a, e, h, col)
        self.quad(e, f, g, h, col)
        if bottom:
            self.quad(d, c, b_, a, col)

    def obox(self, c, ax, ay, hz, col=(1, 1, 1)):
        """Oriented box: centre c (bottom centre), half-axis vectors ax, ay, height hz."""
        c = Vector(c)
        ax, ay = Vector(ax), Vector(ay)
        up = Vector((0, 0, hz))
        p = [c - ax - ay, c + ax - ay, c + ax + ay, c - ax + ay]
        q = [x + up for x in p]
        for i in range(4):
            j = (i + 1) % 4
            self.quad(p[i], p[j], q[j], q[i], col)
        self.quad(q[0], q[1], q[2], q[3], col)
        self.quad(p[3], p[2], p[1], p[0], col)

    def cyl(self, p0, p1, r0, r1=None, n=8, col=(1, 1, 1), caps=True):
        r1 = r0 if r1 is None else r1
        p0, p1 = Vector(p0), Vector(p1)
        ax = (p1 - p0).normalized()
        ref = Vector((0, 0, 1)) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
        u = ax.cross(ref).normalized()
        w = ax.cross(u)
        ring0 = [p0 + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * r0 for i in range(n)]
        ring1 = [p1 + (u * math.cos(2 * math.pi * i / n) + w * math.sin(2 * math.pi * i / n)) * r1 for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            self.quad(ring0[i], ring0[j], ring1[j], ring1[i], col)
        if caps:
            base = len(self.v)
            self.v += [tuple(x) for x in ring1]
            self.f.append(tuple(range(base, base + n)))
            self.c.append(col)
            base = len(self.v)
            self.v += [tuple(x) for x in reversed(ring0)]
            self.f.append(tuple(range(base, base + n)))
            self.c.append(col)

    def obj(self, name, mat, smooth=False, origin=None, coll=None):
        me = bpy.data.meshes.new(name)
        verts = self.v
        if origin is not None:
            o = Vector(origin)
            verts = [tuple(Vector(p) - o) for p in verts]
        me.from_pydata(verts, [], self.f)
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        cols = []
        for face, c in zip(self.f, self.c):
            cols += [c[0], c[1], c[2], 1.0] * len(face)
        ca.data.foreach_set('color', cols)
        if smooth:
            me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.update()
        ob = bpy.data.objects.new(name, me)
        if origin is not None:
            ob.location = origin
        me.materials.append(mat)
        (coll or COLL).objects.link(ob)
        return ob


def grid_mesh(name, xs, ys, zfun, mat, smooth=True):
    nx, ny = len(xs), len(ys)
    X, Y = np.meshgrid(xs, ys)
    Z = zfun(X, Y)
    co = np.stack([X, Y, Z], axis=-1).reshape(-1, 3)
    idx = np.arange(nx * ny).reshape(ny, nx)
    faces = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], axis=-1).reshape(-1, 4)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(co))
    me.vertices.foreach_set('co', co.ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set('vertex_index', faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start', np.arange(0, faces.size, 4))
    me.polygons.foreach_set('loop_total', np.full(len(faces), 4))
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(faces))
    me.update()
    me.validate()
    ob = bpy.data.objects.new(name, me)
    me.materials.append(mat)
    COLL.objects.link(ob)
    return ob


rng = random.Random(311)

# ------------------------------------------------------------------ terrain
# fine grid near the town, coarse grid for the far hills
grid_mesh('TerrainNear', np.arange(-330, 331, 3.0), np.arange(-210, 331, 3.0), L.terrain, M['hill'])
far = grid_mesh('TerrainFar', np.arange(-900, 901, 12.0), np.arange(-700, 901, 12.0),
                lambda X, Y: L.terrain(X, Y) - 0.6 - 4.0 * ((np.abs(X) < 322) & (Y > -202) & (Y < 322)), M['hill'])

# flat ground of the low town and apron (covers the hill material there)
g = MB()
g.quad((-L.BAY_X, 0, L.QUAY_Z + 0.02), (L.BAY_X, 0, L.QUAY_Z + 0.02), (L.BAY_X, 15.0, L.QUAY_Z + 0.02), (-L.BAY_X, 15.0, L.QUAY_Z + 0.02))
g.box(-L.BAY_X, L.BAY_X, -1.3, 0.3, L.SEABED, L.QUAY_Z + 0.03)       # quay wall
g.obj('Apron', M['quay'])
g = MB()
z0, z1 = float(L.town_ground(16.2)) + 0.02, float(L.town_ground(L.TOWN_Y1)) + 0.02
g.quad((-L.TOWN_X, 16.2, z0), (L.TOWN_X, 16.2, z0), (L.TOWN_X, L.TOWN_Y1, z1), (-L.TOWN_X, L.TOWN_Y1, z1), (0.5, 0.48, 0.44))
townground = g.obj('TownGround', mat_tex('dirt', 'concrete_floor_worn_001', 0.1, tint=(0.62, 0.58, 0.52)))

# seawall and breakwaters
g = MB()
g.box(-L.BAY_X, L.BAY_X, L.WALL_Y0, L.WALL_Y1, 0.0, L.WALL_TOP)
for x0, x1, y0, y1, zt in L.BREAKWATERS:
    g.box(x0, x1, y0, y1, L.SEABED, zt)
for x in np.arange(-160, 161, 20.0):                       # buttresses on the land side
    g.box(x - 0.4, x + 0.4, L.WALL_Y1, L.WALL_Y1 + 0.7, 1.6, L.WALL_TOP - 0.6)
g.obj('Seawall', M['concrete'])

# roads + lines
g = MB()
gl = MB()
for x0, x1, y0, y1 in L.ROADS:
    za, zb = float(L.town_ground(y0)) + 0.05, float(L.town_ground(y1)) + 0.05
    g.quad((x0, y0, za), (x1, y0, za), (x1, y1, zb), (x0, y1, zb))
x0, x1, y0, y1 = L.ROADS[0]
za, zb = float(L.town_ground(y0)) + 0.062, float(L.town_ground(y1)) + 0.062
for xs in (x0 + 0.35, x1 - 0.5):
    gl.quad((xs, 24.5, float(L.town_ground(24.5)) + 0.062), (xs + 0.15, 24.5, float(L.town_ground(24.5)) + 0.062),
            (xs + 0.15, y1, zb), (xs, y1, zb))
for yy in np.arange(18.5, 22.6, 4.0):                    # coastal road centre dashes
    pass
zc = float(L.town_ground(20.5)) + 0.062
for xx in np.arange(-130, 130, 9.0):
    gl.quad((xx, 20.42, zc), (xx + 5, 20.42, zc), (xx + 5, 20.58, zc), (xx, 20.58, zc))
# stop line at the junction with the coastal road
gl.quad((-3.0, 25.2, float(L.town_ground(25.2)) + 0.062), (0.0, 25.2, float(L.town_ground(25.2)) + 0.062),
        (0.0, 25.65, float(L.town_ground(25.65)) + 0.062), (-3.0, 25.65, float(L.town_ground(25.65)) + 0.062))
g.obj('Roads', M['asphalt'])
gl.obj('RoadLines', M['line'])


# ------------------------------------------------------------------- houses
walls, roofs, glass, frames, found = MB(), MB(), MB(), MB(), MB()


def add_house(h):
    r = random.Random(h['seed'])
    cx, cy, w, d, fl = h['cx'], h['cy'], h['w'], h['d'], h['floors']
    zg = float(L.town_ground(cy - d / 2)) - 0.1
    H = 2.75 * fl + 0.35
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    wc = h['wall']
    found.box(x0 - 0.03, x1 + 0.03, y0 - 0.03, y1 + 0.03, zg, zg + 0.55, (0.36, 0.36, 0.36))
    walls.box(x0, x1, y0, y1, zg + 0.55, zg + H, wc)
    # gable roof, ridge along the long axis
    ov, rise = 0.55, 1.5 + 0.12 * min(w, d) * 0.5
    zt = zg + H
    rc = h['roof']
    if w >= d:
        ym = cy
        a0, a1 = (x0 - ov, y0 - ov, zt - 0.12), (x1 + ov, y0 - ov, zt - 0.12)
        b0, b1 = (x0 - ov, y1 + ov, zt - 0.12), (x1 + ov, y1 + ov, zt - 0.12)
        r0, r1 = (x0 - ov, ym, zt + rise), (x1 + ov, ym, zt + rise)
        roofs.quad(a0, a1, r1, r0, rc)
        roofs.quad(b1, b0, r0, r1, rc)
        walls.tri((x0, y0, zt), (x0, y1, zt), (x0, ym, zt + rise * d / (d + 2 * ov)), wc)
        walls.tri((x1, y1, zt), (x1, y0, zt), (x1, ym, zt + rise * d / (d + 2 * ov)), wc)
        # eave fascia
        frames.quad(a0, a1, (a1[0], a1[1], a1[2] - 0.18), (a0[0], a0[1], a0[2] - 0.18), (0.3, 0.3, 0.3))
        frames.quad(b1, b0, (b0[0], b0[1], b0[2] - 0.18), (b1[0], b1[1], b1[2] - 0.18), (0.3, 0.3, 0.3))
    else:
        xm = cx
        a0, a1 = (x0 - ov, y0 - ov, zt - 0.12), (x0 - ov, y1 + ov, zt - 0.12)
        b0, b1 = (x1 + ov, y0 - ov, zt - 0.12), (x1 + ov, y1 + ov, zt - 0.12)
        r0, r1 = (xm, y0 - ov, zt + rise), (xm, y1 + ov, zt + rise)
        roofs.quad(a1, a0, r0, r1, rc)
        roofs.quad(b0, b1, r1, r0, rc)
        walls.tri((x1, y0, zt), (x0, y0, zt), (xm, y0, zt + rise * w / (w + 2 * ov)), wc)
        walls.tri((x0, y1, zt), (x1, y1, zt), (xm, y1, zt + rise * w / (w + 2 * ov)), wc)
        frames.quad(a1, a0, (a0[0], a0[1], a0[2] - 0.18), (a1[0], a1[1], a1[2] - 0.18), (0.3, 0.3, 0.3))
        frames.quad(b0, b1, (b1[0], b1[1], b1[2] - 0.18), (b0[0], b0[1], b0[2] - 0.18), (0.3, 0.3, 0.3))
    # windows on the four walls: (origin, direction along wall, outward normal, length)
    sides = [((x0, y0), (1, 0), (0, -1), w), ((x1, y0), (0, 1), (1, 0), d),
             ((x1, y1), (-1, 0), (0, 1), w), ((x0, y1), (0, -1), (-1, 0), d)]
    for (ox, oy), (dx, dy), (nx, ny), ln in sides:
        n = max(1, int(ln // 2.9))
        for f in range(fl):
            for i in range(n):
                if r.random() < 0.18:
                    continue
                ww = r.choice([1.2, 1.5, 1.7])
                wh = 1.75 if (f == 0 and r.random() < 0.3) else r.choice([0.95, 1.1])
                t = (i + 0.5) * ln / n
                zb = zg + 0.55 + f * 2.75 + (0.25 if wh > 1.5 else 0.85)

                def P(tt, zz, off):
                    return (ox + dx * tt + nx * off, oy + dy * tt + ny * off, zz)
                fr = 0.07
                frames.quad(P(t - ww / 2 - fr, zb - fr, 0.03), P(t + ww / 2 + fr, zb - fr, 0.03),
                            P(t + ww / 2 + fr, zb + wh + fr, 0.03), P(t - ww / 2 - fr, zb + wh + fr, 0.03), (0.5, 0.5, 0.48))
                glass.quad(P(t - ww / 2, zb, 0.045), P(t + ww / 2, zb, 0.045),
                           P(t + ww / 2, zb + wh, 0.045), P(t - ww / 2, zb + wh, 0.045))
                frames.quad(P(t - 0.025, zb, 0.055), P(t + 0.025, zb, 0.055),
                            P(t + 0.025, zb + wh, 0.055), P(t - 0.025, zb + wh, 0.055), (0.5, 0.5, 0.48))
    # front door on the side facing the main road (or south)
    side = 1 if cx < 0 else 3
    (ox, oy), (dx, dy), (nx, ny), ln = sides[side] if abs(cx) < 30 else sides[0]
    t = ln * 0.25
    zb = zg + 0.55

    def P(tt, zz, off):
        return (ox + dx * tt + nx * off, oy + dy * tt + ny * off, zz)
    frames.quad(P(t - 0.5, zb, 0.06), P(t + 0.5, zb, 0.06), P(t + 0.5, zb + 2.0, 0.06), P(t - 0.5, zb + 2.0, 0.06),
                (0.32, 0.24, 0.18))


HOUSES = L.houses()
for h in HOUSES:
    add_house(h)
walls.obj('HouseWalls', M['plaster'])
roofs.obj('HouseRoofs', M['roof'])
glass.obj('HouseGlass', M['glass'])
frames.obj('HouseFrames', M['paint'])
found.obj('HouseFoundations', M['concrete'])
print('houses', len(HOUSES))

# garden / block walls along the main road and the first cross street
g = MB()
for h in HOUSES:
    if 5 < abs(h['cx']) < 16:
        s = 1 if h['cx'] > 0 else -1
        xw = s * (L.MAIN_HW + 1.25)
        y0, y1 = h['cy'] - 5.0, h['cy'] + 5.0
        zg = float(L.town_ground(h['cy'])) - 0.05
        gate = h['cy'] + random.Random(h['seed']).uniform(-3, 3)
        hh = random.Random(h['seed'] + 1).choice([1.1, 1.3, 1.5])
        g.box(xw - 0.07, xw + 0.07, y0, gate - 1.1, zg, zg + hh, (0.62, 0.62, 0.6), bottom=True)
        g.box(xw - 0.07, xw + 0.07, gate + 1.1, y1, zg, zg + hh, (0.62, 0.62, 0.6))
        for yy in (gate - 1.1, gate + 1.1):
            g.box(xw - 0.13, xw + 0.13, yy - 0.13, yy + 0.13, zg, zg + hh + 0.15, (0.6, 0.6, 0.58))
g.obj('BlockWalls', M['concrete'])

# ---------------------------------------------------------- harbour objects
g = MB()
gr = MB()
for x0, x1, y0, y1, hh in L.SHEDS:
    g.box(x0, x1, y0, y1, L.QUAY_Z, L.QUAY_Z + hh)
    ym = (y0 + y1) / 2
    zt = L.QUAY_Z + hh
    gr.quad((x0 - 0.3, y0 - 0.3, zt), (x1 + 0.3, y0 - 0.3, zt), (x1 + 0.3, ym, zt + 1.3), (x0 - 0.3, ym, zt + 1.3))
    gr.quad((x1 + 0.3, y1 + 0.3, zt), (x0 - 0.3, y1 + 0.3, zt), (x0 - 0.3, ym, zt + 1.3), (x1 + 0.3, ym, zt + 1.3))
    g.tri((x0, y0, zt), (x0, y1, zt), (x0, ym, zt + 1.25))
    g.tri((x1, y1, zt), (x1, y0, zt), (x1, ym, zt + 1.25))
g.obj('Sheds', M['iron'])
gr.obj('ShedRoofs', mat_tex('ironroof', 'corrugated_iron_02', 0.35, tint=(0.4, 0.42, 0.45), metallic=0.3))

# bollards, crates and stacked floats on the apron (static props)
g = MB()
for x in np.arange(-150, 151, 12.0):
    g.cyl((x, 0.9, L.QUAY_Z), (x, 0.9, L.QUAY_Z + 0.45), 0.16, 0.2, col=(0.2, 0.2, 0.2))
pr = random.Random(77)
for i in range(46):
    x = pr.uniform(-150, 150)
    y = pr.uniform(3.0, 13.5)
    if any(x0 - 1.5 < x < x1 + 1.5 and y0 - 1.5 < y < y1 + 1.5 for x0, x1, y0, y1, _ in L.SHEDS):
        continue
    kind = pr.random()
    if kind < 0.5:      # plastic fish crates
        n = pr.randint(1, 4)
        c = pr.choice([(0.15, 0.3, 0.55), (0.6, 0.45, 0.1), (0.5, 0.5, 0.5)])
        for k in range(n):
            g.box(x - 0.35, x + 0.35, y - 0.25, y + 0.25, L.QUAY_Z + k * 0.3, L.QUAY_Z + k * 0.3 + 0.28, c)
    elif kind < 0.8:    # floats
        c = pr.choice([(0.75, 0.3, 0.08), (0.8, 0.7, 0.1)])
        g.cyl((x, y, L.QUAY_Z), (x, y, L.QUAY_Z + 0.5), 0.28, 0.28, n=10, col=c)
    else:               # net pile
        g.obox((x, y, L.QUAY_Z), (1.2, 0, 0), (0, 0.8, 0), 0.4, (0.1, 0.22, 0.2))
g.obj('ApronProps', M['paint'])


def boat_mesh(length):
    g = MB()
    b = length * 0.14
    hull = (0.86, 0.86, 0.84)
    secs = []
    for i, t in enumerate(np.linspace(-0.5, 0.5, 9)):
        wdt = b * (1 - max(0, (t - 0.1) / 0.4) ** 2 * 0.98) * (0.85 if t < -0.4 else 1)
        sheer = 0.55 + 0.35 * max(0, t) ** 1.5 * 4
        secs.append((t * length, wdt, sheer))
    for (xa, wa, sa), (xb, wb, sb) in zip(secs[:-1], secs[1:]):
        for s in (1, -1):
            g.quad((xa, s * wa * 0.55, -0.45), (xb, s * wb * 0.55, -0.45), (xb, s * wb, sb), (xa, s * wa, sa),
                   hull) if s > 0 else g.quad((xb, s * wb * 0.55, -0.45), (xa, s * wa * 0.55, -0.45),
                                              (xa, s * wa, sa), (xb, s * wb, sb), hull)
        g.quad((xa, -wa, sa - 0.25), (xb, -wb, sb - 0.25), (xb, wb, sb - 0.25), (xa, wa, sa - 0.25), (0.5, 0.52, 0.5))
        g.quad((xb, -wb * 0.55, -0.45), (xa, -wa * 0.55, -0.45), (xa, wa * 0.55, -0.45), (xb, wb * 0.55, -0.45), (0.3, 0.1, 0.08))
    xa, wa, sa = secs[0]
    g.quad((xa, wa * 0.55, -0.45), (xa, wa, sa), (xa, -wa, sa), (xa, -wa * 0.55, -0.45), hull)
    # cabin and mast
    cl = length * 0.22
    g.box(-length * 0.28, -length * 0.28 + cl, -b * 0.6, b * 0.6, 0.3, 1.75, (0.9, 0.9, 0.88))
    g.box(-length * 0.28 + cl - 0.05, -length * 0.28 + cl, -b * 0.5, b * 0.5, 1.1, 1.6, (0.05, 0.06, 0.07))
    g.cyl((-length * 0.2, 0, 1.75), (-length * 0.2, 0, 3.6), 0.04, col=(0.6, 0.6, 0.6))
    g.cyl((length * 0.1, 0, 0.4), (length * 0.1, 0, 2.6), 0.035, col=(0.6, 0.6, 0.6))
    return g


for i, (bx, by, hd, ln) in enumerate(L.BOATS):
    ob = boat_mesh(ln).obj(f'Boat{i:02d}', M['paint'])
    ob.location = (bx, by, 0.0)
    ob.rotation_euler = (0, 0, math.radians(hd - 90))
    ob['base'] = (bx, by, math.radians(hd - 90))

# ----------------------------------------------------------- poles and wires
def pole_mesh():
    g = MB()
    g.cyl((0, 0, -0.5), (0, 0, L.POLE_H), 0.16, 0.11, n=10, col=(0.42, 0.42, 0.41))
    g.box(-0.9, 0.9, -0.05, 0.05, L.POLE_H - 0.6, L.POLE_H - 0.5, (0.35, 0.35, 0.35))
    g.box(-0.6, 0.6, -0.05, 0.05, L.POLE_H - 2.2, L.POLE_H - 2.1, (0.35, 0.35, 0.35))
    for x in (-0.8, 0.0, 0.8):
        g.cyl((x, 0, L.POLE_H - 0.5), (x, 0, L.POLE_H - 0.3), 0.05, col=(0.75, 0.75, 0.72))
    g.cyl((0.28, 0, L.POLE_H - 3.4), (0.28, 0, L.POLE_H - 2.6), 0.22, n=10, col=(0.5, 0.52, 0.52))   # transformer
    return g


def wire_obj(name, a, b, sag, coll=None):
    a, b = Vector(a), Vector(b)
    span = (b - a).length
    g = MB()
    n = 14
    r = 0.014
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append(Vector((t * span, 0, -sag * 4 * t * (1 - t))))
    for p, q in zip(pts[:-1], pts[1:]):
        g.quad(p + Vector((0, -r, 0)), q + Vector((0, -r, 0)), q + Vector((0, r, 0)), p + Vector((0, r, 0)))
        g.quad(p + Vector((0, 0, -r)), q + Vector((0, 0, -r)), q + Vector((0, 0, r)), p + Vector((0, 0, r)))
    ob = g.obj(name, M['wire'])
    ob.location = a
    d = (b - a).normalized()
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector((1, 0, 0)).rotation_difference(d)
    ob['base_quat'] = list(ob.rotation_quaternion)
    return ob


pole_tops = []
for i, (px, py) in enumerate(L.MAIN_POLES):
    zg = float(L.town_ground(py))
    ob = pole_mesh().obj(f'Pole{i}', M['paint'], smooth=False)
    ob.location = (px, py, zg)
    ob['base'] = (px, py, zg)
    pole_tops.append((px, py, zg))
k = 0
for (ax, ay, az), (bx, by, bz) in zip(pole_tops[:-1], pole_tops[1:]):
    for off, hh, sag in ((-0.8, L.POLE_H - 0.3, 0.55), (0.0, L.POLE_H - 0.3, 0.6), (0.8, L.POLE_H - 0.3, 0.5),
                         (-0.5, L.POLE_H - 2.1, 0.75), (0.5, L.POLE_H - 2.1, 0.7)):
        wire_obj(f'Wire{k:02d}', (ax + off, ay, az + hh), (bx + off, by, bz + hh), sag)
        k += 1
# service drops from poles to nearby houses (static)
for (px, py, pz) in pole_tops:
    for sx in (-1, 1):
        wire_obj(f'Wire{k:02d}', (px, py, pz + L.POLE_H - 2.2), (px + sx * 9 - (4.4 if sx < 0 else -3), py + 5 * sx, pz + 5.6), 0.35)
        k += 1
# poles along the coastal road (static, merged)
g = MB()
for x in np.arange(-126, 127, 28.0):
    if abs(x) < 8:
        continue
    zg = float(L.town_ground(24.6))
    g.cyl((x, 24.7, zg - 0.5), (x, 24.7, zg + L.POLE_H), 0.16, 0.11, n=8, col=(0.42, 0.42, 0.41))
    g.box(x - 0.05, x + 0.05, 23.8, 25.6, zg + L.POLE_H - 0.6, zg + L.POLE_H - 0.5, (0.35, 0.35, 0.35))
g.obj('CoastPoles', M['paint'])
xs_ = [x for x in np.arange(-126, 127, 28.0) if abs(x) >= 8]
for xa, xb in zip(xs_[:-1], xs_[1:]):
    zg = float(L.town_ground(24.6))
    for off in (-0.8, 0.8):
        wire_obj(f'Wire{k:02d}', (xa, 24.7 + off, zg + L.POLE_H - 0.3), (xb, 24.7 + off, zg + L.POLE_H - 0.3), 0.6)
        k += 1

# --------------------------------------------------- cut 2 foreground props
WEST = sorted([h for h in HOUSES if -16 < h['cx'] < -5 and 36 < h['cy'] < 50], key=lambda h: h['cy'])
EAST = sorted([h for h in HOUSES if 5 < h['cx'] < 16 and 36 < h['cy'] < 50], key=lambda h: h['cy'])
near = WEST[0]
print('tile house', near)
# projecting shop sign on the east-side house (blank: no real names or logos)
hs = EAST[0]
sx0 = hs['cx'] - hs['w'] / 2
zg = float(L.town_ground(hs['cy']))
g = MB()
g.box(-0.05, 0.05, -0.3, 0.3, -1.5, 0.0, (0.86, 0.85, 0.8))
g.box(-0.055, 0.055, -0.3, 0.3, -0.42, -0.25, (0.55, 0.2, 0.16))
g.box(-0.055, 0.055, -0.3, 0.3, -1.5, -1.44, (0.25, 0.25, 0.25))
g.box(-0.055, 0.055, -0.3, 0.3, -0.03, 0.0, (0.25, 0.25, 0.25))
sign = g.obj('SignHanging', M['paint'])
sign.rotation_euler = (0, 0, math.radians(90))
sign.location = (sx0 - 0.5, hs['cy'] + 1.0, zg + 4.3)
sign['base'] = tuple(sign.location)
g = MB()
g.box(sx0 - 0.9, sx0, hs['cy'] + 0.97, hs['cy'] + 1.03, zg + 4.3, zg + 4.36, (0.3, 0.3, 0.3))
g.obj('SignBracket', M['paint'])
# traffic mirror at the corner
g = MB()
g.cyl((0, 0, 0), (0, 0, 2.7), 0.04, col=(0.85, 0.4, 0.08))
g.cyl((0, 0.05, 2.55), (0, -0.03, 2.55), 0.3, n=16, col=(0.85, 0.4, 0.08))
g.cyl((0, -0.03, 2.55), (0, -0.045, 2.55), 0.27, n=16, col=(0.55, 0.6, 0.62))
mirror = g.obj('Mirror', M['paint'])
mirror.location = (-4.3, 30.0, float(L.town_ground(30.0)))
mirror['base'] = tuple(mirror.location)
# gutters, manholes, hedges and small street furniture along the main road
g = MB()
for sx in (-1, 1):
    xa, xb = sx * L.MAIN_HW, sx * (L.MAIN_HW + 0.55)
    for y0 in np.arange(24.6, 95.0, 0.6):
        if 55.5 < y0 < 61.2:
            continue
        zz = float(L.town_ground(y0)) + 0.07
        g.quad((min(xa, xb), y0, zz), (max(xa, xb), y0, zz), (max(xa, xb), y0 + 0.57, zz + 0.009), (min(xa, xb), y0 + 0.57, zz + 0.009),
               (0.5, 0.5, 0.49) if int(y0 * 10) % 4 else (0.42, 0.42, 0.41))
for my in (33.0, 47.5, 70.0):
    g.cyl((0.9, my, float(L.town_ground(my)) + 0.05), (0.9, my, float(L.town_ground(my)) + 0.066), 0.33, n=16, col=(0.12, 0.12, 0.12))
g.obj('StreetDetail', M['paint'])
g = MB()
pr2 = random.Random(9)
for h in HOUSES:
    if 17 < abs(h['cx']) < 60 and pr2.random() < 0.5:
        zz = float(L.town_ground(h['cy'])) - 0.05
        x0 = h['cx'] - h['w'] / 2 - 1.2
        g.box(x0, x0 + h['w'] + 2.4, h['cy'] - h['d'] / 2 - 1.5, h['cy'] - h['d'] / 2 - 1.0, zz, zz + pr2.uniform(0.9, 1.5),
              (0.06 * pr2.uniform(0.8, 1.3), 0.1 * pr2.uniform(0.8, 1.3), 0.05))
g.obj('Hedges', M['tree'])

def car_mesh(col):
    g = MB()
    Lc, Wc = 3.4, 1.48
    g.box(-Lc / 2, Lc / 2, -Wc / 2, Wc / 2, 0.28, 0.9, col, bottom=True)
    # cabin (tapered)
    x0, x1 = -Lc / 2 + 0.25, Lc / 2 - 0.75
    t = 0.14
    p = [(x0, -Wc / 2 + 0.03, 0.9), (x1, -Wc / 2 + 0.03, 0.9), (x1, Wc / 2 - 0.03, 0.9), (x0, Wc / 2 - 0.03, 0.9)]
    q = [(x0 + 0.12, -Wc / 2 + t, 1.6), (x1 - 0.45, -Wc / 2 + t, 1.6), (x1 - 0.45, Wc / 2 - t, 1.6), (x0 + 0.12, Wc / 2 - t, 1.6)]
    dark = (0.02, 0.025, 0.03)
    for i in range(4):
        j = (i + 1) % 4
        g.quad(p[i], p[j], q[j], q[i], dark)
    g.quad(q[0], q[1], q[2], q[3], col)
    # pillars
    for (a, b_) in ((p[0], q[0]), (p[1], q[1]), (p[2], q[2]), (p[3], q[3])):
        g.cyl(a, b_, 0.05, n=4, col=col, caps=False)
    g.box(Lc / 2 - 0.02, Lc / 2 + 0.01, -0.62, -0.38, 0.62, 0.78, (0.9, 0.9, 0.85))
    g.box(Lc / 2 - 0.02, Lc / 2 + 0.01, 0.38, 0.62, 0.62, 0.78, (0.9, 0.9, 0.85))
    g.box(-Lc / 2 - 0.01, -Lc / 2 + 0.02, -0.64, -0.42, 0.62, 0.8, (0.5, 0.05, 0.04))
    g.box(-Lc / 2 - 0.01, -Lc / 2 + 0.02, 0.42, 0.64, 0.62, 0.8, (0.5, 0.05, 0.04))
    g.box(-Lc / 2 - 0.04, Lc / 2 + 0.04, -Wc / 2 - 0.01, Wc / 2 + 0.01, 0.28, 0.42, (0.08, 0.08, 0.08), bottom=True)
    for wx in (-Lc / 2 + 0.62, Lc / 2 - 0.62):
        for wy in (-Wc / 2 + 0.02, Wc / 2 - 0.2):
            g.cyl((wx, wy, 0.27), (wx, wy + 0.18, 0.27), 0.27, n=14, col=(0.02, 0.02, 0.02))
    return g


def truck_mesh(col):
    """Small flat-bed truck (unbranded), front towards +X."""
    g = MB()
    W = 1.46
    dark = (0.02, 0.025, 0.03)
    g.box(-1.6, 1.6, -0.58, 0.58, 0.3, 0.62, (0.07, 0.07, 0.07), bottom=True)       # chassis
    g.box(-1.7, 0.5, -W / 2, W / 2, 0.62, 0.68, col, bottom=True)                    # bed floor
    for sy in (-W / 2, W / 2 - 0.03):
        g.box(-1.7, 0.5, sy, sy + 0.03, 0.68, 0.98, col)
    g.box(-1.7, -1.67, -W / 2, W / 2, 0.68, 0.98, col)                              # tailgate
    g.box(0.47, 0.5, -W / 2, W / 2, 0.68, 1.02, col)
    g.box(0.55, 1.7, -W / 2, W / 2, 0.45, 1.05, col, bottom=True)                    # cab lower
    p = [(0.55, -W / 2, 1.05), (1.7, -W / 2, 1.05), (1.7, W / 2, 1.05), (0.55, W / 2, 1.05)]
    q = [(0.58, -W / 2 + 0.06, 1.78), (1.48, -W / 2 + 0.06, 1.78), (1.48, W / 2 - 0.06, 1.78), (0.58, W / 2 - 0.06, 1.78)]
    for i in range(4):
        j = (i + 1) % 4
        g.quad(p[i], p[j], q[j], q[i], col)
    g.quad(q[0], q[1], q[2], q[3], col)
    # windows
    g.quad((0.545, 0.45, 1.25), (0.545, -0.45, 1.25), (0.56, -0.43, 1.62), (0.56, 0.43, 1.62), dark)       # rear cab window
    g.quad((1.705, -0.6, 1.12), (1.705, 0.6, 1.12), (1.52, 0.56, 1.7), (1.52, -0.56, 1.7), dark)           # windscreen
    for sy, sgn in ((-W / 2 - 0.004, -1), (W / 2 + 0.004, 1)):
        a_, b_, c_, d_ = (0.72, sy + sgn * -0.02, 1.15), (1.5, sy + sgn * -0.02, 1.15), (1.38, sy - sgn * 0.045, 1.66), (0.72, sy - sgn * 0.045, 1.66)
        g.quad(a_, b_, c_, d_, dark) if sgn < 0 else g.quad(d_, c_, b_, a_, dark)
    for sy in (-0.62, 0.5):
        g.box(-1.705, -1.69, sy, sy + 0.12, 0.72, 0.84, (0.5, 0.05, 0.04))
    g.box(-1.705, -1.69, -0.16, 0.16, 0.5, 0.6, (0.82, 0.82, 0.8))                   # blank plate
    for wx in (-1.1, 1.12):
        for wy in (-W / 2 + 0.01, W / 2 - 0.17):
            g.cyl((wx, wy, 0.25), (wx, wy + 0.16, 0.25), 0.25, n=14, col=(0.02, 0.02, 0.02))
            g.cyl((wx, wy - 0.002, 0.25), (wx, wy + 0.162, 0.25), 0.12, n=10, col=(0.5, 0.5, 0.5))
    return g


car = truck_mesh((0.86, 0.86, 0.84)).obj('CarStreet', M['paint'])
car.location = (2.3, 45.5, float(L.town_ground(45.5)) + 0.05)
car.rotation_euler = (0, 0, math.radians(-90))
car['base'] = tuple(car.location)
# a few parked cars in lots away from the main road (static)
g_cars = []
pr = random.Random(5)
for i in range(14):
    h = pr.choice(HOUSES)
    if abs(h['cx']) < 28:
        continue
    c = car_mesh(pr.choice([(0.7, 0.7, 0.7), (0.15, 0.17, 0.2), (0.8, 0.8, 0.78), (0.35, 0.1, 0.1)])).obj(f'CarLot{i:02d}', M['paint'])
    c.location = (h['cx'] + h['w'] / 2 + 1.4, h['cy'] - 1.0, float(L.town_ground(h['cy'])) + 0.03)
    c.rotation_euler = (0, 0, math.radians(90))

# roof tiles that fall in cut 2 (start on the road-side eave of the nearest west house)
zt = float(L.town_ground(near['cy'] - near['d'] / 2)) - 0.1 + 2.75 * near['floors'] + 0.35
for i in range(9):
    g = MB()
    g.box(-0.15, 0.15, -0.14, 0.14, -0.015, 0.015, near['roof'], bottom=True)
    t = g.obj(f'Tile{i}', M['roof'])
    ex = near['cx'] + near['w'] / 2 + 0.45
    ey = near['cy'] - near['d'] / 2 + 0.6 + i * (near['d'] - 1.2) / 8
    t.location = (ex, ey, zt - 0.02)
    t['base'] = tuple(t.location)
    t['ground'] = float(L.town_ground(ey)) + 0.07

# ---------------------------------------------------------------- stairs
g = MB()
gr = MB()
nstep = 186
run = (L.STAIR_Y1 - L.STAIR_Y0) / nstep
rise = (L.PLAT_Z - L.STAIR_Z0) / nstep
for i in range(nstep):
    y0 = L.STAIR_Y0 + i * run
    zt = L.STAIR_Z0 + (i + 1) * rise
    g.quad((-2.0, y0, zt - rise), (2.0, y0, zt - rise), (2.0, y0, zt), (-2.0, y0, zt))
    g.quad((-2.0, y0, zt), (2.0, y0, zt), (2.0, y0 + run, zt), (-2.0, y0 + run, zt))
for sx in (-2.0, 2.0):   # side walls
    g.quad((sx, L.STAIR_Y0, L.STAIR_Z0 - 0.6), (sx, L.STAIR_Y1, L.PLAT_Z - 0.6), (sx, L.STAIR_Y1, L.PLAT_Z + 0.02), (sx, L.STAIR_Y0, L.STAIR_Z0 + 0.02))
    g.quad((sx, L.STAIR_Y1, L.PLAT_Z - 0.6), (sx, L.STAIR_Y0, L.STAIR_Z0 - 0.6), (sx, L.STAIR_Y0, L.STAIR_Z0 + 0.02), (sx, L.STAIR_Y1, L.PLAT_Z + 0.02))
# handrails
for sx in (-1.9, 0.0, 1.9):
    gr.cyl((sx, L.STAIR_Y0, L.STAIR_Z0 + 0.9), (sx, L.STAIR_Y1, L.PLAT_Z + 0.9), 0.03, n=6, col=(0.55, 0.57, 0.58))
    for t in np.linspace(0, 1, 30):
        y = L.STAIR_Y0 + t * (L.STAIR_Y1 - L.STAIR_Y0)
        z = L.STAIR_Z0 + t * (L.PLAT_Z - L.STAIR_Z0)
        gr.cyl((sx, y, z), (sx, y, z + 0.9), 0.025, n=5, col=(0.55, 0.57, 0.58), caps=False)
# platform slab and railing
g.box(-L.PLAT_X, L.PLAT_X, L.PLAT_Y0, L.PLAT_Y1, L.PLAT_Z - 0.8, L.PLAT_Z)
for (a, b_) in (((-L.PLAT_X, L.PLAT_Y0), (-2.0, L.PLAT_Y0)), ((2.0, L.PLAT_Y0), (L.PLAT_X, L.PLAT_Y0)),
                ((-L.PLAT_X, L.PLAT_Y0), (-L.PLAT_X, L.PLAT_Y1)), ((L.PLAT_X, L.PLAT_Y0), (L.PLAT_X, L.PLAT_Y1))):
    for hz in (0.55, 1.1):
        gr.cyl((a[0], a[1], L.PLAT_Z + hz), (b_[0], b_[1], L.PLAT_Z + hz), 0.03, n=6, col=(0.55, 0.57, 0.58))
    ln = math.hypot(b_[0] - a[0], b_[1] - a[1])
    for t in np.linspace(0, 1, max(2, int(ln / 1.6) + 1)):
        x = a[0] + (b_[0] - a[0]) * t
        y = a[1] + (b_[1] - a[1]) * t
        gr.cyl((x, y, L.PLAT_Z), (x, y, L.PLAT_Z + 1.1), 0.035, n=6, col=(0.55, 0.57, 0.58), caps=False)
g.obj('Stairs', M['concrete'])
gr.obj('Rails', M['paint'])

# ----------------------------------------------------------------- trees
g = MB()
tr = random.Random(2011)
count = 0


def blob(g, x, y, z, rx, rz, col, tr):
    n, k = 6, 3
    rings = []
    for a in range(k + 1):
        th = math.pi * a / k
        rr = rx * math.sin(th) * tr.uniform(0.8, 1.15)
        zz = z + rz * math.cos(th)
        off = tr.uniform(0, 1)
        rings.append([(x + rr * math.cos(2 * math.pi * (i + off) / n), y + rr * math.sin(2 * math.pi * (i + off) / n), zz) for i in range(n)])
    for ra, rb in zip(rings[:-1], rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            c = tuple(v * tr.uniform(0.93, 1.07) for v in col)
            g.quad(rb[i], rb[j], ra[j], ra[i], c)


for _ in range(150000):
    x = tr.uniform(-430, 430)
    y = tr.uniform(-340, 430)
    z = float(L.terrain(x, y))
    if z < 5.0:
        continue
    if abs(x) < 16 and 90 < y < 172:          # keep the stairs and the view clear
        continue
    if abs(x) < 40 and 96 < y < 152 and z > float(L.stair_z(y)) + 2 - abs(x) * 0.12:
        continue
    if math.hypot(x - 236, y - 6) < 95 and x < 262:      # around the cut-1 viewpoint
        continue
    dens = 0.36 if math.hypot(x, y - 60) < 330 else 0.14
    if tr.random() > dens:
        continue
    patch = L._noise(x * 2.3 + 40, y * 2.3 - 15)
    if tr.random() < 0.5 + 0.45 * patch:     # cedar stand: dark evergreen, two tiers
        hgt = tr.uniform(9, 16)
        rad = hgt * tr.uniform(0.16, 0.21)
        v = tr.uniform(0.75, 1.2)
        c = (0.022 * v, 0.045 * v, 0.026 * v)
        g.cyl((x, y, z + hgt * 0.12), (x, y, z + hgt * 0.62), rad, rad * 0.35, n=5, col=c, caps=False)
        g.cyl((x, y, z + hgt * 0.45), (x, y, z + hgt), rad * 0.72, 0.02, n=5, col=tuple(k_ * 1.15 for k_ in c), caps=False)
    else:                                    # bare deciduous crown: grey-brown mass
        hgt = tr.uniform(6, 11)
        v = tr.uniform(0.8, 1.2)
        c = (0.105 * v, 0.088 * v, 0.074 * v)
        blob(g, x, y, z + hgt * 0.62, hgt * tr.uniform(0.3, 0.42), hgt * 0.42, c, tr)
        g.cyl((x, y, z - 0.5), (x, y, z + hgt * 0.4), 0.16, 0.1, n=4, col=(0.07, 0.06, 0.05), caps=False)
    count += 1
g.obj('Trees', M['tree'])
print('trees', count)

# ------------------------------------------------------------------ water
sea = grid_mesh('Sea', np.linspace(-1500, 1500, 61), np.concatenate([np.linspace(-4000, -400, 20), np.linspace(-380, 14.9, 60)]),
                lambda X, Y: np.zeros_like(X), M['sea'], smooth=True)
# flood surface for cut 6 (vertices are driven per frame by anim.py from the solver output)
FX = np.arange(-72.0, 72.01, 0.45)
FY = np.arange(-12.0, 96.01, 0.45)
flood = grid_mesh('Flood', FX, FY, lambda X, Y: np.full_like(X, -20.0), M['flood'], smooth=True)
flood.data.attributes.new('foam', 'FLOAT', 'POINT')
flood['nx'] = len(FX)
flood['ny'] = len(FY)
# foam at the breakwater (cut 5, earlier moment)
g = MB()
for x0, x1, y0, y1, zt in L.BREAKWATERS:
    g.quad((x0 - 1.0, y0 - 1.2, 0), (x1 + 1.0, y0 - 1.2, 0), (x1 + 1.0, y1 + 1.8, 0), (x0 - 1.0, y1 + 1.8, 0))
bf = g.obj('BreakwaterFoam', M['foamline'])

# floating debris for cut 6 (unmanned small items only), driven from solver tracks
for i in range(40):
    g = MB()
    kind = i % 4
    if kind == 0:
        g.box(-0.35, 0.35, -0.25, 0.25, -0.1, 0.18, (0.15, 0.3, 0.55), bottom=True)
    elif kind == 1:
        g.cyl((0, 0, -0.2), (0, 0, 0.25), 0.28, n=10, col=(0.75, 0.3, 0.08))
    elif kind == 2:
        g.box(-1.3, 1.3, -0.09, 0.09, -0.04, 0.05, (0.45, 0.36, 0.25), bottom=True)
    else:
        g.box(-0.45, 0.45, -0.3, 0.3, -0.1, 0.2, (0.8, 0.8, 0.78), bottom=True)
    d = g.obj(f'Debris{i:02d}', M['paint'])
    d.location = (0, 0, -30)

# ---------------------------------------------------------------- people
def person_mesh(coat, trousers, hat):
    """Low-detail standing figure facing +Y, origin at the feet. No facial features."""
    body = MB()
    secs = [(0.86, 0.19, 0.13), (1.0, 0.2, 0.135), (1.2, 0.2, 0.13), (1.38, 0.21, 0.125), (1.47, 0.17, 0.1), (1.5, 0.07, 0.07)]
    n = 10
    rings = []
    for z, rx, ry in secs:
        rings.append([(rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n), z) for i in range(n)])
    for ra, rb in zip(rings[:-1], rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            body.quad(ra[i], ra[j], rb[j], rb[i], coat)
    # head (hat / hood colour covers it; back view only)
    hz, hr = 1.62, 0.105
    m_, k_ = 8, 5
    for a in range(k_):
        t0, t1 = math.pi * a / k_, math.pi * (a + 1) / k_
        for i in range(m_):
            p0, p1 = 2 * math.pi * i / m_, 2 * math.pi * (i + 1) / m_
            def S(t, p):
                return (hr * math.sin(t) * math.cos(p), hr * 1.08 * math.sin(t) * math.sin(p), hz + hr * 1.15 * math.cos(t))
            body.quad(S(t1, p0), S(t1, p1), S(t0, p1), S(t0, p0), hat)
    # arms
    for sx in (-1, 1):
        body.cyl((sx * 0.235, 0.0, 1.42), (sx * 0.27, 0.02, 0.86), 0.05, 0.042, n=6, col=coat)
    leg = MB()
    leg.cyl((0, 0, 0.0), (0, 0, -0.84), 0.075, 0.055, n=7, col=trousers)
    leg.box(-0.05, 0.05, -0.07, 0.17, -0.9, -0.82, (0.06, 0.06, 0.06), bottom=True)
    return body, leg


PEOPLE = bpy.data.collections.new('People')
COLL.children.link(PEOPLE)
pr = random.Random(46)
coats = [(0.12, 0.14, 0.2), (0.3, 0.3, 0.32), (0.16, 0.22, 0.18), (0.35, 0.16, 0.14), (0.45, 0.42, 0.36),
         (0.1, 0.1, 0.11), (0.2, 0.26, 0.36), (0.38, 0.33, 0.2)]
for i in range(18):
    coat = pr.choice(coats)
    hat = pr.choice([(0.08, 0.07, 0.06), (0.05, 0.05, 0.06), coat, (0.25, 0.25, 0.26)])
    body, leg = person_mesh(coat, pr.choice([(0.07, 0.07, 0.09), (0.12, 0.12, 0.14), (0.16, 0.14, 0.11)]), hat)
    root = bpy.data.objects.new(f'Person{i:02d}', None)
    PEOPLE.objects.link(root)
    b = body.obj(f'PersonBody{i:02d}', M['cloth'], smooth=True, coll=PEOPLE)
    b.parent = root
    s = pr.uniform(0.88, 1.06)
    root.scale = (s * pr.uniform(0.95, 1.1), s * pr.uniform(0.95, 1.1), s)
    root['phase'] = pr.uniform(0, 6.28)
    root['speed'] = pr.uniform(1.25, 1.75)
    root['xoff'] = pr.uniform(-1.6, 1.6)
    for k, sx in enumerate((-0.085, 0.085)):
        lg = leg.obj(f'PersonLeg{i:02d}_{k}', M['cloth'], smooth=True, coll=PEOPLE)
        lg.parent = root
        lg.location = (sx, 0, 0.88)

# gulls for cut 1
for i in range(7):
    g = MB()
    c = (0.85, 0.85, 0.83)
    g.tri((0, 0.12, 0), (0, -0.12, 0), (-0.62, -0.02, 0.16), c)
    g.tri((0, -0.12, 0), (0, 0.12, 0), (0.62, -0.02, 0.16), c)
    g.tri((-0.62, -0.02, 0.16), (0, -0.12, 0), (0, 0.12, 0), c)
    g.tri((0.62, -0.02, 0.16), (0, 0.12, 0), (0, -0.12, 0), c)
    g.box(-0.05, 0.05, -0.2, 0.22, -0.04, 0.04, c, bottom=True)
    b = g.obj(f'Gull{i}', M['paint'])
    b.location = (0, 0, -50)

# ------------------------------------------------------- interior (cut 3)
ox, oy, oz = L.INTERIOR_ORIGIN
ROOM = bpy.data.collections.new('Room')
COLL.children.link(ROOM)
M['tatami'] = mat_plain('tatami', (0.42, 0.40, 0.25), rough=0.85)
M['wallin'] = mat_tex('wallin', 'painted_plaster_wall', 0.5, tint=(0.75, 0.72, 0.64), bump=0.3)
M['window'] = mat_plain('window', (0.6, 0.65, 0.7), emission=(0.62, 0.68, 0.76), strength=2.2)
M['radio'] = mat_plain('radio', (0.05, 0.05, 0.055), rough=0.35)
M['led'] = mat_plain('led', (0.5, 0.02, 0.01), emission=(1.0, 0.08, 0.03), strength=6.0)
g = MB()
W, D, Hh = 3.6, 3.6, 2.4
g.quad((ox, oy, oz), (ox + W, oy, oz), (ox + W, oy + D, oz), (ox, oy + D, oz))
g.obj('RoomFloor', M['tatami'], coll=ROOM)
g = MB()
for i in range(1, 4):   # tatami borders
    g.box(ox + i * 0.9 - 0.012, ox + i * 0.9 + 0.012, oy, oy + D, oz, oz + 0.002, (0.08, 0.1, 0.07))
g.box(ox, ox + W, oy + 1.8 - 0.012, oy + 1.8 + 0.012, oz, oz + 0.002, (0.08, 0.1, 0.07))
g.obj('RoomBorders', M['paint'], coll=ROOM)
g = MB()
g.quad((ox, oy, oz + Hh), (ox, oy + D, oz + Hh), (ox + W, oy + D, oz + Hh), (ox + W, oy, oz + Hh))      # ceiling
g.quad((ox, oy, oz), (ox, oy + D, oz), (ox, oy + D, oz + Hh), (ox, oy, oz + Hh))                        # west
g.quad((ox + W, oy + D, oz), (ox + W, oy, oz), (ox + W, oy, oz + Hh), (ox + W, oy + D, oz + Hh))        # east
g.quad((ox + W, oy, oz), (ox, oy, oz), (ox, oy, oz + Hh), (ox + W, oy, oz + Hh))                        # south (window wall)
g.quad((ox, oy + D, oz), (ox + W, oy + D, oz), (ox + W, oy + D, oz + Hh), (ox, oy + D, oz + Hh))        # north
g.obj('RoomWalls', M['wallin'], coll=ROOM)
# window on the south wall
wx0, wx1, wz0, wz1 = ox + 0.9, ox + 2.7, oz + 0.75, oz + 1.95
g = MB()
g.quad((wx1, oy + 0.01, wz0), (wx0, oy + 0.01, wz0), (wx0, oy + 0.01, wz1), (wx1, oy + 0.01, wz1))
g.obj('RoomWindow', M['window'], coll=ROOM)
g = MB()
fc = (0.2, 0.15, 0.1)
for x in (wx0, (wx0 + wx1) / 2, wx1):
    g.box(x - 0.025, x + 0.025, oy + 0.01, oy + 0.05, wz0, wz1, fc)
for z in (wz0, wz1):
    g.box(wx0 - 0.03, wx1 + 0.03, oy + 0.01, oy + 0.06, z - 0.03, z + 0.03, fc)
g.box(wx0, wx1, oy + 0.012, oy + 0.03, (wz0 + wz1) / 2 - 0.012, (wz0 + wz1) / 2 + 0.012, fc)
# low table
tx, ty = ox + 1.75, oy + 1.25
g.box(tx - 0.6, tx + 0.6, ty - 0.38, ty + 0.38, oz + 0.3, oz + 0.34, (0.3, 0.2, 0.12), bottom=True)
for sx in (-0.52, 0.52):
    for sy in (-0.3, 0.3):
        g.box(tx + sx - 0.025, tx + sx + 0.025, ty + sy - 0.025, ty + sy + 0.025, oz, oz + 0.3, (0.25, 0.17, 0.1))
# cup lying on its side, books fallen on the floor, a low shelf
g.cyl((tx + 0.36, ty - 0.1, oz + 0.378), (tx + 0.45, ty - 0.05, oz + 0.378), 0.036, n=20, col=(0.8, 0.8, 0.76))
g.cyl((tx + 0.451, ty - 0.0495, oz + 0.378), (tx + 0.452, ty - 0.049, oz + 0.378), 0.03, n=20, col=(0.1, 0.09, 0.08))
g.obox((ox + 0.75, oy + 1.9, oz), (0.11, 0.03, 0), (-0.04, 0.15, 0), 0.03, (0.4, 0.12, 0.1))
g.obox((ox + 0.95, oy + 2.05, oz), (0.1, -0.05, 0), (0.07, 0.14, 0), 0.025, (0.14, 0.2, 0.3))
g.obox((ox + 0.82, oy + 2.2, oz), (0.12, 0.0, 0), (0.0, 0.16, 0), 0.04, (0.6, 0.58, 0.5))
g.box(ox + 0.05, ox + 0.4, oy + 0.4, oy + 1.5, oz, oz + 0.8, (0.28, 0.2, 0.13))
g.obj('RoomFurniture', M['paint'], coll=ROOM)
# battery radio on the table
g = MB()
rx, ry, rz = tx - 0.1, ty - 0.05, oz + 0.34
g.box(rx - 0.14, rx + 0.14, ry - 0.04, ry + 0.04, rz, rz + 0.16, (0.06, 0.06, 0.065), bottom=True)
g.cyl((rx - 0.055, ry + 0.04, rz + 0.08), (rx - 0.055, ry + 0.043, rz + 0.08), 0.058, n=16, col=(0.015, 0.015, 0.015))
g.box(rx + 0.02, rx + 0.125, ry + 0.04, ry + 0.042, rz + 0.085, rz + 0.135, (0.6, 0.58, 0.5))
g.cyl((rx + 0.1, ry + 0.04, rz + 0.045), (rx + 0.1, ry + 0.052, rz + 0.045), 0.02, n=12, col=(0.3, 0.3, 0.3))
g.cyl((rx + 0.12, ry - 0.02, rz + 0.16), (rx + 0.3, ry - 0.06, rz + 0.5), 0.004, n=5, col=(0.7, 0.7, 0.7))
g.obj('Radio', M['paint'], coll=ROOM)
g = MB()
g.cyl((rx + 0.04, ry + 0.04, rz + 0.045), (rx + 0.04, ry + 0.044, rz + 0.045), 0.006, n=8)
g.obj('RadioLED', M['led'], coll=ROOM)
# pendant lamp (unlit, power is out); swings a little in cut 3
g = MB()
g.cyl((0, 0, 0), (0, 0, -0.55), 0.006, n=5, col=(0.05, 0.05, 0.05))
g.cyl((0, 0, -0.55), (0, 0, -0.75), 0.08, 0.3, n=16, col=(0.85, 0.83, 0.75), caps=False)
g.cyl((0, 0, -0.75), (0, 0, -0.55), 0.295, 0.075, n=16, col=(0.8, 0.78, 0.7), caps=False)
lamp = g.obj('RoomLamp', M['paint'], coll=ROOM)
lamp.location = (tx, ty + 0.15, oz + Hh)
# soft daylight from the window
ld = bpy.data.lights.new('WindowLight', 'AREA')
ld.shape = 'RECTANGLE'
ld.size = 1.7
ld.size_y = 1.1
ld.energy = 55
ld.color = (0.78, 0.86, 1.0)
lo = bpy.data.objects.new('WindowLight', ld)
lo.location = (ox + 1.8, oy + 0.08, oz + 1.35)
lo.rotation_euler = (math.radians(-90), 0, 0)
ROOM.objects.link(lo)

# --------------------------------------------------------- world and camera
world = bpy.data.worlds.new('Sky')
scene.world = world
world.use_nodes = True
wn = world.node_tree
bg = wn.nodes['Background']
env = wn.nodes.new('ShaderNodeTexEnvironment')
env.image = bpy.data.images.load(os.path.join(ASSETS, 'kloofendal_overcast_puresky_2k.hdr'))
mp = wn.nodes.new('ShaderNodeMapping')
mp.name = 'skyrot'
tc = wn.nodes.new('ShaderNodeTexCoord')
wn.links.new(tc.outputs['Generated'], mp.inputs['Vector'])
wn.links.new(mp.outputs['Vector'], env.inputs['Vector'])
hsv = wn.nodes.new('ShaderNodeHueSaturation')
hsv.inputs['Saturation'].default_value = 0.55
wn.links.new(env.outputs['Color'], hsv.inputs['Color'])
wn.links.new(hsv.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = 0.9
world.light_settings.distance = 12.0
# haze: thin homogeneous volume is expensive; use mist-like falloff in compositing-free way via world only.

cam_d = bpy.data.cameras.new('Camera')
cam_d.sensor_width = 36
cam_d.clip_start = 0.1
cam_d.clip_end = 6000
cam = bpy.data.objects.new('Camera', cam_d)
COLL.objects.link(cam)
scene.camera = cam

# ---------------------------------------------------------- render settings
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 40
scene.cycles.use_adaptive_sampling = False
scene.cycles.use_fast_gi = True
scene.cycles.fast_gi_method = 'REPLACE'
scene.cycles.ao_bounces = 1
scene.cycles.ao_bounces_render = 1
scene.cycles.use_denoising = True
scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.cycles.max_bounces = 2
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 2
scene.cycles.transmission_bounces = 2
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.fps = L.FPS
scene.frame_start = 0
scene.frame_end = 719
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.compression = 30
scene.render.use_persistent_data = True
try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e:  # pragma: no cover
    print('view transform fallback', e)

# ------------------------------------------------------------------- haze
# Distance haze as a shared node group mixed into every outdoor material.
fg = bpy.data.node_groups.new('Fog', 'ShaderNodeTree')
fg.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader')
fg.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader')
gi = fg.nodes.new('NodeGroupInput')
go = fg.nodes.new('NodeGroupOutput')
cd = fg.nodes.new('ShaderNodeCameraData')
dens = fg.nodes.new('ShaderNodeValue')
dens.name = 'density'
dens.outputs[0].default_value = 0.0012
mul = fg.nodes.new('ShaderNodeMath')
mul.operation = 'MULTIPLY'
fg.links.new(cd.outputs['View Distance'], mul.inputs[0])
fg.links.new(dens.outputs[0], mul.inputs[1])
neg = fg.nodes.new('ShaderNodeMath')
neg.operation = 'MULTIPLY'
neg.inputs[1].default_value = -1.0
fg.links.new(mul.outputs[0], neg.inputs[0])
ex = fg.nodes.new('ShaderNodeMath')
ex.operation = 'EXPONENT'
fg.links.new(neg.outputs[0], ex.inputs[0])
one = fg.nodes.new('ShaderNodeMath')
one.operation = 'SUBTRACT'
one.inputs[0].default_value = 1.0
fg.links.new(ex.outputs[0], one.inputs[1])
em = fg.nodes.new('ShaderNodeEmission')
em.name = 'fogcol'
em.inputs['Color'].default_value = (0.60, 0.64, 0.68, 1)
em.inputs['Strength'].default_value = 1.0
ms = fg.nodes.new('ShaderNodeMixShader')
fg.links.new(one.outputs[0], ms.inputs[0])
fg.links.new(gi.outputs[0], ms.inputs[1])
fg.links.new(em.outputs[0], ms.inputs[2])
fg.links.new(ms.outputs[0], go.inputs[0])
for mat in bpy.data.materials:
    if mat.name in ('window', 'led', 'tatami', 'wallin', 'radio') or not mat.use_nodes:
        continue
    nt = mat.node_tree
    outn = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    src = outn.inputs['Surface'].links[0].from_socket
    grp = nt.nodes.new('ShaderNodeGroup')
    grp.node_tree = fg
    nt.links.new(src, grp.inputs[0])
    nt.links.new(grp.outputs[0], outn.inputs['Surface'])

# embed the animation scripts so the .blend is self-describing
for fn in ('layout.py', 'anim.py'):
    p = os.path.join(HERE, fn)
    if os.path.exists(p):
        t = bpy.data.texts.new(fn)
        t.from_string(open(p).read())

os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True)
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_mainfile()
print('saved', OUT)
