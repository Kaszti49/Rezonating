# Throwaway: build every part once in a row and render it (critic loop on the parts library).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import math, bpy, common as C, parts as PT
C.reset_scene(); C.world_hdri(1.0, 30); C.floor()
co = C.collection("Parts"); x = [0.0]
def put(ob, w, z=0.0, rot=None):
    ob.location = C.mm(x[0] + w / 2, 0, z)
    if rot: ob.rotation_euler = rot
    x[0] += w + 30
    return ob
put(PT.profile("p4040", 0, 40, -20, 20, 0, 160, co), 40)
put(PT.profile("p4080", 0, 80, -20, 20, 0, 160, co), 80)
ob = PT.profile("p40160", 0, 40, -80, 80, 0, 160, co); ob.location.x = (x[0] + 20) / 1000; x[0] += 70
put(PT.corner_bracket("br", co), 50, 0)
put(PT.end_cap("cap", 40, 40, co), 40, 0, (math.pi / 2, 0, 0))
r = PT.hgr15_rail("hgr", 200, co); r.location = C.mm(x[0], 0, 0); put(PT.hgh15_block("hgh", co), 0, 0); r2 = PT.hgh15_block("hgh2", co); r2.location = C.mm(x[0] + 100, 0, 0); x[0] += 230
r = PT.mgn12_rail("mgn", 120, co); r.location = C.mm(x[0], 0, 0); b = PT.mgn12h_block("mgnb", co); b.location = C.mm(x[0] + 60, 0, 0); x[0] += 150
put(PT.nema("n23", 23, 135, co, back='encoder'), 60, 160)
put(PT.nema("n23b", 23, 137.5, co, back='brake'), 60, 160)
put(PT.nema("n17", 17, 60, co, back='encoder'), 45, 80)
put(PT.nema("n17p", 17, 20, co), 45, 30)
i, o = PT.slew_ring(co); i.location = C.mm(x[0] + 107, 0, 0); o.location = i.location; x[0] += 244
put(PT.pinion("pin", 14, 2, 20, 20, 16, 5, co), 32, 16)
put(PT.pulley("pul", 20, 5, 17, 20, co, hub=(24, 8)), 40, 12)
b = PT.belt_loop("belt", 150, 31.83, 15, 5, co); b.location = C.mm(x[0] + 20, 0, 40); x[0] += 200
put(PT.ucp204("ucp", co), 127)
for k, kind in enumerate(('shcs', 'bhcs', 'hex')): put(PT.screw("s" + kind, kind, 8, co), 20)
put(PT.levelling_foot("foot", co), 50)
d = PT.obj("drawer", PT.drawer_mesh(), co); d.location = C.mm(x[0] + 64, -100, 0); 
c = PT.obj("cont", PT.contents_meshes()[1], co); c.location = d.location; x[0] += 160
s = PT.obj("strip", PT.shelf_strip_mesh(150), co); s.location = C.mm(x[0], -100, 20); x[0] += 170
print("PARTS OK", len(bpy.data.objects), "width", x[0])
out = os.path.join(C.ROOT, "renders", "tmp")
C.render_views(out, {"parts_b": (2.05, -0.75, 0.35)}, target=(2.05, -0.03, 0.03), lens=35, samples=48, res=(2000, 900))
C.render_views(out, {"parts_c": (0.72, -0.28, 0.16)}, target=(0.72, 0, 0.01), lens=50, samples=48, res=(1600, 800))
