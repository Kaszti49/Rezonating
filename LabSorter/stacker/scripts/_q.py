import bpy
for n in ('Frame_Bot_Y_4040_x68','Frame_Top_Y_4040_x68','XRail_Bottom_4080','XChain_Tray_2mm'):
    o = bpy.data.objects[n]
    from mathutils import Vector
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    print("BB", n, [round(min(v[i] for v in bb)*1000,1) for i in range(3)], [round(max(v[i] for v in bb)*1000,1) for i in range(3)])
print("BYS", sorted(o.name for o in bpy.data.objects if o.name.startswith('Frame_Bot_Y')))
