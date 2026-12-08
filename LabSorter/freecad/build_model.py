"""Build the LabSorter shelf + gantry in FreeCAD from build/<config>.json.

Run inside FreeCAD (Macro > Execute, or through the FreeCAD MCP bridge).
First create the JSON:   .venv\\Scripts\\python -m labsorter export
Set LABSORTER_CONFIG below (or define it before running) to pick a variant.

Everything is generated: edit config/*.yaml, export again, rerun this macro.
"""
import json
import os

import FreeCAD as App
import Part

PROJECT = r"C:\Users\benedek.kaszti\Desktop\EP_RezonatingProject\LabSorter"
CONFIG = globals().get("LABSORTER_CONFIG", "shelf_current")
POSE_SLOT = globals().get("LABSORTER_POSE_SLOT", None)   # show the robot grabbing this slot

V = App.Vector


def mm_box(b):
    cx, cy, cz, hx, hy, hz = (v * 1000.0 for v in b)
    return Part.makeBox(2 * hx, 2 * hy, 2 * hz, V(cx - hx, cy - hy, cz - hz))


def add(doc, group, name, shapes, color, transparency=0):
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = Part.makeCompound(shapes)
    if App.GuiUp:
        obj.ViewObject.ShapeColor = tuple(color[:3])
        obj.ViewObject.Transparency = transparency
    group.addObject(obj)
    return obj


def build():
    data = json.load(open(os.path.join(PROJECT, "build", CONFIG + ".json"), encoding="utf-8"))
    name = "LabSorter_" + CONFIG
    if App.listDocuments().get(name):
        App.closeDocument(name)
    doc = App.newDocument(name)

    shelf = doc.addObject("App::DocumentObjectGroup", "Shelf")
    slots_by_cab = {}
    for s in data["slots"]:
        slots_by_cab.setdefault(s["id"].split("-")[0], []).append(s)
    for cab in data["cabinets"]:
        g = doc.addObject("App::DocumentObjectGroup", cab["id"])
        shelf.addObject(g)
        add(doc, g, cab["id"] + "_frame", [mm_box(b) for b in cab["frame"]], (0.12, 0.12, 0.13))
        drawers, bins, handles = [], [], []
        for s in slots_by_cab.get(cab["id"], []):
            for part, b in s["parts"]:
                if part == "body":
                    (bins if s["kind"] == "bin" else drawers).append(mm_box(b))
                else:
                    handles.append(mm_box(b))
        if drawers:
            add(doc, g, cab["id"] + "_drawers", drawers, (0.80, 0.86, 0.94), 60)
        if bins:
            add(doc, g, cab["id"] + "_bins", bins, (0.10, 0.40, 0.85))
        if handles:
            add(doc, g, cab["id"] + "_handles", handles, (0.95, 0.55, 0.10))

    if data.get("port", {}).get("frame"):
        add(doc, shelf, "Port_rack", [mm_box(b) for b in data["port"]["frame"]], (0.55, 0.42, 0.28))

    # --- robot (shown in one pose) -------------------------------------------------------
    r = data["robot"]
    wall = data["wall"]
    k = 1000.0
    rob = doc.addObject("App::DocumentObjectGroup", "Robot")
    slot = None
    if POSE_SLOT:
        slot = next(s for s in data["slots"] if s["id"] == POSE_SLOT)
    if slot:
        body = dict(slot["parts"])["body"]
        x = body[0]
        floor = body[2] - body[5] - (0.001 if any(n == "tab" for n, _ in slot["parts"]) else 0)
        front = body[1] - body[4]
        z, y = floor - r["drop_on_pick"], front - r["face_gap"]
    else:
        x, z, y = wall["width"] / 2, wall["mount_z"] + wall["height"] / 2, r["travel_y"]
    ry = r["rail_y"]
    zb, zt = r["rail_bottom_z"], r["rail_top_z"]
    x0, x1 = r["x_min"] - 0.08, r["x_max"] + 0.08
    alu = (0.72, 0.74, 0.77)
    rails = []
    for zr in (zb, zt):          # 40x40 extrusion on brackets screwed to the wall
        rails.append(Part.makeBox((x1 - x0) * k, 40, 40, V(x0 * k, ry * k - 20, zr * k - 20)))
        bx = x0 + 0.05
        while bx < x1:
            rails.append(Part.makeBox(30, (wall["depth"] - ry) * k, 30, V(bx * k - 15, ry * k - 20, zr * k - 15)))
            bx += 0.8
    add(doc, rob, "Rails_and_brackets", rails, alu)
    add(doc, rob, "Column", [Part.makeBox(60, 40, (zt - zb) * k + 60, V(x * k - 30, ry * k - 20, zb * k - 30))], alu)
    add(doc, rob, "Z_carriage", [Part.makeBox(100, 90, 100, V(x * k - 50, ry * k - 40, z * k - 50))],
        (0.25, 0.25, 0.28))
    tw, tl, tt, ts = (r[n] * k for n in ("tray_width", "tray_length", "tray_thickness", "tray_slot"))
    pw = (tw - ts) / 2
    tray = [Part.makeBox(pw, tl, tt, V(x * k - tw / 2, y * k - tl, z * k - tt)),
            Part.makeBox(pw, tl, tt, V(x * k + ts / 2, y * k - tl, z * k - tt))]
    add(doc, rob, "Tray", tray, (0.95, 0.45, 0.10))
    arm_len = (y - ry) * k - tl          # from the Z carriage to the back of the tray
    add(doc, rob, "Approach_arm", [Part.makeBox(30, max(arm_len, 1), 12, V(x * k - 15, ry * k, z * k - 30))],
        (0.25, 0.25, 0.28))
    h = 0.005
    hy = (y - h) * k
    hz0 = z * k - tt - 1
    add(doc, rob, "Hook_carriage", [Part.makeBox(r["hook_w"] * k, r["hook_l"] * k, r["hook_h"] * k,
                                                  V(x * k - r["hook_w"] * k / 2, hy - r["hook_l"] * k,
                                                    hz0 - r["hook_h"] * k))], (0.25, 0.25, 0.28))
    sensors = [Part.makeBox(16, 12, 10, V(x * k + sx * 65 - 8, ry * k - 6, h * k - 5))
               for h in data.get("safety", {}).get("column_heights", []) for sx in (-1, 1)]
    if sensors:
        add(doc, rob, "ToF_sensors", sensors, (0.1, 0.75, 0.3))
    ps = r["pin_size"] * k
    pin_up = r["pin_travel"] * k if slot else 0
    add(doc, rob, "Hook_pin", [Part.makeBox(ps, ps, r["pin_length"] * k,
                                            V(x * k - ps / 2, hy - ps / 2, z * k - 1 - r["pin_length"] * k + pin_up))],
        (0.85, 0.10, 0.10))

    doc.recompute()
    if App.GuiUp:
        import FreeCADGui as Gui
        Gui.ActiveDocument.ActiveView.viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")
    out = os.path.join(PROJECT, "cad", name + ".FCStd")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    doc.saveAs(out)
    print("built", name, "-", len(data["cabinets"]), "cabinets,", len(data["slots"]), "locations ->", out)


build()
