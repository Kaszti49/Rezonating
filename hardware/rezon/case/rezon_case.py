"""Rezon case, revision A: the CNC model of every made part (build123d), its STEP files and the fit checks.

Run:  uv run --no-project --python 3.12 --with build123d python hardware/rezon/case/rezon_case.py
Writes out/step/*.step and out/fit_report.txt. The drawings (rezon_case_drawings.py) read the same numbers (class P),
so change a size here, then run both scripts.

Frame: millimetres, origin = board centre, +Y = antenna side, -Y = USB side, z = 0 at the board's underside.
"""
import math
import sys
from pathlib import Path

from build123d import *

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
BOARD = HERE.parent / "3d" / "rezon-revB.step"


class P:
    """Every size of the case. r_ = radius, d_ = diameter, z_ = height, a_ = angles in degrees (0 = +X)."""

    # whole device
    d_out = 56.0
    z_top, z_split, z_base, z_floor = 11.0, -17.0, -50.0, -53.0
    # 001 base
    d_spigot, z_spigot = 50.7, -14.0
    d_geo, z_geo = 25.5, -46.5  # geophone bore and its seat
    d_vent = 4.0
    r_main, a_main = 22.8, (30, 150, 270)
    d_main, d_cbore, z_cbore = 3.4, 6.2, -22.0
    r_foot, a_foot = 21.5, (90, 210, 330)
    foot_thread, foot_drill = 8.0, 10.0
    r_clamp, a_clamp = 18.0, (0, 180, 215, 325)
    clamp_thread, clamp_drill = 8.0, 10.0
    R_base = 2.0
    # 002 housing
    d_skirt = 51.0
    z_pocket = -2.0
    d_bore, z_shoulder, d_open = 37.2, 9.0, 34.3
    boss_w = 8.5
    R_pocket = 1.6
    d_insert, insert_depth = 4.0, 7.0
    r_ret, a_ret = 22.0, (10, 170, 230, 310)
    ret_thread, ret_drill = 7.0, 8.0
    R_top = 3.0
    usb_w, usb_h, usb_r, z_usb = 13.0, 7.2, 2.5, 3.33
    # 003 light ring
    lr_d, lr_flange_d, lr_id, lr_lip_d = 34.0, 36.8, 29.6, 28.0
    z_lr_flange, z_lr_lip, z_lr_bottom = 7.2, 9.5, 2.7
    z_pcb_top = 1.6
    lug_w, lug_r, a_lug = 3.0, 15.5, (15, 165, 225, 315)
    mod_w, z_mod = 16.4, 4.4
    usbn_w, z_usbn = 10.0, 5.4
    key_w, key_r = 2.4, 15.8
    # 004 button
    cap_d, z_cap, cap_flange_d, z_cap_under = 27.6, 10.8, 29.1, 8.0
    leg_d, leg_r, leg_trim, a_leg, z_leg = 2.0, 13.8, 14.4, (165, 225, 315, 345), 2.8
    tab_w, tab_r, tab_fillet = 2.0, 15.5, 0.5
    sw_x, sw_y = 10.6, 2.0
    plunger_d, z_plunger, rod_d, z_rod_top, z_rod_tip = 5.0, 6.45, 3.0, 9.3, 3.45
    # 005 board retainer
    ret_d, ret_id, ret_up_d, ret_rec_d = 50.2, 32.4, 36.9, 34.8
    z_ret_bot, z_ret_top, z_ret_lip = -4.9, -2.4, 1.2
    ret_hole, notch_w, notch_r, notch_in, ret_R, cl_R = 2.8, 9.5, 18.3, 1.5, 3.0, 1.2
    ret_usb_w, z_ret_usb = 14.4, -0.6
    con_x0, con_x1, con_y0, con_y1, z_con = 14.0, 21.0, -7.5, 1.0, -0.9
    # 006 geophone clamp
    cl_d, cl_id, cl_press_d = 44.4, 21.6, 25.1
    z_cl_bot, z_cl_top, z_cl_press = -13.6, -10.1, -14.5
    cl_hole, cl_csk = 3.4, 6.7
    # 007 foot
    foot_d, foot_cyl, foot_R, foot_flat, foot_pin = 8.0, 1.5, 6.0, 7.0, 6.0


def polar(r, a, z=0.0):
    return Vector(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z)


def cyl(d, z0, z1, x=0.0, y=0.0):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def cyl_at(d, z0, z1, r, a):
    p = polar(r, a)
    return cyl(d, z0, z1, p.X, p.Y)


def bx(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def wedge_slot(width, r_centre, a, r_far=40.0, round_end=True):
    """Flat U-shape: a slot of this width from a centre at r_centre out past the edge, at angle a."""
    f = Pos((r_centre + r_far) / 2, 0) * Rectangle(r_far - r_centre, width)
    if round_end:
        f = f + Pos(r_centre, 0) * Circle(width / 2)
    return Rot(0, 0, a) * f


def edges_at(part, z, d=None, tol=1e-3):
    es = [e for e in part.edges() if e.geom_type == GeomType.CIRCLE and abs(e.center(CenterOf.BOUNDING_BOX).Z - z) < tol]
    return [e for e in es if d is None or abs(e.radius - d / 2) < tol]


def base():
    s = cyl(P.d_out, P.z_base, P.z_split) + cyl(P.d_spigot, P.z_split, P.z_spigot)
    s = fillet(edges_at(s, P.z_base, P.d_out), P.R_base)
    s = chamfer(edges_at(s, P.z_spigot, P.d_spigot), 0.5)
    s = chamfer(edges_at(s, P.z_split, P.d_out), 0.3)
    s -= cyl(P.d_geo, P.z_geo, P.z_spigot)
    s = chamfer(edges_at(s, P.z_spigot, P.d_geo), 0.5)
    s -= cyl(P.d_vent, P.z_base, P.z_geo)
    for a in P.a_main:
        s -= cyl_at(P.d_main, P.z_base, P.z_spigot, P.r_main, a) + cyl_at(P.d_cbore, P.z_base, P.z_cbore, P.r_main, a)
    for a in P.a_foot:
        s -= cyl_at(3.3, P.z_base, P.z_base + P.foot_drill, P.r_foot, a)
    for a in P.a_clamp:
        s -= cyl_at(2.5, P.z_spigot - P.clamp_drill, P.z_spigot, P.r_clamp, a)
    return s


def pocket_face():
    f = Circle(P.d_skirt / 2) - [wedge_slot(P.boss_w, P.r_main, a) for a in P.a_main]
    vs = [v for v in f.vertices() if abs(Vector(v.X, v.Y).length - P.d_skirt / 2) < 1e-3]
    f = fillet(vs, P.R_pocket)
    return f + Circle(P.d_bore / 2)


def housing():
    s = cyl(P.d_out, P.z_split, P.z_top)
    s = fillet(edges_at(s, P.z_top, P.d_out), P.R_top)
    s = chamfer(edges_at(s, P.z_split, P.d_out), 0.3)
    s -= cyl(P.d_skirt, P.z_split, P.z_spigot)
    s -= extrude(Pos(0, 0, P.z_spigot) * pocket_face(), P.z_pocket - P.z_spigot)
    s -= cyl(P.d_bore, P.z_spigot, P.z_shoulder)
    s -= cyl(P.d_open, P.z_shoulder, P.z_top)
    s = chamfer(edges_at(s, P.z_top, P.d_open), 0.2)
    t = extrude(Plane.XZ * RectangleRounded(P.usb_w, P.usb_h, P.usb_r), 40)
    s -= Pos(0, 0, P.z_usb) * t
    for a in P.a_main:
        s -= cyl_at(P.d_insert, P.z_spigot, P.z_spigot + P.insert_depth, P.r_main, a)
    for a in P.a_ret:
        s -= cyl_at(2.05, P.z_pocket, P.z_pocket + P.ret_drill, P.r_ret, a)
    return s


def light_ring():
    s = cyl(P.lr_d, P.z_pcb_top, P.z_top) + cyl(P.lr_flange_d, P.z_lr_flange, P.z_shoulder)
    s -= cyl(P.lr_id, P.z_pcb_top, P.z_lr_lip) + cyl(P.lr_lip_d, P.z_lr_lip, P.z_top)
    s = chamfer(edges_at(s, P.z_top, P.lr_d), 0.2)
    foot = cyl(60, P.z_pcb_top, P.z_lr_bottom)
    for a in P.a_lug:
        foot -= Rot(0, 0, a) * bx(P.lug_r, 30, -P.lug_w / 2, P.lug_w / 2, P.z_pcb_top, P.z_lr_bottom)
    s -= foot
    s -= bx(-P.mod_w / 2, P.mod_w / 2, 0, 30, 0, P.z_mod)
    s -= bx(-P.usbn_w / 2, P.usbn_w / 2, -30, 0, 0, P.z_usbn)
    s -= bx(-P.key_w / 2, P.key_w / 2, 10, P.key_r, 0, P.z_lr_lip)
    return s


def button():
    s = Rot(0, 0, 180) * (cyl(P.cap_d, P.z_cap_under, P.z_cap) + cyl(P.cap_flange_d, P.z_cap_under, P.z_lr_lip))
    s = chamfer(edges_at(s, P.z_cap, P.cap_d), 0.3)
    tab = bx(-P.tab_w / 2, P.tab_w / 2, 10, P.tab_r, P.z_cap_under, P.z_lr_lip)
    s += fillet([e for e in tab.edges().filter_by(Axis.Z) if e.center().Y > 12], P.tab_fillet)
    trim = cyl(2 * P.leg_trim, 0, 20)
    for a in P.a_leg:
        s += cyl_at(P.leg_d, P.z_leg, P.z_cap_under, P.leg_r, a) & trim
    s += cyl(P.plunger_d, P.z_plunger, P.z_cap_under, P.sw_x, P.sw_y) & trim
    s -= cyl(P.rod_d, 0, P.z_rod_top, P.sw_x, P.sw_y)
    return s


def notched_disc(d, notches=True):
    f = Circle(d / 2) - [wedge_slot(P.notch_w, P.notch_r, a, round_end=False) for a in P.a_main]
    vs = [v for v in f.vertices() if abs(Vector(v.X, v.Y).length - d / 2) < 1e-3]
    f = fillet(vs, P.ret_R if d > 45 else P.cl_R)
    corner = math.hypot(P.notch_r, P.notch_w / 2)
    return fillet([v for v in f.vertices() if abs(Vector(v.X, v.Y).length - corner) < 1e-3], P.notch_in)


def retainer():
    s = extrude(Pos(0, 0, P.z_ret_bot) * notched_disc(P.ret_d), P.z_ret_top - P.z_ret_bot)
    s += cyl(P.ret_up_d, P.z_ret_bot, P.z_ret_lip)
    s -= cyl(P.ret_id, P.z_ret_bot, P.z_ret_lip) + cyl(P.ret_rec_d, 0, P.z_ret_lip)
    s -= bx(-P.ret_usb_w / 2, P.ret_usb_w / 2, -30, 0, P.z_ret_usb, 5)
    s -= bx(P.con_x0, P.con_x1, P.con_y0, P.con_y1, P.z_ret_bot, P.z_con)
    for a in P.a_ret:
        s -= cyl_at(P.ret_hole, P.z_ret_bot, P.z_ret_top, P.r_ret, a)
    return s


def clamp():
    s = extrude(Pos(0, 0, P.z_cl_bot) * notched_disc(P.cl_d), P.z_cl_top - P.z_cl_bot)
    s += cyl(P.cl_press_d, P.z_cl_press, P.z_cl_bot)
    s -= cyl(P.cl_id, P.z_cl_press, P.z_cl_top)
    h = (P.cl_csk - P.cl_hole) / 2
    for a in P.a_clamp:
        p = polar(P.r_clamp, a)
        s -= cyl_at(P.cl_hole, P.z_cl_bot, P.z_cl_top, P.r_clamp, a)
        s -= Pos(p.X, p.Y, P.z_cl_top - h / 2) * Cone(P.cl_hole / 2, P.cl_csk / 2, h)
    return s


def foot():
    """Origin at the contact face against the base; the thread points up (+z)."""
    dome = P.foot_R - math.sqrt(P.foot_R**2 - (P.foot_d / 2) ** 2)
    body = cyl(P.foot_d, -P.foot_cyl - dome, 0) & (Pos(0, 0, P.foot_R - P.foot_cyl - dome) * Sphere(P.foot_R) + cyl(P.foot_d, -P.foot_cyl, 0))
    body &= bx(-P.foot_flat / 2, P.foot_flat / 2, -9, 9, -P.foot_cyl, 0) + cyl(20, -9, -P.foot_cyl)
    pin = cyl(4.0, 0, P.foot_pin)
    pin = chamfer(edges_at(pin, P.foot_pin), 0.5)
    return body + pin


NAMES = {
    "RZ-C-001": ("alap", base),
    "RZ-C-002": ("felso-haz", housing),
    "RZ-C-003": ("fenygyuru", light_ring),
    "RZ-C-004": ("nyomogomb", button),
    "RZ-C-005": ("nyak-tarto", retainer),
    "RZ-C-006": ("geofon-leszorito", clamp),
    "RZ-C-007": ("lab", foot),
}


def bought():
    """Screws, inserts, rod, foam, geophone and the USB plug, as simple bodies in their final place."""
    b = {}
    for a in P.a_main:
        b[f"M3x12 main {a}"] = cyl_at(5.5, P.z_cbore - 3, P.z_cbore, P.r_main, a) + cyl_at(3, P.z_cbore, P.z_cbore + 12, P.r_main, a)
        b[f"insert {a}"] = cyl_at(4.0, P.z_spigot, P.z_spigot + 5, P.r_main, a) - cyl_at(3.0, P.z_spigot, P.z_spigot + 5, P.r_main, a)
    for a in P.a_ret:
        b[f"M2.5x8 {a}"] = cyl_at(4.5, P.z_ret_bot - 2.5, P.z_ret_bot, P.r_ret, a) + cyl_at(2.05, P.z_ret_bot, P.z_ret_bot + 8, P.r_ret, a)
    for a in P.a_clamp:
        p = polar(P.r_clamp, a)
        b[f"M3x10 clamp {a}"] = cyl_at(2.5, P.z_cl_top - 10, P.z_cl_top, P.r_clamp, a) + Pos(p.X, p.Y, P.z_cl_top - 0.8) * Cone(1.25, 2.8, 1.6)
    b["silicone rod"] = cyl(P.rod_d, P.z_rod_tip, P.z_rod_top, P.sw_x, P.sw_y)
    b["foam"] = cyl(10, 4.02, P.z_cap_under, 0, 1)
    b["geophone"] = cyl(25.4, P.z_geo, P.z_geo + 32) + cyl(1.6, P.z_geo + 32, P.z_geo + 34.5, 4) + cyl(1.6, P.z_geo + 32, P.z_geo + 34.5, -4)
    plug = extrude(Plane.XZ * RectangleRounded(12.35, 6.5, 2.2), 25)
    b["USB-C plug"] = Pos(0, -17.18 - 1.85, P.z_usb) * plug
    return b


def made():
    parts = {k: f() for k, (_, f) in NAMES.items()}
    feet = {f"foot {a}": Pos(*polar(P.r_foot, a, P.z_base)) * parts["RZ-C-007"] for a in P.a_foot}
    return parts, feet


def volume(s):
    return 0.0 if s is None else sum(x.volume for x in s.solids())


def board_parts():
    """Board and its parts from KiCad, moved to this frame; the geophone in that file is left out (it moved down)."""
    c = import_step(str(BOARD))
    root = c.children[0] if len(c.children) == 1 else c
    out = []
    for i, k in enumerate(root.children):
        if "geophone" in (k.label or ""):
            continue
        for s in k.solids():
            out.append((f"{k.label}#{i}", Pos(-100, 100, 0) * s))
    return out


def main():
    lines = []

    def say(t=""):
        print(t)
        lines.append(t)

    parts, feet = made()
    (OUT / "step").mkdir(parents=True, exist_ok=True)
    rho = {"RZ-C-001": 2.70, "RZ-C-002": 1.41, "RZ-C-003": 1.20, "RZ-C-004": 1.41, "RZ-C-005": 1.41, "RZ-C-006": 1.41, "RZ-C-007": 7.9}
    bad = 0
    say("1. Parts: one valid solid each")
    for k, s in parts.items():
        n = len(s.solids())
        bb = s.bounding_box()
        ok = n == 1 and s.is_valid
        bad += not ok
        say(f"  {k} {NAMES[k][0]:17s} {'ok ' if ok else 'BAD'} solids={n} size={bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f} mm  mass={volume(s) / 1000 * rho[k]:.1f} g")
        export_step(s, str(OUT / "step" / f"{k}_{NAMES[k][0]}.step"))
    buy = bought()
    asm = {k: v for k, v in parts.items() if k != "RZ-C-007"} | feet
    everything = asm | buy
    say("2. Overlaps between parts in the assembled position (mm3; threads, inserts and the rod's press fit are expected)")
    names = list(everything)
    allowed = ("M3x", "M2.5", "insert", "foot", "silicone")
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            bba, bbb = everything[a].bounding_box(), everything[b].bounding_box()
            if any(getattr(bba.min, c) > getattr(bbb.max, c) or getattr(bbb.min, c) > getattr(bba.max, c) for c in "XYZ"):
                continue
            v = volume(everything[a] & everything[b])
            if v > 0.01:
                exp = a.startswith(allowed) or b.startswith(allowed)
                bad += not exp
                say(f"  {'expected' if exp else 'CLASH   '} {a} / {b}: {v:.2f}")
    say("3. Overlaps with the board and its parts (KiCad STEP)")
    brd = board_parts()
    hits = 0
    for n, s in brd:
        sb = s.bounding_box()
        for a, b in everything.items():
            bb = b.bounding_box()
            if any(getattr(sb.min, c) > getattr(bb.max, c) or getattr(bb.min, c) > getattr(sb.max, c) for c in "XYZ"):
                continue
            v = volume(s & b)
            if v > 0.01:
                hits += 1
                bad += 1
                say(f"  CLASH {n} / {a}: {v:.2f}")
    ctl = sum(volume((Pos(0, 0, -1) * s) & parts["RZ-C-005"]) > 0.01 for _, s in brd)
    bad += ctl == 0
    say(f"  {len(brd)} board solids checked, {hits} clashes (control: board pushed 1 mm down gives {ctl} clashes, must not be 0)")
    say("4. Metal to the antenna (Espressif asks for 15 mm)")
    ant = bx(-7.7, 7.7, 10.4, 15.4, 1.6, 2.4)
    metal = {k: v for k, v in everything.items() if k == "RZ-C-001" or k.startswith(("M3", "M2.5", "insert", "geophone", "foot"))}
    for k, v in sorted(metal.items(), key=lambda kv: kv[1].distance_to(ant)):
        d = v.distance_to(ant)
        say(f"  {d:5.1f} mm  {k}{'  UNDER 15' if d < 15 else ''}")
    say("5. Button: press of the cap until things touch")
    low = [s for n, s in brd]
    for t in (0.2, 0.6, 1.0, 1.19):
        c = Pos(0, 0, -t) * parts["RZ-C-004"]
        hit = [n for n, s in brd if volume(c & s) > 0.001] + (["light ring"] if volume(c & parts["RZ-C-003"]) > 0.001 else [])
        bad += bool(hit)
        say(f"  {t:.2f} mm down: {'free' if not hit else 'TOUCHES ' + ', '.join(hit)}")
    say("6. Assembly path: light ring, board and retainer go up into the housing")
    for dz in (3, 8, 14, 20):
        for k in ("RZ-C-003", "RZ-C-005"):
            v = volume((Pos(0, 0, -dz) * parts[k]) & parts["RZ-C-002"])
            bad += v > 0.01
            if v > 0.01:
                say(f"  CLASH {k} at {dz} mm below its place: {v:.2f}")
        for n, s in brd:
            v = volume((Pos(0, 0, -dz) * s) & parts["RZ-C-002"])
            if v > 0.01:
                bad += 1
                say(f"  CLASH {n} at {dz} mm below its place: {v:.2f}")
    say("  checked at 3, 8, 14 and 20 mm")
    mass = sum(volume(v) / 1000 * rho.get(k, 7.9) for k, v in asm.items())
    say(f"Mass of the made parts {mass:.0f} g, with the 74 g geophone about {mass + 74:.0f} g (board and screws extra)")
    say(f"RESULT: {'OK' if not bad else str(bad) + ' PROBLEM(S)'}")
    (OUT / "fit_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    export_step(Compound(children=list(asm.values())), str(OUT / "step" / "RZ-C-000_osszeallitas.step"))
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
