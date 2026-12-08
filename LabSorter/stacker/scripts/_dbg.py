import bpy
O = bpy.data.objects; o = O['Head_Ledges_Formed_3']
pts = sorted({(round(v.co.x * 1e3, 1), round(v.co.z * 1e3, 1)) for v in o.data.vertices if v.co.x < 0.1})
print("DBG ledge xz", pts)
print("DBG T_Head origin", tuple(round(c * 1e3, 1) for c in O['T_Head'].matrix_world.translation), "ledge loc", tuple(round(c*1e3,1) for c in o.location), "mpi ident", o.matrix_parent_inverse == o.matrix_parent_inverse.Identity(4))
