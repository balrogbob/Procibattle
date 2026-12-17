import math
import os
import subprocess
import sys

import numpy as np
import pytest

from procibattle import hud as H

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ink(img):
    return int((img[..., 3] > 128).sum())


def test_pictures():
    for style in H.CROSSHAIRS:
        img = H.crosshair(style, 48)
        assert img.shape == (48, 48, 4) and img.dtype == np.uint8 and _ink(img) > 10
        assert np.array_equal(img, img[::-1, ::-1]) or style == "chevron"   # symmetric about the centre
    for kind in H.WAYPOINTS:
        assert _ink(H.waypoint(kind, 40)) > 200
    for kind in H.STATUS:
        assert H.status_icon(kind, 32).shape == (32, 32, 4)
    for kind in H.TOUCH:
        assert _ink(H.touch_glyph(kind, 48)) > 50
    assert H.keycap("SPACE", 36).shape[1] > H.keycap("E", 36).shape[1] == 36
    for bad in (lambda: H.crosshair("x"), lambda: H.waypoint("x"), lambda: H.status_icon("x"),
                lambda: H.touch_glyph("x")):
        with pytest.raises(ValueError):
            bad()
    sheet, index = H.sheet(32)
    assert sheet.shape[2] == 4 and len(index) > 40
    for x, y, w, h in index.values():
        assert x + w <= sheet.shape[1] and y + h <= sheet.shape[0]


def test_compass_tape_tiles_and_marks():
    tape, ppd = H.compass_tape(4, 28)
    assert tape.shape == (28, 1440, 4) and ppd == 4
    assert np.array_equal(tape[:, :2], tape[:, -2:]) or _ink(tape[:, :3]) > 0
    assert H.heading_name(0) == "N" and H.heading_name(91) == "E" and H.heading_name(-44) == "NW"
    things = [{"pos": (0, 10), "name": "north"}, {"pos": (10, 0), "name": "east"}, {"pos": (0, -10), "name": "south"}]
    marks = H.compass_marks(0.0, things, span=120)
    assert [m[2]["name"] for m in marks] == ["north"] and marks[0][0] == pytest.approx(0.5)
    marks = H.compass_marks(45.0, things, span=120)
    got = {m[2]["name"]: m[0] for m in marks}
    assert got["north"] == pytest.approx(0.5 - 45 / 120) and got["east"] == pytest.approx(0.5 + 45 / 120)
    assert H.compass_marks(0, [{"pos": (3, 0, 4)}], origin=(0, 0))[0][1] == pytest.approx(5)


def test_radar_blips_turn_with_you():
    things = [{"pos": (0, 0, 20)}, {"pos": (20, 0, 0)}, {"pos": (0, 0, 200)}]
    b = H.radar_blips((0, 0), 0, things, reach=40)
    assert b[0][:2] == pytest.approx((0, 0.5)) and b[1][:2] == pytest.approx((0.5, 0))
    assert math.hypot(*b[2][:2]) == pytest.approx(1) and b[2][2] == pytest.approx(200)
    assert len(H.radar_blips((0, 0), 0, things, reach=40, clamp=False)) == 2
    turned = H.radar_blips((0, 0), 90, things[:2], reach=40)           # facing east: east is ahead
    assert turned[1][:2] == pytest.approx((0, 0.5)) and turned[0][:2] == pytest.approx((-0.5, 0))
    assert _ink(H.radar(120)) > 1000 and H.radar_sweep(120)[..., 3].max() > 100


def test_gauge_and_edge_marker():
    assert H.needle_angle(0, 0, 240) == -135 and H.needle_angle(240, 0, 240) == 135
    assert H.needle_angle(120, 0, 240) == 0 and H.needle_angle(999, 0, 240) == 135
    g = H.gauge(0, 8, 160, red=7)
    assert g.shape == (160, 160, 4) and (g[..., 0].astype(int) - g[..., 1] > 120).any()
    x, y, on, a = H.edge_marker((400, 300), False, 800, 600)
    assert on and (x, y) == (400, 300)
    x, y, on, a = H.edge_marker((2000, 300), False, 800, 600, margin=40)
    assert not on and x == pytest.approx(760) and a == pytest.approx(90)
    x, y, on, a = H.edge_marker((400, 250), True, 800, 600)             # behind: pinned to the bottom
    assert not on and y > 300 and abs(a) > 90
    x, y, on, a = H.edge_marker(None, True, 800, 600)
    assert y == pytest.approx(560) and a == pytest.approx(180)


def test_damage_numbers():
    dn = H.DamageNumbers(life=1.0, merge=0.3)
    dn.add((0, 1, 0), 12, target="orc")
    dn.add((0, 1, 0), 8, target="orc")                  # merged
    dn.add((5, 1, 0), 30, kind="crit")
    dn.add((0, 1, 0), 25, kind="heal")
    assert [it["text"] for it in dn.items] == ["20", "30!", "+25"]
    dn.step(0.5)
    dn.add((0, 1, 0), 5, target="orc")                  # too late to merge
    assert len(dn.items) == 4
    v = dn.view()
    assert v[0][1] > 0 and v[1][6] > v[0][6]           # risen; the crit drawn bigger
    dn.step(0.6)
    assert [it["text"] for it in dn.items] == ["5"]
    with pytest.raises(ValueError):
        dn.add((0, 0, 0), 1, kind="sparkle")
    assert H.DamageNumbers().add((0, 0, 0), kind="miss")["text"] == "MISS"


def test_bars_arcs_spread_feed_cooldown():
    bar = H.GhostBar(100, 100, delay=0.5, rate=0.5)
    bar.set(60)
    bar.step(0.4)
    assert bar.ghost == 100 and bar.fraction == pytest.approx(0.6)
    bar.step(0.2)
    bar.step(0.2)
    assert 60 < bar.ghost < 100
    bar.step(5)
    assert bar.ghost == 60
    bar.set(80)
    assert bar.ghost == 80 and bar.ghost_fraction == pytest.approx(0.8)
    arcs = H.DamageArcs(life=1.0)
    arcs.add((10, 0, 0), (0, 0, 0), 20)                 # from the east
    assert arcs.arcs(0)[0][0] == pytest.approx(90) and arcs.arcs(90)[0][0] == pytest.approx(0)
    arcs.step(1.1)
    assert arcs.arcs(0) == []
    sp = H.Spread(rest=8, most=40, kick=10, settle=100)
    sp.kick()
    sp.kick()
    assert sp.value == 28
    sp.step(1.0)
    assert sp.value == 8
    sp.moving(1.0)
    for _ in range(20):
        sp.step(0.05)
    assert sp.value > 15
    feed = H.Feed(life=2, fade=0.5, limit=2)
    for t in ("a", "b", "c"):
        feed.add(t)
    assert [v[0] for v in feed.view()] == ["b", "c"]
    feed.step(1.8)
    assert feed.view()[0][3] == pytest.approx(0.4)
    feed.step(0.3)
    assert feed.view() == []
    cd = H.Cooldown(2.0)
    assert cd.use() and not cd.use() and cd.fraction == 1
    cd.step(1.0)
    assert cd.fraction == pytest.approx(0.5)
    cd.step(1.5)
    assert cd.ready
    full, half = H.cooldown_mask(1.0, 40), H.cooldown_mask(0.5, 40)
    assert _ink(full) > 1.8 * _ink(half) > 0 and _ink(H.cooldown_mask(0.0, 40)) == 0


def test_damage_arc_points_up():
    a = H.damage_arc(100)
    ys, xs = np.nonzero(a[..., 3] > 100)
    assert ys.max() < 50 and abs(xs.mean() - 50) < 2


def test_save_and_cli(tmp_path):
    n = H.save(str(tmp_path / "hud"), 32)
    names = set(os.listdir(tmp_path / "hud"))
    assert n > 50 and {"sheet.png", "sheet.json", "radar.png", "gauge.png", "crosshair_scope.png",
                       "status_poison.png", "compass_tape.json"} <= names
    r = subprocess.run([sys.executable, "-m", "procibattle", "ui", "--hud", "--hud-size", "24", "--out",
                        str(tmp_path / "cli")], capture_output=True, text=True, cwd=ROOT,
                       env={**os.environ, "PYTHONPATH": ROOT})
    assert r.returncode == 0, r.stderr
    assert os.path.exists(tmp_path / "cli" / "ui" / "blue_steel" / "hud" / "waypoint_quest.png")
