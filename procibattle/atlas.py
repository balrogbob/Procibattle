"""Shared texture-atlas layout used by both the mesh and the texture generator.

Every model (units, buildings, props) uses ONE texture: a square atlas split
into an 8x8 grid of material tiles. The mesh generator writes UVs that point into these tiles and
the texture generator paints them, so any atlas (any camo scheme, any team
colour) fits any model. To recolour a unit for another team, swap the atlas.

UV convention: (0, 0) is the TOP-LEFT of the image (the glTF convention).
The OBJ exporter flips v, because OBJ puts (0, 0) at the bottom-left.

This module only needs the standard library.
"""

GRID = 8  # tiles per row/column (64 slots; unused slots are reserved)

# Order matters: index -> tile position (row-major, row 0 at the top).
SLOTS = [
    "paint",     # main camouflage paint
    "panel",     # plated panels in the secondary colour, with seams and rivets
    "team",      # team colour
    "metal",     # bare, brushed steel
    "gunmetal",  # dark metal: barrels, hubs, engines
    "tread",     # tank-track links
    "rubber",    # tyres, black rubber
    "glass",     # canopies, windows
    "deck",      # wooden deck planks
    "hull_low",  # anti-fouling red under a ship's waterline
    "skin",      # skin
    "cloth",     # uniform fabric
    "leather",   # boots, belts, straps
    "glow",      # lights and engine exhaust (draw unlit if you can)
    "insignia",  # team roundel on the paint colour
    "grille",    # vents and slats
    # --- structures, props and resources
    "concrete",    # cast concrete with formwork lines
    "brick",       # red brick
    "roof_tile",   # clay roof tiles
    "roof_metal",  # corrugated metal sheet
    "plaster",     # rendered/plastered wall
    "stone",       # stone blocks
    "planks",      # wooden wall planks (vertical)
    "window",      # a grid of window panes (some lit)
    "door",        # metal door / hangar door
    "hazard",      # yellow and black warning stripes
    "sandbag",     # stacked sandbags
    "camo_net",    # camouflage netting
    "canvas",      # tent canvas
    "pad",         # asphalt pad with a painted marking
    "bark",        # tree bark
    "leaves",      # broadleaf foliage
    "pine",        # conifer needles
    "palm",        # palm fronds
    "rock",        # natural rock
    "dirt",        # bare earth
    "grass",       # grass (prop bases, turf roofs)
    "char",        # burnt, sooty surface (wrecks, ruins)
    "rubble",      # broken concrete and brick
    "rust",        # rusted metal
    "crate",       # wooden crate with a frame
    "drum",        # oil drum with ribs
    "ore",         # gold ore crystals (resource)
    "crystal",     # blue crystal (resource)
    "oil",         # glossy crude oil
    "solar",       # solar panel cells
]
SLOT_INDEX = {name: i for i, name in enumerate(SLOTS)}

# Fraction of each tile left as a border inside the tile, so texture filtering
# and mipmaps do not bleed the neighbouring tiles in.
PAD = 0.04

SCHEMES = {
    "woodland": {
        "camo": [(78, 86, 54), (104, 96, 62), (52, 50, 36), (30, 32, 26)],
        "panel": (84, 90, 62),
        "cloth": (92, 96, 66),
    },
    "desert": {
        "camo": [(198, 172, 122), (170, 142, 98), (142, 114, 80)],
        "panel": (182, 158, 112),
        "cloth": (190, 170, 126),
    },
    "arctic": {
        "camo": [(228, 232, 234), (184, 190, 194), (122, 128, 132)],
        "panel": (212, 216, 220),
        "cloth": (222, 224, 228),
    },
    "navy": {
        "camo": [(124, 132, 140), (110, 118, 126)],
        "panel": (102, 110, 118),
        "cloth": (54, 64, 90),
    },
    "urban": {
        "camo": [(132, 134, 138), (98, 100, 104), (162, 164, 168), (62, 64, 68)],
        "panel": (112, 114, 118),
        "cloth": (92, 94, 100),
    },
}

TEAMS = {
    "red": (204, 42, 36),
    "blue": (40, 92, 214),
    "green": (52, 172, 62),
    "yellow": (232, 192, 40),
    "purple": (142, 62, 192),
    "orange": (236, 122, 30),
    "cyan": (40, 192, 202),
    "white": (232, 232, 232),
    "black": (40, 40, 44),
}

# Plain colours for the materials that do not depend on the scheme or team.
FIXED_COLOURS = {
    "metal": (150, 154, 158),
    "gunmetal": (58, 60, 64),
    "tread": (60, 58, 54),
    "rubber": (34, 34, 36),
    "glass": (90, 140, 180),
    "deck": (150, 116, 76),
    "hull_low": (140, 46, 40),
    "skin": (214, 164, 128),
    "leather": (70, 50, 34),
    "glow": (255, 200, 90),
    "grille": (44, 46, 48),
    "concrete": (150, 148, 142),
    "brick": (150, 70, 52),
    "roof_tile": (160, 80, 56),
    "roof_metal": (120, 126, 130),
    "plaster": (206, 196, 176),
    "stone": (140, 134, 124),
    "planks": (128, 92, 58),
    "window": (60, 90, 120),
    "door": (88, 92, 96),
    "hazard": (230, 190, 30),
    "sandbag": (170, 150, 108),
    "camo_net": (80, 92, 56),
    "canvas": (150, 142, 108),
    "pad": (62, 62, 64),
    "bark": (90, 66, 44),
    "leaves": (66, 112, 44),
    "pine": (40, 78, 46),
    "palm": (92, 136, 52),
    "rock": (120, 116, 110),
    "dirt": (112, 84, 56),
    "grass": (82, 124, 46),
    "char": (36, 32, 30),
    "rubble": (128, 122, 114),
    "rust": (130, 70, 36),
    "crate": (150, 112, 66),
    "drum": (60, 90, 60),
    "ore": (220, 176, 50),
    "crystal": (70, 170, 230),
    "oil": (20, 20, 24),
    "solar": (30, 50, 90),
}


def parse_colour(value):
    """Accept a team name, '#rrggbb', 'rrggbb' or an (r, g, b) tuple."""
    if isinstance(value, (tuple, list)):
        return tuple(int(c) for c in value[:3])
    text = str(value).strip().lower()
    if text in TEAMS:
        return TEAMS[text]
    text = text.lstrip("#")
    if len(text) == 6:
        try:
            return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            pass
    raise ValueError(f"unknown colour {value!r}: use one of {sorted(TEAMS)} or #rrggbb")


def scheme(name):
    try:
        return SCHEMES[name]
    except KeyError:
        raise ValueError(f"unknown scheme {name!r}: use one of {sorted(SCHEMES)}") from None


def slot_colours(scheme_name="woodland", team="blue"):
    """Average colour of every slot: used for vertex colours and fallbacks."""
    s = scheme(scheme_name)
    team_rgb = parse_colour(team)
    camo = s["camo"]
    avg = tuple(sum(c[i] for c in camo) // len(camo) for i in range(3))
    colours = dict(FIXED_COLOURS)
    colours.update(paint=avg, panel=s["panel"], team=team_rgb, cloth=s["cloth"], insignia=team_rgb)
    return colours


def tile_rect(material):
    """(u0, v0, u1, v1) of a material's tile, padding included."""
    i = SLOT_INDEX[material]
    col, row = i % GRID, i // GRID
    size = 1.0 / GRID
    return col * size, row * size, (col + 1) * size, (row + 1) * size


def to_atlas(material, u, v):
    """Map a tile-local (u, v) in [0, 1] to atlas UVs, inside the padding."""
    i = SLOT_INDEX[material]
    col, row = i % GRID, i // GRID
    u = min(max(u, 0.0), 1.0)
    v = min(max(v, 0.0), 1.0)
    span = 1.0 - 2.0 * PAD
    return (col + PAD + u * span) / GRID, (row + PAD + v * span) / GRID
