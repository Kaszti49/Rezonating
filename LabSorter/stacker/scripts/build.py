"""Stacker v3: the mounted assembly. Every object is a real product or a named custom part and records what it is fastened
to (custom property 'mount', checked by audit.py: gap <= mount_tol). Geometry: layout.py. Parts: parts.py.
Run: blender -b --factory-startup --python build.py      -> ../stacker.blend   (v2 blockout kept as build_rev1.py)
Rig: X_Column -> Z_Carriage -> T_Head -> Y_Stage1 -> Y_Stage2 -> Pin_Minus / Pin_Plus. Drivers keep the counterweight,
ropes and cable chains consistent with any pose. All values mm; origin floor centre, X along the length (hatch at +X)."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import common as C, parts as PT, layout as LY
L = LY.L
TAU = 2 * math.pi

# ---------------- pose the model is saved in ----------------
XC0 = -60.0          # column x
CC0 = 880.0          # carriage z (hatch row: head top = sill)

C.reset_scene(); C.world_hdri(0.8, rot_deg=40); C.floor(14)
M = PT.mats()
COL = {n: C.collection(n) for n in ("Rig", "Frame", "XDrive", "Machine", "Walls", "Bins", "Hatch", "Panels", "Electrics", "Chains")}

# ---------------- helpers ----------------
AX = {'+x': (1, 0, 0), '-x': (-1, 0, 0), '+y': (0, 1, 0), '-y': (0, -1, 0), '+z': (0, 0, 1), '-z': (0, 0, -1)}
def orient(x='+x', z='+z'):
    X = Vector(AX[x]); Z = Vector(AX[z]); Y = Z.cross(X)
    return Matrix((X, Y, Z)).transposed()
def place(ob, loc, x='+x', z='+z'):
    m = orient(x, z).to_4x4(); m.translation = Vector(loc) * 0.001
    ob.matrix_world = m
    return ob
def mnt(ob, target, tol=0.3):
    ob['mount'] = target if isinstance(target, str) else target.name
    ob['mount_tol'] = tol
    return ob
_N = {}
def nm(base):
    _N[base] = _N.get(base, 0) + 1
    return "%s_%02d" % (base, _N[base])
def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
PERM = {'xy': Matrix.Identity(4),
        'yz': Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))),     # outline (y, z), thickness along x
        'zx': Matrix(((0, 1, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 0, 1)))}     # outline (z, x), thickness along y
def slab(name, coll, outline, w0, w1, plane='xy', holes=(), key='alu_plate'):
    """Flat custom plate (laser-cut): outline in the plane, thickness w0..w1 along the plane normal. Absolute mm."""
    m = PT.Mesh([key]); m.prism(outline, w0, w1, key, holes=[h[::-1] for h in holes])
    m.transform(PERM[plane])
    return PT.obj(name, m.finish(name, smooth_deg=30), coll)
def bx(name, coll, x0, x1, y0, y1, z0, z1, key='alu_plate', bev=0.5):
    m = PT.Mesh([key]); m.box(x0, x1, y0, y1, z0, z1, key, bev=bev)
    return PT.obj(name, m.finish(name), coll)
def custom(name, coll, keys, fn, smooth=30):
    m = PT.Mesh(keys); fn(m)
    return PT.obj(name, m.finish(name, smooth_deg=smooth), coll)
def scr(kind, d, loc, z, target, coll, tol=0.3):
    x = '+y' if z in ('+x', '-x') else '+x'
    ob = PT.screw(nm("Screw_%s_M%d" % (kind.upper(), d)), kind, d, coll)
    return mnt(place(ob, loc, x, z), target, tol)
def prof(name, x0, x1, y0, y1, z0, z1, mount, coll=None):
    return mnt(PT.profile(name, x0, x1, y0, y1, z0, z1, coll or COL['Frame']), mount)
def bracket(loc, x, z, target, coll=None):
    return mnt(place(PT.corner_bracket(nm("Bracket_4040_HBLFSN8"), coll or COL['Frame']), loc, x, z), target)
def empty(name, loc, parent=None, coll=None):
    e = bpy.data.objects.new(name, None); e.empty_display_size = 0.04
    (coll or COL['Rig']).objects.link(e); e.location = Vector(loc) * 0.001
    if parent:
        bpy.context.view_layer.update()
        mw = e.matrix_world.copy(); e.parent = parent; e.matrix_world = mw
    return e
def kids(parent, obs):
    bpy.context.view_layer.update()
    pinv = parent.matrix_world.inverted()
    for o in obs:
        mb = o.matrix_world.copy(); o.parent = parent; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = pinv @ mb
def drv(ob, path, idx, expr, **vars_):
    """Driver; each var = (object, 'LOC_X'/'LOC_Z'/...) in the target's local space, metres."""
    fc = ob.driver_add(path, idx) if idx is not None else ob.driver_add(path)
    d = fc.driver; d.type = 'SCRIPTED'; d.expression = expr
    for k, (tgt, tt) in vars_.items():
        v = d.variables.new(); v.name = k; v.type = 'TRANSFORMS'
        v.targets[0].id = tgt; v.targets[0].transform_type = tt; v.targets[0].transform_space = 'LOCAL_SPACE'
    return fc

# ---------------- key numbers ----------------
P = L['PROFILE']; px, py = L['post_out_x'], L['post_out_y']; fb, ft = L['frame_bot'], L['frame_top']
XB, XT = L['xrail_bot_z'], L['xrail_top_bot']                  # 90: bottom 4080 bottom; 1920: top 4080 bottom
pitch = L['pitch_x']; x_lo = L['bin_x'][0] - pitch / 2
WC = [x_lo + k * 3 * pitch for k in range(5)]                   # bin-gap lines: uprights (one per 3 bins)
WP = [c + 10 for c in WC]                                       # wall posts sit +10 so their slot meets the upright flange
hx = L['head_off_x']; XD = L['xdrive']; SX, SY = XD['shaft_x'], XD['belt_y']
hs = L['hatch']['sill_z']; hh = L['hatch']['h']; hw2 = L['hatch']['w'] / 2
cb, ct = L['col_bot'], L['col_top']                             # 168, 1882
cF, cX, cM, cW, cB, cH, cP, cE, cC = (COL[k] for k in ("Frame", "XDrive", "Machine", "Walls", "Bins", "Hatch", "Panels", "Electrics", "Chains"))

def okc(name, *others):
    """Intended contacts that are not the mount (belt on pulley, rope in eye): the interference check skips them."""
    o = bpy.data.objects[name]; o['ok_contact'] = ','.join(others)

# ======================= FRAME (slot-8 4040 / 4080) =======================
feet = [mnt(PT.levelling_foot(nm("Foot_M12_ADPSN"), cF), 'Floor') for _ in range(6)]
for f, (x, y) in zip(feet, [(x, y) for x in (-960, 0, 960) for y in (-427, 427)]):
    place(f, (x, y, 0))
FR = {}
for y, t in ((-427, '-Y'), (427, '+Y')):
    FR['BX' + t] = prof('Frame_Bot_X_4040' + t, -px, px, y - 20, y + 20, fb, fb + P, feet[0 if t == '-Y' else 1])
for x in [-977] + WP[:] + [977]:
    FR['BY%.1f' % x] = prof('Frame_Bot_Y_4040_x%.0f' % x, x - 20, x + 20, -py + P, py - P, fb, fb + P, FR['BX-Y'])
for y, t in ((-427, '-Y'), (427, '+Y')):
    for x in [-977] + WP + [977]:
        FR['P%s%.1f' % (t, x)] = prof('Post_4040%s_x%.0f' % (t, x), x - 20, x + 20, y - 20, y + 20, fb + P, ft - P, FR['BX' + t])
for y, t in ((-427, '-Y'), (427, '+Y')):
    FR['TX' + t] = prof('Frame_Top_X_4040' + t, -px, px, y - 20, y + 20, ft - P, ft, FR['P%s-977.0' % t])
for x in [-977] + WP + [977]:
    FR['TY%.1f' % x] = prof('Frame_Top_Y_4040_x%.0f' % x, x - 20, x + 20, -py + P, py - P, ft - P, ft, FR['TX-Y'])
# posts: corner brackets top and bottom on the faces along X
for y, t in ((-427, '-Y'), (427, '+Y')):
    for x in [-977] + WP + [977]:
        post = FR['P%s%.1f' % (t, x)]
        for sx in (-1, 1):
            if (x == -977 and sx < 0) or (x == 977 and sx > 0) or (x == WP[-1] and sx > 0):   # last wall post is 60 mm from the corner post
                continue
            bracket((x + sx * 20, y, fb + P), '+x' if sx > 0 else '-x', '+z', post)
            bracket((x + sx * 20, y, ft - P), '+x' if sx > 0 else '-x', '-z', post)
# hatch frame in the +X end, X-drive post in the -X end
for s in (-1, 1):
    FR['HP%d' % s] = prof('Hatch_Post_4040_%s' % ('+Y' if s > 0 else '-Y'), 957, 997, *sorted((s * 79, s * 119)), fb + P, ft - P, FR['BY977.0'])
    bracket((977, s * 119, fb + P), '+y' if s > 0 else '-y', '+z', FR['HP%d' % s])
    bracket((977, s * 119, ft - P), '+y' if s > 0 else '-y', '-z', FR['HP%d' % s])
FR['HR_bot'] = prof('Hatch_Rail_4040_Bottom', 957, 997, -79, 79, hs - 85, hs - 45, FR['HP1'])   # low enough for the Y stage to pass over it
FR['HR_top'] = prof('Hatch_Rail_4040_Top', 957, 997, -79, 79, hs + hh, hs + hh + 40, FR['HP1'])
FR['HR_act'] = prof('Hatch_Rail_4040_Actuator', 957, 997, -79, 79, 1235, 1275, FR['HP1'])
FR['DP'] = prof('XDrive_Post_4040', -997, -957, -140, -100, fb + P, ft - P, FR['BY-977.0'])
for yy, d in ((-140, '-y'), (-100, '+y')):
    bracket((-977, yy, fb + P), d, '+z', FR['DP']); bracket((-977, yy, ft - P), d, '-z', FR['DP'])
# X rails: 4080 flat on the cross members, HGR15 on its centre line (bottom up, top hanging)
FR['X4080_bot'] = prof('XRail_Bottom_4080', -px, px, -40, 40, XB, XB + P, FR['BY%.1f' % WP[2]])
FR['X4080_top'] = prof('XRail_Top_4080', -px, px, -40, 40, XT, XT + P, FR['TY%.1f' % WP[2]])
XR_L = 1880.0
FR['HGR_bot'] = mnt(place(PT.hgr15_rail('XRail_HGR15_Bottom', XR_L, cF), (-XR_L / 2, 0, XB + P)), FR['X4080_bot'])
FR['HGR_top'] = mnt(place(PT.hgr15_rail('XRail_HGR15_Top', XR_L, cF), (-XR_L / 2, 0, XT), '+x', '-z'), FR['X4080_top'])

# ======================= X DRIVE (one vertical shaft, two S5M belts) =======================
adp_b = mnt(slab('XDrive_Adapter_Bottom', cX, rect(-270, -50, fb + P, 260), -957, -949, 'yz'), FR['DP'])
adp_t = mnt(slab('XDrive_Adapter_Top', cX, rect(-190, -50, 1880, ft - P), -957, -949, 'yz'), FR['DP'])
for z in (150, 245):
    scr('shcs', 8, (-949, -120, z), '+x', adp_b, cX)
scr('shcs', 8, (-949, -120, 1895), '+x', adp_t, cX)
ucp_b = mnt(place(PT.ucp204('XDrive_UCP204_Bottom', cX), (-949, SY, 111), '+y', '+x'), adp_b)
ucp_t = mnt(place(PT.ucp204('XDrive_UCP204_Top', cX), (-949, SY, 1940), '-y', '+x'), adp_t)
shaft = place(custom('XDrive_Shaft_D20', cX, ['steel'], lambda m: m.cyl(10, 84, 1966, 'steel', segs=32)), (SX, SY, 0))
mnt(shaft, ucp_b)
pb = mnt(place(PT.pulley('X_Pulley_S5M20T_Bottom', 20, 5, 17, 20, cX, hub=(24, 8)), (SX, SY, 137)), shaft)
pt_ = mnt(place(PT.pulley('X_Pulley_S5M20T_Top', 20, 5, 17, 20, cX, hub=(24, 8)), (SX, SY, 1914), '+x', '-z'), shaft)
pdrv = mnt(place(PT.pulley('X_Pulley_HTD5M20T_Driven', 20, 5, 16, 20, cX, hub=(24, 8)), (SX, SY, 188)), shaft)
def xmb(m):
    m.prism(rect(-949, -880, -270, -196), 210, 218, 'alu_plate', holes=[circle_(20.5, 32, (SX, -230))[::-1]])
    m.box(-949, -941, -270, -196, 160, 210, 'alu_plate', bev=0.4)
    for yy in (-266,):                                        # one gusset, outside the motor belt's path
        m.prism([(-941, -165), (-941, -210), (-896, -210)], yy - 2, yy + 2, 'alu_plate', axis='Y')   # axis Y: outline v = -z
circle_ = PT.circle
xmbr = mnt(custom('X_MotorBracket_L8', cX, ['alu_plate'], xmb), adp_b)
for zz in (175, 200):
    scr('shcs', 6, (-941, -233, zz), '+x', xmbr, cX)
xmot = mnt(place(PT.nema('X_Motor_NEMA23_ClosedLoop_3Nm', 23, 135, cX, back='encoder', shaft_l=24), (SX, -230, 218), '+x', '-z'), xmbr)
for ex in (-23.57, 23.57):
    for ey in (-23.57, 23.57):
        scr('shcs', 5, (SX + ex, -230 + ey, 210), '-z', xmbr, cX)
pmot = mnt(place(PT.pulley('X_Pulley_HTD5M20T_Motor', 20, 5, 16, 8, cX), (SX, -230, 188)), xmot)
mnt(place(PT.belt_loop('X_MotorBelt_HTD5M_15', 110, 31.83, 15, 5, cX), (SX, SY, 188.5), '-y', '+z'), pdrv, 1.0)
XBELT = 900 - SX
belts_x = [mnt(place(PT.belt_loop('X_Belt_S5M_15_Bottom', XBELT, 31.83, 15, 5, cX), (SX, SY, 138)), pb, 1.0),
           mnt(place(PT.belt_loop('X_Belt_S5M_15_Top', XBELT, 31.83, 15, 5, cX), (SX, SY, 1898)), pt_, 1.0)]
# idlers at the +X end on L-brackets bolted to the -Y face of the 4080s
def idl_b(z_leg0, z_leg1, z_h0, z_h1):
    def f(m):
        m.box(870, 930, -48, -40, z_leg0, z_leg1, 'alu_plate', bev=0.4)
        m.prism(rect(870, 930, -150, -48), z_h0, z_h1, 'alu_plate', holes=[circle_(4.2, 16, (900, SY))[::-1]])
    return f
ib_b = mnt(custom('X_IdlerBracket_Bottom', cX, ['alu_plate'], idl_b(XB, XB + P, 122, 130)), FR['X4080_bot'], 0.6)   # plate edge on the corner radius
ib_t = mnt(custom('X_IdlerBracket_Top', cX, ['alu_plate'], idl_b(XT, XT + P, XT, XT + 8)), FR['X4080_top'], 0.6)
for ob, zz in ((ib_b, 110), (ib_t, 1940)):
    scr('bhcs', 6, (900, -48, zz), '-y', ob, cX)
sp_b = mnt(custom('X_IdlerSpacer_Bottom', cX, ['zinc'], lambda m: m.cyl(7, 130, 135.8, 'zinc', c=(900, SY))), ib_b)
sp_t = mnt(custom('X_IdlerSpacer_Top', cX, ['zinc'], lambda m: m.cyl(7, 1915.2, 1920, 'zinc', c=(900, SY))), ib_t)
ib = mnt(place(PT.pulley('X_Idler_S5M20T_Bottom', 20, 5, 17, 8, cX), (900, SY, 137)), sp_b)
it = mnt(place(PT.pulley('X_Idler_S5M20T_Top', 20, 5, 17, 8, cX), (900, SY, 1914), '+x', '-z'), sp_t)
scr('shcs', 8, (900, SY, 155.2), '+z', ib, cX); scr('shcs', 8, (900, SY, 1895.8), '-z', it, cX)

# ======================= COLUMN (moves in X) =======================
xc, cc = XC0, CC0
RX = empty('X_Column', (xc, 0, 0))
RZ = empty('Z_Carriage', (xc, 0, cc), RX)
RT = empty('T_Head', (xc + hx, 0, cc + 40), RZ)
RS1 = empty('Y_Stage1', (xc + hx, 0, cc + 61), RT)
RS2 = empty('Y_Stage2', (xc + hx, 0, cc + 80), RS1)
PINS = {k: empty(k, (xc + hx, s * 109, cc + 85.5), RS2) for k, s in (('Pin_Minus', -1), ('Pin_Centre', 0), ('Pin_Plus', 1))}
colp, carp, headp, s1p, s2p = [], [], [], [], []
def C_(ob, lst):
    lst.append(ob); return ob
for dx in (-5, 70):
    C_(mnt(place(PT.hgh15_block(nm('X_Block_HGH15CA_Bottom'), cM), (xc + dx, 0, XB + P)), FR['HGR_bot'], 1.0), colp)
    C_(mnt(place(PT.hgh15_block(nm('X_Block_HGH15CA_Top'), cM), (xc + dx, 0, XT), '+x', '-z'), FR['HGR_top'], 1.0), colp)
def col_plate(yplus):
    return [(xc - 40, -125), (xc + 60, -125), (xc + 60, -145), (xc + 105, -145), (xc + 105, 125), (xc, 125), (xc, yplus), (xc - 40, yplus)]
footp = C_(mnt(slab('Column_FootPlate_10', cM, col_plate(129), 158, 168), 'X_Block_HGH15CA_Bottom_01'), colp)
topp = C_(mnt(slab('Column_TopPlate_10', cM, col_plate(160), 1882, 1892), 'X_Block_HGH15CA_Top_01'), colp)
column = C_(prof('Column_40160', xc - 20, xc + 20, -80, 80, cb, ct, footp, cM), colp)
for s in (-1, 1):
    C_(bracket((xc, s * 80, cb), '+y' if s > 0 else '-y', '+z', column, cM), colp)
    C_(mnt(place(PT.hgr15_rail('Z_Rail_HGR15_%s' % ('+Y' if s > 0 else '-Y'), 1591, cM), (xc, s * 80, 215), '+z', '+y' if s > 0 else '-y'), column), colp)
# rope pulleys for the counterweight, on plates that also tie the column to the top plate
def rope_pulley(m):
    m.cyl(8, -1, 0, 'zinc', segs=24)                       # washer
    m.cyl(37, 0, 1.5, 'alu', segs=64); m.cyl(37, 8.5, 10, 'alu', segs=64); m.cyl(34, 1.5, 8.5, 'alu', segs=64)
    m.cyl(12, -0.01, 10.01, 'black_oxide', segs=24)          # bearing face
ropeP = {}
for s in (-1, 1):
    t = '+Y' if s > 0 else '-Y'
    pl = C_(mnt(slab('CW_PulleyPlate_' + t, cM, rect(1810, ct, xc - 40, xc + 40), *sorted((s * 80, s * 86)), 'zx'), column), colp)
    rp = C_(mnt(place(custom('CW_RopePulley_D71_' + t, cM, ['alu', 'zinc', 'black_oxide'], rope_pulley), (xc, s * 87, 1844), '+x', '+y' if s > 0 else '-y'), pl), colp)
    C_(scr('hex', 8, (xc, s * 97, 1844), '+y' if s > 0 else '-y', rp, cM), colp)
    for zz in (1818, 1870):                                 # M6 countersunk into the column's centre slot, flush under the pulley
        fh = custom(nm('Screw_FHCS_M6'), cM, ['black_oxide'], lambda m: m.cyl(3, -3.3, 0, 'black_oxide', segs=24, r2=6))
        C_(mnt(place(fh, (xc, s * 86, zz), '+x', '+y' if s > 0 else '-y'), pl), colp)
    ropeP[s] = rp
# counterweight: 15 mm steel plate, 3.5 kg, UHMW slide pads on the column's -X face, eye bolts for the ropes
cwL = L['cw']['len']
def cw_mesh(m):
    m.box(-7.5, 7.5, -95, 95, -cwL, 0, 'cw', bev=1.0)
    for z0 in (-cwL + 6, -26):
        m.box(7.5, 15.5, -50, 50, z0, z0 + 20, 'diffuser', bev=0.6)   # pads ride on the land between the slots at y +-20 / +-60
    for yy in (-92, 92):
        m.cyl(3, 0, 6, 'zinc', c=(0, yy), segs=12)
        m.prism(PT.circle(6, 20, (0, -12)), yy - 1.25, yy + 1.25, 'zinc', holes=[PT.circle(3.5, 16, (0, -12))[::-1]], axis='Y')
cw = C_(mnt(custom('Counterweight_Steel_15x190_3.5kg', cM, ['cw', 'diffuser', 'zinc'], cw_mesh), column), colp)
cw_top0 = 1800 - (cc - L['z_carr_min'])
place(cw, (xc - 35.5, 0, cw_top0))
ROPE_R = 35.5
def rope_mesh(m):
    m.cyl(1.5, -1000.0, 0.0, 'wire_rope', segs=10)            # 1 m; drivers scale z to the real length
ropes = {}
for s in (-1, 1):
    for side, xx in (('CW', -ROPE_R), ('Car', ROPE_R)):
        r = custom('Rope_D3_%s_%s' % (side, '+Y' if s > 0 else '-Y'), cM, ['wire_rope'], rope_mesh)
        place(r, (xc + xx, s * 92, 1844)); C_(mnt(r, ropeP[s]), colp); ropes[(side, s)] = r
# Z drive: brake motor on an L bracket on the foot plate, HTD3M belt on the column's +X face, idler at the top
def zmb(m):
    m.prism(rect(-240, -cb, -40, 40), xc + 34, xc + 40, 'alu_plate', holes=[PT.circle(20, 32, (-208, 0))[::-1]], axis='X')   # axis X: outline (-z, y)
    m.box(xc + 40, xc + 100, -40, 40, cb, cb + 8, 'alu_plate', bev=0.4)
    for yy in (-37, 37):
        m.prism([(xc + 40, -(cb + 8)), (xc + 40, -230), (xc + 80, -(cb + 8))], yy - 3, yy + 3, 'alu_plate', axis='Y')
zmbr = C_(mnt(custom('Z_MotorBracket_L6', cM, ['alu_plate'], zmb), footp), colp)
zmot = C_(mnt(place(PT.nema('Z_Motor_NEMA23_Brake_23E1KBK20', 23, 137.5, cM, back='brake', shaft_l=16), (xc + 40, 0, 208), '+y', '-x'), zmbr), colp)
for ey in (-23.57, 23.57):
    for ez in (-23.57, 23.57):
        C_(scr('shcs', 5, (xc + 34, ey, 208 + ez), '-x', zmbr, cM), colp)
zpul = C_(mnt(place(PT.pulley('Z_Pulley_HTD3M20T', 20, 3, 10, 8, cM), (xc + 31.5, 0, 208), '+y', '-x'), zmot), colp)
def zib(m):
    m.box(xc + 34, xc + 80, -30, 30, ct - 8, ct, 'alu_plate', bev=0.4)
    m.box(xc + 34, xc + 40, -30, 30, 1820, ct - 8, 'alu_plate', bev=0.4)
zibr = C_(mnt(custom('Z_IdlerBracket_L6', cM, ['alu_plate'], zib), topp), colp)
zsp = C_(mnt(custom('Z_IdlerSpacer', cM, ['zinc'], lambda m: m.cyl(5, xc + 32.7, xc + 34, 'zinc', c=(-1850, 0), axis='X')), zibr), colp)
zidl = C_(mnt(place(PT.pulley('Z_Idler_HTD3M20T', 20, 3, 10, 5, cM), (xc + 31.5, 0, 1850), '+y', '-x'), zsp), colp)
C_(scr('shcs', 5, (xc + 40, 0, 1850), '+x', zibr, cM), colp)
ZBELT = 1850 - 208
C_(mnt(place(PT.belt_loop('Z_Belt_HTD3M_9', ZBELT, 19.1, 9, 3, cM), (xc + 31, 0, 208), '+z', '-x'), zpul, 1.0), colp)
# X belt clamps (bottom and top) on the -Y arms; X chain tab on the +Y arm of the foot plate
def clamp(z0, z1):
    def f(m):
        m.box(xc + 65, xc + 100, -146, -137, z0, z1, 'alu_black', bev=0.6)
    return f
cl_b = C_(mnt(custom('X_BeltClamp_Bottom', cM, ['alu_black'], clamp(134, 158)), footp), colp)
cl_t = C_(mnt(custom('X_BeltClamp_Top', cM, ['alu_black'], clamp(1892, 1916)), topp), colp)
for ob, zz in ((cl_b, 146), (cl_t, 1904)):
    for xx in (72, 93):
        C_(scr('shcs', 4, (xc + xx, -146, zz), '-y', ob, cM), colp)
xtab = C_(mnt(bx('XChain_MovingTab', cM, xc - 35, xc - 5, 125, 131, 148, 158, 'alu_plate', 0.3), footp), colp)
kids(RX, colp)

# ======================= CARRIAGE (moves in Z) =======================
for dz in (30, 170):
    for s in (-1, 1):
        C_(mnt(place(PT.hgh15_block(nm('Z_Block_HGH15CA'), cM), (xc, s * 80, cc + dz), '+z', '+y' if s > 0 else '-y'), 'Z_Rail_HGR15_%s' % ('+Y' if s > 0 else '-Y'), 1.0), carp)
side = {}
for s in (-1, 1):
    side[s] = C_(mnt(bx('Carriage_SidePlate_10_%s' % ('+Y' if s > 0 else '-Y'), cM, xc - 22, xc + 40, *sorted((s * 108, s * 118)), cc, cc + 200, 'alu_plate', 0.6), 'Z_Block_HGH15CA_%02d' % (1 if s < 0 else 2)), carp)
    for dz in (30, 170):
        for xx in (-13, 13):
            for zz in (-13, 13):
                C_(scr('shcs', 4, (xc + xx, s * 118, cc + dz + zz), '+y' if s > 0 else '-y', side[s], cM), carp)
bridge = C_(mnt(bx('Carriage_Bridge_8', cM, xc + 32, xc + 40, -108, 108, cc, cc + 200, 'alu_plate', 0.5), side[1]), carp)
tmx, tmy = hx + 119 * math.cos(math.radians(240)), 119 * math.sin(math.radians(240))
hb_out = [(40, -118), (100, -118), (100, -130), (160, -130), (160, -118), (hx + 115, -118), (hx + 115, 118), (40, 118)]
hbr = C_(mnt(slab('Head_Bracket_10', cM, [(xc + a, b) for a, b in hb_out], cc, cc + 10,
                  holes=[PT.circle(46, 64, (xc + hx, 0)), PT.circle(12, 24, (xc + tmx, tmy))]), bridge), carp)
for s in (-1, 1):
    C_(mnt(slab('Head_Gusset_8_%s' % ('+Y' if s > 0 else '-Y'), cM, [(cc + 10, xc + 40), (cc + 60, xc + 40), (cc + 10, xc + 100)], *sorted((s * 100, s * 108)), 'zx'), bridge), carp)
for zz in (cc + 25, cc + 100, cc + 175):
    for yy in (-60, 60):
        C_(scr('shcs', 6, (xc + 40, yy, zz), '+x', bridge, cM), carp)
ring_i, ring_o = PT.slew_ring(cM)
C_(mnt(place(ring_i, (xc + hx, 0, cc + 10)), hbr), carp)
tmot = C_(mnt(place(PT.nema('Theta_Motor_NEMA17_ClosedLoop', 17, 80, cM, back='encoder'), (xc + tmx, tmy, cc)), hbr), carp)
for ex in (-15.5, 15.5):
    for ey in (-15.5, 15.5):
        C_(scr('bhcs', 3, (xc + tmx + ex, tmy + ey, cc + 10), '+z', hbr, cM), carp)
C_(mnt(place(PT.pinion('Theta_Pinion_m2_14T', 14, 2, 20, 20, 7.5, 5, cM), (xc + tmx, tmy, cc + 18)), tmot), carp)
C_(mnt(bx('Z_BeltClamp', cM, xc + 22, xc + 32, 10.15, 24, cc + 80, cc + 120, 'alu_black', 0.4), bridge, 0.5), carp)
def eye(m, x0, y0, z0):
    m.cyl(3, z0, z0 + 6, 'zinc', c=(x0, y0), segs=12)
    m.prism(PT.circle(6, 20, (x0, -(z0 + 12))), y0 - 1.25, y0 + 1.25, 'zinc', holes=[PT.circle(3.5, 16, (x0, -(z0 + 12)))[::-1]], axis='Y')
C_(mnt(custom('Carriage_RopeEyes_M6', cM, ['zinc'], lambda m: [eye(m, xc + ROPE_R, yy, cc + 200) for yy in (-92, 92)]), bridge), carp)
zcb = C_(mnt(bx('ZChain_MovingBracket', cM, xc + 18, xc + 40, 118, 121.5, cc + 120, cc + 180, 'alu_plate', 0.3), side[1]), carp)
kids(RZ, carp)

# ======================= HEAD (rotates on the slewing ring) =======================
C_(mnt(place(ring_o, (xc + hx, 0, cc + 10)), ring_i, 1.5), headp)
a = math.degrees(math.acos(70 / 98)); ya = math.sqrt(98 ** 2 - 70 ** 2)
base_out = [(70, -115), (70, -ya)] + [(98 * math.cos(math.radians(t)), 98 * math.sin(math.radians(t))) for t in [-a + 2 * a * i / 12 for i in range(1, 12)]] + \
           [(70, ya), (70, 115), (-70, 115), (-70, ya)] + [(98 * math.cos(math.radians(t)), 98 * math.sin(math.radians(t))) for t in [180 - a + 2 * a * i / 12 for i in range(1, 12)]] + [(-70, -ya), (-70, -115)]
hbase = C_(mnt(slab('Head_Base_8', cM, [(xc + hx + u, v) for u, v in base_out], cc + 40, cc + 48, holes=[PT.circle(12, 24, (xc + hx + 22.5, 0))]), ring_o), headp)
for k in range(8):
    t = TAU * k / 8 + TAU / 16
    if abs(90 * math.cos(t)) > 58:                       # the ones clear of the ledges
        C_(scr('bhcs', 8, (xc + hx + 90 * math.cos(t), 90 * math.sin(t), cc + 48), '+z', hbase, cM), headp)
ymot = C_(mnt(place(PT.nema('Y_Motor_NEMA17_Pancake_17HS08', 17, 20, cM, shaft_l=16), (xc + hx + 22.5, 0, cc + 40)), hbase), headp)
# 15T m1 (pd 15): pitch line on the rack at x 30, tip circle clears the MGN12H block (x +-13.5) by 0.5 mm
C_(mnt(place(PT.pinion('Y_Pinion_m1_15T', 15, 1, 10, 14, 0.5, 5, cM), (xc + hx + 22.5, 0, cc + 48.6)), ymot), headp)
C_(mnt(place(PT.mgn12_rail('Y_Rail0_MGN12', 230, cM), (xc + hx, -115, cc + 48), '+y', '+z'), hbase), headp)
def ledges(m):
    for sx in (-1, 1):
        m.box(*sorted((xc + hx + sx * 58, xc + hx + sx * 64.5)), -115, 115, cc + 48, cc + 87, 'alu_plate', bev=0.4)
        m.box(*sorted((xc + hx + sx * 48, xc + hx + sx * 64.5)), -115, 115, cc + 87, cc + 90, 'alu_plate', bev=0.4)
        m.box(*sorted((xc + hx + sx * 64.5, xc + hx + sx * 67)), -115, 115, cc + 48, cc + 98, 'alu_plate', bev=0.4)
ledge = C_(mnt(custom('Head_Ledges_Formed_3', cM, ['alu_plate'], ledges), hbase), headp)
C_(mnt(bx('Head_BeltAnchor', cM, xc + hx - 28, xc + hx - 22, -6, 6, cc + 48, cc + 62.4, 'alu_black', 0.3), hbase), headp)
kids(RT, headp)

# stage 1: bar on one MGN12H, rack underneath, doubling belt round two idlers
C_(mnt(place(PT.mgn12h_block('Y_Block0_MGN12H', cM), (xc + hx, 0, cc + 48), '+y', '+z'), 'Y_Rail0_MGN12', 1.0), s1p)
bar1 = C_(mnt(bx('Y_Stage1_Bar_6', cM, xc + hx - 20, xc + hx + 40, -115, 115, cc + 61, cc + 67, 'alu_plate', 0.4), 'Y_Block0_MGN12H'), s1p)
C_(mnt(place(PT.mgn12_rail('Y_Rail1_MGN12', 230, cM), (xc + hx, -115, cc + 67), '+y', '+z'), bar1), s1p)
def rack(m):
    n = int(230 / math.pi)
    m.box(xc + hx + 31.25, xc + hx + 37, -115, 115, cc + 48.5, cc + 61, 'steel', bev=0.3)
    for i in range(n):
        y0 = -115 + (i + 0.5) * math.pi
        m.prism([(xc + hx + 29.0, y0 - 0.45), (xc + hx + 31.25, y0 - 1.0), (xc + hx + 31.25, y0 + 1.0), (xc + hx + 29.0, y0 + 0.45)], cc + 48.5, cc + 58.5, 'steel')
C_(mnt(custom('Y_Rack_m1_230', cM, ['steel'], rack), bar1), s1p)
def s1_idlers(m):
    R = Matrix.Rotation(math.pi / 2, 4, 'Y')
    for yy in (-109, 109):
        for (r, a0, a1, k) in ((5.0, -28.0, -22.0, 'steel'), (6.5, -29.0, -28.0, 'steel'), (6.5, -22.0, -21.0, 'steel'), (2.5, -21.0, -20.0, 'zinc')):
            f = m.cyl(r, a0, a1, k, segs=24)
            m.transform(Matrix.Translation((xc + hx, yy, cc + 68)) @ R, f)
C_(mnt(custom('Y_DoublingIdlers_F623', cM, ['steel', 'zinc'], s1_idlers), bar1, 0.5), s1p)
C_(mnt(place(PT.belt_loop('Y_DoublingBelt_GT2_6', 218, 10.0, 6, 2, cM), (xc + hx - 28, -109, cc + 68), '+y', '+x'), 'Y_DoublingIdlers_F623', 1.0), s1p)
kids(RS1, s1p)

# stage 2: finger on one MGN12H, pin pockets, N20 pin motors
C_(mnt(place(PT.mgn12h_block('Y_Block1_MGN12H', cM), (xc + hx, 0, cc + 67), '+y', '+z'), 'Y_Rail1_MGN12', 1.0), s2p)
def finger(m):
    # 8 mm plate; each pin folds sideways (+x) into a pocket x -2.5..18.5, y +-3.5 round its hinge axle (along y)
    X0 = xc + hx
    m.box(X0 - 20, X0 + 20, -115, 115, cc + 80, cc + 82, 'alu_plate', bev=0.4)
    for y0, y1 in ((-115, -112.5), (-105.5, -3.5), (3.5, 105.5), (112.5, 115)):
        m.box(X0 - 20, X0 + 20, y0, y1, cc + 82, cc + 88, 'alu_plate', bev=0.3)
    for s in (-1, 0, 1):
        y0, y1 = s * 109 - 3.5, s * 109 + 3.5
        m.box(X0 - 20, X0 - 2.5, y0, y1, cc + 82, cc + 88, 'alu_plate', bev=0.3)
        m.box(X0 + 18.5, X0 + 20, y0, y1, cc + 82, cc + 88, 'alu_plate', bev=0.2)
        f = m.cyl(1.5, -3.5, 3.5, 'steel', segs=12)                       # hinge axle, along y
        m.transform(Matrix.Translation((X0, s * 109, cc + 85.5)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), f)
fing = C_(mnt(custom('Y_Finger_Stage2_8', cM, ['alu_plate', 'steel'], finger), 'Y_Block1_MGN12H'), s2p)
for tag, y0, y1 in (('-', -84, -60), ('C', 25, 49), ('+', 60, 84)):   # inboard, so they stay clear of the lower drawer and the hatch panel
    C_(mnt(bx('Pin_N20_Gearmotor_' + tag, cM, xc + hx + 8, xc + hx + 18, y0, y1, cc + 70, cc + 80, 'motor', 0.5), fing), s2p)
C_(mnt(bx('Y_BeltClamp_Finger', cM, xc + hx - 28, xc + hx - 14, -6, 6, cc + 73.6, cc + 80, 'alu_black', 0.3), fing), s2p)
kids(RS2, s2p)
pins = {}
for k, s in (('Pin_Minus', -1), ('Pin_Centre', 0), ('Pin_Plus', 1)):
    # 4 x 5 x 18 steel flap on the hinge axle; up = in the clip gap, folded = flat in the finger pocket (hinge about y)
    p = mnt(bx(k + '_Flap_4x5', cM, xc + hx - 2, xc + hx + 2, s * 109 - 2.5, s * 109 + 2.5, cc + 85.5 - 2, cc + 85.5 + 16, 'steel', 0.5), fing, 1.0)
    kids(PINS[k], [p]); pins[k] = p
    PINS[k].rotation_euler = (0, math.radians(90), 0)                 # folded toward +x
for k in ('Pin_Minus', 'Pin_Centre', 'Pin_Plus'):
    okc(k + '_Flap_4x5', 'Y_Finger_Stage2_8')   # hinge axle runs through the flap

# ======================= WALLS: uprights, angles, strips, drawers =======================
FY, SFY = L['drawer_front_y'], L['strip_front_y']               # 192, 202
STRIP_D = 200.0
ROWS = {1: list(L['shelf_z']) + [1780.0], -1: list(L['shelf_z'])}   # +Y wall carries the electronics shelf on top
def ang_mesh():
    def build():
        m = PT.Mesh(['alu_plate'])
        m.box(0, 15, 0, 196, -1.5, 0, 'alu_plate'); m.box(0, 1.5, 0, 196, -12, -1.5, 'alu_plate')
        return m.finish('Angle_15x12x1.5_L196', smooth_deg=0)
    return PT.cached('angle', build)
def stop_mesh():
    def build():
        m = PT.Mesh(['petg']); m.box(-20, 20, 0, 8.5, 0, 15, 'petg', bev=1.0)
        return m.finish('RearStop_PETG')
    return PT.cached('stop', build)
rnd = random.Random(7)
CONT = PT.contents_meshes()
STRIPS = {}
for s, t, tag in ((-1, '-Y', 'L'), (1, '+Y', 'R')):
    for i, c in enumerate(WC):
        def up(m, c=c, s=s):
            m.box(c - 1.5, c + 1.5, *sorted((s * SFY, s * 407)), fb + P, ft - P, 'alu_plate', bev=0.3)
            m.box(c + 1.5, c + 21.5, *sorted((s * 404, s * 407)), fb + P, ft - P, 'alu_plate', bev=0.3)
        u = mnt(custom('Upright_3mm_%s_x%.0f' % (t, c), cW, ['alu_plate'], up, smooth=0), FR['P%s%.1f' % (t, c + 10)])
        for zz in (385, 835, 1285, 1735):                    # between shelf rows, clear of the strip back flanges
            scr('bhcs', 5, (c + 10, s * 404, zz), '-y' if s > 0 else '+y', u, cW)
        for j, zt in enumerate(ROWS[s]):
            if i < 4:
                a = PT.obj(nm('Angle_%s_x%.0f_R' % (t, c)), ang_mesh(), cW)
                place(a, (c + 1.5, 204 if s > 0 else -400, zt - 1.5)); mnt(a, u)
                if True:   # strip rests on this angle and the next upright's
                    st = PT.obj('Strip_%s_S%d_R%02d' % (t, i + 1, j + 1), PT.shelf_strip_mesh(WC[i + 1] - c - 3, STRIP_D), cW)
                    if s > 0:
                        place(st, (c + 1.5, SFY, zt))
                    else:
                        place(st, (WC[i + 1] - 1.5, -SFY, zt), '-x')
                    mnt(st, a); STRIPS[(s, i, j)] = st
            if i > 0:
                a = PT.obj(nm('Angle_%s_x%.0f_L' % (t, c)), ang_mesh(), cW)
                place(a, (c - 1.5, 400 if s > 0 else -204, zt - 1.5), '-x'); mnt(a, u)
    for j, zt in enumerate(L['shelf_z']):
        for i, x in enumerate(L['bin_x']):
            st = STRIPS[(s, i // 3, j)]
            d = PT.obj('BIN_%s_C%02d_R%02d' % (tag, i + 1, j + 1), PT.drawer_mesh(), cB)
            place(d, (x, s * FY, zt), '+x' if s > 0 else '-x'); mnt(d, st); d['loc_id'] = '%s_C%02d_R%02d' % (tag, i + 1, j + 1)
            k = rnd.randrange(3)
            cn = PT.obj('Contents_%s_C%02d_R%02d' % (tag, i + 1, j + 1), CONT[k], cB)
            place(cn, (x, s * FY, zt), '+x' if s > 0 else '-x'); mnt(cn, d)
            stp = PT.obj(nm('RearStop_%s' % t), stop_mesh(), cW)
            place(stp, (x, s * (FY + 200), zt), '+x' if s > 0 else '-x'); mnt(stp, st)

# ======================= HATCH: guides, shutter, actuator, sill =======================
guides = {}
for s in (-1, 1):
    t = '+Y' if s > 0 else '-Y'
    def guide(m, s=s):
        y0, y1 = sorted((s * 76, s * 92)); w0, w1 = sorted((s * 86, s * 92))
        m.box(949, 951.5, y0, y1, 940, 1225, 'petg', bev=0.3)
        m.box(955.5, 957, y0, y1, 940, 1225, 'petg', bev=0.3)
        m.box(951.5, 955.5, w0, w1, 940, 1225, 'petg', bev=0.3)
    guides[s] = mnt(custom('Hatch_ShutterGuide_PETG_' + t, cH, ['petg'], guide), FR['HP%d' % s])
    for zz in (980, 1180):
        scr('bhcs', 4, (949, s * 89, zz), '-x', guides[s], cH)
shutter = mnt(bx('Hatch_Shutter_ACM3', cH, 952, 955, -84, 84, 950, 1080, 'alu_black', 0.4), guides[1], 0.6)
nut = mnt(bx('Hatch_ShutterNut_T6', cH, 925, 952, -10, 10, 1075, 1095, 'petg', 0.8), shutter)
kids(shutter, [nut])
def act_b(m):
    m.prism(rect(921, 957, -30, 30), 1229, 1235, 'alu_plate', holes=[PT.circle(11.5, 24, (935, 0))[::-1]])
    m.box(951, 957, -30, 30, 1235, 1275, 'alu_plate', bev=0.3)
actb = mnt(custom('Hatch_ActuatorBracket_L6', cH, ['alu_plate'], act_b), FR['HR_act'], 0.6)   # plate edge on the profile corner radius
for yy in (-22, 22):                                         # beside the NEMA11 body, into the rail's slot
    scr('bhcs', 5, (951, yy, 1255), '-x', actb, cH)
smot = mnt(place(PT.nema('Hatch_Motor_NEMA11_LeadScrew', 11, 34, cH, shaft_l=1), (935, 0, 1235), '+x', '-z'), actb)
mnt(place(custom('Hatch_LeadScrew_T6x1', cH, ['steel'], lambda m: m.cyl(3, 1075, 1233.5, 'steel', segs=16)), (935, 0, 0)), smot)
sto = [mnt(custom(nm('Hatch_Standoff_M6x28'), cH, ['zinc'], lambda m, xx=xx, yy=yy: m.prism(PT.circle(5, 6, (xx, yy)), hs - 45, hs - 6, 'zinc')), FR['HR_bot'])
       for xx in (967, 987) for yy in (-50, 50)]
sill = mnt(slab('Hatch_Sill_6', cH, [(957, -76), (1110, -76), (1110, 76), (957, 76), (957, 22), (1090, 22), (1090, -22), (957, -22)], hs - 6, hs), sto[0])
for xx in (967, 987):
    for yy in (-50, 50):                                      # countersunk: the drawer slides over them
        fh = custom(nm('Screw_FHCS_M5'), cH, ['black_oxide'], lambda m: m.cyl(2.5, -2.8, 0, 'black_oxide', segs=20, r2=5))
        mnt(place(fh, (xx, yy, hs)), sill)

# ======================= PANELS =======================
pan = {}
pan['roof'] = mnt(slab('Panel_Roof_ACM3', cP, rect(-1000, 1000, -450, 450), ft, ft + 3, key='acm'), FR['TX+Y'])
pan['+Y'] = mnt(slab('Panel_Back_+Y_ACM3', cP, rect(fb, ft, -997, 997), py, py + 3, 'zx', key='acm'), FR['BX+Y'])
pan['-Y'] = mnt(slab('Panel_Front_-Y_PC4', cP, rect(fb, ft, -997, 997), -py - 3, -py, 'zx', key='pc'), FR['BX-Y'])
pan['-X'] = mnt(slab('Panel_End_-X_ACM3', cP, rect(-py, py, fb, ft), -px - 3, -px, 'yz', key='acm'), FR['BY-977.0'])
pan['+X'] = mnt(slab('Panel_End_+X_ACM3', cP, rect(-py, py, fb, ft), px, px + 3, 'yz', key='acm',
                     holes=[rect(-hw2, hw2, hs - 15, hs + hh)]), FR['BY977.0'])
XS = [-977] + WP + [977]
for x in XS:
    for z in (fb + 20, ft - 20):
        scr('bhcs', 5, (x, py + 3, z), '+y', pan['+Y'], cP); scr('bhcs', 5, (x, -py - 3, z), '-y', pan['-Y'], cP)
    for y in (-427, 427):
        scr('bhcs', 5, (x, y, ft + 3), '+z', pan['roof'], cP)
for x in WP:
    scr('bhcs', 5, (x, py + 3, 1000), '+y', pan['+Y'], cP); scr('bhcs', 5, (x, -py - 3, 1000), '-y', pan['-Y'], cP)
for sx, k in ((-1, '-X'), (1, '+X')):
    for y in (-427, 427):
        for z in (fb + 20, 1000, ft - 20):
            scr('bhcs', 5, (sx * (px + 3), y, z), '+x' if sx > 0 else '-x', pan[k], cP)
    for z in (fb + 20, ft - 20):
        scr('bhcs', 5, (sx * (px + 3), 0, z), '+x' if sx > 0 else '-x', pan[k], cP)
for s in (-1, 1):
    for z in (600, 1400):
        scr('bhcs', 5, (px + 3, s * 99, z), '+x', pan['+X'], cP)
def estop(m):
    m.box(px + 3, px + 63, 150, 218, 1010, 1078, 'yellow', bev=3)
    m.cyl(14, px + 63, px + 68, 'plastic_black', c=(-1044, 184), axis='X', segs=32)
    m.cyl(20, px + 68, px + 80, 'red', c=(-1044, 184), axis='X', segs=40, r2=18)
mnt(custom('EStop_IDEC_XW1E_in_Box', cP, ['yellow', 'plastic_black', 'red'], estop), pan['+X'])

# ======================= ELECTRICS (on the +Y electronics shelf, z 1780) =======================
EZ = 1780.0
def ebox(name, span, x0, x1, y0, y1, h, key, extra=None):
    def f(m):
        m.box(x0, x1, y0, y1, EZ, EZ + h, key, bev=1.0)
        if extra:
            extra(m)
    return mnt(custom(name, cE, [key, 'plastic_black', 'terminal_green', 'pcb', 'copper', 'zinc'], f), STRIPS[(1, span, 16)])
def term(x0, x1, y0, y1, z0, z1):
    return lambda m: m.box(x0, x1, y0, y1, z0, z1, 'plastic_black', bev=0.4)
ebox('PSU_MeanWell_LRS-350-48', 0, -740, -525, 230, 345, 30, 'psu', term(-740, -727, 236, 339, EZ + 30, EZ + 31))
ebox('PSU_MeanWell_LRS-150-24', 0, -515, -356, 240, 337, 30, 'psu', term(-515, -504, 246, 331, EZ + 30, EZ + 31))
for k, (x0, nm_) in enumerate(((-330, 'X'), (-235, 'Z'))):
    ebox('Driver_CL57T_' + nm_, 1, x0, x0 + 76, 240, 358, 34, 'alu_black', term(x0 + 8, x0 + 68, 240, 246, EZ + 34, EZ + 44))
for k, (x0, nm_) in enumerate(((-130, 'Theta'), (-55, 'Y'))):
    ebox('Driver_CL42T_' + nm_, 1, x0, x0 + 61, 250, 346, 28, 'alu_black', term(x0 + 6, x0 + 55, 250, 256, EZ + 28, EZ + 36))
def octo(m):
    for xx in (89, 241):
        for yy in (254, 346):
            m.cyl(2.5, EZ, EZ + 6, 'zinc', c=(xx, yy), segs=6)
    m.box(85, 245, 250, 350, EZ + 6, EZ + 7.6, 'pcb', bev=0)
    m.box(150, 170, 290, 310, EZ + 7.6, EZ + 9, 'plastic_black', bev=0.2)
    for k in range(8):
        m.box(95 + k * 18, 108 + k * 18, 330, 345, EZ + 7.6, EZ + 19, 'plastic_black', bev=0.4)
mnt(custom('Controller_BTT_Octopus_Pro', cE, ['pcb', 'plastic_black', 'zinc'], octo), STRIPS[(1, 2, 16)])
def rpi(m):
    for xx in (273.5, 351.5):
        for yy in (273.5, 322.5):
            m.cyl(2.5, EZ, EZ + 5, 'zinc', c=(xx, yy), segs=6)
    m.box(270, 355, 270, 326, EZ + 5, EZ + 6.4, 'pcb', bev=0)
    m.box(330, 352, 290, 325, EZ + 6.4, EZ + 22, 'zinc', bev=0.5)
    m.box(296, 311, 290, 305, EZ + 6.4, EZ + 8, 'plastic_black', bev=0.2)
mnt(custom('Controller_RaspberryPi5', cE, ['pcb', 'plastic_black', 'zinc'], rpi), STRIPS[(1, 2, 16)])
def din(m):
    m.box(480, 840, 300, 335, EZ, EZ + 7.5, 'zinc', bev=0.3)
    for k in range(16):
        m.box(490 + k * 6.2, 495.2 + k * 6.2, 296, 339, EZ + 7.5, EZ + 55, 'cable' if k % 4 else 'terminal_green', bev=0.4)
    m.box(700, 722.5, 270, 375, EZ + 7.5, EZ + 105, 'plastic_black', bev=1)
    m.box(760, 805, 275, 365, EZ + 7.5, EZ + 85, 'cable', bev=1)
mnt(custom('DIN_Terminals_WAGO_PNOZ_Contactor', cE, ['zinc', 'cable', 'terminal_green', 'plastic_black'], din), STRIPS[(1, 3, 16)])
def led(cy):
    def f(m):
        m.box(-880, 957, cy - 8.5, cy + 8.5, 1958, 1960, 'alu', bev=0.3)   # starts past the top UCP204
        for sy in (-1, 1):
            m.box(-880, 957, *sorted((cy + sy * 7, cy + sy * 8.5)), 1952, 1958, 'alu', bev=0.3)
        m.box(-880, 957, cy - 7, cy + 7, 1953, 1954.5, 'led', bev=0)
    return f
for s in (-1, 1):
    mnt(custom('LED_Channel_1708_4000K_%s' % ('+Y' if s > 0 else '-Y'), cE, ['alu', 'led'], led(s * 190)), FR['TY%.1f' % WP[2]])

# ======================= CABLE CHAINS (15x30, R28) =======================
def chain_link():
    def build():
        m = PT.Mesh(['chain'])
        for zs in (-1, 1):
            m.prism(PT.rrect(19.0, 20.0, 4.0, 3, (10.0, 0)), *sorted((zs * 15, zs * 19.5)), 'chain')
        for yy in (-9, 9):
            m.box(3, 17, yy - 1, yy + 1, -15, 15, 'chain', bev=0.3)
        return m.finish('ChainLink_15x30', smooth_deg=30)
    return PT.cached('chainlink', build)
def make_chain(name, loc, pts, hooks, parent=None):
    cu = bpy.data.curves.new(name + '_Path', 'CURVE'); cu.dimensions = '2D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, (u, v) in enumerate(pts):
        sp.points[i].co = (u * 0.001, v * 0.001, 0, 1)
    co = bpy.data.objects.new(name + '_Path', cu); cC.objects.link(co); co.hide_render = True
    co.matrix_world = Matrix.Translation(Vector(loc) * 0.001) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    lk = bpy.data.objects.new(name, chain_link()); cC.objects.link(lk); lk.matrix_world = co.matrix_world.copy()
    a = lk.modifiers.new('Array', 'ARRAY'); a.fit_type = 'FIT_CURVE'; a.curve = co
    a.use_relative_offset = False; a.use_constant_offset = True; a.constant_offset_displace = (0.020, 0, 0)
    cm = lk.modifiers.new('Curve', 'CURVE'); cm.object = co; cm.deform_axis = 'POS_X'
    if parent:
        kids(parent, [co, lk])
    bpy.context.view_layer.update()
    for emp, idx in hooks:
        h = co.modifiers.new('Hook_' + emp.name, 'HOOK'); h.object = emp; h.vertex_indices_set(idx)
        h.matrix_inverse = emp.matrix_world.inverted() @ co.matrix_world
    return co, lk
def arc(cu, cv, r, a0, a1, n=12):
    return [(cu + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cv + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(1, n)]
R_CH = 28.0
# X chain: lower run in a tray on the bottom cross members, upper run to the column foot plate
XF, KX, YXC = -132.0, 400.0, 150.0
def tray(m):
    m.box(-360, 700, 125, 175, fb + P, fb + P + 2, 'alu_plate', bev=0)
    for y0 in (125, 173):
        m.box(-360, 700, y0, y0 + 2, fb + P + 2, fb + P + 25, 'alu_plate', bev=0)
trayo = mnt(custom('XChain_Tray_2mm', cC, ['alu_plate'], tray, smooth=0), FR['BY%.1f' % WP[2]])
xm = xc - 20; xb = (XF + xm) / 2 + KX
bendX = empty('XChain_Bend', (xb, YXC, 130))
ptsX = [(0, 0), (xb - XF, 0)] + arc(xb - XF, 28, R_CH, -90, 90) + [(xb - XF, 56), (xm - XF, 56)]
xco, xlk = make_chain('XChain_15x30_R28', (XF, YXC, 102), ptsX, [(bendX, list(range(1, len(ptsX) - 1))), (RX, [len(ptsX) - 1])])
mnt(xlk, trayo); drv(bendX, 'location', 0, '(%.4f + (xc - 0.020)) / 2 + %.4f' % (XF / 1000, KX / 1000), xc=(RX, 'LOC_X'))
# Z chain: fixed end under the top plate's +Y arm, hanging U, moving end on the carriage
KZ, YZC = 742.0, 140.0
zm = cc + 150; zb = (ct + zm) / 2 - KZ
bendZ = empty('ZChain_Bend', (xc, YZC, zb), RX)
ptsZ = [(0, 0), (0, zb - ct)] + arc(R_CH, zb - ct, R_CH, 180, 360) + [(2 * R_CH, zb - ct), (2 * R_CH, zm - ct)]
zco, zlk = make_chain('ZChain_15x30_R28', (xc - 28, YZC, ct), ptsZ, [(bendZ, list(range(1, len(ptsZ) - 1))), (RZ, [len(ptsZ) - 1])], parent=RX)
mnt(zlk, topp, 1.0); drv(bendZ, 'location', 2, '(%.4f + zc + 0.150) / 2 - %.4f' % (ct / 1000, KZ / 1000), zc=(RZ, 'LOC_Z'))

# ======================= DRIVERS: counterweight, ropes, pulleys =======================
drv(cw, 'location', 2, '2.048 - zc', zc=(RZ, 'LOC_Z'))
for s in (-1, 1):
    drv(ropes[('CW', s)], 'scale', 2, 'zc - 0.216', zc=(RZ, 'LOC_Z'))
    drv(ropes[('Car', s)], 'scale', 2, '1.632 - zc', zc=(RZ, 'LOC_Z'))
    drv(ropeP[s], 'rotation_euler', 1, '%d * (zc - %.4f) / 0.0355' % (s, cc / 1000), zc=(RZ, 'LOC_Z'))
for ob in (pb, pt_, ib, it):
    drv(ob, 'rotation_euler', 2, '(xc - %.4f) / 0.015915' % (xc / 1000), xc=(RX, 'LOC_X'))


# ======================= INTENDED CONTACTS (not mounts, but meant to touch) =======================
okc('XDrive_Shaft_D20', 'XDrive_UCP204_Top')
okc('X_Belt_S5M_15_Bottom', 'X_Idler_S5M20T_Bottom', 'X_BeltClamp_Bottom')
okc('X_Belt_S5M_15_Top', 'X_Idler_S5M20T_Top', 'X_BeltClamp_Top')
okc('X_MotorBelt_HTD5M_15', 'X_Pulley_HTD5M20T_Motor')
okc('Z_Belt_HTD3M_9', 'Z_Idler_HTD3M20T', 'Z_BeltClamp')
okc('Y_DoublingBelt_GT2_6', 'Head_BeltAnchor', 'Y_BeltClamp_Finger')
for s in ('+Y', '-Y'):
    okc('Rope_D3_CW_' + s, 'Counterweight_Steel_15x190_3.5kg'); okc('Rope_D3_Car_' + s, 'Carriage_RopeEyes_M6')
okc('Slew_011.10.150_Outer', 'Theta_Pinion_m2_14T')          # meshing gears (tooth phase not modelled)
okc('Y_Rack_m1_230', 'Y_Pinion_m1_15T'); okc('Hatch_LeadScrew_T6x1', 'Hatch_ShutterNut_T6')
okc('XChain_15x30_R28', 'XChain_MovingTab'); okc('ZChain_15x30_R28', 'ZChain_MovingBracket')
bpy.context.view_layer.update()
blend = os.path.join(C.ROOT, "stacker.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend)
n_mount = sum(1 for o in bpy.data.objects if 'mount' in o.keys())
print("SAVED", blend, "objects", len(bpy.data.objects), "with mount", n_mount, "bins", sum(1 for o in bpy.data.objects if o.name.startswith('BIN_')))
