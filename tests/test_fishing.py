"""procibattle.fishing: the waters, what the fish do, the bite, the fight, contests, and a career."""

import json
import math
import random

import pytest

from procibattle import fishing as F
from procibattle import registry


@pytest.fixture(scope="module")
def waters():
    return {k: F.Water(k, 2) for k in F.WATERS}


def trip(water, **kw):
    kw.setdefault("legend", False)
    return F.Outing(water, **kw)


def lone(o, species="perch", weight=None, away=9.0):
    """An outing with one fish in it, `away` metres out, and the lure right by it."""
    kind = F.SPECIES[species]
    f = F.Fish(species, weight or kind.weight[0] * 2, o.at[0], o.at[2] + away, random.Random(1))
    f.y = -o.water.depth(f.x, f.z) * f.band
    o.fish = [f]
    rng = random.Random(2)
    o._spawn = lambda stock: F.Fish(species, kind.weight[0], *o.water._somewhere(rng, 0.5), rng)
    return f


def names(o):
    return [e[0] for e in o.pop_events()]


def test_the_kinds():
    for name, k in F.SPECIES.items():
        assert k.variant in registry.get(k.asset).variants and k.weight[0] < k.weight[1] and k.note
        assert set(k.likes) <= set(F.LURES) and max(k.likes.values()) == 1.0
        assert abs(k.size(k.weight[1]) - k.length) < 1e-6 and k.size(k.weight[0]) < k.length
        assert all(0 <= k.keen(h) <= 1 for h in range(25)) and max(k.keen(h) for h in range(24)) > 0.7
        assert any(name in w["stock"] for w in F.WATERS.values())
    assert F.SPECIES["catfish"].keen(23) > 2 * F.SPECIES["catfish"].keen(12)
    for kind, (_, species, weight, hours) in F.LEGENDS.items():
        assert species in F.WATERS[kind]["stock"] and weight > F.SPECIES[species].weight[1] and hours[0] < hours[1]
    for lure in F.LURES.values():
        assert lure.model is None or lure.model[1] in registry.get(lure.model[0]).variants
    assert set(F.LURE_NAMES) == set(F.LURES)


@pytest.mark.parametrize("kind", F.WATERS)
@pytest.mark.parametrize("seed", [1, 7, 40])
def test_waters(kind, seed):
    w = F.Water(kind, seed)
    assert (w.H == F.Water(kind, seed).H).all()
    assert len(w.stands) == 3 and w.H.min() < -0.55 * w.deep and w.H.min() >= -w.deep - 1e-5
    for s in w.stands:
        d = w.depth(s["x"], s["z"])
        if s["kind"] == "bank":
            assert d == 0 and s["y"] < 1.2
        elif s["kind"] == "boat":
            assert d > 0.8
        elif s["kind"] == "hole":
            assert w.depth(*s["hole"]) > 1.0
        else:                                               # a dock starts on the land and ends over water
            assert d > 0.5 and w.depth(s["x"], s["foot"]) == 0
        if s["kind"] != "hole":                             # there's water to cast into
            assert sum(w.depth(s["x"], s["z"] + r) > 0.3 for r in range(4, 16)) > 5
    assert w.weeds and all(w.depth(x, z) > 0 for x, z, _ in w.weeds + w.lilies + w.snags)
    assert w.cover(*w.weeds[0][:2]) in ("weed", "lily")
    for p in w.plants:
        assert p["variant"] in registry.get(p["asset"]).variants
        if p["variant"] in ("willow", "birch", "pine", "bush"):
            assert w.depth(p["x"], p["z"]) == 0
    for x, z in ((0.3, 0.9), (4.4, 3.1)):                   # height() is on the grid's own triangles
        i, j = int((x - w.x0) / 2), int((z - w.z0) / 2)
        near = w.H[j:j + 2, i:i + 2]
        assert near.min() - 1e-5 <= w.height(x, z) <= near.max() + 1e-5


def test_the_river_flows(waters):
    o = trip(waters["river"], lure="fly", stand=1)
    o.fish = []
    o.cast(0.5, 0.0)
    while o.state == "cast":
        o.step(1 / 30)
    x = o.x
    for _ in range(90):
        o.step(1 / 30)
    assert o.x > x + 0.4 and waters["lake"].flow(0, 0) == (0.0, 0.0)


def test_casting(waters):
    o = trip(waters["lake"], rod="lake")
    o.fish = []
    far = []
    for power, aim in ((0.2, 0.0), (0.9, 0.0), (0.6, 0.4)):
        assert o.cast(power, aim) and not o.cast(1.0) and not o.rig(rod="willow") and not o.go(1)
        want = o.landing(power, aim)
        while o.state == "cast":
            o.step(1 / 60)
        assert o.state == "water" and "splash" in names(o) and math.dist((o.x, o.z), want) < 0.6
        far.append(math.dist((o.x, o.z), (o.at[0], o.at[2])))
        o.bring_in()
        assert o.state == "ready" and "in" in names(o)
    assert far[0] < far[2] < far[1] and want[0] > o.at[0]               # more aim is toward +x
    o.go(1)                                                            # from the bank, turned along it: dry land
    o.cast(0.4, math.pi)
    while o.state == "cast":
        o.step(1 / 60)
    assert "dry" in names(o) and o.state == "ready"


def test_lures_swim_as_they_should(waters):
    def path(lure, reel, seconds=6.0, depth=2.0):
        o = trip(waters["lake"], rod="lake", lure=lure, stand=2)
        o.fish = []
        o.rig(depth=depth)
        o.cast(0.45)
        while o.state == "cast":
            o.step(1 / 30)
        start, low, high = math.dist((o.x, o.z), o.at[::2]), 0.0, -9.0
        for k in range(int(seconds * 30)):
            o.step(1 / 30, reel=reel)
            if k > 60:
                low, high = min(low, o.y), max(high, o.y)
        return start - math.dist((o.x, o.z), o.at[::2]), low, high
    moved, low, high = path("worm", 0.0)
    assert abs(moved) < 0.01 and -2.05 < low and high < -1.5
    moved, low, _ = path("spoon", 0.0)
    assert low < -4 and abs(moved) < 0.01                               # it sinks
    moved, low, _ = path("crank", 0.6)
    assert moved > 5 and -2.4 < low < -1.2                              # it dives when it's wound
    assert path("crank", 0.0)[1] > -0.2 and path("popper", 0.4)[1] > -0.1


def test_a_nibble_a_bite_and_the_strike(waters):
    for how in ("early", "right", "late"):
        o = trip(waters["pond"], lure="worm", hour=9)
        lone(o, "sunfish", 0.4)
        o.rig(depth=0.6)
        o.cast(0.35)
        f, seen = o.fish[0], []
        for _ in range(30 * 240):
            if o.state == "ready":
                o.cast(0.35)
            o.step(1 / 30)
            f.home = f.goal = (o.x, o.z)
            got = names(o)
            seen += got
            if how == "early" and "nibble" in got:
                assert not o.strike() and names(o) == ["early"] and f.state == "flee" and o.state == "water"
                break
            if how == "right" and "bite" in got:
                assert o.strike() and o.state == "fight" and f.state == "hooked"
                break
            if how == "late" and "late" in got:
                assert f.state == "flee" and seen.index("nibble") < seen.index("bite") < seen.index("late")
                break
        else:
            raise AssertionError(how)


def test_what_a_fish_likes(waters):
    o = trip(waters["lake"], lure="spoon", rod="lake", hour=7)
    f = lone(o, "pike", 5.0)
    o.x, o.z, o.y, o.state, o.moved = f.x, f.z, f.y, "water", 1.6
    right = o.appeal(f)
    o.moved = 0.0
    assert o.appeal(f) < 0.3 * right                                    # a spoon lying still is a spoon
    o.moved, o.y = 1.6, f.y - 4
    assert o.appeal(f) < 0.3 * right                                    # and it must be seen
    o.y, o.hour = f.y, 1.0
    assert o.appeal(f) < 0.4 * right
    o.hour, o.lure = 7, F.LURES["bread"]
    assert o.appeal(f) < 0.1 * right


def fight(water, species, share, rod, play, seed=0):
    lo, hi = F.SPECIES[species].weight
    o = trip(water, rod=rod, hour=7, seed=seed)
    f = lone(o, species, lo + (hi - lo) * share, 12.0)
    o.x, o.z, o.state = f.x, f.z, "water"
    o._hook(f, 0.9)
    while o.state == "fight" and o.fight_t < 200:
        o.step(1 / 20, **play(o))
        assert water.depth(f.x, f.z) > 0 or o.line < 3.2
    return o, names(o)


def careful(o):
    return dict(reel=1.0 if o.tension < 0.75 else 0.0, lean=-o.side if o.run > 0.5 else 0.0)


def test_the_fight(waters):
    lake, wound, soft, beaten = waters["lake"], 0, 0, 0
    for seed in range(6):
        o, seen = fight(lake, "pike", 0.5, "lake", careful, seed)
        beaten += "beaten" in seen
        assert o.state == "caught" and seen[-1] == "caught" and o.catch.species == "pike"
        with_lean = o.fight_t
        o, _ = fight(lake, "pike", 0.5, "lake", lambda o: dict(reel=1.0 if o.tension < 0.75 else 0.0), seed)
        soft += o.fight_t - with_lean if o.state == "caught" else 5
        o, seen = fight(lake, "pike", 0.5, "brook", lambda o: dict(reel=1.0), seed)
        wound += "snap" in seen
        o, seen = fight(lake, "perch", 0.5, "willow", lambda o: dict(reel=1.0), seed)
        assert o.state == "caught"                                      # a small one can just be wound in
        o, seen = fight(lake, "perch", 0.5, "willow", lambda o: {}, seed)
        assert o.state != "caught"                                      # but not by doing nothing
    assert wound >= 5 and soft > 10 and beaten >= 4


def test_the_right_rod(waters):
    won = [sum(fight(waters["sea"], "tuna", 0.35, rod, careful, s)[0].state == "caught" for s in range(5))
           for rod in ("willow", "deep")]
    assert won[0] == 0 and won[1] >= 4


@pytest.mark.parametrize("kind,rod", [("pond", "willow"), ("river", "brook"), ("lake", "lake"), ("ice", "lake"),
                                      ("sea", "deep")])
def test_the_computer_fishes(waters, kind, rod):
    got = 0
    for hour in (7, 19):
        o = F.Outing(waters[kind], rod, "worm", hour, seed=hour, stand=2)
        a = F.Angler(o, 0.8)
        while o.t < 150:
            o.step(1 / 20, **a.play())
            got += names(o).count("caught")
            for f in o.fish:
                assert -waters[kind].deep <= f.y < 1.6 and (f.state == "hooked" or waters[kind].depth(f.x, f.z) > 0)
    assert got >= 2
    assert len([f for f in o.fish if not f.name]) == F.WATERS[kind]["fish"]


def test_the_great_fish_keeps_its_hours(waters):
    o = F.Outing(waters["pond"], hour=17.9, pace=1 / 5)
    assert o.legend not in o.fish
    for _ in range(40):
        o.step(1 / 20)
    assert o.legend in o.fish and o.legend.name == "The Miller"


def test_a_contest():
    c = F.Contest("lake", 3, seconds=120)
    assert c.board() == F.Contest("lake", 3, seconds=120).board()
    landed = []
    while not c.over:
        landed += c.step(0.5)
    assert landed and all(s in F.WATERS["lake"]["stock"] for _, s, _ in landed) and c.prize() == (0, 0)
    fish = F.Fish("pike", 13.0, 0, 0, random.Random(1))
    for _ in range(4):
        c.add(F.Catch(fish, "lake", "spoon", 7))
    table = c.board()
    assert table[0] == ("You", 39.0, 4) and c.place() == 1 and c.prize()[0] > 0           # the best three count
    assert [r[1] for r in table] == sorted((r[1] for r in table), reverse=True)


def test_a_career():
    c = F.Career(seed=4)
    assert len(c.asked) == 3 and all(a["species"] in F.WATERS["pond"]["stock"] for a in c.asked)
    assert not c.buy("rod", "deep") and c.rod == "willow"
    c.coins = 200
    assert c.buy("rod", "brook") and c.rod == "brook" and not c.buy("rod", "brook") and c.coins == 60
    assert c.buy("lure", "corn") and c.lures["corn"] == 10
    want = c.asked[0]
    kind = F.SPECIES[want["species"]]
    big = F.Catch(F.Fish(kind.name, kind.weight[1] * 0.95, 0, 0, random.Random(1)), "pond", "corn", 9)
    assert c.note(big) == ["new"] and c.note(big) == [] and big.stars == 3
    coins = c.coins
    for k in range(want["n"]):
        paid, to, done = c.keep(big)
        assert to is want and done == (k == want["n"] - 1)
    assert c.coins == coins + want["pay"] and want not in c.asked and len(c.asked) == 3
    c.asked = []
    assert c.keep(big) == (big.value, None, False) and big.value > 5
    assert c.release(big) == big.renown > 5
    c.renown = 200
    assert c.let_in() == ["river", "lake"] and c.let_in() == []
    for _ in range(10):
        c.used("corn")
    assert "corn" not in c.lures
    c.lures = {"bread": 1}
    c.used("bread")
    assert c.lures == {"worm": 5} and c.lure == "worm"                  # never without a bait
    c.ask()
    again = F.Career.from_dict(json.loads(json.dumps(c.to_dict())))
    assert again.to_dict() == c.to_dict()
    assert {F.weather_for(4, d) for d in range(30)} == set(F.WEATHERS)


POND = {"title": "Dog Kennel Pond", "stock": {"koi": 2, "carp": 1}, "fish": 9, "weeds": [[6, 2, 3]], "lilies": [],
        "snags": [], "holes": [[-5, 4, 6]], "stands": [{"name": "The step", "kind": "bank", "at": [8, 0]},
                                                      {"name": "The plank", "kind": "dock", "at": [-4, -12]},
                                                      {"name": "The tub", "kind": "boat", "at": [2, 4]}],
        "legend": {"name": "Duchess", "species": "koi", "weight": 14.0, "hours": [5, 9]}}


def test_a_water_of_your_own():
    assert F.problems("pond", POND) == []
    w = F.Water("pond", 3, POND)
    assert (w.title, w.stock, w.weeds, w.lilies, w.holes) == ("Dog Kennel Pond", {"koi": 2, "carp": 1}, [(6, 2, 3)], [],
                                                            [(-5, 4, 6)])
    bank, dock, boat = w.stands
    assert abs(float(w.inside(bank["x"], bank["z"]))) < 1.2 and w.depth(dock["x"], dock["z"]) > 0.2
    assert abs(dock["z"] + 12) < 1.6 and (boat["x"], boat["z"]) == (2, 4)
    o = F.Outing(w, hour=6.0)
    assert len(o.fish) == 9 and {f.species for f in o.fish} <= {"koi", "carp"}
    o.step(0.1)
    assert o.legend.name == "Duchess" and o.legend in o.fish
    assert F.Outing(F.Water("pond", 3, {"legend": False})).legend is None
    ice = F.Water("ice", 2, {"stands": [{"name": "Here", "kind": "hole", "at": [3, 4]}]})
    assert ice.stands[0]["hole"] == (3, 4)
    pier = F.Water("sea", 2, {"stands": [{"name": "Pier", "kind": "dock", "at": [10, -60]}]}).stands[0]
    assert pier["kind"] == "fishing_pier" and pier["length"] >= 14


def test_a_plan_as_usual_changes_nothing():
    for kind in F.WATERS:
        a, b = F.Water(kind, 5), F.Water(kind, 5, {})
        assert (a.H == b.H).all() and a.stands == b.stands and a.plants == b.plants and a.weeds == b.weeds


def test_what_is_wrong_with_a_plan():
    for kind, plan, words in (
            ("bath", {}, "water"), ("pond", {"stock": {}}, "stock"), ("pond", {"stock": {"haddock": 1}}, "stock"),
            ("pond", {"stock": {"tuna": 1}}, "shallow for a tuna"), ("pond", {"fish": 0}, "fish"),
            ("lake", {"deep": 90}, "deep"), ("pond", {"weeds": [[90, 0, 2]]}, "weeds"),
            ("pond", {"holes": [[0, 0, 90]]}, "holes"), ("river", {"stands": []}, "places"),
            ("river", {"stands": [{"name": "A", "kind": "hole", "at": [0, 0]}]}, "A: here"),
            ("pond", {"legend": {"name": "B", "species": "carp", "weight": 0}}, "weight"),
            ("pond", {"legend": {"name": "B", "species": "carp", "weight": 9, "hours": [9, 5]}}, "hours")):
        got = F.problems(kind, plan)
        assert any(words in p for p in got), (kind, plan, got)


def test_a_contest_and_a_tally_are_kept():
    m = F.Contest("pond", 3, seconds=100, rivals=2, stock={"koi": 1})
    assert {s for got in m.rivals.values() for _, s, _ in got} <= {"koi"}
    m.step(50)
    m.mine.append(2.5)
    again = F.Contest.from_dict(json.loads(json.dumps(m.to_dict())))
    assert again.board() == m.board() and again.left == 50
    c = F.Career(4, stock=["koi"])
    assert {a["species"] for a in c.asked} == {"koi"}
    fish = F.Fish("carp", 5.0, 0, 0, random.Random(1))
    one = F.Catch(fish, "pond", "corn", 7.0)
    c.note(one)
    c.keep(one)
    c.release(one)
    assert (c.tally["fish"], c.tally["kg"], c.tally["back"]) == (1, 5.0, 1) and c.tally["coins"] == one.value
    assert F.Career.from_dict(json.loads(json.dumps(c.to_dict()))).tally == c.tally
