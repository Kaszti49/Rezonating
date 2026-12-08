"""Final renders of ../stacker.blend (after build, anim, physics).
Run: blender -b --factory-startup ../stacker.blend --python render.py -- stills [samples]   (Cycles, OptiX)
     blender -b --factory-startup ../stacker.blend --python render.py -- video [step]       (EEVEE, 1280x720 mp4)"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, common as C
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
which = args[0] if args else "stills"
sc = bpy.context.scene; O = bpy.data.objects
cyc = json.loads(sc['cycle']); DR = O['BIN_' + cyc['bin']]
REF = DR['ref_path']
f_grab = next(fe for fe, k, p in cyc['events'] if k == 'grab')
f_present = max(range(len(REF)), key=lambda i: REF[i][0]) + 1
f_hold = [fe for fe, k, p in cyc['events'] if k == 'grab'][2]
f_turn = (f_hold + f_present) // 2 - 40
NEAR = ('Panel_Front_-Y', 'Panel_Roof', 'BIN_L_', 'Contents_L_', 'Strip_-Y', 'Angle_-Y', 'Upright_3mm_-Y', 'RearStop_-Y')
def show(cut):
    for o in O:
        if o.name.startswith(('DRC_', 'RBP_')): o.hide_render = True; continue
        o.hide_render = o.name.startswith(NEAR) if cut else o.name.startswith(('Panel_Front_-Y', 'Panel_Roof'))
out = os.path.join(C.ROOT, "renders", "final")
print("FRAMES grab %d turn %d present %d" % (f_grab, f_turn, f_present))
if which == "stills":
    C.use_gpu(); samples = int(args[1]) if len(args) > 1 else 128
    V = [('01_overview', 1, (1.9, -3.3, 2.3), (0.0, 0.0, 0.95), 28, False),
         ('02_grab_at_wall', f_grab + 6, 'H', (0.30, -0.42, 0.22), (0.0, 0.14, 0.06), 30, True),
         ('03_turning', f_turn, (1.6, -2.6, 1.9), (0.3, 0.0, 1.0), 30, True),
         ('04_presented_outside', f_present + 20, (1.75, -0.45, 1.2), (1.0, 0.0, 1.0), 35, False),
         ('05_head_detail', f_hold + 10, 'H', (0.40, -0.48, 0.30), (0.0, 0.0, 0.06), 32, True)]
    only = args[2].split(',') if len(args) > 2 else None
    V = [v if v[2] != 'H' else v for v in V]
    for v in V:
        if only and v[0][:2] not in only: continue
        if v[2] == 'H': name, fr, _, cam, tgt, lens, cut = v
        else: name, fr, cam, tgt, lens, cut = v
        for f in range(1, fr + 1): sc.frame_set(f)          # step through so the rigid-body cache is evaluated in order
        if v[2] == 'H':                                       # camera placed relative to the head at that frame
            h = O['T_Head'].matrix_world.translation
            cam = tuple(h[i] + cam[i] for i in range(3)); tgt = tuple(h[i] + tgt[i] for i in range(3))
        show(cut)
        C.render_views(out, {name: cam}, target=tgt, lens=lens, samples=samples, res=(1600, 1000))
else:
    step = int(args[1]) if len(args) > 1 else 1
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: sc.render.engine = eng; break
        except TypeError: pass
    sc.eevee.taa_render_samples = 32
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 720, 100
    sc.frame_step = step
    show(True)
    cam_data = bpy.data.cameras.new("VideoCam"); cam_data.lens = 26
    cam = O.new("VideoCam", cam_data); sc.collection.objects.link(cam); sc.camera = cam
    from mathutils import Vector
    cam.location = Vector((1.75, -2.55, 1.75)); C.look_at(cam, (0.25, 0.0, 1.02))
    os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = os.path.join(out, "frames", "f_")
    print("VIDEO engine", sc.render.engine, "frames", sc.frame_start, sc.frame_end, "step", step)
    bpy.ops.render.render(animation=True)
    print("VIDEO DONE")
