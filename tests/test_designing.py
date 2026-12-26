"""Ship designs, yards of your own, hulls of your own, and research."""
import json

import pytest

from procibattle import deepspace as ds, designing as D, universe as U


def rich(seed=3):
    u = U.Universe(seed)
    u.you.money = 1e9
    for s in u.systems:
        s.danger = 0
    return u


def yard(u, owner=None):
    p = next(p for p in u.places.values() if p.kind == "yard")
    if owner:
        p.owner = owner
    u.you.place, u.you.system = p.id, p.system
    u.ship.place, u.ship.system = p.id, p.system
    return p


def test_a_hull_says_all_there_is_to_say():
    usual = D.code("frigate")
    assert ds.base(usual) == "frigate" and ds.called(usual) == "Own frigate" and D.points(usual) == D.POINTS
    a, b = ds.CLASSES[usual], ds.CLASSES["frigate"]
    assert all(a[k] == pytest.approx(b[k]) for k in b if k != "size") and a["size"] == b["size"]
    assert U.SHIPS[usual] == U.SHIPS["frigate"]
    k = D.code("frigate", {"engine": 20, "hull": 0, "guns": 20, "turrets": 0, "hold": 20, "long": 20}, "Long  Night~!")
    s = ds.CLASSES[k]
    assert ds.called(k) == "Long Night" and s["fast"] > b["fast"] * 1.3 and s["hull"] < b["hull"] / 2
    assert s["long"] == pytest.approx(b["long"] * 1.25) and D.values(k)["engine"] == 20
    hold, price, guns, turrets = U.SHIPS[k]
    assert hold > U.SHIPS["frigate"][0] * 1.5 and guns > U.SHIPS["frigate"][2] and turrets < U.SHIPS["frigate"][3]
    assert k in ds.CLASSES and k in U.SHIPS and k not in list(ds.CLASSES) and ds.CLASSES.get("canoe") is None
    assert "canoe" not in U.SHIPS and "canoe~000" not in U.SHIPS and "frigate~!!" not in ds.CLASSES
    with pytest.raises(KeyError):
        ds.CLASSES["canoe"]
    with pytest.raises(ValueError):
        D.code("constructor")
    small = D.code("fighter", {"turrets": 20})
    assert U.SHIPS[small][3] == 2 and U.SHIPS["fighter"][3] == 0
    c = U.Craft(1, D.code("carrier", {"bays": 20, "racks": 0}), "league", "It", 0)
    assert c.bays == 2 * U.Craft(1, "carrier", "league", "It", 0).bays and U.Universe.missiles(c) == 0


def test_plans_are_bought_and_ships_taken_apart():
    u = rich()
    assert [d["kind"] for d in u.you.designs][:6] == list(D.FIRST)
    p = yard(u)
    u.you.likes[p.owner] = 1.0
    sale = dict(u.plans_for_sale(p))
    assert "corvette" in sale and sale["corvette"] < dict(u.for_sale(p))["corvette"]
    money = u.you.money
    assert u.buy_plans("corvette") and u.you.money < money and u.design("corvette", p.looks)
    assert not u.buy_plans("corvette") and "corvette" not in dict(u.plans_for_sale(p))
    # one that's come by
    p.owner, p.slips = "you", []
    assert not u.plans_for_sale(p) and not u.for_sale(p)
    c = U.Craft(77, "bomber", "cut", "Prize", p.system, p.id, prize=True)
    u.you.ships.append(c)
    assert u.may_take_apart(u.ship) and not u.may_take_apart(c) and u.take_apart(c)
    assert c not in u.you.ships and u.design("bomber") is None
    lore = u.you.lore
    u.step(120)
    assert u.design("bomber")["style"] == "cut" and u.you.lore > lore + 5 and not p.slips


def test_a_yard_of_your_own_builds():
    u = rich()
    p = yard(u, "you")
    p.stock.update(construction=0.0, manufacture=0.0)
    assert u.may_lay_down(p, "fighter").startswith("Short of") and u.may_lay_down(p, "cruiser")
    need = U.build_cost("fighter")
    p.stock.update({g: n + 1.0 for g, n in need.items()})
    n = len(u.you.ships)
    assert u.lay_down(p, "fighter") and p.stock["construction"] == pytest.approx(1.0)
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    for w in (u, v):
        w.step(90)
        assert len(w.you.ships) == n + 1 and w.you.ships[-1].kind == "fighter" and w.you.ships[-1].place == p.id
    p.stock.update(construction=9999.0, manufacture=9999.0)
    for _ in range(D.QUEUE):
        assert u.lay_down(p, "scout")
    assert not u.lay_down(p, "scout")


def test_a_hull_of_your_own_is_kept_built_and_flown():
    u = rich()
    kind = D.code("courier", {"engine": 14, "hold": 6, "wings": 3}, "Swallow")
    style = u.ship.style
    assert not u.unsound(kind, style) and u.keep(kind, style) and u.design(kind)
    assert u.unsound(D.code("frigate"), style) and u.unsound(kind, "nobody's")
    heavy = D.code("courier", {k: 20 for k in D.FIT})
    assert "points" in u.unsound(heavy, style) and not u.keep(heavy, style)
    p = yard(u)
    u.you.likes[p.owner] = 1.0
    p.stock.update(construction=9999.0, manufacture=9999.0)
    price = dict(u.for_sale(p))
    assert price[kind] == pytest.approx(price["courier"] * D.EXTRA, rel=0.01)
    c = u.buy_ship(kind)
    assert c.kind == kind and c.style == style and c.room > 0 and c.worth() > 0 and u.berths(c)
    assert u.fitting(c, "engine") and u.missiles(c) and u.mend(c) >= 0
    u.take(c)
    from procibattle import skirmish
    sc = skirmish.Scene(u)
    assert sc.ship.spec["fast"] == pytest.approx(ds.CLASSES["courier"]["fast"] * 1.18, rel=0.02)
    v = U.Universe.from_dict(json.loads(json.dumps(u.to_dict())))
    assert v.ship.kind == kind and v.design(kind)
    u.forget(u.design(kind))
    assert u.design(kind) is None and u.ship.kind == kind


def test_research():
    u = rich()
    c = u.ship
    fast = c.spec()["fast"]
    assert not u.begin("engine")
    u.note("scan", "x")
    assert u.you.lore == 1
    u.you.lore = 500.0
    assert u.begin("engine") and not u.begin("hull") and u.you.study
    u.step(400)
    assert u.you.tech == {"engine": 1} and not u.you.study
    u.step(1)
    assert fast * 1.03 < c.spec()["fast"] < fast * 1.05 and u.fitting(c, "engine") and not c.fit
    assert u.cost_of("engine")[0] > D.TECHS["engine"][3]
    u.you.tech["hulls"] = D.TECHS["hulls"][2]
    assert u.cost_of("hulls") is None and u.budget() == D.POINTS + 5 * D.MORE
    before = u.to_build("frigate")["construction"]
    u.you.tech["building"] = 5
    assert u.to_build("frigate")["construction"] == pytest.approx(before * 0.7, rel=0.01)
    lore = u.you.lore
    next(p for p in u.places.values() if p.dock).owner = "you"
    u.step(600)
    assert u.you.lore > lore + 0.8


def test_an_old_save_opens():
    d = U.Universe(2).to_dict()
    for k in ("designs", "lore", "tech", "study"):
        del d["you"][k]
    for p in d["places"]:
        del p["slips"]
    u = U.Universe.from_dict(json.loads(json.dumps(d)))
    assert u.design("fighter") and u.you.tech == {} and u.step(20) is None
