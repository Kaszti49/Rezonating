import bpy
sc = bpy.context.scene
print("Q engine", sc.render.engine, "samples", sc.cycles.samples, "camera", sc.camera and sc.camera.name, "frames", sc.frame_start, sc.frame_end, "rb", sc.rigidbody_world is not None and sc.rigidbody_world.point_cache.is_baked)
print("Q cams", [o.name for o in bpy.data.objects if o.type == 'CAMERA'])
