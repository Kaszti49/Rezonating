# Mount audit + static interference check for stacker.blend.
# Run: blender -b --factory-startup ../stacker.blend --python audit.py [-- --overlap]
import sys, bpy, bmesh
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get()
TREES, VERTS, INSET = {}, {}, {}
INSET_M = 0.0002                                       # 0.2 mm: faces that only touch don't count as interference
def tree(ob):
    if ob.name not in TREES:
        ev = ob.evaluated_get(dg)
        try:
            me = ev.to_mesh()
        except RuntimeError:
            TREES[ob.name] = None; return None
        mw = ev.matrix_world
        vs = [mw @ v.co for v in me.vertices]
        me.calc_loop_triangles()                       # proper triangulation: n-gons with holes (belt sides) must not fan across the hole
        ps = [tuple(t.vertices) for t in me.loop_triangles]
        smp = list(vs)                                   # corners + points every 4 mm along edges (crossing bars touch mid-edge)
        for e in me.edges:
            a, b = vs[e.vertices[0]], vs[e.vertices[1]]
            n = int((b - a).length / 0.004)
            smp += [a.lerp(b, k / (n + 1)) for k in range(1, n + 1)]
        nm3 = mw.to_3x3().inverted().transposed()
        vin = [vs[i] - (nm3 @ v.normal).normalized() * INSET_M for i, v in enumerate(me.vertices)]
        ev.to_mesh_clear()
        TREES[ob.name] = BVHTree.FromPolygons(vs, ps, epsilon=0.0) if ps else None
        INSET[ob.name] = BVHTree.FromPolygons(vin, ps, epsilon=0.0) if ps else None
        VERTS[ob.name] = smp
    return TREES[ob.name]
def gap(a, b):
    ta, tb = tree(a), tree(b)
    if ta is None or tb is None:
        return None
    best = 1e9
    for src, t in ((VERTS[a.name], tb), (VERTS[b.name], ta)):
        for v in src:
            hit = t.find_nearest(v, best)
            if hit[0] is not None and hit[3] < best:
                best = hit[3]
                if best < 1e-5: return 0.0
    return best * 1000.0
fails, ok, skipped = [], 0, []
for ob in bpy.data.objects:
    if 'mount' not in ob.keys() or ob.type not in ('MESH', 'CURVE'):
        continue
    tgt, tol = ob['mount'], float(ob.get('mount_tol', 0.3))
    if tgt == 'Floor':
        tree(ob); zmin = min(v.z for v in VERTS[ob.name]) * 1000
        (ok := ok + 1) if abs(zmin) <= tol else fails.append((abs(zmin), ob.name, 'Floor', tol)); continue
    t = bpy.data.objects.get(tgt)
    if t is None:
        skipped.append((ob.name, tgt)); continue
    g = gap(ob, t)
    if g is None:
        skipped.append((ob.name, tgt)); continue
    if g <= tol: ok += 1
    else: fails.append((g, ob.name, tgt, tol))
fails.sort(reverse=True)
print("MOUNT ok %d  fail %d  skipped %d" % (ok, len(fails), len(skipped)))
for g, a, b, tol in fails[:60]:
    print("  GAP %8.2f mm  %-44s -> %s (tol %.1f)" % (g, a, b, tol))
for a, b in skipped[:20]:
    print("  SKIP", a, "->", b)
if '--overlap' in sys.argv:
    obs = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and tree(o) is not None]
    mounts = {(o.name, o['mount']) for o in obs if 'mount' in o.keys()}
    mounts |= {(o.name, t) for o in obs for t in str(o.get('ok_contact', '')).split(',') if t}
    hits = []
    for i, a in enumerate(obs):
        for b in obs[i + 1:]:
            if (a.name, b.name) in mounts or (b.name, a.name) in mounts:
                continue
            n = len(INSET[a.name].overlap(INSET[b.name]))
            if n: hits.append((n, a.name, b.name))
    hits.sort(reverse=True)
    print("OVERLAP pairs %d" % len(hits))
    for n, a, b in hits[:150]:
        print("  %5d  %-44s x %s" % (n, a, b))
