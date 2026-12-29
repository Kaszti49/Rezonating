"""Rezon case: the Hungarian drawing set (PDF, A3) from the same model and numbers as rezon_case.py.

Run:  uv run --no-project --python 3.12 --with build123d,reportlab,shapely python hardware/rezon/case/rezon_case_drawings.py
"""
import math

from build123d import Box, Compound, Cylinder, Pos, Vector

import rezon_case as rc
from drafting import Book, Geo, View, hu
from rezon_case import P, polar

PDF = rc.OUT / "rezon-burkolat-gyartasi-rajz-hu.pdf"
TOTAL = 11
BASE_INFO = dict(date="2026-12-16", rev="A – ajánlatkéréshez", by="Rezonating (Kaszti Benedek)")
ALU = "EN AW-6082 T6 (AlMgSi1) alumínium"
POM = "POM-C, fekete"
ISO = dict(origin=(0.62, -1.0, 0.55), up=(0, 0, 1))


def info(**k):
    return BASE_INFO | k


def iso(bk, part, x, y, s, label=True):
    """Small pictorial view, centred at x, y."""
    g = Geo(part, **ISO)
    xs = [p[0] for pl in g.vis for p in pl]
    ys = [p[1] for pl in g.vis for p in pl]
    View(bk, g, x - (min(xs) + max(xs)) / 2 * s, y - (min(ys) + max(ys)) / 2 * s, s)
    if label:
        bk.text(x, y - (max(ys) - min(ys)) / 2 * s - 6, "Axonometrikus kép (nem méretarányos)", 2.2, "c")


def axes(v, d, flip=False, usb=True):
    """+X, +Y and the USB side around a plan view of diameter d."""
    r = d / 2
    sx = -1 if flip else 1
    b = v.b
    for (x, y, t) in ((sx, 0, "+X"), (0, 1, "+Y")):
        a, e = v.p(x * (r + 2 / v.s), y * (r + 2 / v.s)), v.p(x * (r + 9 / v.s), y * (r + 9 / v.s))
        b.line(*a, *e, 0.25)
        b.arrow(*e, math.degrees(math.atan2(e[1] - a[1], e[0] - a[0])))
        b.text(e[0] + (3.5 * x if x else 3.5), e[1] - 1.2, t, 2.6, "c")
    if usb:
        q = v.p(0, -r)
        b.text(q[0] + 3, q[1] - 6, "USB-oldal (–Y)", 2.6)


def threads(v, x, top, depth, d, up=False):
    """Thin nominal-diameter lines of a thread in a section; top = its open end."""
    e = top + depth if up else top - depth
    for s in (-1, 1):
        v.b.line(*v.p(x + s * d / 2, top), *v.p(x + s * d / 2, e), 0.18)
    v.b.line(*v.p(x - d / 2, e), *v.p(x + d / 2, e), 0.35)


def holes(rows):
    """rows: (mark, what, radius, angles) -> table lines with X and Y."""
    out = [("Jel", "Furat", "X", "Y", "R", "Szög")]
    for m, what, r, angs in rows:
        for i, a in enumerate(angs, 1):
            p = polar(r, a)
            out.append((f"{m}{i}", what, hu(p.X, 3), hu(p.Y, 3), hu(r), f"{hu(a)}°"))
    return out


def marks(v, m, r, angs, flip=False, off=3.2, size=2.6, inward=False):
    for i, a in enumerate(angs, 1):
        p = polar(r + (-off if inward else off), a)
        x, y = v.p(-p.X if flip else p.X, p.Y)
        v.b.text(x, y - size / 2, f"{m}{i}", size, "c", bg=True)


def crosses(v, r, angs, c, flip=False):
    for a in angs:
        p = polar(r, a)
        v.cross(-p.X if flip else p.X, p.Y, c)


def asm_geo(items, name, cut):
    """Section through many parts: one projection, separately hatched cut faces."""
    o = Vector(*{"yz": (1, 0, 0), "xz": (0, -1, 0)}[name])
    knife = Pos(*(o * (cut - 200))) * Box(400, 400, 400)
    halves, faces = [], []
    for key, s in items:
        h = s & knife
        if h is None or not h.solids():
            continue
        halves += h.solids()
        g = Geo.__new__(Geo)
        g.vis, g.hid = [], []
        faces.append((key, h))
    g = Geo(Compound(children=halves), name)
    return g, faces


def sheet_assembly(bk, parts, feet, buy, brd):
    bk.sheet(1, TOTAL, info(title="Rezon burkolat, összeállítás", no="RZ-C-000", scale="2,5:1", mat="lásd darabjegyzék", finish="lásd az alkatrészrajzokon", ra="–"))
    items = [(k, s) for k, s in parts.items() if k != "RZ-C-007"] + list(feet.items()) + [(k, s) for k, s in buy.items() if k != "USB-C plug"] + brd
    g, faces = asm_geo(items, "yz", 0)
    v = View(bk, g, 115, 206, 2.5)
    ang = {"RZ-C-001": 45, "RZ-C-002": 135, "RZ-C-003": 45, "RZ-C-004": 135, "RZ-C-005": 45, "RZ-C-006": 135}
    for k, h in faces:
        if k in ang:
            q = Geo(h, "yz", 0)
            for pg in q.faces:
                v.hatch(pg, ang[k], 2.2 if k in ("RZ-C-001", "RZ-C-002") else 1.3)
    bk.text(112, 273, "A–A metszet (az USB-oldal a bal oldalon)", 4, "c")
    v.axis(0, 14, 0, -57)
    v.hd(-28, 28, -60, "Ø56", y1=-50)
    v.vd(-53.03, 11, 39, "64,03", x1=24, x2=25)
    v.vd(-53.03, -50, 33.5, "3,03", x1=24, x2=26)
    v.vd(-17, 11, 33.5, "28", x1=28, x2=25)
    for n, a, t in ((2, (-26.5, -10), (-34, -6)), (1, (-18, -40), (-34, -38)), (3, (-16, 10), (-30, 18)), (4, (-5, 10), (-12, 18)), (12, (2, 6), (4, 18)), (13, (13, 3), (18, 18)),
                    (5, (24, -3.6), (41, 5)), (6, (12, -12), (41, -8)), (14, (6, -30), (41, -24)), (7, (21.5, -52), (30, -62)), (8, (-22.8, -24), (-34, -24)), (9, (-24.6, -11.5), (-34, -15))):
        v.balloon(*a, *t, n)
    rows = [("Tsz.", "Megnevezés", "Rajzszám / típus", "Db", "Anyag, megjegyzés"),
            ("1", "Alap", "RZ-C-001", "1", "EN AW-6082 T6, eloxált"), ("2", "Felső ház", "RZ-C-002", "1", "POM-C fekete"), ("3", "Fénygyűrű", "RZ-C-003", "1", "PC, opál (tejfehér)"),
            ("4", "Nyomógomb", "RZ-C-004", "1", "POM-C fekete"), ("5", "Nyáktartó gyűrű", "RZ-C-005", "1", "POM-C fekete"), ("6", "Geofon-leszorító", "RZ-C-006", "1", "POM-C fekete"),
            ("7", "Láb", "RZ-C-007", "3", "1.4305 rozsdamentes acél"),
            ("8", "Belső kulcsnyílású csavar", "ISO 4762 M3×12", "3", "A2, a ház összezárása alulról"), ("9", "Menetes betét, sárgaréz", "M3, furat Ø4, l = 5", "3", "melegen vagy besajtolva a 2. tételbe"),
            ("10", "Menetformázó csavar műanyaghoz", "2,5×8, hengeres fej", "4", "A2, az 5. tétel rögzítése"), ("11", "Süllyesztett fejű csavar", "ISO 10642 M3×10", "4", "A2, a 6. tétel rögzítése"),
            ("12", "Habszivacs korong", "Ø10×4, puha", "1", "a gomb visszatérítése"), ("13", "Nyák, beültetve", "Rezon rev. B, Ø34,5", "1", "a megrendelő adja"),
            ("14", "Geofon", "SM-24, Ø25,4×32", "1", "a megrendelő adja"), ("15", "Szilikonrúd", "Ø3×5,85", "1", "a 4. tétel furatába, a kapcsolót nyomja")]
    bk.text(228, 278, "Darabjegyzék", 4)
    bk.table(228, 274, (9, 51, 43, 8, 69), rows, rh=5.6, h=2.5)
    bk.notes(228, 172, "Működés röviden", [
        "– Az 1–7. tételt kérjük legyártani; a 8–15. tétel vásárolt vagy általunk adott alkatrész.",
        "– A geofon a padló rezgését méri. A három acélláb és a merev alumínium alap vezeti hozzá a rezgést, ezért a geofon fészke és a lábak felfekvése a legfontosabb felület.",
        "– A felső rész azért műanyag, mert a nyák +Y oldalán Wi-Fi antenna van. Az antenna 15 mm-es körzetébe nem kerülhet alumínium.",
        "– A 8–9. tétel zárja a házat; a nyákot az 5. tétel szorítja a 3. tételen át a felső házhoz.",
        "– A 10., 11. és 15. tétel ezen a metszeten nem látszik, lásd a 2. lapot.",
    ], width=180)
    bk.next()


def sheet_exploded(bk, parts, buy, brd, feet):
    bk.sheet(2, TOTAL, info(title="Robbantott ábra, előírások", no="RZ-C-000", scale="1:1", mat="–", finish="–", ra="–"))
    lift = {"RZ-C-002": 160, "RZ-C-003": 128, "RZ-C-004": 100, "brd": 64, "RZ-C-005": 40, "ret": 28, "clampscrew": 26, "RZ-C-006": 14, "geo": 4, "RZ-C-001": -24, "foot": -36, "main": -70}
    items = []

    def add(key, s, n=None):
        items.append(Pos(0, 0, lift[key]) * s)

    for k in ("RZ-C-001", "RZ-C-002", "RZ-C-003", "RZ-C-004", "RZ-C-005", "RZ-C-006"):
        add(k, parts[k])
    for s in feet.values():
        add("foot", s)
    for k, s in buy.items():
        if k.startswith("M3x12"):
            add("main", s)
        elif k.startswith("M2.5"):
            add("ret", s)
        elif k.startswith("M3x10"):
            add("clampscrew", s)
        elif k == "geophone":
            add("geo", s)
        elif k == "silicone rod":
            add("RZ-C-004", Pos(0, 0, -7) * s)
        elif k == "foam":
            add("brd", s)
    for n, s in brd:
        add("brd", s)
    solids = [x for s in items for x in s.solids()]
    g = Geo(Compound(children=solids), **ISO)
    ys = [p[1] for pl in g.vis for p in pl]
    s = 1.0
    v = View(bk, g, 92, 20 - min(ys) * s, s)
    d = Vector(*ISO["origin"]).normalized()
    right = Vector(0, 0, 1).cross(d).normalized()
    upv = d.cross(right)

    def at(x, y, z):
        q = Vector(x, y, z)
        return q.dot(right), q.dot(upv)

    z0 = {"RZ-C-002": -3, "RZ-C-003": 2.3, "RZ-C-004": 9.5, "brd": 1, "RZ-C-005": -0.5, "RZ-C-006": -12, "geo": -30, "RZ-C-001": -33}
    e = right * 1.0
    used = {1: [], -1: []}

    def put(x, y, side, ty, n):
        while any(abs(ty - u) < 10 for u in used[side]):
            ty -= 1
        used[side].append(ty)
        v.balloon(x, y, side * 48, ty, n)

    for n, key, r in ((2, "RZ-C-002", 28), (3, "RZ-C-003", 16.8), (4, "RZ-C-004", 14), (13, "brd", 16.5), (5, "RZ-C-005", 18.4), (6, "RZ-C-006", 17.8), (14, "geo", 12.7), (1, "RZ-C-001", 28)):
        x, y = at(e.X * r, e.Y * r, z0[key] + lift[key])
        put(x, y, 1, y + 3, n)
    for n, key, r, a, z in ((10, "ret", P.r_ret, 230, P.z_ret_bot - 1), (11, "clampscrew", P.r_clamp, 215, P.z_cl_top - 2), (7, "foot", P.r_foot, 210, -52), (8, "main", P.r_main, 270, -18)):
        q = polar(r, a)
        x, y = at(q.X, q.Y, z + lift[key])
        put(x, y, -1, y - 2, n)
    q = at(P.sw_x, P.sw_y, 5 - 7 + lift["RZ-C-004"])
    put(*q, -1, q[1] + 3, 15)
    y = bk.notes(176, 278, "Általános előírások (minden alkatrészre)", [
        "1. Méretek mm-ben. A tűrés nélküli méretekre ISO 2768-m érvényes.",
        "2. A STEP-fájl adja a geometriát, a rajz a tűréseket, meneteket és felületeket. Eltérés esetén a rajz az irányadó; kérjük, jelezzék.",
        "3. Minden éltől sorja el. Jelöletlen külső él letörése 0,2–0,3 × 45°, esztergált belső sarok legfeljebb R0,3.",
        "4. A megadott méretek a felületkezelés utáni, kész méretek.",
        "5. Koordináták: a nullpont az alkatrész forgástengelye. +X és +Y a rajzokon jelölve; az USB-oldal a –Y. Az alulnézeten az X tengely balra mutat.",
        "6. A szögeket felülnézetben, a +X tengelytől az óramutató járásával ellentétesen mérjük.",
        "7. A menetek metrikus, normál menetek, 6H / 6g.",
        "8. A kész darabokat kérjük zsírtalanítva, darabonként csomagolva.",
    ], width=228)
    y = bk.notes(176, y - 4, "Gyártás előtt tisztázandó", [
        "a) A geofon (SM-24) adatlapja csak névleges méretet ad (Ø25,4×32). Az alap Ø25,5 furata ellenőrzött, végleges. A 32,5 mélységet a geofon mért magassága szerint kell véglegesíteni: mélység = mért magasság + 0,5.",
        "b) A menetes betétek (9. tétel) furata gyártófüggő; a Ø4 méret a kiválasztott betét adatlapja szerint módosulhat.",
        "c) Először egy mintadarab-készletet kérünk, próbaszereléssel. Sorozat csak ennek elfogadása után.",
        "d) Ha egy méret vagy tűrés indokolatlanul drágítja a gyártást, kérjük a javaslatukat.",
    ], width=228)
    bk.notes(176, y - 4, "Összeszerelés sorrendje", [
        "1. Betétek (9) a felső házba (2). Lábak (7) az alapba (1), oldható csavarrögzítővel.",
        "2. Szilikonrúd (15) a gombba (4); a gomb alulról a fénygyűrűbe (3); a kettő együtt a felső házba.",
        "3. Habkorong (12) a nyák árnyékolt moduljára, majd a nyák (13) a helyére, végül a nyáktartó (5) négy csavarral (10).",
        "4. Geofon (14) az alapba, leszorító (6) négy csavarral (11), átlósan, több lépésben meghúzva.",
        "5. Geofon vezetéke a nyákra; a két ház össze, három csavar (8) alulról.",
    ], width=228)
    bk.next()


def sheets_base(bk, part):
    t = dict(title="Alap", no="RZ-C-001", scale="2:1", mat=ALU, finish="Eloxálás, matt sötétszürke, 10–15 µm", qty="1")
    bk.sheet(3, TOTAL, info(**t))
    a = View(bk, Geo(part, "yz", 0), 118, 268, 2, "A–A metszet", 5)
    a.axis(0, -9, 0, -54)
    a.axis(-P.r_main, -12, -P.r_main, -53)
    a.axis(P.r_foot, -36, P.r_foot, -53)
    threads(a, P.r_foot, P.z_base, P.foot_thread, 4, up=True)
    a.hd(-28, 28, -67, "Ø56", "±0,1", y1=-47)
    a.hd(-25.35, 25.35, -5, "Ø50,7", ("0", "–0,05"), y1=-14.5)
    a.hd(-12.75, 12.75, -24, "Ø25,5", ("+0,05", "0"))
    a.vd(-46.5, -14, 9, "32,5", "±0,05", x2=12.75)
    a.vd(-50, -14, 39, "36", "±0,1", x1=26, x2=25.35)
    a.vd(-17, -14, 32, "3", x1=28, x2=25.35, out="+")
    a.vd(-50, -22, -33, "28", x1=-26, x2=-25.9)
    a.hd(-P.r_main, 0, -61, "22,8", y1=-50, y2=-50)
    a.hd(0, P.r_foot, -61, "21,5", y1=-50, y2=-50)
    a.ld(-27.4, -49.4, -37, -56, "R2")
    a.datum(8, -50, "A", 270)
    a.ld(1, -48, 3, -41, ["Ø4 átmenő"])
    bk.rough(*a.p(-6, -46.5), "Ra 1,6")
    bk.line(*a.p(12.75, -38), *a.p(43, -38), 0.18)
    bk.arrow(*a.p(12.75, -38), 180)
    bk.fcf(*a.p(43, -39.5), ["⊥", "0,05", "A"])
    b = View(bk, Geo(part, "xz", 0), 308, 268, 2, "B–B metszet", 5)
    b.axis(0, -9, 0, -54)
    for s in (-1, 1):
        b.axis(s * 18, -11, s * 18, -27)
        threads(b, s * 18, P.z_spigot, P.clamp_thread, 3)
    b.hd(-18, 18, -5, "36", y1=-14, y2=-14)
    b.vd(-22, -14, 33, "8", x1=19.5, x2=25.35)
    b.vd(-24, -14, 39, "10", x1=19.25, x2=25.35)
    b.vd(-50, -17, -33, "33", "±0,1", x1=-26, x2=-28)
    b.ld(25.1, -14.2, 31, -8, "0,5×45°")
    b.ld(12.95, -14.2, 6, -19, "0,5×45°", right=False)
    b.ld(27.9, -17.2, 33, -30, "0,3×45°")
    bk.line(*b.p(-5, -46.5), *b.p(-5, -40), 0.18)
    bk.arrow(*b.p(-5, -46.5), 270)
    bk.fcf(*b.p(-5, -40), ["//", "0,05", "A"])
    bk.notes(28, 118, "Megjegyzések az alaphoz", [
        "1. A geofon fészke (Ø25,5 furat és a fenékfelület) a legfontosabb: a geofon játék nélkül feküdjön fel. A fenékfelületen esztergakés-csúcs nem maradhat.",
        "2. A Ø25,5 furat végleges; a 32,5 mélység a geofon magasságának mérése után véglegesítendő (2. lap, a pont).",
        "3. Az A felületbe csavart három láb egy síkban legyen: a láb menetes furatai körül Ø10-en ne legyen sorja.",
        "4. Az M3 és M4 menetek eloxálás közben maszkolandók, vagy eloxálás után utánmenetelendők.",
        "5. A Ø50,7 váll a felső házat (RZ-C-002, Ø51) központosítja.",
        "6. Tömeg kb. 182 g.",
    ], width=190)
    bk.next()

    bk.sheet(4, TOTAL, info(**t))
    v = View(bk, Geo(part, "top"), 112, 198, 2, "Felülnézet", 41)
    v.pcd(2 * P.r_clamp)
    v.pcd(2 * P.r_main)
    v.cutline(0, 33, 0, -33, -1, 0, "A")
    bk.text(*v.p(3, -31.5), "USB-oldal (–Y)", 2.6)
    v.cutline(-37, 0, 37, 0, 0, 1, "B")
    crosses(v, P.r_main, P.a_main, 3)
    crosses(v, P.r_clamp, P.a_clamp, 3)
    for q in P.a_clamp:
        p = polar(P.r_clamp, q)
        v.thread(p.X, p.Y, 3)
    marks(v, "F", P.r_main, P.a_main, off=-4.1)
    marks(v, "M", P.r_clamp, P.a_clamp, off=-3.4)
    p = polar(P.r_main, 30)
    v.ld(p.X + 1, p.Y + 1.4, 32, 26, ["3× Ø3,4 átmenő", "osztókör Ø45,6"])
    p = polar(P.r_clamp, 325)
    v.ld(p.X + 0.9, p.Y - 0.9, 30, -24, ["4× M3, 8 mély", "magfurat Ø2,5, 10 mély", "osztókör Ø36"])
    w = View(bk, Geo(part, "bottom"), 300, 198, 2, "Alulnézet", 41)
    w.pcd(2 * P.r_foot)
    w.cross(0, 0, 30)
    crosses(w, P.r_main, P.a_main, 4.2, True)
    crosses(w, P.r_foot, P.a_foot, 3.4, True)
    for q in P.a_foot:
        p = polar(P.r_foot, q)
        w.thread(-p.X, p.Y, 4)
    marks(w, "L", P.r_foot, P.a_foot, True, off=-4.4)
    marks(w, "F", P.r_main, P.a_main, True, off=-5.4)
    axes(w, P.d_out, True)
    p = polar(P.r_foot, 90)
    w.ld(p.X + 1.2, p.Y + 1.2, 14, 32, ["3× M4, 8 mély", "magfurat Ø3,3, 10 mély", "osztókör Ø43"])
    p = polar(P.r_main, 150)
    w.ld(-p.X + 2, p.Y + 2.3, 31, 19, ["3× Ø6,2, 28 mély", "sík fenékkel"])
    bk.text(28, 122, "Furatok helye (felülnézeti koordináták)", 3.2)
    bk.table(28, 119, (12, 78, 24, 24, 18, 18), holes([("F", "Ø3,4 átmenő, alulról Ø6,2 × 28 mély", P.r_main, P.a_main), ("L", "M4 × 8 alulról (láb)", P.r_foot, P.a_foot), ("M", "M3 × 8 felülről (leszorító)", P.r_clamp, P.a_clamp)]), rh=5.4, h=2.5)
    iso(bk, part, 320, 95, 1.0)
    bk.text(28, 52, "Középen Ø4 átmenő furat (levegő és kinyomás). Furatok helyzettűrése: Ø0,2 az A felülethez és a Ø25,5 furathoz.", 2.5)
    bk.next()


def sheets_housing(bk, part):
    t = dict(title="Felső ház", no="RZ-C-002", scale="2:1", mat=POM, finish="Külső felület egyenletes matt, karcmentes", qty="1")
    bk.sheet(5, TOTAL, info(**t))
    a = View(bk, Geo(part, "yz", 0), 118, 226, 2, "A–A metszet", 24)
    a.axis(0, 14, 0, -21)
    a.axis(-P.r_main, -4, -P.r_main, -20)
    a.hd(-28, 28, -34, "Ø56", "±0,1", y1=-16.5)
    a.hd(-25.5, 25.5, -27, "Ø51", ("+0,1", "0"), y1=-17)
    a.hd(-17.15, 17.15, 17, "Ø34,3", ("+0,1", "0"), y1=11)
    a.hd(-18.6, 18.6, 5, "Ø37,2", ("+0,1", "0"))
    a.vd(-2, 9, 12, "11", "±0,1", x1=18.6, x2=17.15)
    a.vd(-17, 11, 45, "28", "±0,1", x1=28, x2=25)
    a.vd(-17, -2, 38, "15", "±0,1", x1=28, x2=25.5)
    a.vd(-17, -14, 32, "3", x1=28, x2=25.5, out="-")
    a.vd(9, 11, 32, "2", "±0,05", x1=18.6, x2=25, out="+")
    a.vd(-14, -7, -34, "7", x1=-24.8, x2=-24.8)
    a.axis(-32, P.z_usb, -16, P.z_usb)
    a.hd(-P.r_main, 0, -21.5, "22,8", y1=-14)
    a.ld(-27.2, 10.1, -33, 18, "R3", right=False)
    a.ld(17.25, 10.9, 22, 24, "0,2×45°")
    b = View(bk, Geo(part, "xz", 0), 312, 226, 2, "B–B metszet", 24)
    b.axis(0, 14, 0, -21)
    b.ld(27.9, -16.8, 33, -24, "0,3×45°")
    b.ld(26.8, -8, 33, -4, "falvastagság 2,5")
    iso(bk, Pos(0, 0, 0) * part, 375, 105, 1.0)
    bk.notes(28, 136, "Megjegyzések a felső házhoz", [
        "1. A Ø34,3 nyílásba illesztett fénygyűrű (RZ-C-003, Ø34) körben egyenletes réssel álljon.",
        "2. A 11 ±0,1 méret (a váll és a zseb feneke között) fogja be a nyákot, ezt kérjük ellenőrizni.",
        "3. A zseb feneke és a Ø37,2 furat válla párhuzamos 0,1-en belül.",
        "4. A három betétet (M3, sárgaréz) mi ültetjük be, hacsak másként nem egyezünk meg. A betét nem állhat ki a szemek síkjából.",
        "5. Az antenna a +Y oldalon, a felső házon belül van: fém alkatrész, fémes bevonat vagy festék ide nem kerülhet.",
        "6. Befogásnál a 2,5 mm-es fal könnyen deformálódik; a Ø51 méretet kioldott állapotban kérjük mérni.",
        "7. Tömeg kb. 35 g.",
    ], width=190)
    bk.next()

    bk.sheet(6, TOTAL, info(**t))
    v = View(bk, Geo(part, "bottom"), 112, 198, 2, "Alulnézet", 41)
    v.cutline(0, 33, 0, -36, 1, 0, "A")
    v.cutline(-37, 0, 37, 0, 0, 1, "B")
    v.pcd(2 * P.r_main)
    v.pcd(2 * P.r_ret)
    crosses(v, P.r_main, P.a_main, 3, True)
    crosses(v, P.r_ret, P.a_ret, 2.4, True)
    marks(v, "B", P.r_main, P.a_main, True, off=-4.4)
    marks(v, "C", P.r_ret, P.a_ret, True, off=-3)
    p = polar(P.r_main, 150)
    v.ld(-p.X + 1.2, p.Y + 1.6, 28, 27, [("3× Ø4", ("+0,1", "0")), "7 mély, M3 betéthez", "osztókör Ø45,6"])
    p = polar(P.r_ret, 310)
    v.ld(-p.X - 0.8, p.Y - 0.7, -24, -32, ["4× Ø2,05, 8 mély", "osztókör Ø44"], right=False)
    p = polar(P.r_main, 270)
    v.hd(-4.25, 4.25, -31, "8,5", y1=-24, out="+")
    v.ld(4.9, -24.2, 22, -29, "6× R1,6")
    v.ld(16.06, 13.52, 9, 6, "3× R4,25", right=False)
    k = View(bk, Geo(part, "xz"), 308, 222, 2, "Nézet az USB-oldalról (–Y felől)", 24)
    k.axis(0, 14, 0, -20)
    k.axis(-11, P.z_usb, 11, P.z_usb)
    k.hd(-6.5, 6.5, -6, "13", "±0,1", y1=1)
    k.vd(P.z_usb - 3.6, P.z_usb + 3.6, 14, "7,2", "±0,1", x1=4, x2=4)
    k.vd(-17, P.z_usb, 34, "20,33", "±0,1", x1=28, x2=11)
    k.ld(5.8, 6.2, 12, 18, "4× R2,5")
    bk.text(308, 176, "Az USB-nyílás csak a –Y oldali falon megy át, a Ø37,2 furatig.", 2.5, "c")
    bk.text(28, 112, "Furatok helye (felülnézeti koordináták)", 3.2)
    bk.table(28, 109, (12, 78, 24, 24, 18, 18), holes([("B", "Ø4 × 7 (M3 menetes betét), a szemek síkjától", P.r_main, P.a_main), ("C", "Ø2,05 × 8 (menetformázó csavar), a zseb fenekétől", P.r_ret, P.a_ret)]), rh=5.4, h=2.5)
    bk.text(28, 58, "Furatok helyzettűrése: Ø0,2 a Ø51 furathoz. A zseb fala a Ø51-es kör, a három csavarszem kivételével.", 2.5)
    bk.next()


def sheet_ring(bk, part):
    s = 4
    bk.sheet(7, TOTAL, info(title="Fénygyűrű", no="RZ-C-003", scale="4:1", mat="Polikarbonát (PC), opál / tejfehér", finish="Matt (szórt), nem polírozott", qty="1"))
    a = View(bk, Geo(part, "xz", 0), 118, 208, s, "A–A metszet", 18)
    a.axis(0, 12.5, 0, 0.5)
    a.hd(-17, 17, 15.6, "Ø34", ("0", "–0,1"), y1=11)
    a.hd(-14, 14, 12.8, "Ø28", ("+0,1", "0"), y1=11)
    a.hd(-14.8, 14.8, 5, "Ø29,6", ("+0,1", "0"))
    a.hd(-18.4, 18.4, -1.5, "Ø36,8", ("0", "–0,1"), y1=7.2)
    a.vd(9, 11, 21, "2", "±0,05", x1=18.4, x2=17, out="+")
    a.vd(7.2, 9, 24, "1,8", x1=18.4, x2=18.4, out="-")
    a.vd(9.5, 11, -21, "1,5", "±0,05", x1=-14, x2=-17, out="+")
    a.ld(16.9, 10.9, 19, 18, "0,2×45°")
    c = View(bk, Geo(part, "yz", 0), 118, 122, s, "B–B metszet (–Y a bal oldalon)", 14)
    c.axis(0, 12.5, 0, 0.5)
    c.vd(P.z_pcb_top, 9, 22, "7,4", "±0,05", x1=15, x2=18.4)
    c.vd(P.z_pcb_top, 11, 27, "9,4", x1=15, x2=17)
    c.vd(P.z_pcb_top, P.z_lr_bottom, -20, "1,1", x1=-14, x2=-17, out="-")
    c.vd(P.z_pcb_top, P.z_usbn, -22, "3,8", x1=-15, x2=-17)
    c.vd(P.z_pcb_top, P.z_mod, 11, "2,8", x2=15, x1=15, out="-")
    v = View(bk, Geo(part, "bottom"), 312, 178, s, "Alulnézet", 25)
    v.cutline(-21, 0, 21, 0, 0, 1, "A")
    v.cutline(0, 21, 0, -21, 1, 0, "B")
    v.hd(-P.mod_w / 2, P.mod_w / 2, 6, "16,4", "±0,1", y1=12.5)
    v.hd(-P.key_w / 2, P.key_w / 2, 10.5, "2,4", ("+0,1", "0"), y1=14.7, out="+")
    v.vd(0, P.key_r, -3.5, "15,8", x2=-1.2)
    v.hd(-P.usbn_w / 2, P.usbn_w / 2, -8, "10", "±0,1", y1=-14)
    for q in P.a_lug:
        p0, p1 = polar(13, q), polar(20, q)
        v.axis(-p0.X, p0.Y, -p1.X, p1.Y)
        p = polar(21.4, q)
        bk.text(*v.p(-p.X, p.Y - 0.3), f"{hu(q)}°", 2.6, "c")
    p = polar(16.2, 315)
    v.ld(-p.X, p.Y, -13, -21, ["4× láb, 3 széles", "belső oldala R15,5"], right=False)
    bk.notes(28, 92, "Megjegyzések a fénygyűrűhöz", [
        "1. Az anyag fényszóró legyen: a nyolc LED fénye körben egyenletes csíkként látsszon. Ha opál PC nem kapható, natúr PC, mart, matt felülettel, vagy natúr (fehér) POM-C; kérjük, jelezzék.",
        "2. A 7,4 ±0,05 méret fogja be a nyákot: a négy láb talpa egy síkban, a perem felső síkjával párhuzamos 0,05-ön belül.",
        "3. A láb szögei felülnézetben értendők (az alulnézeten az X tengely balra mutat).",
        "4. A kivágások a gyűrű aljától indulnak: a 16,4 széles a Wi-Fi modulnak (+Y), a 10 széles az USB-aljzatnak (–Y), a 2,4 széles horony a gomb elfordulását gátolja (a horony sarkaiban legfeljebb R1).",
        "5. PC-hez csak alkoholmentes, PC-vel összeférő hűtő- és tisztítószer használható (feszültségi repedés).",
    ], width=195)
    bk.next()


def sheet_button(bk, part):
    s = 4
    bk.sheet(8, TOTAL, info(title="Nyomógomb", no="RZ-C-004", scale="4:1", mat=POM, finish="Felső lap egyenletes matt, karcmentes", qty="1"))
    a = View(bk, Geo(part, "xz", -P.sw_y), 118, 200, s, "A–A metszet", 18)
    a.axis(0, 12.5, 0, 5.5)
    a.axis(P.sw_x, 12, P.sw_x, 4.8)
    a.vd(P.z_cap_under, P.z_cap, 19, "2,8", "±0,05", x1=14.5, x2=13.5)
    a.vd(P.z_cap_under, P.z_lr_lip, -18, "1,5", "±0,05", x1=-14.4, x2=-14.4, out="+")
    a.vd(P.z_plunger, P.z_cap_under, 23.5, "1,55", x1=13.1, x2=14.5, out="-")
    a.vd(P.z_leg, P.z_cap_under, -22.5, "5,2", ("0", "–0,1"), x1=-14, x2=-14.4)
    a.hd(0, P.sw_x, 2, "10,6", "±0,05", y1=7.5, y2=6)
    a.ld(P.sw_x - 1.5, 7, 3, 4.7, [("Ø3", ("+0,05", "0")), "2,85 mély"], right=False)
    a.ld(13.7, 10.7, 16, 15, "0,3×45°")
    v = View(bk, Geo(part, "bottom"), 310, 190, s, "Alulnézet", 21)
    v.cross(0, 0, 17)
    v.cutline(-19, P.sw_y, 19, P.sw_y, 0, 1, "A")
    v.vd(0, P.sw_y, -4, "2", "±0,05", x1=0, x2=-8, out="-")
    v.pcd(2 * P.leg_r)
    for q in P.a_leg:
        p = polar(P.leg_r, q)
        v.cross(-p.X, p.Y, 1.6)
        p = polar(P.leg_r - 2.7, q)
        bk.text(*v.p(-p.X, p.Y - 0.3), f"{hu(q)}°", 2.6, "c", bg=True)
    v.hd(-1, 1, 18, "2", ("0", "–0,1"), y1=15.5, out="+")
    v.vd(0, P.tab_r, 9, "15,5", x2=1)
    v.ld(-P.sw_x + 1.6, P.sw_y - 1.9, -8, -7, "Ø5")
    p = polar(P.leg_r, 315)
    v.ld(-p.X - 0.2, p.Y - 0.9, -14, -19, ["4× láb Ø2, osztókör Ø27,6", "kívül Ø28,8-ra munkálva"], right=False)
    c = View(bk, Geo(part, "yz"), 118, 118, s, "Oldalnézet a +X oldalról (+Y a jobb oldalon)", 14)
    c.axis(0, 12.5, 0, 1.5)
    c.vd(P.z_leg, P.z_cap, -21, "8", x1=-12, x2=-13.5)
    c.hd(-13.8, 13.8, 0, "Ø27,6", ("0", "–0,1"), y1=10)
    c.hd(-14.55, 14.55, -3.2, "Ø29,1", ("0", "–0,1"), y1=8)
    bk.notes(28, 88, "Megjegyzések a nyomógombhoz", [
        "1. A gomb 0,2 mm körkörös réssel, akadás nélkül mozogjon a fénygyűrű Ø28 nyílásában; lökete 1,2 mm.",
        "2. A négy láb a nyákon ütközik, ez védi a kapcsolót. A lábak hossza egymáshoz képest 0,05-ön belül egyezzen.",
        "3. A Ø3 zsákfuratba Ø3×5,85 szilikonrúd kerül; a furat a kapcsoló tengelyében van (X = 10,6; Y = 2).",
        "4. A 2 széles fül (+Y) a fénygyűrű 2,4 széles hornyában fut, és elfordulás ellen véd; két külső sarka R0,5.",
        "5. A láb szögei felülnézetben értendők.",
    ], width=195)
    bk.next()


def sheet_retainer(bk, part):
    s = 3
    bk.sheet(9, TOTAL, info(title="Nyáktartó gyűrű", no="RZ-C-005", scale="3:1", mat=POM, finish="Mart / esztergált", qty="1"))
    v = View(bk, Geo(part, "top"), 112, 186, s, "Felülnézet", 31.8)
    v.cutline(0, 27.5, 0, -26, -1, 0, "A")
    v.cutline(-28.5, -3.25, 30, -3.25, 0, 1, "B")
    v.pcd(2 * P.r_ret)
    crosses(v, P.r_ret, P.a_ret, 2.4)
    marks(v, "D", P.r_ret, P.a_ret, off=-3.3)
    p = polar(P.r_ret, 170)
    v.ld(p.X - 0.5, p.Y + 1.3, -19, 29, ["4× Ø2,8 átmenő", "osztókör Ø44"], right=False)
    v.hd(-P.notch_w / 2, P.notch_w / 2, -31, "9,5", "±0,1", y1=-22)
    v.ld(3, -P.notch_r, 8, -11.5, ["3×, középtől " + hu(P.notch_r)])
    v.ld(5.65, -22.75, 13, -28.5, ["külső sarok 6× R3", "belső sarok 6× R1,5"])
    v.hd(-P.ret_usb_w / 2, P.ret_usb_w / 2, 8, "14,4", "±0,1", y1=-16)
    a = View(bk, Geo(part, "yz", 0), 300, 240, s, "A–A metszet (–Y a bal oldalon)", 10)
    a.axis(0, 4, 0, -7)
    a.hd(-16.2, 16.2, -10, "Ø32,4", y1=-4.9)
    a.hd(-17.4, 17.4, 5, "Ø34,8", ("+0,1", "0"), y1=1.2)
    a.vd(0, P.z_ret_lip, 26, "1,2", x1=17.4, x2=18.4, out="+")
    a.vd(P.z_ret_top, 0, 30, "2,4", "±0,05", x1=25, x2=17.4)
    a.vd(P.z_ret_bot, P.z_ret_lip, 35, "6,1", x1=25, x2=18.4)
    a.vd(P.z_ret_bot, P.z_ret_usb, -27.5, "4,3", x1=-18, x2=-16.5)
    b = View(bk, Geo(part, "xz", 3.25), 300, 168, s, "B–B metszet", 10)
    b.hd(P.con_x0, P.con_x1, 5.5, "7", y1=-0.9, y2=-2.4)
    b.hd(0, P.con_x0, 5.5, "14", y1=2, y2=None)
    b.axis(0, 7, 0, -7)
    b.vd(P.z_ret_bot, P.z_con, 29, "4", x1=25, x2=18)
    b.vd(P.z_ret_bot, P.z_ret_top, -27.5, "2,5", x1=-25, x2=-25)
    bk.text(308, 138, "Külső átmérő Ø50,2 (0 / –0,1); a felső perem külső átmérője Ø36,9 (0 / –0,1).", 2.6, "c")
    bk.text(308, 132, "Csatlakozónyílás: X = 14 és 21 között, Y = –7,5 és 1 között, alulról 4 mély.", 2.6, "c")
    bk.text(236, 118, "Furatok helye", 3.2)
    bk.table(236, 115, (12, 66, 24, 24, 18, 18), holes([("D", "Ø2,8 átmenő", P.r_ret, P.a_ret)]), rh=5.4, h=2.5)
    bk.notes(28, 82, "Megjegyzések a nyáktartó gyűrűhöz", [
        "1. A Ø34,8 fészekben fekszik fel a Ø34,5 nyák alja. A fészek síkja és a perem teteje közötti 2,4 ±0,05 méret határozza meg a szorítást.",
        "2. Összeszerelve a perem és a ház között kb. 0,4 mm rés marad: ez a nyák vastagságtűrését veszi fel, nem hiba.",
        "3. A csatlakozónyílás és az USB-kivágás helyzete számít (tűrés ±0,1); e két nyílás belső sarkai legfeljebb R1.",
    ], width=195)
    bk.next()


def sheet_clamp(bk, part):
    s = 3
    bk.sheet(10, TOTAL, info(title="Geofon-leszorító", no="RZ-C-006", scale="3:1", mat=POM, finish="Mart / esztergált", qty="1"))
    v = View(bk, Geo(part, "top"), 112, 190, s, "Felülnézet", 28)
    v.cutline(-27, 0, 27, 0, 0, 1, "A")
    v.pcd(2 * P.r_clamp)
    v.axis(0, 25, 0, -25)
    crosses(v, P.r_clamp, P.a_clamp, 4)
    marks(v, "E", P.r_clamp, P.a_clamp, off=-4.9)
    p = polar(P.r_clamp, 325)
    v.ld(p.X + 1.2, p.Y - 1.2, 22, -19, ["4× Ø3,4 átmenő", "süllyesztés Ø6,7×90°", "osztókör Ø36"])
    v.hd(-4.75, 4.75, -28, "9,5", "±0,1", y1=-19)
    v.vd(-P.notch_r, 0, 3, hu(P.notch_r))
    v.ld(-5.15, -21.25, -13, -26, ["külső sarok 6× R1,2", "belső sarok 6× R1,5"], right=False)
    a = View(bk, Geo(part, "xz", 0), 308, 246, s, "A–A metszet", -3)
    a.axis(0, -7, 0, -17.5)
    for q in (-18, 18):
        a.axis(q, -8, q, -15.5)
    a.hd(-22.2, 22.2, -27.5, "Ø44,4", ("0", "–0,2"), y1=-13.6)
    a.hd(-12.55, 12.55, -23, "Ø25,1", ("0", "–0,1"), y1=-14.5)
    a.hd(-10.8, 10.8, -19, "Ø21,6", y1=-14.5)
    a.vd(P.z_cl_bot, P.z_cl_top, 29, "3,5", "±0,05", x1=22.2, x2=22.2)
    a.vd(P.z_cl_press, P.z_cl_bot, -27, "0,9", "±0,05", x1=-12.5, x2=-22.2, out="-")
    iso(bk, part, 372, 128, 1.1)
    bk.text(236, 152, "Furatok helye", 3.2)
    bk.table(236, 149, (10, 34, 18, 18, 12, 14), holes([("E", "Ø3,4, süll. Ø6,7", P.r_clamp, P.a_clamp)]), rh=5.4, h=2.4)
    bk.notes(28, 96, "Megjegyzések a geofon-leszorítóhoz", [
        "1. A 0,9 magas nyomóperem (Ø25,1 / Ø21,6) a geofon tetejének külső szélét szorítja az alapba. Csak ott érhet a geofonhoz.",
        "2. Összeszerelve a leszorító és az alap között kb. 0,4 mm rés marad, hogy a csavarok valóban a geofont szorítsák.",
        "3. A 0,9 méret a geofon magasságának mérése után véglegesítendő (2. lap, a pont).",
        "4. A három kivágás a ház csavarszemeinek ad helyet (30°, 150°, 270°).",
    ], width=195)
    bk.next()


def sheet_foot(bk, part):
    s = 10
    bk.sheet(11, TOTAL, info(title="Láb", no="RZ-C-007", scale="10:1", mat="1.4305 (X8CrNiS18-9) rozsdamentes acél", finish="Nincs; a gömbfelület sima", qty="3"))
    a = View(bk, Geo(part, "xz"), 130, 190, s, "Elölnézet", 8)
    dome = P.foot_R - math.sqrt(P.foot_R**2 - 16)
    e = -P.foot_cyl - dome
    a.axis(0, 7, 0, e - 1)
    for x in (-1, 1):
        bk.line(*a.p(x * 1.65, 0), *a.p(x * 1.65, 5.5), 0.18)
    a.ld(2, 3.5, 5, 5, ["M4 – 6g"])
    a.vd(0, P.foot_pin, -7, "6", ("0", "–0,2"), x1=-4, x2=-1.5)
    a.vd(-P.foot_cyl, 0, 6, "1,5", x1=4, x2=4)
    a.vd(e, 0, 9.5, hu(-e), "±0,02", x1=0.3, x2=4)
    a.hd(-4, 4, e - 2, "Ø8", y1=-1.5)
    a.ld(2.2, e + 0.42, 6, e - 2.5, "R6 gömb")
    a.ld(1.8, 5.8, 5, 7.5, "0,5×45°")
    v = View(bk, Geo(part, "top"), 300, 190, s, "Felülnézet (a menet felől)", 6)
    v.cross(0, 0, 5)
    v.hd(-3.5, 3.5, -6.5, "7", ("0", "–0,1"), y1=-1)
    bk.text(300, 116, "két lapolás, 7-es villáskulcshoz", 2.6, "c")
    bk.notes(28, 100, "Megjegyzések a lábhoz", [
        "1. A három láb magassága (" + hu(-e) + ") egymáshoz képest 0,02-n belül egyezzen: egy befogásból, egymás után kérjük esztergálni.",
        "2. A láb sík válla teljes felületen feküdjön fel az alapra; a menet tövében legfeljebb 0,5 széles beszúrás megengedett.",
        "3. A gömbfelület Ra 0,8, karc és sorja nélkül: ez érintkezik a padlóval.",
        "4. Három láb egyenetlen padlón sem billeg, és kis, kemény felületen adja át a padló rezgését.",
        "5. Tartaléknak kérünk +1 darabot.",
    ], width=195)
    bk.next()


def main():
    parts, feet = rc.made()
    buy = rc.bought()
    brd = rc.board_parts()
    rc.OUT.mkdir(exist_ok=True)
    bk = Book(PDF, rc.HERE / "fonts" / "osifont-lgpl3fe.ttf", "Rezon burkolat – gyártási rajzok", "Rezonating")
    sheet_assembly(bk, parts, feet, buy, brd)
    sheet_exploded(bk, parts, buy, brd, feet)
    sheets_base(bk, parts["RZ-C-001"])
    sheets_housing(bk, parts["RZ-C-002"])
    sheet_ring(bk, parts["RZ-C-003"])
    sheet_button(bk, parts["RZ-C-004"])
    sheet_retainer(bk, parts["RZ-C-005"])
    sheet_clamp(bk, parts["RZ-C-006"])
    sheet_foot(bk, parts["RZ-C-007"])
    bk.c.save()
    print(PDF, f"- {View.checked} dimension texts compared with the drawn distance, {len(View.wrong)} differ")
    for w in View.wrong:
        print("  ", w)
    if View.wrong:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
