"""Places the Rezon board and turns the router's result into copper (kicad/rezon.kicad_pcb).

Run with KiCad's own Python, from the repo root, in this order:
  "%LOCALAPPDATA%/Programs/KiCad/10.0/bin/python.exe" hardware/rezon/scripts/build_board.py place <work folder>
  uv run --no-project --with numpy --with scipy --with numba python hardware/rezon/scripts/route_board.py <work folder>
  "%LOCALAPPDATA%/Programs/KiCad/10.0/bin/python.exe" hardware/rezon/scripts/build_board.py finish <work folder>
It OVERWRITES the board: once someone edits the layout by hand in KiCad, stop using this script.

Coordinates are millimetres from the centre of the circle, x to the right, y down, seen from the top.
"""

import json
import math
import os
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew

KICAD = Path(os.environ.get("KICAD_HOME", os.path.expandvars(r"%LOCALAPPDATA%\Programs\KiCad\10.0")))
HERE = Path(__file__).resolve().parent.parent / "kicad"
PCB = HERE / "rezon.kicad_pcb"
OX, OY = 100.0, 100.0  # the circle's centre on the KiCad sheet
RADIUS = 17.25
MODULE_Y = -5.1
FLAT_Y = MODULE_Y - 5.25  # the board ends where the module's antenna begins
LED_R, LED_CAP_R = 15.85, 14.0
VIA, DRILL = 0.5, 0.2

F, B = "F", "B"
PLACE = {  # ref: (x, y, rotation, side)
    "U1": (0, MODULE_Y, 0, F),
    "J1": (0, 13.5, 0, F),
    "U5": (0, 7.07, 90, F),
    "R1": (-3.3, 7.4, 90, F),
    "R2": (3.3, 7.4, 90, F),
    "F1": (-8.5, 7.7, 180, F),
    "C13": (-10.0, 5.3, 0, F),
    "D11": (-10.6, 2.95, 0, F),
    "C1": (-10.5, 1.1, 180, F),
    "U3": (-10.5, -0.75, 0, F),
    "C2": (-10.5, -2.6, 0, F),
    "C5": (-10.2, -4.3, 180, F),
    "C6": (-9.2, -6.2, 180, F),
    "R9": (-9.2, -7.5, 180, F),
    "C7": (9.2, -8.25, 0, F),
    "R3": (9.2, -7.0, 0, F),
    "SW1": (10.6, -2.0, 90, F),
    "R8": (9.3, 5.6, 0, F),
    "U2": (-2.5, 3.0, 180, B),
    "C8": (-1.8, -0.1, 90, B),
    "C9": (-2.9, -0.1, 90, B),
    "C10": (-4.0, -0.1, 90, B),
    "C11": (0.7, 2.4, 270, B),
    "R5": (2.6, 1.65, 180, B),
    "R6": (2.6, 3.15, 180, B),
    "R4": (2.6, 4.6, 180, B),
    "D9": (5.2, 1.3, 0, B),
    "D10": (5.2, 3.4, 180, B),
    "JP1": (5.2, 5.9, 180, B),
    "J2": (10.2, 2.5, 270, B),
    "U4": (4.6, -1.4, 0, B),
    "C4": (3.1, -1.4, 90, B),
    "C3": (6.1, -1.4, 90, B),
    "Y1": (-8.7, 0.2, 0, B),
    "R7": (-5.9, 0.6, 0, B),
    "C12": (-8.7, 2.2, 0, B),
    "TP1": (-10.8, 6.4, 0, B),
    "TP2": (-11.6, 3.4, 0, B),
    "TP3": (4.6, -3.7, 0, B),
    "TP4": (-7.6, 6.4, 0, B),
    "TP5": (10.8, -7.2, 0, B),
    "TP6": (-10.2, -6.6, 0, B),
    "TP7": (9.4, -3.0, 0, B),
    "TP8": (11.8, -4.6, 0, B),
}
for i, phi in enumerate((-30, 0, 30, 60, 120, 150, 180, 210)):  # clockwise, seen from the top
    a = math.radians(phi)
    PLACE[f"D{i + 1}"] = (LED_R * math.cos(a), LED_R * math.sin(a), 90 - phi, F)
    PLACE[f"C{14 + i}"] = (LED_CAP_R * math.cos(a), LED_CAP_R * math.sin(a), 270 - phi, F)

THERMAL = [(x, y) for y in (-5.05, -3.375, -1.725) for x in (-2.5, -0.825, 0.825, 2.5)]
THERMAL += [(x, y) for x in (-2.95, -2.05) for y in (2.55, 3.45)]  # under the ADC
THERMAL += [(-10.5, -1.15), (-10.5, -0.35)]  # under the 3.3 V regulator
GEOPHONE = (0, 3.5, -9.1)  # centre under the board, away from the antenna; z of its top from the board's top side
MODELS = {"U1": "ESP32-S3-MINI-1", "U2": "ADS131M02-WQFN20", "U4": "TPS7A20-X2SON", "Y1": "SiT1602-2016"}
MODELS |= {f"D{i}": "WS2812B-2020" for i in range(1, 9)}  # shapes KiCad doesn't ship, made by build_models.py


def mm(v):
    return pcbnew.FromMM(float(v))


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def back(v):
    return [round(pcbnew.ToMM(v.x) - OX, 4), round(pcbnew.ToMM(v.y) - OY, 4)]


def netlist(work):
    out = work / "netlist.xml"
    cmd = [KICAD / "bin/kicad-cli.exe", "sch", "export", "netlist", "--format", "kicadxml", "-o", out]
    subprocess.run([*map(str, cmd), str(HERE / "rezon.kicad_sch")], check=True, capture_output=True)
    return ET.parse(out).getroot()


def rules(board):
    ds = board.GetDesignSettings()
    board.SetCopperLayerCount(4)
    ds.SetBoardThickness(mm(1.6))
    # JLCPCB allows 0.09 mm track and space, 0.2 mm to a routed edge, 0.2 mm hole to track; we keep a margin.
    limits = {
        "min_clearance": 0.12,
        "min_track_width": 0.15,
        "min_via_diameter": 0.45,
        "min_through_hole_diameter": DRILL,
        "min_via_annular_width": 0.125,
        "min_hole_clearance": 0.2,
        "min_hole_to_hole": 0.25,
        "min_copper_edge_clearance": 0.25,
    }
    path = HERE / "rezon.kicad_pro"  # KiCad reads the limits from the project file, not from the board
    project = json.loads(path.read_text(encoding="utf-8"))
    project["board"]["design_settings"].setdefault("rules", {}).update(limits)
    default = {"name": "Default", "priority": 2147483647, "clearance": 0.12, "track_width": 0.2}
    default |= {"via_diameter": VIA, "via_drill": DRILL, "diff_pair_width": 0.2, "diff_pair_gap": 0.2}
    project["net_settings"]["classes"] = [default]
    path.write_text(json.dumps(project, indent=2) + "\n", encoding="utf-8", newline="\n")


def exceptions():
    """The USB socket's own pads are 0.194 mm from its locating pins, as its maker draws them. Only those may be."""
    (HERE / "rezon.kicad_dru").write_text(
        "(version 1)\n"
        '(rule "USB socket, pads to its own locating pins"\n'
        "  (constraint hole_clearance (min 0.19mm))\n"
        "  (condition \"A.memberOfFootprint('J1') && B.memberOfFootprint('J1')\"))\n",
        encoding="utf-8",
        newline="\n",
    )


def outline(board):
    x = math.sqrt(RADIUS**2 - FLAT_Y**2)
    arc = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
    arc.SetArcGeometry(pt(x, FLAT_Y), pt(0, RADIUS), pt(-x, FLAT_Y))
    line = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    line.SetStart(pt(-x, FLAT_Y))
    line.SetEnd(pt(x, FLAT_Y))
    for s in (arc, line):
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)


def text(board, value, x, y, layer, size=1.0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(value)
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(max(0.15, size * 0.15)))
    t.SetPosition(pt(x, y))
    t.SetMirrored(layer == pcbnew.B_SilkS)
    board.Add(t)


def model(fp, name, offset=(0, 0, 0)):
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = "${KIPRJMOD}/../3d/" + name + ".step"
    m.m_Offset = pcbnew.VECTOR3D(*map(float, offset))
    fp.Models().clear()
    fp.Models().append(m)


def geophone(board):
    """Not a part of the circuit: shows where the geophone hangs, on the drawing layer and in the 3D model."""
    x, y, z = GEOPHONE
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference("MK1")
    fp.SetValue("SM-24 geophone, hangs under the board")
    fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    ring = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE)
    ring.SetCenter(pcbnew.VECTOR2I(0, 0))
    ring.SetEnd(pcbnew.VECTOR2I(mm(12.7), 0))
    ring.SetLayer(pcbnew.Cmts_User)
    ring.SetWidth(mm(0.1))
    fp.Add(ring)
    model(fp, "SM-24-geophone", (0, 0, z))
    for f in fp.GetFields():
        f.SetVisible(False)
    board.Add(fp)
    fp.SetPosition(pt(x, y))


def place(work):
    root = netlist(work)
    board = pcbnew.NewBoard(str(PCB))
    rules(board)
    exceptions()
    outline(board)
    nets, pad_net = {}, {}
    for n in root.iter("net"):
        name = n.get("name")
        item = pcbnew.NETINFO_ITEM(board, name)
        board.Add(item)
        nets[name] = item
        for node in n.iter("node"):
            pad_net[node.get("ref"), node.get("pin")] = name
    missing = []
    for comp in root.iter("comp"):
        ref = comp.get("ref")
        if ref not in PLACE:
            missing.append(ref)
            continue
        lib, name = comp.findtext("footprint").split(":")
        fp = pcbnew.FootprintLoad(str(KICAD / f"share/kicad/footprints/{lib}.pretty"), name)
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(comp.findtext("value"))
        fp.SetPath(pcbnew.KIID_PATH(comp.find("sheetpath").get("tstamps") + comp.findtext("tstamps")))
        for field in comp.iter("field"):
            if field.get("name") in ("Footprint", "Datasheet", "Description", "Reference", "Value"):
                continue
            fp.SetField(field.get("name"), field.text or "")
        if comp.findtext("datasheet"):
            fp.SetField("Datasheet", comp.findtext("datasheet"))
        if comp.findtext("description"):
            fp.SetField("Description", comp.findtext("description"))
        board.Add(fp)
        x, y, rot, side = PLACE[ref]
        fp.SetPosition(pt(x, y))
        if side == B:
            fp.Flip(pt(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            fp.SetOrientationDegrees(rot)
        else:
            fp.SetOrientationDegrees(rot)
        for f in fp.GetFields():  # too dense for readable labels; the assembly drawing has them
            f.SetVisible(False)
        if ref in MODELS:
            model(fp, MODELS[ref])
        for p in fp.Pads():
            key = (ref, p.GetNumber())
            if key in pad_net:
                p.SetNet(nets[pad_net[key]])
    assert not missing, missing
    geophone(board)
    names = {1: "5V", 2: "3V3", 3: "3V0A", 4: "GND", 5: "EN", 6: "IO0", 7: "TX", 8: "RX"}
    for i, label in names.items():
        x, y, *_ = PLACE[f"TP{i}"]
        text(board, label, x, y + (-1.3 if i == 3 else 1.3), pcbnew.B_SilkS, 0.8)
    text(board, "REZON B", 0, -7.6, pcbnew.B_SilkS, 1.2)
    board.Save(str(PCB))
    dump(board, work)


def dump(board, work):
    """The geometry the router needs."""
    layers = {pcbnew.F_Cu: "F", pcbnew.B_Cu: "B"}
    pads, boxes = [], []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            on = [n for ly, n in layers.items() if p.IsOnLayer(ly)]
            hole = p.GetDrillSizeX() > 0
            if not on and not hole:
                continue  # paste-only apertures
            poly = pcbnew.SHAPE_POLY_SET()
            p.TransformShapeToPolygon(poly, pcbnew.F_Cu if "F" in on or hole else pcbnew.B_Cu, 0, mm(0.005), 0)
            o = poly.Outline(0)
            pads.append(
                {
                    "ref": fp.GetReference(),
                    "pad": p.GetNumber(),
                    "net": p.GetNetname(),
                    "layers": ["F", "I", "B"] if hole else on,
                    "hole": hole,
                    "npth": p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH,
                    "pos": back(p.GetPosition()),
                    "poly": [back(o.CPoint(i)) for i in range(o.PointCount())],
                }
            )
        for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            c = fp.GetCourtyard(layer)
            if fp.GetReference() != "U1" and c.OutlineCount():
                o = c.Outline(0)
                side = "F" if layer == pcbnew.F_CrtYd else "B"
                boxes.append([fp.GetReference(), side, [back(o.CPoint(i)) for i in range(o.PointCount())]])
    geo = {"radius": RADIUS, "flat": FLAT_Y, "pads": pads, "thermal": THERMAL, "via": VIA, "courtyards": boxes}
    (work / "geometry.json").write_text(json.dumps(geo), encoding="utf-8")
    print(len(board.GetFootprints()), "parts placed,", len(pads), "pads")


def zone(board, net, layer, priority=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetAssignedPriority(priority)
    z.SetLocalClearance(mm(0.15))
    z.SetMinThickness(mm(0.15))
    z.SetThermalReliefGap(mm(0.2))
    z.SetThermalReliefSpokeWidth(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    r = RADIUS - 0.3
    flat = FLAT_Y + 0.3
    a0 = math.asin(-flat / r)
    o = z.Outline()
    o.NewOutline()
    for k in range(181):
        a = -a0 + (math.pi + 2 * a0) * k / 180
        p = pt(r * math.cos(a), r * math.sin(a))
        o.Append(p.x, p.y)
    board.Add(z)


def finish(work):
    board = pcbnew.LoadBoard(str(PCB))
    for item in [*board.GetTracks(), *board.Zones()]:
        board.Delete(item)
    data = json.loads((work / "routes.json").read_text(encoding="utf-8"))
    layer = {"F": pcbnew.F_Cu, "I": pcbnew.In2_Cu, "B": pcbnew.B_Cu}
    for t in data["tracks"]:
        s = pcbnew.PCB_TRACK(board)
        s.SetStart(pt(*t["a"]))
        s.SetEnd(pt(*t["b"]))
        s.SetWidth(mm(t["w"]))
        s.SetLayer(layer[t["layer"]])
        s.SetNet(board.FindNet(t["net"]))
        board.Add(s)
    for v in data["vias"]:
        s = pcbnew.PCB_VIA(board)
        s.SetPosition(pt(*v["at"]))
        s.SetWidth(mm(VIA))
        s.SetDrill(mm(DRILL))
        s.SetNet(board.FindNet(v["net"]))
        board.Add(s)
    gnd = board.FindNet("GND")
    for ly in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        zone(board, gnd, ly)
    for fp in board.GetFootprints():
        for p in fp.Pads():  # heat pads join the ground copper without thin spokes
            if (fp.GetReference(), p.GetNumber()) in {("U1", "61"), ("U2", "21"), ("U3", "7"), ("U4", "5")}:
                p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(PCB))
    print(len(data["tracks"]), "tracks,", len(data["vias"]), "vias")


if __name__ == "__main__":
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    {"place": place, "finish": finish}[sys.argv[1]](folder)
