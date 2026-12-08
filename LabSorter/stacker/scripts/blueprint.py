"""Blueprint-style technical drawings for the Hungarian docs (docs/img/).
Opens stacker.blend, colours each moving group, renders orthographic EEVEE + Freestyle views and writes
the 2D label anchors to docs/img/views.json; annotate.py adds the labels. Run:
blender -b --factory-startup ../stacker.blend --python blueprint.py -- [view ...] [--res 0.5]
"""
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
RES = float(args[args.index('--res') + 1]) if '--res' in args else 1.0
ONLY = [a for a in args if not a.startswith('--') and not a.replace('.', '').isdigit()]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'docs', 'img')
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
O = bpy.data.objects
DRAWER = 'BIN_R_C05_R12'

# ---------------- colours (linear values are set from sRGB hex) ----------------
def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]
BG = '#123158'
FILL = {'static': '#1d4270', 'bins': '#17385f', 'X': '#2a9d8f', 'Z': '#d9a43b', 'T': '#e07a5f', 'Y1': '#8f7fd8',
        'Y2': '#b79cf2', 'PIN': '#ff4d6d', 'CW': '#f4a261', 'HATCH': '#7fc97f', 'DRAWER': '#9fd8f0'}
MATS = {}
for k, h in FILL.items():
    m = bpy.data.materials.new('BP_' + k); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = lin(h); e.inputs[1].default_value = 1.0
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o_.inputs[0])
    MATS[k] = m

def group(o):
    if o.name == DRAWER: return 'DRAWER'
    if o.name.startswith('Counterweight') or o.name.startswith('Rope_D3_CW'): return 'CW'
    if o.name.startswith('Hatch_Shutter') and 'Guide' not in o.name: return 'HATCH'
    if o.name.startswith(('BIN_', 'Contents_')): return 'bins'
    p = o.parent
    while p:
        n = p.name
        if n.startswith('Pin_'): return 'PIN'
        if n == 'Y_Stage2': return 'Y2'
        if n == 'Y_Stage1': return 'Y1'
        if n == 'T_Head': return 'T'
        if n == 'Z_Carriage': return 'Z'
        if n == 'X_Column': return 'X'
        p = p.parent
    return 'static'

MESHES = [o for o in O if o.type == 'MESH']
for o in MESHES:
    g = group(o)
    if not o.material_slots:
        o.data.materials.append(None)
    for s in o.material_slots:
        s.link = 'OBJECT'; s.material = MATS[g]
    o['bp_group'] = g

# ---------------- render setup ----------------
sc.render.engine = 'BLENDER_EEVEE'
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.render.film_transparent = False
w = sc.world or bpy.data.worlds.new('W'); sc.world = w
w.use_nodes = True
bgn = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
for n in list(w.node_tree.nodes):
    if n.type == 'TEX_ENVIRONMENT': w.node_tree.nodes.remove(n)
bgn.inputs[0].default_value = lin(BG); bgn.inputs[1].default_value = 1.0
outn = [n for n in w.node_tree.nodes if n.type == 'OUTPUT_WORLD'][0]
w.node_tree.links.new(bgn.outputs[0], outn.inputs[0])
sc.render.use_freestyle = True
sc.render.line_thickness_mode = 'ABSOLUTE'
vl = sc.view_layers[0]
vl.use_freestyle = True
fs = vl.freestyle_settings
fs.crease_angle = math.radians(140)
ls = fs.linesets[0] if fs.linesets else fs.linesets.new('L')
ls.select_by_visibility = True; ls.visibility = 'VISIBLE'
ls.select_by_edge_types = True
ls.select_silhouette = ls.select_border = ls.select_crease = True
ls.select_external_contour = True
lst = ls.linestyle or bpy.data.linestyles.new('BP_Line')
ls.linestyle = lst
lst.color = lin('#e8f1ff')[:3]
lst.thickness = 1.1

cam_d = bpy.data.cameras.new('BP_Cam'); cam_d.type = 'ORTHO'; cam_d.clip_start = 0.01; cam_d.clip_end = 60
cam = bpy.data.objects.new('BP_Cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam

def world_bbox(o):
    return [o.matrix_world @ Vector(c) for c in o.bound_box]

def fit(rot, focus, rx, ry, margin=1.06):
    cam.rotation_euler = rot
    bpy.context.view_layer.update()
    R = cam.rotation_euler.to_matrix()
    inv = R.transposed()
    pts = [inv @ p for o in focus for p in world_bbox(o)]
    xs = [p.x for p in pts]; ys = [p.y for p in pts]; zs = [p.z for p in pts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    wdt, hgt = max(xs) - min(xs), max(ys) - min(ys)
    asp = rx / ry
    cam_d.ortho_scale = max(wdt, hgt * asp) * margin if asp >= 1 else max(wdt / asp, hgt) * margin * asp
    if asp < 1:
        cam_d.ortho_scale = max(wdt / asp, hgt) * margin
    cam.location = R @ Vector((cx, cy, max(zs) + 8))
    sc.render.resolution_x, sc.render.resolution_y = int(rx * RES), int(ry * RES)
    sc.render.resolution_percentage = 100

def px(p):
    u = world_to_camera_view(sc, cam, Vector(p))
    return [round(u.x * sc.render.resolution_x, 1), round((1 - u.y) * sc.render.resolution_y, 1)]

def centre(name):
    o = O[name]; b = world_bbox(o)
    return sum(b, Vector()) / 8

D = math.radians
ALL = [o for o in MESHES]
def coll(o): return o.users_collection[0].name if o.users_collection else ''
def bbc(o): return sum(world_bbox(o), Vector()) / 8
def always_hidden(o):
    return o.name.startswith(('DRC_', 'RBP_', 'Contents_')) or o.name in ('Floor',) or 'Backdrop' in o.name or coll(o) == 'Panels'

# The drawing names are in Hungarian on purpose (the docs are Hungarian).
VIEWS = {
 'A_felulnezet': dict(frame=142, rot=(0, 0, 0), res=(2000, 1000),
     hide=lambda o: bbc(o).z > 1.9 or o.name.startswith(('LED_',)),
     labels=[('X_Column', 'Oszlop (X tengely)'), ('Head_Base_8', 'Fej a forgókoszorún (θ)'), ('Y_Finger_Stage2_8', 'Ujj (Y, 2. fokozat)'),
             (DRAWER, 'Megfogott fiók'), ('Hatch_Sill', 'Ablak (kiadónyílás)'), ('XDrive_Shaft_D20', 'X hajtótengely Ø20'),
             ('Controller_BTT_Octopus_Pro', 'Elektronika polc'), ('BIN_L_C02_R16', 'Bal fal (−Y) fiókjai'), ('BIN_R_C10_R16', 'Jobb fal (+Y) fiókjai')],
     dims=[((-1.0, -0.47, 1.9), (1.0, -0.47, 1.9), '2000'), ((1.03, -0.45, 1.9), (1.03, 0.45, 1.9), '900')]),
 'B_oldalnezet': dict(frame=559, rot=(D(90), 0, 0), res=(2000, 2000),
     hide=lambda o: (bbc(o).y < -0.05 and coll(o) in ('Walls', 'Bins', 'Frame', 'Chains') and not o.name.startswith(('XRail', 'Hatch_', 'XDrive_Post'))) or o.name.startswith('LED_'),
     labels=[('Column_40160', 'Oszlop 40160 (X-en mozog)'), ('Counterweight_Steel_15x190_3.5kg', 'Ellensúly 3,5 kg'), ('CW_RopePulley_D71_+Y', 'Kötélcsiga Ø71'),
             ('Z_Motor_NEMA23_Brake_23E1KBK20', 'Z motor fékkel'), ('Head_Base_8', 'Kocsi + fej (Z)'), ('X_Motor_NEMA23_ClosedLoop_3Nm', 'X motor'),
             ('XDrive_Shaft_D20', 'X hajtótengely'), ('X_Belt_S5M_15_Top', 'Felső X szíj'), ('X_Belt_S5M_15_Bottom', 'Alsó X szíj'),
             ('Hatch_Shutter_ACM3', 'Ablak redőny'), ('XRail_HGR15_Bottom', 'Alsó X sín HGR15'), ('XRail_HGR15_Top', 'Felső X sín HGR15'),
             ('ZChain_15x30_R28', 'Z energialánc'), ('XChain_15x30_R28', 'X energialánc')],
     dims=[((-1.0, -0.5, -0.06), (1.0, -0.5, -0.06), '2000'), ((-1.06, -0.5, 0.0), (-1.06, -0.5, 2.0), '2000')]),
 'C_vegnezet': dict(frame=142, rot=(D(90), 0, D(90)), res=(1400, 2000),
     hide=lambda o: bbc(o).x > 0.85 and coll(o) in ('Frame', 'Hatch', 'Walls', 'Electrics', 'Chains'),
     labels=[('Head_Base_8', 'Fej'), ('Y_Finger_Stage2_8', 'Ujj a fiók alatt'), (DRAWER, 'Megfogott fiók'), ('Strip_+Y_S1_R08', 'Alu polcléc'),
             ('Column_40160', 'Oszlop'), ('Upright_3mm_-Y_x58', 'Bal fal tartó'), ('Controller_BTT_Octopus_Pro', 'Elektronika'), ('Foot_M12_ADPSN', 'Szintező láb')],
     dims=[((1.0, -0.45, -0.05), (1.0, 0.45, -0.05), '900')]),
 'D_gep_izometria': dict(frame=400, rot=(D(62), 0, D(35)), res=(1600, 2000),
     hide=lambda o: coll(o) in ('Walls', 'Bins', 'Electrics') and o.name != DRAWER or (coll(o) == 'Frame' and not o.name.startswith(('XRail', 'XDrive_Post'))) or coll(o) == 'Hatch' or coll(o) == 'Chains',
     labels=[('Column_40160', 'Oszlop (X)'), ('Head_Bracket_10', 'Kocsi (Z)'), ('Slew_011.10.150_Outer', 'Forgókoszorú (θ)'), (DRAWER, 'Fiók a fejen'),
             ('Counterweight_Steel_15x190_3.5kg', 'Ellensúly'), ('X_Motor_NEMA23_ClosedLoop_3Nm', 'X motor'), ('XDrive_Shaft_D20', 'Közös X tengely'),
             ('Z_Motor_NEMA23_Brake_23E1KBK20', 'Z fékes motor'), ('X_Idler_S5M20T_Top', 'Felső X feszítőgörgő'), ('X_Idler_S5M20T_Bottom', 'Alsó X feszítőgörgő'),
             ('CW_RopePulley_D71_-Y', 'Kötélcsigák')]),
 'E_fej_fiokkal': dict(frame=400, rot=(D(58), 0, D(28)), res=(1800, 1400), focus='head',
     hide=lambda o: o.get('bp_group') not in ('Z', 'T', 'Y1', 'Y2', 'PIN', 'DRAWER'),
     labels=[(DRAWER, 'Fiók (F3, átlátszó)'), ('Head_Ledges_Formed_3', 'Hajlított terelő élek'), ('Slew_011.10.150_Outer', 'Forgókoszorú 105 fog'),
             ('Theta_Pinion_m2_14T', 'θ kiskerék 14 fog'), ('Theta_Motor_NEMA17_ClosedLoop', 'θ motor NEMA17'), ('Carriage_SidePlate_10_-Y', 'Kocsi oldallemez'),
             ('Z_Block_HGH15CA', 'Z kocsi HGH15CA')]),
 'F_fej_fiok_nelkul': dict(frame=400, rot=(D(58), 0, D(28)), res=(1800, 1400), focus='head',
     hide=lambda o: o.get('bp_group') not in ('Z', 'T', 'Y1', 'Y2', 'PIN'),
     labels=[('Y_Finger_Stage2_8', 'Ujj (Y 2. fokozat)'), ('Y_Stage1_Bar_6', 'Y 1. fokozat'), ('Y_Rack_m1', 'Fogasléc m1'), ('Y_Pinion_m1_15T', 'Y kiskerék 15 fog'),
             ('Y_Motor_NEMA17_Pancake_17HS08', 'Y lapos motor'), ('Y_DoublingBelt_GT2', 'GT2 duplázó szíj'), ('Pin_N20_Gearmotor_C', 'Csap motorok N20'),
             ('Pin_Centre_Flap_4x5', 'Billenő csapok'), ('Y_Rail1_MGN12', 'MGN12 sínek'), ('Head_Base_8', 'Fej alaplap')]),
 'G_x_hajtas': dict(frame=1, rot=(D(60), 0, D(-40)), res=(1800, 1400), focus='xdrive',
     hide=lambda o: not (coll(o) == 'XDrive' or o.name.startswith(('XRail_Bottom', 'XRail_HGR15_Bottom', 'XDrive_Post', 'Frame_Bot_Y_4040_x-977', 'Column_FootPlate', 'X_BeltClamp_Bottom', 'X_Block_HGH15CA_Bottom', 'Bracket_4040'))) or bbc(o).z > 0.45,
     labels=[('X_Motor_NEMA23_ClosedLoop_3Nm', 'X motor 3 Nm, zárt hurkú'), ('X_MotorBelt_HTD5M', 'Motorszíj HTD5M'), ('X_Pulley_HTD5M20T_Driven', 'Hajtott tárcsa 20 fog'),
             ('XDrive_UCP204_Bottom', 'Csapágyház UCP204'), ('X_Pulley_S5M20T_Bottom', 'S5M tárcsa 20 fog'), ('X_Belt_S5M_15_Bottom', 'Alsó X szíj S5M 15'),
             ('XDrive_Shaft_D20', 'Tengely Ø20'), ('Column_FootPlate_10', 'Oszlop talplemez'), ('X_BeltClamp_Bottom', 'Szíjrögzítő'), ('XRail_HGR15_Bottom', 'HGR15 sín')]),
 'H_ellensuly': dict(frame=400, rot=(D(70), 0, D(-35)), res=(1400, 1800), focus='cw',
     hide=lambda o: o.get('bp_group') not in ('X', 'Z', 'CW') or bbc(o).z < 1.2,
     labels=[('CW_RopePulley_D71_+Y', 'Kötélcsiga Ø71'), ('Rope_D3_CW_+Y', 'Ø3 acélsodrony'), ('Counterweight_Steel_15x190_3.5kg', 'Ellensúly 15 mm acél'),
             ('Column_TopPlate_10', 'Oszlop fedőlemez'), ('Z_Idler_HTD3M20T', 'Z feszítőgörgő'), ('X_Block_HGH15CA_Top', 'Felső X kocsi'), ('Column_40160', 'Oszlop 40160')]),
}

def resolve(name):
    if name in O: return name
    c = [o.name for o in O if o.name.startswith(name)]
    return c[0] if c else None

out = {}
for vn, v in VIEWS.items():
    if ONLY and vn not in ONLY: continue
    sc.frame_set(v['frame'])
    vis = []
    for o in MESHES:
        h = always_hidden(o) or v['hide'](o)
        o.hide_render = h
        if not h: vis.append(o)
    focus = vis
    if v.get('focus') == 'head':
        focus = [o for o in vis if o.get('bp_group') in ('T', 'Y1', 'Y2', 'PIN', 'DRAWER') or o.name.startswith(('Carriage_', 'Head_Bracket'))]
    elif v.get('focus') == 'xdrive':
        focus = [o for o in vis if coll(o) == 'XDrive' or o.name.startswith(('Column_FootPlate', 'X_BeltClamp_Bottom'))]
        focus = [o for o in focus if not o.name.startswith(('X_Belt_S5M', 'XDrive_Shaft'))] + [O['XDrive_UCP204_Bottom']]
    elif v.get('focus') == 'cw':
        focus = [o for o in vis if o.get('bp_group') in ('CW',) or o.name.startswith(('CW_', 'Column_TopPlate', 'Z_Idler'))]
    fit(v['rot'], focus, *v['res'])
    sc.render.filepath = os.path.join(OUT, '_raw_' + vn + '.png')
    bpy.ops.render.render(write_still=True)
    labs = []
    for n, t in v['labels']:
        rn = resolve(n)
        if rn is None or O[rn].hide_render:
            print('BP missing label target', vn, n); continue
        labs.append(dict(text=t, at=px(centre(rn))))
    dims = [dict(a=px(a), b=px(b), text=t) for a, b, t in v.get('dims', [])]
    out[vn] = dict(w=sc.render.resolution_x, h=sc.render.resolution_y, labels=labs, dims=dims, frame=v['frame'])
    print('BP rendered', vn, sc.render.resolution_x, sc.render.resolution_y, 'visible', len(vis))

jp = os.path.join(OUT, 'views.json')
old = json.load(open(jp)) if os.path.exists(jp) else {}
old.update(out)
json.dump(old, open(jp, 'w'), indent=1)
