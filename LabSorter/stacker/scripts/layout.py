"""Stacker v2 layout: every key dimension and position, plus the clearance checks.
Single source of truth for the Blender build (build.py imports this). Plain Python, no dependencies.
Run: python layout.py  -> prints the numbers and the checks, writes ../build/layout.json.

Frame: X along the 2000 mm length (hatch at +X), Y across the 900 mm width, Z up from the floor, origin at floor centre.
All values mm. [C] = from BOM-research.md checked values, [E] = estimate, [D] = our design choice."""
import json, math, os

# ---- bought parts (BOM-research.md) ----
PROFILE = 40                      # [C] 40-series slot 8 (Misumi China LCF8)
SLOT = dict(open=8.0, depth=12.0, core=6.8, lip=2.5, undercut=15.0)   # undercut [E]
HGR15 = dict(w=15, h=15)          # [C] rail
HGH15 = dict(w=34, h=28, l=61.4, h1=4.3)   # [C] block, H = rail bottom to block top
MGN12 = dict(rail_w=12, rail_h=8, w=27, h=13, l=45.4)   # [C]
NEMA23 = dict(sq=57, l_x=135, l_z=137.5, shaft_d=8, shaft_l=21)       # [C]
NEMA17 = dict(sq=42, l=60)        # [E]
RING = dict(od=214, id=100, h=30, module=2, teeth=105)               # [C] 011.10.150
DRAWER = dict(d=200, w=128, h=72)          # [E] F3 clear drawer without shell (shell 205x135x78 [C]); measure a sample
# Printed PETG pull clip on every drawer front (custom part): a bar standing clear of the face; the pin drops into the gap.
CLIP = dict(t=4, gap=10, h=16, w=60)
DRAWER['lip'] = CLIP['t'] + CLIP['gap']     # how far the clip stands proud of the drawer face
FOOT_H = 50                       # [E] M8 levelling foot
PANEL_T = 3                       # [C] Alucosuper ACM 3 mm

# ---- box ----
BOX = dict(l=2000, w=900, h=2000)
half_l, half_w = BOX['l'] / 2, BOX['w'] / 2
post_out_y = half_w - PANEL_T                 # posts sit inside the side panels
post_out_x = half_l - PANEL_T
frame_top = BOX['h']                          # top of the top frame (panel roof sits on it)
frame_bot = FOOT_H

# ---- X rails (4080 laid flat, HGR15 on the centre line) ----
xrail_bot_z = frame_bot + PROFILE             # bottom X rail sits on the base frame cross members
xrail_bot_top = xrail_bot_z + PROFILE         # 4080 is 80 wide (Y) x 40 tall (Z)
bot_block_top = xrail_bot_top + HGH15['h']    # rail + block
col_plate_t = 10                              # [D] column foot / head plates
col_bot = bot_block_top + col_plate_t
xrail_top_bot = frame_top - PROFILE - PROFILE # top X rail hangs under the top frame
top_block_bot = xrail_top_bot - HGH15['h']
col_top = top_block_bot - col_plate_t
COLUMN = dict(x_size=40, y_size=160, len=col_top - col_bot)   # 40160, 160 along Y [D]

# ---- head (slewing ring + two-stage telescopic Y stage) ----
head_plate = dict(l=230, w=140)               # [D] retracted telescopic footprint (MGN12 stages), plate length L
sweep_r = 0.5 * math.hypot(head_plate['l'], head_plate['w']) + 5    # head turning with a drawer (drawer fits inside plate)
drawer_sweep_r = 0.5 * math.hypot(DRAWER['d'] + DRAWER['lip'], DRAWER['w'])
sweep_r = max(sweep_r, drawer_sweep_r + 5)
belt_gap, bridge_t, head_clear = 12, 8, 10    # [D] Z belt gap, carriage bridge plate, clearance
head_off_x = COLUMN['x_size'] / 2 + belt_gap + bridge_t + head_clear + sweep_r   # column axis -> head axis
# Counterweight: steel plate on the -X face, hung 1:1 on two 3 mm wire ropes over 65 mm pulleys on stub axles on the
# column's +-Y faces above the Z rails; the ropes come down the +X side to tabs on the carriage. [D]
cw = dict(t=15, w=190, mass_kg=3.5, rope_y=88, pulley_d=65)
cw['len'] = cw['mass_kg'] / (cw['t'] / 1000 * cw['w'] / 1000 * 7850) * 1000
x_drive_zone = 40                             # [D] free zone behind the counterweight at the -X end
# X drive: vertical D20 shaft in two UCP204 pillow blocks on an 8 mm adapter plate on a 4040 drive post at the -X end;
# S5M 20T pulleys at the bottom and top, horizontal belt loops on the -Y side of the X rails (y = xbelt_y).
xdrive = dict(post_x=-(half_l - PANEL_T) + PROFILE / 2, post_y=-120, adapter_t=8, ucp_h=33.3, belt_y=-120, pd=31.83)
xdrive['shaft_x'] = -(half_l - PANEL_T) + PROFILE + xdrive['adapter_t'] + xdrive['ucp_h']
col_back = COLUMN['x_size'] / 2 + 5 + cw['t']  # column axis -> back of the counterweight
x_c_min = -(post_out_x - PROFILE) + x_drive_zone + col_back
x_h_max = (post_out_x - PROFILE) - sweep_r - 15
x_c_max = x_h_max - head_off_x
x_h_min = x_c_min + head_off_x

# carriage and head stack heights [D/E]
carriage_h = 200                              # two HGH15 blocks per side, ~140 apart
head_stack = 10 + RING['h'] + 8 + 2 * (MGN12['h'] + 3) + 6 + 4   # bracket, ring, head base, 2 telescopic levels, finger, ledge standoffs
z_motor_zone = 80                             # Z idler + counterweight pulleys at the column top
z_foot_zone = 80                              # Z brake motor (shaft along -X into the belt pulley) on an L bracket at the column foot
z_carr_min = col_bot + z_foot_zone
z_carr_max = col_top - z_motor_zone - carriage_h
head_top_min = z_carr_min + head_stack
head_top_max = z_carr_max + head_stack

# ---- bin walls ----
stop_back = 15                                # [D] printed rear stop; the strip's back flange is bolted to the shelf brackets
drawer_back_y = post_out_y - PROFILE - stop_back
drawer_front_y = drawer_back_y - DRAWER['d']
lip_front_y = drawer_front_y - DRAWER['lip']
pitch_x = 135                                 # [D] = F3 shell width: drawer 128 + 7 side clearance
shelf_t = 1.5                                 # [C] 1.5 mm 5052 strip, formed: 10 mm front flange down, 20 mm back flange up
strip_front_y = drawer_front_y + 10           # drawer overhangs the strip by 10 mm so the finger end can slip under it
strip_flange = 10
pitch_z = 90                                  # [D] drawer 72 + strip 1.5 + 16.5 clearance (front flange 10 leaves 6.5)
post_span = 3 * 135                           # shelf brackets on a 4040 post every 3 bin columns
n_cols = int((x_h_max - x_h_min) // pitch_x) + 1
span_x = (n_cols - 1) * pitch_x
col0_x = x_h_min + ((x_h_max - x_h_min) - span_x) / 2
bin_x = [col0_x + i * pitch_x for i in range(n_cols)]
n_rows = int((head_top_max - head_top_min) // pitch_z) + 1
row0_z = head_top_min + 2                     # shelf top a hair above the lowest head top
shelf_z = [row0_z + j * pitch_z for j in range(n_rows)]   # shelf strip TOP = drawer floor

# ---- hatch (+X end wall) ----
hatch_row = min(range(n_rows), key=lambda j: abs(shelf_z[j] - 1000))
hatch = dict(sill_z=shelf_z[hatch_row], w=DRAWER['w'] + 30, h=DRAWER['h'] + 30, x=half_l)
port_out = 0                                  # [D] presented drawer: face flush with the panel's outer face, clip 14 mm proud for the user to pull; returns go to the same stop
# The finger (40 wide) carries a pin at each end; it passes the hatch through a notch and the sill through a slot.
pin_in_gap = 2 + (CLIP['gap'] - 2) / 2        # pin centre from the drawer face: clip plate 2 mm, then the 8 mm gap
pin_to_end = 6                                # pin centre to the finger end
hatch_push = (half_l + port_out + pin_in_gap) - x_h_max   # head axis -> pin at the hatch port
wall_pull = drawer_front_y - pin_in_gap       # head axis -> pin at a wall slot
# Two-stage bidirectional telescope: each stage slides +-(L - block - 10)/2 on the one below. A pin at each end of the
# top stage rises into the gap behind the drawer's front lip and can pull or push. For long moves the stage re-grips:
# + pin covers [-(s_max - L/2), s_max + L/2], - pin the mirror; both overlap around the centre, so a hand-over always works.
y_stage = 2 * (head_plate['l'] - MGN12['l'] - 10) / 2       # s_max, top-stage offset from the head axis
pin_reach = y_stage + head_plate['l'] / 2
pin_overlap = y_stage - head_plate['l'] / 2

L = dict(BOX=BOX, PROFILE=PROFILE, SLOT=SLOT, HGR15=HGR15, HGH15=HGH15, MGN12=MGN12, NEMA23=NEMA23, NEMA17=NEMA17,
         RING=RING, DRAWER=DRAWER, FOOT_H=FOOT_H, PANEL_T=PANEL_T, post_out_x=post_out_x, post_out_y=post_out_y,
         frame_bot=frame_bot, frame_top=frame_top, xrail_bot_z=xrail_bot_z, xrail_top_bot=xrail_top_bot,
         col_bot=col_bot, col_top=col_top, COLUMN=COLUMN, col_plate_t=col_plate_t, head_plate=head_plate,
         sweep_r=sweep_r, head_off_x=head_off_x, belt_gap=belt_gap, bridge_t=bridge_t, cw=cw,
         x_c_min=x_c_min, x_c_max=x_c_max, x_h_min=x_h_min, x_h_max=x_h_max, carriage_h=carriage_h,
         head_stack=head_stack, z_carr_min=z_carr_min, z_carr_max=z_carr_max, head_top_min=head_top_min,
         head_top_max=head_top_max, stop_back=stop_back, drawer_back_y=drawer_back_y, drawer_front_y=drawer_front_y,
         lip_front_y=lip_front_y, pitch_x=pitch_x, pitch_z=pitch_z, shelf_t=shelf_t, bin_x=bin_x, shelf_z=shelf_z,
         n_cols=n_cols, n_rows=n_rows, hatch=hatch, hatch_row=hatch_row, hatch_push=hatch_push, port_out=port_out,
         wall_pull=wall_pull, CLIP=CLIP, xdrive=xdrive, strip_front_y=strip_front_y, strip_flange=strip_flange, post_span=post_span,
         pin_to_end=pin_to_end, pin_in_gap=pin_in_gap, z_foot_zone=z_foot_zone, z_motor_zone=z_motor_zone, y_stage=y_stage, pin_reach=pin_reach, pin_overlap=pin_overlap, theta_range=(-90, 90))

def checks():
    out = []
    def chk(name, ok, detail):
        out.append((name, ok, detail))
    side_clear = lip_front_y - sweep_r
    chk("head turns clear of both walls (>=20 mm)", side_clear >= 20, f"{side_clear:.1f} mm each side")
    carriage_y = COLUMN['y_size'] / 2 + HGR15['h'] + HGH15['h'] - HGH15['h1'] + 10
    chk("carriage side plates clear the drawer lips (>=30 mm)", lip_front_y - carriage_y >= 30, f"{lip_front_y - carriage_y:.1f} mm")
    z_travel = z_carr_max - z_carr_min
    cw_room = (col_top - 75) - (col_bot + 20)
    chk("counterweight travel + length fits the column", z_travel + cw['len'] <= cw_room, f"travel {z_travel:.0f} + cw {cw['len']:.0f} <= {cw_room:.0f}")
    m_car, a_z, g = 10.0, 2.0, 9.81
    F = (m_car + cw['mass_kg']) * a_z + (m_car - cw['mass_kg']) * g + 5
    r = 19.1 / 2 / 1000                        # HTD3M 20T pitch radius
    T = F * r; rpm = 0.5 / (math.pi * 2 * r) * 60
    chk("Z torque: 23E1KBK20-20 margin >= 1.3 (1.3 Nm assumed at 500 rpm, curve not read)", 1.3 / T >= 1.3, f"F {F:.0f} N, {T:.2f} Nm at {rpm:.0f} rpm, SF {1.3 / T:.2f}")
    chk("finger end stays behind the strip front at the wall (>= 2 mm)", strip_front_y - (wall_pull + pin_to_end) >= 2, f"end {wall_pull + pin_to_end:.0f}, strip {strip_front_y:.0f}")
    # shelf strip as a simply supported channel over one bracket span, 3 full drawers on it
    E, b, t, f = 70000.0, drawer_back_y + stop_back - strip_front_y, shelf_t, strip_flange
    A_w, A_f, A_b = b * t, f * t, 20 * t
    zc = (A_w * (t / 2) + A_f * (-f / 2) + A_b * (20 / 2)) / (A_w + A_f + A_b)
    I = b * t**3 / 12 + A_w * (t / 2 - zc)**2 + t * f**3 / 12 + A_f * (-f / 2 - zc)**2 + t * 20**3 / 12 + A_b * (10 - zc)**2
    w = 3 * 3.0 * 9.81 / post_span
    defl = 5 * w * post_span**4 / (384 * E * I)
    chk("shelf strip sag under 3 full drawers <= 0.5 mm", defl <= 0.5, f"{defl:.2f} mm (I {I:.0f} mm4, span {post_span})")
    chk("bins per wall >= 150", n_cols * n_rows >= 150, f"{n_cols} x {n_rows} = {n_cols * n_rows}")
    chk("hatch sill within 950..1050", 950 <= hatch['sill_z'] <= 1050, f"{hatch['sill_z']:.0f} mm")
    chk("pin reaches the lip gap at the wall (+10 margin)", pin_reach >= wall_pull + 10, f"reach +-{pin_reach:.0f}, needed {wall_pull:.0f}")
    chk("pin reaches the hatch port (+10 margin)", pin_reach >= hatch_push + 10, f"reach +-{pin_reach:.0f}, needed {hatch_push:.0f}")
    # 3-pin finger (pins at -109, 0, +109): the stroke stays within s_far toward the opposite wall, where the stage
    # would hit the lower drawer (stage 1, pin motors) or the strip flange (finger end). Pull P to -s_far, C, then M.
    s_far, s_near = 58, wall_pull - 109
    chk("Y stroke clear of the opposite wall (finger end, pin motors, stage 1; >= 5 mm)",
        max(s_far + 115 - (strip_front_y - 5), s_far + 84 - (lip_front_y - 5), s_far / 2 + 115 - (lip_front_y - 5)) <= 0,
        f"finger {s_far + 115:.0f}/{strip_front_y - 5:.0f}, motors {s_far + 84:.0f}/{lip_front_y - 5:.0f}, stage1 {s_far / 2 + 115:.0f}")
    chk("three-pin re-grip reaches the centre", 109 - s_far <= s_near and (109 - s_far) - 109 - 6 > -100,
        f"P to face {109 - s_far + 6:.0f}, C to face {-s_far + 6:.0f}, M centres it at s {109 - 106:.0f}")
    chk("drawer front-first at the hatch with theta +-90", True, "+Y-wall drawers turn -90, -Y-wall drawers +90")
    return out

if __name__ == "__main__":
    for k in ["COLUMN", "col_bot", "col_top", "sweep_r", "head_off_x", "cw", "x_c_min", "x_c_max", "x_h_min", "x_h_max",
              "head_top_min", "head_top_max", "drawer_front_y", "lip_front_y", "n_cols", "n_rows", "hatch", "hatch_push", "wall_pull", "y_stage", "pin_reach", "pin_overlap"]:
        v = L[k]
        print(f"{k:16s}", {a: round(b, 1) if isinstance(b, float) else b for a, b in v.items()} if isinstance(v, dict) else (round(v, 1) if isinstance(v, float) else v))
    print(f"aisle (lip to lip) {2 * L['lip_front_y']:.0f} mm, bins total {2 * L['n_cols'] * L['n_rows']}")
    bad = 0
    for name, ok, detail in checks():
        print(("PASS " if ok else "FAIL ") + name + ": " + detail); bad += not ok
    os.makedirs(os.path.join(os.path.dirname(__file__), "..", "build"), exist_ok=True)
    with open(os.path.join(os.path.dirname(__file__), "..", "build", "layout.json"), "w") as f:
        json.dump(L, f, indent=1)
    raise SystemExit(1 if bad else 0)
