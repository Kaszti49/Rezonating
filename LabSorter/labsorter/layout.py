"""Turn a shelf config into geometry: cabinets, drawer slots, the hand-over port and robot dimensions.

World frame (metres):
  x  along the wall, 0 = left edge of the shelf
  y  0 = cabinet front faces, +y goes into the wall, the robot lives at y < 0
  z  up, 0 = floor
"""
from __future__ import annotations

import json
import string
from dataclasses import dataclass, field
from pathlib import Path

from .config import load_config

MM = 0.001


@dataclass(frozen=True)
class Box:
    """Axis-aligned box: centre and half sizes, metres."""
    cx: float
    cy: float
    cz: float
    hx: float
    hy: float
    hz: float

    @staticmethod
    def span(x0, x1, y0, y1, z0, z1) -> "Box":
        return Box((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2,
                   abs(x1 - x0) / 2, abs(y1 - y0) / 2, abs(z1 - z0) / 2)

    def moved(self, dx=0.0, dy=0.0, dz=0.0) -> "Box":
        return Box(self.cx + dx, self.cy + dy, self.cz + dz, self.hx, self.hy, self.hz)

    def as_list(self):
        return [self.cx, self.cy, self.cz, self.hx, self.hy, self.hz]


@dataclass(frozen=True)
class Slot:
    """One drawer or bin position. The drawer origin is the centre-bottom of its front face."""
    id: str            # e.g. C03R1-B4
    cabinet: str       # e.g. C03R1
    kind: str          # small / bin / wide
    x: float           # centre of the drawer front
    floor_z: float     # top of the shelf the drawer stands on
    front_y: float     # y of the drawer front face when home (negative = sticks out)
    width: float
    height: float
    depth: float
    mass: float
    rgba: tuple
    stop: bool = False     # white drawers: ridge in the slot + tab under the drawer
    rest_z: float = 0.0    # drawer origin height when home (on its tab, if it has one)

    @property
    def origin(self):
        return (self.x, self.front_y, self.rest_z)

    @property
    def shape_key(self) -> str:
        """Slots with the same key can share one simulated drawer body."""
        return f"{self.kind}_{self.width*1000:.0f}x{self.height*1000:.0f}x{self.depth*1000:.0f}"


@dataclass(frozen=True)
class PortSlot:
    """A shelf in the hand-over rack next to the workbench."""
    id: str            # P1 = lowest
    x: float
    floor_z: float
    width: float


@dataclass(frozen=True)
class Cabinet:
    id: str
    type: str
    col: int
    row: int
    x0: float
    z0: float
    frame: tuple  # tuple[Box, ...] static walls, shelves, dividers and stop ridges


@dataclass(frozen=True)
class Handle:
    width: float
    height: float
    standoff: float
    thickness: float
    center_above_floor: float


@dataclass(frozen=True)
class Stop:
    ridge_h: float
    ridge_d: float
    ridge_w: float
    ridge_y0: float     # ridge starts this far behind the cabinet face
    tab_h: float
    tab_d: float
    tab_w: float
    lift: float

    @property
    def ridge_back_y(self):
        return self.ridge_y0 + self.ridge_d


@dataclass(frozen=True)
class Robot:
    rail_y: float
    rail_bottom_z: float
    rail_top_z: float
    x_min: float
    x_max: float
    z_min: float
    z_max: float
    y_min: float
    y_max: float
    travel_y: float
    tray_width: float
    tray_length: float
    tray_thickness: float
    tray_slot: float
    face_gap: float
    ramp_length: float
    ramp_drop: float
    drop_on_pick: float
    lift_on_return: float
    hook_stroke: float
    hook_w: float
    hook_l: float
    hook_h: float
    pin_size: float
    pin_length: float
    pin_travel: float
    hook_force: float
    park_distance: float
    axes: dict          # axis -> (v m/s, a m/s^2)
    profiles: dict      # name -> scale
    seat_tolerance: float


@dataclass(frozen=True)
class Safety:
    column_heights: tuple
    tray_sensors: bool
    stop_distance: float
    resume_delay: float
    timeout: float


@dataclass
class Layout:
    cfg: dict
    cabinets: list
    slots: dict = field(default_factory=dict)   # id -> Slot, ordered
    port: list = field(default_factory=list)    # [PortSlot]
    port_frame: tuple = ()
    width: float = 0.0
    height: float = 0.0
    depth: float = 0.0
    mount_z: float = 0.0
    handle: Handle | None = None
    stop: Stop | None = None
    robot: Robot | None = None
    safety: Safety | None = None

    @property
    def top_z(self):
        return self.mount_z + self.height

    def slot(self, slot_id: str) -> Slot:
        try:
            return self.slots[slot_id.upper()]
        except KeyError:
            raise KeyError(f"unknown location {slot_id!r}") from None

    def port_slot(self, port_id: str) -> PortSlot:
        for p in self.port:
            if p.id == port_id.upper():
                return p
        raise KeyError(f"unknown port slot {port_id!r}")

    def summary(self) -> dict:
        kinds = {}
        for s in self.slots.values():
            kinds[s.kind] = kinds.get(s.kind, 0) + 1
        rows = max((c.row for c in self.cabinets), default=0)
        cols = max((c.col for c in self.cabinets), default=0)
        return {"config": self.cfg.get("_source"), "cabinets": len(self.cabinets),
                "grid": f"{cols} columns x {rows} rows", "locations": len(self.slots),
                "by_kind": kinds, "port_slots": [p.id for p in self.port],
                "width_m": round(self.width, 3), "height_m": round(self.height, 3),
                "x_rail_m": round(self.robot.x_max - self.robot.x_min, 3),
                "z_stroke_m": round(self.robot.z_max - self.robot.z_min, 3)}


def drawer_parts(slot: Slot, handle: Handle, stop: Stop | None = None):
    """Boxes making up a drawer, relative to the drawer origin. Returns [(name, Box)]."""
    parts = [("body", Box.span(-slot.width / 2, slot.width / 2, 0, slot.depth, 0, slot.height))]
    hz = handle.center_above_floor
    bar_y0 = -(handle.standoff + handle.thickness)
    parts.append(("bar", Box.span(-handle.width / 2, handle.width / 2, bar_y0, -handle.standoff,
                                  hz - handle.height / 2, hz + handle.height / 2)))
    post = 0.004
    for side, sx in (("postL", -1), ("postR", 1)):
        xc = sx * (handle.width / 2 - post / 2)
        parts.append((side, Box.span(xc - post / 2, xc + post / 2, -handle.standoff, 0,
                                     hz - handle.height / 2, hz + handle.height / 2)))
    if slot.stop and stop is not None:
        parts.append(("tab", Box.span(-stop.tab_w / 2, stop.tab_w / 2, slot.depth - stop.tab_d, slot.depth,
                                      -stop.tab_h, 0)))
    return parts


def _letters(n):
    return list(string.ascii_uppercase[:n])


def _build_cabinet(cid, ctype_name, ctype, col, row, x0, z0, cab, kinds, stop_cfg, slots):
    W, H, D = cab["width"], cab["height"], cab["depth"]
    t, plate, div = cab["wall"], cab["plate"], cab["divider"]
    side_gap, top_gap, hw = cab["side_gap"], cab["top_gap"], cab["bottom_height"]
    frame = []

    def box(xa, xb, ya, yb, za, zb):
        return Box.span((x0 + xa) * MM, (x0 + xb) * MM, ya * MM, yb * MM, (z0 + za) * MM, (z0 + zb) * MM)

    def add_slot(sid, kind, xc, floor, width, height):
        k = kinds[kind]
        has_stop = bool(k.get("stop")) and stop_cfg is not None
        lift = stop_cfg["tab_height"] if has_stop else 0.0
        if has_stop:   # ridge on the slot floor, just behind the cabinet face
            rw, rd, rh = stop_cfg["ridge_width"], stop_cfg["ridge_depth"], stop_cfg["ridge_height"]
            frame.append(box(xc - rw / 2, xc + rw / 2, 0.5, 0.5 + rd, floor, floor + rh))
        slots[sid] = Slot(id=sid, cabinet=cid, kind=kind, x=(x0 + xc) * MM, floor_z=(z0 + floor) * MM,
                          front_y=-k["protrude"] * MM, width=width * MM, height=(height - lift) * MM,
                          depth=k["depth"] * MM, mass=k["mass"] / 1000.0, rgba=tuple(k["color"]),
                          stop=has_stop, rest_z=(z0 + floor + lift) * MM)

    frame += [box(0, W, 0, D, 0, t), box(0, W, 0, D, H - t, H),           # bottom, top
              box(0, t, 0, D, t, H - t), box(W - t, W, 0, D, t, H - t),   # left, right
              box(t, W - t, D - t, D, t, H - t)]                          # back
    inner = W - 2 * t
    widths = [c["width"] for c in ctype["columns"]]
    if abs(sum(widths) - inner) > 0.5:
        raise ValueError(f"cabinet type {ctype_name}: column widths {sum(widths)} != {inner}")

    z_c0 = t
    if ctype.get("bottom") == "wide":
        add_slot(f"{cid}-W", "wide", W / 2, t, inner - 2 * side_gap, hw - top_gap)
        z_c0 = t + hw

    cx0 = t
    for ci, (column, letter) in enumerate(zip(ctype["columns"], _letters(len(ctype["columns"])))):
        cw, count = column["width"], column["count"]
        pitch = (H - t - z_c0) / count
        left = cx0 + (div / 2 if ci > 0 else 0)
        right = cx0 + cw - (div / 2 if ci < len(widths) - 1 else 0)
        for i in range(count):                      # i = 0 is the bottom slot
            zp = z_c0 + i * pitch
            frame.append(box(left, right, 0, D - t, zp, zp + plate))
            add_slot(f"{cid}-{letter}{count - i}", column["kind"], cx0 + cw / 2, zp + plate,
                     cw - div - 2 * side_gap, pitch - plate - top_gap)
        if ci < len(widths) - 1:
            frame.append(box(cx0 + cw - div / 2, cx0 + cw + div / 2, 0, D - t, z_c0, H - t))
        cx0 += cw
    return Cabinet(cid, ctype_name, col, row, x0 * MM, z0 * MM, tuple(frame))


def _build_port(cfg, shelf_width_mm, depth_mm):
    p = cfg.get("port")
    if not p:
        return [], ()
    w, b, n, pitch = p["width"], p["board"], p["slots"], p["pitch"]
    x0 = shelf_width_mm + p["gap"] if p["side"] == "right" else -p["gap"] - w
    z0 = p["floor_height"]
    side = 10
    top = z0 + n * pitch
    frame = [Box.span(x0 * MM, (x0 + side) * MM, 0, depth_mm * MM, (z0 - b) * MM, top * MM),
             Box.span((x0 + w - side) * MM, (x0 + w) * MM, 0, depth_mm * MM, (z0 - b) * MM, top * MM),
             Box.span((x0 + side) * MM, (x0 + w - side) * MM, (depth_mm - 6) * MM, depth_mm * MM,
                      z0 * MM, top * MM)]
    slots = []
    for i in range(n + 1):
        zt = z0 + i * pitch
        frame.append(Box.span((x0 + side) * MM, (x0 + w - side) * MM, 0, depth_mm * MM, (zt - b) * MM, zt * MM))
        if i < n:
            slots.append(PortSlot(f"P{i + 1}", (x0 + w / 2) * MM, zt * MM, (w - 2 * side) * MM))
    return slots, tuple(frame)


def _robot(cfg, x_lo, x_hi, z_lo, z_hi, mount_z, top_z, slots, handle, stop):
    r = cfg["robot"]
    tray, hook = r["tray"], r["hook"]
    max_out = max((-s.front_y for s in slots.values()), default=0.0)
    travel_y = -(max_out + handle.standoff + handle.thickness + r["travel_margin"] * MM)
    ox = r["x_overtravel"] * MM
    lift = max(tray["lift_on_return"], stop.lift * 1000 if stop else 0) * MM
    return Robot(
        rail_y=-r["rail_offset"] * MM, rail_bottom_z=mount_z - 0.12, rail_top_z=max(top_z, z_hi) + 0.12,
        x_min=x_lo - ox, x_max=x_hi + ox, z_min=z_lo - 0.05, z_max=z_hi + lift + 0.05,
        y_min=travel_y - 0.02, y_max=0.0, travel_y=travel_y,
        tray_width=tray["width"] * MM, tray_length=tray["length"] * MM,
        tray_thickness=tray["thickness"] * MM, tray_slot=tray["slot_width"] * MM,
        face_gap=tray["face_gap"] * MM, ramp_length=tray.get("ramp_length", 0) * MM,
        ramp_drop=tray.get("ramp_drop", 0) * MM, drop_on_pick=tray["drop_on_pick"] * MM,
        lift_on_return=tray["lift_on_return"] * MM,
        hook_stroke=hook["stroke"] * MM, hook_w=hook["carriage_width"] * MM,
        hook_l=hook["carriage_length"] * MM, hook_h=hook["carriage_height"] * MM,
        pin_size=hook["pin_size"] * MM, pin_length=hook["pin_length"] * MM,
        pin_travel=hook["pin_travel"] * MM, hook_force=float(hook["max_force"]),
        park_distance=r.get("park_distance", 600) * MM,
        axes={k: (v["v"] * MM, v["a"] * MM) for k, v in r["axes"].items()},
        profiles={k: (tuple(v) if isinstance(v, (list, tuple)) else (v, v)) for k, v in r["profiles"].items()},
        seat_tolerance=r["seat_tolerance"] * MM)


def build_layout(cfg: dict | str | Path | None = None) -> Layout:
    if not isinstance(cfg, dict):
        cfg = load_config(cfg)
    shelf, cab = cfg["shelf"], cfg["cabinet"]
    stop_cfg = cfg.get("stop")
    rows = shelf["layout"]
    n_rows = len(rows)
    slots: dict[str, Slot] = {}
    cabinets = []
    n_cols = max(len(r) for r in rows)
    for list_idx, row_str in enumerate(rows):
        row = n_rows - list_idx                       # R1 = bottom
        for col_idx, letter in enumerate(row_str, start=1):
            if letter in ". ":
                continue
            if letter not in cfg["cabinet_types"]:
                raise ValueError(f"layout uses unknown cabinet type {letter!r}")
            cid = f"C{col_idx:02d}R{row}"
            x0 = (col_idx - 1) * cab["width"]
            z0 = shelf["mount_height"] + (row - 1) * cab["height"]
            cabinets.append(_build_cabinet(cid, letter, cfg["cabinet_types"][letter], col_idx, row,
                                           x0, z0, cab, cfg["slot_kinds"], stop_cfg, slots))
    cabinets.sort(key=lambda c: (c.row, c.col))
    ordered = dict(sorted(slots.items()))
    h = cfg["handle"]
    handle = Handle(h["width"] * MM, h["height"] * MM, h["standoff"] * MM, h["thickness"] * MM,
                    h["center_above_floor"] * MM)
    stop = None
    if stop_cfg:
        stop = Stop(stop_cfg["ridge_height"] * MM, stop_cfg["ridge_depth"] * MM, stop_cfg["ridge_width"] * MM,
                    0.5 * MM, stop_cfg["tab_height"] * MM, stop_cfg["tab_depth"] * MM,
                    stop_cfg["tab_width"] * MM, stop_cfg["lift"] * MM)
    width = n_cols * cab["width"] * MM
    port, port_frame = _build_port(cfg, n_cols * cab["width"], cab["depth"])
    lay = Layout(cfg=cfg, cabinets=cabinets, slots=ordered, port=port, port_frame=port_frame,
                 width=width, height=n_rows * cab["height"] * MM, depth=cab["depth"] * MM,
                 mount_z=shelf["mount_height"] * MM, handle=handle, stop=stop)
    x_lo = min([0.0] + [b.cx - b.hx for b in port_frame])
    x_hi = max([width] + [b.cx + b.hx for b in port_frame])
    floors = [s.floor_z for s in ordered.values()] + [p.floor_z for p in port]
    lay.robot = _robot(cfg, x_lo, x_hi, min(floors), max(floors), lay.mount_z, lay.top_z, ordered, handle, stop)
    sc = cfg.get("safety") or {}
    lay.safety = Safety(tuple(v * MM for v in sc.get("column_sensor_heights", [])),
                        bool(sc.get("tray_sensors", False)), sc.get("stop_distance", 300) * MM,
                        float(sc.get("resume_delay", 1.5)), float(sc.get("timeout", 60)))
    return lay


def export_json(layout: Layout, path: str | Path) -> Path:
    """Geometry dump for the FreeCAD builder (which cannot import PyYAML)."""
    r = layout.robot
    data = {
        "summary": layout.summary(),
        "wall": {"width": layout.width, "height": layout.height, "depth": layout.depth,
                 "mount_z": layout.mount_z},
        "cabinets": [{"id": c.id, "type": c.type, "frame": [b.as_list() for b in c.frame]}
                     for c in layout.cabinets],
        "port": {"frame": [b.as_list() for b in layout.port_frame],
                 "slots": [{"id": p.id, "x": p.x, "floor_z": p.floor_z} for p in layout.port]},
        "slots": [{"id": s.id, "kind": s.kind, "rgba": list(s.rgba),
                   "parts": [[n, b.moved(*s.origin).as_list()]
                             for n, b in drawer_parts(s, layout.handle, layout.stop)]}
                  for s in layout.slots.values()],
        "robot": {k: getattr(r, k) for k in r.__dataclass_fields__ if not isinstance(getattr(r, k), dict)},
        "safety": {"column_heights": list(layout.safety.column_heights)},
    }
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    return path
