import json
import os
import subprocess
import sys

import numpy as np
import pytest

from procibattle import voices
from procibattle.sfx import RATE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_language_words_are_stable_and_styled():
    for style in voices.STYLES:
        a, b = voices.Language(4, style), voices.Language(4, style)
        line = "Well met, traveller! Is that you? Come in, come in."
        assert a.translate(line) == b.translate(line)
        made = a.translate(line)
        assert made[0].isupper() and made.endswith(".") and "!" in made and "?" in made
        assert made.count(",") == line.count(",")
        # the same English word is the same made-up word every time
        assert a.word("come") == a.word("Come")
        assert a.translate("come in, come in").split(", ")[0] == a.translate("come in, come in").split(", ")[1]
        for c in a.consonants:
            assert c in voices.CONSONANTS
        assert set(a.vowels) <= set(voices.VOWELS)
        assert a.name(1) == b.name(1) and a.name(1)[0].isupper()
    # different seeds and styles say things differently
    words = {voices.Language(s, st).translate("lantern") for s in range(3) for st in voices.STYLES}
    assert len(words) > 10
    assert voices.Language(9).style in voices.STYLES


def test_voices_and_speech():
    lang = voices.Language(2)
    seconds = {}
    for kind in voices.KINDS:
        v = voices.voice(kind, 1)
        assert v.kind == kind and v.pitch > 40
        assert voices.voice(kind, 1).to_dict() == v.to_dict()
        assert voices.voice(kind, 2).pitch != v.pitch
        sp = voices.speak("Well met, traveller! Is that you?", v, lang)
        assert sp.audio.dtype == np.float32 and 0.5 < np.abs(sp.audio).max() <= 0.9
        assert np.isfinite(sp.audio).all()
        seconds[kind] = sp.seconds
        assert [w["word"] for w in sp.words] == ["Well", "met", "traveller", "Is", "that", "you"]
        assert sp.made == lang.translate(sp.text)
        assert all(a["start"] < a["end"] <= b["start"] for a, b in zip(sp.words, sp.words[1:]))
    assert seconds["giant"] > seconds["goblin"]  # slow and fast talkers
    with pytest.raises(ValueError):
        voices.voice("dragon")
    with pytest.raises(ValueError):
        voices.speak("hi", mood="bored")
    # a name always gets the same voice
    assert voices.voice_for("Ilsa").to_dict() == voices.voice_for("Ilsa").to_dict()
    assert voices.voice_for("Ilsa", "giant").kind == "giant"
    # same seed, same audio
    v = voices.voice("woman")
    assert np.array_equal(voices.speak("Hello there.", v, lang).audio, voices.speak("Hello there.", v, lang).audio)


def test_intonation_and_moods():
    lang = voices.Language(1, "soft")
    v = voices.voice("man")

    def pitch_of(a):  # rough pitch from autocorrelation of the loudest stretch
        n = int(0.06 * RATE)
        i = int(np.argmax(np.convolve(np.abs(a), np.ones(n), "valid")))
        seg = a[i:i + n] - a[i:i + n].mean()
        ac = np.correlate(seg, seg, "full")[n - 1:]
        lo, hi = int(RATE / 500), int(RATE / 60)
        return RATE / (lo + int(np.argmax(ac[lo:hi])))

    ask = voices.speak("you came", v, lang, seed=3)
    q = voices.speak("you came?", v, lang, seed=3)
    tail = int(0.25 * RATE)
    assert pitch_of(q.audio[-tail:]) > pitch_of(ask.audio[-tail:]) * 1.05  # a question rises at the end
    calm = voices.speak("We should go now.", v, lang, mood="calm")
    sad = voices.speak("We should go now.", v, lang, mood="sad")
    scared = voices.speak("We should go now.", v, lang, mood="scared")
    assert sad.seconds > calm.seconds > scared.seconds
    assert pitch_of(scared.audio) > pitch_of(sad.audio)


def test_typewriter_and_mouth():
    sp = voices.speak("Hello, friend. Long road?", voices.voice("elder"), voices.Language(5))
    shown = [sp.chars_at(t) for t in np.linspace(0, sp.seconds + 0.5, 60)]
    assert shown[0] == 0 and shown[-1] == len(sp.text)
    assert all(a <= b for a, b in zip(shown, shown[1:]))
    assert len(set(shown)) > 12  # it creeps along, not all at once
    # a word's letters are out by the time it has been said, and its comma with it
    w = sp.words[0]
    assert sp.chars_at(w["end"] + 1e-3) >= len("Hello,")
    mouth = sp.mouth(30)
    assert len(mouth) == int(np.ceil(len(sp.audio) / int(RATE / 30)))
    assert max(mouth) == pytest.approx(1.0, abs=0.01) and min(mouth) < 0.1
    d = sp.to_dict()
    assert d["text"] == sp.text and len(d["words"]) == 4 and json.dumps(d)


def test_blips_and_emotes():
    v = voices.voice("sprite", 3)
    bs = voices.blips(v, 5)
    assert len(bs) == 5 and all(0.04 < len(b) / RATE < 0.2 for b in bs)
    assert not np.array_equal(bs[0], bs[1])
    for kind in voices.EMOTES:
        a = voices.emote(kind, voices.voice("woman"), 2)
        assert a.dtype == np.float32 and np.isfinite(a).all() and np.abs(a).max() > 0.5
        assert 0.15 < len(a) / RATE < 2.5, kind
    with pytest.raises(ValueError):
        voices.emote("yodel")
    laugh, sigh = voices.emote("laugh"), voices.emote("sigh")
    assert len(sigh) > len(voices.emote("gasp"))

    def bursts(a):  # count separate loud stretches
        s = np.sqrt(np.convolve(a.astype(float) ** 2, np.ones(1000) / 1000, "same"))
        e = s > s.max() * 0.3
        return int(np.sum(e[1:] & ~e[:-1])) + int(e[0])
    assert bursts(laugh) >= 4 > bursts(sigh)


def test_save_and_cli(tmp_path):
    files = voices.save(str(tmp_path / "v"), seed=1, kinds=["man", "robot"])
    assert "voices.png" in files and "man_line.wav" in files and "robot_laugh.wav" in files
    info = json.load(open(tmp_path / "v" / "voices.json"))
    assert set(info["voices"]) == {"man", "robot"} and info["language"]["style"] in voices.STYLES
    from procibattle import pngio
    img = pngio.read_png(str(tmp_path / "v" / "voices.png"))
    assert img.shape[1] == 720 and img.std() > 10
    env = dict(os.environ, PYTHONPATH=ROOT)
    out = subprocess.run([sys.executable, "-m", "procibattle", "voices", "--out", str(tmp_path), "--seeds", "2",
                          "--kinds", "giant", "--style", "round"], capture_output=True, text=True, env=env)
    assert out.returncode == 0, out.stderr
    assert os.path.exists(tmp_path / "voices" / "round_2" / "giant_line.wav")
    out = subprocess.run([sys.executable, "-m", "procibattle", "voices", "--out", str(tmp_path), "--say",
                          "Who goes there?", "--kinds", "ghost", "--mood", "scared"], capture_output=True, text=True,
                         env=env)
    assert out.returncode == 0, out.stderr
    assert os.path.getsize(tmp_path / "voices" / "say_ghost.wav") > 10000


def test_story_cast():
    from procibattle import story
    ch = story.chain(5, 2, "relic")
    got = voices.cast(ch)
    assert voices.cast(ch).keys() == got.keys()
    for who in ch["cast"].values():
        v, mood = got[who["name"]]
        assert mood == voices.PERSONALITY_MOODS[who["personality"]]
        assert v.to_dict() == voices.cast(ch)[who["name"]][0].to_dict()
    assert got[ch["villain"]["name"]][0].kind == "giant"
    # every line someone says in the chain can be spoken
    lang = voices.Language(5)
    talk = ch["talks"][ch["quests"][0]["giver"]]
    conv = story.Conversation(talk, story.new_game(ch))
    v, mood = got[conv.speaker] if conv.speaker in got else (voices.voice("man"), "calm")
    sp = voices.speak(conv.text, v, lang, mood=mood)
    assert sp.seconds > 0.3 and sp.chars_at(sp.seconds + 1) == len(conv.text)


def test_radio_and_barks(tmp_path):
    lang = voices.Language(4, style="harsh")
    plain = voices.speak("Moving out.", voices.voice("man", 3), lang)
    over = voices.radio(plain.audio)
    assert over.dtype == np.float32 and len(over) > len(plain.audio) and np.abs(over).max() <= 0.81
    spec = np.abs(np.fft.rfft(over))
    freqs = np.fft.rfftfreq(len(over), 1 / 22050)
    assert spec[freqs < 200].mean() < spec[(freqs > 600) & (freqs < 2500)].mean() * 0.2  # the handset's band

    b = voices.Barks(voices.voice("man", 3), lang, radio=True, seed=1)
    said = [b.line("move") for _ in range(12)]
    assert all(s in voices.BARKS["move"] for s in said)
    assert all(a != c for a, c in zip(said, said[1:])) and len(set(said)) > 2  # never the same twice running
    sp = b.say("hurt")
    assert sp.text in voices.BARKS["hurt"] and sp.mood == "scared"
    assert sp.chars_at(voices.RADIO_LEAD * 0.5) == 0 and sp.chars_at(sp.seconds) == len(sp.text)
    assert b.speak(sp.text, "scared") is sp  # made once and kept
    assert b.say("nothing") is None

    tower = voices.Barks(voices.voice("woman", 2), lang, {"job": ["Take {what} to {island}."]}, moods={})
    assert tower.line("job", what="the post", island="Gullrock") == "Take the post to Gullrock."
    assert tower.say("job", what="bread", island="Wick").mood == "calm"

    env = dict(os.environ, PYTHONPATH=ROOT)
    out = subprocess.run([sys.executable, "-m", "procibattle", "voices", "--out", str(tmp_path), "--say",
                          "Cleared to land.", "--kinds", "woman", "--radio"], capture_output=True, text=True, env=env)
    assert out.returncode == 0, out.stderr
    assert os.path.exists(tmp_path / "voices" / "say_woman_radio.wav")
