"""The cockpit kit: cabs and flight decks seen from the driver's seat, and what moves in them."""

import math

import numpy as np
import pytest

from procibattle import atlas, audit, cockpittex, registry, render, texgen
from procibattle import assembly as asm
from procibattle.kits import cockpits as K

CABS = ["cockpit/car", "cockpit/truck", "cockpit/aircraft", "cockpit/boat", "cockpit/train", "cockpit/mech",
        "cockpit/spacecraft"]
CASES = [(aid, v) for aid in CABS for v in registry.get(aid).variants]
ALL = CASES + [(aid, v) for aid in ("cockpit/seat", "cockpit/control", "cockpit/grab")
               for v in registry.get(aid).variants]


@pytest.fixture(scope="module")
def built():
    return {(aid, v): registry.build(aid, v, 0) for aid, v in ALL}


def _mats(m):
    return {t[6] for p in m.parts.values() for t in p.mesh.tris}


def test_atlas_paints_every_slot():
    lay = atlas.layout("cockpit")
    tiles = texgen.layout_tiles("cockpit", tile=32)
    for name in lay.slots:
        img = np.asarray(tiles[name], dtype=float)
        assert img.shape[:2] == (32, 32)
        assert img.std() > 0.5 or name in lay.unlit, name
    assert set(cockpittex.PAINTERS) <= set(lay.slots)
    assert cockpittex.SWEEP == K.SWEEP  # the dials' scales and their needles agree


@pytest.mark.parametrize("aid,variant", ALL)
def test_builds(built, aid, variant):
    m = built[aid, variant]
    assert m.meta["atlas"] == "cockpit"
    assert 50 < m.triangle_count() < 7000
    extra = _mats(m) - set(atlas.layout("cockpit").slots)
    assert not extra, extra
    assert all(len(p.mesh) or any(q.parent == n for q in m.parts.values()) or n == "shell" for n, p in m.parts.items())


@pytest.mark.parametrize("aid,variant", ALL)
def test_nothing_flickers(built, aid, variant):
    r = audit.check(built[aid, variant], "cockpit")
    assert r["zfight_frac"] < 0.002, (r["zfight_frac"], r["worst"][:3])


@pytest.mark.parametrize("aid,variant", CASES)
def test_the_driver_has_a_place_and_a_view(built, aid, variant):
    m = built[aid, variant]
    meta = m.meta
    socket = meta["sockets"]["eye"]
    assert tuple(socket["pos"]) == pytest.approx(tuple(meta["eye"]))
    assert -0.3 < meta["look"] <= 0.0 and 60 <= meta["fov"] <= 90 and 0.01 < meta["near"] <= 0.05
    assert meta["eye_height"] > 0.5
    # nothing cuts through the driver's head, and straight ahead there is a window (bar a mark or a yaw string)
    tris = np.array([[p for p in t[:3]] for t in m.world_mesh().tris], dtype=float)
    eye = np.array(meta["eye"])
    assert np.linalg.norm(tris - eye, axis=2).min() > (0.07 if variant == "suit" else 0.12)
    blocked = 0
    for dx in (-0.12, -0.05, 0.05, 0.12):
        d = np.array([dx, 0.06, 1.0])
        e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
        h = np.cross(d, e2)
        det = (e1 * h).sum(1)
        ok = np.abs(det) > 1e-12
        f = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s = eye - tris[:, 0]
        u = f * (s * h).sum(1)
        q = np.cross(s, e1)
        v = f * (q * d).sum(1)
        t = f * (e2 * q).sum(1)
        blocked += bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0.02)).any())
    # a tank sees between its blocks' posts, a titan past its brow, a footplate through a round window
    assert blocked <= (4 if variant == "titan" else 1 if variant not in ("galleon", "steam", "yacht") else 2), blocked


@pytest.mark.parametrize("aid,variant", ALL)
def test_drives_name_real_parts_and_joints(built, aid, variant):
    m = built[aid, variant]
    drives, joints = m.meta.get("drives", []), {j["part"]: j for j in m.meta.get("joints", [])}
    assert len(joints) == len(m.meta.get("joints", []))  # one joint a part
    for d in drives:
        assert d["part"] in m.parts
        j = joints[d["part"]]
        assert j["axis"] == d["axis"] and j["type"] == d["type"]
        assert j["range"] == sorted(d["out"])
        assert d["in"][0] != d["in"][1]
    for name, s in m.meta.get("screens", {}).items():
        assert s["part"] in m.parts and s["shows"] in atlas.layout("cockpit").slots, name
        a, b, c, _ = [np.array(p) for p in s["corners"]]
        assert np.linalg.norm(b - a) == pytest.approx(s["size"][0], abs=1e-3)
        assert np.linalg.norm(c - b) == pytest.approx(s["size"][1], abs=1e-3)
        n = np.cross(b - a, c - b)  # top left, top right, bottom right as the driver sees them
        assert n[2] > 0, name
        assert b[0] < a[0]  # the driver's right is -x


def test_every_cab_can_be_driven(built):
    need = {"cockpit/car": {"steer", "speed", "rpm", "throttle", "brake"}, "cockpit/truck": {"speed", "fuel"},
            "cockpit/aircraft": {"speed", "altitude", "heading", "roll_stick", "pitch_stick"},
            "cockpit/boat": {"steer", "heading"}, "cockpit/train": {"throttle", "brake", "speed", "pressure"},
            "cockpit/mech": {"warn"}, "cockpit/spacecraft": {"throttle", "speed", "warn"}}
    odd = {("cockpit/truck", "digger"): {"fuel"}, ("cockpit/aircraft", "airship"): {"steer", "pitch_stick", "altitude"},
           ("cockpit/boat", "submarine"): {"depth", "roll_stick", "heading"},
           ("cockpit/train", "metro"): {"throttle", "speed"},
           ("cockpit/car", "kart"): {"steer", "speed", "throttle"}, ("cockpit/car", "formula"): {"steer", "rpm"},
           ("cockpit/aircraft", "airliner"): {"speed", "altitude", "roll", "pitch"}}
    for (aid, v), m in ((k, m) for k, m in built.items() if k in CASES):
        assert odd.get((aid, v), need[aid]) <= set(K.values(m)), (aid, v)


def test_state_follows_the_values(built):
    m = built["cockpit/car", "sedan"]
    top = K.scales(m)["speed"][1]
    s = K.state(m, speed=0.0, steer=0.0, nonsense=3.0)
    assert s["needle_speed"] == pytest.approx(0.0) and s["wheel"] == pytest.approx(0.0)
    assert set(s) == {d["part"] for d in m.meta["drives"] if d["value"] in ("speed", "steer")}
    assert K.state(m, speed=top)["needle_speed"] == pytest.approx(2 * K.SWEEP)
    assert K.state(m, speed=top * 9)["needle_speed"] == pytest.approx(2 * K.SWEEP)  # it stops at the pin
    assert K.state(m, {"steer": 1.0})["wheel"] > 0 > K.state(m, {"steer": -1.0})["wheel"]
    lit, dark = K.state(m, warn=1)["lamp_warn"], K.state(m, warn=0)["lamp_warn"]
    assert lit < dark == 0.0  # out towards the driver
    plane = built["cockpit/aircraft", "light"]
    a, b = K.state(plane, heading=math.tau + 0.3), K.state(plane, heading=0.3)
    assert a["compass_card"] == pytest.approx(b["compass_card"], abs=1e-4) == pytest.approx(-0.3, abs=1e-4)


def test_needles_and_wheels_turn_the_right_way(built):
    """Clockwise as the driver sees it for more speed and for steering right; the horizon tips the other way."""
    def tip(m, part, point):
        w = m.world_matrix(part)
        return [sum(w[i][j] * point[j] for j in range(3)) + w[i][3] for i in range(3)]
    m = registry.build("cockpit/car", "sedan", 0)
    asm.pose(m, K.state(m, speed=0.5 * K.scales(m)["speed"][1]))
    base, end = tip(m, "needle_speed", (0, 0, 0)), tip(m, "needle_speed", (0, 0.05, 0))
    assert end[1] > base[1] + 0.045 and abs(end[0] - base[0]) < 1e-6  # half way is straight up
    m = registry.build("cockpit/car", "sedan", 0)
    asm.pose(m, K.state(m, speed=0.0))
    base, end = tip(m, "needle_speed", (0, 0, 0)), tip(m, "needle_speed", (0, 0.05, 0))
    assert end[1] < base[1] and end[0] > base[0]  # at rest: down to the driver's left (+x)
    m = registry.build("cockpit/car", "sedan", 0)
    asm.pose(m, K.state(m, steer=0.4))
    assert tip(m, "wheel", (0, 0.1, 0))[0] < tip(m, "wheel", (0, 0, 0))[0] - 0.02  # its top goes to the right
    m = registry.build("cockpit/aircraft", "light", 0)
    asm.pose(m, K.state(m, roll=0.5))
    assert tip(m, "horizon_roll", (0, 0.1, 0))[0] > tip(m, "horizon_roll", (0, 0, 0))[0] + 0.02  # sky leans left
    m = registry.build("cockpit/aircraft", "light", 0)
    asm.pose(m, K.state(m, pitch=0.4))
    face = tip(m, "horizon_ball", (0, 0.1, 0))  # nose up: the sky's pole comes round to the driver
    assert face[2] < tip(m, "horizon_ball", (0, 0, 0))[2] - 0.02
    m = registry.build("cockpit/aircraft", "fighter", 0)
    asm.pose(m, K.state(m, roll_stick=1.0, pitch_stick=1.0, throttle=1.0))
    top, foot = tip(m, "stick", (0, 0.3, 0)), tip(m, "stick", (0, 0, 0))
    assert top[0] < foot[0] and top[2] < foot[2]  # right and back
    assert tip(m, "lever_throttle", (0, 0.1, 0))[2] > tip(m, "lever_throttle", (0, 0, 0))[2]  # forward


def test_hands_and_paint():
    bare = registry.build("cockpit/car", "gt", 0, hands="none")
    gloved = registry.build("cockpit/car", "gt", 0, hands="skin_deep", paint="race_green")
    assert not {x for x in _mats(bare) if x.startswith(("glove", "skin"))}
    assert {"skin_deep", "race_green"} <= _mats(gloved)
    assert "race_red" in _mats(bare) and "race_red" not in _mats(gloved)
    seeds = {registry.build("cockpit/car", "gt", k).meta["paint"] for k in range(8)}
    assert len(seeds) > 2  # the seed picks the paint
    assert gloved.triangle_count() > bare.triangle_count()


def test_suits_every_vehicle():
    for aid, table in K.SUITS.items():
        a = registry.get(aid)
        assert set(table) - {"*"} <= set(a.variants), aid
        for v in a.variants:
            got = K.suits(aid, v)
            if got:
                assert got[1] in registry.get(got[0]).variants, (aid, v, got)
    for v in registry.get("racing/car").variants:
        assert K.suits("racing/car", v)[0] == "cockpit/car"
    red = registry.build("racing/car", "gt", 0)
    aid, v, params = K.suits(red)
    assert params["paint"] == red.meta["paint"]
    assert registry.build(aid, v, 0, **params).meta["paint"] == red.meta["paint"]
    assert K.suits("boats/boat", "canoe") is None and K.suits("food/fruit", "apple") is None


def test_work_clip_moves_and_stays_put():
    clips = registry.get("cockpit/aircraft").clips("biplane", 0)
    assert {"idle", "work"} <= set(clips)
    a, b = clips["work"]["models"][0].world_mesh().tris, clips["work"]["models"][4].world_mesh().tris
    assert len(a) == len(b) and any(x[:3] != y[:3] for x, y in zip(a, b))


def test_first_person_cuts_what_crosses_the_near_plane(built):
    m = built["cockpit/car", "kart"]
    from procibattle.mesh import Mesh, Model, box, rot_y, translate
    room = Model("room", {"atlas": "cockpit"})
    room.add("floor", box(4, 0.1, 40, "dash_grey", center=(0, -1, 0)))
    atl = texgen.atlas_image(layout="cockpit", tile=32)
    whole = render.first_person(room, atl, 64, 36, 70.0, 1, background=(0, 0, 0))
    cut = render.first_person(room, atl, 64, 36, 70.0, 1, background=(0, 0, 0), clip=0.05)
    assert whole.sum() == 0 and cut[-1, 32].sum() > 0  # the floor runs under the camera
    view = Model("view", {"atlas": "cockpit"})
    e = m.meta["eye"]
    view.add("all", Mesh().merge(m.world_mesh(), rot_y(math.pi)).transformed(translate(e[0], -e[1], e[2])))
    img = render.first_person(view, atl, 64, 36, 80.0, 1, background=(0, 0, 0), clip=0.04)
    assert img[24:].sum() > 0


@pytest.mark.parametrize("variant", registry.get("cockpit/grab").variants)
def test_hands_can_take_hold_of_or_press_it(built, variant):
    m = built["cockpit/grab", variant]
    grips, pushes = m.meta["grips"], m.meta["pushes"]
    assert grips or pushes or m.meta["screens"]
    for g in grips:  # there's something there to close one's hand on, no thicker than a fist can take
        tris = np.array([t[:3] for t in m.parts[g["part"]].mesh.tris], float)
        w = np.random.default_rng(1).dirichlet((1, 1, 1), (len(tris), 200))
        d = np.einsum("nkc,ncx->nkx", w, tris).reshape(-1, 3) - g["at"]
        along = d @ np.array(g["way"], float)
        r = np.linalg.norm(d - np.outer(along, g["way"]), axis=1)[(np.abs(along) > 0.012) & (np.abs(along) < 0.03)]
        assert 0.008 < np.percentile(r, 1) and r.min() < 0.022
    for p in pushes:
        low = min(v[2] for t in m.parts[p["part"]].mesh.tris for v in t[:3])
        assert low == pytest.approx(p["at"][2], abs=0.004)  # a finger meets it where it says
        assert p["value"] in K.values(m)
        a, b = (K.state(m, {p["value"]: k})[p["part"]] for k in (0.0, 1.0))
        assert a != b


def _near(pos, at):
    """How far a place is from some triangles' surfaces, by many points on them."""
    w = np.random.default_rng(1).dirichlet((1, 1, 1), (len(pos) // 3, 60))
    return np.linalg.norm(np.einsum("nkc,ncx->nkx", w, pos.reshape(-1, 3, 3)) - np.array(at), axis=2).min()


def test_grips_are_where_hands_go(built):
    """Every wheel, stick and lever says where it's taken hold of, on a part that moves; and a mech's left stick goes
    ahead to walk ahead."""
    kinds = set()
    for (aid, variant), m in ((k, m) for k, m in built.items() if k[0] != "cockpit/grab"):
        for g in m.meta.get("grips", []):
            kinds.add(g["kind"])
            drives = {d["value"] for d in m.meta["drives"]}
            assert g["part"] in m.parts and set(g["values"]) <= drives, (aid, variant, g)
            pos = np.array([p for t in m.parts[g["part"]].mesh.tris for p in t[:3]], float)
            for at in g["at"]:                              # (there's something in the hand)
                assert _near(pos, at) < 0.045, (aid, variant, g)
            if g["kind"] == "wheel":
                assert np.abs(np.hypot(pos[:, 0], pos[:, 1]) - g["r"]).min() < 0.03
    assert kinds == {"wheel", "yoke", "stick", "lever"}
    m = built["cockpit/mech", "combat"]
    joints = K.state(m, walk=1.0, pitch_stick=1.0)
    assert joints["stick_left"] > 0 > joints["stick_right"]
