import math

import numpy as np
import pytest

from procibattle import boardgames as B
from procibattle import cards as K
from procibattle import atlas, registry, texgen
from procibattle.kits import tabletop as T


# --------------------------------------------------------------------------- cards

def test_deck():
    d = K.deck(1, jokers=2)
    assert len(d) == 54 and len(set(d)) == 54
    assert K.deck(1) == K.deck(1) and K.deck(1) != K.deck(2)
    assert K.parse("QH") == K.Card(12, 1) and K.Card(12, 1).name() == "QH" and K.Card(12, 1).red
    assert K.Card(10, 0).name("fable") == "10S" and not K.Card(10, 3).red


def test_faces_and_backs():
    for style in K.SUITS:
        for r in (1, 7, 10, 13, 0):
            img = K.card_face(r, 1, 60, style=style, figures=False)
            assert img.shape == (84, 60, 4)
            assert img[42, 30, 3] == 255 and img[0, 0, 3] < 255      # rounded corners
    a, b = K.card_face(5, 0, 60), K.card_face(6, 0, 60)
    assert (a != b).any()
    for s in range(4):
        back = K.card_back(s, 60)
        assert back.shape == (84, 60, 4) and back[42, 30, 3] == 255
    for kind in K.SUITS["classic"] + K.SUITS["fable"]:
        sym = K.suit_symbol(kind, 24)
        assert sym[..., 3].mean() > 40 and sym[0, 0, 3] == 0


def test_figures_and_sheet():
    img = K.card_face(12, 1, 80, figures=True)
    plain = K.card_face(12, 1, 80, figures=False)
    assert (img != plain).any()
    sheet, info = K.deck_sheet(24, figures=False, jokers=2)
    w, h = info["size"]
    assert sheet.shape == (5 * h, 13 * w, 4)
    assert len(info["cards"]) == 54 and info["cards"]["AS"] == [0, 0, w, h]
    x, y, _, _ = info["back"]
    assert sheet[y + h // 2, x + w // 2, 3] == 255


def test_game_card():
    img = K.game_card("Ember Drake", "Deals 3 damage to each foe.", cost=5, stats=(4, 6), seed=2)
    assert img.shape == (252, 180, 4)
    art = np.full((40, 60, 3), 200, np.uint8)
    img2 = K.game_card("Quiet Rain", "Heal 4.", cost=2, art=art, kind="spell", rarity="legend", w=120)
    assert img2.shape == (168, 120, 4)
    assert K._wrap("one two three four", 9) == ["one two", "three", "four"]


def test_klondike_rules():
    g = K.Klondike(3)
    assert [len(p) for p in g.tableau] == list(range(1, 8))
    assert all(p[-1][1] and not any(up for _, up in p[:-1]) for p in g.tableau)
    assert len(g.stock) == 24
    total = lambda: (sum(len(p) for p in g.tableau) + len(g.stock) + len(g.waste)
                     + sum(len(f) for f in g.foundations))
    for _ in range(200):
        h = g.hint()
        if h is None:
            break
        if h == "draw":
            g.draw()
        else:
            assert g.legal(*h)
            g.move(*h)
        assert total() == 52
        for f, pile in enumerate(g.foundations):
            assert [c.rank for c in pile] == list(range(1, len(pile) + 1)) and all(c.suit == f for c in pile)
    while g.history:
        g.undo()
    fresh = K.Klondike(3)
    assert g.to_dict() == fresh.to_dict()


def test_klondike_stacking():
    assert K.Klondike.stacks(K.Card(6, 1), K.Card(7, 0))
    assert not K.Klondike.stacks(K.Card(6, 1), K.Card(7, 2))
    assert not K.Klondike.stacks(K.Card(6, 0), K.Card(8, 1))


def test_klondike_bot_wins_some():
    wins = sum(K.Klondike(s).play() for s in range(20))
    assert 3 <= wins <= 20


# --------------------------------------------------------------------------- board games

def test_draughts_rules():
    g = B.Draughts()
    assert sum(row.count(1) for row in g.board) == 12 and sum(row.count(2) for row in g.board) == 12
    assert len(g.moves()) == 7
    # a forced capture, chained
    g.board = [[0] * 8 for _ in range(8)]
    g.board[7][0] = 1
    g.board[6][1] = 2
    g.board[4][3] = 2
    g.board[0][7] = 2
    moves = g.moves()
    assert moves == [[(7, 0), (5, 2), (3, 4)]]
    taken = g.play(moves[0])
    assert len(taken) == 2 and g.board[3][4] == 1 and g.turn == 2
    # crowning
    g.board = [[0] * 8 for _ in range(8)]
    g.board[1][2] = 1
    g.board[7][0] = 2
    g.turn = 1
    g.play([(1, 2), (0, 1)])
    assert g.board[0][1] == 3


def test_reversi_rules():
    r = B.Reversi()
    assert sorted(r.moves()) == [(2, 3), (3, 2), (4, 5), (5, 4)]
    flipped = r.play((2, 3))
    assert flipped == [(3, 3)] and r.count(1) == 4 and r.count(2) == 1


def test_fourrow_rules():
    f = B.FourRow()
    for c in (0, 1, 0, 1, 0, 1):
        f.play(c)
    assert f.winner() is None
    f.play(0)
    assert f.winner() == 1 and len(f.winning()) == 4


@pytest.mark.parametrize("cls,deep", [(B.Draughts, 3), (B.Reversi, 2), (B.FourRow, 4)])
def test_ai_beats_random(cls, deep):
    wins = 0
    for s in range(3):
        g = cls()
        n = 0
        rng = __import__("random").Random(s)
        while g.winner() is None and n < 200:
            g.play(B.best(g, deep, seed=n) if g.turn == 1 else rng.choice(g.moves()))
            n += 1
        wins += g.winner() == 1
    assert wins >= 2


def test_fourrow_blocks():
    f = B.FourRow()
    for c in (3, 0, 3, 0, 3):
        f.play(c)
    assert B.best(f, 2) == 3          # player 2 must block the column


# --------------------------------------------------------------------------- the kit

def test_layout():
    lay = atlas.layout("tabletop")
    assert len(lay.slots) <= 64
    tiles = texgen.layout_tiles("tabletop", tile=32)
    assert set(tiles) == set(lay.slots)


@pytest.mark.parametrize("variant,faces", [("d4", 4), ("d6", 6), ("d8", 8), ("d10", 10), ("d12", 12), ("d20", 20)])
def test_dice(variant, faces):
    m = registry.build("tabletop/die", variant)
    f = m.meta["faces"]
    assert len(f) == faces and sorted(x["number"] for x in f) == list(range(1, faces + 1))
    for a in f:
        for b in f:
            if sum(x * y for x, y in zip(a["normal"], b["normal"])) < -0.999:
                assert a["number"] + b["number"] == faces + 1
    lo, hi = m.world_mesh().bounds()
    assert 0.01 < hi[1] - lo[1] < 0.03
    assert T.face_up(m) in range(1, faces + 1)
    assert T.face_up(m) == faces
    assert abs(lo[1] + m.meta["resting"]) < 1e-9


def test_face_up_turns():
    m = registry.build("tabletop/die", "d6")
    from procibattle.mesh import rot_x
    top = T.face_up(m)
    assert T.face_up(m, rot_x(math.pi)) == 7 - top


def test_pieces_and_boards():
    for v in T.CHESS:
        m = registry.build("tabletop/chess", v, side="dark", style="marble")
        lo, hi = m.world_mesh().bounds()
        assert abs(hi[1] - T.CHESS_HEIGHT[v]) < 0.02 and lo[1] >= -1e-6
    b = registry.build("tabletop/board", "chess")
    sq = b.meta["squares"]
    assert len(sq) == 64 and abs((sq[1][0] - sq[0][0]) - T.SQUARE) < 1e-4
    assert len(registry.build("tabletop/board", "go").meta["squares"]) == 361
    assert len(registry.build("tabletop/board", "track").meta["squares"]) == 40
    s = registry.build("tabletop/chess_set", "wood")
    assert len(s.meta["instances"]) == 33
    for v in T.TX.HEX_TERRAINS:
        assert registry.build("tabletop/hex_tile", v).triangle_count() > 4


def test_every_asset_builds():
    for a in registry.assets("tabletop"):
        for v in a.variants:
            m = a.build(v, 0)
            assert m.triangle_count() > 0, (a.id, v)
