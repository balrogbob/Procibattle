"""Regenerate the images in docs/ (python tools/make_docs.py). Needs numpy."""

import glob
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from procibattle import (buildings, figure, damage, effects, emblems, faction, lod, pngio, props, recipe,  # noqa: E402
                         registry, render, terrain, texgen, ui, units)
from procibattle.mesh import Mesh, Model, compose, rot_y, translate  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DOCS = os.path.join(ROOT, "docs")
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

    effects_sheet()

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
    towns_docs()
    wilds_docs()
    coast_docs()
    frost_docs()
    railway_docs()
    jungle_docs()
    upland_docs()
    ember_docs()
    pagoda_docs()
    bazaar_docs()
    works_docs()
    venues_docs()
    farming_docs()
    undersea_docs()
    pets_docs()
    fonts_docs()
    icons_docs()
    sportsgear_docs()
    instruments_docs()
    cockpits_docs()
    cave_docs()
    salvage_docs()
    heritage_docs()
    pennant_docs()
    arcade_docs()
    warfront_docs()
    leisure_docs()
    food_docs()
    gapfill_docs()
    cyber_docs()
    folk_docs()
    creature_docs()
    fps_docs()
    interior_docs()
    weather_docs()
    nav_docs()
    landscape_docs()
    recipes_docs()
    voxel_docs()
    shields_docs()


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


def _scene(name, layout, items):
    """A scene from (name, asset, variant, x, z, turn, seed, params) rows."""
    from procibattle import assembly as asm

    sc = asm.scene(name, layout)
    for row in items:
        nm, asset, variant, x, z, turn, seed = row[:7]
        params = row[7] if len(row) > 7 else {}
        y = params.pop("y", 0.0)
        asm.place(sc, registry.build(asset, variant, seed, **params), (x, y, z), turn, name=nm)
    return sc


def suburb_scene():
    """A suburban street: houses on lots either side of a road, cars and yard props."""
    pi = math.pi
    rows = [(f"road{i}", "roads/road", "straight", x, 0.0, pi / 2, 0) for i, x in enumerate(range(-16, 17, 8))]
    lots = {(-8, -8): "driveway", (0, -8): "front_walk", (16, -8): "front_walk", (-16, -16): "patio",
            (8, -16): "garden", (-16, 8): "front_walk", (8, 16): "garden"}
    for x in range(-16, 17, 8):
        for z in (-16, -8, 8, 16):
            v = lots.get((x, z), "lawn")
            rows.append((f"lot{x}_{z}", "suburbs/lot", v, float(x), float(z), 0.0 if z < 0 else pi, x + z))
    rows += [("ranch", "suburbs/house", "ranch", -12.0, -13.0, 0.0, 1),
             ("cape", "suburbs/house", "cape", 0.0, -13.0, 0.0, 2),
             ("two_storey", "suburbs/house", "two_storey", 16.0, -13.5, 0.0, 3),
             ("bungalow", "suburbs/house", "bungalow", -16.0, 13.0, pi, 4),
             ("town_a", "suburbs/house", "townhouse", 6.0, 12.0, pi, 5),
             ("town_b", "suburbs/house", "townhouse", 12.0, 12.0, pi, 6),
             ("car", "city/car", "sedan", -8.0, -6.0, 0.0, 2), ("car2", "city/car", "hatchback", 1.6, 1.6, pi / 2, 1),
             ("mail0", "suburbs/yard_prop", "mailbox", 1.2, -4.4, 0.0, 0),
             ("mail1", "suburbs/yard_prop", "mailbox", 17.2, -4.4, 0.0, 1),
             ("hoop", "suburbs/yard_prop", "basketball_hoop", -9.8, -4.8, pi, 0),
             ("play", "suburbs/yard_prop", "playset", 8.0, -18.0, 0.0, 0),
             ("bbq", "suburbs/yard_prop", "bbq", -15.0, -17.5, 0.0, 0),
             ("patio", "suburbs/yard_prop", "patio_set", -17.0, -16.5, 0.0, 0),
             ("tramp", "suburbs/yard_prop", "trampoline", -16.0, 19.0, 0.0, 0)]
    # the cape's front fence: a run either side of a gate across its path
    rows += [("picket0", "suburbs/fence", "picket", -4.0, -4.3, 0.0, 0, {"length": 3.3}),
             ("gate", "suburbs/fence", "picket_gate", -0.7, -4.3, 0.0, 0),
             ("picket1", "suburbs/fence", "picket", 0.7, -4.3, 0.0, 1, {"length": 3.3})]
    rows.append(("hedge", "suburbs/fence", "hedge", 9.0, -4.6, 0.0, 0, {"length": 6.0}))
    return _scene("suburb", "urban", rows)


def western_scene():
    """A frontier main street: false fronts on boardwalks either side, wagons in the dust."""
    pi = math.pi
    rows = [(f"street{i}", "western/street", "ruts" if i != 2 else "crossing", float(x), 0.0, pi / 2, i)
            for i, x in enumerate(range(-16, 17, 8))]
    for i, x in enumerate(range(-16, 17, 8)):
        for z in (-8.0, 8.0):
            rows.append((f"dirt{i}{z}", "western/street", "dirt", float(x), z, 0.0, i + 7))
    # the tall buildings across the street, the low stores on the near side
    rows += [("saloon", "western/building", "saloon", -15.0, -13.4, 0.0, 0),
             ("hotel", "western/building", "hotel", -3.5, -13.4, 0.0, 1),
             ("bank", "western/building", "bank", 8.0, -10.5, 0.0, 0),
             ("barber", "western/building", "barber", 16.5, -11.4, 0.0, 2),
             ("sheriff", "western/building", "sheriff", -14.0, 11.0, pi, 0),
             ("store", "western/building", "general_store", -3.0, 11.4, pi, 1),
             ("assayer", "western/building", "assayer", 6.5, 11.4, pi, 0),
             ("wagon", "western/wagon", "covered_wagon", -4.0, 1.2, pi / 2, 0),
             ("buckboard", "western/wagon", "buckboard", 9.0, -1.6, -pi / 2, 1),
             ("hitch", "western/prop", "hitching_post", -12.0, -3.4, 0.0, 0),
             ("trough", "western/prop", "trough", -7.0, -3.4, 0.0, 0),
             ("barrels", "western/prop", "barrel", 2.6, -5.2, 0.0, 2, {"y": 0.5}),
             ("wanted", "western/prop", "wanted_board", 12.0, 4.6, pi, 0),
             ("lamp0", "western/prop", "street_lamp", -18.0, -3.6, 0.0, 0),
             ("lamp1", "western/prop", "street_lamp", 6.0, 3.6, pi, 0),
             ("tower", "western/prop", "water_tower", 16.0, 11.0, 0.3, 0)]
    return _scene("western", "rustic", rows)


def medieval_scene():
    """A village square inside the town wall: tavern, cottage, smithy, chapel, a well and stalls."""
    pi = math.pi
    rows = []
    for i, x in enumerate(range(-16, 17, 8)):
        for j, z in enumerate(range(-16, 17, 8)):
            if (x, z) == (0, 0):
                v = "square"
            elif abs(x) <= 8 and abs(z) <= 8:
                v = "cobble"
            elif x == 0:
                v = "path"
            else:
                v = "grass"
            rows.append((f"g{i}{j}", "medieval/ground", v, float(x), float(z), 0.0, i * 5 + j))
    rows += [("tavern", "medieval/building", "tavern", 0.0, -9.0, 0.0, 0),
             ("townhouse", "medieval/building", "townhouse", -11.0, -9.5, 0.0, 1),
             ("cottage", "medieval/building", "cottage", -11.0, 2.0, pi / 2, 2),
             ("smithy", "medieval/building", "smithy", 10.5, 0.0, -pi / 2, 0),
             ("chapel", "medieval/building", "chapel", 0.0, 12.0, pi, 0),
             ("tower", "medieval/building", "watch_tower", 15.0, -11.0, 0.0, 0),
             ("well", "medieval/prop", "well", 0.0, 0.0, 0.3, 0, {"y": 0.25}),
             ("stall0", "medieval/prop", "market_stall", -4.0, 3.5, pi, 0),
             ("stall1", "medieval/prop", "market_stall", 4.0, 3.5, pi, 1),
             ("cart", "medieval/cart", "hay_cart", -5.0, -2.5, 1.2, 0),
             ("barrels", "medieval/prop", "barrel", 5.0, -3.0, 0.0, 2),
             ("hay", "medieval/prop", "haystack", 16.0, 8.0, 0.0, 0),
             ("sign", "medieval/prop", "hanging_sign", -6.5, 8.0, 0.0, 3),
             ("banner", "medieval/prop", "banner", 6.5, -3.5, 0.0, 0)]
    for k, x in enumerate((-4.5, -12.5)):
        rows.append((f"wall_w{k}", "medieval/town_wall", "straight", x, -18.0, pi, k))
    for k, x in enumerate((12.5, 20.5)):
        rows.append((f"wall_e{k}", "medieval/town_wall", "straight", x, -18.0, pi, k))
    rows.append(("gate", "medieval/town_wall", "gate", 4.5, -18.0, pi, 0))
    return _scene("village", "rustic", rows)


def towns_docs():
    urban = texgen.atlas_image("urban", "blue", 64, layout="urban")
    urban_flat = texgen.atlas_image("urban", "blue", 64, layout="urban", style="flat")
    rustic = texgen.atlas_image(layout="rustic", tile=64)
    rustic_flat = texgen.atlas_image(layout="rustic", tile=64, style="flat")
    save("rustic_atlas.png", grid([texgen.atlas_image(layout="rustic", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))
    for kit, atl, cols in (("suburbs", urban, 9), ("town", urban, 9), ("western", rustic, 9),
                           ("medieval", rustic, 9)):
        shots = [render.render(a.build(v, 0), atl, 160, 35, 30, shadow="under")
                 for a in registry.assets(kit) for v in a.variants]
        save(f"{kit}.png", render.contact_sheet(shots, cols))
    for name, build, atlases in (("suburb_street", suburb_scene, (urban, urban_flat)),
                                 ("western_street", western_scene, (rustic, rustic_flat)),
                                 ("medieval_village", medieval_scene, (rustic, rustic_flat))):
        scene = build()
        elevation = 48 if name == "western_street" else 38      # look down into the street
        save(f"{name}.png", grid([render.render(scene, a, 720, 35, elevation) for a in atlases], 2, 0))


def wilds_docs():
    wilds = texgen.atlas_image(layout="wilds", tile=64)
    wilds_flat = texgen.atlas_image(layout="wilds", tile=64, style="flat")
    save("wilds_atlas.png", grid([texgen.atlas_image(layout="wilds", tile=32, style=st)
                                  for st in ("textured", "flat")], 2, 8))
    for kit in ("forest", "desert"):
        shots = [render.render(a.build(v, 0), wilds, 160, 35, 28, shadow="under")
                 for a in registry.assets(kit) if a.name != "patch" for v in a.variants]
        save(f"{kit}.png", render.contact_sheet(shots, 10))
    # the same four trees, a bush and a rock through the year
    seasons = []
    for season in ("spring", "summer", "autumn", "winter"):
        for aid, v in (("forest/tree", "oak"), ("forest/tree", "birch"), ("forest/tree", "maple"),
                       ("forest/tree", "spruce"), ("forest/bush", "berry"), ("forest/rock", "mossy")):
            seasons.append(render.render(registry.build(aid, v, 1, season=season), wilds, 150, 35, 24, shadow="under"))
    save("forest_seasons.png", render.contact_sheet(seasons, 6))
    # scattered patches, textured and flat
    patches = [("forest/patch", "woodland", {}), ("forest/patch", "clearing", {"season": "autumn"}),
               ("forest/patch", "pine_forest", {"season": "winter"}), ("desert/patch", "cactus_flats", {}),
               ("desert/patch", "oasis", {}), ("desert/patch", "canyon", {})]
    shots = [render.render(registry.build(aid, v, 1, size=32, **kw), wilds, 480, 35, 40) for aid, v, kw in patches]
    save("wilds_patches.png", grid(shots, 3, 0))
    swamp = registry.build("forest/patch", "swamp", 2, size=40)
    dunes = registry.build("desert/patch", "dunes", 2, size=40)
    save("wilds_flat.png", grid([render.render(sc, wilds_flat, 600, 35, 40) for sc in (swamp, dunes)], 2, 0))


def coast_docs():
    coast = texgen.atlas_image(layout="coast", tile=64)
    save("coast_atlas.png", grid([texgen.atlas_image(layout="coast", tile=32, style=st)
                                  for st in ("textured", "flat")], 2, 8))
    for name, assets in (("coast_sea", ("fish", "creature")), ("coast_reef", ("coral", "seaweed", "seabed")),
                         ("coast_shore", ("wreck", "beach", "structure"))):
        shots = [render.render(a.build(v, 0), coast, 160, 35, 22, shadow="under")
                 for a in registry.assets("coast") if a.name in assets for v in a.variants]
        save(f"{name}.png", render.contact_sheet(shots, 8))
    patches = [("reef", 1), ("kelp_forest", 1), ("beach", 1), ("rocky_shore", 1), ("wreck_site", 0)]
    shots = [render.render(registry.build("coast/patch", v, s, size=32), coast, 480, 35, 40) for v, s in patches]
    save("coast_patches.png", grid(shots, 3, 0))


def frost_docs():
    frost = texgen.atlas_image(layout="frost", tile=64)
    folk = texgen.atlas_image(layout="folk", tile=64)
    save("frost_atlas.png", grid([texgen.atlas_image(layout="frost", tile=32, style=st)
                                  for st in ("textured", "flat")], 2, 8))
    shots = [render.render(a.build(v, 0), frost, 160, 35, 22, shadow="under")
             for a in registry.assets("frost") if a.name in ("tree", "ice", "snow", "camp") for v in a.variants]
    save("frost.png", render.contact_sheet(shots, 9))
    shots = [render.render(registry.build("frost/animal", v, 0), folk, 160, 35, 22, shadow="under")
             for v in registry.get("frost/animal").variants]
    save("frost_animals.png", render.contact_sheet(shots, 7))
    shots = [render.render(a.build(v, 1), frost, 200, 35, 22, shadow="under")
             for a in registry.assets("norse") if a.name != "patch" for v in a.variants]
    save("norse.png", render.contact_sheet(shots, 8))
    patches = [("frost/patch", "snow_forest", 0, 32), ("frost/patch", "frozen_lake", 1, 32),
               ("frost/patch", "glacier", 0, 32), ("norse/patch", "village", 0, 48),
               ("norse/patch", "farmstead", 0, 40), ("norse/patch", "harbour", 0, 48)]
    shots = [render.render(registry.build(aid, v, s, size=sz), frost, 480, 35, 40) for aid, v, s, sz in patches]
    save("frost_patches.png", grid(shots, 3, 0))


def railway_docs():
    rail = texgen.atlas_image(layout="railway", tile=64)
    save("railway_atlas.png", grid([texgen.atlas_image(layout="railway", tile=32, style=st)
                                    for st in ("textured", "flat")], 2, 8))
    shots = [render.render(registry.build("railway/track", v, 0), rail, 200, 35, 22, shadow="under")
             for v in registry.get("railway/track").variants]
    save("railway_track.png", render.contact_sheet(shots, 9))
    shots = [render.render(a.build(v, 0), rail, 200, 35, 22, shadow="under")
             for a in registry.assets("railway") if a.name in ("loco", "car") for v in a.variants]
    save("railway_stock.png", render.contact_sheet(shots, 8))
    shots = [render.render(a.build(v, 0), rail, 160, 35, 22, shadow="under")
             for a in registry.assets("railway") if a.name in ("station", "prop") for v in a.variants]
    save("railway_lineside.png", render.contact_sheet(shots, 9))
    trains = [render.render(registry.build("railway/train", v, 0, cars=3), rail, 320, 35, 18, shadow="under")
              for v in registry.get("railway/train").variants]
    save("railway_trains.png", render.contact_sheet(trains, 3))
    shots = [render.render(registry.build("railway/patch", v, 0, size=48), rail, 480, 35, 40)
             for v in registry.get("railway/patch").variants]
    save("railway_patches.png", grid(shots, 2, 0))


def jungle_docs():
    jung = texgen.atlas_image(layout="jungle", tile=64)
    folk = texgen.atlas_image(layout="folk", tile=64)
    save("jungle_atlas.png", grid([texgen.atlas_image(layout="jungle", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))

    def shots(kits, names, size, skip=()):
        return [render.render(a.build(v, 1), folk if a.layout == "folk" else jung, size, 35, 22, shadow="under")
                for k in kits for a in registry.assets(k) if a.name in names for v in a.variants if v not in skip]
    save("jungle_trees.png", render.contact_sheet(shots(("jungle", "swamp"), ("tree",), 220), 6))
    save("jungle_plants.png", render.contact_sheet(shots(("jungle", "swamp"), ("plant",), 140, ("duckweed",)), 9))
    save("jungle_ruins.png", render.contact_sheet(shots(("jungle",), ("ruin", "camp"), 180), 7))
    save("jungle_wildlife.png", render.contact_sheet(shots(("jungle", "swamp"), ("animal", "critter"), 140), 9))
    save("swamp_buildings.png", render.contact_sheet(shots(("swamp",), ("structure", "prop"), 160), 8))
    patches = [render.render(registry.build(aid, v, 0, size=40), jung, 400, 35, 40)
               for aid in ("jungle/patch", "swamp/patch") for v in registry.get(aid).variants]
    save("jungle_patches.png", grid(patches, 5, 0))


def upland_docs():
    up = texgen.atlas_image(layout="upland", tile=64)
    save("upland_atlas.png", grid([texgen.atlas_image(layout="upland", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))

    def shots(kits, names, size, elevation=22, seed=1):
        return [render.render(a.build(v, seed), up, size, 35, elevation, shadow="under")
                for k in kits for a in registry.assets(k) if a.name in names for v in a.variants]
    save("grassland_trees.png", render.contact_sheet(shots(("grassland",), ("tree", "plant"), 170), 6))
    save("grassland_camp.png", render.contact_sheet(shots(("grassland",), ("feature", "camp"), 180, 25), 7))
    save("upland_wildlife.png", render.contact_sheet(shots(("grassland", "mountain"), ("animal",), 150), 8))
    save("mountain_peaks.png", render.contact_sheet(shots(("mountain",), ("peak",), 300, 25), 4))
    save("mountain_rock.png", render.contact_sheet(shots(("mountain",), ("rock", "structure"), 180, 25), 7))
    save("mountain_trees.png", render.contact_sheet(shots(("mountain",), ("tree", "plant"), 160), 6))
    patches = [render.render(registry.build(aid, v, 0, size=40), up, 400, 35, 40)
               for aid in ("grassland/patch", "mountain/patch") for v in registry.get(aid).variants]
    save("upland_patches.png", grid(patches, 4, 0))


def ember_docs():
    em = texgen.atlas_image(layout="ember", tile=64)
    save("ember_atlas.png", grid([texgen.atlas_image(layout="ember", tile=32, style=st)
                                  for st in ("textured", "flat")], 2, 8))

    def shots(kits, names, size, elevation=22, seed=1):
        return [render.render(a.build(v, seed), em, size, 35, elevation, shadow="under")
                for k in kits for a in registry.assets(k) if a.name in names for v in a.variants]
    save("volcanic_peaks.png", render.contact_sheet(shots(("volcanic",), ("peak",), 300, 25), 4))
    save("volcanic_vents.png", render.contact_sheet(shots(("volcanic",), ("rock", "vent"), 170, 25), 7))
    save("volcanic_life.png", render.contact_sheet(shots(("volcanic",), ("tree", "plant", "structure"), 160), 8))
    save("stepped_monuments.png", render.contact_sheet(shots(("stepped",), ("monument",), 280, 28), 3))
    save("stepped_city.png", render.contact_sheet(shots(("stepped",), ("building", "prop"), 170, 25), 8))
    save("stepped_plants.png", render.contact_sheet(shots(("stepped",), ("tree", "plant"), 170), 7))
    patches = [render.render(registry.build(aid, v, 0, size=48), em, 400, 35, 40)
               for aid in ("volcanic/patch", "stepped/patch") for v in registry.get(aid).variants]
    save("ember_patches.png", grid(patches, 5, 0))


def pagoda_docs():
    pg = texgen.atlas_image(layout="pagoda", tile=64)
    save("pagoda_atlas.png", grid([texgen.atlas_image(layout="pagoda", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))

    def shots(names, size, elevation=22, seed=1):
        return [render.render(a.build(v, seed), pg, size, 35, elevation, shadow="under")
                for a in registry.assets("eastern") if a.name in names for v in a.variants]
    save("eastern_buildings.png", render.contact_sheet(shots(("building", "structure"), 220, 25), 6))
    save("eastern_garden.png", render.contact_sheet(shots(("prop",), 150, 25), 8))
    save("eastern_plants.png", render.contact_sheet(shots(("tree", "plant", "animal"), 160), 7))
    patches = [render.render(registry.build("eastern/patch", v, 0, size=48), pg, 400, 35, 40)
               for v in registry.get("eastern/patch").variants]
    save("eastern_patches.png", grid(patches, 5, 0))


def bazaar_docs():
    bz = texgen.atlas_image(layout="bazaar", tile=64)
    save("bazaar_atlas.png", grid([texgen.atlas_image(layout="bazaar", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))

    def shots(names, size, elevation=22, seed=1):
        return [render.render(a.build(v, seed), bz, size, 35, elevation, shadow="under")
                for a in registry.assets("bazaar") if a.name in names for v in a.variants]
    save("bazaar_buildings.png", render.contact_sheet(shots(("building", "structure"), 220, 25), 5))
    save("bazaar_market.png", render.contact_sheet(shots(("stall", "prop"), 160, 25), 8))
    save("bazaar_living.png", render.contact_sheet(shots(("tree", "plant", "animal"), 160), 7))
    patches = [render.render(registry.build("bazaar/patch", v, 0, size=48), bz, 400, 35, 40)
               for v in registry.get("bazaar/patch").variants]
    save("bazaar_patches.png", grid(patches, 5, 0))


def works_docs():
    wk = texgen.atlas_image(layout="works", tile=64)
    save("works_atlas.png", grid([texgen.atlas_image(layout="works", tile=32, style=st)
                                  for st in ("textured", "flat")], 2, 8))

    def shots(kit, names, size, elevation=25, seed=1, **params):
        return [render.render(a.build(v, seed, **params), wk, size, 35, elevation, shadow="under")
                for a in registry.assets(kit) if a.name in names for v in a.variants]

    def patches(kit, size, **params):
        return grid([render.render(registry.build(f"{kit}/patch", v, 0, size=size, **params), wk, 400, 35, 45)
                     for v in registry.get(f"{kit}/patch").variants], 5, 0)
    save("industrial_buildings.png", render.contact_sheet(shots("industrial", ("building", "structure"), 220), 6))
    save("industrial_props.png", render.contact_sheet(shots("industrial", ("prop",), 150), 10))
    save("industrial_patches.png", patches("industrial", 64))
    save("underground_pieces.png", render.contact_sheet(shots("underground", ("sewer", "metro"), 200, 45, roof=0), 6))
    save("underground_things.png", render.contact_sheet(shots("underground", ("train", "prop", "animal"), 150), 7))
    save("underground_patches.png", patches("underground", 48))
    save("military_buildings.png", render.contact_sheet(shots("military", ("building", "structure"), 200), 7))
    save("military_vehicles.png", render.contact_sheet(shots("military", ("vehicle",), 200), 5))
    save("military_props.png", render.contact_sheet(shots("military", ("prop",), 150), 7))
    save("military_patches.png", patches("military", 64))


def cave_docs():
    cav = texgen.atlas_image(layout="cave", tile=64)
    folk = texgen.atlas_image(layout="folk", tile=64)
    save("cave_atlas.png", grid([texgen.atlas_image(layout="cave", tile=32, style=st)
                                 for st in ("textured", "flat")], 2, 8))

    def shots(names, size, elevation=22, skip=()):
        return [render.render(a.build(v, 1), folk if a.layout == "folk" else cav, size, 35, elevation, shadow="under")
                for a in registry.assets("cave") if a.name in names for v in a.variants if v not in skip]
    save("cave_caverns.png", render.contact_sheet(shots(("cavern",), 300, 55), 4))
    save("cave_tunnels.png", render.contact_sheet(shots(("tunnel", "entrance"), 240, 45), 7))
    systems = [render.render(registry.build("cave/system", v, 1), cav, 360, 35, 60)
               for v in registry.get("cave/system").variants]
    save("cave_systems.png", grid(systems, 4, 0))
    save("cave_formations.png", render.contact_sheet(shots(("formation", "crystal", "fungus"), 140), 10))
    save("cave_mines.png", render.contact_sheet(shots(("mine", "prop"), 160, 25), 7))
    save("cave_wildlife.png", render.contact_sheet(shots(("animal", "critter"), 140), 10))


def salvage_docs():
    sal = texgen.atlas_image(layout="salvage", tile=64)
    folk = texgen.atlas_image(layout="folk", tile=64)
    save("salvage_atlas.png", grid([texgen.atlas_image(layout="salvage", tile=32, style=st)
                                    for st in ("textured", "flat")], 2, 8))

    def shots(kit, names, size, elevation=25):
        return [render.render(a.build(v, 1), folk if a.layout == "folk" else sal, size, 35, elevation, shadow="under")
                for a in registry.assets(kit) if a.name in names for v in a.variants]
    save("wasteland_buildings.png", render.contact_sheet(shots("wasteland", ("structure", "wreck"), 240), 5))
    save("wasteland_props.png", render.contact_sheet(shots("wasteland", ("barricade", "prop", "plant", "animal"), 150),
                                                     10))
    save("steampunk_airships.png", render.contact_sheet(shots("steampunk", ("airship", "structure"), 260), 4))
    save("steampunk_machines.png", render.contact_sheet(shots("steampunk", ("machine", "prop", "vehicle"), 150), 8))
    patches = [render.render(registry.build(f"{k}/patch", v, 1), sal, 360, 35, 55)
               for k, v in (("wasteland", "settlement"), ("wasteland", "ruined_town"), ("wasteland", "rad_zone"),
                            ("steampunk", "foundry_yard"), ("steampunk", "airfield"), ("steampunk", "factory_street"))]
    save("salvage_patches.png", grid(patches, 3, 0))


def heritage_docs():
    her = texgen.atlas_image(layout="heritage", tile=64)
    folk = texgen.atlas_image(layout="folk", tile=64)
    save("heritage_atlas.png", grid([texgen.atlas_image(layout="heritage", tile=32, style=st)
                                     for st in ("textured", "flat")], 2, 8))

    def shots(kit, names, size, elevation=25):
        return [render.render(a.build(v, 1), folk if a.layout == "folk" else her, size, 35, elevation, shadow="under")
                for a in registry.assets(kit) if a.name in names for v in a.variants]
    save("classical_buildings.png", render.contact_sheet(shots("classical", ("temple", "building"), 260), 5))
    save("classical_props.png", render.contact_sheet(shots("classical", ("column", "ship", "prop", "plant"), 150), 9))
    save("gothic_buildings.png", render.contact_sheet(shots("gothic", ("structure", "grave"), 200), 7))
    save("gothic_props.png", render.contact_sheet(shots("gothic", ("prop", "plant", "animal"), 150), 8))
    patches = [render.render(registry.build(f"{k}/patch", v, 1), her, 360, 35, 55)
               for k, v in (("classical", "forum"), ("classical", "sanctuary"), ("classical", "ruins"),
                            ("gothic", "graveyard"), ("gothic", "haunted_grounds"), ("gothic", "abbey_ruins"))]
    save("heritage_patches.png", grid(patches, 3, 0))


def pennant_docs():
    pen = texgen.atlas_image(layout="pennant", tile=64)
    folk = texgen.atlas_image(layout="folk", tile=64)
    save("pennant_atlas.png", grid([texgen.atlas_image(layout="pennant", tile=32, style=st)
                                    for st in ("textured", "flat")], 2, 8))

    def shots(kit, names, size, elevation=25):
        return [render.render(a.build(v, 1), folk if a.layout == "folk" else pen, size, 35, elevation, shadow="under")
                for a in registry.assets(kit) if a.name in names for v in a.variants]
    save("sail_ships.png", render.contact_sheet(shots("sail", ("ship",), 260), 4))
    save("sail_harbour.png", render.contact_sheet(shots("sail", ("building", "prop", "plant", "animal"), 170), 8))
    save("carnival_rides.png", render.contact_sheet(shots("carnival", ("ride", "tent"), 240), 5))
    save("carnival_props.png", render.contact_sheet(shots("carnival", ("stall", "prop"), 170, 20), 6))
    patches = [render.render(registry.build(f"{k}/patch", v, 1), pen, 360, 35, 50)
               for k, v in (("sail", "harbour"), ("sail", "pirate_cove"), ("sail", "shipwreck_beach"),
                            ("carnival", "midway"), ("carnival", "fairground"), ("carnival", "circus"))]
    save("pennant_patches.png", grid(patches, 3, 0))


def arcade_docs():
    arc = texgen.atlas_image(layout="arcade", tile=64)
    folk = texgen.atlas_image(layout="folk", tile=64)
    save("arcade_atlas.png", grid([texgen.atlas_image(layout="arcade", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))

    def shots(aid, size, elevation=25, **params):
        a = registry.get(aid)
        return [render.render(a.build(v, 1, **params), folk if a.layout == "folk" else arc, size, 35, elevation,
                              shadow="under") for v in a.variants]
    towers = [render.render(registry.build("towerdefence/tower", v, 0, level=lv), arc, 220, 35, 25, shadow="under")
              for v in ("arrow", "cannon", "tesla", "missile") for lv in (1, 2, 3)]
    save("td_towers.png", render.contact_sheet(shots("towerdefence/tower", 220) + towers, 8))
    save("td_creeps.png", render.contact_sheet(shots("towerdefence/creep", 200), 8))
    save("td_parts.png", render.contact_sheet(shots("towerdefence/tile", 150, 40) + shots("towerdefence/prop", 150)
                                              + shots("towerdefence/projectile", 150), 9))
    maps = [render.render(registry.build("towerdefence/map", v, 1), arc, 380, 35, 50) for v in ("meadow", "desert",
                                                                                               "frost", "volcano")]
    save("td_maps.png", grid(maps, 4, 0))
    save("shmup_craft.png", render.contact_sheet(shots("shmup/ship", 200) + shots("shmup/enemy", 200)
                                                 + shots("shmup/boss", 200), 8))
    save("shmup_parts.png", render.contact_sheet(shots("shmup/pickup", 130, 10) + shots("shmup/bullet", 130, 10)
                                                 + shots("shmup/backdrop", 130, 40), 10))
    stages = [render.render(registry.build("shmup/stage", v, 1, length=64.0), arc, 300, 0, 60)
              for v in ("ocean", "forest", "city", "space")]
    save("shmup_stages.png", grid(stages, 4, 0))


def warfront_docs():
    from procibattle import warart, warfield
    front = texgen.atlas_image(layout="front", tile=64)
    save("warfront_atlas.png", grid([texgen.atlas_image(layout="front", tile=64, team=t)
                                      for t in ("blue", "red")], 2, 8))

    def shots(aid, px, **params):
        a = registry.get(aid)
        return [render.render(a.build(v, 1, **params), front, px, 330, 50, shadow="under") for v in a.variants]
    save("warfront_units.png", render.contact_sheet(shots("warfront/unit", 170), 10))
    save("warfront_buildings.png", render.contact_sheet(shots("warfront/building", 190), 9))
    rest = [m for k in (0, 1, 2) for m in shots("warfront/site", 170, stage=k)] \
        + shots("warfront/wreck", 170, size=2.0) + shots("warfront/node", 170) + shots("warfront/doodad", 170)
    save("warfront_rest.png", render.contact_sheet(rest, 9))
    maps = [warart.battlefield(warfield.generate(k + 3, 2, 56, t), 8)[:372, :, :3]
            for k, t in enumerate(("rust", "glacier", "verdant", "ash", "deck"))]
    save("warfront_fields.png", grid(maps, 3, 4))


def leisure_docs():
    lei = texgen.atlas_image(layout="leisure", tile=64)
    save("leisure_atlas.png", grid([texgen.atlas_image(layout="leisure", tile=32, style=st)
                                    for st in ("textured", "flat")], 2, 8))

    def shots(aid, size, elevation=25):
        a = registry.get(aid)
        return [render.render(a.build(v, 1), lei, size, 35, elevation, shadow="under") for v in a.variants]
    save("fishing_catch.png", render.contact_sheet(shots("fishing/fish", 180, 15) + shots("fishing/tackle", 180), 10))
    save("fishing_places.png", render.contact_sheet(shots("fishing/boat", 200) + shots("fishing/place", 200)
                                                    + shots("fishing/plant", 200), 9))
    save("fishing_spots.png", grid([render.render(registry.build("fishing/patch", v, 1), lei, 380, 35, 45)
                                    for v in registry.get("fishing/patch").variants], 4, 0))
    save("golf_holes.png", render.contact_sheet([render.render(registry.build("golf/hole", v, 1), lei, 300, 20, 55)
                                                 for v in registry.get("golf/hole").variants], 6))
    save("golf_course.png", render.contact_sheet(shots("golf/minigolf", 200, 40) + shots("golf/vehicle", 200)
                                                 + shots("golf/building", 200), 7))
    save("golf_gear.png", render.contact_sheet(shots("golf/gear", 150), 7))
    folk = texgen.atlas_image(layout="folk", tile=64)
    swing = registry.get("characters/modern").clips("golfer", 1)["golf_swing"]["models"]
    save("golf_swing.png", render.contact_sheet([render.render(swing[i], folk, 190, az, 8, centre=(0, 1.0, 0.2),
                                                               radius=1.45, shadow="under")
                                                 for az in (0, 90) for i in (0, 6, 14, 20, 21, 25, 37)], 7))


def food_docs():
    pan = texgen.atlas_image(layout="pantry", tile=64)
    save("pantry_atlas.png", grid([texgen.atlas_image(layout="pantry", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))

    def shots(aid, size, elevation=25, **params):
        a = registry.get(aid)
        return [render.render(a.build(v, 1, **params), pan, size, 35, elevation, shadow="under") for v in a.variants]
    save("food_produce.png", render.contact_sheet(shots("food/produce", 140), 11))
    save("food_bakery_drinks.png", render.contact_sheet(shots("food/bakery", 150) + shots("food/drink", 150), 7))
    save("food_meals.png", render.contact_sheet(shots("food/meal", 170, 35), 7))
    cooked = [render.render(registry.build("food/meal", v, 1, cooked=c), pan, 170, 35, 30, shadow="under")
              for v in ("steak", "burger", "pancakes", "roast_chicken") for c in ("raw", "cooked", "burnt")]
    save("food_cooking.png", render.contact_sheet(cooked, 6))
    save("food_kitchen.png", render.contact_sheet(shots("food/kitchen", 200), 6))



def effects_sheet():
    """Six frames of every effect, one effect a row."""
    rows = []
    for name in effects.EFFECTS:
        frames, info = effects.make(name, 64, 0)
        pick = [frames[int(i * (len(frames) - 1) / 5)] for i in range(6)] if len(frames) > 1 else frames * 1
        rows.extend(pick + [np.zeros((64, 64, 4), np.uint8)] * (6 - len(pick)))
    save("effects.png", grid(rows, 12, 2, bg=(30, 32, 36)))


def decals_sheet():
    """Each decal on a plain ground, with its normal map under it."""
    from procibattle import decals

    def over(img, bg, blend):
        a = img[:, :, 3:4] / 255.0
        if blend == "additive":
            return np.clip(np.array(bg, float) + img[:, :, :3] * a, 0, 255).astype(np.uint8)
        return (img[:, :, :3] * a + np.array(bg, float) * (1 - a)).astype(np.uint8)
    shots = []
    for name in decals.NAMES:
        img, info = decals.make(name, 128, 1)
        shots.append(np.concatenate([over(img, (96, 104, 90), info["blend"]), decals.normal(name, 128, 1)], 0))
    save("decals.png", grid(shots, 11, 4))


def gapfill_docs():
    """Fireworks and trails, decals, dialogue portraits, the vehicles and the mounts."""
    from procibattle import assembly as asm
    from procibattle import figure, portraits
    from procibattle.mesh import Model, translate

    effects_sheet()
    decals_sheet()
    # portraits: four of the cast in every mood, and a dialogue box
    folk = texgen.atlas_image(layout="folk", tile=64)
    cast = [registry.build("characters/fantasy", v, s, armed=False) for v, s in
            (("merchant", 2), ("blacksmith", 1), ("cleric", 4), ("rogue", 3))]
    faces = [portraits.portrait(m, folk, mood, 112) for m in cast for mood in portraits.MOODS]
    save("dialogue_portraits.png", on_bg(portraits.sheet(faces, len(portraits.MOODS), 4)))
    box = portraits.dialogue_box(portraits.portrait(cast[0], folk, "worried", 128), "Odrin Vale",
                                 "The caravan never reached the pass. Will you look for it?", width=560,
                                 options=["I'll go at first light.", "What's in it for me?", "Not my problem."])
    save("dialogue_box.png", on_bg(box))
    # vehicles
    gar = texgen.atlas_image(layout="garage", tile=64)
    save("garage_atlas.png", grid([texgen.atlas_image(layout="garage", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))

    def shots(aid, size, yaw=50, elevation=22):
        a = registry.get(aid)
        return [render.render(a.build(v, 1), gar, size, yaw, elevation, shadow="under") for v in a.variants]
    save("vehicles_bikes.png", render.contact_sheet(shots("vehicles/bicycle", 220, 60) +
                                                    shots("vehicles/motorbike", 220, 60), 6))
    save("vehicles_trucks.png", render.contact_sheet(shots("vehicles/truck", 260), 5))
    rigs = []
    for i, v in enumerate(registry.get("vehicles/trailer").variants):
        t = registry.build("vehicles/truck", ("semi_tractor", "cab_over")[i % 2], i)
        asm.attach(t, "fifth_wheel", registry.build("vehicles/trailer", v, i), "kingpin")
        rigs.append(render.render(t, gar, 360, 40, 22, shadow="under"))
    save("vehicles_rigs.png", render.contact_sheet(rigs, 3))
    # mounts, bare and ridden
    a = registry.get("mounts/mount")
    beasts = [render.render(a.build(v, 1), folk, 200, 55, 18, shadow="under") for v in a.variants]
    save("mounts.png", render.contact_sheet(beasts, 5))
    ridden = []
    for i, (v, tack, who) in enumerate((("riding_horse", "saddle", "archer"), ("war_horse", "barding", "knight"),
                                        ("desert_camel", "saddle", "merchant"), ("war_wolf", "saddle", "rogue"),
                                        ("draft_horse", "harness", None), ("donkey", "pack", None))):
        mount = a.build(v, i, tack=tack)
        whole = mount.world_mesh()
        if who:
            rider = figure.clips(registry.build("characters/fantasy", who, i), ["ride"])["ride"]["models"][0]
            m = asm.socket_matrix(mount, "rider")
            whole.merge(rider.world_mesh().transformed(translate(m[0][3], m[1][3], m[2][3])))
        pair = Model("ridden", dict(mount.meta))
        pair.add("all", whole)
        ridden.append(render.render(pair, folk, 260, 55, 15, shadow="under"))
    save("mounts_ridden.png", render.contact_sheet(ridden, 3))


def mech_docs():
    hangar = texgen.atlas_image(layout="hangar", tile=64)
    save("hangar_atlas.png", grid([texgen.atlas_image(layout="hangar", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))

    def shots(aid, size, yaw=35, elevation=22, variants=None):
        a = registry.get(aid)
        return [render.render(a.build(v, 1), hangar, size, yaw, elevation, shadow="under")
                for v in (variants or a.variants)]
    save("armour_suits.png", render.contact_sheet(shots("armour/suit", 240), 4))
    save("armour_gear.png", render.contact_sheet(shots("armour/weapon", 200, 30, 30) +
                                                 shots("armour/dock", 200, 30, 25), 4))
    save("mech_walkers.png", render.contact_sheet(shots("mech/walker", 260), 5))
    save("mech_gear.png", render.contact_sheet(shots("mech/weapon", 200, 30, 30) +
                                               shots("mech/gantry", 200, 30, 25), 4))
    save("titans.png", render.contact_sheet(shots("titan/colossus", 300), 3))
    save("titan_wrecks.png", render.contact_sheet(shots("titan/wreck", 300, 40, 30), 3))
    rows = []
    for aid, v, clip, yaw in (("armour/suit", "trooper", "walk", 90), ("mech/walker", "spider", "walk", 60),
                              ("mech/walker", "assault", "fire", 60), ("titan/colossus", "paladin", "die", 40)):
        models = registry.get(aid).clips(v, 1)[clip]["models"]
        step = max(1, len(models) // 6)
        rows += [render.render(f, hangar, 160, yaw, 15, shadow="under") for f in models[::step][:6]]
    save("mech_clips.png", render.contact_sheet(rows, 6))
    from procibattle import views
    ship = texgen.atlas_image(layout="ship", tile=64)
    decks = [render.render(views.without_parts(registry.build("walkable/titan", v, 0), ["roof"]), ship, 360, 200, 55)
             for v in registry.get("walkable/titan").variants]
    save("titan_decks.png", render.contact_sheet(decks, 4))
    save("titan_bridge.png", grid([render.render(views.without_parts(registry.build("walkable/titan", "bridge", 0),
                                                                     ["roof"]), ship, 480, 330, 32),
                                   render.render(registry.build("titan/chair", "command", 0), ship, 480, 30, 18)], 2, 0))


def cyber_docs():
    neon = texgen.atlas_image(layout="neon", tile=64)
    save("neon_atlas.png", grid([texgen.atlas_image(layout="neon", tile=32, style=st)
                                 for st in ("textured", "flat")], 2, 8))
    shots = [render.render(a.build(v, 0), neon, 160, 35, 28, shadow="under")
             for a in registry.assets("cyber") if a.name not in ("block", "tower") for v in a.variants]
    save("cyber.png", render.contact_sheet(shots, 10))
    towers = [render.render(registry.build("cyber/tower", v, 1, floors=14), neon, 220, 35, 22, shadow="under")
              for v in registry.get("cyber/tower").variants]
    save("cyber_towers.png", render.contact_sheet(towers, 6))
    blocks = [render.render(registry.build("cyber/block", v, s, size=sz), neon, 480, 35, 35)
              for v, s, sz in (("downtown", 0, 32), ("market", 1, 40), ("industrial", 3, 48))]
    save("cyber_blocks.png", grid(blocks, 3, 0))


def recipes_docs():
    """Each example recipe in recipes/ (one row) at four seeds."""
    atlases, shots = {}, []
    for path in sorted(glob.glob(os.path.join(ROOT, "recipes", "*.json"))):
        r = recipe.load(path)
        for seed in range(4):
            m = recipe.build(r, seed)
            lay = m.meta["atlas"]
            if lay not in atlases:
                atlases[lay] = texgen.atlas_image(layout=lay, tile=64)
            shots.append(render.render(m, atlases[lay], 180, 35, 28, shadow="under"))
    save("recipes.png", render.contact_sheet(shots, 4))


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


def shields_docs():
    """Ward bubbles (idle and struck), a ship's oval lit only where hit, and the flare and break effects."""
    from procibattle import shields
    tiles = [shields.bubble_sprite(128), shields.bubble_sprite(128, hit=(0.45, -0.2))]
    oval = shields.bubble_sprite(128, strength=0.0)
    lit = shields.bubble_sprite(128, hit=(-0.5, 0.1), strength=1.0)
    d = np.hypot(*np.meshgrid(np.linspace(-1, 1, 128) + 0.5, np.linspace(-1, 1, 128) - 0.1))
    oval[..., 3] = (lit[..., 3] * np.clip(1.2 - d / 0.55, 0, 1)).astype(np.uint8)  # invisible but for the hit
    oval[..., :3] = lit[..., :3]
    tiles.append(oval[::2])   # squashed into a ship-like oval
    for name in ("shield_flare", "shield_break"):
        frames, _ = effects.make(name, 128, 0)
        tiles += [frames[int(i * (len(frames) - 1) / 4)] for i in (1, 3)]
    save("shields.png", grid(tiles, 7, 4, bg=(20, 22, 30)))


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


def folk_docs():
    folk = texgen.atlas_image(layout="folk", tile=64)
    save("folk_atlas.png", grid([texgen.atlas_image(layout="folk", tile=32, style=st)
                                 for st in ("textured", "flat")], 2, 8))
    shots = [render.render(a.build(v, 0), folk, 120, 35, 28, shadow="under")
             for a in registry.assets("items") for v in a.variants]
    save("items.png", render.contact_sheet(shots, 16))
    people_docs(folk)
    # the archetypes of the settings, stylized
    shots = [render.render(a.build(v, 0), folk, 180, 35, 22, shadow="under")
             for a in registry.assets("characters") if a.name in ("fantasy", "modern", "western", "cyber")
             for v in a.variants]
    save("characters.png", render.contact_sheet(shots, 10))
    # each style (rows) with each body (columns): framed alike, so the sizes compare
    shots = []
    for style in figure.STYLES:
        for k, body in enumerate(figure.BODIES):
            m = registry.build("characters/modern", "civilian", k + 1, style=style, body=body)
            shots.append(render.render(m, folk, 160, 30, 15, centre=(0, 0.9, 0), radius=1.05, shadow="under"))
    save("character_styles.png", render.contact_sheet(shots, 5))
    # clips: walk, attack and die of a knight
    knight = registry.build("characters/fantasy", "knight", 0)
    clips = figure.clips(knight, ["walk", "attack", "die"])
    shots = [render.render(f, folk, 120, 70, 15, centre=(0, 0.85, 0), radius=1.2, shadow="under")
             for name in ("walk", "attack", "die") for f in clips[name]["models"][:10]]
    save("character_clips.png", render.contact_sheet(shots, 10))


def people_docs(folk):
    from procibattle import people

    def lineup(who, cols, name, size=170):
        """Framed alike, so the heights compare."""
        save(name, render.contact_sheet([render.render(m, folk, size, 25, 10, centre=(0, 0.95, 0), radius=1.08,
                                                       shadow="under") for m in who], cols))

    for kit, cols in (("everyday", 12), ("children", 9), ("elders", 6), ("heroes", 8), ("farm", 8),
                      ("undersea", 10)):
        a = registry.get(f"characters/{kit}")
        lineup([a.build(v, 0) for v in a.variants], cols, f"people_{kit}.png")
    lineup([people.build(p) for args in ((12, 0, "town"), (12, 2, "school"), (12, 0, "station", "rain"))
            for p in people.crowd(*args)], 12, "people_crowds.png", 150)
    shots = []
    for kit, v, names in (("everyday", "hoodie", ("talk", "phone", "read", "cheer", "point", "shrug", "think",
                                                  "dance")),
                          ("everyday", "wheelchair", ("walk", "wave", "sit_talk", "clap")),
                          ("children", "playground", ("skip",)),
                          ("heroes", "caped", ("hero_pose", "hover", "fly", "landing", "slam"))):
        c = registry.get(f"characters/{kit}").clips(v, 1)
        for name in names:
            models = c[name]["models"]
            at = [len(models) // 4, len(models) // 2]
            shots += [render.render(models[k], folk, 130, 40, 10, centre=(0, 0.1 if name in ("fly",) else 0.95, 0),
                                    radius=1.25, shadow="under") for k in at]
    save("people_clips.png", render.contact_sheet(shots, 12))


def dungeon_docs():
    from procibattle import dungeon

    atl = texgen.atlas_image(layout="dungeon", tile=64)
    save("dungeon_atlas.png", grid([texgen.atlas_image(layout="dungeon", tile=32, style=st)
                                    for st in ("textured", "flat")], 2, 8))
    save("dungeon_props.png", render.contact_sheet(
        [render.render(registry.build("dungeon/prop", v, 0), atl, 120, 35, 28, shadow="under")
         for v in registry.get("dungeon/prop").variants], 10))
    shots = [render.render(registry.build(f"dungeon/{a}", v, 0), atl, 120, 30, 28, shadow="under")
             for a in ("wall", "floor", "door", "stairs", "corner") for v in registry.get(f"dungeon/{a}").variants]
    save("dungeon_pieces.png", render.contact_sheet(shots, 11))
    # every variant, cut away at the front for the iso camera
    shots = [render.render(registry.build("dungeon/dungeon", v, 1, size=24, cutaway="front"), atl, 400, 45, 40)
             for v in dungeon.VARIANTS]
    save("dungeons.png", render.contact_sheet(shots, 3))
    # one crypt three ways: walls up, front cut away, all low
    shots = [render.render(registry.build("dungeon/dungeon", "crypt", 3, size=20, cutaway=c), atl, 400, 45, 45)
             for c in ("none", "front", "low")]
    save("dungeon_cutaway.png", render.contact_sheet(shots, 3))
    shots = [render.render(registry.build("dungeon/room", t, 1, width=5, depth=4), atl, 200, 45, 40)
             for t in registry.get("dungeon/room").variants]
    save("dungeon_rooms.png", render.contact_sheet(shots, 8))


def creature_docs():
    folk = texgen.atlas_image(layout="folk", tile=64)
    shots = [render.render(a.build(v, 0), folk, 160, 35, 28, shadow="under")
             for a in registry.assets("creatures") for v in a.variants]
    save("creatures.png", render.contact_sheet(shots, 9))
    # six frames of a clip from each body plan, framed on the first frame
    rows = [("creatures/beast", "wolf", "walk"), ("creatures/beast", "bear", "die"),
            ("creatures/bug", "spider", "walk"), ("creatures/bug", "scorpion", "attack"),
            ("creatures/flyer", "bat", "idle"), ("creatures/slime", "slime", "walk"),
            ("creatures/undead", "skeleton_warrior", "attack"),
            ("creatures/golem", "stone", "walk")]
    shots = []
    for aid, v, clip in rows:
        frames = registry.get(aid).clips(v, 0)[clip]["models"]
        centre, radius = render.bounding_sphere(render.model_arrays(frames[0])[0])
        shots += [render.render(frames[i * (len(frames) - 1) // 5], folk, 120, 70, 15, centre=centre,
                                radius=radius * 1.25, shadow="under") for i in range(6)]
    save("creature_clips.png", render.contact_sheet(shots, 12))



def landscape_docs():
    from procibattle import landscape, sky

    wilds = texgen.atlas_image(layout="wilds", tile=64)
    styles = list(landscape.STYLES)
    shots = [render.render(landscape.generate(st, 1, size=48).model(), wilds, 300, 35, 35, outline=False)
             for st in styles]
    save("landscapes.png", render.contact_sheet(shots, 4, labels=styles))
    texs = [np.dstack([landscape.generate(st, 1, size=48).texture(px=4), np.full((192, 192), 255, np.uint8)])
            for st in styles]
    save("landscape_textures.png", render.contact_sheet(texs, 8, labels=styles))
    panos = [sky.make(p, 1).panorama(512)[:200] for p in sky.PRESETS]  # the upper half and a little horizon
    save("skies.png", np.concatenate(panos, 0))
    water = landscape.water_frames(128, 16, seed=1)
    normals = landscape.water_frames(128, 16, seed=1, normals=True)
    save("water.png", np.concatenate([np.concatenate([on_bg(water[i]) for i in (0, 4, 8)], 1),
                                      np.concatenate([normals[i] for i in (0, 4, 8)], 1)], 0))


def fps_docs():
    from procibattle.kits import viewmodels

    folk = texgen.atlas_image(layout="folk", tile=64)
    shots = [render.first_person(a.build(v, 1), folk, 240, 135) for a in registry.assets("fps") for v in a.variants
             if a.name != "gear"]
    save("fps_weapons.png", grid(shots, 6, 2))
    rows = [("rifle", "reload"), ("shotgun", "fire"), ("rifle", "aim"), ("longbow", "fire"), ("sword", "attack"),
            ("battleaxe", "attack_heavy"), ("staff", "cast"), ("fists", "attack")]
    shots = []
    for v, clip in rows:
        asset = registry.get("fps/" + {"gun": "gun", "bow": "bow", "melee": "melee", "magic": "magic",
                                       "fists": "fists"}[viewmodels.family(v)])
        frames = asset.clips(v, 1)[clip]["models"]
        shots += [render.first_person(frames[i * (len(frames) - 1) // 5], folk, 192, 108) for i in range(6)]
    save("fps_clips.png", grid(shots, 6, 2))


def interior_docs():
    atl = texgen.atlas_image(layout="dungeon", tile=64)
    shots = [render.render(registry.build("interior/wall", v, 0, opening=o), atl, 120, 30, 20, shadow="under")
             for v in registry.get("interior/wall").variants for o in ("none", "window", "door")]
    shots += [render.render(registry.build(f"interior/{a}", v, 0), atl, 120, 30, 28, shadow="under")
              for a in ("floor", "ceiling", "stairs") for v in registry.get(f"interior/{a}").variants]
    save("interior_pieces.png", render.contact_sheet(shots, 9))
    shots = [render.render(registry.build(f"interior/{a}", v, 0), atl, 140, 35, 28, shadow="under")
             for a in ("furniture", "fireplace") for v in registry.get(f"interior/{a}").variants]
    save("interior_furniture.png", render.contact_sheet(shots, 8))
    shots = [render.render(registry.build("interior/room", v, 0), atl, 400, 45, 50)
             for v in registry.get("interior/room").variants]
    save("interior_rooms.png", render.contact_sheet(shots, 3))
    shots = [render.render(registry.build("interior/entrance", v, 0), atl, 300, 30, 30)
             for v in registry.get("interior/entrance").variants]
    save("entrances.png", render.contact_sheet(shots, 4))


def walkable_docs():
    from procibattle import nav
    atl = texgen.atlas_image(layout="rustic", tile=64)
    shots = [render.render(registry.build("walkable/medieval", v, 0), atl, 300, 35, 25, shadow="under")
             for v in registry.get("walkable/medieval").variants]
    save("walkable.png", render.contact_sheet(shots, 3))
    shots = [render.render(registry.build("walkable/medieval", v, s, cutaway_floor=f), atl, 360, 30, 55)
             for v, s, f in (("tavern", 0, 0), ("tavern", 0, 1), ("townhouse", 0, 0), ("townhouse", 0, 1),
                             ("watch_tower", 0, 0), ("chapel", 0, 0))]
    save("walkable_cutaway.png", render.contact_sheet(shots, 3))
    m = registry.build("walkable/medieval", "tavern", 1)
    g = nav.from_model(m)
    x, y, z, a = m.meta["spots"]["entrance"][0]
    start, goal = (x + np.sin(a) * 2.5, y, z + np.cos(a) * 2.5), m.meta["spots"]["beds"][0][:3]
    route = g.path(start, goal) or []
    imgs = []
    for fl in m.meta["floors"]:
        img = g.image(8, fl["y"] + 0.01)
        for p, q in zip(route, route[1:]):
            if abs((p[1] + q[1]) / 2 - fl["y"]) > 1.6:
                continue
            for t in np.linspace(0.0, 1.0, 200):
                px = int((p[0] + (q[0] - p[0]) * t - g.origin[0]) / g.cell * 8)
                pz = int((p[2] + (q[2] - p[2]) * t - g.origin[1]) / g.cell * 8)
                img[max(pz - 1, 0):pz + 2, max(px - 1, 0):px + 2] = (250, 210, 60)
        imgs.append(img)
    save("walkable_nav.png", grid(imgs, 2, 8))


def arena_docs():
    from procibattle import arena
    atl = texgen.atlas_image(layout="rts", tile=64)
    shots = [render.render(registry.build("arena/interior", v, s, players=p), atl, 420, 35, pitch)
             for v, p, s, pitch in (("bunker", 2, 0, 50), ("foundry", 2, 1, 50), ("ruins", 4, 0, 55),
                                    ("cavern", 3, 2, 55))]
    save("arena.png", render.contact_sheet(shots, 2))
    maps = [arena.generate(p, s).image(3) for p in (2, 3, 4) for s in range(2)]  # a row per number of players
    save("arena_maps.png", grid(maps, 2, 6))


def modern_docs():
    atl = texgen.atlas_image(layout="modern", tile=64)
    save("modern_atlas.png", grid([texgen.atlas_image(layout="modern", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))
    a = "walkable/modern"
    shots = [render.render(registry.build(a, v, s), atl, 420, yaw, pitch, shadow="under")
             for v, s, yaw, pitch in (("office_block", 0, 35, 25), ("office_tower", 1, 35, 20),
                                      ("apartment_block", 0, 35, 25), ("walkup", 0, 35, 25),
                                      ("mixed_use", 0, 35, 25), ("apartment_block", 2, 215, 25))]
    save("modern.png", render.contact_sheet(shots, 3))
    shots = [render.render(registry.build(a, v, s, cutaway_floor=f), atl, 420, yaw, pitch)
             for v, s, f, yaw, pitch in (("office_block", 0, 0, 30, 60), ("office_tower", 1, 2, 30, 60),
                                         ("apartment_block", 0, 1, 30, 60), ("walkup", 0, 1, 30, 60),
                                         ("mixed_use", 0, 0, 30, 60), ("office_block", 0, 3, 30, 55))]
    save("modern_cutaway.png", render.contact_sheet(shots, 3))
    from procibattle.kits import modern
    shots = [render.render(registry.build("modern/furniture", v, 0), atl, 128, 35, 25) for v in modern.PIECES]
    save("modern_furniture.png", render.contact_sheet(shots, 10))


def megablock_docs():
    from procibattle.kits import megablock, walkable
    mega = texgen.atlas_image(layout="mega", tile=64)
    neon = texgen.atlas_image(layout="neon", tile=64)
    save("megablock_atlas.png", grid([texgen.atlas_image(layout="mega", tile=32, style=st)
                                      for st in ("textured", "flat")], 2, 8))
    shots = [render.render(registry.build("megablock/shell", v, s), neon, 420, yaw, 18, shadow="under")
             for v, s, yaw in (("arcology", 1, 35), ("hab_stack", 0, 35), ("corp_spire", 2, 215),
                               ("vertical_slum", 0, 35))]
    save("megablock.png", render.contact_sheet(shots, 4))
    p = megablock.plan_for("arcology", 1)
    kinds = p.meta["kinds"]
    want = [0, 2] + [next(f for f, k in enumerate(kinds) if k == kind and f > 3)
                     for kind in ("hab", "capsule", "server", "hydro", "clinic", "sky_lobby", "office")]
    shots = []
    for lv in want + [p.meta["storeys"]]:
        m = registry.build("walkable/megablock", "arcology", 1, level=lv)
        shots.append(render.render(walkable.cutaway(m, lv) if lv < p.meta["storeys"] else m, mega, 420, 30, 60))
    save("megablock_storeys.png", render.contact_sheet(shots, 5))
    shots = [render.render(registry.build("megablock/furniture", v, 0), mega, 128, 35, 25)
             for v in megablock.PIECES]
    save("megablock_furniture.png", render.contact_sheet(shots, 8))


def castle_docs():
    atl = texgen.atlas_image(layout="rustic", tile=64)
    shots = [render.render(registry.build("castle/castle", v, s), atl, 420, yaw, 30, shadow="under")
             for v, s, yaw in (("fort", 0, 35), ("castle", 0, 35), ("fortress", 0, 35), ("castle", 0, 215))]
    save("castle.png", render.contact_sheet(shots, 2))
    shots = [render.render(registry.build("castle/castle", "castle", 1, cutaway_floor=f), atl, 420, yaw, pitch)
             for f, yaw, pitch in ((0, 30, 60), (2, 30, 45), (-1, 200, 50), (-2, 30, 60))]
    save("castle_cutaway.png", render.contact_sheet(shots, 2))
    shots = [render.render(registry.build(a, v, 0, **kw), atl, 340, yaw, pitch, shadow="under")
             for a, v, kw, yaw, pitch in (("castle/gatehouse", "gate", {}, 20, 15),
                                          ("castle/gatehouse", "gate", {"cutaway_floor": 0}, 20, 50),
                                          ("castle/tower", "square", {}, 30, 25),
                                          ("castle/keep", "hall", {}, 35, 25),
                                          ("castle/keep", "hall", {"cutaway_floor": 1}, 30, 55),
                                          ("castle/keep", "hall", {"cutaway_floor": -2}, 30, 60))]
    save("castle_parts.png", render.contact_sheet(shots, 3))


def tomb_docs():
    from procibattle.kits import tomb
    atl = texgen.atlas_image(layout="tomb", tile=64)
    save("tomb_atlas.png", grid([texgen.atlas_image(layout="tomb", tile=32, style=st)
                                 for st in ("textured", "flat")], 2, 8))
    shots = [render.render(registry.build(a, v, 0), atl, 420, yaw, pitch, shadow="under")
             for a, v, yaw, pitch in (("tomb/pyramid", "stepped", 30, 20), ("tomb/pyramid", "smooth", 25, 15),
                                      ("tomb/pyramid", "great", 25, 15), ("tomb/tomb", "rock_cut", 30, 20),
                                      ("tomb/tomb", "mastaba", 30, 25), ("tomb/tomb", "sunken", 30, 40))]
    save("tomb.png", render.contact_sheet(shots, 3))
    shots = []
    for v in tomb.TP.KINDS:
        p = tomb.plan_for(v, 0)
        top = max(p.level(r.floor) for r in p.rooms)
        a = "tomb/pyramid" if v in tomb.TP.PYRAMIDS else "tomb/tomb"
        shots.append(render.render(registry.build(a, v, 0, cutaway_floor=top), atl, 560, 210, 55))
    save("tomb_cutaway.png", render.contact_sheet(shots, 3))
    shots = [render.render(registry.build("tomb/furniture", v, 0), atl, 128, 35, 25) for v in tomb.PIECES]
    save("tomb_furniture.png", render.contact_sheet(shots, 9))


def encounters_docs():
    import numpy as np
    from procibattle import encounters
    imgs = []
    for aid, v, s, y in (("dungeon/dungeon", "prison", 1, None), ("castle/castle", "fort", 0, 0.0),
                         ("walkable/modern", "office_block", 0, 0.0)):
        got = encounters.place(registry.build(aid, v, s), level=4, seed=1)
        imgs.append(encounters.image(got, 7, y=y))
    h = max(i.shape[0] for i in imgs)
    save("encounters.png", np.concatenate([np.pad(i, ((0, h - i.shape[0]), (6, 6), (0, 0)), constant_values=40)
                                           for i in imgs], 1))


def mall_docs():
    from procibattle.kits import mall, walkable
    atl = texgen.atlas_image(layout="mall", tile=64)
    save("mall_atlas.png", grid([texgen.atlas_image(layout="mall", tile=32, style=st)
                                 for st in ("textured", "flat")], 2, 8))
    shots = []
    for v, s, yaw in (("strip", 1, 20), ("indoor", 1, 25), ("abandoned", 2, 25), ("dead_strip", 2, 20)):
        m = registry.build("walkable/mall", v, s)
        x0, z0, x1, z1 = mall.plan_for(v, s).extent
        shots.append(render.render(m, atl, 520, yaw, 22, centre=(0.0, 2.0, (z0 + z1) / 2 + 8.0),
                                   radius=max(x1 - x0, z1 - z0) * 0.55))
    save("mall.png", render.contact_sheet(shots, 2))
    shots = []
    for v, lv, yaw, focus in (("indoor", 0, 20, 0), ("indoor", 1, 200, 0), ("abandoned", 0, 20, 0),
                              ("strip", 0, 20, 0)):
        m = registry.build("walkable/mall", v, 1, outside=False)
        lo, hi = m.world_mesh().bounds()
        cx = (lo[0] + hi[0]) / 2
        shots.append(render.render(walkable.cutaway(m, lv), atl, 560, yaw, 50, centre=(cx, lv * 5.0, 0.0),
                                   radius=20 if v != "strip" else 16))
    save("mall_inside.png", render.contact_sheet(shots, 2))
    shots = [render.render(registry.build("mall/furniture", v, 0), atl, 128, 35, 25) for v in mall.PIECES]
    save("mall_furniture.png", render.contact_sheet(shots, 8))


def school_docs():
    from procibattle.kits import school, walkable
    atl = texgen.atlas_image(layout="school", tile=64)
    save("school_atlas.png", grid([texgen.atlas_image(layout="school", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))
    shots = []
    for v, s in (("elementary", 1), ("high", 1), ("college", 1), ("abandoned", 2)):
        m = registry.build("walkable/school", v, s)
        x0, z0, x1, z1 = school.plan_for(v, s).extent
        shots.append(render.render(m, atl, 520, 160, 28, centre=(0.0, 2.0, (z0 + z1) / 2 - 4.0),
                                   radius=(x1 - x0) * 0.5))
    save("school.png", render.contact_sheet(shots, 2))
    shots = []
    for v, lv, frac in (("elementary", 0, 0.45), ("high", 0, 0.2), ("high", 1, 0.8), ("college", 0, 0.3)):
        m = registry.build("walkable/school", v, 1, outside=False)
        p = school.plan_for(v, 1)
        x0, _, x1, _ = p.extent
        shots.append(render.render(walkable.cutaway(m, lv), atl, 560, 20, 52,
                                   centre=(x0 + (x1 - x0) * frac, p.floors[lv]["y"], 0.0), radius=17))
    save("school_inside.png", render.contact_sheet(shots, 2))
    shots = [render.render(registry.build("school/furniture", v, 0), atl, 128, 35, 25) for v in school.PIECES]
    save("school_furniture.png", render.contact_sheet(shots, 8))


def sports_docs():
    atl = texgen.atlas_image(layout="sports", tile=64)
    save("sports_atlas.png", grid([texgen.atlas_image(layout="sports", tile=32, style=st)
                                   for st in ("textured", "flat")], 2, 8))

    def shot(aid, v, kw, az=30, el=35, zoom=1.0, roofless=False, size=520):
        m = registry.build(aid, v, 0, **kw)
        if roofless:
            m.parts.pop("roof", None)
        x0, z0, x1, z1 = m.meta["extent"]
        return render.render(m, atl, size, az, el, centre=((x0 + x1) / 2, 0.0, (z0 + z1) / 2),
                             radius=max(x1 - x0, z1 - z0) * 0.5 / zoom)
    save("sports.png", render.contact_sheet([
        shot("sports/field", "school_field", {}, zoom=1.15),
        shot("sports/field", "soccer", {"size": "major_league", "crowd": 0.7}, zoom=1.1),
        shot("sports/field", "baseball", {"size": "small_league"}, 200, 35, 1.1),
        shot("sports/field", "hockey", {"size": "small_league"}, zoom=1.2, roofless=True)], 2))
    save("sports_courts.png", render.contact_sheet([
        shot("sports/field", "tennis", {}, zoom=1.2),
        shot("sports/field", "volleyball", {}, zoom=1.4),
        shot("sports/field", "basketball", {"size": "major_league", "crowd": 0.6}, zoom=1.3, roofless=True),
        shot("sports/field", "american_football", {"size": "small_league"}, zoom=1.1),
        shot("sports/pool", "public_outdoor", {}, zoom=1.3),
        shot("sports/pool", "school_indoor", {}, zoom=1.3, roofless=True)], 3))
    from procibattle.kits import sports
    shots = [render.render(registry.build("sports/furniture", v, 0), atl, 128, 35, 25) for v in sports.PIECES]
    save("sports_furniture.png", render.contact_sheet(shots, 8))


def fonts_docs():
    """The bitmap fonts: every preset over a backdrop, and one glyph sheet."""
    import numpy as np
    from procibattle import fonts
    lines = []
    for name in fonts.PRESETS:
        f = fonts.preset(name)
        lines.append(f.render(name + ": The quick brown fox jumps over 13 lazy dogs!\n"
                              "ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz 0123456789 #$%&@?!"))
    w = max(im.shape[1] for im in lines) + 24
    h = sum(im.shape[0] + 12 for im in lines) + 12
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = (np.linspace(96, 60, h)[:, None, None] * np.array([0.9, 1.0, 1.25])).astype(np.uint8)
    out[..., 3] = 255
    y = 12
    for im in lines:
        a = im[..., 3:4] / 255.0
        box = out[y:y + im.shape[0], 12:12 + im.shape[1], :3]
        box[:] = (im[..., :3] * a + box * (1 - a)).astype(np.uint8)
        y += im.shape[0] + 12
    save("fonts.png", out)
    sheet = fonts.preset("retro_bold").image
    back = np.zeros(sheet.shape, np.uint8)
    back[..., :3], back[..., 3] = (64, 70, 92), 255
    a = sheet[..., 3:4] / 255.0
    back[..., :3] = (sheet[..., :3] * a + back[..., :3] * (1 - a)).astype(np.uint8)
    save("fonts_sheet.png", back)


def icons_docs():
    """The icon sets: every icon in each style over a backdrop, and the sizes side by side."""
    import numpy as np
    from procibattle import icons

    def over(img, back):
        a = img[..., 3:4] / 255.0
        return (img[..., :3] * a + back * (1 - a)).astype(np.uint8)

    rows = []
    for style in icons.STYLES:
        img, _ = icons.sheet("all", 48, style, columns=23)
        h, w = img.shape[:2]
        back = (np.linspace(96, 64, h)[:, None, None] * np.array([0.9, 1.0, 1.2])) * np.ones((1, w, 1))
        rows.append(over(img, back))
        rows.append(np.full((8, w, 3), 40, np.uint8))
    out = np.vstack(rows[:-1])
    save("icons.png", np.dstack([out, np.full(out.shape[:2], 255, np.uint8)]))
    names = ["sword", "potion", "health", "quest", "settings", "trophy"]
    tiles = []
    for size in (16, 24, 32, 48, 64):
        col = np.full((len(names) * 72, 72, 3), 70, np.uint8)
        for i, name in enumerate(names):
            im = icons.icon(name, size, "flat")
            y, x = i * 72 + (72 - size) // 2, (72 - size) // 2
            col[y:y + size, x:x + size] = over(im, col[y:y + size, x:x + size])
        tiles.append(col)
    out = np.hstack(tiles)
    save("icons_sizes.png", np.dstack([out, np.full(out.shape[:2], 255, np.uint8)]))


def sportsgear_docs():
    """Sports equipment (balls, held gear, boards, gym) and the players' sport clips."""
    from procibattle.kits import sportsgear as S
    atl = texgen.atlas_image(layout="sports", tile=64)

    def look(m, atl=atl, px=160, az=40, el=25):
        lo, hi = m.world_mesh().bounds()
        return render.render(m, atl, px, az, el, centre=tuple((a + b) / 2 for a, b in zip(lo, hi)),
                             radius=max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 0.6, shadow="under")
    a = registry.get("sportsgear/ball")
    save("sportsgear_balls.png", render.contact_sheet([look(a.build(v, 0)) for v in S.BALLS], 9, labels=list(S.BALLS)))
    held, board = registry.get("sportsgear/held"), registry.get("sportsgear/board")
    save("sportsgear_held.png", render.contact_sheet(
        [look(held.build(v, 0), az=70, el=10) for v in S.HELD] + [look(board.build(v, 0)) for v in S.BOARDS], 8,
        labels=S.HELD + S.BOARDS))
    gym = registry.get("sportsgear/gym")
    save("sportsgear_gym.png", render.contact_sheet([look(gym.build(v, 0)) for v in S.GYM], 6, labels=S.GYM))
    folk = texgen.atlas_image(layout="folk", tile=64)
    c = registry.get("characters/modern")
    shots, labels = [], []
    for v, k in (("batter", "bat_swing"), ("tennis_player", "forehand"), ("hockey_player", "slapshot"),
                 ("footballer", "kick"), ("hooper", "shoot"), ("footballer", "throw"), ("hooper", "dribble"),
                 ("lifter", "lift"), ("skater", "board")):
        fr = c.clips(v, 1)[k]["models"]
        for i in range(4):
            f = fr[i * (len(fr) - 1) // 3]
            lo, hi = f.world_mesh().bounds()
            shots.append(render.render(f, folk, 120, 60, 12, centre=((lo[0] + hi[0]) / 2, 0.9, (lo[2] + hi[2]) / 2),
                                       radius=1.15, shadow="under"))
            labels.append(k if i == 0 else "")
    save("sportsgear_clips.png", render.contact_sheet(shots, 12, labels=labels))


def instruments_docs():
    """Instruments (strapped, hand-held and large) and the musicians' play clips."""
    from procibattle.kits import instruments as I
    atl = texgen.atlas_image(layout="tabletop", tile=64)

    def look(m, az=30, el=18, px=170):
        lo, hi = m.world_mesh().bounds()
        return render.render(m, atl, px, az, el, centre=tuple((a + b) / 2 for a, b in zip(lo, hi)),
                             radius=max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 0.6, shadow="under")
    held, large = registry.get("instruments/held"), registry.get("instruments/large")
    shots = [look(held.build(v, 0), 80 if v in ("trumpet", "trombone") else 15, 15) for v in I.HELD]
    save("instruments_held.png", render.contact_sheet(shots, 6, labels=I.HELD))
    save("instruments_large.png", render.contact_sheet([look(large.build(v, 0), 40, 22) for v in I.LARGE], 6,
                                                       labels=I.LARGE))
    folk = texgen.atlas_image(layout="folk", tile=64)
    shots, labels = [], []
    for kit, v, k in (("fantasy", "bard", "strum"), ("modern", "guitarist", "strum"),
                      ("modern", "accordionist", "squeeze"), ("modern", "marching_drummer", "march_drum"),
                      ("modern", "horn_player", "horn"), ("modern", "drummer", "drum")):
        fr = registry.get(f"characters/{kit}").clips(v, 1)[k]["models"]
        for i in (0, 3):
            shots.append(render.render(fr[i], folk, 140, 35, 10, centre=(0.0, 0.85, 0.0), radius=1.0,
                                       shadow="under"))
            labels.append(k if i == 0 else "")
    save("instruments_clips.png", render.contact_sheet(shots, 6, labels=labels))


def cockpits_docs():
    """Every cockpit from its driver's seat, one from the outside, and one with its instruments running."""
    from procibattle import assembly as asm
    from procibattle.kits import cockpits as K
    from procibattle.mesh import Model, compose, rot_x, rot_y, translate
    atl = texgen.atlas_image(layout="cockpit", tile=64)
    save("cockpit_atlas.png", grid([texgen.atlas_image(layout="cockpit", tile=32, style=st)
                                    for st in ("textured", "flat")], 2, 8))

    def view(aid, v, w=320, values=None, turn=0.0, look=0.0, **params):
        m = registry.build(aid, v, 0, **params)
        asm.pose(m, K.state(m, values or {}))
        e = m.meta["eye"]
        seen = Model("seen", {"atlas": "cockpit"})
        seen.add("all", m.world_mesh().transformed(compose(rot_x(-m.meta["look"] - look), rot_y(math.pi + turn),
                                                           translate(-e[0], -e[1], -e[2]))))
        img = render.first_person(seen, atl, w, w * 9 // 16, m.meta["fov"], 2, background=(150, 186, 214),
                                  clip=m.meta["near"])
        return np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])
    cases = [(f"cockpit/{f}", v) for f in ("car", "truck", "aircraft", "boat", "train", "mech", "spacecraft")
             for v in registry.get(f"cockpit/{f}").variants]
    save("cockpits.png", render.contact_sheet([view(*c) for c in cases], 4, labels=[c[1] for c in cases]))
    run = {"speed": 38.0, "rpm": 0.7, "fuel": 0.6, "temp": 0.5, "altitude": 640.0, "climb": 3.0, "heading": 0.6,
           "pitch": 0.12, "roll": 0.4, "roll_stick": 0.5, "pitch_stick": -0.2, "steer": 0.4, "left": 1, "warn": 1,
           "throttle": 0.7, "gear": 1, "spin": 0.7, "heat": 0.7, "ammo": 0.6, "lock": 1, "power": 0.8, "hull": 0.7}
    save("cockpits_running.png", render.contact_sheet(
        [view("cockpit/car", "classic", 480, run), view("cockpit/aircraft", "light", 480, run),
         view("cockpit/mech", "combat", 480, run), view("cockpit/car", "sedan", 480, {}, 1.25, -0.1)], 2))

    def look(m, az=40, el=18, px=170):
        lo, hi = m.world_mesh().bounds()
        return render.render(m, atl, px, az, el, centre=tuple((a + b) / 2 for a, b in zip(lo, hi)),
                             radius=max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 0.6, shadow="under")
    loose = [(f"cockpit/{f}", v) for f in ("seat", "control", "grab") for v in registry.get(f"cockpit/{f}").variants]
    save("cockpit_pieces.png", render.contact_sheet(
        [look(registry.build(a, v, 0), 40 if a.endswith("seat") else 205) for a, v in loose], 8,
        labels=[v for _, v in loose]))


def retile_docs():
    """The retile pass: big faces before (one smeared tile) and after (the tile repeats at its size)."""
    from procibattle import audit
    shots, labels = [], []
    for aid, v, az, el, zoom in (("city/car", "bus", 35, 15, 0.6), ("railway/train", "local", 40, 12, 0.22),
                                 ("walkable/mall", "strip", 25, 20, 0.3),
                                 ("walkable/station", "fire_hq", 35, 20, 0.45)):
        a = registry.get(aid)
        atl = texgen.atlas_image(layout=a.layout, tile=64)
        for on in (False, True):
            registry.RETILE = on
            try:
                m = a.build(v, 1)
            finally:
                registry.RETILE = True
            lo, hi = m.world_mesh().bounds()
            shots.append(render.render(m, atl, 300, az, el, centre=tuple((x + y) / 2 for x, y in zip(lo, hi)),
                                       radius=max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * zoom,
                                       shadow="under"))
            labels.append(f"{v} {'after' if on else 'before'}: {audit.check(m, a.layout)['score']:.0f}")
    save("retile.png", render.contact_sheet(shots, 4, labels=labels))


def pets_docs():
    """Dinosaurs (mounts, hatchlings, museum skeletons), companion pets and their gear, and the movement clips."""
    import numpy as np
    from procibattle import figure, pettex
    from procibattle.kits import dinosaurs, pets
    atl = texgen.atlas_image(layout="alien", tile=64)
    tiles = texgen.layout_tiles("alien", tile=96)
    names = ["dino_mottle", "dino_stripe", "dino_dusk", "dino_crest", "fossil"] + sorted(pettex.PAINTERS) + \
        ["sawdust"]
    names = list(dict.fromkeys(names))
    shots = [np.dstack([np.clip(tiles[n], 0, 255), np.full((96, 96), 255.0)]).astype(np.uint8) for n in names]
    save("pets_tiles.png", render.contact_sheet(shots, 11, labels=names))

    def look(m, px=200, az=55, el=18, zoom=1.0):
        lo, hi = m.world_mesh().bounds()
        return render.render(m, atl, px, az, el, centre=tuple((a + b) / 2 for a, b in zip(lo, hi)),
                             radius=max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) * 0.6 / zoom, shadow="under")
    da = registry.get("dinosaurs/dino")
    save("dinosaurs.png", render.contact_sheet([look(da.build(k, 1)) for k in dinosaurs.KINDS], 5,
                                               labels=dinosaurs.KINDS))
    rides = [k for k in dinosaurs.KINDS if dinosaurs.DINOS[k]["ride"]][:4]
    save("dinosaurs_mounts.png", render.contact_sheet(
        [look(da.build(k, 1, saddle=True), 240) for k in rides] +
        [look(da.build("tyrannosaur", 1, age=a), 240) for a in ("juvenile", "hatchling")], 3))
    sk = registry.get("dinosaurs/skeleton")
    save("dinosaurs_skeletons.png", render.contact_sheet(
        [look(sk.build(k, 0, pose=p), 240) for k, p in (("tyrannosaur", "roar"), ("raptor", "stand"),
                                                       ("ceratopsian", "stand"), ("stegosaur", "stand"),
                                                       ("pterosaur", "stand"), ("plesiosaur", "stand"))], 3))
    pa = registry.get("pets/pet")
    save("pets.png", render.contact_sheet([look(pa.build(k, 1), 160, 60) for k in pets.KINDS], 6, labels=pets.KINDS))
    ga = registry.get("pets/gear")
    save("pets_gear.png", render.contact_sheet([look(ga.build(v, 0), 160, 40, 25) for v in pets.GEAR], 8,
                                               labels=pets.GEAR))
    clips = pa.clips("retriever", 1)
    kinds = ["sit", "lie", "sleep", "beg", "play", "wag", "scratch", "sniff", "swim"]
    save("pets_clips.png", render.contact_sheet(
        [look(clips[k]["models"][len(clips[k]["models"]) // 2], 140, 60) for k in kinds], 9, labels=kinds))
    fc = registry.get("characters/fantasy").clips("archer", 0, moves=True, armed=False)
    shots, labels = [], []
    for k in figure.MOVE_CLIPS:
        fr = fc[k]["models"]
        shots += [look(fr[i * (len(fr) - 1) // 3], 110, 70, 12) for i in range(4)]
        labels += [k, "", "", ""]
    save("move_clips.png", render.contact_sheet(shots, 12, labels=labels))


def venues_docs():
    """Prisons, museums, labs, churches, warehouses, lobbies and taverns."""
    from procibattle.kits import venues, walkable
    atl = texgen.atlas_image(layout="civic", tile=64)
    save("civic_atlas.png", grid([texgen.atlas_image(layout="civic", tile=32, style=st)
                                  for st in ("textured", "flat")], 2, 8))

    def outside(kind, v, az=25, el=26, zoom=1.0):
        m = registry.build(f"walkable/{kind}", v, 1)
        x0, z0, x1, z1 = venues.venue_plan(kind, v, 1, -1.0).extent
        return render.render(m, atl, 420, az, el, centre=((x0 + x1) / 2, 2.0, (z0 + z1) / 2 + 4.0),
                             radius=max(x1 - x0, z1 - z0) * 0.7 / zoom)

    def inside(kind, v, level=0, zoom=1.0):
        m = registry.build(f"walkable/{kind}", v, 1)
        x0, z0, x1, z1 = venues.venue_plan(kind, v, 1, -1.0).extent
        return render.render(walkable.cutaway(m, level), atl, 420, 15, 62,
                             centre=((x0 + x1) / 2, 1.0, (z0 + z1) / 2), radius=max(x1 - x0, z1 - z0) * 0.55 / zoom)
    save("venues.png", render.contact_sheet([
        outside("prison", "prison"), outside("museum", "history"), outside("lab", "research"),
        outside("church", "parish", zoom=0.95), outside("warehouse", "distribution"), outside("lobby", "office"),
        outside("tavern", "inn", zoom=0.95), outside("church", "chapel", 300, 24, 1.3),
        outside("museum", "gallery", 200, 30)], 3))
    save("venues_inside.png", render.contact_sheet([
        inside("prison", "jail"), inside("museum", "gallery"), inside("lab", "biolab"),
        inside("church", "parish", zoom=0.95), inside("warehouse", "distribution"), inside("lobby", "hotel", 1),
        inside("tavern", "pub", zoom=0.95), inside("warehouse", "storage"), inside("prison", "prison", 1)], 3))
    fa = registry.get("venues/furniture")
    save("venues_furniture.png", render.contact_sheet(
        [render.render(fa.build(v, 0), atl, 150, 35, 25, shadow="under") for v in fa.variants], 9))


def emergency_docs():
    """Hospitals, stations and the emergency vehicles of every kit."""
    from procibattle.kits import emergency, walkable
    atl = texgen.atlas_image(layout="emergency", tile=64)
    save("emergency_atlas.png", grid([texgen.atlas_image(layout="emergency", tile=32, style=st)
                                      for st in ("textured", "flat")], 2, 8))

    def plan_of(aid, v):
        return (emergency.hospital_plan if aid.endswith("hospital") else emergency.station_plan)(v, 0, -1.0)

    def outside(aid, v, az=25, el=26, zoom=1.0):
        m = registry.build(aid, v, 0)
        x0, z0, x1, z1 = plan_of(aid, v).extent
        return render.render(m, atl, 560, az, el, centre=((x0 + x1) / 2, 2.0, (z0 + z1) / 2 + 4.0),
                             radius=max(x1 - x0, z1 - z0) * 0.62 / zoom)

    def inside(aid, v, level, at=0.5, radius=16.0):
        m = registry.build(aid, v, 0)
        x0, z0, x1, z1 = plan_of(aid, v).extent
        return render.render(walkable.cutaway(m, level), atl, 560, 15, 58,
                             centre=(x0 + (x1 - x0) * at, 1.0, (z0 + z1) / 2), radius=radius)
    save("hospital.png", render.contact_sheet([
        outside("walkable/hospital", "general", zoom=1.1), outside("walkable/hospital", "community", 300, 24, 1.4),
        inside("walkable/hospital", "community", 0, 0.25), inside("walkable/hospital", "general", 1, 0.3)], 2))
    save("stations.png", render.contact_sheet([
        outside("walkable/station", "fire_station", zoom=1.2), outside("walkable/station", "police_station", zoom=1.1),
        inside("walkable/station", "fire_station", 0, 0.45), inside("walkable/station", "fire_station", 1, 0.45),
        inside("walkable/station", "police_station", 0, 0.4), outside("walkable/hospital", "abandoned", zoom=1.2)], 2))
    shots = []
    cars = ["ambulance", "fire_engine", "ladder_truck", "police_car", "police_van"]
    for aid, vs, lay in (("city/car", cars, "urban"),
                         ("western/wagon", ["fire_wagon", "prison_wagon", "doctor_buggy"], "rustic"),
                         ("medieval/cart", ["water_cart", "cage_cart"], "rustic"),
                         ("cyber/vehicle", ["med_hover", "police_hover", "fire_hover"], "neon")):
        va = texgen.atlas_image(layout=lay, tile=64)
        shots += [render.render(registry.build(aid, v, 0), va, 240, 35, 25) for v in vs]
    from procibattle.kits import city
    raised = city.car_clips("ladder_truck", 0)["raise"]["models"][-1]
    shots.append(render.render(raised, texgen.atlas_image(layout="urban", tile=64), 240, 60, 20, radius=9.0))
    save("emergency_vehicles.png", render.contact_sheet(shots, 7))
    shots = [render.render(registry.build("emergency/furniture", v, 0), atl, 128, 35, 25) for v in emergency.PIECES]
    save("emergency_furniture.png", render.contact_sheet(shots, 8))


def craft_docs():
    """Aircraft and their airfield; boats and their harbour."""
    from procibattle.kits import aircraft, boats
    atl = texgen.atlas_image(layout="ship", tile=64)
    shots = [render.render(registry.build("aircraft/plane", v, 1), atl, 240, 35, 22) for v in aircraft.PLANES]
    shots += [render.render(registry.build("aircraft/helicopter", v, 1), atl, 240, 35, 22) for v in aircraft.ROTORCRAFT]
    shots += [render.render(registry.build("aircraft/lighter", v, 1), atl, 240, 35, 15) for v in aircraft.LIGHTER]
    shots += [render.render(registry.build("aircraft/airfield", v, 0, length=60.0), atl, 240, 35, 30)
              for v in ("hangar", "tower", "windsock")]
    save("aircraft.png", render.contact_sheet(shots, 5))
    shots = [render.render(registry.build("boats/boat", v, 1), atl, 240, 35, 22) for v in boats.BOATS]
    shots += [render.render(registry.build("boats/harbour", v, 0), atl, 240, 35, 25)
              for v in ("jetty", "lighthouse", "boathouse", "crane", "channel_buoy", "pontoon")]
    save("boats.png", render.contact_sheet(shots, 7))


def ship_docs():
    """Ships and spaceships, outside and cut open, their small craft and furniture."""
    from procibattle.kits import ship, spaceship, walkable
    atl = texgen.atlas_image(layout="ship", tile=64)
    save("ship_atlas.png", grid([texgen.atlas_image(layout="ship", tile=32, style=st)
                                 for st in ("textured", "flat")], 2, 8))

    def look(aid, v, az, el, cut=None, at=0.0, zoom=1.0):
        m = registry.build(aid, v, 0)
        info = m.meta.get("ship") or m.meta.get("spaceship")
        L = info["length"]
        if cut is None:
            return render.render(m, atl, 560, az, el, centre=(0.0, 2.0, 0.0), radius=L * 0.6 / zoom)
        y = [f["y"] for f in m.meta["floors"] if f["level"] == cut][0]
        return render.render(walkable.cutaway(m, cut), atl, 560, az, el, centre=(0.0, y, L * at),
                             radius=L * 0.3 / zoom)
    save("ships.png", render.contact_sheet([
        look("walkable/ship", "galleon", 35, 20), look("walkable/ship", "galleon", 150, 55, -1, -0.15, 0.9),
        look("walkable/ship", "cog", 300, 22, zoom=0.8), look("walkable/ship", "freighter", 35, 22, zoom=1.05),
        look("walkable/ship", "trawler", 40, 24, zoom=1.1), look("walkable/ship", "freighter", 140, 55, 1, -0.38, 1.3),
        look("walkable/ship", "yacht", 320, 26, zoom=1.1), look("walkable/ship", "patrol", 35, 22, zoom=1.1)], 2))
    save("spaceships.png", render.contact_sheet([
        look("walkable/spaceship", "shuttle", 35, 20, zoom=1.2),
        look("walkable/spaceship", "shuttle", 120, 60, 0, zoom=0.7),
        look("walkable/spaceship", "freighter", 210, 18), look("walkable/spaceship", "freighter", 130, 58, 1, 0.1),
        look("walkable/spaceship", "corvette", 35, 20), look("walkable/spaceship", "explorer", 320, 22),
        look("walkable/spaceship", "derelict", 40, 22), look("walkable/spaceship", "derelict", 140, 58, 0, -0.3)], 2))
    shots = [render.render(registry.build("ship/boat", v, 0), atl, 240, 35, 25) for v in ship.BOATS]
    shots += [render.render(registry.build("spaceship/craft", v, 0), atl, 240, 35, 25) for v in spaceship.CRAFT]
    save("ship_craft.png", render.contact_sheet(shots, 4))
    shots = [render.render(registry.build("ship/furniture", v, 0), atl, 128, 35, 25) for v in ship.PIECES]
    shots += [render.render(registry.build("spaceship/furniture", v, 0), atl, 128, 35, 25) for v in spaceship.PIECES]
    save("ship_furniture.png", render.contact_sheet(shots, 8))


def farming_docs():
    """Farm machinery: every machine, implements on tractors, fields and whole farm scenes."""
    from procibattle.kits import farming
    atl = texgen.atlas_image(layout="farm", tile=64)

    def shots(aid, size, az=35, el=20, seed=0):
        a = registry.get(aid)
        return [render.render(a.build(v, seed), atl, size, az, el, shadow="under")
                for v in a.variants], list(a.variants)
    pics, names = [], []
    for aid in ("farming/tractor", "farming/harvester", "farming/handler"):
        a, b = shots(aid, 220)
        pics, names = pics + a, names + b
    save("farm_machines.png", render.contact_sheet(pics, 6, labels=names))
    pics, names = [], []
    for aid in ("farming/implement", "farming/trailer", "farming/horse", "farming/equipment", "farming/produce"):
        a, b = shots(aid, 170)
        pics, names = pics + a, names + b
    save("farm_gear.png", render.contact_sheet(pics, 9, labels=names))
    rigs = [("row_crop", "implement:plough"), ("articulated", "implement:cultivator"),
            ("utility", "implement:round_baler"), ("classic", "trailer:grain")]
    pics = [render.render(farming.rig(t, "farming/" + w, 1), atl, 420, 60, 20, shadow="under") for t, w in rigs]
    pics += shots("farming/patch", 420, 35, 32)[0]
    save("farm_scenes.png", render.contact_sheet(pics, 5))


def undersea_docs():
    """Underwater bases: the modules, submarines and gear, whole bases, and the ones to walk through."""
    from procibattle.kits import seabase, walkable
    atl = texgen.atlas_image(layout="undersea", tile=64)

    def shots(aid, size, az=35, el=18, only=None):
        a = registry.get(aid)
        names = list(only or a.variants)
        return [render.render(a.build(v, 0), atl, size, az, el, shadow="under") for v in names], names
    pics, names = [], []
    for aid in ("undersea/module", "undersea/sub", "undersea/vent"):
        a, b = shots(aid, 220)
        pics, names = pics + a, names + b
    save("undersea_parts.png", render.contact_sheet(pics, 6, labels=names))
    a, b = shots("undersea/equipment", 200)
    save("undersea_gear.png", render.contact_sheet(a, 8, labels=b))
    pics = []
    for aid, names in (("undersea/base", None), ("undersea/patch", ("base_site", "kelp_farm", "vent_field"))):
        for v in names or registry.get(aid).variants:
            m = registry.build(aid, v, 0)
            lo, hi = m.world_mesh().bounds()
            wide = max(hi[0] - lo[0], hi[2] - lo[2]) * 0.62
            pics.append(render.render(m, atl, 440, 35, 28, centre=(0.0, 1.5, 0.0), radius=wide,
                                      shadow="under"))
    save("undersea_bases.png", render.contact_sheet(pics, 3))
    atl = texgen.atlas_image(layout="seabase", tile=64)

    def look(v, az, el, cut=None, zoom=1.0):
        m = registry.build("walkable/seabase", v, 1)
        sx, _, sz = m.meta["seabase"]["size"]
        m = m if cut is None else walkable.cutaway(m, cut)
        return render.render(m, atl, 560, az, el, centre=(0.0, 1.0, 0.0), radius=max(sx, sz) * 0.55 / zoom)
    save("seabases.png", render.contact_sheet([
        look("research", 30, 25), look("research", 20, 58, 0), look("outpost", 215, 24, None, 1.1),
        look("colony", 35, 28), look("mine", 10, 58, 0), look("derelict", 40, 26)], 3))
    save("seabase_furniture.png", render.contact_sheet(
        [render.render(registry.build("seabase/furniture", v, 0), atl, 240, 35, 25) for v in seabase.PIECES], 6,
        labels=list(seabase.PIECES)))


def orbital_docs():
    """Walkable orbitals: each whole, then cut away to show its hangar and pads, in a few fleet looks."""
    from procibattle.kits import orbital, walkable
    atl = texgen.atlas_image(layout="ship", tile=64)

    def look(v, az, el, cut=None, zoom=1.0, **params):
        m = registry.build("walkable/orbital", v, 0, **params)
        sx, sy, sz = m.meta["orbital"]["size"]
        r = max(sx, sz) * 0.62 / zoom
        if cut is None:
            return render.render(m, atl, 560, az, el, centre=(0.0, sy * 0.35, 0.0), radius=r)
        y = [f["y"] for f in m.meta["floors"] if f["level"] == cut][0]
        return render.render(walkable.cutaway(m, cut), atl, 560, az, el, centre=(0.0, y, 0.0), radius=r * 0.85)
    save("orbitals.png", render.contact_sheet([
        look("station", 30, 18), look("station", 20, 58, 0), look("station", 200, 55, 1),
        look("outpost", 35, 20, look="sleek"), look("depot", 25, 55, 0, look="augmented"),
        look("habitat", 330, 22, look="grown"), look("habitat", 15, 58, 1, look="grown"),
        look("derelict", 40, 22), look("derelict", 30, 58, 1)], 3))
    shots = [render.render(registry.build("orbital/furniture", v, 0), atl, 240, 35, 25) for v in orbital.PIECES]
    shots += [render.render(registry.build("walkable/orbital", "outpost", 0, look=lk, furnished=False), atl, 240,
                            35, 22) for lk in orbital.LOOKS]
    save("orbital_parts.png", render.contact_sheet(shots, 6, labels=list(orbital.PIECES) + list(orbital.LOOKS)))


def gear_docs():
    """Procedural loot weapons: every role in every era, one gun at each rarity, and in first person."""
    from procibattle import gear
    folk = texgen.atlas_image(layout="folk", tile=64)

    def look(m, px=200):
        lo, hi = m.world_mesh().bounds()
        c = [(lo[i] + hi[i]) / 2 for i in range(3)]
        return render.render(m, folk, px, 60, 18, centre=c, radius=max(hi[i] - lo[i] for i in range(3)) * 0.6)
    shots, labels = [], []
    for era in gear.ERAS:
        for role in gear.ROLES:
            m = registry.build("gear/weapon", role, 5, era=era, rarity="epic", level=5)
            shots.append(look(m))
            labels.append(m.meta["weapon"]["kind"])
    save("gear.png", render.contact_sheet(shots, 7, labels=labels))
    shots, labels = [], []
    for era, role in (("western", "shotgun"), ("scifi", "rifle")):
        for rarity in gear.RARITIES:
            m = registry.build("gear/weapon", role, 9, era=era, rarity=rarity, level=5)
            w = m.meta["weapon"]
            shots.append(look(m))
            labels.append(f"{rarity}: {w['dps']:.0f} dps")
    save("gear_rarity.png", render.contact_sheet(shots, 5, labels=labels))
    a = registry.get("fps/gear")
    shots = [render.first_person(a.build(role, 4, era=era, rarity="rare", level=3), folk, 240, 135)
             for era, role in (("tribal", "rifle"), ("fantasy", "pistol"), ("western", "pistol"), ("modern", "smg"),
                               ("cyber", "sniper"), ("scifi", "melee"))]
    save("gear_fps.png", grid(shots, 6, 2))


def settlement_docs():
    """The intelligent races' settlements: each race's buildings in every era, their props, and towns."""
    import collections
    from procibattle import region as R
    from procibattle import settlement as ST
    atl = texgen.atlas_image(layout="alien", tile=64)

    def look(m, px=240, az=35, el=24):
        lo, hi = m.world_mesh().bounds()
        c = [(lo[i] + hi[i]) / 2 for i in range(3)]
        return render.render(m, atl, px, az, el, centre=c, radius=max(hi[i] - lo[i] for i in range(3)) * 0.62)
    show = ["dwelling", "hall", "tower", "temple", "landmark", "port"]
    shots, labels = [], []
    for race in ST.RACES:
        for era in ST.ERAS:
            for kind in show:
                if kind in ST.kinds(race, era) and (kind != "port" or era == "space"):
                    if kind == "port" or (era == "tribal" and kind in ("dwelling", "hall", "landmark")) or \
                            (era != "tribal" and kind in ("dwelling", "tower")):
                        shots.append(look(registry.build("settlement/building", kind, 1, race=race, era=era,
                                                         floors=40 if kind == "tower" else 0)))
                        labels.append(f"{race} {era} {kind}")
    save("settlements.png", render.contact_sheet(shots, 8, labels=labels))
    shots = [look(registry.build("settlement/prop", v, 1, race=race, era=era), 160)
             for race, era in (("furrian", "tribal"), ("cybernetic", "space")) for v in ST.PROPS]
    save("settlement_props.png", render.contact_sheet(shots, 8))
    shots, labels = [], []
    for race, era, style in (("furrian", "tribal", "temperate"), ("horror", "scifi", "horror"),
                             ("robotic", "space", "robotic"), ("humanoid", "modern", "humanoid")):
        r = R.generate(style, era=era, race=race, seed=2, size=128)
        where = collections.Counter(tuple(p["chunk"]) for p in r.instances() if p["asset"] == "settlement/building")
        m = r.chunk_model(*where.most_common(1)[0][0], layout="alien")
        lo, hi = m.world_mesh().bounds()
        shots.append(render.render(m, atl, 420, 30, 35, centre=[(lo[i] + hi[i]) / 2 for i in range(3)], radius=75))
        labels.append(f"{race} {era}: {r.settlements[0].name}")
    save("settlement_towns.png", render.contact_sheet(shots, 4, labels=labels))


def landing_docs():
    from procibattle import landing, preview, region as R
    from procibattle.kits import landing as K
    atl = texgen.atlas_image(layout="space", tile=32)

    def look(aid, v, px=200, az=35, el=25, **params):
        return render.render(registry.build(aid, v, 1, **params), atl, px, az, el)
    shots = [look("landing/formation", v) for v in K.FORMATIONS] + [look("landing/flora", v) for v in K.FLORA]
    shots += [look("landing/outpost", v) for v in K.OUTPOSTS]
    save("landing_kit.png", render.contact_sheet(shots, 6))
    maps = [R.generate(st, "modern", 2, size=128).map_image(2) for st in R.ALIEN]
    save("landing_regions.png", grid(maps, 7, 4))
    # descents: a settled coast, a red desert colony
    for name, kind, seed in (("landing_descent.png", "terran", 6), ("landing_descent_rust.png", "arid", 2)):
        site = landing.Landing(kind, seed=seed)
        frames = [site.view(s, 400, 225) for s in site.descent(6)]
        save(name, grid(frames, 3, 4, (0, 0, 0)))
    # the quadtree seen from 40 km up: each level its own colour, patches in a checker
    site = landing.Landing("barren", seed=1)
    surf = site.surface
    eye_l = np.array([0.0, 40000.0, 60000.0])
    eye = site.to_planet(eye_l)
    tris, cols = [], []
    palette = np.array([(230, 90, 70), (240, 170, 60), (220, 220, 80), (110, 200, 90), (70, 170, 210),
                        (110, 110, 230), (190, 100, 220)], float)
    for p in surf.patches(surf.select(eye), n=8):
        P = site.to_local(p["positions"].astype(float) + p["origin"])
        t = p["indices"][:128]
        tone = 0.75 if (p["key"][2] + p["key"][3]) % 2 else 1.0
        tris.append(P[t])
        cols.append(np.tile(palette[p["level"] % len(palette)] * tone, (len(t), 1)) * 0.7
                    + p["colours"].astype(float)[t].mean(1) * 0.3)
    up = eye_l - site.to_local(np.zeros(3))
    img = preview.rasterise(np.concatenate(tris), np.concatenate(cols), np.zeros(sum(map(len, cols)), np.int8),
                            eye_l, np.array([0.0, 0.0, -40000.0]), up / np.linalg.norm(up), 800, 450, 70.0,
                            np.zeros((450, 800, 3)), (0.3, 0.8, 0.4))
    save("landing_lod.png", img.astype(np.uint8))
    shots = []
    for kind in ("barren", "arid", "toxic", "crystal", "ice", "lava"):
        m = registry.build("landing/site", kind, 1, size=128)
        shots.append(render.render(m, texgen.atlas_image(layout=m.meta["atlas"], tile=32), 300, 30, 40))
    save("landing_sites.png", render.contact_sheet(shots, 3))


def alien_docs():
    from procibattle import alien, landing, space
    atl = texgen.atlas_image(layout="alien", tile=64)

    def labelled(rows, columns, px=200):
        shots = [render.render(alien.build(sp), atl, px, 60, 20) for sp in rows]
        return render.contact_sheet(shots, columns, labels=[f"{sp['name']} ({sp['label']})" for sp in rows])
    save("alien_species.png", labelled(alien.roster("prehistoric", 7), 4))
    save("alien_archetypes.png", labelled([alien.make_species("prehistoric", a, 1)
                                           for a in alien.THEMES["prehistoric"]["archetypes"]], 6, 160))
    shots = [render.render(a.build(v, 1), atl, 160, 35, 20) for a in registry.assets(kit="prehistoric")
             for v in a.variants]
    save("prehistoric_kit.png", render.contact_sheet(shots, 9))
    # landed on a prehistoric world, looking at a herd of grazers
    site = landing.Landing(space.planet("terran", 1, theme="prehistoric"), seed=1, size=128)
    herds = [h for h in site.wildlife() if h["role"] == "grazer"]
    h = max(herds, key=lambda h: len(h["members"]))
    x, y, z = h["pos"]
    eye = np.array([x + 30.0, site.region().height_at(x + 30.0, z + 30.0) + 7.0, z + 30.0])
    look = np.array([x, y + 2.0, z])
    save("prehistoric_landing.png", site.view({"pos": site.to_planet(eye), "look": site.to_planet(look)}, 800, 450,
                                              fov=65))
    furrian_docs(atl)
    horror_docs(atl)
    cybernetic_docs(atl)
    robotic_docs(atl)
    humanoid_docs(atl)
    fleet_docs(atl)
    shipyard_docs(atl)


def horror_docs(atl):
    from procibattle import alien, civ, horror, landing, space
    # two worlds of horrors, each different
    for w in (1, 2):
        rows = alien.roster("horror", w)
        shots = [render.render(alien.build(sp, 1, "warrior" if sp.get("culture") else None), atl, 200, 55, 18)
                 for sp in rows]
        save(f"horror_world{w}.png", render.contact_sheet(shots, 5, labels=[f"{sp['name']} ({sp['label']})"
                                                                            for sp in rows]))
    # close up: every archetype, a little mismatched
    shots, labels = [], []
    for a in horror.ARCHETYPES:
        sp = alien.make_species("horror", a, 5)
        shots.append(render.render(alien.build(sp, 0), atl, 300, 30, 12))
        took = sp.get("mismatch", {})
        labels.append(a + (": " + ", ".join(f"{d} {g}" for g, d in list(took.items())[:2]) if took else ""))
    save("horror_archetypes.png", render.contact_sheet(shots, 4, labels=labels))
    # a world's races as warriors in each era
    shots, labels = [], []
    for era in civ.ERAS:
        for sp in alien.roster("horror", 1, 3, era):
            shots.append(render.render(alien.build(sp, 2, "warrior"), atl, 170, 60, 15))
            labels.append(f"{sp['label']} {civ.title(era, 'warrior')}")
    save("horror_eras.png", render.contact_sheet(shots, 6, labels=labels))
    shots = [render.render(a.build(v, 1), atl, 160, 35, 18) for a in registry.assets(kit="horror") for v in a.variants]
    save("horror_kit.png", render.contact_sheet(shots, 7))
    site = landing.Landing(space.planet("terran", 1, theme="horror"), seed=1, size=128)
    h = max([h for h in site.wildlife() if h["role"] in ("folk", "grazer")], key=lambda h: len(h["members"]))
    x, y, z = h["pos"]
    eye = np.array([x + 14.0, site.region().height_at(x + 14.0, z + 14.0) + 4.0, z + 14.0])
    look = np.array([x, y + 1.0, z])
    save("horror_landing.png", site.view({"pos": site.to_planet(eye), "look": site.to_planet(look)}, 800, 450,
                                         fov=60))


def cybernetic_docs(atl):
    from procibattle import cybernetic
    _theme_docs(atl, "cybernetic", cybernetic.ARCHETYPES)


def robotic_docs(atl):
    from procibattle import robotic
    _theme_docs(atl, "robotic", robotic.ARCHETYPES)


def humanoid_docs(atl):
    from procibattle import humanoid
    _theme_docs(atl, "humanoid", humanoid.ARCHETYPES)


def _theme_docs(atl, theme, archetypes):
    """A world theme's pictures: two worlds, every archetype, races by era, its kit, a landing."""
    from procibattle import alien, civ, landing, space
    for w in (1, 2):
        rows = alien.roster(theme, w)
        shots = [render.render(alien.build(sp, 1, "warrior" if sp.get("culture") else None), atl, 200, 55, 18)
                 for sp in rows]
        save(f"{theme}_world{w}.png", render.contact_sheet(shots, 5, labels=[f"{sp['name']} ({sp['label']})"
                                                                            for sp in rows]))
    shots, labels = [], []
    for a in archetypes:
        sp = alien.make_species(theme, a, 3)
        shots.append(render.render(alien.build(sp, 0), atl, 300, 30, 12))
        labels.append(a + ": " + ", ".join(p["part"] for p in sp["parts"][:2]))
    save(f"{theme}_archetypes.png", render.contact_sheet(shots, 3, labels=labels))
    shots, labels = [], []
    for era in civ.ERAS:
        for sp in alien.roster(theme, 1, 3, era):
            shots.append(render.render(alien.build(sp, 2, "warrior"), atl, 170, 60, 15))
            labels.append(f"{sp['label']} {civ.title(era, 'warrior')}")
    save(f"{theme}_eras.png", render.contact_sheet(shots, 6, labels=labels))
    shots = [render.render(a.build(v, 1), atl, 160, 35, 18) for a in registry.assets(kit=theme)
             for v in a.variants]
    save(f"{theme}_kit.png", render.contact_sheet(shots, 6))
    site = landing.Landing(space.planet("terran", 2, theme=theme), seed=1, size=128)
    h = max([h for h in site.wildlife() if h["role"] in ("folk", "grazer")], key=lambda h: len(h["members"]))
    x, y, z = h["pos"]
    eye = np.array([x + 14.0, site.region().height_at(x + 14.0, z + 14.0) + 4.0, z + 14.0])
    look = np.array([x, y + 1.0, z])
    save(f"{theme}_landing.png", site.view({"pos": site.to_planet(eye), "look": site.to_planet(look)}, 800, 450,
                                           fov=60))


def fleet_docs(atl):
    from procibattle import fleet
    # every class in each style
    for kind, names, build, cols in (("ships", fleet.SHIP_CLASSES, fleet.ship, 10),
                                     ("orbitals", fleet.ORBITALS, fleet.orbital, 8)):
        shots, labels = [], []
        for style in fleet.STYLE_NAMES:
            for v in names:
                shots.append(render.render(build(v, 1, style), atl, 180, 40, 25))
                labels.append(f"{style} {v}")
        save(f"fleet_{kind}.png", render.contact_sheet(shots, cols, labels=labels))
    # one faction of each race: its fleet and its people
    shots, labels = [], []
    for theme in fleet.RACE_THEMES:
        f = fleet.faction(theme, 3, "space", 1)
        for cls in ("fighter", "frigate", "cruiser", "carrier"):
            shots.append(render.render(fleet.ship(cls, 2, **fleet.look(f)), atl, 180, 40, 25))
            labels.append(f"{f['name'][:18]} {cls}")
        shots.append(render.render(fleet.orbital("station", 2, **fleet.look(f)), atl, 180, 40, 25))
        labels.append("station")
        for role in ("captain", "marine"):
            ref = f["crew"][role]
            shots.append(render.render(registry.build(ref["asset"], ref["variant"], ref["seed"], **ref["params"]),
                                       atl if ref["asset"] != "characters/cyber" else _folk_atlas(), 180, 30, 12))
            labels.append(role)
    save("fleet_factions.png", render.contact_sheet(shots, 7, labels=labels))


def shipyard_docs(atl):
    from procibattle import shipyard as sy
    # each class: stock, refitted with Mk III parts, as voxels, and voxels with extra armour and a second cockpit
    shots, labels = [], []
    for cls in sy.CLASSES:
        d = sy.stock(cls, "plated")
        best = sy.stock(cls, "sleek", "armour_blue", tier=3)
        v = sy.VoxelShip.stock(cls, "plated")
        w = sy.VoxelShip.stock(cls, "crescent")
        w.place([c for c in w.skin("top") if c[2] % 3 == 0], "armour")
        for m, label in ((sy.build(d), f"{cls} stock"), (sy.build(best), "Mk III"), (v.model(), "voxel"),
                         (w.model(), "voxel + armour")):
            shots.append(render.render(m, atl, 180, 40, 25))
            labels.append(label)
    save("shipyard_ships.png", render.contact_sheet(shots, 8, labels=labels))
    shots, labels = [], []
    for fam in sy.FAMILY_NAMES:
        size = sy.FAMILIES[fam].get("sizes", sy.SIZES)[0]
        shots.append(render.render(sy.part_model(sy.part_id(fam, size, 1)), atl, 120, 40, 25))
        labels.append(fam)
    save("shipyard_parts.png", render.contact_sheet(shots, 8, labels=labels))


_FOLK = []


def _folk_atlas():
    if not _FOLK:
        _FOLK.append(texgen.atlas_image(layout="folk", tile=64))
    return _FOLK[0]


def furrian_docs(atl):
    from procibattle import alien, civ, furrian, landing, space
    # one race in each era, every caste
    shots, labels = [], []
    for era in civ.ERAS:
        sp = alien.species("furrian", 2, 1, era)
        for caste in civ.CASTES:
            shots.append(render.render(alien.build(sp, 2, caste), atl, 170, 60, 15))
            labels.append(f"{era} {civ.title(era, caste)}")
    save("furrian_eras.png", render.contact_sheet(shots, 5, labels=labels))
    # every race, as a worker, a hunter, a warrior and an elder
    shots, labels = [], []
    for a in [a for a, d in furrian.ARCHETYPES.items() if d.get("folk")]:
        sp = alien.make_species("furrian", a, 3)
        for caste in ("worker", "hunter", "warrior", "elder"):
            shots.append(render.render(alien.build(sp, 2, caste), atl, 170, 60, 15))
            labels.append(f"{sp['name']} {caste}")
    save("furrian_folk.png", render.contact_sheet(shots, 8, labels=labels))
    # one world's races and animals
    rows = alien.roster("furrian", 2)
    shots = [render.render(alien.build(sp, 1, "warrior" if sp.get("culture") else None), atl, 200, 60, 20)
             for sp in rows]
    save("furrian_world.png", render.contact_sheet(shots, 4, labels=[f"{sp['name']} ({sp['label']})" for sp in rows]))
    # on all fours, then reared up: walk, rise, walk_up, attack_up, die_up; a modern soldier's shoot_up
    m = alien.build(alien.species("furrian", 2, 1), 3, "warrior")
    kinds = ["walk", "rise", "walk_up", "attack_up", "die_up"]
    c = alien.clips(m, kinds)
    c["shoot_up"] = alien.clips(alien.build(alien.species("furrian", 2, 1, "modern"), 3, "warrior"),
                                ["shoot_up"])["shoot_up"]
    shots = []
    for k in kinds + ["shoot_up"]:
        fr = c[k]["models"]
        shots += [render.render(f, atl, 150, 75, 10, centre=None) for f in fr[::max(1, len(fr) // 6)][:6]]
    save("furrian_clips.png", render.contact_sheet(shots, 6))
    # a hunting party in the woods of a furrian world
    site = landing.Landing(space.planet("terran", 1, theme="furrian"), seed=1, size=128)
    h = max([h for h in site.wildlife() if h["role"] == "folk"], key=lambda h: len(h["members"]))
    x, y, z = h["pos"]
    eye = np.array([x + 14.0, site.region().height_at(x + 14.0, z + 14.0) + 4.0, z + 14.0])
    look = np.array([x, y + 1.0, z])
    save("furrian_landing.png", site.view({"pos": site.to_planet(eye), "look": site.to_planet(look)}, 800, 450,
                                          fov=60))


def space_docs():
    """Skyboxes, planets and stars, the space kit, star systems and galaxies."""
    from procibattle import galaxy, space
    from procibattle.kits import space as K
    atl = texgen.atlas_image(layout="space", tile=64)
    save("space_atlas.png", grid([texgen.atlas_image(layout="space", tile=32, style=st)
                                  for st in ("textured", "flat")], 2, 8))
    save("space_skies.png", grid([space.sky(p, 3).panorama(640) for p in space.SKY_KINDS], 2, 6))
    shots = []
    for i, kind in enumerate(space.PLANET_KINDS_LIST):
        p = space.planet(kind, i + 1, rings=kind in ("gas_giant", "ice_giant", "crystal"), inhabited=True)
        shots.append(p.render(256, spin=40.0))
    save("planets.png", grid(shots, 7, 4, (0, 0, 0)))
    p, c = space.planet("terran", 4), space.planet("city", 2)
    clouds = p.cloud_texture(512)
    save("planet_maps.png", grid([p.texture(512), on_bg(clouds, (20, 40, 80)), c.glow_texture(512),
                                  space.planet("gas_giant", 3).texture(512)], 2, 6, (0, 0, 0)))
    save("stars.png", grid([space.star(k, 1).render(128) for k in space.STAR_KINDS], 10, 2, (0, 0, 0)))

    def look(aid, v, px=240, az=35, el=25, **params):
        return render.render(registry.build(aid, v, 1, **params), atl, px, az, el)
    shots = [look("space/planet", k, 200) for k in ("terran", "ocean", "lava", "desert", "ice", "city",
                                                     "gas_giant", "ice_giant")]
    shots += [look("space/star", k, 200) for k in ("yellow", "red_dwarf", "blue_giant", "neutron")]
    save("space_bodies.png", render.contact_sheet(shots, 6))
    shots = [look("space/station", v, 300) for v in galaxy.STATION_KINDS]
    shots += [look("space/warp_gate", v, 300, 25, 15) for v in galaxy.GATE_KINDS]
    save("stations.png", render.contact_sheet(shots, 4))
    shots = [look("space/asteroid", v, 180) for v in K.ASTEROIDS]
    shots += [look("space/prop", v, 180) for v in K.PROPS]
    save("space_props.png", render.contact_sheet(shots, 7))
    shots = [look("space/asteroid_field", v, 360, count=90, radius=120, size=12) for v in ("belt", "debris",
                                                                                          "crystal_field")]
    save("asteroid_fields.png", render.contact_sheet(shots, 3))
    save("galaxies.png", grid([galaxy.generate(sh, 2, 150).map_image(420) for sh in galaxy.SHAPES], 3, 4, (0, 0, 0)))
    g = galaxy.generate("spiral", 4, 150)
    systems = [g.system(i).map_image(420) for i in (0, 3, 7)]
    scene = render.render(registry.build("space/system", "yellow", 3), atl, 420, 30, 35)
    save("systems.png", grid(systems + [scene], 4, 4, (0, 0, 0)))


def region_docs():
    """Region maps in each style and era, one large, and chunks of them in 3D."""
    from procibattle import region, ui
    region_settings()
    maps = []
    for style, era, seed in (("coast", "modern", 0), ("coast", "medieval", 1), ("desert", "western", 2),
                             ("highlands", "cyber", 4), ("autumn", "modern", 1), ("swamp", "medieval", 3)):
        img = region.generate(style, era, seed).map_image(px=2)
        label = ui.text(f"{style} / {era}", scale=2)
        h, w = label.shape[:2]
        a = label[..., 3:4] / 255.0
        img[6:6 + h, 6:6 + w] = (img[6:6 + h, 6:6 + w] * (1 - a) + label[..., :3] * a).astype(np.uint8)
        maps.append(img)
    save("regions.png", grid(maps, 3, 6))
    save("region_map.png", region.generate("coast", "modern", 0).map_image(px=4))

    def chunk(style, era, seed, pick, az=35, el=38):
        r = region.generate(style, era, seed)
        if pick == "bridge":
            c = r.bridges[len(r.bridges) // 2]
        else:
            s = [s for s in r.settlements if s.kind == pick][0]
            c = s.centre
        ci, cj = c[0] // region.CHUNK, c[1] // region.CHUNK
        m = r.chunk_model(ci, cj)
        x0, z0, x1, z1 = m.meta["rect"]
        y = r.height_at((x0 + x1) / 2, (z0 + z1) / 2)
        atl = texgen.atlas_image(layout=region.LAYOUTS[era], tile=64)
        return render.render(m, atl, 560, az, el, outline=False, centre=((x0 + x1) / 2, y + 6.0, (z0 + z1) / 2),
                             radius=(x1 - x0) * 0.62)
    save("region_chunks.png", render.contact_sheet([
        chunk("coast", "modern", 0, "city"), chunk("temperate", "modern", 0, "town"),
        chunk("temperate", "modern", 0, "bridge", 210), chunk("coast", "medieval", 1, "town"),
        chunk("desert", "western", 2, "town"), chunk("highlands", "cyber", 4, "city")], 3))


def region_settings():
    """A town of each of the settings in procibattle.regioneras."""
    from procibattle import region, regioneras, ui
    shots = []
    for era, spec in regioneras.ERAS.items():
        r = region.generate(spec["style"], era, 3, size=192 if era == "norse" else 128,
                            settlements={"town": 1, "farm": 1})
        c = next(s for s in r.settlements if s.kind == "town").centre
        m = r.chunk_model(c[0] // region.CHUNK, c[1] // region.CHUNK)
        x0, z0, x1, z1 = m.meta["rect"]
        mid = ((x0 + x1) / 2, r.height_at((x0 + x1) / 2, (z0 + z1) / 2) + 4.0, (z0 + z1) / 2)
        img = render.render(m, texgen.atlas_image(layout=spec["layout"], tile=64), 640, 28, 34, outline=False,
                            centre=mid, radius=(x1 - x0) * 0.55)[95:565]
        label = ui.text(era, scale=2)
        h, w = label.shape[:2]
        img[10:10 + h, 10:10 + w][label[..., 3] > 127] = label[label[..., 3] > 127]
        shots.append(img)
    save("region_settings.png", grid(shots, 2, 4, (46, 50, 56)))


def levels_docs():
    import numpy as np
    from procibattle import levelpack
    imgs = []
    for aid, v, s, scale in (("dungeon/dungeon", "crypt", 3, 7), ("castle/castle", "fort", 2, 5),
                             ("tomb/tomb", "rock_cut", 1, 4)):
        data, _ = levelpack.pack(registry.build(aid, v, s), level=3, seed=s)
        imgs.append(levelpack.image(data, scale))
    h = max(i.shape[0] for i in imgs)
    save("levels.png", np.concatenate([np.pad(i, ((0, h - i.shape[0]), (6, 6), (0, 0)), constant_values=40)
                                       for i in imgs], 1))


def weather_docs():
    from procibattle import weather

    def over(img, bg, blend):
        a = img[:, :, 3:4] / 255.0
        if blend == "additive":
            return np.clip(np.array(bg, float) + img[:, :, :3] * a, 0, 255).astype(np.uint8)
        return (img[:, :, :3] * a + np.array(bg, float) * (1 - a)).astype(np.uint8)

    decals_sheet()
    # sprites, one row each (variants, or the frames of an animation)
    rows = []
    for name in weather.SPRITES:
        frames, info = weather.sprite(name, 64, 1)
        row = [over(f, (40, 48, 60), info["blend"]) for f in frames[:8]]
        rows.append(np.concatenate(row + [np.zeros((64, 64, 3), np.uint8) + np.array(BG, np.uint8)] *
                                   (8 - len(row)), 1))
    sprites = np.concatenate(rows, 0)
    # overlays over a dark scene, two tiles of each side by side to show they tile
    tiles = []
    for name in weather.OVERLAYS:
        frames, info = weather.overlay(name, 176, 8, 1)
        two = np.concatenate([frames[0], frames[0]], 1) if name != "frost" else frames[0]
        tiles.append(over(two, (52, 62, 56), "alpha"))
    save("weather.png", grid([sprites, grid(tiles, 1, 4)], 2, 8))


def nav_docs():
    from procibattle import assembly as asm
    from procibattle import nav, registry

    def picture(model, ends, scale, y=0.0):
        g = nav.from_model(model)
        img = g.image(scale, y)
        route = g.path(*ends) if ends else None
        for a, b in zip(route or [], (route or [])[1:]):
            for t in np.linspace(0.0, 1.0, 200):
                x, z = a[0] + (b[0] - a[0]) * t, a[2] + (b[2] - a[2]) * t
                px = int((x - g.origin[0]) / g.cell * scale)
                pz = int((z - g.origin[1]) / g.cell * scale)
                img[max(pz - 1, 0):pz + 2, max(px - 1, 0):px + 2] = (250, 210, 60)
        return img

    def at(model, name):
        return tuple(float(v) for v in np.array(asm.socket_matrix(model, name))[:3, 3])

    shots = []
    for variant in ("tavern", "chapel", "smithy"):
        m = registry.build("interior/room", variant, 1)
        spots = m.meta["spots"]
        goal = spots.get("keeper") or spots.get("hearth") or spots["work"][0]
        shots.append(picture(m, (spots["door"][:3], goal[:3]), 8))
    m = registry.build("interior/entrance", "crypt", 0)
    shots.append(picture(m, (at(m, "mouth"), at(m, "inside")), 8, None))
    m = registry.build("dungeon/dungeon", "crypt", 1, size=20)
    dungeon = picture(m, (at(m, "start"), at(m, "exit")), 4)
    save("nav.png", grid([grid(shots, 2, 8), dungeon], 2, 8))


if __name__ == "__main__":
    if sys.argv[1:] == ["kits"]:
        kit_docs()
        kitbash_docs()
        construction_docs()
        towns_docs()
        wilds_docs()
        coast_docs()
        frost_docs()
        cyber_docs()
        mech_docs()
        folk_docs()
        creature_docs()
        fps_docs()
        dungeon_docs()
        interior_docs()
        walkable_docs()
        castle_docs()
        modern_docs()
        megablock_docs()
        tomb_docs()
        mall_docs()
        school_docs()
        sports_docs()
        emergency_docs()
        encounters_docs()
        levels_docs()
        region_docs()
        ship_docs()
        craft_docs()
        orbital_docs()
        settlement_docs()
        gear_docs()
        space_docs()
        landing_docs()
        alien_docs()
        arena_docs()
        recipes_docs()
        voxel_docs()
    elif sys.argv[1:] == ["craft"]:
        craft_docs()
    elif sys.argv[1:] == ["encounters"]:
        encounters_docs()
    elif sys.argv[1:] == ["levels"]:
        levels_docs()
    elif sys.argv[1:] == ["tomb"]:
        tomb_docs()
    elif sys.argv[1:] == ["mall"]:
        mall_docs()
    elif sys.argv[1:] == ["school"]:
        school_docs()
    elif sys.argv[1:] == ["sports"]:
        sports_docs()
    elif sys.argv[1:] == ["emergency"]:
        emergency_docs()
    elif sys.argv[1:] == ["region"]:
        region_docs()
    elif sys.argv[1:] == ["orbital"]:
        orbital_docs()
    elif sys.argv[1:] == ["settlement"]:
        settlement_docs()
    elif sys.argv[1:] == ["gear"]:
        gear_docs()
    elif sys.argv[1:] == ["ships"]:
        ship_docs()
    elif sys.argv[1:] == ["space"]:
        space_docs()
    elif sys.argv[1:] == ["landing"]:
        landing_docs()
    elif sys.argv[1:] == ["alien"]:
        alien_docs()
    elif sys.argv[1:] == ["towns"]:
        towns_docs()
    elif sys.argv[1:] == ["wilds"]:
        wilds_docs()
    elif sys.argv[1:] == ["coast"]:
        coast_docs()
    elif sys.argv[1:] == ["frost"]:
        frost_docs()
    elif sys.argv[1:] == ["railway"]:
        railway_docs()
    elif sys.argv[1:] == ["jungle"]:
        jungle_docs()
    elif sys.argv[1:] == ["upland"]:
        upland_docs()
    elif sys.argv[1:] == ["ember"]:
        ember_docs()
    elif sys.argv[1:] == ["pagoda"]:
        pagoda_docs()
    elif sys.argv[1:] == ["bazaar"]:
        bazaar_docs()
    elif sys.argv[1:] == ["works"]:
        works_docs()
    elif sys.argv[1:] == ["farming"]:
        farming_docs()
    elif sys.argv[1:] == ["undersea"]:
        undersea_docs()
    elif sys.argv[1:] == ["venues"]:
        venues_docs()
    elif sys.argv[1:] == ["pets"]:
        pets_docs()
    elif sys.argv[1:] == ["fonts"]:
        fonts_docs()
    elif sys.argv[1:] == ["icons"]:
        icons_docs()
    elif sys.argv[1:] == ["sportsgear"]:
        sportsgear_docs()
    elif sys.argv[1:] == ["instruments"]:
        instruments_docs()
    elif sys.argv[1:] == ["retile"]:
        retile_docs()
    elif sys.argv[1:] == ["cave"]:
        cave_docs()
    elif sys.argv[1:] == ["salvage"]:
        salvage_docs()
    elif sys.argv[1:] == ["heritage"]:
        heritage_docs()
    elif sys.argv[1:] == ["pennant"]:
        pennant_docs()
    elif sys.argv[1:] == ["arcade"]:
        arcade_docs()
    elif sys.argv[1:] == ["leisure"]:
        leisure_docs()
    elif sys.argv[1:] == ["food"]:
        food_docs()
    elif sys.argv[1:] == ["gapfill"]:
        gapfill_docs()
    elif sys.argv[1:] == ["mechs"]:
        mech_docs()
    elif sys.argv[1:] == ["cyber"]:
        cyber_docs()
    elif sys.argv[1:] == ["folk"]:
        folk_docs()
    elif sys.argv[1:] == ["dungeon"]:
        dungeon_docs()
    elif sys.argv[1:] == ["creatures"]:
        creature_docs()
    elif sys.argv[1:] == ["fps"]:
        fps_docs()
    elif sys.argv[1:] == ["interiors"]:
        interior_docs()
    elif sys.argv[1:] == ["walkable"]:
        walkable_docs()
    elif sys.argv[1:] == ["castle"]:
        castle_docs()
    elif sys.argv[1:] == ["arena"]:
        arena_docs()
    elif sys.argv[1:] == ["modern"]:
        modern_docs()
    elif sys.argv[1:] == ["megablock"]:
        megablock_docs()
    elif sys.argv[1:] == ["weather"]:
        weather_docs()
    elif sys.argv[1:] == ["nav"]:
        nav_docs()
    elif sys.argv[1:] == ["landscape"]:
        landscape_docs()
    elif sys.argv[1:] == ["recipes"]:
        recipes_docs()
    elif sys.argv[1:] == ["furrian"]:
        furrian_docs(texgen.atlas_image(layout="alien", tile=64))
    elif sys.argv[1:] == ["horror"]:
        horror_docs(texgen.atlas_image(layout="alien", tile=64))
    elif sys.argv[1:] == ["cybernetic"]:
        cybernetic_docs(texgen.atlas_image(layout="alien", tile=64))
    elif sys.argv[1:] == ["robotic"]:
        robotic_docs(texgen.atlas_image(layout="alien", tile=64))
    elif sys.argv[1:] == ["humanoid"]:
        humanoid_docs(texgen.atlas_image(layout="alien", tile=64))
    elif sys.argv[1:] == ["fleet"]:
        fleet_docs(texgen.atlas_image(layout="alien", tile=64))
    elif sys.argv[1:] == ["cockpits"]:
        cockpits_docs()
    elif sys.argv[1:] == ["shipyard"]:
        shipyard_docs(texgen.atlas_image(layout="alien", tile=64))
    else:
        main()
