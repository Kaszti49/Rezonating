# Collision sweep over the animation: every moving group against the static machine and against other moving groups.
# Run: blender -b --factory-startup ../stacker.blend --python sweep.py [-- --step 2]
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils.bvhtree import BVHTree
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
STEP = int(args[args.index('--step') + 1]) if '--step' in args else 2
INSET = 0.0002
sc = bpy.context.scene; O = bpy.data.objects
def animated(o):
    ad = o.animation_data
    return bool(ad and (ad.action or len(ad.drivers))) or any(m.type in ('HOOK', 'CURVE') for m in getattr(o, 'modifiers', []))
def group(o):
    p = o
    while p is not None:
        if animated(p): return p.name
        p = p.parent
    return None
meshes = [o for o in O if o.type == 'MESH' and not o.hide_render]
G = {}
for o in meshes:
    g = group(o)
    if g: G.setdefault(g, []).append(o)
static = [o for o in meshes if group(o) is None]
allowed = set()
for o in meshes:
    for t in [o.get('mount')] + str(o.get('ok_contact', '')).split(','):
        if t: allowed |= {(o.name, t), (t, o.name)}
def tris(obs, dg):
    V, T, owner = [], [], []
    for o in obs:
        ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
        mw = ev.matrix_world; n3 = mw.to_3x3().inverted().transposed(); b = len(V)
        V += [mw @ v.co - (n3 @ v.normal).normalized() * INSET for v in me.vertices]
        for t in me.loop_triangles:
            T.append((t.vertices[0] + b, t.vertices[1] + b, t.vertices[2] + b)); owner.append(o.name)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(V, T, epsilon=0.0), owner
sc.frame_set(sc.frame_start); dg = bpy.context.evaluated_depsgraph_get()
ST, ST_own = tris(static, dg)
print("SWEEP groups %d (%s)  static objects %d  frames %d..%d step %d" % (len(G), ', '.join(sorted(G)), len(static), sc.frame_start, sc.frame_end, STEP))
hits = {}
names = sorted(G)
for f in range(sc.frame_start, sc.frame_end + 1, STEP):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    TR = {g: tris(G[g], dg) for g in names}
    pairs = [(g, None) for g in names] + [(a, b) for i, a in enumerate(names) for b in names[i + 1:]]
    for a, b in pairs:
        ta, oa = TR[a]; tb, ob = (ST, ST_own) if b is None else TR[b]
        for i, j in ta.overlap(tb):
            k = (oa[i], ob[j])
            if k in allowed: continue
            h = hits.setdefault(k, [f, f, 0]); h[1] = f; h[2] += 1
print("SWEEP pairs %d" % len(hits))
for (a, b), (f0, f1, n) in sorted(hits.items(), key=lambda kv: -kv[1][2])[:80]:
    print("  %-40s x %-40s frames %4d-%4d  tris %d" % (a, b, f0, f1, n))
