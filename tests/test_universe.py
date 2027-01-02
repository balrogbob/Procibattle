"""The living universe, and what happens round your ship in it."""
import json
import math

import pytest

from procibattle import deepspace as ds
from procibattle import skirmish as K
from procibattle import universe as U


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5, 6])
def test_every_universe_is_whole(seed):
    u = U.Universe(seed)
    for s in u.systems:
        assert u.route(0, s.id), s.name
        assert s.bodies and all(u.gate(s.id, g).to == g for g in s.gates)
        for g in s.gates:
            assert s.id in u.systems[g].gates
        bodies = s.space().bodies
        for a in bodies:
            assert all(ds.size(ds.sub(a.at, b.at)) > (a.small + b.small) * 1.5 for b in bodies if b is not a)
        for p in u.spots(s.id):
            if p.dock:  # clear of planets, and not in anything's air
                assert min(b.up(p.at)[1] for b in bodies) > 5e5
            if p.kind == "town":
                assert abs(bodies[p.body + 1].up(p.at)[1]) < 1.0
    home = u.system
    kinds = {p.kind for p in u.spots()}
    assert {"port", "yard", "outpost", "refinery", "town", "belt", "gate"} <= kinds and home.owner == "league"
    assert set(u.capital) == set(U.PEOPLES)
    names = [p.name for p in u.places.values() if p.kind != "gate"]
    assert len(set(names)) == len(names)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_it_lives(seed):
    u = U.Universe(seed)
    u.step(4 * 3600)
    jobs = [a.job for a in u.agents.values()]
    assert 90 < len(jobs) < 320 and {"trade", "mine", "patrol", "raid", "fleet"} <= set(jobs)
    assert any("War" in t for _, t in u.news) or u.wars or any("Peace" in t for _, t in u.news)
    for f, i in u.capital.items():
        assert u.systems[i].owner == f  # nobody's ever quite finished
    for g in U.GOODS:
        full = [p.fill(g) for p in u.places.values() if g in p.room]
        assert full and max(full) > 0.15, g
        assert all(0 <= p.stock[g] <= p.room[g] + 1e-6 for p in u.places.values() if g in p.room)


def test_saved_and_back():
    u = U.Universe(3)
    u.accept(u.board(u.places[u.you.place])[0])
    u.step(500)
    d = json.loads(json.dumps(u.to_dict()))
    v = U.Universe.from_dict(d)
    assert json.dumps(v.to_dict()) == json.dumps(d)
    v.step(500)
    assert v.time == u.time + 500 and v.ship.place == u.ship.place


def test_trade():
    u = U.Universe(2)
    p = u.places[u.you.place]
    g = max(p.stock, key=p.stock.get)
    before, money = p.price(g), u.you.money
    n = u.buy(g, 20)
    assert 0 < n <= 20 and u.you.money < money and p.price(g) > before and u.ship.cargo[g] == n
    u.sell(g, n)
    assert g not in u.ship.cargo and 0.8 * money < u.you.money < money
    assert u.buy(g, 1e9) <= u.ship.room and u.buy("nonsense", 4) == 0
    assert any(u.deal(q, 30) for q in u.markets(0))


def test_planets_dont_drag_ships_from_stations():
    for seed in range(4):
        u = U.Universe(seed)
        for s in u.systems[:6]:
            sp = s.space()
            for p in u.spots(s.id):
                if p.dock:
                    b, _, h = sp.near(p.at)
                    assert h > ds.STATIONS and b.carried(h) == 0.0 == b.carried(h * 0.95)


def test_supplies_and_factories():
    for seed in (1, 2, 3):
        u = U.Universe(seed)
        works = {p.id: [w[0] for w in p.works] for p in u.places.values() if p.kind == "factory"}
        assert works and all(1 <= len(w) <= U.MOST_LINES for w in works.values())
        made = {k for w in works.values() for k in w}
        assert made == set(U.LINES)  # everything there is comes from somewhere
        ores = {g for p in u.places.values() if p.kind == "belt" for g in p.has}
        assert set(U.RAW) <= ores
        assert set(U.GOODS) == set(U.RAW) | {k[5:] for k in made} | {"relics", "scrap"}
    takes, gives, _ = U.LINES["line_construction"]
    half, _, _ = U.LINES["line_manufacture"]
    assert all(takes[g] == 2 * half[g] for g in ("energy", *U.ORES)) and list(gives) == ["construction"]
    for k, (takes, gives, long) in U.LINES.items():  # it pays, but not too well
        worth = [sum(n * U.GOODS[g][1] for g, n in e.items()) for e in (takes, gives)]
        assert set(takes) <= {"energy", "manufacture", *U.ORES} and worth[0] < worth[1] < 1e4 and 30 < long < 200, k
    f = next(p for p in u.places.values() if p.kind == "factory")
    takes, gives, long = U.LINES["line_food"]
    after = []
    for works in ([], [["line_food", 0.0, ""]]):  # the same while, with and without its line
        f.works = works
        f.stock.update(energy=100.0, manufacture=100.0, food=0.0)
        u._make(long + 1.0)
        after.append(dict(f.stock))
    assert after[1]["food"] - after[0]["food"] == pytest.approx(gives["food"], rel=0.3)
    assert after[0]["manufacture"] - after[1]["manufacture"] == pytest.approx(takes["manufacture"], rel=0.3)
    c = u.ship
    c.hull, c.cargo = 0.2, {"construction": 1.0}
    assert u.patch(c) == 1.0 and 0.2 < c.hull < 1.0 and not c.cargo
    c.hull, c.cargo = 0.9, {"construction": 30.0}
    assert 0 < u.patch(c) < 2 and c.hull == 1.0
    assert U.build_cost("scout")["construction"] < 20 < 200 < U.build_cost("destroyer")["construction"] < 3000


def test_a_save_from_before_factories():
    u = U.Universe(4)
    d = json.loads(json.dumps(u.to_dict()))
    del d["v"]
    new = {"copper", "nickel", "rock", "energy", "manufacture", "construction"}
    gone = {p["id"] for p in d["places"] if p["kind"] == "factory"}
    d["places"] = [p for p in d["places"] if p["id"] not in gone]
    d["agents"] = [a for a in d["agents"] if not gone & {a["here"], a["to"], a["goal"]}]
    for s in d["systems"]:
        s["places"] = [i for i in s["places"] if i not in gone]
    for p in d["places"]:
        for k in ("stock", "room", "has"):
            p[k] = {g: n for g, n in p[k].items() if g not in new}
        p["wants"] = [g for g in p["wants"] if g not in new]
        p["works"] = [w for w in p["works"] if w[0] not in U.LINES]
    v = U.Universe.from_dict(d)
    assert any(p.kind == "factory" and p.stock and p.works for p in v.places.values())
    assert all("energy" in p.stock for p in v.places.values() if p.market)
    v.step(1800)
    w = U.Universe.from_dict(json.loads(json.dumps(v.to_dict())))
    assert len(w.places) == len(v.places)


def test_jobs():
    u, seen = U.Universe(5), set()
    for p in u.markets(0, 9):
        for turn in range(4):
            u.time += 600
            for j in u.board(p):
                seen.add(j["kind"])
                assert j["pay"] > 200 and j["title"] and j["text"] and j["goal"]["n"] >= 1
    assert {"deliver", "carry", "supply", "hunt", "patrol", "scan", "mark"} <= seen
    p = u.places[u.you.place]
    job = u.add_job("Say hello", "Next door.", "deliver", ("visit", "0.1", 1), 100)
    money = u.you.money
    u.docked("0.1")
    assert job not in u.you.jobs and u.you.money == money + 100
    u.docked(p.id)
    bring = u.add_job("Food", "Please.", "supply", ("bring", f"{p.id}:food", 5), 500, good="food")
    u.gain("food", 3)
    assert u.deliver(bring) == 3 and bring in u.you.jobs
    u.gain("food", 9)
    assert u.deliver(bring) == 2 and bring not in u.you.jobs and u.ship.cargo["food"] == 7
    late = u.add_job("Quick", "", "carry", ("visit", "9.9", 1), 1, until=u.time + 5)
    u.step(10)
    assert late not in u.you.jobs
    mark = dict(id="m", kind="mark", owner="league", title="", text="", pay=9.0, like=0.1, back=False, until=0.0,
                wing=["gunship"], goal=u._goal("mark", "Vorn"), **{"from": p.id})
    assert u.accept(mark) == ""
    a = u.agents[u.you.jobs[-1]["agent"]]
    assert a.name == "Vorn" and u.shot("reavers", "gunship", a)[0]["title"] == ""


def test_what_they_think_of_you():
    u = U.Universe(1)
    assert u.standing("league") == "Known" and u.hostile("you", "reavers") and not u.hostile("you", "league")
    for _ in range(12):
        u.shot("league", "corvette")
    assert u.hostile("you", "league") and not u.for_sale(u.places[u.you.place]) and u.you.likes["engine"] > -0.2


def test_ships_and_works():
    u = U.Universe(4)
    assert u.buy_ship("freighter") is None  # not with what you start with
    u.you.money = 9e6
    c, f = u.buy_ship("freighter"), u.buy_ship("fighter")
    assert u.fit(f, "guns") and f.step("guns") == 1 and u.fitting(f, "guns") > u.fitting(f, "scanner")
    assert u.order(c, "trade") and not u.order(u.ship, "trade") and u.order(f, "follow") and u.followers() == [f]
    u.step(2 * 3600)
    assert c not in u.you.ships or c.earned > 10000
    assert u.take(f) and u.ship is f and f.order != "trade"
    u.liked("league", 0.6)
    kind = u.works_for_sale(u.places[u.you.place])[0][0]
    assert u.buy_work(kind) and u.places[u.you.place].works[-1][2] == "you"
    old = u.you.ships[0]
    assert u.sell_ship(old) > 0 and old not in u.you.ships


# ---------------------------------------------------------------------------------- round your ship
def fly(sc, seconds, dt=1 / 30, **more):
    out = []
    for _ in range(int(seconds / dt)):
        sc.step(dt, **more)
        out += sc.take()
        if not sc.auto and sc.tow is None and not more:  # (a dock has the helm at the last)
            break
    return out


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_the_autopilot_goes_anywhere_and_docks(seed):
    u = U.Universe(seed)
    for s in u.systems:  # (it finds the way; it doesn't fight)
        s.danger = 0.0
    u.agents = {k: a for k, a in u.agents.items() if a.job != "raid"}
    sc = K.Scene(u)
    assert sc.docked == u.you.place
    for q in [p for p in u.spots(0) if p.dock][1:3]:
        sc.leave()
        assert not sc.docked and not u.you.place
        sc.auto = ("dock", q.id)
        fly(sc, 600)
        assert sc.docked == q.id == u.you.place and sc.hull == 1.0
    q = next(p for g in u.system.gates for p in u.spots(g) if p.dock)
    sc.leave()
    sc.auto = ("dock", q.id)
    got = fly(sc, 1500)
    assert ("jump", q.system) in got and u.you.place == q.id and u.you.system == q.system


def test_told_to_go_through_a_gate_it_stops_there():
    """And doesn't turn about, and go back through the one it came out of."""
    u = U.Universe(1)
    for s in u.systems:
        s.danger = 0.0
    u.agents = {k: a for k, a in u.agents.items() if a.job != "raid"}
    sc = K.Scene(u)
    sc.leave()
    g = next(p for p in u.spots(0) if p.kind == "gate")
    sc.auto = ("go", g.id, True)
    got = fly(sc, 1500)
    assert ("jump", g.to) in got and u.you.system == g.to and sc.auto is None
    fly(sc, 60)
    assert u.you.system == g.to


def open_space(u):
    sc = K.Scene(u)
    sc.leave()
    sc.ship.at = ds.add(sc.ship.at, (0.0, 9e6, 0.0))
    sc.ship.sense()
    sc.movers.clear()
    return sc


def fight(sc, seconds=150):
    out = []
    for _ in range(int(seconds * 30)):
        t = sc.movers.get(sc.target) or sc.movers.get(sc.closest() or -1)
        if t is None:
            break
        sc.target = t.id
        p, s = sc.lead(t, 1900.0), sc.ship
        d = ds.size(p)
        sway = math.sin(sc.u.time * 1.1) * 0.5
        sc.step(1 / 30, thrust=(sway, 0.3, 1.0 if d > 900 else 0.5), turn=sc.pilot.aim(p), boost=d > 5000,
                fire=ds.dot(ds.unit(p), s.ahead) > 0.99 and d < 2600, missile=d < 4000)
        out += sc.take()
        if any(e[0] in ("died", "bailed") for e in out):
            break
    return out


def test_a_fight_is_won_and_lost():
    u = U.Universe(2)
    u.ship.kind = "fighter"
    sc = open_space(u)
    sc.ambush(["interceptor"])
    money = u.you.money
    got = [e[0] for e in fight(sc)]
    assert "boom" in got and "died" not in got and u.you.money > money
    sc.ambush(["frigate", "frigate", "gunship"], far=3000.0)
    got = [e[0] for e in fight(sc)]
    assert "bailed" in got and sc.suited
    for _ in range(65 * 10):  # (they have to be waited out)
        sc.step(0.1)
    assert (sc.docked or sc.pickup()) and u.you.place and sc.hull > 0.5


def test_death_takes_the_ship():
    u = U.Universe(3, plan={"ships": ["fighter", "courier"], "money": 10000})
    first, second = u.you.ships
    first.cargo = {"food": 3.0}
    sc = K.Scene(u)
    sc.leave()
    second.place, second.system = next((p.id, p.system) for p in u.places.values() if p.dock and p.system != 0
                                       and not u.hostile("you", p.owner))
    sc.hurt_you(1e9)
    assert sc.suited and sc.pickup()
    assert u.you.ships == [second] and u.ship is second and u.you.place == second.place and u.you.money < 10000
    assert sc.docked == second.place and sc.ship.kind == "courier"
    sc.leave()
    sc.hurt_you(1e9)  # and there's none left
    assert sc.suited and sc.pickup()
    lent = u.ship
    assert u.you.ships == [lent] and lent.kind == "scout" and lent.lent and lent.guns == (0, 0) and not lent.missiles
    assert lent.worth() == 0 and u.mend(lent) == 0
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert v.ship.lent
    u.you.money, u.you.place = 1e6, next(p.id for p in u.places.values() if p.kind == "port" and p.owner == "league")
    lent.place = u.you.place
    assert u.take(u.buy_ship("shuttle")) and u.sell_ship(lent) == 0 and lent in u.you.ships
    sc = K.Scene(u)
    u.take(lent)
    sc.new_ship()
    sc.leave()
    sc.step(0.05, fire=True, missile=True)
    assert not sc.shots


def test_shooting_friends():
    sc = open_space(U.Universe(1))
    m = sc._mover("freighter", "league", sc.space.move(sc.ship.at, (0, 0, 600)), None, "Patience")
    friend = sc._mover("corvette", "league", sc.space.move(sc.ship.at, (400, 0, 600)), None, "Watch")
    before = sc.u.you.likes["league"]
    sc.hurt(m, 10)
    assert not friend.angry and sc.u.you.likes["league"] < before
    sc.u.time += 9
    sc.hurt(m, 10)
    assert friend.angry
    fly(sc, 2, thrust=(0, 0, 0.3))
    assert friend.mode == "fight" and friend.quarry == 0


def test_your_own_ships_come_along_and_fight():
    u = U.Universe(3)
    u.you.money = 1e7
    for _ in range(3):
        u.order(u.buy_ship("fighter"), "follow")
    sc = open_space(u)
    sc._follow()
    wing = [m for m in sc.movers.values() if m.craft]
    assert len(wing) == 3
    fly(sc, 8, thrust=(0, 0, 1))
    assert all(ds.size(sc.rel(m.ship.at)) < 1500 for m in wing)
    foe = sc.ambush(["interceptor"], far=3000.0)[0]
    fly(sc, 90, thrust=(0, 0, 0.1))
    assert foe.id not in sc.movers


def test_mining_and_cargo_adrift():
    u = U.Universe(4)
    sc = K.Scene(u)
    sc.leave()
    belt = next(p for p in u.spots(None, "belt") if p.body < 0)
    sc.ship.at = ds.add(belt.at, (0.0, 0.0, 15000.0))
    fly(sc, 1, thrust=(0, 0, 0.01))
    assert len(sc.rocks) > 20 and {r.good for r in sc.rocks} <= set(U.GOODS)
    r = max(sc.rocks, key=lambda r: r.size)
    sc.ship.at = sc.space.move(r.at, (0.0, 0.0, -r.size * 0.5 - 300))
    sc.ship.q, sc.ship.vel = ds.facing((0.0, 0.0, 1.0)), K.ZERO
    got = fly(sc, 20, beam=True)
    assert u.ship.cargo.get(r.good, 0) > 1 and any(e[0] == "mined" for e in got)
    sc.drop(sc.space.move(sc.ship.at, (0, 200, 0)), (0, 0, 0), "relics", 2)
    got = fly(sc, 12, thrust=(0, 0, 0.001))
    assert any(e[0] == "got" and e[1] == "relics" for e in got) and not sc.pods


def test_what_there_is_to_find():
    u = U.Universe(4)
    sc = K.Scene(u)
    sc.leave()
    assert 4 <= len(sc.finds) <= 7 and [f.at for f in K.finds(u, 0)] == [f.at for f in sc.finds]
    f = sc.finds[0]
    sc.ship.at = ds.add(f.at, (0.0, 0.0, 700.0))
    got = fly(sc, 2, scan=True, thrust=(0, 0, 0.001))
    assert any(e[0] == "found" for e in got) and f.done and f.key in u.you.found
    assert next(x for x in K.finds(u, 0) if x.key == f.key).done


def test_a_battle_is_quick_enough_to_draw():
    import time
    u = U.Universe(4)
    sc = open_space(u)
    u.wars.append("engine|league")
    at = sc.ship.at
    for i, k in enumerate(["cruiser", "destroyer", "carrier"] + ["fighter"] * 10):
        sc._mover(k, "engine", ds.add(at, (i * 300 - 2000, 0, 5000)), (0, 0, -1), "E")
        sc._mover(k, "league", ds.add(at, (i * 300 - 2000, 0, -3000)), (0, 0, 1), "L")
    t = time.perf_counter()
    fly(sc, 30, thrust=(0, 0, 0.001))
    assert (time.perf_counter() - t) / 900 < 0.02 and sum(m.name in "EL" for m in sc.movers.values()) < 26


def test_stations_are_the_shape_they_look():
    stations = pytest.importorskip("procibattle.hifi.stations")
    for kind in K.PORTS:
        s, (long, bay) = stations.make(kind, "league", 1, 0.2), K.PORTS[kind]
        assert s.long == long and s.bay == bay
        assert abs(s.bays[0].mouth[2] - K.SHAPES[kind]["mouth"]) < 0.01
        assert abs(s.bays[0].pads[0][1] - K.SHAPES[kind]["pads"][0][3]) < 0.01


SMALL = [dict(name="Tallow", at=[0, 0], owner="league", worlds=[dict(name="Wick", kind="tundra", moons=["ice"],
                                                                     towns=["Snuffer", ""])], stations=[], belts=[]),
         dict(name="Farthing", at=[1, 0], owner="cut", star="orange", danger=0.7,
              worlds=[dict(kind="gas_giant"), dict(name="Ha", kind="crystal")],
              stations=[dict(name="The Till", kind="yard", world=1)], belts=["silica"])]


def test_a_universe_to_a_plan():
    plan = dict(systems=SMALL, links=[[0, 1]], money=250, ships=["scout", "miner"], ship="Bent Penny", fit={"hold": 2},
                cargo={"food": 3}, pack={"ore": 4}, likes={"cut": -0.6}, wars=[["league", "cut"]], politics=False)
    assert U.problems(plan) == []
    u = U.Universe(3, plan=plan)
    a, b = u.systems
    assert [a.name, b.name, b.star, b.danger] == ["Tallow", "Farthing", "orange", 0.7]
    assert a.gates == [1] and b.gates == [0] and [x["name"] for x in a.bodies] == ["Wick", "Wick a"]
    here = u.places[u.you.place]
    assert here.kind == "town" and here.name == "Snuffer" and here.body == 0      # (no station to begin at)
    assert [p.name for p in u.spots(1) if p.dock] == ["The Till"] and u.spots(1)[0].body == 1
    assert u.you.money == 250 and [c.kind for c in u.you.ships] == ["scout", "miner"] and u.ship.name == "Bent Penny"
    assert u.ship.cargo == {"food": 3.0} and u.ship.step("hold") == 2 and u.you.pack == {"ore": 4}
    assert u.hostile("you", "cut") and u.at_war("league", "cut")
    for _ in range(60):
        u.step(60.0)
    assert u.wars == ["cut|league"]                                               # (nobody's to make peace)
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    v.step(600.0)
    assert v.politics is False and v.wars == u.wars


def test_one_world_is_enough():
    plan = dict(systems=[dict(name="Lone", worlds=[dict(kind="jungle", towns=["Only"])], stations=[], belts=[])])
    assert U.problems(plan) == []
    u = U.Universe(8, plan=plan)
    for _ in range(40):
        u.step(120.0)
        u.board(u.places[u.you.place])
    assert len(u.places) == 1 and u.systems[0].space().near((0.0, 0.0, 0.0))


def test_a_plan_of_a_universe_as_it_is():
    u = U.Universe(5)
    systems, links = U.layout(u)
    plan = dict(systems=systems, links=links)
    assert U.problems(plan) == []
    v = U.Universe(5, plan=json.loads(json.dumps(plan)))
    assert [s.name for s in v.systems] == [s.name for s in u.systems]
    assert [s.gates for s in v.systems] == [sorted(s.gates) for s in u.systems]
    assert [[b["kind"] for b in s.bodies] for s in v.systems] == [[b["kind"] for b in s.bodies] for s in u.systems]
    names = [{p.name for p in w.places.values() if p.dock} for w in (u, v)]
    assert names[0] == names[1] and v.capital == u.capital


@pytest.mark.parametrize("change, words", [
    (dict(ships=[]), "need a ship"), (dict(ships=["raft"]), "a ship should be"), (dict(fit={"hold": 9}), "hold should"),
    (dict(cargo={"ore": 900}), "room for the cargo"), (dict(wars=[["cut", "cut"]]), "between two"),
    (dict(likes={"nobody": 1}), "a people"), (dict(systems=[]), "1 to 40"),
    (dict(links=[]), "no gates lead to Farthing"),
    (dict(links=[[0, 5]]), "isn't there"), (dict(systems=[dict(SMALL[0], worlds=[])], links=[]), "1 to 7 worlds"),
    (dict(systems=[dict(SMALL[0], worlds=[dict(kind="ice")])], links=[]), "nowhere to begin"),
    (dict(systems=[dict(SMALL[0], worlds=[dict(kind="gas_giant", towns=["x"])])], links=[]), "on a giant"),
    (dict(systems=[dict(SMALL[0], stations=[dict(world=4)])], links=[]), "goes round a world")])
def test_what_is_wrong_with_a_plan(change, words):
    got = U.problems({**dict(systems=SMALL, links=[[0, 1]]), **change})
    assert any(words in q for q in got), got


def test_peoples_by_other_names():
    try:
        U.adjust({"league": {"name": "The Tin League", "warlike": 0.1, "style": "cut"}})
        f = U.FACTIONS["league"]
        assert f["name"] == "The Tin League" and f["warlike"] == 0.1 and f["style"] == "league"
    finally:
        U.adjust()
    assert U.FACTIONS["league"]["name"] == "Halden League"


def test_a_galaxy_of_one_system_goes_on():
    """With no gates, no belts and hardly a harbour there's nowhere for a raid to lurk but the towns."""
    for seed in range(12):
        lone = dict(U.SYSTEM, name="Alone", owner=["", "league", "engine"][seed % 3], danger=1.0, belts=[],
                    worlds=[dict(U.WORLD, towns=["Here", "There"][:1 + seed % 2])], stations=[])
        u = U.Universe(seed, plan={"systems": [lone], "ships": ["fighter"], "danger": 3.0})
        town = next(p for p in u.places.values() if p.kind == "town")
        for k in range(900):
            u.step(4.0)
            if k % 150 == 0:
                for j in list(u.board(town))[:3]:
                    u.accept(j)
                while u.you.jobs:
                    u.drop(u.you.jobs[0], "Lost")
        assert u.time > 3600 and u.system.name == "Alone"
