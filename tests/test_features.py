"""What a game may leave out (procibattle.features), and that it's then nowhere to be met."""
import pytest

from procibattle import barrage, features, mechs, outland, skirmish, workships
from procibattle.universe import SHIPS, Universe, layout, problems

ALL = list(features.FEATURES)


@pytest.fixture(scope="module")
def bare():
    u = Universe(3, 12, plan={"off": ALL, "money": 10**9, "likes": {f: 0.9 for f in ("league", "combine", "cut")}})
    for _ in range(400):
        u.step(20.0)
    return u


def test_everything_is_there_unless_it_is_left_out():
    u = Universe(3, 8)
    assert all(u.allows(k) for k in ALL) and "off" not in u.you.more and u.cities()
    with pytest.raises(KeyError):
        u.allows("citys")
    assert not problems({"off": ALL}) and "citys" in problems({"off": ["citys"]})[0]
    assert problems({"off": "cities"})


def test_nothing_left_out_is_sold_or_met(bare):
    u = bare
    assert not u.cities() and u.vault_at() is None and not u.strays() and u.marauder_at() is None
    big = {"colossus", "bearer", "marauder", workships.POCKET} | {k for w in workships.WORKS.values() for k in w}
    big -= {"miner", "freighter", "hauler", "courier"}
    for p in u.places.values():
        sold = {k for k, _ in u.for_sale(p)}
        assert not sold & big and not any("!" in k for k in sold), (p.name, sold & big)
        assert not u.mechs_for_sale(p) and not u.mercenaries(p) and not u.raceways(p) and not u.surgeon(p)
        assert not u.sells_drones(p) and not u.plans_for_sale(p)
        for group in u.sells(p):
            assert not {w[0] for w, *_ in u.shelves(group, p)} & {"armour", "drone", "mech"}
    for a in u.agents.values():
        assert a.job not in ("police", "salvage", "trial", "roam")
        assert not set(a.wing) & big, (a.job, a.wing)
    u.crime("league")
    assert not u.wanted("league")


def test_how_much_cybernetics_there_is():
    u = Universe(3, 6, plan={"cyber": {"robots": 0.0, "trade": False}})
    s = u.you.more["cyber"]
    assert s["robots"] == 0.0 and s["trade"] is False and s["on"] is True
    bad = problems({"cyber": {"robots": 40, "wolves": 1, "trade": 3}})
    assert len(bad) == 3, bad


def test_whoever_listens_hears_what_is_done():
    u, heard = Universe(3, 6), []
    u.heard = lambda *a: heard.append(a)
    u.note("tame", "x")
    u.crime("league")
    assert heard == [("tame", "x", 1), ("crime", "league", 1)]
    assert Universe.from_dict(u.to_dict()).heard is None


def test_asking_for_it_says_so(bare):
    u = bare
    assert u.no_room(0, "outpost") == features.SAYS["building"] and u.no_room(0, "satellite") == features.SAYS[
        "outworks"]
    assert u.may_declare() == features.SAYS["realm"] and not u.begin("hulls")
    sc = skirmish.Scene(u, 1)
    sc.leave()
    m = sc._mover("frigate", "reavers", sc.space.move(sc.ship.at, (0, 0, 900.0)), (0, 0, 1.0), "Prey", mode="park")
    assert sc.boardable(m) is None and barrage.over(sc, 0) == []


def test_on_the_ground():
    u = Universe(3, 6, plan={"off": ["caves", "craters", "taming", "bases", "armour", "mechs"], "money": 10**7})
    town = next(p for p in u.places.values() if p.kind == "town" and p.system == 0)
    land = outland.Outland(u, town.body, at=town)
    d = land.put_flat(town.way, 900.0, 0.0)
    assert not land.caves_near(d) and not land.crater(d, 8.0, 2.0) and land.pit(d) == ""
    assert not land.buy_armour() and isinstance(land.found(), str)
    assert not any(m.kind == "mech" for m in land.mobs.values())
    assert mechs.KINDS and not any(s.kind == "front" for s in land.sites_near(d, 3))


def test_turning_it_on_and_off_later():
    u = Universe(5, 8)
    p = next(p for p in u.places.values() if u.raceways(p))
    u.turn("racing", False)
    assert not u.raceways(p) and not u.allows("racing")
    v = Universe.from_dict(u.to_dict())
    assert not v.allows("racing") and not v.raceways(v.places[p.id])
    v.turn("racing")
    assert v.raceways(v.places[p.id]) and "off" not in v.you.more
    v.turn("cities", False)
    again = Universe.from_dict(v.to_dict())
    assert again.cities()  # (what's been built stays)


def test_a_city_in_a_galaxy_by_hand():
    u = Universe(5, 8)
    systems, links = layout(u)
    assert sum(w["city"] is not None for s in systems for w in s["worlds"]) == len(u.cities())
    v = Universe(5, plan={"systems": systems, "links": links})
    assert sorted(p.name for p in v.cities()) == sorted(p.name for p in u.cities())
    bad = problems({"systems": systems, "links": links, "off": ["cities"]})
    assert any("cyber city" in w for w in bad)


def test_racing_and_finds_are_noted():
    u = Universe(5, 8)
    p = next(p for p in u.places.values() if u.raceways(p))
    j = u.add_job("Win", "", "tale", ("won_race", "0", 1), 100)
    u.race_done(u.raceways(p)[0], 0, 1, 60.0)
    assert u.you.tally["race"] == 1 and j not in u.you.jobs
    kind = u.strays()[0][0]
    j = u.add_job("Find", "", "tale", ("genome", "ship", 1), 100)
    u.claim(kind, "aumbrel")
    assert j not in u.you.jobs
    assert SHIPS
