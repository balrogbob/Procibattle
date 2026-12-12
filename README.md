# Procibattle asset generator

`assetgen` is a pair of procedural generators for a small Python RTS:

- **Meshes:** low-poly tanks, planes, boats and foot soldiers, with variants and seeds.
- **Textures:** a unit texture atlas for each camouflage scheme and team colour, plus seamless
  world textures such as grass, rock and water.

It also renders the models into **sprite sheets**, so a 2D game (pygame, arcade) can use them as
well as a 3D one (ursina, panda3d, pyglet, moderngl, Godot, Blender).

![every unit](docs/units.png)

*(Each preview cell frames its unit to fill the cell, so the units are not to scale with each
other. The models themselves are in metres.)*

## Requirements

- Python 3.8+.
- Meshes, `units`, `mesh` and `atlas`: standard library only.
- Textures, sprites and previews: `numpy`. Pillow is used if installed but is not required.

```sh
pip install numpy
python -m procibattle all              # everything, with the default options, into ./assets
```

`all` writes:

```
assets/
  textures/atlas_<scheme>_<team>.png   unit atlases, 512x512
  textures/world/*.png                 seamless world textures, 256x256
  models/<kind>_<variant>_<seed>.glb   glTF binary, atlas embedded, one node per moving part
  models/<kind>_<variant>_<seed>.obj   + .mtl (points at the atlas) + vertex colours
  models/<kind>_<variant>_<seed>.json  parts, pivots, bounds and triangle counts
  sprites/<kind>_<variant>_<seed>.png  sprite sheet (rows = frames, columns = directions)
  sprites/<kind>_<variant>_<seed>.json sheet layout
```

## Units

| kind | variants | moving parts |
|---|---|---|
| `tank` | `light` `medium` `heavy` `artillery` `apc` (wheeled) | `hull` > `turret` > `gun` |
| `plane` | `fighter` `prop` `bomber` | `fuselage` > `prop` / `prop_0..3` |
| `boat` | `patrol` `destroyer` `landing` `submarine` | `turret_N` > `gun_N`, `radar`, `ramp`, `prop` |
| `soldier` | `rifle` `rocket` `mg` `sniper` `officer` | `pelvis` > `torso` > `head`, `arm_l/r` > `forearm_l/r`; `thigh_l/r` > `shin_l/r`; `weapon` |

Every model is between about 130 and 1,300 triangles. Each one is a single mesh that uses a single
texture. Each seed changes the proportions and the optional details: skirts, stowage, missiles,
twin tails, extra turrets and so on.

Conventions: 1 unit = 1 metre, +Y is up, models face **+Z**, ground units stand on y = 0, boats
float with the waterline at y = 0, and planes are centred on the fuselage. Shading is flat (one
normal per triangle).

Soldiers have three poses: `idle`, `walk` (with a `phase` from 0 to 1 for the step) and `aim`.
Each limb is also a pivoted part, so you can animate them in your engine instead.

## Command line

```sh
# models: pick kinds, variants, seeds, scheme and team
python -m procibattle models --kinds tank,plane --variants heavy,fighter --seeds 0-4 --scheme desert --team red
python -m procibattle models --kinds soldier --poses all --walk-frames 6     # one file per pose/frame
python -m procibattle models --formats obj                                   # obj only

# textures
python -m procibattle textures --schemes woodland,desert --teams red,blue,"#ff66cc"
python -m procibattle textures --world grass,sand,water --world-size 512 --normals

# sprite sheets for a 2D game
python -m procibattle sprites --kinds tank,soldier --directions 16 --size 128 --elevation 45

# one image of every unit, to compare seeds or schemes
python -m procibattle preview --seeds 3 --scheme arctic --team purple
```

Camouflage schemes: `woodland`, `desert`, `arctic`, `navy`, `urban`. Boats use `navy` unless you
pass `--boat-scheme`. Teams: `red`, `blue`, `green`, `yellow`, `purple`, `orange`, `cyan`, `white`,
`black`, or any `#rrggbb`.

## The texture atlas: how the two generators fit together

Every model uses one 4 x 4 atlas, and every triangle's UVs point at one tile of it:

![atlases](docs/atlases.png)

| | | | |
|---|---|---|---|
| paint (camo) | panel | **team** | metal |
| gunmetal | tread | rubber | glass |
| deck | hull_low | skin | cloth |
| leather | glow | **insignia** | grille |

All atlases share this layout, so **any model works with any atlas**. To give a unit another
team colour or camouflage, keep the mesh and switch the texture: generate
`atlas_desert_red.png` and `atlas_desert_blue.png`, then bind whichever one the unit's owner
uses. The team colour appears on turret bands, wingtips, propeller tips, helmets, arm bands and
funnel stripes. The insignia roundel goes on turret roofs, wings and bridges, which are the
surfaces you see from an RTS camera.

The `glow` tile marks headlights and engine exhausts. Draw it unlit, or add it as emissive, if
your engine can.

## World textures

![world textures](docs/world.png)

`grass`, `dirt`, `sand`, `rock`, `snow`, `water`, `mud`, `asphalt`, `cobble`, `concrete`,
`forest`, `gravel`, `lava` and `ice`. All of them tile seamlessly, `--normals` adds a normal map
for each, and they come out the same every time for a given seed. `texgen.terrain_blend()`
paints a heightmap with water, sand, grass, rock and snow by height.

## Sprite sheets

![tank](docs/tank_sheet.png)
![soldier](docs/soldier_sheet.png)

Each column is a direction. Column 0 faces the viewer (down the screen) and the turn goes
counter-clockwise on screen: 90° faces left, 180° faces away and 270° faces right. Each row is a
frame. Soldiers have the rows `idle`, `walk_0`..`walk_3` and `aim`; the other units have just
`idle`. The `.json` next to each sheet lists the rows and the cell size, and every cell uses
the same framing, so frames line up when played back.

[`examples/pygame_sprites.py`](examples/pygame_sprites.py) is a small demo where you click to
move a tank and a squad. It picks the cell for each unit's heading:

```sh
pip install pygame
python -m procibattle all
python examples/pygame_sprites.py
```

## Using it from Python

```python
from procibattle import units, mesh, texgen, pngio, render

tank = units.tank("heavy", seed=3)                  # mesh.Model
tank.parts["turret"].rot = (0.0, 0.6, 0.0)          # traverse the turret (radians)
atlas_png = pngio.encode_png(texgen.atlas_image("desert", "red"))
mesh.export_glb(tank, "tank.glb", texture_png=atlas_png)

# raw buffers for engines that take them (3 vertices per triangle, world space)
arrays = tank.to_arrays()       # positions, normals, uvs (atlas space, v down), colors

# ursina example
from ursina import Entity, Mesh
Entity(model=Mesh(vertices=arrays["positions"], uvs=[(u, 1 - v) for u, v in arrays["uvs"]],
                  normals=arrays["normals"]), texture="assets/textures/atlas_desert_red.png")

# a sprite, as an RGBA numpy array
img = render.render(units.soldier("rocket", 2, "aim"), texgen.atlas_image(), size=128, azimuth=45)
```

### Building your own units

`mesh.py` has the building blocks the generators use: `box` (tapered and sloped), `extrude` (a
side profile turned into a prism), `loft` (skins a series of cross-sections, used for fuselages
and hulls), `cylinder`, `sphere`, `wing` (swept and tapered, with an optional decal) and `panel`
(decals). It also has the transforms (`translate`, `rot_x/y/z`, `scale`, `compose`) and the
`Model` hierarchy with its exporters. Materials are the slot names above. UVs are set
automatically for each face, so new parts are textured from the atlas without any extra work.

## Tests

```sh
python -m unittest discover tests
```

The tests check that every unit builds with outward-facing triangles (positive volume per
part), that the same seed gives the same model, that the GLB and OBJ exporters write valid
output, and that the world textures tile seamlessly.
