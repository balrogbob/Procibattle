"""Command line: python -m procibattle <command> [options]

  models    3D models (.glb with the atlas embedded, and/or .obj + .mtl), plus a
            .json per model listing its parts and pivots
  textures  unit atlases (camo scheme x team colour) and tileable world textures
  sprites   pre-rendered sprite sheets (directions x frames) for 2D games
  preview   one image showing every unit, to eyeball a seed or scheme
  all       models + textures + sprites with the defaults

Run `python -m procibattle <command> -h` for the options of each.
"""

import argparse
import json
import os
import sys
import time

from . import atlas, mesh, units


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


def _jobs(args):
    """(kind, variant, seed) for every model the arguments ask for."""
    kinds = _list(args.kinds, list(units.UNITS), "kind")
    jobs = []
    for kind in kinds:
        variants = units.UNITS[kind][1]
        chosen = variants if args.variants in (None, "", "all") else [v for v in args.variants.split(",") if v in variants]
        for variant in chosen:
            for seed in _seeds(args.seeds):
                jobs.append((kind, variant, seed))
    if not jobs:
        sys.exit("nothing to generate: check --kinds/--variants")
    return jobs


def _scheme_for(kind, args):
    return args.boat_scheme if kind == "boat" and args.boat_scheme else args.scheme


_atlas_cache = {}


def _atlas(scheme, team, tile, out_dir):
    """Generate (once) and save the atlas; returns (path, png bytes, image) or Nones without numpy."""
    key = (scheme, team, tile)
    if key not in _atlas_cache:
        path = os.path.join(out_dir, "textures", f"atlas_{scheme}_{team.lstrip('#')}.png")
        try:
            from . import pngio, texgen
        except ImportError:
            _atlas_cache[key] = (path, None, None)
        else:
            img = texgen.atlas_image(scheme, team, tile)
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
    poses = _list(args.poses, units.SOLDIER_POSES, "pose")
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
        else:
            builds.append((units.build(kind, variant, seed), ""))
        for model, suffix in builds:
            base = os.path.join(model_dir, f"{kind}_{variant}_{seed}{suffix}")
            rel_atlas = os.path.relpath(atlas_path, model_dir).replace(os.sep, "/")
            if "glb" in formats:
                mesh.export_glb(model, base + ".glb", texture_png=atlas_png, texture_uri=rel_atlas)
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
            pngio.write_png(path, texgen.atlas_image(scheme, team, args.tile, args.seed))
            print(f"  {os.path.relpath(path, args.out)}")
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
        else:
            rows = [("idle", units.build(kind, variant, seed))]
        sheet = render.sprite_sheet([m for _, m in rows], img, args.directions, args.size, args.elevation,
                                    outline=not args.no_outline)
        base = os.path.join(sprite_dir, f"{kind}_{variant}_{seed}")
        pngio.write_png(base + ".png", sheet)
        with open(base + ".json", "w") as f:
            json.dump({"cell": [args.size, args.size], "directions": args.directions,
                       "direction_degrees": [d * 360.0 / args.directions for d in range(args.directions)],
                       "direction_note": "0 faces the viewer (down the screen), 90 faces screen-left, "
                                         "180 away, 270 screen-right",
                       "rows": [name for name, _ in rows], "elevation": args.elevation}, f, indent=2)
        print(f"  {os.path.relpath(base, args.out)}.png  ({len(rows)} rows x {args.directions} directions)")
    print(f"sprites -> {sprite_dir}")


def cmd_preview(args):
    _need_numpy("preview")
    from . import pngio, render

    images = []
    for kind, variant, seed in _jobs(args):
        _, _, img = _atlas(_scheme_for(kind, args), args.team, args.tile, args.out)
        images.append(render.render(units.build(kind, variant, seed), img, args.size, args.azimuth, args.elevation))
    path = args.output or os.path.join(args.out, "preview.png")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    pngio.write_png(path, render.contact_sheet(images, args.columns))
    print(f"{len(images)} units -> {path}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m procibattle", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    def common(sp, out_default="assets"):
        sp.add_argument("--out", default=out_default, help="output folder (default: %(default)s)")
        sp.add_argument("--tile", type=int, default=128, help="atlas tile size in pixels; atlas = 4x tile")

    def unit_opts(sp):
        sp.add_argument("--kinds", default="all", help=f"comma list of {','.join(units.UNITS)} (default all)")
        sp.add_argument("--variants", default="all", help="comma list of variants, e.g. heavy,apc,fighter")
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
    sp.set_defaults(func=cmd_models)

    sp = sub.add_parser("textures", help="export atlases and world textures")
    common(sp)
    sp.add_argument("--schemes", default="all", help="camo schemes (default all)")
    sp.add_argument("--teams", default="red,blue", help="team colours (default %(default)s)")
    sp.add_argument("--world", default="all", help="world textures, 'all' or 'none'")
    sp.add_argument("--world-size", type=int, default=256)
    sp.add_argument("--normals", action="store_true", help="also write a normal map per world texture")
    sp.add_argument("--seed", type=int, default=0)
    sp.set_defaults(func=cmd_textures)

    sp = sub.add_parser("sprites", help="render sprite sheets")
    common(sp)
    unit_opts(sp)
    sp.add_argument("--directions", type=int, default=8)
    sp.add_argument("--size", type=int, default=96, help="cell size in pixels")
    sp.add_argument("--elevation", type=float, default=35.0, help="camera tilt in degrees (90 = top-down)")
    sp.add_argument("--no-outline", action="store_true")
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

    sp = sub.add_parser("all", help="models + textures + sprites with default options")
    common(sp)
    sp.set_defaults(func=None)

    args = p.parse_args(argv)
    start = time.time()
    if args.func is None:  # all
        out, tile = args.out, args.tile
        for c in (["textures"], ["models"], ["sprites"]):
            print(f"== {c[0]}")
            main(c + ["--out", out, "--tile", str(tile)])
        print(f"done in {time.time() - start:.1f}s")
        return
    args.func(args)


if __name__ == "__main__":
    main()
