"""Shared Blender helpers for the stacker model: scene, photo-based PBR materials, mesh helpers, render views.
Run inside Blender 5.1 (bpy). All model lengths are in millimetres via mm(); Blender units are metres."""
import bpy, math, os
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
ACG = os.path.join(ASSETS, "ambientcg")
PH = os.path.join(ASSETS, "polyhaven")

def mm(*v):
    return v[0] / 1000.0 if len(v) == 1 else tuple(x / 1000.0 for x in v)

# ---------- scene ----------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.length_unit = 'MILLIMETERS'
    sc.render.engine = 'CYCLES'
    use_gpu()
    sc.cycles.samples = 96
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    return sc

def use_gpu():
    """OptiX on the GTX 1080. Call it after opening a saved .blend too: --factory-startup resets the device prefs."""
    sc = bpy.context.scene
    prefs = bpy.context.preferences.addons['cycles'].preferences
    try:
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    except Exception as e:
        print("GPU setup failed, CPU render:", e)

def collection(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = parent or bpy.context.scene.collection
    if c.name not in [x.name for x in p.children]:
        p.children.link(c)
    return c

def world_hdri(strength=1.0, rot_deg=0.0):
    w = bpy.data.worlds.new("World"); bpy.context.scene.world = w
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value[2] = math.radians(rot_deg)
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(os.path.join(PH, "studio_small_09_2k.hdr"), check_existing=True)
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = strength
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color']); nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

def floor(size=12.0):
    bpy.ops.mesh.primitive_plane_add(size=size)
    ob = bpy.context.object; ob.name = "Floor"
    ob.data.materials.append(mat_concrete_floor())
    return ob

# ---------- materials ----------
def _img(nt, path, non_color=True, proj='BOX', vec=None):
    n = nt.nodes.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(path, check_existing=True)
    if non_color:
        n.image.colorspace_settings.name = 'Non-Color'
    n.projection = proj; n.projection_blend = 0.2
    if vec is not None:
        nt.links.new(vec, n.inputs['Vector'])
    return n

def _base(name):
    m = bpy.data.materials.get(name)
    if m:
        return m, None, None, None
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes['Principled BSDF']
    return m, nt, p, nt.nodes['Material Output']

def _boxvec(nt, scale_m):
    """Object-space box projection: texture size in metres per tile, no UVs needed for hard-surface parts."""
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    s = 1.0 / scale_m
    mp.inputs['Scale'].default_value = (s, s, s)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    return mp.outputs['Vector']

def _acg(id_, kind):
    return os.path.join(ACG, id_, f"{id_}_2K-JPG_{kind}.jpg")

def _rough_from(nt, p, vec, id_, lo, hi):
    r = _img(nt, _acg(id_, 'Roughness'), vec=vec)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = lo; mr.inputs['To Max'].default_value = hi
    nt.links.new(r.outputs['Color'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], p.inputs['Roughness'])

def _normal_from(nt, p, vec, id_, strength):
    n = _img(nt, _acg(id_, 'NormalGL'), vec=vec)
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = strength
    nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], p.inputs['Normal'])

def mat_anodised_alu(name="Alu_ClearAnodised", tint=(0.80, 0.81, 0.82), rough=(0.28, 0.42), brush_scale=0.25):
    """Clear-anodised extrusion: metallic, satin; brushed-metal photo roughness + normal (Metal009) box-projected."""
    m, nt, p, _ = _base(name)
    if nt is None: return m
    vec = _boxvec(nt, brush_scale)
    p.inputs['Base Color'].default_value = (*tint, 1); p.inputs['Metallic'].default_value = 1.0
    _rough_from(nt, p, vec, 'Metal009', *rough)
    _normal_from(nt, p, vec, 'Metal009', 0.15)
    return m

def mat_black_anodised(name="Alu_BlackAnodised"):
    return mat_anodised_alu(name, tint=(0.025, 0.025, 0.028), rough=(0.32, 0.5))

def mat_ground_steel(name="Steel_Ground"):
    """Linear-guide rails, shafts: ground steel, low roughness from the chrome scan."""
    m, nt, p, _ = _base(name)
    if nt is None: return m
    vec = _boxvec(nt, 0.3)
    p.inputs['Base Color'].default_value = (0.62, 0.63, 0.64, 1); p.inputs['Metallic'].default_value = 1.0
    _rough_from(nt, p, vec, 'Metal009', 0.12, 0.25)
    _normal_from(nt, p, vec, 'Metal009', 0.05)
    return m

def mat_painted(name, rgb, rough=0.45, metallic=0.0, scratches=0.0):
    """Painted / powder-coated metal or moulded plastic with a scratch photo overlay in roughness."""
    m, nt, p, _ = _base(name)
    if nt is None: return m
    vec = _boxvec(nt, 0.2)
    p.inputs['Base Color'].default_value = (*rgb, 1); p.inputs['Metallic'].default_value = metallic
    sc = _img(nt, _acg('Scratches003', 'Color'), vec=vec)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough; mr.inputs['To Max'].default_value = rough + scratches
    nt.links.new(sc.outputs['Color'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], p.inputs['Roughness'])
    return m

def mat_plastic(name, rgb, rough=(0.35, 0.55)):
    m, nt, p, _ = _base(name)
    if nt is None: return m
    vec = _boxvec(nt, 0.15)
    p.inputs['Base Color'].default_value = (*rgb, 1)
    _rough_from(nt, p, vec, 'Plastic010', *rough)
    _normal_from(nt, p, vec, 'Plastic010', 0.2)
    return m

def mat_clear(name="PC_Clear", rgb=(0.95, 0.97, 1.0), rough=0.04, ior=1.585):
    """Clear polycarbonate / PS with a light smudge photo in roughness."""
    m, nt, p, _ = _base(name)
    if nt is None: return m
    vec = _boxvec(nt, 0.3)
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Transmission Weight'].default_value = 1.0; p.inputs['IOR'].default_value = ior
    sm = _img(nt, _acg('Smear002', 'Roughness'), vec=vec)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough; mr.inputs['To Max'].default_value = rough + 0.12
    nt.links.new(sm.outputs['Color'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], p.inputs['Roughness'])
    return m

def mat_rubber(name="Rubber_Black"):
    return mat_painted(name, (0.02, 0.02, 0.02), rough=0.7, scratches=0.1)

def mat_concrete_floor():
    m, nt, p, _ = _base("Floor_Concrete")
    if nt is None: return m
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (3, 3, 3)
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); vec = mp.outputs['Vector']
    d = _img(nt, os.path.join(PH, "concrete_floor_worn_001_diff_2k.jpg"), non_color=False, proj='FLAT', vec=vec)
    r = _img(nt, os.path.join(PH, "concrete_floor_worn_001_rough_2k.jpg"), proj='FLAT', vec=vec)
    n = _img(nt, os.path.join(PH, "concrete_floor_worn_001_nor_gl_2k.jpg"), proj='FLAT', vec=vec)
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nt.links.new(d.outputs['Color'], p.inputs['Base Color']); nt.links.new(r.outputs['Color'], p.inputs['Roughness'])
    nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], p.inputs['Normal'])
    return m

# ---------- mesh helpers ----------
def box(name, size_mm, loc_mm=(0, 0, 0), mat=None, coll=None, bevel_mm=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.object; ob.name = name
    ob.scale = mm(*size_mm); ob.location = mm(*loc_mm)
    bpy.ops.object.transform_apply(scale=True)
    if bevel_mm > 0:
        b = ob.modifiers.new("Bevel", 'BEVEL'); b.width = mm(bevel_mm); b.segments = 2; b.limit_method = 'ANGLE'
    _finish(ob, mat, coll)
    return ob

def cylinder(name, d_mm, h_mm, loc_mm=(0, 0, 0), rot_deg=(0, 0, 0), mat=None, coll=None, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=mm(d_mm / 2), depth=mm(h_mm))
    ob = bpy.context.object; ob.name = name
    ob.location = mm(*loc_mm); ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    _finish(ob, mat, coll)
    bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object, 'shade_auto_smooth') else None
    return ob

def _finish(ob, mat, coll):
    if mat is not None:
        ob.data.materials.append(mat)
    if coll is not None:
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        coll.objects.link(ob)

# ---------- cameras and renders ----------
def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def render_views(out_dir, views, target=(0, 0, 1.0), lens=35, samples=None, res=None):
    """views: {name: (x, y, z) camera position in metres}. Writes out_dir/<name>.png."""
    sc = bpy.context.scene
    if samples: sc.cycles.samples = samples
    if res: sc.render.resolution_x, sc.render.resolution_y = res
    cam_data = bpy.data.cameras.new("RenderCam"); cam_data.lens = lens
    cam = bpy.data.objects.new("RenderCam", cam_data); sc.collection.objects.link(cam); sc.camera = cam
    os.makedirs(out_dir, exist_ok=True)
    for name, pos in views.items():
        cam.location = Vector(pos); look_at(cam, target)
        sc.render.filepath = os.path.join(out_dir, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", sc.render.filepath)
    bpy.data.objects.remove(cam)
