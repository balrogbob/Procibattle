import json
import random

import pytest

from procibattle import boardgames as B
from procibattle import cardduel as D
from procibattle import patience as P
from procibattle import tablegames as T


def perft(g, d):
    n = 0
    for m in g.moves():
        if d == 1:
            n += 1
            continue
        c = g.copy()
        c._do(m)
        c._note()
        n += perft(c, d - 1)
    return n


def test_chess_move_counts():
    """The published counts of the moves from two positions: castling, en passant, pins and checks included."""
    assert perft(T.BoardGame(T.RULES["chess"]), 3) == 8902
    g = T.BoardGame(dict(T.RULES["chess"], setup=["r...k..r", "p.ppqpb.", "bn..pnp.", "...PN...", ".p..P...",
                                                  "..N..Q.p", "PPPBBPPP", "R...K..R"]))
    for c, v in enumerate(g.board):
        if abs(v) == 1 and c // 8 not in (1, 6):
            g.fresh &= ~(1 << c)                # pawns that have moved already
    assert perft(g, 2) == 2039


def test_chess_ends():
    mate = T.BoardGame(T.RULES["chess"])
    for m in ((53, 45), (12, 28), (54, 38), (3, 39)):       # f3 e5 g4 Qh4: the quickest mate there is
        mate.play(m)
    assert mate.winner() == 2 and mate.in_check() and not mate.moves()
    still = T.BoardGame(dict(T.RULES["chess"], setup=["k.......", "........", ".Q......"] + ["........"] * 4
                             + ["K......."]))
    still.turn, still._over = 2, None
    assert still.winner() == 0 and not still.in_check()
    g = T.BoardGame(T.RULES["chess"])
    for m in ((62, 45), (6, 21), (45, 62), (21, 6)) * 2:    # out and back twice: the same position a third time
        assert g.winner() is None
        g.play(m)
    assert g.winner() == 0


@pytest.mark.parametrize("seed", range(4))
def test_draughts_and_reversi_agree(seed):
    """The described games allow just what the ones written for the purpose do."""
    rng, a, b = random.Random(seed), B.Draughts(), T.BoardGame(T.RULES["draughts"])
    for _ in range(150):
        if a.winner() is not None or b.winner() is not None:
            break
        one = {tuple(r * 8 + c for r, c in m): m for m in a.moves()}
        two = {(m.src,) + (m.extra[1:] if m.extra else (m.dst,)): m for m in b.moves()}
        assert set(one) == set(two)
        k = rng.choice(sorted(one))
        a.play(one[k])
        b.play(two[k])
    a, b = B.Reversi(8), T.BoardGame(T.RULES["reversi"])
    while a.winner() is None:
        ms = [None if m is None else m[0] * 8 + m[1] for m in a.moves()]
        assert ms == [m.dst for m in b.moves()]
        k = rng.choice(ms)
        a.play(None if k is None else divmod(k, 8))
        b.play((None, k))
    assert a.winner() == b.winner()


@pytest.mark.parametrize("name", sorted(T.RULES))
def test_computer_plays(name):
    """A quick game by the computer: always legal, and its save comes back the same."""
    g, n = T.BoardGame(T.RULES[name]), 0
    while g.winner() is None and n < 24:
        g.play(T.think(g, (2, 0.2), seed=n, seconds=0.15))
        n += 1
        h = T.BoardGame.from_dict(T.RULES[name], json.loads(json.dumps(g.to_dict())))
        assert h.board == g.board and abs(h.score_ - g.score_) < 1e-6 and h.moves() == g.moves()


def test_computer_wins():
    """It takes a win that's there, stops one that's coming, and beats a careless player."""
    g = T.BoardGame(T.RULES["four"])
    for c in (0, 6, 1, 6, 2):
        g.play(next(m for m in g.moves() if m.dst % 7 == c))
    assert T.think(g, "sharp").dst % 7 == 3
    won = 0
    for seed in range(2):
        for name in ("draughts", "breakthrough"):
            g = T.BoardGame(T.RULES[name])
            while g.winner() is None and g.moves_made < 200:
                g.play(T.think(g, "sharp" if g.turn == 1 else "easy", seed, 0.15))
            won += g.winner() == 1
    assert won >= 3


def test_own_rules():
    leaper = {"cols": 5, "rows": 5, "holes": [[2, 2]], "setup": ["aa.aa", ".....", "..#..", ".....", "AA.AA"],
              "pieces": {"A": {"name": "Hare", "steps": [{"dirs": [[1, 2], [-1, 2]], "range": 1, "take": "yes"}]}}}
    g = T.BoardGame(leaper)
    assert sorted((m.src, m.dst) for m in g.moves()) == [(20, 11), (21, 10), (23, 14), (24, 13)]
    assert g.cell(2, 2) is None and g.piece(0) == (2, "A")
    king = T.BoardGame(T.RULES["kings_table"])
    assert king.winner() is None and king.left(1) == 9
    king.board = [0] * 81
    king.board[1], king.board[44] = 1, -3                   # the king beside a corner
    king.turn, king._over, king._legal = 1, None, None
    king.play((1, 0))
    assert king.winner() == 1
    for bad in ({"rules": "place"}, {"rules": "place", "line": 9, "cols": 5, "rows": 5}, {"setup": ["."]},
                dict(leaper, setup=["aa.aa"] * 5), dict(leaper, setup=["zz.aa", ".....", ".....", ".....", "AA.AA"])):
        with pytest.raises(ValueError):
            T.BoardGame(bad)


def test_track():
    rules = {"path": T.winding(6, 5), "spaces": {"3": {"do": "on", "n": 4}, "9": {"do": "miss"}, "12": {"do": "card"},
                                                "15": {"do": "again"}, "20": {"do": "back", "n": 5}},
             "cards": [{"text": "Wind", "do": "on", "n": 2}, {"text": "Rain", "do": "back", "n": 2}],
             "players": 3, "tokens": 2, "enter": 6}
    assert T.check_track(rules) == ""
    assert len({tuple(p) for p in T.ring(8, 6)}) == len(T.ring(8, 6)) == 24
    for seed in range(5):
        g, n = T.TrackGame(rules, seed), 0
        while g.winner() is None:
            g.roll()
            if g.moves():
                g.play(g.choose())
            n += 1
            assert n < 5000
            if n % 40 == 0:
                g = T.TrackGame.from_dict(rules, json.loads(json.dumps(g.to_dict())))
        assert all(p == g.end for p in g.at[g.winner() - 1])
    g = T.TrackGame({"path": T.winding(6, 2)})
    g.roll([4])
    g.play(0)
    g.roll([4])
    g.play(0)
    assert ("knock", 1, 0, 4) in g.events and g.at == [[0], [4]] and g.turn == 1
    assert T.check_track({"path": T.winding(6, 2), "spaces": {"3": {"do": "card"}}})
    assert T.check_track({"path": [[0, 0]] * 8})


@pytest.mark.parametrize("name", sorted(P.LAYOUTS))
def test_patience(name):
    """Every card is always somewhere, undo undoes, and saves come back."""
    rng = random.Random(name)
    g = P.Patience(P.LAYOUTS[name], 5)

    def all_cards():
        return sorted((c.rank, c.suit) for p in ([c for c, _ in q] for q in g.piles + []) for c in p) + sorted(
            (c.rank, c.suit) for q in g.home + [g.stock, g.waste, [c for c in g.cells if c]] for c in q)
    for _ in range(60):
        ms = g.moves()
        if not ms:
            break
        m = rng.choice(ms)
        was = g.state()[:6]
        assert g.draw() if m == "draw" else g.move(*m)
        assert len(all_cards()) == g.count
        if rng.random() < 0.2:
            assert g.undo() and g.state()[:6] == was
    h = P.Patience.from_dict(P.LAYOUTS[name], json.loads(json.dumps(g.to_dict())))
    assert h.state() == g.state() and h.moves() == g.moves()


@pytest.mark.parametrize("name", ["klondike", "cells", "yukon", "golf"])
def test_patience_can_be_won(name):
    seed = P.fair_seed(P.LAYOUTS[name], 100)
    assert seed is not None
    g = P.Patience(P.LAYOUTS[name], seed)
    ms = P.solve(P.LAYOUTS[name], seed)
    for k, m in enumerate(ms):
        assert not g.won()
        assert g.draw() if m == "draw" else g.move(*m)
        if k == len(ms) - 4:
            was = g.state()
            assert 0 < len(g.way()) <= 8 and g.state() == was
    assert g.won() and g.way() == []


CARDS = [dict(id="wisp", cost=1, attack=1, health=2), dict(id="hound", cost=2, attack=2, health=1, words=["swift"]),
         dict(id="wall", cost=3, attack=1, health=6, words=["guard"]), dict(id="ogre", cost=5, attack=6, health=6),
         dict(id="bat", cost=3, attack=2, health=3, words=["drain"]),
         dict(id="snake", cost=2, attack=1, health=1, words=["venom", "ward"]),
         dict(id="bolt", kind="spell", cost=2, effects=[dict(do="damage", n=3, to="chosen")]),
         dict(id="nest", kind="relic", cost=3, effects=[dict(when="turn", do="summon", card="wisp")]),
         dict(id="bomb", cost=2, attack=2, health=1, effects=[dict(when="death", do="damage", n=2, to="random_foe")]),
         dict(id="sage", cost=3, attack=2, health=2, effects=[dict(do="draw", n=1)])]
LIB = {c["id"]: D.card(**c) for c in CARDS}


def test_cards_of_your_own():
    assert not [w for c in LIB.values() for w in [D.check_card(c, LIB)] if w]
    assert D.card_text(LIB["nest"], {"wisp": "Wisp"}) == "Each turn: summon Wisp."
    assert D.card_text(LIB["snake"]) == "Venom. Ward."
    for bad in (dict(id="x", health=0), dict(id="x", words=["fast"]), dict(id="x", kind="spell"),
                dict(id="x", effects=[dict(do="summon", card="nobody")]),
                dict(id="x", effects=[dict(when="death", do="damage", n=1, to="chosen")])):
        assert D.check_card(D.card(**bad), LIB)


def _table(mine, his, hand=()):
    g = D.Duel(LIB, ["wisp"] * 9, ["wisp"] * 9, seed=1)
    g.me.energy, g.me.hand = 10, list(hand)
    for player, ids in ((1, mine), (2, his)):
        for k in ids:
            g._stand(LIB[k], player).ready = True
    return g, g.me.row, g.him.row


def test_duel_rules():
    g, mine, his = _table(["ogre", "bat"], ["wall", "wisp"])
    assert g.prey(mine[0]) == [his[0].uid]                  # a guard comes first
    g.do(("attack", mine[0].uid, his[0].uid))
    assert len(his) == 1 and mine[0].health == 5 and not g.prey(mine[0])
    g.me.health = 10
    g.do(("attack", mine[1].uid, "face"))
    assert g.him.health == 18 and g.me.health == 12         # drain
    g, mine, his = _table(["snake"], ["ogre"])
    g.do(("attack", mine[0].uid, his[0].uid))
    assert not his and len(mine) == 1 and "ward" not in mine[0].words       # venom kills it, ward takes the blow
    g, mine, his = _table([], ["wisp"], ["bolt", "nest"])
    g.do(("play", 0, his[0].uid))
    assert not his and g.me.energy == 8 and g.events[-1][0] == "die"
    g.do(("play", 0, None))
    g.do(("end",))
    g.do(("end",))
    assert [u.id for u in g.me.row] == ["nest", "wisp"]
    with pytest.raises(ValueError):
        g.do(("attack", 99, "face"))


def test_duel_computer():
    deck, won = D.deck_list({k: 2 for k in LIB}), 0
    for seed in range(14):
        g, n = D.Duel(LIB, deck, deck, {"first": seed % 2 == 0}, seed), 0
        while g.winner() is None:
            g.do(D.think(g, "sharp" if g.turn == 1 else "easy", seed))
            n += 1
            assert n < 1500
            if n % 30 == 0:
                g = D.Duel.from_dict(LIB, g.rules, json.loads(json.dumps(g.to_dict())))
        won += g.winner() == 1
    assert won >= 9


def test_card_without_text():
    from procibattle import cards
    assert cards.game_card("Ogre", "", 6, (7, 6), w=120).shape == (168, 120, 4)
