"""Buildings as steps: what they come to, their own programs, and what comes from others."""
import base64
import copy
import json
import math
import zlib

import numpy as np
import pytest

from procibattle import csg, joinery, made, signing
from procibattle.joinery import Building, JoineryError
from test_csg import whole

COLOURS = {"plaster": ("concrete", (0.80, 0.76, 0.66)), "oak": ("composite", (0.36, 0.22, 0.12)),
           "slate": ("concrete", (0.22, 0.25, 0.30)), "glass": ("glass", (0.45, 0.62, 0.70)),
           "lamp": ("lit", (1.0, 0.8, 0.5), 3.0)}


def cottage(roof="gable"):
    b = Building("cottage", COLOURS)
    b.floor((0, 0, 0), (6, 0.2, 5), "oak")
    b.door((1, 0.2, 2.4), (0.9, 2.05, 0.2), "oak", "oak", kind="panelled")       # (before there's a wall)
    b.walls([(-2.9, -2.4), (2.9, -2.4), (2.9, 2.4), (-2.9, 2.4)], 2.6, 0.2, "plaster", base=0.2, name="walls")
    b.window((-1.2, 1.1, 2.4), (1.2, 1.1, 0.2), "glass", "oak", kind="arched")
    b.window((2.9, 1.1, 0), (1.0, 1.0, 0.2), "glass", "oak", turn=90, kind="round", panes=(2, 2))
    b.roof((0, 2.8, 0), (6, 1.8, 5), "slate", "plaster", kind=roof)
    b.can((2, 0.2, -1.5), (0.7, 6, 0.7), "plaster", name="chimney")
    b.can((2, 3, -1.5), (0.4, 4, 0.4), how="cut", sides=12)
    b.rail((0, 0.2, 3.4), (3, 0.9, 0.08), "oak")
    b.column((-2, 0, 3.4), (0.3, 2.8, 0.3), "plaster", "slate")
    b.torus((0, 0.2, 0), (1, 0.1, 1), "lamp")
    return b


def ran(text):
    room = {"__name__": "building"}
    exec(compile(text, "building", "exec"), room)
    return room["build"]()


def test_a_house():
    b = cottage()
    things = b.things()
    for t in things:
        whole(t.shape)
    walls = [t for t in things if t.label == "walls"]
    assert len(walls) == 4
    v = sorted(t.shape.volume for t in walls)
    front = 5.8 * 2.6 * 0.2 - 0.9 * 2.05 * 0.2 - (1.2 * 0.5 + math.pi * 0.36 / 2) * 0.2
    assert min(abs(q - front) for q in v) < 0.01, v
    doors = [t for t in things if t.hinge]
    assert len(doors) == 1 and doors[0].hinge[2] == 100
    # through the door, once it's open: nothing's there
    solid = [t for t in things if not t.hinge]
    for y in (0.3, 1.0, 2.0):
        for z in np.linspace(2.0, 2.8, 9):
            assert not any(t.shape.holds((1, y, z)) for t in solid)
    assert any(t.shape.holds((-0.3, 1.0, 2.4)) for t in solid)
    lo, hi = b.bounds
    assert lo[1] == 0 and hi[1] == pytest.approx(6.2)
    far, at, way, i = b.ray((0, 1.5, 10), (0, 0, -1))
    assert b.steps[i].label == "walls" and at[2] == pytest.approx(2.5) and way == pytest.approx((0, 0, 1))
    assert b.ray((2, 20, -1.5), (0, -1, 0))[1][1] == pytest.approx(3.0)          # (down the chimney)


@pytest.mark.parametrize("kind", joinery.WINDOWS + ("arch", "opening"))
@pytest.mark.parametrize("size", [(1.3, 1.4), (1.2, 1.1), (0.6, 2.0), (2.0, 0.8)])
@pytest.mark.parametrize("first", [True, False])
def test_an_opening_goes_all_the_way(kind, size, first):
    b = Building("hole", COLOURS)
    (w, h), door = size, kind in joinery.DOORS
    if first:
        b.wall((0, 0, 0), (4, 3, 0.2), "plaster", name="wall")
    b.add("door" if door else "window", (0.3, 0.5, 0), (w, h, 0.2), "glass", "oak", kind=kind)
    if not first:
        b.wall((0, 0, 0), (4, 3, 0.2), "plaster", name="wall")
    wall = next(t.shape for t in b.things() if t.label == "wall")
    whole(wall)
    r = min(w / 2, h - 0.01)
    for u in np.linspace(-0.56, 0.56, 24):
        for v in np.linspace(-0.05, 1.05, 24):
            x, y = u * w, v * h
            if kind in ("plain", "opening"):
                off = max(abs(x) - w / 2, -y, y - h)
            elif kind == "round":
                off = (math.hypot(x / (w / 2), (y - h / 2) / (h / 2)) - 1) * min(w, h) / 2
            else:
                off = max(abs(x) - w / 2, -y) if y < h - r else (math.hypot(x / (w / 2), (y - h + r) / r) - 1) * r
            if abs(off) > 0.02:
                assert wall.holds((x + 0.3, y + 0.5, 0)) == (off > 0), (x, y)


@pytest.mark.parametrize("kind", joinery.ROOFS)
@pytest.mark.parametrize("size", [(6, 1.8, 5), (4, 2.5, 7), (5, 1.5, 5)])
def test_roofs(kind, size):
    b = Building("roof", COLOURS)
    b.roof((0, 3, 0), size, "slate", "plaster", kind=kind)
    for t in b.things():
        whole(t.shape)
    x, y, z = size
    for u, w in ((0.01, 0.02), (0.4, 0.4), (-0.45, 0.3), (0.2, -0.47)):          # (no rain gets in)
        if kind in ("dome", "cone"):
            u, w = u * 0.7, w * 0.7                      # (it's round, and so's what it's for)
        got = b.ray((u * x, 20, w * z), (0, -1, 0))
        assert got and got[1][1] > 3
    lo, hi = b.bounds
    assert hi[0] >= x / 2 and hi[1] <= 3 + y + 0.4


def lump(rows=5, sides=8, dent=0.0):
    """(points, triangles) of a ball, or of one that's pushed in at the top."""
    p, t = made.shape_ball((0.5, 0.6, 0.5), rows, sides)
    p, t = np.array(p, float), made.cut(np.array(p, float), t)
    p[p[:, 1] > 0.5, 1] -= dent
    return p, t


def test_props_are_parts():
    """What stands there loose is a part of its own in the model, and it all looks just as it did."""
    b = joinery.Building("den", {"oak": ("boards", (0.5, 0.3, 0.2))})
    b.floor((0, 0, 0), (4, 0.2, 4), "oak")
    for x in (-0.2, 0.2):
        b.box((1 + x, 0.2, 1), (0.1, 0.4, 0.4), "oak", name="stool")
    b.box((1, 0.6, 1), (0.6, 0.05, 0.5), "oak", name="stool")
    b.kit("kitbash/pipe", (-1, 0.2, 0), name="pipe")
    whole = b.made().model()
    assert "props" not in whole.meta
    for name in ("stool", "pipe"):
        b.prop(name)
    m = b.made().model()
    assert m.meta["props"] == ["prop pipe", "prop stool"] and set(m.parts) >= {"building", "prop stool"}
    assert np.allclose(m.parts["prop stool"].offset, (1, 0.425, 1))

    def corners(q):
        return np.sort(np.round(np.array([c for t in q.world_mesh().tris for c in t[:3]]), 4).view(), axis=0)
    assert np.allclose(corners(whole), corners(m), atol=2e-4)


def test_free_forms():
    b = Building("statue", COLOURS)
    b.shape("ball", *lump())
    b.shape("bowl", *lump(dent=0.9))
    b.mesh("ball", (0, 1, 0), "oak", turn=30)
    b.mesh("bowl", (3, 1, 0), "slate")
    ball, bowl = b.things()
    assert len(ball.shape.pieces) == 1 and ball.shape.volume == pytest.approx(0.45, abs=0.12)
    assert len(bowl.shape.pieces) > 20 and bowl.shape.volume < 0.15
    got = b.ray((3, 5, 0), (0, -1, 0))                   # (down into the bowl)
    assert got[1][1] == pytest.approx(0.7, abs=0.05) and got[3] == 1
    b.made().model()
    b.solid().arrays()
    b.box((0, 0, 0), 9, how="cut")                       # (what's cut is only what was built of parts)
    assert len(b.things()) == 2
    b.prop("bowl")
    c = b.copy("another")
    assert c.text() == b.text().replace("statue", "another").replace("Statue", "Another") and c.props == {"bowl"}
    c.all(c.steps[1:])
    assert len(b.steps) == 3 and c.shapes is not b.shapes
    assert np.allclose(b.points("ball"), lump()[0], atol=1e-3)
    for wrong in ("", "nonsense", b.shapes["ball"][:-9], "~~~~~"):
        with pytest.raises(JoineryError):
            b.shape("wrong", wrong)
    with pytest.raises(JoineryError):
        b.mesh("nothing of the kind", (0, 0, 0), "oak")
    d = joinery.strip(b)
    d["shapes"][0][1] = base64.b85encode(zlib.compress(b"\0" * 10**8)).decode()
    with pytest.raises(JoineryError):
        joinery.rebuild(d)


def test_every_kind_and_its_line():
    """Whatever there is can be built, written out and read back; and passed on."""
    b = Building("all of it", COLOURS)
    for n, name in enumerate(joinery.NAMES):
        at = (n * 3, 0, 0)
        if name == "slab":
            b.slab(at, [(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)], 0.3, "oak", turn=(20, 0, 5))
        elif name == "kit":
            b.kit("castle/tower", at, scale=0.2)
        elif name == "mesh":
            b.shape("rock", *lump())
            b.mesh("rock", at, "slate", scale=(1, 2, 1), name="rock")
            b.prop("rock")
        elif name == "torus":
            b.torus(at, (1, 0.2, 1.4), "oak", arc=200)
        else:
            size = (2.4, 5, 2.4) if name in joinery.hullparts.NAMES else (1, 1.2, 0.5)
            b.add(name, at, size, "oak", "slate" if name in joinery.TRIMMED else None, turn=30, name="n 1")
    for kind in joinery.DOORS:
        b.door((0, 0, 5), (0.9, 2, 0.2), "oak", kind=kind)
    for kind in joinery.WINDOWS:
        b.window((0, 1, 9), (0.9, 1, 0.2), "glass", "oak", kind=kind, panes=(3, 2))
    b.pyramid((0, 0, 0), (1, 1, 1), "oak", sides=5, scale=(2, 1, 3), how="join")
    b.ball((0, 0, 0), 1, how="cut", of="n 1")
    b.box((0, 0, 0), 1, "oak", top=(0.5, 0.5), shift=(0.1, 0), how="common")
    for t in b.things():
        if t.shape:
            whole(t.shape)
    again = ran(b.text())
    assert again.steps == b.steps and again.colours == b.colours and again.text() == b.text()
    assert max(map(len, b.text().split("\n"))) < 121
    sent = json.loads(json.dumps(joinery.strip(b)))
    theirs = joinery.rebuild(sent)
    assert theirs.steps == b.steps and theirs.colours == b.colours and theirs.text() == b.text()
    assert theirs.shapes == b.shapes and theirs.props == {"rock"}


def test_how():
    b = Building("how", COLOURS)
    b.box((0, 0, 0), (2, 1, 1), "oak")
    b.box((1, 0, 0), (2, 1, 1), "slate", how="join")
    assert len(b.things()) == 1 and b.things()[0].shape.volume == pytest.approx(3)
    b.box((0, 0.5, 0), (9, 9, 9), how="cut")
    assert b.things()[0].shape.volume == pytest.approx(1.5)
    b.undo()
    b.can((0, -1, 0), (1, 5, 1), "lamp", how="common", sides=32)
    assert b.things()[0].shape.volume == pytest.approx(math.pi / 4, abs=0.01)
    assert b.undo() and len(b.steps) == 2 and b.redo() and len(b.steps) == 3
    b.undo()
    b.put(1, b.steps[1].but(at=(5, 0, 0), how="add", scale=2))
    assert len(b.things()) == 2
    b.take(0)
    assert len(b.steps) == 1
    b.ball((40, 0, 0), 1, how="cut")                     # (of nothing)
    b.box((60, 0, 0), 1, "oak", how="join", of="nobody")
    assert len(b.things()) == 2


def test_only_what_changed_is_worked_out_again(monkeypatch):
    b = cottage()
    b.things()
    done = []
    for n in ("cut", "join", "common"):
        f = getattr(csg, n)
        monkeypatch.setattr(csg, n, lambda *a, f=f: done.append(1) or f(*a))
    i = next(k for k, s in enumerate(b.steps) if s.name == "torus")
    b.put(i, b.steps[i].but(at=(0.5, 0.2, 0)))
    b.things()
    assert not done
    i = next(k for k, s in enumerate(b.steps) if s.name == "door")
    b.put(i, b.steps[i].but(at=(1.2, 0.2, 2.4)))
    b.things()
    assert 0 < len(done) < 6


def test_broken_up_its_the_same():
    b = cottage()
    before = sum(t.shape.volume for t in b.things())
    while any(b.break_up(i) for i in range(len(b.steps)) if b.steps[i].name in joinery.PARTS and
              b.steps[i].name not in ("roof", "door")):
        pass
    assert {s.name for s in b.steps} <= {*joinery.PRIMITIVES, "roof", "door"}
    assert sum(t.shape.volume for t in b.things()) == pytest.approx(before, rel=2e-3)
    i = next(k for k, s in enumerate(b.steps) if s.name == "door")
    assert b.break_up(i) > 5 and ran(b.text()).steps == b.steps


def test_what_its_for():
    b = cottage()
    b.kit("castle/tower", (12, 0, 0), scale=(0.5, 1, 0.5))
    s, m = b.solid(), b.made()
    assert len(s) > 500 and "open" in m.motions
    for x in (s.bounds(), m.bounds()):
        assert np.allclose(x, b.bounds, atol=0.02)
    assert np.allclose(np.linalg.norm(s.arrays()["nor"], axis=1), 1, atol=1e-3)
    rest, shut = m.places(), m.places("open", 0.0)
    far = m.places("open", 9.0)
    door = next(n for n in m.parts if n.startswith("door"))
    assert np.allclose(rest[door], shut[door]) and not np.allclose(rest[door], far[door])
    assert np.allclose(rest[door][:3, 3], far[door][:3, 3])                       # (it turns on its hinge)
    m.model()
    solids = b.solids()
    assert len(b.solids(still=False)) > len(solids) > 30 and all(p.shape[1] == 3 and len(p) >= 4 for _, p in solids)


def test_walked_about_in(tmp_path):
    """As a model it has doors that open, for whoever walks through, floors to walk on and a roof nobody's put on."""
    from procibattle import assembly, made, nav, registry
    b = cottage()
    path = tmp_path / "cottage.py"
    path.write_text(b.text(), encoding="utf-8")
    try:
        a = made.register(str(path))
        assert a.made.building.steps == b.steps and a.made.mark and registry.get(a.id) is a
        m = a.build()
    finally:
        made.forget()
    doors = [t for t in b.things() if t.hinge is not None]
    assert len(m.meta["joints"]) == len(doors) > 0 and m.meta["not_floor"] == ["roof"]
    for j, t in zip(m.meta["joints"], doors):
        assert j["part"] in m.parts and j["range"][1] == pytest.approx(math.radians(t.hinge[2]))
    s = assembly.scene("lot", layout=m.meta["atlas"])
    assembly.place(s, assembly.scaled(m, 1.0), (20.0, 0.0, 5.0), math.radians(90))
    assert len(s.meta["joints"]) == len(doors)
    b.box((0, -0.2, 0), (24, 0.2, 24), list(b.colours)[0])                # (some land about it)
    way = next(q.matrix for q in b.steps if q.name == "door")
    inside, out = (tuple((way @ (0, 0, z, 1))[:3]) for z in (-1.5, 1.5))
    for x in (0.0, 0.06, 0.13, 0.19):                    # (however the walk grid lies over the doorway)
        land = Building("land", b.colours, [q for q in b.steps if q.name != "rail"]).made().model()  # (it's in the way)
        for p in land.parts.values():
            if p.parent is None:
                p.offset = (p.offset[0] + x, p.offset[1], p.offset[2] + x)
        grid = nav.from_model(land, cell=0.25, bounds=((-12, -12), (12, 12)))
        assert grid.path((inside[0] + x, inside[1], inside[2] + x), (out[0] + x, out[1], out[2] + x))
    lo = min(t.box[0][1] for t in b.things() if b.steps[t.step].name == "roof")
    assert not (grid.node_y[grid.walk] > lo + 0.5).any()


def test_what_cannot_be():
    b = Building("no", COLOURS)
    for bad in (lambda: b.box((0, 0, 0), (1, 1, 1)), lambda: b.box((0, 0, 0), (1, 1, 1), "pink"),
                lambda: b.box((0, 0), 1, "oak"), lambda: b.box((0, 0, math.nan), 1, "oak"),
                lambda: b.box((0, 0, 0), 0, "oak"), lambda: b.box((0, 0, 900), 1, "oak"),
                lambda: b.add("sphinx", (0, 0, 0), 1, "oak"), lambda: b.box((0, 0, 0), 1, "oak", sides=3),
                lambda: b.torus((0, 0, 0), 1, "oak"), lambda: b.tube((0, 0, 0), 1, "oak", thick=0.5),
                lambda: b.slab((0, 0, 0), [(0, 0), (1, 1), (1, 0), (0, 1)], 1, "oak"),
                lambda: b.kit("mine/secret", (0, 0, 0)), lambda: b.kit("../x", (0, 0, 0)),
                lambda: b.box((0, 0, 0), 1, "oak", how="melt"), lambda: b.box((0, 0, 0), 1, "oak", name="A;b"),
                lambda: b.colour("x", "cheese", (1, 1, 1)), lambda: b.door((0, 0, 0), 1, "oak", kind="trap")):
        with pytest.raises(JoineryError):
            bad()
    assert not b.steps
    b.kit("castle/no_such_thing", (0, 0, 0))
    with pytest.raises(JoineryError):
        b.things()


def test_from_others():
    """Names and numbers, each looked at; signed, so that it can't be changed on the way."""
    good, secret = cottage(), signing.new_key()
    d = json.loads(json.dumps(joinery.strip(good, "Robin", secret)))
    assert joinery.signed(d) == signing.public_key(secret).hex()
    assert joinery.rebuild(d).steps == good.steps
    worse = copy.deepcopy(d)
    worse["steps"][0][6][0][0] += 1
    with pytest.raises(JoineryError):
        joinery.signed(worse)

    def spoil(f):
        q = copy.deepcopy(d)
        f(q)
        return q
    for bad in (None, {}, [], spoil(lambda q: q.update(joinery=2)), spoil(lambda q: q.update(run="x")),
                spoil(lambda q: q.update(name='x"""\nimport os')), spoil(lambda q: q.update(by="a\nb")),
                spoil(lambda q: q.update(steps=[["box"]])), spoil(lambda q: q.update(colours=[])),
                spoil(lambda q: q["steps"][0].__setitem__(0, "text")),
                spoil(lambda q: q["steps"][0].__setitem__(1, 99)), spoil(lambda q: q["steps"][0].__setitem__(1, True)),
                spoil(lambda q: q["steps"][0].__setitem__(3, 'x"); import os')),
                spoil(lambda q: q["steps"][0][6].__setitem__(0, ["1", 0, 0])),
                spoil(lambda q: q["steps"][0][6].__setitem__(0, [[1, 0], [0, 1]])),
                spoil(lambda q: q["steps"][0][6].__setitem__(1, float("inf"))),
                spoil(lambda q: q["steps"][0][6].__setitem__(4, 7)),
                spoil(lambda q: q["steps"].extend(q["steps"][:1] * 4000)),
                spoil(lambda q: q["colours"][0].__setitem__(0, '"+x+"')),
                spoil(lambda q: q["colours"][0].__setitem__(1, 500))):
        with pytest.raises(JoineryError):
            joinery.rebuild(bad)


def test_too_much_to_cut():
    b = Building("sponge", COLOURS)
    b.ball((0, 0, 0), 4, "oak", sides=48)
    for k in range(300):
        b.torus((math.sin(k) * 1.5, k % 7 * 0.5, math.cos(k) * 1.5), (1, 0.2, 1), how="cut", sides=64)
    joinery_most, joinery.MOST_WORK = joinery.MOST_WORK, 200_000
    try:
        with pytest.raises(JoineryError, match="more to cut"):
            b.things()
    finally:
        joinery.MOST_WORK = joinery_most


def test_a_ray_goes_through_what_it_is_told_to():
    b = Building("walls", COLOURS)
    b.wall((0, 0, 0), (4, 3, 0.2), "plaster")
    b.wall((0, 0, -2), (4, 3, 0.2), "plaster")
    assert [b.ray((0, 1, 5), (0, 0, -1), but=q)[3] for q in ((), (0, ))] == [0, 1]
    assert b.ray((0, 1, 5), (0, 0, -1), but=(0, 1)) is None


def test_what_its_of_shows():
    """A building's model has its bricks and boards on it, each face cut up along the edges of their picture."""
    from procibattle import atlas, texgen
    b = Building("hut", {"brick": ("brick", (0.6, 0.3, 0.2)), "paint": ("paint", (0.6, 0.3, 0.2))})
    b.box((0, 0, 0), (5.0, 2.7, 0.2), "brick", turn=30)
    b.box((9, 0, 0), (5.0, 2.7, 0.2), "paint", turn=30)
    m = b.made()
    assert m.covered == {"brick": 2}
    size, area, tris = 0.96 * 2, {}, m.model().world_mesh().tris
    for *p, ua, ub, uc, colour in tris:
        p, q = np.array(p), np.array((ua, ub, uc))
        big = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) / 2
        area[colour] = area.get(colour, 0.0) + big
        assert (q >= 0).all() and (q <= 1).all()
        if colour == "brick":                            # (as big on it as it is, and not back to front)
            (a, c), (d, e) = q[1] - q[0], q[2] - q[0]
            assert (a * e - c * d) / 2 * size * size == pytest.approx(big, rel=1e-6, abs=1e-9)
    whole = 2 * (5 * 2.7 + 5 * 0.2 + 2.7 * 0.2)
    assert area["brick"] == pytest.approx(whole) and area["paint"] == pytest.approx(whole)
    img = texgen.atlas_image(tile=128, layout=m.layout.name)
    n = img.shape[0] // m.layout.rows
    (c, r), (d, e) = m.layout.cell("brick"), m.layout.cell("paint")
    brick, paint = img[r * n:(r + 1) * n, c * n:(c + 1) * n, :3], img[e * n:(e + 1) * n, d * n:(d + 1) * n, :3]
    assert brick.std((0, 1)).max() > 6 and paint.std((0, 1)).max() == 0
    flat = m._paint(64, "flat")
    assert len(np.unique(flat.reshape(-1, flat.shape[2]), axis=0)) <= 2 and atlas.layout(m.layout.name) is m.layout
    # a field of it hasn't got a million bits
    b = Building("field", {"brick": ("brick", (0.6, 0.3, 0.2))})
    b.box((0, 0, 0), (150.0, 0.2, 150.0), "brick")
    assert len(b.made().model().world_mesh().tris) < 6000


def test_cut_up_along_a_picture():
    from procibattle.joinery import _tiled
    rng = np.random.default_rng(4)
    for _ in range(40):
        a = np.sort(rng.random(6)) * 2 * math.pi
        p = np.stack([np.cos(a), np.sin(a), 0 * a], 1) * rng.uniform(0.2, 9.0) + rng.uniform(-9, 9, 3) * (1, 1, 0)

        def area(q):
            q = np.array(q)
            return float((q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1)).sum() / 2)
        bits = _tiled([tuple(v) for v in p], [tuple(v[:2]) for v in p], 1.5)
        assert sum(area([q for q, _ in bit]) for bit in bits) == pytest.approx(area(p))
        for bit in bits:
            uv = np.array([q for _, q in bit])
            assert (uv >= 0).all() and (uv <= 1).all()
