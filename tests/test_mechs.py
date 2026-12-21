"""The mech kits: power armour, combat mechs and titans, on the shared
mechframe rig and the hangar atlas."""

import math

import numpy as np
import pytest

from procibattle import atlas, hangartex, mechframe, registry, texgen
from procibattle.mesh import Mesh

WALKERS = {"armour/suit": (1.8, 2.8), "mech/walker": (6.0, 16.0), "titan/colossus": (45.0, 260.0)}
PROPS = ["armour/weapon", "armour/dock", "mech/weapon", "mech/gantry", "titan/wreck"]


def _cases(aids):
    return [(aid, v) for aid in aids for v in registry.get(aid).variants]


def _world(m):
    return Mesh().merge(m.world_mesh())


def _low(m):
    return min(p[1] for t in m.world_mesh().tris for p in t[:3])


def test_hangar_atlas_paints_every_slot():
    lay = atlas.layout("hangar")
    tiles = texgen.layout_tiles("hangar", tile=32)
    for name in lay.slots:
        assert name in tiles
        img = np.asarray(tiles[name], dtype=float)
        assert img.shape[:2] == (32, 32)
        assert img.std() > 0.5 or name in lay.unlit, name  # not a flat fill
    for name in hangartex.PAINTERS:
        assert name in lay.slots


@pytest.mark.parametrize("aid,variant", _cases(list(WALKERS) + PROPS))
def test_builds_on_the_hangar_atlas(aid, variant):
    m = registry.build(aid, variant, 1)
    assert m.meta["atlas"] == "hangar"
    # titans let the retile pass add up to their own budget (titans.RETILE_BUDGET) to the 20,000
    assert 50 < m.triangle_count() < 20000 + m.meta.get("retile_budget", 0)
    slots = set(atlas.layout("hangar").slots)
    mats = {t[6] for p in m.parts.values() for t in p.mesh.tris}
    assert mats <= slots, mats - slots
    if aid != "titan/wreck":  # wrecks are sunk into the ground on purpose
        assert abs(_low(m)) < 0.05 * max(1.0, m.meta.get("height", 1.0)) + 0.05


@pytest.mark.parametrize("aid,variant", _cases(WALKERS))
def test_walkers_stand_their_height_with_feet_down(aid, variant):
    lo, hi = WALKERS[aid]
    m = registry.build(aid, variant, 1)
    h = m.meta["height"]
    assert lo <= h <= hi, (variant, h)
    top = max(p[1] for t in m.world_mesh().tris for p in t[:3])
    assert top == pytest.approx(h, rel=0.01)
    assert abs(_low(m)) < 0.03 * h, _low(m)  # feet (or treads) on the ground, not floating or sunk
    rig = m.meta["rig"]
    assert rig["kind"] in ("biped", "multi", "tracked")
    for leg in rig["legs"]:
        assert leg["thigh"] in m.parts and leg["shin"] in m.parts


@pytest.mark.parametrize("aid,variant", _cases(WALKERS))
def test_walk_clip_keeps_a_foot_down(aid, variant):
    clips = registry.get(aid).clips(variant, 1)
    assert {"idle", "walk", "fire", "die"} <= set(clips)
    walk = clips["walk"]
    assert walk["loop"] and walk["rigid"] and walk["speed"] > 0
    h = walk["models"][0].meta["height"]
    for f in walk["models"]:
        assert abs(_low(f)) < 0.06 * h  # never floating, never sunk
    die = clips["die"]["models"]
    assert not clips["die"]["loop"]
    top0 = max(p[1] for t in die[0].world_mesh().tris for p in t[:3])
    top1 = max(p[1] for t in die[-1].world_mesh().tris for p in t[:3])
    assert top1 < top0  # it falls


def test_biped_ik_reaches_its_target():
    m = registry.build("armour/suit", "trooper", 0)
    rig = m.meta["rig"]
    for target in ((0.1, 0.25, 0.3), (0.1, 0.0, -0.2)):
        mechframe.pose(m, feet=[target, None])
        leg = rig["legs"][0]
        w = m.world_matrix(leg["foot"])
        ankle = (w[0][3], w[1][3], w[2][3])
        assert ankle[1] == pytest.approx(target[1] + leg["foot_h"], abs=0.02)
        assert ankle[2] == pytest.approx(target[2], abs=0.02)
        # the foot stays level
        assert abs(w[1][2]) < 1e-6 and abs(w[2][1]) < 1e-6
    mechframe.rest(m)


def test_multi_leg_ik_reaches_its_target():
    m = registry.build("mech/walker", "spider", 0)
    rig = m.meta["rig"]
    assert len(rig["legs"]) == 6
    leg = rig["legs"][0]
    tibia = m.world_matrix(leg["shin"])
    tip = [tibia[i][0] * 0 + tibia[i][1] * 0 + tibia[i][2] * leg["l2"] + tibia[i][3] for i in range(3)]
    assert tip[0] == pytest.approx(leg["rest"][0], abs=0.05 * leg["l2"])
    assert tip[1] == pytest.approx(0.0, abs=0.05 * leg["l2"])
    assert tip[2] == pytest.approx(leg["rest"][1], abs=0.05 * leg["l2"])


def test_sockets():
    suit = registry.build("armour/suit", "trooper", 0)
    assert "muzzle_r" in suit.meta["sockets"] and "grip_l" in suit.meta["sockets"]
    assert "pilot" in registry.build("armour/suit", "exo_frame", 0).meta["sockets"]
    for v in registry.get("mech/walker").variants:
        assert "cockpit" in registry.build("mech/walker", v, 0).meta["sockets"], v
    for v in registry.get("titan/colossus").variants:
        s = registry.build("titan/colossus", v, 0).meta["sockets"]
        if v != "drake":
            assert "bridge" in s, v
        if v != "paladin":  # a sword and a shield
            assert any(k.startswith("muzzle") for k in s), v
    for v in ("autocannon", "rail_rifle"):
        assert "muzzle" in registry.build("armour/weapon", v, 0).meta["sockets"]


def test_scheme_repaints():
    a = registry.build("armour/suit", "trooper", 0, scheme="red")
    b = registry.build("armour/suit", "trooper", 0)
    mats_a = {t[6] for p in a.parts.values() for t in p.mesh.tris}
    mats_b = {t[6] for p in b.parts.values() for t in p.mesh.tris}
    assert "mech_red" in mats_a and "mech_red" not in mats_b and "mech_olive" in mats_b


def test_same_seed_same_model():
    for aid, v in (("titan/colossus", "bastion"), ("mech/walker", "crab"), ("titan/wreck", "arm")):
        a, b = registry.build(aid, v, 3), registry.build(aid, v, 3)
        assert a.triangle_count() == b.triangle_count()
        assert a.world_mesh().bounds() == b.world_mesh().bounds()


def test_jets_boost():
    assert "boost" in registry.get("armour/suit").clips("scout", 0)
    assert "boost" not in registry.get("armour/suit").clips("trooper", 0)
    boost = registry.get("armour/suit").clips("scout", 0)["boost"]["models"]
    assert max(_low(f) for f in boost) > 0.5  # it leaves the ground


def test_titans_are_slow_and_tall():
    bastion = registry.build("titan/colossus", "bastion", 0)
    suit = registry.build("armour/suit", "trooper", 0)
    assert bastion.meta["height"] > 100 * suit.meta["height"]
    assert bastion.meta["rig"]["cycle"] > 3 * suit.meta["rig"]["cycle"]
    assert math.isfinite(bastion.meta["rig"]["stride"])


# --------------------------------------------------------------------------- inside a titan

DECKS = registry.get("walkable/titan").variants if registry.get("walkable/titan") else []


@pytest.mark.parametrize("deck", ["bridge", "mess_hall", "head", "engineering", "weapons_control", "war_room"])
def test_decks_asked_for_exist(deck):
    assert deck in DECKS


@pytest.mark.parametrize("deck", DECKS)
def test_deck_walks_from_lift_to_room(deck):
    from procibattle import levelpack
    m = registry.build("walkable/titan", deck, 0)
    data, g = levelpack.pack(m, encounters=False)
    reg = g.regions()
    sp = m.meta["spots"]

    def region(s):
        n = g.nearest(s[0], s[1], s[2], radius=1.5)
        assert n is not None, s
        return int(reg[n])
    lift = region(sp["lift"][0])
    assert region(sp["car"][0]) == lift            # into the lift car
    for c in sp.get("crew", []):                   # and to every crew post
        assert region(c) == lift
    d = m.meta["titan_deck"]
    assert region([0.0, 0.0, d["size"][1] / 2 - 2.0]) == lift or deck != "bridge"
    assert d["deck"] == deck and d["decks"] == DECKS and d["name"]
    assert data["lights"], "the deck is lit"


def test_bridge_has_the_chair():
    m = registry.build("walkable/titan", "bridge", 0, titan="bastion")
    sp = m.meta["spots"]
    (cx, cy, cz, cyaw), = sp["chair"]
    (sx, _, sz, _), = sp["stand"]
    assert cy > 0.3 and abs(cyaw) < 1e-6          # on the dais, facing the bow
    assert 2.0 < math.hypot(sx - cx, sz - cz) < 4.0
    assert sp["start"] == sp["stand"]
    assert "glass" in {t[6] for t in m.parts["body"].mesh.tris}   # the window
    assert registry.build("titan/chair", "command", 0).world_mesh().tris


def test_decks_follow_the_titan():
    small = registry.build("walkable/titan", "mess_hall", 0, titan="paladin").meta["titan_deck"]["size"]
    big = registry.build("walkable/titan", "mess_hall", 0, titan="ark").meta["titan_deck"]["size"]
    assert big[0] > small[0] and big[1] > small[1]
    assert registry.build("titan/colossus", "warden", 0).meta["decks"] == "walkable/titan"


def test_decks_do_not_zfight():
    from procibattle import audit
    for deck in DECKS:
        assert audit.check(registry.build("walkable/titan", deck, 0))["zpairs"] == 0, deck
