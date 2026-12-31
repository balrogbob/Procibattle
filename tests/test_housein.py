"""Other programs' buildings, taken apart into steps to build on."""
import math
import os

import numpy as np
import pytest

from procibattle import csg, housein, joinery, made, modelin
from test_convert import Glb
from test_joinery import ran

STONE = {"plain": ("concrete", (0.5, 0.5, 0.5))}


def moved(shape, at=(0, 0, 0), turn=(0, 0, 0)):
    """(points, triangles) of one of made's shapes, somewhere."""
    p = np.array(shape[0], float)
    return p @ made.turned(turn).T + at, made.cut(p, shape[1])


def box(size, at, turn=(0, 0, 0)):
    """On its foot."""
    return moved(made.shape_box(size), np.array(at) + (0, size[1] / 2, 0), turn)


def both(*shapes):
    p, t, n = [], [], 0
    for q, s in shapes:
        p.append(q)
        t.append(np.asarray(s) + n)
        n += len(q)
    return np.concatenate(p), np.concatenate(t)


def built(b):
    """(points, triangles) of a joinery Building, all of it one skin."""
    p, t = [], []
    for thing in b.things():
        for f in thing.shape.faces:
            t += [(len(p), len(p) + k, len(p) + k + 1) for k in range(1, len(f.points) - 1)]
            p += f.points
    return np.array(p), np.array(t)


def wall_with_holes():
    b = joinery.Building("wall", STONE)
    b.wall((0, 0.2, 3), (8, 2.8, 0.2), "plain")
    b.box((-1, 0.2, 3), (1, 2.1, 1), how="cut")
    b.box((2, 1.1, 3), (1.5, 1.2, 1), how="cut")
    return built(b)


CHAIR = both(box((0.45, 0.05, 0.45), (0, 0.45, 0)), box((0.45, 0.5, 0.05), (0, 0.5, -0.2)),
             *(box((0.05, 0.45, 0.05), (x, 0, z)) for x in (-0.2, 0.2) for z in (-0.2, 0.2)))
POT = moved(made.shape_lathe([(0, 0), (0.1, 0), (0.16, 0.12), (0.1, 0.2), (0.12, 0.24), (0.08, 0.2), (0.13, 0.12),
                              (0, 0.02)], 14))


def chair(x, z, turn=0):
    return CHAIR[0] @ made.turned((turn, 0, 0)).T + (x, 0.2, z), CHAIR[1]


def villa():
    """[(name, material, points, triangles)]"""
    roof = moved(made.shape_prism([(0, -3.4), (1.8, 0), (0, 3.4), (0, 3.6), (2, 0), (0, -3.6)], 8.6), (0, 3, 0),
                 (0, 0, 90))
    return [
        ("Floor", "Oak_Planks", *box((8, 0.2, 6), (0, 0, 0))),
        ("Wall_Front", "Bricks", *wall_with_holes()),
        ("Wall_Back", "Bricks", *box((8, 2.8, 0.2), (0, 0.2, -3))),
        ("Wall.001", "Bricks", *box((0.2, 2.8, 5.8), (-3.9, 0.2, 0))),
        ("Wall.002", "Bricks", *box((0.2, 2.8, 5.8), (3.9, 0.2, 0))),
        ("Roof", "Slate", *roof),
        ("FrontDoor", "Green paint", *box((0.98, 2.08, 0.06), (-1, 0.2, 3))),
        ("Door_Handle", "Brass", *box((0.12, 0.03, 0.05), (-0.65, 1.2, 3.05))),
        ("Window glass", "Glass", *box((1.5, 1.2, 0.02), (2, 1.1, 3))),
        ("Table", "Oak_Planks", *both(box((1.4, 0.05, 0.8), (0, 0.9, 0)),
                                      *(box((0.06, 0.7, 0.06), (x, 0.2, z)) for x in (-0.6, 0.6)
                                        for z in (-0.3, 0.3)))),
        ("Chair", "Pine", *chair(0, 0.8, 180)), ("Chair.001", "Pine", *chair(0, -0.8)),
        ("Chair.002", "Pine", *chair(1.2, 0.1, -80)),
        ("Pot", "Copper", POT[0] + (0.2, 0.95, 0), POT[1]),
        ("Picture", "Red", *box((0.8, 0.6, 0.04), (0, 1.4, -2.88))),
        ("Mailbox", "Red", *both(box((0.1, 1.1, 0.1), (-3, 0, 6)), box((0.3, 0.25, 0.45), (-3, 1.1, 6)))),
        ("Cube.014", "Red", *box((0.5, 0.5, 0.5), (3, 0.2, -2)))]


def write_obj(path, rows, scale=1.0, up="y"):
    out, n = ["mtllib house.mtl"], 1
    for name, mat, p, t in rows:
        p = np.asarray(p) / scale
        if up == "z":
            p = np.column_stack([p[:, 0], -p[:, 2], p[:, 1]])
        out += [f"o {name}", f"usemtl {mat.replace(' ', '_')}"] + ["v %.6f %.6f %.6f" % tuple(q) for q in p]
        out += ["f " + " ".join(str(int(v) + n) for v in f) for f in t]
        n += len(p)
    path.write_text("\n".join(out))
    mats = {"Bricks": (0.6, 0.3, 0.2), "Oak_Planks": (0.5, 0.3, 0.2), "Pine": (0.7, 0.5, 0.3), "Slate": (0.3, 0.3, 0.4),
            "Green_paint": (0.1, 0.4, 0.2), "Brass": (0.8, 0.6, 0.2), "Copper": (0.8, 0.4, 0.2), "Red": (0.7, 0.1, 0.1)}
    text = "".join(f"newmtl {k}\nKd {r} {g} {b}\n" for k, (r, g, b) in mats.items())
    (path.parent / "house.mtl").write_text(text + "newmtl Glass\nKd 0.6 0.7 0.8\nd 0.3\n")
    return str(path)


def count(b):
    out = {}
    for s in b.steps:
        out[s.name] = out.get(s.name, 0) + 1
    return out


def solid_at(b, p):
    return any(t.shape is not None and t.shape.holds(p) for t in b.things())


@pytest.mark.parametrize("scale, up", [(1.0, "y"), (0.01, "z"), (0.0254, "y")])
def test_a_villa(tmp_path, scale, up):
    pack = housein.read(write_obj(tmp_path / "My Villa.obj", villa(), scale, up))
    assert pack.name == "my villa" and pack.up == up and pack.scale == pytest.approx(scale)
    b = pack.shell
    kinds = count(b)
    assert kinds["wall"] == 5 and kinds["floor"] == 1 and kinds["door"] == 1 and "mesh" not in kinds, kinds
    assert kinds["box"] == 2 and all(s.how == "cut" and s.of for s in b.steps if s.name == "box")
    assert kinds["slab"] == 1                            # (the roof)
    assert {c[0] for c in b.colours.values()} >= {"brick", "boards", "shingles", "glass"}
    # it's as big as it was, and one can go through its door, once that's open, and look out of its window
    lo, hi = b.bounds
    assert hi[1] == pytest.approx(5.0, abs=0.02) and hi[0] == pytest.approx(4.3, abs=0.02)
    assert solid_at(b, (0.5, 1, 3)) and solid_at(b, (-1, 1, 3)) and solid_at(b, (0, 0.1, 0))
    assert not solid_at(b, (0, 1.5, 0))
    seen = b.steps[b.ray((2, 1.7, 0), (0, 0, 1))[3]]
    assert list(b.colours.values())[seen.colour][0] == "glass"
    assert any(t.hinge for t in b.things()) and len(pack.notes) == 1 and "handles" in pack.notes[0]
    # what stands in it
    by = {}
    for q in pack.props:
        by.setdefault(q.name, []).append(q)
    assert {k: len(v) for k, v in by.items()} == {"table": 1, "chair": 3, "pot": 1, "picture": 1, "mailbox": 1,
                                                    "thing": 1}
    assert [q.inside for q in by["chair"] + by["mailbox"]] == [True] * 3 + [False]
    assert not by["picture"][0].loose and by["chair"][0].loose and by["pot"][0].loose and by["table"][0].loose
    assert count(by["pot"][0].building) == {"mesh": 1} and count(by["chair"][0].building) == {"box": 6}
    assert by["chair"][0].building is by["chair"][2].building
    lo, hi = by["table"][0].building.bounds
    assert np.allclose(lo, (-0.7, 0, -0.4), atol=0.02) and np.allclose(hi, (0.7, 0.75, 0.4), atol=0.02)
    # all of it, in its place; written out and read again; and sent to somebody
    whole = pack.whole()
    for q in villa()[9:]:
        if q[0] != "Pot":
            assert solid_at(whole, q[2][-8:].mean(0)), q[0]
    assert whole.props == {"table", "chair", "chair 2", "chair 3", "pot", "mailbox", "thing"}
    for one in (whole, by["pot"][0].building):
        again = ran(one.text())
        assert again.steps == one.steps and again.shapes == one.shapes and again.props == one.props
        assert joinery.rebuild(joinery.strip(one)).text() == one.text()
        assert max(map(len, one.text().split("\n"))) < 121
    assert "indoors: " in str(pack) and "mailbox" in str(pack)


def test_nothing_but_names(tmp_path):
    """An .obj whose .mtl is missing: its materials' names say what it's of."""
    path = write_obj(tmp_path / "villa.obj", villa())
    os.remove(tmp_path / "house.mtl")
    looks = housein.read(path).shell.colours
    assert {c[0] for c in looks.values()} >= {"brick", "boards", "shingles", "glass", "paint"}, looks
    paint = next(c[1] for c in looks.values() if c[0] == "paint")
    brick = next(c[1] for c in looks.values() if c[0] == "brick")
    assert paint[1] > paint[0] and brick[0] > brick[1] * 1.5


def test_all_of_a_piece(tmp_path):
    """A house that's one mesh: straight walls come apart into boxes."""
    b = joinery.Building("house", STONE)
    b.box((0, 0, 0), (8, 3, 6), "plain")
    for x in (-2, 2):
        b.box((x, 0.2, 0), (3.6, 2.6, 5.6), how="cut")
    b.box((0, 0.2, 1), (1, 2, 1), how="cut")
    b.box((2, 0.2, 3), (1, 2, 1), how="cut")
    b.box((-2, 1, 3), (1.4, 1, 1), how="cut")
    p, t = built(b)
    for turn in (0, 30):
        q = p @ made.turned((turn, 0, 0)).T
        pack = housein.read(write_obj(tmp_path / "one.obj", [("Mesh_0", "Bricks", q, t)]))
        assert not pack.props and set(count(pack.shell)) <= {"box", "wall", "floor"} and len(pack.shell.steps) < 30
        assert sum(t.shape.volume for t in pack.shell.things()) == pytest.approx(
            sum(t.shape.volume for t in b.things()), rel=1e-3)
        got = pack.shell.ray(made.turned((turn, 0, 0)) @ (2, 1.5, 0), made.turned((turn, 0, 0)) @ (0, 0, 1))
        assert got is None or got[0] > 3                 # (out through the door)


def test_single_sheets(tmp_path):
    """A room that's only its inside, with a hole for a window; and a round thing that stays as it is."""
    p = np.array([(x, y, z) for y in (0, 3) for x, z in ((-3, -2), (3, -2), (3, 2), (-3, 2))] +
                 [(-1, 1, -2), (1, 1, -2), (1, 2, -2), (-1, 2, -2)], float)
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
             (0, 1, 9, 8), (1, 5, 10, 9), (5, 4, 11, 10), (4, 0, 8, 11)]
    t = [f[::1] for q in quads for f in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]
    t = np.array(t)[:, ::-1]                             # (seen from inside)
    for flip in (1, -1):
        pack = housein.read(write_obj(tmp_path / "room.obj", [("Room", "Plaster", p, t[:, ::flip])]))
        kinds = count(pack.shell)
        assert kinds == {"wall": 4, "floor": 2, "box": 1}, kinds
        assert pack.shell.ray((0, 1.5, 0), (0, 0, -1)) is None
        assert pack.shell.ray((2, 1.5, 0), (0, 0, -1))[0] == pytest.approx(2, abs=0.03)
    bowl = moved(made.shape_ball((2, 1, 2), 9, 14))
    bowl[0][:, 1] += 0.3 * np.sin(5 * bowl[0][:, 0])
    pack = housein.read(write_obj(tmp_path / "dome.obj", [("Dome", "Plaster", *bowl)]))
    assert count(pack.shell) == {"mesh": 1}
    a, c = pack.shell.bounds, (bowl[0].min(0), bowl[0].max(0))
    assert np.allclose(a[1] - a[0], c[1] - c[0], atol=0.01)


def test_a_glb_with_a_tree_of_nodes(tmp_path):
    """A chair of five nodes under one name is one thing; a house of walls under "House" isn't."""
    g = Glb()
    pine, brick = g.material("Pine wood", (0.5, 0.3, 0.1, 1)), g.material("Material.003", (0.6, 0.2, 0.1, 1))

    def one(size, mat):
        return g.mesh(g.prim(made.shape_box(size), mat))
    root = g.node("Scene")
    house = g.node("House", None, root, rotation=[0, math.sin(0.3), 0, math.cos(0.3)])
    g.node("Cube", one((6, 0.2, 5), pine), house, translation=[0, 0.1, 0])
    for n, (x, z, turn) in enumerate(((0, 2.4, 0), (0, -2.4, 0), (2.9, 0, 90))):
        g.node(f"Cube.{n:03}", one((6 if not turn else 4.6, 2.6, 0.2), brick), house, translation=[x, 1.5, z],
               rotation=[0, math.sin(math.radians(turn / 2)), 0, math.cos(math.radians(turn / 2))])
    top = g.node("Stool", None, house, translation=[1, 0.2, 0.5])
    g.node("Seat", one((0.4, 0.05, 0.4), pine), top, translation=[0, 0.5, 0])
    for x in (-0.15, 0.15):
        for z in (-0.15, 0.15):
            g.node("Cylinder", g.mesh(g.prim(made.shape_lathe([(0.02, -0.25), (0.02, 0.25)], 10), pine)), top,
                   translation=[x, 0.25, z])
    pack = housein.read(g.save(tmp_path / "House_LOD0.glb"))
    assert pack.name == "house" and count(pack.shell) == {"floor": 1, "wall": 3}
    assert [q.name for q in pack.props] == ["stool"] and count(pack.props[0].building) == {"box": 1, "can": 4}
    assert pack.shell.steps[1]["turn"][0] % 90 == pytest.approx(math.degrees(0.6), abs=0.01)
    assert pack.props[0].loose and len(pack.shell.colours) == 2


def test_what_cant_be_one(tmp_path):
    empty = tmp_path / "empty.obj"
    empty.write_text("o Nothing\nv 0 0 0\n")
    with pytest.raises(modelin.ModelError):
        housein.read(str(empty))
    with pytest.raises(modelin.ModelError):
        housein.read(write_obj(tmp_path / "far.obj", [("Wall", "Bricks", *box((900, 3, 1), (0, 0, 0)))]), unit="metres")


def test_putting_one_into_another():
    a = joinery.Building("a", STONE)
    a.box((0, 0, 0), 1, "plain", name="chair")
    b = joinery.Building("b", {"plain": ("boards", (0.1, 0.2, 0.3)), "grey": ("concrete", (0.5, 0.5, 0.5))})
    b.box((0, 0, 0), (1, 1, 1), "plain")
    b.box((0, 0.5, 0), (0.5, 1, 0.5), how="cut")
    b.shape("lump", *POT)
    b.mesh("lump", (1, 0, 0), "grey", turn=20)
    assert housein.add(a, b, (5, 0, 0), 90, "chair") == "chair 2" and a.props == {"chair 2"}
    assert list(a.colours) == ["plain", "plain 2"] and a.steps[3].colour == 0 and list(a.shapes) == ["lump"]
    assert a.steps[3]["at"] == pytest.approx((5, 0, -1)) and a.steps[3]["turn"][0] == pytest.approx(110)
    assert sum(t.shape.volume for t in a.things()[:2]) == pytest.approx(2 - 0.125)
    housein.add(a, b, (9, 0, 0), 0, "chair")
    assert list(a.shapes) == ["lump"] and "chair 3" in a.props and csg.EPS
    a.undo()
    assert len(a.steps) == 4


def test_the_command(tmp_path, capsys):
    from procibattle.__main__ import main
    main(["housein", write_obj(tmp_path / "villa.obj", villa()), "-o", str(tmp_path / "out")])
    assert "indoors" in capsys.readouterr().out
    assert sorted(q.name for q in (tmp_path / "out" / "props").iterdir()) == [
        "chair.py", "mailbox.py", "picture.py", "pot.py", "table.py", "thing.py"]
    assert len(ran((tmp_path / "out" / "whole.py").read_text()).steps) > 30
