"""Version 2 building kit: scanned CC0 props + detailed procedural Japanese houses (metres)."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, 'assets')
_mats = {}; _props = {}

def img(p, data=False):
    i = bpy.data.images.load(p, check_existing=True)
    if data: i.colorspace_settings.name = 'Non-Color'
    return i

def pbr(name, tex, size=2.0, tint=(1, 1, 1), sat=1.0, val=1.0, grime=0.5, bump=1.0, rot=0.0, wet=0.0, rough_add=0.0, metallic=0.0):
    """Texture set mapped by UV in metres (size = metres per tile), with rain-streak grime by world position."""
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    b = N['Principled BSDF']; uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/size,)*3; mp.inputs['Rotation'].default_value[2] = rot
    Lk(uv.outputs[0], mp.inputs[0]); d = os.path.join(A, tex)
    def t(f, data):
        n = N.new('ShaderNodeTexImage'); n.image = img(os.path.join(d, f), data); Lk(mp.outputs[0], n.inputs[0]); return n
    col = t('diff.jpg', False); hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = sat; hs.inputs['Value'].default_value = val
    Lk(col.outputs[0], hs.inputs['Color']); ti = N.new('ShaderNodeMix'); ti.data_type = 'RGBA'; ti.blend_type = 'MULTIPLY'; ti.inputs[0].default_value = 1
    Lk(hs.outputs[0], ti.inputs[6]); ti.inputs[7].default_value = (*tint, 1)
    geo = N.new('ShaderNodeNewGeometry')
    def noise(scale, detail=6):
        ma = N.new('ShaderNodeMapping'); ma.inputs['Scale'].default_value = scale; Lk(geo.outputs['Position'], ma.inputs[0])
        n = N.new('ShaderNodeTexNoise'); n.inputs['Detail'].default_value = detail; n.inputs['Scale'].default_value = 1; Lk(ma.outputs[0], n.inputs[0]); return n
    streak = noise((5, 5, .35)); blot = noise((.7, .7, .7), 8)
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; Lk(streak.outputs[0], mul.inputs[0]); Lk(blot.outputs[0], mul.inputs[1])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .18; mr.inputs['From Max'].default_value = .36; mr.inputs['To Min'].default_value = 1; mr.inputs['To Max'].default_value = 1-grime
    Lk(mul.outputs[0], mr.inputs[0]); g = N.new('ShaderNodeMix'); g.data_type = 'RGBA'; g.blend_type = 'MULTIPLY'; g.inputs[0].default_value = 1
    Lk(ti.outputs[2], g.inputs[6]); Lk(mr.outputs[0], g.inputs[7]); Lk(g.outputs[2], b.inputs['Base Color'])
    r = t('rough.jpg', True); ra = N.new('ShaderNodeMath'); ra.operation = 'ADD'; ra.use_clamp = True; ra.inputs[1].default_value = rough_add; Lk(r.outputs[0], ra.inputs[0])
    if wet:   # damp patches: darker and glossier
        w = noise((.45, .45, .45), 5); wr = N.new('ShaderNodeMapRange'); wr.inputs['From Min'].default_value = .5; wr.inputs['From Max'].default_value = .62; wr.inputs['To Max'].default_value = wet; Lk(w.outputs[0], wr.inputs[0])
        rm = N.new('ShaderNodeMix'); Lk(wr.outputs[0], rm.inputs[0]); Lk(ra.outputs[0], rm.inputs[2]); rm.inputs[3].default_value = .22; Lk(rm.outputs[0], b.inputs['Roughness'])
        dk = N.new('ShaderNodeMix'); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; Lk(wr.outputs[0], dk.inputs[0]); Lk(g.outputs[2], dk.inputs[6]); dk.inputs[7].default_value = (.5, .5, .52, 1); Lk(dk.outputs[2], b.inputs['Base Color'])
    else: Lk(ra.outputs[0], b.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap'); nm.uv_map = 'UVMap'; nm.inputs[0].default_value = bump; Lk(t('nor.jpg', True).outputs[0], nm.inputs[1])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .012; Lk(t('disp.jpg', True).outputs[0], bp.inputs['Height']); Lk(nm.outputs[0], bp.inputs['Normal'])
    Lk(bp.outputs[0], b.inputs['Normal']); b.inputs['Metallic'].default_value = metallic
    _mats[name] = m; return m

def plain(name, col, rough=.5, metallic=0, emit=0, trans=0):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 9; n.inputs['Detail'].default_value = 8
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], n.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = max(0, rough-.15); mr.inputs['To Max'].default_value = min(1, rough+.15); nt.links.new(n.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs['Roughness'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = (*[c*.72 for c in col], 1); mx.inputs[7].default_value = (*[min(1, c*1.12) for c in col], 1); nt.links.new(n.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = metallic; b.inputs['Transmission Weight'].default_value = trans
    _mats[name] = m; return m

def mesh(name, V, F, mat, uvs=None, smooth=False, M=None, bevel=0):
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if M is not None: me.transform(M)
    me.update(); ul = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        p.use_smooth = smooth; n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            ul.data[li].uv = uvs[me.loops[li].vertex_index] if uvs else ((c.y, c.z) if ax == 0 else (c.x, c.z) if ax == 1 else (c.x, c.y))
    me.materials.append(mat)
    if bevel:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 2; md.limit_method = 'ANGLE'
    return o

def box(name, x0, x1, y0, y1, z0, z1, mat, M=None, bevel=.006):
    V = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return mesh(name, V, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], mat, M=M, bevel=bevel)

def tube(name, pts, r, mat, taper=1.0, res=8):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res//2; c.use_fill_caps = True
    s = c.splines.new('POLY'); s.points.add(len(pts)-1)
    for i, p in enumerate(pts): s.points[i].co = (*p, 1); s.points[i].radius = 1+(taper-1)*i/(len(pts)-1)
    s.use_smooth = True; o = bpy.data.objects.new(name, c); c.materials.append(mat); bpy.context.scene.collection.objects.link(o); return o

def wire(a, b, sag, r, mat):
    a, b = Vector(a), Vector(b); return tube('Wire', [a.lerp(b, t)-Vector((0, 0, 4*sag*t*(1-t))) for t in np.linspace(0, 1, 28)], r, mat, res=4)

def prop(asset, names, loc, rz=0, s=1.0):
    """Instance scanned objects by name; 'loc' is where their common base centre goes."""
    key = (asset, tuple(names))
    if key not in _props:
        with bpy.data.libraries.load(os.path.join(A, asset, asset+'.blend')) as (src, dst): dst.objects = [n for n in src.objects if n in names]
        c = bpy.data.collections.new('P_'+asset); obs = list(dst.objects)
        for o in obs: c.objects.link(o)
        for o in obs:
            if o.parent and o.parent not in obs: w = o.matrix_world.copy(); o.parent = None; o.matrix_world = w
        h = bpy.data.collections.new('lib'); bpy.context.scene.collection.children.link(h); h.objects.link  # evaluated once for bounds
        h.children.link(c); bpy.context.view_layer.update()
        P = [o.matrix_world @ Vector(v) for o in obs if o.type == 'MESH' for v in o.bound_box]
        c.instance_offset = ((min(p.x for p in P)+max(p.x for p in P))/2, (min(p.y for p in P)+max(p.y for p in P))/2, min(p.z for p in P))
        bpy.context.scene.collection.children.unlink(h); _props[key] = c
    e = bpy.data.objects.new('I_'+asset, None); e.instance_type = 'COLLECTION'; e.instance_collection = _props[key]
    e.location = loc; e.rotation_euler[2] = rz; e.scale = (s,)*3; e.empty_display_size = .1; bpy.context.scene.collection.objects.link(e); return e

def kawara(name, M, width, length, pitch, mat, seed=0):
    """Pantile roof slope with a real S-profile and overlapping courses. Local: x along eave, y up-slope."""
    r = random.Random(seed); tw, tl, sub = .265, .235, 9; nc = int(length/tl); nx = int(width/tw)
    V, F, U = [], [], []; prof = [(.030*math.cos(2*math.pi*(k/(sub-1))) if k < sub*.62 else .030*math.cos(2*math.pi*(k/(sub-1)))*1.15) for k in range(sub)]
    cs, sn = math.cos(pitch), math.sin(pitch)
    for j in range(nc):
        for i in range(nx):
            dz = r.uniform(-.004, .004); dy = r.uniform(-.006, .006); tilt = r.uniform(-.004, .004); b0 = len(V); uo, vo = r.random()*3, r.random()*3
            for (yy, zz) in ((j*tl+dy-.012, .046), (j*tl+dy-.012, .022), (j*tl+dy, .050), (j*tl+dy+tl+.03, .020)):
                for k in range(sub):
                    x = -width/2+(i+k/(sub-1))*tw; z = zz+prof[k]+dz+tilt*k/sub
                    if (yy, zz)[1] == .022: z -= .0
                    V.append((x, yy*cs-z*sn, yy*sn+z*cs)); U.append((uo+x, vo+yy))
            for row in ((1, 0), (0, 2), (2, 3)):
                for k in range(sub-1): F.append((b0+row[0]*sub+k, b0+row[0]*sub+k+1, b0+row[1]*sub+k+1, b0+row[1]*sub+k))
    return mesh(name, V, F, mat, uvs=U, smooth=True, M=M)
