"""Command line: python -m procibattle <command> [options]

  models    3D models (.glb with the atlas embedded, and/or .obj + .mtl), plus a
            .json per model listing its parts and pivots; optional LODs and wrecks
  textures  atlases (camo scheme x team colour, optionally battle-damaged) and
            tileable world textures
  sprites   pre-rendered sprite sheets (directions x frames) for 2D games
  preview   one image showing many models, to eyeball a seed or scheme
  names     faction, map, unit, commander and operation names, and briefings
  sfx       synthesized sound effects (.wav)
  music     adaptive music: calm / tension / battle loops (.wav) that share
            one score, victory and defeat stingers, and the score as .mid;
            --mood village/tavern/dungeon/exploration for fantasy loops
  effects   animated effect sprite sheets (explosions, smoke, fire...) + .json
  decals    ground and wall decals (blood, cracks, puddles, tracks, runes...)
            with normal maps, one atlas of them, and their sizes (.json)
  weather   rain, snow, hail, leaf, ember, lightning... sprites, looping
            screen overlays, and the weather presets (.json)
  nav       the walkable-area grid of any kit asset (a room, a dungeon, an
            entrance, a building...): layered heights, walk flags and
            regions (.json), a top view (.png) and an optional path
  emblems   faction emblems and flags (.png) + their design specs (.json)
  ui        HUD kit (panels, buttons, bars, selection rings, markers, cursors,
            icons, rank badges, pixel font) and unit portraits / build icons
  map       RTS maps: heightmap, colour map, minimap, walk/build grids,
            starts, resources and scenery (.json), optional terrain .glb
  landscape 3D landscapes (plains, hills, mountains, island, canyon, dunes,
            swamp, tundra): heightmap, splat texture, layer weights, walk
            grid and scatter points (.json), the wilds-textured .glb and a
            looping water texture
  region    regions of a few km: terrain, rivers, farms, villages, towns and
            cities (malls, schools, hospitals, stations, stadiums; castles;
            megablocks) joined by roads, an illustrated map, the type grid,
            every placed asset by chunk, and chunk .glb files (+ Godot scene)
  space     space: skyboxes (stars, the galaxy's band, nebulae) as cubemaps
            or panoramas; planets (surface, night glow, clouds, rings, a
            render from orbit, biomes); stars; star systems (bodies, orbits,
            a map, the sky); galaxies (systems, warp lanes, territories, map);
            landing sites (the region round a pad or colony, its chunks, a
            descent path from orbit and, with --views, renders of it)
  rpg       RPG content as JSON: villages (NPCs with dialogue trees and shops,
            quests), items with rarity and affixes, enemy stats, loot, heroes
  sky       skies (day, dawn, dusk, night, overcast, storm): cubemap faces,
            a panorama and the matching lighting (.json)
  faction   complete factions: name, colours, emblem, doctrine, named roster
            with stats, models, portraits, icons, UI kit, voice and music
  kits      list every kit, its assets, variants and tags
  kit       models (.glb/.obj + .json), the kit's atlas and a preview for any
            kit: roads, city, rts... (--kits roads,city --style flat); also
            voxels: MagicaVoxel .vox and voxel .glb (--formats vox,voxglb)
  recipe    custom assets from recipes (a pack asset plus added parts and
            edits, see procibattle/recipe.py): new, info and build
  gui       a local web page to browse kits, tweak seeds and params with a 3D
            preview and its animations, build recipes and download packs
  export    engine-ready bundles: --target gltf | godot | raylib | pygame |
            tiled | phaser | libgdx | sheets (comma list or all): animated
            glTF/GLB, side / iso / top-down sprite sheets in each engine's
            format, autotile tilesets, tilemaps, loaders and demos
  all       everything, with the defaults

Run `python -m procibattle <command> -h` for the options of each.
"""

import argparse
import json
import os
import sys
import time

from . import atlas, mesh, props, units


def _need_numpy(what):
    try:
        import numpy  # noqa: F401
    except ImportError:
        sys.exit(f"{what} needs numpy: pip install numpy")


def _seeds(text):
    out = []
    for part in str(text).split(","):
        part = part.strip()
        if "-" in part[1:]:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out


def _list(text, allowed, name):
    if text in (None, "", "all"):
        return list(allowed)
    items = [t.strip() for t in text.split(",") if t.strip()]
    bad = [t for t in items if t not in allowed]
    if bad:
        sys.exit(f"unknown {name}: {', '.join(bad)} (choose from {', '.join(allowed)})")
    return items


def catalog():
    """kind -> (builder(variant, seed), variants) for everything that makes a model."""
    cat = {kind: (lambda v, s, fn=fn: fn(v, s), variants) for kind, (fn, variants) in units.UNITS.items()}
    cat["prop"] = (props.build, list(props.PROPS))
    try:
        from . import buildings
        cat["building"] = (buildings.build, list(buildings.BUILDINGS))
    except ImportError:
        pass
    return cat


DEFAULT_KINDS = "tank,plane,boat,soldier,building,prop"


def _jobs(args):
    """(kind, variant, seed) for every model the arguments ask for."""
    cat = catalog()
    kinds = _list(args.kinds, [k for k in DEFAULT_KINDS.split(",") if k in cat], "kind")
    jobs = []
    for kind in kinds:
        variants = cat[kind][1]
        chosen = variants if args.variants in (None, "", "all") else [v for v in args.variants.split(",") if v in variants]
        for variant in chosen:
            for seed in _seeds(args.seeds):
                jobs.append((kind, variant, seed))
    if not jobs:
        sys.exit("nothing to generate: check --kinds/--variants")
    return jobs


def _build(kind, variant, seed):
    return catalog()[kind][0](variant, seed)


def _scheme_for(kind, args):
    return args.boat_scheme if kind == "boat" and args.boat_scheme else args.scheme


_atlas_cache = {}


def _atlas(scheme, team, tile, out_dir, damaged=False):
    """Generate (once) and save the atlas; returns (path, png bytes, image) or Nones without numpy."""
    key = (scheme, team, tile, damaged)
    if key not in _atlas_cache:
        suffix = "_damaged" if damaged else ""
        path = os.path.join(out_dir, "textures", f"atlas_{scheme}_{team.lstrip('#')}{suffix}.png")
        try:
            from . import pngio, texgen
        except ImportError:
            _atlas_cache[key] = (path, None, None)
        else:
            img = texgen.atlas_image(scheme, team, tile)
            if damaged:
                from . import damage
                img = damage.damaged_atlas(img, 0.65)
            data = pngio.encode_png(img)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(data)
            _atlas_cache[key] = (path, data, img)
    return _atlas_cache[key]


def cmd_models(args):
    formats = _list(args.formats, ["glb", "obj"], "format")
    model_dir = os.path.join(args.out, "models")
    os.makedirs(model_dir, exist_ok=True)
    from . import damage, lod

    poses = _list(args.poses, units.SOLDIER_POSES, "pose")
    lods = [float(x) for x in args.lods.split(",") if x.strip()] if args.lods else []
    warned = False
    count = 0
    for kind, variant, seed in _jobs(args):
        scheme = _scheme_for(kind, args)
        atlas_path, atlas_png, _ = _atlas(scheme, args.team, args.tile, args.out)
        if atlas_png is None and not warned:
            print("note: numpy is not installed, so no atlas was made; the models point at "
                  f"{os.path.relpath(atlas_path, args.out)} - make it with `textures` on a machine with numpy")
            warned = True
        builds = []
        if kind == "soldier":
            for pose in poses:
                phases = [i / args.walk_frames for i in range(args.walk_frames)] if pose == "walk" else [0.0]
                for i, ph in enumerate(phases):
                    suffix = f"_{pose}" + (f"{i}" if pose == "walk" else "")
                    builds.append((units.soldier(variant, seed, pose, ph), suffix))
        elif kind == "building" and args.stages:
            from . import buildings
            builds += [(m, "" if label == "complete" else f"_{label}") for label, m in buildings.stages(variant, seed)]
            builds.insert(0, builds.pop(len(builds) - 2))  # the finished building first (for LODs/wrecks)
        else:
            builds.append((_build(kind, variant, seed), ""))
        extra = []
        for model, suffix in builds[:1]:
            for i, ratio in enumerate(lods):
                extra.append((lod.simplify(model, ratio), f"{suffix}_lod{i + 1}"))
            if args.wrecks and kind != "building":  # buildings have ruins instead (--stages)
                extra.append((damage.wreck(model, seed), f"{suffix}_wreck"))
        for model, suffix in builds + extra:
            base = os.path.join(model_dir, f"{kind}_{variant}_{seed}{suffix}")
            path_, png_ = (atlas_path, atlas_png)
            if suffix.endswith("_wreck"):
                path_, png_, _ = _atlas(scheme, args.team, args.tile, args.out, damaged=True)
            rel_atlas = os.path.relpath(path_, model_dir).replace(os.sep, "/")
            if "glb" in formats:
                mesh.export_glb(model, base + ".glb", texture_png=png_, texture_uri=rel_atlas)
            if "obj" in formats:
                mesh.export_obj(model, base + ".obj", texture=rel_atlas, scheme=scheme, team=args.team)
            mesh.export_meta(model, base + ".json")
            count += 1
            print(f"  {os.path.relpath(base, args.out)}  ({model.triangle_count()} triangles)")
    print(f"{count} models -> {model_dir}")


def cmd_textures(args):
    _need_numpy("textures")
    from . import pngio, texgen

    schemes = _list(args.schemes, list(atlas.SCHEMES), "scheme")
    teams = [t.strip() for t in args.teams.split(",") if t.strip()]
    for t in teams:
        atlas.parse_colour(t)
    tex_dir = os.path.join(args.out, "textures")
    os.makedirs(tex_dir, exist_ok=True)
    for scheme in schemes:
        for team in teams:
            path = os.path.join(tex_dir, f"atlas_{scheme}_{team.lstrip('#')}.png")
            img = texgen.atlas_image(scheme, team, args.tile, args.seed)
            pngio.write_png(path, img)
            print(f"  {os.path.relpath(path, args.out)}")
            if args.damaged:
                from . import damage
                pngio.write_png(path[:-4] + "_damaged.png", damage.damaged_atlas(img, 0.65, args.seed))
    names = _list(args.world, list(texgen.WORLD_TEXTURES), "world texture") if args.world != "none" else []
    world_dir = os.path.join(tex_dir, "world")
    if names:
        os.makedirs(world_dir, exist_ok=True)
    for name in names:
        col, height = texgen.world_texture(name, args.world_size, args.seed, with_height=True)
        pngio.write_png(os.path.join(world_dir, f"{name}.png"), col)
        if args.normals:
            pngio.write_png(os.path.join(world_dir, f"{name}_normal.png"), texgen.normal_map(height))
        print(f"  textures/world/{name}.png" + (" (+ normal map)" if args.normals else ""))
    print(f"{len(schemes) * len(teams)} atlases, {len(names)} world textures -> {tex_dir}")


def cmd_sprites(args):
    _need_numpy("sprites")
    from . import pngio, render

    sprite_dir = os.path.join(args.out, "sprites")
    os.makedirs(sprite_dir, exist_ok=True)
    for kind, variant, seed in _jobs(args):
        scheme = _scheme_for(kind, args)
        _, _, img = _atlas(scheme, args.team, args.tile, args.out)
        if kind == "soldier":
            rows = [("idle", units.soldier(variant, seed, "idle"))]
            rows += [(f"walk_{i}", units.soldier(variant, seed, "walk", i / args.walk_frames))
                     for i in range(args.walk_frames)]
            rows.append(("aim", units.soldier(variant, seed, "aim")))
        elif kind == "building" and args.stages:
            from . import buildings
            rows = [(label, m) for label, m in buildings.stages(variant, seed)]
        else:
            rows = [("idle", _build(kind, variant, seed))]
        shadow = args.shadow
        if shadow == "auto":
            shadow = "layer" if kind == "plane" else "under"
        shadow = None if shadow == "none" else shadow
        models = [m for _, m in rows]
        base = os.path.join(sprite_dir, f"{kind}_{variant}_{seed}")
        if shadow == "layer":
            pngio.write_png(base + "_shadow.png", render.sprite_sheet(models, img, args.directions, args.size,
                                                                       args.elevation, shadow="layer"))
            shadow = None
        sheet = render.sprite_sheet(models, img, args.directions, args.size, args.elevation,
                                    outline=not args.no_outline, shadow=shadow)
        if args.wrecks:
            from . import damage
            _, _, dimg = _atlas(_scheme_for(kind, args), args.team, args.tile, args.out, damaged=True)
            wreck_sheet = render.sprite_sheet([damage.wreck(models[0], seed)], dimg, args.directions, args.size,
                                              args.elevation, outline=not args.no_outline, shadow=shadow)
            pngio.write_png(base + "_wreck.png", wreck_sheet)
        pngio.write_png(base + ".png", sheet)
        with open(base + ".json", "w") as f:
            json.dump({"cell": [args.size, args.size], "directions": args.directions,
                       "direction_degrees": [d * 360.0 / args.directions for d in range(args.directions)],
                       "direction_note": "0 faces the viewer (down the screen), 90 faces screen-left, "
                                         "180 away, 270 screen-right",
                       "rows": [name for name, _ in rows], "elevation": args.elevation,
                       "shadow": args.shadow if args.shadow != "auto" else ("layer" if kind == "plane" else "under"),
                       "files": {"shadow_layer": os.path.basename(base) + "_shadow.png" if kind == "plane" and
                                 args.shadow == "auto" else None,
                                 "wreck": os.path.basename(base) + "_wreck.png" if args.wrecks else None}},
                      f, indent=2)
        print(f"  {os.path.relpath(base, args.out)}.png  ({len(rows)} rows x {args.directions} directions)")
    print(f"sprites -> {sprite_dir}")


def cmd_preview(args):
    _need_numpy("preview")
    from . import pngio, render

    images = []
    for kind, variant, seed in _jobs(args):
        _, _, img = _atlas(_scheme_for(kind, args), args.team, args.tile, args.out)
        images.append(render.render(_build(kind, variant, seed), img, args.size, args.azimuth, args.elevation))
    path = args.output or os.path.join(args.out, "preview.png")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    pngio.write_png(path, render.contact_sheet(images, args.columns))
    print(f"{len(images)} units -> {path}")


def cmd_names(args):
    from .names import Names

    gen = Names(args.seed, args.style)
    data = {
        "style": args.style, "seed": args.seed,
        "factions": [gen.faction() for _ in range(args.count)],
        "maps": [gen.map_name() for _ in range(args.count)],
        "places": [gen.place() for _ in range(args.count)],
        "operations": [gen.operation() for _ in range(args.count)],
        "commanders": [gen.commander() for _ in range(args.count)],
        "callsigns": [gen.callsign() for _ in range(args.count)],
        "units": {kind: [gen.unit(kind) for _ in range(args.count)] for kind in
                  ("tank", "plane", "boat", "soldier", "building")},
        "briefings": [gen.briefing() for _ in range(max(1, args.count // 3))],
    }
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w") as f:
            json.dump(data, f, indent=2)
        print(f"names -> {args.json}")
        return
    for key, value in data.items():
        if isinstance(value, list):
            print(f"{key}:")
            for v in value:
                print(f"  {v}")
        elif isinstance(value, dict):
            for k, v in value.items():
                print(f"{k} names: {', '.join(v)}")


def cmd_sfx(args):
    _need_numpy("sfx")
    from . import sfx, wavio

    names = _list(args.sounds, list(sfx.SOUNDS), "sound")
    sfx_dir = os.path.join(args.out, "sfx")
    os.makedirs(sfx_dir, exist_ok=True)
    for name in names:
        for v in range(args.variants):
            path = os.path.join(sfx_dir, f"{name}_{v}.wav" if args.variants > 1 else f"{name}.wav")
            wavio.write_wav(path, sfx.make(name, args.seed + v, args.pitch), sfx.RATE)
        loop = " (loops)" if name in sfx.LOOPING else ""
        print(f"  sfx/{name}{'_*' if args.variants > 1 else ''}.wav{loop}")
    print(f"{len(names) * args.variants} sounds -> {sfx_dir}")


def cmd_music(args):
    _need_numpy("music")
    from . import music, wavio

    out = os.path.join(args.out, "music")
    os.makedirs(out, exist_ok=True)
    for seed in _seeds(args.seeds):
        if args.mood == "battle":
            song = music.compose(seed, args.scale or None, args.key or None, args.tempo or None, args.bars)
            stem = f"theme_{seed}"
        else:
            song = music.compose_mood(args.mood, seed, args.scale or None, args.key or None, args.tempo or None,
                                      args.bars)
            stem = f"{args.mood}_{seed}"
        music.write_midi(song, os.path.join(out, f"{stem}.mid"))
        if not args.midi_only:
            for layer, audio in music.render_layers(song, seed).items():
                wavio.write_wav(os.path.join(out, f"{stem}_{layer}.wav"), audio, music.RATE)
            for kind in ("victory", "defeat") if args.mood == "battle" else ():
                wavio.write_wav(os.path.join(out, f"{stem}_{kind}.wav"), music.render_stinger(kind, song, seed),
                                music.RATE)
                music.write_midi(music.stinger(kind, song), os.path.join(out, f"{stem}_{kind}.mid"))
            if args.stems:
                _write_stems(song, seed, os.path.join(out, f"{stem}_stems"))
        info = song.describe()
        with open(os.path.join(out, f"{stem}.json"), "w") as f:
            json.dump(info, f, indent=1)
        print(f"  {stem}: {info['key']} {info['scale']}, {info['tempo']} bpm, {info['seconds']}s loop")
    print(f"music -> {out}")


def _write_stems(song, seed, folder):
    from . import adaptive, pngio, wavio

    os.makedirs(folder, exist_ok=True)
    score = adaptive.Score(song)
    stems = adaptive.render_stems(score, seed)
    music_rate = adaptive.RATE
    for name, audio in stems.items():
        wavio.write_wav(os.path.join(folder, f"{name}.wav"), audio, music_rate)
    stings = adaptive.render_stingers(score, seed=seed)
    for kind, audio in stings.items():
        wavio.write_wav(os.path.join(folder, f"stinger_{kind}.wav"), audio, music_rate)
    t = score.seconds
    curve = [(0, 0.0), (t * 0.25, 0.5), (t * 0.5, "threat", 1.0), (t * 0.5, 0.15), (t * 0.75, "calm")]
    demo = adaptive.render_adaptive(score, curve, t * 1.5, stems=stems, stingers=stings)
    wavio.write_wav(os.path.join(folder, "demo.wav"), demo["audio"], music_rate)
    pngio.write_png(os.path.join(folder, "demo.png"), adaptive.chart(score, demo, 720))
    with open(os.path.join(folder, "score.json"), "w") as f:
        json.dump(score.to_dict(), f, indent=1)


def cmd_effects(args):
    _need_numpy("effects")
    from . import effects, pngio

    names = _list(args.effects, list(effects.EFFECTS), "effect")
    out = os.path.join(args.out, "effects")
    os.makedirs(out, exist_ok=True)
    index = {}
    for name in names:
        frames, info = effects.make(name, args.size or None, args.seed, args.frames or None)
        pngio.write_png(os.path.join(out, f"{name}.png"), effects.sheet(frames, args.columns or None))
        index[name] = info
        print(f"  effects/{name}.png  {info['frames']} frames of {info['size']}px, {info['blend']} blend")
    with open(os.path.join(out, "effects.json"), "w") as f:
        json.dump(index, f, indent=1)
    print(f"{len(names)} effects -> {out}")


def cmd_decals(args):
    _need_numpy("decals")
    from . import decals, pngio

    names = _list(args.decals, decals.NAMES, "decal")
    out = os.path.join(args.out, "decals")
    os.makedirs(out, exist_ok=True)
    for name in names:
        img, info = decals.make(name, args.size, args.seed)
        pngio.write_png(os.path.join(out, f"{name}.png"), img)
        pngio.write_png(os.path.join(out, f"{name}_normal.png"), decals.normal(name, args.size, args.seed))
        print(f"  decals/{name}.png  {info['size_m']} m, {info['surface']}")
    sheet, index, nsheet = decals.atlas(names, args.size, args.seed, normals=True)
    pngio.write_png(os.path.join(out, "decals_atlas.png"), sheet)
    pngio.write_png(os.path.join(out, "decals_atlas_normal.png"), nsheet)
    with open(os.path.join(out, "decals.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, indent=1)
    print(f"{len(names)} decals -> {out}")


def cmd_weather(args):
    _need_numpy("weather")
    from . import effects, pngio, weather

    out = os.path.join(args.out, "weather")
    os.makedirs(out, exist_ok=True)
    index = {"sprites": {}, "overlays": {}, "presets": {}}
    for name in _list(args.sprites, list(weather.SPRITES), "sprite"):
        frames, info = weather.sprite(name, args.size, args.seed)
        pngio.write_png(os.path.join(out, f"{name}.png"), effects.sheet(frames))
        index["sprites"][name] = info
        print(f"  weather/{name}.png  {info['frames']} {'variants' if info['variants'] else 'frames'}")
    for name in _list(args.overlays, weather.OVERLAYS, "overlay"):
        frames, info = weather.overlay(name, args.overlay_size, args.frames, args.seed)
        pngio.write_png(os.path.join(out, f"overlay_{name}.png"), effects.sheet(frames, 4))
        index["overlays"][name] = dict(info, columns=min(4, info["frames"]))
        print(f"  weather/overlay_{name}.png  {info['frames']} frames of {info['size']}px")
    for name in weather.NAMES:
        strikes = weather.lightning_times(name, 60, args.seed)
        index["presets"][name] = dict(weather.preset(name), lightning_times=strikes)
    with open(os.path.join(out, "weather.json"), "w", encoding="utf-8") as f:
        json.dump(index, f, indent=1)
    print(f"weather -> {out}")


def cmd_people(args):
    _need_numpy("people")
    from . import people, pngio, render, texgen

    got = people.crowd(args.count, args.seed, args.setting, args.weather, args.style, args.young, args.old)
    out = os.path.join(args.out, "people")
    os.makedirs(out, exist_ok=True)
    stem = f"{args.setting}_{args.weather}_{args.seed}"
    with open(os.path.join(out, stem + ".json"), "w", encoding="utf-8") as f:
        json.dump(got, f)
    folk = texgen.atlas_image(layout="folk", tile=64)
    shots = [render.render(people.build(p), folk, 160, 25, 12, centre=(0, 0.95, 0), radius=1.1, shadow="under")
             for p in got]
    pngio.write_png(os.path.join(out, stem + ".png"), render.contact_sheet(shots, min(10, len(shots))))
    print(f"  people/{stem}.json  {len(got)} people in {got[-1]['group'] + 1} groups")
    print(f"people -> {out}")


def cmd_encounters(args):
    _need_numpy("encounters")
    from . import encounters, pngio, registry

    params = {}
    for item in args.param or []:
        if "=" not in item:
            sys.exit(f"--param takes name=value, not {item!r}")
        k, v = item.split("=", 1)
        params[k.strip()] = v.strip()
    try:
        model = registry.build(args.asset, args.variant, args.seed, **params)
        got = encounters.place(model, args.level, args.encounter_seed, args.difficulty, args.density, args.spread,
                               args.theme)
    except (KeyError, ValueError) as e:
        sys.exit(f"{e} (the kits command lists the assets, variants and params)")
    out = os.path.join(args.out, "encounters")
    os.makedirs(out, exist_ok=True)
    stem = f"{args.asset.replace('/', '_')}_{args.variant or 'default'}_{args.seed}_L{args.level}"
    with open(os.path.join(out, stem + ".json"), "w", encoding="utf-8") as f:
        json.dump(got, f)
    pngio.write_png(os.path.join(out, stem + ".png"), encounters.image(got, args.scale))
    t = got["totals"]
    print(f"  encounters/{stem}.json  {t['encounters']} encounters, {t['enemies']} enemies, {t['xp']} xp, "
          f"{len(got['loot'])} loot, {t['gold']} gold, {len(got['keys'])} keys, {len(got['objectives'])} objectives")
    print(f"encounters -> {out}")


def cmd_level(args):
    _need_numpy("level")
    from . import levelpack, pngio, registry

    params = {}
    for item in args.param or []:
        if "=" not in item:
            sys.exit(f"--param takes name=value, not {item!r}")
        k, v = item.split("=", 1)
        params[k.strip()] = v.strip()
    try:
        model = registry.build(args.asset, args.variant, args.seed, **params)
    except (KeyError, ValueError) as e:
        sys.exit(f"{e} (the kits command lists the assets, variants and params)")
    stem = f"{args.asset.replace('/', '_')}_{args.variant or 'default'}_{args.seed}"
    out = args.out or os.path.join("levels", f"{stem}_{args.engine}")
    data = levelpack.write(model, out, args.engine, args.level, args.encounter_seed, args.difficulty, args.density,
                           not args.empty, tile=args.tile, style=args.style, res_root=args.res_root)
    pngio.write_png(os.path.join(out, "map.png"), levelpack.image(data, args.scale))
    kinds = {}
    for m in data["markers"]:
        kinds[m["kind"]] = kinds.get(m["kind"], 0) + 1
    print(f"  {', '.join(f'{v} {k}' for k, v in sorted(kinds.items()))}; {len(data['lights'])} lights; "
          f"navmesh {len(data['nav']['polygons'])} polygons")
    print(f"level ({args.engine}) -> {out}")


def cmd_nav(args):
    _need_numpy("nav")
    from . import nav, pngio, registry

    params = {}
    for item in args.param or []:
        if "=" not in item:
            sys.exit(f"--param takes name=value, not {item!r}")
        k, v = item.split("=", 1)
        params[k.strip()] = v.strip()
    try:
        model = registry.build(args.asset, args.variant, args.seed, **params)
    except (KeyError, ValueError) as e:
        sys.exit(f"{e} (the kits command lists the assets, variants and params)")
    grid = nav.from_model(model, args.cell, agent_height=args.height, agent_radius=args.radius,
                          max_step=args.step, max_slope=args.slope)
    out = os.path.join(args.out, "nav")
    os.makedirs(out, exist_ok=True)
    stem = f"{args.asset.replace('/', '_')}_{args.variant or 'default'}_{args.seed}"
    data = grid.to_dict()
    if args.path:
        ends = [tuple(float(v) for v in p.split(",")) for p in args.path.split(";")]
        if len(ends) != 2 or any(len(e) != 3 for e in ends):
            sys.exit("--path takes x,y,z;x,y,z")
        data["path"] = grid.path(*ends)
        route = data["path"]
        print("  path: none" if route is None else f"  path: {len(route)} points")
    with open(os.path.join(out, stem + ".json"), "w", encoding="utf-8") as f:
        json.dump(data, f)
    pngio.write_png(os.path.join(out, stem + ".png"), grid.image(args.scale))
    walk = int(grid.walk.sum())
    print(f"  nav/{stem}.json  {grid.size[0]}x{grid.size[1]} cells, {len(grid.node_y)} floors, {walk} walkable")
    print(f"nav -> {out}")


def cmd_emblems(args):
    _need_numpy("emblems")
    from . import emblems, pngio

    out = os.path.join(args.out, "emblems")
    os.makedirs(out, exist_ok=True)
    specs = {}
    for seed in _seeds(args.seeds):
        primary = atlas.parse_colour(args.colour) if args.colour else None
        img, spec = emblems.emblem(seed, primary, args.size)
        pngio.write_png(os.path.join(out, f"emblem_{seed}.png"), img)
        flag_img, _ = emblems.flag(seed, primary, args.size, spec=spec)
        pngio.write_png(os.path.join(out, f"flag_{seed}.png"), flag_img)
        specs[seed] = spec
    with open(os.path.join(out, "emblems.json"), "w") as f:
        json.dump(specs, f, indent=1, default=list)
    print(f"{len(specs)} emblems and flags -> {out}")


def cmd_ui(args):
    _need_numpy("ui")
    from . import pngio, ui

    th = ui.theme(args.team, args.style)
    out = os.path.join(args.out, "ui", f"{args.team.lstrip('#')}_{args.style}")
    os.makedirs(out, exist_ok=True)
    count = ui.save_kit(out, th, args.seed, args.font_scale)["count"]
    if args.portraits:
        kinds = _list(args.portraits, ["tank", "plane", "boat", "soldier", "building"], "kind")
        cat = catalog()
        _, _, at = _atlas(args.scheme, args.team, 64, args.out)
        for kind in kinds:
            build, variants = cat[kind]
            for v in variants:
                model = build(v, args.seed)
                if kind != "building":
                    pngio.write_png(os.path.join(out, f"portrait_{kind}_{v}.png"), ui.portrait(model, at, 96, th))
                for state in ("normal", "hover", "disabled"):
                    suffix = "" if state == "normal" else f"_{state}"
                    pngio.write_png(os.path.join(out, f"icon_{kind}_{v}{suffix}.png"),
                                    ui.build_icon(model, at, 64, th, hotkey=v[0], state=state))
                count += 1
    if args.hud:
        from . import hud

        count += hud.save(os.path.join(out, "hud"), args.hud_size)
    print(f"{count} ui pieces -> {out}")


def cmd_font(args):
    _need_numpy("font")
    from . import fonts

    names = _list(args.preset, list(fonts.PRESETS), "preset") if args.preset or not args.style else []
    made = []
    for name in names:
        made += fonts.save(fonts.preset(name), os.path.join(args.out, "fonts"), name)
    if args.style:
        for style in _list(args.style, fonts.STYLES, "style"):
            opts = dict(style=style, size=args.size, weight=args.weight, italic=args.italic)
            if args.outline:
                opts.update(outline=(16, 16, 20), outline_px=args.outline)
            made += fonts.save(fonts.font(**opts), os.path.join(args.out, "fonts"), f"{style}_{args.size}")
    print(f"{len(made) // 3} fonts (.png, .fnt, .json) -> {os.path.join(args.out, 'fonts')}")


def cmd_icons(args):
    _need_numpy("icons")
    from . import icons

    sets = _list(args.sets, list(icons.SETS), "set")
    styles = _list(args.styles, icons.STYLES, "style")
    sizes = [int(v) for v in args.sizes.split(",")]
    out = os.path.join(args.out, "icons")
    n = icons.save(out, sets, sizes, styles)
    print(f"{n} icon sheets (.png, .json) -> {out}")


def cmd_faction(args):
    from . import faction

    for seed in _seeds(args.seeds):
        f = faction.generate(seed, args.colour or None, args.name_style or None, args.scheme or None)
        print(f"  {f.name} ({f.short_name}): {f.doctrine['name']}, {f.camo_scheme} camo, {len(f.roster)} units")
        if args.json_only:
            os.makedirs(os.path.join(args.out, "factions"), exist_ok=True)
            with open(os.path.join(args.out, "factions", f"faction_{seed}.json"), "w") as fh:
                fh.write(f.to_json())
            continue
        _need_numpy("faction export")
        folder = faction.export(f, os.path.join(args.out, "factions"), tile=args.tile,
                                models=not args.no_models, audio=not args.no_audio)
        from . import pngio
        pngio.write_png(os.path.join(folder, "card.png"), faction.card(f))
        print(f"    -> {folder}")


def cmd_map(args):
    _need_numpy("map")
    from . import terrain

    for seed in _seeds(args.seeds):
        m = terrain.generate(args.size, args.players, args.style, seed, prop_density=args.props)
        folder = os.path.join(args.out, "maps", f"{args.style}_{args.players}p_{seed}")
        m.save(folder, args.px_per_cell)
        if args.glb:
            m.export_glb(os.path.join(folder, "terrain.glb"), step=args.glb_step, px_per_cell=args.px_per_cell)
        print(f"  {m.name}: {args.size}x{args.size} cells, {len(m.starts)} starts, {len(m.resources)} resource "
              f"fields, {len(m.props)} props -> {folder}")


def cmd_dungeon(args):
    from . import dungeon

    folder = os.path.join(args.out, "dungeons")
    os.makedirs(folder, exist_ok=True)
    for variant in args.variants.split(","):
        for seed in _seeds(args.seeds):
            d = dungeon.generate(variant, seed, args.size, args.rooms or None, args.density, args.traps, args.loops)
            base = os.path.join(folder, f"{variant}_{seed}")
            with open(base + ".json", "w", encoding="utf-8") as f:
                json.dump(d.to_dict(), f)
            with open(base + ".txt", "w", encoding="utf-8") as f:
                f.write(d.ascii() + "\n")
            if args.print:
                print(d.ascii())
            print(f"  {variant} {seed}: {args.size}x{args.size} cells, {len(d.rooms)} rooms, {len(d.doors)} doors, "
                  f"{len(d.features)} features -> {base}.json")


def cmd_landscape(args):
    _need_numpy("landscape")
    import numpy as np

    from . import gltf, landscape, pngio, texgen

    for style in args.styles.split(","):
        for seed in _seeds(args.seeds):
            land = landscape.generate(style, seed, args.size, args.cell)
            folder = os.path.join(args.out, "landscapes", f"{style}_{seed}")
            os.makedirs(folder, exist_ok=True)
            span = float(land.heights.max() - land.heights.min()) or 1.0
            pngio.write_png16(os.path.join(folder, "height.png"),
                              ((land.heights - land.heights.min()) / span * 65535).round().astype("uint16"))
            pngio.write_png(os.path.join(folder, "texture.png"), land.texture(args.px))
            spots = {layer: land.scatter(args.scatter, layer, seed=seed) for layer in ("grass", "rock", "sand")}
            info = {"style": style, "seed": seed, "size": land.n, "cell": land.cell, "extent": land.extent,
                    "height_min": float(land.heights.min()), "height_max": float(land.heights.max()),
                    "water": land.water, "palette": land.palette, "layers": landscape.LAYERS,
                    "materials": [land.material(k) for k in landscape.LAYERS],
                    "walkable": land.walkable().astype(int).tolist(),
                    "scatter": {k: [[round(c, 3) for c in p] for p in v] for k, v in spots.items()}}
            with open(os.path.join(folder, "landscape.json"), "w", encoding="utf-8") as f:
                json.dump(info, f)
            if args.glb:
                atlas_png = pngio.encode_png(texgen.atlas_image(layout="wilds", tile=args.tile))
                gltf.export(land.model(args.chunks), os.path.join(folder, "landscape.glb"), texture_png=atlas_png)
            if args.water and land.water is not None:
                frames = landscape.water_frames(args.water, seed=seed)
                pngio.write_png(os.path.join(folder, "water.png"), np.concatenate(frames, 1))
                pngio.write_png(os.path.join(folder, "water_normals.png"),
                                np.concatenate(landscape.water_frames(args.water, seed=seed, normals=True), 1))
            print(f"  {style} {seed}: {land.extent:g} m across, {span:.1f} m relief, water "
                  f"{'none' if land.water is None else f'{land.water:.1f} m'} -> {folder}")


def cmd_region(args):
    _need_numpy("region")
    from . import region

    for style in args.styles.split(","):
        for seed in _seeds(args.seeds):
            at = tuple(int(v) for v in args.at.split(",")) if args.at else None
            counts = None
            if args.settlements:
                counts = {k: int(v) for k, v in (kv.split("=") for kv in args.settlements.split(","))}
            r = region.generate(style, args.era, seed, args.size, at, args.density, counts, args.decay,
                                race=args.race or None)
            folder = os.path.join(args.out, "regions", f"{style}_{args.era}_{seed}"
                                  + (f"_{args.race}" if args.race else ""))
            if args.chunks == "all":
                chunks = "all"
            elif args.chunks == "towns":
                chunks = sorted({(c // region.CHUNK, d // region.CHUNK) for s in r.settlements if s.kind != "farm"
                                 for c in range(s.rect[0], s.rect[2], 4) for d in range(s.rect[1], s.rect[3], 4)})
            elif args.chunks:
                chunks = [tuple(int(v) for v in c.split(",")) for c in args.chunks.split(";")]
            else:
                chunks = []
            region.write(r, folder, chunks, args.engine, tile=args.tile, nature=not args.no_nature)
            kinds = {}
            for s in r.settlements:
                kinds[s.kind] = kinds.get(s.kind, 0) + 1
            print(f"  {r.name} ({style}, {args.era}, seed {seed}, at {r.at}): "
                  + ", ".join(f"{v} {k}{'s' if v > 1 else ''}" for k, v in kinds.items())
                  + f", {len(r.paths)} roads -> {folder}")


def cmd_space(args):
    _need_numpy("space")
    import json

    import numpy as np

    from . import galaxy, pngio, space

    def save(folder, name, img):
        os.makedirs(folder, exist_ok=True)
        pngio.write_png(os.path.join(folder, name), img)

    def dump(folder, name, data):
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, name), "w") as f:
            json.dump(data, f, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))

    def sky_out(sk, folder):
        if args.cubemap:
            for face, img in sk.cubemap(args.cubemap).items():
                save(folder, f"sky_{face}.png", img)
        if args.panorama:
            save(folder, "sky_panorama.png", sk.panorama(args.panorama))
        dump(folder, "sky_lighting.json", sk.lighting())

    for seed in _seeds(args.seeds):
        what = args.what
        if what == "sky":
            if not args.cubemap and not args.panorama:
                args.cubemap = 512
            for preset in (args.variant or "deep").split(","):
                folder = os.path.join(args.out, "space", "skies", f"{preset}_{seed}")
                sky_out(space.sky(preset, seed), folder)
                print(f"  sky {preset} {seed} -> {folder}")
        elif what == "planet":
            for kind in (args.variant or "terran").split(","):
                p = space.planet(kind, seed)
                folder = os.path.join(args.out, "space", "planets", f"{kind}_{seed}")
                save(folder, "surface.png", p.texture(args.width))
                glow = p.glow_texture(args.width)
                if glow is not None:
                    save(folder, "glow.png", glow)
                clouds = p.cloud_texture(args.width)
                if clouds is not None:
                    save(folder, "clouds.png", clouds)
                rings = p.ring_texture(256)
                if rings is not None:
                    save(folder, "rings.png", rings.transpose(1, 0, 2))
                save(folder, "render.png", p.render(args.render))
                dump(folder, "planet.json", p.info())
                print(f"  planet {kind} {seed} ({round(p.radius_km)} km) -> {folder}")
        elif what == "star":
            for kind in (args.variant or "yellow").split(","):
                st = space.star(kind, seed)
                folder = os.path.join(args.out, "space", "stars", f"{kind}_{seed}")
                save(folder, "surface.png", st.texture(args.width // 2))
                save(folder, "render.png", st.render(args.render))
                dump(folder, "star.json", {"kind": kind, "kelvin": st.kelvin, "colour": st.colour,
                                           "radius": st.radius, "luminosity": st.luminosity,
                                           "habitable_zone": st.habitable_zone()})
                print(f"  star {kind} {seed} -> {folder}")
        elif what == "system":
            star = None if args.variant in ("", "random") else args.variant
            s = galaxy.system(seed, star)
            folder = os.path.join(args.out, "space", "systems", f"{s.name.lower()}_{seed}")
            dump(folder, "system.json", dict(s.to_dict(), layout=s.layout(args.scale)))
            save(folder, "map.png", s.map_image(args.map))
            if args.cubemap or args.panorama:
                sky_out(s.sky(), folder)
            print(f"  system {s.name} ({s.star.kind}): {len(s.planets)} planets, {len(s.bodies)} bodies -> {folder}")
        elif what == "land":
            from . import landing
            for kind in (args.variant or "terran").split(","):
                kw = {"lat": args.lat, "lon": args.lon} if args.lat is not None and args.lon is not None else {}
                site = landing.Landing(kind, seed=seed, size=args.size, **kw)
                info = site.info()
                folder = os.path.join(args.out, "space", "landings", f"{kind}_{seed}")
                chunks = args.chunks if args.chunks in ("zone", "all", "none") else \
                    [tuple(int(v) for v in c.split("_")) for c in args.chunks.split(",")]
                site.write(folder, chunks=None if chunks == "none" else chunks, engine=args.engine)
                dump(folder, "sites.json", landing.sites(site.planet, 8, seed))
                if args.steps:
                    path = site.descent(args.steps)
                    dump(folder, "descent.json", [{k: v for k, v in s.items()} for s in path])
                    if args.views:
                        w = args.views
                        imgs = [site.view(s, w, w * 9 // 16) for s in path]
                        cols = 3 if len(imgs) > 4 else len(imgs)
                        rows = [np.concatenate(imgs[i:i + cols] + [np.zeros_like(imgs[0])] * (i + cols - len(imgs)), 1)
                                for i in range(0, len(imgs), cols)]
                        save(folder, "descent.png", np.concatenate(rows, 0))
                print(f"  landing {kind} {seed}: {info['biome']} at {info['lat']}, {info['lon']} "
                      f"({info['region_style']}, {'settled ' + info['era'] if info['inhabited'] else 'colony'}) "
                      f"-> {folder}")
        else:
            shape = args.variant if args.variant not in ("", "random") else "spiral"
            g = galaxy.generate(shape, seed, args.count)
            folder = os.path.join(args.out, "space", "galaxies", f"{shape}_{seed}")
            dump(folder, "galaxy.json", g.to_dict())
            save(folder, "map.png", g.map_image(args.map))
            for i in range(min(args.systems, len(g.systems))):
                s = g.system(i)
                sub_ = os.path.join(folder, "systems", f"{i:03d}_{s.name.lower()}")
                dump(sub_, "system.json", dict(s.to_dict(), layout=s.layout(args.scale)))
                save(sub_, "map.png", s.map_image(args.map // 2))
                if args.cubemap or args.panorama:
                    sky_out(g.sky(i), sub_)
            print(f"  galaxy {shape} {seed}: {len(g.systems)} systems, {len(g.lanes)} lanes, "
                  f"{len(g.factions)} factions -> {folder}")


def cmd_sky(args):
    _need_numpy("sky")
    from . import pngio, sky

    for preset in args.presets.split(","):
        for seed in _seeds(args.seeds):
            s = sky.make(preset, seed)
            folder = os.path.join(args.out, "skies", f"{preset}_{seed}")
            os.makedirs(folder, exist_ok=True)
            for name, img in s.cubemap(args.size).items():
                pngio.write_png(os.path.join(folder, f"{name}.png"), img)
            if args.panorama:
                pngio.write_png(os.path.join(folder, "panorama.png"), s.panorama(args.panorama))
            with open(os.path.join(folder, "lighting.json"), "w", encoding="utf-8") as f:
                json.dump(s.lighting(), f, indent=1)
            print(f"  {preset} {seed}: 6 x {args.size}px faces -> {folder}")


def cmd_rpg(args):
    from . import rpg

    folder = os.path.join(args.out, "rpg")
    os.makedirs(folder, exist_ok=True)
    for seed in _seeds(args.seeds):
        v = rpg.village(seed, args.level, args.quests)
        with open(os.path.join(folder, f"village_{seed}.json"), "w", encoding="utf-8") as f:
            json.dump(v, f, indent=1)
        print(f"  {v['town']}: {len(v['npcs'])} NPCs, {len(v['quests'])} quests near {v['dungeon']}")
    tables = {"items": {v: rpg.item(v, args.level, "common") for v in rpg.item_variants()},
              "enemies": {v: rpg.enemy(v, args.level) for v in rpg.ENEMIES},
              "heroes": {v: rpg.hero(v, args.level) for v in rpg.CLASSES},
              "loot_tables": rpg.LOOT_TABLES, "rarities": rpg.RARITIES,
              "xp_to_next": {n: rpg.xp_to_next(n) for n in range(1, 31)}}
    with open(os.path.join(folder, f"tables_level{args.level}.json"), "w", encoding="utf-8") as f:
        json.dump(tables, f, indent=1)
    print(f"  {len(tables['items'])} items, {len(tables['enemies'])} enemies at level {args.level} -> {folder}")


def cmd_platformer(args):
    from . import platformer, pngio

    for seed in _seeds(args.seeds):
        for theme in args.themes.split(","):
            lv = platformer.generate(theme, seed, args.length, args.difficulty, movers=not args.no_movers)
            folder = os.path.join(args.out, "platformer", f"{theme}_{seed}")
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, "level.json"), "w", encoding="utf-8") as f:
                json.dump(lv.to_dict(), f)
            with open(os.path.join(folder, "level.txt"), "w", encoding="utf-8") as f:
                f.write(lv.ascii() + "\n")
            ts = platformer.tileset(theme, args.tile)
            pngio.write_png(os.path.join(folder, "tileset.png"), ts[0])
            with open(os.path.join(folder, "tileset.json"), "w", encoding="utf-8") as f:
                json.dump(ts[1], f)
            with open(os.path.join(folder, "level.tmj"), "w", encoding="utf-8") as f:
                json.dump(platformer.to_tiled(lv, args.tile, "tileset.png"), f)
            for i, layer in enumerate(platformer.backdrop(theme, 960, 540, seed)):
                pngio.write_png(os.path.join(folder, f"backdrop_{i}.png"), layer["image"])
            if args.preview:
                pngio.write_png(os.path.join(folder, "preview.png"), platformer.preview(lv, 16, sprites=True))
            if args.sprites:
                img, info = platformer.player_sheet(args.hero, args.tile)
                pngio.write_png(os.path.join(folder, f"player_{args.hero}.png"), img)
                with open(os.path.join(folder, f"player_{args.hero}.json"), "w", encoding="utf-8") as f:
                    json.dump(info, f)
                for kind, (asset, variant) in platformer.THEMES[theme]["enemies"].items():
                    img, info = platformer.enemy_sheet(asset, variant, args.tile)
                    pngio.write_png(os.path.join(folder, f"foe_{variant}.png"), img)
                    with open(os.path.join(folder, f"foe_{variant}.json"), "w", encoding="utf-8") as f:
                        json.dump(info, f)
            counts = {}
            for e in lv.entities:
                counts[e["kind"]] = counts.get(e["kind"], 0) + 1
            print(f"{theme} {seed}: {lv.width}x{lv.height}, {counts.get('coin', 0)} coins, {counts.get('gem', 0)} gems, "
                  f"{counts.get('enemy', 0)} foes, route of {len(lv.route)} steps -> {folder}")


def cmd_cards(args):
    from . import cards, pngio, puzzles

    folder = os.path.join(args.out, "cards")
    os.makedirs(folder, exist_ok=True)
    for style in args.styles.split(","):
        sheet, info = cards.deck_sheet(args.width, style, args.figures, back_seed=0, jokers=args.jokers)
        pngio.write_png(os.path.join(folder, f"deck_{style}.png"), sheet)
        with open(os.path.join(folder, f"deck_{style}.json"), "w", encoding="utf-8") as f:
            json.dump(info, f)
    for seed in _seeds(args.seeds):
        pngio.write_png(os.path.join(folder, f"back_{seed}.png"), cards.card_back(seed, args.width))
        pngio.write_png(os.path.join(folder, f"game_card_{seed}.png"), cards.game_card(
            f"Card {seed}", "Rules text goes here. It wraps to fit the box.", cost=seed % 9 + 1,
            stats=(seed % 5 + 1, seed % 7 + 2), kind=list(cards.KINDS)[seed % 4],
            rarity=list(cards.FRAMES)[seed % 5], seed=seed))
    for k, gem in enumerate(puzzles.gem_images(48, 8)):
        pngio.write_png(os.path.join(folder, f"gem_{k}.png"), gem)
    print(f"decks ({args.styles}), {len(_seeds(args.seeds))} backs and game cards, 8 gems -> {folder}")


def cmd_puzzles(args):
    from . import puzzles

    folder = os.path.join(args.out, "puzzles")
    os.makedirs(folder, exist_ok=True)
    out = {}
    for seed in _seeds(args.seeds):
        out[seed] = {
            "sudoku": puzzles.sudoku(seed, args.clues).to_dict(),
            "nonogram": puzzles.nonogram(seed, args.size).to_dict(),
            "maze": puzzles.maze(args.size * 2, args.size + 4, seed).to_dict(),
            "sliding": puzzles.sliding(4, seed).to_dict(),
            "minesweeper": puzzles.minesweeper(16, 12, 30, (6, 8), seed).to_dict(),
            "wordsearch": puzzles.wordsearch(args.words.split(","), 12, seed).to_dict(),
        }
    with open(os.path.join(folder, "puzzles.json"), "w", encoding="utf-8") as f:
        json.dump(out, f)
    print(f"{len(out)} sets of sudoku, nonogram, maze, sliding, minesweeper and word search -> {folder}")


def cmd_story(args):
    from . import story

    arcs = _list(args.arc, sorted(story.ARCS), "arc")
    for seed in _seeds(args.seeds):
        for arc in arcs:
            ch = story.chain(seed, args.level, arc)
            print(f"  {ch['title']} ({arc} {seed}, level {args.level}): {ch['hook']}")
            for e in ch["endings"]:
                w = story.walkthrough(ch, prefer=[e["if"]], seed=seed)
                done = len(w["done"])
                got = w["ending"]["title"] if w["ending"] else "none (stuck)"
                print(f"    choosing {e['if']}: {done} quests, ending {got}")
            if args.json_only:
                os.makedirs(os.path.join(args.out, "story"), exist_ok=True)
                with open(os.path.join(args.out, "story", f"{arc}_{seed}.json"), "w") as fh:
                    json.dump(ch, fh, indent=1, default=str)
                continue
            _need_numpy("story chart")
            folder = os.path.join(args.out, "story", f"{arc}_{seed}")
            story.save(ch, folder, with_portraits=args.portraits)
            print(f"    -> {folder}")


def cmd_voices(args):
    _need_numpy("voices")
    from . import voices, wavio

    folder = os.path.join(args.out, "voices")
    if args.say:
        os.makedirs(folder, exist_ok=True)
        lang = voices.Language(_seeds(args.seeds)[0], args.style or None)
        for kind in _list(args.kinds, sorted(voices.KINDS), "voice"):
            line = voices.speak(args.say, voices.voice(kind, _seeds(args.seeds)[0]), lang, mood=args.mood)
            path = os.path.join(folder, f"say_{kind}{'_radio' * args.radio}.wav")
            wavio.write_wav(path, voices.radio(line.audio) if args.radio else line.audio)
            print(f"  {kind}: {line.made} ({line.seconds:.1f}s) -> {path}")
        return
    for seed in _seeds(args.seeds):
        lang = voices.Language(seed, args.style or None)
        kinds = _list(args.kinds, sorted(voices.KINDS), "voice")
        out = os.path.join(folder, f"{lang.style}_{seed}")
        files = voices.save(out, seed, kinds, args.style or None)
        print(f"  {lang.style} {seed}: {lang.translate('Well met, traveller! Is that you?')} "
              f"({len(files)} files) -> {out}")


def cmd_craft(args):
    from . import craft

    folder = os.path.join(args.out, "craft")
    os.makedirs(folder, exist_ok=True)
    era = args.era or None
    air = [k for k in craft.kinds(era) if k in craft.AIRCRAFT]
    sea_kinds = [k for k in craft.kinds(era) if k in craft.BOATS]
    if args.list:
        for k in air:
            a = craft.AIRCRAFT[k]
            print(f"  {k:13s} {a['cls']:7s} {a['era']:8s} top {a['top']:5.0f} m/s  stall {a['stall']:4.0f}  "
                  f"seats {a['seats']:3d}  {a['about']}")
        for k in sea_kinds:
            b = craft.BOATS[k]
            print(f"  {k:13s} {b['drive']:7s} {b['era']:8s} top {b['top']:5.1f} m/s  {b['length']:5.1f} m  "
                  f"seats {b['seats']:3d}  {b['about']}")
        return
    with open(os.path.join(folder, "craft.json"), "w") as fh:
        json.dump({"aircraft": craft.AIRCRAFT, "boats": craft.BOATS, "sea_states": craft.SEA_STATES}, fh, indent=1)
    sea = craft.Sea(_seeds(args.seeds)[0], args.sea_state, wind=(args.wind_from, args.wind))
    d = sea.describe()
    print(f"  sea: {d['name']}, waves {d['wave_height']} m, wind {d['wind_speed']} m/s from {d['wind_from']}")
    for k in _list(args.kinds, air + sea_kinds, "craft"):
        trace = []
        if k in craft.AIRCRAFT:
            water = craft.AIRCRAFT[k]["lands_on"] == "water"
            c = craft.Flight(k, ground=lambda x, z, w=water: (0.0, w), wind=sea.wind())
            for i in range(int(args.seconds * 10)):
                for _ in range(3):
                    c.step(1 / 30, **craft.autopilot(c, args.altitude, 90 if i > args.seconds * 5 else None))
                trace.append(c.to_dict())
            print(f"  {k}: {c.state} at {c.altitude:.0f} m, {c.speed:.0f} m/s, heading {c.yaw:.0f}")
        else:
            c = craft.Boat(k, sea, heading=0)
            for i in range(int(args.seconds * 10)):
                for _ in range(3):
                    c.step(1 / 30, **craft.helm(c, 90 if i > args.seconds * 5 else 0, depth=10))
                trace.append(c.to_dict())
            print(f"  {k}: {c.state}, {c.speed:.1f} m/s, heading {c.heading:.0f}")
        with open(os.path.join(folder, f"{k}_trace.json"), "w") as fh:
            json.dump({"kind": k, "fps": 10, "frames": trace}, fh)
    print(f"    -> {folder}")


def cmd_cutscene(args):
    from . import cutscene, pngio, racetrack

    folder = os.path.join(args.out, "cutscene")
    os.makedirs(folder, exist_ok=True)
    n = 0
    for seed in _seeds(args.seeds):
        backdrop = None
        if args.kind == "intro":
            tl = cutscene.intro((0, 0, 0), args.size, seed, args.title or None, hero=(4, 0, 2))
        elif args.kind == "dialogue":
            lines = [(k % 2, text) for k, text in enumerate(args.lines.split("|"))]
            tl = cutscene.dialogue((0, 0, 0), (3, 0, 1), lines, ("Ash", "Bryn"), seed)
        else:
            track = racetrack.Track(args.track, seed)
            tl = cutscene.track_intro(track, seed, args.title or None)
            backdrop = track.xz[::4]
        name = f"{args.kind}_{seed}"
        with open(os.path.join(folder, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump({"timeline": tl.to_dict(), "baked": tl.bake(args.fps).round(4).tolist()}, f)
        pngio.write_png(os.path.join(folder, f"{name}.png"), tl.preview(args.preview, backdrop=backdrop))
        n += 1
    print(f"{n} {args.kind} cutscenes (timeline, keyframes at {args.fps} fps, preview) -> {folder}")


def cmd_jrpg(args):
    from . import jrpg, pngio, rpg

    for seed in _seeds(args.seeds):
        w = jrpg.world(seed, args.towns, args.dungeons, args.floors, args.size, args.style)
        folder = os.path.join(args.out, "jrpg", f"world_{seed}")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "world.json"), "w", encoding="utf-8") as f:
            json.dump(w.to_dict(), f)
        for m in w.maps.values():
            with open(os.path.join(folder, f"{m.id}.txt"), "w", encoding="utf-8") as f:
                f.write(m.ascii() + "\n")
            print(f"  {m.id}: {m.name}, {m.width}x{m.height}, {len(m.objects)} objects, {len(m.npcs)} people, "
                  f"{len(m.exits)} exits")
        for view in args.views.split(","):
            ts = jrpg.tileset(args.tile, view, seed)
            pngio.write_png(os.path.join(folder, f"tileset_{view}.png"), ts["image"])
            with open(os.path.join(folder, f"tileset_{view}.json"), "w", encoding="utf-8") as f:
                json.dump({k: v for k, v in ts.items() if k != "image"}, f)
            for mid in (args.previews.split(",") if args.previews else []):
                ids = list(w.maps) if mid == "all" else [mid]
                for i in ids:
                    pngio.write_png(os.path.join(folder, f"{i}_{view}.png"), jrpg.preview(w.maps[i], view, args.tile))
                    print(f"  preview {i} ({view})")
            if args.sprites:
                sprites = os.path.join(folder, "sprites")
                os.makedirs(sprites, exist_ok=True)
                for cls in args.party.split(","):
                    img, info = jrpg.walker_sheet(cls, view, args.tile)
                    pngio.write_png(os.path.join(sprites, f"walk_{cls}_{view}.png"), img)
                    with open(os.path.join(sprites, f"walk_{cls}_{view}.json"), "w", encoding="utf-8") as f:
                        json.dump(info, f)
                print(f"  walkers ({view}) -> {sprites}")
        if args.sprites:
            sprites = os.path.join(folder, "sprites")
            foes = sorted({v for m in w.maps.values() for z in m.zones.values() for v in z["foes"]})
            for v in foes:
                img, info = jrpg.battler_sheet(rpg.enemy(v)["model"], "foe")
                pngio.write_png(os.path.join(sprites, f"battle_{v}.png"), img)
                with open(os.path.join(sprites, f"battle_{v}.json"), "w", encoding="utf-8") as f:
                    json.dump(info, f)
            print(f"  {len(foes)} foes' battle sprites -> {sprites}")
        print(f"world {seed}: {len(w.maps)} maps -> {folder}")


def cmd_alien(args):
    from . import alien, rpg

    if args.theme not in alien.THEMES:
        raise SystemExit(f"unknown theme {args.theme!r}; choose from {', '.join(alien.THEMES)}")
    folder = os.path.join(args.out, "alien")
    os.makedirs(folder, exist_ok=True)
    img = None
    for world in _seeds(args.worlds):
        rows = alien.roster(args.theme, world, args.count or None, args.era)
        foes = alien.register_foes(rows)
        out = {"theme": args.theme, "world": world, "era": args.era, "species": rows,
               "foes": {v: rpg.enemy(v, args.level) for v in foes},
               "models": {sp["id"]: alien.model_ref(sp) for sp in rows}}
        stem = f"{args.theme}_world{world}" + (f"_{args.era}" if args.era else "")
        path = os.path.join(folder, f"{stem}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
        print(f"  world {world}: " + ", ".join(f"{sp['name']} ({sp['label']})" for sp in rows))
        if args.sheet:
            try:
                from . import pngio, render, texgen
            except ImportError:
                print("note: numpy is not installed, so no picture was made")
                continue
            if img is None:
                img = texgen.atlas_image(layout=alien.LAYOUT, tile=64)
            shots = [render.render(alien.build(sp, 1, "warrior" if sp.get("culture") else None), img, args.sheet,
                                   azimuth=60, elevation=20) for sp in rows]
            pngio.write_png(os.path.join(folder, f"{stem}.png"), render.contact_sheet(
                shots, 4, labels=[f"{sp['name']} ({sp['label']})" for sp in rows]))
    print(f"  -> {folder} (models: procibattle kit --kits alien --assets species --variants {args.theme} "
          f"--seeds WORLD --param index=N)")


def cmd_fleet(args):
    from . import fleet

    folder = os.path.join(args.out, "fleet")
    os.makedirs(folder, exist_ok=True)
    img = None
    for seed in _seeds(args.seeds):
        try:
            f = fleet.faction(args.race, args.world, args.era, seed, temperament=args.temperament)
        except ValueError as e:
            raise SystemExit(str(e))
        out = {"faction": f, "encounters": {k: fleet.encounter(f, k, seed) for k in fleet.ENCOUNTERS},
               "npcs": {r: fleet.npc(f, r, seed) for r in fleet.NPC_ROLES}}
        stem = f"{args.race}_world{args.world}_{args.era}_{seed}"
        with open(os.path.join(folder, f"{stem}.json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=1)
        print(f"  {f['name']} ({args.race}, {f['style']}, {f['temperament']}): {len(f['ships'])} ship classes, "
              f"{len(f['orbitals'])} orbitals")
        if args.sheet:
            try:
                from . import pngio, render, texgen
            except ImportError:
                print("note: numpy is not installed, so no picture was made")
                continue
            if img is None:
                img = texgen.atlas_image(layout=fleet.LAYOUT, tile=64)
            look = fleet.look(f)
            models = [fleet.ship(k, r["seed"], **look) for k, r in f["ships"].items()]
            models += [fleet.orbital(k, r["seed"], **look) for k, r in f["orbitals"].items()]
            labels = list(f["ships"]) + list(f["orbitals"])
            shots = [render.render(m, img, args.sheet, azimuth=40, elevation=25) for m in models]
            pngio.write_png(os.path.join(folder, f"{stem}.png"), render.contact_sheet(shots, 6, labels=labels))
    print(f"  -> {folder} (models: procibattle kit --kits fleet --assets ship orbital --param style=...)")


def cmd_shipyard(args):
    from . import shipyard as sy

    folder = os.path.join(args.out, "shipyard")
    os.makedirs(folder, exist_ok=True)
    if args.parts:
        path = os.path.join(folder, "parts.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"parts": sy.PARTS, "slots": sy.SLOTS, "voxel_caps": sy.VOXEL_CAPS}, fh, indent=1)
        print(f"  {len(sy.PARTS)} parts in {len(sy.FAMILIES)} families -> {path}")
    designs = []
    if args.design:
        for path in args.design:
            with open(path, encoding="utf-8") as fh:
                designs.append((os.path.splitext(os.path.basename(path))[0], json.load(fh)))
    else:
        for cls in args.classes or sy.CLASSES:
            if cls not in sy.SLOTS:
                raise SystemExit(f"unknown ship class {cls!r}: use one of {sy.CLASSES}")
            if args.mode in ("standard", "both"):
                designs.append((f"{cls}_{args.style}_mk{args.tier}", sy.stock(cls, args.style, tier=args.tier)))
            if args.mode in ("voxel", "both"):
                designs.append((f"{cls}_{args.style}_mk{args.tier}_voxel",
                                sy.voxel_stock(cls, args.style, tier=args.tier)))
    models, labels = [], []
    for stem, d in designs:
        problems = sy.validate(d, era=args.era)
        st = sy.stats(d)
        with open(os.path.join(folder, f"{stem}.json"), "w", encoding="utf-8") as fh:
            json.dump({"design": d, "stats": st, "problems": problems}, fh, indent=1)
        extra = f", {st['voxels']}/{st['cap']} voxels" if "voxels" in st else ""
        print(f"  {stem}: hull {st['hull']}, shield {st['shield']}, speed {st['speed']}, dps {st['dps']}, "
              f"power {st['power']['use']}/{st['power']['supply']}, {st['cost']} cr{extra}"
              + (f"  PROBLEMS: {'; '.join(p['problem'] for p in problems)}" if problems else ""))
        if args.vox and d.get("mode") == "voxel":
            from . import voxel
            voxel.write_vox(sy.VoxelShip.load(d).vox(), os.path.join(folder, f"{stem}.vox"))
        if args.sheet:
            models.append(sy.build(d))
            labels.append(stem)
    if models:
        try:
            from . import pngio, render, texgen
        except ImportError:
            print("note: numpy is not installed, so no picture was made")
        else:
            img = texgen.atlas_image(layout=sy.LAYOUT, tile=64)
            shots = [render.render(m, img, args.sheet, azimuth=40, elevation=25) for m in models]
            pngio.write_png(os.path.join(folder, "ships.png"), render.contact_sheet(shots, 5, labels=labels))
    print(f"  -> {folder} (models: procibattle kit --kits shipyard --assets ship part --param mode=voxel)")


def cmd_convert(args):
    from . import convert, modelin

    for path in args.models:
        out = args.output or os.path.dirname(path)
        if len(args.models) > 1 or os.path.isdir(out) or not out.endswith(".py"):
            out = os.path.join(out, convert.file_name(path))
        try:
            print(convert.convert(path, out, args.name or None, args.height or None, args.scale, args.up, args.place,
                                  not args.colours, args.triangles, args.detail))
        except (OSError, modelin.ModelError, ValueError) as e:
            sys.exit(f"{path}: {e}")


def add_convert_arguments(sp):
    sp.add_argument("models", nargs="+", help=".glb, .gltf or .obj files")
    sp.add_argument("-o", "--output", default="", help="the .py to write, or a folder (default: beside the model)")
    sp.add_argument("--name", default="", help="what to call it (default: the file's name)")
    sp.add_argument("--height", type=float, default=0.0, help="metres it should be")
    sp.add_argument("--scale", type=float, default=1.0, help="or how many times its size")
    sp.add_argument("--up", choices=("y", "z"), default="y", help="z: for a model that lies on its back")
    sp.add_argument("--place", action="store_true", help="keep it where it is, not on the floor in the middle")
    sp.add_argument("--colours", action="store_true", help="colours instead of pictures: plainer, and easier to change")
    sp.add_argument("--triangles", type=int, default=20000, help="thin it out above so many (default %(default)s)")
    sp.add_argument("--detail", type=int, default=256, help="pixels a side of a picture (default %(default)s)")
    sp.set_defaults(func=cmd_convert)


def cmd_kits(args):
    from . import registry

    for kit in registry.kits():
        assets = registry.assets(kit=kit)
        layouts = ", ".join(sorted({a.layout for a in assets}))
        print(f"{kit}  ({len(assets)} assets, atlas layout {layouts})")
        for a in assets:
            tags = ", ".join(sorted(a.tags))
            print(f"  {a.name:<16} {', '.join(a.variants)}" + (f"   [{tags}]" if tags else ""))
            for k, prm in a.params.items():
                print(f"  {'':<16}   --param {k}={prm.describe()}" + (f"  {prm.doc}" if prm.doc else ""))


def cmd_kit(args):
    from . import mesh, registry

    kits = _list(args.kits, registry.kits(), "kit")
    names = None if args.assets == "all" else [a.strip() for a in args.assets.split(",") if a.strip()]
    chosen = registry.assets(kit=kits, names=names)
    if not chosen:
        sys.exit("nothing to generate: check --kits/--assets")
    formats = _list(args.formats, ["glb", "obj", "vox", "voxglb"], "format")
    seeds = _seeds(args.seeds)
    user_params = {}
    for item in args.param or []:
        if "=" not in item:
            sys.exit(f"--param takes name=value, not {item!r}")
        k, v = item.split("=", 1)
        user_params[k.strip()] = v.strip()
    unused = sorted(set(user_params) - {k for a in chosen for k in a.params})
    if unused:
        sys.exit(f"no chosen asset takes --param {', '.join(unused)} (the kits command lists each asset's params)")
    textures, previews, count = {}, [], 0
    for asset in chosen:
        variants = asset.variants if args.variants == "all" else \
            [v for v in args.variants.split(",") if v in asset.variants]
        folder = os.path.join(args.out, "kits", asset.kit)
        tex_name = f"atlas_{asset.layout}" + ("" if args.style == "textured" else f"_{args.style}") + ".png"
        key = (asset.kit, asset.layout)
        if key not in textures:
            try:
                from . import pngio, texgen
                img = texgen.atlas_image(args.scheme, args.team, args.tile, layout=asset.layout, style=args.style)
                os.makedirs(os.path.join(folder, "textures"), exist_ok=True)
                png = pngio.encode_png(img)
                with open(os.path.join(folder, "textures", tex_name), "wb") as f:
                    f.write(png)
                textures[key] = (img, png)
            except ImportError:
                print("note: numpy is not installed, so no atlas or preview was made")
                textures[key] = (None, None)
        img, png = textures[key]
        mdir = os.path.join(folder, "models")
        os.makedirs(mdir, exist_ok=True)
        params = {k: v for k, v in user_params.items() if k in asset.params}
        tag = "".join(f"_{k}{v}" for k, v in sorted(params.items()))
        for v in variants:
            for seed in seeds:
                model = asset.build(v, seed, **params)
                base = os.path.join(mdir, f"{asset.name}_{v}_{seed}{tag}")
                rel = f"../textures/{tex_name}"
                if "glb" in formats:
                    mesh.export_glb(model, base + ".glb", texture_png=png if args.embed else None, texture_uri=rel)
                if "obj" in formats:
                    mesh.export_obj(model, base + ".obj", texture=rel)
                if ("vox" in formats or "voxglb" in formats) and img is None:
                    sys.exit("voxel output needs numpy")
                if "vox" in formats:
                    from . import voxel
                    frames = [model]
                    names = [base + ".vox"]
                    if args.vox_clips and (asset.clips_take_params or not params):  # or the default params
                        for cname, clip in asset.clips(v, seed, **params).items():
                            for i, fm in enumerate(clip["models"]):
                                frames.append(fm)
                                names.append(f"{base}_{cname}_{i}.vox")
                    vox = voxel.voxelize_frames(frames, img, args.vpm, args.vox_fill, parts=args.vox_parts)
                    for vx, path in zip(vox, names):
                        voxel.write_vox(vx, path)
                if "voxglb" in formats:
                    from . import gltf, voxel
                    vmodel, pal_png = voxel.voxel_model(model, img, args.vpm, args.vox_fill)
                    gltf.export(vmodel, base + "_vox.glb", texture_png=pal_png,
                                clips=asset.clips(v, seed, **params) if asset.clips_take_params or not params
                                else None)
                mesh.export_meta(model, base + ".json")
                count += 1
                if args.preview and img is not None:
                    from . import render
                    previews.append(render.render(model, img, args.preview_size, 35, 35))
        print(f"  {asset.id}: {len(variants) * len(seeds)} models -> {mdir}")
    if previews:
        from . import pngio, render
        path = os.path.join(args.out, "kits", "preview_" + "_".join(kits) + ".png")
        pngio.write_png(path, render.contact_sheet(previews, 8))
        print(f"  preview -> {path}")
    print(f"{count} models")


def cmd_audit(args):
    import json
    from . import audit, registry

    if args.text:
        rows = audit.text_report(tile=args.tile or None, seed=args.seed)
        bad = [r for r in rows if r["problems"]]
        for r in bad:
            print(f"  {r['layout']}/{r['material']} {r['text']!r} ({r['px']:.0f} px, contrast {r['contrast']}): "
                  f"{', '.join(r['problems'])}")
        print(f"{len(rows)} strings and blocks of small print in "
              f"{len({r['material'] for r in rows})} materials; {len(bad)} with problems")
        if args.json:
            with open(args.json, "w") as f:
                json.dump(rows, f, indent=1)
            print("wrote", args.json)
        return
    kits = _list(args.kits, registry.kits(), "kit")
    names = None if args.assets == "all" else {a.strip() for a in args.assets.split(",") if a.strip()}
    out, table = {}, []
    for kit in kits:
        rows = [r for r in audit.kit_report(kit, seed=args.seed)
                if names is None or r[0].split("/", 1)[1] in names]
        if not rows:
            continue
        out[kit] = [[aid, v, {k: x for k, x in r.items() if k != "worst"}] for aid, v, r in rows]
        sm = audit.summary(rows)
        if sm:
            table.append((kit, sm))
        for aid, v, r in rows:
            if "error" in r:
                print(f"  {aid} {v}: error {r['error']}")
            elif r["zfight_frac"] > args.flag:
                print(f"  {aid} {v}: z-fight {r['zfight_frac'] * 100:.2f}% of its surface, score {r['score']:.1f}")
    print(f"{'kit':<16} {'n':>4} {'score':>6} {'tris':>8} {'zf%':>6} {'stretch%':>9} {'coarse%':>8} {'spread':>7}")
    for kit, sm in sorted(table, key=lambda t: t[1]["score"]):
        print(f"{kit:<16} {sm['n']:>4} {sm['score']:>6.1f} {sm['tris']:>8.0f} {sm['zfight_frac'] * 100:>6.2f} "
              f"{sm['stretch_frac'] * 100:>9.1f} {sm['coarse_frac'] * 100:>8.1f} {sm['spread']:>7.2f}")
    if args.json:
        with open(args.json, "w") as f:
            json.dump(out, f, indent=1)
        print("wrote", args.json)


def cmd_recipe(args):
    try:
        _recipe(args)
    except ValueError as e:  # bad recipes and unknown assets
        sys.exit(f"recipe: {e}")


def _recipe(args):
    from . import gltf, recipe, registry

    if args.action == "new":
        if len(args.target) != 2:
            sys.exit("recipe new NAME KIT/ASSET")
        name, asset_id = args.target
        asset = registry.get(asset_id)
        path = os.path.join(args.dir, name + ".json")
        if os.path.exists(path):
            sys.exit(f"{path} already exists")
        recipe.save(recipe.new(name, asset.id, args.variant or asset.variants[0]), path)
        print(f"wrote {path}")
        return
    for target in args.target:
        r = recipe.load(target) if target.endswith(".json") else registry.get(target).recipe
        if args.action == "info":
            m = recipe.build(r)
            print(f"{r['name']}: {r['base']['asset']} + {len(r.get('steps', []))} steps, "
                  f"{m.triangle_count()} triangles, atlas {m.meta['atlas']}")
            print("  parts:   " + ", ".join(m.parts))
            print("  sockets: " + ", ".join(m.meta.get("sockets", {})))
            print("  params:  " + ", ".join(f"{k}={v}" for k, v in m.meta["params"].items()))
            continue
        _need_numpy("recipe build")
        from . import pngio, texgen
        os.makedirs(os.path.join(args.out, "textures"), exist_ok=True)
        for seed in _seeds(args.seeds) if args.seeds else [r.get("seed", 0)]:
            for variant in args.variants.split(",") if args.variants else [None]:
                m = recipe.build(r, seed, variant)
                tex = f"atlas_{m.meta['atlas']}" + ("" if args.style == "textured" else f"_{args.style}") + ".png"
                tex_path = os.path.join(args.out, "textures", tex)
                if not os.path.exists(tex_path):
                    pngio.write_png(tex_path, texgen.atlas_image(tile=args.tile, layout=m.meta["atlas"],
                                                                 style=args.style))
                base = os.path.join(args.out, f"{r['name']}_{variant or 'default'}_{seed}")
                gltf.export(m, base + ".glb", texture_uri=f"textures/{tex}",
                            clips=recipe.clips(r, seed, variant) if args.clips else None)
                mesh.export_meta(m, base + ".json")
                print(f"  {base}.glb  ({m.triangle_count()} triangles)")


def cmd_gui(args):
    _need_numpy("gui")
    from .gui import server
    server.serve(args.port, not args.no_browser, args.recipes)


def cmd_export(args):
    _need_numpy("export")
    from . import bundle

    targets = _list(args.target, list(bundle.TARGETS), "target")
    from . import registry
    kits = _list(args.kits, registry.kits(), "kit")
    kinds = None if args.kinds == "all" else [k.strip() for k in args.kinds.split(",") if k.strip()]
    variants = None if args.variants == "all" else [v.strip() for v in args.variants.split(",") if v.strip()]
    vlist = _list(args.views, ["side", "iso", "topdown"], "view")
    cache = {}  # sheets rendered for one target are copied into the next
    for t in targets:
        t0 = time.time()
        print(f"== {t}")
        root = bundle.build(t, args.out, vlist, kinds, args.seed, args.scheme, args.team, args.topdown_tile,
                            args.iso_tile, args.side_ppm, args.map_size, args.map_style, args.players, args.tile,
                            False if args.no_audio else None, variants, not args.no_turrets, cache, kits, args.style)
        print(f"{t} -> {root} ({time.time() - t0:.1f}s)")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m procibattle", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp, out_default="assets"):
        sp.add_argument("--out", default=out_default, help="output folder (default: %(default)s)")
        sp.add_argument("--tile", type=int, default=128, help="atlas tile size in pixels (>= 32); atlas = 8x tile")

    def unit_opts(sp):
        sp.add_argument("--kinds", default="all", help=f"comma list of {DEFAULT_KINDS} (default all)")
        sp.add_argument("--variants", default="all", help="comma list of variants, e.g. heavy,apc,fighter,pine")
        sp.add_argument("--seeds", default="0", help="seeds: 0 | 0-4 | 1,5,9 (default %(default)s)")
        sp.add_argument("--scheme", default="woodland", choices=sorted(atlas.SCHEMES), help="camo scheme")
        sp.add_argument("--boat-scheme", default="navy", help="scheme for boats (default %(default)s; '' = --scheme)")
        sp.add_argument("--team", default="blue", help=f"team colour: {', '.join(atlas.TEAMS)} or #rrggbb")
        sp.add_argument("--walk-frames", type=int, default=4, help="soldier walk-cycle frames")

    sp = sub.add_parser("models", help="export 3D models")
    common(sp)
    unit_opts(sp)
    sp.add_argument("--formats", default="glb,obj", help="glb, obj or both (default %(default)s)")
    sp.add_argument("--poses", default="idle", help="soldier poses to export: idle,walk,aim or all")
    sp.add_argument("--lods", default="", help="extra simplified copies, e.g. 0.5,0.25 (written as _lod1, _lod2)")
    sp.add_argument("--wrecks", action="store_true", help="also export a wreck of each model (_wreck)")
    sp.add_argument("--stages", action="store_true", help="buildings: also export construction stages and the ruin")
    sp.set_defaults(func=cmd_models)

    sp = sub.add_parser("textures", help="export atlases and world textures")
    common(sp)
    sp.add_argument("--schemes", default="all", help="camo schemes (default all)")
    sp.add_argument("--teams", default="red,blue", help="team colours (default %(default)s)")
    sp.add_argument("--world", default="all", help="world textures, 'all' or 'none'")
    sp.add_argument("--world-size", type=int, default=256)
    sp.add_argument("--normals", action="store_true", help="also write a normal map per world texture")
    sp.add_argument("--damaged", action="store_true", help="also write battle-damaged atlases (_damaged)")
    sp.add_argument("--seed", type=int, default=0)
    sp.set_defaults(func=cmd_textures)

    sp = sub.add_parser("sprites", help="render sprite sheets")
    common(sp)
    unit_opts(sp)
    sp.add_argument("--directions", type=int, default=8)
    sp.add_argument("--size", type=int, default=96, help="cell size in pixels")
    sp.add_argument("--elevation", type=float, default=35.0, help="camera tilt in degrees (90 = top-down)")
    sp.add_argument("--no-outline", action="store_true")
    sp.add_argument("--shadow", default="auto", choices=["auto", "under", "layer", "none"],
                    help="auto = a separate _shadow sheet for planes, a drop shadow for everything else")
    sp.add_argument("--wrecks", action="store_true", help="also render a _wreck sheet")
    sp.add_argument("--stages", action="store_true", help="buildings: one row per construction stage, then the ruin")
    sp.set_defaults(func=cmd_sprites)

    sp = sub.add_parser("preview", help="render every unit into one image")
    common(sp)
    unit_opts(sp)
    sp.add_argument("--output", help="image path (default <out>/preview.png)")
    sp.add_argument("--size", type=int, default=192)
    sp.add_argument("--columns", type=int, default=6)
    sp.add_argument("--azimuth", type=float, default=35.0)
    sp.add_argument("--elevation", type=float, default=30.0)
    sp.set_defaults(func=cmd_preview)

    sp = sub.add_parser("names", help="generate names and briefings")
    sp.add_argument("--style", default="hard", help="hard, flowing, clipped, grand or frost")
    sp.add_argument("--seed", type=int, default=0)
    sp.add_argument("--count", type=int, default=6)
    sp.add_argument("--json", help="write to this .json file instead of printing")
    sp.set_defaults(func=cmd_names)

    sp = sub.add_parser("sfx", help="synthesize sound effects")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--sounds", default="all", help="comma list of sounds (default all)")
    sp.add_argument("--variants", type=int, default=1, help="variations of each sound")
    sp.add_argument("--pitch", type=float, default=1.0, help="pitch multiplier (a faction's voice)")
    sp.add_argument("--seed", type=int, default=0)
    sp.set_defaults(func=cmd_sfx)

    sp = sub.add_parser("music", help="adaptive music loops, stingers and MIDI")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--mood", default="battle",
                    choices=["battle", "village", "tavern", "dungeon", "exploration", "stealth", "boss"],
                    help="battle: calm/tension/battle layers and stingers; stealth, boss: three layers; "
                         "the others: two")
    sp.add_argument("--scale", default="", help="minor, dorian, phrygian, harmonic, major or mixolydian")
    sp.add_argument("--key", default="", help="tonic, e.g. A or F#")
    sp.add_argument("--tempo", type=int, default=0, help="beats per minute (default picked per seed)")
    sp.add_argument("--bars", type=int, default=16)
    sp.add_argument("--midi-only", action="store_true", help="write the .mid score only (fast)")
    sp.add_argument("--stems", action="store_true",
                    help="also write each track as a stem loop, the score's intensity ranges, every stinger, and a "
                         "demo mix climbing to the top layer and back with a chart of it")
    sp.set_defaults(func=cmd_music)

    sp = sub.add_parser("effects", help="animated effect sprite sheets")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--effects", default="all", help="comma list of effects (default all)")
    sp.add_argument("--size", type=int, default=0, help="frame size in pixels (default per effect)")
    sp.add_argument("--frames", type=int, default=0, help="frame count (default per effect)")
    sp.add_argument("--columns", type=int, default=0, help="frames per sheet row (default all in one row)")
    sp.add_argument("--seed", type=int, default=0)
    sp.set_defaults(func=cmd_effects)

    sp = sub.add_parser("decals", help="ground and wall decals with normal maps")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--decals", default="all", help="comma list of decals (default all)")
    sp.add_argument("--size", type=int, default=128, help="pixels")
    sp.add_argument("--seed", type=int, default=0)
    sp.set_defaults(func=cmd_decals)

    sp = sub.add_parser("weather", help="weather sprites, overlays and presets")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--sprites", default="all", help="comma list of sprites (default all)")
    sp.add_argument("--overlays", default="all", help="comma list of overlays (default all)")
    sp.add_argument("--size", type=int, default=32, help="sprite size in pixels")
    sp.add_argument("--overlay-size", type=int, default=256, help="overlay size in pixels")
    sp.add_argument("--frames", type=int, default=16, help="overlay frames")
    sp.add_argument("--seed", type=int, default=0)
    sp.set_defaults(func=cmd_weather)

    sp = sub.add_parser("nav", help="walkable-area grid of an asset")
    sp.add_argument("asset", help="asset id, e.g. interior/room or dungeon/dungeon")
    sp.add_argument("--variant", default=None)
    sp.add_argument("--seed", type=int, default=0)
    sp.add_argument("--param", action="append", metavar="NAME=VALUE", help="asset parameter (repeatable)")
    sp.add_argument("--cell", type=float, default=0.25, help="cell size in metres")
    sp.add_argument("--height", type=float, default=1.8, help="walker height")
    sp.add_argument("--radius", type=float, default=0.3, help="walker radius")
    sp.add_argument("--step", type=float, default=0.35, help="highest step")
    sp.add_argument("--slope", type=float, default=40.0, help="steepest slope (degrees)")
    sp.add_argument("--path", default=None, help="find a path: x,y,z;x,y,z")
    sp.add_argument("--scale", type=int, default=4, help="pixels per cell in the .png")
    sp.add_argument("--out", default="assets")
    sp.set_defaults(func=cmd_nav)

    from . import people
    sp = sub.add_parser("people", help="a crowd for a place and its weather (.json, .png)")
    sp.add_argument("setting", nargs="?", default="town", choices=list(people.SETTINGS))
    sp.add_argument("--count", type=int, default=20, help="how many people")
    sp.add_argument("--weather", default="clear", choices=people.WEATHERS)
    sp.add_argument("--style", default="stylized", choices=["realistic", "stylized", "chibi"])
    sp.add_argument("--young", type=float, default=None, help="share of families with children (0 to 1)")
    sp.add_argument("--old", type=float, default=None, help="share of older people (0 to 1)")
    sp.add_argument("--seed", type=int, default=0)
    sp.add_argument("--out", default="assets")
    sp.set_defaults(func=cmd_people)

    sp = sub.add_parser("encounters", help="enemies, loot, keys and objectives for a level asset (.json, .png)")
    sp.add_argument("asset", help="a level asset, e.g. dungeon/dungeon, tomb/pyramid or walkable/modern")
    sp.add_argument("--variant", default=None)
    sp.add_argument("--seed", type=int, default=0, help="the level's seed")
    sp.add_argument("--param", action="append", metavar="NAME=VALUE", help="asset parameter (repeatable)")
    sp.add_argument("--level", type=int, default=1, help="the party's level at the door")
    sp.add_argument("--difficulty", default="normal", choices=["easy", "normal", "hard", "deadly"])
    sp.add_argument("--density", type=float, default=0.6, help="share of rooms with enemies (0 to 1)")
    sp.add_argument("--spread", type=int, default=3, help="levels harder at the far end")
    sp.add_argument("--theme", default=None, help="enemy pool (default: from the asset)")
    sp.add_argument("--encounter-seed", type=int, default=0, help="seed for the placing")
    sp.add_argument("--scale", type=int, default=6, help="pixels per metre in the .png")
    sp.add_argument("--out", default="assets")
    sp.set_defaults(func=cmd_encounters)

    sp = sub.add_parser("level", help="a ready-to-use level for an engine: .glb, navmesh, lights, markers, encounters")
    sp.add_argument("asset", help="a level asset, e.g. dungeon/dungeon, castle/castle or walkable/modern")
    sp.add_argument("variant", nargs="?", default=None)
    sp.add_argument("--seed", type=int, default=0, help="the level's seed")
    sp.add_argument("--param", action="append", metavar="NAME=VALUE", help="asset parameter (repeatable)")
    sp.add_argument("--engine", default="gltf", choices=["godot", "unity", "web", "gltf"])
    sp.add_argument("--level", type=int, default=1, help="the party's level at the door")
    sp.add_argument("--difficulty", default="normal", choices=["easy", "normal", "hard", "deadly"])
    sp.add_argument("--density", type=float, default=0.6, help="share of rooms with enemies (0 to 1)")
    sp.add_argument("--encounter-seed", type=int, default=0, help="seed for the placing")
    sp.add_argument("--empty", action="store_true", help="no encounters or loot")
    sp.add_argument("--res-root", default="res://", help="Godot: where the folder will sit in the project")
    sp.add_argument("--tile", type=int, default=128, help="atlas tile size in pixels")
    sp.add_argument("--style", default="textured", choices=["textured", "flat", "clay"])
    sp.add_argument("--scale", type=int, default=6, help="pixels per metre in map.png")
    sp.add_argument("--out", default=None, help="folder (default levels/<asset>_<variant>_<seed>_<engine>)")
    sp.set_defaults(func=cmd_level)

    sp = sub.add_parser("emblems", help="faction emblems and flags")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0-7")
    sp.add_argument("--size", type=int, default=256)
    sp.add_argument("--colour", default="", help="main colour (team name or #rrggbb; default picked per seed)")
    sp.set_defaults(func=cmd_emblems)

    sp = sub.add_parser("ui", help="HUD kit, cursors, icons, font, portraits")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--team", default="blue", help="theme colour: team name or #rrggbb")
    sp.add_argument("--style", default="steel", choices=["steel", "brass", "light"])
    sp.add_argument("--portraits", default="", help="also portraits and build icons for these kinds "
                                                    "(e.g. tank,soldier,building or all)")
    sp.add_argument("--scheme", default="woodland", choices=sorted(atlas.SCHEMES), help="camo for portraits")
    sp.add_argument("--font-scale", type=int, default=2)
    sp.add_argument("--hud", action="store_true", help="also the HUD extras: crosshairs, hit markers, waypoints, "
                                                       "status icons, prompts, compass, radar, gauge")
    sp.add_argument("--hud-size", type=int, default=48, help="the HUD extras' icon size in pixels")
    sp.add_argument("--seed", type=int, default=0)
    sp.set_defaults(func=cmd_ui)

    sp = sub.add_parser("font", help="bitmap fonts for game UI: a glyph sheet, BMFont .fnt and JSON")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--preset", default="", help="ready-made fonts (menu,hud,retro,... or all, the default "
                                                 "without --style)")
    sp.add_argument("--style", default="", help="styles to draw (pixel,pixel_bold,rounded,square,serif,slab or all)")
    sp.add_argument("--size", type=int, default=24, help="a capital's height in pixels")
    sp.add_argument("--weight", type=float, default=1.0)
    sp.add_argument("--italic", type=float, default=0.0, help="lean, e.g. 0.2")
    sp.add_argument("--outline", type=int, default=0, help="a dark outline this many pixels wide")
    sp.set_defaults(func=cmd_font)

    sp = sub.add_parser("icons", help="icon sets for game UI: items, stats, map markers, menu buttons")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--sets", default="all", help="items,stats,markers,menu or all")
    sp.add_argument("--styles", default="all", help="flat,outline,glyph,badge or all")
    sp.add_argument("--sizes", default="16,32,64", help="icon sizes in pixels")
    sp.set_defaults(func=cmd_icons)

    sp = sub.add_parser("map", help="generate RTS maps")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--style", default="temperate", help="temperate, islands, desert, arctic, highlands or river")
    sp.add_argument("--players", type=int, default=2)
    sp.add_argument("--size", type=int, default=128, help="cells across (each 4 m)")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--props", type=float, default=1.0, help="scenery density multiplier")
    sp.add_argument("--px-per-cell", type=int, default=4, help="colour map resolution")
    sp.add_argument("--glb", action="store_true", help="also export the terrain as a textured mesh")
    sp.add_argument("--glb-step", type=int, default=1, help="cells per terrain mesh vertex")
    sp.set_defaults(func=cmd_map)

    sp = sub.add_parser("dungeon", help="dungeon layouts as JSON and text (build them with the dungeon kit)")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--variants", default="dungeon", help="dungeon, crypt, prison, sewer, cave, mine (comma list)")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--size", type=int, default=32, help="cells across (each 2 m)")
    sp.add_argument("--rooms", type=int, default=0, help="rooms to aim for (0: from the size)")
    sp.add_argument("--density", type=float, default=1.0, help="prop density multiplier")
    sp.add_argument("--traps", type=float, default=0.04, help="chance of a trap on a corridor cell")
    sp.add_argument("--loops", type=float, default=0.3, help="share of extra corridors")
    sp.add_argument("--print", action="store_true", help="print the maps")
    sp.set_defaults(func=cmd_dungeon)

    sp = sub.add_parser("landscape", help="3D landscapes: heightmap, texture, walk grid, .glb, water")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--styles", default="hills", help="plains, hills, mountains, island, canyon, dunes, swamp, tundra")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--size", type=int, default=64, help="cells across")
    sp.add_argument("--cell", type=float, default=2.0, help="metres per cell")
    sp.add_argument("--px", type=int, default=8, help="texture pixels per cell")
    sp.add_argument("--scatter", type=int, default=40, help="scatter points per layer")
    sp.add_argument("--glb", action="store_true", help="also export the wilds-textured model")
    sp.add_argument("--chunks", type=int, default=4, help="model parts across")
    sp.add_argument("--tile", type=int, default=64, help="atlas tile size for the .glb")
    sp.add_argument("--water", type=int, default=128, help="water texture size (0: none)")
    sp.set_defaults(func=cmd_landscape)

    sp = sub.add_parser("region", help="regions: terrain, towns and cities, roads, an illustrated map, chunks")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--styles", default="temperate",
                    help="temperate, autumn, highlands, coast, desert, arctic, swamp, jungle, wasteland")
    sp.add_argument("--era", default="modern", help="modern, western, medieval, cyber, norse, classical, eastern, "
                                                    "bazaar, steampunk, gothic, wasteland or jungle "
                                                    "(with --race: tribal, modern, scifi or space)")
    sp.add_argument("--race", default="", help="an intelligent race's towns, built their way: furrian, horror, "
                                                "cybernetic, robotic or humanoid")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--size", type=int, default=256, help="cells across (8 m each)")
    sp.add_argument("--at", default="", help="the region's place in the world, e.g. 3,-1 (neighbours join up)")
    sp.add_argument("--density", type=float, default=1.0, help="how many settlements")
    sp.add_argument("--settlements", default="", help="exact counts, e.g. city=1,town=2,village=3,farm=6")
    sp.add_argument("--decay", type=float, default=0.0, help="0..1: abandoned landmarks")
    sp.add_argument("--chunks", default="", help="chunks to export as .glb with their assets: all, towns, "
                                                  "or a list like 3,4;3,5 (default: just the data and map)")
    sp.add_argument("--engine", default="gltf", help="gltf or godot (adds region.tscn)")
    sp.add_argument("--tile", type=int, default=64, help="atlas tile size for the .glb files")
    sp.add_argument("--no-nature", action="store_true", help="leave out trees, bushes and rocks")
    sp.set_defaults(func=cmd_region)

    sp = sub.add_parser("space", help="space: skyboxes, planets, stars, star systems, galaxies and landing sites")
    sp.add_argument("what", choices=["sky", "planet", "star", "system", "galaxy", "land"])
    sp.add_argument("variant", nargs="?", default="",
                    help="sky: deep, nebula, core, void, dust, cluster; planet: terran, ocean, jungle, desert, arid, "
                         "ice, tundra, lava, toxic, barren, crystal, city, gas_giant, ice_giant; star or system: a "
                         "star class (yellow, red_dwarf...); galaxy: spiral, barred, elliptical, ring, irregular, "
                         "cluster; land: a rocky planet kind (comma lists for sky, planet, star and land)")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--width", type=int, default=1024, help="planet maps' width (equirectangular)")
    sp.add_argument("--render", type=int, default=512, help="the planet or star seen from space, pixels")
    sp.add_argument("--cubemap", type=int, default=0, help="sky cubemap face size (0: none; sky defaults to 512)")
    sp.add_argument("--panorama", type=int, default=0, help="sky panorama width (0: none)")
    sp.add_argument("--map", type=int, default=768, help="system and galaxy map size")
    sp.add_argument("--count", type=int, default=150, help="galaxy: how many systems")
    sp.add_argument("--systems", type=int, default=0, help="galaxy: also write the first N systems")
    sp.add_argument("--scale", type=float, default=1.0, help="system layout scale")
    sp.add_argument("--lat", type=float, default=None, help="land: the site's latitude (default: a good site)")
    sp.add_argument("--lon", type=float, default=None, help="land: the site's longitude")
    sp.add_argument("--size", type=int, default=256, help="land: the region's cells (8 m each)")
    sp.add_argument("--chunks", default="zone", help="land: chunks to write: zone (round the pad), all, none or "
                                                     "a list like 3_4,3_5")
    sp.add_argument("--engine", default="gltf", choices=["gltf", "godot"], help="land: region files for an engine")
    sp.add_argument("--steps", type=int, default=8, help="land: descent steps to write (0: none)")
    sp.add_argument("--views", type=int, default=0, help="land: also render the descent, this wide (slow)")
    sp.set_defaults(func=cmd_space)

    sp = sub.add_parser("alien", help="alien worlds' species: rosters with stats and foe tables (.json), pictures")
    sp.add_argument("theme", nargs="?", default="prehistoric",
                    help="the theme (prehistoric, furrian, horror, cybernetic, robotic, humanoid)")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--worlds", default="0", help="world seeds (one roster each)")
    sp.add_argument("--count", type=int, default=0, help="species per world (0: the theme's own)")
    sp.add_argument("--era", default=None, choices=["tribal", "modern", "scifi", "space"],
                    help="how far the world's folk have come (default tribal)")
    sp.add_argument("--level", type=int, default=1, help="level of the foe stats")
    sp.add_argument("--sheet", type=int, default=160, help="picture of each world's species, pixels a cell (0: none)")
    sp.set_defaults(func=cmd_alien)

    sp = sub.add_parser("fleet", help="a spacefaring race's faction: its ships, orbitals, encounters and NPCs "
                                      "(.json), pictures")
    sp.add_argument("race", nargs="?", default="human",
                    help="human, or an alien theme with folk (furrian, horror, cybernetic, robotic, humanoid)")
    sp.add_argument("--world", type=int, default=0, help="the race's home world seed (alien themes)")
    sp.add_argument("--era", default="space", choices=["scifi", "space"])
    sp.add_argument("--temperament", default=None, choices=["expansionist", "mercantile", "isolationist",
                                                            "pious", "predatory"])
    sp.add_argument("--seeds", default="0", help="faction seeds (one each)")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--sheet", type=int, default=160, help="picture of its ships and orbitals, pixels a cell (0: none)")
    sp.set_defaults(func=cmd_fleet)

    sp = sub.add_parser("shipyard", help="ship designs: each class's stock loadout, standard or voxel, with "
                                         "stats (.json), .vox and pictures; or check and price your own designs")
    sp.add_argument("classes", nargs="*", help="ship classes (default all): fighter, scout, gunship, shuttle, "
                                               "freighter, miner, frigate, cruiser, carrier, colony, "
                                               "courier, battleboat")
    sp.add_argument("--style", default="plated", help="plated, sleek, grown, augmented, lattice or crescent")
    sp.add_argument("--tier", type=int, default=1, choices=[1, 2, 3], help="the stock parts' tier (Mk I to Mk III)")
    sp.add_argument("--mode", default="both", choices=["standard", "voxel", "both"])
    sp.add_argument("--design", nargs="+", help="design .json files to check, price and draw instead")
    sp.add_argument("--era", default="space", choices=["scifi", "space"], help="the parts the game has so far")
    sp.add_argument("--parts", action="store_true", help="also write the part catalogue (parts.json)")
    sp.add_argument("--vox", action="store_true", help="write voxel designs as MagicaVoxel .vox too")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--sheet", type=int, default=160, help="picture of the ships, pixels a cell (0: none)")
    sp.set_defaults(func=cmd_shipyard)

    sp = sub.add_parser("rpg", help="villages, quests, NPC dialogue, item and enemy stats (.json)")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0", help="one village per seed")
    sp.add_argument("--level", type=int, default=1)
    sp.add_argument("--quests", type=int, default=3, help="quests per village")
    sp.set_defaults(func=cmd_rpg)

    sp = sub.add_parser("platformer", help="side-scrolling levels, proven playable: tiles, backdrops, sprites, Tiled")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--themes", default="meadow", help="meadow, cavern, castle, frost, desert (comma list)")
    sp.add_argument("--length", type=int, default=0, help="tiles long (0: by seed)")
    sp.add_argument("--difficulty", type=float, default=0.3, help="0..1 at the start; it rises along the level")
    sp.add_argument("--no-movers", action="store_true", help="no moving platforms")
    sp.add_argument("--tile", type=int, default=32, help="tile size in pixels")
    sp.add_argument("--preview", action="store_true", help="draw the whole level")
    sp.add_argument("--sprites", action="store_true", help="the player's and the theme's foes' side-view sheets")
    sp.add_argument("--hero", default="knight", help="fantasy character for the player sheet")
    sp.set_defaults(func=cmd_platformer)

    sp = sub.add_parser("cards", help="playing-card decks (faces and backs on a sheet), game cards, gem sprites")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0,1,2,3", help="card backs and sample game cards")
    sp.add_argument("--styles", default="classic", help="classic, fable (comma list)")
    sp.add_argument("--width", type=int, default=80, help="card width in pixels (height: 7/5 of it)")
    sp.add_argument("--figures", action="store_true", help="portraits on the jacks, queens and kings")
    sp.add_argument("--jokers", type=int, default=2)
    sp.set_defaults(func=cmd_cards)

    sp = sub.add_parser("puzzles", help="sudoku, nonograms, mazes, sliding puzzles, minesweeper, word search (JSON)")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--clues", type=int, default=30, help="sudoku givens (fewer is harder)")
    sp.add_argument("--size", type=int, default=10, help="nonogram size; the maze is twice as wide")
    sp.add_argument("--words", default="ember,willow,fennel,harbour,lantern,meadow,thistle,copper")
    sp.set_defaults(func=cmd_puzzles)

    sp = sub.add_parser("story", help="quest chains with branches and endings, and everyone's dialogue trees")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--arc", default="all", help="relic, cult, heir, feud or all (comma separated)")
    sp.add_argument("--level", type=int, default=2)
    sp.add_argument("--json-only", action="store_true", help="just chain JSON, no talk scripts or chart")
    sp.add_argument("--portraits", action="store_true", help="also the cast's portraits in each mood they use")
    sp.set_defaults(func=cmd_story)

    sp = sub.add_parser("voices", help="made-up languages spoken by synthesized voices: lines, blips and emotes")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--style", default="", help="soft, harsh, bright, round, hiss or sing (default: from the seed)")
    sp.add_argument("--kinds", default="all", help="child, woman, man, elder, giant, goblin, sprite, robot, "
                    "ghost, beast or all (comma separated)")
    sp.add_argument("--say", default="", help="just say this line in each voice")
    sp.add_argument("--mood", default="calm", help="with --say: calm, happy, angry, sad, scared or sly")
    sp.add_argument("--radio", action="store_true", help="with --say: as heard over a radio")
    sp.set_defaults(func=cmd_voices)

    sp = sub.add_parser("craft", help="aircraft and boat specs, and a test flight or voyage of each (JSON traces)")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--kinds", default="all", help="aircraft and boat kinds (comma separated) or all")
    sp.add_argument("--era", default="", help="tribal, fantasy, early, modern, scifi or alien (default: all)")
    sp.add_argument("--list", action="store_true", help="just list the kinds and their numbers")
    sp.add_argument("--seconds", type=float, default=90.0)
    sp.add_argument("--altitude", type=float, default=150.0)
    sp.add_argument("--sea-state", type=int, default=2, help="0 (glassy) to 6 (storm)")
    sp.add_argument("--wind", type=float, default=6.0, help="m/s")
    sp.add_argument("--wind-from", type=float, default=0.0, help="the bearing it blows from")
    sp.set_defaults(func=cmd_craft)

    sp = sub.add_parser("cutscene", help="cutscene camera timelines: intro, dialogue or a race track flyover (JSON)")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--kind", default="intro", choices=("intro", "dialogue", "track"))
    sp.add_argument("--size", type=float, default=60.0, help="intro: how wide the place is, in metres")
    sp.add_argument("--track", default="circuit", help="track: circuit, street, oval, kart or rally")
    sp.add_argument("--title", default="", help="a title shown as a subtitle")
    sp.add_argument("--lines", default="You came back.|I said I would.|The river rose while you were gone.",
                    help="dialogue: lines split by |, the two speakers taking turns")
    sp.add_argument("--fps", type=int, default=30, help="keyframe rate for the baked camera")
    sp.add_argument("--preview", type=int, default=320, help="preview picture size")
    sp.set_defaults(func=cmd_cutscene)

    sp = sub.add_parser("jrpg", help="2D role-playing worlds, top-down or iso: overworld, towns, dungeons, sprites")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--towns", type=int, default=2)
    sp.add_argument("--dungeons", type=int, default=2)
    sp.add_argument("--floors", type=int, default=2, help="floors per dungeon")
    sp.add_argument("--size", type=int, default=56, help="overworld tiles across")
    sp.add_argument("--style", default="temperate", help="temperate, islands, desert, arctic, highlands, river")
    sp.add_argument("--views", default="topdown,iso")
    sp.add_argument("--tile", type=int, default=32, help="tile width in pixels")
    sp.add_argument("--previews", default="", help="maps to draw whole (ids, comma list, or all)")
    sp.add_argument("--sprites", action="store_true", help="walking sheets for the party, battle sprites for foes")
    sp.add_argument("--party", default="knight,mage,cleric", help="classes to draw walking sheets for")
    sp.set_defaults(func=cmd_jrpg)

    sp = sub.add_parser("sky", help="skies: cubemap faces, panorama and lighting")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--presets", default="day", help="day, dawn, dusk, night, overcast, storm")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--size", type=int, default=256, help="pixels per cubemap face")
    sp.add_argument("--panorama", type=int, default=1024, help="panorama width (0: none)")
    sp.set_defaults(func=cmd_sky)

    sp = sub.add_parser("faction", help="generate complete factions")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--seeds", default="0-1")
    sp.add_argument("--colour", default="", help="team colour (name or #rrggbb; default picked per seed)")
    sp.add_argument("--name-style", default="", help="hard, flowing, clipped, grand or frost")
    sp.add_argument("--scheme", default="", help="camo scheme (default picked per seed)")
    sp.add_argument("--tile", type=int, default=64, help="atlas tile size")
    sp.add_argument("--no-models", action="store_true", help="skip models, portraits and icons")
    sp.add_argument("--no-audio", action="store_true", help="skip voice lines and music")
    sp.add_argument("--json-only", action="store_true", help="only faction.json (no numpy needed)")
    sp.set_defaults(func=cmd_faction)

    add_convert_arguments(sub.add_parser("convert", help="make code of another program's model (.glb, .gltf, .obj)"))

    sp = sub.add_parser("kits", help="list kits, assets and variants")
    sp.set_defaults(func=cmd_kits)

    sp = sub.add_parser("audit", help="check kits' models: overlapping faces (z-fighting), texture stretch and scale")
    sp.add_argument("--kits", default="all", help="comma list of kits or all")
    sp.add_argument("--assets", default="all", help="only these assets")
    sp.add_argument("--seed", type=int, default=1)
    sp.add_argument("--flag", type=float, default=0.01, help="list builds with more z-fighting than this share "
                                                             "of their surface (default %(default)s)")
    sp.add_argument("--json", default="", help="also write every report to this file")
    sp.add_argument("--text", action="store_true", help="check the words painted on the atlases instead "
                                                        "(size, contrast, spelling, made-up names: see lettering)")
    sp.add_argument("--tile", type=int, default=0, help="with --text: the tile size to paint at (default 64)")
    sp.set_defaults(func=cmd_audit)

    sp = sub.add_parser("kit", help="models, atlas and preview for any kit (roads, city, rts...)")
    sp.add_argument("--kits", default="all", help="comma list of kits or all (see the kits command)")
    sp.add_argument("--assets", default="all", help="only these assets, e.g. sign,road")
    sp.add_argument("--variants", default="all", help="only these variants")
    sp.add_argument("--seeds", default="0")
    sp.add_argument("--out", default="assets")
    sp.add_argument("--formats", default="glb", help="comma list of glb, obj, vox (MagicaVoxel) and voxglb "
                                                     "(a .glb of voxel faces, parts and clips kept) "
                                                     "(default %(default)s)")
    sp.add_argument("--embed", action="store_true", help="embed the atlas in every .glb (default: point at it)")
    sp.add_argument("--vpm", type=int, default=32, help="voxels per metre for vox/voxglb (default %(default)s)")
    sp.add_argument("--vox-fill", default="thin", choices=["thin", "solid", "shell"],
                    help="voxel interiors: thin fills walls, slabs and tubes but keeps rooms and cabs hollow, "
                         "solid fills everything enclosed, shell fills nothing (default %(default)s)")
    sp.add_argument("--vox-parts", action="store_true", help=".vox: one named object per part")
    sp.add_argument("--vox-clips", action="store_true",
                    help=".vox: also every frame of every clip, as <model>_<clip>_<frame>.vox sharing one palette")
    sp.add_argument("--style", default="textured", choices=["textured", "flat", "clay"])
    sp.add_argument("--param", action="append", metavar="NAME=VALUE",
                    help="asset parameter, e.g. --param length=6 (repeatable; see the kits command)")
    sp.add_argument("--tile", type=int, default=64, help="atlas tile size in pixels")
    sp.add_argument("--scheme", default="woodland", choices=sorted(atlas.SCHEMES), help="camo (rts kit)")
    sp.add_argument("--team", default="blue")
    sp.add_argument("--preview", action="store_true", help="also render a contact sheet of every model")
    sp.add_argument("--preview-size", type=int, default=160)
    sp.set_defaults(func=cmd_kit)

    sp = sub.add_parser("recipe", help="custom assets from recipes: new, info, build")
    sp.add_argument("action", choices=["new", "info", "build"])
    sp.add_argument("target", nargs="+", help="recipe files or custom/<name> assets; for new: NAME KIT/ASSET")
    sp.add_argument("--dir", default="recipes", help="where new writes the recipe (default %(default)s)")
    sp.add_argument("--variant", help="new: the base asset's variant")
    sp.add_argument("--variants", help="build: comma list of the recipe's variants")
    sp.add_argument("--seeds", help="build: seeds, e.g. 0-3 (default: the recipe's seed)")
    sp.add_argument("--clips", action="store_true", help="build: include the animations")
    sp.add_argument("--out", default="assets/custom")
    sp.add_argument("--style", default="textured", choices=["textured", "flat", "clay"])
    sp.add_argument("--tile", type=int, default=64, help="atlas tile size in pixels")
    sp.set_defaults(func=cmd_recipe)

    sp = sub.add_parser("gui", help="a local web GUI: browse, edit with a 3D preview, recipes, packs")
    sp.add_argument("--port", type=int, default=8765)
    sp.add_argument("--no-browser", action="store_true", help="do not open a browser tab")
    sp.add_argument("--recipes", default="recipes", help="where recipes are saved (default %(default)s)")
    sp.set_defaults(func=cmd_gui)

    sp = sub.add_parser("export", help="engine-ready bundles (glTF, Godot, raylib, pygame, Tiled, Phaser, libGDX)")
    sp.add_argument("--target", default="all", help="gltf, godot, raylib, pygame, tiled, phaser, libgdx, sheets "
                                                     "(comma list or all)")
    sp.add_argument("--out", default="export", help="output folder; each target gets a sub-folder (default %(default)s)")
    sp.add_argument("--views", default="all", help="2D views: side, iso, topdown (default all)")
    sp.add_argument("--kits", default="rts", help="kits to include: rts, roads, city (comma list or all; default rts)")
    sp.add_argument("--kinds", default="all", help="only these assets, e.g. tank,soldier,road,sign (default all)")
    sp.add_argument("--variants", default="all", help="only these variants, e.g. rifle,medium,factory,pine")
    sp.add_argument("--style", default="textured", choices=["textured", "flat", "clay"], help="atlas style")
    sp.add_argument("--seed", type=int, default=0)
    sp.add_argument("--scheme", default="woodland", choices=sorted(atlas.SCHEMES))
    sp.add_argument("--team", default="blue")
    sp.add_argument("--tile", type=int, default=64, help="model atlas tile size (default %(default)s)")
    sp.add_argument("--topdown-tile", type=int, default=64, help="top-down tile size in px; sprites use tile/4 px per m")
    sp.add_argument("--iso-tile", type=int, default=96, help="iso tile width in px (height is half)")
    sp.add_argument("--side-ppm", type=float, default=32.0, help="side-view pixels per metre (default %(default)s)")
    sp.add_argument("--map-size", type=int, default=64, help="tilemap cells across (default %(default)s)")
    sp.add_argument("--map-style", default="temperate")
    sp.add_argument("--players", type=int, default=2)
    sp.add_argument("--no-audio", action="store_true", help="skip the sound effects")
    sp.add_argument("--no-turrets", action="store_true", help="skip separate tank hull / turret sheets")
    sp.set_defaults(func=cmd_export)

    sp = sub.add_parser("all", help="everything with default options")
    common(sp)
    sp.set_defaults(func=None)

    args = p.parse_args(argv)
    start = time.time()
    if args.func is None:  # all
        out, tile = args.out, args.tile
        steps = [["textures", "--tile", str(tile), "--damaged"], ["models", "--tile", str(tile)],
                 ["sprites", "--tile", str(tile)], ["sfx"], ["music"], ["effects"], ["emblems"], ["ui", "--portraits", "all"],
                 ["map", "--glb"], ["map", "--style", "islands", "--players", "4"], ["faction"], ["names", "--json", os.path.join(out, "names.json")]]
        for c in steps:
            print(f"== {c[0]}")
            main(c + (["--out", out] if c[0] != "names" else []))
        print(f"done in {time.time() - start:.1f}s")
        return
    args.func(args)


if __name__ == "__main__":
    main()
