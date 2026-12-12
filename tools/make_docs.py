"""Regenerate the images in docs/ (python tools/make_docs.py). Needs numpy."""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from procibattle import (buildings, damage, effects, emblems, faction, lod, pngio, props, render,  # noqa: E402
                         terrain, texgen, ui, units)

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")
BG = (46, 50, 56)


def save(name, img):
    path = os.path.join(DOCS, name)
    pngio.write_png(path, img)
    print("wrote", os.path.normpath(path), img.shape[1], "x", img.shape[0])


def on_bg(img, bg=BG):
    a = img[:, :, 3:4] / 255.0
    return (img[:, :, :3] * a + np.array(bg) * (1 - a)).astype(np.uint8)


def grid(images, columns, pad=0, bg=BG):
    h = max(i.shape[0] for i in images)
    w = max(i.shape[1] for i in images)
    rows = (len(images) + columns - 1) // columns
    out = np.zeros((rows * (h + pad) + pad, columns * (w + pad) + pad, 3), np.uint8)
    out[:] = bg
    for k, im in enumerate(images):
        r, c = divmod(k, columns)
        im = on_bg(im, bg) if im.shape[2] == 4 else im
        y = pad + r * (h + pad) + (h - im.shape[0]) // 2
        x = pad + c * (w + pad) + (w - im.shape[1]) // 2
        out[y:y + im.shape[0], x:x + im.shape[1]] = im
    return out


def main():
    os.makedirs(DOCS, exist_ok=True)
    land = texgen.atlas_image("woodland", "blue", 64)
    navy = texgen.atlas_image("navy", "blue", 64)

    # every unit
    shots = []
    for kind, (_, variants) in units.UNITS.items():
        for v in variants:
            shots.append(render.render(units.build(kind, v, 1), navy if kind == "boat" else land, 160, 35, 30))
    save("units.png", render.contact_sheet(shots, 6))

    # atlases: the 8x8 layout in three schemes / teams
    save("atlases.png", grid([texgen.atlas_image(s, t, 32) for s, t in
                              (("woodland", "blue"), ("desert", "red"), ("arctic", "purple"))], 3, 8))

    # world textures
    save("world.png", grid([texgen.world_texture(n, 128, 0) for n in texgen.WORLD_TEXTURES], 7, 4))

    # sprite sheets
    tank = units.build("tank", "medium", 2)
    save("tank_sheet.png", on_bg(render.sprite_sheet([tank], land, 8, 96, shadow="under")))
    soldier = [units.build("soldier", "rifle", 0, pose="walk", phase=p / 4) for p in range(4)]
    save("soldier_sheet.png", on_bg(render.sprite_sheet(soldier, land, 8, 64)))

    # buildings, then the construction stages and ruin of one
    shots = [render.render(buildings.build(b, 0), land, 160, 35, 32) for b in buildings.BUILDINGS]
    save("buildings.png", render.contact_sheet(shots, 6))
    stage_models = [m for _, m in buildings.stages("factory", 0)]
    c, r = render.bounding_sphere(render.model_arrays(stage_models[-2])[0])
    save("building_stages.png", render.contact_sheet(
        [render.render(m, land, 160, 35, 32, centre=c, radius=r) for m in stage_models], 5))

    # props
    shots = [render.render(props.build(p, 1), land, 112, 35, 30, shadow="under") for p in props.PROPS]
    save("props.png", render.contact_sheet(shots, 8))

    # LOD chain and wreck
    heavy = units.build("tank", "heavy", 3)
    c, r = render.bounding_sphere(render.model_arrays(heavy)[0])
    chain = lod.lod_chain(heavy, (1.0, 0.5, 0.25))
    dam = damage.damaged_atlas(land, 0.65)
    row = [render.render(m, land, 160, 35, 30, centre=c, radius=r) for m in chain]
    row.append(render.render(damage.wreck(heavy, 3), dam, 160, 35, 30, centre=c, radius=r))
    save("lod_wreck.png", render.contact_sheet(row, 4))

    # effects: six frames of each
    rows = []
    for name in effects.EFFECTS:
        frames, info = effects.make(name, 64, 0)
        pick = [frames[int(i * (len(frames) - 1) / 5)] for i in range(6)] if len(frames) > 1 else frames * 1
        rows.extend(pick + [np.zeros((64, 64, 4), np.uint8)] * (6 - len(pick)))
    save("effects.png", grid(rows, 6, 2, bg=(30, 32, 36)))

    # emblems and flags
    ims = []
    for s in range(8):
        e, spec = emblems.emblem(s, size=96)
        ims.append(e)
        ims.append(emblems.flag(s, width=96, spec=spec)[0])
    save("emblems.png", grid(ims, 8, 6))

    # maps: minimaps of every style, and one colour map
    ims = []
    for i, style in enumerate(terrain.STYLES):
        m = terrain.generate(128, (2, 4, 3, 2, 4, 2)[i], style, seed=i + 1)
        ims.append(m.minimap(2))
        if style == "temperate":
            colour = m.colour_map(4)
    save("maps.png", grid(ims, 3, 4))
    save("map_colour.png", colour)

    # UI kit and portraits
    th = ui.theme("red")
    save("ui.png", ui.kit_preview(ui.hud_kit(th), columns=12))
    red = texgen.atlas_image("woodland", "red", 64)
    em, _ = emblems.emblem(3, size=64)
    row = [ui.portrait(units.build("soldier", v, 0), red, 96, th) for v in ("rifle", "officer")]
    row += [ui.portrait(units.build("tank", "heavy", 0), red, 96, th),
            ui.build_icon(buildings.build("factory", 0), red, 96, th, hotkey="F", emblem_img=em),
            ui.build_icon(units.build("plane", "bomber", 0), red, 96, th, hotkey="B"),
            ui.build_icon(units.build("tank", "artillery", 0), red, 96, th, hotkey="A", state="disabled")]
    save("portraits.png", grid(row, 6, 4))

    # factions
    save("factions.png", grid([faction.card(faction.generate(s))[:, :, :3] for s in (0, 1)], 1, 0))


if __name__ == "__main__":
    main()
