import numpy as np
import pytest

from procibattle import puzzles as Z


@pytest.mark.parametrize("seed", [0, 1, 2])
def test_sudoku_unique(seed):
    p = Z.sudoku(seed, clues=30)
    assert 26 <= p.clues <= 40
    assert len(Z._solve_sudoku(p.grid, 3)) == 1
    s = p.solution
    for i in range(9):
        assert sorted(s[i]) == list(range(1, 10))
        assert sorted(s[r][i] for r in range(9)) == list(range(1, 10))
        assert sorted(s[(i // 3) * 3 + k // 3][(i % 3) * 3 + k % 3] for k in range(9)) == list(range(1, 10))
    for r in range(9):
        for c in range(9):
            assert p.grid[r][c] in (0, s[r][c])
    assert p.solved(s) and not p.solved(p.grid)
    bad = [row[:] for row in p.grid]
    r, c = next((r, c) for r in range(9) for c in range(9) if not bad[r][c] and any(bad[r]))
    bad[r][c] = next(v for v in bad[r] if v)
    assert (r, c) in p.check(bad)
    assert p.hint(p.grid)[2] == s[p.hint(p.grid)[0]][p.hint(p.grid)[1]]
    assert Z.sudoku(seed, clues=30).grid == p.grid


def test_nonogram_line_solvable():
    for seed in range(3):
        n = Z.nonogram(seed, 10, 8)
        assert n.width == 10 and n.height == 8
        assert Z.solve_nonogram(n.rows, n.cols) == n.picture
        assert n.check(n.picture)
    img = np.zeros((40, 40, 3), np.uint8) + 255
    img[10:30, 15:25] = 0
    n = Z.nonogram(0, 8, image=img, fill=0.25)
    assert n.check(n.picture) and any(any(r) for r in n.picture)


def test_line_fits():
    assert Z._line_fits([2, 1], 5) == [(1, 1, 0, 1, 0), (1, 1, 0, 0, 1), (0, 1, 1, 0, 1)]
    assert Z._line_fits([0], 3) == [(0, 0, 0)]


def test_jigsaw():
    pic = Z.picture(240, 160, 2)
    j = Z.jigsaw(pic, 4, 3, seed=5)
    assert len(j.pieces) == 12
    cw, ch = j.cell
    for p in j.pieces:
        t, r, b, l = p["edges"]
        assert (t == 0) == (p["row"] == 0) and (l == 0) == (p["col"] == 0)
        assert (b == 0) == (p["row"] == 2) and (r == 0) == (p["col"] == 3)
        # neighbouring edges lock: a knob meets a hole
        if p["col"] < 3:
            assert r == -j.piece(p["col"] + 1, p["row"])["edges"][3]
        if p["row"] < 2:
            assert b == -j.piece(p["col"], p["row"] + 1)["edges"][0]
    # every pixel of the picture belongs to exactly one piece
    cover = np.zeros(j.picture.shape[:2], int)
    for p in j.pieces:
        a = p["image"][..., 3] > 0
        h, w = a.shape
        for yy, xx in zip(*np.nonzero(a)):
            y, x = p["y"] + yy, p["x"] + xx
            if 0 <= y < cover.shape[0] and 0 <= x < cover.shape[1]:
                cover[y, x] += 1
    assert (cover == 1).mean() > 0.995
    a, b = j.piece(0, 0), j.piece(1, 0)
    assert j.fits(a, b) and not j.fits(a, j.piece(1, 1))
    assert j.snap(a, 10, 10, b, 10 + b["x"] - a["x"] + 3, 10 + b["y"] - a["y"])
    assert not j.snap(a, 10, 10, b, 200, 10)
    assert len(j.scatter(800, 600)) == 12


def test_sliding():
    for n in (3, 4):
        s = Z.sliding(n, seed=1)
        assert Z.solvable(s.tiles, n) and not s.solved()
    assert not Z.solvable([2, 1, 3, 4, 5, 6, 7, 8, 0], 3)
    s = Z.Sliding(3, [1, 2, 3, 4, 5, 6, 7, 0, 8])
    assert not s.move(1) and s.move(8) and s.solved()


def test_match3():
    m = Z.match3(8, 8, 6, seed=3)
    assert not m.matches() and m.moves()
    a, b = m.moves()[0]
    steps = m.swap(a, b)
    assert steps and m.score > 0
    assert all(0 <= v < 6 for row in m.board for v in row)
    assert not m.matches()
    before = [row[:] for row in m.board]
    bad = next(((r, c), (r, c + 1)) for r in range(8) for c in range(7)
               if ((r, c), (r, c + 1)) not in m.moves())
    assert m.swap(*bad) == [] and m.board == before
    m.shuffle()
    assert m.moves() and not m.matches()
    gems = Z.gem_images(32, 6)
    assert len(gems) == 6 and gems[0].shape == (32, 32, 4) and gems[0][16, 16, 3] == 255


def test_wordsearch():
    w = Z.wordsearch(["Ember", "oak", "willow", "fennel", "x" * 20], 10, seed=2)
    assert set(w.placed) == {"EMBER", "OAK", "WILLOW", "FENNEL"}
    for word in w.placed:
        cells = w.cells(word)
        assert "".join(w.grid[r][c] for r, c in cells) == word
        assert w.find(cells[-1], cells[0]) == word
    assert all(len(row) == 10 and all(ch.isalpha() for ch in row) for row in w.grid)


def test_minesweeper():
    g = Z.minesweeper(16, 12, 30, safe=(5, 5), seed=1)
    assert sum(map(sum, g.mines)) == 30
    opened = g.reveal(5, 5)
    assert len(opened) >= 9 and g.numbers[5][5] == 0
    mine = next((r, c) for r in range(12) for c in range(16) if g.mines[r][c])
    g.flag(*mine)
    assert g.reveal(*mine) == []
    g.flag(*mine)
    assert g.reveal(*mine) is None
    for r in range(12):
        for c in range(16):
            if not g.mines[r][c]:
                g.reveal(r, c)
    assert g.won()


def test_maze():
    z = Z.maze(12, 9, seed=4)
    cells = {(r, c) for r in range(9) for c in range(12)}
    # perfect: connected, edges = cells - 1
    edges = sum(len(s) for row in z.open for s in row) // 2
    assert edges == len(cells) - 1
    path = z.solve()
    assert path[0] == (0, 0) and path[-1] == (8, 11)
    for a, b in zip(path, path[1:]):
        assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
    g = z.grid()
    assert len(g) == 19 and len(g[0]) == 25
    braided = Z.maze(12, 9, seed=4, braid=1.0)
    assert sum(len(s) for row in braided.open for s in row) // 2 > edges
