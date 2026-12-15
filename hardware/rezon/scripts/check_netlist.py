"""Compares the schematic's netlist with pins_expected.csv, pin by pin, both ways.

Run:  python hardware/rezon/scripts/check_netlist.py
ERC can miss two nets joined by mistake; this check doesn't, as long as the table is right.
"""

import csv
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = os.environ.get("KICAD_CLI", os.path.expandvars(r"%LOCALAPPDATA%\Programs\KiCad\10.0\bin\kicad-cli.exe"))


def netlist():
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "n.xml"
        cmd = [
            CLI,
            "sch",
            "export",
            "netlist",
            "--format",
            "kicadxml",
            "-o",
            str(out),
            str(ROOT / "kicad/rezon.kicad_sch"),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        tree = ET.parse(out)
    got = {}
    for net in tree.iter("net"):
        name = net.get("name").lstrip("/")
        for node in net.iter("node"):
            got[node.get("ref"), node.get("pin")] = "NC" if name.startswith("unconnected-") else name
    return got


def main():
    with open(ROOT / "pins_expected.csv", encoding="utf-8") as f:
        want = {(r["ref"], r["pin"]): r["net"] for r in csv.DictReader(f)}
    got = netlist()
    bad = [
        f"{r}.{p}: expected {n}, schematic has {got.get((r, p), 'no such pin')}"
        for (r, p), n in want.items()
        if got.get((r, p)) != n
    ]
    bad += [f"{r}.{p}: in the schematic ({n}), not in the table" for (r, p), n in got.items() if (r, p) not in want]
    print("\n".join(bad))
    print(f"{len(want)} pins in the table, {len(got)} in the schematic, {len(bad)} differences")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
