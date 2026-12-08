import pytest

from labsorter.config import PROJECT_ROOT
from labsorter.layout import build_layout

CFG = PROJECT_ROOT / "config"


def test_current_shelf_matches_measured_size():
    lay = build_layout(CFG / "shelf_current.yaml")
    assert lay.width == pytest.approx(3.0)
    assert lay.height == pytest.approx(1.24, abs=0.005)
    assert lay.depth == pytest.approx(0.135)
    assert len(lay.cabinets) == 30


def test_ids_are_unique_and_readable():
    lay = build_layout(CFG / "shelf_current.yaml")
    ids = list(lay.slots)
    assert len(ids) == len(set(ids))
    assert lay.slot("C01R1-W").kind == "wide"
    assert lay.slot("c06r1-a2").kind == "bin"          # case-insensitive lookup
    assert lay.slot("C03R2-B1").floor_z > lay.slot("C03R2-B8").floor_z   # 1 = top


@pytest.mark.parametrize("variant", ["shelf_wide.yaml", "shelf_tall.yaml"])
def test_expansion_keeps_existing_ids_and_geometry(variant):
    base = build_layout(CFG / "shelf_current.yaml")
    big = build_layout(CFG / variant)
    assert len(big.slots) > len(base.slots)
    for sid, s in base.slots.items():
        assert big.slots[sid] == s, f"{sid} moved or changed in {variant}"


def test_tall_variant_extends_z_axis():
    base = build_layout(CFG / "shelf_current.yaml")
    tall = build_layout(CFG / "shelf_tall.yaml")
    assert tall.robot.z_max > base.robot.z_max + 0.4
    assert any(s.cabinet.endswith("R4") for s in tall.slots.values())


def test_drawers_fit_inside_their_cabinet():
    lay = build_layout(CFG / "shelf_current.yaml")
    cabs = {c.id: c for c in lay.cabinets}
    W, H = lay.cfg["cabinet"]["width"] / 1000, lay.cfg["cabinet"]["height"] / 1000
    for s in lay.slots.values():
        c = cabs[s.cabinet]
        assert c.x0 < s.x - s.width / 2 and s.x + s.width / 2 < c.x0 + W
        assert c.z0 < s.floor_z and s.floor_z + s.height < c.z0 + H
        assert s.front_y + s.depth < lay.depth


def test_bad_column_widths_are_rejected():
    from labsorter.config import load_config
    cfg = load_config(CFG / "shelf_current.yaml")
    cfg["cabinet_types"]["A"]["columns"][0]["width"] = 80
    with pytest.raises(ValueError):
        build_layout(cfg)
