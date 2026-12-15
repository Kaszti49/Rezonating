"""Routes the Rezon board: reads geometry.json from build_board.py, writes routes.json.

Run (see build_board.py for the full order):
  uv run --no-project --with numpy --with scipy --with numba python hardware/rezon/scripts/route_board.py <work folder>

A maze router on a 0.05 mm grid with rip-up. Signals use the top (F), the third layer (I) and the underside (B).
The second layer is never used: it stays a whole ground plane. Ground pads get a via each, the copper fill does the rest.
"""

import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from numba import njit
from scipy.ndimage import distance_transform_edt

G = 0.05  # grid, mm
CLR, EDGE = 0.14, 0.32  # 0.12 mm is the rule
ROUND = 0.05  # a shape on the grid can be this much smaller than the real one
VIA_R, HOLE_R = 0.25, 0.1
LAYERS = "FIB"
MIN_W = {"+5V": 0.25, "VBUS": 0.25, "+3V3": 0.2, "/+5V_LED": 0.25}
WIDTH = {"+5V": 0.6, "VBUS": 0.6, "+3V3": 0.6, "/+5V_LED": 0.5, "+3V0A": 0.3, "/ADC_CAP": 0.25, "/GEO_P": 0.25}
WIDTH |= {"/GEO_SH": 0.25, "/AIN0P": 0.2, "/AIN0N": 0.2}
ANALOG = {"/GEO_P", "/GEO_SH", "/AIN0P", "/AIN0N", "+3V0A"}
UNDERSIDE = ANALOG | {"/ADC_CAP", "/ADC_CLK", "/CLK_SRC"}  # never change layer
QUIET = (0.0, 0.7, 7.0, 6.9)  # geophone input: other nets stay out of it on the two lower layers
ORDER = ["/AIN0P", "/AIN0N", "/GEO_P", "/GEO_SH", "/ADC_CAP", "/CLK_SRC", "/ADC_CLK", "+3V0A", "VBUS", "+5V", "+3V3"]
USB = {  # drawn by hand as a pair on the top side; the two contact rows join without a via
    "/USB_DN": [
        [(0, 4.45), (0, 5.3), (-0.5375, 5.85), (-0.5375, 8.5), (-0.75, 8.75), (-0.75, 10.55), (-0.6, 10.7)],
        [(-0.6, 10.7), (0.1, 10.7), (0.25, 10.55), (0.25, 9.82)],
    ],
    "/USB_DP": [
        [(0.85, 4.45), (0.85, 5.4), (0.5375, 5.75), (0.5375, 8.75), (0.65, 8.9), (0.75, 9.0), (0.75, 9.82)],
        [(0.65, 8.9), (-0.15, 8.9), (-0.25, 9.0), (-0.25, 9.82)],
    ],
}
# The protection chip's middle pads sit between the two USB lines: their vias only fit right here.
HAND = [("VBUS", (0, 6.145), (0, 6.77)), ("GND", (0, 7.995), (0, 7.42))]


@njit(cache=True)
def search(cost, via_ok, start, goal, via_cost, allowed):
    """Cheapest path over (layer, y, x). cost < 0 = blocked. Returns the path as flat indices, goal first."""
    nl, ny, nx = cost.shape
    n = nl * ny * nx
    plane = ny * nx
    dist = np.full(n, np.inf, np.float32)
    prev = np.full(n, -1, np.int32)
    cap = 1 << 20
    hk, hv, size = np.empty(cap, np.float32), np.empty(cap, np.int32), 0

    for s in start:
        dist[s] = 0.0
        hk[size], hv[size] = 0.0, s
        size += 1
    dx = (1, -1, 0, 0, 1, 1, -1, -1)
    dy = (0, 0, 1, -1, 1, -1, 1, -1)
    found = -1
    while size:
        k, v = hk[0], hv[0]
        size -= 1
        lk, lv = hk[size], hv[size]
        i = 0
        while True:
            c = 2 * i + 1
            if c >= size:
                break
            if c + 1 < size and hk[c + 1] < hk[c]:
                c += 1
            if hk[c] >= lk:
                break
            hk[i], hv[i] = hk[c], hv[c]
            i = c
        hk[i], hv[i] = lk, lv
        if k > dist[v]:
            continue
        if goal[v]:
            found = v
            break
        ly, rest = v // plane, v % plane
        y, x = rest // nx, rest % nx
        for m in range(8 + nl):
            if m < 8:
                y2, x2, l2 = y + dy[m], x + dx[m], ly
                if y2 < 0 or x2 < 0 or y2 >= ny or x2 >= nx:
                    continue
                c2 = cost[l2, y2, x2]
                if c2 < 0:
                    continue
                step = c2 * (1.0 if m < 4 else 1.41421)
            else:
                l2, y2, x2 = m - 8, y, x
                if l2 == ly or not allowed[l2] or via_ok[y, x] < 0 or cost[l2, y, x] < 0:
                    continue
                step = via_cost + via_ok[y, x]
            u = l2 * plane + y2 * nx + x2
            d = k + step
            if d < dist[u] - 1e-6:
                dist[u] = d
                prev[u] = v
                if size >= cap:
                    return np.array([-2], np.int32)
                i = size
                size += 1
                while i > 0:
                    p = (i - 1) // 2
                    if hk[p] <= d:
                        break
                    hk[i], hv[i] = hk[p], hv[p]
                    i = p
                hk[i], hv[i] = d, u
    if found < 0:
        return np.array([-1], np.int32)
    path = [found]
    while prev[path[-1]] >= 0:
        path.append(prev[path[-1]])
    return np.array(path, np.int32)


class Board:
    def __init__(self, geo):
        self.r, self.flat = geo["radius"], geo["flat"]
        self.x0, self.y0 = -self.r - 0.5, self.flat - 0.5
        self.nx = int(round((2 * self.r + 1) / G)) + 1
        self.ny = int(round((self.r - self.flat + 1) / G)) + 1
        self.X, self.Y = np.meshgrid(self.x0 + G * np.arange(self.nx), self.y0 + G * np.arange(self.ny))
        self.names = ["", *sorted({p["net"] for p in geo["pads"] if p["net"]})]
        self.id = {n: i for i, n in enumerate(self.names)}
        shape = (3, self.ny, self.nx)
        self.pad = np.zeros(shape, np.int32)  # net id of the pad copper, -1 = hole without net
        self.smd = np.zeros(shape, bool)
        self.pads = []
        for p in geo["pads"]:
            mask = self.polygon(p["poly"])
            net = -1 if p["npth"] or not p["net"] else self.id[p["net"]]
            on = [LAYERS.index(x) for x in p["layers"]]
            for ly in on:
                self.pad[ly][mask] = net
                self.smd[ly] |= mask
            self.pads.append({"net": p["net"], "ref": p["ref"], "pad": p["pad"], "on": on, "mask": mask, **p})
        inside = np.minimum(self.r - np.hypot(self.X, self.Y), self.Y - self.flat)
        self.edge = inside
        self.paths = {}  # net: list of [cells, vias]
        self.fixed = np.zeros(shape, np.int32)
        self.vias = []  # fixed ground vias

    def polygon(self, pts):
        """Cells whose centre lies inside the polygon."""
        inside = np.zeros((self.ny, self.nx), bool)
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1], strict=True):
            if y1 == y2:
                continue
            cross = (y1 > self.Y) != (y2 > self.Y)
            inside ^= cross & (self.X < (x2 - x1) * (self.Y - y1) / (y2 - y1) + x1)
        return inside

    def cell(self, x, y):
        return int(round((y - self.y0) / G)), int(round((x - self.x0) / G))

    def xy(self, iy, ix):
        return round(self.x0 + G * ix, 4), round(self.y0 + G * iy, 4)

    def tracks(self, skip=()):
        """Net id and half width (as a distance field) of all track and via copper."""
        own = self.fixed.copy()
        for net, paths in self.paths.items():
            if net in skip:
                continue
            for cells, _ in paths:
                for ly, y, x in cells:
                    own[ly, y, x] = self.id[net]
        return own


def far(mask):
    return distance_transform_edt(~mask) * G if mask.any() else np.full(mask.shape, 99.0)


def disc(b, at, r):
    return np.hypot(b.X - at[0], b.Y - at[1]) <= r


def stamp(b, ly, p, q, w, net):
    """A fixed track as copper."""
    (x1, y1), (x2, y2) = p, q
    dx, dy = x2 - x1, y2 - y1
    t = np.clip(((b.X - x1) * dx + (b.Y - y1) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
    b.fixed[ly][np.hypot(b.X - x1 - t * dx, b.Y - y1 - t * dy) <= w / 2] = b.id[net]


class Router:
    def __init__(self, b):
        self.b = b
        self.history = np.zeros((3, b.ny, b.nx), np.float32)
        self.tries = Counter()

    def hard(self, net):
        """Distance to pads, holes and fixed copper of other nets, per layer."""
        b, i = self.b, self.b.id[net]
        out = []
        for ly in range(3):
            d = far((b.pad[ly] != 0) & (b.pad[ly] != i))
            out.append(np.minimum(d, far((b.fixed[ly] != 0) & (b.fixed[ly] != i))) - ROUND)
        return out

    def soft(self, net):
        """Distance to the edge of other nets' routed tracks and vias."""
        b = self.b
        out = []
        groups = {}
        for other, paths in b.paths.items():
            if other == net:
                continue
            half = round(MIN_W.get(other, 0.15) / 2, 4)
            for cells, vias in paths:
                groups.setdefault(half, np.zeros((3, b.ny, b.nx), bool))[tuple(np.array(cells).T)] = True
                for y, x in vias:
                    groups.setdefault(VIA_R, np.zeros((3, b.ny, b.nx), bool))[:, y, x] = True
        for ly in range(3):
            d = np.full((b.ny, b.nx), 99.0)
            for half, mask in groups.items():
                d = np.minimum(d, far(mask[ly]) - half)
            out.append(d)
        return out

    def maps(self, net, crossing):
        b = self.b
        half = MIN_W.get(net, 0.15) / 2
        want = WIDTH.get(net, 0.15) / 2
        hard, soft = self.hard(net), self.soft(net)
        allowed = [ly == "B" or net not in UNDERSIDE for ly in LAYERS]
        x1, y1, x2, y2 = QUIET
        quiet = (b.X > x1) & (b.X < x2) & (b.Y > y1) & (b.Y < y2)
        cost = np.ones((3, b.ny, b.nx), np.float32)
        via = np.zeros((b.ny, b.nx), np.float32)
        for ly in range(3):
            c = cost[ly]
            room = np.minimum(hard[ly], soft[ly])
            c += 1.5 * np.clip((want + CLR - room) / max(want, 0.01), 0, 1) * (want > half)
            c += 0.6 * (room < half + CLR + 0.1)
            c += self.history[ly]
            c[soft[ly] < half + CLR] += crossing
            c[(hard[ly] < half + CLR) | (b.edge < half + EDGE)] = -1
            if not allowed[ly]:
                c[:] = -1
            if net not in ANALOG and LAYERS[ly] != "F":
                c[quiet] = -1
            via[soft[ly] < VIA_R + CLR] += crossing * 6
            via[hard[ly] < VIA_R + CLR] = -1e9
            via[far(b.smd[ly]) < VIA_R + 0.08] = -1e9  # no vias in solder pads
        via[(b.edge < VIA_R + EDGE) | (quiet & (net not in ANALOG))] = -1e9
        own = [v for cells_vias in b.paths.get(net, []) for v in cells_vias[1]]
        for v in own:  # holes of one net still need distance
            via[np.hypot(b.X - b.xy(*v)[0], b.Y - b.xy(*v)[1]) < 0.5] = -1e9
        return cost, via, np.array(allowed), crossing

    def pads_of(self, net):
        return [p for p in self.b.pads if p["net"] == net and not p["npth"]]

    def anchor(self, p):
        y, x = self.b.cell(*p["pos"])
        return [(ly, y, x) for ly in p["on"]]

    def connect(self, net, crossing):
        """Joins all pads of a net; returns the nets that were crossed."""
        b = self.b
        b.paths[net] = []
        pads = self.pads_of(net)
        group = list(range(len(pads)))
        masks = [[(ly, p["mask"]) for ly in p["on"]] for p in pads]
        fixed = b.fixed == b.id[net]
        for i, p in enumerate(pads):  # pads that touch, or that fixed copper already joins
            for j in range(i):
                q = pads[j]
                touch = any(a == c and (m & n).any() for a, m in masks[i] for c, n in masks[j])
                joined = fixed.any() and all(fixed[r["on"][0]][r["mask"]].any() for r in (p, q))
                if touch or joined:
                    old, new = group[i], group[j]
                    group = [new if g == old else g for g in group]
        while len(set(group)) > 1:
            cost, via, allowed, _ = self.maps(net, crossing)
            sizes = Counter(group)
            src = min(sizes, key=lambda g: (sizes[g], g))
            copper = {g: np.zeros(cost.shape, bool) for g in set(group)}
            for g, p in zip(group, pads, strict=True):
                for ly in p["on"]:
                    y, x = b.cell(*p["pos"])
                    copper[g][ly, y, x] = True
                    cost[ly, y, x] = 1.0
                    copper[g][ly] |= p["mask"] & (cost[ly] > 0)
            for cells, _, g0 in b.paths[net]:
                g = group[g0]
                copper[g][tuple(np.array(cells).T)] = True
            goal = np.zeros(cost.shape, bool)
            for g, m in copper.items():
                if g != src:
                    goal |= m
            start = np.flatnonzero(copper[src]).astype(np.int32)
            path = search(cost, via, start, goal.ravel(), 25.0, allowed)
            if path[0] < 0:
                b.paths[net] = [(c, v) for c, v, _ in b.paths[net]]
                return None
            cells = [tuple(int(v) for v in np.unravel_index(i, cost.shape)) for i in path]
            vias = [c[1:] for c, d in zip(cells, cells[1:], strict=False) if c[0] != d[0]]
            end = next(g for g, m in copper.items() if g != src and m[cells[0]])
            member = group.index(src)
            b.paths[net].append((cells, vias, member))
            group = [end if g == src else g for g in group]
        b.paths[net] = [(c, v) for c, v, _ in b.paths[net]]
        return self.crossed(net)

    def crossed(self, net):
        b = self.b
        hit = set()
        mine = np.zeros((3, b.ny, b.nx), bool)
        through = np.zeros((b.ny, b.nx), bool)
        for cells, vias in b.paths[net]:
            mine[tuple(np.array(cells).T)] = True
            for y, x in vias:
                through[y, x] = True
        half = MIN_W.get(net, 0.15) / 2
        near = [np.minimum(far(mine[ly]) - half, far(through) - VIA_R) for ly in range(3)]
        for other, paths in b.paths.items():
            if other == net:
                continue
            h = MIN_W.get(other, 0.15) / 2
            for cells, vias in paths:
                a = np.array(cells)
                bad = min(near[ly][a[a[:, 0] == ly][:, 1], a[a[:, 0] == ly][:, 2]].min(initial=99) for ly in range(3))
                bad_via = min((near[ly][y, x] for y, x in vias for ly in range(3)), default=99)
                if bad < h + CLR - 0.011 or bad_via < VIA_R + CLR - 0.011:
                    hit.add(other)
        return hit

    def run(self, nets):
        todo = list(nets)
        steps = 0
        while todo:
            net = todo.pop(0)
            self.tries[net] += 1
            steps += 1
            if steps > 600:
                print("gave up with open nets:", net, todo)
                return False
            hit = self.connect(net, 6.0 + 4.0 * self.tries[net])
            if hit is None:
                print("no way at all for", net)
                return False
            for other in sorted(hit):
                for cells, _ in self.b.paths.pop(other):
                    self.history[tuple(np.array(cells).T)] += 0.4
                if other not in todo:
                    todo.append(other)
        print("routed", len(nets), "nets in", steps, "steps")
        return True


def ground_vias(b):
    """One via per ground pad (or a shared one close by), reached by a short track on the pad's own side."""
    gnd = b.id["GND"]
    tracks, vias = [], []
    taken = [at for _, _, at in HAND]
    smd = [far(b.smd[ly]) for ly in range(3)]

    def ok_map():
        ok = b.edge > VIA_R + EDGE
        for ly in range(3):
            other = (b.pad[ly] != 0) & (b.pad[ly] != gnd) | (b.fixed[ly] != 0) & (b.fixed[ly] != gnd)
            ok &= (far(other) > VIA_R + CLR + ROUND) & (smd[ly] > VIA_R + 0.08)
        for v in [*vias, *taken]:
            ok &= np.hypot(b.X - v[0], b.Y - v[1]) > 0.55
        return ok

    def add(at):
        vias.append(at)
        for ly in range(3):
            b.fixed[ly][disc(b, at, VIA_R)] = gnd

    for at in b.thermal:
        add(tuple(at))
    skip = {("U1", "61"), ("U2", "21"), ("U3", "7"), ("U5", "2")}
    for p in [p for p in b.pads if p["net"] == "GND" and not p["hole"] and (p["ref"], p["pad"]) not in skip]:
        ly = p["on"][0]
        x, y = p["pos"]
        w = 0.2 if p["ref"] in ("U2", "U4", "U5") else 0.3
        ok = ok_map()
        other = (b.pad[ly] != 0) & (b.pad[ly] != gnd) | (b.fixed[ly] != 0) & (b.fixed[ly] != gnd)
        room = far(other) - ROUND
        best = None
        shared = [v for v in vias if math.hypot(v[0] - x, v[1] - y) < 1.3]
        d = np.hypot(b.X - x, b.Y - y) + 50 * ~ok
        order = np.argsort(d, axis=None)[:4000]
        options = [(math.hypot(v[0] - x, v[1] - y) - 0.2, v, False) for v in shared]
        options += [(d.flat[i], b.xy(*divmod(int(i), b.nx)), True) for i in order[::7] if d.flat[i] < 4]
        for _dist, v, new in sorted(options, key=lambda o: o[0]):
            n = max(2, int(math.hypot(v[0] - x, v[1] - y) / G) + 1)
            line = [b.cell(x + (v[0] - x) * k / n, y + (v[1] - y) * k / n) for k in range(n + 1)]
            if all(room[c] >= w / 2 + CLR for c in line):
                best = (v, new)
                break
        if not best:
            print("no ground via for", p["ref"], p["pad"])
            continue
        v, new = best
        if new:
            add(v)
        tracks.append({"net": "GND", "layer": LAYERS[ly], "a": [x, y], "b": list(v), "w": w})
        stamp(b, ly, (x, y), v, w, "GND")
    return tracks, vias


def stitch(b, router, vias):
    """Extra ground vias wherever there is room, closer together next to the antenna."""
    hard, soft = router.hard("GND"), router.soft("GND")
    ok = b.edge > VIA_R + EDGE
    for ly in range(3):
        ok &= (np.minimum(hard[ly], soft[ly]) > VIA_R + CLR + 0.07) & (far(b.smd[ly]) > VIA_R + 0.1)
    extra = []
    ys, xs = np.nonzero(ok)
    for y, x in sorted(zip(ys.tolist(), xs.tolist(), strict=True)):
        at = b.xy(y, x)
        gap = 0.9 if at[1] < b.flat + 1.2 else 1.7
        if all(math.hypot(at[0] - v[0], at[1] - v[1]) >= gap for v in [*vias, *extra]):
            extra.append(at)
    return extra


def fatten(b, router):
    """Gives each track the widest copper that still keeps its distance."""
    tracks, vias = [], []
    for net in sorted(b.paths, key=lambda n: -WIDTH.get(n, 0.15)):
        low, want = MIN_W.get(net, 0.15), WIDTH.get(net, 0.15)
        hard, soft = router.hard(net), router.soft(net)
        sizes = [w for w in (0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6) if low <= w <= want]
        widest = []
        for ly in range(3):
            room = np.minimum(np.minimum(hard[ly], soft[ly]) - CLR, b.edge - EDGE)
            grid = np.full(room.shape, low)
            for w in sizes:
                grid[room >= w / 2] = w
            widest.append(grid)
        for cells, holes in b.paths[net]:
            vias += [{"net": net, "at": list(b.xy(*h))} for h in holes]
            i = 0
            while i < len(cells) - 1:
                a, c = cells[i], cells[i + 1]
                if a[0] != c[0]:
                    i += 1
                    continue
                step = (c[1] - a[1], c[2] - a[2])
                w = widest[a[0]][a[1], a[2]]
                j = i + 1
                width = min(w, widest[c[0]][c[1], c[2]])
                while j < len(cells) - 1:
                    d, e = cells[j], cells[j + 1]
                    same = e[0] == d[0] and (e[1] - d[1], e[2] - d[2]) == step
                    if not same or min(widest[d[0]][d[1], d[2]], widest[e[0]][e[1], e[2]]) != width:
                        break
                    j += 1
                end = cells[j]
                at = {"a": list(b.xy(*a[1:])), "b": list(b.xy(*end[1:]))}
                tracks.append({"net": net, "layer": LAYERS[a[0]], "w": float(width), **at})
                stamp(b, a[0], at["a"], at["b"], float(width), net)
                i = j
        for h in holes_of(b, net):
            for ly in range(3):
                b.fixed[ly][disc(b, b.xy(*h), VIA_R)] = b.id[net]
    return tracks, vias


def holes_of(b, net):
    return [h for _, holes in b.paths[net] for h in holes]


def ends(b, tracks):
    """Short links from the grid to pad centres that lie between grid points."""
    out = []
    for p in b.pads:
        if p["npth"] or not p["net"] or p["net"] == "GND":
            continue
        cx, cy = b.xy(*b.cell(*p["pos"]))
        x, y = p["pos"]
        if math.hypot(cx - x, cy - y) < 1e-6:
            continue
        for t in tracks:
            if t["net"] == p["net"] and t["layer"] in p["layers"] and [cx, cy] in (t["a"], t["b"]):
                out.append({**t, "a": [x, y], "b": [cx, cy], "w": min(t["w"], 0.2)})
                break
    return out


def main(work):
    geo = json.loads((work / "geometry.json").read_text(encoding="utf-8"))
    b = Board(geo)
    b.thermal = geo["thermal"]
    tracks = []
    for net, lines in USB.items():
        for line in lines:
            for p, q in zip(line, line[1:], strict=False):
                stamp(b, 0, p, q, 0.2, net)
                tracks.append({"net": net, "layer": "F", "a": list(p), "b": list(q), "w": 0.2})
    hand_vias = []
    for net, pad, at in HAND:
        stamp(b, 0, pad, at, 0.25, net)
        tracks.append({"net": net, "layer": "F", "a": list(pad), "b": list(at), "w": 0.25})
        hand_vias.append({"net": net, "at": list(at)})
        for ly in range(3):
            b.fixed[ly][disc(b, at, VIA_R)] = b.id[net]
        via = {"net": net, "ref": "via", "pad": "", "on": [0, 1, 2], "mask": disc(b, at, VIA_R)}
        b.pads.append({**via, "npth": False, "hole": True, "pos": list(at), "layers": list(LAYERS)})
    ground, vias = ground_vias(b)
    tracks += ground
    count = Counter(p["net"] for p in b.pads if p["net"])
    nets = [n for n in count if count[n] > 1 and n not in USB and n != "GND" and not n.startswith("unconnected")]
    rest = sorted((n for n in nets if n not in ORDER), key=lambda n: (n == "/+5V_LED", n))
    router = Router(b)
    good = router.run([n for n in ORDER if n in nets] + rest)
    extra = stitch(b, router, [*vias, *(tuple(at) for _, _, at in HAND)])
    for at in extra:
        for ly in range(3):
            b.fixed[ly][disc(b, at, VIA_R)] = b.id["GND"]
    routed, holes = fatten(b, router)
    routed += ends(b, routed)
    all_vias = [{"net": "GND", "at": list(v)} for v in [*vias, *extra]] + holes + hand_vias
    (work / "routes.json").write_text(json.dumps({"tracks": tracks + routed, "vias": all_vias}), encoding="utf-8")
    print(len(tracks) + len(routed), "tracks,", len(vias), "+", len(extra), "ground vias,", len(holes), "signal vias")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
