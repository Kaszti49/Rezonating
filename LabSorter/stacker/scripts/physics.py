# Rigid-body drawer: Bullet pushes the cycle's drawer with the real pins, ledges, strip and sill; compares it to the
# reference path from anim.py. Run after anim.py:  blender -b --factory-startup ../stacker.blend --python physics.py [-- --out X.blend]
import sys, os, json, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Matrix
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = args[args.index('--out') + 1] if '--out' in args else bpy.data.filepath
TR = [int(args[args.index('--trace') + 1]), int(args[args.index('--trace') + 2]), int(args[args.index('--trace') + 3])] if '--trace' in args else None
SUB = int(args[args.index('--sub') + 1]) if '--sub' in args else 60
sc = bpy.context.scene; O = bpy.data.objects
cyc = json.loads(sc['cycle']); BIN = cyc['bin']; N = cyc['frames']
DR = O['BIN_' + BIN]
REF = [Vector(p) for p in DR['ref_path']]
sc.frame_set(1)
DR.animation_data_clear()
DR.matrix_world = DR.matrix_world.copy()
# Bullet puts a compound's centre of mass at the object origin; the drawer's origin is its front-bottom edge, which
# overhangs the strip by 10 mm, so it would tip off. Move the origin to the body centre, keep the children in place.
OFF = Vector((0, 0.100, 0.036))
kids = {c: c.matrix_world.copy() for c in DR.children}
DR.data.transform(Matrix.Translation(-OFF)); DR.matrix_world = DR.matrix_world @ Matrix.Translation(OFF)
for c, M in kids.items():
    c.matrix_parent_inverse.identity(); c.matrix_world = M
if sc.rigidbody_world is None:
    bpy.ops.rigidbody.world_add()
W = sc.rigidbody_world
W.substeps_per_frame, W.solver_iterations = SUB, 60
W.point_cache.frame_start, W.point_cache.frame_end = 1, N
coll = bpy.data.collections.new('RigidBody_Colliders'); sc.collection.children.link(coll)
def rb(o, kind, shape, animated=False, friction=0.3, mass=1.0):
    r = o.rigid_body
    if r is None:
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.rigidbody.object_add(type=kind)
        o.select_set(False)
        r = o.rigid_body
    if W.collection is None:
        W.collection = bpy.data.collections.new('RigidBodyWorld')
    if o.name not in W.collection.objects:
        W.collection.objects.link(o)
    r.type, r.collision_shape, r.friction, r.restitution = kind, shape, friction, 0.0
    r.use_margin, r.collision_margin = True, 0.0002
    r.linear_damping, r.angular_damping = 0.05, 0.1
    if kind == 'PASSIVE': r.kinematic = animated
    else: r.mass = mass
    return r
# drawer as a compound of boxes in its own frame: body, clip plate, two arms, bar (mm, drawer_mesh)
BOXES = {'Body': (-64, 64, 0, 200, 0, 72), 'ClipPlate': (-30, 30, -2, 0, 2, 22), 'ArmL': (-30, -26, -14, -2, 2, 18),
         'ArmR': (26, 30, -14, -2, 2, 18), 'Bar': (-30, 30, -14, -10, 2, 18)}
for k, (x0, x1, y0, y1, z0, z1) in BOXES.items():
    me = bpy.data.meshes.new('DRC_' + k); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=((x1 - x0) / 1000, (y1 - y0) / 1000, (z1 - z0) / 1000), verts=bm.verts)
    bm.to_mesh(me); bm.free()
    c = O.new('DRC_' + k, me); coll.objects.link(c); c.hide_render = True; c.display_type = 'WIRE'
    c.parent = DR; c.matrix_parent_inverse.identity()
    c.location = Vector(((x0 + x1) / 2000, (y0 + y1) / 2000, (z0 + z1) / 2000)) - OFF
    rb(c, 'ACTIVE', 'BOX', friction=0.3)
rb(DR, 'ACTIVE', 'COMPOUND', mass=0.35, friction=0.3)
# colliders: what the drawer can touch in this cycle
tag, col, row = BIN.split('_'); ci, ri = int(col[1:]) - 1, int(row[1:])
sgn = '+Y' if tag == 'R' else '-Y'
strip = O['Strip_%s_S%d_R%02d' % (sgn, ci // 3 + 1, ri)]
def nearest_stop():
    best, bo = 1e9, None
    for o in O:
        if not o.name.startswith('RearStop_' + sgn): continue
        c = o.matrix_world @ (sum((Vector(v) for v in o.bound_box), Vector()) / 8)
        d = (c - (DR.matrix_world @ (Vector((0, 0.196, 0.007)) - OFF))).length
        if d < best: best, bo = d, o
    return bo
stop = nearest_stop()
# Box proxies in each part's own mesh frame (mm), parented to it: triangle-mesh colliders snag the sliding drawer on
# internal edges (a 7 mm hop during the turn), and convex hulls of the formed ledge would fill its guide corner.
# The finger is not a collider: it runs 2 mm under the drawer and never carries it.
def proxy(src, tag, x0, x1, y0, y1, z0, z1, anim):
    me = bpy.data.meshes.new('RBP_' + tag); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=((x1 - x0) / 1000, (y1 - y0) / 1000, (z1 - z0) / 1000), verts=bm.verts)
    bm.to_mesh(me); bm.free()
    p = O.new('RBP_' + tag, me); coll.objects.link(p); p.hide_render = True; p.display_type = 'WIRE'
    p.parent = src; p.matrix_parent_inverse.identity()
    p.location = ((x0 + x1) / 2000, (y0 + y1) / 2000, (z0 + z1) / 2000)
    rb(p, 'PASSIVE', 'BOX', animated=anim, friction=0.3)
LG = O['Head_Ledges_Formed_3']
for tag, (xw0, xw1, xs0, xs1) in (('LedgeL', (62.6, 65.0, 65.0, 81.6)), ('LedgeR', (194.2, 196.6, 177.6, 194.2))):
    proxy(LG, tag + '_Wall', xw0, xw1, -115, 115, 928, 978, True)
    proxy(LG, tag + '_Shelf', xs0, xs1, -115, 115, 967, 970, True)
proxy(strip, 'Strip_Web', 0, 402, 0, 200, -1.5, 0, False)
proxy(strip, 'Strip_Upstand', 0, 402, 198.5, 200, 0, 20, False)
proxy(strip, 'Strip_Lip', 0, 402, 0, 1.5, -10, 0, False)
rb(stop, 'PASSIVE', 'MESH', friction=0.3)                    # a hull of the bent stop pushed the drawer 2.9 mm off its seat
rb(O['Hatch_Sill_6'], 'PASSIVE', 'BOX', friction=0.3)
for k in ('Pin_Plus', 'Pin_Centre', 'Pin_Minus'):
    rb(O[k + '_Flap_4x5'], 'PASSIVE', 'CONVEX_HULL', animated=True, friction=0.2)
rb(O['Hatch_Shutter_ACM3'], 'PASSIVE', 'CONVEX_HULL', animated=True)
print("PHYS bin", BIN, "frames", N, "substeps", SUB, "strip", strip.name, "stop", stop.name)
bpy.ops.ptcache.free_bake_all()
err, worst = [], (0, 0)
for f in range(1, N + 1):
    sc.frame_set(f)
    p = DR.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world @ -OFF   # the original origin, as in ref_path
    e = (p - REF[f - 1]).length * 1000
    err.append(e)
    if e > worst[0]: worst = (e, f)
    if f % 100 == 0: print("  frame %4d  err %.2f mm" % (f, e))
    if TR and TR[0] <= f <= TR[1] and f % TR[2] == 0:
        d = (p - REF[f - 1]) * 1000; rot = DR.matrix_world.to_euler()
        print("  TRACE %4d  d (%.1f, %.1f, %.1f)  rot (%.1f, %.1f, %.1f) deg  s2y %.1f" % (f, *d, *(math.degrees(a) for a in rot), O['Y_Stage2'].matrix_world.translation.y * 1000))
ok = worst[0] < 5.0
print("PHYS max error %.2f mm at frame %d, end error %.2f mm -> %s" % (worst[0], worst[1], err[-1], 'PASS' if ok else 'FAIL'))
for fe, kind, pin in cyc['events']:
    print("  event %-4s %-2s frame %4d  err %.2f mm" % (kind, pin, fe, err[min(fe, N) - 1]))
if ok:
    bpy.ops.ptcache.bake_all(bake=True)
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("PHYS SAVED", OUT)
