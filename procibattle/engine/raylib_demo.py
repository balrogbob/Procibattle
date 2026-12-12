"""raylib demo for a procibattle bundle (python -m procibattle export --target raylib).

    pip install raylib
    python raylib_demo.py              # 3D: animated units (SPACE: next animation)
    python raylib_demo.py --2d         # 2D: isometric map with an animated sprite

Run it from inside the bundle folder. The same files work from C: the
sprites/*.h, tiles/*.h and maps/*.h headers hold the frame rectangles,
animation tables and tile arrays.
"""

import argparse
import json
import os

import pyray as rl

HERE = os.path.dirname(os.path.abspath(__file__))


def demo_3d(frames, shot):
    rl.init_window(1024, 600, "procibattle - raylib 3D")
    cam = rl.Camera3D((15, 10, 15), (0, 1, 0), (0, 1, 0), 40, rl.CAMERA_PERSPECTIVE)
    entries = []
    layout = {"soldier_rifle": (-7.0, 0, 2.0), "soldier_rocket": (-5.5, 0, 2.0), "tank_medium": (0.0, 0, 0.0),
              "plane_prop": (8.0, 2.0, 0.0)}
    for name, pos in layout.items():
        path = os.path.join(HERE, "models", f"{name}.glb")
        if not os.path.exists(path):
            continue
        model = rl.load_model(path)
        count = rl.ffi.new("int *")
        anims = rl.load_model_animations(path, count)
        names = [rl.ffi.string(anims[k].name).decode() for k in range(count[0])]
        entries.append({"model": model, "anims": anims, "names": names, "pos": pos,
                        "scale": 0.5 if name.startswith("plane") else 1.0,
                        "current": next((names.index(c) for c in ("walk", "fly") if c in names), 0), "frame": 0})
    for n in range(frames or 10 ** 9):
        if rl.window_should_close():
            break
        if rl.is_key_pressed(rl.KEY_SPACE):
            for e in entries:
                e["current"] = (e["current"] + 1) % len(e["names"])
        rl.update_camera(cam, rl.CAMERA_ORBITAL)
        for e in entries:
            a = e["anims"][e["current"]]
            e["frame"] = (e["frame"] + 1) % max(a.keyframeCount, 1)
            rl.update_model_animation(e["model"], a, e["frame"])
        rl.begin_drawing()
        rl.clear_background((46, 50, 56, 255))
        rl.begin_mode_3d(cam)
        rl.draw_grid(20, 1.0)
        for e in entries:
            rl.draw_model(e["model"], e["pos"], e["scale"], rl.WHITE)
        rl.end_mode_3d()
        rl.draw_text("SPACE: next animation  " + "  ".join(e["names"][e["current"]] for e in entries), 10, 10, 20,
                     rl.RAYWHITE)
        rl.end_drawing()
    if shot:
        rl.take_screenshot(shot)
    rl.close_window()


def demo_2d(frames, shot):
    with open(os.path.join(HERE, "maps", "temperate_iso.json")) as f:
        world = json.load(f)
    with open(os.path.join(HERE, "tiles", "terrain_iso.json")) as f:
        ts = json.load(f)
    with open(os.path.join(HERE, "sprites", "iso", "tank_medium.json")) as f:
        sheet = json.load(f)
    rl.init_window(1024, 600, "procibattle - raylib 2D")
    tiles_tex = rl.load_texture(os.path.join(HERE, "tiles", ts["image"]))
    tank_tex = rl.load_texture(os.path.join(HERE, "sprites", "iso", sheet["image"]))
    tw, th, cols, n = world["tile_width"], world["tile_height"], ts["columns"], world["height"]

    def to_screen(x, y):
        return (x - y) * tw / 2 + n * tw / 2, (x + y) * th / 2

    start = world["objects"][0]
    cx, cy = to_screen(start["x"], start["y"])
    cam = rl.Camera2D((512, 300), (cx, cy), 0, 1)
    for i in range(frames or 10 ** 9):
        if rl.window_should_close():
            break
        rl.begin_drawing()
        rl.clear_background((20, 22, 26, 255))
        rl.begin_mode_2d(cam)
        for layer in world["layers"]:
            for y, row in enumerate(layer["data"]):
                for x, t in enumerate(row):
                    if t >= 0:
                        sx, sy = to_screen(x, y)
                        src = rl.Rectangle((t % cols) * tw, (t // cols) * th, tw, th)
                        rl.draw_texture_rec(tiles_tex, src, (sx - tw / 2, sy), rl.WHITE)
        cw, ch = sheet["cell"]
        col = (i // 20) % len(sheet["columns"])  # turn slowly through the directions
        src = rl.Rectangle(col * cw, 0, cw, ch)
        tx, ty = to_screen(start["x"] + 2, start["y"] + 2)
        rl.draw_texture_rec(tank_tex, src, (tx - sheet["anchor"][0], ty - sheet["anchor"][1]), rl.WHITE)
        rl.end_mode_2d()
        rl.end_drawing()
    if shot:
        rl.take_screenshot(shot)
    rl.close_window()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--2d", dest="two_d", action="store_true")
    p.add_argument("--frames", type=int, default=0, help="run this many frames then quit (for testing)")
    p.add_argument("--screenshot")
    a = p.parse_args()
    (demo_2d if a.two_d else demo_3d)(a.frames, a.screenshot)
