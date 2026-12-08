"""Stacker v2 blockout: every part at its real size and position from layout.py, simple shapes, real materials.
Run: blender -b --factory-startup --python build.py [-- --render]
Saves ../stacker.blend. The machine is a rig of empties: X_Column -> Z_Carriage -> T_Head -> Y_Stage1 -> Y_Stage2 -> pins."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Matrix
import common as C
import layout as LY
L = LY.L
mm = C.mm

def B(name, x0, x1, y0, y1, z0, z1, mat, coll, bevel=0.0):
    """Box from min/max corners in mm."""
    return C.box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), mat=mat, coll=coll, bevel_mm=bevel)

def empty(name, loc_mm, coll, parent=None):
    e = bpy.data.objects.new(name, None); e.empty_display_size = 0.05
    coll.objects.link(e); e.location = mm(*loc_mm)
    if parent: set_parent(e, parent)
    return e

def set_parent(ob, parent):
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy(); ob.parent = parent; ob.matrix_world = mw

def kids(parent, obs):
    for o in obs: set_parent(o, parent)

# ---------------- build ----------------
C.reset_scene(); C.world_hdri(0.8, rot_deg=40); C.floor(14)
M = dict(alu=C.mat_anodised_alu(), black=C.mat_black_anodised(), steel=C.mat_ground_steel(),
         motor=C.mat_painted("Motor_Black", (0.03, 0.03, 0.03), 0.45, 0.4, 0.15),
         plate=C.mat_anodised_alu("Alu_Plate", tint=(0.85, 0.86, 0.87), rough=(0.2, 0.35)),
         panel=C.mat_painted("ACM_White", (0.86, 0.87, 0.88), 0.3, 0.0, 0.05),
         pc=C.mat_clear("PC_Window", rgb=(0.92, 0.95, 0.97), rough=0.02),
         drawer=C.mat_clear("Drawer_ClearPS", rgb=(0.97, 0.98, 1.0), rough=0.05, ior=1.59),
         label=C.mat_plastic("Label_White", (0.9, 0.9, 0.88)),
         belt=C.mat_rubber("Belt_Black"), cw=C.mat_painted("Steel_CW", (0.18, 0.18, 0.19), 0.5, 0.9, 0.2),
         pcb=C.mat_painted("PCB_Green", (0.02, 0.18, 0.08), 0.4), psu=C.mat_anodised_alu("PSU_Alu", rough=(0.35, 0.5)),
         chain=C.mat_plastic("Chain_Black", (0.02, 0.02, 0.02)), yellow=C.mat_painted("Estop_Yellow", (0.9, 0.7, 0.02), 0.35))
led = bpy.data.materials.new("LED_4000K"); led.use_nodes = True
pl = led.node_tree.nodes['Principled BSDF']; pl.inputs['Emission Color'].default_value = (1.0, 0.86, 0.72, 1); pl.inputs['Emission Strength'].default_value = 30.0

cF = C.collection("Frame"); cP = C.collection("Panels"); cW = C.collection("Walls"); cB = C.collection("Bins")
cM = C.collection("Machine"); cE = C.collection("Electrics")
P = L['PROFILE']; px, py = L['post_out_x'], L['post_out_y']; fb, ft = L['frame_bot'], L['frame_top']

# feet
for x in (-px + 20, 0, px - 20):
    for y in (-py + 20, py - 20):
        C.cylinder("Foot", 40, fb, (x, y, fb / 2), mat=M['steel'], coll=cF)
# frame: perimeter bottom and top, corner posts
for z0 in (fb, ft - P):
    for y in (-py + 20, py - 20):
        B("Frame_X", -px, px, y - 20, y + 20, z0, z0 + P, M['alu'], cF, 0.8)
    for x in (-px + 20, px - 20):
        B("Frame_Y", x - 20, x + 20, -py + P, py - P, z0, z0 + P, M['alu'], cF, 0.8)
    for x in (-480, 0, 480):     # cross members carrying the X rails
        B("Frame_Cross", x - 20, x + 20, -py + P, py - P, z0, z0 + P, M['alu'], cF, 0.8)
wall_posts_x = (-px + 20, -325, 325, px - 20)
for x in wall_posts_x:
    for y in (-py + 20, py - 20):
        B("Post", x - 20, x + 20, y - 20, y + 20, fb + P, ft - P, M['alu'], cF, 0.8)
# hatch frame posts in the +X end
hw, hs = L['hatch']['w'], L['hatch']['sill_z']
for y in (-hw / 2 - 20, hw / 2 + 20):
    B("Post_Hatch", px - P, px, y - 20, y + 20, fb + P, ft - P, M['alu'], cF, 0.8)
for z in (hs - 20, hs + L['hatch']['h'] + 20):
    B("Rail_Hatch", px - P, px, -hw / 2, hw / 2, z - 20, z + 20, M['alu'], cF, 0.8)

# X rails: 4080 flat, HGR15 on the centre line, S5M belts beside them
xb, xt = L['xrail_bot_z'], L['xrail_top_bot']
B("XRail_Bot_4080", -px, px, -40, 40, xb, xb + P, M['alu'], cF, 0.8)
B("XRail_Top_4080", -px, px, -40, 40, xt, xt + P, M['alu'], cF, 0.8)
B("HGR15_X_Bot", -px + 40, px - 40, -7.5, 7.5, xb + P, xb + P + 15, M['steel'], cF, 0.3)
B("HGR15_X_Top", -px + 40, px - 40, -7.5, 7.5, xt - 15, xt, M['steel'], cF, 0.3)
for z0 in (xb + P + 2, xt - 2 - 15):
    for y in (-30, 30):   # belt loop: drive run and return run
        B("Belt_X", -px + 50, px - 60, y - 1, y + 1, z0, z0 + 15, M['belt'], cF)
# X drive: vertical common shaft at -X end, UCFL204 bearings, motor at the bottom
sx = -px + 40 + 20
C.cylinder("X_Shaft_D20", 20, xt - xb - P - 20, (sx, 30, (xb + P + xt) / 2), mat=M['steel'], coll=cF)
for z in (xb + P + 8, xt - 8):
    C.cylinder("X_Pulley_S5M20T", 31, 17, (sx, 30, z + (1 if z < 1000 else -1) * 0), mat=M['alu'], coll=cF)
for z in (xb + P + 30, xt - 30):
    B("UCFL204", sx - 30, sx + 30, 45, 60, z - 56, z + 56, M['black'], cF, 2)
B("X_Motor_23HS45", sx - 28.5, sx + 28.5, 120 - 28.5, 120 + 28.5, fb + P + 5, fb + P + 5 + 135, M['motor'], cF, 2)

# ---------------- machine rig ----------------
x_c0, z_car0 = 0.0, 800.0
X = empty("X_Column", (x_c0, 0, 0), cM)
col = L['COLUMN']; cb, ct = L['col_bot'], L['col_top']; pt = L['col_plate_t']
parts = [B("Column_40160", x_c0 - 20, x_c0 + 20, -80, 80, cb, ct, M['alu'], cM, 0.8),
         B("Col_FootPlate", x_c0 - 100, x_c0 + 90, -60, 60, cb - pt, cb, M['plate'], cM, 1),
         B("Col_HeadPlate", x_c0 - 100, x_c0 + 90, -60, 60, ct, ct + pt, M['plate'], cM, 1)]
for dx in (-50, 40):
    parts.append(B("HGH15_X_Bot", dx - 30.7, dx + 30.7, -17, 17, xb + P + 4.3, cb - pt, M['steel'], cM, 1))
    parts.append(B("HGH15_X_Top", dx - 30.7, dx + 30.7, -17, 17, ct + pt, xt - 4.3, M['steel'], cM, 1))
for s in (-1, 1):   # Z rails on the +-Y faces
    parts.append(B("HGR15_Z", -7.5, 7.5, *sorted((s * 80, s * 95)), cb + 20, ct - 20, M['steel'], cM, 0.3))
parts.append(B("Z_Belt", 20, 23, -7.5, 7.5, cb + 30, ct - 40, M['belt'], cM))
zmz = ct - L['carriage_h'] * 0 - 80
parts.append(B("Z_Motor_23E1KBK20", 22, 79, -70, 67.5, zmz, zmz + 57, M['motor'], cM, 2))
parts.append(C.cylinder("CW_TopPulley", 40, 12, (-30, 0, ct - 15), rot_deg=(0, 90, 0), mat=M['alu'], coll=cM))
kids(X, parts)
# counterweight on the -X face (moves opposite to the carriage)
cwz0 = cb + 20 + (ct - 20 - cb - 20 - L['cw']['len']) * (1 - (z_car0 - L['z_carr_min']) / (L['z_carr_max'] - L['z_carr_min']))
CW = B("Counterweight_6kg", x_c0 - 40, x_c0 - 25, -50, 50, cwz0, cwz0 + L['cw']['len'], M['cw'], cM, 1)
set_parent(CW, X)

Z = empty("Z_Carriage", (x_c0, 0, z_car0), cM, X)
ch = L['carriage_h']; hx = L['head_off_x']
zp = []
for s in (-1, 1):
    for dz in (30, ch - 30):
        zp.append(B("HGH15_Z", -17, 17, *sorted((s * 95, s * 108)), z_car0 + dz - 30.7, z_car0 + dz + 30.7, M['steel'], cM, 1))
    zp.append(B("Carriage_Side", -22, 40, *sorted((s * 108, s * 118)), z_car0, z_car0 + ch, M['plate'], cM, 1))
zp.append(B("Carriage_Bridge", 32, 40, -118, 118, z_car0, z_car0 + ch, M['plate'], cM, 1))
zp.append(B("Head_Bracket", 32, hx + 115, -118, 118, z_car0, z_car0 + 10, M['plate'], cM, 1))
zp.append(C.cylinder("Slew_011.10.150", L['RING']['od'], L['RING']['h'], (hx, 0, z_car0 + 10 + 15), mat=M['black'], coll=cM, verts=96))
a = math.radians(60); tmx, tmy = hx - 119 * math.cos(a), 119 * math.sin(a)
zp.append(B("Theta_Motor_17E1K", tmx - 21, tmx + 21, tmy - 21, tmy + 21, z_car0 - 60, z_car0, M['motor'], cM, 1.5))
zp.append(C.cylinder("Theta_Pinion_14T", 30, 20, (tmx, tmy, z_car0 + 25), mat=M['steel'], coll=cM))
kids(Z, zp)

hz = z_car0 + 10 + L['RING']['h']
T = empty("T_Head", (hx, 0, hz), cM, Z)
hl, hw2 = L['head_plate']['l'], L['head_plate']['w']
tp = [B("Head_Base", hx - hw2 / 2, hx + hw2 / 2, -hl / 2, hl / 2, hz, hz + 8, M['plate'], cM, 1)]
for xo in (-45, 45):
    tp.append(B("MGN12_Y0", hx + xo - 6, hx + xo + 6, -hl / 2, hl / 2, hz + 8, hz + 16, M['steel'], cM, 0.3))
tp.append(B("Y_Motor_17E1K", hx - 21, hx + 21, -hl / 2 - 0, -hl / 2 + 42, hz - 60, hz, M['motor'], cM, 1.5))
kids(T, tp)
S1 = empty("Y_Stage1", (hx, 0, hz + 16), cM, T)
kids(S1, [B("Stage1", hx - hw2 / 2 + 5, hx + hw2 / 2 - 5, -hl / 2, hl / 2, hz + 21, hz + 29, M['plate'], cM, 1)])
S2 = empty("Y_Stage2", (hx, 0, hz + 29), cM, S1)
top = L['head_top_min'] - L['z_carr_min'] + z_car0       # head top (drawer floor) for this carriage height
kids(S2, [B("Stage2_Top", hx - hw2 / 2 + 10, hx + hw2 / 2 - 10, -hl / 2, hl / 2, top - 6, top, M['plate'], cM, 1)])
for nm, yy in (("Pin_Minus", -hl / 2 + 6), ("Pin_Plus", hl / 2 - 6)):
    pe = empty(nm, (hx, yy, top), cM, S2)
    kids(pe, [C.cylinder(nm + "_Pin", 5, 18, (hx, yy, top + 9 - 18), mat=M['steel'], coll=cM)])
    kids(pe, [B(nm + "_Servo", hx - 20, hx + 20, yy - 10, yy + 10, top - 6 - 30, top - 6, M['black'], cM, 1)])

# ---------------- walls: shelf strips and drawers ----------------
D = L['DRAWER']; fy, by = L['drawer_front_y'], L['drawer_back_y']
x_lo = L['bin_x'][0] - L['pitch_x'] / 2; x_hi = L['bin_x'][-1] + L['pitch_x'] / 2
drawer_mesh = None
for side, s in (("L", -1), ("R", 1)):
    for j, zt in enumerate(L['shelf_z']):
        B(f"Shelf_{side}_R{j + 1:02d}", x_lo, x_hi, *sorted((s * (fy - 8), s * (by + L['stop_back']))), zt - L['shelf_t'], zt, M['alu'], cW, 0.3)
        for i, x in enumerate(L['bin_x']):
            name = f"BIN_{side}_C{i + 1:02d}_R{j + 1:02d}"
            if drawer_mesh is None:
                body = B(name, -D['w'] / 2, D['w'] / 2, 0, D['d'], 0, D['h'], M['drawer'], cB, 1.5)
                lip = B("lip", -D['w'] / 2 + 20, D['w'] / 2 - 20, -D['lip'], 0, D['h'] - 18, D['h'] - 4, M['drawer'], cB, 1)
                lab = B("label", -D['w'] / 2 + 14, D['w'] / 2 - 14, -0.6, 0, 10, 32, M['label'], cB)
                for o in (body, lip, lab):
                    o.select_set(True)
                bpy.context.view_layer.objects.active = body
                for o in (body, lip, lab):
                    for m in o.modifiers: 
                        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name)
                bpy.ops.object.select_all(action='DESELECT')
                for o in (body, lip, lab): o.select_set(True)
                bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
                drawer_mesh = body.data; ob = body
            else:
                ob = bpy.data.objects.new(name, drawer_mesh); cB.objects.link(ob)
            ob.location = mm(x, s * fy, zt)
            ob.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
            ob["loc_id"] = name[4:]

# ---------------- panels, hatch, electrics, lights ----------------
B("Panel_Roof", -L['BOX']['l'] / 2, L['BOX']['l'] / 2, -L['BOX']['w'] / 2, L['BOX']['w'] / 2, ft, ft + 3, M['panel'], cP)
B("Panel_Back_+Y", -px, px, py, py + 3, fb, ft, M['panel'], cP)
B("Panel_Front_-Y_PC", -px, px, -py - 3, -py, fb, ft, M['pc'], cP)
B("Panel_End_-X", -px - 3, -px, -py, py, fb, ft, M['panel'], cP)
z1 = hs + L['hatch']['h']
for (y0, y1, z0, zz) in ((-py, -hw / 2, fb, ft), (hw / 2, py, fb, ft), (-hw / 2, hw / 2, fb, hs), (-hw / 2, hw / 2, z1, ft)):
    B("Panel_End_+X", px, px + 3, y0, y1, z0, zz, M['panel'], cP)
B("Hatch_Sill", px, px + 3 + L['port_out'] + 40, -hw / 2 - 10, hw / 2 + 10, hs - 6, hs, M['alu'], cP, 1)
B("Hatch_Shutter", px - P - 14, px - P - 10, -hw / 2 - 5, hw / 2 + 5, z1 + 5, z1 + 5 + L['hatch']['h'], M['black'], cP, 1)
B("Estop_IDEC", px + 3, px + 25, hw / 2 + 60, hw / 2 + 100, hs + 30, hs + 70, M['yellow'], cP, 2)
for y in (-170, 170):
    B("LED_Strip", -px + 60, px - 60, y - 5, y + 5, ft - P - 2, ft - P, led, cE)
# electronics on the +Y wall top: PSUs, drivers, controller
ez = L['shelf_z'][-1] + D['h'] + 30
B("Elec_Plate", -700, 700, 250, 400, ez, ez + 3, M['black'], cE)
B("PSU_LRS-350-48", -650, -435, 270, 385, ez + 3, ez + 33, M['psu'], cE, 1)
B("PSU_LRS-150-24", -400, -241, 280, 377, ez + 3, ez + 33, M['psu'], cE, 1)
for k in range(5):
    B(f"Driver_CL{'57' if k < 2 else '42'}T", -200 + k * 70, -200 + k * 70 + 45, 270, 388, ez + 3, ez + 3 + 50, M['black'], cE, 1)
B("Controller_PiBot", 200, 300, 280, 380, ez + 3, ez + 25, M['pcb'], cE, 1)
# X cable chain on the -Y side of the aisle
B("XChain_25x50", -800, 0, -175, -125, fb + P, fb + P + 25, M['chain'], cE, 2)

bpy.context.view_layer.update()
blend = os.path.join(C.ROOT, "stacker.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend)
print("SAVED", blend, "objects", len(bpy.data.objects), "bins", len(cB.objects))

if "--render" in sys.argv:
    bpy.data.collections["Panels"].hide_render = False
    for n in ("Panel_Front_-Y_PC", "Panel_Roof"):
        bpy.data.objects[n].hide_render = True
    out = os.path.join(C.ROOT, "renders", "blockout")
    C.render_views(out, {"overview": (2.3, -3.4, 1.9)}, target=(0.05, 0, 0.95), lens=30, samples=48, res=(1600, 1100))
    C.render_views(out, {"aisle": (-0.75, -0.05, 1.45)}, target=(0.4, 0.0, 0.85), lens=18, samples=48, res=(1600, 1100))
    for n in ("Panel_Front_-Y_PC", "Panel_Roof"):
        bpy.data.objects[n].hide_render = False
    C.render_views(out, {"hatch": (2.3, -1.2, 1.35)}, target=(1.0, 0.0, 1.0), lens=35, samples=48, res=(1600, 1100))
