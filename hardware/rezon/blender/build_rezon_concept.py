"""Rezon rev B: concept visualisation in Blender 5.1.

CONCEPT ONLY. The case, cables, charger and wall outlet are an industrial-design concept made to show
what goes where. They are not a manufacturable, toleranced or tested design. The board and every part
on it come from KiCad (board.glb, exported by kicad-cli from hardware/rezon/kicad/rezon.kicad_pcb).

Run:  blender --background --factory-startup --python build_rezon_concept.py -- rezon_parts.json OUT_DIR [--no-render] [--video]
Timeline: 1-90 explode (10 assembled, 60 exploded, 90 assembled again); 100-470 story animation (idle, fall alarm,
"I'm OK" press, cutaway of the press), seen through "Cam story" (timeline markers switch the camera).
Frame: millimetres in the helpers; origin = board centre; +X right; +Y toward the antenna (same frame as
the technical PDF); board bottom at z = 0, top at z = 1.6. Blender units are metres (real size).
"""
import bpy, bmesh, json, math, os, sys, traceback
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ARGS = sys.argv[sys.argv.index('--') + 1:]
DATA = json.load(open(ARGS[0], encoding='utf-8'))
OUT = ARGS[1]
RENDER = '--no-render' not in ARGS
ONLY = [a.split('=', 1)[1] for a in ARGS if a.startswith('--only=')]
VIDEO = '--video' in ARGS                      # also render the story animation to renders/rezon-story-*.mp4
VIDEO_PCT = float(next((a.split('=')[1] for a in ARGS if a.startswith('--video-pct=')), '66.67'))
VIDEO_SAMPLES = int(next((a.split('=')[1] for a in ARGS if a.startswith('--video-samples=')), '16'))
MM = 0.001
F_A, F_B = 10, 60          # assembled / exploded keyframes
AZ, EL = -28.0, 22.0       # camera direction for the labelled views

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'MILLIMETERS'
scene.frame_start, scene.frame_end = 1, 80
scene['cutaway'] = 1

def V(x, y, z): return Vector((x, y, z))

# ---------------------------------------------------------------- collections
def new_coll(name):
    c = bpy.data.collections.new(name); scene.collection.children.link(c); return c
C = {k: new_coll(v) for k, v in [
    ('pcb', 'PCB rev B (KiCad)'), ('case', 'Case (concept)'), ('geo', 'Geophone SM-24'), ('cab', 'Cables and plugs'),
    ('env', 'Floor, wall, charger'), ('lab', 'Labels: assembly'), ('ltop', 'Labels: PCB top'),
    ('lbot', 'Labels: PCB bottom'), ('cam', 'Cameras and lights'), ('btop', 'Backdrop: top view'),
    ('bbot', 'Backdrop: bottom view'), ('util', 'Helpers')]}

# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.5, metal=0.0, **inp):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1.0)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, val in inp.items():
        b.inputs[k].default_value = (*val, 1.0) if isinstance(val, tuple) else val
    m.diffuse_color = (*color, 1.0)
    return m

def add_noise_bump(m, scale, strength, dist=0.00004, stretch=None):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8.0
    src = tc.outputs['Object']
    if stretch:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
        nt.links.new(src, mp.inputs['Vector']); src = mp.outputs['Vector']
    nt.links.new(src, nz.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = dist
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])

def emit(name, color, strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission')
    e.inputs['Color'].default_value = (*color, 1.0); e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0]); m.diffuse_color = (*color, 1.0)
    return m

GRAPH = mat('Graphite PC-ABS, matte', (0.036, 0.038, 0.041), 0.62); add_noise_bump(GRAPH, 2600, 0.22)
ACC = mat('Accent: copper-tone plastic (no metal near the antenna)', (0.60, 0.25, 0.12), 0.40,
          **{'Coat Weight': 0.35, 'Coat Roughness': 0.25})
PIPE = mat('Light pipe: frosted PC', (0.86, 0.93, 1.0), 0.5,
           **{'Transmission Weight': 0.55, 'Emission Color': (0.30, 0.72, 1.0), 'Emission Strength': 3.0})
ALU = mat('Geophone can: brushed aluminium', (0.80, 0.81, 0.83), 0.30, 1.0, **{'Anisotropic': 0.6})
add_noise_bump(ALU, 3000, 0.08, stretch=(1.0, 1.0, 0.02))
BLACKP = mat('Geophone top: black insulator', (0.02, 0.02, 0.022), 0.55)
GOLD = mat('Terminal: gold plated', (1.0, 0.76, 0.36), 0.25, 1.0)
SOLDER = mat('Solder', (0.78, 0.78, 0.80), 0.22, 1.0)
STEEL = mat('Stainless steel', (0.74, 0.74, 0.76), 0.18, 1.0)
NYLON = mat('JST GH housing: natural nylon', (0.90, 0.88, 0.81), 0.45, **{'Subsurface Weight': 0.25})
RED = mat('Wire: red, GEO_P', (0.62, 0.02, 0.02), 0.35)
BLK = mat('Wire: black, GND', (0.015, 0.015, 0.015), 0.35)
RUBBER = mat('Cable: graphite TPE', (0.030, 0.032, 0.035), 0.55); add_noise_bump(RUBBER, 1500, 0.12)
NICKEL = mat('USB-C shell: nickel', (0.72, 0.72, 0.70), 0.2, 1.0)
WHITEP = mat('Outlet: white plastic', (0.86, 0.86, 0.84), 0.35)
WALLM = mat('Wall: white paint', (0.80, 0.79, 0.76), 0.85)
DARK = mat('Port recess', (0.01, 0.01, 0.01), 0.6)
BACK = emit('Backdrop: neutral grey (self-lit, no shadows)', (0.42, 0.43, 0.45), 1.0)
LTXT = emit('Label text', (1.0, 1.0, 1.0), 1.0)
LPLATE = emit('Label plate', (0.022, 0.024, 0.028), 1.0)
LLEAD = emit('Label leader', (1.0, 0.42, 0.12), 1.3)

def wood():
    m = bpy.data.materials.new('Floor: oak planks'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.37
    br.inputs['Scale'].default_value = 1.0; br.inputs['Mortar Size'].default_value = 0.0012
    br.inputs['Brick Width'].default_value = 0.9; br.inputs['Row Height'].default_value = 0.14
    br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (0.80, 0.78, 0.76, 1)
    br.inputs['Mortar'].default_value = (0.18, 0.16, 0.14, 1)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.0, 90.0, 2.0)
    wv = nt.nodes.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 6.0
    wv.inputs['Detail'].default_value = 8; wv.inputs['Distortion'].default_value = 1.5
    nt.links.new(tc.outputs['Object'], br.inputs['Vector']); nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (0.30, 0.18, 0.09, 1); cr.color_ramp.elements[1].color = (0.55, 0.38, 0.22, 1)
    cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[1].position = 0.65
    nt.links.new(wv.outputs['Fac'], cr.inputs['Fac'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    mx.inputs[0].default_value = 1.0
    nt.links.new(cr.outputs['Color'], mx.inputs[6]); nt.links.new(br.outputs['Color'], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.42
    return m
WOOD = wood()

# ---------------------------------------------------------------- geometry helpers (mm in, metres out)
def obj_from_bm(name, bm, coll, m=None, smooth=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    if m: me.materials.append(m)
    if smooth is not None:
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth))
    return ob

def arc(cr, cz, rad, a0, a1, n=8):
    return [(cr + rad * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cz + rad * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]

def revolve(name, prof, coll, m, cx=0.0, cy=0.0, seg=128, smooth=35):
    bm = bmesh.new()
    vs = [bm.verts.new((r * MM, 0.0, z * MM)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=seg, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    ob = obj_from_bm(name, bm, coll, m, smooth)
    ob.location = (cx * MM, cy * MM, 0.0)
    return ob

def box(name, coll, m, c, s, rotz=0.0, bevel=0.0, seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(s) * MM, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.verts) + list(bm.edges), offset=bevel * MM, offset_type='OFFSET',
                        segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
    ob = obj_from_bm(name, bm, coll, m, 40 if bevel > 0 else None)
    ob.location = Vector(c) * MM; ob.rotation_euler = (0, 0, math.radians(rotz))
    return ob

def sphere(name, coll, m, c, r, sz=1.0):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r * MM)
    for v in bm.verts: v.co.z *= sz
    ob = obj_from_bm(name, bm, coll, m, 80); ob.location = Vector(c) * MM
    return ob

def stadium(w, h, n=10):
    r = h / 2; pts = []
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n; pts.append((w / 2 - r + r * math.cos(a), r * math.sin(a)))
    for i in range(n + 1):
        a = math.pi / 2 + math.pi * i / n; pts.append((-(w / 2 - r) + r * math.cos(a), r * math.sin(a)))
    return pts

def rrect(w, h, r, n=6):
    pts = []
    for cx, cz, a0 in [(w / 2 - r, h / 2 - r, 0), (-(w / 2 - r), h / 2 - r, 90), (-(w / 2 - r), -(h / 2 - r), 180), (w / 2 - r, -(h / 2 - r), 270)]:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts

def prism_bm(bm, outline, y0, y1):
    n = len(outline)
    lo = [bm.verts.new((x * MM, y0 * MM, z * MM)) for x, z in outline]
    hi = [bm.verts.new((x * MM, y1 * MM, z * MM)) for x, z in outline]
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(lo[::-1]); bm.faces.new(hi)

def ring_prism_bm(bm, outer, inner, y0, y1):
    n = len(outer)
    oL = [bm.verts.new((x * MM, y0 * MM, z * MM)) for x, z in outer]
    oH = [bm.verts.new((x * MM, y1 * MM, z * MM)) for x, z in outer]
    iL = [bm.verts.new((x * MM, y0 * MM, z * MM)) for x, z in inner]
    iH = [bm.verts.new((x * MM, y1 * MM, z * MM)) for x, z in inner]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((oL[i], oL[j], oH[j], oH[i])); bm.faces.new((iL[j], iL[i], iH[i], iH[j]))
        bm.faces.new((oL[j], oL[i], iL[i], iL[j])); bm.faces.new((oH[i], oH[j], iH[j], iH[i]))

def catmull(ctrl, per=16):
    P = [Vector(c) for c in ctrl]
    P = [P[0] + (P[0] - P[1])] + P + [P[-1] + (P[-1] - P[-2])]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(per):
            t = j / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2].copy())
    return out

def resample(pts, n):
    L = [0.0]
    for i in range(1, len(pts)): L.append(L[-1] + (pts[i] - pts[i - 1]).length)
    out = []; j = 0
    for k in range(n):
        s = L[-1] * k / (n - 1)
        while j < len(L) - 2 and L[j + 1] < s: j += 1
        seg = L[j + 1] - L[j]; t = 0 if seg == 0 else (s - L[j]) / seg
        out.append(pts[j].lerp(pts[j + 1], t))
    return out, L[-1]

def frames(pts):
    n = len(pts)
    T = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    N = [(ref - T[0] * ref.dot(T[0])).normalized()]
    for i in range(1, n):
        Np = N[-1] - T[i] * N[-1].dot(T[i])
        N.append(Np.normalized() if Np.length > 1e-9 else N[-1])
    return T, N, [T[i].cross(N[i]) for i in range(n)]

def tube_geom(pts, radius, seg):
    T, N, B = frames(pts); n = len(pts); verts = []; faces = []
    rad = radius if isinstance(radius, list) else [radius] * n
    for i in range(n):
        for k in range(seg):
            a = 2 * math.pi * k / seg
            verts.append(pts[i] + (N[i] * math.cos(a) + B[i] * math.sin(a)) * rad[i])
    for i in range(n - 1):
        for k in range(seg):
            a = i * seg + k; b = i * seg + (k + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    faces.append(tuple(range(seg))[::-1]); faces.append(tuple(range((n - 1) * seg, n * seg)))
    return verts, faces

def tube_obj(name, coll, m, ptsA, radA, ptsB=None, radB=None, seg=12):
    vA, f = tube_geom(ptsA, radA, seg)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p * MM) for p in vA], [], f); me.update()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(60))
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); me.materials.append(m)
    if ptsB is not None:
        vB, _ = tube_geom(ptsB, radB if radB is not None else radA, seg)
        ob.shape_key_add(name='Basis'); k = ob.shape_key_add(name='Exploded', from_mix=False)
        for i, p in enumerate(vB): k.data[i].co = p * MM
        k.value = 0.0; k.keyframe_insert('value', frame=F_A)
        k.value = 1.0; k.keyframe_insert('value', frame=F_B); k.value = 0.0
    return ob

def smoothstep(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

def look_at(ob, target):
    ob.rotation_euler = (target - ob.location).to_track_quat('-Z', 'Y').to_euler()

# ---------------------------------------------------------------- the board from KiCad
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=os.path.join(OUT, 'board.glb'))
imported = [o for o in bpy.data.objects if o not in before]
for o in imported:
    for c in list(o.users_collection): c.objects.unlink(o)
    C['pcb'].objects.link(o)
G = {}
OFF = {'cap': (0, 0, 62), 'lid': (0, 0, 44), 'pipe': (0, 0, 28), 'accent': (0, 0, 14), 'pcb': (0, 0, 0),
       'gh': (8, 0, 0), 'usb': (0, -16, 0), 'geo': (0, 0, -32), 'base': (0, 0, -80), 'feet': (0, 0, -94)}
for k in OFF:
    e = bpy.data.objects.new('Group ' + k, None); e.empty_display_size = 0.004; C['util'].objects.link(e); G[k] = e
def put(ob, g): ob.parent = G[g]; return ob
for o in imported:
    if o.parent is None:
        o.location = o.location + Vector((-0.1, 0.1, 0.0)); put(o, 'pcb')
bpy.context.view_layer.update()
for m in bpy.data.materials:
    if m.name.startswith('mat_') and m.use_nodes:
        b = m.node_tree.nodes.get('Principled BSDF')
        if b:
            print('GLBMAT', m.name, tuple(round(x, 3) for x in b.inputs['Base Color'].default_value),
                  'metal', round(b.inputs['Metallic'].default_value, 2), 'rough', round(b.inputs['Roughness'].default_value, 2),
                  'alpha', round(b.inputs['Alpha'].default_value, 2))

# KiCad exports every part material as metallic 1 / roughness 1: make plastics plastic and metals shiny
for m in bpy.data.materials:
    if not (m.name.startswith('mat_') and m.use_nodes): continue
    b = m.node_tree.nodes.get('Principled BSDF')
    if b is None: continue
    r, g, bl_, _ = b.inputs['Base Color'].default_value
    idx = int(m.name.split('_')[1])
    if idx >= 20: continue                                  # board layers are already right
    bright = max(r, g, bl_); sat = bright - min(r, g, bl_)
    if idx in (8, 18) or bright < 0.3 or (sat > 0.05 and bright < 0.5):
        b.inputs['Metallic'].default_value = 0.0; b.inputs['Roughness'].default_value = 0.45 if bright < 0.3 else 0.35
    else:
        b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.3

def ref_bbox(ref):
    ob = bpy.data.objects.get(ref)
    if ob is None: return None
    pts = []
    for d in [ob] + list(ob.children_recursive):
        if d.type == 'MESH':
            pts += [d.matrix_world @ Vector(c) for c in d.bound_box]
    if not pts: return None
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))) / MM
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))) / MM
    return lo, hi

j1lo, j1hi = ref_bbox('J1'); j2lo, j2hi = ref_bbox('J2')
print('J1 bbox mm', tuple(round(x, 2) for x in j1lo), tuple(round(x, 2) for x in j1hi))
print('J2 bbox mm', tuple(round(x, 2) for x in j2lo), tuple(round(x, 2) for x in j2hi))
XU = (j1lo.x + j1hi.x) / 2; MOUTH = j1lo.y; ZU = j1hi.z - 1.6
print('USB plug axis: x %.2f  mouth y %.2f  z %.2f' % (XU, MOUTH, ZU))

# ---------------------------------------------------------------- case (concept)
FOOT_R, FOOT_SZ = 3.2, 0.55
FLOOR = -46.0 - FOOT_R * FOOT_SZ
base = put(revolve('Base (graphite)', [(0, -46)] + arc(24.5, -43.5, 2.5, -90, 0) + [(27, -2.6), (25.2, -2.6)]
                   + arc(24.2, -42, 1.0, 0, -90) + [(0, -43)], C['case'], GRAPH), 'base')
lid = put(revolve('Lid (graphite)', [(25.2, -1.4), (27, -1.4)] + arc(24, 8, 3, 0, 90, 12) + [(17.1, 11), (17.1, 9.2)]
                  + arc(23.7, 7.7, 1.5, 90, 0), C['case'], GRAPH), 'lid')
pipe = put(revolve('Light pipe (frosted)', [(14.3, 2.6), (17.0, 2.6), (17.0, 10.8), (16.8, 11.0), (14.5, 11.0), (14.3, 10.8)],
                   C['case'], PIPE), 'pipe')
cap = put(revolve('Press cap (graphite)', [(0, 9.6), (14.05, 9.6), (14.05, 10.6)] + arc(13.65, 10.6, 0.4, 0, 90)
                  + [(9, 10.9), (4, 10.82), (0, 10.8)], C['case'], GRAPH), 'cap')
plunger = put(revolve('Plunger to SW1', [(0, 3.3), (1.0, 3.3), (1.0, 9.6), (0, 9.6)], C['case'], GRAPH, 10.6, 2.0, 32), 'cap')
accent = put(revolve('Accent trim ring', [(25.3, -2.6), (27.1, -2.6), (27.2, -2.4), (27.2, -1.6), (27.1, -1.4), (25.3, -1.4)],
                     C['case'], ACC), 'accent')
cup = put(revolve('Geophone cup', [(12.95, -43), (14.6, -43), (14.6, -34.5), (14.2, -34.0), (12.95, -34.0)], C['case'], GRAPH, 0, -3.5), 'base')
pad = put(revolve('Coupling pad', [(0, -43), (12.4, -43), (12.4, -41.1), (0, -41.1)], C['case'], GRAPH, 0, -3.5), 'base')

# USB tunnel through the lid wall, with an accent liner
tcut = box('tmp tunnel', C['util'], None, (XU, -26, ZU), (12.8, 8, 7.0), bevel=2.4, seg=4)
md = lid.modifiers.new('tunnel', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = tcut; md.solver = 'EXACT'
bpy.context.view_layer.update()
ev = lid.evaluated_get(bpy.context.evaluated_depsgraph_get()); me_new = bpy.data.meshes.new_from_object(ev)
lid.modifiers.remove(md); old = lid.data; lid.data = me_new; bpy.data.meshes.remove(old); bpy.data.objects.remove(tcut)
bm = bmesh.new(); ring_prism_bm(bm, rrect(12.8, 7.0, 2.4), rrect(11.6, 5.8, 1.8), -27.15, -24.0)
liner = put(obj_from_bm('USB port liner (accent)', bm, C['case'], ACC, 40), 'lid'); liner.location = (XU * MM, 0, ZU * MM)

# lid clamp tabs (two-step, they clear the light pipe and the LEDs)
for a in (195, 345):
    r0 = 16.3
    put(box('Lid clamp tab %d' % a, C['case'], GRAPH, (math.cos(math.radians(a)) * (r0 + 25.4) / 2, math.sin(math.radians(a)) * (r0 + 25.4) / 2, 2.075),
            (25.4 - r0, 2.0, 0.85), a, 0.2), 'lid')
    put(box('Lid clamp rib %d' % a, C['case'], GRAPH, (math.cos(math.radians(a)) * (17.2 + 25.4) / 2, math.sin(math.radians(a)) * (17.2 + 25.4) / 2, 5.85),
            (25.4 - 17.2, 2.0, 6.7), a, 0.2), 'lid')

# base ledges: three angles chosen where no bottom-side pad sits near the board edge
def ledge_clear(a):
    d = V(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
    best = 99.0
    for x, y, r in DATA['pads_bottom']:
        p = V(x, y, 0); t = max(15.9, min(17.25, p.dot(d))); q = d * t
        best = min(best, (p - q).length - r - 1.2)
    return best
cands = [a for a in range(0, 360, 5) if not (35 <= a <= 145) and not (a >= 310 or a <= 20)]
best = None
for i, a in enumerate(cands):
    for b_ in cands[i + 1:]:
        for c_ in cands:
            if c_ <= b_: continue
            gaps = sorted([(b_ - a) % 360, (c_ - b_) % 360, (a - c_) % 360])
            if gaps[0] < 70: continue
            sc = min(ledge_clear(a), ledge_clear(b_), ledge_clear(c_))
            if best is None or sc > best[0]: best = (sc, (a, b_, c_))
LEDGES = best[1]
print('ledge angles', LEDGES, 'clearance mm %.2f' % best[0])
for a in LEDGES:
    put(box('Board ledge %d' % a, C['case'], GRAPH, (math.cos(math.radians(a)) * (15.9 + 25.4) / 2, math.sin(math.radians(a)) * (15.9 + 25.4) / 2, -4.0),
            (25.4 - 15.9, 2.4, 8.0), a, 0.2), 'base')

FEET = (90, 210, 330)
for a in FEET:
    put(sphere('Steel foot %d' % a, C['case'], STEEL, (20 * math.cos(math.radians(a)), 20 * math.sin(math.radians(a)), -46.0), FOOT_R, FOOT_SZ), 'feet')

# ---------------------------------------------------------------- SM-24 geophone (MK1)
GX, GY = 0.0, -3.5
GTOP = -9.1
put(revolve('SM-24 can', [(0, GTOP - 32)] + arc(11.9, GTOP - 31.2, 0.8, -90, 0) + [(12.7, GTOP - 0.8)] + arc(11.9, GTOP - 0.8, 0.8, 0, 90) + [(0, GTOP)],
            C['geo'], ALU, GX, GY), 'geo')
put(revolve('SM-24 top insulator', [(0, GTOP - 0.02), (10.5, GTOP - 0.02), (10.5, GTOP + 0.4), (0, GTOP + 0.4)], C['geo'], BLACKP, GX, GY, 64), 'geo')
PIN_TOP = GTOP + 2.5
PINS = {'GEO_P': V(GX + 4, GY, PIN_TOP), 'GND': V(GX - 4, GY, PIN_TOP)}
for k, p in PINS.items():
    put(revolve('SM-24 terminal ' + ('a' if k == 'GEO_P' else 'b'), [(0, GTOP + 0.4), (0.8, GTOP + 0.4), (0.8, PIN_TOP - 0.4)] + arc(0.4, PIN_TOP - 0.4, 0.4, 0, 90) + [(0, PIN_TOP)],
                C['geo'], GOLD, p.x, p.y, 24), 'geo')
    put(sphere('Solder joint ' + k, C['geo'], SOLDER, (p.x, p.y, PIN_TOP - 0.3), 1.05, 0.8), 'geo')

# ---------------------------------------------------------------- JST GH plug and the twisted pair
GHX0 = j2hi.x - 3.0; GHX1 = j2hi.x + 3.0; GHZ = (j2lo.z + j2hi.z) / 2; GHY = (j2lo.y + j2hi.y) / 2
put(box('JST GH plug', C['cab'], NYLON, ((GHX0 + GHX1) / 2, GHY, GHZ), (GHX1 - GHX0, 4.0, 3.0), 0, 0.25), 'gh')
put(box('JST GH plug latch', C['cab'], NYLON, ((GHX0 + GHX1) / 2 + 0.6, GHY, GHZ - 1.75), (3.6, 1.6, 0.6), 0, 0.15), 'gh')
pin_y = {p['net']: p['y'] for p in DATA['j2_pins']}
start = V(GHX1 - 1.0, GHY, GHZ)
trunk_ctrl = [start, start + V(2.5, 0, 0), V(GHX1 + 3.8, GHY - 0.8, GHZ - 2.2), V(GHX1 + 3.4, GHY - 2.2, -6.4), V(14.0, -6.3, -7.7), V(8.5, -6.2, -7.7)]
trunk, L = resample(catmull(trunk_ctrl, 24), 140)
T, N, B = frames(trunk)
up = V(0, 1, 0)
phi0 = math.atan2(B[0].dot(up), N[0].dot(up))
RTW = abs(pin_y['GEO_P'] - pin_y['GND']) / 2
turns = L / 7.0
strands = {'GEO_P': [], 'GND': []}
for i, c in enumerate(trunk):
    ph = phi0 + 2 * math.pi * turns * i / (len(trunk) - 1)
    o = (N[i] * math.cos(ph) + B[i] * math.sin(ph)) * RTW
    strands['GEO_P'].append(c + o); strands['GND'].append(c - o)
branch_ctrl = {'GEO_P': [V(6.5, -4.8, -7.3), V(4.6, -3.6, -6.0), PINS['GEO_P'] + V(0, 0, 0.2)],
               'GND': [V(1.0, -7.4, -7.7), V(-3.0, -5.6, -7.2), V(-4.4, -3.7, -6.0), PINS['GND'] + V(0, 0, 0.2)]}
plugoff = Vector(OFF['gh']); geooff = Vector(OFF['geo'])
for net, m in (('GEO_P', RED), ('GND', BLK)):
    s = strands[net]
    br_, _ = resample(catmull([s[-3], s[-1]] + branch_ctrl[net], 20), 60)
    full = s + br_[1:]
    n = len(full)
    fullB = [p + plugoff * (1 - smoothstep((i / (n - 1) - 0.15) / 0.7)) + geooff * smoothstep((i / (n - 1) - 0.15) / 0.7) for i, p in enumerate(full)]
    tube_obj('Wire %s (%s)' % (net, 'red' if net == 'GEO_P' else 'black'), C['cab'], m, full, 0.40, fullB, 0.40, 10)

# ---------------------------------------------------------------- USB-C plugs, cable, charger, outlet
def usbc_plug(name, coll, origin, rotz):
    parts = []
    bm = bmesh.new(); prism_bm(bm, stadium(8.25, 2.4), 0.0, 6.6); parts.append(obj_from_bm(name + ' shell', bm, coll, NICKEL, 40))
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=V(11.0, 14.2, 5.4) * MM, verts=bm.verts)
    bmesh.ops.translate(bm, vec=V(0, -7.4, 0) * MM, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.verts) + list(bm.edges), offset=1.6 * MM, offset_type='OFFSET', segments=4, profile=0.5, affect='EDGES', clamp_overlap=True)
    parts.append(obj_from_bm(name + ' overmold', bm, coll, RUBBER, 40))
    relief = [V(0, -14.3 - 7.2 * i / 10, 0) for i in range(11)]
    v, f = tube_geom(relief, [2.5 - 0.6 * i / 10 for i in range(11)], 20)
    me = bpy.data.meshes.new(name + ' strain relief'); me.from_pydata([tuple(p * MM) for p in v], [], f); me.update(); me.shade_smooth()
    ob = bpy.data.objects.new(name + ' strain relief', me); coll.objects.link(ob); me.materials.append(RUBBER); parts.append(ob)
    v, f = tube_geom([V(0, -14.0, 0), V(0, -14.8, 0)], 2.65, 24)
    me = bpy.data.meshes.new(name + ' accent band'); me.from_pydata([tuple(p * MM) for p in v], [], f); me.update(); me.shade_smooth()
    ob = bpy.data.objects.new(name + ' accent band', me); coll.objects.link(ob); me.materials.append(ACC); parts.append(ob)
    root = bpy.data.objects.new(name, None); root.empty_display_size = 0.003; coll.objects.link(root)
    root.location = origin * MM; root.rotation_euler = (0, 0, math.radians(rotz))
    for p in parts: p.parent = root
    return root
plug1 = put(usbc_plug('USB-C plug (device end)', C['cab'], V(XU, MOUTH, ZU), 0), 'usb')

CHX, CHY, CHZ = -95.0, -120.0, FLOOR + 35.0
plug2 = usbc_plug('USB-C plug (charger end)', C['cab'], V(CHX + 14, CHY, CHZ), 90)
E = V(XU, MOUTH - 21.5, ZU)
cab_ctrl = [E, E + V(0, -5, 0), V(XU, MOUTH - 31, ZU - 6), V(XU + 1, MOUTH - 36, -25), V(XU + 2, MOUTH - 40, FLOOR + 6),
            V(XU + 1, MOUTH - 46, FLOOR + 1.75), V(-6, -80, FLOOR + 1.75), V(-22, -100, FLOOR + 1.75), V(-36, -114, FLOOR + 1.75),
            V(-44, -119, FLOOR + 6), V(-50, -120, FLOOR + 20), V(-55, -120, FLOOR + 33.5), V(CHX + 14 + 21.5, CHY, CHZ)]
cab, Lc = resample(catmull(cab_ctrl, 24), 320)
usboff = Vector(OFF['usb'])
cabB = [p + usboff * (1 - smoothstep((Lc * i / (len(cab) - 1) - 6) / 50)) for i, p in enumerate(cab)]
tube_obj('USB-C cable', C['cab'], RUBBER, cab, 1.75, cabB, 1.75, 16)
print('USB cable length mm %.0f' % Lc)

box('Charger 5 V USB-C (concept)', C['env'], GRAPH, (CHX, CHY, CHZ), (28, 40, 40), 0, 4.0, 5)
box('Charger port', C['env'], DARK, (CHX + 14.05, CHY, CHZ), (0.4, 9.0, 3.4), 0, 0.0)
for dy in (-9.5, 9.5):
    ob = revolve('Charger prong', [(0, 0), (2.4, 0), (2.4, 19)] + arc(1.9, 19, 0.5, 0, 90) + [(0, 19.5)], C['env'], STEEL, 0, 0, 32)
    ob.rotation_euler = (0, -math.pi / 2, 0); ob.location = V(CHX - 14, CHY + dy, CHZ) * MM
box('Wall outlet plate', C['env'], WHITEP, (CHX - 18, CHY, CHZ), (8, 72, 72), 0, 3.0, 4)
box('Wall', C['env'], WALLM, (CHX - 22.5, CHY + 300, FLOOR + 400), (1, 2000, 800), 0)
fl = box('Floor', C['env'], WOOD, (0, 0, FLOOR - 5), (2000, 2000, 10), 0)

# ---------------------------------------------------------------- cutaway (scene property "cutaway": 1 = cut, 0 = closed)
n_cut = V(math.cos(math.radians(AZ)), math.sin(math.radians(AZ)), 0)
t_right = V(-n_cut.y, n_cut.x, 0)
cutter = box('Cutaway cutter', C['util'], None, tuple(n_cut * 80 + V(0, 0, -20)), (160, 400, 300), AZ)
cutter.display_type = 'WIRE'; cutter.hide_render = True
def add_cut(ob):
    md = ob.modifiers.new('Cutaway', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cutter; md.solver = 'EXACT'
    for prop in ('show_viewport', 'show_render'):
        fc = md.driver_add(prop); dr = fc.driver; dr.type = 'AVERAGE'
        v = dr.variables.new(); v.name = 'c'; v.type = 'SINGLE_PROP'
        v.targets[0].id_type = 'SCENE'; v.targets[0].id = scene; v.targets[0].data_path = '["cutaway"]'
for ob in C['case'].objects:
    if ob.type == 'MESH' and not ob.name.startswith(('Plunger', 'Steel foot')):
        add_cut(ob)

# ---------------------------------------------------------------- cameras and lights
def camera(name, target, az, el, dist, focal=50.0, res=(1800, 1100)):
    cd = bpy.data.cameras.new(name); cd.lens = focal; cd.clip_start = 0.002; cd.clip_end = 20; cd.sensor_width = 36
    ob = bpy.data.objects.new(name, cd); C['cam'].objects.link(ob)
    d = V(math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el)))
    ob.location = (Vector(target) + d * dist) * MM; look_at(ob, Vector(target) * MM)
    ob['res'] = res
    return ob
CAM_CUT = camera('Cam cutaway (frame 10)', (0, 0, -17), AZ, EL, 235, 50, (1800, 1100))
CAM_EXP = camera('Cam exploded (frame 60)', (0, 0, -32), AZ, 16, 372, 50, (1700, 2000))
CAM_HERO = camera('Cam hero', (0, -6, -22), -42, 20, 330, 85, (1800, 1200))
CAM_CTX = camera('Cam context', (-45, -62, -22), -32, 27, 470, 40, (1800, 1100))
CAM_HERO.data.dof.use_dof = True; CAM_HERO.data.dof.aperture_fstop = 11; CAM_HERO.data.dof.focus_distance = 0.33

def area(name, loc, target, size, power, coll):
    ld = bpy.data.lights.new(name, 'AREA'); ld.size = size; ld.energy = power
    ob = bpy.data.objects.new(name, ld); coll.objects.link(ob); ob.location = Vector(loc); look_at(ob, Vector(target))
    return ob
area('Key light', (0.25, -0.32, 0.42), V(0, 0, -0.02), 0.30, 9, C['cam'])
area('Fill light', (-0.40, -0.10, 0.20), V(0, 0, -0.02), 0.50, 3, C['cam'])
area('Rim light', (-0.05, 0.40, 0.30), V(0, 0, -0.01), 0.25, 7, C['cam'])

world = bpy.data.worlds.new('Studio'); scene.world = world; world.use_nodes = True
wn = world.node_tree; wn.nodes.clear()
wo = wn.nodes.new('ShaderNodeOutputWorld'); env = wn.nodes.new('ShaderNodeTexEnvironment')
HDRI = os.path.join(os.path.dirname(bpy.app.binary_path), '%d.%d' % bpy.app.version[:2], 'datafiles', 'studiolights', 'world', 'studio.exr')
env.image = bpy.data.images.load(HDRI)
bg1 = wn.nodes.new('ShaderNodeBackground'); bg1.inputs['Strength'].default_value = 0.35
bg2 = wn.nodes.new('ShaderNodeBackground'); bg2.inputs['Color'].default_value = (0.62, 0.63, 0.65, 1); bg2.inputs['Strength'].default_value = 1.0
lp = wn.nodes.new('ShaderNodeLightPath'); mx = wn.nodes.new('ShaderNodeMixShader')
wn.links.new(env.outputs['Color'], bg1.inputs['Color'])
wn.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); wn.links.new(bg1.outputs[0], mx.inputs[1]); wn.links.new(bg2.outputs[0], mx.inputs[2])
wn.links.new(mx.outputs[0], wo.inputs['Surface'])

# ---------------------------------------------------------------- labels
FONT = bpy.data.fonts.load(DATA['font']); FONTB = bpy.data.fonts.load(DATA['font_bold'])
def text_obj(name, body, coll, align, bold_chars=0):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.font = FONT; cu.font_bold = FONTB
    cu.size = 1.0 * MM; cu.align_x = align; cu.align_y = 'CENTER'
    for i in range(min(bold_chars, len(body))): cu.body_format[i].use_bold = True
    ob = bpy.data.objects.new(name, cu); coll.objects.link(ob); cu.materials.append(LTXT); no_rays(ob)
    return ob

def no_rays(ob):
    for a in ('visible_shadow', 'visible_glossy', 'visible_diffuse', 'visible_transmission'):
        if hasattr(ob, a): setattr(ob, a, False)
    return ob

def add_plate(tob, n_chars, align):
    bpy.context.view_layer.update()
    bb = [Vector(c) for c in tob.bound_box]
    x0 = min(c.x for c in bb); x1 = max(c.x for c in bb)
    if x1 - x0 < 1e-7:
        w = 0.56 * MM * n_chars; x0, x1 = (0, w) if align == 'LEFT' else (-w, 0)
    pad = 0.35 * MM
    y0, y1 = -0.62 * MM, 0.62 * MM
    me = bpy.data.meshes.new(tob.name + ' plate')
    z = -0.03 * MM
    me.from_pydata([(x0 - pad, y0, z), (x1 + pad, y0, z), (x1 + pad, y1, z), (x0 - pad, y1, z)], [], [(0, 1, 2, 3)])
    pl = bpy.data.objects.new(tob.name + ' plate', me); tob.users_collection[0].objects.link(pl)
    me.materials.append(LPLATE); pl.parent = tob; no_rays(pl)
    return pl

def spread(ys, s, lo=None, hi=None):
    out = list(ys)
    for _ in range(500):
        moved = False
        for i in range(1, len(out)):
            gap = out[i - 1] - out[i]
            if gap < s - 1e-9:
                d = (s - gap) / 2; out[i - 1] += d; out[i] -= d; moved = True
        if hi is not None and out and out[0] > hi:
            sh = out[0] - hi; out = [y - sh for y in out]; moved = True
        if lo is not None and out and out[-1] < lo:
            sh = lo - out[-1]; out = [y + sh for y in out]; moved = True
        if not moved: break
    return out

# flat labels for the PCB close-ups
def part_z(ref, side):
    bb = ref_bbox(ref)
    if bb is None: return 1.6 if side == 'top' else 0.0
    return bb[1].z if side == 'top' else bb[0].z

def pcb_labels(side):
    coll = C['ltop'] if side == 'top' else C['lbot']
    top = side == 'top'; zL = 7.0 if top else -7.0; sgn = 1 if top else -1
    items = [dict(p) for p in DATA['parts'] if p['side'] == side]
    for p in items: p['sx'] = p['x'] * sgn
    COLX = 20.0
    ys_all = []
    for right in (True, False):
        col = sorted([p for p in items if (p['sx'] >= 0) == right], key=lambda p: -p['y'])
        ys = spread([p['y'] for p in col], 1.75)
        for p, y in zip(col, ys):
            sx = COLX if right else -COLX
            xw = sx * sgn
            t = text_obj('Label %s' % p['ref'], p['text'], coll, 'LEFT' if right else 'RIGHT', len(p['ref']))
            t.location = V(xw, y, zL) * MM; t.scale = (1.15, 1.15, 1.15)
            if not top: t.rotation_euler = (0, math.pi, 0)
            add_plate(t, len(p['text']), 'LEFT' if right else 'RIGHT')
            zt = part_z(p['ref'], side)
            a = V(p['x'], p['y'], zt + 0.05 * sgn)
            dirw = (1 if right else -1) * sgn
            pts = [a, V(p['x'], p['y'], zL), V(xw - dirw * 2.2, y, zL), V(xw - dirw * 0.25, y, zL)]
            dense = []
            for i in range(len(pts) - 1):
                for k in range(4): dense.append(pts[i].lerp(pts[i + 1], k / 4))
            dense.append(pts[-1])
            ld = tube_obj('Leader %s' % p['ref'], coll, LLEAD, dense, 0.07, seg=6); no_rays(ld)
            dot = sphere('Dot %s' % p['ref'], coll, LLEAD, tuple(a), 0.32); no_rays(dot)
            ys_all.append(y)
    return min(ys_all), max(ys_all)
top_rng = pcb_labels('top'); bot_rng = pcb_labels('bottom')

def ortho_cam(name, side, rng):
    cd = bpy.data.cameras.new(name); cd.type = 'ORTHO'; cd.ortho_scale = 0.100; cd.clip_start = 0.001; cd.clip_end = 1.0
    ob = bpy.data.objects.new(name, cd); C['cam'].objects.link(ob)
    yc = (rng[0] + rng[1]) / 2
    if side == 'top': ob.location = V(0, yc, 150) * MM; ob.rotation_euler = (0, 0, 0)
    else: ob.location = V(0, yc, -150) * MM; ob.rotation_euler = (0, math.pi, 0)
    ob['res'] = (2400, 1600)
    return ob
CAM_TOP = ortho_cam('Cam PCB top (ortho)', 'top', top_rng)
CAM_BOT = ortho_cam('Cam PCB bottom (ortho, mirrored like KiCad bottom view)', 'bottom', bot_rng)
box('Backdrop top', C['btop'], BACK, (0, 0, -60), (400, 400, 1), 0)
area('Top view light', (0.05, -0.08, 0.35), V(0, 0, 0), 0.4, 4, C['btop'])
box('Backdrop bottom', C['bbot'], BACK, (0, 0, 60), (400, 400, 1), 0)
area('Bottom view light', (0.05, -0.08, -0.35), V(0, 0, 0), 0.4, 4, C['bbot'])

# assembly labels (billboards that face the camera, animated between the two states)
def on_cut(cx, cy, r, z, side):
    best = None
    for i in range(3600):
        t = 2 * math.pi * i / 3600; p = V(cx + r * math.cos(t), cy + r * math.sin(t), z)
        if (p.x * t_right.x + p.y * t_right.y) * side <= 0: continue
        d = abs(p.x * n_cut.x + p.y * n_cut.y)
        if best is None or d < best[0]: best = (d, p)
    return best[1]
def front_most(angles, r):
    return max(angles, key=lambda a: math.cos(math.radians(a)) * n_cut.x + math.sin(math.radians(a)) * n_cut.y)
def remain_most(angles):
    return min(angles, key=lambda a: abs(math.cos(math.radians(a)) * n_cut.x + math.sin(math.radians(a)) * n_cut.y))

d3 = next(p for p in DATA['parts'] if p['ref'] == 'D3')
la = min(LEDGES, key=lambda a: (math.cos(math.radians(a)) * t_right.x + math.sin(math.radians(a)) * t_right.y <= 0,
                               abs(math.cos(math.radians(a)) * n_cut.x + math.sin(math.radians(a)) * n_cut.y)))  # right of the cut, clear of the USB plug
fa = front_most(FEET, 20)
SPECS = [
    ('cap', 'Press cap: the "I\'m OK" button', 'cap', on_cut(0, 0, 7, 10.9, -1)),
    ('plunger', 'Plunger: pushes SW1', 'cap', V(10.6, 2.0, 7.0)),
    ('pipe', 'Light pipe: frosted ring over D1–D8', 'pipe', on_cut(0, 0, 15.6, 11.0, 1)),
    ('lid', 'Lid: matte graphite PC/ABS', 'lid', on_cut(0, 0, 27.0, 5.0, 1)),
    ('lidtab', 'Lid clamp tabs: hold the board edge', 'lid', V(21 * math.cos(math.radians(195)), 21 * math.sin(math.radians(195)), 6.0)),
    ('accent', 'Accent trim ring (copper-tone plastic)', 'accent', on_cut(0, 0, 27.15, -2.0, 1)),
    ('pcb', 'Rezon PCB rev B: Ø34.5 mm, 4 layers', 'pcb', n_cut * 17.25 + V(0, 0, 0.8)),
    ('u1', 'U1 ESP32-S3-MINI-1: CPU, Wi-Fi, antenna', 'pcb', V(0, 2.6, 4.0)),
    ('leds', 'D1–D8 WS2812B LED ring', 'pcb', V(d3['x'], d3['y'], 2.45)),
    ('sw1', 'SW1 "I\'m OK" switch', 'pcb', V(10.6, 2.0, 3.2)),
    ('j1', 'J1 USB-C socket: 5 V in', 'pcb', V(XU, MOUTH + 0.5, ZU + 1.6)),
    ('usbplug', 'USB-C plug', 'usb', V(XU, MOUTH - 9, ZU + 2.7)),
    ('usbcable', 'USB-C cable to the 5 V wall charger', None, cab[40]),
    ('j2', 'J2 JST GH socket (bottom side)', 'pcb', V((j2lo.x + j2hi.x) / 2, (j2lo.y + j2hi.y) / 2, j2lo.z)),
    ('gh', 'JST GH 2-pin plug', 'gh', V(GHX1 - 1.5, GHY, GHZ - 1.5)),
    ('wires', 'Twisted pair: red GEO_P (pin 1), black GND (pin 2)', None, trunk[70]),
    ('geo', 'MK1 SM-24 geophone: the sensor', 'geo', V(GX, GY, 0) + n_cut * 12.7 + V(0, 0, -24)),
    ('cup', 'Geophone cup: rigid, bonded to the base', 'base', on_cut(GX, GY, 14.6, -36.0, 1)),
    ('ledge', 'Board ledges (3)', 'base', V(20.65 * math.cos(math.radians(la)), 20.65 * math.sin(math.radians(la)), -4.8)),
    ('base', 'Base: matte graphite, weighted', 'base', on_cut(0, 0, 27.0, -25.0, -1)),
    ('feet', 'Steel feet (3): hard floor contact', 'feet', V(20 * math.cos(math.radians(fa)), 20 * math.sin(math.radians(fa)), -47.0)),
]
def anchor_B(spec):
    key, text, grp, a = spec
    if key == 'wires': return a + plugoff * 0.5 + geooff * 0.5
    if key == 'usbcable': return a + usboff * (1 - smoothstep((Lc * 40 / (len(cab) - 1) - 6) / 50))
    return a + (Vector(OFF[grp]) if grp else V(0, 0, 0))

def set_res(res):
    scene.render.resolution_x, scene.render.resolution_y = int(res[0]), int(res[1]); scene.render.resolution_percentage = 100

def cam_point(cam, sx, sy, depth_m):
    tr, br, bl, tl = cam.data.view_frame(scene=scene)
    x = bl.x + (tr.x - bl.x) * sx; y = bl.y + (tr.y - bl.y) * sy; z = tr.z
    return cam.matrix_world @ (Vector((x, y, z)) * (depth_m / -z))

def layout(cam, anchors, sides=None, text_px=24):
    res = tuple(cam['res']); set_res(res); bpy.context.view_layer.update()
    sc = [world_to_camera_view(scene, cam, a * MM) for a in anchors]
    xs = [s.x for s in sc]; mid = (min(xs) + max(xs)) / 2
    if sides is None: sides = [1 if s.x >= mid else -1 for s in sc]
    out = [None] * len(anchors)
    sp = text_px * 1.85 / res[1]
    longest = max(res); fov_w = cam.data.sensor_width / cam.data.lens
    for side in (1, -1):
        idx = sorted([i for i in range(len(anchors)) if sides[i] == side], key=lambda i: -sc[i].y)
        ys = spread([sc[i].y for i in idx], sp, 0.05, 0.95)
        if not idx: continue
        sx = [sc[i].x for i in idx]
        wmax = max(len(SPECS[i][1]) for i in idx) * 0.27 * text_px / 0.70 / res[0] + 0.012
        colx = min(max(sx) + 0.035, 0.985 - wmax) if side == 1 else max(min(sx) - 0.035, 0.015 + wmax)
        for i, y in zip(idx, ys):
            depth = sc[i].z * 0.45   # labels sit in front of the cable, same size on screen
            pos = cam_point(cam, colx, y, depth) / MM
            size_m = text_px / (longest / (depth * fov_w)) / 0.70
            out[i] = (pos, size_m / MM, depth / MM)
    return out, sides

aA = [s[3] for s in SPECS]; aB = [anchor_B(s) for s in SPECS]
LA, sides = layout(CAM_CUT, aA)
LB, _ = layout(CAM_EXP, aB, sides)
eye = bpy.data.objects.new('Label eye (labels face this)', None); C['util'].objects.link(eye)
eye.location = CAM_CUT.location; eye.keyframe_insert('location', frame=F_A)
eye.location = CAM_EXP.location; eye.keyframe_insert('location', frame=F_B)
for i, (key, text, grp, a) in enumerate(SPECS):
    align = 'LEFT' if sides[i] == 1 else 'RIGHT'
    t = text_obj('Label: ' + key, text, C['lab'], align)
    con = t.constraints.new('TRACK_TO'); con.target = eye; con.track_axis = 'TRACK_Z'; con.up_axis = 'UP_Y'
    add_plate(t, len(text), align)
    for (pos, size, depth), fr in ((LA[i], F_A), (LB[i], F_B)):
        t.location = pos * MM; t.scale = (size, size, size)
        t.keyframe_insert('location', frame=fr); t.keyframe_insert('scale', frame=fr)
    rA = max(0.12, LA[i][2] * 0.0011); rB = max(0.12, LB[i][2] * 0.0011)
    ld = tube_obj('Leader: ' + key, C['lab'], LLEAD, [aA[i], LA[i][0]], rA, [aB[i], LB[i][0]], rB, 8); no_rays(ld)
    dot = sphere('Dot: ' + key, C['lab'], LLEAD, tuple(a), max(0.45, LA[i][2] * 0.0035)); no_rays(dot)
    if grp: put(dot, grp)
    elif key == 'wires' or key == 'usbcable':
        e = bpy.data.objects.new('Dot mover ' + key, None); C['util'].objects.link(e)
        e.location = (0, 0, 0); e.keyframe_insert('location', frame=F_A)
        e.location = (aB[i] - aA[i]) * MM; e.keyframe_insert('location', frame=F_B); e.location = (0, 0, 0)
        dot.parent = e

# ---------------------------------------------------------------- explode animation
for k, e in G.items():
    e.location = (0, 0, 0); e.keyframe_insert('location', frame=F_A)
    e.location = Vector(OFF[k]) * MM; e.keyframe_insert('location', frame=F_B)
    e.location = (0, 0, 0)
scene.frame_set(1)

# ---------------------------------------------------------------- render settings
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try:
        scene.render.engine = eng; break
    except TypeError:
        pass
ee = scene.eevee
for attr, val in (('taa_render_samples', 64), ('use_raytracing', True), ('use_shadows', True)):
    try: setattr(ee, attr, val)
    except Exception as ex: print('eevee setting skipped', attr, ex)
scene.view_settings.view_transform = 'AgX'
scene.render.image_settings.file_format = 'PNG'

txt = bpy.data.texts.new('README')
txt.write(__doc__ + """
How to use this file
- Timeline: frame 10 = assembled, frame 60 = exploded, frames 100-470 = the story animation (idle, fall
  alarm with red ring, "I'm OK" press, cutaway of the press). Markers switch to "Cam story" at frame 100.
  Scene property story_cut opens the case during the story's last part.
- Scene Properties > Custom Properties > cutaway: 1 cuts the case open, 0 shows it closed.
- Outliner: switch the label collections on and off (Labels: assembly / PCB top / PCB bottom).
- Cameras: Cam cutaway, Cam exploded, Cam hero, Cam context, Cam PCB top, Cam PCB bottom (Numpad 0 after
  making one active with Ctrl+Numpad 0).
- Wire colours: red = GEO_P = J2 pin 1, black = GND = J2 pin 2 (from the KiCad netlist). Which SM-24
  terminal is + must be checked on the real part; the model does not claim it.
""")

def render(fname, cam, frame, show, cutaway):
    for k, c in C.items():
        if k == 'util': continue
        c.hide_render = k not in show
    scene['cutaway'] = cutaway
    scene.camera = cam; set_res(cam['res'])
    scene.frame_set(frame); bpy.context.view_layer.update()
    scene.render.filepath = os.path.join(OUT, 'renders', fname)
    bpy.ops.render.render(write_still=True)
    print('RENDERED', fname)

def save(frame=F_A, cam=None):
    cam = cam or CAM_CUT
    for k, c in C.items(): c.hide_render = False
    for k in ('ltop', 'lbot', 'btop', 'bbot'): C[k].hide_render = True
    scene['cutaway'] = 1 if cam == CAM_CUT else 0; scene.camera = cam; set_res(cam['res']); scene.frame_set(frame)
    lc = bpy.context.view_layer.layer_collection.children
    for k in ('ltop', 'lbot', 'btop', 'bbot'): lc[C[k].name].hide_viewport = True
    lc[C['util'].name].hide_viewport = True
    for scr in bpy.data.screens:
        for ar in scr.areas:
            if ar.type == 'VIEW_3D':
                for sp in ar.spaces:
                    if sp.type == 'VIEW_3D':
                        sp.clip_start = 0.0005; sp.clip_end = 50; sp.shading.type = 'MATERIAL'
                        sp.region_3d.view_perspective = 'CAMERA'
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'rezon-revB-concept.blend'))
    print('SAVED')


# ---------------------------------------------------------------- story animation (frames 100-470)
# Idle -> fall (floor ripple, ring red, Wi-Fi alarm) -> "I'm OK" press (ring green, then calm) -> cutaway of the press.
# Colours: red = alarm (Kaszti); green confirm and calm cyan are a concept proposal. Firmware decides the real ones.
S0, S1 = 100, 470
scene.frame_end = S1
VIS = {}
def show_windows(obs, wins):
    keys = [(1, True)] + [k for f0, f1 in wins for k in ((f0, False), (f1, True))]
    for ob in obs:
        for f, h in keys:
            ob.hide_viewport = h; ob.hide_render = h
            ob.keyframe_insert('hide_viewport', frame=f); ob.keyframe_insert('hide_render', frame=f)
        ob.hide_viewport = False; ob.hide_render = False
def show_between(obs, f0, f1):
    for ob in obs:
        for f, h in ((1, True), (f0, False), (f1, True)):
            ob.hide_viewport = h; ob.hide_render = h
            ob.keyframe_insert('hide_viewport', frame=f); ob.keyframe_insert('hide_render', frame=f)
        ob.hide_viewport = False; ob.hide_render = False
def show_until(obs, f1):
    for ob in obs:
        for f, h in ((1, False), (f1, True)):
            ob.hide_viewport = h; ob.hide_render = h
            ob.keyframe_insert('hide_viewport', frame=f); ob.keyframe_insert('hide_render', frame=f)
        ob.hide_viewport = False; ob.hide_render = False
def constant_keys(idb):
    ad = idb.animation_data
    if ad and ad.action:
        for fc in action_fcurves(ad.action):
            if fc.data_path in ('hide_viewport', 'hide_render', '["story_cut"]'):
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
def action_fcurves(act):
    if hasattr(act, 'fcurves') and act.fcurves is not None:
        try: return list(act.fcurves)
        except Exception: pass
    out = []
    for layer in getattr(act, 'layers', []):
        for strip in layer.strips:
            for bag in strip.channelbags: out.extend(bag.fcurves)
    return out

# assembly labels belong to frames 1-90
show_until(list(C['lab'].all_objects), 92)
# back to assembled after the explode (group empties and the cables' "Exploded" shape keys)
for k, e in G.items():
    e.location = (0, 0, 0); e.keyframe_insert('location', frame=90)
for ob in bpy.data.objects:
    kb = ob.data.shape_keys.key_blocks.get('Exploded') if getattr(ob.data, 'shape_keys', None) else None
    if kb: kb.value = 0.0; kb.keyframe_insert('value', frame=90)

# cutaway for the story: a second property; the boolean shows when either is 1
scene['story_cut'] = 0
scene.keyframe_insert('["story_cut"]', frame=1)
for ob in C['case'].objects:
    md = ob.modifiers.get('Cutaway')
    if not md: continue
    for prop in ('show_viewport', 'show_render'):
        dr = ob.animation_data.drivers.find('modifiers["Cutaway"].' + prop).driver
        dr.type = 'MAX'
        v = dr.variables.new(); v.name = 's'; v.type = 'SINGLE_PROP'
        v.targets[0].id_type = 'SCENE'; v.targets[0].id = scene; v.targets[0].data_path = '["story_cut"]'
for f, val in ((385, 0), (386, 1)):
    scene['story_cut'] = val; scene.keyframe_insert('["story_cut"]', frame=f)
scene['story_cut'] = 0

# light ring colour and strength (the frosted pipe's emission)
pb = PIPE.node_tree.nodes['Principled BSDF']
CALM, RED, GREEN = (0.30, 0.72, 1.0), (1.0, 0.03, 0.015), (0.10, 1.0, 0.25)
PIPE_BASE = tuple(pb.inputs['Base Color'].default_value)
def ring(f, col, s):
    base = PIPE_BASE if col == CALM else tuple(0.25 + 0.6 * c for c in col) + (1.0,)
    pb.inputs['Base Color'].default_value = base; pb.inputs['Base Color'].keyframe_insert('default_value', frame=f)
    pb.inputs['Emission Color'].default_value = (*col, 1.0); pb.inputs['Emission Strength'].default_value = s
    pb.inputs['Emission Color'].keyframe_insert('default_value', frame=f)
    pb.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
ring(1, CALM, 3.0); ring(S0, CALM, 3.0)
for f in range(S0 + 12, 226, 24): ring(f, CALM, 1.6); ring(f + 12, CALM, 3.0)       # calm breathing
def alarm(f0, f1):
    ring(f0, RED, 3.0)
    for f in range(f0 + 6, f1, 12): ring(f, RED, 5.0); ring(min(f + 6, f1), RED, 1.5)
ring(229, CALM, 3.0); alarm(232, 338)
ring(342, GREEN, 6.0); ring(366, GREEN, 6.0); ring(380, CALM, 3.0)
ring(392, CALM, 3.0); alarm(396, 418); ring(422, GREEN, 6.0); ring(446, GREEN, 6.0); ring(460, CALM, 3.0)
pb.inputs['Emission Color'].default_value = (*CALM, 1.0); pb.inputs['Emission Strength'].default_value = 3.0; pb.inputs['Base Color'].default_value = PIPE_BASE

# floor ripples from a fall somewhere in the room
def emit_mat(name, col, s):
    m = emit(name, col, s); return m
def ring_curve(name, coll, m, pts, cyclic, bevel):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = bevel * MM; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*(p * MM), 1.0)
    sp.use_cyclic_u = cyclic
    ob = bpy.data.objects.new(name, cu); coll.objects.link(ob); cu.materials.append(m); no_rays(ob)
    return ob
STORYC = new_coll('Story animation')
RIP_C = V(70, 165, FLOOR + 0.4)
for i in range(4):
    m = emit_mat('Floor ripple %d' % (i + 1), (1.0, 0.30, 0.08), 0.0)
    ob = ring_curve('Floor ripple %d' % (i + 1), STORYC, m, [V(math.cos(t), math.sin(t), 0) for t in [2 * math.pi * k / 96 for k in range(96)]], True, 0.5)
    ob.location = RIP_C * MM; f0 = 205 + i * 7
    st = m.node_tree.nodes['Emission'].inputs['Strength']
    for j in range(0, 46, 3):
        t = j / 45.0; sc = 3 + 190 * t
        ob.scale = (sc, sc, 1); ob.keyframe_insert('scale', frame=f0 + j)
        ob.data.bevel_depth = 0.35 * MM / sc; ob.data.keyframe_insert('bevel_depth', frame=f0 + j)
        st.default_value = 3.0 * (1 - t) ** 1.5; st.keyframe_insert('default_value', frame=f0 + j)
    show_between([ob], f0 - 1, f0 + 46)

# Wi-Fi arcs while the alarm goes out
CAMB_AZ = -40.0
tB = V(-math.sin(math.radians(CAMB_AZ)), math.cos(math.radians(CAMB_AZ)), 0)
for i, r in enumerate((9, 15, 21)):
    m = emit_mat('Wi-Fi arc %d' % (i + 1), (0.10, 0.45, 1.0), 6.0)
    pts = [V(0, 0, 16) + tB * (r * math.cos(math.radians(a))) + V(0, 0, r * math.sin(math.radians(a))) for a in range(50, 131, 4)]
    ob = ring_curve('Wi-Fi arc %d' % (i + 1), STORYC, m, pts, False, 0.9)
    show_windows([ob], [(240 + i * 5 + k * 30, 255 + i * 5 + k * 30) for k in range(3)])  # blink three times

# a finger presses the centre ("I'm OK")
SKIN = mat('Finger (skin)', (0.80, 0.55, 0.43), 0.45, **{'Subsurface Weight': 0.25})
fing = revolve('Finger', arc(0, 8, 8, -90, 0, 10) + [(8, 75), (0, 75)], STORYC, SKIN, 0, 0, 48)
fdir = (V(0, 0, 1) * math.cos(math.radians(28)) - V(math.cos(math.radians(CAMB_AZ)), math.sin(math.radians(CAMB_AZ)), 0) * math.sin(math.radians(28))).normalized()
fing.rotation_mode = 'QUATERNION'; fing.rotation_quaternion = fdir.to_track_quat('Z', 'Y')
CAP_TOP = V(0, 0, 11.0)
fdir2_ = (V(0, 0, 1) * math.cos(math.radians(20)) + V(-math.cos(math.radians(AZ)), -math.sin(math.radians(AZ)), 0) * math.sin(math.radians(20))).normalized()
def finger(f, lift, press=0.0):
    d = fdir if f < 390 else fdir2_
    fing.location = (CAP_TOP + d * lift - V(0, 0, press)) * MM; fing.keyframe_insert('location', frame=f)
for f, lift, pr in ((300, 90, 0), (330, 2, 0), (336, 0, 0.5), (350, 0, 0.5), (356, 2, 0), (378, 90, 0),
                    (398, 90, 0), (410, 2, 0), (415, 0, 0.5), (428, 0, 0.5), (433, 2, 0), (452, 90, 0)):
    finger(f, lift, pr)
show_windows([fing], [(300, 379), (396, 453)])
for f, d in ((1, fdir), (390, fdir), (391, fdir2_)):
    fing.rotation_quaternion = d.to_track_quat('Z', 'Y'); fing.keyframe_insert('rotation_quaternion', frame=f)
VIS_F2 = [fing]
for f, z in ((330, 0), (336, -0.5), (350, -0.5), (356, 0), (410, 0), (415, -0.5), (428, -0.5), (433, 0)):
    G['cap'].location = (0, 0, z * MM); G['cap'].keyframe_insert('location', frame=f)
G['cap'].location = (0, 0, 0)

# story camera: smooth path through (az, el, dist, target, focal) poses
cd = bpy.data.cameras.new('Cam story'); cd.sensor_width = 36; cd.clip_start = 0.002; cd.clip_end = 20
CAM_ST = bpy.data.objects.new('Cam story (frames 100-470)', cd); C['cam'].objects.link(CAM_ST); CAM_ST['res'] = (1920, 1080)
POSES = [(100, -105, 24, 430, V(0, -6, -20), 50), (190, -45, 18, 300, V(0, -6, -20), 50),
         (205, -40, 26, 560, V(20, 40, -25), 40), (290, -40, 26, 540, V(20, 40, -25), 40),
         (305, -38, 42, 240, V(0, -3, 0), 50), (378, -36, 46, 200, V(0, -3, 2), 50),
         (392, AZ, 24, 175, V(4, 0, -4), 50), (470, AZ, 24, 175, V(4, 0, -4), 50)]
def pose_at(f):
    for a, b in zip(POSES, POSES[1:]):
        if a[0] <= f <= b[0]:
            t = smoothstep((f - a[0]) / (b[0] - a[0])); return [a[i] + (b[i] - a[i]) * t for i in range(1, 6)]
    return list(POSES[-1][1:]) if f > POSES[-1][0] else list(POSES[0][1:])
for f in range(S0, S1 + 1, 2):
    az, el, dist, tg, foc = pose_at(f)
    d = V(math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el)))
    CAM_ST.location = (tg + d * dist) * MM; look_at(CAM_ST, tg * MM); cd.lens = foc
    CAM_ST.keyframe_insert('location', frame=f); CAM_ST.keyframe_insert('rotation_euler', frame=f); cd.keyframe_insert('lens', frame=f)

# captions fixed to the story camera
def caption(title, sub, f0, f1):
    obs = []
    for body, y, size, bold in ((title, -0.0128, 1.75, True), (sub, -0.0160, 1.30, False)):
        if not body: continue
        t = text_obj('Caption: ' + body[:40], body, STORYC, 'CENTER', len(body) if bold else 0)
        pl = add_plate(t, len(body), 'CENTER')
        t.parent = CAM_ST; t.location = (0, y, -0.1); t.rotation_euler = (0, 0, 0); t.scale = (size, size, size)
        t.constraints.clear(); obs += [t, pl]
    show_between(obs, f0, f1)
caption('Rezon listens to the floor', 'One SM-24 geophone under the board picks up every step. The ring glows calm.', 104, 200)
caption('A fall: the ring turns red', 'The geophone feels the impact. Rezon raises the alarm over Wi-Fi: phone notification and call.', 204, 298)
caption('"I\'m OK": press the centre', 'Pressing the cap cancels a false alarm. The ring turns green, then calm.', 302, 384)
caption('Inside: cap > plunger > SW1', 'The plunger presses SW1 (ESP32 GPIO 7). D1-D8 (data from GPIO 48 via R8) light the ring.', 388, 470)

# callouts with lines for the cutaway close-up (camera holds still from frame 392)
scene.frame_set(400); set_res((1920, 1080)); bpy.context.view_layer.update()
SA = {s[0]: s[3] for s in SPECS}
fov_w = cd.sensor_width / cd.lens; RES = (1920, 1080)
CALL0 = [('cap', 'Press cap'), ('plunger', 'Plunger'), ('sw1', 'SW1 switch (GPIO 7)'),
         ('pipe', 'Light pipe'), ('leds', 'D1-D8 LEDs (GPIO 48)'), ('u1', 'U1 ESP32-S3: Wi-Fi')]
scr = {k: world_to_camera_view(scene, CAM_ST, SA[k] * MM) for k, _ in CALL0}
CALL = []
for side in (-1, 1):
    grp = sorted([c for c in CALL0 if (scr[c[0]].x >= 0.5) == (side == 1)], key=lambda c: -scr[c[0]].y)
    for j, (k, t) in enumerate(grp): CALL.append((k, t, side, 0.84 - j * 0.12))
cobs = []
for key, text, side, sy in CALL:
    a = SA[key]; scv = world_to_camera_view(scene, CAM_ST, a * MM)
    depth = scv.z * 0.45
    pos = cam_point(CAM_ST, 0.74 if side == 1 else 0.26, sy, depth) / MM
    size = 26 / (max(RES) / (depth * fov_w)) / 0.70 / MM
    t = text_obj('Callout: ' + text, text, STORYC, 'LEFT' if side == 1 else 'RIGHT')
    pl = add_plate(t, len(text), 'LEFT' if side == 1 else 'RIGHT')
    t.location = pos * MM; t.scale = (size, size, size)
    con = t.constraints.new('TRACK_TO'); con.target = CAM_ST; con.track_axis = 'TRACK_Z'; con.up_axis = 'UP_Y'
    ln = tube_obj('Callout line: ' + text, STORYC, LLEAD, [a, pos], max(0.06, depth * 0.0011), None, None, 8); no_rays(ln)
    dot = sphere('Callout dot: ' + text, STORYC, LLEAD, tuple(a), max(0.25, scv.z / MM * 0.0030)); no_rays(dot)
    if key in ('cap', 'plunger'): put(ln, 'cap'); put(dot, 'cap')
    cobs += [t, pl, ln, dot]
show_between(cobs, 394, 471)

for ob in list(STORYC.all_objects) + list(C['lab'].all_objects) + [scene]:
    constant_keys(ob)
for k, c in C.items(): pass
C['story'] = STORYC
scene.frame_set(1)

def story_markers():
    for mk in list(scene.timeline_markers): scene.timeline_markers.remove(mk)
    m1 = scene.timeline_markers.new('Explode (labels)', frame=1); m1.camera = CAM_CUT
    m2 = scene.timeline_markers.new('Story: how Rezon works', frame=S0); m2.camera = CAM_ST

save()
if RENDER:
    jobs = [
        ('01-hero.png', CAM_HERO, F_A, {'pcb', 'case', 'geo', 'cab', 'env', 'cam'}, 0),
        ('02-cutaway-labelled.png', CAM_CUT, F_A, {'pcb', 'case', 'geo', 'cab', 'env', 'cam', 'lab'}, 1),
        ('03-exploded-labelled.png', CAM_EXP, F_B, {'pcb', 'case', 'geo', 'cab', 'cam', 'lab'}, 0),
        ('04-pcb-top-labelled.png', CAM_TOP, F_A, {'pcb', 'cam', 'ltop', 'btop'}, 0),
        ('05-pcb-bottom-labelled.png', CAM_BOT, F_A, {'pcb', 'cam', 'lbot', 'bbot'}, 0),
        ('06-context-charger.png', CAM_CTX, F_A, {'pcb', 'case', 'geo', 'cab', 'env', 'cam'}, 0),
    ]
    for j in jobs:
        if ONLY and not any(o in j[0] for o in ONLY): continue
        try: render(*j)
        except Exception: traceback.print_exc()
story_markers()
if VIDEO:
    try:
        for k, c in C.items():
            c.hide_render = k in ('ltop', 'lbot', 'btop', 'bbot', 'util')
        scene['cutaway'] = 0; scene.camera = CAM_ST
        scene.render.resolution_x = round(1920 * VIDEO_PCT / 200) * 2; scene.render.resolution_y = round(1080 * VIDEO_PCT / 200) * 2
        scene.render.resolution_percentage = 100  # H.264 needs even sizes
        scene.eevee.taa_render_samples = VIDEO_SAMPLES
        scene.frame_start, scene.frame_end = S0, S1
        ims = scene.render.image_settings
        if hasattr(ims, 'media_type'): ims.media_type = 'VIDEO'
        ims.file_format = 'FFMPEG'
        ff = scene.render.ffmpeg; ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = 'HIGH'
        scene.render.filepath = os.path.join(OUT, 'renders', 'rezon-story-')
        bpy.ops.render.render(animation=True)
        print('RENDERED story video')
    except Exception: traceback.print_exc()
    finally:
        scene.frame_start, scene.frame_end = 1, S1
        scene.eevee.taa_render_samples = 64
save(S0, CAM_ST)
