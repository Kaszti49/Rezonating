"""Generate the MuJoCo (MJCF) model of the shelf, port and gantry from a Layout.

Performance trick: every drawer is a static body (no joint, almost free to simulate).
For each drawer shape there is a small pool of "proxy" drawers with a free joint, parked
on the floor. When the robot is about to handle a drawer, the simulator hides the static
copy and puts a proxy in its place (see sim.py). So the model scales to thousands of
drawers while the drawers being handled still have full contact physics.

Geom groups: 0 = things the safety sensors can see (shelf, drawers, people),
1 = visual only, 2 = robot.
"""
from __future__ import annotations

import math
from xml.sax.saxutils import quoteattr

from .layout import Box, Layout, drawer_parts

# Collision classes: two geoms touch if (contype1 & conaffinity2) or (contype2 & conaffinity1)
FRAME = (1, 0)     # cabinet walls, shelves, port, floor
STATIC = (2, 0)    # parked drawers in the shelf
ROBOT = (4, 1 | 2 | 8)
PROXY = (8, 1 | 4)
PERSON = (16, 4)
VISUAL = (0, 0)
GROUP = {FRAME: 0, STATIC: 0, PROXY: 0, PERSON: 0, ROBOT: 2, VISUAL: 1}

PERSON_PARK = (-3.0, -2.5)


def _f(*v):
    return " ".join(f"{x:.6g}" for x in v)


def _box(name, b: Box, cls, rgba, extra=""):
    return (f'<geom name={quoteattr(name)} type="box" pos="{_f(b.cx, b.cy, b.cz)}" '
            f'size="{_f(b.hx, b.hy, b.hz)}" contype="{cls[0]}" conaffinity="{cls[1]}" group="{GROUP[cls]}" '
            f'rgba="{_f(*rgba)}" {extra}/>')


def _capsule(name, p0, p1, r, rgba):
    return (f'<geom name="{name}" type="capsule" fromto="{_f(*p0, *p1)}" size="{r}" '
            f'contype="{PERSON[0]}" conaffinity="{PERSON[1]}" group="0" rgba="{_f(*rgba)}"/>')


def proxy_name(shape_key: str, i: int) -> str:
    return f"proxy_{shape_key}_{i}"


def static_body_name(slot_id: str) -> str:
    return f"drawer_{slot_id}"


def proxy_pool_size(layout: Layout) -> int:
    return len(layout.port) + 1


def tof_sites(layout: Layout):
    """(name, body, local pos, world direction) of every distance sensor."""
    r, s = layout.robot, layout.safety
    sites = []
    for z in s.column_heights:
        for d, sx in (("px", 1), ("nx", -1)):
            sites.append((f"tof_col{int(z * 1000)}_{d}", "gantry", (sx * 0.065, 0.0, z), (sx, 0, 0)))
    if s.tray_sensors:
        # 10 mm in front of the tray edge: sees drawers left sticking out of the shelf
        y = 0.01
        xe = r.tray_width / 2 + 0.006
        for d, sx in (("px", 1), ("nx", -1)):
            sites.append((f"tof_tray_hi_{d}", "approach", (sx * xe, y, 0.02), (sx, 0, 0)))
            sites.append((f"tof_tray_lo_{d}", "approach", (sx * xe, y, -0.012), (sx, 0, 0)))
        sites.append(("tof_tray_up", "approach", (0.0, y, 0.005), (0, 0, 1)))
        sites.append(("tof_tray_dn", "approach", (0.0, y, -0.005), (0, 0, -1)))
    return sites


def build_mjcf(layout: Layout) -> str:
    cfg = layout.cfg
    sim = cfg["sim"]
    r = layout.robot
    W, H, D, mz = layout.width, layout.height, layout.depth, layout.mount_z
    fr = sim["friction"]
    drawer_fric = f'friction="{fr["drawer"]} 0.005 0.0001"'
    tray_fric = f'friction="{fr["tray"]} 0.005 0.0001"'
    frame_rgba = (0.12, 0.12, 0.13, 1)
    span_x0, span_x1 = r.x_min, r.x_max
    out = []
    w = out.append

    w('<mujoco model="labsorter">')
    w('<compiler angle="radian" autolimits="true"/>')
    w(f'<option timestep="{sim["timestep"]}" integrator="implicitfast" cone="elliptic" impratio="5"/>')
    w('<size memory="256M"/>')
    w(f'<statistic center="{_f((span_x0 + span_x1) / 2, -0.3, mz + H / 2)}" extent="{_f(max(W, H) * 0.75)}"/>')
    w('<visual><headlight ambient=".45 .45 .45" diffuse=".55 .55 .55" specular=".1 .1 .1"/>'
      '<quality shadowsize="4096"/><global offwidth="1920" offheight="1080"/>'
      '<map znear="0.002"/></visual>')
    w('<asset><texture type="skybox" builtin="gradient" rgb1=".92 .93 .95" rgb2=".75 .78 .82" '
      'width="64" height="64"/>'
      '<texture name="grid" type="2d" builtin="checker" rgb1=".62 .62 .6" rgb2=".58 .58 .56" '
      'width="300" height="300"/>'
      '<material name="floor" texture="grid" texrepeat="10 10" reflectance=".05"/></asset>')
    w('<worldbody>')
    w('<light pos="%s" dir="0 0.4 -1" diffuse=".5 .5 .5" castshadow="true"/>' % _f(W / 2, -2.5, 3.5))
    w(f'<geom name="floor" type="plane" size="{_f(span_x1 - span_x0 + 4, 4, 0.1)}" '
      f'pos="{_f((span_x0 + span_x1) / 2, 0, 0)}" material="floor" contype="{FRAME[0]}" '
      f'conaffinity="{FRAME[1]}" group="1"/>')
    top = r.rail_top_z
    w(_box("wall", Box.span(span_x0 - 1.5, span_x1 + 1.5, D, D + 0.02, 0, top + 0.5), VISUAL, (0.93, 0.92, 0.88, 1)))

    # --- cabinets, port -------------------------------------------------------------
    for cab in layout.cabinets:
        for i, b in enumerate(cab.frame):
            w(_box(f"f_{cab.id}_{i}", b, FRAME, frame_rgba, drawer_fric))
    for i, b in enumerate(layout.port_frame):
        w(_box(f"f_port_{i}", b, FRAME, (0.55, 0.42, 0.28, 1), drawer_fric))

    # --- drawers (static copies) ----------------------------------------------------
    handle_rgba = (0.95, 0.55, 0.1, 1)
    for s in layout.slots.values():
        w(f'<body name="{static_body_name(s.id)}" pos="{_f(*s.origin)}">')
        for part, b in drawer_parts(s, layout.handle, layout.stop):
            w(_box(f"s_{s.id}_{part}", b, STATIC, s.rgba if part == "body" else handle_rgba))
        w('</body>')

    # --- rails (wall-mounted on brackets, visual) --------------------------------------
    rail_rgba = (0.7, 0.72, 0.75, 1)
    x0, x1 = r.x_min - 0.08, r.x_max + 0.08
    for name, z in (("rail_bottom", r.rail_bottom_z), ("rail_top", r.rail_top_z)):
        w(_box(name, Box.span(x0, x1, r.rail_y - 0.02, r.rail_y + 0.02, z - 0.02, z + 0.02), VISUAL, rail_rgba))
        bx = x0 + 0.05
        while bx < x1:
            w(_box(f"{name}_bracket_{bx:.2f}", Box.span(bx - 0.015, bx + 0.015, r.rail_y - 0.02, D,
                                                         z - 0.015, z + 0.015), VISUAL, rail_rgba))
            bx += 0.8

    # --- robot ----------------------------------------------------------------------
    sites = {}
    for name, body, pos, _ in tof_sites(layout):
        sites.setdefault(body, []).append(
            f'<site name="{name}" pos="{_f(*pos)}" size="0.006" rgba="0.1 0.8 0.2 1" group="2"/>')
    ms = {k: v / 1000.0 for k, v in sim["masses"].items()}
    rob = (0.95, 0.45, 0.1, 1)
    dark = (0.25, 0.25, 0.28, 1)
    tw, tl, tt, ts = r.tray_width, r.tray_length, r.tray_thickness, r.tray_slot
    pw = (tw - ts) / 2
    col_z0, col_z1 = r.rail_bottom_z - 0.03, r.rail_top_z + 0.03
    w(f'<body name="gantry" pos="{_f(0, r.rail_y, 0)}">')
    w(f'<joint name="x" type="slide" axis="1 0 0" range="{_f(r.x_min, r.x_max)}" armature="0.05"/>')
    w(f'<inertial pos="0 0 {(col_z0 + col_z1) / 2:.4f}" mass="{ms["gantry"]}" diaginertia="1 1 0.1"/>')
    w(_box("column", Box.span(-0.03, 0.03, -0.02, 0.02, col_z0, col_z1), VISUAL, rail_rgba))
    for zz in (r.rail_bottom_z, r.rail_top_z):
        w(_box(f"truck_{zz:.2f}", Box.span(-0.06, 0.06, -0.035, 0.035, zz - 0.035, zz + 0.035), VISUAL, dark))
    out.extend(sites.get("gantry", []))
    w('<body name="carriage" pos="0 0 0" gravcomp="1">')
    w(f'<joint name="z" type="slide" axis="0 0 1" range="{_f(r.z_min, r.z_max)}" armature="0.05"/>')
    w(f'<inertial pos="0 0 0" mass="{ms["carriage"]}" diaginertia="0.01 0.01 0.01"/>')
    w(_box("carriage_block", Box.span(-0.05, 0.05, -0.04, 0.05, -0.05, 0.05), VISUAL, dark))
    w(f'<body name="approach" pos="{_f(0, -r.rail_y, 0)}" gravcomp="1">')
    w(f'<joint name="y" type="slide" axis="0 1 0" range="{_f(r.y_min, r.y_max)}" armature="0.02"/>')
    w(f'<inertial pos="0 {-tl / 2:.4f} 0" mass="{ms["approach"]}" diaginertia="0.002 0.002 0.002"/>')
    rl, rd = r.ramp_length, r.ramp_drop
    for side, sx in (("L", -1), ("R", 1)):
        xc = sx * (ts / 2 + pw / 2)
        w(_box(f"r_tray_{side}", Box.span(xc - pw / 2, xc + pw / 2, -tl, -rl, -tt, 0), ROBOT, rob, tray_fric))
        if rl > 0:
            # lead-in ramp: top surface runs from (y=0, z=-rd) up to (y=-rl, z=0)
            length = math.hypot(rl, rd)
            alpha = -math.atan2(rd, rl)          # rotation about x
            th = 0.0015
            ny, nz = -math.sin(alpha), math.cos(alpha)   # top-surface normal
            cy, cz = -rl / 2 - ny * th / 2, -rd / 2 - nz * th / 2
            w(f'<geom name="r_ramp_{side}" type="box" pos="{_f(xc, cy, cz)}" '
              f'size="{_f(pw / 2, length / 2, th / 2)}" euler="{_f(alpha, 0, 0)}" '
              f'contype="{ROBOT[0]}" conaffinity="{ROBOT[1]}" group="2" rgba="{_f(*rob)}" {tray_fric}/>')
    arm_end = r.rail_y - r.y_min + 0.04
    w(_box("r_arm", Box.span(-0.015, 0.015, arm_end, -tl, -0.03, -0.018), VISUAL, dark))
    out.extend(sites.get("approach", []))
    w('<body name="hook" pos="0 0 0" gravcomp="1">')
    w(f'<joint name="h" type="slide" axis="0 -1 0" range="{_f(0, r.hook_stroke)}" armature="0.01"/>')
    w(f'<inertial pos="0 0 -0.01" mass="{ms["hook"]}" diaginertia="1e-4 1e-4 1e-4"/>')
    hz0 = -(tt + 0.001)
    w(_box("r_hook", Box.span(-r.hook_w / 2, r.hook_w / 2, -r.hook_l, 0, hz0 - r.hook_h, hz0), ROBOT, dark))
    w('<body name="pin" pos="0 0 0" gravcomp="1">')
    w(f'<joint name="p" type="slide" axis="0 0 1" range="{_f(0, r.pin_travel)}" armature="0.005"/>')
    w(f'<inertial pos="0 0 -0.008" mass="{ms["pin"]}" diaginertia="1e-6 1e-6 1e-6"/>')
    ps = r.pin_size / 2
    w(_box("r_pin", Box.span(-ps, ps, -ps, ps, -0.001 - r.pin_length, -0.001), ROBOT, (0.85, 0.1, 0.1, 1),
           'friction="0.1 0.005 0.0001"'))
    w('</body></body></body></body></body>')

    # --- proxies: a few movable drawers per drawer shape, parked on the floor -----------
    shapes = {}
    for s in layout.slots.values():
        shapes.setdefault(s.shape_key, s)
    k = 0
    for key, s in sorted(shapes.items()):
        for i in range(proxy_pool_size(layout)):
            px = r.x_min - 0.6 - 0.35 * k
            k += 1
            w(f'<body name="{proxy_name(key, i)}" pos="{_f(px, -0.8, 0.0005 + (layout.stop.tab_h if s.stop else 0))}">')
            w(f'<freejoint name="j_{proxy_name(key, i)}"/>')
            for part, b in drawer_parts(s, layout.handle, layout.stop):
                mass = s.mass if part == "body" else 0.002
                w(_box(f"p_{key}_{i}_{part}", b, PROXY, s.rgba if part == "body" else handle_rgba,
                       f'mass="{mass:.4g}" {drawer_fric}'))
            w('</body>')

    # --- a person, moved by scripts to test the safety sensors ---------------------------
    skin, shirt, trousers = (0.87, 0.72, 0.6, 1), (0.2, 0.55, 0.45, 1), (0.2, 0.22, 0.3, 1)
    w(f'<body name="person" mocap="true" pos="{_f(*PERSON_PARK, 0)}">')
    w(_capsule("person_leg_l", (-0.1, 0, 0.08), (-0.1, 0, 0.85), 0.07, trousers))
    w(_capsule("person_leg_r", (0.1, 0, 0.08), (0.1, 0, 0.85), 0.07, trousers))
    w(_capsule("person_torso", (0, 0, 0.95), (0, 0, 1.4), 0.17, shirt))
    w('<geom name="person_head" type="sphere" pos="0 0 1.65" size="0.11" contype="16" conaffinity="4" '
      f'group="0" rgba="{_f(*skin)}"/>')
    w(_capsule("person_arm_l", (-0.22, 0, 1.45), (-0.25, 0, 0.9), 0.05, shirt))
    w(_capsule("person_arm_r", (0.22, 0.02, 1.45), (0.22, 0.3, 1.25), 0.05, shirt))
    w('</body>')
    w('</worldbody>')

    # --- actuators: position servos with a force limit (a stepper stalls past it) --------
    w('<actuator>')
    for ax in ("x", "z", "y", "h", "p"):
        g = sim["gains"][ax]
        force = r.hook_force if ax == "h" else g["force"]
        w(f'<position name="{ax}" joint="{ax}" kp="{g["kp"]}" kv="{g["kv"]}" '
          f'forcerange="{_f(-force, force)}"/>')
    w('</actuator>')
    w('</mujoco>')
    return "\n".join(out)
