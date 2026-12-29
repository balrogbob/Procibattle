"""The high-detail models: geometry, materials and ships."""
import random

import numpy as np
import pytest

from procibattle import deepspace, designing, mechs, prototypes
from procibattle.hifi import controls, geo, habitat, hulls, hands, people, rooms, stations, surfaces, wild
from procibattle.hifi import mechs as machines
from procibattle.hifi.geo import place
from procibattle.universe import FACTIONS


def faces_out(solid):
    """The share of a solid's triangles whose winding agrees with their normals."""
    a = solid.arrays()
    p, i = a["pos"].astype(float), a["idx"]
    n = np.cross(p[i[:, 1]] - p[i[:, 0]], p[i[:, 2]] - p[i[:, 0]])
    big = np.linalg.norm(n, axis=1) > 1e-9
    return float((np.einsum("ij,ij->i", n, a["nor"][i].sum(1))[big] > 0).mean())


def test_solids_face_outwards():
    s = geo.Solid()
    s.box((1, 2, 3), ("paint", (1, 1, 1)), 0.1).lathe([(0, 0), (1, 0), (1, 2), (0, 2)], ("metal", (1, 1, 1)))
    s.ball(1.0, ("skin", (1, 1, 1))).tube([(0, 0, 0), (0, 1, 1), (0, 1, 3)], 0.1, ("rubber", (0, 0, 0)))
    assert faces_out(s) > 0.999
    a = s.arrays()
    assert np.allclose(np.linalg.norm(a["nor"], axis=1), 1, atol=1e-3)
    assert a["idx"].max() < len(a["pos"]) and faces_out(s.mirrored()) > 0.999


def test_hull_plates_stand_on_the_hull():
    f = geo.Loft([(-5, 1, 1, 1, 0), (0, 2, 1.5, 1.5, 0), (5, 0.5, 0.5, 0.5, 0)])
    s = geo.Solid()
    plates = geo.skin(s, f, [(1, ("paint", (1, 1, 1)))], 1.0, 0.05, rng=np.random.default_rng(1))
    assert len(plates) > 40 and faces_out(s) > 0.99
    p = np.array([q[4] for q in plates])
    n = np.array([q[5] for q in plates])
    assert (n[:, 0] * p[:, 0] >= -0.05).all()  # away from the middle
    assert f.holds(p - n * 0.2).all() and not f.holds(p + n * 0.1).any()


def test_materials():
    shade, relief = surfaces.pictures(64)
    assert shade.shape == relief.shape == (len(surfaces.NAMES), 64, 64, 4) and shade.dtype == np.uint8


@pytest.mark.parametrize("style", hulls.STYLES)
@pytest.mark.parametrize("kind", ["interceptor", "shuttle", "corvette", "cruiser", "carrier"])
def test_ships(kind, style):
    s = hulls.make(kind, style, 3, 0.5)
    a, spec = s.body.arrays(), deepspace.CLASSES[kind]
    assert np.isfinite(a["pos"]).all() and np.isfinite(a["nor"]).all() and faces_out(s.body) > 0.97
    lo, hi = s.body.bounds()
    assert 0.8 * spec["long"] < hi[2] - lo[2] < 1.25 * spec["long"]
    assert s.engines and s.docks and s.lights
    assert s.bays or s.holds((0.0, 0.0, 0.0))
    for at, r in s.engines:  # its flames are clear of it
        assert not s.holds((at[0], at[1], at[2] - r))
    if spec["size"] in "SM":
        assert s.foot < lo[1] + 0.2 * (hi[1] - lo[1]) and "gear" in s.parts
    if kind in ("cruiser", "carrier"):
        for b in s.bays:
            assert b.pads and not s.holds(np.asarray(b.mouth) + np.asarray(b.way) * 5)
            for at, big in b.pads:
                assert big > 5 and not s.holds((at[0], at[1] + 1.5, at[2]), -0.1)
        assert s.bays


@pytest.mark.parametrize("n", range(18))
def test_hulls_of_your_own(n):
    """Whatever's chosen for one, it's a ship: whole, with its engines clear of it."""
    r = random.Random(n)
    kind = designing.code(r.choice([k for k in hulls.KINDS if k != "constructor"]), {
        k: r.choice([p[1], p[2], r.randint(p[1], p[2])]) for k, p in designing.PARTS.items()
    }, "Any")
    s = hulls.make(kind, list(hulls.STYLES)[n % 6], 0, 0.5)
    a, spec = s.body.arrays(), deepspace.CLASSES[kind]
    assert np.isfinite(a["pos"]).all() and np.isfinite(a["nor"]).all() and faces_out(s.body) > 0.96
    lo, hi = s.body.bounds()
    assert 0.8 * spec["long"] < hi[2] - lo[2] < 1.3 * spec["long"] and hi[0] - lo[0] < 1.3 * spec["long"]
    assert len(s.engines) >= designing.values(kind)["jets"] and s.docks and s.lights and s.holds((0.0, 0.0, 0.1))
    assert all(not s.holds((at[0], at[1], at[2] - q)) for at, q in s.engines)
    assert s.eye[1] > 0 and not s.holds((s.eye[0], s.eye[1] + 0.05 * spec["long"], s.eye[2]))
    if spec["size"] in "SM":
        assert "gear" in s.parts and "tub" in s.parts and "levers" in s.parts and s.foot < lo[1] + 0.35 * (hi[1] - lo[1])
    walkable(habitat.aboard(s), habitat.aboard(s).way_out)


@pytest.mark.parametrize("style", hulls.STYLES)
def test_drones(style):
    for kind in hulls.DRONES:
        s, low = hulls.make(kind, style, 1), hulls.make(kind, style, 1, 0.2)
        a, long = s.body.arrays(), deepspace.DRONES[kind]["long"]
        size = np.ptp(a["pos"], axis=0)
        assert 0.8 * long < size[2] < 1.15 * long and size[0] < long and np.isfinite(a["pos"]).all()
        assert 1000 < len(a["idx"]) // 3 < 9000 and len(low.body.arrays()["idx"]) < len(a["idx"])
        assert s.engines and s.lights and len(s.guns) == {"cargo drone": 1, "combat drone": 2}.get(kind, 0)


@pytest.mark.parametrize("some", range(4))
def test_prototypes(some):
    """One with each gift: they're drawn, and have what goes with it."""
    seen = {}
    for k, p in prototypes.PROTOTYPES.items():
        seen.setdefault(p["gift"], k)
    for k in list(seen.values())[some::4]:
        s = hulls.make(k, FACTIONS[k.split("!")[1]]["style"], 0, 0.5)
        a = s.body.arrays()
        assert np.isfinite(a["pos"]).all() and a["idx"].max() < len(a["pos"]), k
        lo, hi = s.body.bounds()
        assert 0.8 < (hi - lo)[2] / s.long < 1.4 and s.kind == k, k
        if k == prototypes.COLONY:
            assert len(s.bays) == 4 and len(s.engines) == 9
        elif prototypes.has(k, "hangar"):
            assert s.bays, k
        if prototypes.gift(k) == "lands":
            assert s.foot < 0, k
        if prototypes.gift(k) == "gunner":
            assert s.turrets, k


def test_ships_are_the_same_again_and_lighter_from_far():
    a, b = hulls.Ship("fighter", "cut", 5, 1.0), hulls.Ship("fighter", "cut", 5, 1.0)
    assert a.rng.random() == b.rng.random()
    near, far = hulls.make("cruiser", "league", 1), hulls.make("cruiser", "league", 1, 0.2)
    assert far.body.count < near.body.count / 8 if hasattr(near.body, "count") else len(far.body) < len(near.body) / 8
    with pytest.raises(ValueError):
        hulls.make("rowing boat")


def moves(who, clips):
    """That a jointed thing is whole and stands, whatever it does."""
    a = who.arrays
    assert np.isfinite(a["pos"]).all() and np.isfinite(a["nor"]).all() and a["idx"].max() < len(a["pos"])
    assert np.allclose(
        np.asarray(a["weights"], float).sum(1), a["weights"].max() if a["weights"].dtype != np.float32 else 1,
        atol=0.02 * 255)
    assert int(a["bones"].max()) < 40
    for clip in clips:
        one, two = np.asarray(who.pose(clip, 0.0)), np.asarray(who.pose(clip, 0.31))
        assert np.isfinite(one).all() and np.isfinite(two).all() and np.abs(two).max() < 60, clip


@pytest.mark.parametrize("kind", people.PEOPLES)
def test_people(kind):
    who = people.make(kind, "officer", 2, 0.3)
    moves(who, people.CLIPS)
    assert -0.12 < who.arrays["pos"][:, 1].min() < 0.12 and 1.2 < who.height < 3.0
    assert np.isfinite(who.hand(who.pose("aim"), "r")).all()
    assert people.make(kind, "officer", 2, 0.3) is who


@pytest.mark.parametrize("plan", wild.PLANS)
def test_creatures(plan):
    moves(wild.creature(3, "strange", plan, 0.4), wild.CLIPS)


@pytest.mark.parametrize("kind", wild.PLANTS)
def test_plants(kind):
    s = wild.plant(kind, 4)
    assert len(s) > 20 and np.isfinite(s.arrays()["pos"]).all() and s.bounds()[0][1] > -1.0


def test_rocks():
    for size, more in ((1.0, {}), (300.0, {"vein": (1.0, 0.6, 0.2)}), (40.0, {"ice": True}), (3.0, {"flat": 0.8})):
        s = wild.rock(2, size, 0.5, **more)
        lo, hi = s.bounds()
        assert 0.4 * size < (hi - lo).max() < 1.8 * size and faces_out(s) > 0.95


def reached(inn, start):
    """Every place of an Interior's floor one can walk to from a start, on a grid of 0.4 m."""
    seen, todo = {(0, 0)}, [(0, 0)]
    while todo:
        i, j = todo.pop()
        for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if q not in seen and inn.floor(start[0] + q[0] * 0.4, start[1] + q[1] * 0.4, 0.3) is not None:
                seen.add(q)
                todo.append(q)
    return np.array([(start[0] + i * 0.4, start[1] + j * 0.4) for i, j in seen])


def walkable(inn, start):
    """Every room can be walked into, and what's sold can be reached over its counter."""
    assert inn.floor(*start, 0.3) is not None
    at = reached(inn, start)
    for r in inn.rooms:
        assert any(r.x0 < x < r.x1 and r.z0 < z < r.z1 for x, z in at), r.name
    for s in inn.spots:
        if s.kind in ("counter", "console"):
            assert np.hypot(at[:, 0] - s.at[0], at[:, 1] - s.at[2]).min() < 2.2, s


@pytest.mark.parametrize("style", hulls.STYLES)
@pytest.mark.parametrize("kind", stations.KINDS)
def test_stations(kind, style):
    s = stations.make(kind, style, 1, 0.2)
    a = s.body.arrays()
    assert np.isfinite(a["pos"]).all() and a["idx"].max() < len(a["pos"]) and faces_out(s.body) > 0.95
    bay = s.bays[0]
    assert len(bay.pads) >= 3 and bay.way == (0, 0, 1)
    p = a["pos"][a["idx"]]  # nothing of it stands in the way in
    lo, hi = p.min(1), p.max(1)
    w, h, d = bay.size
    x, y, z = bay.mouth
    box = np.array([(x - w * 0.3, y - h * 0.3, z - d * 0.8), (x + w * 0.3, y + h * 0.3, z + d * 1.5)])
    assert not ((lo < box[1]) & (hi > box[0])).all(1).any()
    inn = s.inside()
    walkable(inn, (0.0, -d + 4.0))
    assert {"goods", "missions", "bar"} <= {q.what for q in inn.spots} or kind == "refinery"
    path = inn.way((0.0, -d + 4.0), inn.room_of("command").middle)
    assert path[-1] == inn.room_of("command").middle and len(path) > 5


@pytest.mark.parametrize("style", hulls.STYLES)
def test_buildings_and_towns(style):
    for kind in habitat.KINDS:
        b = habitat.make(kind, style, 1, 0.3)
        assert np.isfinite(b.body.arrays()["pos"]).all() and b.body.bounds()[0][1] < -2, kind
        inn = b.inside()
        assert (inn is None) == (kind not in habitat.OPEN)
        if inn is not None:
            out = inn.room_of("out")
            walkable(inn, out.middle)
            assert out.z0 > b.size[1] / 2 * 0.85
    for size in (1, 2, 3, 4):
        t = habitat.town(style, 7, size)
        assert {p.kind for p in t.places} >= {"shop", "bar", "power", "pad", "home"}
        for i, p in enumerate(t.places):
            assert all(np.hypot(p.at[0] - q.at[0], p.at[1] - q.at[1]) > p.r + q.r for q in t.places[:i])
            if kind_fits := habitat.make(p.kind, style, p.seed, 0.3):
                assert p.kind == "pad" or max(kind_fits.size) / 2 < p.r * 1.05, (p.kind, kind_fits.size, p.r)


def seen_from_the_seat(back, dials):
    """Two screens before the pilot (+X to the left, +Z ahead), either side of what's steered with, and facing them."""
    assert len(dials) == 2
    for (m, wide, high), side in zip(dials, (1, -1)):
        x, y, z = (back @ m)[:3, 3]
        assert 0.3 < x * side < 0.5 and -0.6 < y < -0.3 and 0.7 < z < 1.2 and wide > 0.24 and high > 0.2, (x, y, z)
        assert (back @ m)[:3, 2] @ (x, y, z) < -0.8 * np.linalg.norm((x, y, z))


@pytest.mark.parametrize("style", ["league", "cut"])
def test_aboard(style):
    for kind in hulls.KINDS:
        deck = habitat.aboard(hulls.make(kind, style, 0, 0.2))
        assert deck.screens == (deepspace.CLASSES[kind]["long"] > 180)
        walkable(deck, deck.way_out)
        assert [s.what for s in deck.spots].count("helm") == 1
        helm = next(s for s in deck.spots if s.what == "helm").at  # (and the pilot's eye is over that chair)
        eye = np.linalg.inv(deck.frame) @ (*deck.eye, 1.0)
        assert np.allclose(eye[[0, 2]], (helm[0], helm[2])) and 1.2 < eye[1] - helm[1] < 1.6, kind
        seen_from_the_seat(np.linalg.inv(place(eye[:3], yaw=180)), deck.dials)


def test_a_pilots_own_screens_under_the_glass():
    for style in ("league", "grown"):
        s = hulls.make("fighter", style, 0, 0.2)
        seen_from_the_seat(np.linalg.inv(place(s.eye)), s.dials)


def test_tools_and_mistakes():
    for kind in ("pistol", "rifle", "tool", "cutter", "pad", "knife", "grenade", "medkit"):
        for style in hulls.STYLES:
            assert len(rooms.tool(kind, style)) > 20
    inn = rooms.Interior()
    a, b = inn.room("hall", 0, 0, 8, 8), inn.room("bar", 30, 0, 38, 8)
    with pytest.raises(ValueError):
        inn.door(a, b)
    for wrong in (lambda: inn.room("moat", 0, 0, 1, 1), lambda: rooms.Interior("plaid"), lambda: stations.make("kiosk"),
                  lambda: habitat.make("windmill"), lambda: rooms.tool("spoon")):
        with pytest.raises(ValueError):
            wrong()


@pytest.mark.parametrize("who", list(machines.WHO))
def test_mechs(who):
    """Every people's: whole, on the ground, no two alike in height, moving, and somebody can see out."""
    tall = {}
    for kind in machines.KINDS:
        if who == "genome" and kind in ("tank", "builder"):
            continue  # (they made none)
        m = machines.make(kind, who, 1, 0.4)
        p = m.stood()
        assert np.isfinite(p).all() and -0.05 - 0.04 * m.height < p[:, 1].min() < 0.05, (kind, who)
        assert np.allclose(m.arrays["weights"].sum(1), 1, atol=0.01)
        assert np.isfinite(m.pose(0.3, stride=1.0, twist=0.4, pitch=0.2, crouch=0.3)).all()
        assert set(mechs.spec(kind, who).mounts if kind != "colossus" else ()) <= set(m.mounts), (kind, who)
        tall[kind] = m.height
        if m.tub is not None:
            assert np.allclose((m.cab(m.pose(0)) @ np.array([*m.sat, 1.0]))[:3], m.seat(m.pose(0))[:3, 3], atol=1e-4)
    low = 200 if who != "genome" else 80  # (theirs is a medium ship's size)
    assert tall["light"] < tall["heavy"] < 30 < low < tall["colossus"]


@pytest.mark.parametrize("weapon", list(machines.MUZZLE))
def test_mech_weapons(weapon):
    s = machines.weapon(weapon, "league")
    assert len(s.arrays()["pos"]) > 50


def test_your_own_body():
    who = people.make("human", "pilot", 1, 0.3)
    for clip in ("idle", "walk"):
        pose = who.pose(clip, 0.4)
        goal = geo.place((-0.2, who.eye[1] - 0.3, 0.4))
        who.within(pose, -0.3)
        assert np.allclose(pose[people.AT["head"], :, :3], 0)  # no head
        was = pose[people.AT["foot.l"]].copy()
        who.reach(pose, "r", goal)
        assert np.allclose(who.hand(pose, "r"), goal, atol=1e-5) and np.allclose(pose[people.AT["foot.l"]], was)
        # the arm stays in one piece, each bone as long as it was
        for a, b in (("arm.r", "fore.r"), ("fore.r", "hand.r")):
            i = people.AT[a]
            end = pose[i, :, :3] @ who.joints[people.AT[b]] + pose[i, :, 3]
            assert np.allclose(end, who.joint(pose, b), atol=1e-4)
            assert np.allclose(pose[i, :, :3] @ pose[i, :, :3].T, np.eye(3), atol=1e-6)
        who.reach(pose, "l", geo.place((3.0, 1.0, 3.0)))  # (too far: as near as it gets)
        assert np.isfinite(pose).all() and np.linalg.norm(who.hand(pose, "l")[:3, 3]) < 2.2


@pytest.mark.parametrize("kind", ("human", "patched", "human*cyborg", "borg", "aumbrel"))
@pytest.mark.parametrize("detail", (1.0, 0.5, 0.2))
def test_every_face_is_whole(kind, detail, monkeypatch):
    """However rough the model: two eyes that show, a nose that stands out, nostrils, lips, brows and two ears."""
    from procibattle.hifi import faces
    made, pieces = [], []
    build = faces.build
    monkeypatch.setattr(faces, "build", lambda *a, **k: made.append(build(*a, **k)) or made[-1])
    monkeypatch.setattr(people, "_made", {})
    shapes = set()
    for seed in range(2 if detail == 1.0 else 3):
        pieces.clear()
        for name in ("eyes", "lips", "nostrils", "brows", "ears"):
            was = getattr(faces._Work, name)
            if not hasattr(was, "was"):
                def spy(self, *a, was=was, name=name, **k):
                    add = self.add
                    self.add = lambda pos, *b, **c: pieces.append((name, pos)) or add(pos, *b, **c)
                    was(self, *a, **k)
                    del self.add
                spy.was = was
                monkeypatch.setattr(faces._Work, name, spy)
        people.make(kind, "trader", seed, detail)
        w = made[-1]
        p, H = w.plan, w.head
        shapes.add(tuple(np.round((p.wide, p.tall, p.nose, p.jaw, p.lips), 4)))
        have = {name: np.concatenate([q for n, q in pieces if n == name]) for name in dict(pieces)}
        assert set(have) == {"eyes", "lips", "nostrils", "brows", "ears"}
        tip = float(w.ahead([0.0], [H.nose_low + 0.010])[0])
        beside = w.ahead([0.034, -0.034], [H.nose_low + 0.010] * 2)
        assert tip > beside.max() + 0.010, (seed, tip, beside)
        for name in ("lips", "nostrils", "brows"):  # (over the skin, not under it)
            q = have[name]
            assert (q[:, 2] >= w.ahead(q[:, 0], q[:, 1]) - 1e-6).mean() > 0.95, (seed, name)
        for m in (1, -1):  # each eye: open, and nothing over the middle of it
            e = have["eyes"][have["eyes"][:, 0] * m > 0]
            at = m * p.eye_far, faces.EYE
            assert e[:, 2].max() > w.ahead([at[0]], [at[1]])[0]
            assert (have["ears"][:, 0] * m).max() > (w.pos[:, 0] * m).max() + 0.001  # and an ear at each side
    assert len(shapes) == (2 if detail == 1.0 else 3)


@pytest.mark.parametrize("who", ["human/crew", "human/suit", "aumbrel/crew", "grown/guard", "cut/crew", "engine/crew"])
def test_hands_in_other_shapes(who):
    """The player's own hands, for virtual reality: open, round a bar, shut, or pointing."""
    kind, role = who.split("/")
    w = people.make(kind, role, 1, 0.5)
    whole = len(w.arrays["idx"])
    ends = {}
    for shape in people.SHAPES:
        got = w.handed(shape)
        assert sum(len(got[k]["idx"]) for k in got) == whole and len(got["r"]["idx"]) > 50
        for s in "lr":
            a = got[s]
            assert np.isfinite(a["pos"]).all() and np.allclose(np.linalg.norm(a["nor"], axis=1), 1, atol=1e-3)
            m = np.linalg.inv(w.grip[s])
            ends[shape, s] = (a["pos"] @ m[:3, :3].T + m[:3, 3])
    if w.fingers:
        far = {k: v[:, 2].max() for k, v in ends.items()}
        for s in "lr":
            assert far["open", s] > far["hold", s] + 0.02 and far["point", s] > far["fist", s] + 0.03
    else:
        assert np.allclose(ends["open", "r"], ends["fist", "r"])         # (claws stay as they are)
    pose = w.pose("idle", 0.0)
    goal = np.eye(4)
    goal[:3, 3] = w.joint(pose, "chest") + (-0.15, 0.0, 0.30)
    w.grasp(pose, "r", goal)
    assert np.linalg.norm(w.hand(pose, "r")[:3, 3] - goal[:3, 3]) < 0.03
    bent = []
    for straight in (0.0, 0.7):                          # with its elbow where the wrist needn't bend for it
        w.grasp(pose, "r", goal, straight)
        assert np.linalg.norm(w.hand(pose, "r")[:3, 3] - goal[:3, 3]) < 0.03
        way = w.joint(pose, "hand.r") - w.joint(pose, "fore.r")
        j = w.joints
        want = pose[w.index["hand.r"], :, :3] @ (j[w.index["hand.r"]] - j[w.index["fore.r"]])
        bent.append(float(way @ want / np.linalg.norm(way) / np.linalg.norm(want)))
    assert bent[1] > bent[0]
    with pytest.raises(ValueError, match="no shape"):
        people._curled(people.make("human", "crew", 1, 0.5), "r", np.zeros((1, 3)), np.zeros((1, 3)), "spoon")


@pytest.mark.parametrize("wear", hands.WEARS)
def test_hands_to_look_at_closely(wear):
    fingers = 3 if wear == "shell" else 4
    reach = {}
    for shape in hands.SHAPES:
        a = hands.make(shape, wear, (0.5, 0.35, 0.26), fingers, step=0.0045)
        assert 4000 < len(a["idx"]) < 16000 and np.isfinite(a["pos"]).all() and a["idx"].max() < len(a["pos"])
        assert np.allclose(np.linalg.norm(a["nor"], axis=1), 1.0, atol=1e-3)
        p, n = a["pos"][a["idx"]], a["nor"][a["idx"]].sum(1)
        out = np.einsum("ij,ij->i", np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), n) > 0
        assert out.mean() > 0.97                             # (wound the way it faces)
        assert abs(p).max() < 0.17
        reach[shape] = a["pos"][:, 2].max()
    assert reach["open"] > reach["rest"] > reach["hold"] and reach["point"] > reach["fist"] + 0.03
    if wear in ("skin", "shell"):                            # there's room for a bar in it
        a = hands.make("hold", wear, (0.5, 0.35, 0.26), fingers, step=0.0045)["pos"]
        near = np.hypot(a[:, 0], a[:, 2])[np.abs(a[:, 1]) < 0.03]
        assert 0.008 < near.min() < 0.024
    long = hands.make("open", wear, (0.5, 0.35, 0.26), fingers, step=0.0045, sleeve=(0.2, 0.2, 0.3))
    assert long["pos"][:, 2].min() < hands.make("open", wear, (0.5, 0.35, 0.26), fingers, step=0.0045)["pos"].min(0)[2]
    with pytest.raises(ValueError, match="no shape"):
        hands.make("spoon", wear)
    with pytest.raises(ValueError, match="no hand in"):
        hands.make("open", "jam")


def test_hands_like_a_first_person_model():
    from procibattle.kits import viewmodels
    seen = set()
    for skin in viewmodels.SKINS:
        for sleeve in viewmodels.SLEEVES:
            how = hands.like(skin, sleeve)
            assert how["wear"] in hands.WEARS and all(0 <= c <= 1 for c in (*how["colour"], *how["sleeve"]))
            seen.add((how["wear"], how["colour"]))
    assert len(seen) == len(viewmodels.SKINS) + 3


@pytest.mark.parametrize("who", ["human/civilian", "human/suit", "aumbrel/crew", "grown/guard", "human*cyborg/crew"])
def test_people_with_fine_hands(who):
    """They're where the plain ones are, go with the same bones, and change shape as those do."""
    kind, role = who.split("/")
    w, plain = people.make(kind, role, 1, 0.3, hands="fine"), people.make(kind, role, 1, 0.3, hands="plain")
    assert w is not plain and people.make(kind, role, 1, 0.3) is plain and set(w.palms) == {"l", "r"}
    assert people.make(kind, role, 1, 0.3, "fine") is w and not plain.palms
    ends = {}
    for shape in hands.SHAPES:
        got = w.handed(shape)
        assert len(got["body"]["idx"]) > 1000
        for s in "lr":
            a, b = got[s], plain.handed(shape)[s]
            assert len(a["idx"]) > 5000 and np.allclose(a["weights"].sum(1), 1.0, atol=1e-5)
            wrist = w.joints[people.AT["hand." + s]]
            tip = lambda q: np.linalg.norm(q["pos"] - wrist, axis=1).max()                # noqa: E731
            assert shape == "point" or abs(tip(a) - tip(b)) < 0.06, (shape, s, tip(a), tip(b))
            assert np.linalg.norm(a["pos"] - wrist, axis=1).min() < 0.045
            ends[shape, s] = a["pos"]
    assert len(w.arrays["idx"]) == len(w.handed("rest")["body"]["idx"]) + sum(
        len(w.handed("rest")[s]["idx"]) for s in "lr")
    assert np.allclose(ends["open", "l"].min(0)[1], ends["open", "r"].min(0)[1], atol=0.004)  # (one mirrors the other)
    moves(w, ("idle", "walk", "aim"))
    with pytest.raises(ValueError, match="unknown hands"):
        people.make("human", "crew", 1, 0.3, hands="jazz")


def test_what_isnt_fixed_to_a_room_is_remembered():
    """solid.loose: each thing's own corners, and where it stands, however deep it was put in."""
    from collections import Counter

    from procibattle.hifi import rooms
    from procibattle.hifi.geo import Solid, place
    cup = Solid().box((0.1, 0.1, 0.1), ("paint", (1, 0, 0)))
    table = Solid().box((1, 1, 1), ("paint", (0, 1, 0)))
    table.lay("cup", cup, place((0, 0.55, 0.2)))
    room = Solid().box((9, 1, 9), ("paint", (0, 0, 1)))
    room.merge(table, place((3, 1, 0), yaw=90))
    (kind, a, b, at), = room.loose
    assert kind == "cup" and b - a == cup.n and np.allclose(at[:3, 3], (3.2, 1.55, 0))
    back = (room.arrays()["pos"][a:b] - at[:3, 3]) @ at[:3, :3]
    assert np.allclose(back, cup.arrays()["pos"], atol=1e-5)
    assert not Solid().merge(table, np.diag([-1.0, 1, 1, 1])).loose

    inn = rooms.Interior("league", 4)
    made = [inn.room(k, 12.4 * i, 0, 12.4 * i + 12, 12) for i, k in enumerate(("bar", "guard", "shop", "workshop"))]
    for a, b in zip(made, made[1:]):
        inn.door(a, b)
    inn.build()
    p, idx = inn.solid.arrays()["pos"], inn.solid.arrays()["idx"]
    of = np.full(len(p), -1)
    for i, (kind, a, b, at) in enumerate(inn.solid.loose):
        assert kind in rooms.LOOSE and (of[a:b] == -1).all()
        of[a:b] = i
        q = (p[a:b] - at[:3, 3]) @ at[:3, :3]
        assert np.abs(q).max() < 1.4, kind
        assert abs(np.linalg.det(at[:3, :3]) - 1) < 1e-9
    assert (of[idx] == of[idx[:, :1]]).all()  # no triangle is half one thing's and half another's
    n = Counter(k for k, *_ in inn.solid.loose)
    assert {"cup", "bottle", "chair", "stool", "box", "tin", "pistol", "rifle", "tool"} <= set(n), n


def test_what_hangs_in_a_room_says_how_it_moves():
    """solid.hung: lockers, drawers and the levers for the lights."""
    from collections import Counter

    from procibattle.hifi import rooms
    inn = rooms.Interior("league", 4)
    a, b = inn.room("quarters", 0, 0, 6, 6), inn.room("workshop", 6.4, 0, 12.4, 6)
    inn.door(a, b)
    inn.build()
    got = inn.solid.arrays()
    p, idx = got["pos"], got["idx"]
    of = np.full(len(p), -1)
    n = Counter(h[0] for h in inn.solid.hung)
    assert n["lever"] == 2 and n["door"] >= 2 and n["drawer"] >= 6, n
    assert {h[7] for h in inn.solid.hung if h[0] == "lever"} == {a.name, b.name}
    for i, (kind, first, last, at, axis, (shut, wide), slide, _) in enumerate(inn.solid.hung):
        assert (of[first:last] == -1).all() and slide == (kind == "drawer")
        of[first:last] = i
        assert abs(np.linalg.det(at[:3, :3]) - 1) < 1e-9 and shut == 0.0 != wide
        if slide:                                        # out into the room, where there's floor to stand on
            out = at[:3, :3] @ np.asarray(axis, float)
            front = at[:3, 3] + out * 1.0
            assert inn.floor(front[0], front[2], 0.05) is not None, (kind, at[:3, 3])
            assert (p[first:last] + out * wide)[:, 1].min() > -0.01
    assert (of[idx] == of[idx[:, :1]]).all()             # no triangle is half one thing's and half another's
    for _, first, last, _ in inn.solid.loose:            # and what's in a drawer is a thing of its own
        assert (of[first:last] == -1).all()


def test_nothing_shows_under_a_console():
    """Whoever sits in a cockpit sees no way past it, down where their feet are: that'd be the hull from its inside."""
    way = np.radians([(y, p) for p in range(-88, -37, 4) for y in range(0, 360, 6)])
    way = np.stack([np.sin(way[:, 0]) * np.cos(way[:, 1]), np.sin(way[:, 1]), np.cos(way[:, 0]) * np.cos(way[:, 1])], 1)
    ship, mech = hulls.make("scout", "league", 0, 0.3), machines.make("light")
    for a, eye in ((ship.parts["tub"].arrays(), ship.sat), (mech.tub.arrays(), mech.sat), (controls.cabin(), (0, 0, 0))):
        t = np.asarray(a["pos"], float)[np.asarray(a["idx"]).reshape(-1, 3)] - np.asarray(eye, float)
        a, e, f = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        for d in way:                                    # (Möller and Trumbore's: a ray from the eye, every triangle)
            h, q = np.cross(d, f), np.cross(-a, e)
            k = (e * h).sum(1)
            k = np.where(abs(k) < 1e-12, np.inf, k)
            u, v, far = -(a * h).sum(1) / k, q @ d / k, (f * q).sum(1) / k
            assert ((u >= 0) & (v >= 0) & (u + v <= 1) & (far > 1e-4)).any(), np.round(d, 2)
