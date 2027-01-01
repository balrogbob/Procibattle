"""Models worked by hand: steps, clay and cubes, the program that's written, and what's sent to others."""
import copy
import json
import time

import numpy as np
import pytest

from procibattle import clay, made, signing
from procibattle.clay import ClayError, Piece, step

COLOURS = {"red": ("paint", (0.7, 0.1, 0.1)), "steel": ("metal", (0.6, 0.6, 0.65)), "glow": ("lit", (0.2, 0.9, 1), 3.0)}


def mug():
    p = Piece("mug", COLOURS, grid=0.005, block=0.01)
    b = p.part("body")
    b.can((0, 0.05, 0), (0.04, 0.045, 0.10), "red")
    b.can((0, 0.06, 0), (0.034, 0.039, 0.10), how="cut")
    b.stroke([(0.04, 0.08, 0), (0.07, 0.07, 0), (0.04, 0.03, 0)], 0.008, "steel", melt=0.01)
    return p


def closed(shapes):
    """Every edge has a triangle on either side of it."""
    q = np.concatenate([t.reshape(-1, 3) for t, _ in shapes])
    _, i = np.unique(np.round(q, 6), axis=0, return_inverse=True)
    t = i.reshape(-1, 3)
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    one, n = np.unique(e, axis=0, return_counts=True)
    back, m = np.unique(e[:, ::-1], axis=0, return_counts=True)
    return np.array_equal(one, back) and np.array_equal(n, m)


def volume(shapes):
    q = np.concatenate([t for t, _ in shapes])
    return float(np.einsum("ij,ij->i", q[:, 0], np.cross(q[:, 1], q[:, 2])).sum() / 6)


@pytest.mark.parametrize("name, args, room", [
    ("ball", ((0, 0.1, 0), 0.05), 4 / 3 * np.pi * 0.05 ** 3),
    ("box", ((0, 0.1, 0), (0.1, 0.06, 0.08)), 0.1 * 0.06 * 0.08),
    ("can", ((0, 0.1, 0), (0.05, 0.03, 0.1)), np.pi * 0.1 / 3 * (0.05 ** 2 + 0.03 ** 2 + 0.05 * 0.03)),
    ("stroke", ([(-0.05, 0.1, 0), (0.05, 0.1, 0)], 0.03), np.pi * 0.03 ** 2 * 0.1 + 4 / 3 * np.pi * 0.03 ** 3)])
def test_shapes(name, args, room):
    for how in ("add", "hard"):
        b = Piece("it", COLOURS, grid=0.004).part()
        getattr(b, name)(*args, "red", how=how)
        shapes = b.shapes()
        assert closed(shapes) and volume(shapes) == pytest.approx(room, rel=0.12 if name != "stroke" else 0.4)
        lo, hi = b.bounds()
        assert abs((lo + hi) / 2 - (0, 0.1, 0)).max() < 0.004


def test_working_it():
    p = mug()
    b = p.parts[0]
    assert volume(b.shapes()) < 0.5 * np.pi * 0.0425 ** 2 * 0.1  # it's hollow
    assert b.touch((0, 0.05, 0)) is None or b.touch((0, 0.05, 0)) > 0
    assert b.touch((0.038, 0.05, 0)) < 0
    at, out = b.ray((0, 0.05, 0.5), (0, 0, -1))
    assert at[2] == pytest.approx(0.0425, abs=0.005) and out[2] > 0.9
    assert b.ray((0, 0.5, 0.5), (0, 0, -1)) is None
    was, seen = b.bounds(), volume(b.shapes())
    b.pull((-0.043, 0.09, 0), (-0.03, 0, 0), 0.02)
    assert b.bounds()[0][0] < was[0][0] - 0.015
    b.smooth((0, 0.1, 0), 0.05, 1.0)
    assert volume(b.shapes()) != pytest.approx(seen, rel=1e-4)
    b.undo(), b.undo()
    assert volume(b.shapes()) == pytest.approx(seen) and len(b.undone) == 2
    b.redo()
    assert b.steps[-1].name == "pull" and len(b.undone) == 1
    b.ball((0.043, 0.05, 0), 0.01, "glow", how="paint")
    assert 2 in {c for _, c in b.shapes()}


def test_undone_past_what_is_kept():
    b = Piece("it", COLOURS, grid=0.01).part()
    for k in range(70):
        b.ball((0.01 * k, 0, 0), 0.03, "red")
    b.again(b.steps)
    for _ in range(69):
        b.undo()
    assert b.bounds()[1][0] == pytest.approx(0.03, abs=0.011)
    b.undo()
    assert b.undo() is None and b.bounds() is None


def test_chunks_meet():
    """What's drawn in chunks is what's made in one go."""
    b = mug().parts[0]
    b.blocks((3, 0, 3), (20, 2, 5), "steel")
    b.box((0, 0.2, 0), 0.02, "glow", how="hard")
    rows = [c for c in map(b.chunk, b.dirty) if c is not None]
    area = [np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1).sum()
            for p, _, _, t in rows]
    whole = sum(np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum()
                for q, _ in b.shapes(10 ** 9))
    assert sum(area) == pytest.approx(whole, rel=1e-3)
    for p, n, c, t in rows:
        face = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        assert (np.einsum("ij,ij->i", face, n[t].mean(1)) > -1e-9).mean() > 0.98 and c.min() >= 0 and c.max() < 3


def test_big_ones_chunk_by_chunk(monkeypatch):
    """What's done chunk by chunk is what would be done in one go."""
    way = [(0.3 * np.cos(k * 0.4), 0.02 * k, 0.3 * np.sin(k * 0.4)) for k in range(24)]
    for name, args, more in (("stroke", (way, 0.03), dict(end=0.01, melt=0.03)), ("box", ((0, 0.2, 0), 0.5), {}),
                             ("ball", ((0, 0.2, 0), (0.3, 0.2, 0.25)), dict(melt=0.02)),
                             ("can", ((0, 0.2, 0), 0.3), {})):
        seen = []
        for big in (True, False):
            b = Piece("it", COLOURS, grid=0.01).part()
            b.ball((0.3, 0.1, 0), 0.1, "steel")
            if not big:
                monkeypatch.setattr(clay.Part, "_shape_big", None)
                monkeypatch.setattr(clay.np, "prod", lambda q: 1)
            getattr(b, name)(*args, "red", **more)
            getattr(b, name)(np.array(args[0]) + 0.02, args[1], how="cut", **more)
            monkeypatch.undo()
            seen.append(b.clay.take((-50, -40, -50), (50, 70, 50)))
        assert np.abs(seen[0][0] - seen[1][0]).max() < 1e-6 and np.array_equal(seen[0][1], seen[1][1])
    b = Piece("it", COLOURS, grid=0.004).part()
    t = time.perf_counter()
    b.stroke([(-0.5, -0.5, -0.5), (0.5, 0.5, 0.5), (0.5, 0.5, -0.5)], 0.02, "red")       # (15 million places)
    assert time.perf_counter() - t < 5 and closed(b.shapes(10 ** 9))


def test_mirror():
    for name, args in (("ball", ((0.1, 0, 0), 0.03)), ("stroke", ([(0.05, 0, 0), (0.1, 0.05, 0.05)], 0.02))):
        for how in ("add", "hard"):
            b = Piece("it", COLOURS).part()
            getattr(b, name)(*args, "red", how=how, mirror=True)
            lo, hi = b.bounds()
            assert lo[0] == pytest.approx(-hi[0], abs=1e-6) and closed(b.shapes()) and volume(b.shapes()) > 0
    b = Piece("it", COLOURS).part()
    b.blocks((2, 0, 0), (3, 1, 0), "red", mirror=True)
    assert b.bounds()[0][0] == pytest.approx(-0.08) and b.bounds()[1][0] == pytest.approx(0.08)


def test_blocks_and_back():
    p = mug()
    b = p.parts[0]
    size = np.subtract(*b.bounds()[::-1])
    b.to_blocks()
    assert {s.name for s in b.steps} == {"blocks"} and {s.colour for s in b.steps} == {0, 1}
    assert abs(np.subtract(*b.bounds()[::-1]) - size).max() < 0.021
    b.blocks((0, 30, 0), None, "glow")
    b.to_clay()
    assert "blocks" not in {s.name for s in b.steps} and b.clay.chunks and not b.cubes.chunks
    assert {c for _, c in b.shapes()} == {0, 1, 2}


def test_boxes_of_cubes():
    cells = np.random.default_rng(1).integers(0, 3, (7, 6, 5)).astype(np.uint8)
    cells[1:5, 1:4] = 2
    out = np.zeros_like(cells)
    for lo, hi, c in clay.boxes(cells):
        box = out[tuple(slice(a, b + 1) for a, b in zip(lo, hi))]
        assert not box.any()
        box[:] = c + 1
    assert np.array_equal(out, cells)


def test_another_model():
    p = Piece("bench", COLOURS, block=0.03)
    one, = p.add_model(clay.kit("city/bench"))
    lo, hi = p.bounds()
    assert hi[0] - lo[0] > 1.0 and one.steps[0].name == "mesh"
    one.to_blocks()
    assert 10 < len(one.steps) < 1500 and abs(np.array(p.bounds()) - (lo, hi)).max() < 0.07
    q = Piece("bench", COLOURS, grid=0.02)
    one, = q.add_model(clay.kit("city/bench"))
    one.to_clay()
    assert abs(np.array(q.bounds()) - (lo, hi)).max() < 0.07


def test_the_program():
    p = mug()
    b = p.part("Class", at=(0, 0.2, 0), turn=(30, 0, 0))
    b.box((0, 0, 0), (0.05, 0.02, 0.03), "steel", turn=(10, 0, 5), round=0.004, how="hard", mirror=True)
    b.blocks((0, 1, 0), (2, 2, 2), "glow").blocks((4, 1, 0), colour="red").smooth((0, 0, 0), 0.02)
    b.pull((0, 0, 0), (0, 0.02, 0), 0.02)
    b.ball((0.1, 0, 0), (0.02, 0.03, 0.02), "red", melt=0.01)
    b.stroke([(k * 0.01, 0.01 * (k % 3), 0) for k in range(40)], 0.006, "red", end=0.002)
    p.add_model(clay.kit("city/bench"))
    text = p.text("Robin")
    assert max(len(r) for r in text.splitlines()) <= 120 and "by Robin" in text and "def class_(" not in text
    one, two = p.made(), made.load_text(text)
    assert list(two.parts) == ["body", "class", "bench"] and one.triangles == two.triangles
    assert np.allclose(one.bounds(), two.bounds(), atol=1e-5)


def test_a_made_one_registers(tmp_path):
    f = tmp_path / "mug.py"
    f.write_text(mug().text())
    a = made.register(str(f))
    try:
        assert a.id == "mine/mug" and a.build().triangle_count() > 100
    finally:
        made.forget()


def test_fewer_steps():
    p = mug()
    b = p.parts[0]
    b.ball((0.5, 0.5, 0.5), 0.02, "red").ball((0.5, 0.5, 0.5), 0.05, how="cut")          # come and gone
    b.ball((0.02, 0.005, 0), 0.003, "red")                                                # inside of it
    for k in range(30):
        b.blocks((k, 40, 0), None, "steel")
    was = p.made()
    n = len(b.steps)
    assert p.tidy() == 32 and len(b.steps) == n - 32
    now = p.made()
    assert np.allclose(was.bounds(), now.bounds(), atol=1e-6)
    assert sum(s.name == "blocks" for s in b.steps) == 1


def test_fewer_points():
    p = [(0, 0, 0), (0.1, 0.0001, 0), (0.2, 0, 0), (0.2, 0.1, 0), (0.2, 0.2, 0)]
    assert len(clay.fewer_points(p, 0.001)) == 3


def test_steps_are_checked():
    for name, colour, fields in (("melt", 0, {}), ("ball", 0, dict(at=(0, 0, 0))),
                                 ("ball", 0, dict(at=(0, 0), size=1)), ("ball", 0, dict(at=(0, 0, 99), size=1)),
                                 ("ball", 0, dict(at=(0, 0, float("nan")), size=1)),
                                 ("ball", 0, dict(at=(0, 0, 0), size=1, how="burn")),
                                 ("ball", 0, dict(at=(0, 0, 0), size=1, wide=2)),
                                 ("stroke", 0, dict(points=[(0, 0, 0)] * 500, radius=1, end=1))):
        with pytest.raises(ClayError):
            step(name, colour, **fields)
    b = Piece("it", COLOURS, grid=0.001).part()
    with pytest.raises(ClayError):
        b.ball((0, 0, 0), 5, "red")                      # as fine as that, it's too much
    with pytest.raises(ClayError):
        b.ball((0, 0, 0), 0.1, "blue")
    with pytest.raises(ClayError):
        b.ball((0, 0, 0), 0.1)
    assert not b.steps and b.bounds() is None
    for name in ("", "a" * 40, 'x"""', "../up", "a\nb"):
        with pytest.raises(ClayError):
            Piece(name, COLOURS)


def test_sent_to_a_friend():
    p = mug()
    p.add_model(clay.kit("city/bench"))
    p.part("cubes").blocks((0, 0, 0), (3, 3, 3), "glow")
    key = signing.new_key()
    d = json.loads(json.dumps(clay.strip(p, "Robin", key)))
    assert clay.signed(d) == signing.public_key(key).hex()
    q = clay.rebuild(d)
    assert q.text("Robin") == p.text("Robin")
    assert clay.signed(clay.strip(p)) is None
    d["parts"][0][2][0][3] += 0.001
    with pytest.raises(ClayError):
        clay.signed(d)


def _put(d, way, v):
    for k in way[:-1]:
        d = d[k]
    d[way[-1]] = v


@pytest.mark.parametrize("way, v", [
    (("clay",), 2), (("code",), "import os"), (("name",), '"""\nimport os'), (("name",), 3), (("use",), "bomb"),
    (("grid",), 1e-9), (("grid",), True), (("grid",), "1"), (("by",), 'x"""'), (("colours",), []),
    (("colours", 0, 0), 'a", __import__("os")'), (("colours", 0, 1), 99), (("colours", 0, 1), 0.5),
    (("colours", 0, 2), 7), (("colours", 1, 0), "red"), (("colours", 0, 2), float("nan")), (("parts",), {}),
    (("parts", 0, 0), "a\nb"), (("parts", 0, 1), [0] * 5), (("parts", 0, 1, 0), 1e9), (("parts", 0, 2), "x"),
    (("parts", 0, 2, 0), [0]), (("parts", 0, 2, 0, 0), 99), (("parts", 0, 2, 0, 0), -1),
    (("parts", 0, 2, 0, 0), "ball"),
    (("parts", 0, 2, 0, 1), 9), (("parts", 0, 2, 0, 1), -1), (("parts", 0, 2, 0, 3), float("inf")),
    (("parts", 0, 2, 0, 3), None), (("parts", 0, 2, 0, 3), "0"), (("parts", 0, 2, 0, 5), -1.0),
    (("parts", 0, 2, 0), [0, 0, 1.0, 2.0]), (("parts", 0, 2, 0), [7, 0, 0, 0, 0, 0, 0, 0, 1, 0, "not a mesh"]),
    (("parts", 0, 2, 0), [7, 0]), (("parts", 0, 2, 2), [3, 0, 0.1, 0.1, 0, 0, 0, 1, 2])])
def test_what_others_send_is_checked(way, v):
    d = copy.deepcopy(clay.strip(mug()))
    clay.rebuild(d)
    _put(d, way, v)
    with pytest.raises(ClayError):
        clay.rebuild(d)


def test_not_even_a_dict():
    for d in (None, [], "x", 3, {}, {"clay": 1}):
        with pytest.raises(ClayError):
            clay.rebuild(d)


def test_a_bomb_does_not_go_off():
    """Numbers that would take for ever, or a text that unpacks to a great deal, are refused soon."""
    import base64
    import zlib
    d = clay.strip(mug())
    d["grid"] = 0.005
    d["parts"][0][2] = [[1, 0, 0, 0, 0, 0.5, 0.5, 0.5, 0, 0, 0, 0, 0, 0, 0]] * 4000
    t = time.perf_counter()
    with pytest.raises(ClayError, match="long"):
        clay.rebuild(d)
    big = base64.b85encode(zlib.compress(b"\0" * 300_000_000, 9)).decode()
    d["parts"][0][2] = [[7, 0, 0, 0, 0, 0, 0, 0, 1, 0, big]]
    with pytest.raises(ClayError):
        clay.rebuild(d)
    assert time.perf_counter() - t < 60


def test_marks():
    """The first and third of the RFC's own examples."""
    for key, public, text, mark in (
            ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
             "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
             "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f05"
             "95bbe24655141438e7a100b"),
            ("c5aa8df43f9f837bedb7442f31dcb7b166d38535076f094b85ce3a2e0b4458f7",
             "fc51cd8e6218a1a38da47ed00230f0580816ed13ba3303ac5deb911548908025", "af82",
             "6291d657deec24024827e69c3abe01a30ce548a284743a445e3680d7db5ac3ac18ff9b538d16f290ae67f760984dc6594a7c15e97"
             "16ed28dc027beceea1ec40a")):
        key, public, text, mark = map(bytes.fromhex, (key, public, text, mark))
        assert signing.public_key(key) == public and signing.sign(key, text) == mark
        assert signing.verify(public, text, mark) and not signing.verify(public, text + b"x", mark)
        assert not signing.verify(public, text, mark[:-1] + b"\xff") and not signing.verify(b"\xff" * 32, text, mark)
        assert not signing.verify(b"", text, mark)


def test_only_what_changed_is_seen_anew():
    """Chunks that aren't dirty after a step look just as they would if all were made again."""
    rng = np.random.default_rng(4)
    piece = clay.Piece("Bits", {"red": ("paint", (0.8, 0.2, 0.2)), "blue": ("paint", (0.2, 0.2, 0.8))}, 0.01)
    part, seen, most = piece.part("body"), {}, 0

    def look(keys):
        for k in keys:
            m = part.chunk(k)
            if m is None:
                seen.pop(k, None)
            else:
                seen[k] = m

    def at(r=0.2):
        return tuple(rng.uniform(-r, r, 3))
    part.ball((0, 0, 0), (0.2, 0.15, 0.2), "red")
    for n in range(40):
        way = n % 8
        if way in (0, 1, 2):
            a = np.array(at())
            part.stroke([a, a + at(0.05), a + at(0.1)], 0.03, "blue", melt=0.02 * (way == 1), mirror=way == 2,
                        how=("add", "cut", "paint")[n // 8 % 3] if way == 0 else "add")
        elif way == 3:
            part.smooth(at(), 0.08)
        elif way == 4:
            part.pull(at(), at(0.1), 0.08)
        elif way == 5:
            part.blocks(tuple(rng.integers(-9, 9, 3)), None, "red")
        else:
            part.undo() if way == 6 else part.redo()
        most = max(most, len(part.dirty))
        look(part.dirty)
        part.dirty.clear()
        was, seen = seen, {}
        part.all_dirty()
        assert len(part.dirty) > 40
        look(part.dirty)
        part.dirty.clear()
        assert was.keys() == seen.keys()
        for k, m in seen.items():
            assert all(np.array_equal(a, b) for a, b in zip(m, was[k])), (n, k)
