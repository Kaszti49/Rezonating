import bpy
for n in ('X_Column','Z_Carriage','T_Head','Y_Stage1','Y_Stage2','Pin_Minus','Counterweight_Steel_15x190_3.5kg','Hatch_Shutter_ACM3','BIN_R_C05_R12','Rope_D3_Car_+Y','Z_Belt_HTD3M_9','Slew_011.10.150_Outer_','Head_Base_8'):
    o = bpy.data.objects.get(n)
    print('RIG', n, o and o.type, o and o.parent and o.parent.name, o and bool(o.animation_data and o.animation_data.action), o and len(o.constraints))
print('RIG names', [o.name for o in bpy.data.objects if o.name.startswith(('Slew','Head_','Y_Fin','Z_Belt','Column'))])
print('RIG cams', bpy.context.scene.render.engine, bpy.context.scene.unit_settings.scale_length)
