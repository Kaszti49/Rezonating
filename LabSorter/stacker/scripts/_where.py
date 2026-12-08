import bpy, sys
sys.path.insert(0, '.')
import audit as A
from mathutils import Vector
for a, b in (('Z_Belt_HTD3M_9', 'Z_Motor_NEMA23_Brake_23E1KBK20'),):
    A.tree(bpy.data.objects[a]); A.tree(bpy.data.objects[b])
    prs = A.INSET[a].overlap(A.INSET[b])
    ea = bpy.data.objects[a].evaluated_get(A.dg); ma = ea.to_mesh()
    for i, j in prs[:6]:
        p = ma.polygons[i]
        print("BELT", len(p.vertices), [[round(x * 1000, 1) for x in (ea.matrix_world @ ma.vertices[v].co)] for v in p.vertices][:6])
