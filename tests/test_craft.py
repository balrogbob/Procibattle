import math

import pytest

from procibattle import craft

LAND = (lambda x, z: (0.0, False))
WATER = (lambda x, z: (0.0, True))


def _pilot(f, want_alt=150):
    """Climb at 10 degrees to want_alt, then hold it."""
    if f.state in ("parked", "rolling", "landed"):
        tgt = 10 if f.speed > f.spec["stall"] * 1.1 else 0
    else:
        tgt = max(-5, min(10, (want_alt - f.altitude) * 0.2))
        if f.speed < f.spec["stall"] * 1.25:
            tgt = min(tgt, 0)
    return max(-1, min(1, (tgt - f.pitch) * 0.1))


def test_specs():
    assert len(craft.AIRCRAFT) >= 15 and len(craft.BOATS) >= 20
    for k, s in craft.AIRCRAFT.items():
        assert s["kind"] == k and s["era"] in craft.ERAS and s["cls"] in ("plane", "heli", "gyro", "vtol", "lighter")
        assert s["lands_on"] in ("ground", "water", "both", "any") and s["about"]
        h = craft.handling(k)
        assert 0 <= h["speed"] <= 1 and h["hovers"] == (s["stall"] == 0)
    for k, s in craft.BOATS.items():
        assert s["era"] in craft.ERAS and s["drive"] in ("paddle", "oars", "sail", "motor", "jet", "hover", "foil",
                                                         "sub")
        assert 0 <= s["sea_limit"] <= 6
    assert set(craft.kinds("scifi")) >= {"vtol", "hydrofoil", "skimmer", "submarine"}
    assert craft.kinds(cls="heli") == ["light_heli", "utility_heli", "tandem_heli"]
    x, y, z = craft.forward(90, 0)
    assert x == pytest.approx(1) and abs(z) < 1e-9


@pytest.mark.parametrize("kind", ["highwing", "biplane", "floatplane", "fighter", "airliner", "cargo",
                                  "gyrocopter"])
def test_planes_take_off_and_cruise(kind):
    ground = WATER if craft.AIRCRAFT[kind]["lands_on"] == "water" else LAND
    f = craft.Flight(kind, ground=ground)
    assert f.state == "parked" and f.altitude == 0
    events = []
    for _ in range(30 * 150):
        events += f.step(1 / 30, throttle=1.0, pitch=_pilot(f))
    assert "takeoff" in events and "crash" not in events
    assert f.state == "flying" and abs(f.altitude - 150) < 15
    assert 0.6 * f.spec["top"] < f.speed <= f.spec["top"] * 1.01


def test_takeoff_needs_speed_and_the_right_surface():
    f = craft.Flight("highwing", ground=LAND)
    for _ in range(30 * 4):  # a few seconds of pulling back at low speed: still on the ground
        f.step(1 / 30, throttle=1.0, pitch=1.0)
    assert f.state == "rolling" and f.altitude == 0
    # the floatplane needs water; wheels on water sink
    sea = craft.Flight("highwing", pos=(0, 30, 0), ground=WATER, airborne=True)
    sea.pos[1] = 2.0
    events = []
    for _ in range(30 * 30):
        events += sea.step(1 / 30, throttle=0.0, pitch=0.0)
        if sea.state == "ditched":
            break
    assert sea.state == "ditched" and "splash" in events


def test_stall_landing_and_crash():
    f = craft.Flight("highwing", pos=(0, 300, 0), ground=LAND, airborne=True)
    f.pos[1] = 300
    events = []
    for _ in range(30 * 20):
        events += f.step(1 / 30, throttle=0.0, pitch=1.0)
    assert "stall" in events
    # a gentle glide in lands and rolls to a stop
    f = craft.Flight("highwing", pos=(0, 60, 0), ground=LAND, airborne=True)
    f.pos[1] = 60
    events = []
    for _ in range(30 * 200):
        tgt = -3 if f.altitude > 4 else 4
        events += f.step(1 / 30, throttle=0.2 if f.altitude > 4 else 0.0, pitch=max(-1, min(1, (tgt - f.pitch) * 0.1)),
                         brake=f.state == "landed")
        if f.state == "parked":
            break
    assert f.state == "parked" and "touchdown" in events
    # straight down is not a landing
    f = craft.Flight("highwing", pos=(0, 60, 0), ground=LAND, airborne=True)
    for _ in range(30 * 30):
        f.step(1 / 30, throttle=1.0, pitch=-1.0)
    assert f.state == "crashed"
    assert f.step(1 / 30) == []  # nothing more happens


def test_banking_turns():
    f = craft.Flight("lowwing", pos=(0, 500, 0), ground=LAND, airborne=True)
    for _ in range(30 * 2):
        f.step(1 / 30, throttle=0.8, roll=1.0)
    yaw0 = f.yaw
    for _ in range(30 * 5):
        f.step(1 / 30, throttle=0.8, roll=0.0, pitch=0.05)
    assert f.roll > 0 and craft._wrap(f.yaw - yaw0) > 5  # right wing down turns right


def test_helicopter():
    h = craft.Flight("light_heli", ground=LAND)
    events = []
    for _ in range(30 * 10):
        events += h.step(1 / 30, lift=0.7)
    assert "takeoff" in events and h.altitude > 20 and h.speed < 1
    z0 = h.pos[2]
    for _ in range(30 * 20):
        h.step(1 / 30, lift=0.5, pitch=1.0)
    assert h.pos[2] - z0 > 200 and 20 < h.speed <= h.spec["top"]
    for _ in range(30 * 20):
        h.step(1 / 30, lift=0.5, pitch=-0.6 if h.speed > 1 else 0)
    assert h.speed < 3
    for _ in range(30 * 40):
        events += h.step(1 / 30, lift=0.42 if h.altitude > 5 else 0.47)
        if h.state == "parked":
            break
    assert h.state == "parked" and "touchdown" in events and h.altitude == 0
    for _ in range(45):
        h.step(1 / 30, lift=0.6, yaw=1.0)
    assert 100 < h.yaw < 170  # pedals turn it on the spot


def test_lighter_than_air_and_vtol():
    b = craft.Flight("balloon", ground=LAND, wind=(3.0, 0.0))
    for _ in range(30 * 200):
        b.step(1 / 30, lift=1.0 if b.altitude < 150 else 0.15)
    assert b.altitude > 100 and b.pos[0] > 200  # up, and away on the wind
    for _ in range(30 * 300):
        b.step(1 / 30, lift=0.0 if b.altitude > 30 else 0.12)
    assert b.state == "parked"
    a = craft.Flight("airship", ground=LAND)
    for _ in range(30 * 60):
        a.step(1 / 30, throttle=1.0, lift=0.8 if a.altitude < 100 else 0.5, yaw=0.3)
    assert a.flying and a.altitude > 50 and a.speed > 20
    v = craft.Flight("vtol", ground=LAND)
    for _ in range(30 * 8):
        v.step(1 / 30, lift=0.7)
    assert v.altitude > 20 and v.speed < 2
    for _ in range(30 * 40):
        v.step(1 / 30, lift=0.5 if v.speed < 70 else 0.0, throttle=1.0,
               pitch=0.0 if v.speed < 70 else (0.05 if v.pitch < 2 else -0.05))
    assert v.state == "flying" and v.speed > 100


def test_sea():
    calm, rough = craft.Sea(1, state=1), craft.Sea(1, state=5)

    def spread(sea):
        hs = [sea.height(x * 7.0, 3.0, x * 0.5) for x in range(200)]
        return max(hs) - min(hs)
    assert spread(rough) > 5 * spread(calm)
    assert craft.Sea(1, state=3).height(10, 20, 3) == craft.Sea(1, state=3).height(10, 20, 3)
    s = craft.Sea(0, state=3, wind=(0, 10))
    wx, wz = s.wind()
    assert wz == pytest.approx(-10) and abs(wx) < 1e-6  # from the north (+z), blowing south
    assert s.describe()["name"] == "moderate"


def test_boats():
    sea = craft.Sea(2, state=3, wind=(0, 8))
    for kind, spec in craft.BOATS.items():
        b = craft.Boat(kind, sea, heading=90)  # wind on the beam
        ys, events = [], []
        for _ in range(30 * 40):
            events += b.step(1 / 30, throttle=1.0, dive=0.3 if kind == "submarine" else 0.0)
            ys.append(b.y)
        if spec["sea_limit"] < 3:
            assert b.state == "swamped", kind
            continue
        assert b.state in ("afloat", "foiling", "hovering", "submerged"), (kind, b.state)
        assert b.speed > 0.5 * spec["top"], kind
        assert max(ys) - min(ys) > 0.2, kind  # it rides the waves
        assert math.hypot(b.x, b.z) > 10
    assert craft.Boat("ferry", sea).spec["length"] > craft.Boat("kayak", sea).spec["length"]


def test_sailing_and_special_drives():
    sea = craft.Sea(0, state=2, wind=(0, 8))
    head = craft.Boat("dinghy", sea, heading=0)  # straight into the wind
    reach = craft.Boat("dinghy", sea, heading=120)
    for _ in range(30 * 20):
        head.step(1 / 30)
        reach.step(1 / 30)
    assert head.speed == 0 and reach.speed > 3 and reach.sail > 0.5
    assert reach.roll > 3  # heels away from the wind (it blows on the port side)
    for _ in range(30 * 10):
        reach.step(1 / 30, throttle=-0.3)  # the sheets let go
    assert reach.speed < 0 and reach.sail == 0  # and she backs off
    assert craft.sail_speed(0, 10, 9) == 0 and craft.sail_speed(120, 10, 9) > craft.sail_speed(50, 10, 9)
    # a submarine dives and comes back up
    sub = craft.Boat("submarine", sea)
    events = []
    for _ in range(30 * 10):
        events += sub.step(1 / 30, throttle=0.5, dive=1.0)
    assert sub.state == "submerged" and sub.y < -10 and "dive" in events
    for _ in range(30 * 20):
        events += sub.step(1 / 30, throttle=0.5, dive=-1.0)
    assert sub.state == "afloat" and "surface" in events
    # a hydrofoil lifts at speed
    foil = craft.Boat("hydrofoil", sea)
    for _ in range(30 * 60):
        foil.step(1 / 30, throttle=1.0)
    assert foil.state == "foiling" and foil.y > 1.0
    # a boat runs aground; a hovercraft drives up the beach
    island = (lambda x, z: 2.0 if z > 50 else None)
    for kind, want in (("rib", "aground"), ("hovercraft", "hovering")):
        b = craft.Boat(kind, craft.Sea(0, 1), land=island)
        for _ in range(30 * 20):
            b.step(1 / 30, throttle=1.0)
        assert b.state == want
    # a storm swamps a canoe
    canoe = craft.Boat("canoe", craft.Sea(1, state=6, wind=(90, 20)))
    events = []
    for _ in range(30 * 60):
        events += canoe.step(1 / 30, throttle=1.0)
    assert canoe.state == "swamped" and "swamped" in events
    assert craft.Boat("tug", sea).to_dict()["kind"] == "tug"


def test_aircraft_kit():
    from procibattle import registry
    from procibattle.kits import aircraft as A
    for asset, variants in (("aircraft/plane", A.PLANES), ("aircraft/helicopter", A.ROTORCRAFT),
                            ("aircraft/lighter", A.LIGHTER)):
        for v in variants:
            m = registry.build(asset, v, 3)
            assert m.meta["craft"]["kind"] == v and m.world_mesh().tris
            parts = set(m.parts)
            for j in m.meta.get("joints", []):
                assert j["part"] in parts
            assert set(m.meta["props"]) | set(m.meta["rotors"]) <= parts
    assert "rudder" in registry.build("aircraft/plane", "fighter", 0).parts
    clips = registry.get("aircraft/helicopter").clips("light_heli", 0)
    assert {"idle", "run"} <= set(clips) and len(clips["run"]["models"]) > 1
    assert "flame" in registry.build("aircraft/lighter", "balloon", 0).parts
    for v in A.AIRFIELD:
        assert registry.build("aircraft/airfield", v, 0).world_mesh().tris
    strip = registry.build("aircraft/airfield", "strip", 0, length=300.0)
    lo, hi = strip.world_mesh().bounds()
    assert strip.meta["length"] == 300.0 and lo[1] < -7 and hi[1] < 1 and hi[2] - lo[2] > 300   # y = 0 its top
    ring = registry.build("aircraft/airfield", "ring", 0, size=30.0)
    r = min((p[0] ** 2 + p[1] ** 2) ** 0.5 for t in ring.world_mesh().tris for p in t[:3])
    assert 14.5 < r < 15.5                                               # nothing in the way inside it


def test_boats_kit():
    from procibattle import registry, sfx
    from procibattle.kits import boats as B
    assert set(B.BOATS) == set(craft.BOATS)
    for v in B.BOATS:
        m = registry.build("boats/boat", v, 2)
        spec = craft.BOATS[v]
        assert m.meta["craft"]["kind"] == v and m.meta["waterline"] <= 0 and {"rudder", "motor"} & set(m.parts)
        lo, hi = m.world_mesh().bounds()
        assert 0.6 * spec["length"] < hi[2] - lo[2] < 1.6 * spec["length"], v
        for j in m.meta.get("joints", []):
            assert j["part"] in m.parts
        if spec["drive"] == "sail":
            assert m.meta["sails"] and m.meta["masts"], v
    clips = registry.get("boats/boat").clips("tug", 0)
    assert len(clips["run"]["models"]) == 4
    assert "planes" in registry.build("boats/boat", "submarine", 0).parts
    for v in B.HARBOUR:
        assert registry.build("boats/harbour", v, 0).world_mesh().tris
    for s in {spec["sound"] for spec in list(craft.BOATS.values()) + list(craft.AIRCRAFT.values())} - {""}:
        assert s in sfx.SOUNDS and s in sfx.LOOPING


@pytest.mark.parametrize("kind", ["highwing", "airliner", "floatplane", "utility_heli", "vtol", "airship"])
def test_autopilot(kind):
    water = craft.AIRCRAFT[kind]["lands_on"] == "water"
    f = craft.Flight(kind, ground=lambda x, z: (0.0, water), wind=(2.0, 1.0))
    for i in range(30 * 120):
        f.step(1 / 30, **craft.autopilot(f, 120, 90 if i > 30 * 50 else None))
    assert f.state == "flying" and abs(f.altitude - 120) < 10 and abs(craft._wrap(f.yaw - 90)) < 5


def test_helm():
    sea = craft.Sea(0, 2, wind=(0, 8))
    for kind in ("tug", "dinghy", "submarine"):
        b = craft.Boat(kind, sea, heading=90)
        for _ in range(30 * 60):
            b.step(1 / 30, **craft.helm(b, 200, depth=20))
        assert abs(craft._wrap(b.heading - 200)) < 3 and b.speed > 2
    assert b.state == "submerged" and abs(b.depth - 20) < 1


def test_cli(tmp_path):
    import json
    import os
    import subprocess
    import sys
    out = subprocess.run([sys.executable, "-m", "procibattle", "craft", "--out", str(tmp_path), "--kinds",
                          "highwing,canoe", "--seconds", "20"], capture_output=True, text=True, check=True)
    assert "highwing" in out.stdout
    with open(os.path.join(tmp_path, "craft", "canoe_trace.json")) as fh:
        assert len(json.load(fh)["frames"]) == 200
    out = subprocess.run([sys.executable, "-m", "procibattle", "craft", "--list", "--era", "alien"],
                         capture_output=True, text=True, check=True)
    assert "bioskiff" in out.stdout
