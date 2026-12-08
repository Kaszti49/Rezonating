# Keyframes one full cycle on stacker.blend: fetch a drawer (pin re-grip), turn, present it at the hatch, put it back.
# Run after build.py:  blender -b --factory-startup ../stacker.blend --python anim.py [-- --bin R_C05_R12]
import sys, os, math, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Matrix
import common as C
L = json.load(open(os.path.join(C.ROOT, 'build', 'layout.json')))
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
BIN = args[args.index('--bin') + 1] if '--bin' in args else 'R_C05_R12'
FPS = 30
sc = bpy.context.scene; sc.render.fps = FPS
O = bpy.data.objects
RX, RZ, RT, RS1, RS2 = (O[n] for n in ('X_Column', 'Z_Carriage', 'T_Head', 'Y_Stage1', 'Y_Stage2'))
PIN = {'P': O['Pin_Plus'], 'C': O['Pin_Centre'], 'M': O['Pin_Minus']}
SH = O['Hatch_Shutter_ACM3']
XC0, CC0, HX = -60.0, 880.0, L['head_off_x']
B = {o.name: o.matrix_basis.copy() for o in (RX, RZ, RT, RS1, RS2, SH)}
print("BASE X %.1f  Z %.1f" % (RX.location.x * 1000, RZ.location.z * 1000))
assert abs(RX.location.x * 1000 - XC0) < 0.01 and abs(RZ.location.z * 1000 - CC0) < 0.01, "rig base is not where anim.py assumes"

# ---- target drawer and the moves that reach it ----
side, col, row = BIN[0], int(BIN.split('_C')[1][:2]), int(BIN.split('_R')[-1])
sgn = 1 if side == 'R' else -1
bx_, zt = L['bin_x'][col - 1], L['shelf_z'][row - 1]
DR = O['BIN_' + BIN]; CN = O['Contents_' + BIN]
XW, CW_ = bx_ - HX, zt - 90.0                          # ledge top (carriage + 90) level with the strip web
XH, CH = L['x_h_max'] - HX, L['hatch']['sill_z'] - 90.0
PIN_Y, GAP = 109.0, L['pin_in_gap']                  # pin offset on the finger, pin centre to drawer face
S_WALL = sgn * (L['drawer_front_y'] - GAP - PIN_Y)   # + pin (R wall) / - pin (L wall) in the wall drawer's clip gap
S_FAR = -sgn * 58.0                                  # deepest stroke toward the opposite wall (layout check)
S_NEXT = S_FAR + sgn * PIN_Y                          # next pin (C, then the far one) into the same clip gap
S_CEN = sgn * (PIN_Y - 100 - GAP)                     # far pin holds the drawer centred on the head (face at -100)
TH = 90.0 * sgn                                      # turns the drawer face toward +x (the hatch)
S_PUSH = -sgn * (L['hatch_push'] - PIN_Y)            # far pin at the hatch port
P1, P2 = ('P', 'M') if sgn > 0 else ('M', 'P')       # first grip, second grip
print("BIN", BIN, "x %.1f z %.1f | XW %.2f CW %.1f | s wall %.1f far %.1f next %.1f centre %.1f push %.2f th %.0f" % (bx_, zt, XW, CW_, S_WALL, S_FAR, S_NEXT, S_CEN, S_PUSH, TH))

st = dict(xc=XC0, cc=CC0, th=0.0, s=0.0, P=0.0, C=0.0, M=0.0, sh=0.0)
def regrip_in(a, b):                                  # pin a lets go, finger slides under the drawer, pin b takes the clip gap
    return [('drop',), (0.4, {a: 0}), (1.2, dict(s=S_NEXT)), (0.4, {b: 1}), ('grab', b)]
plan = [(0.6, {}),
        (2.6, dict(xc=XW, cc=CW_)), (0.9, dict(s=S_WALL)), (0.4, {P1: 1}), ('grab', P1),
        (1.8, dict(s=S_FAR))] + regrip_in(P1, 'C') + [(1.6, dict(s=S_FAR))] + regrip_in('C', P2) + [(0.8, dict(s=S_CEN)),
        (3.2, dict(xc=XH, cc=CH, th=TH)), (0.9, dict(sh=1)), (1.8, dict(s=S_PUSH)),
        (1.6, {}),                                    # presented: face flush with the panel, clip outside
        (1.8, dict(s=S_CEN)), (0.9, dict(sh=0)),
        (3.2, dict(xc=XW, cc=CW_, th=0)), (0.8, dict(s=S_NEXT)),
        ('drop',), (0.4, {P2: 0}), (1.2, dict(s=S_FAR)), (0.4, {'C': 1}), ('grab', 'C'), (1.6, dict(s=S_NEXT)),
        ('drop',), (0.4, {'C': 0}), (1.2, dict(s=S_FAR)), (0.4, {P1: 1}), ('grab', P1), (1.8, dict(s=S_WALL)),
        ('drop',), (0.4, {P1: 0}), (0.9, dict(s=0.0)), (2.6, dict(xc=XC0, cc=CC0)), (0.6, {})]
def ease(u):
    return u * u * u * (u * (6 * u - 15) + 10)           # smootherstep: zero speed and acceleration at both ends
frames, events, f = [], [], 1
for step in plan:
    if isinstance(step[0], str):
        events.append((f, step)); continue
    dur, tgt = step; n = max(1, round(dur * FPS)); a = dict(st)
    for i in range(1, n + 1):
        u = ease(i / n)
        frames.append({k: a[k] + (tgt.get(k, a[k]) - a[k]) * u for k in st})
    st.update(tgt); f += n
frames.insert(0, dict(xc=XC0, cc=CC0, th=0.0, s=0.0, P=0.0, C=0.0, M=0.0, sh=0.0))
N = len(frames)
sc.frame_start, sc.frame_end = 1, N
print("FRAMES", N, "seconds %.1f" % (N / FPS))

SPIN = {}                                               # object -> (base basis, function(frame state) -> angle)
def add_spin(name, fn):
    o = O.get(name)
    if o: SPIN[name] = (o.matrix_basis.copy(), fn)
add_spin('Theta_Pinion_m2_14T', lambda q: -math.radians(q['th']) * 105 / 14)
add_spin('Y_Pinion_m1_15T', lambda q: (q['s'] / 2) / 7.5)
for n in ('Z_Pulley_HTD3M20T', 'Z_Idler_HTD3M20T'):
    add_spin(n, lambda q: (q['cc'] - CC0) / 9.55)
for n in ('XDrive_Shaft_D20', 'X_Pulley_HTD5M20T_Driven', 'X_Pulley_HTD5M20T_Motor'):
    add_spin(n, lambda q: (q['xc'] - XC0) / 15.915)
add_spin('Hatch_LeadScrew_T6x1', lambda q: q['sh'] * 125 * 2 * math.pi)   # T6x1: 1 mm per turn

def key(o, M, prev):
    o.matrix_basis = M
    if prev is not None:
        o.rotation_euler = M.to_euler('XYZ', prev)
    o.keyframe_insert('location'); o.keyframe_insert('rotation_euler')
    return o.rotation_euler.copy()
prev = {}
for fi, q in enumerate(frames, start=1):
    sc.frame_current = fi
    T = lambda x, y, z: Matrix.Translation((x / 1000, y / 1000, z / 1000))
    for o, M in ((RX, T(q['xc'] - XC0, 0, 0) @ B[RX.name]),
                 (RZ, T(0, 0, q['cc'] - CC0) @ B[RZ.name]),
                 (RT, B[RT.name] @ Matrix.Rotation(math.radians(q['th']), 4, 'Z')),
                 (RS1, B[RS1.name] @ T(0, q['s'] / 2, 0)),
                 (RS2, B[RS2.name] @ T(0, q['s'] / 2, 0)),
                 (SH, T(0, 0, 125 * q['sh']) @ B[SH.name])):
        prev[o.name] = key(o, M, prev.get(o.name))
    for k, p in PIN.items():
        p.rotation_euler = (0, math.radians(90) * (1 - q[k]), 0); p.keyframe_insert('rotation_euler')
    for n, (M0, fn) in SPIN.items():
        prev[n] = key(O[n], M0 @ Matrix.Rotation(fn(q), 4, 'Z'), prev.get(n))

# ---- reference drawer path: rigid with the top stage while a pin holds it, resting otherwise ----
CN.parent = DR; CN.matrix_parent_inverse = DR.matrix_world.inverted()
ev_at = {}
for fe, ev in events:
    ev_at.setdefault(fe, []).append(ev)
held, off, Mdr = None, None, DR.matrix_world.copy()
REF = []
pd = None
for fi in range(1, N + 1):
    sc.frame_set(fi)
    for ev in ev_at.get(fi, []):
        if ev[0] == 'grab':
            held = ev[1]; off = RS2.matrix_world.inverted() @ Mdr
        else:
            held = None
    if held:
        Mdr = RS2.matrix_world @ off
    REF.append(Mdr.copy())
    DR.matrix_world = Mdr
    if pd is not None: DR.rotation_euler = Mdr.to_euler('XYZ', pd)
    DR.keyframe_insert('location'); DR.keyframe_insert('rotation_euler'); pd = DR.rotation_euler.copy()
DR['ref_path'] = [list(M.translation) for M in REF]
sc['cycle'] = json.dumps(dict(bin=BIN, frames=N, events=[(fe, ev[0], ev[1] if len(ev) > 1 else '') for fe, ev in events]))
r0, r_h = REF[0].translation * 1000, max(REF, key=lambda M: M.translation.x).translation * 1000
print("DRAWER start (%.1f, %.1f, %.1f)  furthest +x (%.1f, %.1f, %.1f)  end error %.3f mm" % (*r0, *r_h, (REF[-1].translation - REF[0].translation).length * 1000))
sc.frame_set(1)
OUT = args[args.index('--out') + 1] if '--out' in args else bpy.data.filepath
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("ANIM SAVED", OUT)
