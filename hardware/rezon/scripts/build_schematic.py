"""Draws the Rezon schematic (kicad/rezon.kicad_sch) and its project symbol library.

Run:  python hardware/rezon/scripts/build_schematic.py
It OVERWRITES the schematic: once someone edits the schematic by hand in KiCad, stop using this script.
Set KICAD_SYMBOLS if KiCad's symbol folder is not in the default per-user place.
"""

import os
import re
import uuid
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "kicad"
DEFAULT_SYMBOLS = r"%LOCALAPPDATA%\Programs\KiCad\10.0\share\kicad\symbols"
SYMS = Path(os.environ.get("KICAD_SYMBOLS", os.path.expandvars(DEFAULT_SYMBOLS)))
PROJECT = "rezon"
ROOT = str(uuid.uuid5(uuid.NAMESPACE_URL, "rezonating/rezon/rev-a"))
_n = Counter()


def uid(tag):
    _n[tag] += 1
    return str(uuid.uuid5(uuid.UUID(ROOT), f"{tag}/{_n[tag]}"))


# ---------- S-expressions ----------
def parse(text):
    stack = [[]]
    for t in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()"]+', text):
        if t == "(":
            stack.append([])
        elif t == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(t)
    return stack[0][0]


def dump(x, d=0):
    if not isinstance(x, list):
        return x
    if not any(isinstance(c, list) for c in x):
        return "(" + " ".join(x) + ")"
    head = " ".join(c for c in x if not isinstance(c, list))
    pad = "\t" * (d + 1)
    return f"({head}\n" + "".join(f"{pad}{dump(c, d + 1)}\n" for c in x if isinstance(c, list)) + "\t" * d + ")"


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def uq(s):
    return s[1:-1] if s.startswith('"') else s


def kids(x, name):
    return [c for c in x if isinstance(c, list) and c and c[0] == name]


# ---------- project symbol: ADS131M02 in the WQFN-20 (TI SBAS853A, table 5-1) ----------
ADC_PINS = [  # number, name, type, x, y, angle
    (1, "AIN0P", "input", -17.78, 10.16, 0),
    (2, "AIN0N", "input", -17.78, 7.62, 0),
    (4, "AIN1P", "input", -17.78, 2.54, 0),
    (3, "AIN1N", "input", -17.78, 0, 0),
    (5, "NC", "no_connect", -17.78, -5.08, 0),
    (6, "NC", "no_connect", -17.78, -7.62, 0),
    (7, "NC", "no_connect", -17.78, -10.16, 0),
    (8, "NC", "no_connect", -17.78, -12.7, 0),
    (15, "CLKIN", "input", 17.78, 10.16, 180),
    (9, "~{SYNC}/~{RESET}", "input", 17.78, 5.08, 180),
    (11, "~{DRDY}", "output", 17.78, 2.54, 180),
    (10, "~{CS}", "input", 17.78, 0, 180),
    (12, "SCLK", "input", 17.78, -2.54, 180),
    (14, "DIN", "input", 17.78, -5.08, 180),
    (13, "DOUT", "tri_state", 17.78, -7.62, 180),
    (16, "CAP", "passive", 17.78, -12.7, 180),
    (19, "AVDD", "power_in", -2.54, 20.32, 270),
    (18, "DVDD", "power_in", 2.54, 20.32, 270),
    (20, "AGND", "power_in", -2.54, -20.32, 90),
    (17, "DGND", "power_in", 0, -20.32, 90),
    (21, "EP", "power_in", 2.54, -20.32, 90),
]


def adc_symbol():
    font = "(effects (font (size 1.27 1.27)))"
    hid = "(effects (font (size 1.27 1.27)) (hide yes))"
    pins = "".join(
        f'(pin {t} line (at {x} {y} {a}) (length 2.54) (name "{n}" {font}) (number "{num}" {font}))'
        for num, n, t, x, y, a in ADC_PINS
    )
    return parse(f"""(symbol "ADS131M02IRUKR" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "U" (at -15.24 19.05 0) {font})
      (property "Value" "ADS131M02IRUKR" (at 15.24 -19.05 0) {font})
      (property "Footprint" "Package_DFN_QFN:Texas_RUK0020B_WQFN-20-1EP_3x3mm_P0.4mm_EP1.7x1.7mm" (at 0 -25.4 0) {hid})
      (property "Datasheet" "https://www.ti.com/lit/ds/symlink/ads131m02.pdf" (at 0 -27.94 0) {hid})
      (property "Description" "2-channel 24-bit simultaneous-sampling delta-sigma ADC, WQFN-20" (at 0 -30.48 0) {hid})
      (symbol "ADS131M02IRUKR_0_1" (rectangle (start -15.24 17.78) (end 15.24 -17.78)
        (stroke (width 0.254) (type default)) (fill (type background))))
      (symbol "ADS131M02IRUKR_1_1" {pins}))""")


_libs = {}


def library(lib):
    if lib not in _libs:
        tree = parse((SYMS / f"{lib}.kicad_sym").read_text(encoding="utf-8"))
        _libs[lib] = {uq(y[1]): y for y in kids(tree, "symbol")}
    return _libs[lib]


def symbol_def(lib_id):
    """The library symbol with inheritance resolved, named like KiCad names it inside a schematic."""
    lib, name = lib_id.split(":")
    s = adc_symbol() if lib == "rezon" else library(lib)[name]
    if kids(s, "extends"):
        parent = uq(kids(s, "extends")[0][1])
        own = {uq(p[1]): p for p in kids(s, "property")}
        base = parse(dump(library(lib)[parent]).replace(f'"{parent}_', f'"{name}_'))
        out = [own.pop(uq(c[1]), c) if isinstance(c, list) and c[0] == "property" else c for c in base]
        s = out[:2] + list(own.values()) + out[2:]
    s = list(s)
    s[1] = q(lib_id)
    return s


# ---------- drawing ----------
defs, items, parts, wires, points = {}, [], {}, [], []


def r2(v):
    return round(v + 0.0, 4)


def turn(px, py, rot, mirror):
    if mirror:
        px = -px
    a = {0: (px, py), 90: (-py, px), 180: (-px, -py), 270: (py, -px)}[rot]
    return a[0], -a[1]


def place(ref, lib_id, value, x, y, rot=0, fp=None, mirror=False, texts=None, lcsc=None, note=None):
    """texts = ((dx, dy), (dx, dy)[, justify]) for the reference and the value, relative to the symbol."""
    d = defs.setdefault(lib_id, symbol_def(lib_id))
    props = {uq(p[1]): uq(p[2]) for p in kids(d, "property")}
    power_sym = lib_id.startswith("power:")
    pins = {}
    for unit in kids(d, "symbol"):
        for p in kids(unit, "pin"):
            at = kids(p, "at")[0]
            dx, dy = turn(float(at[1]), float(at[2]), rot, mirror)
            pins[uq(kids(p, "number")[0][1])] = (r2(x + dx), r2(y + dy))
    parts[ref] = pins
    texts = texts or ((2.54, -1.27), (2.54, 1.27), "left")
    just = f" (justify {texts[2]})" if len(texts) > 2 else ""
    ang = 90 if rot in (90, 270) else 0

    def prop(k, v, dx=0.0, dy=0.0, hide=True):
        style = " (hide yes)" if hide else just
        pos = f"(at {r2(x + dx)} {r2(y + dy)} {ang})"
        return f"(property {q(k)} {q(v)} {pos} (effects (font (size 1.27 1.27)){style}))"

    bom = "no" if power_sym or ref.startswith(("TP", "JP")) else "yes"
    out = [
        f"(symbol (lib_id {q(lib_id)}) (at {x} {y} {rot})" + (" (mirror y)" if mirror else ""),
        f"(unit 1) (exclude_from_sim no) (in_bom {bom}) (on_board yes) (dnp no)",
        f"(uuid {q(uid(ref))})",
        prop("Reference", ref, *texts[0], hide=power_sym),
        prop("Value", value, *texts[1], hide=False),
        prop("Footprint", fp if fp is not None else props.get("Footprint", "")),
        prop("Datasheet", props.get("Datasheet", "")),
        prop("Description", props.get("Description", "")),
    ]
    if lcsc:
        out.append(prop("LCSC", lcsc))
    if note:
        out.append(prop("Note", note))
    out += [f"(pin {q(n)} (uuid {q(uid(ref + '.' + n))}))" for n in pins]
    out.append(f"(instances (project {q(PROJECT)} (path {q('/' + ROOT)} (reference {q(ref)}) (unit 1)))))")
    items.append(" ".join(out))
    points.extend(set(pins.values()))
    return pins


def wire(*pts):
    for a, b in zip(pts, pts[1:], strict=False):
        a, b = tuple(map(r2, a)), tuple(map(r2, b))
        assert a[0] == b[0] or a[1] == b[1], (a, b)
        if a != b:
            wires.append((a, b))


def label(net, x, y, side="right"):
    ang, just = {"right": (0, "left bottom"), "left": (180, "right bottom")}[side]
    items.append(
        f"(label {q(net)} (at {r2(x)} {r2(y)} {ang}) (effects (font (size 1.27 1.27)) (justify {just})) "
        f"(uuid {q(uid('L' + net))}))"
    )


def stub(pin, net, side, length=5.08):
    x, y = pin
    end = (x + (length if side == "right" else -length), y)
    wire(pin, end)
    label(net, *end, side)


def nc(pin):
    items.append(f"(no_connect (at {pin[0]} {pin[1]}) (uuid {q(uid('nc'))}))")


def power(net, x, y):
    _n["#"] += 1
    if net == "GND":
        place(f"#PWR{_n['#']:03d}", "power:GND", "GND", x, y, texts=((0, 6.35), (0, 3.81)))
    elif net == "FLAG":
        place(f"#FLG{_n['#']:03d}", "power:PWR_FLAG", "PWR_FLAG", x, y, texts=((0, -6.35), (0, -3.81)))
    else:
        base = {"+3V0A": "+3V0"}.get(net, net)
        place(f"#PWR{_n['#']:03d}", f"power:{base}", net, x, y, texts=((0, -6.35), (0, -3.556)))


def note(text, x, y, size=1.27, bold=False):
    b = " (bold yes)" if bold else ""
    items.append(
        f"(text {q(text)} (exclude_from_sim no) (at {x} {y} 0) "
        f"(effects (font (size {size} {size}){b}) (justify left bottom)) (uuid {q(uid('t'))}))"
    )


def block(title, x1, y1, x2, y2, sub=None):
    items.append(
        f"(rectangle (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.1524) (type dash)) "
        f"(fill (type none)) (uuid {q(uid('box'))}))"
    )
    note(title, x1 + 2, y1 + 5, 2, True)
    if sub:
        note(sub, x1 + 2, y2 - 2, 1.27)


FP_R, FP_C = "Resistor_SMD:R_0402_1005Metric", "Capacitor_SMD:C_0402_1005Metric"
FP_C6, FP_C8 = "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0805_2012Metric"


def res(ref, val, x, y, rot=0):
    return place(ref, "Device:R", val, x, y, rot, FP_R, texts=((0, -2.54), (0, 2.54)) if rot else None)


def cap(ref, val, x, y, fp=FP_C):
    return place(ref, "Device:C", val, x, y, 0, fp)


def cap_gnd(ref, val, x, rail, fp=FP_C):
    """A capacitor hanging from a horizontal rail down to ground."""
    cap(ref, val, x, rail + 3.81, fp)
    power("GND", x, rail + 7.62)


# ---------- the circuit, block by block ----------
def usb():
    block(
        "USB-C: power, flashing, recording",
        15,
        35,
        118,
        138,
        "5.1k on CC1 and CC2 makes a USB-C charger switch on 5 V.",
    )
    fp = "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal"
    t = ((-10.16, -22.86), (-10.16, -20.32), "left")
    j = place("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C 16P", 38.1, 76.2, fp=fp, texts=t)
    y = j["A4"][1]
    wire(j["A4"], (76.2, y))
    power("VBUS", 63.5, y)
    fuse = "Resettable fuse, 0.75 A hold, 6 V or more, e.g. Littelfuse 0805L075"
    t = ((0, -3.81), (0, 3.81))
    f = place("F1", "Device:Polyfuse", "0.75A", 80.01, y, 90, "Fuse:Fuse_0805_2012Metric", texts=t, note=fuse)
    wire(sorted(f.values())[1], (91.44, y))
    power("+5V", 91.44, y)
    for ref, pin, net, x in (("R1", "A5", "CC1", 101.6), ("R2", "B5", "CC2", 88.9)):
        px, py = j[pin]
        wire((px, py), (x, py), (x, 73.66))
        label(net, 58.42, py)
        res(ref, "5.1k", x, 77.47)
        power("GND", x, 81.28)
    for a, b, net, out in (("A7", "B7", "USB_DN", "A7"), ("A6", "B6", "USB_DP", "B6")):
        wire(j[a], (58.42, j[a][1]), (58.42, j[b][1]), j[b])
        wire((58.42, j[out][1]), (63.5, j[out][1]))
        label(net, 63.5, j[out][1])
    nc(j["A8"])
    nc(j["B8"])
    wire(j["SH"], j["A1"])
    power("GND", *j["A1"])
    t = ((5.08, -6.35), (5.08, -3.81), "left")
    u = place("U5", "Power_Protection:USBLC6-2P6", "USBLC6-2P6", 66.04, 114.3, texts=t)
    for pin, net, side in (
        ("1", "USB_DN", "left"),
        ("6", "USB_DN", "right"),
        ("3", "USB_DP", "left"),
        ("4", "USB_DP", "right"),
    ):
        stub(u[pin], net, side)
    power("VBUS", *u["5"])
    power("GND", *u["2"])
    for net, y in (("VBUS", 101.6), ("+5V", 114.3), ("GND", 127)):
        wire((96.52, y), (109.22, y))
        power(net, 96.52, y)
        power("FLAG", 109.22, y)


def supplies():
    block("Supplies: 3.3 V, and a quiet 3.0 V", 122, 35, 206, 138, "U4 feeds only the converter's analog side.")
    rows = (
        ("U3", "Regulator_Linear:TLV75533PDRV", "TLV75533PDRV", 66.04, "C1", "C2", "+3V3"),
        ("U4", "Regulator_Linear:TPS7A20xxxDQN", "TPS7A2030PDQN", 106.68, "C3", "C4", "+3V0A"),
    )
    for ref, lib, val, y, cin, cout, net in rows:
        u = place(ref, lib, val, 162.56, y, texts=((-5.08, -8.89), (-5.08, -6.35), "left"))
        vin, en, gnd, out = (u[n] for n in ("6431" if ref == "U3" else "4321"))
        rail = vin[1]
        power("+5V", 132.08, rail)
        wire((132.08, rail), vin)
        wire(en, (en[0] - 2.54, en[1]), (en[0] - 2.54, rail))
        cap_gnd(cin, "1u", 139.7, rail)
        wire(out, (193.04, rail))
        cap_gnd(cout, "1u", 180.34, rail)
        power(net, 193.04, rail)
        if ref == "U4":
            wire(gnd, u["5"])
        power("GND", *gnd)


def module():
    block("Processor and Wi-Fi", 210, 35, 282, 138)
    t = ((-12.7, -29.21), (2.54, 29.21), "left")
    u = place("U1", "RF_Module:ESP32-S3-MINI-1", "ESP32-S3-MINI-1-N8", 241.3, 91.44, texts=t, lcsc="C2913206")
    x, y = u["3"]
    wire((x, y), (x, 48.26), (269.24, 48.26))
    power("+3V3", x, 48.26)
    cap_gnd("C5", "22u", 256.54, 48.26, FP_C8)
    cap_gnd("C6", "100n", 269.24, 48.26)
    power("GND", *u["1"])
    nets = {45: "EN", 4: "IO0", 11: "BTN_OK", 12: "ADC_RST", 14: "ADC_DRDY", 15: "ADC_CS", 16: "ADC_SCLK"}
    nets |= {17: "ADC_DOUT", 18: "ADC_DIN", 39: "TXD0", 40: "RXD0", 23: "USB_DN", 24: "USB_DP", 30: "LED_DATA"}
    for n, p in u.items():
        if p[0] == x:
            continue
        if int(n) in nets:
            stub(p, nets[int(n)], "left" if p[0] < x else "right")
        else:
            nc(p)


def adc():
    block(
        "Converter: 24 bits, 2 channels",
        286,
        35,
        405,
        138,
        "Channel 1 is grounded on purpose: it shows the board's own noise.",
    )
    t = ((-15.24, -19.05), (6.35, 19.05), "left")
    u = place("U2", "rezon:ADS131M02IRUKR", "ADS131M02IRUKR", 345.44, 86.36, texts=t, lcsc="C5215160")
    stub(u["1"], "AIN0P", "left")
    stub(u["2"], "AIN0N", "left")
    wire(u["4"], (320.04, u["4"][1]), (320.04, 88.9))
    wire(u["3"], (320.04, u["3"][1]))
    power("GND", 320.04, 88.9)
    nets = {15: "ADC_CLK", 9: "ADC_RST", 11: "ADC_DRDY", 10: "ADC_CS", 12: "ADC_SCLK", 14: "ADC_DIN", 13: "ADC_DOUT"}
    for pin, net in nets.items():
        stub(u[str(pin)], net, "right")
    for pin, net, x_end, ref, x_cap in (("19", "+3V0A", 322.58, "C8", 330.2), ("18", "+3V3", 370.84, "C9", 358.14)):
        x, y = u[pin]
        wire((x, y), (x, 53.34), (x_end, 53.34))
        power(net, x_end, 53.34)
        cap_gnd(ref, "1u", x_cap, 53.34)
    cx, cy = u["16"]
    wire((cx, cy), (375.92, cy))
    label("ADC_CAP", 365.76, cy)
    cap_gnd("C10", "220n", 375.92, cy)
    wire(u["20"], u["17"], u["21"])
    power("GND", *u["17"])


def geophone():
    sub = "R4 damps the coil: cut JP1 if the geophone has its own 1k. D9 and D10 clamp hard knocks."
    block("Geophone input", 286, 142, 405, 198, sub)
    fp = "Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal"
    t = ((0, -3.81), (0, 6.35))
    j = place("J2", "Connector_Generic:Conn_01x02", "SM-24", 297.18, 168.91, mirror=True, fp=fp, texts=t)
    top, bot = 160.02, 182.88
    wire(j["1"], (307.34, j["1"][1]), (307.34, top), (355.6, top))
    wire(j["2"], (307.34, j["2"][1]), (307.34, bot), (355.6, bot))
    power("GND", 307.34, bot)
    fp = "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm"
    t = ((5.08, -1.27), (6.35, 1.27))
    place("JP1", "Jumper:SolderJumper_2_Bridged", "bridged", 317.5, top + 5.08, 270, fp, texts=t)
    res("R4", "1k 1%", 317.5, 179.07)
    wire((317.5, 170.18), (317.5, 175.26))
    label("GEO_SH", 317.5, 172.72)
    label("GEO_P", 309.88, top)
    for ref, x, rot in (("D9", 328.93, 90), ("D10", 344.17, 270)):
        d = place(ref, "Diode:1N4148WS", "1N4148WS", x, 171.45, rot, texts=((3.81, -1.27), (7.62, 1.27)))
        a, b = sorted(d.values(), key=lambda p: p[1])
        wire((x, top), a)
        wire(b, (x, bot))
    for ref, y, net in (("R5", top, "AIN0P"), ("R6", bot, "AIN0N")):
        res(ref, "1k", 359.41, y, 90)
        wire((363.22, y), (383.54, y))
        label(net, 383.54, y)
    cap("C11", "10n C0G", 373.38, 171.45, FP_C6)
    wire((373.38, top), (373.38, 167.64))
    wire((373.38, 175.26), (373.38, bot))


def clock():
    block("Converter clock", 286, 202, 405, 244, "Fixed frequency: no set-up in firmware.")
    y0 = 223.52
    t = ((5.08, -7.62), (5.08, 7.62), "left")
    part = "SiT1602BI-72-33E-8.192000, 2.0 x 1.6 mm"
    o = place("Y1", "Oscillator:SiT8008xx-7x-xxE", "8.192 MHz 3.3 V", 330.2, y0, texts=t, lcsc="C347720", note=part)
    vx, vy = o["4"]
    wire((304.8, vy), (vx, vy))
    power("+3V3", 304.8, vy)
    cap_gnd("C12", "100n", 311.15, vy)
    wire(o["1"], (320.04, y0), (320.04, vy))
    power("GND", *o["2"])
    res("R7", "33", 356.87, y0, 90)
    wire(o["3"], (353.06, y0))
    label("CLK_SRC", 340.36, y0)
    wire((360.68, y0), (370.84, y0))
    label("ADC_CLK", 370.84, y0)


def service():
    block("Reset and boot mode", 15, 142, 62, 198)
    res("R3", "10k", 30.48, 160.02)
    power("+3V3", 30.48, 156.21)
    wire((30.48, 163.83), (30.48, 170.18))
    wire((30.48, 167.64), (43.18, 167.64))
    label("EN", 43.18, 167.64)
    cap_gnd("C7", "1u", 30.48, 170.18)
    res("R9", "10k", 53.34, 160.02)
    power("+3V3", 53.34, 156.21)
    wire((53.34, 163.83), (53.34, 170.18))
    label("IO0", 53.34, 170.18)
    block("I'm OK button", 66, 142, 118, 198, "Pressed = low (internal pull-up).")
    t = ((0, -5.08), (0, 3.81))
    s = place("SW1", "Switch:SW_Push", "I'm OK", 93.98, 167.64, fp="Button_Switch_SMD:SW_SPST_B3U-1000P", texts=t)
    stub(s["1"], "BTN_OK", "left", 2.54)
    wire(s["2"], (104.14, 167.64))
    power("GND", 104.14, 167.64)
    block("Test pads", 122, 142, 282, 198, "Short IO0 to GND during reset to force flashing mode.")
    for i, net in enumerate(("+5V", "+3V3", "+3V0A", "GND", "EN", "IO0", "TXD0", "RXD0")):
        x = 134.62 + 17.78 * i
        t = ((-2.54, -3.81), (-2.54, 3.81))
        place(f"TP{i + 1}", "Connector:TestPoint", net, x, 167.64, 90, "TestPoint:TestPoint_Pad_D1.0mm", texts=t)
        end = x + (5.08 if net[0] in "+G" else 2.54)
        wire((x, 167.64), (end, 167.64))
        (power if net[0] in "+G" else label)(net, end, 167.64)


def ring():
    sub = "One data line runs from LED to LED. The case hides them behind a frosted ring."
    block("Light ring: 8 small colour LEDs around the edge", 15, 202, 282, 282, sub)
    rail, y = 220.98, 246.38
    res("R8", "330", 40.64, y, 90)
    wire((36.83, y), (33.02, y))
    label("LED_DATA", 33.02, y, "left")
    drop = "Lowers the LED supply to about 4.3 V, so that 3.3 V data is a clear high level"
    t = ((0, -5.08), (0, 3.81))
    d = place("D11", "Diode:1N4007", "1N4007W", 26.67, rail, 180, "Diode_SMD:D_SOD-123F", texts=t, note=drop)
    power("+5V", *d["2"])
    cap_gnd("C13", "4.7u", 40.64, rail, FP_C8)
    label("+5V_LED", 45.72, rail)
    power("FLAG", 35.56, rail)
    xs = [63.5 + 27.94 * i for i in range(8)]
    wire(d["1"], (xs[-1] + 11.43, rail))
    prev = (44.45, y)
    for i, x in enumerate(xs):
        t = ((2.54, -8.89), (2.54, 8.89), "left")
        d = place(f"D{i + 1}", "LED:WS2812B-2020", "WS2812B-2020", x, y, texts=t)
        wire(prev, d["3"])
        label("LED_IN" if i == 0 else f"LED_{i}", prev[0] + 1.27, y)
        wire(d["4"], (x, rail))
        power("GND", *d["2"])
        cap_gnd(f"C{14 + i}", "100n", x + 11.43, rail)
        prev = d["1"]
    nc(prev)


def junctions():
    ends = Counter(p for w in wires for p in w)
    pins = Counter(points)
    for p in set(ends) | set(pins):
        inside = 0
        for a, b in wires:
            if p in (a, b):
                continue
            vertical = a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])
            level = a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0])
            inside += vertical or level
        if inside or ends[p] + pins[p] >= 3:
            items.append(f"(junction (at {p[0]} {p[1]}) (diameter 0) (color 0 0 0 0) (uuid {q(uid('j'))}))")


def main():
    for draw in (usb, supplies, module, adc, geophone, clock, service, ring):
        draw()
    note("Rezon", 15, 22, 5, True)
    sub = "One geophone in, fall and person recognition on the device, alarm out over Wi-Fi. Parts and reasons: ../README.md"
    note(sub, 15, 28, 1.8)
    junctions()
    for (x1, y1), (x2, y2) in wires:
        items.append(
            f"(wire (pts (xy {x1} {y1}) (xy {x2} {y2})) (stroke (width 0) (type default)) (uuid {q(uid('w'))}))"
        )
    title = '(title "Rezon") (date "2026-12-15") (rev "B") (company "Rezonating") (comment 1 "Revision A reviewed; B adds D11 and R9 and changes C13")'
    sheet = [
        '(kicad_sch\n\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")',
        f'\t(uuid {q(ROOT)})\n\t(paper "A3")\n\t(title_block {title})\n\t(lib_symbols',
        *("\t\t" + dump(d, 2) for d in defs.values()),
        "\t)",
        *("\t" + i for i in items),
        '\t(sheet_instances (path "/" (page "1")))\n\t(embedded_fonts no)\n)\n',
    ]
    lib = f'(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor") (generator_version "9.0")\n\t{dump(adc_symbol(), 1)}\n)\n'
    uri = "${KIPRJMOD}/rezon.kicad_sym"
    table = f'(sym_lib_table\n  (version 7)\n  (lib (name "rezon")(type "KiCad")(uri "{uri}")(options "")(descr "Rezon parts"))\n)\n'
    for name, text in (("rezon.kicad_sch", "\n".join(sheet)), ("rezon.kicad_sym", lib), ("sym-lib-table", table)):
        (HERE / name).write_text(text, encoding="utf-8", newline="\n")
    print(len([p for p in parts if p[0] != "#"]), "parts,", len(wires), "wires")


if __name__ == "__main__":
    main()
