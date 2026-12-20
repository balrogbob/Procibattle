"""Words on textures: every string the atlas painters draw is readable at the tile size games use
(64 px), stands out from what is under it, stays in its tile and off other text, is upper case in
the font's glyphs, and is a real word, a made-up name a reader can say, a number or a code; never a
jumble or a real brand. Small print (pseudo-text) shows as lines of words. See procibattle.lettering."""
import ast
import glob
import os
import re

import pytest

np = pytest.importorskip("numpy")

from procibattle import audit, lettering, malltex, urbantex  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="module")
def report():
    return audit.text_report()


def _listing(rows):
    return "\n".join(f"{r['layout']}/{r['material']} {r['text']!r} ({r['px']:.0f} px, contrast "
                     f"{r['contrast']}): {', '.join(r['problems'])}" for r in rows)


def test_the_report_finds_the_words(report):
    texts = {r["text"] for r in report if r["kind"] == "text"}
    assert {"STOP", "HOTEL", "EXIT", "WANTED"} <= texts
    assert len({r["material"] for r in report}) > 50
    assert any(r["kind"] == "pseudo" for r in report)


@pytest.mark.parametrize("rule", ["px tall", "contrast", "clipped", "crowded", "overlaps", "glyph", "lower case"])
def test_every_string_is_readable(report, rule):
    bad = [r for r in report if r["kind"] == "text" and any(rule in p for p in r["problems"])]
    assert not bad, f"{len(bad)} strings break '{rule}':\n" + _listing(bad)


@pytest.mark.parametrize("rule", ["jumble", "blocked", "write"])
def test_every_string_says_something(report, rule):
    bad = [r for r in report if r["kind"] == "text" and any(rule in p for p in r["problems"])]
    assert not bad, f"{len(bad)} strings break '{rule}':\n" + _listing(bad)


def test_small_print_reads_as_writing(report):
    bad = [r for r in report if r["kind"] == "pseudo" and r["problems"]]
    assert not bad, _listing(bad)


def test_bigger_tiles_keep_text_in_place():
    rows = audit.text_report(tile=128)
    bad = [r for r in rows if any(p in ("clipped", "overlaps other text") for p in r["problems"])]
    assert not bad, _listing(bad)


def test_contrast_and_classify():
    assert lettering.contrast((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0, abs=0.01)
    assert lettering.contrast((90, 90, 90), (90, 90, 90)) == pytest.approx(1.0)
    cases = {"P": "mark", "!": "mark", "99": "number", "1.99": "number", "$500": "number", "02:33": "number",
             "4 - 4": "number", "12+7=19": "number", "FIRE STATION": "words", "FEED+SEED": "words",
             "VF-2439": "code", "HW26 ZPZ": "code", "NO 37": "code", "ZOBEL": "name", "TANROX WORKS": "name",
             "GSNNRR": "jumble", "QXZRT": "jumble"}
    assert {s: lettering.classify(s) for s in cases} == cases


def test_blocked_words():
    assert lettering.blocked("ZOPEPSI") == "PEPSI"
    assert lettering.blocked("GE WORKS") == "GE"
    assert lettering.blocked("MOBILE") is None          # a real word, not the brand inside it
    assert lettering.blocked("GENTA") is None           # short blocked words only count whole


def test_made_up_names_can_be_said_and_are_never_blocked():
    rng = np.random.default_rng(5)
    names = [lettering.made_up_name(rng) for _ in range(3000)]
    assert len(set(names)) > 400
    for name in names:
        assert len(name) <= 7 and lettering.pronounceable(name) and not lettering.blocked(name), name
        assert lettering.classify(name) == "name", name


def test_the_painters_name_generators():
    from procibattle import emergencytex, schooltex, shiptex, sitetex, sportstex
    gens = [malltex.brand_name, shiptex.ship_name, schooltex.school_name, emergencytex.place_name,
            sitetex._brand, urbantex._brand, urbantex._street_name, sportstex._name, shiptex.tail_code]
    for gen in gens:
        rng = np.random.default_rng(11)
        for _ in range(400):
            s = gen(rng)
            assert lettering.classify(s) in ("name", "words", "code"), (gen.__name__, s)
            assert not lettering.blocked(s), (gen.__name__, s)


def test_words_written_into_the_painters_are_spelled_right():
    """Every upper-case word typed into a painter is in lettering.WORDS (real words, British spelling)
    or lettering.NAMES (fixed invented names); syllables for names and alphabets are left out."""
    unknown = {}
    for path in sorted(glob.glob(os.path.join(HERE, "procibattle", "*tex*.py"))):
        for node in ast.walk(ast.parse(open(path).read())):
            if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
                continue
            v = node.value
            if not re.fullmatch(r"[A-Z][A-Z0-9 &+!'$.:-]*", v) or not re.search(r"[A-Z]{3}", v):
                continue
            for w in re.findall(r"[A-Z]{2,}", v):
                if len(w) <= 3 and w in lettering.SYLLABLES + ["ARK", "BRI", "COR", "DUN", "GRA", "HOL",
                                                               "MOR", "PEN", "ROX", "SEL", "TAN", "VEL"]:
                    continue
                if len(w) >= 8 and len(set(w)) == len(w):   # an alphabet to pick letters from
                    continue
                if w not in lettering.WORDS and w not in lettering.NAMES:
                    unknown.setdefault(w, os.path.basename(path))
    assert not unknown, f"not in lettering.WORDS or NAMES (a typo, or add it): {unknown}"
    clash = [(b, a) for b, a in lettering.SPELLINGS.items() if a in lettering.WORDS]
    assert not clash


def test_small_print_has_lines_and_words():
    img = np.full((64, 64, 3), 240.0)
    with urbantex.text_log() as log:
        lettering.small_print(img, (0.1, 0.1, 0.9, 0.5), (30, 30, 34), np.random.default_rng(1), lines=4)
    assert log and log[0]["kind"] == "pseudo" and log[0]["lines"] == 4 and log[0]["words"] >= 8
    dark = (img.mean(axis=2) < 150)
    rows = np.nonzero(dark.any(axis=1))[0]
    assert rows.min() >= 6 and rows.max() <= 32           # inside its box
    runs = np.split(rows, np.nonzero(np.diff(rows) > 1)[0] + 1)
    assert len(runs) == 4                                 # four separate lines


def test_text_hard_against_a_line_is_crowded():
    """The audit sees a rule drawn hard against a string, and not one a clear pixel away."""
    def crowd(gap):
        draw = lambda img: urbantex._text(img, "SIGN", (20, 20, 20), 0.5, 0.5, 0.5, 5.2 / 64)
        with urbantex.text_log() as log:
            draw(np.full((64, 64, 3), 240.0))
        y0 = log[0]["box"][1]
        img = np.full((64, 64, 3), 240.0)
        img[y0 - 1 - gap, :] = 20              # a rule above the string, touching it or gap pixels off
        with urbantex.text_log() as log:
            draw(img)
        return log[0], audit._text_problems(log[0])
    tight, problems = crowd(0)
    assert tight["crowd"] > lettering.MAX_CROWD and "crowded" in problems
    clear, problems = crowd(2)
    assert clear["crowd"] <= lettering.MAX_CROWD and "crowded" not in problems


def test_the_small_font_covers_the_big_one():
    """Lettering 5 or 6 px tall is drawn crisp in the 3 x 5 font, so it has every glyph the 5 x 7 has."""
    from procibattle import ui
    assert set(ui._SMALL_FONT) == set(ui._FONT)
    for ch in ui._SMALL_FONT:
        bits = ui._small_glyph_bits(ch)
        assert bits.shape[0] == ui.SMALL_FONT_H and bits.shape[1] >= 1, ch
    m = urbantex._small_text_mask("HOME GUEST")
    img = np.zeros((64, 64, 3))
    urbantex._text(img, "HOME GUEST", (255, 255, 255), 0.5, 0.5, 0.9, 5.5 / 64)
    drawn = img[..., 0] > 0
    assert drawn.sum() == m.sum() and set(np.unique(img[..., 0])) <= {0.0, 255.0}   # crisp, 1:1
