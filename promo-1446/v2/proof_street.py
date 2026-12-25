import bpy, sys, os, math, random, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
PCT = int(sys.argv[1]) if len(sys.argv) > 1 else 50; SPP = int(sys.argv[2]) if len(sys.argv) > 2 else 48
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; R = random.Random(7)
asph = pbr('asph', 'worn_asphalt', 3.0, val=.62, sat=.6, grime=.3, wet=.35); conc = pbr('conc', 'concrete_wall_008', 2.5, val=.75, sat=.5, grime=.6)
block = pbr('block', 'concrete_block_wall', 2.0, val=.72, sat=.45, grime=.65); cedar = pbr('cedar', 'japanese_cedar_planks', 1.8, tint=(.86, 1, .92), val=.55, sat=.5, grime=.4)
clad = pbr('clad', 'exterior_wall_cladding', 2.2, tint=(1, .97, .9), val=1.35, sat=.35, grime=.28); plas = pbr('plas', 'concrete_wall_008', 3.1, tint=(1, .95, .86), val=1.25, sat=.35, grime=.28, bump=.5); tin = pbr('tin', 'worn_corrugated_iron', 2.2, val=.6, sat=.6, grime=.5)
tile = pbr('tile', 'grey_roof_tiles_02', 3.2, tint=(.55, .58, .64), sat=.25, val=.55, grime=.4, bump=.4, rough_add=-.15); pave = pbr('pave', 'cracked_concrete', 2.0, val=.75, sat=.5, grime=.4, wet=.5)
soil = pbr('soil', 'brown_mud_leaves_01', 3, val=.6, sat=.6); alu = plain('alu', (.32, .31, .29), .4, .85); bronze = plain('bronze', (.07, .055, .045), .4, .7); dark = plain('dark', (.012, .012, .014), .7)
black = plain('cable', (.012, .012, .012), .55); curtain = plain('curtain', (.7, .68, .6), .9); glass = plain('glass', (.05, .055, .06), .06)
glass.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .45; white = plain('white', (.55, .55, .52), .6); pvc = plain('pvc', (.36, .34, .30), .5)

def window(M, w, h, z, sill=True, cur=True, fr=bronze):
    """Sliding aluminium window recessed in the wall; local: x along wall, -y outwards."""
    b = lambda n, *a, m=fr: box(n, *a, m, M=M, bevel=.003)
    b('wback', -w/2, w/2, .10, .12, z, z+h, m=dark)
    if cur:
        n = 40; V = []; F = []
        for i in range(n+1):
            for zz in (z+.04, z+h-.03): V.append((-w/2+(w*.86)*i/n, .085+.012*math.sin(i*1.9)+.006*math.sin(i*.7), zz))
        for i in range(n): F.append((2*i, 2*i+2, 2*i+3, 2*i+1))
        mesh('cur', V, F, curtain, smooth=True, M=M)
    t = .045
    b('wt', -w/2-t, w/2+t, -.05, .06, z+h, z+h+t); b('wb', -w/2-t, w/2+t, -.07, .06, z-t, z); b('wl', -w/2-t, -w/2, -.05, .06, z, z+h); b('wr', w/2, w/2+t, -.05, .06, z, z+h)
    for (x0, x1, y) in ((-w/2, .03, .0), (-.03, w/2, .028)):
        b('g', x0+.03, x1-.03, y+.008, y+.012, z+.03, z+h-.03, m=glass)
        for a in ((x0, x0+.035, z, z+h), (x1-.035, x1, z, z+h), (x0, x1, z, z+.05), (x0, x1, z+h-.035, z+h)): b('s', a[0], a[1], y, y+.022, a[2], a[3])
    if sill: b('hood', -w/2-.1, w/2+.1, -.28, .02, z+h+.12, z+h+.145)

def wall(M, L, z0, z1, holes, mat, th=.14):
    """Wall panel with real openings. holes: (cx, w, z, h)."""
    xs = sorted({-L/2, L/2, *[c-w/2 for c, w, z, h in holes], *[c+w/2 for c, w, z, h in holes]}); zs = sorted({z0, z1, *[z for c, w, z, h in holes], *[z+h for c, w, z, h in holes]})
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(zs, zs[1:]):
            mx, mz = (a+b)/2, (c+d)/2
            if any(abs(mx-hc) < hw/2 and hz < mz < hz+hh for hc, hw, hz, hh in holes): continue
            box('wall', a, b, 0, th, c, d, mat, M=M, bevel=0)

def house(x, y, side, L, D, mats, floors=2, seed=0, roof=True, wins=None):
    """Street-facing house; side=+1 stands right of the lane (faces -X)."""
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(-math.pi/2 if side > 0 else math.pi/2, 4, 'Z')   # local -y -> towards lane
    H = 2.75*floors+.35; r = random.Random(seed); lo, up = mats
    box('found', -L/2-.02, L/2+.02, -.03, D, 0, .36, conc, M=M); holes = []
    n = max(1, int(L/2.7))
    for f in range(floors):
        hs = []
        for i in range(n):
            cx = -L/2+(i+.5)*L/n+r.uniform(-.2, .2); w = r.choice([1.65, 1.65, 1.2, .8]); h = r.choice([1.1, .9]) if w > 1 else .6
            z = .36+f*2.75+(2.0-h)
            if f == 0 and i == 0: w, h, z = 1.65, 1.9, .42
            hs.append((cx, w, z, h)); window(M, w, h, z, cur=r.random() < .75, fr=r.choice([bronze, alu])) if False else window(M @ Matrix.Translation((cx, 0, 0)), w, h, z, cur=r.random() < .75, fr=bronze if seed % 2 else alu)
        wall(M, L, .36+f*2.75 if f == 0 else .36+f*2.75, .36+(f+1)*2.75, hs, lo if f == 0 else up)
    top = .36+floors*2.75
    for s in (-1, 1):       # gable-end walls
        box('gw', s*L/2-(.14 if s > 0 else 0), s*L/2+(0 if s > 0 else .14), .14, D, .36, top, up, M=M, bevel=0)
    box('band', -L/2-.03, L/2+.03, -.035, .0, .36+2.75-.09, .36+2.75+.09, bronze, M=M)
    if roof:
        p = math.radians(25); ov = .65; sl = (D/2+ov)/math.cos(p)
        k = M @ Matrix.Translation((0, -ov, top-ov*math.tan(p)+.10)); kawara('roof', k, L+1.0, sl, p, tile, seed)
        kawara('roof2', M @ Matrix.Translation((0, D+ov, top-ov*math.tan(p)+.10)) @ Matrix.Rotation(math.pi, 4, 'Z'), L+1.0, sl, p, tile, seed+1)
        zr = top+D/2*math.tan(p)
        for s in (-1, 1): mesh('gable', [(s*(L/2-.02), 0, top), (s*(L/2-.02), D, top), (s*(L/2-.02), D/2, zr)], [(0, 1, 2)], up, M=M)
        ze = top-ov*math.tan(p)
        mesh('soffit', [(-L/2-.5, -ov, ze+.02), (L/2+.5, -ov, ze+.02), (L/2+.5, D/2, zr+.02), (-L/2-.5, D/2, zr+.02)], [(0, 1, 2, 3)], cedar, M=M)
        box('fascia', -L/2-.5, L/2+.5, -ov-.02, -ov+.02, ze-.07, ze+.09, bronze, M=M)
        tube('gut', [M @ Vector((q, -ov-.08, ze+.03)) for q in (-L/2-.5, 0, L/2+.5)], .055, pvc)
        tube('ridge', [M @ Vector((q, D/2, zr+.16)) for q in (-L/2-.5, 0, L/2+.5)], .12, tile)
        for s in (-1, 1): tube('down', [M @ Vector(v) for v in ((s*(L/2-.12), -ov-.06, ze), (s*(L/2-.12), -.1, ze-.35), (s*(L/2-.12), -.07, ze-.6), (s*(L/2-.12), -.07, .05))], .032, pvc)
    return M

# ground
def ground(name, x0, x1, y0, y1, z, mat, nx=60, ny=160, amp=.012):
    from mathutils import noise
    V = [(x0+(x1-x0)*i/nx, y0+(y1-y0)*j/ny, 0) for j in range(ny+1) for i in range(nx+1)]
    V = [(x, y, z-abs(x)*.012+amp*noise.noise((x*.6, y*.35, 3))) for x, y, _ in V]
    return mesh(name, V, [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)], mat, smooth=True)
ground('lane', -2.3, 2.3, -6, 60, 0, asph); ground('yardL', -14, -2.3, -6, 60, .02, pave); ground('yardR', 2.3, 14, -6, 60, .02, pave)
for s in (-1, 1):
    for j in range(100):    # U-gutter lids
        y = -5+j*.6; box('lid', s*2.32-.17, s*2.32+.17, y, y+.592, -.05, .025+R.uniform(-.006, .006), conc, bevel=.008)
prop('water_manhole_cover', ['water_manhole_cover', 'water_manhole_cover_frame'], (.5, 5.2, -.045), .3)
# houses
house(3.7, 5.5, 1, 9.0, 7, (cedar, plas), 2, 1); house(3.9, 16.6, 1, 8.0, 7, (clad, clad), 2, 2); house(3.6, 28, 1, 9.5, 7, (tin, plas), 2, 3); house(3.9, 40, 1, 9, 7, (plas, plas), 2, 6)
house(-4.4, 10.5, -1, 8.2, 7, (plas, clad), 2, 4); house(-3.9, 21.5, -1, 9.2, 7, (cedar, cedar), 2, 5); house(-4.2, 33, -1, 9, 7, (clad, plas), 2, 8); house(-4.2, 45, -1, 9, 7, (tin, plas), 2, 9)
# block wall on the left
box('bw', -2.78, -2.66, -5, 5.6, 0, 1.55, block, bevel=.01); box('bwcap', -2.82, -2.62, -5, 5.62, 1.55, 1.61, conc)
box('bw', -2.78, -2.66, 14.9, 17.0, 0, 1.4, block, bevel=.01)
# scanned props
prop('exterior_aircon_unit', ['exterior_aircon_unit_rusted'], (3.35, 7.0, .1), -math.pi/2); prop('exterior_aircon_unit', ['exterior_aircon_unit'], (3.5, 15.1, .1), -math.pi/2)
for y in (3.4, 3.86): prop('small_lpg_tank', ['small_lpg_tank'], (3.38, y, .02), y, 1.75)
prop('utility_box_01', ['utility_box_01_box_low'], (3.35, 10.7, 0), -math.pi/2)
for i, z in enumerate((0, .25, .5)): prop('plastic_crate_02' if i % 2 else 'plastic_crate_01', ['plastic_crate_02' if i % 2 else 'plastic_crate_01'], (3.2, 9.0, z+.02), .1*i)
prop('ocean_buoy', ['ocean_buoy'], (-3.4, 15.8, 0), .4, .35); prop('plastic_broom', ['plastic_broom'], (3.5, 9.6, .02), 1.2); prop('covered_car', ['covered_car', 'covered_car_wheel_01', 'covered_car_wheel_02', 'covered_car_wheel_03', 'covered_car_wheel_04'], (-1.55, 9.6, 0), .03, .84)
prop('metal_trash_can', ['metal_trash_can', 'metal_trash_can_handle_left', 'metal_trash_can_handle_right'], (-3.1, 6.3, .02), 1); prop('potted_plant_04', ['potted_plant_04_pot', 'potted_plant_04_plant', 'potted_plant_04_ground', 'potted_plant_04_dirt'], (3.3, 5.6, .02), 0, 2.0)
for i in range(170):
    s = R.choice((-1, 1)); a = R.choice([('weed_plant_02', 'weed_plant_02_%s_LOD1' % R.choice('abcd')), ('grass_medium_01', 'grass_medium_01_tall_%s_LOD0' % R.choice('bc'))])
    prop(a[0], [a[1]], (s*(2.52+R.uniform(-.03, .12)) if R.random() < .7 else -2.62, R.uniform(0, 24), .0), R.uniform(0, 6), R.uniform(.5, 1.1))
# concrete utility poles + wires
def pole(x, y):
    tube('pole', [(x, y, -.2), (x, y, 5), (x, y, 10.2)], .17, conc, taper=.62, res=16)
    for z, w in ((9.8, .9), (9.2, .9), (7.4, .55)):
        box('arm', x-w, x+w, y-.05, y+.05, z, z+.09, alu)
        for k in (-1, -.35, .35, 1): tube('ins', [(x+k*w*.93, y, z+.09), (x+k*w*.93, y, z+.17), (x+k*w*.93, y, z+.27)], .045, white, taper=.6)
    tube('tr', [(x+.42, y-.05, 7.9), (x+.42, y-.05, 8.4), (x+.42, y-.05, 8.85)], .24, plain('trafo', (.33, .34, .33), .5), res=16)
    for z in (1.9+.45*i for i in range(12)): tube('step', [(x-.32*(1 if int(z/.45) % 2 else -1), y, z), (x, y, z), (x, y, z)], .009, alu, res=4)
    box('stripe', x-.19, x+.19, y-.19, y+.19, .5, 0.501, conc)
P = [(2.75, 1.5-14), (2.75, 12.3), (2.75, 36)]
for p in P: pole(*p)
for (a, b) in zip(P, P[1:]):
    for z, w in ((10.07, .9), (9.47, .9), (7.67, .55)):
        for k in (-1, -.35, .35, 1): wire((a[0]+k*w*.93, a[1], z), (b[0]+k*w*.93, b[1], z), .45+R.uniform(0, .15), .009, black)
    for z in (6.7, 6.45, 6.2): wire((a[0], a[1], z), (b[0], b[1], z), .6+R.uniform(0, .15), .017, black)
for tx, ty, tz in ((-4.4, 7.5, 5.3), (-3.9, 19, 5.2), (3.9, 18, 5.4), (3.7, 8, 5.3), (-4.4, 12, 5.2)): wire((2.75, 12.3, 7.3), (tx, ty, tz), .35, .011, black)
# seawall at the end of the lane, hillside beyond
box('seawall', -40, 40, 58, 59.5, 0, 4.6, conc, bevel=.05)

from mathutils import noise as NZ
def hz(x, y): return max(0, (y-62)*.62)+7*NZ.noise((x*.03, y*.03, 1))*min(1, (y-60)/15)
hv = [(x, y, hz(x, y)-1) for y in range(60, 131, 3) for x in range(-60, 61, 3)]; nx = 41
mesh('hill', hv, [(j*nx+i, j*nx+i+1, (j+1)*nx+i+1, (j+1)*nx+i) for j in range(23) for i in range(nx-1)], soil, smooth=True)
with bpy.data.libraries.load(os.path.join(A, 'fir_sapling_medium', 'fir_sapling_medium.blend')) as (src, dst): dst.objects = [n for n in src.objects if 'LOD' not in n or n.endswith('LOD1')]; print('FIR', [n for n in src.objects if 'twig' not in n and 'needle' not in n])
trees = [o for o in dst.objects if o and o.type == 'MESH' and (max(v[2] for v in o.bound_box)-min(v[2] for v in o.bound_box)) > 1.2 and 'twig' not in o.name]
print('TREES', [(o.name, len(o.data.polygons)) for o in trees])
for i in range(520 if trees else 0):
    x, y = R.uniform(-32, 32), R.uniform(62, 112); t = R.choice(trees); o = bpy.data.objects.new('T', t.data); sc.collection.objects.link(o); h = max(v[2] for v in t.bound_box); k = R.uniform(8, 13)/h
    o.location = (x, y, hz(x, y)-1.2); o.scale = (k*.8, k*.8, k); o.rotation_euler[2] = R.uniform(0, 6)
# sky, camera, haze
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = img(os.path.join(HERE, '../assets/kloofendal_overcast_puresky_2k.hdr'))
hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .4; nt.links.new(e.outputs[0], hs.inputs['Color']); nt.links.new(hs.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .9
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (-.55, -1.2, 1.5); d = Vector((.45, 14, 2.45))-cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.rotation_euler.rotate_axis('Z', .012)
cam.data.lens = 31; cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 8.5; cam.data.dof.aperture_fstop = 2.2
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = SPP; c.use_denoising = True; c.max_bounces = 4; c.transparent_max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.use_adaptive_sampling = True; c.adaptive_threshold = .03
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, PCT; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'; sc.view_settings.exposure = .7

for m in bpy.data.materials:      # winter foliage tone + aerial haze (cheap, noise-free)
    if not m.use_nodes: continue
    nt = m.node_tree; out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
    if not out or not out.inputs[0].links: continue
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if 'fir' in m.name and b and b.inputs['Base Color'].links:
        src_ = b.inputs['Base Color'].links[0].from_socket; h = nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Hue'].default_value = .47; h.inputs['Saturation'].default_value = .5; h.inputs['Value'].default_value = 1.15; nt.links.new(src_, h.inputs['Color']); nt.links.new(h.outputs[0], b.inputs['Base Color'])
    sh = out.inputs[0].links[0].from_socket; cd = nt.nodes.new('ShaderNodeCameraData'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 8; mr.inputs['From Max'].default_value = 170; mr.inputs['To Max'].default_value = .36
    lp = nt.nodes.new('ShaderNodeLightPath'); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (.50, .53, .56, 1); em.inputs[1].default_value = .85; mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(cd.outputs['View Distance'], mr.inputs[0]); nt.links.new(mr.outputs[0], mu.inputs[0]); nt.links.new(lp.outputs['Is Camera Ray'], mu.inputs[1]); nt.links.new(mu.outputs[0], mx.inputs[0]); nt.links.new(sh, mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
sc.render.filepath = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, 'proof_street.png'); t = time.time(); print('BUILT objs', len(bpy.data.objects), flush=True); bpy.ops.render.render(write_still=True); print('TIME', round(time.time()-t, 1))
