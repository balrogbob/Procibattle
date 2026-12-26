"""The warfront kit (units, buildings, sites, wrecks, ore, obstacles) and the sheets of sprites made from it
(procibattle.warart)."""
import numpy as np
import pytest

from procibattle import atlas, fronttex, registry, texgen, warart, warfield
from procibattle.warkinds import BUILDINGS, UNITS


def corners(m):
    return np.array([q for t in m.world_mesh().tris for q in t[:3]])


@pytest.mark.parametrize("kind", list(UNITS))
def test_units(kind):
    a, s = registry.get("warfront/unit"), UNITS[kind]
    m = a.build(kind)
    p = corners(m)
    assert 100 < m.triangle_count() < 4000 and {t[6] for t in m.world_mesh().tris} <= set(atlas.layout("front").slots)
    assert any(t[6].startswith("team_") for t in m.world_mesh().tris)           # you can tell whose it is
    wide = max(np.ptp(p[:, 0]), np.ptp(p[:, 2]))
    assert s["size"] * 0.8 < wide < s["size"] * 3.6, wide                       # about as big as the rules say
    if not s["air"]:
        assert -0.12 < p[:, 1].min() < 0.32
    clips = a.clips(kind)
    want = {"idle", "walk", "die"} | ({"attack"} if s["weapon"] else set()) | ({"work"} if s.get("worker") else set())
    if "burrow" in s["tricks"]:
        want.add("burrow")
    if "anchor" in s["tricks"]:
        want |= {"anchor", "anchored", "anchored_attack"}
    assert want <= set(clips) and not clips["die"]["loop"]
    for name, c in clips.items():
        assert name in warart.ROWS and c["models"] and all(set(f.parts) == set(m.parts) for f in c["models"]), name
    step = clips["walk"]["models"]
    assert np.abs(corners(step[0]) - corners(step[max(1, len(step) // 4)])).max() > 0.01


@pytest.mark.parametrize("kind", list(BUILDINGS))
def test_buildings(kind):
    a, s = registry.get("warfront/building"), BUILDINGS[kind]
    p = corners(a.build(kind))
    w = s["w"] / 2 + 0.12
    assert np.abs(p[:, 0]).max() < w and np.abs(p[:, 2]).max() < w              # it stays on its cells
    assert np.abs(p[:, 0]).max() > w * 0.75 and p[:, 1].min() > -0.1
    c = a.clips(kind)
    assert len(c["work"]["models"]) > 2 and ("attack" in c) == bool(s["weapon"])


def test_the_rest():
    for v in registry.get("warfront/site").variants:
        for size in (2, 3, 4, 5):
            tall = [registry.build("warfront/site", v, 0, size=size, stage=k).meta["height"] for k in (0, 1, 2)]
            assert tall[0] <= tall[1] <= tall[2] and tall[0] < tall[2]
    for aid in ("wreck", "node", "doodad"):
        for v in registry.get(f"warfront/{aid}").variants:
            assert corners(registry.build(f"warfront/{aid}", v, 2))[:, 1].max() > 0.1
    assert registry.build("warfront/node", "ore", 0, left=0.1).triangle_count() < \
        registry.build("warfront/node", "ore", 0).triangle_count()


def test_team_tiles_take_the_sides_colour():
    a, b = (texgen.layout_tiles("front", team=t, tile=32) for t in ("red", "green"))
    for name in atlas.layout("front").slots:
        assert np.array_equal(a[name], b[name]) == (name not in fronttex.TEAMED), name
    assert a["team_plate"].mean((0, 1)).argmax() == 0 and b["team_plate"].mean((0, 1)).argmax() == 1


def test_sheets():
    img, info = warart.sheet("trooper", "red", ppc=24, facings=8, rows=["idle", "die"], supersample=1)
    s = info["cell"]
    assert img.shape == ((4 + 7) * s, 8 * s, 4) and info["rows"]["die"]["row"] == 4
    x, y, w, h = warart.cell(info, "die", 2, 9)
    assert (x, y, w, h) == (s, 6 * s, s, s)

    def middle(f):                                      # where the rifle's end is: right for 2, left for 6
        a = img[:s, f * s:(f + 1) * s, 3] > 0
        xs = np.nonzero(a.any(0))[0]
        return (xs.min() + xs.max()) / 2 - s / 2
    assert middle(2) > 1 and middle(6) < -1
    feet = np.nonzero((img[:s, :s, 3] > 0).any(1))[0].max()
    assert abs(feet - info["anchor"][1]) < 0.3 * 24
    assert not np.array_equal(img, warart.sheet("trooper", "blue", 24, 8, ["idle", "die"], 1)[0])
    with pytest.raises(ValueError):
        warart.sheet("trooper", rows=["dance"])
    with pytest.raises(ValueError):
        warart.sheet("goblin")
    b, info = warart.sheet("depot", ppc=16, rows=["idle"], supersample=1)
    assert info["facings"] == 1 and b.shape[0] == b.shape[1] == info["cell"]


def test_place():
    x, y = warart.place(3, 4, 0, 10)
    assert x == 30 and 30 < y < 34 and warart.place(3, 4, 1, 10)[1] < y


def test_grounds_tile():
    for theme in warfield.THEMES:
        g = warart.ground(theme, 128)
        assert set(g) == {"low", "mid", "high", "cliff", "pool"}
        for k in ("low", "mid", "high", "pool") if theme != "deck" else ("pool",):    # (a deck's plates end there)
            t = g[k].astype(float)
            seam = np.abs(t[:, 0] - t[:, -1]).mean() + np.abs(t[0] - t[-1]).mean()
            inside = np.abs(np.diff(t, axis=0)).mean() + np.abs(np.diff(t, axis=1)).mean()
            assert seam < inside * 2.5 + 14, (theme, k, seam, inside)
        light = [g[k].mean() for k in ("low", "mid", "high")]
        assert light == sorted(light)                   # higher is lighter
    assert warart.mat(64).shape == (64, 64, 4)
    with pytest.raises(ValueError):
        warart.ground("cheese")


def test_pictures(tmp_path):
    f = warfield.generate(3, 2, 56, "ash")
    img = warart.battlefield(f, 8)
    assert img.shape[1] == 56 * 8 and img[..., :3].std() > 10
    i = warart.icon("paragon", 40)
    assert i.shape == (40, 40, 4) and (i[..., 3] == 255).all()
    pic, at = warart.picture("node/vent", ppc=20)
    assert pic[..., 3].any() and 0 < at[1] < pic.shape[0]
    got = warart.export(tmp_path, "red", 12, ["depot"], 1)
    assert got == ["depot.png", "depot.json", "icon_depot.png"] and all((tmp_path / n).stat().st_size for n in got)


def test_sounds_of_the_future():
    from procibattle import foley, sfx
    for n in foley.FUTURE_SOUNDS:
        x = sfx.make(n)
        assert 0.4 < np.abs(x).max() <= 1.0 and np.abs(x[-40:]).max() < 0.05, n
