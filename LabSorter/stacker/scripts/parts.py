"""Real-product part generators for the stacker. Inputs in mm; meshes come out in metres at the part's local origin.
Each function documents its local frame. Values follow BOM-research.md ([C] checked, [E] estimated).
Built with bmesh (no booleans): holes are inner loops of extruded sections, so every part is one clean mesh."""
import math
import bpy, bmesh
from mathutils import Vector, Matrix
import common as C

TAU = 2 * math.pi
_MESH_CACHE = {}
MAT = {}

# ---------------- materials ----------------
def mats():
    if MAT:
        return MAT
    M = MAT
    M['alu'] = C.mat_anodised_alu()
    M['alu_plate'] = C.mat_anodised_alu("Alu_Plate", tint=(0.86, 0.87, 0.88), rough=(0.18, 0.32), brush_scale=0.4)
    M['alu_black'] = C.mat_black_anodised()
    M['steel'] = C.mat_ground_steel()
    M['black_oxide'] = C.mat_painted("Steel_BlackOxide", (0.035, 0.035, 0.038), 0.38, 0.85, 0.1)
    M['zinc'] = C.mat_painted("Steel_Zinc", (0.62, 0.64, 0.68), 0.3, 1.0, 0.15)
    M['plastic_black'] = C.mat_plastic("PA_Black", (0.018, 0.018, 0.02), rough=(0.45, 0.6))
    M['seal_red'] = C.mat_plastic("Seal_Red", (0.45, 0.03, 0.02), rough=(0.4, 0.55))
    M['brass'] = C.mat_painted("Brass", (0.78, 0.56, 0.25), 0.3, 1.0, 0.1)
    M['motor'] = C.mat_painted("Motor_Black", (0.025, 0.025, 0.027), 0.42, 0.35, 0.12)
    M['lam'] = C.mat_painted("Motor_Laminations", (0.22, 0.22, 0.23), 0.35, 1.0, 0.05)
    M['cast_grey'] = C.mat_painted("Cast_GreyPaint", (0.16, 0.17, 0.18), 0.55, 0.1, 0.25)
    M['rubber'] = C.mat_rubber()
    M['belt'] = C.mat_rubber("Belt_Black")
    M['petg'] = C.mat_plastic("PETG_Grey", (0.08, 0.085, 0.09), rough=(0.25, 0.4))
    M['petg_orange'] = C.mat_plastic("PETG_Orange", (0.85, 0.28, 0.03), rough=(0.25, 0.4))
    M['drawer'] = C.mat_clear("Drawer_ClearPS", rgb=(0.985, 0.99, 1.0), rough=0.03, ior=1.59)
    M['label'] = C.mat_plastic("Label_Paper", (0.86, 0.86, 0.82), rough=(0.6, 0.75))
    M['ink'] = C.mat_plastic("Label_Ink", (0.01, 0.01, 0.01), rough=(0.5, 0.6))
    M['pc'] = C.mat_clear("PC_Window", rgb=(0.95, 0.97, 0.98), rough=0.02)
    M['acm'] = C.mat_painted("ACM_White", (0.86, 0.87, 0.88), 0.28, 0.0, 0.04)
    M['chain'] = C.mat_plastic("Chain_PA_Black", (0.02, 0.02, 0.022), rough=(0.4, 0.55))
    M['pcb'] = C.mat_painted("PCB_Green", (0.02, 0.16, 0.07), 0.35)
    M['pcb_black'] = C.mat_painted("PCB_Black", (0.01, 0.01, 0.012), 0.3)
    M['copper'] = C.mat_painted("Tin_Pads", (0.75, 0.76, 0.78), 0.25, 1.0)
    M['psu'] = C.mat_anodised_alu("PSU_Alu", tint=(0.72, 0.73, 0.74), rough=(0.32, 0.48))
    M['terminal_green'] = C.mat_plastic("Terminal_Green", (0.05, 0.35, 0.12))
    M['yellow'] = C.mat_plastic("Estop_Yellow", (0.85, 0.62, 0.02), rough=(0.25, 0.4))
    M['red'] = C.mat_plastic("Estop_Red", (0.55, 0.02, 0.02), rough=(0.2, 0.35))
    M['cw'] = C.mat_painted("Steel_CW_Black", (0.05, 0.05, 0.055), 0.5, 0.6, 0.3)
    M['wire_rope'] = C.mat_painted("WireRope", (0.55, 0.56, 0.58), 0.35, 1.0)
    M['cable'] = C.mat_plastic("Cable_PVC_Grey", (0.12, 0.13, 0.14), rough=(0.45, 0.55))
    M['duct'] = C.mat_plastic("Duct_Grey", (0.42, 0.43, 0.44), rough=(0.45, 0.6))
    M['diffuser'] = C.mat_plastic("Diffuser_Opal", (0.92, 0.92, 0.9), rough=(0.3, 0.4))
    led = bpy.data.materials.get("LED_4000K") or bpy.data.materials.new("LED_4000K")
    led.use_nodes = True
    pl = led.node_tree.nodes['Principled BSDF']
    pl.inputs['Base Color'].default_value = (0.95, 0.93, 0.9, 1)
    pl.inputs['Emission Color'].default_value = (1.0, 0.87, 0.74, 1)
    pl.inputs['Emission Strength'].default_value = 12.0
    M['led'] = led
    return M

# ---------------- bmesh helpers (all mm) ----------------
class Mesh:
    """Collects geometry in mm with a material slot per piece."""
    def __init__(self, mat_keys):
        self.bm = bmesh.new(); self.keys = list(mat_keys)
    def _tag(self, before, key):
        mi = self.keys.index(key)
        new = [f for f in self.bm.faces if f not in before]
        for f in new:
            f.material_index = mi
        return new
    def box(self, x0, x1, y0, y1, z0, z1, key, bev=0.0):
        before = set(self.bm.faces)
        m = Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)) @ Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1))
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m)
        if bev > 0:
            vs = set(r['verts']); es = [e for e in self.bm.edges if e.verts[0] in vs and e.verts[1] in vs]
            bmesh.ops.bevel(self.bm, geom=es, offset=bev, offset_type='OFFSET', segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
        return self._tag(before, key)
    def cyl(self, r, z0, z1, key, c=(0, 0), segs=32, r2=None, axis='Z', rot=None):
        """Cylinder (or cone, r2) along local Z from z0 to z1 at centre c, then optional axis swap / rotation matrix."""
        before = set(self.bm.faces)
        m = Matrix.Translation((c[0], c[1], (z0 + z1) / 2))
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r if r2 is None else r2, depth=z1 - z0, matrix=m)
        self._orient(res['verts'], axis, rot)
        return self._tag(before, key)
    def sphere(self, r, c, key, segs=16):
        before = set(self.bm.faces)
        bmesh.ops.create_uvsphere(self.bm, u_segments=segs, v_segments=segs // 2, radius=r, matrix=Matrix.Translation(c))
        return self._tag(before, key)
    def prism(self, outer, z0, z1, key, holes=(), axis='Z', rot=None):
        """Polygon (x, y) list extruded along local Z from z0 to z1; holes are inner loops."""
        before = set(self.bm.faces); bm = self.bm
        loops = [outer] + [h for h in holes]
        edges, vall = [], []
        for lp in loops:
            vs = [bm.verts.new((x, y, z0)) for x, y in lp]; vall += vs
            for i in range(len(vs)):
                edges.append(bm.edges.new((vs[i], vs[(i + 1) % len(vs)])))
        if holes:
            res = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)   # dissolve makes bridged n-gons that mis-triangulate across the hole
            faces = [g for g in res['geom'] if isinstance(g, bmesh.types.BMFace)]
        else:
            faces = [bm.faces.new(vall)]
        ext = bmesh.ops.extrude_face_region(bm, geom=faces)
        nv = [g for g in ext['geom'] if isinstance(g, bmesh.types.BMVert)]
        bmesh.ops.translate(bm, verts=nv, vec=(0, 0, z1 - z0))
        new_faces = [f for f in bm.faces if f not in before]
        bmesh.ops.recalc_face_normals(bm, faces=new_faces)
        allv = set(vall) | set(nv)
        self._orient(list(allv), axis, rot)
        return self._tag(before, key)
    def _orient(self, verts, axis, rot):
        m = Matrix.Identity(4)
        if axis == 'X':      # local Z -> X (y stays y)
            m = Matrix.Rotation(math.pi / 2, 4, 'Y')
        elif axis == 'Y':    # local Z -> Y
            m = Matrix.Rotation(-math.pi / 2, 4, 'X')
        if rot is not None:
            m = rot @ m
        if m != Matrix.Identity(4):
            bmesh.ops.transform(self.bm, matrix=m, verts=verts)
    def transform(self, m, faces=None):
        vs = set(v for f in faces for v in f.verts) if faces else self.bm.verts
        bmesh.ops.transform(self.bm, matrix=m, verts=list(vs))
    def finish(self, name, coll=None, smooth_deg=32):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts, dist=0.0005)
        bmesh.ops.scale(self.bm, vec=(0.001, 0.001, 0.001), verts=self.bm.verts)
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free()
        for k in self.keys:
            me.materials.append(mats()[k])
        if smooth_deg:
            me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(smooth_deg))
        return me

def obj(name, me, coll, loc_mm=(0, 0, 0), rot=(0, 0, 0)):
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    ob.location = C.mm(*loc_mm); ob.rotation_euler = rot
    return ob

def cached(key, builder):
    """One mesh per key: identical parts become linked duplicates."""
    me = _MESH_CACHE.get(key)
    if me is None:
        me = builder(); _MESH_CACHE[key] = me
    return me

# ---------------- 2D sections ----------------
def circle(r, n=32, c=(0, 0), a0=0.0):
    return [(c[0] + r * math.cos(a0 + TAU * i / n), c[1] + r * math.sin(a0 + TAU * i / n)) for i in range(n)]

def rrect(w, h, r, n=4, c=(0, 0)):
    """Rounded rectangle, counter-clockwise."""
    pts = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            t = math.radians(a + 90 * i / n)
            pts.append((c[0] + cx + r * math.cos(t), c[1] + cy + r * math.sin(t)))
    return pts

def chamfer_sq(s, ch):
    a = s / 2
    return [(a, -a + ch), (a, a - ch), (a - ch, a), (-a + ch, a), (-a, a - ch), (-a, -a + ch), (-a + ch, -a), (a - ch, -a)]

def teeth(z, ra, rf, root_w=0.36, tip_w=0.28, rp=None):
    """Toothed outline (gear or timing pulley). root_w / tip_w: fraction of the pitch angle."""
    p = TAU / z; rp = rp or (ra + rf) / 2; pts = []
    for i in range(z):
        a0 = i * p; ct = a0 + p / 2
        for a, r in ((a0 - root_w * p / 2, rf), (a0 + root_w * p / 2, rf), (ct - p / 4, rp), (ct - tip_w * p / 2, ra),
                     (ct + tip_w * p / 2, ra), (ct + p / 4, rp)):
            pts.append((r * math.cos(a), r * math.sin(a)))
    return pts

SLOT8 = [(4.1, 0), (4.1, -2.5), (7.4, -2.5), (7.4, -6.0), (3.0, -11.5), (-3.0, -11.5), (-7.4, -6.0), (-7.4, -2.5), (-4.1, -2.5), (-4.1, 0)]

def profile_section(w, h):
    """Slot-8 40-series outline, w x h (multiples of 40), centred. One slot per 40 mm on every face, corner radius 1.5."""
    r = 1.5; pts = []
    def edge(p0, p1, n_slots):
        # walk from p0 to p1 along one face; slots open outward (to the right of the walk direction for CCW)
        (x0, y0), (x1, y1) = p0, p1; L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L; nx, ny = uy, -ux       # outward normal for CCW walk
        out = []
        for k in range(n_slots):
            s = (k + 0.5) * L / n_slots
            for (sx, sy) in SLOT8:
                # SLOT8 x runs across the slot (along the face), y is depth (negative = into the profile)
                t = s - sx
                out.append((x0 + ux * t + nx * sy, y0 + uy * t + ny * sy))
        return out
    hw, hh = w / 2, h / 2
    # build CCW: right face (up), top face (left), left face (down), bottom face (right) with rounded corners
    def arc(cx, cy, a0):
        return [(cx + r * math.cos(math.radians(a0 + 90 * i / 3)), cy + r * math.sin(math.radians(a0 + 90 * i / 3))) for i in range(4)]
    pts += edge((hw, -hh), (hw, hh), int(h // 40))
    pts += arc(hw - r, hh - r, 0)
    pts += edge((hw, hh), (-hw, hh), int(w // 40))
    pts += arc(-hw + r, hh - r, 90)
    pts += edge((-hw, hh), (-hw, -hh), int(h // 40))
    pts += arc(-hw + r, -hh + r, 180)
    pts += edge((-hw, -hh), (hw, -hh), int(w // 40))
    pts += arc(hw - r, -hh + r, 270)
    return pts

# ---------------- extrusions ----------------
def profile(name, x0, x1, y0, y1, z0, z1, coll):
    """Slot-8 aluminium extrusion filling the box; the longest side is the extrusion axis. Linked dup per size."""
    d = [x1 - x0, y1 - y0, z1 - z0]; ax = d.index(max(d)); L = d[ax]
    sec = [d[i] for i in range(3) if i != ax]
    key = ("prof", round(L, 1))
    rot = (0, 0, 0)
    if ax == 0:      # rotY 90: local z -> x, local x -> -z
        me = cached(key + ("x", round(d[2]), round(d[1])), lambda: _prof_mesh(d[2], d[1], L, name))
        rot = (0, math.pi / 2, 0)
    elif ax == 1:    # rotX -90: local z -> y, local y -> -z
        me = cached(key + ("y", round(d[0]), round(d[2])), lambda: _prof_mesh(d[0], d[2], L, name))
        rot = (-math.pi / 2, 0, 0)
    else:
        me = cached(key + ("z", round(d[0]), round(d[1])), lambda: _prof_mesh(d[0], d[1], L, name))
    return obj(name, me, coll, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), rot)

def _unused():
    if False:
        me = cached(key + ("x",), lambda: _prof_mesh(d[2], d[1], L, name))
        rot = (0, math.pi / 2, 0)
    elif ax == 1:
        me = cached(key + ("y",), lambda: _prof_mesh(d[0], d[2], L, name))
        rot = (-math.pi / 2, 0, 0)
    else:
        me = cached(key + ("z",), lambda: _prof_mesh(d[0], d[1], L, name))
    return obj(name, me, coll, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), rot)

def _prof_mesh(sx, sy, L, name):
    m = Mesh(['alu']); m.prism(profile_section(sx, sy), -L / 2, L / 2, 'alu')
    return m.finish("Prof_%dx%d_L%.0f" % (sx, sy, L))

def end_cap(name, w, h, coll):
    """PA end cap, 3 mm, local: back face on z=0, cap toward +z, section w (x) x h (y)."""
    def build():
        m = Mesh(['plastic_black']); m.prism(rrect(w, h, 2.0), 0, 2.2, 'plastic_black')
        m.prism(rrect(w - 2, h - 2, 1.6), 2.2, 3.0, 'plastic_black')
        return m.finish("EndCap_%dx%d" % (w, h))
    return obj(name, cached(("cap", w, h), build), coll)

def corner_bracket(name, coll):
    """Die-cast 4040 angle bracket (Misumi HBLFSN8-type), 40 x 40 x 40 legs, 4.5 mm walls, with two M8 button heads.
    Local: inner corner on the origin, legs along +x (on the z=0 face) and +z (on the x=0 face), width along y (+-20)."""
    def build():
        m = Mesh(['alu', 'black_oxide'])
        t = 4.5
        m.box(0, 40, -20, 20, 0, t, 'alu', bev=0.6)
        m.box(0, t, -20, 20, 0, 40, 'alu', bev=0.6)
        for yy in (-17.5, 17.5):     # side gussets
            m.prism([(t, -t), (t, -38), (38, -t)], yy - 2.5, yy + 2.5, 'alu', axis='Y')
        for c in ((24, 0), ):
            m.cyl(7.0, t, t + 4.4, 'black_oxide', c=c, segs=24)
        m.cyl(7.0, t, t + 4.4, 'black_oxide', c=(0, 0), segs=24, rot=Matrix.Translation((0, 0, 24)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
        return m.finish("CornerBracket_4040")
    return obj(name, cached("bracket4040", build), coll)

# ---------------- linear guides ----------------
def hgr15_rail(name, length, coll):
    """HIWIN HGR15R: 15 x 15, M4 counterbores at P 60, E 20 [C]. Local: along +x from 0..L, bottom z=0, centred y."""
    m = Mesh(['steel', 'black_oxide'])
    sec = [(-7.5, 0), (7.5, 0), (7.5, 9.6), (6.4, 10.8), (7.5, 12.0), (7.5, 14.4), (6.9, 15.0), (-6.9, 15.0), (-7.5, 14.4), (-7.5, 12.0), (-6.4, 10.8), (-7.5, 9.6)]
    _rail(m, sec, length, 'steel')
    n = int((length - 40) // 60) + 1
    for i in range(n):
        x = 20 + i * 60
        m.cyl(3.75, 14.1, 15.02, 'black_oxide', c=(x, 0), segs=20)      # counterbore shadow
    return obj(name, m.finish(name), coll)

def _rail(m, sec, length, key):
    """sec in (y, z); extrude along +x 0..length."""
    f = m.prism(sec, 0, length, key)       # in local: x=y_sec, y=z_sec, z=along
    # map (a, b, c) -> (c, a, b): along->x, y_sec->y, z_sec->z
    rot = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    m.transform(rot, f)

def hgh15_block(name, coll):
    """HIWIN HGH15CA [C]: H 28 (rail bottom to top), H1 4.3, W 34, L 61.4, body 39.4. Local: centred on x (along rail), y,
    rail bottom z=0."""
    def build():
        m = Mesh(['steel', 'plastic_black', 'seal_red', 'brass', 'black_oxide'])
        U = [(-17, 4.3), (17, 4.3), (17, 28), (-17, 28), (-17, 4.3), (-7.9, 4.3)]
        body = [(-17, 4.3), (-7.9, 4.3), (-7.9, 15.6), (7.9, 15.6), (7.9, 4.3), (17, 4.3), (17, 28), (-17, 28)]
        f = m.prism(body, -19.7, 19.7, 'steel'); m.transform(Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), f)
        cap = [(-16.2, 5.3), (-7.9, 5.3), (-7.9, 15.6), (7.9, 15.6), (7.9, 5.3), (16.2, 5.3), (16.2, 26.5), (-16.2, 26.5)]
        seal = [(-15.5, 5.6), (-7.7, 5.6), (-7.7, 15.4), (7.7, 15.4), (7.7, 5.6), (15.5, 5.6), (15.5, 25.0), (-15.5, 25.0)]
        for s in (-1, 1):
            a, b = sorted((s * 19.7, s * 28.2))
            f = m.prism(cap, a, b, 'plastic_black'); m.transform(Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), f)
            a, b = sorted((s * 28.2, s * 30.7))
            f = m.prism(seal, a, b, 'seal_red'); m.transform(Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), f)
        # grease nipple on the -x end
        m.cyl(2.5, -36.0, -30.7, 'brass', c=(0, 0), segs=12, rot=Matrix.Translation((0, 0, 18)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
        m.sphere(2.2, (-37.2, 0, 18), 'brass', segs=12)
        for x in (-13, 13):       # 4 x M4 tapped holes (dark)
            for y in (-13, 13):
                m.cyl(2.0, 27.6, 28.05, 'black_oxide', c=(x, y), segs=12)
        return m.finish("HGH15CA")
    return obj(name, cached("hgh15", build), coll)

def mgn12_rail(name, length, coll):
    """MGNR12: 12 wide x 8 high, M3 counterbores at P 25 [C]. Local: along +x 0..L, bottom z=0, centred y."""
    m = Mesh(['steel', 'black_oxide'])
    sec = [(-6, 0), (6, 0), (6, 5.0), (5.2, 5.8), (6, 6.6), (6, 7.6), (5.6, 8), (-5.6, 8), (-6, 7.6), (-6, 6.6), (-5.2, 5.8), (-6, 5.0)]
    _rail(m, sec, length, 'steel')
    n = int((length - 10) // 25) + 1
    for i in range(n):
        x = 12.5 + i * 25
        if x > length - 5: break
        m.cyl(3.0, 7.1, 8.02, 'black_oxide', c=(x, 0), segs=16)
    return obj(name, m.finish(name), coll)

def mgn12h_block(name, coll):
    """MGN12H [C]: H 13, W 27, L 45.4. Local: centred x/y, rail bottom z=0."""
    def build():
        m = Mesh(['steel', 'plastic_black', 'seal_red', 'black_oxide'])
        body = [(-13.5, 3), (-6.4, 3), (-6.4, 8.6), (6.4, 8.6), (6.4, 3), (13.5, 3), (13.5, 13), (-13.5, 13)]
        cap = [(-12.8, 3.6), (-6.4, 3.6), (-6.4, 8.6), (6.4, 8.6), (6.4, 3.6), (12.8, 3.6), (12.8, 12.2), (-12.8, 12.2)]
        R = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        m.transform(R, m.prism(body, -16.2, 16.2, 'steel'))
        for s in (-1, 1):
            a, b = sorted((s * 16.2, s * 21.7)); m.transform(R, m.prism(cap, a, b, 'plastic_black'))
            a, b = sorted((s * 21.7, s * 22.7)); m.transform(R, m.prism(cap, a, b, 'seal_red'))
        for x in (-10, 10):
            for y in (-10, 10):
                m.cyl(1.6, 12.6, 13.05, 'black_oxide', c=(x, y), segs=10)
        return m.finish("MGN12H")
    return obj(name, cached("mgn12h", build), coll)

# ---------------- motors ----------------
def nema(name, size, body_l, coll, back=None, shaft_l=None):
    """Stepper motor. size 23 or 17. Local: mounting face on z=0, body toward -z, shaft toward +z, centred x/y.
    back: None, 'encoder' (closed-loop cover) or 'brake' (24 V brake + encoder)."""
    key = ("nema", size, body_l, back, shaft_l)
    def build():
        sq, holes, boss, bh, sd, sl, ch = {23: (57.0, 47.14, 38.1, 1.6, 8.0, 21.0, 5.0), 17: (42.3, 31.0, 22.0, 2.0, 5.0, 24.0, 4.0),
                                          11: (28.2, 23.0, 22.0, 1.5, 5.0, 20.0, 2.5)}[size]
        sl = shaft_l or sl
        m = Mesh(['motor', 'lam', 'steel', 'black_oxide', 'plastic_black', 'cable'])
        fl = {23: 7.0, 17: 6.0, 11: 4.0}[size]
        holes_l = [circle({23: 2.6, 17: 1.7, 11: 1.3}[size], 12, (sx * holes / 2, sy * holes / 2)) for sx in (-1, 1) for sy in (-1, 1)]
        m.prism(chamfer_sq(sq, ch), -fl, 0, 'motor', holes=holes_l)
        enc = {'encoder': 20.0, 'brake': 38.0}.get(back, 0.0)
        stack_l = body_l - 2 * fl - enc
        m.prism(chamfer_sq(sq - 0.8, ch + 0.4), -fl - stack_l, -fl, 'lam')
        for i in range(int(stack_l // 3)):          # lamination ribs
            z = -fl - 1.5 - i * 3
            m.prism(chamfer_sq(sq - 0.2, ch + 0.1), z - 0.35, z + 0.35, 'lam')
        m.prism(chamfer_sq(sq, ch), -2 * fl - stack_l, -fl - stack_l, 'motor')
        z_back = -2 * fl - stack_l
        if back:
            m.box(-sq / 2 + 1, sq / 2 - 1, -sq / 2 + 1, sq / 2 - 1, z_back - enc, z_back, 'plastic_black', bev=1.5)
            if back == 'brake':
                m.cyl(sq * 0.42, z_back - enc + 20, z_back, 'steel', segs=40)
        m.cyl(boss / 2, 0, bh, 'motor', segs=40)
        m.cyl(sd / 2, bh, bh + sl, 'steel', segs=20)
        m.cyl(sd / 2 + 0.5, -2, 0.01, 'steel', segs=20)
        for sx in (-1, 1):                      # screws holding the caps
            for sy in (-1, 1):
                m.cyl({23: 2.6, 17: 1.6, 11: 1.2}[size], z_back - 0.8, z_back, 'black_oxide', c=(sx * holes / 2, sy * holes / 2), segs=12)
        # cable exit on +y side near the back
        zc = (z_back - enc / 2) if back else (-fl - stack_l / 2)
        m.box(-7, 7, sq / 2 - 0.5, sq / 2 + 5, zc - 5, zc + 5, 'plastic_black', bev=1)
        m.cyl(3.0, sq / 2 + 5, sq / 2 + 14, 'cable', c=(0, 0), segs=12, rot=Matrix.Translation((0, 0, zc)) @ Matrix.Rotation(-math.pi / 2, 4, 'X'))
        return m.finish("NEMA%d_%d_%s" % (size, body_l, back))
    return obj(name, cached(key, build), coll)

# ---------------- slewing ring, gears, pulleys ----------------
def slew_ring(coll):
    """011.10.150 four-point contact slewing ring, external teeth m2 z105 [C]: OD 214 (tip), ID 100, H 30.
    Returns (inner, outer). Local: axis z, inner ring z 0..28 (bolted below), outer ring z 2..30 (bolted above)."""
    mi = Mesh(['steel', 'black_oxide'])
    holes_i = [circle(4.5, 14, (62.5 * math.cos(TAU * k / 8 + TAU / 16), 62.5 * math.sin(TAU * k / 8 + TAU / 16))) for k in range(8)]
    mi.prism(circle(75, 96), 0, 28, 'steel', holes=[circle(50, 96)[::-1]] + [h[::-1] for h in holes_i])
    inner = obj("Slew_011.10.150_Inner", mi.finish("SlewInner"), coll)
    mo = Mesh(['steel', 'plastic_black'])
    holes_o = [circle(4.5, 14, (90 * math.cos(TAU * k / 8 + TAU / 16), 90 * math.sin(TAU * k / 8 + TAU / 16))) for k in range(8)]
    mo.prism(teeth(105, 107.0, 102.5, 0.42, 0.26, rp=105.0), 2, 30, 'steel', holes=[circle(76, 96)[::-1]] + [h[::-1] for h in holes_o])
    mo.prism(circle(76.4, 96), 9, 23, 'plastic_black', holes=[circle(74.6, 96)[::-1]])      # seal in the gap
    outer = obj("Slew_011.10.150_Outer", mo.finish("SlewOuter", smooth_deg=20), coll)
    return inner, outer

def pinion(name, z, mod, face, hub_d, hub_l, bore, coll):
    """Spur pinion. Local: axis z, teeth z 0..face, hub below (z -hub_l..0)."""
    def build():
        m = Mesh(['steel', 'black_oxide'])
        rp = z * mod / 2
        m.prism(teeth(z, rp + mod, rp - 1.25 * mod, 0.40, 0.26, rp=rp), 0, face, 'steel', holes=[circle(bore / 2, 16)[::-1]])
        m.prism(circle(hub_d / 2, 32), -hub_l, 0, 'steel', holes=[circle(bore / 2, 16)[::-1]])
        m.cyl(2.0, -hub_l / 2 - 2, -hub_l / 2 + 2, 'black_oxide', c=(0, 0), segs=10, rot=Matrix.Translation((hub_d / 2 - 0.5, 0, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
        return m.finish(name)
    return obj(name, cached(("pinion", z, mod, face, hub_d, hub_l, bore), build), coll)

def pulley(name, z, pitch, face, bore, coll, flanges=True, hub=(0, 0)):
    """Timing pulley (S5M / HTD3M / HTD5M). Local: axis z, toothed face z 0..face, flanges just outside, hub below."""
    def build():
        m = Mesh(['alu', 'black_oxide'])
        pd = z * pitch / math.pi; od = pd - (1.14 if pitch == 5 else 0.76); depth = 1.91 if pitch == 5 else 1.17
        m.prism(teeth(z, od / 2, od / 2 - depth, 0.48, 0.42), 0, face, 'alu', holes=[circle(bore / 2, 20)[::-1]])
        if flanges:
            for a, b in ((-1.2, 0), (face, face + 1.2)):
                m.prism(circle(od / 2 + 2.5, 48), a, b, 'alu', holes=[circle(bore / 2, 20)[::-1]])
        if hub[1]:
            m.prism(circle(hub[0] / 2, 40), -1.2 - hub[1], -1.2, 'alu', holes=[circle(bore / 2, 20)[::-1]])
            for ang in (0, 90):
                a = math.radians(ang)
                m.cyl(1.6, 0, 1.0, 'black_oxide', c=(0, 0), segs=10,
                      rot=Matrix.Translation((math.cos(a) * hub[0] / 2, math.sin(a) * hub[0] / 2, -1.2 - hub[1] / 2)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
        return m.finish(name)
    return obj(name, cached(("pulley", z, pitch, face, bore, flanges, hub), build), coll)

def belt_loop(name, length_c, pd, width, pitch, coll, pd2=None):
    """Closed timing belt around two pulleys whose axes are local z, centres at x=0 and x=length_c.
    The belt band stands z 0..width. Teeth on the inside at the given pitch."""
    pd2 = pd2 or pd
    r1, r2 = pd / 2, pd2 / 2
    t_back = 1.5 if pitch == 5 else 1.2; th = 1.91 if pitch == 5 else 1.17
    land1, land2 = r1 - 0.6, r2 - 0.6
    # straight runs between circles of equal radius (pd2 = pd for our loops)
    per = 2 * length_c + math.pi * (land1 + land2)
    n = max(8, round(per / pitch)); step = per / n
    def at(s, off):
        """Point at arc length s along the land line, offset by off outward."""
        s %= per
        if s < length_c:
            return (s, -(land1 + off) if False else -(land1 + off))
        s -= length_c
        if s < math.pi * land2:
            a = -math.pi / 2 + s / land2
            return (length_c + (land2 + off) * math.cos(a), (land2 + off) * math.sin(a))
        s -= math.pi * land2
        if s < length_c:
            return (length_c - s, land1 + off)
        s -= length_c
        a = math.pi / 2 + s / land1
        return ((land1 + off) * math.cos(a), (land1 + off) * math.sin(a))
    inner = []
    for i in range(n):
        s0 = i * step
        for frac, off in ((0.0, 0.0), (0.18, 0.0), (0.28, -th), (0.72, -th), (0.82, 0.0)):
            inner.append(at(s0 + frac * step, off))
    outer = [at(per * k / 240, t_back) for k in range(240)]
    m = Mesh(['belt']); m.prism(outer, 0, width, 'belt', holes=[inner[::-1]])
    return obj(name, m.finish(name, smooth_deg=0), coll)

# ---------------- bearings ----------------
def ucp204(name, coll):
    """UCP204 pillow block (d 20, H 33.3, L 127, J 95, A 38, H2 65) [C typical JIS]. Local: base bottom on z=0, length along
    x, shaft axis along y at z = 33.3."""
    def build():
        m = Mesh(['cast_grey', 'steel', 'brass', 'black_oxide'])
        base = rrect(127, 38, 6)
        slots = [rrect(17, 11.5, 5.7, 3, (sx * 47.5, 0)) for sx in (-1, 1)]
        m.prism(base, 0, 14, 'cast_grey', holes=[s[::-1] for s in slots])
        R = Matrix.Translation((0, 0, 33.3)) @ Matrix.Rotation(-math.pi / 2, 4, 'X')
        m.prism(circle(32.0, 48), -16, 16, 'cast_grey', rot=R)
        m.box(-22, 22, -16, 16, 10, 33.3, 'cast_grey', bev=3)
        m.prism(circle(23.5, 40), -15.5, 15.5, 'steel', holes=[circle(10.0, 24)[::-1]], rot=R)       # insert inner ring + collar
        m.prism(circle(16.5, 32), -15.5, -25.5, 'steel', holes=[circle(10.0, 24)[::-1]], rot=R)
        m.cyl(1.8, 0, 2.0, 'black_oxide', c=(0, 0), segs=10, rot=Matrix.Translation((0, -20.5, 33.3 + 16.5)))
        m.cyl(2.2, 64.0, 68.0, 'brass', c=(0, 0), segs=10)
        m.sphere(2.0, (0, 0, 69), 'brass', segs=10)
        for sx in (-1, 1):            # M10 hex bolts + washers in the slots
            m.cyl(10.0, 14, 16, 'zinc' if False else 'black_oxide', c=(sx * 47.5, 0), segs=6)
            m.cyl(8.0, 16, 22.4, 'black_oxide', c=(sx * 47.5, 0), segs=6)
        return m.finish("UCP204")
    return obj(name, cached("ucp204", build), coll)

# ---------------- fasteners ----------------
def screw(name, kind, d, coll):
    """Fastener head only (the shank is hidden in the part). Local: bearing face on z=0, head toward +z.
    kind: 'shcs' socket cap, 'bhcs' button head, 'hex' hex bolt with washer."""
    def build():
        m = Mesh(['black_oxide', 'zinc'])
        if kind == 'shcs':
            m.prism(circle(0.75 * d, 24), 0, d, 'black_oxide', holes=[])
            m.prism(circle(0.45 * d, 6, a0=0), d - 0.05, d + 0.02, 'zinc')     # socket shown as a darker hex face
        elif kind == 'bhcs':
            m.cyl(0.95 * d, 0, 0.25 * d, 'black_oxide', segs=24)
            m.cyl(0.95 * d, 0.25 * d, 0.55 * d, 'black_oxide', segs=24, r2=0.6 * d)
        else:
            m.cyl(1.0 * d, 0, 0.18 * d, 'zinc', segs=24)
            m.prism(circle(0.92 * d, 6), 0.18 * d, 0.85 * d, 'zinc')
        return m.finish("Screw_%s_M%d" % (kind, d))
    return obj(name, cached(("screw", kind, d), build), coll)

def levelling_foot(name, coll):
    """M12 levelling foot (Misumi ADPSN-type) with Ø50 nylon base and rubber pad, 50 mm to the frame. Local: floor z=0."""
    def build():
        m = Mesh(['rubber', 'plastic_black', 'zinc'])
        m.cyl(25, 0, 3, 'rubber', segs=40); m.cyl(25, 3, 12, 'plastic_black', segs=40, r2=21)
        m.sphere(7, (0, 0, 14), 'zinc', segs=16)
        m.cyl(6, 14, 50, 'zinc', segs=20)
        m.prism(circle(10.5, 6), 40, 47, 'zinc')
        return m.finish("LevellingFoot_M12")
    return obj(name, cached("foot", build), coll)

# ---------------- drawer ----------------
def drawer_mesh():
    """F3-style clear drawer [E] 200 deep x 128 wide x 72 tall, walls 1.8 mm, thicker front with label window, plus the
    printed PETG pull clip. Local: drawer floor at z=0, front face at y=0 facing -y, body toward +y, centred x."""
    def build():
        m = Mesh(['drawer', 'label', 'petg_orange', 'ink'])
        W, D, H, t = 128.0, 200.0, 72.0, 1.8
        # floor and walls (open top), slight draft by making the top rim 1 mm wider
        m.box(-W / 2, W / 2, 0, D, 0, t, 'drawer', bev=0.6)
        for sx in (-1, 1):
            a, b = sorted((sx * W / 2, sx * (W / 2 - t)))
            m.box(a, b, 0, D, 0, H - 4, 'drawer', bev=0.5)
            a, b = sorted((sx * (W / 2 + 0.8), sx * (W / 2 - t)))
            m.box(a, b, 0, D, H - 4, H, 'drawer', bev=0.5)        # top rim
        m.box(-W / 2, W / 2, D - t, D, 0, H - 4, 'drawer', bev=0.5)
        # front: 3 mm face with a finger scoop at the top and a label window
        m.box(-W / 2, W / 2, 0, 3.0, 0, H, 'drawer', bev=0.8)
        m.box(-W / 2 + 18, W / 2 - 18, -1.2, 0.0, 26, 30, 'drawer', bev=0.3)            # label rail
        m.box(-W / 2 + 18, W / 2 - 18, -1.2, 0.0, 52, 56, 'drawer', bev=0.3)
        m.box(-W / 2 + 19, W / 2 - 19, -0.6, 0.0, 30, 52, 'label')
        for j, (x0, x1) in enumerate(((-38, -14), (-10, 6), (10, 34))):                # printed code bars
            m.box(x0, x1, -0.62, -0.6, 37, 45, 'ink')
        # PETG clip (custom part): plate on the face, two arms, bar 10 mm off the face, z 2..18
        cw = 60.0
        m.box(-cw / 2, cw / 2, -2.0, 0.0, 2, 22, 'petg_orange', bev=0.4)
        for sx in (-1, 1):
            a, b = sorted((sx * cw / 2, sx * (cw / 2 - 4)))
            m.box(a, b, -14.0, -2.0, 2, 18, 'petg_orange', bev=0.4)
        m.box(-cw / 2, cw / 2, -14.0, -10.0, 2, 18, 'petg_orange', bev=0.5)
        return m.finish("Drawer_F3_Clip")
    return cached("drawer", build)

def contents_meshes():
    """Three content variants (small parts in bags / loose screws / reel stubs), local like drawer_mesh."""
    def bags():
        m = Mesh(['label', 'zinc'])
        for i, (x, y, w, d) in enumerate(((-30, 40, 50, 70), (28, 60, 55, 80), (-20, 125, 70, 60))):
            m.box(x - w / 2, x + w / 2, y - d / 2, y + d / 2, 1.8, 6 + 2 * i, 'label', bev=2.5)
        return m.finish("Contents_Bags")
    def screws():
        m = Mesh(['zinc', 'black_oxide']); import random; rnd = random.Random(4)
        for i in range(70):
            x, y = rnd.uniform(-55, 55), rnd.uniform(10, 190); a = rnd.uniform(0, math.pi)
            R = Matrix.Translation((x, y, 3.6)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y')
            k = 'zinc' if i % 3 else 'black_oxide'
            m.cyl(1.5, -8, 8, k, segs=8, rot=R); m.cyl(2.8, 8, 10.5, k, segs=10, rot=R)
        return m.finish("Contents_Screws")
    def reels():
        m = Mesh(['plastic_black', 'pcb', 'label'])
        for i, y in enumerate((50, 110, 160)):
            m.cyl(22, 1.8, 10, 'plastic_black', c=(-25, y), segs=32); m.box(10, 50, y - 18, y + 18, 1.8, 3.4, 'pcb', bev=0.5)
            m.box(12, 48, y - 16, y + 16, 3.4, 4.0, 'label')
        return m.finish("Contents_Reels")
    return [cached("c_bags", bags), cached("c_screws", screws), cached("c_reels", reels)]

# ---------------- shelving ----------------
def shelf_strip_mesh(length, depth=205.0):
    """Formed 1.5 mm 5052 strip: 10 mm front flange down, web, 20 mm back flange up. Local: along x 0..length,
    web top z=0 (= drawer floor), front edge y=0, back y=depth."""
    def build():
        m = Mesh(['alu_plate'])
        d = depth
        sec = [(0, -10), (0, 0), (d - 1.5, 0), (d - 1.5, 20), (d, 20), (d, -1.5), (1.5, -1.5), (1.5, -10)]
        _rail(m, sec, length, 'alu_plate')
        return m.finish("ShelfStrip_L%.0f_D%.0f" % (length, d), smooth_deg=0)
    return cached(("strip", round(length, 1), round(depth, 1)), build)
