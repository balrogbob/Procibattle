"""The hollow world: finding it, waking it, going in, building there, its lance, moving it, and the grey."""
import pytest

from procibattle import arcology, deepspace as ds, features, hollow, skirmish, strongholds, universe

SEED = 5


def put(u, system, at, place=""):
    u.you.system, u.you.place, u.you.at = system, place, at
    u.ship.system, u.ship.place, u.ship.at = system, place, at


def run(u, seconds, each=20.0):
    for _ in range(int(seconds / each)):
        u.step(each)


def at_well(u):
    w = u.well()
    put(u, w.system, ds.add(w.at, (0.0, 0.0, 5000.0)))
    return w


def woken(seed=SEED, **plan):
    u = universe.Universe(seed, plan=plan)
    at_well(u)
    u.ship.cargo = {"energy": 300.0, "circuits": 60.0}
    assert not u.may_waken() and u.waken()
    return u


def station(u, system, at=(0.0, 3.0e5, 9.0e5), kind="port", name="Halfway Down"):
    p = u._place(u.systems[system], kind, name, at, "you", -1 if not u.systems[system].bodies else 0)
    p.known = True
    u._stores(p)
    return p


def test_there_is_one_and_only_one():
    for seed in (1, 2, 3, 4, 5, 6):
        u = universe.Universe(seed)
        some = [(s.id, i) for s in u.systems for i, b in enumerate(s.bodies) if b.get("hollow")]
        assert some == [(u.hollow["system"], u.hollow["body"])]
        s, i = u.systems[some[0][0]], some[0][1]
        assert i == len(s.bodies) - 1 and s.id
        b, w = s.bodies[i], u.well()
        assert w.kind == hollow.WELL and w.body == i and not w.dock
        for o in s.bodies[:-1]:  # nothing's in its way
            assert ds.size(ds.sub(o["at"], b["at"])) > (o["true"] + b["true"]) / ds.SHRINK
        s.space().turn(1.0)


def test_the_rest_of_the_galaxy_stays_as_it_was():
    a, b = universe.Universe(3), universe.Universe(3, plan={"off": ["hollow"]})
    assert b.hollow is None
    assert [s.name for s in a.systems] == [s.name for s in b.systems]
    assert {p for p in a.places if a.places[p].kind != hollow.WELL} == set(b.places)
    assert a.ship.name == b.ship.name


def test_waking_it():
    u = universe.Universe(SEED)
    assert u.may_waken() == "Nobody of yours is at the well"
    at_well(u)
    assert u.may_waken().startswith("Short of 300 t") and not u.waken()
    u.ship.cargo = {"energy": 310.0, "circuits": 60.0}
    n = len(u.systems)
    assert u.waken() and u.ship.cargo == {"energy": 10.0}
    s = u.systems[u.within_id]
    assert len(u.systems) == n + 1 and s.inside and not s.bodies and u.hollow["state"] == "awake"
    assert u.route(0, s.id)[-1] == s.id and u.gate(s.id, u.hollow["system"]) and u.gate(u.hollow["system"], s.id)
    assert not u.waken() and u.may_waken() == "It's awake"
    run(u, 400)
    v = universe.Universe.from_dict(u.to_dict())
    assert v.within_id == s.id and v.systems[s.id].inside and v.well().kind == "gate"
    run(v, 200)
    assert not skirmish.finds(v, s.id)


def test_an_old_save_gets_one():
    d = universe.Universe(3, plan={"off": ["hollow"]}).to_dict()
    d["you"]["more"].pop("off", None)
    u = universe.Universe.from_dict(d)
    assert u.allows("hollow") and u.hollow["body"] == len(u.systems[u.hollow["system"]].bodies) - 1


def fly(sc, u, at, way, most=1500):
    sc.ship.at, sc.ship.q, sc.ship.vel = at, ds.facing(way, (0.0, 0.0, 1.0)), (0.0, 0.0, 0.0)
    was = u.you.system
    for _ in range(most):
        sc.step(0.05, thrust=(0.0, 0.0, 1.0))
        if u.you.system != was:
            return True
    return False


def test_in_and_out_and_the_ground_all_round():
    u = woken()
    sc = skirmish.Scene(u)
    sc.enter(u.hollow["system"])
    w = u.well()
    assert fly(sc, u, ds.add(w.at, (0.0, 3000.0, 0.0)), (0.0, -1.0, 0.0)) and u.you.system == u.within_id
    assert sc.space.wall == hollow.WALL
    sc.ship.at, sc.ship.q = (4.0e6, 0.0, 0.0), ds.facing((1.0, 0.0, 0.0))
    for _ in range(1500):
        sc.step(0.05, thrust=(0.0, 0.0, 1.0), stride=True)
        assert ds.size(sc.ship.at) < hollow.WALL
    assert ds.size(sc.ship.at) > hollow.WALL * 0.95 and sc.hull > 0
    g = u.gate(u.within_id, u.hollow["system"])
    assert fly(sc, u, ds.add(g.at, (0.0, -3000.0, 0.0)), (0.0, 1.0, 0.0)) and u.you.system == u.hollow["system"]
    assert sc.ship.at[1] > w.at[1] - 100


def test_a_base_on_its_ground():
    u = universe.Universe(SEED)
    at_well(u)
    u.ship.cargo = {g: float(n) for g, n in strongholds.COST.items()}
    assert u.may_raise_base(u.ship) == "Only a world of your own will have it"
    u = woken()
    assert u.may_raise_base(u.ship).startswith("Short of")
    u.ship.cargo = {g: float(n) for g, n in strongholds.COST.items()}
    p = u.raise_base(u.ship, (1.0, 0.1, 0.0))
    assert p and p.owner == "you" and p in u.on_hollow() and strongholds.is_one(p)
    u.ship.cargo = {g: float(n) for g, n in strongholds.COST.items()}
    assert u.may_raise_base(u.ship, p.way) == "Too near what's there already"


def armed(u):
    p = station(u, u.within_id)
    for g, n in hollow.LANCE.items():
        p.stock[g] = float(n + (900 if g == "energy" else 0))
    assert u.arm_lance() and not u.lance_lacks()
    run(u, ds.DAY + 40)
    assert u.hollow["lance"] == 1.0
    return p


def test_the_lance():
    u = woken(off=["grey"])
    assert "no station" in u.may_arm()
    p = armed(u)
    s = u.hollow["system"]
    a = u._new("trade", "league", ["hauler"], u.systems[s].places[0])
    what = ("ship", a.id)
    assert what in [t[0] for t in u.lance_targets()]
    p.stock["energy"] = 0.0
    assert "energy modules" in u.may_fire(what)
    p.stock["energy"] = 700.0
    like = u.you.likes["league"]
    assert u.fire(what) and a.id not in u.agents and p.stock["energy"] == 400.0 and u.you.likes["league"] < like
    assert u.may_fire(what).startswith("Cooling")
    u.hollow["ready"] = 0.0
    q = u._place(u.systems[s], "port", "Too Close", (4.0e7, 0.0, 9.0e7), "combine", 0)
    assert u.fire(("place", q.id)) and q.kind == "ruin" and u.hostile("you", "combine")
    u.hollow["ready"] = 0.0
    assert u.may_fire(("place", u.well().id)) == "It can't be pointed at that"


def test_the_lance_spares_cities_and_the_world_itself():
    u = woken(off=["grey"])
    p = armed(u)
    s = u.systems[u.hollow["system"]]
    r = lambda i, **has: u._place(s, "town", "Lower Reach", (0.0, 0.0, 9.0e6), "league", i, way=(1.0, 0.0, 0.0),
                                  has=has)
    town, city, own = r(0), r(0, city=3), r(u.hollow["body"])
    can = [t[0][1] for t in u.lance_targets()]
    assert town.id in can and city.id not in can and own.id not in can
    assert u.may_fire(("place", city.id)) == "It would take the world with it"
    p.stock["energy"] = 700.0
    assert not u.may_fire(("place", town.id)) and u.fire(("place",
                                                          town.id)) and town.kind == "razed" and town.owner == ""
    run(u, 200)
    universe.Universe.from_dict(u.to_dict())


def test_the_whole_world_goes():
    u = woken(off=["grey"])
    old = u.hollow["system"]
    g = station(u, u.within_id, kind=arcology.KIND, name="The Karyon")
    u.ship.cargo = {k: float(n) for k, n in strongholds.COST.items()}
    base = u.raise_base(u.ship, (1.0, 0.1, 0.0))
    u.you.more.setdefault("foot", {})["bed"] = [old, u.hollow["body"], 1.0, 0.0, 0.0]
    to = next(s.id for s in u.systems if s.id not in (old, u.within_id) and s.bodies)
    assert "Not while" in u.may_leap_world(g, to)
    put(u, u.within_id, (0.0, 0.0, 9.0e5))
    assert u.may_leap_world(g, to) == ""
    n, name = len(u.systems[old].bodies), u.systems[old].bodies[-1]["name"]
    u._world_leaps(to)
    s = u.systems[to]
    assert len(u.systems[old].bodies) == n - 1 and s.bodies[-1]["name"] == name and u.hollow["system"] == to
    assert base.system == to and base.body == len(s.bodies) - 1 and base.id in s.places
    assert u.you.more["foot"]["bed"][:2] == [to, base.body]
    assert u.within_id in s.gates and u.within_id not in u.systems[old].gates and u.route(0, u.within_id)
    assert u.gate(u.within_id, to).to == to
    run(u, 600)
    assert universe.Universe.from_dict(u.to_dict()).well().system == to


def test_a_genome_station_takes_it():
    u = woken(off=["grey"])
    old, to = u.hollow["system"], next(s.id for s in u.systems if s.id != u.hollow["system"] and s.bodies)
    g = station(u, u.within_id, kind=arcology.KIND, name="The Karyon")
    g.has.update(quality=1.0, modules=[["drive", 0, 0, 0, 1.0]])
    u.has_module = lambda p, kind: True  # (how one's fitted is for test_arcology)
    g.stock["energy"] = 1.0e6
    put(u, u.within_id, (0.0, 0.0, 9.0e5))
    sc = skirmish.Scene(u)
    sc.enter(u.within_id)
    assert u.may_leap(g, to) == "" and u.leap(g, to)
    b = u.systems[old].bodies[-1]
    put(u, old, ds.add(b["at"], (9.0e6, 0.0, 0.0)))
    assert "Not while" in u.may_leap_world(g, to)
    put(u, old, ds.mul(b["at"], -1.0))
    sc.enter(old, at=u.you.at)
    for _ in range(3000):
        sc.step(0.1)
        if u.hollow["system"] == to:
            break
    assert u.hollow["system"] == to
    sc.step(0.1)
    assert ("world", to) in sc.take() and len(sc.space.bodies) == 1 + len(u.systems[old].bodies)


def test_the_grey_come_and_take_it():
    u = woken(hollow={"grace": 0.1, "gap": 0.02, "building": 0.05, "spread": 0.05, "wait": 0.02})
    p = station(u, u.within_id)
    put(u, 0, u.places[u.systems[0].places[0]].at)
    run(u, 600)
    assert u.hollow["waves"] == 3 and len(u.greys()) and not u.beaten()
    assert all(u.hostile("grey", f) for f in universe.PEOPLES) and u.hostile("you", "grey")
    for _ in range(200):
        run(u, 200)
        if u.hollow["state"] == "grey":
            break
    assert u.hollow["state"] == "grey" and p.kind == "ruin"
    for _ in range(120):
        run(u, 200)
        if any(s.owner == "grey" and not s.inside for s in u.systems):
            break
    assert any(s.owner == "grey" and not s.inside for s in u.systems) and u.hollow["lance"] == 1.0
    universe.Universe.from_dict(u.to_dict())
    put(u, u.hollow["system"], u.well().at)
    for a in u.greys():
        u.lost(a, "you")
    run(u, 40, 5.0)
    assert u.hollow["state"] == "awake" and u.beaten() and not any(s.owner == "grey" for s in u.systems)


def test_beating_them():
    u = woken(hollow={"grace": 0.02, "gap": 0.01, "waves": 2})
    heard = []
    u.heard = lambda *a: heard.append(a[:2])
    p = station(u, u.within_id)
    for _ in range(80):
        run(u, 10, 5.0)
        for a in u.greys():
            u.lost(a, "you")
    assert u.beaten() and p.kind == "port" and ("beat_grey", "") in [(k, str(v) if v else "") for k, v in heard]
    run(u, 2000)
    assert not u.greys()


def test_a_ship_that_is_nowhere_yet_is_not_at_the_well():
    u = universe.Universe(SEED)
    at_well(u)
    other = u._craft("scout", "league", "Just built")
    other.system, other.place, other.at = u.you.system, "", ()
    assert u.at_the_well() == [u.ship] and u.may_waken().startswith("Short of")


def test_told_of_it_and_all_that_goes_along():
    u = universe.Universe(SEED)
    assert u.hollow_lines() == [] and not u.well().known
    told = [u.hollow_clue() for _ in range(4)]
    assert all(told[:3]) and told[3] == "" and u.hollow_lines() == told[:3] and u.well().known
    assert u.systems[u.hollow["system"]].name in told[2]
    u = woken()
    h = u.hollow
    a = [h["system"], h["body"]]
    u._strays()[0][1:3] = a  # (one of Genome Corp's ships happens to be adrift near it)
    u._strays()[1][1:3] = [h["system"], 0]
    to = next(s.id for s in u.systems if s.bodies and s.id != h["system"])
    u._world_leaps(to)
    assert u._strays()[0][1:3] == [to, h["body"]] and u._strays()[1][1:3] == [a[0], 0]
    assert len(u.strays()) == len(u._strays())
    assert u.hollow_clue() == ""


def test_left_out_and_problems():
    u = woken(off=["grey"], hollow={"grace": 0.0})
    station(u, u.within_id)
    run(u, 2000)
    assert not u.greys() and not u.hollow["waves"]
    assert "hollow" in features.FEATURES and "grey" in features.FEATURES
    assert universe.problems({"hollow": {"waves": "many"}}) and universe.problems({"hollow": {"nothing": 1}})
    assert not universe.problems({"hollow": {"waves": 2, "grace": 1.5}})


def test_on_worlds_laid_out_by_hand():
    a = dict(name="One", owner="league", stations=[dict(name="Here", kind="port", world=0)],
             worlds=[dict(kind="ocean", towns=["Quay"])])
    b = dict(name="Two", worlds=[dict(kind="barren"), dict(kind="city", name="The Shut Door", hollow=True)])
    plan = dict(systems=[a, b], links=[[0, 1]])
    assert not universe.problems(plan)
    u = universe.Universe(3, plan=plan)
    assert u.hollow["system"] == 1 and u.systems[1].bodies[u.hollow["body"]]["name"] == "The Shut Door"
    some, _ = universe.layout(u)
    assert some[1]["worlds"][1]["hollow"] is True
    assert universe.Universe(3, plan=dict(systems=[a], links=[])).hollow is None
    b["worlds"][0]["hollow"] = True
    assert "only one world can be hollow" in universe.problems(plan)


if __name__ == "__main__":
    pytest.main([__file__, "-q"])
