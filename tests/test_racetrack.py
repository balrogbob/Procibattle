"""procibattle.racetrack and the racing kit: layouts, the racing line, cars, AI races and the track models."""

import json
import math

import numpy as np
import pytest

from procibattle import racetrack as RT
from procibattle import registry as R

STYLES = sorted(RT.STYLES)


@pytest.mark.parametrize("style", STYLES)
def test_layouts(style):
    for seed in range(3):
        t = RT.Track(style, seed)
        lo, hi = RT.STYLES[style]["length"]
        assert lo * 0.8 <= t.length <= hi * 1.25
        assert t.n == len(t.xz) == len(t.s) == len(t.y) and t.s[0] == 0.0
        assert t._clear(), "the track must not touch itself"
        gaps = np.linalg.norm(np.roll(t.xz, -1, 0) - t.xz, axis=1)
        assert gaps.max() < t.ds * 1.6, "the centreline is closed and evenly sampled"
        assert np.allclose(np.linalg.norm(t.normal, axis=1), 1.0)
        assert (t.barrier_l > t.width / 2).all() and (t.barrier_r > t.width / 2).all()
        assert t.sectors[0] == 0.0 and t.sectors[1] < t.sectors[2] < t.length
        if RT.STYLES[style]["pit"]:
            assert t.pit is not None and t.pit["side"] in (1, -1)


def test_same_seed_same_track():
    a, b, c = RT.Track("circuit", 4), RT.Track("circuit", 4), RT.Track("circuit", 5)
    assert np.array_equal(a.xz, b.xz) and a.to_dict() == b.to_dict()
    assert not (len(a.xz) == len(c.xz) and np.allclose(a.xz, c.xz))
    assert abs(RT.Track("kart", 1, length=500).length - 500) < 120


@pytest.mark.parametrize("style", STYLES)
def test_laid_out_by_hand(style):
    a = RT.Track(style, 3)
    b = RT.Track(style, 3, corners=a.corners)            # a generated track's corners make it again
    assert abs(a.length - b.length) < a.length * 0.03 and b.by_hand and not a.by_hand
    far = [[x * 1.2, z * 1.2] for x, z, _ in a.corners]  # and can be moved (radii are optional)
    c = RT.Track(style, 3, corners=far)
    assert c.length > a.length and c.to_dict()["corners"][0][:2] == [round(v, 2) for v in far[0]]
    m = R.build("racing/track", style, 3, corners=far)
    assert m.meta["length"] == round(c.length, 1)
    assert R.build("racing/ground", style, 3, corners=far, cell=30.0).meta["heights"]


@pytest.mark.parametrize("corners, why", [
    ([(0, 0), (100, 0)], "at least 3"), ([(0, 0), (300, 0), (20, 3)], "too tight"),
    ([(0, 0), (60, 0), (60, 60), (0, 60)], "straight of 100"), ([(0, 0), (0, 0), (300, 0), (0, 300)], "on top of"),
    ([(0, 0), (400, 0), (400, 300), (200, 12), (0, 300)], "too close")])
def test_bad_layouts_say_why(corners, why):
    with pytest.raises(ValueError, match=why):
        RT.Track("circuit", corners=corners)


def test_bad_style():
    with pytest.raises(ValueError):
        RT.Track("drag_strip")


def test_queries():
    t = RT.Track("circuit", 2)
    for s in (0.0, t.length * 0.3, t.length * 0.71):
        for lat in (-3.0, 0.0, 2.5):
            x, y, z = t.point(s, lat)
            i, s2, lat2 = t.locate((x, y, z))
            assert abs(lat2 - lat) < 0.3
            d = abs(s2 - s)
            assert min(d, t.length - d) < 1.0
            assert abs(t.height((x, z)) - y) < 0.2
        fwd = np.array([math.sin(t.yaw(s)), math.cos(t.yaw(s))])
        assert fwd @ t.tangent[int(s / t.ds) % t.n] > 0.99
    assert t.under(10.0, 0.0) == "asphalt"
    assert t.under(10.0, t.barrier_l[5] + 3.0) == "wall"
    assert t.under(10.0, t.width / 2 + 2.5) in ("lawn", "gravel", "asphalt", "pit", "apron", "dirt")


def test_grid():
    t = RT.Track("street", 1)
    g = t.grid(8)
    assert len(g) == 8
    pts = [np.array([x, z]) for x, y, z, yaw in g]
    for a in range(8):
        i, s, lat = t.locate(pts[a])
        assert abs(lat) < t.width / 2, "every slot is on the road"
        for b in range(a + 1, 8):
            assert np.linalg.norm(pts[a] - pts[b]) > 3.5
    s_pole = t.locate(pts[0])[1]
    s_last = t.locate(pts[-1])[1]
    assert s_pole > s_last, "the pole is nearest the line"


@pytest.mark.parametrize("style", STYLES)
def test_racing_line(style):
    t = RT.Track(style, 0)
    car = RT.STYLE_CLASS[style]
    line = t.racing_line(car)
    assert line is t.racing_line(car)
    lim = t.width / 2 - RT.CLASSES[car]["half_w"]
    assert np.abs(line["lateral"]).max() <= lim
    assert (line["speed"] > 0).all() and line["speed"].max() <= RT.CLASSES[car]["vmax"] + 1e-6
    centre = t.length / RT.CLASSES[car]["vmax"]
    assert centre < line["lap_time"] < centre * 6
    slow = t.racing_line("kart")["lap_time"] if car != "kart" else t.racing_line("formula")["lap_time"]
    assert (slow > line["lap_time"]) == (car != "kart")


def test_racer_drives_and_steers():
    t = RT.Track("oval", 0)
    x, y, z, yaw = t.grid(1)[0]
    r = RT.Racer(t, "stock", x, y, z, yaw)
    for _ in range(90):
        r.control(1.0, 0.0, 0.0)
        r.step(1 / 30)
    assert r.speed > 10 and r.forward @ r.vel > 0
    y0 = r.yaw
    for _ in range(10):
        r.control(0.5, 0.0, 1.0)
        r.step(1 / 30)
    assert r.yaw < y0, "steering right turns clockwise seen from above"
    assert r.wheel > 0
    stopped = None
    for k in range(150):
        r.control(0.0, 1.0, 0.0)
        r.step(1 / 30)
        if stopped is None and r.speed < 1.0:
            stopped = k
    assert stopped is not None, "full brakes stop the car"
    assert r.forward @ r.vel < 0, "holding the brake once stopped reverses"
    pitch, roll = r.pitch_roll()
    assert abs(pitch) < 0.5 and abs(roll) < 0.5


@pytest.mark.parametrize("kind", ["gt", "kart", "rally"])
def test_the_handbrake_brings_the_tail_round(kind):
    t = RT.Track("circuit", 0)

    def bend(hand, seconds=0.8):
        r = RT.Racer(t, kind, *t.point(0.0), t.yaw(0.0))
        r.vel = r.forward * 24.0
        t_barrier, t.barrier = t.barrier, "none"
        yaw = r.yaw
        for _ in range(int(seconds * 60)):
            r.control(0.3, 0.0, 1.0, hand)
            r.step(1 / 60)
        slid = r.slip
        for _ in range(90):                                     # let go: it finds its feet again
            r.control(0.3, 0.0, 0.0)
            r.step(1 / 60)
        t.barrier = t_barrier
        return yaw - r.yaw, slid, r.slip
    turned, slid, _ = bend(0.0)
    more, slides, after = bend(1.0)
    assert more > turned * 1.2 and slides > slid + 3.0 and after < 0.5
    assert bend(1.0, 4.0)[0] < math.pi * 1.5                   # held on, it stops; it doesn't spin like a top
    r = RT.Racer(t, kind, *t.point(0.0), t.yaw(0.0))
    r.vel = r.forward * 15.0
    for _ in range(600):
        r.control(0.0, 0.0, 0.0, 1.0)
        r.step(1 / 60)
    assert r.speed == 0.0                                       # straight on, it's only a brake


def test_barrier_stops_a_car():
    t = RT.Track("street", 0)
    s = t.length * 0.5
    x, y, z = t.point(s, 0.0)
    r = RT.Racer(t, "touring", x, y, z, t.yaw(s) - math.pi / 2)      # pointing straight at the right wall
    hit = 0.0
    for _ in range(240):
        r.control(1.0, 0.0, 0.0)
        r.step(1 / 30)
        hit = max(hit, r.hit)
    assert hit > 0.0
    assert abs(r.lateral) <= max(t.barrier_l.max(), t.barrier_r.max()) + 0.5


@pytest.mark.parametrize("style", ["circuit", "kart"])
def test_ai_race(style):
    t = RT.Track(style, 1)
    racers, drivers = RT.race_field(t, 4, player=False, seed=3)
    assert len(racers) == len(drivers) == 4
    race = RT.Race(t, racers, laps=1)
    kinds = set()
    while not race.over and race.time < 400:
        for d in drivers:
            d.car.control(*d.drive())
        race.step(1 / 20)
        for e in race.pop_events():
            kinds.add(e[0])
            assert e[0] != "wrong_way"
    assert race.over and len(race.finished) == 4
    assert {"sector", "lap", "best", "finish"} <= kinds
    places = [r.place for r in race.standings()]
    assert places == [1, 2, 3, 4] and race.standings()[0] is race.finished[0]
    line = t.racing_line(RT.STYLE_CLASS[style])["lap_time"]
    assert line * 0.9 < race.best < line * 1.6


def test_player_field():
    t = RT.Track("rally", 2)
    racers, drivers = RT.race_field(t, 6, seed=1)
    assert len(racers) == 6 and len(drivers) == 5 and racers[0] not in [d.car for d in drivers]
    assert all(r.kind == "rally" for r in racers)
    assert all(d.others is racers for d in drivers)


def test_scenery_and_map():
    t = RT.Track("circuit", 3)
    sc = t.scenery(0)
    roles = {p["role"] for p in sc}
    assert {"start", "pit", "stand"} <= roles
    ids = {a.id for a in R.assets(kit="racing")}
    for p in sc:
        assert "racing/" + p["asset"] in ids or p["asset"].startswith(("forest/", "racing/"))
        i, s, lat = t.locate(p["pos"])
        if p["role"] in ("stand", "sign", "tree"):
            assert abs(lat) > t.width / 2 + 1.0, p
    img = t.image(128)
    assert img.shape == (128, 128, 4) and img[..., 3].any()
    x, y = t.map_xy(t.xz[0], 128)
    assert 0 <= x < 128 and 0 <= y < 128
    assert tuple(img[int(y), int(x), :3]) == (230, 40, 40)
    d = t.to_dict()
    assert d["style"] == "circuit" and len(d["centreline"]) == t.n and len(d["grid"]) == 8


@pytest.mark.parametrize("style", STYLES)
def test_track_model(style):
    m = R.build("racing/track", style, 1)
    assert m.meta["track"]["style"] == style
    secs = m.meta["sections"]
    assert [s["part"] for s in secs] == [p for p in m.parts if p.startswith("section_")]
    assert secs[0]["s"][0] == 0.0 and abs(secs[-1]["s"][1] - m.meta["track"]["length"]) < 1.0
    assert "markings" in m.parts
    assert 5000 < m.triangle_count() < 150000


def test_cars():
    variants = R.get("racing/car").variants
    assert set(variants) == set(RT.CLASSES)
    for v in variants:
        m = R.build("racing/car", v, 2, number=7)
        assert {"body", "wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"} <= set(m.parts)
        assert m.triangle_count() < 1500
    a = R.build("racing/car", "gt", 2, paint="race_blue")
    b = R.build("racing/car", "gt", 2, paint="race_red")
    assert a.triangle_count() == b.triangle_count()
    assert [j["part"] for j in m.meta["joints"]] == m.meta["wheels"] and m.meta["front_wheels"] == ["wheel_fl",
                                                                                                    "wheel_fr"]
    clips = R.get("racing/car").clips("gt", 2)
    assert {"idle", "drive"} <= set(clips) and clips["drive"]["loop"]


def test_gantry_countdown():
    clips = R.get("racing/gantry").clips("lights", 0)
    cd = clips["countdown"]
    assert not cd["loop"] and cd["models"]
    m = R.build("racing/gantry", "lights", 0)
    assert {"lamp_%d" % k for k in range(1, 6)} <= set(m.parts)


def test_trackside_models():
    for name in ("gantry", "grandstand", "pit_building", "billboard", "marshal_post", "light_tower", "tyre_stack",
                 "podium"):
        a = R.get("racing/" + name)
        assert a.layout == "sports"
        for v in a.variants:
            assert R.build(a.id, v, 1).triangle_count() > 10


def test_venue_prefab():
    m = R.build("racing/venue", "kart", 1, trees=False)
    inst = m.meta["instances"]
    assert inst[0]["name"] == "track" and all(i["model"].startswith("racing_") for i in inst)
    assert all(type(v) is float for i in inst for v in i["rot"]), "plain floats, for JSON"
    assert m.meta["track"]["style"] == "kart"
    trees = R.build("racing/venue", "kart", 1, trees=True)
    assert len(trees.meta["instances"]) > len(inst)


def test_preview_renders():
    from procibattle import render, texgen
    img = texgen.atlas_image(tile=32, layout="sports")
    for a, v in (("racing/car", "formula"), ("racing/tyre_stack", "pile"), ("racing/track", "kart")):
        out = render.render(R.build(a, v, 0), img, 64)
        assert out[..., 3].any()


def test_racing_sounds():
    from procibattle import sfx
    for name in ("engine_race", "tyre_squeal", "car_crash", "start_beep", "start_go", "crowd_cheer", "amb_crowd"):
        x = sfx.make(name)
        assert len(x) > 1000 and np.isfinite(x).all() and 0.3 < np.abs(x).max() <= 1.0
    assert {"engine_race", "tyre_squeal", "amb_crowd"} <= sfx.LOOPING


@pytest.mark.parametrize("style", ["circuit", "oval", "rally"])
def test_ground_under_the_road(style):
    t = RT.Track(style, 1)
    pts, ys = [], []
    for s in np.arange(0.0, t.length, 5.0):
        for lat in np.linspace(-t.width / 2, t.width / 2, 4):
            x, y, z = t.point(s, lat)
            pts.append((x, z))
            ys.append(y)
    gap = np.array(ys) - t.ground(pts)
    assert gap.min() > 0.15 and gap.max() < 0.6
    tr = t.terrain(cell=20.0, margin=50.0)
    h = tr["heights"]
    assert h.shape[0] > 2 and np.isfinite(h).all()
    assert tr["x0"] <= t.xz[:, 0].min() - 50.0 + 1e-6
    g = R.build("racing/ground", style, 1, cell=20.0, margin=50.0)
    assert g.triangle_count() == 2 * (h.shape[0] - 1) * (h.shape[1] - 1)
    assert np.allclose(np.array(g.meta["heights"]), h, atol=0.01)


def test_scenery_stands_on_the_land():
    t = RT.Track("rally", 2)
    for p in t.scenery(1):
        if p["role"] in ("tree", "marshal", "billboard"):
            x, y, z = p["pos"]
            assert abs(y - t.ground([(x, z)])[0]) < 0.02


def test_a_race_between_two_programs():
    """Two copies of a race, each driving one car and hearing of the other's 15 times a second, a tenth of a second
    late: both see nearly the same, and agree on how it ended."""
    t = RT.Track("kart", 3)
    grid = t.grid(2)
    ends = []
    for me in (0, 1):
        cars = [(RT.Racer if k == me else RT.FarRacer)(t, "kart", *grid[k]) for k in (0, 1)]
        ends.append((RT.Race(t, cars, laps=1), RT.Driver(t, cars[me], skill=(0.98, 0.86)[me], seed=me)))
    post, dt, off = [], 1 / 60, []
    for n in range(60 * 150):
        now = n * dt
        for me, (race, driver) in enumerate(ends):
            race.racers[me].control(*driver.drive())
            if n % 4 == 0:
                post.append((now + 0.1, now, 1 - me, json.loads(json.dumps(race.racers[me].state()))))
            race.racers[1 - me].clock = now
        while post and post[0][0] <= now:
            _, then, to, state = post.pop(0)
            ends[to][0].racers[1 - to].tell(then, state)
        for race, _ in ends:
            race.step(dt)
        if 1.0 < now < 25:
            for me in (0, 1):
                a, b = ends[me][0].racers[1 - me], ends[1 - me][0].racers[1 - me]
                off.append(math.hypot(a.pos[0] - b.pos[0], a.pos[2] - b.pos[2]))
        if all(race.over for race, _ in ends):
            break
    assert all(race.over for race, _ in ends), [r.state() for r, _ in ends[0][0].racers]
    worst = sorted(off)[int(len(off) * 0.99)]
    assert np.mean(off) < 0.5 and worst < 2.0, (np.mean(off), worst)
    assert [r.place for r in ends[0][0].racers] == [r.place for r in ends[1][0].racers] == [1, 2]
    assert ends[0][0].best == pytest.approx(ends[1][0].best, abs=0.01)
    far = ends[0][0].racers[1]
    assert far.finished == pytest.approx(ends[1][0].racers[1].finished, abs=0.01)
    for _ in range(300):                                            # nothing more is heard: it stops, and is lost
        far.step(dt)
    mine = RT.take_over(far)
    assert far.lost and far.speed < 0.01 and not mine.far and mine.laps == 1 and np.allclose(mine.pos, far.pos)
