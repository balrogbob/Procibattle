import json
import os
import re
import subprocess
import sys

import pytest

from procibattle import story

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SCRIPT = """
# the miller's daughter
@start
[if seen:start] Back again? | You're back.
Ilsa: Well met, {player}. | Oh, a traveller.
> [if quest:mill=available] Is something wrong? -> offer
> [if quest:mill=ready] Your father's safe. -> thanks
> [once] [do gold+5] Any work going? -> tip
> [if gold>=30] [do gold-30; give:map] Buy the old map (30) -> start
> Goodbye. -> END

@offer
Father went to the mill at dawn and never came back.
> [do start:mill] I'll find him. -> start
> [check charm 3 fail=cross] Surely he's just late? -> start

@cross
Ilsa: Don't you dare laugh at me.
-> start

@tip
Here, for your trouble.
! var:tips+1; set:tipped
-> start

@thanks
You found him! Take this.
! done:mill; rep:village+5
-> END
"""

MILL = {"id": "mill", "title": "The Silent Mill", "giver": "Ilsa",
        "objectives": [{"type": "reach", "target": "mill", "label": "Go to the mill"},
                       {"type": "kill", "target": "wolf", "count": 3, "label": "Drive off the wolves"}],
        "rewards": {"gold": 40, "xp": 25, "items": ["ring"]}}


def test_parse_script_and_validate():
    talk = story.parse(SCRIPT, "ilsa", "Ilsa")
    assert talk["start"] == "start" and set(talk["nodes"]) == {"start", "offer", "cross", "tip", "thanks"}
    start = talk["nodes"]["start"]
    assert start["speaker"] == "Ilsa" and start["text"][0] == {"if": ["seen:start"], "text": ["Back again?",
                                                                                            "You're back."]}
    assert start["options"][2]["once"] and start["options"][3]["do"] == ["gold-30", "give:map"]
    assert talk["nodes"]["offer"]["options"][1]["check"] == ["charm", 3]
    assert talk["nodes"]["tip"]["do"] == ["var:tips+1", "set:tipped"]
    assert story.validate(talk, ["mill"]) == []
    assert story.parse(story.script(talk), "ilsa", "Ilsa") == talk
    broken = json.loads(json.dumps(talk))
    broken["nodes"]["tip"]["next"] = "nowhere"
    broken["nodes"]["lost"] = {"text": "Nobody comes here."}
    problems = story.validate(broken, ["mill"])
    assert any("nowhere" in p for p in problems) and any("'lost' can't be reached" in p for p in problems)
    assert any("unknown quest" in p for p in story.validate(talk, ["other"]))
    assert "digraph" in story.to_dot(talk) and "->" in story.to_dot(talk)


def test_conversation_and_journal():
    talk = story.parse(SCRIPT, "ilsa", "Ilsa")
    state = story.State(story.Journal([MILL]), gold=10, player="Wren")
    assert state.journal.state_of("mill") == "available"
    c = story.Conversation(talk, state)
    assert c.speaker == "Ilsa" and "Wren" in c.text or c.text == "Oh, a traveller."
    labels = [o["text"] for o in c.options]
    assert labels == ["Is something wrong?", "Any work going?", "Goodbye."]  # can't afford the map
    c.choose(1)                                       # the tip: once only
    assert state.gold == 15 and state.vars["tips"] == 1 and "tipped" in state.flags
    assert c.text == "Here, for your trouble." and [o["text"] for o in c.options] == ["Continue"]
    c.choose(0)
    assert c.text in ("Back again?", "You're back.")
    assert [o["text"] for o in c.options] == ["Is something wrong?", "Goodbye."]
    c.choose(0)
    odds = c.options[1]
    assert odds["text"].startswith("[Charm 5%]") and odds["odds"] == pytest.approx(0.05)
    c.choose(0)
    assert state.journal.state_of("mill") == "active" and not c.done
    c.choose(len(c.options) - 1)
    assert c.done

    j = state.journal
    assert j.notify("kill", "wolf") == []             # in order: the mill first
    j.notify("reach", "mill")
    j.notify("kill", "wolf", 2)
    log = j.log()
    assert log[0][0] == "The Silent Mill" and log[0][2][-1] == ("Drive off the wolves", 2, 3, False)
    j.notify("kill", "wolf")
    assert j.state_of("mill") == "ready" and j.log()[0][2][-1][0] == "Return to Ilsa"
    c = story.Conversation(talk, state)
    c.choose([o["text"] for o in c.options].index("Your father's safe."))
    assert c.text == "You found him! Take this." and c.options[0]["text"] == "Goodbye"
    assert j.state_of("mill") == "done" and state.gold == 55 and state.xp == 25
    c.choose(0)
    assert c.done
    assert state.items == {"ring": 1} and state.rep == {"village": 5}
    kinds = [n[0] for n in j.take_news()]
    assert kinds[:2] == ["unlocked", "started"] and kinds[-2:] == ["ready", "done"] and j.take_news() == []
    back = story.State.from_dict(json.loads(json.dumps(state.to_dict())))
    assert back.journal.state_of("mill") == "done" and back.gold == 55 and back.flags == state.flags


def test_conditions_and_effects():
    s = story.State(story.Journal([{"id": "a", "objectives": []}, {"id": "b", "requires": ["a"], "if": "brave"}]),
                    gold=20, stats={"charm": 2})
    assert s.test("gold>=20; stat:charm>=2; !brave; quest:a=available|active; quest:b!=available")
    s.apply(["give:arrow*12", "take:arrow*2", "rep:guild+3", "rep:guild-1", "var:n=4", "var:n+1", "xp+5",
             "event:boom"])
    assert s.items == {"arrow": 10} and s.test("has:arrow>=10; rep:guild=2; n>=5; xp>4") and s.events == ["boom"]
    s.apply(["start:a"])
    assert s.journal.state_of("a") == "ready"         # no objectives: straight to ready
    s.apply("done:a")
    assert s.journal.state_of("b") == "locked"        # needs a flag too
    s.apply("set:brave")
    assert s.journal.state_of("b") == "available"
    s.apply("fail:b")
    assert s.journal.state_of("b") == "failed"
    with pytest.raises(ValueError):
        s.apply("frobnicate")


@pytest.mark.parametrize("arc", sorted(story.ARCS))
def test_chains_play_to_every_ending(arc):
    for seed in (0, 4):
        ch = story.chain(seed, 2 + seed, arc)
        ids = [q["id"] for q in ch["quests"]]
        assert ch["title"] and ch["hook"]
        assert not re.search(r"\{[A-Za-z_]+\}", json.dumps(ch["quests"]) + json.dumps(ch["talks"]))
        for talk in ch["talks"].values():
            assert story.validate(talk, ids) == [], talk["id"]
            assert story.parse(story.script(talk), talk["id"], talk["speaker"])["nodes"] == talk["nodes"]
        titles = set()
        for e in ch["endings"]:
            w = story.walkthrough(ch, prefer=[e["if"]], seed=seed)
            assert w["ending"] and w["ending"]["title"] == e["title"], (arc, seed, e["if"])
            assert e["if"] in w["state"].flags and w["state"].gold > 60
            titles.add(w["ending"]["title"])
            other = [q["id"] for q in ch["quests"] if q.get("if") and q["if"] != e["if"]]
            assert all(w["state"].journal.state_of(o) == "locked" for o in other)  # the road not taken
        assert len(titles) == len(ch["endings"]) >= 2
        assert story.chain(seed, 2 + seed, arc)["quests"] == ch["quests"]  # same seed, same story


def test_chart_save_and_cli(tmp_path):
    ch = story.chain(1, 3, "cult")
    img = story.chart(ch)
    assert img.ndim == 3 and img.shape[2] == 4 and img.shape[1] > 600
    paths = story.save(ch, str(tmp_path / "out"))
    assert len(paths) == len(ch["talks"]) + 2 and all(os.path.exists(p) for p in paths)
    talk_file = next(p for p in paths if p.endswith(".talk"))
    with open(talk_file) as fh:
        assert story.validate(story.parse(fh.read())) == []
    r = subprocess.run([sys.executable, "-m", "procibattle", "story", "--arc", "heir", "--seeds", "2",
                        "--out", str(tmp_path / "cli")], capture_output=True, text=True, cwd=ROOT,
                       env={**os.environ, "PYTHONPATH": ROOT})
    assert r.returncode == 0, r.stderr
    assert "The Missing Heir" in r.stdout and "ending" in r.stdout
    assert os.path.exists(tmp_path / "cli" / "story" / "heir_2" / "chart.png")
