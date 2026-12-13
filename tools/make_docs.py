"""Regenerate the images in docs/ (python tools/make_docs.py). Needs numpy."""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from procibattle import (buildings, damage, effects, emblems, faction, lod, pngio, props, registry,  # noqa: E402
                         render, terrain, texgen, ui, units)
from procibattle.mesh import Mesh, Model, compose, rot_y, translate  # noqa: E402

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

    engine_docs(land)
    kit_docs()
    kitbash_docs()
    construction_docs()
    voxel_docs()


def frame(img, info, clip, column=0, index=0):
    cw, ch = info["cell"]
    r = info["animations"][clip]["row"] + index
    return img[r * ch:(r + 1) * ch, column * cw:(column + 1) * cw]


def paste(dst, src, x, y):
    """Alpha-blend RGBA `src` onto RGB(A) `dst` with its top-left at (x, y), clipped."""
    h, w = src.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(float)
    a = s[..., 3:4] / 255
    d = dst[y0:y1, x0:x1, :3].astype(float)
    dst[y0:y1, x0:x1, :3] = (d * (1 - a) + s[..., :3] * a).astype(np.uint8)


def engine_docs(land):
    from procibattle import anim, tiles, views

    # side-view poses: one frame of every soldier clip, facing right, and two vehicles
    clips = anim.clips("soldier", "rifle")
    img, info = views.sheet(clips, land, "side", 40.0)
    picks = [("idle", 0), ("walk", 2), ("run", 3), ("aim", 0), ("crouch", 0), ("jump", 2), ("die", 5)]
    save("side_poses.png", grid([on_bg(frame(img, info, c, 0, i)) for c, i in picks], 7, 4))
    row = []
    for kind, v in (("tank", "medium"), ("plane", "fighter"), ("tank", "artillery")):
        img, info = views.sheet({"idle": anim.clips(kind, v)["idle"]}, land, "side", 18.0)
        row.append(frame(img, info, "idle"))
    h = max(r.shape[0] for r in row)
    strip = np.zeros((h + 8, sum(r.shape[1] + 8 for r in row) + 8, 3), np.uint8)
    strip[:] = BG
    x = 8
    for r in row:  # bottom-aligned, standing on one ground line
        paste(strip, r, x, h + 4 - r.shape[0])
        x += r.shape[1] + 8
    save("side_vehicles.png", strip)

    # tilesets: the first rows of the top-down and iso autotile sets
    td = tiles.tileset(32, "topdown")
    iso = tiles.tileset(64, "iso")
    save("tileset.png", on_bg(td["image"][:32 * 6]))

    # an iso map with units drawn on it, the way a game would
    m = terrain.generate(32, 2, "temperate", 3)
    base = tiles.render_layers(tiles.map_layers(m, iso), iso)
    canvas = on_bg(base)
    ppm = views.iso_ppm(64)
    sx, sy = m.starts[0]
    sheets = {}

    def put(kind, v, clip, column, index, cx, cy):
        if (kind, v) not in sheets:
            c = anim.clips(kind, v)
            sheets[kind, v] = views.sheet({clip: c[clip]}, land, "iso", ppm, shadow="under")
        img_, info_ = sheets[kind, v]
        px, py = tiles.iso_screen(cx, cy, 64, 32)
        px += m.size * 32
        ax, ay = info_["anchor"]
        paste(canvas, frame(img_, info_, clip, column, index), int(px - ax), int(py - ay))

    things = [("building", "hq", sx - 1, sy - 1), ("building", "barracks", sx + 5, sy - 3),
              ("building", "factory", sx - 5, sy + 4)]
    for p in m.props:
        if p["prop"] in ("pine", "oak", "bush", "rock") and abs(p["x"] - sx) < 12 and abs(p["y"] - sy) < 9:
            things.append(("prop", p["prop"], p["x"], p["y"]))
    things.sort(key=lambda t: t[2] + t[3])
    for kind, v, x, y in things:
        put(kind, v, "idle", 0, 0, x, y)
    for i, (kind, v, col) in enumerate([("tank", "medium", 1), ("tank", "medium", 1), ("tank", "artillery", 7)]):
        put(kind, v, "idle", col, 0, sx + 4 + i * 1.5, sy + 3 + i * 0.7)
    for i in range(5):
        put("soldier", "rifle", "walk", 7, i, sx + 2 + 0.5 * i, sy + 5.5)
    cx, cy = tiles.iso_screen(sx + 2, sy + 2, 64, 32)
    cx = int(cx + m.size * 32)
    x0, y0 = max(0, cx - 480), max(0, int(cy) - 270)
    save("iso_map.png", canvas[y0:y0 + 540, x0:x0 + 960])


def street_scene(seed=0):
    """A 5x5 block of road tiles with a crossroads, four buildings and some traffic."""
    world = Mesh()

    def put(asset, variant, x, z, turn=0.0, s=seed):
        world.merge(registry.build(asset, variant, s).world_mesh(), compose(translate(x, 0.0, z), rot_y(turn)))

    for i in range(5):
        for j in range(5):
            x, z = (i - 2) * 8.0, (j - 2) * 8.0
            if i == 2 and j == 2:
                put("roads/road", "cross", x, z)
            elif i == 2:
                put("roads/road", "crosswalk" if abs(j - 2) == 1 else "straight", x, z)
            elif j == 2:
                put("roads/road", "crosswalk" if abs(i - 2) == 1 else "straight", x, z, math.pi / 2)
            else:
                put("roads/road", "plaza", x, z)
    put("city/building", "office", -12.0, -12.0, 0.0, 1)
    put("city/building", "corner_shop", 12.0, -12.0, 0.0, 2)
    put("city/building", "apartment", -12.0, 12.0, math.pi, 0)
    put("city/building", "shop", 10.0, 12.0, 0.0, 3)
    put("city/bus_stop", "shelter", 10.0, 5.2, math.pi, 0)
    put("city/planter", "tree", 8.0, 14.0)
    put("city/car", "bus", 1.4, -10.0, 0.0, 1)
    put("city/car", "taxi", -1.4, 12.0, math.pi, 0)
    put("city/car", "sedan", 9.0, 1.4, math.pi / 2, 2)
    put("city/car", "van", -14.0, -1.4, -math.pi / 2, 3)
    for x, z, t in ((-4.6, -4.6, 0.0), (4.6, 4.6, math.pi)):
        put("roads/traffic_light", "pole", x, z, t)
    for x, z in ((-4.7, 10.0), (4.7, -14.0), (10.0, 4.7), (-14.0, -4.7)):
        put("roads/street_light", "modern", x, z)
    put("city/bench", "park", 4.8, 9.0, -math.pi / 2)
    put("city/hydrant", "red", -4.8, -9.0)
    put("city/bin", "litter", 4.8, 11.0)
    put("roads/sign", "stop", -4.8, 5.2)
    m = Model("street", {"atlas": "urban"})
    m.add("world", world)
    return m



def kit_docs():
    urban = texgen.atlas_image("urban", "blue", 64, layout="urban")
    flat = texgen.atlas_image("urban", "blue", 64, layout="urban", style="flat")
    save("urban_atlas.png", grid([texgen.atlas_image("urban", "blue", 32, layout="urban"),
                                  texgen.atlas_image("urban", "blue", 32, layout="urban", style="flat")], 2, 8))
    scene = street_scene()
    save("street.png", grid([render.render(scene, a, 640, 45, 38) for a in (urban, flat)], 2, 0))
    for kit, size in (("roads", 128), ("city", 128)):
        shots = [render.render(a.build(v, 1), urban, size, 35, 32, shadow="under")
                 for a in registry.assets(kit) for v in a.variants]
        save(f"{kit}.png", render.contact_sheet(shots, 10))


def site_scene():
    """A building site beside a road: a prefab placed from construction kit parts."""
    from procibattle import assembly as asm

    site = asm.scene("site", "urban")

    def put(name, asset, variant, x, z, turn=0.0, seed=0, **params):
        asm.place(site, registry.build(asset, variant, seed, **params), (x, 0.0, z), turn, name=name)

    for j in range(3):
        put(f"road{j}", "roads/road", "straight", 16.0, (j - 1) * 8.0)
    tiles = [["dirt_lot", "excavation", "mud"], ["gravel_pad", "foundation", "dirt_lot"]]
    for i, row in enumerate(tiles):
        for j, v in enumerate(row):
            put(f"ground{i}{j}", "construction/ground", v, i * 8.0, (j - 1) * 8.0)
    put("frame", "construction/frame", "concrete", -0.5, -9.5, 0.0, 0, floors=4, width=2, depth=1)
    put("scaffold", "construction/scaffold", "netted", -4.6, -6.6, 0.0, 0, bays=4, lifts=4)
    put("crane", "construction/tower_crane", "hammerhead", 5.0, -9.0, 2.4, 0, height=22.0, jib=22.0)
    put("excavator", "construction/machine", "excavator", -0.2, 5.0, math.pi * 1.1, 0)
    put("dumper", "construction/machine", "dump_truck", 9.5, 4.0, 0.4, 1)
    put("mixer", "construction/machine", "mixer_truck", 10.5, -2.5, math.pi, 0)
    put("loader", "construction/machine", "wheel_loader", -5.0, 4.5, -0.8, 0)
    put("dirt", "construction/pile", "dirt", -5.5, 9.5, 0.0, 0, size=4.0)
    put("gravel", "construction/pile", "gravel", 4.5, 10.0, 0.0, 1, size=3.0)
    put("office", "construction/cabin", "stacked_office", 9.5, -9.0, -math.pi / 2, 0)
    put("toilet", "construction/cabin", "toilet", 6.5, -11.0, 0.0, 0)
    for k, (v, x, z) in enumerate((("bricks", 3.0, -3.0), ("blocks", 4.4, -3.0), ("lumber", 5.5, -5.0),
                                   ("pipes", -6.0, -1.5), ("cable_drum", 2.0, -4.6))):
        put(f"stack{k}", "construction/stack", v, x, z, 0.4 * k, k)
    for k in range(6):
        put(f"fence{k}", "construction/fence", "temp_panel", -4.0 + k * 3.5, 12.2, 0.0, k)
    put("gate", "construction/fence", "gate", 12.0, 9.0, math.pi / 2, 0)
    put("lights", "construction/site_prop", "light_tower", -7.0, -1.0, 0.6, 0)
    put("sign", "construction/site_prop", "sign_board", 12.6, 2.0, math.pi / 2, 0)
    put("skip", "construction/site_prop", "skip", -7.5, 7.0, 1.2, 0)
    put("mixer_small", "construction/site_prop", "cement_mixer", 2.5, -1.5, 0.7, 0)
    return site


def construction_docs():
    urban = texgen.atlas_image("urban", "blue", 64, layout="urban")
    flat = texgen.atlas_image("urban", "blue", 64, layout="urban", style="flat")
    shots = [render.render(a.build(v, 0), urban, 160, 35, 30, shadow="under")
             for a in registry.assets("construction") for v in a.variants]
    save("construction.png", render.contact_sheet(shots, 10))
    site = site_scene()
    save("construction_site.png", grid([render.render(site, a, 720, 30, 38) for a in (urban, flat)], 2, 0))


def kitbash_yard():
    """A prefab built from kitbash parts: a shrine courtyard beside a workshop."""
    from procibattle import assembly as asm
    from procibattle.kits import kitbash as K

    yard = asm.scene("yard", "kitbash")
    asm.place(yard, K.greeble("industrial", 2, 6.0, 4.0, 0.25), (-3.0, 0.0, -1.0), name="floor")
    asm.place(yard, K.assembly("robot_arm", 0, 1.3), (-4.0, 0.04, -2.0), turn=0.6, name="arm")
    asm.place(yard, K.assembly("saw_arm", 1), (-1.5, 0.04, -2.2), turn=-0.4, name="saw")
    asm.place(yard, K.housing("generator", 0, 1.2), (-4.5, 0.04, 0.8), turn=1.57, name="gen")
    asm.place(yard, K.pipe("bundle", 0, 4.0), (-5.6, 0.3, -2.0), rot=(math.pi / 2, 0.0, 0.0), name="pipes")
    asm.place(yard, K.housing("tank", 1, 1.0), (-1.0, 0.04, 0.6), name="tank")
    col = K.column("fluted", 0, 3.0)
    for k, x in enumerate((1.5, 7.5)):
        asm.place(yard, col, (x, 0.0, -2.5), name=f"col{k}")
    asm.place(yard, K.column("broken", 0, 3.0), (9.5, 0.0, -2.5), name="ruin")
    asm.place(yard, K.arch("pointed", 0, 2.0), (4.5, 0.0, -2.5), name="arch")
    asm.place(yard, K.balustrade("railing", 0, 6.0), (1.5, 0.0, -3.6), name="rail")
    asm.place(yard, K.rune_stone("circle", 0, 1.2), (4.5, 0.0, 0.3), name="runes")
    asm.place(yard, K.crystal("floating", 0), (4.5, 0.0, 0.3), name="crystal")
    for k, x in enumerate((2.0, 7.0)):
        asm.place(yard, K.light("brazier", k), (x, 0.0, 1.5), name=f"fire{k}")
    asm.place(yard, K.banner("pole", 0), (8.6, 0.0, 0.5), name="banner")
    return yard


def kitbash_docs():
    textured = texgen.atlas_image(layout="kitbash", tile=64)
    shots = [render.render(a.build(v, 0), textured, 112, 35, 30, shadow="under")
             for a in registry.assets("kitbash") if a.name not in ("assembly",) for v in a.variants]
    save("kitbash.png", render.contact_sheet(shots, 14))
    from procibattle.kits import kitbash as K
    save("kitbash_assemblies.png", render.contact_sheet(
        [render.render(K.assembly(v, 0), textured, 220, 50, 22, shadow="under") for v in K.ASSEMBLIES], 6))
    yard = kitbash_yard()
    styles = [texgen.atlas_image(layout="kitbash", tile=64, style=st) for st in ("textured", "flat", "clay")]
    save("kitbash_yard.png", grid([render.render(yard, a, 520, 40, 34) for a in styles], 3, 0))
    save("kitbash_atlas.png", grid([texgen.atlas_image(layout="kitbash", tile=32, style=st)
                                    for st in ("textured", "flat", "clay")], 3, 8))


def voxel_docs():
    """Each model beside its 32 voxels-per-metre version, and a close-up."""
    from procibattle import voxel
    shots, close = [], None
    for aid, v in (("construction/machine", "excavator"), ("construction/cabin", "site_office"),
                   ("construction/site_prop", "light_tower"), ("city/car", "hatchback"),
                   ("kitbash/arch", "pointed"), ("rts/tank", "heavy")):
        a = registry.get(aid)
        model = a.build(v, 0)
        img = texgen.atlas_image("woodland", "blue", 64, layout=a.layout)
        vm, png = voxel.voxel_model(model, img, 32)
        pal = _png_image(png)
        shots += [render.render(model, img, 240, 35, 30, shadow="under"),
                  render.render(vm, pal, 240, 35, 30, shadow="under")]
        if v == "excavator":
            big = render.render(vm, pal, 1200, 35, 30)
            close = on_bg(big[330:630, 300:900])
    save("voxel.png", render.contact_sheet(shots, 6))
    save("voxel_closeup.png", close)


def _png_image(png):
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "p.png")
        with open(path, "wb") as f:
            f.write(png)
        return pngio.read_png(path)


if __name__ == "__main__":
    if sys.argv[1:] == ["kits"]:
        kit_docs()
        kitbash_docs()
        construction_docs()
        voxel_docs()
    else:
        main()
