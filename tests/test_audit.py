"""The model audit: overlap finding, the automatic fix every build gets, and
a guard that sample assets from every era of the kits stay clean."""
import pytest

np = pytest.importorskip("numpy")

from procibattle import audit, registry  # noqa: E402
from procibattle.mesh import Mesh, Model, box  # noqa: E402


def _quad(y, x0, x1, mat):
    a, b, c, d = (x0, y, 0.0), (x1, y, 0.0), (x1, y, 1.0), (x0, y, 1.0)
    return [(a, d, c, (0, 0), (0, 1), (1, 1), mat), (a, c, b, (0, 0), (1, 1), (1, 0), mat)]


def test_zfight_finds_coplanar_overlap_only():
    P = np.array([t[:3] for t in _quad(0.0, 0.0, 1.0, "a") + _quad(0.0, 0.5, 1.5, "b")], dtype=float)
    area, count, worst = audit.zfight(P)
    assert count >= 2 and abs(area - 0.5) < 1e-6
    # 6 mm apart: no fight
    P = np.array([t[:3] for t in _quad(0.0, 0.0, 1.0, "a") + _quad(0.006, 0.5, 1.5, "b")], dtype=float)
    assert audit.zfight(P)[1] == 0
    # touching edge to edge: no fight
    P = np.array([t[:3] for t in _quad(0.0, 0.0, 1.0, "a") + _quad(0.0, 1.0, 2.0, "b")], dtype=float)
    assert audit.zfight(P)[1] == 0


def test_resolve_lifts_the_smaller_patch_within_and_across_parts():
    m = Model("t")
    mesh = Mesh()
    mesh.tris = _quad(0.0, 0.0, 2.0, "big") + _quad(0.0, 0.5, 1.0, "small")
    m.add("body", mesh)
    other = Mesh()
    other.tris = _quad(0.0, 1.2, 1.6, "decal")
    m.add("badge", other, offset=(0.0, 0.0, 0.0), parent="body")
    for _ in range(4):
        if not audit.resolve(m):
            break
    P = np.array([t[:3] for t in m.world_mesh().tris], dtype=float)
    assert audit.zfight(P)[1] == 0
    big = [t for t in m.parts["body"].mesh.tris if t[6] == "big"]
    assert all(p[1] == 0.0 for t in big for p in t[:3])          # the big face stays put
    small = [t for t in m.parts["body"].mesh.tris if t[6] == "small"]
    assert all(abs(abs(p[1]) - audit.LIFT) < 1e-9 for t in small for p in t[:3])


def test_drop_duplicates():
    m = Model("t")
    mesh = box(1.0, 1.0, 1.0, "a")
    mesh.tris = mesh.tris + mesh.tris[:4]
    m.add("body", mesh)
    assert m.drop_duplicates() == 4
    assert m.triangle_count() == 12


@pytest.mark.parametrize("aid,variant", [
    ("city/car", "sedan"), ("rts/soldier", "rifleman"), ("modern/furniture", "kitchen_run"),
    ("railway/track", "switch"), ("mall/furniture", "trolley_bay"), ("fishing/boat", "jon_boat"),
    ("dungeon/prop", "chest"), ("construction/machine", "backhoe"),
])
def test_built_assets_do_not_flicker(aid, variant):
    asset = registry.get(aid)
    if variant not in asset.variants:
        variant = asset.variants[0]
    r = audit.check(asset.build(variant, 1), asset.layout)
    assert r["zfight_frac"] < 0.002, (aid, variant, r["zfight_frac"], r["worst"][:3])
    assert r["score"] > 60


def test_kit_report_and_summary():
    rows = audit.kit_report("roads", variants=None)
    assert rows and all("score" in r for _, _, r in rows)
    sm = audit.summary(rows)
    assert sm["n"] == len(rows) and 0 <= sm["score"] <= 100
