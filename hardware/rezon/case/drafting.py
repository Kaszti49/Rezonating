"""Small drawing toolkit for the Rezon case: views and sections from build123d solids, dimensions, A3 sheets as PDF."""
import math
from pathlib import Path

from build123d import Box, GeomType, Pos, Vector
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from shapely.geometry import LineString, Polygon

FONT = "osi"
W, H = 420, 297
DIRS = {  # name: (viewer position, up, right)
    "top": ((0, 0, 1), (0, 1, 0), (1, 0, 0)),
    "bottom": ((0, 0, -1), (0, 1, 0), (-1, 0, 0)),
    "yz": ((1, 0, 0), (0, 0, 1), (0, 1, 0)),  # seen from +X, right = +Y
    "xz": ((0, -1, 0), (0, 0, 1), (1, 0, 0)),  # seen from -Y, right = +X
    "back": ((0, 1, 0), (0, 0, 1), (-1, 0, 0)),
}


def hu(x, nd=2):
    s = f"{x:.{nd}f}".rstrip("0").rstrip(".")
    return ("0" if s in ("-0", "") else s).replace(".", ",")


def poly(e):
    if e.geom_type == GeomType.LINE:
        return [tuple(e @ 0)[:3], tuple(e @ 1)[:3]]
    n = max(8, min(90, int(e.length / 0.35)))
    return [tuple(e @ (i / n))[:3] for i in range(n + 1)]


class Geo:
    """2D lines of one view; cut = (axis, value): the half nearer the viewer is taken away at that plane and hatched."""

    def __init__(self, part, name="top", cut=None, hidden=False, origin=None, up=None):
        if origin is None:
            o, up, right = DIRS[name]
        else:
            o, right = origin, None
        o = Vector(*o)
        self.faces = []
        if cut is not None:
            n = o
            big = 400
            part = part & (Pos(*(n * (cut - big / 2))) * Box(big, big, big))
            r, u = Vector(*right), Vector(*up)
            for f in part.faces():
                if f.geom_type == GeomType.PLANE and abs(abs(f.normal_at().dot(n)) - 1) < 1e-6 and abs(f.center().dot(n) - cut) < 1e-5:
                    def ring(w):
                        pts = []
                        for e in w.order_edges():
                            q = [(Vector(*p).dot(r), Vector(*p).dot(u)) for p in poly(e)]
                            if pts and math.dist(pts[-1], q[0]) > math.dist(pts[-1], q[-1]):
                                q = q[::-1]
                            elif not pts:
                                first = q
                            pts += q
                        return pts
                    pg = Polygon(ring(f.outer_wire()), [ring(w) for w in f.inner_wires()])
                    self.faces.append(pg if pg.is_valid else pg.buffer(0))
        vis, hid = part.project_to_viewport(tuple(o * 1000), up, (0, 0, 0))
        self.vis = [[p[:2] for p in poly(e)] for e in vis]
        self.hid = [[p[:2] for p in poly(e)] for e in hid] if hidden else []


class Book:
    def __init__(self, path, font, title, author):
        pdfmetrics.registerFont(TTFont(FONT, str(font)))
        self.c = canvas.Canvas(str(path), pagesize=(W * mm, H * mm))
        self.c.setTitle(title)
        self.c.setAuthor(author)
        self.c.setLineCap(1)
        self.c.setLineJoin(1)

    def lw(self, w):
        self.c.setLineWidth(w * mm)

    def line(self, x1, y1, x2, y2, w=0.18, dash=None):
        self.lw(w)
        self.c.setDash([d * mm for d in dash] if dash else [])
        self.c.line(x1 * mm, y1 * mm, x2 * mm, y2 * mm)
        self.c.setDash([])

    def pline(self, pts, w=0.18, dash=None, close=False, fill=None):
        self.lw(w)
        self.c.setDash([d * mm for d in dash] if dash else [])
        p = self.c.beginPath()
        p.moveTo(pts[0][0] * mm, pts[0][1] * mm)
        for x, y in pts[1:]:
            p.lineTo(x * mm, y * mm)
        if close:
            p.close()
        if fill is not None:
            self.c.setFillGray(fill)
        self.c.drawPath(p, stroke=1 if w else 0, fill=1 if fill is not None else 0)
        self.c.setFillGray(0)
        self.c.setDash([])

    def circle(self, x, y, r, w=0.18, dash=None, fill=None):
        self.lw(w)
        self.c.setDash([d * mm for d in dash] if dash else [])
        if fill is not None:
            self.c.setFillGray(fill)
        self.c.circle(x * mm, y * mm, r * mm, stroke=1, fill=1 if fill is not None else 0)
        self.c.setFillGray(0)
        self.c.setDash([])

    def width(self, t, h):
        return pdfmetrics.stringWidth(t, FONT, h * 1.4 * mm) / mm

    def text(self, x, y, t, h=3.0, anchor="l", rot=0, bg=False):
        """h = capital height in mm (the font size is about 1.4 times that)."""
        w = self.width(t, h)
        dx = {"l": 0, "c": -w / 2, "r": -w}[anchor]
        c = self.c
        c.saveState()
        c.translate(x * mm, y * mm)
        c.rotate(rot)
        if bg:
            c.setFillGray(1)
            c.rect((dx - 0.5) * mm, -0.6 * mm, (w + 1) * mm, (h + 1.2) * mm, stroke=0, fill=1)
        c.setFillGray(0)
        c.setFont(FONT, h * 1.4 * mm)
        c.drawString(dx * mm, 0, t)
        c.restoreState()
        return w

    def arrow(self, x, y, ang, size=2.6):
        """Tip at x, y; ang = direction the arrow points to, degrees."""
        a = math.radians(ang)
        b = [(x, y)]
        for s in (1, -1):
            b.append((x - size * math.cos(a + s * 0.17), y - size * math.sin(a + s * 0.17)))
        self.pline(b, 0.05, close=True, fill=0)

    def label(self, x, y, main, tol=None, h=3.0, anchor="c", rot=0):
        """Dimension text: tol is None, a '±..' string or (upper, lower)."""
        th = h * 0.7
        w = self.width(main, h)
        tw = 0
        if isinstance(tol, str):
            main += tol
            w = self.width(main, h)
        elif tol:
            tw = max(self.width(t, th) for t in tol) + 0.8
        full = w + tw
        a = math.radians(rot)
        off = {"l": 0, "c": -full / 2, "r": -full}[anchor]
        bx, by = x + off * math.cos(a), y + off * math.sin(a)
        c = self.c
        c.saveState()
        c.translate(bx * mm, by * mm)
        c.rotate(rot)
        c.setFillGray(1)
        c.rect(-0.4 * mm, -0.5 * mm, (full + 0.8) * mm, (h + 1.0) * mm, stroke=0, fill=1)
        c.restoreState()
        self.text(bx, by, main, h, "l", rot)
        if tw:
            ux, uy = math.cos(a), math.sin(a)
            for t, dy in ((tol[0], h * 0.62), (tol[1], -h * 0.28)):
                self.text(bx + (w + 0.8) * ux - dy * uy, by + (w + 0.8) * uy + dy * ux, t, th, "l", rot)
        return full

    # sheet frame and title block -------------------------------------------------------------------
    def sheet(self, no, total, info):
        self.c.setLineCap(1)
        self.c.setLineJoin(1)
        self.pline([(20, 10), (W - 10, 10), (W - 10, H - 10), (20, H - 10)], 0.7, close=True)
        for i in range(1, 8):
            x = 20 + i * 390 / 8
            self.line(x, 10, x, 5, 0.35)
            self.line(x, H - 10, x, H - 5, 0.35)
        for i in range(8):
            x = 20 + (i + 0.5) * 390 / 8
            self.text(x, 5.6, str(i + 1), 2.5, "c")
            self.text(x, H - 8.4, str(i + 1), 2.5, "c")
        for i in range(6):
            y = H - 10 - (i + 0.5) * 277 / 6
            self.text(15, y, "ABCDEF"[i], 2.5, "c")
            self.text(W - 5, y, "ABCDEF"[i], 2.5, "c")
            if i:
                yy = H - 10 - i * 277 / 6
                self.line(15, yy, 20, yy, 0.35)
                self.line(W - 10, yy, W - 5, yy, 0.35)
        x0, y0, w = W - 10 - 180, 10, 180
        rows = [0, 9, 18, 27, 39, 48]
        self.pline([(x0, y0), (x0 + w, y0), (x0 + w, y0 + 48), (x0, y0 + 48)], 0.7, close=True, fill=1)
        for r in rows[1:-1]:
            self.line(x0, y0 + r, x0 + w, y0 + r, 0.25)

        def cell(x, y, cw, cap, val, h=2.8):
            self.text(x0 + x + 1.2, y0 + y + 6.4, cap, 1.6)
            while self.width(val, h) > cw - 2.4 and h > 1.5:
                h -= 0.1
            self.text(x0 + x + 1.2, y0 + y + 1.7, val, h)

        def vline(x, a, b):
            self.line(x0 + x, y0 + a, x0 + x, y0 + b, 0.25)

        cell(0, 0, 45, "Dátum", info["date"])
        cell(45, 0, 45, "Verzió", info["rev"])
        cell(90, 0, 30, "Lap", f"{no} / {total}")
        cell(120, 0, 60, "Formátum, vetítés", "A3, első térnegyed")
        for x in (45, 90, 120):
            vline(x, 0, 9)
        cell(0, 9, 90, "Tervezte", info["by"])
        cell(90, 9, 45, "Ellenőrizte", "")
        cell(135, 9, 45, "Méretarány", info["scale"])
        vline(90, 9, 27)
        vline(135, 9, 27)
        cell(0, 18, 90, "Általános tűrés (egyedi tűrés nélküli méretek)", "ISO 2768-m")
        cell(90, 18, 45, "Darabszám / készülék", info.get("qty", "-"))
        cell(135, 18, 45, "Felület (ahol nincs jelölve)", info.get("ra", "Ra 3,2"))
        self.text(x0 + 1.2, y0 + 36.4, "Megnevezés", 1.6)
        self.text(x0 + 1.2, y0 + 29.5, info["title"], 4.2)
        vline(120, 27, 39)
        self.text(x0 + 121.2, y0 + 36.4, "Rajzszám", 1.6)
        self.text(x0 + 121.2, y0 + 29.5, info["no"], 4.2)
        vline(90, 39, 48)
        cell(0, 39, 90, "Anyag", info.get("mat", "-"))
        cell(90, 39, 90, "Felületkezelés", info.get("finish", "-"))
        # first-angle symbol
        sx, sy = x0 + 171, y0 + 4.2
        self.circle(sx + 4, sy, 2.4, 0.25)
        self.circle(sx + 4, sy, 1.2, 0.25)
        self.pline([(sx - 5, sy - 1.2), (sx, sy - 2.4), (sx, sy + 2.4), (sx - 5, sy + 1.2)], 0.25, close=True)

    def next(self):
        self.c.showPage()

    def notes(self, x, y, head, lines, h=2.5, step=4.4, width=None):
        self.text(x, y, head, 3.2)
        y -= 6
        for t in lines:
            for i, part in enumerate(self.wrap(t, h, width) if width else [t]):
                self.text(x + (0 if i == 0 else 4), y, part, h)
                y -= step
        return y

    def wrap(self, t, h, width):
        out, cur = [], ""
        for w in t.split(" "):
            if cur and self.width(cur + " " + w, h) > width - (4 if out else 0):
                out.append(cur)
                cur = w
            else:
                cur = (cur + " " + w) if cur else w
        return out + [cur]

    def table(self, x, y, cols, rows, h=2.4, rh=5.0, head=True):
        """Top left corner at x, y; cols = widths."""
        tot = sum(cols)
        for i, r in enumerate(rows):
            yy = y - (i + 1) * rh
            xx = x
            for w, t in zip(cols, r):
                hh = h
                while self.width(t, hh) > w - 1.8 and hh > 1.4:
                    hh -= 0.1
                self.text(xx + 1, yy + (rh - h) / 2, t, hh)
                xx += w
            self.line(x, yy, x + tot, yy, 0.35 if (i == 0 and head) else 0.13)
        self.line(x, y, x + tot, y, 0.35)
        xx = x
        for w in list(cols) + [0]:
            self.line(xx, y, xx, y - rh * len(rows), 0.18)
            xx += w
        return y - rh * len(rows)

    def fcf(self, x, y, cells, h=2.6):
        """Geometric tolerance frame, lower left corner at x, y. Returns its width."""
        xx = x
        for t in cells:
            w = max(6, self.width(t, h) + 2.4)
            self.pline([(xx, y), (xx + w, y), (xx + w, y + 6), (xx, y + 6)], 0.25, close=True, fill=1)
            self.text(xx + w / 2, y + 1.7, t, h, "c")
            xx += w
        return xx - x

    def rough(self, x, y, t, h=2.4):
        """Machined-surface symbol with its tip at x, y."""
        self.pline([(x - 1.7, y + 3), (x, y), (x + 3.4, y + 6), (x + 5 + self.width(t, h), y + 6)], 0.25)
        self.line(x - 1.7, y + 3, x + 1.7, y + 3, 0.25)
        self.text(x + 4, y + 3, t, h)


class View:
    """A Geo placed on the sheet; every method takes model millimetres of that view."""

    def __init__(self, bk, geo, ox, oy, s, title=None, ty=None, hatch=45, gap=2.6):
        self.b, self.g, self.ox, self.oy, self.s = bk, geo, ox, oy, s
        for pg in geo.faces if geo else []:
            self.hatch(pg, hatch, gap)
        if geo:
            for pl in geo.hid:
                bk.pline([self.p(*q) for q in pl], 0.18, (1.6, 0.9))
            for pl in geo.vis:
                bk.pline([self.p(*q) for q in pl], 0.42)
        if title:
            bk.text(ox, oy + ty * s, title, 4.0, "c")

    def p(self, x, y):
        return self.ox + x * self.s, self.oy + y * self.s

    def hatch(self, pg, ang, gap):
        a = math.radians(ang)
        pts = Polygon([self.p(*q) for q in pg.exterior.coords], [[self.p(*q) for q in r.coords] for r in pg.interiors])
        if not pts.is_valid:
            pts = pts.buffer(0)
        ux, uy = math.cos(a), math.sin(a)
        k = int(700 / gap)
        for i in range(-k, k):
            ox, oy = -uy * i * gap, ux * i * gap
            seg = LineString([(ox - 900 * ux, oy - 900 * uy), (ox + 900 * ux, oy + 900 * uy)]).intersection(pts)
            for g in getattr(seg, "geoms", [seg]):
                if g.geom_type == "LineString" and not g.is_empty:
                    (x1, y1), (x2, y2) = g.coords[0], g.coords[-1]
                    self.b.line(x1, y1, x2, y2, 0.1)

    def axis(self, x1, y1, x2, y2):
        self.b.line(*self.p(x1, y1), *self.p(x2, y2), 0.13, (5, 1, 0.6, 1))

    def cross(self, x, y, r):
        self.axis(x - r, y, x + r, y)
        self.axis(x, y - r, x, y + r)

    def pcd(self, d, x=0, y=0):
        px, py = self.p(x, y)
        self.b.circle(px, py, d / 2 * self.s, 0.13, (5, 1, 0.6, 1))

    def thread(self, x, y, d):
        """3/4 circle of a thread's nominal diameter around a drilled hole seen from its end."""
        px, py = self.p(x, y)
        r = d / 2 * self.s
        self.b.pline([(px + r * math.cos(math.radians(t)), py + r * math.sin(math.radians(t))) for t in range(-80, 191, 6)], 0.18)

    def _dim(self, a, b, horiz, main, tol, out, h):
        bk = self.b
        (x1, y1), (x2, y2) = a, b
        L = math.dist(a, b)
        est = bk.width(main + (tol if isinstance(tol, str) else ""), h) + (bk.width(max(tol, key=len), h * 0.7) + 0.8 if tol and not isinstance(tol, str) else 0)
        inside = L > 7
        ang = 0 if horiz else 90
        ux, uy = (1, 0) if horiz else (0, 1)
        if (x2 - x1) * ux + (y2 - y1) * uy < 0:
            x1, y1, x2, y2 = x2, y2, x1, y1
        ext = 0 if inside else 5
        bk.line(x1 - ux * ext, y1 - uy * ext, x2 + ux * ext, y2 + uy * ext, 0.18)
        bk.arrow(x1, y1, ang + (180 if inside else 0))
        bk.arrow(x2, y2, ang + (0 if inside else 180))
        nx, ny = (0, 1) if horiz else (-1, 0)
        if out is None and est + 2 < L:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            bk.label(mx + nx, my + ny, main, tol, h, "c", ang)
        else:
            sgn = -1 if out == "-" else 1
            ex, ey = (x2, y2) if sgn > 0 else (x1, y1)
            st = ext + 1
            tx, ty = ex + sgn * ux * st, ey + sgn * uy * st
            bk.line(ex, ey, tx + sgn * ux * est, ty + sgn * uy * est, 0.18)
            bk.label(tx + nx, ty + ny, main, tol, h, "l" if sgn > 0 else "r", ang)

    checked = 0
    wrong = []

    @staticmethod
    def check(main, size):
        """The number written on a dimension must be the distance it spans."""
        written = float(main.strip("Ø").replace(",", "."))
        if abs(written - size) > 0.006:
            View.wrong.append(f"dimension says {main}, the drawing spans {size:.3f}")
        View.checked += 1

    def hd(self, x1, x2, yd, main, tol=None, y1=None, y2=None, out=None, h=3.0):
        """Horizontal dimension at height yd with extension lines from y1, y2."""
        self.check(main, abs(x2 - x1))
        s = 1.5 / self.s
        for x, y in ((x1, y1), (x2, y2 if y2 is not None else y1)):
            if y is not None:
                d = 1 if yd > y else -1
                self.b.line(*self.p(x, y + d * 0.8 / self.s), *self.p(x, yd + d * s), 0.13)
        self._dim(self.p(x1, yd), self.p(x2, yd), True, main, tol, out, h)

    def vd(self, y1, y2, xd, main, tol=None, x1=None, x2=None, out=None, h=3.0):
        self.check(main, abs(y2 - y1))
        s = 1.5 / self.s
        for y, x in ((y1, x1), (y2, x2 if x2 is not None else x1)):
            if x is not None:
                d = 1 if xd > x else -1
                self.b.line(*self.p(x + d * 0.8 / self.s, y), *self.p(xd + d * s, y), 0.13)
        self._dim(self.p(xd, y1), self.p(xd, y2), False, main, tol, out, h)

    def ld(self, x, y, tx, ty, lines, h=2.8, right=None, dot=False):
        """Leader from the point x, y to a text block whose shelf starts at tx, ty."""
        bk = self.b
        a, t = self.p(x, y), self.p(tx, ty)
        right = (t[0] >= a[0]) if right is None else right
        lines = [lines] if isinstance(lines, (str, tuple)) else lines
        ws = []
        for ln in lines:
            m, tol = ln if isinstance(ln, tuple) else (ln, None)
            ws.append(bk.width(m + (tol if isinstance(tol, str) else ""), h) + (bk.width(max(tol, key=len), h * 0.7) + 0.8 if tol and not isinstance(tol, str) else 0))
        w = max(ws) + 1.5
        bk.line(*a, *t, 0.18)
        bk.line(*t, t[0] + (w if right else -w), t[1], 0.18)
        if dot:
            bk.circle(*a, 0.5, 0.1, fill=0)
        else:
            bk.arrow(*a, math.degrees(math.atan2(a[1] - t[1], a[0] - t[0])))
        x0 = t[0] + (0.7 if right else -w + 0.7)
        for i, ln in enumerate(lines):
            m, tol = ln if isinstance(ln, tuple) else (ln, None)
            yy = t[1] + 1 if i == 0 else t[1] + 1 - i * (h + 1.9) - 0.6
            bk.label(x0, yy, m, tol, h, "l")
        return t

    def balloon(self, x, y, tx, ty, n):
        a, t = self.p(x, y), self.p(tx, ty)
        self.b.line(*a, *t, 0.18)
        self.b.circle(*a, 0.6, 0.1, fill=0)
        self.b.circle(*t, 4, 0.35, fill=1)
        self.b.text(t[0], t[1] - 1.5, str(n), 3.2, "c")

    def datum(self, x, y, letter, ang=270):
        """Datum triangle standing on the point x, y; ang = direction away from the surface."""
        px, py = self.p(x, y)
        a = math.radians(ang)
        ux, uy = math.cos(a), math.sin(a)
        self.b.pline([(px - uy * 1.6, py + ux * 1.6), (px + uy * 1.6, py - ux * 1.6), (px + ux * 2.6, py + uy * 2.6)], 0.1, close=True, fill=0)
        cx, cy = px + ux * 9, py + uy * 9
        self.b.line(px + ux * 2.6, py + uy * 2.6, cx - ux * 3, cy - uy * 3, 0.18)
        self.b.pline([(cx - 3, cy - 3), (cx + 3, cy - 3), (cx + 3, cy + 3), (cx - 3, cy + 3)], 0.25, close=True, fill=1)
        self.b.text(cx, cy - 1.5, letter, 3.0, "c")

    def cutline(self, x1, y1, x2, y2, dx, dy, letter):
        """Cutting plane: thin chain line, thick ends, arrows in the viewing direction dx, dy."""
        a, b = self.p(x1, y1), self.p(x2, y2)
        self.b.line(*a, *b, 0.13, (5, 1, 0.6, 1))
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for (x, y), s in ((a, 1), (b, -1)):
            self.b.line(x, y, x + s * ux * 5, y + s * uy * 5, 0.6)
            self.b.line(x, y, x + dx * 8, y + dy * 8, 0.18)
            self.b.arrow(x + dx * 8, y + dy * 8, math.degrees(math.atan2(dy, dx)), 3.4)
            self.b.text(x + dx * 5 - s * ux * 4, y + dy * 5 - s * uy * 4 - 1.7, letter, 4.0, "c")
