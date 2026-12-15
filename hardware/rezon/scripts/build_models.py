"""Makes the 3D shapes KiCad doesn't ship (3d/*.step), as simple bodies with the datasheets' outer sizes.

Run:  uv run --no-project --with cadquery python hardware/rezon/scripts/build_models.py
x to the right, y up, z = 0 at the board surface the part sits on, as KiCad expects.
"""

from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parent.parent / "3d"
BLACK, WHITE, METAL = (0.09, 0.09, 0.1), (0.93, 0.93, 0.9), (0.78, 0.79, 0.8)
GOLD, GREEN, GREY = (0.85, 0.68, 0.3), (0.03, 0.2, 0.12), (0.35, 0.36, 0.38)


def box(x1, y1, x2, y2, z1, z2):
    return cq.Workplane("XY").box(x2 - x1, y2 - y1, z2 - z1, centered=False).translate((x1, y1, z1))


def save(name, *bodies):
    asm = cq.Assembly(name=name)
    for i, (shape, colour) in enumerate(bodies):
        asm.add(shape, name=f"{name}_{i}", color=cq.Color(*colour))
    asm.export(str(OUT / f"{name}.step"))


def antenna():
    """The zigzag copper on the module's antenna strip, only for looks."""
    parts = [box(-6.6, 5.6, -6.1, 9.6, 0.8, 0.83)]
    for i in range(6):
        x = -6.1 + 1.9 * i
        parts += [box(x, 9.1, x + 1.4, 9.6, 0.8, 0.83), box(x + 0.95, 6.6, x + 1.4, 9.6, 0.8, 0.83)]
        parts += [box(x + 0.95, 6.6, x + 1.9, 7.1, 0.8, 0.83), box(x + 1.45, 6.6, x + 1.9, 9.6, 0.8, 0.83)]
    shape = parts[0]
    for p in parts[1:]:
        shape = shape.union(p)
    return shape


def main():
    OUT.mkdir(exist_ok=True)
    shield = box(-7.0, -9.75, 7.0, 4.75, 0.8, 2.4).edges("|Z").fillet(0.5)
    save("ESP32-S3-MINI-1", (box(-7.7, -10.2, 7.7, 10.3, 0, 0.8), BLACK), (shield, METAL), (antenna(), GOLD))
    lens = box(-0.65, -1.0, 0.65, 1.0, 0.28, 0.84)
    save("WS2812B-2020", (box(-1.1, -1.0, 1.1, 1.0, 0, 0.28), GREY), (lens, WHITE))
    dot = cq.Workplane("XY").circle(0.15).extrude(0.01)
    save("ADS131M02-WQFN20", (box(-1.5, -1.5, 1.5, 1.5, 0, 0.75), BLACK), (dot.translate((-1.1, 1.1, 0.75)), WHITE))
    save("SiT1602-2016", (box(-1.0, -0.8, 1.0, 0.8, 0, 0.75), BLACK), (dot.translate((-0.7, -0.5, 0.75)), WHITE))
    save("TPS7A20-X2SON", (box(-0.5, -0.5, 0.5, 0.5, 0, 0.4), BLACK), (dot.translate((-0.3, 0.3, 0.4)), WHITE))
    can = cq.Workplane("XY").circle(12.7).extrude(-32).edges().fillet(0.8)
    pins = cq.Workplane("XY").pushPoints([(-4, 0), (4, 0)]).circle(0.8).extrude(2.5)
    save("SM-24-geophone", (can, METAL), (pins, GOLD))


if __name__ == "__main__":
    main()
