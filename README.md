# Procibattle

Procedural game-asset generators. It began as the generators for a small Python RTS: one seed
gives you units, buildings, scenery, textures, maps, effects, UI, sound effects, music, names and
whole factions, all in one consistent style. On top of that, [asset kits](#asset-kits) add
low-poly asset sets for other games in the same style, starting with modular roads and a city.

Free for non-commercial use, and for commercial use up to US$1,000 of revenue; games and apps made with
[Andopy](https://github.com/balrogbob/Andopy) or [TruVoxel](https://github.com/balrogbob/truvoxel) use it
royalty-free. See [License](#license).

![every unit](docs/units.png)

| Generator | Module | Makes | Needs |
|---|---|---|---|
| [Units](#units) | `units` | tanks, planes, boats, soldiers (with poses) | stdlib |
| [Buildings](#buildings) | `buildings` | 17 structures with construction stages and ruins | stdlib |
| [Props](#props-and-scenery) | `props` | trees, rocks, resource nodes, crates, walls, craters… | stdlib |
| [Textures](#textures) | `texgen`, `structtex` | unit atlases per camo and team, seamless world textures | numpy |
| [Sprites](#sprite-sheets) | `render` | sprite sheets in N directions, drop or separate shadows | numpy |
| [LOD and wrecks](#lod-and-damage) | `lod`, `damage` | simplified meshes, wrecks, battle-damaged atlases | stdlib / numpy |
| [Maps](#maps) | `terrain` | heightmaps, biomes, rivers, fair starts and resources | numpy |
| [Regions](#regions) | `region` | large seamless areas with farms, villages, towns and cities, their landmarks, roads and bridges; maps, chunks and engine folders | numpy |
| [Landscapes, skies and water](#landscapes-skies-and-water) | `landscape`, `sky` | 3D heightfields with splat layers, walk grids and scatter; cubemap skies with lighting; looping water | numpy |
| [Effects](#effects) | `effects` | explosion, smoke, fire, muzzle flash, shield flares… sprite sheets | numpy |
| [Shields](#shields-and-force-fields) | `shields` | hex-cell force-field bubbles, ship shields that recharge, shield spells with a cooldown, 2D bubble sprites | numpy |
| [Emblems](#emblems-and-flags) | `emblems` | faction emblems and flags | numpy |
| [UI](#ui-and-hud) | `ui` | panels, bars, rings, markers, cursors, icons, font, portraits | numpy |
| [Bitmap fonts](#bitmap-fonts) | `fonts` | typefaces for game UI in six styles (pixel, bold pixel, rounded, square, serif, slab) at any size, with italic, outline, shadow and gradient; BMFont .fnt, PNG and JSON | numpy |
| [Icon sets](#icon-sets) | `icons` | 92 UI icons (items, stats, map markers, menu buttons) drawn from shapes at any size, in flat, outline, glyph and badge styles; PNG sheets and JSON | numpy |
| [Sound effects](#sound-effects) | `sfx`, `foley` | 150 synthesized sounds: weapons, engines (cars, planes, helicopters, boats, outboards), the sea, UI, voices, melee, footsteps, doors, magic, shields, creatures, work, farm animals, pets, sports, jingles and ambient loops | numpy |
| [Made-up voices](#made-up-voices) | `voices` | invented languages spoken by synthesized voices: ten kinds of speaker, six language styles, moods, intonation from punctuation, typewriter timing and lip flaps, talk blips, and laughs, sighs, gasps and other wordless sounds | numpy |
| [Music](#music) | `music` | adaptive calm/tension/battle loops, fantasy moods (village, tavern, dungeon, exploration), stingers, MIDI | numpy (MIDI: stdlib) |
| [Work](#work-resources-skills-tools-and-activities) | `work`, `workicons`, `factory`, `sprites2d` | mining, smithing, farming, husbandry, herbalism and healing: resources, skills and xp, tools, rocks and herbs to gather, crops, farm animals, stations, recipes, shops, inventories, icons, and a clip and sounds for every activity; the `work` kit shows them in the world; `factory`: belts, machines, rails and carts; `sprites2d`: their 2D sheets, a row per state | stdlib (icons: numpy) |
| [RPG content](#rpg-content) | `rpg`, `story` | item stats, rarity and affixes, enemy stats, loot, quests, NPC dialogue trees; quest chains that branch to different endings, a dialogue engine and a quest journal | stdlib (chart: numpy) |
| [2D role-playing games](#2d-role-playing-games) | `jrpg`, `battle` | top-down and isometric RPG worlds: an overworld with roads and encounter zones, towns with shops, inns and people, dungeon floors with chests and a boss, all linked; walking sheets of big-headed heroes, map sprites, battle sprites; a turn-based battle engine with skills, items, xp and levels | numpy (`battle`: stdlib) |
| [Aircraft and boats](#aircraft-and-boats) | `craft`, `kits.aircraft`, `kits.boats` | 16 aircraft (planes, helicopters, a gyrocopter, a VTOL, an airship, a balloon) and 22 boats from rafts to submarines, with their numbers, a flight model, boats that ride the waves and sail by the wind, autopilots; models with moving controls, airfields and harbours | stdlib |
| [Names](#names) | `names` | factions, maps, units, commanders, briefings | stdlib |
| [Factions](#factions) | `faction` | everything above, tied together per faction | stdlib / numpy |
| [Asset kits](#asset-kits) | `registry`, `kits.*` | one catalogue of every asset: `rts`, `roads`, `city`, `construction`, `kitbash`, `suburbs`, `town`, `western`, `medieval`, `forest`, `desert`, `cyber`, `items`, `characters`, `creatures`, `dungeon`, `work`, `factory` | stdlib |
| [Roads](#roads) | `kits.roads`, `signs` | modular 8 m road tiles, signs, traffic lights, street lights, barriers | stdlib |
| [City](#city) | `kits.city` | shops, apartments, offices, towers, cars, buses, street furniture | stdlib |
| [Construction](#construction) | `kits.construction`, `sitetex` | site machines with working arms, tower cranes, scaffolding, buildings going up, cabins, fences, stacks, piles, site ground tiles | stdlib |
| [Suburbs and small towns](#suburbs-and-small-towns) | `kits.suburbs`, `kits.town`, `kits.western`, `kits.medieval`, `kits.houses`, `towntex` | houses, yards and lots; a modern rural town with farms; an old west main street; a walled medieval village; in three eras | stdlib |
| [Forest, desert and scatter](#forest-desert-and-scatter) | `kits.forest`, `kits.desert`, `kits.nature`, `scatter`, `naturetex` | trees in four seasons, bushes, plants, rocks, deadwood, camps, ponds and streams; cacti, palms, desert plants, red-rock formations, dunes, ruins, oases; scattered patches of either | stdlib |
| [Creatures](#creatures) | `kits.creatures`, `beast`, `beasttex` | wolves, bears, boars, big cats, rats, lizards, a drake; spiders, a scorpion, a beetle; bats and a crow; slimes; skeletons, zombies, ghosts; goblins, orcs, trolls, ogres; golems; all with idle, walk, run, attack, hit and die | stdlib |
| [First-person weapons](#first-person-weapons) | `kits.viewmodels` | guns, bows, blades, staves, tools and fists held in first-person arms, in view space, with fire, reload, aim, attack, block and cast clips | stdlib |
| [Cyber city](#cyber-city) | `kits.cyber`, `cybertex` | neon towers and low-rise shops with sockets for recipes, glyph signs, holograms, street props, hover vehicles, wet streets, skybridges, whole blocks | stdlib |
| [Recipes](#recipes) | `recipe` | your own assets: a pack asset plus added assets, primitives and edits, saved as JSON in `recipes/`; a new seed varies every part | stdlib |
| [GUI](#gui) | `gui` | a local web page: browse every kit, tune seeds and params with a live 3D preview and its animations, build recipes from parts and primitives, make asset packs | stdlib + bundled three.js |
| [Kitbash](#kitbash) | `kits.kitbash`, `shapes`, `assembly` | hard-surface, architectural and fantasy parts with sockets; assemblies, greebles, prefabs | stdlib |
| [Models from other programs](#models-from-other-programs) | `convert`, `made`, `modelin`, `fbxin`, `shapefit` | a `.glb`, `.gltf`, `.fbx` or `.obj` made into Python that builds it, to read and change | numpy |
| [Models worked by hand](#models-worked-by-hand) | `clay`, `signing` | sculpting with clay strokes and cubes, every stroke a step; the steps written out as a Python file; safe to pass on as names and numbers, signed | numpy |
| [Buildings from parts](#buildings-from-parts) | `joinery`, `csg` | houses from walls, floors, doors, windows, roofs, primitives and kit models, cut and joined exactly; every part a step, written out as a Python file | numpy |
| [Voxels](#voxels) | `voxel` | any model as MagicaVoxel `.vox` or a voxel-faced `.glb`, at N voxels per metre | numpy |
| [Engine exports](#engine-exports) | `anim`, `gltf`, `views`, `tiles`, `export`, `bundle` | animated glTF/GLB, side / iso / top-down sprite sheets, autotile tilesets and tilemaps for Godot, raylib, pygame, Tiled, Phaser, libGDX | stdlib (glTF) / numpy |

Everything is deterministic: the same seed always gives the same result.

## Requirements and quick start

- Python 3.8 or later.
- The geometry modules (`units`, `buildings`, `props`, `mesh`, `lod`, `names`, `atlas`) use the
  standard library only. Everything that makes pixels or samples needs `numpy`. Pillow is used
  if it is installed, but is not required.

```sh
pip install numpy
python -m procibattle all --out assets     # everything with defaults: about a minute
```

That writes:

```
assets/
  textures/   unit atlases (scheme x team, plus _damaged) and world textures
  models/     .glb (atlas embedded) + .obj/.mtl + .json (parts, pivots, bounds) per model
  sprites/    sprite sheets + .json layout
  sfx/        .wav sound effects
  music/      theme_0_{calm,tension,battle,victory,defeat}.wav, .mid, .json
  effects/    effect sprite sheets + effects.json (frame count, fps, blend mode)
  emblems/    emblem_N.png, flag_N.png, emblems.json
  ui/         HUD kit, cursors, icons, font, portraits, ui.json (9-slice borders, hotspots, glyphs)
  maps/       two maps: heightmaps, colour map, minimap, grids, map.json, terrain.glb
  factions/   two complete factions
  names.json
```

Run `python -m procibattle <command> -h` for the options of each command: `models`, `textures`,
`sprites`, `preview`, `names`, `sfx`, `music`, `effects`, `decals`, `weather`, `nav`, `emblems`, `ui`,
`map`, `dungeon`, `landscape`, `sky`, `rpg`, `faction`, `export`, `kits`, `kit`, `recipe`, `gui` and
`all`.

For a ready-to-use bundle for one engine, see [Engine exports](#engine-exports):

```sh
python -m procibattle export --target godot      # or raylib, pygame, gltf, tiled, phaser, libgdx, sheets
```

## Conventions

- **Space:** 1 unit = 1 metre, +Y is up, models face **+Z**. Ground units stand on y = 0, boats
  float with the waterline at y = 0, and planes are centred on the fuselage.
- **Meshes:** low poly with flat shading. Each model is one mesh with one texture. Moving parts
  (turrets, guns, propellers, limbs, radar dishes) are separate pivoted nodes in the GLB.
- **Emissive:** materials that light themselves (the RTS glow strips; lamps, traffic lights,
  headlights and neon in the urban kits) go into a second primitive with the material
  `atlas_emissive`. It uses the same atlas as both base colour and `emissiveTexture`, with
  `emissiveFactor` 1, so engines show those tiles at full brightness and can feed them to bloom.
  To switch a lamp off, swap that primitive's material or scale its emissive. Models with nothing
  emissive have only the `atlas` material. In OBJ files the same triangles use an
  `atlas_emissive` MTL material with `Ke 1 1 1` and `map_Ke`.
- **Cutout:** see-through materials (chain-link, weld mesh, debris netting) have holes in the
  atlas's alpha channel. Layouts that have them write an RGBA atlas, and those triangles go into
  a third primitive with the material `atlas_cutout` (`alphaMode` `MASK`, cutoff 0.5). Thin
  panels are modelled with both faces, so they need no double-sided material. OBJ files use an
  `atlas_cutout` MTL material with `map_d`. The renderer alpha-tests these texels, so you can
  see through fences in sprites, and they cast no solid shadow.
- **Maps:** grids of 4 m cells, the same size as one building tile. Cell (x, y) has x east and
  y south, from the top-left corner.
- **Audio:** 22050 Hz, 16-bit WAV. Music is stereo and sound effects are mono.
- **Images:** RGBA or RGB `uint8` numpy arrays, written as PNG by `pngio` (with no Pillow needed).
- **No flicker:** every build drops repeated triangles and then looks for faces that lie in one
  plane, face the same way and overlap. These z-fight in an engine. The build moves the smaller
  patch 3 mm off the other: outward, or into the body when it faces down. It does this in each
  part's own space, so every pose gets the same fix. Overlaps between parts are fixed in the rest
  pose. Models over 40,000 triangles get one quick pass over each part; their builders keep
  their own faces apart. Overlays you add yourself, such as decals or trim, should sit 4–6 mm
  proud. The pass adds about a tenth of a second to a room and half a second to a dungeon level.
  Set `procibattle.registry.TIDY = False` to skip it on slow devices.
- **Even texture scale:** kits build big shapes from boxes that map one whole tile onto each face.
  A 30 m wall would show one smeared brick tile beside a door whose bricks are the right size.
  After the anti-flicker pass, every build runs `retile.retile(model)`. It works out each
  material's usual tile size on the model (its "cell": `retile.cells(model)`). Then it cuts the
  coarse or smeared faces on a grid fixed in the part's own space, so the tile repeats at that
  size and the pieces line up across edges. Signs, windows and other graphic or unlit tiles are
  left whole, as are materials listed in `retile.KEEP`, and faces that still lie on others. The
  pass adds at most half the model's triangles, or 12,000, or the model's own
  `meta["retile_budget"]` (titans allow 48,000). When that is not enough for every face, the cells
  grow (up to 3.4 m), and then the faces or materials that gain most go first. The pass keeps its
  change only if the model's audit score rises by half a point or more. Assets built inside
  another asset are retiled with it, as part of the whole. Across all 3,860 builds, the pass
  changed 739. Models 10 to 30 m across went from a mean score of 88 to 95, and those over 80 m
  from 81 to 87. No model scored lower. Triangles rose by 15% in all. Builds of models 10 m or
  bigger take about 17% longer; small ones barely change. To skip it, set
  `procibattle.registry.RETILE = False`.

  ![before and after the retile pass: a bus, a local train, a strip mall and a fire station](docs/retile.png)
- **Audit:** `python -m procibattle audit --kits city,rts` scores every build out of 100 and
  lists the ones that z-fight. Penalties are for overlapping faces, stretched texels, coarse
  texel scale on big faces, and uneven texel scale across the model. `--json report.json` keeps
  the figures. In code, use `procibattle.audit.check(model, layout)` for one model and
  `audit.kit_report(kit)` for a whole kit. `audit.resolve(model)` is the fix that builds run.
- **Lettering:** `python -m procibattle audit --text` checks every string the atlas painters
  draw, at the 64 px tiles games use (`--tile 128` for others, `--seed N`, `--json`). Each string
  must:
  - have caps at least 5 px tall (5 and 6 px tall strings are drawn crisp in a 3 x 5 pixel font,
    7 px and up in the 5 x 7 one);
  - have a contrast of at least 3 against what is under it;
  - stay inside its tile and off other text;
  - keep a clear pixel between it and any line or edge (`crowded` otherwise);
  - be upper case, in the font's glyphs;
  - read as a real word, a made-up name a reader can say, a number or a code, never a jumble;
  - not spell a real brand or a rude word;
  - use British spelling (CENTRE, HARBOUR).

  Small print (pseudo-text) must show as lines of words. Painters use `procibattle.lettering`:
  - `made_up_name` for names;
  - `unblocked` for codes;
  - `ink` to reach a contrast;
  - `fine_text` for figures that may be too small to read (they become a speck of small print);
  - `small_print` for pseudo-text;
  - `rune` for invented scripts.

  `tests/test_lettering.py` holds the rules.

## Asset kits

![a street built from the roads and city kits, textured and flat](docs/street.png)

Every generator registers its assets in one catalogue, `procibattle.registry`. A kit is a set of
assets that share a style and an atlas layout. List them with `python -m procibattle kits`:

| Kit | Layout | Assets |
|---|---|---|
| `rts` | `rts` (8x8 tiles) | tank, plane, boat, soldier, building, prop: everything in the sections below |
| `roads` | `urban` (8x16) | road, sign, traffic_light, street_light, guardrail, bollard, speed_bump, cone |
| `city` | `urban` (8x16) | building, car, bench, bin, hydrant, bus_stop, kiosk, planter, billboard, street_box, rooftop, fountain |
| `construction` | `urban` (8x16) | machine, tower_crane, scaffold, frame, cabin, fence, barrier, stack, pile, ground, site_prop |
| `kitbash` | `kitbash` (8x16) | 29 part families, about 160 variants: see [Kitbash](#kitbash) |
| `suburbs` | `urban` (8x16) | house, garage, shed, fence, yard_prop, lot |
| `town` | `urban` (8x16) | building, farm, vehicle, farm_prop, farm_fence, field |
| `western` | `rustic` (8x16) | building, wagon, prop, fence, boardwalk, street |
| `medieval` | `rustic` (8x16) | building, town_wall, cart, prop, fence, ground |
| `forest` | `wilds` (8x16) | tree, bush, plant, rock, debris, camp, water, ground, patch |
| `desert` | `wilds` (8x16) | cactus, plant, tree, rock, dune, ruin, camp, water, ground, patch |
| `coast` | `coast` (8x16) | fish (10), creature (12), coral, seaweed, seabed, wreck, beach, structure, ground, patch: see [Coast and underwater](#coast-and-underwater) |
| `frost` | `frost` (8x16), animals on `folk` | tree, ice, snow, camp, animal (7), ground, patch: see [Snow, ice and the Norse](#snow-ice-and-the-norse) |
| `norse` | `frost` (8x16) | building, wall, prop, boat, patch: see [Snow, ice and the Norse](#snow-ice-and-the-norse) |
| `railway` | `railway` (8x16) | track, loco, car, train, station, prop, ground, patch: see [Railways](#railways) |
| `jungle` | `jungle` (8x16), animals on `folk` | tree, plant, ruin, camp, animal (7), critter (7), ground, patch: see [Jungle and swamp](#jungle-and-swamp) |
| `swamp` | `jungle` (8x16), animals on `folk` | tree, plant, structure, prop, animal (3), ground, patch: see [Jungle and swamp](#jungle-and-swamp) |
| `grassland` | `upland` (8x16) | tree, plant, feature, camp, animal (10), ground, patch: see [Grassland and mountains](#grassland-and-mountains) |
| `mountain` | `upland` (8x16) | rock, peak, tree, plant, structure, animal (6), ground, patch: see [Grassland and mountains](#grassland-and-mountains) |
| `volcanic` | `ember` (8x16) | rock, vent, peak, tree, plant, structure, ground, patch: see [Volcanoes and step-pyramid cities](#volcanoes-and-step-pyramid-cities) |
| `stepped` | `ember` (8x16) | monument, building, prop, tree, plant, ground, patch: see [Volcanoes and step-pyramid cities](#volcanoes-and-step-pyramid-cities) |
| `eastern` | `pagoda` (8x16) | building, structure, prop, tree, plant, animal (4), ground, patch: see [Temples and gardens](#temples-and-gardens) |
| `bazaar` | `bazaar` (8x16) | building (7), structure, stall (7), prop (9), tree, plant, animal (5), ground, patch: see [Market cities](#market-cities) |
| `industrial` | `works` (8x16) | building (7), structure (4), prop (10), ground (8), patch (5): see [Industrial districts](#industrial-districts) |
| `underground` | `works` (8x16) | sewer (7), metro (4), train, prop (9), animal (3), ground (7), patch: see [Sewers and the metro](#sewers-and-the-metro) |
| `military` | `works` (8x16) | building (9), structure (5), vehicle (5), prop (13), ground (8), patch (5): see [Military bases](#military-bases) |
| `cave` | `cave` (8x16), animals on `folk` | cavern, tunnel, system, entrance, formation, crystal, fungus, mine, prop, animal (4), critter (6), ground: see [Natural caves](#natural-caves) |
| `wasteland` | `salvage` (8x16), animals on `folk` | wreck (7), structure (8), barricade (6), prop (12), plant (6), animal (6), ground (7), patch (5): see [Wasteland and steampunk](#wasteland-and-steampunk) |
| `steampunk` | `salvage` (8x16) | airship (5), machine (9), structure (6), prop (12), vehicle (3), ground (5), patch (3): see [Wasteland and steampunk](#wasteland-and-steampunk) |
| `classical` | `heritage` (8x16) | temple (4), column (5), building (6), ship (4), prop (12), plant (6), ground (8), patch (4): see [Classical and gothic](#classical-and-gothic) |
| `gothic` | `heritage` (8x16), animals on `folk` | grave (7), structure (7), prop (12), plant (6), animal (5), ground (7), patch (4): see [Classical and gothic](#classical-and-gothic) |
| `sail` | `pennant` (8x16), animals on `folk` | ship (7), building (7), prop (12), plant (4), animal (3), ground (6), patch (4): see [Age of sail and carnival](#age-of-sail-and-carnival) |
| `carnival` | `pennant` (8x16) | ride (6), stall (8), tent (4), prop (10), ground (5), patch (3): see [Age of sail and carnival](#age-of-sail-and-carnival) |
| `towerdefence` | `arcade` (8x16), creeps on `folk` | tower (8, at 3 levels), creep (8), tile (11), prop (8), projectile (8), map (4): see [Tower defence and shoot-em-up](#tower-defence-and-shoot-em-up) |
| `shmup` | `arcade` (8x16) | ship (4), enemy (8), boss (4), bullet (7), pickup (7), backdrop (6), stage (4): see [Tower defence and shoot-em-up](#tower-defence-and-shoot-em-up) |
| `warfront` | `front` (8x8) | unit (30), building (27), site (3, by `size` and `stage`), wreck (6), node (3), doodad (5): see [Real-time strategy](#real-time-strategy) |
| `fishing` | `leisure` (8x16) | fish (8), tackle (12), boat (4), place (8), plant (6), ground (8), patch (4): see [Fishing and golf](#fishing-and-golf) |
| `golf` | `leisure` (8x16) | hole (6), minigolf (13), gear (14), vehicle (3), building (5): see [Fishing and golf](#fishing-and-golf) |
| `food` | `pantry` (8x16) | produce (22), bakery (11), meal (14, `cooked` raw/cooked/burnt), drink (10), kitchen (12): see [Food](#food) |
| `vehicles` | `garage` (8x16) | bicycle (5), motorbike (7), truck (10), trailer (6): see [Vehicles and mounts](#vehicles-and-mounts) |
| `mounts` | `folk` (8x26) | mount (10, `tack` saddle/bareback/pack/harness/barding, `coat`): see [Vehicles and mounts](#vehicles-and-mounts) |
| `armour` | `hangar` (8x16) | suit (8, `scheme`), weapon (5), dock (3): see [Mechs](#mechs-power-armour-combat-mechs-and-titans) |
| `mech` | `hangar` (8x16) | walker (9, `scheme`), weapon (5), gantry (3): see [Mechs](#mechs-power-armour-combat-mechs-and-titans) |
| `titan` | `hangar` (8x16) | colossus (6, `scheme`), wreck (3): see [Mechs](#mechs-power-armour-combat-mechs-and-titans) |
| `walkable` (titan decks), `titan` | `ship` (8x16) | titan: bridge, war_room, weapons_control, mess_hall, quarters, medbay, head, engineering (`titan`); chair: see [Inside a titan](#inside-a-titan) |
| `cyber` | `neon` (8x16) | tower, building, sign, prop, vehicle, street, walkway, block |
| `items` | `folk` (8x26) | melee, ranged, shield, magic, tool, resource, consumable, treasure, gear, headwear, everyday, mobility |
| `characters` | `folk` (8x26) | fantasy, modern, western, cyber, everyday, children, elders, heroes, farm, undersea and a plain body, in three styles and any `age`: see [People of every age](#people-of-every-age) |
| `creatures` | `folk` (8x26) | beast, bug, flyer, slime, undead, humanoid, golem |
| `fps` | `folk` (8x26) | gun, bow, melee, magic, tool, fists, gear (arms holding a loot weapon) |
| `gear` | `folk` (8x26) | weapon: pistol, smg, rifle, shotgun, sniper, launcher, melee (params era, rarity, level): see [Loot weapons](#loot-weapons) |
| `dungeon` | `dungeon` (8x16) | floor, wall, corner, door, stairs, prop, room, dungeon (generated layouts) |
| `interior` | `dungeon` (8x16) | floor, wall, ceiling, stairs, fireplace, furniture, room, entrance |
| `walkable` | `rustic` (8x16) | medieval: cottage, townhouse, tavern, smithy, chapel, watch_tower (storeys, stairs, doors) |
| `walkable` (modern) | `modern` (8x16) | modern: office_block, office_tower, apartment_block, walkup, mixed_use (lifts, flats, offices) |
| `walkable` (venues) | `civic` (8x16) | prison, museum, lab, church, warehouse, lobby, tavern (two variants each): see [Prisons, museums, labs, churches, warehouses, lobbies and taverns](#prisons-museums-labs-churches-warehouses-lobbies-and-taverns) |
| `venues` | `civic` (8x16) | furniture (52 pieces): pews, an altar, an organ, a fossil skeleton, pallet racking, a forklift, mess tables, a bar, a pool table, ... |
| `security` | `civic` (8x16) | a camera, a safe, a locker, a vent, a fuse box, a light switch, a beam post, a pedestal: see [Stealth](#stealth) |
| `dinosaurs` | `alien` | dino (13 kinds; params age, coat, saddle), skeleton (a museum mount on a plinth): see [Dinosaurs and companion pets](#dinosaurs-and-companion-pets) |
| `pets` | `alien` | pet (17 dogs, cats, small pets, a tortoise and birds; params coat, collar, size), gear (16: beds, bowls, a kennel, a cat tree, cages, an aquarium, toys) |
| `modern` | `modern` (8x16) | furniture: desks, cabinets and wardrobes that open, chairs, sofas, beds, kitchens, bathrooms, shop and roof fittings |
| `walkable` (megablock) | `mega` (8x16) | megablock: arcology, hab_stack, corp_spire, vertical_slum (100-storey towers, built a few storeys at a time) |
| `megablock` | `neon` / `mega` | shell (the tower from outside, for the cyber city), furniture: server racks, capsules, stalls, clinics, neon |
| `tomb` | `tomb` (8x16) | pyramid: stepped, smooth, great; tomb: rock_cut, mastaba, sunken (walkable, with traps), outside, furniture |
| `region` | per era | modern, western, medieval, cyber: one 128 m chunk of a generated [region](#regions), the variant its terrain style; alien (`alien` atlas): a race's town, the variant the race (params era, style, world) |
| `walkable` (ships) | `ship` (8x16) | ship: cog, galleon, trawler, freighter, yacht, patrol; spaceship: shuttle, freighter, corvette, explorer, derelict |
| `ship` | `ship` (8x16) | furniture (27 pieces), boat: rowboat, sailboat, lifeboat, speedboat |
| `spaceship` | `ship` (8x16) | furniture (19 pieces), craft: fighter, interceptor, pod, drone |
| `walkable` (orbitals) | `ship` (8x16) | orbital: outpost, station, depot, habitat, derelict |
| `orbital` | `ship` (8x16) | furniture: grow_rack, planter_tree, market_stall, fuel_cart, docking_clamp |
| `settlement` | `alien` (16x16) | building: dwelling, hall, workshop, granary, shrine, tower, market, temple, landmark, port; prop: lamp, well, totem, stall, crates, fire_pit, banner, fence (params race, era) |
| `space` | `space` (8x16) | planet (14 kinds), star (10 classes), asteroid, asteroid_field, station (8), warp_gate (5), prop (8), system |
| `landing` | `space` (8x16) | formation (8 rock kinds), flora (5 alien plants), outpost: landing_pad, hab_dome, hab_module, greenhouse, comms_mast, solar_array, drill_rig, tank, colony; site (a landing site, per rocky planet kind) |
| `racing` | `sports` (8x16) | track (circuit, street, oval, kart, rally), ground, car, gantry, grandstand, pit_building, billboard, marshal_post, light_tower, tyre_stack, podium, venue: see [Race tracks](#race-tracks) |
| `sportsgear` | `sports` (8x16) | ball (18, with physics data), held (11: bats, rackets, a hockey stick, a javelin, gloves), board (4), gym (18): see [Sports equipment](#sports-equipment) |
| `instruments` | `tabletop` | held (17: guitars, a lute, an accordion, a drum, a violin, woodwind, brass, percussion), large (11: pianos, a drum kit, a harp, a cello, stands, an amp): see [Instruments](#instruments) |
| `tabletop` | `tabletop` (8x8) | die (d4 to d20), chess, draughts, stone, piece, board, hex_tile, card, token, timer, table, chess_set, draughts_set: see [Cards, boards and puzzles](#cards-boards-and-puzzles) |
| `aircraft` | `ship` (8x16) | plane (9), helicopter (5), lighter (airship, balloon), airfield: see [Aircraft and boats](#aircraft-and-boats) |
| `boats` | `ship` (8x16) | boat (22, raft to submarine), harbour (jetty, pontoon, buoys, lighthouse, boathouse, slipway, crane, bollard): see [Aircraft and boats](#aircraft-and-boats) |
| `farming` | `farm` (8x13) | tractor (8), harvester (5), handler (6), implement (16), trailer (8), horse (4), equipment (16), produce (10), field (15 tiles), patch (6 scenes): see [Farm machinery](#farm-machinery) |
| `undersea` | `undersea` (8x17) | module (15), base (6), sub (8), equipment (16), vent (6), ground (6 tiles), patch (5 scenes): see [Underwater bases](#underwater-bases) |
| `walkable` (seabase) | `seabase` (8x17) | seabase: outpost, research, mine, colony, derelict |
| `seabase` | `seabase` (8x17) | furniture: compressor, dive_rack, garden_bed, pool_well, sample_tank, sonar_desk |
| `cockpit` | `cockpit` (8x20) | car (9), truck (lorry, bus, digger, tank), aircraft (8), boat (5), train (3), mech (4), spacecraft (3), seat (10), control (14): see [Cockpits](#cockpits) |

```sh
python -m procibattle kit --kits roads,city --seeds 0-2 --formats glb,obj --preview
python -m procibattle kit --kits city --assets car,building --style flat --embed
python -m procibattle export --target godot,pygame --kits roads,city --views iso,topdown
```

`kit` writes `<out>/kits/<kit>/models/<asset>_<variant>_<seed>.glb` (plus `.obj` and a `.json`
with parts and meta) and one atlas per layout in `<out>/kits/<kit>/textures/`. `export` takes
`--kits` too: assets from other kits go into a sub-folder per kit, and their sheets have four
rotations (r0, r90, r180, r270) instead of eight directions. The rts kit keeps its own file names,
and maps are only written when it is included. The pygame demo opens a gallery of every sheet
when the bundle has no map (`python pygame_demo.py --gallery` shows it for any bundle).

**Atlas layouts.** The `rts` layout is the 8x8 grid described under [Textures](#textures). The
`urban` layout is 8x16 (a 512 x 1024 texture at the default 64 px tile). It keeps the shared
materials (metal, glass, concrete, brick, windows, doors, foliage…) and adds asphalt, paving,
kerbs, road paint, sign faces, traffic-light lamps, shopfronts, awnings, billboards, neon, office
glass, siding, shingles, seven car paints and the building-site materials (machine paint,
tracks, tyres, primer, rebar, plywood, OSB, chain-link, weld mesh, netting, tarps, sand, mud,
containers, cast concrete, blocks, bags, timber ends, hoardings and safety signs), and the
suburb and small-town materials (four sidings, barn red, dark shingles, buff brick, garage and
front doors, house windows, shutters, lawn, mulch, flowers, hedge, pool tile, hay, town name
boards, a clock face, a church window and a fuel pump). A model names its layout in `model.meta["atlas"]`,
and every exporter and the renderer look it up there. Lamps and neon are drawn unlit (full
brightness) in rendered sprites, and exported as emissive (see [Conventions](#conventions)).

![the urban atlas, textured and flat](docs/urban_atlas.png)

The `rustic` layout (8x16) is for the old west and medieval kits. Next to the shared materials
(stone, planks, glass, foliage, cobbles, roof tiles, iron, brass, slate, ashlar, oak, leather,
cloth, stained glass, hay…) it has weathered and painted boards, adobe, wattle and daub, thatch,
wood shingles, fieldstone, logs and log ends, old and leaded windows, plank doors, barrels,
sacks, rope, painted name boards, hanging trade signs, a wanted poster and striped awnings.
Lamps and fire are unlit.

![the rustic atlas, textured and flat](docs/rustic_atlas.png)

The `wilds` layout (8x16) is for the forest and desert kits. Next to the shared foliage, bark,
rock, earth, water, stone and camp materials it has birch, dark and red bark, foliage for each
season (dark, light, autumn, gold), blossom, willow, dark needles, snow, ice, moss, ferns, leaf
and needle litter, mushroom caps, lichen, reeds, lily pads, berries, trails and ash; and for the
desert cactus, agave, sage, dry grass, twigs, palm trunks, rippled dunes, cracked earth, banded
red rock, red sand, salt, flowers and a woven rug. Fire is unlit.

![the wilds atlas, textured and flat](docs/wilds_atlas.png)

The `coast` layout (8x16) is for the coast kit. It shares the camp, timber, stone, earth, sand,
water and palm materials and adds corals in six colours (one bleached), brain coral, sponge,
anemone, kelp, seagrass, red weed, the seabed, wet sand, shingle, barnacles, driftwood, shells,
pearl, starfish, crab shell, urchin and foam; silver, blue, gold, green and red scales, clownfish
orange, reef stripes, fish bellies, fins and eyes; shark, ray, whale, dolphin, turtle, seal,
octopus and eel skins; jelly; and a lifebuoy, lighthouse paint, a beach towel, parasol canvas
and a fishing net. Fire, lamps and the glowing jelly are unlit.

![the coast atlas, textured and flat](docs/coast_atlas.png)

The `frost` layout (8x16) is shared by the frost and Norse kits. It takes the camp, timber,
stone, earth, conifer, snow and ice materials from the other layouts and adds packed snow, drift
snow, slush, blue and glacier ice, icicles, hoar frost, a frozen lake, snowy rock, permafrost,
snow-laden needles, snow blocks and tundra scrub; hide and a fur rug; and for the Norse sod
roofs, wattle and daub, carved knotwork, tarred and smoke-blackened timber, a studded door, a
runestone, shield paint in red, blue and yellow, wool in four weaves, a striped sail, a hearth,
bronze and dried fish. Fire and the forge glow are unlit.

![the frost atlas, textured and flat](docs/frost_atlas.png)

The `railway` layout (8x16) is for the railway kit. It shares the urban, hard-surface, timber
and nature materials and adds ballast, timber and concrete sleepers, bright and rusty rail,
cinders, girders and a tunnel mouth; locomotive liveries in green, red, maroon, black and blue,
a smokebox, boiler lagging and steam; diesel yellow, blue and red and an electric white and red;
coach green, maroon, cream and teak, train windows and seat moquette; freight brown, red and
grey and black and silver tank paint; and platform paving and its white edge, a station name
board, a timetable, a canopy valance, a semaphore arm, a striped crossing boom and a crossbuck.
The signal lamps are unlit.

![the railway atlas, textured and flat](docs/railway_atlas.png)

The `jungle` layout (8x16) is shared by the jungle and swamp kits. It keeps the wilds timber,
bark, foliage, rock and ground materials and adds kapok and strangler bark, lianas, broad jungle,
monstera, banana and palm leaves, heliconia, bromeliad, orchid and rafflesia flowers, green and
dry bamboo, tree fern, cycad, pitcher plants and fruit; jungle floor, leaf litter, laterite and
river mud; temple stone, carved stone, mossy stone and jade; a hammock and a mosquito net; cypress
and mangrove bark, grey hanging moss, swamp water, duckweed, peat, bog, sawgrass, cattail heads,
water hyacinth, algae, shelf fungus, rotten wood, shack boards and rusty corrugated iron; and
green and banded snakeskin, tree frog and poison frog skin, and dragonfly and butterfly wings.
The will-o'-the-wisp glow is unlit.

![the jungle atlas, textured and flat](docs/jungle_atlas.png)

The `upland` layout (8x16) is shared by the grassland and mountain kits. It keeps the wilds
rock, ground, timber, foliage and camp materials and the beast furs, hide, horn and eyes, and
adds savanna and prairie grass, red earth, termite clay, acacia and baobab bark, acacia leaves,
a candelabra succulent, thorn scrub, seed heads, mixed wildflowers, aloe, thistle, waterhole
water, daub and a thorn fence; zebra, giraffe, wildebeest, antelope, bison and hyena coats, an
elephant's hide and a lion's mane; granite, dark granite, limestone, banded strata, scree,
slate, alpine turf, firn and glacier ice; pine bark, larch needles, juniper, alpine flowers,
gentian, a woolly star flower, heather, cushion plants and tussock; shingles, hut timber, dry
stone walling and the trail's painted blaze (red, edged in white, with no lettering); and goat,
yak, ibex, marmot and snow leopard coats and eagle feathers. Fire and glow are unlit.

![the upland atlas, textured and flat](docs/upland_atlas.png)

The `ember` layout (8x16) is shared by the volcanic and step-pyramid city kits. It keeps the
common rock, ground, timber, foliage, cloth and metal materials and the lava, ash, obsidian,
basalt, sulfur, temple stone and plaster of other layouts, and adds glowing magma, ropy and
clinker lava, scoria, pumice, tuff, cinders, sulfur crust, fumarole clay, a hot spring, sinter,
charred wood, fireweed, ash grass, a silver rosette and pioneer ferns; hazard stripes, steel
grating and observatory white; red, white, teal and ochre stucco, a stepped key-pattern band
(a geometric fret, not writing), serpent scales, plaza plaster, a causeway, stair stone and a
pierced roof comb; maize leaves and cobs, field soil, cacao pods, silk-cotton bark, squash, agave,
long green tail feathers, a woven mat and painted pottery. Fire, glow, lava and magma are unlit.

![the ember atlas, textured and flat](docs/ember_atlas.png)

The `pagoda` layout (8x16) is for the East Asian-inspired temple and garden kit. It keeps the
common rock, ground, timber, foliage and cloth materials, bamboo, blossom, willow, koi, pond
water, paper, jade, granite and pebbles of other layouts and the beast furs, and adds grey,
green-glazed and ochre-glazed roof tiles, red and black lacquer, pale cypress timber, beams
painted in bands of green, blue and red with a row of lozenges (no writing), paper screens, a
wooden lattice, white plaster, a granite plinth, cast bronze with a green patina, a glowing paper
lantern and a straw mat; raked gravel, garden moss, stepping stones, lotus leaves and flowers,
red and gold maple, banded cherry bark, cloud-pruned pine, azalea, bamboo leaves, a flooded rice
paddy, tea bushes and fallen petals; and coats for a spotted deer, a macaque (with its pink
face), a red panda and a crane. Fire, glow and the paper lantern are unlit.

![the pagoda atlas, textured and flat](docs/pagoda_atlas.png)

The `bazaar` layout (8x16) is for the walled market city kit. It keeps the common rock, ground,
timber, foliage, cloth and metal materials, the striped awnings, rugs, mosaic, adobe, mud brick,
sandstone, terracotta, marble, limestone and palm of other layouts and the beast furs, and adds
lime-washed, pink and blue plaster, a turquoise dome tile, geometric glazed tilework, a wooden
lattice screen, a studded cedar door, banded arch stones, sandy cobbles, packed earth, a
plastered roof, blue-and-white awning cloth and black tent wool; red, yellow, green and brown
spice heaps, dates, oranges, pomegranates and olives, a star-medallion carpet, a striped flat
weave, a hammered brass tray, coloured lamp glass and blue-painted pottery (all patterns, no
writing); fig and orange leaves, oleander, bougainvillea and prickly pear; and camel, donkey and
pigeon coats. Fire, glow and the lamp glass are unlit.

![the bazaar atlas, textured and flat](docs/bazaar_atlas.png)

The `works` layout (8x16, full at 128 slots) is shared by the industrial district, the sewers
and metro, and the military base. It keeps the common ground, timber, cloth, paint and metal
materials, the city's concrete, asphalt, brick, corrugated sheet, chain-link, hazard stripes,
grating, containers and drums, the railway's rails, sleepers and ballast, and the beast furs,
and adds a sawtooth roof glazing, a roller shutter, dock bumpers, banded chimney paint,
cooling-tower concrete, pipe lagging, crane yellow, slag, scrap, molten metal, yard concrete, a
gauge panel, conveyor belting and cement dust; sewer water, outfall stains, tunnel lining, metro
wall tiles, a train's bodywork and seat cloth, the third rail and a signal lamp; and woodland
and desert camouflage, armour plate, track links, filled barrier baskets, razor wire, ammo
boxes, target rings, tent canvas, army blankets, green lockers, parade-ground concrete, bunker
concrete and rat fur. Stencils are bars, chevrons and rings: nothing carries writing, insignia
or flags. Chain-link and razor wire are cut-outs; fire, glow, molten metal, the signal lamp,
light panels and the radar screen are unlit.

![the works atlas, textured and flat](docs/works_atlas.png)

The `civic` layout (8x16) is for the venues kit's prisons, museums, labs, churches, warehouses,
lobbies and taverns. It keeps the modern and emergency kits' walls, floors, fabrics, fittings and
cell bars, and adds an embroidered altar cloth, organ pipes, dressed nave stone and stained glass;
a framed landscape and a framed abstract painting; specimen jars and clean-room wall panels;
two-tone prison paint, polished prison concrete and a riveted cell door; pallet racking,
cardboard, stretch-wrapped loads and a warehouse floor with a lane line; timber slats; and a
back-bar of bottles, a dartboard, a pub carpet and a polished bar top. The paintings are
landscapes and colour blocks, the dartboard has no numbers, and nothing carries writing.
Chain-link and cell bars are cut-outs.

![the civic atlas, textured and flat](docs/civic_atlas.png)

The `cave` layout (8x16) is for the natural caves kit. It keeps the dungeon and work kit's cave
walls and floors, wet stone, limestone, quartz, basalt, coal, ice, lava and glowing crystal and
fungus, and adds flowstone, dripstone, calcite, shale, cave mud, guano, cave sand, rimstone pools,
cave paintings and chalk marks; lake, pool and waterfall water and magma; green and violet
glowcaps, glow moss and glowworms; amethyst, citrine and geode rind; iron, copper, gold and silver
ore veins; mine timber and dynamite; and olm, cave fish, cricket, spider and crayfish skins.
Lava, magma and everything that glows are unlit.

![the cave atlas, textured and flat](docs/cave_atlas.png)

The `salvage` layout (8x16) is shared by the wasteland and steampunk kits. It keeps rust,
corrugated iron, scrap boards, tyres, sandbags, concrete, rebar, chain-link, dry ground,
cracked earth, drums and crates, and the steam age's brass, copper, smokebox black, boiler
lagging, bolted plate, girders, soot-dark woods, brick, cobbles, slate, clocks and stained
glass, and adds riveted scrap panels, four faded and rusting car paints, flaking rust, barbed
wire (cut out), a bullet-holed plate, a blast door, duct tape, wasteland dust and drifts,
scorched earth, a cracked road, dead grass and wood, glowing radiation and sludge, a radiation
barrel, a skull warning, scrawled signs, rags, a patched tarp and mutant hide; polished brass,
verdigris, a gear, a gauge, boiler and cast iron, a brass grille, a copper coil, a clock dial,
airship envelopes in tan and oxblood, a laminated propeller, button-tufted leather, velvet,
damask, sooty brick and a blueprint; and the glows of a furnace, the aether and a spark gap.
Glows, flames, lamps and steam are unlit.

![the salvage atlas, textured and flat](docs/salvage_atlas.png)

The `heritage` layout (8x16) is shared by the classical and gothic kits. It keeps marbles,
alabaster, terracotta, a painted frieze, sandstone, ashlar, flagstones, roof tiles, gold and
bronze, woods, sailcloth and rope, cloths, candle wax, bone, grasses, moss and leaves, stained
and church glass, crypt walls, cobwebs and iron bars (cut out), slate and shingles, verdigris,
damask, velvet, tapestry, books, wisps and ecto, and adds travertine, a mosaic, a fresco, a
carved inscription in made-up capitals, a pot's figure band, laurel, olive leaves and bark, a
stone pine's crown, arena sand, a galley's painted hull with its eye, porphyry, a grape vine
and a bronze shield; a gravestone, grave soil, wrought iron, a pointed window dark and lit,
ivy, rotted shingles, manor siding, a ghostly glow, a carved lantern gourd and a plain one, an
old portrait of a made-up sitter and cemetery grass. Lit windows, the ghost glow, the lantern
and flames are unlit.

![the heritage atlas, textured and flat](docs/heritage_atlas.png)

The `pennant` layout (8x16) is shared by the age of sail and carnival kits. It keeps hull
paints and planks, decks, sailcloth, tar, rope and nets, brass, copper, iron and gold, woods,
barrels, crates and sacks, sands, water, palm trunks and fronds, grasses, cobbles, brick,
flagstones and slate, paints, shells and starfish, lamps, flames and steam, gold coins,
cloths, striped canvases, neon, mirror, velvet and chrome, and the ship atlas's sea chart. It
adds a strip of gun ports, copper sheathing, patched sails, a black flag with a skull, an
ensign, signal flags, a tavern's anchor sign, pitch, coconut, fort stone, gilded carving,
stern windows and a powder keg; a big top's stripes, gold stars on navy, carousel enamel,
strings of bulbs and a marquee's lights, a ticket sign, popcorn, candy floss, a toffee glaze,
sawdust, painted midway boards, plush, a game booth's sign with a made-up name, ride enamel, a
fortune teller's glow, a painted backdrop, a chequerboard, confetti, bunting (cut out),
harlequin diamonds, a target and candy stripes. Bulbs, the marquee and the crystal ball's glow
are unlit.

![the pennant atlas, textured and flat](docs/pennant_atlas.png)

The `arcade` layout (8x16) is shared by the tower defence and shoot-em-up kits. It keeps
metals, stone, brick, woods and ground, water, lava, snow and ice, lamps, neon, flames and
steam, paints, hazard stripes, tech panels and hull plates, energy colours, thrusters, magic
glows, a tesla arc, copper coil, banners, screens and leaves. It adds a creep path, a build pad
with corner marks, a spawn portal's swirl, a range ring (cut out), a defended crystal, an
upgrade star and runed arcane stone; hero, foe and boss hulls, a cockpit canopy, yellow and
pink shots, a cyan laser, green plasma, a missile's body, an explosion, five power-up badges
(weapon, shield, speed, bomb and life), a score gem, the deep ocean, forest canopy and city
rooftops seen from above, a station deck, a starfield, a nebula, an asteroid and a boss's
eye. Glows, shots, the swirl, the crystal, stars and the eye are unlit.

![the arcade atlas, textured and flat](docs/arcade_atlas.png)

The `leisure` layout (8x16) is shared by the fishing and golf kits. It keeps grass, sand,
mud, pebbles, water, ice and snow, woods, roofs, paints, cloth, metals and plastics, bark and
leaves from the other atlases. It adds eight fish skins (a spotted trout with its pink band, a
bass's dark stripe, a pike's pale beans, a carp's big scales, a mottled catfish, a barred
perch, a patched koi and a sunfish's wavy lines), a hammered spoon, a painted lure, a float,
a green tackle box, a worm, pond and river water, dock boards, a life ring, a bait sign and a
hole in the ice; a striped fairway, a putting green, the rough, raked bunker sand, a tee box,
a dimpled ball, the flag, the cup, a cart's body, a bag, a club head, a grip, a scorecard, a
yardage post, minigolf felt, a bumper rail, a windmill sail and a driving range mat. Fire,
glow and amber lamps are unlit.

The `cockpit` layout (8x20) is for the cockpits. It takes the paints of the city, racing, ship,
mech and railway kits, so a cab's bonnet matches the car outside, and adds dial faces with ticks
and red zones (the needles are parts that move), a compass card, the halves of an artificial
horizon, dashboard trim, burr walnut, seats, belts, gloves, switches, vents, lamp lenses and
screens. Nothing on it is lettered.

![cockpit atlas](docs/cockpit_atlas.png)

![the leisure atlas, textured and flat](docs/leisure_atlas.png)

The `pantry` layout (8x16) is the food kit's. It keeps the apple, toffee apple, pumpkin,
popcorn, mushrooms, bread, cheese, meat and egg shell from other atlases, with porcelain,
kitchen tile, countertops, cast iron, steel, copper, chrome, glass, woods, marble, cloth,
paints and plastics, crates and sacks. It adds produce skins (a freckled pear, dimpled
citrus, a banana, grapes, a seeded strawberry, a melon's rind and flesh, a carrot, a potato,
an onion, a tomato, a cabbage leaf, corn, an eggplant, a chili and broccoli); a crust and
its crumb, sponge, pink and white frosting, chocolate, sprinkles, a lattice pie top, donut
glaze, cookie dough and flaky pastry; a bun, a patty, lettuce, a pizza's top, rice, nori,
salmon, noodles, broth, raw and seared steak, roast skin, egg white and yolk, a pancake,
syrup, a sausage and bacon; coffee, tea, red wine, milk, orange juice, a soda label, green
bottle glass and foam; and a plate's rim, gingham, red enamel, a stove top, an oven window, a
fridge door and a price tag. Fire, glow, steam and amber lamps are unlit.

![the pantry atlas, textured and flat](docs/pantry_atlas.png)

The `garage` layout (8x16) is the vehicles kit's. It keeps metals, chrome, glass, rubber,
tyres, carbon, grips, gauges, leathers, hazard stripes, tread plate, grates, grilles, lamps,
the car paints, plastics, canvas and tarps, rust, planks, logs and corrugated sheet from other
atlases. It adds more car paints with a metal flake (orange, teal, purple, cream, maroon) and
a matte olive; a road tyre's grooves and an off-road tyre's blocks; brushed aluminium, a
heat-blued exhaust, an engine's cooling fins, a bike chain, a drilled brake disc and a chrome
truck grille; pleated vinyl, a number plate, a headlamp and a tail lamp; a trailer's ribbed
aluminium, a reefer's riveted panels, a tanker's polished shell, a deck of planks on steel
rails, conspicuity tape, a mud flap, a dump bed's scraped yellow, a refuse truck's grimy
green, a camper's fibreglass and three invented liveries (a freight line, an ice-cream van
and a food truck). Lamps and glow are unlit.

![the garage atlas, textured and flat](docs/garage_atlas.png)

The `neon` layout (8x16) is for the cyber city kit. It shares the urban and hard-surface
materials and adds neon tubes in six colours, glyph signs, holograms, LED and video adverts,
code walls, glowing lane lines, thrusters and vending machines (all unlit); night windows,
curtain and mirror glass, megablock and glowing composite panels, rain-streaked concrete, wall
tiles, roll shutters, capsule pods, graffiti, menu boards and cable bundles; wet asphalt and
paving, grates, drone pads and taxi paint. Signs use an invented script. Like the town signs,
every glyph and word is drawn large enough to stay crisp on a 64 px tile: glyphs are at least
14 px with 2 px strokes, and words use the 5 x 7 font at full size.

![the neon atlas, textured and flat](docs/neon_atlas.png)

The `modern` layout (8x16) is for modern buildings. Next to the shared materials (concrete,
brick, office glass, steel, chrome, paving, lawn, wood, books, cloth, screens, solar panels…)
it has carpets, carpet tiles, porcelain and slate tiles, terrazzo, laminate, parquet and vinyl;
drywall, four paints, ceiling tiles and LED panels; veneer, flush, glass and lift doors, a lift
call panel, exit and floor signs and a lobby name wall (in made-up words); four upholstery
fabrics, linen, a duvet, a monitor, a TV, a whiteboard, a cork board and two pictures; white
goods, a worktop, kitchen and bathroom tiles, a mirror, porcelain and mailboxes; and render,
cladding panels and spandrel glass. Light panels, signs and screens are unlit.

![the modern atlas, textured and flat](docs/modern_atlas.png)

The `mega` layout (8x16) is for the insides of cyber megablocks. It has the modern atlas's
floors, walls, doors, fabrics and fittings, the cyber neons and street surfaces, and twelve
materials of its own: server racks, hydroponic trays and grow lights, clinic tiles and medical
screens, hab doors and panels, escalator treads, landing pad markings, zone signs (in made-up
words), soil and a mural. Neons, screens, signs and grow lights are unlit.

![the mega atlas, textured and flat](docs/megablock_atlas.png)

The `tomb` layout (8x16) is for pyramids and tombs. It shares the dungeon's stone, metals,
treasure, trap and desert materials and adds twenty-two of its own: limestone (smooth and in
courses), red and dark granite, alabaster, basalt, bedrock, the grooved floor of a slope,
walls of made-up pictograms and painted figures, a starry ceiling, ochre plaster, mud brick,
lotus columns, a painted coffin, faience, gold leaf, lapis, stamped seal plaster, a false door,
a frieze and linen wrappings.

![the tomb atlas, textured and flat](docs/tomb_atlas.png)

The `folk` layout (8x26) is for characters, items and creatures: six skin tones (plus green and grey),
nine hair colours, six faces (realistic, stylized and chibi, each calm and expressive) and ten more for
children and elders, cloth in nineteen colours, stripes, spots, flowers and checks, hero suits in eleven
colours with eight emblems, four prints for children's shirts, denim, plaid, pinstripe, camo, knit, linen, hi-vis, tech suits, leathers and
fur, chainmail and plate, blades and glowing blades, gems, magic, potions, books, food, coins,
crests and badges; and for creatures fur in six colours, hide, scales, chitin, slime, wing
membrane, horn, claws, mouths, eyes, ectoplasm, feathers, rock, moss and ice. The faces are cut-out decals (alpha-masked) laid over the skin, so one face
tile works on every skin tone; magic, fire, glowing blades, visors, glowing eyes and ectoplasm are unlit.

![the folk atlas, textured and flat](docs/folk_atlas.png)

**Flat style.** `--style flat` (or `texgen.atlas_image(..., style="flat")`) gives the same atlas
with plain colours: one colour per material tile, and two to four colours for the tiles that
carry a design (signs, windows, shopfronts, billboards), so the text and symbols stay readable.
The models are unchanged, so you can swap atlases at run time.

**Clay style.** `--style clay` makes every tile a light grey that keeps a faint relief of its
detail (panel seams, bricks, bolts), like an untextured sculpt. It is meant for blocking out
levels and for judging shapes; the file is `atlas_<layout>_clay.png`.

**Grid.** The kits use the same square grid as the maps, seen top-down or as a diamond in
isometric views. Road tiles are 8 m (two map cells), and building footprints are whole multiples
of 4 m, so everything snaps together.

### Roads

![the roads kit](docs/roads.png)

- **Tiles** (`road`): straight, crosswalk, corner, tee, cross, end, plaza and parking, each 8 x 8 m
  and centred on the origin. A 5.5 m carriageway runs between 1.25 m sidewalks with 0.15 m kerbs
  and rounded kerb corners. `meta["connects"]` lists the open sides as letters of `nesw` (north is
  -z) for the unrotated tile: straight is `ns`, corner `se`, tee `esw`, cross `nesw`. Rotate a tile
  about y in 90 degree steps to get the other directions. Asphalt and paving UVs are anchored to
  the world grid, so neighbouring tiles continue the texture, and centre dashes line up across tile
  edges. Markings are thin decals 12 mm above the road. Traffic drives on the right.
- **Signs** (`sign`): stop, yield, speed, no entry, warning, info, parking, crossing, no parking,
  a street name plate and a direction board. Each plate's outline matches the painted design
  (octagon, triangle, circle…), and the back is plain metal.
- **Lights**: traffic lights (pole, overhead, pedestrian) whose lamps are separate parts listed in
  `meta["lamp_parts"]` (red, amber, green, top to bottom) so the game can switch them; street
  lights (modern, double, classic).
- **Barriers**: guardrail (straight, end), bollards, speed bumps and tables, cones, barrels and
  A-frame signs.

### City

![the city kit](docs/city.png)

- **Buildings** (`building`): shop (8 x 8 m), corner shop (12 x 12), apartment (12 x 12),
  office and tower (16 x 16). They face +z with the entrance on that side; the seed picks the
  number of floors, the materials, the shop sign and the rooftop clutter. `meta` holds
  `footprint`, `footprint_tiles` (4 m cells), `floors`, `floor_height`, `height` and `entrance`.
- **Vehicles** (`car`): sedan, hatchback, taxi, van, pickup, bus and box truck. Each wheel is its
  own part (`meta["wheels"]`) under the `body`, and the clips are `idle` and `drive` (the wheels
  turn, as a four-frame loop).
- **Street furniture**: benches, bins (litter, wheelie, recycling, dumpster), hydrants, bus stops,
  kiosks, planters and trees in boxes, billboards, mailboxes, parking meters, vending machines,
  phone booths, bike racks, news boxes, fountains, and rooftop items (AC units, vents, water
  tanks, stair huts, antennas, dishes). Their `meta` has `footprint_radius` and `blocks_movement`.

Shop and billboard names are made up by the generator, so the kit carries no real brands.

### Construction

![a building site beside a road, textured and flat](docs/construction_site.png)

Everything for a building site. It uses the urban atlas, so a site sits on the same texture as
the streets around it.

- **Machines** (`machine`): excavator, mini excavator, bulldozer, wheel loader, backhoe loader,
  dump truck, mixer truck, forklift, telehandler, roller, skid steer and mobile crane. Their
  working parts are on joints in `meta["joints"]`: the excavator's `house` slews, and its
  `boom`, `stick` and `bucket` dig; the dozer has a `blade` and a `ripper`; loaders have
  `arms` and a `bucket`; the tipper has a `bed`; the mixer has a spinning `drum`; the forklift
  has a tilting `mast` and a sliding `carriage`; the telehandler and crane have telescoping
  booms. Wheels (and the sprockets and rollers on tracked machines) are parts listed in
  `meta["wheels"]`. Clips: `idle`, `work` (every joint through its range) and `drive`.
- **Tower crane** (`tower_crane`): hammerhead or luffing, with `height` and `jib` parameters.
  The `slew` turns, the `trolley` runs along the jib, and the `hook` goes up and down.
- **Scaffolding** (`scaffold`): tube-and-board scaffolding on the 2 m grid, in `bays` x `lifts`
  (plain, netted, sheeted, or a stair tower), with `end_a` and `end_b` sockets.
- **Buildings going up** (`frame`): concrete (slabs, columns, props, formwork and starter bars
  at the top), steel (primed I beams, deck, bracing) or timber (stud walls, sheathing, joists
  and roof trusses), on a 4 m column grid with `floors`, `width` and `depth` parameters.
- **Cabins** (`cabin`): a site office, a stacked office with an outside stair, a portable
  toilet, 20 ft and 40 ft shipping containers, and a container office.
- **Fences and barriers:** chain-link, temporary mesh panels on rubber feet, painted hoardings
  (with made-up builders' names), pedestrian barriers, and a chain-link gate whose leaves swing
  open. Fences have `end_a` and `end_b` sockets, so runs snap together. Barriers include jersey
  barriers, water-filled barriers, plastic fences, trench plates and sign boards.
- **Materials** (`stack`, `pile`): pallets of bricks, blocks, bags or kerbs, lumber, plywood,
  concrete pipes, steel beams, rebar, scaffold tubes, empty pallets and cable drums; and lumpy
  piles of dirt, gravel, sand, rubble, topsoil or mud (`size` parameter).
- **Ground tiles** (`ground`): 8 x 8 m tiles that line up with the road tiles: a dirt lot,
  mud, a gravel pad, an excavation pit with mesh barriers, a foundation slab with starter bars,
  and a shored trench with a pipe being laid.
- **Site props** (`site_prop`): wheelbarrow, cement mixer (its drum turns), generator,
  lighting tower, compressor, skip, sign board, ladder, gang box, IBC tank, temporary traffic
  lights and a hard hat.

![the construction kit](docs/construction.png)

The scene above is a prefab, built with `asm.scene` and `asm.place` (see `site_scene` in
`tools/make_docs.py`):

```python
from procibattle import assembly as asm, registry

site = asm.scene("site", "urban")
asm.place(site, registry.build("construction/ground", "excavation"), (0, 0, 0), name="pit")
asm.place(site, registry.build("construction/machine", "excavator"), (0, 0, 5), turn=3.4, name="digger")
asm.place(site, registry.build("construction/tower_crane", "hammerhead", height=22, jib=22), (5, 0, -9),
          name="crane")
```

### Suburbs and small towns

![a suburban street, textured and flat](docs/suburb_street.png)

Four kits, three eras. Buildings stand on y = 0 centred on x with their front door facing +z,
on the 2 m grid. Their `meta` has `footprint` [w, d], `height` and `entrance` (the foot of the
front door). The seed picks wall and roof materials, shutters, porches, chimneys and awnings.
Fences, walls and boardwalks run along +x from x = 0 with `end_a` and `end_b` sockets and a
`length` parameter, so runs chain together. Ground tiles are 8 x 8 m like the road tiles, with
their top surface at y = 0.05. The pieces they share (tiled walls; gable, hip, gambrel, shed
and flat roofs; windows, doors, porches, false fronts, timber framing, spoked wheels) are in
`kits.houses`, ready for more kits.

- **`suburbs`** (urban atlas): ranch, two-storey, cape (with dormers), split-level, bungalow,
  farmhouse, townhouse (`party_a` / `party_b` sockets for a terrace) and modern houses;
  single, double and workshop garages and a carport; garden, barn, metal and play sheds and a
  greenhouse; picket, privacy, hedge, low wall and post-and-rail fences and a picket gate that
  swings open; yard props (mailbox, inground and above-ground pools, a playset whose swings
  swing, trampoline, barbecue, patio set, doghouse, basketball hoop, garden bed, birdbath,
  lawn mower); and lot tiles (lawn, driveway, front walk, garden, patio, corner).
- **`town`**, a modern rural small town (urban atlas): diner, motel, grocery, hardware store,
  feed store, town hall (portico and clock cupola), fire station (hose tower), post office,
  church (steeple and clock) and gas station; a barn, silo, grain bin, grain elevator, water
  tower and a windpump whose rotor turns; a tractor and hay wagon (`drive` clip); farm props
  (round and square bales, a stack, trough, fuel tank, a pump jack that nods, picnic table,
  scarecrow, mailbox, feed bunk); barbed-wire and board fences and a cattle gate; and field
  tiles (crops, wheat, plowed, pasture, farmyard).
- **`western`**, an old west frontier town (rustic atlas): false-front stores on boardwalks
  (saloon and hotel with balconies, general store, barber, assayer), a bank, sheriff's office,
  livery with a corral, church, log cabin and adobe; covered wagon, buckboard, stagecoach and
  mine cart (`drive` clip); props (water tower, hitching post, trough, barrels, crates, wanted
  board, well, outhouse, mine entrance, street lamp, bench, woodpile, a 4 m length of mine
  rails); split-rail, picket and corral fences and a corral gate; boardwalk sections (plain,
  roofed, with steps, with a rail); and street tiles (dirt, ruts, a crossing, sand).
- **`medieval`**, a medieval village and market town (rustic atlas): a half-timbered cottage,
  longhouse, jettied townhouse, tavern, smithy with an open forge, chapel, barn, market hall,
  watch tower, and a windmill and watermill whose sails and wheel turn (`spin` clip); town wall
  pieces (straight, square and round towers, and a gatehouse whose portcullis rises in `open`);
  cart, hay cart, handcart and covered wagon (`drive` clip); a ballista, and a catapult and
  ram (`fire` clip); props (well, market stall, barrels, crates, woodpile, haystack, stocks, hanging trade
  sign, trough, signpost, brazier, beehives, banner); wattle, dry-stone and palisade fences and a
  hurdle gate; and ground tiles (cobbles, a path, grass, mud, a market square).

![the old west main street, textured and flat](docs/western_street.png)

![a medieval village square inside its wall, textured and flat](docs/medieval_village.png)

**Signs.** Name boards come from fixed word lists in `signs`: `TOWN_SIGNS` (DINER, MOTEL,
GROCERY, HARDWARE, FEED+SEED, TOWN HALL, FIRE DEPT, POST) and `WESTERN_SIGNS` (SALOON, HOTEL,
BANK, SHERIFF, GEN STORE, LIVERY, BARBER, ASSAYER). Each tile holds four of them, one per row,
so the words stay legible down to 64 px tiles; `signs.sign_slot(word, words, "town_sign")`
gives the tile (`town_sign` or `town_sign_2`) and its row. Medieval signs are pictures
(`MEDIEVAL_SIGNS`: tankard, anvil, loaf, key, boot, fish, horseshoe, sword);
`signs.medieval_cell(name)` gives one, and `kits.medieval.hanging_sign` hangs it on a bracket.

![the suburbs kit](docs/suburbs.png)
![the town kit](docs/town.png)
![the western kit](docs/western.png)
![the medieval kit](docs/medieval.png)

The scenes are prefabs too (`suburb_scene`, `western_scene` and `medieval_scene` in
`tools/make_docs.py`). Runs snap together on their sockets:

```python
from procibattle import assembly as asm, registry

fence = registry.build("western/fence", "corral", length=9.0)
gate = registry.build("western/fence", "corral_gate")
asm.attach(fence, "end_b", gate, "end_a", prefix="gate/")       # the gate hangs on the end post
wall = registry.build("medieval/town_wall", "straight", length=12.0)
asm.attach(wall, "end_b", registry.build("medieval/town_wall", "round_tower"), "end_a", prefix="tower/")
```

### Forest, desert and scatter

![scattered patches: woodland, an autumn clearing, a winter pine forest, cactus flats, an oasis and a canyon](docs/wilds_patches.png)

Two kits for the land between the towns, on the shared `wilds` atlas:

- **`forest`**: oak, birch, maple, willow, blossom, sapling, pine, spruce, redwood and dead
  trees; round, berry, fern, flowering, juniper and bramble bushes; grass, wildflowers,
  mushrooms, toadstools, reeds and lily pads; boulders, mossy rocks, clusters, slabs, outcrops,
  pebbles and a standing stone; fallen and hollow logs, stumps, branches, leaf piles and a log
  pile; a campfire (`burn` clip), tent, lean-to, log seats, chopping block, firewood store, deer
  stand, trail sign, log bridge and stepping stones; a pond, a marsh and a stream; and ground
  tiles (leaf litter, needles, moss, grass, a trail, snow).
- **`desert`**: saguaro, barrel, prickly pear, cholla and organ-pipe cacti (odd seeds mostly in
  flower); agave, yucca, Joshua tree, sagebrush, tumbleweed (`roll` clip), dry grass, ocotillo
  and wildflowers; date and fan palms, acacia, mesquite and a dead tree; sandstone and red
  boulders, a hoodoo, a natural arch, a 20 m butte, rock piles and slabs; mound, ridge and
  crescent dunes; ruins (a column, a broken column, a wall, a gate, an obelisk, steps, a well);
  a nomad tent, campfire, pots, a rug, a cattle skull, a ribcage, a wagon wreck and a signpost;
  an oasis pool and a spring; and ground tiles (sand, dunes, cracked earth, red sand, rocky,
  a salt flat).

Trees, bushes and forest rocks take `season`: `summer`, `autumn`, `winter` or `spring`.
Broadleaves turn and then drop their leaves, conifers, junipers and rocks carry snow in winter,
and the blossom tree flowers in spring. Trees, bushes, palms and yuccas hang their foliage on a
`crown` part that rocks in the `sway` clip, and every tree has a box collider round its trunk
(`meta["trunk_radius"]`), so units walk under the canopy. Models report `height` and
`footprint` (a radius) in their meta.

![the forest kit through the seasons](docs/forest_seasons.png)

![the forest kit](docs/forest.png)
![the desert kit](docs/desert.png)

**Scatter.** `procibattle.scatter` fills a stretch of ground with assets from any kit. A
scatter is a list of layers placed big things first. Each layer spreads one asset with
Poisson-disc sampling (natural, never gridded), keeps a `radius` clear of what earlier layers
placed (a trunk, not the whole canopy, so bushes still grow under trees), and can `cluster` into
clumps and glades: below 0 it gathers in the glades instead, so grass grows where the trees are
not. Each variant is built from a small pool of `seeds`, so a scene stays cheap to instance.
`keep_out` circles and `paths` (polylines with a width) stay clear.

```python
from procibattle import scatter

layers = [scatter.Layer("forest/tree", {"oak": 3, "birch": 1}, spacing=6, radius=0.8, cluster=0.5,
                        params={"season": "autumn"}),
          scatter.Layer("forest/bush", spacing=3, density=0.5, radius=0.6),
          scatter.Layer("forest/plant", {"grass": 4, "mushrooms": 1}, spacing=1.5, cluster=-0.6)]
items = scatter.plan(layers, size=32, seed=7)            # [{"asset", "variant", "seed", "pos", "turn"}, ...]
scene = scatter.scatter(layers, size=32, seed=7, ground=("forest/ground", "forest_floor"),
                        paths=[([(0, -16), (0, 16)], 3.0)])
```

`plan` returns only where things go, for an engine that instances its own copies. `scatter`
builds the prefab on 8 m ground tiles; its `meta["instances"]` lists every item, and the trees'
colliders and sway joints come along with them. Ready-made patches are assets too:
`forest/patch` (woodland, pine forest, birch grove, redwoods, a clearing with a camp beside a
trail, a swamp with ponds) and `desert/patch` (dunes, cactus flats, an oasis, a canyon under a
butte, scrub, a salt flat), with `size`, `density` and, for the forest, `season`:

```sh
python -m procibattle kit --kits forest --assets patch --variants clearing --param size=48 \
    --param season=autumn --formats glb,vox --vpm 16
```

![a swamp and a dune field in the flat style](docs/wilds_flat.png)

### Models from other programs

`convert` makes a program of a `.glb`, `.gltf`, `.fbx` or `.obj`: Python that builds the model, to read, change and use
like the kits' own.

```sh
python -m procibattle convert chair.glb --height 0.9     # writes chair.py, and says how near it came
python chair.py out.glb                                  # builds it, as a .glb again (or shows it, with Andopy)
```

```
stranger.py: 18 parts, 1740 triangles
  found: box 10, ball 10, cylinder 3, flat 2, lathe 2; 1126 triangles are in points of their own
  size: 0.411 x 2 x 0.463 m (across, up, along)
  nearness: within 0.0036% of its size everywhere, 0.00023% on average
  clips: idle, walk, run, attack, hit, die
```

- **Shapes.** Boxes, cylinders, lathes, balls and prisms (`shapefit`) are written as calls with their sizes, places and
  colours; the same thing many times over becomes a loop. What is none of these stays as points, packed into a text.
- **Parts, skins and clips.** Nodes that move are parts with joints; soft skins keep two bones a point; clips are keyframes
  in degrees. Common names ("Rig|Walking") become the kits' own (`walk`).
- **Colours and pictures.** A picture that is only a palette becomes colours. Others are cut to the piece that's used and
  packed, at 256 pixels a side at most (`--detail`); `--colours` does without them.
- **FBX** files are read by `fbxin`, in plain Python: FBX 7.0 (2010) and later, binary or text, whichever way is up and
  whatever they're measured in, with the pictures inside them, skins and clips. Older ones, and lines and curves
  (surfaces only), aren't: open them in Blender, and export a `.glb`.
- **Not kept:** face morphs, clips that change a part's size, glow pictures, see-through blending, and compressed (Draco,
  meshopt) files: export those as a plain `.glb` first. The report notes what was left out.

`made` is what such a file is written with, and good for writing one by hand: its docstring has an example.
`made.register("chair.py")` puts it in the registry as `mine/chair`.

### Models worked by hand

`clay` is the engine of a sculpting tool (Andopy's hub has one, for a headset). Every stroke is a step, and the steps are
the model: `Piece.text()` writes them out as a program, a function for each part, with a line for each stroke.

```python
from procibattle.clay import Piece, rebuild, strip

p = Piece("mug", {"red": ("paint", (0.7, 0.1, 0.1)), "steel": ("metal", (0.6, 0.6, 0.65))}, grid=0.004)
b = p.part("body")
b.can((0, 0.05, 0), (0.04, 0.045, 0.10), "red")
b.can((0, 0.06, 0), (0.034, 0.039, 0.10), how="cut")
b.stroke([(0.04, 0.08, 0), (0.07, 0.07, 0), (0.04, 0.03, 0)], 0.007, "steel", melt=0.01)
open("mug.py", "w").write(p.text())     # python mug.py shows it; made.register("mug.py") makes it mine/mug
```

- **Steps.** Balls, boxes, cans and strokes that are added (and melt together), cut, painted or laid beside as hard shapes;
  smoothing and pulling; blocks of cubes; meshes from the kits (`clay.kit("city/bench")`) or a `.glb` by way of `convert`.
- **Clay to cubes and back.** `part.to_blocks()` and `part.to_clay()` turn either into the other, meshes too.
- **Live.** `part.do`, `undo` and `redo` touch only the chunks round a stroke; `part.dirty` says which are to be drawn anew,
  and `part.chunk` makes their triangles.
- **Fewer steps.** `p.tidy()` leaves out the strokes that no longer show, and joins cubes into larger boxes.
- **To others.** `strip(p, "Robin", key)` gives the names of the steps and their numbers, to send as JSON. `rebuild` checks
  each of them and builds the piece from its own code: nothing that was sent is ever run. With a key of the maker's own
  (`signing.new_key()`, Ed25519) `signed(d)` tells whose it is, and refuses one that was changed after.

### Buildings from parts

![a brick house with a porch and a round tower, and the same house from inside](docs/joinery.png)

`joinery` builds what stands still, the way `clay` does what's worked by hand: every part is a step, and
`Building.text()` writes the steps out as a program, a line for each.

```python
from procibattle.joinery import Building

b = Building("cottage", {"brick": ("brick", (0.62, 0.30, 0.22)), "oak": ("boards", (0.42, 0.26, 0.14)),
                         "slate": ("shingles", (0.27, 0.30, 0.36)), "glass": ("glass", (0.4, 0.5, 0.6))})
b.floor((0, 0, 0), (6, 0.2, 5), "oak")
b.walls([(-2.9, -2.4), (2.9, -2.4), (2.9, 2.4), (-2.9, 2.4)], 2.6, 0.2, "brick", base=0.2)
b.door((1, 0.2, 2.4), (0.9, 2.05, 0.2), "oak")                                # it makes its own hole
b.window((-1.2, 1.1, 2.4), (1.2, 1.1, 0.2), "glass", "oak", kind="arched")
b.roof((0, 2.8, 0), (6, 1.8, 5), "slate", "brick", kind="gable", over=0.3)
b.can((2, 0, -1.5), (0.7, 6, 0.7), "brick")
b.can((2, 3, -1.5), (0.4, 4, 0.4), how="cut")                                 # the chimney's flue
open("cottage.py", "w").write(b.text())
```

- **Parts.** Floors, walls, columns and rails; doors (plain, panelled, glazed, double, or just an opening or an arch), windows
  (plain, arched, round) and roofs (flat, shed, gable, hip, arched, dome, cone).
- **Ships and bases.** `b.chamber`, `b.corridor`, `b.airlock`, `b.hatch`, `b.crawlway`, `b.shaft` and `b.lift` are hollow and
  hold air (`hullparts`): they open into each other where they meet, and are shut everywhere else. `b.hangar` is a big
  door for ships (`kind="shielded"`: a field keeps the air in while it's open) and `b.porthole` a window, `"round"`,
  `"wide"` or a whole `"wall"` of glass. `b.bulkhead` and `b.plating` are walls for inside and outside, and there's a `helm`, `console`, `screen`, `seat`, `sleeper`, `bunk` and
  `locker` to put in. All of them go together with the rest: a house can stand in a hull.
- **Primitives.** Box, wedge, pyramid, can, ball, dome, torus, tube, prism, stairs, and a slab of any outline. `break_up(i)`
  turns a part into the primitives it's made of. `kit("city/bench", at)` stands any of the kits' models in it.
- **Cutting and joining.** `how=` is `"add"`, `"cut"`, `"join"` or `"common"`. `csg` works with the exact flat sides, so
  what's cut keeps its sharp edges and closes without gaps.
- **What comes out.** `b.solid()` to draw, `b.solids()` for what can't be walked through (convex pieces), `b.things()` with the
  doors' hinges, and `b.made()` for the registry, a `.glb` or a game.
- **Free forms.** `b.shape(name, points, triangles)` keeps a mesh, `b.mesh(name, at)` stands it there, and
  `b.prop(label)` says that what has that label isn't fixed.
- **To others.** `strip`, `signed` and `rebuild`, as with `clay`: names and numbers, and never code.

**From other programs.** `housein` takes a building made elsewhere (`.glb`, `.gltf`, `.fbx` or `.obj`) apart into the same steps:

```python
from procibattle import housein

pack = housein.read("villa.glb")                 # python -m procibattle housein villa.glb -o villa/
print(pack)                                      # how big it is, what it's made of, and what couldn't be told
pack.shell                                       # a Building: its walls, floors, roof and doors
for p in pack.props:                             # what's named or stands apart: each a Building of its own
    print(p.name, p.at, p.turn, "inside" if p.inside else "outside", p.loose)
pack.whole()                                     # all of it, with everything where it stood
```

Flat-sided walls, floors and panels become walls, floors and slabs, with doorways and windows cut in them; round things become
cylinders, balls, domes and the like; what's none of those stays a mesh. An object called a door gets a hinge. Units and which
way is up are worked out from how high its doors or its rooms are, or can be given (`unit=`, `up=`, `height=`). A building that's
one mesh is one building.

### Coast and underwater

![scattered patches: a reef, a kelp forest, a beach, a rocky shore and a wreck site](docs/coast_patches.png)

The `coast` kit covers the sea floor and the shore, on its own `coast` atlas (the shared tiles
plus 49 sea ones: six corals, sponge, anemone, kelp, seagrass and red weed, the seabed, wet
sand, shingle, barnacles, driftwood, shells, pearls, five kinds of fish scales, fins and eyes,
shark, ray, whale, dolphin, turtle, seal, octopus and eel skins, two jellies, one of them
glowing, and beach paint and cloth):

- **`fish`**: reef fish (in four colours), clownfish, angelfish, tuna, cod, salmon, bream, a
  spiny pufferfish, a swordfish and a flatfish lying on the bottom with both eyes on top. Every
  fish has a pale belly and a tail on its own part that beats in `swim`.
- **`creature`**: a shark, dolphin, whale (14 m) and seal with flippers and a tail or flukes
  (`swim`); a sea turtle paddling four flippers; a ray beating its wings; a six-segment eel that
  ripples along its length; a jellyfish whose bell pulses (`pulse`; odd seeds glow); an octopus
  curling eight arms (`crawl`); a crab and a lobster working their legs and claws (`scuttle`);
  and a starfish.
- **`coral`**: branching, staghorn, brain, table, fan, tube and soft corals in five colours,
  every fifth seed bleached white.
- **`seaweed`**: kelp (3 to 6 m, or `height`) with blades on gas floats, seagrass, red weed and
  sea lettuce, all swaying in `sway`.
- **`seabed`**: rocks and barnacle-crusted rocks, anemones, barrel sponges, urchins, a giant
  clam whose lid opens on a pearl (`open`), a scatter of shells and a pearl bed.
- **`wreck`**: a keeled-over hull of ribs and torn planking, a bow standing out of the sand, a
  fallen mast with its sail, an anchor and chain, a cannon and its shot, a treasure chest
  (`open`), amphorae and a heap of barrels.
- **`beach`**: a parasol, a deck chair, a towel, a sandcastle with a moat, driftwood, a rock
  pool, a bobbing buoy (`bob`), a lifebuoy on its post, a palm (`sway`), a rowing boat hauled up
  and a drying net.
- **`structure`**: a pier (deck at 2 m), a jetty (0.8 m) and a breakwater, which run along +x
  for `length` metres with `end_a` / `end_b` sockets at deck height; a striped lighthouse and a
  harbour light whose lamps turn in `beam` (with a `light` socket); a beach hut; and a lifeguard
  tower.
- **`ground`** tiles (seabed, reef, kelp bed, beach, wet sand, shingle, rock shelf) and
  **`patch`**es (reef, kelp forest, beach, rocky shore, and a wreck site round a sunken hull),
  with `size` and `density` like the forest and desert ones.

Swimmers face +z with their bellies on y = 0, like everything else in the kits, so lift them to
the depth you want; `meta["swim_speed"]` gives fish a cruising speed in metres a second.

```sh
python -m procibattle kit --kits coast --assets patch --variants reef --param size=48 --formats glb
```

![fish and sea creatures](docs/coast_sea.png)
![corals, weed and the seabed](docs/coast_reef.png)
![wrecks, the beach and the shore](docs/coast_shore.png)

### Snow, ice and the Norse

![a snowy forest, a frozen lake, a glacier, a Norse village, a farmstead and a harbour on a frozen fjord](docs/frost_patches.png)

The `frost` kit is the far north, on the `frost` atlas:

- **`tree`**: a snowy pine and spruce whose tiers carry snow, a frosted birch, a dead snag and
  a wind-stunted krummholz; crowns rock in `sway`, and `height` sets the size.
- **`ice`**: an iceberg, a cluster of ice spikes, an ice arch, a frozen waterfall, an ice
  boulder and a field of seracs.
- **`snow`**: drifts and mounds, a snowman, a snow-block wall that runs along +x for `length`
  metres with `end_a` / `end_b` sockets, a snow fort and a snow angel.
- **`camp`**: an igloo (with a `door` socket), a hide tent, a sled, a ski rack, an ice-fishing
  hole whose rod twitches in `fish`, a campfire that flickers in `burn` (with a `light`
  socket), a cairn, a supply cache and a signpost.
- **`animal`**: a polar bear, snow wolf, reindeer, arctic fox, snow hare, musk ox and snow owl,
  on the beast rigs of the `folk` atlas with `idle`, `walk`, `run`, `attack`, `hit` and `die`,
  their calls in `meta["voice"]` and their speeds in `meta["walk_speed"]` and `run_speed`.
- **`ground`** tiles (snow, packed snow, drift, ice, frozen lake, tundra, snowy rock,
  permafrost) and **`patch`**es (tundra, snowy forest, glacier, frozen lake with a snowy shore,
  ice field).

The `norse` kit builds a settlement on the same atlas, its fronts facing +z:

- **`building`**: a longhouse with bowed walls and a sod roof, a great hall with a thatched
  roof, carved gable heads and a porch, a pit hut, a storehouse on stilts, an open smithy with
  its forge (a `light` socket), a boathouse and a watchtower (a `lookout` socket). `snow`
  (0 to 1) lays a blanket of snow down from the ridge; doors have `door` sockets.
- **`wall`**: a palisade of sharpened stakes with a walkway and a wattle fence, which run along
  +x for `length` metres with `end_a` / `end_b` sockets, and a gate between log towers whose
  leaves swing in `open`.
- **`prop`**: a runestone, a carved post, a fire pit (`burn`), a fish-drying rack, weapon and
  shield racks (round shields painted in wedges), barrels, a loom, an anvil, a cauldron, a high
  seat, a long table, a bench, a banner that stirs in `wave`, and a well.
- **`boat`**: a longship drawn up on log rollers with its shields along the side and its sail
  furled, and a rowing boat on the shore.
- **`patch`**es on the frost ground: a village inside a ring palisade with a gate, a great
  hall, longhouses, a fire pit and a well, and trees outside the wall; a farmstead; and a
  harbour on a frozen fjord.

```sh
python -m procibattle kit --kits norse --assets patch --variants village --param size=64 --formats glb
```

![snowy trees, ice, snow and an Arctic camp](docs/frost.png)
![Arctic animals](docs/frost_animals.png)
![the Norse kit: boats, buildings, props and walls](docs/norse.png)

### Railways

![a station, an engine yard, a junction and a country line with a level crossing](docs/railway_patches.png)

The `railway` kit is standard gauge (1.435 m) on the `railway` atlas. (For lines and trains that
run, see [Railways that run](#railways-that-run).) Track runs along +z from
`end_a` at the origin to `end_b`, with its rail tops at y 0.45 (`RAIL_TOP`); every piece keeps
its centre line in `meta["path"]` (points of x, z and heading) so trains can follow it, and its
`length`, `gauge` and `rail_top`.

- **`track`**: a straight (`length`), a curve (`radius`, `angle` in degrees, `hand` left or
  right), a switch whose blades move in `throw` with a third end `end_c` on the diverging road,
  a diamond crossing, a buffer stop, a level crossing whose booms come down in `close` (with
  `road_a` / `road_b` sockets), a girder bridge and a brick viaduct that stand on a valley floor
  `meta["below"]` metres down, and a tunnel portal set into a hill. `gauge` and `concrete`
  sleepers apply to all of them. `bare` leaves out the track itself, to go with one of your
  own (and makes the portal a hole to run through), and `height` sets a viaduct's piers.
- **`loco`**: a steam tank engine, a steam express (with its `tender`), a diesel shunter, a
  mainline diesel, an electric with a pantograph that rises, and a handcar with a rocking lever.
  Steam engines have a `smoke` socket and engines a `light` socket; `livery` picks the paint.
- **`car`**: a coach, a modern carriage, a boxcar whose door slides open in `open`, an open
  wagon, a flatcar with containers, a log car, a tanker, a hopper and a brake van. `load` (0 to
  1) sets how full the wagons are.
- Vehicles stand with their wheels on y 0 (lift them by `RAIL_TOP` onto the track), face +z and
  have `front` and `rear` coupling sockets at buffer height, so `assembly.attach` couples them.
  Wheelsets are `axle_k` parts that spin in `roll`; `meta` gives `length`, `axles`,
  `wheel_radii` and `top_speed`.
- **`train`**: whole trains coupled up, nose at the origin and the rest trailing back along -z:
  a local, an express, a freight ending in a brake van, a shunting engine with wagons, an
  intercity and an electric. `cars` sets how many vehicles follow the engine; `meta["consist"]`
  lists them.
- **`station`**: a platform beside the track (its edge 1.55 m from the centre line, 1.2 m high;
  `length` and `width`), a canopy, a station house, a signal box, a water tower, a footbridge
  over two tracks and a two-road engine shed.
- **`prop`**: a semaphore signal that clears, a colour light signal, a crossbuck, a speed board,
  a milepost, a luggage cart, a bench, a lamp post, a platform clock, a name board, a water
  crane that swings, a coal pile, sleeper and rail stacks, a telegraph pole, a lineside fence
  (`length`) and a buffer lamp.
- **`ground`** tiles (ballast, cinders, platform, gravel, verge) and **`patch`**es: a station on
  a double track between two platforms with a train in, an engine yard, a junction where a
  branch leaves through a switch, and a country line with a level crossing.

`railway.chain(pieces, at, heading)` lays track end to end and gives back each piece's place and
where the line ends; `railway.lay(scene, pieces, ...)` puts them into a scene.

```python
from procibattle import registry, assembly as asm
from procibattle.kits import railway

sc = asm.scene("loop", "railway")
end, heading = railway.lay(sc, [("straight", {"length": 24.0}), ("curve", {"radius": 30.0, "angle": 90.0})])
asm.place(sc, registry.build("railway/train", "express", 3, cars=4), (0.0, railway.RAIL_TOP, 20.0))
```

```sh
python -m procibattle kit --kits railway --assets patch --variants station --param size=64 --formats glb
```

![track pieces](docs/railway_track.png)
![locomotives, carriages and wagons](docs/railway_stock.png)
![station buildings and lineside props](docs/railway_lineside.png)
![six trains](docs/railway_trains.png)

### Jungle and swamp

![rainforest, clearing, river, temple and bamboo grove; bayou, mangrove, bog, boardwalk and haunted hollow](docs/jungle_patches.png)

The `jungle` and `swamp` kits share the `jungle` atlas; their animals are beast rigs on `folk`.
Trees and plants rock their leaves in `sway` (a `crown` part) and trees give their
`trunk_radius`; ruins and buildings have box colliders.

- **`jungle/tree`**: a buttressed kapok, a strangler fig, a canopy tree, a banana, a tree fern,
  a bamboo clump, a palm and a cycad, all hung with lianas. `height` sets the height.
- **`jungle/plant`**: monstera, elephant ear, heliconia, bromeliad, orchid, pitcher plant,
  rafflesia, fern, ground cover and a giant water lily.
- **`jungle/ruin`**: a stepped shrine (`summit` and `stairs` sockets, `meta["top"]`, walkable),
  a great carved head, a stele, an idol, an archway, a wall (`length`, `end_a` / `end_b`),
  stairs, an altar, a pillar and a fallen pillar. Moss covers their upward faces in patches and
  vines hang down their sides.
- **`jungle/camp`**: a tent, a hammock that swings in `swing` (with a `seat`), a rope bridge
  (`length`, `end_a` / `end_b` at `deck` height, `meta["sag"]`), a dugout canoe, a hut on stilts
  (`door` socket at `meta["floor"]`), a campfire that burns in `burn` (with a `light` socket), a
  supply cache, a log drum and a lookout tower.
- **`jungle/animal`**: a jaguar, a tapir, a capybara, a monkey, an anteater, a parrot and a
  toucan. **`jungle/critter`**: two snakes that `slither`, two frogs that `hop` (the poison frog
  is `venomous`), a butterfly and a dragonfly that `flap` (`flies`), and a river turtle.
- **`swamp/tree`**: a bald cypress with its knees round about, a mangrove on arching prop roots,
  a live oak dripping with hanging moss and a dead snag with shelf fungus.
- **`swamp/plant`**: cattails, sawgrass, water lilies, duckweed, water hyacinth, cypress knees,
  bog cotton and a fungus stump.
- **`swamp/structure`**: a shack on stilts with a porch and a rusty tin roof (`door` and
  `porch` sockets), a boardwalk and an arched plank bridge (`length`, `end_a` / `end_b` at
  `deck` height, walkable), a dock with a `mooring` at its end and a ruined shack.
- **`swamp/prop`**: a punt, a fish trap, a crab pot, a lantern post whose lantern swings in
  `swing`, a rotten log, bones, a will-o'-the-wisp that bobs in `float` (a `light` socket), a
  copper still, a rocking chair that rocks in `rock`, and oil drums.
- **`swamp/animal`**: an alligator, a heron and a nutria.
- **`ground`** tiles: jungle floor, leaf litter, laterite, moss, river mud, temple paving and
  shallows; swamp water, duckweed, bog, peat, mud and moss. Water tiles have `meta["water"]`.
- **`patch`**es: a rainforest, a clearing, a river crossed by a rope bridge, a temple and a
  bamboo grove; a bayou with a shack, a dock and a punt, a mangrove thicket, a bog crossed by a
  boardwalk, a boardwalk through the swamp lit by lanterns, and a haunted hollow of dead trees,
  bones and wisps round a ruined shack. `size` and `density` apply.

```sh
python -m procibattle kit --kits jungle,swamp --assets patch --param size=64 --formats glb
```

![jungle and swamp trees](docs/jungle_trees.png)
![jungle and swamp plants](docs/jungle_plants.png)
![temple ruins and camp gear](docs/jungle_ruins.png)
![jungle and swamp animals and critters](docs/jungle_wildlife.png)
![swamp buildings and props](docs/swamp_buildings.png)

### Grassland and mountains

![savanna, prairie, waterhole, kopje, migration and homestead; alpine meadow, scree slope, pass, summit and gorge](docs/upland_patches.png)

The `grassland` and `mountain` kits share the `upland` atlas, their animals too (beast rigs
with `meta["atlas"] == "upland"`). Trees and plants rock their leaves in `sway` (a `crown`
part) and trees give their `trunk_radius`; rocks, landmarks and buildings have box colliders.
Every animal carries its herd size in `meta["herd"]`, and `grassland.herd(variant, seed,
count, centre, spread, heading)` lays out a herd of any of them, spread out and facing roughly
one way, as `(variant, seed, (x, z), turn)`.

- **`grassland/tree`**: a flat-topped acacia, a baobab, a candelabra succulent tree, a lone
  spreading oak and a thorn bush. `height` sets the height.
- **`grassland/plant`**: tall savanna grass, bunchgrass, seed grass, wildflowers, aloe with
  its flower spikes, thistle and a dry shrub.
- **`grassland/feature`**: a termite mound, a granite kopje (`lookout` socket on its top,
  `meta["top"]`), a boulder, a waterhole (`meta["water"]`, `meta["pool"]` and a `drink`
  socket at its edge), sun-bleached bones and a fallen trunk.
- **`grassland/camp`**: a canvas lodge on a deck and a round thatched hut (`door` sockets at
  `meta["floor"]`), a thorn kraal (`radius`; a `gate` gap facing +z, `meta["pen"]`), a lookout
  on stilts (`lookout` socket), a wind pump whose wheel turns in `spin` (`meta["water_point"]`
  at its tank), a campfire that burns in `burn` (a `light` socket), a water trough (`drink`)
  and round hay bales.
- **`grassland/animal`**: a zebra, an antelope, a wildebeest, a giraffe, an elephant (trunk,
  tusks and broad ears), a lion, a hyena, a bison, a meerkat and a vulture.
- **`mountain/rock`**: a cliff face of banded strata (`length` along +x and `height`; turf or
  snow on its ledges, `end_a` / `end_b` on its top edge to chain more, a `climb` socket at its
  foot, `meta["top"]`), a crag, a limestone spire (`top` socket), a boulder, a scree heap and a
  ledge to stand on (`stand` socket at `meta["floor"]`).
- **`mountain/peak`**: whole mountains for the skyline or to climb: a sharp horn, a rounded
  dome, a long ridge and a massif of summits, 60 to 120 m across. Snow lies above
  `meta["snowline"]` wherever the slope lets it, cliffs show bare rock and the lower slopes are
  turf and scree; a `summit` socket marks the top. `height` sets the height and the footprint
  grows with it.
- **`mountain/tree`**: a tall pine, a fir, a larch, a wind-flattened dwarf pine, a juniper and a
  dead snag. **`mountain/plant`**: alpine flowers, a cushion plant, heather, gentian, a woolly
  star flower and a tussock.
- **`mountain/structure`**: a stone and timber hut with a shingle roof and a chimney (`door`
  socket), a bivouac tent, a cairn, a rope bridge (`length` along +x, its deck `height` up on
  timber trestles so it can span two cliff tops; `end_a` / `end_b` at `deck` height,
  `meta["sag"]`), a walkway bolted to a cliff with a chain to hold (`length`, `height`), a trail
  signpost with blank arrows and the painted blaze, a summit marker whose pennant flaps in
  `flap`, and a campfire.
- **`mountain/animal`**: a goat, an ibex, a yak, a marmot, a snow leopard and an eagle.
- **`ground`** tiles: savanna, dry grass, red earth, cracked earth, prairie, a trail and a
  waterhole (`meta["water"]`); alpine meadow, scree, granite, snow and firn (`meta["snow"]`),
  slate, a gravel path and glacier ice (`meta["ice"]`).
- **`patch`**es: savanna with acacias, termite mounds and a herd; prairie with a lone oak and
  bison; a waterhole with elephants, zebras and antelope drinking; a kopje with a lion pride; a
  migration of wildebeest and zebra along a trail; a homestead of round huts, a kraal, a wind
  pump and a trough; an alpine meadow round a hut with goats; a scree slope under a cliff with
  marmots; a pass with cairns, a signpost, a bivouac and a yak train; a snowy summit with its
  marker, ibex and an eagle; and a gorge between two cliffs spanned by a rope bridge. `size` and
  `density` apply.

```sh
python -m procibattle kit --kits grassland,mountain --assets patch --param size=64 --formats glb
python -m procibattle kit --kits mountain --assets peak --param height=80 --formats glb
```

![grassland trees and plants](docs/grassland_trees.png)
![grassland landmarks and camp](docs/grassland_camp.png)
![grassland and mountain animals](docs/upland_wildlife.png)
![a horn, a dome, a ridge and a massif](docs/mountain_peaks.png)
![mountain rock, huts, bridges and trail furniture](docs/mountain_rock.png)
![mountain trees and plants](docs/mountain_trees.png)

### Volcanoes and step-pyramid cities

![a lava field, a fumarole field, a geyser basin, an ash waste and a research station; a temple plaza, a ball game, a farm, a market and overgrown ruins](docs/ember_patches.png)

The `volcanic` and `stepped` kits share the `ember` atlas. Hot things say so in
`meta["hazard"]` (`"lava"`, `"heat"` or `"steam"`), and lava in `meta["lava"]`; trees and
plants rock their leaves in `sway` and trees give their `trunk_radius`.

- **`volcanic/rock`**: a stand of hexagonal basalt columns (`top` socket at `meta["top"]`), an
  obsidian outcrop, a lava tube's mouth to walk into (`entrance` socket, `meta["tunnel"]`,
  `meta["mouth"]`), a pumice boulder, a lava bomb, a glowing spatter cone and a tuff pillar.
  `height` applies.
- **`volcanic/vent`**: a fumarole and a sulfur vent that `puff` steam, a lava pool whose crust
  turns in `churn` (a `light` socket, `meta["pool"]`), a glowing fissure (`length`, `end_a` /
  `end_b`), a lava fall that runs in `flow`, a geyser that `erupt`s (`meta["water"]`) and a mud
  pot that `bubble`s.
- **`volcanic/peak`**: a stratovolcano trailing an ash plume (`smoke`), a broad shield volcano,
  a caldera with a hot lake and a cinder cone, each with a crater (`meta["crater"]` is its
  centre x, z, radius and floor height), a lava river down one side and a `summit` socket on
  the rim. `height` sets the height and the footprint grows with it.
- **`volcanic/tree`**: a dead tree, a charred stump and a gnarled pioneer tree in red flower.
  **`volcanic/plant`**: ferns, fireweed, ash grass, a silver rosette, lichen crust and scrub.
- **`volcanic/structure`**: a domed observatory (`door`), a sensor mast whose beacon `blink`s
  (a `light` socket), a steel grate bridge (`length`, walkable, `end_a` / `end_b` at
  `meta["deck"]`), an earth-banked bunker (`door`, `meta["shelter"]`), a hazard post with its
  chain, a barrier and a pipeline (`length`, `end_a` / `end_b`).
- **`stepped/monument`**: a temple pyramid with a stair up its face guarded by serpents' heads
  and a shrine on top under a pierced roof comb, a pyramid with a stair on every side and an
  altar on top, a low platform to build on (`top` socket, `meta["deck"]`), a round temple with
  a thatched roof, a ball court with sloping benches and stone rings (`centre` socket,
  `meta["field"]`) and a colonnaded palace on a platform. All are walkable, with a `stairs`
  socket (kind `path`) at the foot of the stair, `summit` at `meta["top"]` and `door`s at
  shrines and rooms. `size` sets the base, `tiers` the tiers, and `ruined` 1 strips the paint,
  lets moss onto the steps and roots bushes in them (`meta["ruined"]`).
- **`stepped/building`**: a thatched house on a stone footing and a round house (`door`
  sockets at `meta["floor"]`), a granary on stilts, a domed sweat bath (`door`), a market stall
  whose goods are pots, maize, cacao or cloth (`meta["goods"]`, a `trader` spot), a plastered
  wall (`length` along +x, `end_a` / `end_b`) and a corbel-arched gateway (`gate`).
- **`stepped/prop`**: a stela with its little altar (carved in a pattern, not writing), a round
  altar, a serpent's head, a brazier that burns in `burn` (a `light` socket), painted pots, a
  grinding stone with maize, a feathered standard that sways in `sway` and a seated stone
  guardian.
- **`stepped/tree`**: a great buttressed silk-cotton tree, a cacao tree hung with pods and a
  palm; `height` applies. **`stepped/plant`**: maize, agave, squash and chilli.
- **`ground`** tiles: basalt, ropy and clinker lava, cinders, ash, scoria, sulfur, molten lava
  (`meta["lava"]`, `meta["hazard"]`), sinter and ash grass; plaza plaster, a causeway, a maize
  field, packed earth, paving, grass and overgrown moss.
- **`patch`**es: a lava field with a glowing river, a fumarole field, a geyser basin, an ash
  waste with dead trees and a research station; a temple plaza with stelae, an altar and
  braziers, a ball game, a farm of maize and squash round its houses and granary, a market of
  stalls and an overgrown ruin. Patches under 40 m leave out the biggest piece; `size` and
  `density` apply.

```sh
python -m procibattle kit --kits volcanic,stepped --assets patch --param size=64 --formats glb
python -m procibattle kit --kits stepped --assets monument --param tiers=9 --param ruined=1 --formats glb
```

![a stratovolcano, a shield volcano, a caldera and a cinder cone](docs/volcanic_peaks.png)
![volcanic rock and vents](docs/volcanic_vents.png)
![volcanic plants, trees and the research post](docs/volcanic_life.png)
![a temple pyramid, a four-stair pyramid, a platform, a round temple, a ball court and a palace](docs/stepped_monuments.png)
![step-pyramid city homes and carved things](docs/stepped_city.png)
![silk-cotton, cacao and palm trees; maize, agave, squash and chilli](docs/stepped_plants.png)

### Temples and gardens

![a temple, a garden, a village, a bamboo grove and a cherry park](docs/eastern_patches.png)

The `eastern` kit is drawn from East Asian temples, gardens and villages without copying any
one place, and nothing in it carries writing. Its buildings share one roof:
`eastern.curved_roof(mesh, hw, hd, y, rise, mat, overhang, lift, under)` hips a roof over a
rectangle with slopes that sag into a curve and corners that turn up by `lift`, a tiled top
and a lacquered underside; a square plan meets at a point, and the ridge runs along the longer
side. Trees and plants rock in `sway` and trees give their `trunk_radius`.

- **`eastern/building`**: a pagoda of `tiers` storeys (3 to 7 from the seed) with balconies and a
  bronze finial, a temple hall on a stepped plinth with paper screens between red posts, a
  roofed gate with its doors open (`gate` socket, two colliders, `meta["opening"]`), a tea house
  on a veranda, a plastered village house, a bell tower whose bronze bell swings in `ring` and an
  open pavilion of four, six or eight posts. `door` sockets stand at `meta["floor"]`.
- **`eastern/structure`**: a moon bridge arching over water (`meta["crown"]`), a zigzag bridge
  of planked runs, a plastered wall with a tiled coping and a line of stepping stones; each runs
  `length` metres along +x with `end_a` / `end_b`, and the bridges and stones are walkable.
- **`eastern/prop`**: a stone lantern and a paper lantern on a crook (`light` sockets), a
  three-legged incense burner with smouldering sticks, a dwarf pine in a lacquered tray, a holed
  scholar's rock on its stand, a water basin whose bamboo tipper rocks in `tip`, a drum on its
  frame and a hand cart of sacks.
- **`eastern/tree`**: cherry in blossom, a red or gold maple (`meta["leaf"]`), a cloud-pruned
  garden pine, a weeping willow and a clump of bamboo; `height` applies.
  **`eastern/plant`**: lotus pads and flowers (floating, for pond water), an azalea in flower,
  a clipped tea bush, reeds and a moss mound.
- **`eastern/animal`**: a spotted deer with antlers, a macaque, a red panda with its bushy tail
  and a crane, on beast rigs with `meta["atlas"] == "pagoda"`.
- **`ground`** tiles: raked gravel, garden moss, paving, a pebble path, grass, a pond with koi
  and a rice paddy (both `meta["water"]`), fallen petals and straw matting.
- **`patch`**es: a temple behind its gate with a hall, a pagoda, a bell tower, lanterns and an
  incense burner on raked gravel; a garden round a pond with a moon bridge (a zigzag bridge
  under 40 m), lotus, lanterns, a water basin, a scholar's rock, cranes and a tea house; a
  village of houses along a path above rice paddies and rows of tea; a bamboo grove with a path,
  deer and red pandas; and a cherry park round a pavilion. `size` and `density` apply.

```sh
python -m procibattle kit --kits eastern --assets patch --param size=64 --formats glb
python -m procibattle kit --kits eastern --assets building --param tiers=7 --formats glb
```

![pagoda, hall, gate, tea house, house, bell tower and pavilion; bridges, a wall and stepping stones](docs/eastern_buildings.png)
![lanterns, an incense burner, a dwarf pine, a scholar's rock, a water basin, a drum and a hand cart](docs/eastern_garden.png)
![cherry, maple, pine, willow and bamboo; lotus, azalea, tea, reeds and moss; deer, macaque, red panda and crane](docs/eastern_plants.png)

### Market cities

![a market, a street, a courtyard house, a caravan halt and an oasis](docs/bazaar_patches.png)

The `bazaar` kit is a walled market city of lime-washed houses, domes and palm-shaded
courtyards, drawn from no one city. Its tile and carpet patterns are geometric and nothing
carries writing. Trees and plants rock in `sway`, and trees give their `trunk_radius`.

- **`bazaar/building`**: a house with an outside stair to its roof terrace and a sun shade, a
  tower house with a screened window bay and crenellations, a domed hall behind a tiled portal,
  a courtyard house of four wings round a tiled yard and fountain (`courtyard` socket,
  `meta["courtyard"]`, `meta["water"]`), a caravan inn whose arcades ring a great yard with a well
  (`gate`, `courtyard`), a slender tower with a balcony (`lookout` socket) and a city gate between
  two crenellated towers (`gate` socket, two colliders, `meta["opening"]`). Each has a `door`
  socket at `meta["floor"]`, and those with flat roofs a `roof` socket at `meta["roof"]` to stand on.
- **`bazaar/structure`**: a crenellated city wall with a walk along its top
  (`meta["walkway"]`) and an arcade of round arches over a tiled floor (walkable); `length`
  along +x, `end_a` / `end_b`.
- **`bazaar/stall`**: market stalls under striped awnings selling spices, fruit, rugs, pottery,
  lamps (which glow, with a `light` socket), brass and cloth; `meta["goods"]` and a `trader`
  spot behind the counter.
- **`bazaar/prop`**: a tiled fountain and a well (`meta["water"]`), pots, spice sacks, a pile of
  rugs, a hanging lamp on a wall bracket (`light`), a cart, a flowering planter and a laundry
  line whose washing sways in `sway`.
- **`bazaar/tree`**: a date palm hung with dates, a spreading fig, an orange tree and an old
  split olive; `height` applies. **`bazaar/plant`**: oleander, bougainvillea on a trellis
  (`meta["trellis"]`), prickly pear and pots of herbs.
- **`bazaar/animal`**: camel (with its hump), donkey, goat, cat and pigeon on beast rigs, with
  voices and herd sizes.
- **`ground`** tiles: sandy cobbles, packed earth, sand, paving, glazed tiles, marble, roof
  plaster and grass.
- **`patch`**es: a market of stall rows round a fountain, a cobbled street between houses with
  pots, carts and a laundry line, a courtyard house among orange and fig trees, a caravan halt
  with its inn, camels and palms, and an oasis pool under date palms with goats and a well.
  Patches under 40 m leave out the biggest pieces; `size` and `density` apply.

```sh
python -m procibattle kit --kits bazaar --assets patch --param size=64 --formats glb
python -m procibattle kit --kits bazaar --assets structure --param length=30 --formats glb
```

![houses, a tower house, a domed hall, a courtyard house, a caravan inn, a tower, a gate, a wall and an arcade](docs/bazaar_buildings.png)
![market stalls and street things](docs/bazaar_market.png)
![date palm, fig, orange and olive; oleander, bougainvillea, prickly pear and herbs; camel, donkey, goat, cat and pigeon](docs/bazaar_living.png)

### Industrial districts

![a works yard, a power station, a container yard, a scrapyard and a depot](docs/industrial_patches.png)

The `industrial` kit is a district of works, yards and power plant, original designs with no
company marks. Models stand on y = 0 with fronts facing +z.

- **`industrial/building`**: a factory under a north-light sawtooth roof with a banded chimney
  (`smoke` socket), a warehouse with a raised loading dock (`dock_k` sockets at `meta["dock"]`,
  `meta["bays"]`), a power station with twin chimneys, a cooling tower (a hollow shell with
  `meta["water"]` and a `smoke` socket at its lip), a row of silos, a workshop and a works
  office (`meta["floors"]`, `meta["roof"]`). Each has a `door` socket at `meta["floor"]` and
  colliders.
- **`industrial/structure`**: a pipe rack, a chain-link fence with barbed strands, a covered
  conveyor gallery on trestles (`meta["deck"]`) and a gantry crane whose trolley slides along
  its span in `travel` (`meta["hook"]`, `meta["span"]`); `length` along +x, `end_a` / `end_b`.
- **`industrial/prop`**: a shipping container and a stack of them (`meta["containers"]`), drums,
  gas cylinders, a transformer (`meta["hazard"]` "shock"), pallets, scrap and coal heaps, a
  control panel (`operator` spot) and a ladle of molten metal that tips in `pour` (`light`
  socket, hazard "heat").
- **`ground`** tiles: yard concrete, asphalt, gravel, slag, coal, a rail yard with a track
  (`meta["rail"]`), dirt and cement dust.
- **`patch`**es: a works yard, a power station with its cooling tower and transformers, a
  container yard under a gantry crane, a fenced scrapyard and a depot of warehouses beside a pipe
  rack and a rail siding. Patches under 48 m leave out the biggest pieces; `size` and `density`
  apply.

```sh
python -m procibattle kit --kits industrial --assets patch --param size=64 --formats glb
python -m procibattle kit --kits industrial --assets structure --param length=30 --formats glb
```

![a factory, a warehouse, a power station, a cooling tower, silos, a workshop, an office, a pipe rack, a fence, a conveyor and a gantry crane](docs/industrial_buildings.png)
![containers, drums, gas cylinders, a transformer, pallets, scrap and coal, a control panel and a ladle](docs/industrial_props.png)

### Sewers and the metro

![a sewer network and a metro line, roofs off](docs/underground_patches.png)

The `underground` kit builds what lies under the street. Sewer pieces are 8 x 8 m tiles that
join edge to edge: a channel with water at `meta["water_level"]` between walkways at
`meta["walkway"]`, brick walls and a ceiling (`roof=0` leaves it off to look in from above).
`meta["open"]` lists the open sides ("n" is -z, "s" +z, "e" +x, "w" -x), each with a socket of
kind "sewer" on the walkway; `underground.turn_sides(sides, turn)` gives the sides after a turn
and `underground.network(cols, rows, seed)` lays out a branching tree of them.

- **`underground/sewer`**: straight, corner, tee, cross, end (a ladder up to a `manhole`
  socket), weir (`meta["drop"]`) and outfall (bars across the end, `meta["outfall"]`).
- **`underground/metro`**: a two-track tunnel with signal sockets, an island station
  (`meta["platform"]` is the platform height, `stop_k` sockets on the tracks, an `exit` up the
  stairs), a ticket hall with turnstiles (`gates`) and a street entrance whose stairs go down to
  `meta["depth"]` (`top` and `bottom` sockets). Tunnel, station and hall take `length` along +x.
- **`underground/train`**: a single car or a three-car unit whose doors slide open in `doors`;
  its floor at `meta["floor"]` above the rail top meets the platform; `driver` socket.
- **`underground/prop`**: a turnstile, a ticket machine, a bench, a signal (`light`), a vent
  fan, a valve wheel (all three turn in `spin`), a ladder (`meta["climb"]`), debris and a grate.
- **`underground/animal`**: a rat, a sewer gator and a pigeon on beast rigs, with voices.
- **`ground`** tiles: a street, a manhole cover (`manhole` socket), a kerbed gutter with a
  grate, track, platform, tunnel floor and sludge.
- **`patch`**es: a sewer network and a metro line with a train standing at the station and a
  ticket hall beside it; `size`, `density` and `roof` apply.

```sh
python -m procibattle kit --kits underground --assets patch --param size=64 --formats glb
python -m procibattle kit --kits underground --assets sewer --param roof=0 --formats glb
```

![sewer pieces and metro pieces, roofs off](docs/underground_pieces.png)
![a metro car and unit, station props, a rat, a gator and a pigeon](docs/underground_things.png)

### Military bases

![a base, a checkpoint, a motor pool, a firing range and an outpost](docs/military_patches.png)

The `military` kit is a generic modern base. Its vehicles are original designs, not copies of
real ones, and there are no insignia, flags or writing. Vehicles take `paint`: olive, woodland,
desert or auto.

- **`military/building`**: barracks (`meta["beds"]`), a round-roofed hut, a two-storey command
  post with a radio mast (`radio` socket), a guard tower on legs (`lookout` spot, a searchlight
  that sweeps in `sweep`), a checkpoint whose boom lifts in `raise` (`gate` socket), a six-sided
  pillbox (`slit_k` sockets), an earth-covered ammo bunker (hazard "explosive"), a radar station
  whose dish turns in `spin` and a vehicle shed (`bay_k` sockets). Each has a `door` socket and
  colliders.
- **`military/structure`**: a chain-link perimeter fence topped with razor wire, a wall of
  filled barrier baskets, a sandbag wall, a wire entanglement on pickets and a row of concrete
  teeth; `length` along +x, `end_a` / `end_b`.
- **`military/vehicle`**: a jeep, a covered truck, an eight-wheeled carrier, a tank on tracks and
  a towed gun. Wheels are `wheel_*` parts (`meta["wheels"]`, `drive` clip); each has a `driver`
  socket and `meta["seats"]`. The carrier and the tank have a `turret` (about y) carrying a
  `gun` (about x, negative lifts it) with a `muzzle` socket, and an `aim` clip; the towed gun
  lifts its `gun` the same way and has a `tow` hitch.
- **`military/prop`**: ammo crates, fuel drums and jerrycans, a camouflage net on poles
  (`meta["cover"]`), a tent and a bunk bed (`bed_k` sockets), lockers, a pop-up target that
  drops in `drop` (`hit` socket), a tank trap, a searchlight (`light`, `sweep`), a generator, a
  radio mast, an obstacle wall (`meta["climb"]`) and sandbags.
- **`ground`** tiles: parade ground, dirt, grass, gravel, asphalt, mud with ruts, sand and a
  landing pad.
- **`patch`**es: a fenced base round a parade ground, a checkpoint on a road between barrier
  walls, a motor pool, a firing range and an outpost ringed by barrier baskets. Patches under
  48 m leave out the biggest pieces; `size` and `density` apply.

```sh
python -m procibattle kit --kits military --assets vehicle --param paint=desert --formats glb
python -m procibattle kit --kits military --assets patch --param size=64 --formats glb
```

![barracks, a hut, a command post, a guard tower, a checkpoint, a pillbox, an ammo bunker, a radar station, a vehicle shed and the wall runs](docs/military_buildings.png)
![a jeep, a truck, a carrier, a tank and a towed gun](docs/military_vehicles.png)
![ammo crates, fuel, a camouflage net, a tent, bunks, lockers, a target, a tank trap, a searchlight, a generator, a radio mast, an obstacle wall and sandbags](docs/military_props.png)

### Natural caves

![eight cave systems: limestone, flooded, crystal, fungal, lava, ice, painted and a mine](docs/cave_systems.png)

The `cave` kit carves caves out of solid rock (`procibattle.caves`: a signed-distance field over
a 0.5 m lattice, smoothed together and meshed with surface nets). The carved pieces are rock
shells seen from inside (`meta["faces"] == "inward"`; drawn with back faces culled, they show as
cutaways from outside) with flat floors at `y = 0`, a `decor` part of formations, crystals and
fungi that keeps a clear way along every passage, `light` sockets at the glowing things and a
`water` part for lakes and lava (neither is a floor). Every opening is a 1.8 m tunnel (or a
3.2 x 2.8 m mine drive) cut square across a 0.5 m grid point, so any two openings that face each
other join exactly; their sockets have `kind` `"cave"` or `"mine"`. All of them can be walked
with `procibattle.nav`.

- **`cave/cavern`**: a grotto, a great hall, a lake, a crystal geode, a fungal grotto, a lava
  cave, an ice cave and a painted cave. `exits` (0 to 4) opens tunnels through the -z, +z, +x and
  -x sides (`exit_0`...), `size` sets the width; `centre` is a spawn point (on the shore of a
  lake). The lake and lava caves have `meta["water_level"]` / `meta["lava_level"]`.
- **`cave/tunnel`**: straight, bend (`hand`), slope (`rise`), fork, crossing, squeeze (a stoop:
  `meta["crawl"]` is the height a walker needs), dead end and a stream, from `end_a` at the
  origin facing -z; `length` and `style` (any cavern style) apply.
- **`cave/system`**: a whole cave in a `size` square (24 to 96 m): chambers at several floor
  levels joined by winding tunnels and ramps, an `entrance` through the -z side, a `spawn_N` in
  every chamber, a `treasure` in the farthest and `meta["chambers"]`. Limestone, flooded (lakes),
  crystal, fungal, lava, ice and painted caves, and a worked mine of drives, stopes and timber
  sets with a rail line, an ore cart and ore piles.
- **`cave/entrance`**: a cliff mouth, a hillside opening, a sinkhole with a rope ladder down to a
  tunnel 6 m below (`meta["below"]`), a mine adit and a boarded-up adit. The `inside` socket
  takes a tunnel, a cavern exit or a system's entrance.
- **`cave/formation`**: stalagmite, stalactite, column, flowstone, curtain, soda straws, rimstone
  pools, a boulder, rubble, icicles, an ice column, basalt columns and a lava vent (`height`).
  Things that hang (`meta["hangs"]`) are built down from a roof point at `y = 0`.
- **`cave/crystal`**: amethyst, quartz, citrine, glowing, a giant crystal, a geode, ice and a
  wall cluster (`meta["wall"]`, standing out of a wall along +z). **`cave/fungus`**: three kinds of
  glowcaps, a giant mushroom whose cap sways in `sway`, puffballs, shelf fungus (wall), glow moss
  and glowworms (hanging); the glowing ones have `meta["glows"]` and a `light` socket.
- **`cave/mine`**: a timber set, a gallery (`length`, `end_a` / `end_b`), a shaft (`length` sets
  `meta["depth"]`), a headframe whose wheel and cage `wind`, an ore cart that rolls in `roll`
  (`meta["kind"] == "vehicle"`), track, a winch, an ore vein, an ore pile (`ore`: iron, copper,
  gold, silver, coal or gems), a dynamite crate, a lamp that swings in `swing` and a ladder.
- **`cave/prop`**: a camp, a rope ladder (`length`), a lost explorer, a chest that opens in
  `open`, a lantern, a cairn, bones, a plank bridge and an altar.
- **`cave/animal`**: a bat, a giant bat, a cave bear and a giant salamander.
  **`cave/critter`**: the olm and the cave fish `swim`, the cave cricket hops, the cave spider
  (`venomous`) and the crayfish walk, and a bat roost hangs from the roof and stirs in `stir`.
- **`ground`** tiles: cave floor, mud, guano, sand, gravel, calcite, basalt, blue ice, lava crust
  with glowing cracks and a cave pool (`meta["water"]`).

```sh
python -m procibattle kit --kits cave --assets system --param size=64 --formats glb
```

![eight caverns](docs/cave_caverns.png)
![cave entrances and tunnels](docs/cave_tunnels.png)
![formations, crystals and fungi](docs/cave_formations.png)
![mine gear and cave props](docs/cave_mines.png)
![cave animals and critters](docs/cave_wildlife.png)

### Wasteland and steampunk

![a walled settlement, a ruined town, a radiation zone, a foundry yard, an airfield and a factory street](docs/salvage_patches.png)

Two settings on the shared `salvage` atlas.

The `wasteland` kit is what is left after the end of the world:

- **`wasteland/wreck`**: every city car (`sedan`, `hatchback`, `pickup`, `van`, `bus`,
  `school_bus`, `truck`) stripped and rusted, its paint faded, its body dented, with some wheels
  gone so it sits down on those corners. Panels and tyres lie beside it. It has a `loot` socket
  and a collider.
- **`wasteland/structure`**: the following buildings.
  - A scrap shack with a `door`.
  - A lean-to with a `shelter`.
  - A watchtower with a ladder and a `lookout` at `meta["top"]`.
  - A scrap wall that runs `length` metres along +x from `end_a` to `end_b`.
  - A 4 m gate whose two leaves swing in `open` and which chains onto walls.
  - A bunker in a mound behind a blast door.
  - A two-storey ruined block with stairs to a holed upper floor (`meta["floors"]`).
  - A water tower with a `tap`.
- **`wasteland/barricade`**: tyre walls, sandbags, a stake barrier, concrete barriers, a line of
  drums and a barbed wire fence. Each runs `length` metres along +x with `end_a` and `end_b`
  sockets and a collider.
- **`wasteland/prop`**: the following props.
  - Radiation barrels leaking glowing sludge (`meta["hazard"]`).
  - Scrap and tyre piles.
  - A burning barrel that flickers in `burn`.
  - A generator and a wind turbine that turn in `spin`, each with a `power` socket.
  - A skull warning sign and a signpost.
  - A fuel pump, a shopping cart and a mattress (`bed`).
  - A scavenger's cart with a `handle`.
- **`wasteland/plant`**: a dead tree, a dry bush, weeds and glowing fungus and cactus, which all
  sway. There is also a tumbleweed that turns over in `roll`.
- **`wasteland/animal`**: a scrap hound, a giant rat, a mutant boar and a vulture on beast rigs,
  and a dust scorpion and a radiation roach as bugs, all on `folk`.
- **`wasteland/ground`**: wasteland, cracked earth, dust drifts, scorched earth, a cracked road
  (two lanes along x), rubble and a radiation pool (`meta["water"]`).
- **`wasteland/patch`**: the following patches.
  - A scrapyard.
  - A settlement inside a scrap wall with a gate, a watchtower, shacks, a turbine and a
    generator.
  - A ruined town on a broken road.
  - A highway of wrecks.
  - A radiation zone.

The `steampunk` kit is brass, steam and airships:

- **`steampunk/airship`**: the following craft. Each rests on its keel with a good cruising
  height in `meta["hover"]` and a `helm`. Propellers, rotors and wings move in `fly`.
  - A sky yacht.
  - A sky galleon with a walkable `deck`.
  - A twin-envelope cargo lifter with a slung crate.
  - A gyrocopter.
  - An ornithopter whose wings beat.

  The envelope airships have a `mooring` socket at the nose.
- **`steampunk/machine`**: the following machines, which all run in `run`.
  - A boiler whose valve wheel turns, with `steam` and `smoke` sockets.
  - A beam engine with a rocking beam and a flywheel.
  - A spark coil with flickering arcs.
  - A calculating engine of turning gear columns.
  - A steam hammer.
  - A furnace whose door swings.
  - A telescope.
  - An orrery.
  - A clockwork automaton that winds its key and moves its arms.
- **`steampunk/structure`**: the following buildings.
  - A brick workshop with skylights.
  - A clock tower.
  - A tall brick `terrace` house, a `shop` with a glass front and a `factory` with a saw-tooth
    roof and twin stacks.
  - A lattice mooring mast with a platform at `meta["top"]` and a `mooring` ring.
  - A gas holder whose bell rises and falls in `breathe`.
  - A chimney stack.
  - An airship dock on girders with stairs, a `deck` and a `berth` beside it.
- **`steampunk/prop`**: gas lamps, pipes with a gauge, a steam vent, a gear pile, luggage, a
  workbench, an armchair (`seat`), a gramophone and a long-case clock that run, a drafting table,
  a pressure tank and a coal scuttle.
- **`steampunk/vehicle`**: a steam carriage, a traction engine whose flywheel also runs, and a
  high-wheel cycle. Their wheels (`meta["wheels"]`) turn in `drive`.
- **`steampunk/ground`**: cobbles, sooty brick paving, an iron grating, boards and chequer
  plate.
- **`steampunk/patch`**: a foundry yard, an airfield with an airship moored at its mast, and a
  factory street.

```
python -m procibattle kit --kits wasteland --assets patch --param size=48 --formats glb
python -m procibattle kit --kits steampunk --assets airship --formats glb
```

![wasteland buildings and wrecks](docs/wasteland_buildings.png)
![wasteland barricades, props, plants and animals](docs/wasteland_props.png)
![airships and steam-age buildings](docs/steampunk_airships.png)
![machines, props and steam vehicles](docs/steampunk_machines.png)

### Classical and gothic

![a forum, a sanctuary, ruins, a graveyard, haunted grounds and abbey ruins](docs/heritage_patches.png)

Two settings on the shared `heritage` atlas.

The `classical` kit is an invented ancient world of marble and bronze:

- **`classical/temple`**: a temple with columns all round (`peripteral`), a small one with a
  porch of four (`prostyle`), a round one (`tholos`) and a `ruined` one open to the sky. They
  face +z, with a `door`, an `altar` place in front and `meta["floor"]`. `order` picks doric,
  ionic or corinthian columns.
- **`classical/column`**: doric, ionic and corinthian columns on plinths (`height`), a broken
  one and a fallen one in drums.
- **`classical/building`**: the following buildings.
  - An open-air theatre with rows of seats round a mosaic floor and a stage building.
  - An arena: an oval of arcades round a sand floor.
  - An aqueduct that runs `length` metres along +x and chains by `end_a` and `end_b`.
  - A stoa: a long colonnade with a painted back wall and `stall` sockets.
  - A triumphal arch with three openings and an inscribed attic.
  - A villa: rooms round a courtyard with a pool open to the sky.
  - A town's everyday buildings: a two-storey `house`, a `shop` with a marble counter under an
    awning, and a `tenement` of flats over shops.
- **`classical/ship`**: a war galley with a bronze ram, a bireme with two banks of oars a side,
  a merchant ship with its cargo, and a fishing boat. The oar banks dip and lift in `row`, the
  sail swings on its mast, and `meta["waterline"]` says how far down the water is.
- **`classical/prop`**: statues, busts, an altar, a brazier, an amphora rack, an urn, a fountain,
  a sundial, a two-horse chariot whose wheels turn in `drive`, a bronze tripod, a scroll shelf
  and an olive press whose millstones turn in `run`.
- **`classical/plant`**: an olive tree, a cypress, a stone pine, a laurel bush, a vine pergola
  with hanging grapes and acanthus.
- **`classical/ground`** and **`classical/patch`**: paving, travertine, mosaic, arena sand,
  grass, dry grass, soil and gravel; a forum, a sanctuary, an olive grove and a field of ruins.

The `gothic` kit is graveyards and haunted houses under a low moon:

- **`gothic/grave`**: headstones, crosses, an obelisk, a slab, a weeping angel, an open grave
  with a `pit` socket and a sunken one. Most lean a little; heads are to -z.
- **`gothic/structure`**: the following buildings.
  - A mausoleum with a portico and an iron door that opens.
  - A chapel with a spire and lancet windows.
  - Cemetery railings that run `length` metres along +x and a 4 m gate whose leaves swing in
    `open`.
  - A crypt entrance with steps down and a `stairs` socket of kind `dungeon`.
  - A haunted manor with lit windows, a porch and a tower.
  - A ruined abbey of broken pointed arcades.
  - A steep, jettied `townhouse` and a mossy `cottage`, for the streets round them.
- **`gothic/prop`**: lantern posts, a coffin whose lid lifts in `open`, a candelabra, a gargoyle,
  benches, a bubbling cauldron, pumpkins and carved lanterns, a scarecrow, a well, bones and a
  ghost that drifts in `run`.
- **`gothic/plant`**: a dead oak, a weeping willow, a yew, a thorn bush, a pumpkin patch and
  toadstools, some of which glow.
- **`gothic/animal`**: a raven, a bat, a black cat, a wolf and a grave spider on beast rigs, on
  the `folk` atlas.
- **`gothic/ground`** and **`gothic/patch`**: cemetery grass, grave soil, dead grass, mud,
  cobbles, flagstones and leaf litter; a railed graveyard, haunted grounds round the manor,
  abbey ruins and a pumpkin field.

```
python -m procibattle kit --kits classical --assets temple,building --formats glb
python -m procibattle kit --kits gothic --assets patch --param size=48 --formats glb
```

![temples and civic buildings](docs/classical_buildings.png)
![columns, ships, props and plants](docs/classical_props.png)
![gothic buildings and graves](docs/gothic_buildings.png)
![gothic props, plants and animals](docs/gothic_props.png)

### Age of sail and carnival

![a harbour, a pirate cove, a shipwreck beach, a midway, a fairground and a circus](docs/pennant_patches.png)

Two settings on the shared `pennant` atlas.

The `sail` kit is square riggers, harbours and pirate coves:

- **`sail/ship`**: a sloop, a schooner, a brig, a frigate, a ship of the line, a merchantman
  and a longboat. Bows point along +z with the main deck at y = 0 and `meta["waterline"]`
  below it. Each mast's sails are one part that braces round in `sail` (the longboat's oar
  banks swing in `row`). `meta["guns"]` lists gun ports and deck guns as `[x, y, z, side]`,
  `meta["masts"]` the masts, and `flag` picks the colours flown (`ensign`, `black_flag` or
  `signal_flags`). There are `helm`, `deck` and gangway sockets.
- **`sail/building`**: the following buildings.
  - A half-timbered tavern with a hanging sign.
  - A brick warehouse with a hoist.
  - A customs house flying the ensign.
  - A sea fort's gun battery with a ramp up behind.
  - A shipwright's slip with a hull in frame.
  - A pier that runs `length` metres along +x and chains by `end_a` and `end_b`.
  - A treadwheel crane whose wheel and jib turn in `run`.
- **`sail/prop`**: a cannon whose barrel lifts in `aim`, a pile of shot, an anchor, a capstan
  and a ship's wheel that turn in `run`, powder kegs, a sea chest and a treasure chest whose
  lids open, a coil of rope, a net rack, a lantern and stacked barrels.
- **`sail/plant`**: a palm, a leaning palm, beach grass and sea grape.
- **`sail/animal`**: a ship's parrot, a seagull and a ship's rat on beast rigs, on the `folk`
  atlas.
- **`sail/ground`** and **`sail/patch`**: beach sand, wet sand, dock boards, cobbles, grass
  and shallows; a harbour front with a ship alongside, a pirate cove, a naval fort and a
  shipwreck beach. Ships in a patch float at their waterline.

The `carnival` kit is a travelling fair and its circus:

- **`carnival/ride`**: a carousel whose horses rise and fall, a ferris wheel whose cabins hang
  level as it turns, a swing ride, spinning teacups, a drop tower and a helter skelter. All
  move in `run`, take `meta["seats"]` riders and have a `board` socket.
- **`carnival/stall`**: a ticket booth, a popcorn stall, a candy floss stall, ring toss, a
  shooting gallery whose targets slide, a strength tester whose puck flies up, a fortune
  teller and a prize stall. Each has a `play` socket and `meta["game"]` or `meta["food"]`.
- **`carnival/tent`**: the big top, with tiered benches round a sawdust ring, a `door` and a
  `ring` socket; a small tent, a sideshow tent with painted banners and a circus wagon whose
  wheels turn in `drive`.
- **`carnival/prop`**: balloons that bob, bunting that runs `length` metres along +x, lamp
  posts, benches, a popcorn cart, a bin, a pile of prizes, toffee apples, a circus pedestal
  and a hoop of fire.
- **`carnival/ground`** and **`carnival/patch`**: sawdust, grass, boardwalk, a chequerboard
  and gravel; a midway of stalls under bunting, a fairground of rides and a circus round the
  big top.

```
python -m procibattle kit --kits sail --assets ship --param flag=black_flag --formats glb
python -m procibattle kit --kits carnival --assets ride,patch --formats glb
```

![sailing ships](docs/sail_ships.png)
![harbour buildings, props, plants and animals](docs/sail_harbour.png)
![rides and tents](docs/carnival_rides.png)
![stalls and props](docs/carnival_props.png)

### Tower defence and shoot-em-up

![tower defence maps on meadow, desert, frost and volcanic ground](docs/td_maps.png)

Two arcade genres on the shared `arcade` atlas.

The `towerdefence` kit is everything a lane defence game needs:

- **`towerdefence/tower`**: arrow, cannon, mage, frost, tesla, mortar, laser and missile
  towers on a 4 m cell. `level` (1 to 3) makes each taller and better armed, with a banner
  and an upgrade badge. The head turns in `aim` (the mage's orb and the frost crystal spin).
  There is a `muzzle` socket. `meta` holds `range`, `damage`, `rate`, `splash`, `slow`,
  `chain`, `targets` (`ground`, `air` or `both`), `cost` and the `upgrade` price (none at
  level 3).
- **`towerdefence/creep`**: a slime, a runner, a brute, a bat, an armoured beetle, a swarmer,
  a raptor and a boss on beast rigs (the `folk` atlas), with `hp`, `speed`, `armour`,
  `bounty`, `lives` (taken at the core) and `flying` in `meta`.
- **`towerdefence/tile`**: 4 m cells: path tiles (straight, corner, tee and cross, with
  `meta["links"]`), a spawn and a goal, a build pad, open ground, rocks, trees and water.
  `theme` is `meadow`, `desert`, `frost` or `volcano`.
- **`towerdefence/prop`**: the crystal core to defend, which spins and glows; a spawn portal
  whose swirl turns; a barricade; a spike trap whose spikes rise; a gold mine; a range ring 1 m
  across, to scale to a tower's range; a banner; and crates.
- **`towerdefence/projectile`**: an arrow, a cannonball, a magic orb, a frost shard,
  lightning, a mortar shell, a laser and a missile, flying along +z.
- **`towerdefence/map`**: a whole level `size` metres square. A path winds from a portal on
  the west edge to the core on the east, with pads beside it and scenery. `meta["path"]`
  gives the waypoints at each turn, `meta["pads"]` the pad centres, `meta["grid"]` each cell
  (`path`, `pad`, `open` or `blocked`) and `meta["waves"]` the waves (which creeps, how many,
  how far apart and how much tougher; a boss every sixth wave). To lay one out by hand, call
  `procibattle.kits.towerdefence.map_` with `path` (the cells the creeps walk) and `ground`
  (what other cells are); `plan` gives the same layout without building it.

The `shmup` kit is a scrolling shooter seen from above, flying along +z
(`procibattle.shooter` is a game's rules for it, see [Scrolling shooters](#scrolling-shooters)):

- **`shmup/ship`**: the player's interceptor, striker, gunship and delta. Each rolls in
  `bank` and has `muzzle_N`, `engine` and `shield` sockets. `meta` holds a small `hitbox`,
  `speed`, `shots` and `bombs`; `paint` recolours the hull.
- **`shmup/enemy`**: a drone, a fighter, a bomber, a turret pod whose gun turns, a kamikaze
  dart, a carrier that launches drones, a saucer and a mine. Each has `hp`, `score`, `speed`,
  a suggested `pattern` and `gun_N` sockets. They face -z, toward the player.
- **`shmup/boss`**: a battleship, a ground fortress, a serpent whose ten segments sway, and a
  mothership. Turrets turn in `attack` and the glowing `weak_point` is a socket. `meta` holds
  `hp` and `phases`.
- **`shmup/bullet`** and **`shmup/pickup`**: the player's shot, an enemy orb, a laser, a
  spread shot, a missile, a bomb and a beam; weapon, shield, speed, bomb and life capsules, a
  score gem and a coin that spin in `spin`.
- **`shmup/backdrop`** and **`shmup/stage`**: 8 m squares of ocean, forest, city, desert,
  station deck or space. A stage lays a strip of them 24 m wide and `length` metres long, with
  ground turrets. `meta["waves"]` gives when each wave comes (metres of scroll), the enemy,
  the count, its formation offsets and flight path, and the boss at the end.

```
python -m procibattle kit --kits towerdefence --assets tower --param level=3 --formats glb
python -m procibattle kit --kits towerdefence,shmup --assets map,stage --formats glb
```

![towers, and four of them at each level](docs/td_towers.png)
![creeps](docs/td_creeps.png)
![tiles, props and projectiles](docs/td_parts.png)
![player ships, enemies and bosses](docs/shmup_craft.png)
![pickups, bullets and backdrops](docs/shmup_parts.png)
![stages over ocean, forest, city and space](docs/shmup_stages.png)

### Fishing and golf

Two outdoor pastimes on the shared `leisure` atlas.

The `fishing` kit:

- **`fishing/fish`**: a trout, a bass, a pike, a carp, a catfish, a perch, a koi and a
  sunfish. The tail swings in `swim` and the `mouth` socket takes a hook. `meta` holds this
  fish's `weight`, the species' `weight_range`, `rarity`, `fight`, `habitat` (`lake`, `river` or
  `pond`) and the `bait` it takes.
- **`fishing/tackle`**: a rod and a fly rod whose tips bend in `cast` (the `tip_line` socket
  is where the line leaves), a reel that turns in `reel`, a float, a spoon, a crankbait, a
  popper, a landing net, a tackle box and a cooler whose lids open in `open`, a bait tin and a
  bucket.
- **`fishing/boat`**: a rowboat whose oars pull in `row`, a jon boat and a bass boat whose
  outboard props turn in `run`, and a float tube. `meta["waterline"]` says how deep each sits
  and there are `rod_N` sockets.
- **`fishing/place`**: a dock and a fishing pier `length` metres long (with `shore` and `end`
  sockets), a bait shop, an ice hut with a hole in its floor (`meta["hole"]`), a cleaning
  table, a rod rack, a bench and a sign.
- **`fishing/plant`** and **`fishing/ground`**: a willow, a birch, a pine, cattails, water
  lilies and a bush (crowns sway in `sway`); 8 m tiles of shore grass, reeds, mud, pebbles, a
  pond, a river, ice and snow.
- **`fishing/patch`**: a lake shore, a river bank, a frozen lake with ice huts and a marina, `size`
  metres square, with boats afloat and `meta["spots"]` marking where fish bite.

`procibattle.fishing` plays a fishing game with these fish: waters, bites, fights, matches and a
journal. See [Fishing](#fishing).

The `golf` kit:

- **`golf/hole`**: a par 3, 4 and 5, a dogleg each way and an island green, `length` metres
  from the tee (at the origin) to the pin (up +z). Each has rough, a fairway, a raised tee box,
  a green with its cup, bunkers, water and trees. The flag on its flagstick blows in `wind`.
  `meta` holds `par`, `tee`, `pin`, `green_radius`, the `centre_line` to follow and the
  `hazards`.
- **`golf/minigolf`**: straight, L-bend, zigzag, windmill (its sails turn in `run`), ramp,
  castle, posts, hump, chicane, U-turn, island, bank (a board to play off) and slider (a block that
  crosses the lane) holes on 1.5 m cells, with `tee` and `cup` sockets and a `par`. A seed other than
  0 may mirror or lengthen one. They're made from the same holes `procibattle.golf` rolls a ball
  over: see [Golf and minigolf](#golf-and-minigolf).
- **`golf/gear`**: a ball, a tee, a driver, an iron, a wedge and a putter (with `grip` and
  `face` sockets and their `carry` and `loft` in `meta`), a bag, a flagstick, a ball washer, a
  tee marker, a yardage post, a rake, a bench and a bucket of balls.
- **`golf/vehicle`**: a cart, a utility cart and a greens mower whose wheels turn in `drive`.
- **`golf/building`**: a clubhouse, a pro shop, a halfway hut, a five-bay driving range and a
  cart shed with its carts.

```
python -m procibattle kit --kits fishing --assets fish,tackle --formats glb
python -m procibattle kit --kits golf --assets hole --param length=420 --formats glb
```

![fish and tackle](docs/fishing_catch.png)
![boats, places and plants](docs/fishing_places.png)
![a lake shore, a river bank, a frozen lake and a marina](docs/fishing_spots.png)
![golf holes: par 3, 4 and 5, two doglegs and an island green](docs/golf_holes.png)
![minigolf holes, carts and buildings](docs/golf_course.png)
![clubs and course gear](docs/golf_gear.png)

### Food

The `food` kit, on the `pantry` atlas, has things to eat and drink and the kitchen they come
from. Everything edible has `meta["nutrition"]`: the `hunger` and `thirst` it restores (out of
100), `health` (negative when it disagrees with you), `stamina`, the chance it makes you
`sick` and how many days it keeps (`keeps_days`). Drinks with a kick add `tipsy`.

- **`food/produce`**: an apple, a pear, an orange, a lemon, a banana, grapes, a strawberry,
  a watermelon and a slice of one, a carrot, a potato, an onion, a tomato, a cabbage, corn,
  an eggplant, a chili, broccoli, a pumpkin, a mushroom, a wedge of cheese and an egg, at
  life size.
- **`food/bakery`**: a loaf, a baguette, a roll, a croissant, a birthday cake whose candles
  flicker in `flicker`, a slice of cake, a cupcake, a donut, a lattice pie, a cookie and a
  pretzel.
- **`food/meal`**: a burger, a pizza, sushi, a noodle bowl, soup, a steak, a roast chicken,
  fried eggs, pancakes, sausages, bacon, a salad, a sandwich and a skewer, plated. `cooked`
  is `raw`, `cooked` or `burnt`, and changes the meat, eggs, batter and crusts and what
  eating it does: raw meat can make you sick, burnt food fills you less. Hot dishes steam
  in `steam`. There is a `fork` socket.
- **`food/drink`**: a coffee mug, a teacup, a teapot, a bottle and a glass of wine, a milk
  bottle, a glass of juice, a soda can, a mug of ale and a water jug, with a `sip` socket.
  Hot ones steam.
- **`food/kitchen`**: a plate, a bowl, a frying pan, a pot whose lid rattles in `boil`, a
  kettle, a cutting board, a rolling pin, a stove (its oven door opens in `open`, with four
  `burner_N` sockets), a fridge whose door opens, a pantry shelf of jars, tins and sacks, a
  market stall (with a `vendor` socket) and a table laid for six (`place_N` sockets).

```
python -m procibattle kit --kits food --assets meal --param cooked=burnt --formats glb
python -m procibattle kit --kits food --assets produce,drink --formats glb
```

![produce](docs/food_produce.png)
![the bakery and drinks](docs/food_bakery_drinks.png)
![meals](docs/food_meals.png)
![raw, cooked and burnt](docs/food_cooking.png)
![the kitchen](docs/food_kitchen.png)

### Vehicles and mounts

The `vehicles` kit, on the `garage` atlas, has things with wheels that the city's cars don't
cover. All of them are invented designs. Every wheel is a part that spins: a rounded tyre on a
rim, with wire spokes, cast spokes and a brake disc, or a dished disc with nuts. Wheels repeat
every tenth of a turn, so the 8-frame `drive` clip loops. Handlebars and front wheels steer
about their steering axis. `left` and `right` are `drive` with the steering turned. The
joints are in `meta["joints"]`, with roles `wheel`, `steer`, `crank` and `work`.

- **`vehicles/bicycle`**: road (drop bars), mountain (a suspension fork, knobbly tyres), bmx
  (pegs, riser bars), city (a step-through frame, fenders, a rack, a basket and a lamp) and
  cargo (a long frame with a box in front). The cranks and pedals turn in `drive`. Sockets:
  `rider` (a seat), `grip_l`/`grip_r` and `cargo_*`.
- **`vehicles/motorbike`**: sport (a nose cowl, lowers and a screen), cruiser (a finned
  V-twin, pull-back bars, a long fork), dirt (wire wheels, knobblies, a high exhaust), scooter
  (a step-through floor and a leg shield), moped, touring (a batwing fairing, panniers and a
  top box, with a `passenger` seat) and sidecar (a tub with its own wheel and a `sidecar`
  seat).
- **`vehicles/truck`**: semi tractor (a long nose, a sleeper and a roof fairing), cab-over,
  dump (its bed tips in `tip`), tow (its boom lifts in `lift`), refuse (its rear hopper swings
  up in `lift`), flatbed (with a load of crates and a `cargo_deck` socket), step van, camper
  van, ice-cream van and food truck (their serving hatches open in `serve`). Tractors have a
  `fifth_wheel` socket. Every truck has `rider` and `passenger` seats in the cab.
- **`vehicles/trailer`**: box (a freight line's livery), reefer (with its refrigeration
  unit), tanker, flatbed, logging (bolsters and a stack of logs) and car carrier (its upper
  deck lowers in `lower`; `cargo_L_N` sockets on both decks). The landing gear is down. The
  `kingpin` socket sits under the front, so `asm.attach(tractor, "fifth_wheel", trailer,
  "kingpin")` couples them.

`meta` has the `wheels`, `wheel_radius`, `wheelbase`, `seat_height`, `top_speed` (m/s) and a
box collider.

The `mounts` kit puts saddles on beasts. `mounts/mount` builds a riding horse, a pony, a
draft horse, a war horse, a long-eared donkey, a desert camel (its saddle sits on the hump),
a war wolf, a strider lizard, a great elk and a riding ram. All are invented breeds on
`procibattle.beast` rigs. `coat` picks the colouring (bay, chestnut, black, grey, white, dun
or pinto for horses, and the breed's own colours for the rest). `cloth` sets the saddle
cloth's colour. `tack` chooses what the mount wears:

- `saddle`: a blanket, a seat with a pommel and cantle, fenders, a girth, stirrups, a bridle
  and reins;
- `bareback`: only the bridle;
- `pack`: a pack frame, two bags and a bedroll;
- `harness`: a collar, hames and traces to `hitch_l`/`hitch_r` sockets, for a western wagon's
  shafts;
- `barding`: a war saddle, a chest plate, a face plate and a cloth caparison.

`auto` picks each breed's usual tack. The clips are idle, walk, run, eat, hit, die and
`rear`. The `rider` socket (kind `seat`) is on the saddle, and `stirrup_l`/`stirrup_r` hang
where a rider's feet reach. `meta["mount"]` has the seat height, the walk and run speeds, how
much the mount carries and whether it pulls. To ride, pose a character with the figure clip
`ride` (or `ride_fast` at a gallop) and drop it on the socket. The seated clips put the
figure's origin at its seat:

```python
from procibattle import assembly as asm, figure, registry
horse = registry.build("mounts/mount", "riding_horse", 3, coat="grey")
rider = figure.clips(registry.build("characters/fantasy", "archer", 1), ["ride"])["ride"]["models"][0]
seat = asm.socket_matrix(horse, "rider")         # place the rider's origin here
rig = registry.build("vehicles/truck", "semi_tractor", 0)
asm.attach(rig, "fifth_wheel", registry.build("vehicles/trailer", "logging", 0), "kingpin")
```

```
python -m procibattle kit --kits vehicles --assets truck,trailer --formats glb
python -m procibattle kit --kits mounts --param tack=barding --formats glb
```

![bicycles and motorbikes](docs/vehicles_bikes.png)
![trucks and vans](docs/vehicles_trucks.png)
![tractors with each trailer](docs/vehicles_rigs.png)
![mounts](docs/mounts.png)
![riders on a horse, a war horse, a camel and a war wolf; a draft horse in harness and a pack donkey](docs/mounts_ridden.png)

### Mechs: power armour, combat mechs and titans

Three kits share the `hangar` atlas and one walking frame, `procibattle.mechframe`. They cover
three sizes: a suit a person wears, a war machine a pilot sits in, and a titan with a crew of
thousands. All the designs are invented.

`hangar` has armour paints with panel seams, rivets, chipped edges and grime:

- the colours are white, grey, olive, sand, navy, red, orange, black, teal, yellow, digital camo, snow
  and gold;
- the machine parts are a frame with lightening holes, hydraulic rods, rubber bellows, heat sinks,
  vents and joint caps;
- there are cockpit glass and glowing visors, sensor eyes, thrusters, reactor cores and an energy blade;
- the markings are unit numbers, warning stencils, a squad emblem, a medic cross, a kill tally and a
  shield face;
- the titan surfaces are hull plating, lit windows and hangar doors.

Every walker is a `Model` with `meta["rig"]`. The rig has its legs (two, four or six, or a tread
unit), its arms and their aim, the stride and the walk cycle. `mechframe.pose(m, feet=...,
arms=...)` solves each leg by two-bone inverse kinematics, so the feet land where you put them
and the soles stay level. `mechframe.walker_clips(m)` makes these clips from the same solver:

- `idle`;
- `walk` and `run`, with `speed` in m/s;
- `fire`, where the arms come up to aim and kick;
- `boost`, a jump on jets, for walkers that have them;
- `die`, which kneels and topples, sinks onto the legs, or slumps on the treads.

`mechframe.stand(m, ...)` poses one live instead, as a game has it this moment: how far through its stride, forwards
or backwards, the torso turned one way while the legs go another, each arm up or down with its recoil, crouched, in the
air, on uneven ground or on its way down.

`procibattle.mechbody` builds the bodies from one parametric humanoid, scaled from design units
to metres. You choose a head, shoulders, a back pack, weapons or hands, plain or reverse-jointed
legs, or treads. It also builds `multiped` hulls on four or six splayed legs, which walk in
diagonal pairs or in tripods.

- **`armour/suit`** (about 2.2 m):
  - trooper (a rifle);
  - heavy (a gatling arm, a power fist and a cannon over the shoulder);
  - scout (jump jets, an amber visor);
  - engineer (a drill, a claw and a crane pack);
  - medic (an injector, medic marks);
  - stealth (a hooded sensor head, a mast and an energy blade);
  - exo frame (an open roll cage with its pilot inside, and a `pilot` socket);
  - sentinel (a beam gun, a tower shield and a reactor pack).

  Sockets: `muzzle_l`/`muzzle_r` on guns and `grip_l`/`grip_r` on hands.
- **`armour/weapon`**: an autocannon, a rail rifle, a tower shield, a power fist and a lance,
  with `muzzle` and `grip` sockets. **`armour/dock`**: a lifting gantry, a weapons rack and a
  charging pod, each with a `suit` socket.
- **`mech/walker`** (7 to 15 m):
  - assault (a gatling, a cannon and missile pods);
  - striker (a blade, a shield, a reactor and jets);
  - bombard (two cannons, pods and a back cannon);
  - raptor (reverse-jointed legs, a chest cockpit);
  - strider (long legs, a sensor mast);
  - crab (four legs, a turret cannon);
  - spider (six legs, a beam turret);
  - crawler (a torso on treads, whose road wheels spin);
  - loader (a yellow work mech with claws and a crane).

  Every walker has a `cockpit` socket.
  `right`, `left` and `back` refit any but the many-legged ones: a rifle, gatling, cannon, beam, blade, shield, fist,
  claw or bare hand on each arm, and missile pods, a long cannon or nothing on the back.
  [Mechs at war](#mechs-at-war) has rules to go with them.
- **`mech/weapon`**: a gatling, a missile pod, a beam cannon, a blade and a shield. **`mech/gantry`**:
  a hangar bay with catwalks and umbilicals, a repair crane over a pit, and a drop pad.
- **`titan/colossus`** (50 to 240 m):
  - bastion (240 m, with a walled town of lit towers on each shoulder);
  - paladin (gold, with a great energy sword and a shield);
  - warden (four arms, a hooded head with three eyes);
  - seraph (wings of glowing vanes and a halo of drones);
  - ark (a walking city on four legs, with a spire, domes, a landing pad and a bow hangar);
  - drake (four legs, a long neck with a horned head, and a tail).

  Titans have window bands, belly hangars (`hangar_*` sockets) and a `bridge` socket. They walk
  slowly. The retile pass may add up to 48,000 triangles to a titan (`titans.RETILE_BUDGET`,
  four times the usual), so its hull plating repeats at a believable size. Most titans end up
  at 14,000 to 43,000 triangles. The bastion still reads as coarse in places; that is expected,
  as it is seen from far away.
- **`titan/wreck`**: a fallen titan's head, arm and hand, half sunk in broken ground with rubble
  and torn frame. Use them as set dressing for a battlefield.

The `scheme` parameter repaints any suit, walker, weapon or titan, for example to a team's colour.
`meta` has `height`, `crew`, `mech_class` (`power_armour`, `combat` or `titan`) and box colliders.

```python
from procibattle import assembly as asm, registry
suit = registry.build("armour/suit", "trooper", 3, scheme="navy")
clips = registry.get("mech/walker").clips("spider", 1)   # idle, walk, run, fire, die
walk = clips["walk"]                                     # 16 rigid frames, walk["speed"] in m/s
bay = registry.build("mech/gantry", "bay", 0)
spot = asm.socket_matrix(bay, "mech")                   # stand a mech here (its origin is between its feet)
```

```
python -m procibattle kit --kits armour,mech,titan --formats glb
python -m procibattle kit --kits titan --assets colossus --param scheme=red --formats glb
```

![the hangar atlas, textured and flat](docs/hangar_atlas.png)
![power armour: trooper, heavy, scout, engineer, medic, stealth, exo frame, sentinel](docs/armour_suits.png)
![armour weapons and docks](docs/armour_gear.png)
![combat mechs](docs/mech_walkers.png)
![mech weapons and gantries](docs/mech_gear.png)
![titans: bastion, paladin, warden, seraph, ark, drake](docs/titans.png)
![titan wrecks: head, arm, hand](docs/titan_wrecks.png)
![clips: a trooper walking, a spider walking, an assault mech firing, a paladin falling](docs/mech_clips.png)

#### Inside a titan

`walkable/titan` builds the decks inside a titan, one deck per variant. Each deck is a level you
can walk round, with a turbolift that joins it to the others:

- **bridge**: the command chair on a dais in front of a wide window, flight consoles, ops
  consoles and a holo table;
- **war_room**: a large plotting table with map walls;
- **weapons_control**: rows of fire-control stations facing a wall of plots, with lockers and
  ammunition;
- **mess_hall**: benches and the galley;
- **quarters**: bunk pods and suit racks;
- **medbay**: med pods, lab stations and a cryo pod;
- **head**: stalls, basins under mirrors, showers and suit racks;
- **engineering**: the reactor in a grated, hazard-ringed pit, engines, life support and fuel.

Every deck has a lift lobby at the stern, with the lift car open behind it. The `titan` parameter
(bastion, paladin, warden, seraph, ark or drake) sets the trim colour and the room size; the ark's
decks are the largest. `titan/chair` is the command chair on its own.

`meta["spots"]` has these keys:

- `lift`: the lobby, facing the bow;
- `car`: inside the lift (put the lift's controls here);
- `entrance`: the same as `lift`;
- `crew`: crew posts;
- on the bridge only, `chair` (the command seat) and `stand` (where someone who gets up from the
  chair stands, which is also `start`).

`meta["titan_deck"]` names the deck and lists every lift stop. A titan's `meta["decks"]` names
this asset. The ceiling and its lights are a part called `roof`, which you can leave out for a
cutaway. Andopy uses these decks for walking aboard a titan: you take the chair to pilot it, and
get up to walk the decks again.

```python
m = registry.build("walkable/titan", "bridge", 0, titan="warden")
m.meta["spots"]["chair"]               # [[x, y, z, yaw]]
m.meta["titan_deck"]["decks"]          # bridge, war_room, weapons_control, mess_hall, ...
```

![titan decks, ceilings off](docs/titan_decks.png)
![the bridge and the command chair](docs/titan_bridge.png)

### Cyber city

`cyber` is a neon night city on the 2 m grid. Floors are 3 m, over a 4.5 m street floor:

- `tower`: megablock, residential (balconies), corp_spire (glass, light strips, a drone pad),
  arcology (stepped tiers), stacked (offset blocks, wall AC units), pagoda (tiers with neon
  eaves). Params are `floors`, `width` and `depth` (in 2 m modules) and `signs`.
- `building`: shop_row, noodle_bar, capsule_hotel, clinic, arcade, garage, with `floors`,
  `width` and `signs`.
- `sign`: blade, bar, screen, holo (it spins), arrow, cross, billboard; `prop`: vending
  machines, holo kiosks, steam vents, AC units (the fan turns), antennas, dishes, bollards,
  barriers, trash, food carts, benches, street lamps, cameras (they pan), drone pads, water
  tanks, generators, cable poles.
- `vehicle`: hover car, taxi, bike, cargo van and delivery drone. The hull bobs (a `hover`
  clip), the drone's rotors spin, and `hover` sets the height.
- `street`: 8 m tiles (straight, crossing, t_junction, plaza, alley) of wet asphalt with
  glowing lane lines, raised sidewalks and drains; `meta["connects"]` lists their open sides.
- `walkway`: skybridge, maglev rail, pipe run (all chain on `end_a`/`end_b` over `length`),
  stairs.
- `block`: downtown, market, residential and industrial blocks as prefabs, with buildings on
  non-overlapping lots facing the streets, props on the sidewalks and hover traffic.

Every tower and building carries sockets for recipes: `roof`, `roof_fl/fr/bl/br`,
`wall_<f|b|l|r>_low/high`, `corner_fl/fr/bl/br` and `door`. Signs mount on their back, so a
recipe hangs one on any wall socket. Signs are a separate `signs` part and rooftop gear a
`roof` part, so a recipe can remove them. `recipes/neon_tower.json` adds a rooftop
billboard, a drone on its pad, a side screen and a kiosk to a residential tower.

```sh
python -m procibattle kit --kits cyber --assets tower --param floors=30 --seeds 0-3
python -m procibattle kit --kits cyber --assets block --variants downtown --param size=48 --formats glb,vox --vpm 8
```

![cyber city assets](docs/cyber.png)

![the six towers](docs/cyber_towers.png)

![downtown, market and industrial blocks](docs/cyber_blocks.png)

### Characters and items

`items` holds what characters carry and wear, each with sockets to hang it by:

- `melee`: sword, longsword, greatsword, dagger, katana, scimitar, axe, battleaxe, mace,
  warhammer, spear, halberd, club, baton, energy blade; `ranged`: short and long bows, crossbow,
  revolver, pistol, rifle, shotgun, smg, smart pistol; `shield`: round, kite, heater, tower,
  buckler, riot, energy; `magic`: staffs, wand, orb, tome; `tool`: pickaxe, shovel, hammers,
  wrench, saw, pitchfork, lantern, torch, fishing rod, frying pan, broom, hoe, watering can,
  sickle, shears, milk pail, tongs, mortar and pestle, herb knife and healer's bag;
  `resource`: ores, bars, smithed parts, coal, stone, clay, bricks, gems, seed sacks, crops,
  flour, feed, milk, eggs, wool, hides, leather, yarn, linen, butter, herbs, draughts and
  medical supplies (the [work](#work-resources-skills-tools-and-activities) resources).
- `consumable`: potions, food, scrolls, books, bottles, medkits, stims and rations;
  `treasure`: coins, piles, gems, gold bars, a ring, a crown, a goblet, a key, an idol, a
  chest (its lid has an `open` clip) and a data chip.
- `everyday`: a phone, coffee cup, shopping bag, tote bag, handbag, briefcase, umbrella (up or
  folded), newspaper, camera, bouquet, ice cream, lunchbox, teddy, balloon, toy windmill, gift, ball,
  clipboard, microphone and a school bag for the back.
- `mobility`: a walking stick, white cane, crutch and walking frame to hold, and a wheelchair, a sports
  wheelchair and a pushchair, each with a `seat` socket and a `roll` clip (its `speed` in m/s).
- `gear`: backpack, quiver and bedroll (on the back), pouch, satchel, canteen, holster and
  sheath (on the hip); `headwear`: hats, hoods, caps, helmets, a circlet, a headset, a visor and
  goggles; sun, bucket, bobble and party hats, a flat cap, a headscarf, a turban, a rain hood, a hair bow,
  headphones, earmuffs, a bike helmet, glasses, round glasses and sunglasses; and a crested helm, a visor
  helm and a horned cowl for heroes and villains. All have a `size` param (the head's width) so they fit any head.

Held items have a `grip` socket (their +Y runs from the hand toward the blade or head) and a
`hold` in their meta that tells a figure how to hold them; shields also have an `arm` socket,
worn items `back`, `hip`, `head` or `eyes`, and everything a `base` to stand on.

`characters` builds people from `procibattle.figure`: a rig of 17 rigid, pivoted parts (hips,
spine, chest, neck, head, and the arms and legs in three parts each), dressed and holding things.

- **Styles** (`style`): `realistic` (7.5 heads, 1.75 m), `stylized` (5.5 heads, 1.7 m, a bigger
  head, hands and feet) and `chibi` (2.4 heads, 1 m, a huge head with big eyes and mitten
  hands). `size` scales any of them; `body` is average, slender, broad, heavy or curvy.
- **Archetypes** (the variants): `fantasy` knight, guard, archer, mage, rogue, cleric,
  barbarian, peasant, merchant, blacksmith, miner, farmer, herder, apothecary, healer; `modern` civilian, worker, police, medic, chef,
  office, athlete, soldier; `western` cowboy, sheriff, outlaw, rancher, prospector, townsfolk;
  `cyber` netrunner, street samurai, corpo, punk, medtech, enforcer; `body` mannequin and
  underwear (bases to dress with recipes).
- The seed picks the details: colours, hair style and colour, beards, which hat, which weapon,
  extras (belts, capes, tabards, coats, aprons, pauldrons, ties, scarves, badges, pads and
  more). `skin`, `hair`, `hair_colour` and `face` (calm or expressive) fix them, and
  `armed=false` leaves the weapons and shield behind. `age` is in [People of every age](#people-of-every-age).
- **Sockets**: `hand_r`, `hand_l` (an item's `grip`), `arm_l`, `arm_r` (a shield's `arm`),
  `head` and `eyes` (headwear), `back`, `hip_l`, `hip_r` (gear), `overhead` (a marker or name
  tag) and `base`. A hand's hold follows its item: one-handed weapons at the ready, staffs, torches
  and tools upright, guns at a low ready, a shield across the body.
- **Clips**: idle, walk, run, attack (a swing, a shot or a cast, by the right hand's hold), hit
  and die, plus wave, cast or work where the archetype suits it, and the work clips
  (`figure.WORK_CLIPS`): mine, hoe, hammer, plant, tend, milk, shear, water, grind, stir, carry
  and push, given to the workers that do them. The seated clips (`figure.SEATED_CLIPS`) are
  ride and ride_fast (astride, hands on the reins) and sit. They put the origin at the seat,
  so a figure drops onto a mount's, a bike's or a chair's `seat` socket. `figure.clips(model, ["sneak"])` adds
  creeping along low for anybody. Frames share the model's meshes
  and only move parts, so they are cheap; the feet stay on the ground.
- **Moving through water and up walls**: with `moves=True` a character also gets
  `figure.MOVE_CLIPS`: swim (a crawl, lying on the surface at y 0), tread (shoulders just under
  it), swim_under (a breaststroke), dive (off an edge, not looping), ladder_up, ladder_down and
  ladder_idle (facing +Z, hands and feet on rungs 0.3 m apart), climb_wall, rope (hand over hand),
  hang and shimmy (gripping a ledge at the origin, hanging below it) and mantle (from hanging to
  standing on the ledge, 0.3 of the height in from it). The ones that travel carry their
  `speed` (m/s, scaled with the figure's height).
- **Sports**: `figure.SPORT_CLIPS` are bat_swing, forehand, kick, throw, shoot (a jump shot),
  dribble, slapshot, lift (squats with a bar) and board (riding sideways, for a board's `feet`
  socket). The one-shot clips carry `contact`, the frame where the ball is struck or let go. The
  modern kit's batter, tennis_player and hockey_player and golfer hold their gear from
  [Sports equipment](#sports-equipment); footballer, hooper, skater, lifter and athlete have the
  clips of their games.
- **Music**: `figure.PLAY_CLIPS` are strum, squeeze (an accordion), march_drum, fiddle, flute,
  horn, shake, keys and mallets standing, and keys_seated, drum (a kit), cello and harp seated
  (their origin at the seat, like sit). Every play clip loops 12 frames on the beat. A figure's
  `front` socket on the chest takes a strapped instrument. The fantasy kit's bard carries a lute;
  the modern kit's guitarist, drummer, marching_drummer, accordionist, horn_player and pianist
  play the instruments in [Instruments](#instruments).
- `meta["rig"]` names each bone with its parent and its Mixamo and Unity humanoid names, for
  retargeting. Characters export to glTF with their clips like any other asset.

Parameters reach the clips too (`asset.clips(variant, seed, **params)`), so a chibi knight
walks as a chibi in the GUI and in exports. A recipe can put more in the free sockets: for
example a dagger in a knight's empty left hand, which then swings with the hand in every clip:

```json
{"format": "procibattle.recipe/1", "name": "duelist",
 "base": {"asset": "characters/fantasy", "variant": "knight", "params": {"style": "chibi"}},
 "steps": [{"id": "off", "add": "items/melee", "variant": "dagger",
            "at": {"socket": "hand_l", "socket_of": "grip"}, "scale": 0.6}]}
```

```sh
python -m procibattle kit --kits characters --assets fantasy --param style=chibi --seeds 0-3
python -m procibattle kit --kits characters --assets cyber --variants punk --param body=heavy --param hair=mohawk
python -m procibattle kit --kits items --assets melee,shield --formats glb,vox
```

```python
from procibattle import figure
spec = figure.Spec("realistic", size=1.0, body="broad", seed=3)
look = figure.Look(skin="skin_tan", top="cloth_green", extras=[("cape", "cloth_red")],
                   headwear="hood", carry={"hand_r": ("items/melee", "sword")})
model = figure.build(spec, look)
clips = figure.clips(model, figure.BASE_CLIPS + ["wave"])
```

![the fantasy, modern, western and cyber archetypes, stylized](docs/characters.png)

![realistic, stylized and chibi (rows) with each body shape (columns)](docs/character_styles.png)

![a knight's walk, attack and death](docs/character_clips.png)

![items](docs/items.png)

### People of every age

![people in everyday clothes](docs/people_everyday.png)

Every character but the plain `body` has an `age`: toddler, child, teen, adult or elder. `default`
is the archetype's own. Ages have their own proportions (a toddler is four heads tall, a child's
limbs are shorter), faces, hair and gait: elders stoop a little and take shorter steps. A seed
keeps its clothes at any age. Those under age never carry weapons, whatever `armed` says, and
have no attack, hit or die clips. They get wave, cheer, skip and sit instead.

- **`characters/everyday`** (37): tshirt, hoodie, denim and leather jackets, smart_casual, suit, blouse
  and skirt, summer and evening dresses, dinner jacket, beach, winter coat, puffer jacket, raincoat, cardigan,
  dungarees, tracksuit, gym, pyjamas, festival, hiker, cyclist, shopper, commuter, student, teacher,
  barista, courier, reporter, singer, headscarf, turban, wheelchair, wheelchair_athlete, prosthetic_leg,
  prosthetic_arm and white_cane.
- **`characters/children`** (18): toddler, schoolchild, playground, stripes, dungarees, hoodie, summer_dress,
  raincoat, snow_day, footballer, party, dress_up (a cape and a mask), pyjamas, wheelchair, teenager, and
  village, frontier and neon_city for the other settings.
- **`characters/elders`** (12): cardigan, walking_stick, walking_frame, overcoat, housecoat, best_suit,
  gardener, angler, active, wheelchair, village_elder and frontier.
- **`characters/heroes`** (16): caped, masked, speedster, powerhouse, flyer, elemental, gadgeteer,
  mystic, armoured, street and veteran heroes, and the mastermind, overlord, trickster, brute and
  henchperson they face. The seed picks a colour scheme with its emblem. All the suits and emblems are
  invented.

- **`characters/farm`** (8): farmer, driver, farm_mechanic, dairy_worker, shepherd, picker, agronomist and
  beekeeper.
- **`characters/undersea`** (10): diver, research_diver, helmet_diver, harvester, sub_pilot, crew, engineer,
  marine_scientist, commander and cook. Divers have the swim, tread and swim_under clips. Their masks,
  hoods and helmets are `items/headwear` (dive_mask, dive_hood, dive_helmet), their fins are the `fins`
  extra, and `items/diving` has the tanks, rebreather, torch, sample case, catch bag and marker buoy.

![children and teenagers](docs/people_children.png)

![elders](docs/people_elders.png)

![heroes and villains](docs/people_heroes.png)

![farm workers](docs/people_farm.png)

![divers and the crew of an underwater base](docs/people_undersea.png)

`figure.Look` has the new parts for figures of your own: hair (fringe, swept, curly, afro, wavy,
braids, pigtails, dreads, cornrows, undercut, balding), skirts (`dress`, `long_skirt`, `gown`), extras
(jacket, lapels, hoodie, puffer, dungarees, trunks, gauntlets, boot_cuffs, utility_belt, high_collar,
necklace, lanyard, watch, fins), `eyewear`, `mask=("domino", "hero_red")` (or cowl or full), `emblem`, `socks`,
`sole`, `sandals` and `prosthetics=("arm_l",)`.

**Clips.** `figure.PEOPLE_CLIPS` are talk, sit_talk, phone, read, cheer, clap, point, shrug, think,
dance and skip. `figure.HERO_CLIPS` are hero_pose, hover, fly (lying forward, the origin at the
hips), dash, landing (out of the sky onto one knee), blast and slam; the last three carry `contact`,
the frame when it lands. `figure.BRAWL_CLIPS` are a fist fight, for a side-scrolling brawl: guard and
advance (standing and walking with the fists up), jab, cross, uppercut, high_kick, flying_kick (its
last frame is held till they land), grab and heave (up and over, to throw somebody behind), each from
the guard and back to it, the blows with their `contact`. `figure.clips_for(age, kinds)` keeps the clips
that suit an age.

![what people do, and what heroes do](docs/people_clips.png)

**Wheelchairs.** `figure.seat_in(model, chair)` sits a figure in an `items/mobility` wheelchair
and keeps it as one model. All of its clips then play seated; walk and run push the wheels round,
with the `speed` they really roll at.

**Crowds.** `people.crowd` picks who is about in a place, dressed for its weather: families whose
children share a skin tone with the grown-up they are with, groups of friends, and people on their own.
Each person is a plain dict with the asset, variant, seed and params to build, an `age`, a `clip`
that suits them, their `group` and whether they walk about. Nobody in a crowd is armed.

- Settings: town, station, office, park, beach, school, gym, festival, party, garden, village,
  frontier and neon. Weathers: clear, hot, rain and snow.
- `young` and `old` change the share of families and of elders.

```python
from procibattle import people, registry
for p in people.crowd(12, seed=3, setting="station", weather="rain"):
    model, clip = people.build(p), people.clips(p)[p["clip"]]
gran = registry.build("characters/fantasy", "mage", 2, age="elder")
```

```sh
python -m procibattle people station --weather rain --count 20 --seed 3
python -m procibattle kit --kits characters --assets everyday,children,elders --formats glb
```

![a town on a clear day, a school, and a station in the rain](docs/people_crowds.png)

### Work: resources, skills, tools and activities

`work` is the groundwork for activity packs: mining, smithing, farming, animal husbandry,
herbalism and healing, as plain data and a few helpers any game (RPG, survival, colony, factory)
can build on. Everything is in the standard library except the icons.

- **Skills**: `work.SKILLS` (each with a label, colour and description), levels 1 to
  `MAX_LEVEL` (30) from experience (`xp_for`, `level`), and `Skills`, a worker's xp per skill
  (`add` returns the new level on a level-up; `progress`, `to_dict`, `from_dict`).
- **Resources**: about 60 in `RESOURCES` (label, kind, value, skill, stack size, colour and the
  model to show: mostly `items/resource`), of kinds ore, bar, part, fuel, stone, seed, crop, food,
  herb, animal, cloth, potion, medical and gem. The herbs are invented: redleaf, bluecap,
  moonpetal, bitterroot and emberbloom.
- **Tools**: `TOOLS` gives each tool (an `items/tool` variant) its skill and power.
- **Sources**: `SOURCES` are the rocks and herb patches to gather (the skill level and tool
  they need, what they yield, the strokes to break them and how long they take to come back), with
  rare extras in `SOURCE_RARE`. `gather(source, skills, rng, tool)` gives what one break yields
  (and the xp); `hits` says how many strokes it takes at a skill level.
- **Crops and animals**: `CROPS` grow through `CROP_STAGES` with watered time (`crop_stage`);
  `ANIMALS` are invented breeds (dappled cow, woolback sheep, speckled hen, tusked hog, shaggy
  goat) with their produce, the tool to take it, how often and what they eat.
- **Stations and recipes**: 17 `STATIONS` (smelter, forge, anvil, mill, oven, loom, churn,
  apothecary's bench, alembic, healer's table and more) and about 35 `RECIPES`
  (`recipe`, `recipes(station=, skill=, makes=, uses=)`).
- **Shops**: `shop(profession)` gives what a miner, blacksmith, farmer, rancher, apothecary or healer sells,
  at what price, and what they buy.
- **Inventory**: a bag of stacks (`add`, `take`, `count`, `has`, `room_for`, `can_craft`,
  `craft`, `worth`, `to_dict`); `craft` takes the inputs, gives the outputs and the xp.
- **Activities**: `activity(name)` gives the character clip, the sound per stroke, the loop to
  play nearby and the sound when it is done, for an activity (`mine`, `till`, `milk`, `forge`,
  `brew`, `treat`...), a station, a source, a recipe or an animal. `ANIMAL_CALLS` voices the animals.
- **Icons**: `icon(name, size)` draws a skill badge, resource or tool icon; `icon_sheet(size)` puts
  them all on one sheet with where each is.

```python
import random
from procibattle import work, sfx
skills, bag = work.Skills(), work.Inventory(capacity=20)
for _ in range(3):
    for k, n in work.gather("copper_vein", skills, random.Random(), tool="pickaxe").items():
        bag.add(k, n)
bag.add("coal", 2)
bag.craft("smelt_copper", skills)                 # ore and coal into a bar, xp to smithing
act = work.activity("anvil")                      # {"clip": "hammer", "sound": "anvil", "loop": "amb_forge", ...}
clang = sfx.make(act["sound"], seed=2)
```

![skill badges, resource and tool icons](docs/work_icons.png)

![resources and work tools](docs/work_items.png)

![miner, farmer, herder, apothecary, healer and blacksmith at work](docs/work_clips.png)

#### In the world: the `work` kit

`work.world_asset(name)` names the model of any source, crop, animal or station (`("work/rock",
"iron_vein")`); all are in the folk atlas with the characters and items.

- `work/rock`: the nine rock sources, ore showing in them (copper, tin, iron, silver and gold
  flecks, coal lumps, gem crystals, a clay bank), at `stage` whole, cracked or rubble.
- `work/herb`: the five herb patches; `picked=true` leaves cut stems until they regrow.
- `work/crop`: wheat, carrot, potato, flax and gourd at every stage of `work.CROP_STAGES`.
- `work/field`: tilled soil, `cells` x `rows` metres, `wet` or dry, `edged` with planks;
  `meta["cells"]` lists where crops go.
- `work/animal`: the five breeds on `procibattle.beast` rigs, with the clips idle, walk, run, eat
  (grazing, or pecking for the hen), attack, hit and die; `young` and (sheep) `shorn`.
  `meta["voice"]["call"]` is its call and `meta["gives"]` whether it has produce to take.
- `work/station`: the 17 stations. The work clip turns their wheels and millstones, pumps the
  forge's bellows, churns and presses; fuelled ones have a `fire` part when `lit`. Each has
  sockets `in` and `out` on its sides (for belts and hoppers), a collider and its `recipes`.

Every one has `meta["activity"]` (`work.activity`: clip, sounds) and `meta["spots"]["work"]`:
where a worker stands, `[x, y, z, yaw]` facing it. Creatures can graze too: `beast.GRAZE`.

```sh
python -m procibattle kit --kits work --assets rock --param stage=cracked
python -m procibattle kit --kits work --assets station --formats glb
```

![rocks by stage, herb patches, wheat through its stages, ripe crops and fields](docs/work_world.png)

![farm animals standing, walking and grazing](docs/work_animals.png)

![the work stations](docs/work_stations.png)

#### Factories: belts and machines (`factory`, the `factory` kit)

`procibattle.factory` keeps a factory on a grid of 1 m tiles: belts carry items forward, and machines
take them in from belts pointing into them and put what they make out of their front edge. It knows
nothing of drawing or engines, so any game can step it and draw it.

```python
from procibattle import factory
f = factory.Factory()
for t in [(0, 0), (1, 0), (0, 1), (1, 1)]:
    f.deposits[t] = "copper_vein"                       # ore in the ground
f.place("drill", 0, 0, factory.NORTH)                   # mines what it stands on
f.belt_line("belt", 0, 2, factory.NORTH, 2)             # to the furnace
f.place("furnace", 0, 4, factory.NORTH)                 # smelter recipes: ore and coal into bars
f.belt_line("belt", 0, 6, factory.NORTH, 2)
crate = f.place("crate", 0, 8)
hopper = f.place("hopper", 3, 4, factory.WEST)          # coal from the side
f.place("belt", 2, 4, factory.WEST)
for _ in range(4):
    hopper.take("coal")
for _ in range(1800):
    f.step(1 / 30)
crate.store                                             # {"copper_bar": 4, "stone": 2}
```

The pieces (`factory.PIECES`: label, tiles, build cost, what it does) are `belt` and `fast_belt`
(1.2 and 2.4 tiles a second), `drill`, `furnace` and `assembler` (2 x 2), and `crate`, `hopper`
and `splitter` (1 x 1). A furnace runs the smelter's recipes on whatever comes in. An assembler runs
one recipe you set (`piece.recipe`, from `factory.recipes_for("assembler")`: the anvil's,
workbench's, mill's, loom's, oven's and more). What a furnace or assembler can't use it passes on,
so stone from a drill goes through the furnace to the crate. A splitter sends items front, left and
right in turn. Items keep a gap on a belt and queue when the way ahead is full. A belt fed from one
side only is a corner (`f.shape(belt)`), and `factory.path_point(shape, s)` is where an item rides
on it. `f.made` counts what machines made; `to_dict()` and `Factory.from_dict()` save and load it.

The `factory` kit draws them in the folk atlas. `factory/belt` (belt, fast_belt; `shape` straight,
left or right) has its slats in a `track` part: slide or turn it by `meta["slat"]` times the belt's
progress to make it run. `factory/machine` covers all six machines, facing +Z with a yellow arrow at
the front, sockets `out` and `in_*`, and spinning joints (a drill's bit, an assembler's gears, a
splitter's paddle; a furnace's fire when `lit`).

Rails carry carts. `rail` tiles join the rails beside them into lines, with corners where a line
turns and ends where it stops (`f.rail_shape(rail)` says how to draw one). `f.add_cart(x, z, dir)` puts a
cart on a rail. It runs along its line at `factory.CART_SPEED` tiles a second and stops at the end. A
stopped cart loads what belts and machines hand onto its tile, and unloads into the machines and outgoing
belts beside it. An `auto` cart sets off again when it's full, when it has emptied itself, or when
nothing has come or gone for a while, so a line with a drill at one end and a furnace at the other runs
as a shuttle. A ridden cart (`cart.rider = True`) waits for `cart.push()`. `cart.position()` gives
`(x, z, yaw)`. `factory/rail` (`shape` straight or corner) and `factory/cart` (spinning wheels, `load`
0..1 heaping ore in the tub, `meta["seat"]`) draw them.

Belts can be stepped by another engine, a native one for big factories: `Factory(belts=engine)`.
The engine keeps the belts' items and moves them in `f.belt_order()`; the module doc lists what it
provides. `factory.demo(lines, length)` builds a sample works for trying and timing one.

![belts and fast belts, straight and turning; drill, furnace, assembler, crate, hopper, splitter](docs/factory.png)

For 2D games, `procibattle.sprites2d` draws the work and factory packs with every state they pass
through as rows of one sheet, beside their clips: rocks whole, cracked and broken, herbs grown and
picked, crops from seed to wilted, fields dry and wet, young and shorn animals, stations and furnaces
lit and unlit, belts straight and turning (running, 8 frames each), rails straight and corner, carts
empty, half and full (rolling). `sprites2d.sheet("factory/belt", "belt", "topdown", ppm=32)` gives
the image and its info, whose `states` say what each row was built with; pieces on the grid get four
map rotations, animals eight directions. A factory tile is 1 m, so `ppm` is the tile's size in
pixels. The engine exports use these for the two kits, and add the work icons:

```sh
python -m procibattle export --target pygame,godot --kits work,factory --views topdown,iso --topdown-tile 128
```

![2D sprites: belts running and turning, rails, a cart filling up, a rock mined out, wheat growing, a smelter, a sheep](docs/sprites2d.png)

### Creatures

The `creatures` kit has 35 monsters and animals in seven groups, all in the `folk` atlas, so one
texture covers a scene's characters, their items and the things they fight:

| asset | variants | body plan |
|---|---|---|
| `beast` | wolf, dire_wolf, fox, boar, bear, great_cat, giant_rat, lizard, drake | four legs (straight, digitigrade or sprawling), neck, head and jaw, a tail, a drake's wings |
| `bug` | spider, giant_spider, scorpion, beetle | thorax, abdomen, fangs or mandibles, pairs of three-jointed legs, pincers, a curled sting |
| `flyer` | bat, giant_bat, crow | membrane or feathered wings that flap; it hovers above its origin |
| `slime` | slime, slime_blue, slime_purple, ooze | three overlapping layers that wobble, hop and melt; eyes, a gem or a skull inside |
| `undead` | skeleton, skeleton_warrior, skeleton_archer, zombie, ghost | the characters' rig: bones in place of flesh, arms out in front, a legless robe |
| `humanoid` | goblin, goblin_archer, orc, orc_brute, troll, ogre | the characters' rig with pointed ears and tusks, holding items |
| `golem` | stone, mossy, ice, crystal | the characters' rig in chunks of rock, ice or crystal round a glowing core |

Every creature has the clips `idle`, `walk`, `run`, `attack`, `hit` and `die`: legs swing in a
gait that suits the body (a lateral walk and a trot for four legs, alternating tripods for six
or eight), the walking feet stay on the ground, and a dying body ends lying on it. The seed picks
the coat or shell, the size (within a few percent) and the weapons; `size` scales one and `coat`
sets its main material. Each model's meta has `walk_speed` and `run_speed` (metres a second that
match the clips at their frame rate) and `voice`: a foley sound and pitch for `alert`, `attack`,
`hurt` and `die`, lower for bigger creatures.

```python
from procibattle import registry, sfx
wolf = registry.build("creatures/beast", "wolf", seed=3, size=1.2)
clips = registry.get("creatures/beast").clips("wolf", 3, size=1.2)
name, pitch = wolf.meta["voice"]["attack"]
growl = sfx.make(name, seed=3, pitch=pitch)
```

`procibattle.beast` holds the body plans (`Quad`, `Bug`, `Flyer`, `Blob`, and `Biped` and
`Crawler` from [Alien worlds](#alien-worlds-species-wildlife-and-the-prehistoric-theme)) if you
want your own creatures: change any measurement or material of a spec and build it with
`beast.quadruped`, `beast.bug`, `beast.flyer` or `beast.blob`; `beast.clips` animates the
result. Any quadruped can also rear up onto its hind legs: `beast.clips(m, beast.UPRIGHT)`.

![every creature](docs/creatures.png)

![a wolf walking, a bear dying, a spider walking, a scorpion stinging, a bat hovering, a slime hopping, a skeleton swinging and a golem walking](docs/creature_clips.png)

### First-person weapons

![first-person weapons](docs/fps_weapons.png)

The `fps` kit puts the items kit's guns, bows, blades, staves and tools into a pair of arms for
first-person games. Each model is in view space: the camera sits at the origin looking down -Z,
with +Y up. Draw it with the camera's projection and no view matrix, after the world and with
the depth cleared, so it never clips into walls. `meta["fov"]` (65°) is the vertical field of
view it was framed for.

Blades and heads turn to show their flat. The hands hold on through every clip, and the forearms
follow the wrists, turning only part of the way, so a swing bends at the wrist.

| Asset | Variants | Clips besides idle, walk, draw, holster |
|---|---|---|
| `fps/gun` | pistol, revolver, smart_pistol, smg, rifle, shotgun, crossbow | `fire` (recoil; the shotgun racks its pump), `reload` (the magazine drops and a new one goes in, or rounds go in one by one), `aim` (to the sights; play it reversed to lower) |
| `fps/bow` | shortbow, longbow | `fire`: swing into line, draw, loose |
| `fps/melee` | sword, longsword, greatsword, dagger, katana, axe, battleaxe, mace, warhammer, spear, club, baton, energy_blade | `attack` (a cut, or a thrust for spear and dagger), `attack_heavy` (overhead), `block` |
| `fps/magic` | staff, crystal_staff, wand, orb | `cast` |
| `fps/tool` | torch, lantern, pickaxe, hammer | `attack` for the pick and hammer |
| `fps/fists` | fists | `attack` (right jab), `attack_heavy` (left), `block` |
| `fps/gear` | pistol, smg, rifle, shotgun, sniper, launcher, melee | a [loot weapon](#loot-weapons) (params era, rarity, level), held and animated as the variant above that suits it (`meta["pose"]`): a tribal hunting bow as a longbow, a cyber mono-blade as a katana |

The parts are `root` (sway and bob), then `weapon`, which holds `hand_r`, `hand_l`, `mag` and
`arrow`. The forearms `arm_r` and `arm_l` are their own parts. Guns have a `muzzle` socket and
`meta["flash_frames"]`, the fire frames that should show a muzzle flash. They also have their
fire rate and magazine size from `rpg`. Blades and tools have a `tip` socket, magic has a
`focus` socket where spells leave, and the torch and lantern have a `light` socket. `skin` and
`sleeve` are parameters; plate, chainmail and tech-suit sleeves come with gloves.
`meta["fists"]` has a 4x4 matrix for each hand, in its part: the middle of what it holds, +Y along
the handle and +Z ahead over the knuckles, to put finer hands (`hifi.hands`) in their place.

![clips](docs/fps_clips.png)

`render.first_person(model, atlas)` draws what the camera sees, as above.

### Dungeons

`procibattle.dungeon` makes layouts on a grid of 2 m cells, and the `dungeon` kit builds them.

- **Layouts** (the variants): `dungeon`, `crypt` and `prison` are rooms joined by 1-wide
  corridors (a spanning tree plus `loops`), with doors where a corridor meets a room: wood, iron,
  bars, a portcullis, an arch, or a secret door on a looped room. `sewer` has 3-wide tunnels
  with a sludge channel down the middle, bridged where it would cut the map. `cave` comes from
  cellular automata, with pools and chasms. `mine` has winding tunnels with rails, timber
  supports and side chambers.
- Every room gets a **theme**: throne, guard, storage, armory, barracks, prison, treasury,
  shrine, library, well, tomb, catacomb, ossuary, chapel, cells, interrogation, warden, cistern,
  junction, lair, grove, grotto, pool, camp, hoard, chamber, vein, depot or collapse. The theme
  decides the props and where they go: against a wall, in a corner, in the centre, in rows, or on
  the wall (torches, banners, chains). Corridors get torches and traps. Blocking props are only
  placed where every walkable cell stays reachable from the stairs, and never in a doorway.
- `Dungeon.to_dict()` is plain JSON: the grid (`#` rock, `.` floor, `~` water, `=` channel,
  ` ` chasm, `%` lava), each cell's room, the rooms, doors, features, start and exit. `ascii()`
  draws it, and `python -m procibattle dungeon` writes both, for 2D games or your own builder.

The kit, in the `dungeon` atlas (124 materials: dungeon and crypt walls, an ossuary, cave and mine
rock, sewer brick, flagstones, a checker, lava, runes, grates, bars, cobwebs, banners and more;
bars, cobwebs, portcullises and the bone and blood decals are cut-outs):

- Modular 2 m pieces: `floor` (tiles, and water, sludge, lava and chasm cells sunk with their
  sides), `wall` (stone, mossy, cracked, brick, crypt, ossuary, carving, alcove, cave, mine,
  sewer; `height`), `corner` pillars, `door` (its `open` clip swings, slides up or turns the
  wall) and `stairs` up and down.
- `prop`: 49 props, from barrels, beds and bookshelves to sarcophagi, cages, braziers, crystals,
  minecarts and spike traps. Props that give light have a `light` socket at the flame. Lids,
  cage doors, levers, spikes and plates move in a `work` clip.
- `room`: one furnished room of a theme, with a doorway and a corridor stub on its south
  side (`width`, `depth`, `density`, `style`).
- `dungeon`: a whole layout as a prefab. Its floors, walls and wall tops are merged meshes,
  with doors, stairs and props placed as instances. The rock between rooms is capped and
  skirted, so it reads as a solid block. Its meta has the layout under `map` and a socket at
  `start`, `exit` and each `room_<id>`.
- `cutaway` lowers walls to 1.2 m for top-down and iso cameras: `low` lowers every wall,
  `front` only the south and east walls of each room, the ones between you and the room in the
  iso view (azimuth 45). Doors in lowered walls are left open.

```sh
python -m procibattle dungeon --variants crypt,cave --seeds 0-3 --size 40 --print
python -m procibattle kit --kits dungeon --assets dungeon --variants prison --param size=32 --param cutaway=front
python -m procibattle kit --kits dungeon --assets room --variants armory,tomb --param width=6 --formats glb,vox
```

```python
from procibattle import dungeon
from procibattle.kits import dungeon as kit
d = dungeon.generate("crypt", seed=3, size=32, traps=0.1)
print(d.ascii())
model = kit.build(d, "crypt_3", cutaway="front")   # or registry.build("dungeon/dungeon", "crypt", 3)
```

![every layout, front walls cut away](docs/dungeons.png)

![a crypt with its walls up, the front cut away, and all walls low](docs/dungeon_cutaway.png)

![rooms by theme](docs/dungeon_rooms.png)

![walls, floors, doors, stairs and pillars](docs/dungeon_pieces.png)

![props](docs/dungeon_props.png)

![the dungeon atlas, textured and flat](docs/dungeon_atlas.png)

### Interiors and dungeon entrances

The `interior` kit furnishes the insides of buildings and builds the way down into a dungeon.
It uses the `dungeon` atlas, which also has plaster, daub, leaded windows, weathered boards,
fieldstone and grass, so a house, its cellar and the dungeon under it share one texture.

- Modular pieces on the 2 m grid, floors at y = 0 and walls facing +z: `floor` (planks, oak,
  flagstone, fieldstone, cobble, dirt, checker, hay), `wall` (plaster, timber framing over daub,
  stone, log, panelled, brick; `opening` puts a window, a door with an `open` clip, or an arch
  in it), `ceiling` (beamed, plaster, planks), `stairs` (a wooden flight up one storey, a
  ladder, a flight down) and `fireplace` (hearth, cooking with a pot on a crane, grand with a
  mantel; a `light` socket at the fire).
- `furniture`: 21 pieces: a bar counter, a bottle shelf, long and round tables, stools, pews, a
  lectern, an anvil, a forge, a cupboard and a wardrobe (their doors open), a rug, a
  chandelier, a keg rack, a display counter, a dresser (its drawers slide), a workbench, a goods shelf, a grindstone
  (its wheel turns), a quench tub and a cradle (it rocks). Wall pieces have their back on z = 0.
  Rooms also use the dungeon kit's tables, chairs, benches, beds, chests and barrels.
- `room`: a furnished `tavern`, `cottage`, `shop`, `smithy`, `chapel` or `bedroom`, its door in
  the south (+z) wall. Furniture goes against the walls and round tables, without overlaps,
  keeping the doorway and the front of the hearth clear. `meta["spots"]` says where people go:
  the `keeper` (behind the bar or counter, or at the altar), `seats` (each facing its table),
  `beds`, `work` (at the anvil), the `hearth` and the `door`. Walls carry box colliders, and
  `width`, `depth` and `cutaway` work as in the dungeon kit; with `cutaway` `none` the room has
  its ceiling, a door that opens and, in the tavern and chapel, a chandelier.
- `entrance`: the way down: a `cave` into a rocky hill, a `crypt` mausoleum with a gate, a
  grassed `barrow` between standing stones, a `mine` adit with a timber portal and props down
  the tunnel, a `cellar` hatch in a plank floor, `ruins`, a sewer `culvert` behind a grate that
  lifts, and a broken `tower`. Each is a flight from the `mouth` socket on the ground down 3 m to
  the `inside` socket at its foot, which faces where a dungeon's start goes. `meta["path"]` is
  the line to walk; the flight has headroom all the way down.

```sh
python -m procibattle kit --kits interior --assets room --variants tavern,chapel --param cutaway=none --formats glb
python -m procibattle kit --kits interior --assets entrance --formats glb
```

```python
from procibattle import registry
tavern = registry.build("interior/room", "tavern", 2, cutaway="none")
keeper = tavern.meta["spots"]["keeper"]          # [x, y, z, facing]
cave = registry.build("interior/entrance", "cave", 0)
print(cave.meta["sockets"]["inside"]["pos"])     # [0.0, -3.0, -5.0]
```

![rooms: tavern, cottage, shop, smithy, chapel, bedroom](docs/interior_rooms.png)

![entrances: cave, crypt, barrow, mine, cellar, ruins, culvert, tower](docs/entrances.png)

![furniture and fireplaces](docs/interior_furniture.png)

![walls (plain, window, door), floors, ceilings and stairs](docs/interior_pieces.png)

### Walkable buildings

The `walkable` kit builds whole buildings you can go into: every storey furnished, joined by
stairs, with doors that open. It works in two steps, and the first one is plain data:

- `procibattle.plan` lays a building out on the 2 m grid. A plan has a footprint, its storeys
  (each with a height), the rooms on each storey (rectangles of cells, each of a kind), the doors
  between rooms and the one to the outside, the windows, and the links between storeys: a
  `straight` flight (with an approach cell in front and a landing past its top), a `spiral`
  stair in a 2 x 2 shaft (spirals stack, one storey over the next), or a `ladder`. A link cuts
  a hole in the floor above it. Stairs go next to walls and prefer to come up in a passage
  (a corridor, landing or hall), not a bedroom. `plan.generate(program, seed)` gives the
  same plan for the same seed, checks every room can be reached from the front door, and
  `plan.ascii(floor)` draws a storey as text. A program names the footprint size, the
  storey heights, the link and each storey's layout: `split` (rooms by area), `corridor` (a
  corridor down the long side, two cells wide in wide buildings, rooms off both sides) or
  `single`.
- `walkable.build(plan, style, seed)` turns a plan into a model: a foundation, per storey a
  floor (with its holes), outer walls with windows, inner walls, doors (`f0_door_1`... joints
  that swing open, with `clips`), rails round the holes, a beamed ceiling, the stairs, each
  room furnished by the interior kit (furniture keeps clear of doors, stairs and the way
  through), and a roof. Parts are named by storey (`f1_walls`, `f1_room3/...`), so
  `cutaway_floor` leaves out the storeys above one, the roof and that storey's ceiling.

`walkable/medieval` has a `cottage`, a three-storey `townhouse` (a shop under two floors of
rooms), a `tavern` (the hall and kitchen downstairs, bedrooms off a corridor upstairs), a
`smithy`, a `chapel`, a four-storey `watch_tower` with a spiral stair, a `longhouse`, a `barn`
(a hay loft up a ladder), a `market_hall` (an open arcade of stalls under a hall), a `windmill`
(its sails turn) and a `watermill` (its wheel turns in a race). `floors` overrides
the number of storeys and `furnished` false leaves the rooms empty. `meta` holds the plan,
the storeys (`y`, `height`, part prefix), the rooms (kind, rectangle in metres, their own
spots), the doors (part, rooms, position), the links (with points at their foot and top) and
`spots` for the whole building: `entrance` (outside the front door, facing in), `keeper`,
`seats`, `beds`, `hearth` and `work`. `nav.from_model` sees every storey as one grid: the
stairs connect them, and the tests walk from the door to every room.

```sh
python -m procibattle kit --kits walkable --variants tavern,watch_tower --formats glb
python -m procibattle kit --kits walkable --variants townhouse --param cutaway_floor=1 --formats glb
```

```python
from procibattle import nav, registry
from procibattle.kits import walkable

inn = registry.build("walkable/medieval", "tavern", 3)
grid = nav.from_model(inn)                       # every storey, stairs between
route = grid.path(inn.meta["spots"]["keeper"][0][:3], inn.meta["spots"]["beds"][0][:3])
upstairs = walkable.cutaway(inn, 1)              # for a camera looking down into storey 1
print(walkable.plan_for("medieval", "tavern", 3).ascii(1))
```

![walkable buildings: cottage, townhouse, tavern, smithy, chapel, watch tower](docs/walkable.png)

![cut away: the tavern's two storeys, the townhouse's shop and rooms, the watch tower, the chapel](docs/walkable_cutaway.png)

![the tavern's walk grid, ground floor and upstairs: a route from the door to a bed](docs/walkable_nav.png)

Plans can go down as well as up: a program's `basements` are storeys below ground (`b1_`,
`b2_`... in part names, levels -1, -2 for `cutaway_floor`), and `deck` puts an open roof walk
with battlements on top. Doors come in kinds: a `door`, an `arch`, an `open` gap, a `gate`, a
`secret` door (it looks like the wall, a bookcase on one side, and swings like any door) and a
door of `bars` (into cells). A treasury always hides behind a secret door.

### Castles

The `castle` kit puts walkable buildings together into a castle you can walk all through, in
the rustic atlas so it matches the village round it. Its site is the same 2 m grid: a curtain
wall round a bailey, a 2 m wall walk along its top with battlements outside and a low wall
inside, towers at the corners (and in the middle of some walls) that stand out from the wall,
a gatehouse in the front wall and the keep at the back of the bailey with its door toward the
gate. Storeys are 3.5 m, so the wall walk (7 m up) is level with the towers' second storey,
and the towers have doors onto it; the gatehouse's roof joins the walks either side.

- **Towers**: three storeys on a spiral stair and a deck with battlements, a guardroom at the
  foot (its door on the bailey), armouries, barracks and stores above.
- **Gatehouse**: a gate passage between two guardrooms, with a portcullis (a joint that slides
  up) behind the outer arch and two gates (joints that swing in); the winch room over it and a
  deck on top.
- **Keep**: the `keep` (a great hall, kitchen and store; then a solar, chapel, bedroom and the
  treasury; then barracks, armoury and study; a deck with battlements) or a square
  `tower_keep`. Under it, cellars and a guardroom, and under them the dungeon: cells behind
  doors of bars, an interrogation room and another guardroom.
- **Secret passages**: the treasury is behind a secret door, and a secret door in the cellars
  opens on a tunnel that runs out under the walls to a ladder and a trapdoor in the ground
  outside the castle.
- **The bailey**: walkable medieval buildings (a chapel, smithy, barn, longhouse, tavern,
  market hall...) with their backs to the walls and their doors on the yard, a cobbled way
  from the gate to the keep, and a clear way on foot from the gate to every door.

`castle/castle` comes as a `fort` (a tower keep, four towers, two buildings), a `castle` (the
hall keep, a fifth tower in the back wall) and a `fortress` (bigger, seven towers, six
buildings); `yard` false leaves the bailey empty. `castle/keep` (`hall`, `tower`),
`castle/tower` and `castle/gatehouse` build the pieces alone. Parts are grouped by component
(`keep/f1_walls`, `tower2/f2_door_3`, `gate/f0_portcullis`, `yard1_smithy/f0_walls`) and named
by storey, so `cutaway_floor` works across the whole castle, down to -2 for the dungeon.
`meta` has the `site` (its grid, the wall-walk cells, the cobbled way), the `components`
(their cells, position, turn, storeys and doors), every `room` in castle space (kind, level,
rectangle, whether it is reached by climbing), the `gate` parts, the `secret` doors and tunnel
(its cells, the ladder's foot and top, the hatch) and `spots` in castle space: `entrance`
(outside the gate), `guard` (posts along the wall walks), `keeper` (the throne), `loot`,
`prisoner`, `beds`, `seats`, `work`... `clips` opens every door, the gates, the portcullis and
the hatch. The tests walk from outside the gate to every room, every guard post on the walls
and down to the cells.

```sh
python -m procibattle kit --kits castle --variants castle --formats glb
python -m procibattle kit --kits castle --variants fortress --param cutaway_floor=-1 --formats glb
```

```python
from procibattle import nav, registry
from procibattle.kits import castle

fort = registry.build("castle/castle", "fort", 7)
grid = nav.from_model(fort)
route = grid.path(fort.meta["spots"]["entrance"][0][:3], fort.meta["spots"]["prisoner"][0][:3])
lay = castle.layout("fortress", 2)               # the site as data, before any mesh
```

![castles: fort, castle and fortress, and the castle from behind](docs/castle.png)

![the castle cut away: the ground floor, the wall walks, the cellars and tunnel, the dungeon](docs/castle_cutaway.png)

![the pieces: gatehouse, wall tower, the keep and its dungeon](docs/castle_parts.png)

### Modern buildings: offices and flats

`walkable/modern` builds modern buildings you can walk through, from the cellar-less ground
floor to the roof. The plans come from `procibattle.floorplan` and are laid out the way such
buildings usually are:

- **A core** at the back of the middle: a switchback stair (two flights round a half landing,
  stacked up every storey), lift shafts, and in offices the toilets.
- **A corridor** across the building in front of the core.
- **The rest of each storey** around them:
  - in offices: an open office (open to the corridor and full of desk pods), meeting rooms
    behind glass, private offices and a break room;
  - in flats: each flat with its own door off the corridor, a living room (with a kitchenette,
    or a separate kitchen in bigger flats), bedrooms, a bathroom and often a balcony you can
    step out onto.
- **The ground floor:** a lobby behind glass doors on the front (a reception desk, or
  mailboxes in flats) with shops, a cafe, a mail room or flats on either side.
- **The roof:** a parapet, solar panels, plant and a stair head with a door out.

The variants are:

| Variant | Storeys | Lifts | Floors above the lobby |
|---|---|---|---|
| `office_block` | 2 to 3 | 1 | offices |
| `office_tower` | 5 to 8 | 2 | offices |
| `apartment_block` | 3 to 5 | 1 | flats |
| `walkup` | 3 to 4 | none | flats |
| `mixed_use` | 3 to 5 | 1 | flats, with shops and a cafe at street level |

Offices have curtain walls; flats have brick, buff brick, render or cladding, the same all the
way up. Everything is in the `modern` atlas: carpets, tiles, terrazzo and parquet; painted
walls and ceiling tiles with light panels; flush, glass and lift doors; upholstery, bedding,
screens, whiteboards and art; kitchen and bathroom fittings.

The lifts work. Each car is a part that slides up its shaft (a `slide` joint on `y`), and each
lift door is a pair of leaves that slide apart. `meta["lifts"]` gives each car's part, its
place, the height of every stop and the door parts at each stop, so a game can call a lift and
ride it. The rest of the meta is the walkable kit's: plan, rooms, doors, links, floors and
spots. The spots are `entrance`, `work` (a desk or worktop), `seats`, `beds` and `keeper` (the
reception desk or a counter). `cutaway_floor` opens up any storey, and `procgen.nav` /
`nav.from_model` walks all of it, stairs included. Every piece of furniture is also an asset of
its own: `modern/furniture`.

```python
from procibattle import floorplan, registry
from procibattle.kits.walkable import cutaway

p = floorplan.generate("office_tower", seed=2)       # just the plan: print(p.ascii(1))
m = registry.build("walkable/modern", "apartment_block", 4)
lift = m.meta["lifts"][0]                            # {"car", "stops", "doors", ...}
second = cutaway(m, 1)                               # the first floor up, opened from above
```

```sh
python -m procibattle kit --kits walkable --assets modern --variants office_tower,walkup --formats glb
python -m procibattle kit --kits modern --formats glb                     # every piece of furniture
```

![modern buildings: an office block, an office tower, an apartment block, a walk-up, shops with flats over them](docs/modern.png)

![inside: an office lobby and an office floor, flats, a walk-up, shops and a cafe, the roof](docs/modern_cutaway.png)

![modern furniture](docs/modern_furniture.png)

### Cyber megablocks

`walkable/megablock` builds a hundred-storey cyberpunk megabuilding as a game level. A whole
tower would be millions of triangles, so it is built a few storeys at a time: `level` is the
first storey and `span` how many; the plan of every storey comes from the seed, so the same
seed always gives the same storey whichever slice is built. The footprint is 48 m square, the
same at every storey:

- **The core** in the middle: two switchback stairwells, express lifts (they stop only at the
  street, the sky lobbies and the roof), local lifts in each zone, a service room.
- **Corridors and galleries** round the core, with rooms off them.
- **Atriums:** where malls, habs or capsule storeys are stacked, the middle opens into a shaft
  several storeys high, ringed by galleries with neon rails and crossed by bridges. Malls are
  joined by escalators.
- **Storey kinds:**
  - `street`: a concourse behind a canopy and signs, shops, security;
  - `mall`: shops, food stalls, bars, arcades, clinics;
  - `sky_lobby`: every 14 to 26 storeys, with bars, noodle bars, a gym and glass doors out to
    skybridge stubs;
  - `hab` (flats), `capsule` (capsule rooms), `clinic` (wards, surgery, labs), `server` (rows of
    racks and cooling), `hydro` (grow racks), `office` and `penthouse`;
  - the roof: stair heads, plant, masts and a landing pad (`spots["pad"]`).

The variants are:

| Variant | Storeys | Malls | Mostly |
|---|---|---|---|
| `arcology` | 90 to 110 | 3 | flats, with clinics, server farms, farms and offices; penthouses on top |
| `hab_stack` | 80 to 100 | 2 | flats and capsules |
| `corp_spire` | 100 to 120 | 2 | offices and server farms; penthouses on top |
| `vertical_slum` | 70 to 95 | 4 | capsules and flats, no curtain walls |

Storeys are 3 m, the street 4.5 m, malls 4 m and sky lobbies 4.5 m. `meta["megablock"]` gives
the whole tower: `storeys`, the `kinds` of each, `ys` and `heights`, `sky_lobbies`, `zones`,
`atriums`, `express_stops` and the pad. `storey_at(variant, seed, y)` finds the storey at a
height, so a game can build what the player is near and drop the rest.

The lifts work as in modern buildings, across the whole tower: a car is built if its run passes
through the storeys built, sitting at its stop nearest them (`base`), and its `slide` joint runs
from the lowest stop to the highest relative to that. `meta["lifts"]` gives each car's `stops`
(heights), `floors` (storeys) and the doors at the stops built. Everything else is the walkable
kit's meta: rooms, doors, links, spots (`entrance`, `work`, `seats`, `beds`, `keeper`, `pad`),
and `procgen.nav` walks it.

`megablock/shell` is the same tower from outside, in the `neon` atlas, a few thousand
triangles: facades by storey kind (shopfronts, panels, glass, balconies, slum cladding), neon
bands and corner strips, signs, AC units, sky-lobby ledges, skybridge stubs and a roof with
the pad, masts and a billboard. It has `roof` and `door` sockets and the same footprint and
storey heights as the walkable storeys, so a game can show the shell and swap in storeys as
the player goes inside. The `cyber/block` asset has an `arcology` variant with a megablock
shell in the middle of the block (`meta["megablock"]` names its variant and seed). Every piece
of furniture is also an asset of its own: `megablock/furniture`.

```python
from procibattle import megaplan, registry
from procibattle.kits import megablock

p = megaplan.generate("arcology", seed=3)          # the plan of every storey
p.meta["kinds"][37]                                # 'capsule'
m = registry.build("walkable/megablock", "arcology", 3, level=36, span=3)   # storeys 36 to 38
f = megablock.storey_at("arcology", 3, y=120.0)    # the storey at 120 m
shell = registry.build("megablock/shell", "arcology", 3)
```

```sh
python -m procibattle kit --kits walkable --assets megablock --variants corp_spire --param level=40 --param span=2 --formats glb
python -m procibattle kit --kits megablock --assets shell --seeds 0-3 --formats glb
python -m procibattle kit --kits cyber --assets block --variants arcology --formats glb
```

![four megablocks from outside: an arcology, a hab stack, a corporate spire, a vertical slum](docs/megablock.png)

![storeys: the street, a mall, flats round an atrium, capsules, a server farm, hydroponics, a clinic, a sky lobby, offices, the roof](docs/megablock_storeys.png)

![megablock furniture](docs/megablock_furniture.png)

### Pyramids and tombs

`tomb/pyramid` and `tomb/tomb` build ancient desert tombs as game levels, inside and out:

| Variant | Size | Inside |
|---|---|---|
| `stepped` | 54 to 62 m square, 5 or 6 tiers of 6 m | entered at the foot; a descending passage, a pit chamber, a burial chamber up an ascending passage, a false chamber, a treasury |
| `smooth` | 62 to 70 m square, about 40 m high, cased in white limestone | entered 6 to 9 m up the front face by a stair; the same, deeper |
| `great` | 82 to 90 m square, about 55 m high, most of its casing gone | a grand gallery (a sloping hall 8.4 m high with a corbelled roof), granite plugs, often a robbers' tunnel, more traps |
| `rock_cut` | a cliff 12 or 15 m high | a door in the cliff, descending passages, a well shaft with a plank bridge, a pillared hall, a turn, the burial chamber and side rooms |
| `mastaba` | a bench 5 m high | a chapel with a false door, a sealed statue room, a stairway down to the burial chamber |
| `sunken` | a stair cut down into the sand | sealed doors, an antechamber, the burial chamber, an annex, a treasury |

Rooms are carved out of solid stone on a 2 m grid, and the ways between storeys are sloping
passages (3 m up over 6 m) whose roofs follow their floors. Doors are stone slabs that slide,
portcullis slabs that drop, secret doors (a turning piece of wall), plastered seals that have to
be broken, and granite plugs jammed into a passage. The traps are pits under trapdoors, floor
spikes, darts from both walls, a swinging blade, a dropping block and a boulder that drops from
the roof and rolls down a slope. `meta["traps"]` gives each trap's trigger rectangle, parts and
joints (plus `emitters` for darts and a `path` for the boulder).

The outsides are cut to fit: the faces of a pyramid have holes where its passages come out
(the robbers' tunnel too), and the stair runs up to the real entrance. `casing` says how much
of a smooth pyramid's casing is left (from the top). `meta["chambers"]` names the rooms that
matter (burial, antechamber, gallery, pit, false, treasury...). Spots are `entrance` (outside,
in front of each way in), `burial`, `loot` and `guard`. `cutaway(model, level)` takes away the
outside, the storeys above `level` and the roofs of the slopes. `procibattle.tombplan` makes the
plans. `tomb/outside` is the outside alone, a few thousand triangles, and every piece of
furniture is an asset of its own: `tomb/furniture` (sarcophagi, canopic chests, statues,
shrines, funerary beds, model boats, chests of gold...).

```python
from procibattle import registry, tombplan
from procibattle.kits import tomb

p = tombplan.generate("great", seed=2)           # the plan
m = registry.build("tomb/pyramid", "great", 2)   # the whole pyramid
burial = m.meta["spots"]["burial"][0]            # [x, y, z, yaw] by the sarcophagus
look = tomb.cutaway(m, 0)                        # opened up at ground level
```

```sh
python -m procibattle kit --kits tomb --assets pyramid --variants great --seeds 0-3 --formats glb
python -m procibattle kit --kits tomb --assets tomb --param cutaway_floor=0 --formats glb
```

![three pyramids, a rock-cut tomb, a mastaba and a sunken tomb](docs/tomb.png)

![the same, cut away to show the passages and chambers](docs/tomb_cutaway.png)

![tomb furniture](docs/tomb_furniture.png)

### Shopping malls

`walkable/mall` builds shopping malls you can walk through, furnished, with their car parks,
in their own `mall` atlas. The plans are on the same 2 m grid as every walkable building:

| Variant | Storeys | What |
|---|---|---|
| `strip` | 1 | a row of 5 to 8 shops along a covered walkway on posts, an anchor store (a supermarket or a discount hall) at one end and maybe a smaller one at the other, a service corridor behind, a fascia of lit signs |
| `indoor` | 2 | about 80 x 34 m: a concourse under skylights, a centre court with a fountain and a void over it, shops either side with service corridors behind, anchor stores at both ends, a cinema upstairs, a food court, escalators, fire stairs, lifts, toilets, a security office |
| `abandoned` | 2 | the indoor mall gone to ruin |
| `dead_strip` | 1 | the strip gone the same way |

- **Shops:** fashion, shoes, electronics, phones, toys, books, a jeweller, sports, gifts, a
  salon, an amusement arcade and a cafe indoors; takeaways, a laundromat, a salon, a nail
  bar, a bargain shop, a pharmacy, a pet shop and a video rental on the strip. Each is
  furnished for its trade, often with a stockroom behind, and its front is a glazed
  storefront (or an open one) with a lit sign on the fascia.
- **Anchors:** a supermarket (checkouts by the doors, aisles of gondolas, produce stands,
  chillers), a department store (rails, cases, mannequins), a discount hall, and a cinema
  upstairs (a lobby with a box office and snacks, two screens with rows of seats). Each has
  its own doors to the car park and a dock at the back.
- **Getting about:** the escalators take four cells to climb a storey (about 30 degrees), so
  `procgen.nav` and the level export walk straight up them. The two fire stairs are
  switchbacks, and the lifts work as in modern buildings (`meta["lifts"]`).
- **Outside:** a car park in front with marked bays, lamps, trolley bays and a pylon sign; an
  entrance canopy and the anchors' signs on the indoor mall; a service apron with dumpsters
  behind; a flat roof with plant and glazed lanterns over the skylit rooms. Pass
  `outside=False` to leave it all off.
- **Decay:** `decay` (0 to 1; -1 takes the variant's own) runs any mall down. Shops close:
  the indoor ones behind roller shutters and the strip's behind boards, and the rest stand
  empty. An anchor is gutted. The glass is broken (a cut-out material), the floors are grimy,
  the ceiling tiles are stained or gone, the lights are dead, the walls are stained, and the
  outside walls may be covered in graffiti. Rooms are thinned out and littered with debris,
  fallen tiles, puddles, weeds and dumped trolleys. Encounters in a dead mall come from the
  `dead_mall` pool (zombies, rats, spiders, slimes, thugs), and the level export gives it wind
  and dungeon music.

Brand names on the signs are invented from syllables. `meta["mall"]` gives the `shops` and
`anchors` (room id, kind, storey), the centre `court`, the `void`, the `food_court`, the
`escalators` and the `decay`. `procibattle.mallplan` makes the plans. Every piece of
furniture is also an asset of its own: `mall/furniture` (gondolas, checkouts, chillers,
clothes rails, a fountain, food counters, cinema seats, kiosks, trolleys, a pylon sign,
debris...).

```python
from procibattle import levelpack, mallplan, registry

p = mallplan.generate("indoor", seed=2)
print(p.ascii(1))                                        # the upper storey
m = registry.build("walkable/mall", "abandoned", 2)      # a dead mall
m = registry.build("walkable/mall", "strip", 5, decay=0.4, outside=False)
levelpack.write(registry.build("walkable/mall", "indoor", 3), "out/mall", engine="godot", level=4)
```

```sh
python -m procibattle kit --kits walkable --assets mall --variants indoor,abandoned --seeds 0-2 --formats glb
python -m procibattle level walkable/mall dead_strip --seed 3 --engine web --out out/dead_strip
```

![a strip mall, an indoor mall, an abandoned mall and a dead strip](docs/mall.png)

![inside: both storeys of an indoor mall, an abandoned one and a strip](docs/mall_inside.png)

![mall furniture](docs/mall_furniture.png)

### Schools

`walkable/school` builds schools you can walk through, furnished, with their grounds, in
their own `school` atlas. Every school is a long block round a corridor two cells wide, with
a band of rooms four cells deep on either side. The gym (or hall) is at the west end, the
cafeteria and kitchen at the east end with the library over them, and the main entrance is in
the middle of the south front:

| Variant | Storeys | What |
|---|---|---|
| `elementary` | 1 | classrooms with table groups, cubbies, reading rugs and alphabet friezes, kindergarten rooms, art, music, a computer lab, a library, a multipurpose hall with a stage; a fenced playground behind |
| `middle` | 2 | rows of desks, science labs, art, music, computers, lockers down the corridors, a gym two storeys high, locker rooms, the library upstairs; an outdoor court behind |
| `high` | 2 | bigger: labs, a workshop, a band room, an auditorium with a stage (two storeys high), plus all of the middle school |
| `college` | 3 | seminar rooms, a raked lecture hall, labs, faculty offices, a student lounge, a cafe, a study hall, a dance studio over the sports hall; a quad of lawns, paths, trees and benches behind |
| `abandoned` | 2 | the high school gone to ruin |

- **Every school:** the front office (with a counter), the principal's office, the nurse
  (cots, a cabinet), a staff room, toilets, stores. Each multi-storey school has two fire
  stairs (switchbacks) and a lift.
- **Tall rooms:** the gym, the auditorium and the lecture hall are two storeys high. Over each
  is a room with no floor (`gym_void`, `auditorium_void`, `lecture_void`; `schoolplan.VOID_ROOMS`)
  with high windows.
  - The gym has court lines, a hoop at each end, bleachers, a scoreboard, mats and a ball cart.
  - The lecture hall's tiers rise 0.3 m at a time, with an aisle up one side, so you can walk
    up them.
- **Outside:**
  - in front: a drop-off kerb, a car park with lamps, the flag, a sign with the school's name
    and a yellow school bus (now also `city/car` `school_bus`);
  - over the main doors: a canopy with the name;
  - behind: a playground (a climbing frame, a slide, swings, a sandpit, hopscotch), an outdoor
    basketball court with bike racks and picnic tables, or a college quad;
  - beyond the lawn (middle, high and college): the school's sports field, a running track
    round an American football field with soccer goals under the goal posts (`sports/field`
    `school_field`; a college's has league stands). `fields=False` leaves it off, and
    `meta["school"]["field"]` gives where it is.

  Pass `outside=False` to leave it all off.
- **Decay:** `decay` (0 to 1; -1 takes the variant's own) runs any school down:
  - the glass is broken, the floors grimy, the ceiling tiles stained and the lights dead;
  - the walls are stained, and the outside may be covered in graffiti;
  - desks are toppled, and rooms are littered with debris, puddles and weeds.

  A dead school's encounters come from the `dead_school` pool (zombies, ghosts, rats, spiders,
  slimes, thugs), and the level export gives it wind and dungeon music.

School names are invented from syllables. `meta["school"]` gives:
- the `level`;
- the `classrooms` and `offices` (room id, kind, storey);
- the `gym`, `cafeteria`, `library` and `big_room`;
- the `cores` and the `decay`.

`procibattle.schoolplan` makes the plans. Every piece of furniture is also an asset of its own:
`school/furniture` (student desks, chalkboards, lab benches, lockers, bleachers, a stage,
lecture tiers, lunch tables, a climbing frame, swings...).

```python
from procibattle import levelpack, registry, schoolplan

p = schoolplan.generate("high", seed=2)
print(p.ascii(0))                                        # the ground floor
m = registry.build("walkable/school", "elementary", 4)   # with its playground
m = registry.build("walkable/school", "college", 1, decay=0.3, outside=False)
levelpack.write(registry.build("walkable/school", "abandoned", 3), "out/school", engine="godot", level=4)
```

```sh
python -m procibattle kit --kits walkable --assets school --variants elementary,high --seeds 0-2 --formats glb
python -m procibattle level walkable/school abandoned --seed 3 --engine web --out out/dead_school
```

![an elementary school, a high school, a college and an abandoned school](docs/school.png)

![inside: an elementary school, a high school's gym and auditorium, its library upstairs, a college lecture hall](docs/school_inside.png)

![school furniture](docs/school_furniture.png)

### Sports grounds, stadiums and pools

`sports/field` marks out a sport to its real dimensions and builds the ground round it, in
the `sports` atlas (mown turf, infield dirt, clay, rink ice, hard courts, a running track,
stadium seats, a cut-out crowd, big screens, invented teams' crests, invented advertisers and
ground names, yard numbers, white netting). The long axis is along x, centred on the origin;
`meta["extent"]` gives the whole site and `meta["field"]` the playing area.

| Variant | What |
|---|---|
| `american_football` | 120 yards with the end zones, lines every 5 yards, hash marks (high school, college or pro spacing by size), yard numbers, a crest at midfield, goal posts, benches |
| `soccer` | touch and goal lines, the centre circle, penalty and goal areas with their arcs and spots, corner arcs and flags, goals with nets, covered benches |
| `baseball` | home plate at the origin: bases 27.43 m apart, the mound, the infield's dirt and grass, foul lines, batter's boxes, a warning track, the outfield wall and foul poles, dugouts, a backstop |
| `hockey` | a rink with rounded boards (with adverts) and glass, the red and blue lines, faceoff circles and spots, creases, goals, benches and penalty boxes |
| `track` | a 400 m track (84.39 m straights, 36.5 m bends, 6 or 8 lanes, staggered starts, the finish line, hurdles) round a turf infield with a long jump, a high jump and a shot put circle |
| `tennis` | a court with singles and doubles lines in its surround, the net, an umpire's chair and a high fence (two hard courts at a school, clay at small_league) |
| `volleyball` | an 18 x 9 m court with attack lines indoors, a 16 x 8 m sand court outdoors |
| `basketball` | the court with its keys, circles, three-point lines and restricted areas, hoops on padded posts |
| `school_field` | a high school's: the track round an American football field, with soccer goals under the goal posts and the soccer lines in yellow |

`size` sets the venue:

| Size | Ground |
|---|---|
| `school` | a fence, aluminium bleachers (and a press box on the home side of a big field), a scoreboard, light poles; the rink and the courts are outdoors |
| `small_league` | stands along both sides, a press box, floodlight towers, a scoreboard, a ticket booth and a snack stand; the rink and indoor courts get an arena round them |
| `major_league` | two tiers of stands all round (a bowl inside an arena for indoor sports), roofs over the long sides, big screens, floodlight masts, advertising boards and the ground's name |

- `cover` (`auto`, `indoor`, `outdoor`) puts any sport in a hall or out of it.
- `crowd` (0 to 1) fills that share of the seats with spectators (cut-out billboards).
- Stands have aisles with half steps and steps down in front, so every row of a lower tier
  can be walked to (`sports/stand`: `bleacher`, `concrete`, `upper_tier`).

`sports/pool` builds swimming pools:

| Variant | What |
|---|---|
| `school_outdoor`, `school_indoor` | a 25 m, 8-lane competition pool 2 m deep: lane ropes and floor lines, starting blocks, backstroke flags, a pace clock, ladders, a lifeguard chair, bleachers |
| `public_outdoor`, `public_indoor` | a shallow end sloping to a 3.5 m deep end with a springboard and a 3 m board, a toddler pool, a lifeguard chair; outdoors a slide, loungers, parasols, a snack stand and a fence |

The indoor pools are in a hall with changing rooms. `meta["water"]` lists each pool's water
(`rect`, `surface` and `floor` heights) for swimming. Every goal, net, hoop, chair, block,
board and light is also an asset of its own: `sports/furniture`.

```python
from procibattle import registry

m = registry.build("sports/field", "school_field", 2)
m = registry.build("sports/field", "baseball", 1, size="major_league", crowd=0.8)
m = registry.build("sports/field", "hockey", 0, size="small_league", cover="outdoor")
m = registry.build("sports/pool", "public_outdoor", 3)
m.meta["water"]          # [{"rect": [x0, z0, x1, z1], "surface": -0.15, "floor": -3.5, ...}, ...]
```

```sh
python -m procibattle kit --kits sports --assets field --variants soccer,track --seeds 0 --formats glb
```

![a school's field, a major league soccer stadium, a small league ballpark and an ice arena](docs/sports.png)

![tennis, sand volleyball, a basketball arena, a small league football ground, a public pool and a school's indoor pool](docs/sports_courts.png)

![sports furniture](docs/sports_furniture.png)

### Sports equipment

![balls](docs/sportsgear_balls.png)

`sportsgear` adds the things players use to the `sports` atlas, which gained nine tiles for
them: pebbled orange and leather ball skins, white ball leather, tennis felt, swirled bowling
resin, black rubber, grip tape, a gym mat's vinyl and a racket's strings (cut-out). Patterns
are plain: no team colours, marks or lettering.

| asset | variants |
|---|---|
| `sportsgear/ball` | football, basketball, volleyball, gridiron, rugby, baseball, softball, tennis, cricket, bowling, medicine, dodgeball, beach, ping_pong, puck, shuttlecock, disc, discus |
| `sportsgear/held` | bat, cricket_bat, racket, badminton_racket, paddle, hockey_stick, javelin, baton, mitt, boxing_glove, ski_pole |
| `sportsgear/board` | skateboard, snowboard, surfboard, skis |
| `sportsgear/gym` | dumbbell, dumbbell_rack, barbell, squat_rack, bench, kettlebell, plate_tree, mats, plyo_box, cones, ball_rack, ball_cart, treadmill, exercise_bike, rowing_machine, punch_bag, pull_up_bar, balance_beam |

- **Balls** rest on y = 0 at their real sizes. `meta["ball"]` has what a game's physics needs:
  `radius` (m), `mass` (kg), `bounce` (restitution), `drag`, the `sound` it makes when struck
  and its `sport`. Clips: bounce, roll (with its `speed` along +Z) and spin; a puck, a disc, a
  discus and a shuttlecock only spin. `size` scales one.
- **Held gear** has a `grip` socket like the items kit's, so a character's hand takes it (its
  materials are swapped for the character's atlas), and `meta["hold"]` sets the arms.
- **Boards** have a `feet` socket on the deck and `meta["ride"]` (stance, deck height); the
  skateboard's wheels turn in its drive clip.
- **Gym gear** stands on the floor facing +Z. A treadmill's rollers and an exercise bike's
  flywheel and cranks turn (run), a rowing machine's seat slides (row) and a punch bag sways
  (swing).

```python
from procibattle import registry, sfx

ball = registry.build("sportsgear/ball", "basketball", 0)
ball.meta["ball"]          # {"radius": 0.12, "mass": 0.62, "bounce": 0.8, "drag": 0.3, "sound": "ball_bounce", ...}
clips = registry.get("characters/modern").clips("batter", 1)
clips["bat_swing"]["contact"]                      # 7: the frame where the bat meets the ball
sfx.make(ball.meta["ball"]["sound"], seed=3)       # the bounce
```

![held gear and boards](docs/sportsgear_held.png)

![gym equipment](docs/sportsgear_gym.png)

![players: bat_swing, forehand, slapshot, kick, shoot, throw, dribble, lift and board](docs/sportsgear_clips.png)

### Instruments

![held instruments](docs/instruments_held.png)

`instruments` uses the `tabletop` atlas, which gained eleven tiles for it: a spruce top,
rosewood, a sunburst finish, piano keys (one octave a tile), piano black, a drum head, a
sparkle drum shell, cymbal bronze, nickel, speaker cloth and accordion bellows. Finishes are
plain: no makers' names, logos or lettering.

| asset | variants |
|---|---|
| `instruments/held` | guitar, electric_guitar, bass_guitar, ukulele, lute, accordion, marching_drum (strapped); violin, bow, flute, recorder, clarinet, trumpet, trombone, tambourine, maracas, drumstick |
| `instruments/large` | piano, grand_piano, keyboard, drum_kit, harp, cello, double_bass, xylophone, music_stand, amp, mic_stand |

- **Strapped instruments** hang from a `front` socket that a character's chest takes. Their
  model space is the player's: the player faces +Z and the neck runs up to the left (+X).
  Everything else held has a `grip` socket for a hand.
- **Large instruments** stand on the ground at their real size. A `player` socket marks where
  the player sits or stands; its up vector is the way the player faces. A piano comes with its
  bench, a drum kit with its stool, and a harp and a cello with a stool.
- `meta["music"]` names the voice an instrument sounds with and its range of MIDI pitches
  (`{"voice": "drums", "hits": [...]}` for percussion). `meta["play"]` gives the figure clip,
  the socket the player uses and whether they sit.
- The accordion's bellows open and close, a drum kit's cymbals ring after a hit and a harp's
  strings shiver, in a `play` clip.

```python
from procibattle import music, registry

piano = registry.build("instruments/large", "grand_piano", 0)
piano.meta["music"]         # {"voice": "piano", "range": [21, 108]}
piano.meta["play"]          # {"clip": "keys_seated", "socket": "player", "seated": True}
samples = music.note("piano", 64, 0.5)          # mono float32 at music.RATE
music.note("snare")                             # a drum hit
```

![large instruments](docs/instruments_large.png)

![musicians: strum, squeeze, march_drum, horn and drum](docs/instruments_clips.png)

### Cockpits

![every cockpit from the driver's seat](docs/cockpits.png)

`cockpit` has the insides of vehicles as their drivers see them: 36 cabs, flight decks, helms and
mech cockpits, with dials, levers and screens that work.

| asset | variants |
|---|---|
| `cockpit/car` | sedan, sports, classic, offroad, gt, stock, rally, formula, kart |
| `cockpit/truck` | lorry, bus, digger, tank |
| `cockpit/aircraft` | light, tourer, biplane, fighter, glider, airliner, helicopter, airship |
| `cockpit/boat` | speedboat, trawler, yacht, galleon, submarine |
| `cockpit/train` | steam, diesel, metro |
| `cockpit/mech` | combat, loader, suit (a helmet's inside), titan (a giant's head) |
| `cockpit/spacecraft` | starfighter, shuttle, freighter |
| `cockpit/seat`, `cockpit/control` | ten seats; wheels, a yoke, a stick, a lever, pedals, a telegraph, a compass and a panel of six instruments, each by itself |
| `cockpit/grab` | flight_wheel, throttle, button, button_panel, switch, switch_row, dial, handle, screen, touch_screen: controls to work by hand in virtual reality |

- **Drawing one.** `meta["eye"]` is where the driver's eyes are. Put that point at the camera, turn the
  cockpit as the vehicle is turned, and draw it last with the depth cleared and a near plane of
  `meta["near"]`. Leave the vehicle's outside out. Windows are openings with no glass.
  `meta["look"]` and `meta["fov"]` are the glance down and the field of view it was framed for;
  `meta["eye_height"]` is how high the eyes of the real thing are.
- **Working it.** `cockpits.state(model, speed=..., steer=...)` turns the values a game has into
  how far each part moves, along the joints in `meta["joints"]`. A cockpit ignores values it has no
  use for, so every one can be sent the same set. `cockpits.values(model)` lists what it shows and
  `cockpits.scales(model)` gives each dial's ends.
- **Screens.** `meta["screens"]` gives each display's part and corners, for a game that draws its own
  radar or map there.
- **By hand.** `cockpit/grab`'s controls have no stand, so they go on any wall or console with their back to +Z.
  `meta["grips"]` is where a hand closes on them (the part, the place and the way the bar runs), and `meta["pushes"]`
  is what a finger presses: the part, the place, a radius and the value that goes from 0 to 1. `hifi.controls` has
  the same things in high detail, with the hands as well.
- **`paint`** is what shows of the outside, and **`hands`** puts gloves or bare hands on the controls
  (or `none`).
- **`cockpits.suits(vehicle)`** names the cockpit for a car, plane, boat, loco, mech, titan or
  spacecraft from the other kits, in its own paint where the atlas has it.

```python
from procibattle import assembly as asm, registry
from procibattle.kits import cockpits

car = registry.build("racing/car", "gt", 3)
aid, variant, params = cockpits.suits(car)      # "cockpit/car", "gt", {"paint": "car_yellow"}
cab = registry.build(aid, variant, **params)
asm.pose(cab, cockpits.state(cab, steer=0.3, speed=41.0, rpm=0.7, left=1))
```

![dials, sticks and lamps at work](docs/cockpits_running.png)

![seats and controls](docs/cockpit_pieces.png)

### Race tracks

`procibattle.racetrack` makes closed race tracks and the parts a racing game needs on them. A
`Track` is a centreline sampled every few metres, with the road's width and surface, kerbs in
the corners, run-off (gravel, grass, a concrete apron), barriers, hills and banking, the start
line on the longest straight, a grid, three sectors and a pit lane. Every layout is checked so
that no part of the track comes near another part.

A track can also be laid out by hand: `Track(style, corners=[(x, z), ...])`, in driving order, with an
optional radius for each corner. Straights and arcs join them, and a layout that can't be raced on raises
a `ValueError` that says why. `track.corners` has a generated track's corners, to start from. The kit's
`track`, `ground` and `venue` take the same `corners`.

| Style | Track |
|---|---|
| `circuit` | 2.6 to 4.2 km: straights joined by corners of every radius, gentle hills, gravel traps, armco, a pit lane |
| `street` | 2 to 3.2 km of city blocks with right-angle corners, concrete walls close to the road, a pit lane |
| `oval` | 1.4 to 2.6 km: two straights and two banked turns, walls with catch fencing, light towers |
| `kart` | 650 m to 1.1 km, narrow and twisty, with tyre walls |
| `rally` | a 2.4 to 4 km hilly dirt loop with no barriers and trees close by |

- `racing_line(car)` finds the line with the least curvature between the kerbs, and the speeds
  a car class can carry round it (from grip, braking and acceleration), with a lap time.
- `Racer` is a simple, stable arcade car (`control(throttle, brake, steer)`, `step(dt)`): grip by
  surface, slides past the grip limit, bounces off barriers. Holding the brake at a standstill
  reverses.
- `Driver` steers a car along the racing line, brakes for corners and pulls out to pass.
- `Race` counts laps, sectors, best laps and places, and keeps cars apart. Its events are
  `sector`, `lap`, `best`, `finish`, `hit` and `wrong_way`.
- For a race over a network, each program drives its own cars and sends `racer.state()` about 15 times a
  second; the others have a `FarRacer` for each of them, `tell(time, state)` it, and set its `clock` to the race's
  time. It moves on smoothly between words, and `take_over(far)` makes it a car of ours when its driver leaves.
- `race_field(track, n)` puts n cars on the grid: the first one for the player, the rest with AI
  drivers.
- `locate(pos)` gives the distance along the track and the offset from the centreline.
  `under(s, lateral)` tells you what's beneath a wheel, and `height(pos)` gives the road's height.
- `ground(points)` gives the land's height: just under the road near the track, blending
  smoothly between its parts further out. `terrain(cell)` gives it as a heightfield.
- `image(size)` draws a minimap, and `map_xy(pos)` gives a car's place on it.
- `scenery()` lists where the trackside models go.

Car classes (`CLASSES`): `formula`, `gt`, `touring`, `stock`, `kart` and `rally`.

The `racing` kit (`sports` atlas) builds the models:

| Asset | Variants | What |
|---|---|---|
| `track` | the five styles | the road, kerbs, run-off, verge, barriers, lines and pit lane, in parts of about 200 m (`meta["sections"]` gives each part's centre and radius, for culling), and the start line and grid boxes (`markings`); `length` param |
| `ground` | the five styles | the land round the same track, a heightfield in the verge's material (`cell`, `margin`) |
| `car` | formula, gt, touring, stock, kart, rally | numbered race cars (`paint`, `number`) with four wheel parts that steer (turn them) and roll (`meta["joints"]`); clips `idle` and `drive` |
| `gantry` | lights, arch | the start gantry with five red lamps (`lit`; clip `countdown`), or an inflatable arch |
| `grandstand` | covered, open | stands with a crowd (`crowd`) and an advertising band |
| `pit_building` | garages | a row of pit garages with a control tower (`garages`) |
| `billboard`, `marshal_post`, `light_tower`, `tyre_stack`, `podium` | | trackside props |
| `venue` | the five styles | a track, its land and its scenery placed as one prefab; `trees=True` adds forest-kit trees |

```python
from procibattle import racetrack as RT, registry

t = RT.Track("circuit", seed=4)
racers, drivers = RT.race_field(t, 8, seed=1)       # racers[0] is the player's
race = RT.Race(t, racers, laps=3)
# each frame: racers[0].control(throttle, brake, steer, handbrake); for d in drivers: d.car.control(*d.drive())
race.step(1 / 60)
for event in race.pop_events():
    print(event)                                     # ("lap", racer, 1, 92.4), ("finish", racer, 1), ...

m = registry.build("racing/track", "circuit", 4)     # the same track as a model
car = registry.build("racing/car", "gt", 0, paint="race_blue", number=7)
venue = registry.build("racing/venue", "rally", 2, trees=True)
```

```sh
python -m procibattle kit --kits racing --assets car,gantry,grandstand --seeds 0 --formats glb
```

![the five track styles: a circuit, a street track, an oval, a kart track and a rally loop](docs/racing.png)

![race cars and trackside models](docs/racing_props.png)

![on the grid at a circuit, a street track, the banking of an oval and a rally start](docs/racing_views.png)

### Aircraft and boats

![planes, helicopters, a gyrocopter, a VTOL, an airship, a balloon and airfield buildings](docs/aircraft.png)

![boats from a raft to a submarine, and harbour pieces](docs/boats.png)

`procibattle.craft` has the numbers and the physics for things that fly and float, with no
dependencies. `AIRCRAFT` has 16 kinds: planes (`highwing`, `lowwing`, `biplane`, `floatplane`,
`flying_boat`, `glider`, `fighter`, `airliner`, `cargo`), helicopters (`light_heli`,
`utility_heli`, `tandem_heli`), a `gyrocopter`, a tilt-thrust `vtol`, an `airship` and a
`balloon`. Each has its class, era, size, mass, top and stall speeds, climb rate, roll, pitch and
yaw rates, takeoff run, seats, cargo, range, what it lands on (ground, water or any) and
its engine sound. `BOATS` has 22: `raft`, `dugout`, `outrigger`, `reedboat`, `longship`, `junk`,
`dhow`, `kayak`, `canoe`, `dinghy`, `catamaran`, `rib`, `fishing`, `tug`, `ferry`, `motor_yacht`,
`jetski`, `hovercraft`, `hydrofoil`, `skimmer`, `submarine` and the `bioskiff` (an ocean world's
own boat, grown rather than built). Each has its era, length, beam, draft, mass, top speed, turn
rate, drive (paddle, sail, motor, jet, hover, foil or sub), the roughest sea it can take, seats,
cargo and sound. `kinds(era, cls)` filters them.

- **`Flight(kind, pos, yaw, ground, wind)`** flies one aircraft. `ground(x, z)` gives the height
  under it and whether that is water. `step(dt, throttle, pitch, roll, yaw, lift, brake)` takes
  stick inputs from -1 to 1 (`lift` is the collective, the airship's trim or the balloon's burner)
  and returns events: `takeoff`, `touchdown`, `stall`, `crash` and `splash`. Planes need flying
  speed in their takeoff run, bank to turn, stall when slow and crash if they come down too hard
  or not level. Floatplanes and flying boats only use water. Helicopters hover at half collective
  and tilt the rotor to move. The VTOL hovers until it is fast, then flies on its wing. The airship
  motors and trims; the balloon only goes up and down, and drifts with a wind that gets stronger
  with height.
- **`Sea(seed, state, wind)`** is waves to ride: a swell and wind waves, from 0 (glassy) to 6
  (storm). `height(x, z, t)` and `slope` let a game draw the same sea.
- **`Boat(kind, sea, pos, heading, land)`** rides it: it heaves, pitches and rolls with the waves,
  and heels when it turns. `step(dt, throttle, rudder, dive)`. Sails trim themselves and drive the
  boat by the wind's angle (`sail_speed`): nothing into the wind, fastest on a reach, and the boat
  heels away from the wind. A hydrofoil rises onto its foils at speed, a hovercraft drives up the
  beach, a submarine dives and surfaces, other boats run aground, and small boats swamp in seas
  too rough for them. Events: `aground`, `swamped`, `dive`, `surface` and `foiling`.
- **`autopilot(flight, altitude, heading)`** and **`helm(boat, heading, throttle, depth)`** return
  the inputs to get there, for AI traffic or a "hold" button.

The `aircraft` and `boats` kits build the models in the `ship` atlas. It gains riveted metal
skins, doped fabric, invented tail codes, balloon envelope gores and runway concrete.

| Asset | Variants | What |
|---|---|---|
| `aircraft/plane` | the 9 planes | propellers (`prop_0`...) spin, the rudder and elevator move; the cargo plane has a ramp; `paint` |
| `aircraft/helicopter` | 3 helicopters, `gyrocopter`, `vtol` | rotors and tail rotors spin; the VTOL's nacelles tilt (`tilt`) |
| `aircraft/lighter` | `airship`, `balloon` | the airship's props and fins; the balloon's basket and burner flame (`burn`; clip `burn`) |
| `aircraft/airfield` | runway, taxiway, helipad, hangar, tower, windsock, fuel_pump, beacon, apron_light, strip, ring | a runway or taxiway of any `length`; the windsock swings and the beacon turns; a `strip` is a runway on a bank of its own, to stand in shallow water, and a `ring` hangs in the air to be flown through (`size` metres wide inside) |
| `boats/boat` | the 22 boats | the rudder (or the outboard `motor`, or air rudders) turns, propellers spin, sails swing on their masts, a submarine's dive planes tilt, the hydrofoil's foils raise; `paint` |
| `boats/harbour` | jetty, pontoon, mooring_buoy, channel_buoy, lighthouse, boathouse, slipway, crane, bollard | jetties and pontoons of any `length` with mooring spots; the lighthouse lamp turns, the crane's jib swings |

Every aircraft and boat has the clips `idle` and `run` (propellers and rotors turning).
`meta["craft"]` is its `AIRCRAFT` or `BOATS` entry, so a game can build the model and fly it with
the same name. A boat's `meta["waterline"]` is where the water comes to, `meta["helm"]` where
whoever steers it sits, and `meta["masts"]` and `meta["sails"]` its rig. New sounds go with them:
`engine_heli`, `engine_outboard` and `amb_sea`.

```python
from procibattle import craft, registry

plane = craft.Flight("floatplane", ground=lambda x, z: (0.0, True))   # all sea
while plane.state != "flying" or plane.altitude < 190:
    plane.step(1 / 30, **craft.autopilot(plane, 200, heading=90))
sea = craft.Sea(seed=3, state=2, wind=(45, 8))                       # wind from the north-east
boat = craft.Boat("dhow", sea, heading=150)
boat.step(1 / 30, rudder=0.2)                                        # boat.x, z, y, roll, sail...
model = registry.build("boats/boat", "dhow", 3)                      # its model, sail and rudder
```

```sh
python -m procibattle craft --list                    # every kind and its numbers
python -m procibattle craft --kinds vtol,junk --sea-state 4 --wind 12   # test runs as JSON traces
python -m procibattle kit --kits aircraft,boats --seeds 0 --formats glb
```

### Farm machinery

![tractors, harvesters and handlers](docs/farm_machines.png)

The `farming` kit has its own atlas, `farm`. All makes, paint schemes and shapes are invented. Everything
stands on y = 0 and faces +z.

- **`farming/tractor`**: classic, compact, utility, loader, row_crop (dual wheels), articulated, crawler and
  a steam traction_engine. Each has a "hitch" socket at the back and a "rider" seat.
- **`farming/harvester`**: combine, maize_combine, forage, beet and grape. `farming/handler`: telehandler,
  skid_steer, quad, side_by_side, high_sprayer.
- **`farming/implement`**: plough, disc_harrow, tine_harrow, cultivator, roller, seed_drill, planter,
  fertiliser, sprayer, mower, tedder, rake, round_baler, square_baler, bale_wrapper and bale_spike.
  `farming/trailer` has eight trailers and `farming/horse` has a horse-drawn plough, reaper, hay rake and seed cart.
- **`farming/equipment`** is for the yard (milking, feeding, irrigation, grain), and `farming/produce` is what
  comes off the land.
- **`farming/field`** is 8 m ground tiles with their rows along z. `farming/patch` puts it all together:
  harvest, ploughing, haymaking, dairy, yard and market_garden.

`farming.rig(tractor, what, seed)` hitches an implement or a trailer to a tractor. Wheels, steering and working
parts are joints: play `drive`, `left`, `right` and the clip named in `meta["work_clip"]`.

```python
from procibattle.kits import farming
rig = farming.rig("row_crop", "farming/implement:plough", seed=1)
```

![implements, trailers, horse-drawn gear, equipment and produce](docs/farm_gear.png)

![rigs, and farms at work](docs/farm_scenes.png)

### Underwater bases

![modules, submarines and vents](docs/undersea_parts.png)

The `undersea` kit is bases on the sea floor, seen from outside. It shares the coral, weed and fish of the
`coast` kit, so its scenes can hold both.

- **`undersea/module`**: habitat, lab, command, dome, greenhouse, moon_pool, power, storage, workshop, sphere,
  airlock, dock, junction, tunnel and corner. Each stands on an 8 m plot with "tunnel" sockets `n`, `s`, `e`
  and `w`, so parts snap together. `open_doors="ne"` leaves the hatch off where a tunnel joins; `dark=True` is
  an abandoned one.
- **`undersea/base`**: whole bases grown from those modules (outpost, research, mining, farm, colony and
  derelict). `undersea.base_layout(variant, seed)` is the plan alone.
- **`undersea/sub`**: bubble, deep_diver, glider, crawler, tug, scooter, rov and bell. Propellers spin, rudders
  steer and arms reach; the "mate" socket meets the "berth" of a dock.
- **`undersea/equipment`**: lamps, a current turbine, a vent tap, pipelines of any `length`, a drill, an ore
  lift, kelp and oyster racks, a net pen with fish going round in it and more. `undersea/vent` has black and
  white smokers, tubeworms, a cold seep and a whale fall.
- **`undersea/ground`** and **`undersea/patch`**: 8 m tiles, and base_site, kelp_farm, fish_farm, vent_field
  and mining_site scenes.

![sea floor equipment](docs/undersea_gear.png)

![bases, and the sea floor at work](docs/undersea_bases.png)

**`walkable/seabase`** is a base to walk through (plans: `procibattle.seabaseplan`): an outpost, research base,
mine, colony or derelict. A hub with a stair up to the command deck is joined by glass tunnels to quarters,
laboratories, a mess, a farm, a garden, a power plant, stores and a moon pool. The windows, tunnels and glass
roofs can be seen through, so put the sea outside. y = 0 is the floor inside and `meta["seabase"]["ground"]`
is the sea floor under its legs. `meta["seabase"]["hatches"]` has both sides of each airlock and dock; the outer
hatches stay shut.

```python
from procibattle import registry
from procibattle.kits import walkable
m = registry.build("walkable/seabase", "research", 1, hull="teal")
m.meta["spots"]["moon_pool"]        # beside the pool, facing it
inside = walkable.cutaway(m, 0)     # without the roofs and the command deck
```

![walkable bases, whole and cut away](docs/seabases.png)

![a base's own furniture](docs/seabase_furniture.png)

### Hospitals, fire, ambulance and police stations

`walkable/hospital` and `walkable/station` are walkable buildings (procibattle.civicplan
plans, the `emergency` atlas), furnished, with their grounds and their vehicles. Like a
school, each is a long block round a corridor two cells wide with the way in on the south.

| Variant | What |
|---|---|
| hospital `clinic` | one storey: a lobby and waiting room, exam and consulting rooms, a treatment room, a lab, a pharmacy, a staff room |
| hospital `community` | two storeys: the emergency department at the west end (an ambulance bay under an EMERGENCY canopy, curtained treatment bays, resus, triage), imaging (a scanner, an X-ray table, light boxes), a lab, the lobby with reception, a waiting room, a pharmacy; upstairs operating theatres with recovery, wards, single rooms, intensive care, a nurse station |
| hospital `general` | three storeys (a surgical floor and a ward floor over the same ground floor), a lift, a helipad on the roof |
| hospital `abandoned` | the community hospital gone to ruin: dead lights, stained ceilings, broken glass, overturned gurneys, debris, graffiti outside |
| station `fire_volunteer`, `fire_station`, `fire_hq` | two, three or four apparatus bays (fire engines and a ladder truck parked inside, the doors rolled up; at the HQ the bays drive through), a turnout room of gear racks, hose stores, a watch office with the dispatch screen, a lobby; upstairs bunk rooms, a day room, a kitchen, a fitness room, the captain's office and a fire pole down into the bays |
| station `ambulance_station` | two bays of ambulances, a supply room, a crew room, a decontamination room |
| station `police_post`, `police_station` | a lobby with the front counter, holding cells behind bars, interview rooms, evidence shelves, the duty office, records; at a station a sally port with the van inside, booking (a height chart) and upstairs the squad room, a briefing room and the chief's office; police cars out front |

- `decay` (0 to 1) runs any of them down; `furnished` and `outside` leave out the furniture and
  the grounds.
- `meta["hospital"]` has the wards, theatres, nurse stations and the helipad;
  `meta["station"]` the bays, cells, vehicles (`[part, variant]`), bay doors and the pole.
  `meta["spots"]["beds"]` are where patients (or firefighters) lie.
- An abandoned hospital's encounters come from the `dead_hospital` pool.
- Names on the signs are invented and the badges made up (a heart and a pulse line, a flame on
  a shield, a star on a shield, a double chevron): no red cross, red crescent, Star of Life or
  real service's badge. Every piece is an asset of its own: `emergency/furniture`.

The vehicles are in their kits, each with livery and a lightbar:

| Kit | Vehicles |
|---|---|
| `city/car` | `ambulance`, `fire_engine`, `ladder_truck` (its ladder a part; the `raise` clip lifts and swings it), `police_car`, `police_van`; clips `lights` (flashing, parked) and `respond` (flashing, driving) |
| `western/wagon` | `fire_wagon` (a hand pumper), `prison_wagon`, `doctor_buggy` |
| `medieval/cart` | `water_cart` (a cask, a pump and buckets), `cage_cart` |
| `cyber/vehicle` | `med_hover`, `police_hover`, `fire_hover` (a water cannon on a turret) |

```python
from procibattle import registry

h = registry.build("walkable/hospital", "general", 2)
h.meta["hospital"]["helipad"]        # [x, y, z] of the pad's middle
s = registry.build("walkable/station", "fire_station", 1)
s.meta["station"]["vehicles"]        # [["fire_engine_1", "fire_engine"], ["ladder_truck_2", "ladder_truck"], ...]
truck = registry.build("city/car", "ladder_truck", 0)
```

![a general hospital with its helipad, a community hospital's ambulance bay, the emergency department and a surgical floor](docs/hospital.png)

![a fire station and a police station, the bays and the bunk rooms, the cells, an abandoned hospital](docs/stations.png)

![emergency vehicles: city, western, medieval and cyber](docs/emergency_vehicles.png)

![hospital and station furniture](docs/emergency_furniture.png)

### Prisons, museums, labs, churches, warehouses, lobbies and taverns

`walkable/prison`, `walkable/museum`, `walkable/lab`, `walkable/church`, `walkable/warehouse`,
`walkable/lobby` and `walkable/tavern` are walkable buildings (procibattle.venueplan plans, the
`civic` atlas), furnished, with their grounds. Most are a long block round a corridor two cells
wide with the way in on the south, like a hospital; a church is a nave entered from the west, a
warehouse one tall floor, a tavern a bar room with the back rooms behind it.

| Variant | What |
|---|---|
| prison `jail` | one storey: a row of cells behind bars (a steel bunk and a toilet in each), showers, a laundry, the lobby, a guard office of camera monitors, a visiting room of booths behind glass, an interview room, a mess hall of bolted tables and a servery, a kitchen |
| prison `prison` | two storeys: an intake room, cells on both floors (both sides of the corridor upstairs), a control room, an infirmary, a library, a classroom; out back the exercise yard behind a wire fence, with a watchtower, pull-up bars and benches |
| museum `gallery` | one tall storey: art galleries hung with framed paintings and opening off the corridor under arches, a sculpture hall of plinths, benches, rope barriers, a ticket lobby, a cafe and a gift shop |
| museum `history` | two storeys and a lift: a fossil hall round a mounted skeleton, mineral rooms of crystal cases, artefact cases, a conservation lab, an archive |
| lab `research` | two storeys and a lift: wet labs (island benches, sinks, microscopes, a safety shower), fume-hood labs, a cold room, a specimen store, a server room, offices, meeting rooms |
| lab `biolab` | one storey: an airlock into a clean room of flow cabinets (the only way in), labs, a specimen store, a changing room |
| church `parish` | one storey 8 m high: a narthex with a font, a nave of pews either side of the aisle, a pulpit and a lectern, a chancel with the altar and choir stalls, a side chapel with the organ and candles, a vestry; tall stained-glass windows, a slate roof, a bell tower whose bell swings in the `ring` clip, a churchyard |
| church `chapel` | the same, smaller and 6 m high |
| warehouse `distribution` | one storey 8 m high: aisles of pallet racking, wrapped pallets, a forklift and a pallet jack; loading docks along the north (`meta["docks"]`) with roll shutters (`shutter_k` parts), bumpers and trucks backed up; a drive-in door; the offices at the east end |
| warehouse `storage` | two storeys of storage units off corridors, an office at the door, a goods lift |
| lobby `office` | three storeys: a 5.5 m lobby with the reception desk, security turnstiles and a slatted timber wall, the lift core across from it, a cafe, a mail room; open-plan offices above |
| lobby `hotel` | three storeys: the lobby with luggage trolleys, a restaurant, a bar, the kitchen; guest rooms above |
| tavern `pub` | one storey: the bar room (a bar with taps and a back-bar of bottles, stools, booths, tables, a dartboard, a pool table), a snug with a fireplace, the kitchen, a cellar of kegs, toilets; a hanging sign (a painted landscape, no name) and a beer garden |
| tavern `inn` | the same with guest rooms upstairs |

- `decay` (0 to 1) runs any of them down; `furnished` and `outside` leave out the furniture and
  the grounds (a pitched roof, a bell tower and the dock shutters stay).
- `meta["venue"]` has the plan's lobby, rooms, cores and per kind its `cells`, `galleries`,
  `labs`, `units`, `guest_rooms` or `docks`; `meta["spots"]` the seats (pews, stools, booths),
  beds (bunks, guest beds), work spots and the keeper (behind the bar or the desk).
- The medieval `walkable/medieval` tavern and chapel are older buildings on the `rustic` atlas;
  these are modern.
- Every piece is an asset of its own: `venues/furniture` (the forklift's forks rise in `lift`).

```python
from procibattle import registry

p = registry.build("walkable/prison", "prison", 2)
p.meta["venue"]["cells"]             # [[room id, "prison_cell", storey], ...]
c = registry.build("walkable/church", "parish", 0)
c.meta["spots"]["seats"]             # one per place on the pews
ring = registry.get("walkable/church").clips("parish", 0)["ring"]
```

```sh
python -m procibattle kit --kits venues --formats glb
python -m procibattle kit --kits walkable --assets tavern --seeds 0,1 --formats glb
```

![a prison, a natural history museum, a research lab, a parish church, a distribution warehouse, an office building, an inn, a chapel and a gallery](docs/venues.png)

![inside: a jail, a gallery, a biolab, the nave, the warehouse floor, hotel rooms, a pub, storage units and the prison's upper cells](docs/venues_inside.png)

![venue furniture](docs/venues_furniture.png)

### Ships and spaceships

`walkable/ship` and `walkable/spaceship` are vessels you can walk through, built on the same 2 m
grid as the walkable buildings (procibattle.shipplan plans, the `ship` atlas). The hull is
modelled to its lines (a keel, sheer, flare and a rounded bow and stern) and the decks are cut to
fit it, so every room is inside the hull. Ladders or steel stairs go through holes from deck to
deck; every room can be reached from the gangway (or the airlock).

| Variant | What |
|---|---|
| ship `cog` | one deck over the hold, a raised cabin aft and a fore cabin, one mast with a square sail, a capstan |
| ship `galleon` | a hold, magazine and cable tier, a gun deck with cannons run out through the ports and hammocks slung over them, the gunroom and galley; the great cabin and chart room aft, a quarterdeck with the wheel, three masts, yards and shrouds |
| ship `trawler` | the engine room, fish hold and stores below; mess and galley on deck, the wheelhouse over them, a winch, a gantry and nets |
| ship `freighter` | two decks of holds, the engine room and its control room; a four-storey superstructure aft (mess, crew and officer cabins, the bridge), containers stacked by bay, deck cranes |
| ship `yacht` | guest and master cabins below; saloon, dining room and galley, a sky lounge and bridge above, a sun deck with loungers on top, a radar arch, a tender |
| ship `patrol` | berths, mess and armory below; operations room, wardroom, the bridge and radio room above, a deck gun forward, a helipad aft, a boat |
| spaceship `shuttle` | one deck: cockpit, cabin with passenger seats, airlock, engine bay |
| spaceship `freighter` | a cargo bay with a stern ramp, engineering and stores; above, the bridge, lounge, mess, medbay and crew cabins |
| spaceship `corvette` | three decks: reactor, hangar and armory; barracks, mess and medbay; officers' cabins, the combat centre and the bridge |
| spaceship `superfreighter` | an 84 m mobile base on three decks: a landing bay with pads that small ships fly into, the drone bay with its cradles, cargo holds, engineering and the reactor; stores, crew cabins, mess, medbay, armory and galley; life support, a lounge, officers' cabins, the combat centre, an observation deck and the bridge |
| spaceship `explorer` | labs, a cryo bay and engineering; an observation deck, galley, crew cabins and the bridge |
| spaceship `derelict` | the freighter left to rot: dead panels, rust in patches, holes in the roof, debris, puddles and spilt crates |

- Ships have `furnished` and `sails` (sails set on the yards or furled). Spaceships have
  `furnished` and `decay` (0 to 1; -1 is the variant's own).
- Storeys are prefixed like a building's, so a `cutaway` at any deck also hides the rigging,
  funnel and deck gear above it (and a spaceship's skin).
- `meta["ship"]` has the kind, era, waterline, length, beam, main deck, masts and gear;
  `meta["spaceship"]` the kind, ground height, length, beam, decks, decay and the door (side
  airlock or stern ramp). `meta["spots"]` has `entrance` and `gangway` (or `hatch`).
- Medieval ships draw their encounters from the `ship` pool, modern ships from `modern`, a
  spaceship from `cyber` and a derelict from `derelict` (slimes, spiders, the walking dead).
- Every piece is an asset of its own: `ship/furniture` (cannons, hammocks, the ship's wheel,
  consoles, bunks, containers, life rings, anchors...) and `spaceship/furniture` (pilot seats,
  holo tables, cryo pods, reactor cores, cargo racks, suit racks...). Small craft: `ship/boat`
  (`rowboat`, `sailboat`, `lifeboat`, `speedboat`) and `spaceship/craft` (`fighter`,
  `interceptor`, `pod`, `drone`).
- Names on the hulls are invented and the markings made up.

```python
from procibattle import registry

g = registry.build("walkable/ship", "galleon", 2)
g.meta["ship"]["waterline"]           # put the sea here
s = registry.build("walkable/spaceship", "derelict", 1, decay=0.9)
s.meta["spots"]["hatch"]              # just inside the door
```

```sh
python -m procibattle level walkable/ship galleon --seed 2 --engine godot --out out/galleon
python -m procibattle level walkable/spaceship derelict --seed 1 --engine web --out out/derelict
```

![a galleon, cut away to the gun deck, a cog, a freighter, a trawler, the freighter's superstructure, a yacht and a patrol boat](docs/ships.png)

![spaceships: a shuttle, a freighter, a corvette, an explorer and a derelict, whole and cut away](docs/spaceships.png)

![small craft: boats and spacecraft](docs/ship_craft.png)

![ship and spaceship furniture](docs/ship_furniture.png)

![the ship atlas](docs/ship_atlas.png)

### Walkable and landable orbitals

`walkable/orbital` is a space station you can fly into, land in and walk round (procibattle.orbitalplan
plans, the `ship` atlas, the spaceships' rooms and furniture). Its decks are an octagon of 2 m cells. The
front face is the **hangar's mouth**: no wall and no collider across it, two or three decks tall, so a
ship flies in and sets down on a **landing pad** on the hangar floor. The decks above the hangar are
galleries round a void, with rails. **Docking airlocks** on the east and west faces end in collars a
ship can mate with. Stairs join the decks, and every room can be reached from the hangar.

| Variant | What |
|---|---|
| `outpost` | two decks: a small bay (one pad, a fighter or a pod), stores, engineering, life support; crew cabins, the command deck and the mess |
| `station` | three decks round a bay three decks tall with one large pad (a shuttle fits): cargo, engineering, the reactor and armory; the concourse with the docking airlocks, a market, mess, medbay, galley and lab; cabins, the combat centre and the command deck |
| `depot` | a wide bay with four pads, cargo bays either side, stores, the reactor and fuel stores; crew cabins, the mess, the medbay and the command deck |
| `habitat` | three decks of homes: a market, mess and hydroponics; the medbay, a lab, cabins round a park; more cabins, hydroponics and the command deck |
| `derelict` | the station abandoned: rust, dead lights, debris, torn solar wings, the bay's field down |

- Parameters: `furnished`, `decay` (0 to 1; -1 is the variant's own) and `look`: a fleet style
  (`plated`, `sleek`, `grown`, `augmented`, `lattice`, `crescent`), so a race's orbital wears the
  hull of its ships. `fleet.faction(...)["interiors"]` gives a ref for each orbital kind of the
  faction that has an inside, in its style and with the same seed as its outside (`fleet/orbital`).
- `meta["orbital"]` has the kind, look, decks, decay, size, the hangar (its rect, decks, height,
  and the mouth's `x0`, `x1`, `y1` and `z`), the pads (`pos`, `size`, `class` small or large, and
  `clear`, the headroom) and the docks (outside and inside spots).
- `meta["spots"]`: `approach` (30 m out in front of the mouth, facing in), `entrance` (just inside
  it), `pad_0`... (the centre of each pad, facing in), `dock_0`... (the end of each collar) and
  `hatch` (inside each airlock).
- The part `bay_field` holds the field emitters along the mouth's sill and lintel, so a game can
  draw a force field between them and switch it off. The hull, roof, solar wings, docking collars
  and pad markings are parts of their own, and `cutaway` lifts the decks and roof off.
- Encounters come from `cyber` (or `derelict` when it has rotted); a level pack's ambience is
  wind through the halls.
- New rooms: market (stalls), hydroponics (grow racks), park (trees in planters, a grass floor),
  concourse, fuel stores and maintenance closets round the cut corners. Every piece is an asset
  of its own: `orbital/furniture`.

```python
from procibattle import registry
from procibattle.kits import walkable

m = registry.build("walkable/orbital", "station", 1, look="crescent")
pad = m.meta["orbital"]["pads"][0]           # {"pos", "size", "class": "large", "clear"}
m.meta["spots"]["approach"]                  # fly in from here
walkable.cutaway(m, 1)                       # the concourse deck, those above taken off
```

```sh
python -m procibattle level walkable/orbital station --seed 1 --engine godot --out out/station
```

![orbitals: a station whole and cut away to the hangar and the concourse, a sleek outpost, a depot's four pads, a grown habitat and its park, a derelict](docs/orbitals.png)

![orbital furniture, and an outpost in each fleet look](docs/orbital_parts.png)

### Settlements of the intelligent races

The five races with folk (furrian, horror, cybernetic, robotic, humanoid) build
their own towns, in their own way and as far along as they have come
(procibattle.settlement; the kit is `settlement`, atlas `alien`):

| race | tribal | modern | scifi and space |
|---|---|---|---|
| furrian | hide tents, log halls, thatched huts | plaster houses under tiled roofs | white domes, round towers ringed with light |
| horror | membrane pods on bone ribs, eyes | ribbed pods, black spires | black biomechanical pods and spires seeping ichor |
| cybernetic | scrap shacks lashed with cable | concrete blocks with pipes and flesh vats | plated blocks with grafted pods and optics |
| robotic | cairns of stacked blocks | stacked modules hung with solar panels | lattice towers, stacked modules |
| humanoid | stone roundhouses under thatch | whitewashed houses, arches, gold crescents | pale domes and crescent towers trimmed in gold |

- `settlement/building`: dwelling, hall, workshop, granary, shrine, tower,
  market, temple, landmark and (scifi and space) port, a landing pad with its
  control tower. Params `race`, `era` and `floors` (clamped to what the kind
  has: space-age towers reach 30 storeys). Each has a body collider, a `door`
  spot and `meta["settlement"]` (race, era, kind, shape, floors, height).
- `settlement/prop`: lamp, well (a fountain once they have pipes), totem,
  stall, crates, fire_pit, banner, fence.
- Regions: `region.generate(style, era, race=...)` lays out their villages,
  towns and cities on the region's ground, with their own names, their plants
  in the yards and greens, their temples, halls, landmarks and ports on the
  big sites; tribal races keep to villages and a town at most. The era may be
  theirs (tribal, modern, scifi, space; roads and fields follow
  `settlement.REGION_ERA`). `settlement.residents(region)` puts their folk
  in the streets: townsfolk before their homes, traders at the markets, guards
  where the roads come in (`alien/species` refs).
- Landing: a race's world (procibattle.space, theme and era) is their ground
  with their settlements, tribal worlds included; `Landing.residents()`.

```python
from procibattle import region, registry, settlement

m = registry.build("settlement/building", "tower", 2, race="robotic", era="space", floors=24)
r = region.generate("horror", era="scifi", race="horror", seed=2)
folk = settlement.residents(r, world=1)     # [{"species", "caste", "model", "pos", "yaw", "role"}]
```

```sh
python -m procibattle region --styles humanoid --race humanoid --era modern --seeds 2 --chunks towns
```

`region/alien` is a race's town as a level: a 128 m chunk at the biggest
settlement (variant: the race; params `era`, `style` ('': their own ground),
`world`, `size`, `chunk_x`/`chunk_z`), in the alien atlas, with spots where its
folk stand (`resident`, `trader`, `guard`, `start`) and before its big
buildings (`temple`, `hall`, `landmark`, `port`, `market`), and
`meta["residents"]` with their `alien/species` refs. Andopy's game maker
builds its First Contact preset on it.

![each race's dwellings, halls, towers, landmarks and ports through the eras](docs/settlements.png)

![settlement props: tribal furrian and space-age cybernetic](docs/settlement_props.png)

![towns: a furrian tribal village, a horror scifi town, a robotic space-age village, a humanoid modern village](docs/settlement_towns.png)

### Space: skyboxes, planets, stars, systems and galaxies

`procibattle.space` draws space from far away, and `procibattle.galaxy` lays out where
everything is. Everything comes from the seed. The names and factions are made up.

- **Skyboxes.** `space.sky(preset, seed)` has the presets `deep`, `nebula`, `core`, `void`,
  `dust` and `cluster`. Each mixes three layers of stars, the band of the galaxy with its glowing
  core, coloured nebulae, far galaxies and bright stars. A sky renders as a cubemap
  (`cubemap(size)` gives six faces) or as a panorama (`panorama(width)`), and `lighting()` gives
  the sun direction and colour, and the ambient light, to match.
- **Planets.** `space.planet(kind, seed)` has 14 kinds: `terran`, `ocean`, `jungle`, `desert`,
  `arid`, `ice`, `tundra`, `lava`, `toxic`, `barren`, `crystal`, `city`, `gas_giant` and
  `ice_giant`. A planet has a height field and a climate, and each point on it gets one of 27
  biomes (`biome_at(lat, lon)`, `biome_share()`). It has `texture()`, `glow_texture()` (lava,
  city lights), `cloud_texture()`, `ring_texture()` and `biome_map()` maps, all equirectangular.
  `render(size, light)` draws it lit, with clouds, rings and their shadow, and a halo of air.
  `arrays(segments, relief)` gives a sphere mesh with the biome colours, and the surface raised
  if you want. `space.SURFACES` maps each biome to the landscape style, region style and hazard
  to use when you land (see [Planet landing](#planet-landing-from-orbit-to-the-ground)).
- **Stars.** `space.star(kind, seed)` has 10 classes, from `blue_giant` to `red_dwarf`, plus
  `red_giant`, `white_dwarf` and `neutron`. Each has a temperature, its blackbody colour, radius
  and luminosity, the habitable zone and frost line, and a surface texture with granules and
  spots.
- **Star systems.** `galaxy.system(seed)` places planets by the frost line and habitable zone.
  It adds moons, asteroid belts, stations and warp gates, each with an orbit, period and phase.
  `positions(days)` moves them along their orbits. `layout(scale, days)` gives the positions and
  sizes for a scene, squeezed so the whole system fits. `sky()` gives the sky seen from inside
  the system, and `map_image()` draws the orbit map.
- **Galaxies.** `galaxy.generate(shape, seed, count)` has the shapes `spiral`, `barred`,
  `elliptical`, `ring`, `irregular` and `cluster`. Systems are joined by warp lanes (about 2.6
  lanes each, all of them reachable), and factions hold territories that grow out from their
  capitals. `route(a, b)` finds a path of jumps. `system(i)` builds a system, with a gate for
  each lane that points the way the lane goes. `sky(i)` gives the sky with the galaxy in the
  right place, and `map_image()` draws the map.

The `space` kit (the `space` atlas, 8x16) turns these into models:

| asset | variants | what it is |
| --- | --- | --- |
| `space/planet` | the 14 planet kinds | a textured sphere with a cloud shell and rings (`size`, `detail`, `clouds`, `rings`), a `spin` clip |
| `space/star` | the 10 star classes | an unlit glowing star with a point light; a neutron star has two beams |
| `space/asteroid` | rocky, carbon, metallic, icy, crystal, mined | a lumpy rock with craters, ice, crystals or mining scars |
| `space/asteroid_field` | belt, cluster, ice_field, debris, crystal_field | many rocks or wrecks (`count`, `radius`, `size`); `meta["field"]["rocks"]` lists them |
| `space/station` | ring, spindle, outpost, shipyard, trade_hub, mining, research, derelict | stations with solar wings, radiators, habitat modules and lit windows; `meta["station"]` lists the docks; the ring spins |
| `space/warp_gate` | ring, triad, arch, hex, derelict | a gate frame and its energy field, with an `active` clip; `meta["gate"]` has the radius and where it leads |
| `space/prop` | beacon, nav_buoy, satellite, relay, mine, cargo_pod, debris, probe | small things to put near stations and gates |
| `space/system` | `random` and each star class | a whole system as one model: the star, planets, moons, belts, stations, gates and orbit lines |

```python
from procibattle import space, galaxy, registry
sky = space.sky("nebula", seed=3)
faces = sky.cubemap(512)                  # {"px", "nx", "py", "ny", "pz", "nz"}: RGB arrays
p = space.planet("terran", seed=7)
img = p.render(512)                       # RGBA, lit, with clouds and halo
p.biome_at(10, 40), space.SURFACES[p.biome_at(10, 40)]
g = galaxy.generate("spiral", seed=1, count=150)
g.route(0, 42)                            # the jumps from system 0 to system 42
s = g.system(42)                          # planets, moons, belts, stations, gates
s.layout(scale=1.0)
gate = registry.build("space/warp_gate", "hex", 2, to=s.name)
```

```sh
python -m procibattle space sky nebula --cubemap 1024
python -m procibattle space planet terran,gas_giant --seeds 0-3 --render 512
python -m procibattle space star yellow,red_giant
python -m procibattle space system yellow --seeds 0-2
python -m procibattle space galaxy spiral --systems 5 --cubemap 256
python -m procibattle kit --kits space --seeds 0-1 --formats glb
```

![space skies: deep, nebula, core, void, dust and cluster](docs/space_skies.png)

![planets of each kind, lit, with clouds and rings](docs/planets.png)

![planet maps: a terran surface, its clouds, city lights at night and gas giant bands](docs/planet_maps.png)

![stars, from blue giants to neutron stars](docs/stars.png)

![galaxies: spiral, barred, elliptical, ring, irregular and cluster, with lanes and territories](docs/galaxies.png)

![star system maps, and a whole system as a model](docs/systems.png)

![planet and star models](docs/space_bodies.png)

![stations and warp gates](docs/stations.png)

![asteroids and space props](docs/space_props.png)

![asteroid fields: a belt, debris and crystals](docs/asteroid_fields.png)

![the space atlas](docs/space_atlas.png)

### Planet landing: from orbit to the ground

`procibattle.landing` takes a `space.Planet` from a ball in the sky down to ground you can walk
on. It works the same way on every rocky kind.

- **The surface from far away.** `Surface` cuts the planet into a cube sphere: six faces,
  each a quadtree of square patches. `select(eye)` gives the patches to draw from a camera
  position. Patches near the camera split into four, down to a few hundred metres across.
  Far patches stay big, and patches past the horizon are left out.
  - `patch(key)` and `patches(keys)` (faster for many at once) give each patch as arrays for a
    GPU: positions relative to the patch's origin (float32 is precise enough that way), normals,
    colours, biomes, triangle indices, a skirt that hides cracks between levels, and the sea
    surface over it.
  - `patch_model(key)` gives the same patch as a textured model in the space atlas.
  - Heights come from the planet's own fields, so the continents and seas are the ones on its
    texture from orbit. Finer fractal detail is added at every scale, down to tens of metres.
- **The landing site.** `Landing(planet, lat, lon)` picks a good site if you don't give one.
  The site's biome sets the region style through `space.SURFACES`. Worlds without life use
  the other-world styles instead.
  - The ground at the site is a region, populated by the existing generators. A settled world
    has farms, villages and towns of an era with roads between them. Others get alien plants,
    crystals, vents and craters.
  - A landing pad goes on the flattest dry ground near the middle, with a ship on it. On a
    world nobody lives on, the pad is part of a colony: habitat domes and modules, a
    greenhouse, a mast, solar arrays, tanks and a drill rig.
  - Inside the region's square, the sphere lies exactly on the region's ground, so patches and
    chunks meet. Over the next few km it bends back into the planet's curve, and its colours
    fade into the planet's.
- **Getting down.** `descent(steps)` gives camera positions from three radii out down to
  40 m over the pad, each with its stage. `stage(altitude)` tells you what to draw:
  - `space`: the planet as one body
  - `orbit` and `high`: patches
  - `low`: patches, plus the region's chunks
  - `ground`: the region's chunks, sky and haze
- **On the ground.**
  - `sky()` gives the sky seen from the surface, tinted by the planet's air. A world without
    air gets a black sky full of stars.
  - `haze()` gives the colour and depth of the air.
  - `gravity()` gives surface gravity from the planet's size and kind.
  - `info()` gives the site's biome, style, hazard (vacuum, heat, toxic...), era and the
    landing zone.
- **Frames.** Positions are metres in the planet's frame. `to_local()` and `to_planet()`
  convert to and from the region's frame (x east, y up, z south), where the chunks and their
  instances live.
- **Previews.** `view(step)` renders a frame of the descent in pure numpy. It is slow and is
  only for docs and checks. A game draws the same arrays on the GPU.

```python
from procibattle import landing, space
site = landing.Landing(space.planet("terran", 6), seed=6)
site.info()                                   # biome "shore", style "coast", era "medieval", ...
for step in site.descent(8):
    keys = site.surface.select(step["pos"])   # what to draw from here
    patches = site.surface.patches(keys)      # origin + float32 arrays each
    if step["stage"] in ("low", "ground"):
        ...                                   # and the region's chunks: site.chunk(ci, cj)
r = site.region()                             # region.Region: settlements, chunks, instances...
site.zone                                     # the pad (or colony) and ship placements
landing.sites(space.planet("arid", 2), 6)     # six places worth landing, by biome
```

The `landing` kit (space atlas) has the pieces:

| asset | variants |
| --- | --- |
| `landing/formation` | boulder, outcrop, basalt_column, vent (glowing lava), crystal_cluster, crystal_spire, hoodoo, ice_spike (`tone`: grey, dark, red, ice, pale) |
| `landing/flora` | bulb, tendril, glowcap, spire, fan: alien plants, some glowing (with a light) |
| `landing/outpost` | landing_pad (`meta["pad"]`, a `land` spot), hab_dome, hab_module, greenhouse, comms_mast, solar_array, drill_rig, tank, colony (all of them round a pad) |
| `landing/site` | each rocky planet kind: the landing site's chunk as one prefab |

```sh
python -m procibattle space land terran,arid --seeds 0-2           # region, zone chunks, descent path
python -m procibattle space land barren --lat 12 --lon -40 --engine godot --views 320
```

Each landing folder is a region folder (see [Regions](#regions)) with `landing.json` (the
site), `sites.json` (other places worth landing) and `descent.json` added. `--views` also
renders `descent.png`.

![landing on a settled coast: from orbit down to the village by the pad](docs/landing_descent.png)

![landing on a red desert world, by its colony](docs/landing_descent_rust.png)

![the quadtree seen from 40 km up: each level a colour, finer near the camera](docs/landing_lod.png)

![landing sites on barren, arid, toxic, crystal, ice and lava worlds](docs/landing_sites.png)

![other-world regions: barren, rust, volcanic, toxic, crystal, frozen and dust](docs/landing_regions.png)

![the landing kit: rock formations, alien plants and outpost buildings](docs/landing_kit.png)

### A living universe

`procibattle.universe` (standard library only) is everything that goes on whether you're there or not: systems joined by
gates, seven peoples with likes, wars and peace of their own, stations and towns that make, eat and trade twenty-three goods,
and well over a hundred wings of ships about their business. Two hours of it take under a second.

```python
from procibattle import universe
u = universe.Universe(seed=7)              # docked at your home port, with a shuttle and a little money
u.step(1 / 30)
here = u.places[u.you.place]
u.buy("water", 10); u.markets(); u.deal(here, 30)   # trade: prices follow what's in store
job = u.board(here)[0]; u.accept(job)      # deliver, carry, supply, hunt, patrol, scan, marked raiders
u.for_sale(here); u.fit(u.ship, "guns")    # ships from shuttle to carrier, and what's fitted to them
ship = u.buy_ship("miner"); u.order(ship, "mine")   # your own ships trade, mine, guard or come along
u.standing("league"), u.at_war("league", "engine"), u.news[-3:]
saved = u.to_dict(); u = universe.Universe.from_dict(saved)
```

What things are made of: ores (iron, copper, nickel, space rock, silicon), ice and gas are mined; energy modules are made
of sunlight; and factory stations turn energy and ores into manufacturing supplies, which every other good is made of,
and construction supplies (twice as much of each), which ships, stations and repairs take. A factory has up to four
lines (`universe.LINES`), and something somewhere makes everything. `u.short(yard, "cruiser")` says what a yard still
needs to build one, `universe.build_cost("cruiser")` what it takes, and `u.patch(ship)` mends one from her own hold.

A universe can also begin as you say. `Universe(seed, plan={...})` takes your ships, money and goods, what each people
think of you, who's at war, and the systems themselves, laid out by hand as far as you care to: a galaxy may be one
world with one town on it. `universe.PLAN` has it all, `problems(plan)` says what's wrong with one in words, `layout(u)`
gives the systems of a universe there is, to start changing from, and `adjust({"league": {"name": "..."}})` gives the
seven peoples other names and tempers.

`procibattle.skirmish` is what's close by: a `Scene` makes the wings near you into real ships with pilots, and does guns,
turrets, missiles, shields, docking, gates, asteroids to mine, cargo adrift, wrecks and signals to find, ambushes, and an
autopilot (`sc.auto = ("dock", place)`) that goes through as many gates as it needs. It steps the universe too. A battle
of 26 ships takes about 3 ms a step. Draw it with `procibattle.hifi`: the stations are the same size and shape.

Docks bring ships in themselves (`procibattle.berthing`). Once yours is through a hangar's mouth, `sc.tow` is set and the
dock flies it: to its pad (`sc.berth` says whose), a turn at a steady rate to face the way out, and down. Ships too big
for a hangar are laid alongside an arm. `sc.leave(led=True)` lifts it and sends it out the same way. Listen for the events
`("tow", place, out)`, `("docked", place)` and `("cast", place)`.

Off the ground of a planet `sc.lift_off()` does as much (`procibattle.liftoff`): the engines wind up, she rises and lifts
her nose, and hangs there, yours; or you have her as soon as she's clear of the ground, if somebody moves the controls.
`sc.rising` is set meanwhile, and the events are `("rising", body)` and `("aloft", body)`.

**Friends** can be in one galaxy, each with a program of their own. `procibattle.convoy` keeps the programs' Universes
the same: `Convoy(u, seat, seats, names, send, clock)`, made before the Scene, sends small messages (plain data for JSON)
through a `send(msg, to, key)` of yours, and takes what the others sent in `hear(seat, msg)`. The first seat's program
runs what nobody's near, and each ship is flown by the program of whoever's nearest. Places, wars, opinions and what
your people own are everybody's; money, ships, crew and jobs are each one's own, and `give(seat, credits)` hands some
over. Friends are movers in the Scene (`m.friend`), and `duel=True` lets their shots hurt each other. On a planet
`procibattle.caravan` does the same for an `Outland`: its people, beasts, mechs, works and craters are the same for all
who walk there. What's nonsense in a message is passed over. `tests/test_convoy.py` runs several over a net that's late.

Ships of a corvette's size and more carry **drones** (`procibattle.drones`, `universe.DRONES`), and so do everybody
else's. Cargo drones have a gripper and one blaster, combat drones twin blasters and a turret that burns missiles and
mines within 2 km, freight drones take goods to a market and back without docking, and construction drones mend and
build. They work within 30 km of their ship, more with better drone control, and `hifi.hulls.make("combat drone")` is
one to look at.

```python
from procibattle import drones
c = u.ship                                      # c.bays: how many she holds
u.buy_drone("combat drone"); u.buy_drone("cargo drone")
drones.assign(c, "combat drone", "missiles", 1) # guard, intercept, missiles, bomb, collect, scrap, repair, scout, build
scene.drones_out = True                         # and home again with False
scene.out_drones()                              # those that are out, with m.drone (its job) and m.mode
scene.trade("sell", place.id, "water", 20)      # by freight drone, from where you are
scene.hulks                                     # what's left of ships, to cut up for scrap
```

A guard fights within 15 km, an interceptor as far as the signal carries, and a bomber flies into its target for four
times the hull it has left. A scout goes out of reach altogether, round the system, and comes home with what it saw.

Ships sail with **crews** (`procibattle.crew`): pilots, gunners, engineers, pursers and marines, hired in harbours and
towns, from the one seat of a fighter to a dreadnought's 500 berths and 240 bunks for marines. Each has a name, a level
from 1 to 5, and experience that comes of doing the work; you promote those who are ready, and pay them more. A good crew
is worth up to 40% more from every gun, shields back twice as soon, a hull that's mended under way, a handier ship and
better prices. Wages fall due every ten minutes, and after three missed paydays they walk off.

```python
p = u.places[u.you.place]
u.recruits(p)                                   # who's looking for work here: .name, .job, .level, .fee, .wage
u.hire_many("gunner", 5); u.hire_many("marine", 6)
u.ship.skill("gunner")                          # 0 to 1: how well that's done aboard
for h in u.risers(): u.promote(h)
```

Your other ships come along in up to six **wings** (`procibattle.fleets`), each in a formation of its own: wedge, line,
column, wall, ring or loose. A ship on her autopilot knows the simple orders (follow, hold, dock, attack that) and shoots
back; one with a pilot aboard protects you, intercepts, screens you from fighters or from missiles, hunts, scouts the
system or explores new ones, and is better at it the better the pilot. Carriers take small ships aboard, launch them and
have them back, yours and everybody else's, and you can fly one of them yourself and land again. Ports have mercenaries.

```python
u.put(ship, 2); u.form(2, "wall")
scene.command("screen", 2); scene.command("attack", None, scene.target); scene.command("dock", ship)
u.stow(fighter, carrier)                        # in harbour, or beside her; 12 to a carrier, 30 to a supercarrier
scene.launch(); scene.recover(); scene.switch(fighter); scene.lands_on()
u.hire_ship(u.mercenaries(p)[0])                # half an hour of a ship and her crew
```

Nobody has to go down with a ship (`procibattle.bailing`). When a small one of yours is lost you're in a **suit**, with
ten minutes of air, to go aboard another ship that's near, reach a harbour or be picked up; from a big one you get away in
the **captain's yacht**, a fighter, and her crew in escape pods make for the nearest harbour, where they sign on again for
nothing. Those you fight sometimes get out too (about one fighter in seven, hardly ever a capital ship), and the empty
ship is yours to claim, like the odd one that's been adrift for years.

```python
scene.bail()                                    # you leave her, on purpose: she stays where she is
m = scene.boards()                              # what you could go aboard of, or claim, from here
scene.claim(m) if m.empty else scene.over(u.craft(m.craft))
scene.suited, scene.air; scene.pickup()         # the harbour they bring you to
u.old_hands(p)                                  # your people who wait there
```

Big ships and stations are taken by **marines** (`procibattle.boarding`). Bring her shields down, put her engines out
(`scene.low` aims for them, and holds fire once they've stopped) and send the pods before the shields come back. They cut
in, the sooner the more her hull has suffered, and then somebody falls every three seconds: heads times skill against
heads times skill and five for being at home, three shots in four hitting at level 1, and as many hits to kill as levels.
You hear how it goes over the radio. A station is fought as a mover (`scene.besiege(place)`), shoots back, and once taken
is yours, stores, works, dues and all.

```python
scene.boardable(mover)                          # why not yet, "" when they can go, None when there's nothing to take
scene.board(mover); scene.raid; scene.recall_marines()
u.seize(place); place.owner == "you"
```

Some of those who are killed get a call for help out first. From outside there's muffled firing to be heard, and the ship
shudders when something goes off in her (`("din", id, what)` among the scene's events).

You can go **with them** (`procibattle.storming`): fly a pod across yourself, get hold of her hull at no more than 70 m/s,
hang on while it cuts through, and fight on foot with nine at your side and the rest on the other decks. A pod that's
shot down leaves you in your suit, with the usual chances. Fall aboard, and that's the end: nobody in there will carry you
to a harbour, and a game should throw its save away.

There's one ship made to board stations from inside: the **Marauder**, medium-sized, with a cockpit, quarters and bunks
for thirty marines, for sale in one port of the galaxy. She docks wherever they aren't your enemies, and it goes straight
to the fight: down the ramp, find whoever commands, and the rest give up when they fall. Their people are your enemies
from that moment (half of what there is to lose, and never better than hostile).

```python
scene.go_along(mover); scene.auto = ("pod", mover.id)       # ("storm", id) among the events: the door's open
fight = scene.go_in(interior, "league")                     # storming.Melee: walk, shoot, step, over ("won", "lost")
scene.take_helm(); scene.go_home()                          # ("slain", whose) among the events: it's over for good
u.marauder_at(); scene.may_storm(); scene.storm_within(interior, at)      # docked, in the Marauder
```

**Construction ships** (the `constructor` class) build stations out of what's in their holds (`procibattle.founding`):
construction supplies, manufacturing supplies and energy modules, over some minutes, quicker with engineers and
construction drones aboard. A station shot to pieces is a ruin, which can be built up again for less. Every people has a
construction ship, sees to its ruins, and builds in systems it has taken. Construction ships also build small and medium
ships and drones aboard, carriers small ships and drones, other capitals drones, and cargo ships a drone an hour.

```python
scene.may_build("factory"); scene.build("factory", "Lantern Works", ["food", "energy"])      # place.kind == "site"
u.ruin(place); scene.rebuild(place); scene.make(u.ship, "corvette"); u.may_make(u.ship, "combat drone")
hulls.make("constructor"); stations.ruin("port"); stations.site("yard", stage=2)             # their models
```

**Designs and research** (`procibattle.designing`): you can build what you've a design for. A few come with you; others
are bought at yards, or learnt by taking a captured ship to pieces at a yard of your own, which then builds them out of
supplies. A hull of your own is a kind like any other: its shape, wings, engines, paint and what's fitted are all in its
name, so it saves, flies, is priced and is drawn (`hifi/drawn.py`) as the built-in classes are. Research makes every
ship of yours a little better, for know-how (from scans, finds, ships taken apart and stations of yours) and money.

```python
u.buy_plans("corvette"); u.take_apart(captured); u.lay_down(yard, "corvette")        # a yard of your own
kind = designing.code("frigate", {"fore": 14, "wings": 2, "engine": 13, "hold": 7}, "Long Night")
u.unsound(kind, "aumbrel"); u.keep(kind, "aumbrel"); hulls.make(kind, "aumbrel")     # "" if it can be built
u.cost_of("engine"); u.begin("engine"); u.you.tech                                   # {"engine": 1} in a while
```

**A people of your own** (`procibattle.realm`): once you've a station you can give your people a name, colours and a way
of building. A system is theirs when you've a station there and its old people have none left; its towns come with it and
pay taxes, and grow fond of you or, taxed too hard or hungry, leave for the nearest people. Traders, miners, patrols and
builders come by themselves, fleets if you pay for them, from a shipyard at your capital. Whoever lost a system to you is
at war with you, and comes to take it back when nothing of yours is there to stop them; stations you hold in somebody
else's system are wanted back too. Peace is bought, or offered when they've had enough; allies join your wars.

```python
u.declare("Tern Hollow", (0.4, 0.8, 1.0), "cut")                     # u.may_declare() says why not, "" if you can
u.annex(system.id); u.set_capital(system.id); u.realm["tax"] = 2     # u.may_annex(i) as well
u.realm["fleets"] = 2; u.aim(system.id); u.accounts()                # {"taxes": ..., "patrols": ..., "fleets": ...}
u.start_war("engine"); u.peace_price("engine"); u.make_peace("engine"); u.ally("league")
```

**Everything that's yours** (`procibattle.holdings`), from one end of the galaxy to the other: a tree of stations with the
ships that belong to them, wings under whoever leads them, ships aboard others under those, to filter and sort. Orders
reach a ship wherever she is, and each has a habit: what she does when there's nothing else, or when you leave her. People
go between ships and stations by **pod**, new hands from any harbour you know too, and so do you: from anything bigger
than an interceptor, or from a harbour, to any ship of yours. Pods are too quick to be shot at and always arrive.
Construction ships build what's ordered from afar, one thing after another: stations, and beside other places **survey
satellites** (they tell you all that goes on in a system), **minefields** and **defence platforms**. Engineers posted at a
yard make it quicker, and marines throw out whoever comes to take a station back.

```python
u.holdings(system=None, kind="war", text="tide", sort="far")         # [Own]: .what, .it, .under, .hit
u.send(c, place.id, "trade"); u.order_wing(1, "follow"); c.habit = "patrol"; u.doing(c)
u.transfer(c.crew[:3], c, yard); u.hire_from(port, hand, c); u.coming()
u.commission("platform", system.id, by=place.id); u.set_lines(factory, ["food", "energy"])
scene.change(c)                                                      # you go yourself: seconds taken, or None
afield.make("satellite"), afield.make("mine"), afield.make("platform")       # their models
```

**Underground** (`procibattle.underground`): there are caves on every planet with ground to stand on, seven to ten rooms
of real rock with ore, crates and creatures in them, the richest furthest in. The cutter digs: pits in the ground
outside, and any wall inside. A pit five metres deep opens on diggings of your own, that go wherever you cut. All of it's
kept with the save. `Cave` works by itself too, for a mine in any game: a floor to walk on and meshes to draw.

```python
land.go_under(land.caves_near()[0]); land.cave.rooms; land.come_up()
c = Cave(seed=3); c.dig((60.0, 24.0, 12.0), 1.4); c.floor(60.0, 24.0, 12.0)
for k in c.stale: mesh[k] = c.arrays(k)                              # only what has changed
```

**Creatures of your own** (`procibattle.taming`): walk, don't run, and hold what one likes (each build likes something
else); it comes to look, and fed often enough it's yours. Up to six, three with you: they follow you into caves and on to
other planets, go for whatever goes for you, creep off when beaten and come back well, and the big ones carry you.

```python
land.likes(m.species); land.feed(m); land.pets                       # [{"name": ..., "order": "follow", ...}]
land.tell(pet, "stay"); land.free(pet); land.mount                   # "follow", "stay" or "rest" (aboard)
```

**Mechs** (`procibattle.mechs`): each people has a light one (quick and thin, a shoulder and an arm to put weapons on, and
jets that lift it to the edge of the air for as long as the capacitor lasts), a heavy one (slow, very hard to kill, four
mounts, ships' own guns on its shoulders; it can't jump, but it can be dropped from orbit with you inside), a tank and a
big slow unarmed builder that puts up ramparts, gun towers, drills, mech bays and shield domes. What each people's good at
shows: tracks, four legs, wings to glide on, shields in place of guns, hides that hide it. Towns and camps have them,
fronts between peoples at war are fought with them, and one that's empty can be driven off. Power armour goes over the
suit. `hifi.mechs` has the models: bones, a walk, weapons to hang on them, and a seat inside.

```python
m = u.buy_mech("heavy", "league"); u.arm(m, "shoulder.l", "naval gun"); u.stow_mech(m, ship)
land.drop(m, way); land.climb(m); land.step(dt, move=(0, 1), fire=True, dig=True, jump=True); land.blow()
land.raise_work("dome"); land.order_mech(m, "follow"); land.buy_armour()
model = hifi.mechs.make("light", "aumbrel"); model.pose(phase, stride=1.0, spread=1.0)
```

**Mechs as big as ships** (`procibattle.colossus`): each people builds a colossus, a quarter of a kilometre tall, that
fights in space with its guns and its fists, and a bearer, a long open frame that carries one in its arms. A colossus
can be let fall on a planet with you inside, but it never comes back up: its own weight breaks it in ten to twenty
minutes. Great fleets bring them, and now and then one's been dropped on somebody else's battle.

```python
c = u._craft("colossus", "grown", "Old Oak"); u.stow(c, bearer); u.clamped_on(bearer)
q = u.set_foot(c); land.drop(q, way); q["ends"]                      # when it gives way
scene.in_reach(); scene.swings; colossus.hold_of("bearer")           # who a fist would reach; where it's carried
```

**Genome Corp** (`procibattle.genome`): nobody knows what became of them. Three mechs of theirs are left, and each
galaxy has one of the three (its seed says which), in a vault that takes some finding: ruins, old stones and wrecks
tell of it a line at a time. It can't be bought, copied, sold or destroyed. Beaten, it loses its arms, legs and weapons
and lies there; left alone for a day of the game's (an hour of yours) it's whole again. The light one flies for good.
The heavy one has shields, long leaps, and a great beam, once a day, that ends any ship it hits in the sky. The third,
the Chimera, is a ship as well: she flies, lands, walks and takes off again, with shoulders that aim themselves (at
hostiles, your target or missiles), a cannon in her arm and a clamp on her back for a small ship.

```python
u.vault_lines(); u.vault_known(); u.vault_at()                       # what's been learnt, and where that is
land.walk_on(u.ship); land.walk_off(); u.turrets = "missiles"        # the Chimera, on the ground
genome.back_in(u, q)                                                 # seconds till it's whole
```

**Their ships** (`procibattle.genomeships`): they built one of each class that fights, twelve in all, and two of them are
left in any one galaxy (its seed says which two, and where). They drift with their lights off a long way from anywhere,
with something still guarding them; the same ruins, stones and wrecks tell of them, and people in bars. The scout, the
interceptor and the fighter are **suits**: a cockpit, two beams that fire ahead, engines, and four long arms that close
round a ship of the same class, whose guns, thrusters and shields it then has the use of. The others have four docks for
small ships outside, on arms, besides any hangar. Like the mechs they can't be bought, copied, sold or destroyed.

And **a car** (`procibattle.spacecar`, kind `"spacecar"`), one in every galaxy, found the same way: small enough for any
hangar, with a jump drive, heavy shields and one laser in its nose. Landed, it drives: it hovers over ground and water
alike, turns where you look, and held up it climbs till it's a ship again.

```python
u.strays()                                                           # [(kind, system, body, place, number)]: not found yet
u.genome_clue(r); u.stray_lines(i)                                   # what somebody knows; all you've been told
c = u.claim("fighter!genome", "aumbrel"); u.stow(fighter, c)         # its arms round a fighter
u.rider(c); u.clamped_on(c); genomeships.hold_of(c.kind, i)          # what's in them; where that is
land.walk_on(u.claim("spacecar", "aumbrel"))                         # their car, where it stands: you're driving
```

And **a station** (`procibattle.arcology`, kind `"genome"`), one adrift in every galaxy. A construction ship can put it
right: it then does three quarters of what it was made for, and never moves again. Or a yard of yours can take it apart to
learn how it's made, which costs a good deal more, and then you can build new ones. It's a core with a hangar, docks
outside for one large ship, four medium and eight small, room inside for a hundred more, a mall, and an apartment that's
yours to furnish (`procibattle.homes`). The rest is modules that you put together on a grid, four decks up and four down:
walkways, halls, gardens and homes to walk through; turbolifts; and factories in three looks, solar panels, water, turrets
that shoot straighter with somebody in them, shields, a shipyard, skunkworks whose drones study other peoples' capital
ships, barracks that throw boarders out, and a whitehole drive that takes the whole station to another system.

```python
u.karyon(); u.salvage(constructor, u.karyon())                       # found, and put right
u.may_unravel(ruin) or u.unravel(ruin)                               # or studied; then u.found(constructor, "genome")
u.may_raise(p, "factory", (4, 0, 0), turn=3) or u.raise_module(p, "factory", (4, 0, 0), turn=3, look=1)
u.turns_for(p, "turret", (3, 0, 1)); u.docks(p); u.lift_stops(p); u.man(p, module, True)
u.may_leap(p, system) or u.leap(p, system)                           # seconds to go: p.has["leap"]
homes.put(p.has["home"], arcology.home_rooms(), "sofa", (12.0, -180.0), 90)      # hifi.arcology's rooms
hifi.arcology.deck(1, level=0, rows=p.has["modules"], home=p.has["home"])       # an Interior to walk about in
hifi.arcology.module("drive"); hifi.furnish.make("sofa", homes.COLOURS["Teal"])  # models
```

**Ships that work for a living** (`procibattle.workships`) come in every size, and each people has the ones it cares about:
`WORKS` gives a people's miner, freighter and salvager. The League mines with strip miners 760 m long; the Courts make do
with wreckers. A **salvager** has a dock open to space beneath her that takes a wreck, or a ship nobody's in, of her own
size or smaller: it's cut up for more than drones would get out of it, or rebuilt, as good a ship as she was but for a
fifth of everything (`Craft.worn`). She alone carries salvage drones. The peoples do it too: a lost warship is fetched and
sent out again. A **pocket carrier** takes four small ships about in open clamps. Every system that's somebody's has a
police one, with three fighters and a clamp to spare, or a pirate's ship in it: her captain may sell it to you, or have
you up for asking.

```python
workships.kind_of("league", "mine")                                 # "strip miner"
x = sc.salvage(); sc.may_take(x) or sc.take_in(x)                   # into the dock with it
u.dock_lacks(c) or u.dock_work(c, "rebuild")                        # or "scrap"
sc.command("salvage", c)                                            # one of yours does it by herself
m = sc.police(); m and sc.bribe(m, 1.6)                             # the ship, or "" and you're wanted
u.wanted("league"); u.fine("league"); sc.settle("league")
```

**Radar** (`procibattle.radar`): `sc.contacts()` is everything a ship's radar has, nearest first, and whose side it's on:
`"foe"`, `"ally"`, `"neutral"`, `"yours"`, or `"object"` for what can't hurt anybody (wrecks, cargo, traders,
stations that aren't an enemy's). By itself it sees 20 km, further with a better scanner; holding a scan (`scan=True` in
`sc.step`, four seconds) sends out a ping, and for a minute it shows all there is within 250 km.

**A colossus that stays** (`procibattle.strongholds`): one that's come down never leaves again, but before it gives way, or
afterwards, it can be made into a base. It kneels, and there's a dock by it for a ship of medium size, pads for two small
ones, two shops, a bar, and works that build tanks, builders, light mechs and small ships. It's a place of yours like any
other, and what broke lies where it fell until something's made of it.

```python
land.may_settle() or land.settle_giant()                            # why not, or the Place; it takes supplies, from any hold
u.may_make_there(p, "tank") or u.make_there(p, "tank")              # or "fighter", or any small design of yours
land.berths(p); land.free_berth(p, "M")                             # which ships of yours stand where
```

**Cyber cities** (`procibattle.cybercity`, and `citylife`, `citycars`, `citywork`, `citytales`, `emporium`,
`lodgings`): some
planets have a city of three to ten square kilometres, one block after another, with streets that are really there. Cars
drive on the right and stop for people, others fly over them. Shops, bars, hospitals, police stations, offices and
megabuildings, with a lift to fourteen floors, are gone into; parks have trees from Earth and ponds. Gangs hold corners,
the police mind what they see, and those who die wake in a hospital. There's work over the counters, and people worth
knowing, whose stories go on from one favour to the next until they're friends who do something for you. Flats and houses
are let and sold, and furnished. A shop hands you small things; ships' parts and other large ones are at the nearest
space port twelve hours later. Ports and yards sell the same at once. A ship that flies into a tower is thrown back.

```python
p = u.cities()[0]; c = cybercity.plan(p.seed, p.has["city"]["km2"]) # its blocks, doors, streets: c.way(a, b), c.free(x, z)
land.city.inn(land.p); land.go_to(land.city.way(x, z))              # where you are in its streets, in metres
j = land.board(land.desk(door))[0]; land.accept(j); land.job_leg(j) # what to do next, where, and how long there is
land.contacts(); land.talk_to("doctor")                             # who you know, and what they want of you
q = u.lodging(p, door, level=6); u.rent_home(q) or u.buy_home(q)    # "" or why not
u.purchase(("fit", "engine"), p); u.parcels                         # sent on to a port
land.crime(0.4); land.heat; land.pay_fine()
```

`python -m pytest tests/test_cybercity.py` plays all of it through. `hifi.city`, `hifi.cityrooms` and `hifi.traffic` are how
it looks, near and from far off.

**Cybernetics and robots** (`procibattle.cybernetics`, `robots`, `automata`): eight places in a body for parts, whose
strength, rarity and extras are rolled as guns' are. Cyber cities' clinics fit them, and so does a back alley surgeon on
one or two stations of a galaxy, cheaper and with worse luck. A full conversion leaves only the brain: 200 more health, no
need of air or a suit, and power armour still goes on over it; but only metal mends one and it runs on energy. Crew can
be robots, cyborgs or borgs, and one in a hundred of the marines you meet is: a cyborg counts for ten of them and a borg
for twenty. When a boarding goes badly your marines call, and you can join them. Some robots have minds of their own:
paid and treated well they never turn on you, but otherwise one may take over a ship's systems, and has to be found.
In small places at the galaxy's edge there's sometimes one wearing a dead person's face.

```python
from procibattle import cybernetics
u.surgeon(p); u.implants(p); u.implant(p, part)                     # "clinic", "alley" or ""; "well" or "badly"
u.convert(p); cybernetics.body(u)                                   # what all of it comes to
u.refit(p, ship, hand, "cyborg"); u.bonus(ship)                     # a crew's bodies, and tempers
scene.may_join(); scene.join_raid()                                 # go over to marines who are losing
scene.may_face(); fight = scene.face(interior, deck)                # after a robot that's loose aboard
scene.watch(deck, dt); fight = scene.unmask(interior, deck)         # somebody on a station who isn't
```

`you.more["cyber"]` has the settings: `trade`, a conversion's price, can be turned off.

**Racing** (`procibattle.raceways`): one machine for everybody, in sixteen paint jobs, and no weapons. In space the
courses are tubes of forcefield, kilometres long, bored through asteroids (`"reef"`) or strung close round the star
(`"flare"`); on planets they're pipes with antigrav on the inside, all the way round (`"pipe"`), or roads for cars
(`"circuit"`). Rings and strips fill a boost, and so does following somebody closely. Fifteen others race you, better
ones in each of three leagues.

```python
from procibattle import raceways
for way in u.raceways(p): u.race_entry(way, league=0)               # what's raced from a place; pays the fee
course = raceways.Course(way["kind"], way["seed"])                  # on a planet it's given the ground: high(x, z)
heat = raceways.Heat(course, league=0, paint=5, name="You")
heat.step(1 / 60, steer=0.2, lift=0.0, throttle=1.0, brake=0.0, boost=False, hop=False); heat.take()
u.race_done(way, 0, heat.me.place, heat.me.best_lap)                # the prize
```

`hifi.raceway` has the ship, the car, and all that stands along a course. `python -m pytest tests/test_raceways.py` runs
some races.

**The hollow world** (`procibattle.hollow`): one planet in each galaxy was built. Bring 300 t of energy modules and 60 t
of circuits to the ring over its pole and it opens: there's a system inside, `System.inside`, with land all the way round
its wall and a small sun in the middle, and room for twenty-four stations. Bases go up on its ground out of a ship's hold,
a Genome station inside takes the whole world along when it leaps, and stores enough make a lance of the well, which
destroys any ship, station or town in the system it's in, but for cyber cities. A week later (seven hours of play) the
grey come for it, in waves of ships that nobody else can hurt. Lose all that's yours there and they've a world with a
lance, and go on to everybody else's.

```python
u.hollow["state"], u.hollow_clue()                                  # "asleep"; what people tell you about it
if not u.may_waken(): u.waken()                                     # you're at u.well(), with what it takes
inside = u.systems[u.within_id]; u.raise_base(u.ship, way)          # way: a direction of the planet's own axes
u.arm_lance(); u.fire(u.lance_targets()[0][0]); u.greys(); u.beaten()
```

`plan={"hollow": {"grace": 2.0, "waves": 5}}` changes `hollow.SETTINGS`, and `hifi.hollows` has the well, the lance and
the grey's two ships. `python -m pytest tests/test_hollow.py` plays it all through.

**The Prometheus** (`procibattle.prometheus`): the prize for beating the grey, and there's one of her. A frigate that
handles like something half her size, with heavy shields and quick light guns meant for fighters, flak among them. Ships
stand on her open deck (one medium, two small) or are beamed into a pocket of nowhere, which holds 200 small ships, or 20
medium ones, or a mix. She makes a combat drone an hour out of nothing, keeps sixteen and flies eight. A Genome station
with a `"gate"` module sends ships into her pocket from wherever it is, and has them back. She can't be sold, or lost: she's
laid up for a day.

```python
c = u.prometheus()                                                   # the Craft, or None
u.pocket(c), u.on_pads(c), u.to_pad(o), u.to_pocket(o)               # (11, 200); who's on her deck; from one to the other
scene.beamable(), scene.beam_in(m), scene.beam_out(o)                # what's near enough; "" or what's in the way
scene.take_gun("starboard")                                          # behind her flak
u.beam(place, o), u.beam_back(place, o)                              # by a station's gate
```

`hifi.flagship` has her, with sixteen rooms and corridors to walk about in: a bar with the stars in front of it, an observation room,
baths, a fighter shop, a room for robots to charge in, two guns, her deck, and quarters to furnish. `plan={"off":
["prometheus"]}` leaves her out. `python -m pytest tests/test_prometheus.py` tries all of it.

**Leaving things out**: `procibattle.features` has the list of all that a universe may have in it (`FEATURES`: cities,
racing, mechs, cybernetics, caves, police and so on). `Universe(1, plan={"off": ["cities", "racing"]})` makes one
without them, `u.allows("mechs")` says whether something's there, and `u.turn("caves", False)` leaves it out later on.
`plan={"cyber": {"robots": 0.0}}` changes `cybernetics.SETTINGS`, and a world in a galaxy laid out by hand may have a
`"city"`. `u.heard = f` has `f(kind, key, n)` called with whatever's been done.

**Craters**: whatever comes down hard on a planet, or bursts on it, digs into it: a mech from orbit, shells, missiles,
fire from ships. The hole's really there, with a rim, burnt ground round it and a bottom to walk about on, and it's
kept with the save (the eighty newest or biggest of each planet). Fighting near a town, a base or a station has it
built and mended slowly for hours of the game's, and a town that's hit makes less till it's put right.

```python
land.crater(way, wide=12.0, deep=3.0); land.burst(place, damage=900, wide=18.0, side="you", by=0)
land.fought(place); land.peace(place); u.trouble(town); u.peace(town)    # 0 to 1: how bad, and how fast things mend
```

**Fire from orbit** (`procibattle.barrage`): ships over a planet fire on it. Yours do where you point, or at will at
whatever's hostile near you, and they aren't careful: shells don't know who you are. So do those of whoever's against you.

```python
land.overhead = barrage.over(scene, land.body); land.call_fire(p)    # "" or why not
land.fire_at_will(True); land.danger(p)                              # shells coming down near p
```

**Prototypes** (`procibattle.prototypes`): of every class, each people has one ship there's no other of. She's three times
as good as the rest of her class, or as good as the middling ship of the next size up, whichever is less, and can do
something no other of her class can: a turret to man yourself, a veil, a jump drive, a lance, a dome, a drone hive,
landing gear on a dreadnought, a hangar on a cruiser, a dock that mends capital ships on a carrier's side. No two of a
class have the same gift. Now and then a people tries one out, with an escort; a yard that trusts you may sell you one;
and one that's lost is a long while (an hour) in the building again. The Reavers have one too: Old Hunger, a
colony in a hollowed asteroid that jumps from system to system, and raids go out from wherever she is.

```python
prototypes.PROTOTYPES["cruiser!league"]                              # {"name": "Small Mercies", "gift": "hangar", ...}
u.grant("fighter!league"); u.missing("cut"); u.colony()              # yours; those nobody has now; the Reavers' own
scene.use(); scene.gift_wait(); scene.in_use(); scene.jumps()        # what she can do, and where a jump would reach
hulls.make("carrier!league", "league")                               # hifi/strange.py draws them
```

### On foot: planets, towns and stations

`procibattle.outland` is the same universe on your own two feet. An `Outland` is one whole planet to walk: hills to
climb with a small jet pack, five to seven kinds of creature (some shy, some not), ore, crystal and trees to cut, storms,
and a landmark every kilometre or so: camps, ruins with their wardens, wrecks, standing stones, bones, nests, lost
travellers and homesteads. Towns and homesteads have errands. You could spend a whole game on one planet.

```python
from procibattle import outland, universe
u = universe.Universe(seed=7)
town = next(p for p in u.spots() if p.kind == "town")
land = outland.Outland(u, town.body, at=town)
land.step(1 / 60, move=(0, 1), run=True)       # and look, jump, fire, dig, scan
land.mobs, land.nodes, land.things, land.sites # what's about, with places in metres from the planet's middle
land.use(land.near())                          # a crate, a relic, a tablet, somebody lost, a door...
job = land.board(town)[0]; land.accept(job)    # clear a camp, gather, hunt, find, carry
outland.craft(u, "medkit"); outland.upgrade(u, "jet"); outland.buy(u, "cell", 40)
base = land.found("Lowfield")                  # a base: floors, walls, roofs, stairs, extractors, turrets, a landing pad
land.build(base, dict(kind="wall", x=0, y=0, z=0, r=1))
```

If your player has hands, `land.touch(mob)`, `land.hold(mob)`, `land.drag(mob, place)` and `land.let(mob, speed)` (and the
same on a `Deck`) say what comes of them: people turn round, shy creatures run and bold ones don't take it kindly; small
ones can be picked up and thrown (they land on their feet), and the rest are held for a moment by an arm or a leg, and
don't shoot meanwhile (`procibattle.touching`).

And if there's a blade in those hands, give `land.ward` (or a `Melee`'s) a function of where a shot was and is that says
`"block"`, `"parry"` or `None`. Shots at you can then be seen coming (`land.incoming`) instead of being there at once: a
block stops one, a parry sends it back to whoever fired it, and you can step aside (`procibattle.warding`).

Asteroids can be dug into (`procibattle.rockwork`): `scene.dig_rock(rock, place, 1.3)` takes a bite out of one and says what
ore was in it, `scene.lodes_of(rock)` is what a scan finds, and shots and mining beams leave their marks. What's dug is a
fine grid with a smooth skin, the rest stays the mesh it was, and what's saved is the bites. `scene.work_on(rock)` has it
all for a renderer: `skin()`, and `arrays(chunk)` for each of `stale`.

So can planets (`procibattle.groundwork`): `land.bite(place)` takes a bite out of the ground and gives what came of it
(`{"stone": 2, "gold": 1}`) or says why not: nobody digs under a town's feet or lets the sea in. Pits, shafts and tunnels are
places like any other: you, creatures, shots and eyes find their floors, walls and roofs, `land.covered()` says whether
there's rock over you (then there's no weather), and `land.hall()` and `land.room()` cut rooms in it, as `land.found()` does
for a base begun under a hill. Only the numbers of what was dug are kept (`land.dug()`), and shared with friends; the ground
comes out of them the same for everybody. Each planet has three sorts of ore of its own (`groundwork.ores_of(kind, seed)`), in
rocks on its face and deeper down in richer lumps: copper, nickel, titanium, gold and gemstones among them. Close to, it's
half-metre cells made into a smooth skin, block by block (`Delf.arrays`), and beyond them the ground as it always was.
`worldground.Ground` has canyons as well as mountain ranges: `ground.canyon(d)` is how much a place is in one.

Bases can be built on them and inside (`procibattle.hideout`): `scene.found_base(rock, place, turn)` starts one for five
tonnes of construction supplies, `base.building` takes the same parts as any `joinery` building, and
`scene.base_done(rock)` digs out what it needs. `base.air` knows which rooms hold air and how much: an open hatch or
hangar door lets it out into space, and the pumps fill a room again once it's shut. A base is saved with its rock, and
friends are told of it.

Bases can be at sea too (`procibattle.seaholds`). From a ship over or in one, `scene.may_moor(kind)` says why not, and
`scene.moor(kind)` begins one before her: `"floating"`, with a deck and a cabin; `"deep"`, at the depth she's at; or
`"floor"`, on the sea floor. The last two have a hangar with a field in its door, which keeps the water out. What it gives
is a `Mooring`: a rock that isn't there, in `scene.moorings`, so everything here that takes a rock takes one, and it goes
round with its planet. `scene.hold(mooring)` puts pylons under it (`mooring.legs`) where the floor's within 400 metres,
and `scene.sink(mooring, height)` sends one that isn't held to another depth. Rooms open to the sea flood as others lose
their air, and `scene.dry` is whether there's no water about you, however deep you are. `scene.ground(body, way)` has to
give the sea's height, as it does for ships that fly under water.

A base can have a station (`procibattle.anchorage`). `scene.anchor(rock, "dock", foot)` begins a large dock on a neck that
stands on the rock (`"capital"` on a bigger rock: that one holds cruisers, carriers and dreadnoughts). Ships of every size
lie at the ends of its arms. Once it's finished it's a station like any other: a market, people, and something to storm.
More parts join on to it, and to each other: `u.free_slots(station, "factory")` says where there's room, and
`u.join(station, "factory", slot)` begins one, of a factory, refinery, shipyard, solar panels, stores, quarters, turrets
and more docks. They're built bit by bit out of the station's stores and the holds of your ships that are near.
`scene.step_off()` takes you down to the base in your suit, and `scene.back_up(station)` up again.
`hifi.anchors.make(part, style)` has the models, and `hifi.anchors.deck(style, seed, parts)` its halls, with a room for
each kind of part.

Ships of small and medium size can stand on the big ones, from 200 metres across (`procibattle.perching`).
`scene.alight(rock)` has the ship find somewhere flat, stop over it, turn upright and let herself down; flown down by hand,
gently, she stands just as well. `scene.perched` is the rock she's on, and pushing up lifts her off. Those rocks have a
faint pull of their own, `perching.pull_of(rock)`, for whoever walks about on them.

They can also come into a base by its hangar doors (`procibattle.hangaring`), on a rock of any size. `scene.may_house()`
gives a plan for the nearest door she fits through, or says why none will do, and `scene.house(plan)` has her brought in:
the door opens, she goes in nose first, is turned to face the way out if there's room for it, and is let down. Flown in by
hand through an open door, she's taken over from there. Pushing up, or `scene.unhouse()`, sends her out again, and the door
shuts behind her. Shut doors and a base's walls are solid to her. Set `ship.girth = (half width, top)` from the hull you
draw, so that it's that one which has to fit. `scene.base_done` clears the rock away before each door that leads outside.

Reavers come of pirate clans (`procibattle.clans`, `u.clans`), each with a home in some lawless system, and every ship
of theirs you shoot down is one fewer. A clan begins with 50 small ships and makes good 5 that it has lost in a week
(70 minutes). Left alone it grows on what it robs: an asteroid base, 100 ships and 10 a week; a large dock, 200 and 20;
a factory, 400 and 40; and at last a shipyard, with 800 ships that are replaced as fast as there's loot to make them of.
Their bases are asteroid stations with rooms dug in the rock, and send out what they have when they're fought. Shoot one
to bits, or take it with marines, and the clan is a small one again. With no ship left it's gone: there's a bounty, or
its base if it had one, `u.take_reward(i, "bounty")` or `"base"`.

What you carry and build is saved with the universe. `outland.Deck` puts people in a `hifi` interior and walks you among
them: a station's concourse, a shop, a bar, or your own ship with her crew at their places (`crew=ship.crew`). `procibattle.hifi.afield` has the models: every base piece, the landmarks, a
skiff to ride, gates, cargo pods, missiles and more. Give a `Scene` the planet's ground, and ships land on it anywhere:

```python
scene.ground = lambda body, way: (land.high(way), land.slope(way))
scene.auto = ("land", town.id)                 # or fly down yourself; scene.landed, or scene.docked at a town
scene.rest(600)                                # time goes by while you sleep
```

### Deep space: flying it, and planets that grow

`procibattle.deepspace` (standard library only) flies ships with six degrees of freedom and real momentum, through a
space where worlds are a short way apart and still the right size when you get there.

```python
from procibattle import deepspace as ds
home = ds.Body("Tessaly", true=6.3e6, gravity=9.8, air=9000.0, day=2400)
sp = ds.Space([home, ds.Body("Oon", at=(9e7, 0, 2e7), true=1.8e6, gravity=1.6)])
ship = ds.Ship("courier", sp, at=home.above((0, 1, 0), 400e3))
ship.step(1 / 30, thrust=(0, 0, 1), turn=(0.2, 0, 0))   # or boost=True, stride=True; ship.assist = False
home.sight(ship.at)                                      # how to draw the planet from here
pilot = ds.Pilot(ship)
ship.step(1 / 30, **pilot.fly_to(sp.bodies[1].above((0, 1, 0), 9e3)))
```

- **Planets grow as you come closer, and nobody sees it.** On the system's map a planet is a ball a dozen times too
  small. What's seen of a ball depends only on how high you are over how big it is, so one smooth function of your
  height (`Body.seen`) takes it from the map's size to its true one between 30 000 km and 4 km up: its place and the
  angle it fills never jump, and it looms at most 1.42 times as quickly as a ball that stays as it is. On the ground
  it's thousands of kilometres round, and walking or flying round it takes as long as it should.
- **Momentum.** 17 classes from an interceptor to a dreadnought (`CLASSES`), each with its mass, thrusters in every
  direction, and how quickly it turns. Flight assist works the same thrusters to give the speed asked for; without it a
  ship keeps going, and turning, as it was.
- **The stride drive** carries a ship between worlds without touching its momentum: a few seconds to start, up to
  thousands of km/s, and slower the nearer it is to a planet, so that it arrives by itself. Planet to moon is a minute.
- **Planets** pull, have air that drags and heats, and turn: what's near the ground goes round with them, so days
  pass there. `Ship.touch` lands it or says how hard it hit.
- **Seas** can be gone into: up to 50 m/s does no harm, faster costs shield and hull (`splash`), and the water takes the
  speed off in a second or two. Under water nothing goes faster than 50 m/s down to 10 km, 30 to 20 km and 15 below
  that (`sea_pace`). Give `skirmish.Scene.ground` the sea's height as a third value and it does the rest.
- **`Pilot`** is the computer's hands: aim, hold, fly anywhere (round planets, over their bend, by the drive if it's
  far), and set down. A step takes some 40 microseconds.

`procibattle.worldground` (needs numpy) is the ground such a planet has when you get there: all of it, from orbit to a
step ahead of you, so that any place on any world can be landed on, driven or walked over.

```python
from procibattle import space, worldground
ground = worldground.Ground(space.planet("terran", seed=4))
d = ground.dry(space.direction(20, 30))        # somewhere on land, near there, flat enough to build on
high = ground.flat(d, radius=60, blend=80)     # clear it
for key in ground.select(d * (ground.R + high + 2)):   # what to draw from two metres up
    patch = ground.arrays(key)                 # positions, normals, colours, what it's made of, the sea...
ground.stand(ground.along(d, east_m=500))      # (height, the way up off the slope, biome, how deep the water is)
```

- Hills, crags, dunes, craters and mountain ranges, as the kind of planet calls for, down to a few metres; beaches
  where the sea really ends, rock on steep slopes, snow on high peaks, and borders between biomes that wander.
- Patches split as they come near, and never jump: every vertex knows where the coarser patch has it (`slide`), its
  normal and colour there too, and `morph(size)` says between which distances to go from one to the other.
- `details()` gives four tiling pictures (grass, sand, rock, snow) for close by.

`procibattle.hifi` (needs numpy) is the high-detail art for games on a PC: tens to hundreds of thousands of triangles a
model, with bevelled edges and real materials (colour, height, roughness, metal) in one texture array. Every maker
takes a `detail` from 0 to 1 for smaller computers and for what's far off.

```python
from procibattle.hifi import habitat, hulls, people, stations, wild
ship = hulls.make("corvette", "league", seed=2)          # 17 classes, interceptor to dreadnought, in six styles
port = stations.make("port", "aumbrel", seed=1)          # outpost, refinery, port, yard, citadel, factory
halls = port.inside()                                    # its market, bar, offices...: walls, lamps, where to walk
town = habitat.town("grown", seed=5, size=3)             # a settlement to land beside, its buildings open
deck = habitat.aboard(ship)                              # cockpit, bunks, hold and engine room
who = people.make("human", "engineer", seed=7)           # six peoples, eight roles, 14 clips
beast = wild.creature(seed=3, climate="ice")             # seven body plans; also wild.plant and wild.rock
arrays = ship.body.arrays()                              # positions, normals, texture places, colours, materials
```

- The styles (league, aumbrel, grown, cut, engine, patched) go right through: a people's ships, stations, houses,
  furniture and tools are made the same way.
- Ships know where their engines, guns, turrets, airlocks, hangars and landing pads are; stations' hangars open ahead,
  with the way to the halls at the back.
- `rooms.Interior` puts rooms side by side with doors between, furnishes them by kind, and says where one can stand
  (`floor`, `move`), how to get somewhere (`way`), and who belongs where (`spots`: counters, seats, consoles, beds).
- What can be moved in a room is known: `inn.solid.loose` has what isn't fixed down, as `(kind, first corner, last, its
  matrix)`, and `inn.solid.hung` its locker doors, drawers and the lever by each door that's for the lights: `(kind,
  first, last, matrix, axis, (shut, open), whether it slides, what it's for)`.
- People do for first person too: `who.within(pose, pitch)` leaves the head off and turns what's over the waist with the
  eyes, and `who.reach(pose, "r", matrix)` puts a hand where it's wanted (on a gun), elbow and all. For hands that a
  player moves, `who.handed("point")` gives the body and each hand apart, its fingers open, round a bar, shut or
  pointing, and `who.grasp(pose, "r", matrix)` closes one on a bar
  (`straight=0.7` puts the elbow about where the wrist needn't bend for it).

From close by, hands are what one sees most of: `hifi.hands` makes them with knuckles, nails, creases and paler palms, in
anyone's own skin, or in the gloves, spacesuit gloves or metal they'd have. People at `detail=1.0` have them already;
further off they keep simple ones, which cost a fraction as much.

```python
who = people.make("human", "crew", 4, detail=0.5, hands="fine")   # or "plain"; None: fine ones at detail 1.0
who.handed("fist")["r"]                                           # its own right hand, shut: also open, hold, point, rest
hands.make("hold", "skin", (0.56, 0.38, 0.27))                    # one by itself; "glove", "suit", "shell", "metal"
```

`hifi.controls` is what a player's own hands work in virtual reality: a flight wheel, a throttle, a stick, a button, a
switch, a dial, a handle and a small screen, in each people's materials, and the gloved hands that do it.

```python
from procibattle.hifi import controls
wheel = controls.make("wheel", "league")            # parts, each with arrays() to draw
wheel.at({"turn": 0.4, "push": 0.05, "shift": 0})   # {part: its matrix} when it's been moved that far
wheel.grips                                         # where hands close on it, and which way the bar runs
controls.make("rim", "league")                      # a car's steering wheel, {"steer": -1 to 1}
controls.cabin("league")                            # what's round a car's driver, from the eye; WHEEL_AT: its wheel's
controls.make("button").push                        # what a finger presses: (part, place, radius)
controls.make("screen", size=(0.5, 0.35)).shows     # where a game's own picture goes: (part, matrix, width, height)
controls.hand("point")                              # a right hand's arrays(): point, fist, open or hold
controls.mark("target"); controls.window(0.8, 0.5)  # marks that float over things, and a floating window's frame
```

![hands, controls and floating marks](docs/hifi_controls.png)


### Dinosaurs and companion pets

Two kits on the `alien` atlas, which gained 22 tiles for them: dinosaur hides (mottled, striped,
dusk, a crest's warning colours), fossil bone, golden, merle, calico, chocolate, pointed and silver
fur, green, yellow, blue and grey feathers, a tortoise's shell, fleece, kibble, sawdust, carpeted
post, teal plastic and aquarium gravel.

![the new alien tiles](docs/pets_tiles.png)

**`dinosaurs/dino`** builds thirteen kinds on the alien body-part library: tyrannosaur, raptor,
compy, spinosaur, ornithomimid, pachycephalosaur, hadrosaur, sauropod (18 m), ceratopsian,
stegosaur, ankylosaur, pterosaur (it flies) and plesiosaur (it swims, on four flippers).

- `age`: adult, juvenile (smaller, a bigger head) or hatchling; `coat` picks one of the kind's
  hides.
- `saddle=True` on a rideable kind (all but the compy, spinosaur, stegosaur, pterosaur and
  plesiosaur) adds a blanket, a seat, stirrups, `stirrup_l` / `stirrup_r` sockets and a
  `rider` socket (kind `seat`) that a character's `ride` clip drops onto; `meta["mount"]` has the
  seat height, speeds and how much it carries.
- Clips: idle, walk, run, attack, hit, die, eat and swim; the plesiosaur rows with its
  flippers. `meta["dino"]` has the diet, temperament, herd size and length; `meta["voice"]`
  suggests foley for alert, attack, hurt and die.

**`dinosaurs/skeleton`** is the same kind as a museum mount: the skull and jaw over vertebrae,
ribs and limb bones in fossil, on a stone plinth with a blank brass plaque and iron rods
(`pose`: stand or roar). The pterosaur hangs from its rods; the plesiosaur swims above its plinth.

**`pets/pet`** builds seventeen companions: a retriever, shepherd, terrier, hound, herder,
bulldog and dachshund; shorthaired, longhaired and pointed cats; a rabbit, guinea pig, hamster and
ferret; a tortoise; a parrot and a budgie. `coat` picks a coat, `collar` puts a collar with a
blank tag on a dog or cat and `size` scales it.

- Clips: dogs, cats and small pets have the creature clips plus `beast.PET` (sit, lie, sleep,
  beg, play, wag, scratch, sniff) and `beast.SWIM` (paddling, the back at the surface); the
  tortoise walks slowly, eats and `hide`s in its shell; the birds fly.
- `meta["pet"]` holds what a game needs to keep one at heel: its group, the `follow` distance,
  walk and run speeds, the size class and the `sounds` for alert, attack, hurt, die and happy
  (a bark, a purr, a chirp...) at a pitch that suits its size.

**`pets/gear`**: a dog bed, a cat bed, food and water bowls, a kennel, a scratching post, a cat
tree, a hamster cage (its wheel turns in `spin`), a rabbit hutch, a perch and a birdcage (each
with a `bird` socket, kind `perch`), an aquarium (its fish circle in `swim`), a litter tray, a
ball, a chew bone and a lead.

```python
from procibattle import registry

rex = registry.build("dinosaurs/dino", "tyrannosaur", 1, saddle=True)
rex.meta["sockets"]["rider"]                       # where a rider sits
knight = registry.get("characters/fantasy").clips("knight", 0, moves=True)
knight["ladder_up"]["speed"]                       # m/s up a ladder
dog = registry.build("pets/pet", "terrier", 2)
dog.meta["pet"]["follow"], dog.meta["pet"]["sounds"]["happy"]
clips = registry.get("pets/pet").clips("terrier", 2)   # ... sit, beg, wag, swim
```

```sh
python -m procibattle kit --kits dinosaurs,pets --formats glb
```

![dinosaurs](docs/dinosaurs.png)

![saddled mounts, a juvenile and a hatchling](docs/dinosaurs_mounts.png)

![museum skeletons](docs/dinosaurs_skeletons.png)

![pets](docs/pets.png)

![pet clips: sit, lie, sleep, beg, play, wag, scratch, sniff and swim](docs/pets_clips.png)

![pet gear](docs/pets_gear.png)

![the movement clips](docs/move_clips.png)

### Alien worlds: species, wildlife and the prehistoric theme

`procibattle.alien` gives a world its own animals. Each world of a theme gets a different set
of species, built from a library of body plans and parts, so two jungle worlds never share
their wildlife.

- **Archetypes** are kinds of animal. Each has a body plan, a role (`grazer`, `hunter`,
  `apex`, `critter` or `flyer`), a temperament, a herd size, a size range, a voice and the
  parts it may grow. The prehistoric theme has 17 of them:

  | plan | archetypes |
  |---|---|
  | quadruped | longneck, frillhorn, plateback, shellback, sailback, scuttler |
  | biped | tyrant, sicklefoot, crestbill, striderbird |
  | bug | hornbeetle, webstalker, stingtail |
  | crawler | hundredleg, coilback |
  | flyer | skywing, glasswing |

- **Species** are archetypes made specific. `make_species(theme, archetype, seed)` sets
  proportions, coat, belly, eyes, an accent colour, a name and the parts it has.
  - The parts library is `alien.PARTS`: frill, nose_horn, brow_horns, crest_tube, crest_fan,
    dome, extra_eyes, antennae, plates, sail, spikes, osteoderms, shoulder_spikes,
    quill_crest, tail_club, tail_spikes, tail_fan, tail_sting and long_abdomen. Each fits
    itself to the body it is on.
  - `stats` gives health and damage from the animal's bulk and role, its walk and run speeds,
    height and footprint.
- **A world's roster.** `roster(theme, world)` gives a world its species, one for each of the
  theme's slots (grazers, hunters, an apex, critters and flyers). The species are different
  archetypes where possible. Ids are `"<theme>-<world>-<k>"`.
- **Building.** `build(species, individual)` makes the model in the `alien` atlas (198
  materials: scales, hides, down, chitin, membranes, eyes, prehistoric plants, rocks, ores,
  and the folk's fur, cloth, leather, metals and woods, plus uniforms, camouflage, kevlar,
  space suits, plate armour, tech panels, visors and glowing energy, and horror flesh, sinew,
  biomechanical hide, ichor and eyes). `individual` varies each
  animal's size a little. `clips(model)` gives `idle`, `walk`,
  `run`, `attack`, `hit` and `die`. The feet stay on the ground, and flyers hover. Every model
  carries a `voice` of foley sounds (bellow, screech and honk are new).
- **Wildlife.** `populate(region, theme, world)` puts herds on the ground each role lives on:
  grazers on grass and marsh, hunters at forest edges, bugs among rocks. Each member gets a
  position, a facing and an individual. `keep_clear` leaves a landing zone empty.
- **As foes.** `register_foes(roster)` adds the species to `rpg.ENEMIES`. Their tier,
  behaviour (passive grazers, packs of sicklefeet, a territorial or boss apex), damage type and
  loot come from the species. They also join an encounter pool named `"<theme>-<world>"`, so
  `encounters.for_asset(..., theme="prehistoric-7")` fills a cave with that world's animals.
  `rpg.enemy` gives the model to build as `"model"`. `rpg.ENEMY_MODEL` holds the model of any
  foe that needs parameters.

```python
from procibattle import alien, encounters, registry
herd = alien.roster("prehistoric", world=7)          # 8 species, each a dict
tyrant = alien.species("prehistoric", 7, "tyrant")   # or by index
model = alien.build(tyrant, 3)                       # the 3rd individual
clips = alien.clips(model)
alien.register_foes(herd)
model, placements = encounters.for_asset("dungeon/dungeon", "cave", 2, level=3, theme="prehistoric-7")
registry.build("alien/species", "prehistoric", 7, index=2, individual=5)   # the same, as an asset
```

**Planets.** `space.planet()` gives some worlds with life a `theme`. Of the terran, ocean and
jungle worlds without cities, about 45% are `"prehistoric"`, 30% `"furrian"` and 13% `"horror"`
(tribal). About 40% of settled life worlds are home to a race instead of humans: `"furrian"` or
`"horror"`, with an `era` of `modern`, `scifi` or `space` (see eras, below). Their towns follow
it: `modern` towns, or `cyber` towns for the later eras. The other settled worlds keep human
towns. Pass `theme=` and `era=` to choose; `Planet.info()` and galaxy bodies carry both. On a
wild themed world, `Landing` swaps temperate, swamp, coast and highland sites for the theme's region style
(`space.THEME_STYLES`); its deserts and ice stay. `Landing.wildlife()` populates the site, away
from the pad, and `preview.landing_view` draws the animals.

**The prehistoric region style** has moss and fern ground, mud flats, tree-fern and conifer
forest, and rivers. It is filled from the `prehistoric` kit (alien atlas):

| asset | variants |
| --- | --- |
| `prehistoric/plant` | fern, tree_fern, cycad, horsetail, scale_tree, conifer, giant_leaf, moss_mound (crowns sway) |
| `prehistoric/rock` | boulder, outcrop, spire, scree, slab |
| `prehistoric/mineral` | iron, copper, gold, amber, sulfur, obsidian, quartz, crystal (`meta["resource"]`, `meta["amount"]`) |
| `prehistoric/nest` | ground_nest, mound_nest, hatched (`meta["eggs"]`) |
| `prehistoric/fossil` | skull, ribcage, spine, bones |
| `alien/species` | a theme (`index`, `individual`): a world's species, seed = world |
| `alien/archetype` | each archetype at its typical look |

```sh
python -m procibattle alien prehistoric --worlds 0-3      # roster, foe stats and a picture for each world
python -m procibattle alien furrian --worlds 2
python -m procibattle kit --kits prehistoric,alien --preview
```

`beast` has two new body plans for this: `Biped` (a pitched body on two digitigrade legs,
with arms and a balancing tail) and `Crawler` (any number of segments, each with a pair of
legs, plus antennae, jaws and cerci).

![a prehistoric world's species](docs/alien_species.png)

![every prehistoric archetype](docs/alien_archetypes.png)

![the prehistoric kit: plants, rocks, minerals, nests and fossils](docs/prehistoric_kit.png)

![landed on a prehistoric world, a herd grazing among tree ferns](docs/prehistoric_landing.png)

#### Furrian worlds: four-legged folk who rear up

`procibattle.furrian` adds the `furrian` theme: intelligent races of animal-like folk and the
furred animals of their world. Each world has three races and five kinds of animal.

- **Races** (role `folk`): houndfolk, pridefolk, ursafolk, hornfolk, burrowfolk, slinkfolk,
  vulpfolk and stagfolk. Each is a four-legged body with hands on its forepaws: hound-like,
  cat-like, bear-like, horned, hare-like and so on, in seeded fur, ears, horns and antlers.
  New ear shapes (`long`, `floppy`, `tufted`) and `antlers` are in `beast.Quad` for any beast.
- **Two stances.** The folk go about on all fours, with the usual clips. They also rear up onto
  their hind legs, hunched forward with their arms hanging, to work, carry and fight. Every clip
  has a reared-up version in `beast.UPRIGHT`: `idle_up`, `walk_up` (a rolling, bow-legged
  gait), `run_up`, `attack_up` (an overhead blow with whatever is held), `hit_up` and `die_up`,
  plus `rise` and `drop` to change stance. Any quadruped can use them:
  `beast.clips(wolf, beast.UPRIGHT)`.
- **Culture.** Each race has its own culture: two cloth dyes, a leather, its metalwork (stone,
  bronze or iron, which sets blades, fittings and armour), an ornament, face paint, and the
  arms each caste carries. A culture belongs to an era (below).
- **Castes.** `build(species, individual, caste)` dresses one:
  - `worker`: a belt, a satchel and a tool
  - `hunter`: a harness, a quiver, and a spear or bow
  - `warrior`: a tunic or cuirass, pauldrons, a helmet, a weapon and often a shield
  - `elder`: a woven mantle, a necklace, a feathered headdress and a staff
  - `chief`: a mantle, a circlet, a necklace and fine arms

  The held item is the part `held_r`, in the right hand's socket. The shield is the part
  `shield`, on the left forearm. `meta["held"]` names both, and `meta["damage_type"]` follows
  the weapon. Reared up, the held item is carried upright whatever the arm does, swung in
  `attack_up`, and shouldered and fired in `shoot_up`.
- **Animals:** antlerbuck and woolback (grazers), prowler and packhound (hunters), burrower
  (critters) and duskwing (bat-winged flyers).
- **On a world.** A furrian world keeps the ordinary landscapes: grassland, forest and hills.
  `Landing.wildlife()` adds the herds, plus bands of folk out hunting (hunters led by a
  warrior). Each band member has a `caste`.
- **As foes.** `register_foes` adds each race's fighting castes as `"<id>-hunter"` (a pack, or
  ranged with a bow or gun), `"<id>-warrior"` and `"<id>-chief"` (a boss). Their models are
  dressed for the caste. In a later era the ids are `"<id>-<era>-<caste>"`, with more health
  and harder-hitting arms, and the display name uses the era's title ("Vargen marine").

```python
from procibattle import alien, registry
rows = alien.roster("furrian", world=2)              # three races, then the animals
m = alien.build(rows[0], 5, caste="warrior")
clips = alien.clips(m)                               # beast.CLIPS + beast.UPRIGHT
m.meta["held"]                                       # {"right": "axe", "left": "shield"}
registry.build("alien/species", "furrian", 2, index=0, individual=5, caste="elder")
```

##### Eras: from spears to starships

`procibattle.civ` dresses any intelligent race (the furrian folk now, and later themes) for
how far its people have come. The body stays the same; the clothes, kit, arms and titles change:

| era | titles (worker, hunter, warrior, elder, chief) | dress | arms |
| --- | --- | --- | --- |
| `tribal` | worker, hunter, warrior, elder, chief | belts, harness, tunics, mantles | tools, spears, bows, axes |
| `modern` | worker, scout, soldier, elder, commander | jackets, flak, helmets, caps | wrenches, rifles, shotguns |
| `scifi` | technician, ranger, trooper, sage, commander | jumpsuits, armour, visors | scanners, blasters |
| `space` | crew, pilot, marine, envoy, captain | space suits, helmets, life packs | cutters, energy weapons |

Each race's culture in an era picks its uniform and suit colours, armour, energy glow (blue,
red, green or violet: blades, visors and energy shields) and the arms of each caste.

- `alien.roster(theme, world, era=...)`, `alien.species(..., era=...)` and
  `make_species(..., era=...)` give the same races at another level of development.
- `build(species, individual, caste)` sets `meta["era"]`, `meta["title"]`, `meta["held"]`,
  `meta["ranged"]` and `meta["damage_type"]`.
- Both alien assets take `era`: `registry.build("alien/species", "furrian", 2, index=0,
  era="space", caste="warrior")`.
- `python -m procibattle alien furrian --worlds 2 --era scifi`.

```python
from procibattle import alien, civ
sp = alien.species("furrian", 2, 1, era="modern")
soldier = alien.build(sp, 3, "warrior")           # meta["title"] == "soldier"
clips = alien.clips(soldier, ["shoot_up"])        # shoulders the rifle and fires
civ.ERAS, civ.CASTES, civ.title("space", "chief")  # ..., "captain"
```

![one race in each era: tribal, modern, scifi and space, every caste](docs/furrian_eras.png)

![every race as a worker, hunter, warrior and elder](docs/furrian_folk.png)

![a furrian world's races and animals](docs/furrian_world.png)

![a warrior walking, rising, walking reared up, striking and falling; a modern soldier shooting](docs/furrian_clips.png)

![a hunting party in the woods of a furrian world](docs/furrian_landing.png)

#### Horror worlds: things put together wrong

`procibattle.horror` adds the `horror` theme: biomechanical cosmic horror. Each world has three
races and six kinds of horror.

- **Mismatched bodies.** A horror's seed swaps parts of its body for another creature's, from
  any theme, scaled to fit: its head, neck, legs or tail on a quadruped; head, neck, arms or
  tail on a biped; head, tail or claws on a bug (`horror.MISMATCH`). `sp["mismatch"]` names
  each donor, e.g. `{"head": "tyrant", "legs": "sailback"}`. Any archetype can set `mismatch`
  (the chance per group).
- **Horror parts** (in `alien.PARTS`, for any theme): `eye_cluster` (a crowd of eyes of every
  kind), `body_eyes`, `stalk_eyes`, `face_tentacles`, `back_tentacles`, `pipes` (ribbed tubes
  of gristle and black metal), `ribs`, `crown` (an elongated, ridged skull), `pustules`,
  `mandibles` and `odd_limb` (one scythe, claw or bundle of tentacles on one shoulder).
- **Materials** (21 more in the `alien` atlas): raw, pale, grey and bruised flesh, sinew,
  veined skin, black, oily and bone biomechanical hide, ribbed tube, glowing green and violet
  ichor, a tile of many eyes, milky and void eyes, blisters, teeth, tentacle skin, void skin
  with stars under it, spore caps and dark membrane.
- **Races** (role `folk`): seerfolk (many-eyed, tentacled mouths), huskfolk (crowned skulls,
  pipes and ribs), mawfolk (mandibles, back tentacles, eyes along the body) and wrongfolk
  (always mismatched). Like the furrian folk they go on all fours, rear up, and are dressed by
  `procibattle.civ` for their era.
- **Horrors:** lurcher (blistered, ribbed grazers with eyes on stalks), stalker (long-limbed,
  crowned, with one scythe), gnawer (swarming critters), watcher (a two-legged apex crowned
  with eyes and tentacles), weaver (an eyed spider) or crawlmaw (a centipede with a tentacled
  mouth), and drifter (dark-winged, trailing tentacles).
- **The ground.** The `horror` region style: ash, char and mud, obsidian outcrops, and pools of
  glowing liquid. It is filled from the `horror` kit:

| asset | variants |
| --- | --- |
| `horror/plant` | eye_stalk, tendril_bush, vein_tree, pod_cluster, spore_stalk, maw_bloom, flesh_mound (crowns sway) |
| `horror/rock` | boulder, bone_spire, ribbed_pillar, monolith, egg_cluster, husk |

- **Planets.** About 13% of wild life worlds are `horror` (tribal races). Settled worlds can be
  home to a horror race in a later era; their towns stand on their own ground, built their way
  (see Settlements of the intelligent races).

```python
from procibattle import alien, registry
rows = alien.roster("horror", world=2)                 # three races, then six horrors
rows[3]["mismatch"]                                    # {"head": "armoured", "legs": "sailback", ...}
m = alien.build(rows[0], 2, caste="warrior")
rows = alien.roster("horror", 2, era="space")          # the same races, spacefaring
registry.build("horror/plant", "eye_stalk", 4)
```

```sh
python -m procibattle alien horror --worlds 1-2 --era modern
```

![a horror world's races and horrors](docs/horror_world1.png)

![another world: other races, other horrors](docs/horror_world2.png)

![every horror archetype and what it borrowed](docs/horror_archetypes.png)

![one world's races as warriors in each era](docs/horror_eras.png)

![the horror kit: plants, rocks and remains](docs/horror_kit.png)

![landed on a horror world](docs/horror_landing.png)

#### Cybernetic worlds: flesh and machine

`procibattle.cybernetic` adds the `cybernetic` theme: living bodies rebuilt with machines. Each
world has three races and six kinds of rebuilt beast.

- **Machine parts** (in `alien.PARTS`, for any theme): `cyber_eye` (one eye swapped for a
  glowing optic), `jaw_plate`, `plating` (riveted plates down the back), `spine_rail` (metal
  vertebrae with lights), `back_arm` (a jointed arm ending in a claw), `vents` (exhaust stacks),
  `cables`, `leg_braces` (chrome struts and pistons), `antenna_array`, `tail_blade` and
  `muscle_graft` (bands of bare synthetic muscle). Each species has a light colour,
  `sp["glow"]`, that its optics, rails and vents share.
- **Materials** (7 more in the `alien` atlas): skin with surgical seams and circuit traces (pale
  and dark), circuit board, a glowing optic, riveted plate, synthetic muscle and cable.
- **Races** (role `folk`): graftfolk (furred, an optic, a jaw plate, sometimes a back arm),
  chromefolk (plated, lit spines, braced legs, aerials) and wirefolk (lean, cabled, vented).
  Like the furrian folk they go on all fours, rear up, and are dressed by `procibattle.civ`
  for their era. In space they fly `augmented` ships (see Fleets).
- **Beasts:** plodder (plated, vented herd beasts), ripper (an optic, a steel jaw and a bladed
  tail), skitter (small, with aerials), warframe (a two-legged apex with machine arms), drillmite
  (a plated bug) and dronewing (a flyer with an optic).
- **The ground.** The `cybernetic` region style: rust dust, cracked earth and slag, with pools
  of glowing liquid. It is filled from the `cybernetic` kit:

| asset | variants |
| --- | --- |
| `cybernetic/plant` | wire_tree, cable_bush, antenna_mast, lamp_pod, graft_tree, coil_fern (crowns sway) |
| `cybernetic/rock` | scrap_heap, slag, pipe_ruin, server_stack, pylon, cooling_tower |

- **Planets.** About 7% of wild life worlds are `cybernetic`; settled worlds can be home to a
  cybernetic race in a later era.

```python
from procibattle import alien, registry
rows = alien.roster("cybernetic", world=2)            # three races, then six beasts
m = alien.build(rows[0], 2, caste="warrior")
registry.build("cybernetic/plant", "wire_tree", 4)
```

```sh
python -m procibattle alien cybernetic --worlds 1-2 --era space
```

![a cybernetic world's races and beasts](docs/cybernetic_world1.png)

![another world](docs/cybernetic_world2.png)

![every archetype and its machine parts](docs/cybernetic_archetypes.png)

![one world's races as warriors in each era](docs/cybernetic_eras.png)

![the cybernetic kit: plants, scrap and ruins](docs/cybernetic_kit.png)

![landed on a cybernetic world](docs/cybernetic_landing.png)

#### Robotic worlds: machines all the way through

`procibattle.robotic` adds the `robotic` theme. Nothing here was ever flesh: bodies are painted
panels over dark servo joints, even inside the mouth. Each world has three races and six kinds
of machine that run wild.

- **Robot parts** (in `alien.PARTS`, for any theme): `head_box` (the head in a box, its face a
  screen with two lights or a lit visor slit), `chassis` (a boxy shell over the back),
  `joint_caps` (servo balls over every limb joint), `power_core` (a glowing core in a chrome
  ring) and `sensor_dish`. Robots also use the cybernetic parts: optics, jaw plates, spines,
  back arms, vents, aerials and tail blades. Flyers can have `wings="metal"` (their coat).
- **Materials** (6 more in the `alien` atlas): painted panels in white, yellow, red, blue and
  black with seams, screws and chipped edges, and servo.
- **Races** (role `folk`): boltfolk (boxy, screen-faced), sparkfolk (lean, a power core, many
  aerials) and framefolk (big, a chassis, a back arm and a sensor dish). They are dressed by
  `procibattle.civ` for their era like any folk; in space they fly `lattice` ships.
- **Machines:** hauler (a loader with a visor and vents), hunterbot (a black or red stalker with
  an optic and a tail blade), mite (small, box-headed), titan (a two-legged apex with two
  machine arms), crawlbot (a plated walker on eight legs) and drone (metal wings, an optic).
- **The ground.** The `robotic` region style: plated ground, iron, gravel and salt flats,
  filled from the `robotic` kit:

| asset | variants |
| --- | --- |
| `robotic/plant` | solar_tree, fiber_grass, beacon, crystal_array, dish_flower, conduit (crowns sway) |
| `robotic/rock` | factory_shell, data_spire, walker_wreck, panel_slab, rail, dome |

- **Planets.** About 3% of wild life worlds are `robotic`; settled worlds can be home to a
  robotic race in a later era.

`beast` bodies have a new material field, `mouth` (inside the jaw; default `maw`).

```python
from procibattle import alien, registry
rows = alien.roster("robotic", world=2)               # three races, then six machines
m = alien.build(rows[0], 2, caste="warrior")
registry.build("robotic/rock", "walker_wreck", 4)
```

```sh
python -m procibattle alien robotic --worlds 1-2 --era scifi
```

![a robotic world's races and machines](docs/robotic_world1.png)

![another world](docs/robotic_world2.png)

![every archetype and its parts](docs/robotic_archetypes.png)

![one world's races as warriors in each era](docs/robotic_eras.png)

![the robotic kit: built plants, spires and wrecks](docs/robotic_kit.png)

![landed on a robotic world](docs/robotic_landing.png)

#### Humanoid worlds: people on two legs who are not us

`procibattle.humanoid` adds the `humanoid` theme. Its races stand upright on two legs as we do,
built on `procibattle.figure`'s rig (hips, spine, chest, neck, head, two arms, two legs), so they
wear figure's clothes and use its clips: idle, walk, run, attack, hit and die, and the folk also
wave, cast and work. The wild things beside them took to two legs too.

- **A new body plan,** `humanoid`, next to quadruped, biped, bug, crawler and flyer. Its spec
  (`humanoid.Humanoid`) is figure's style and body shape plus the height, the head, arm and neck
  scales, an alien skin and face, hair, and whether it has a nose and ears. The models keep
  figure's bone names (with Mixamo and Unity names in `meta["rig"]`).
- **Head and body parts** (in `alien.PARTS`, for humanoids): `cranium` (a long skull swelling
  back), `crest` (a row of spikes over the head), `head_horns`, `ear_fins`, `feelers` (with lit
  tips), `tendrils` (head tentacles for hair), `gills`, `tail`, `forearm_spurs` and
  `shoulder_spines`.
- **Materials** (22 more in the `alien` atlas): skins in blue, teal, violet, ash, jade, rose,
  gold and slate, a freckled and a banded skin; six alien faces drawn as see-through decals
  over any skin (great black almond eyes; slit-pupilled eyes under a brow; three eyes; wide-set
  amphibian eyes; calm eyes with gold markings; four small eyes); violet and teal leaves, pale
  bark, petals, glowing seed pods and stone carved with invented glyphs.
- **Races** (role `folk`): tallfolk (tall and slender, a long skull, almond eyes), crestfolk
  (scaled, a crest of spikes and a tail), veilfolk (blue amphibious folk with head tendrils, ear
  fins and gills), stoutfolk (short and heavy, three eyes, horns) and lumefolk (gold-skinned,
  marked, with feelers). Each world has three of them. Their era (`procibattle.civ`) dresses
  each caste in figure's clothes: tunics, belts and leather in tribal times; uniforms, vests,
  coats and caps in modern ones; suits with plate, shoulder pads and capes, and visored helmets,
  in sci-fi; spacesuits under glass helmets in space. They hold their caste's arms (spears and
  staffs upright, blades at the ready, guns aimed along the arm) and some carry a shield. In
  space they fly `crescent` ships.
- **The wild things:** brute (a horned giant on two legs, the apex), wildling (lean, long-armed
  pack hunters, often tailed), strider (a long-legged, long-necked grazer), lasher (a
  sickle-clawed runner), hopper (a small leaping critter) and glider.
- **The ground.** The `humanoid` region style: moss, lichen, flowering fields and mossy stone,
  filled from the `humanoid` kit. Its statues are the world's own people, cut in stone:

| asset | variants |
| --- | --- |
| `humanoid/plant` | parasol_tree, spiral_tree, lantern_reed, bloom_shrub, fan_fern, puffball (crowns sway) |
| `humanoid/rock` | standing_stone, stone_arch, monolith, statue, toppled_head, balanced_stones |

- **Planets.** About 1.5% of wild life worlds are `humanoid`; settled worlds can be home to a
  humanoid race in a later era.

`figure.Look` has two new fields, `nose` and `ears` (both on by default), and `figure.build`
takes `fists` (hands that make a fist for something added afterwards).

```python
from procibattle import alien, registry
rows = alien.roster("humanoid", world=2)              # three races, then six wild things
m = alien.build(rows[0], 2, caste="warrior")
clips = alien.clips(m)                                # idle, walk, run, attack, hit, die, wave, cast, work
m = alien.build(alien.species("humanoid", 2, 0, "space"), 2, caste="warrior")
registry.build("humanoid/rock", "statue", 4)
```

```sh
python -m procibattle alien humanoid --worlds 1-2 --era space
```

![a humanoid world's races and wild things](docs/humanoid_world1.png)

![another world](docs/humanoid_world2.png)

![every archetype and its parts](docs/humanoid_archetypes.png)

![one world's races as warriors in each era](docs/humanoid_eras.png)

![the humanoid kit: plants, stones and statues](docs/humanoid_kit.png)

![landed on a humanoid world](docs/humanoid_landing.png)

#### Fleets: race ships, orbitals and space factions

`procibattle.fleet` puts the spacefaring races into space. A **faction** is a people of the
`scifi` or `space` era: humans, or the folk of an alien theme. Its race sets how everything it
builds looks (a hull **style**), its culture the trim and the colour of its drives.

| style | race | hulls | wings | drives | guns |
| --- | --- | --- | --- | --- | --- |
| `plated` | humans | angular, light and grey plates | delta | nozzles | lasers |
| `sleek` | furrian | long and round, white | swept, with a fin | rings | plasma (faster, lighter) |
| `grown` | horror | black ribbed biomech, eye clusters | trailing tentacles | ichor sacs | acid (no shields; they heal) |
| `augmented` | cybernetic | grey plates with grafted flesh and cables | delta | nozzles, red | railguns |
| `lattice` | robotic | boxy modules in open trusses | solar panels | blocks, green | ion (tough, slow) |
| `crescent` | humanoid | smooth and pale, gold trim | crescent blades | rings, violet | beams (strong shields) |

Each alien race flies its theme's style; humans fly `plated` ships.

- **Ships** (`fleet.ship(cls, seed, style, trim, glow)`, along +z): fighter, scout, gunship,
  shuttle, freighter (containers), miner (drill and arms), frigate, cruiser (spine), carrier
  (flight deck) and colony (a turning hab ring). `meta["ship"]` has the class, role, length,
  gun and engine positions, and stats: hull, shield, regen, speed, turn, cargo, crew,
  weapons, damage and its type, cost and threat. Each has a `dock` socket.
- **Orbitals** (`fleet.orbital(kind, ...)`): station (hub, docking arms and a turning ring),
  habitat (a turning drum with windows and mirrors), factory (modules, furnaces and containers
  on a truss), shipyard (a frame round a half-built cruiser), solar_farm, defense (a gun
  platform with a shield emitter), depot (fuel tanks) and outpost (domes on a captured rock).
  Rings have `meta["spin"]` and a looping `spin` clip; docks are sockets.
- **Factions** (`fleet.faction(theme, world, era, seed)`): a name, the race (its main folk
  species), style, trim, glow, colour, a temperament (expansionist, mercantile,
  isolationist, pious or predatory) and its attitude, model refs for every ship and orbital
  it builds, and its crew: captain, pilot, marine, crew and envoy (the race's chief, hunter,
  warrior, worker and elder; humans are `characters/cyber`). A `scifi` faction has small
  ships and four kinds of orbital; `space` has all. `interiors` holds the orbitals you can
  walk through and land in (`walkable/orbital` refs in the faction's look).
- **Encounters** (`fleet.encounter(f, kind, seed)`): patrol, convoy, raid, trader, miner,
  fleet, flagship and colonists. Ships in formation, each with stats and a pilot, a hail by
  attitude and a total threat.
- **NPCs** (`fleet.npc(f, role, seed)`): captain, trader, envoy, bounty_hunter, pirate,
  engineer, quartermaster and pilot. Each has a name, title, model, lines, and by role wares
  (a quartermaster sells hulls), a bounty or a demand.
- **Galaxies.** Each territory of a `galaxy.Galaxy` now has a race (`g.factions[k]["race"]`).
  `fleet.galaxy_faction(g, k)` gives its faction, and `fleet.presence(g, system)` gives what
  orbits and flies there: stations and fleets round a capital, pirates and traders in
  unclaimed space.

| asset | variants |
| --- | --- |
| `fleet/ship` | fighter, scout, gunship, shuttle, freighter, miner, frigate, cruiser, carrier, colony, courier (a small armed freighter: two guns, light shields, a good hold), battleboat (a warship whose crew quarters became a hold: heavy shields, two turrets, four guns), superfreighter (a capital mobile base: eight turrets, the strongest shields, docking ports, a drone bay) |
| `fleet/orbital` | station, habitat, factory, shipyard, solar_farm, defense, depot, outpost |

Both take `style`, `trim` (`none` or a material) and `glow` (`auto` or a material).

```python
from procibattle import fleet, galaxy, registry
f = fleet.faction("furrian", world=3, era="space", seed=1)
m = fleet.ship("cruiser", 2, **fleet.look(f))
group = fleet.encounter(f, "patrol", seed=5)          # group["hail"], group["ships"][0]["stats"]
who = fleet.npc(f, "quartermaster", 2)                # who["wares"]: goods and hulls for sale
registry.build("fleet/orbital", "habitat", 1, style="grown")
g = galaxy.Galaxy(seed=2)
here = fleet.presence(g, g.factions[0]["capital"])    # orbitals and traffic
```

```sh
python -m procibattle fleet horror --world 3 --seeds 0-2
```

![every ship class in each style](docs/fleet_ships.png)

![every orbital in each style](docs/fleet_orbitals.png)

![a faction of each race: its ships, a station, its captain and a marine](docs/fleet_factions.png)

#### Shipyard: ship designs, parts, upgrades and voxel ships

`procibattle.shipyard` lets players and game makers design ships of the fleet classes, and gives
games the numbers for an upgrade and refit economy. A design is a small JSON record. There are
two kinds:

- **Standard designs** have the class's hull with set **slots**: weapon (fixed guns firing
  ahead), turret, engine, reactor, shield, armour, utility, cargo and wings. Each class has its
  own count of each, and each slot has the class's size: S (fighter, scout, gunship, shuttle),
  M (freighter, miner, frigate) or L (cruiser, carrier, colony). A slot takes a part of its type
  that is its size or smaller.
- **Voxel designs** have the class's hull as voxels. Parts are stamped anywhere on it, and single
  voxels are placed, painted or erased one at a time. There are no slots: a voxel cap for each
  class (`VOXEL_CAPS`) limits the hull and the stamps together.

**Parts** (`PARTS`, 204 of them in 24 families): blaster, railgun, missiles, turret, flak, lance,
thruster, afterburner, ion drive, fusion and antimatter reactors, deflector and regenerating
shields, plating, ablative armour, sensor, repair bay, tractor beam, cloak, drill, hangar, cargo
pod, wings and drone bay (L only: it carries 8 drones and flies 4 of them at once).

- Each part comes in sizes S, M and L and tiers Mk I to Mk III (`thruster_m2`).
- A bigger part does more and weighs more. A higher tier does more for much more money. Mk III
  and a few families (lance, antimatter, cloak) need the `space` era.
- Reactors make power and other parts use it.

**Stats** (`stats(design)`): hull, shield, regen, speed, turn, cargo, crew, mass, thrust, power
(supply, use, spare), weapons with damage type and dps, sensor range, repair, tractor, mining,
hangar, drones, drone control, cloak, cost and threat. They are calibrated to `procibattle.fleet`: a class's stock
loadout (`stock(cls, style, tier=1)`) has exactly its `fleet.BASE_STATS` and style modifiers, and
other loadouts scale from there:

- more armour gives more hull;
- more thrust for the mass gives more speed and turn;
- dropping the wings loses turn.

`validate(design, era, unlocked, credits, base)` lists what stops a design from flying:
- parts that don't fit their slot;
- more power used than the reactors make;
- no engine;
- parts the era or the player's unlocks don't allow;
- a refit the player can't afford.

For voxel designs it also reports:
- too many voxels;
- no cockpit (glass);
- a ship in more than one piece;
- stamps off the grid.

`refit_cost(old, new)` charges new parts in full and pays back 60% for parts taken out.

Voxels have kinds: hull, panel, armour, trim, glass, light, thruster, reactor, cargo, weapon and
emitter.
- Each kind has a mass and gives hull points, so a coat of armour voxels makes the ship tougher
  and slower.
- Thruster voxels push when there is open space behind them.
- Reactor voxels make power and cargo voxels hold cargo.

`VoxelShip` is the editor's model. It has place, paint, erase (with `mirror=True`), add_part,
remove_part, part_at, skin (the empty cells just outside one side, for laying armour), undo, redo,
count and cap. It writes the design, a mesh, and a MagicaVoxel `.vox`.
`VoxelShip.from_design(d)` turns a standard design into voxels, with each part stamped where its slot
is. `standard_from(voxel_design)` goes the other way: it puts the parts into slots that fit, and returns
the parts left over. `v.ray(origin, direction)` gives the cell and face a ray meets first, which is how a
designer picks voxels under a finger.

`build(design)` gives the model. A standard design shows each part at its slot, and
`meta["slots"]` holds each slot's position, facing, type and size, for a designer to point at.

```python
from procibattle import shipyard as sy
d = sy.stock("frigate", "plated")
[p["id"] for p in sy.choices(d, "engine1", era="scifi")]   # what fits that slot, biggest and best first
d2 = sy.fit(d, "engine1", "afterburner_m2")
sy.validate(d2), sy.compare(d, d2), sy.refit_cost(d, d2)
m = sy.build(d2)                                           # m.meta["ship"]["stats"], m.meta["slots"]

v = sy.VoxelShip.stock("fighter", "sleek")
v.place(v.skin("top"), "armour")                           # stops at the cap
v.add_part("missiles_s1", v.skin("bottom")[40], "fore")
d3 = v.design()                                            # JSON; sy.VoxelShip.load(d3)
sy.stats(d3)["hull"], v.count(), v.cap
```

| Asset | Variants |
|---|---|
| `shipyard/ship` | the twelve fleet classes; `tier` 1 to 3, `mode` standard or voxel, and fleet's `style`, `trim`, `glow` |
| `shipyard/part` | every part family; `size` S, M or L and `tier` 1 to 3 |

```sh
python -m procibattle shipyard fighter frigate --tier 2 --vox --parts   # stock designs (.json), .vox, parts.json
python -m procibattle shipyard --design my_ship.json --era scifi        # check, price and draw your own
```

![each class: stock, Mk III, as voxels, and voxels with a coat of armour](docs/shipyard_ships.png)

![the part families](docs/shipyard_parts.png)

### Trade: goods, markets and missions

`procibattle.trade` is the economy of a space trading game. It needs only the standard library; the
game keeps the state (as JSON), draws it and flies the ships.

- **Goods** (`GOODS`): food, water, textiles, ore, metals, fuel, machinery, electronics, medicine,
  luxuries, and the contraband weapons and alien relics. Each has a base price a tonne.
- **Economies** (`ECONOMIES`): agricultural, industrial, hightech, mining, trade and haven. An
  economy makes some goods (cheap, plenty in stock) and needs others (dear, few). A trade station
  deals in everything at middling prices. Havens (pirate hideouts) make weapons and relics, and
  are the only markets that trade contraband.
- **Markets** (`Market(economy, seed)`): a buy price above the sell price, and prices that follow
  the stock. Each tonne bought makes the next dearer and each sold makes it cheaper; stocks drift
  back over minutes (`tick(dt)`). `best_trades(markets, here)` lists the goods worth carrying.
- **Missions** (`missions(here, places, seed)`): delivery (sealed cargo carried for a fee),
  courier (a parcel, a long way), supply (bring tonnes of a good the place is short of), bounty
  (destroy a named pirate in a system) and, posted at havens, raid (destroy traders in a system).
  Rewards grow with the jumps.
- **NPC cargo** (`cargo_of(cls, rng)`): what a trader of a hull class carries, spilled when it's
  destroyed.

```python
from procibattle import trade
m = trade.Market("agricultural", seed=4)
m.price("food", "buy"), m.price("food", "sell")      # what you pay, what you're paid
cost = m.buy("food", 10)                             # the price rises as the stock falls
m.tick(60.0)                                         # a minute on: the stock creeps back
m2 = trade.Market.load(m.state())                    # a JSON round trip
here = {"key": "0:Meadowreach", "name": "Meadowreach", "system": 0, "economy": "agricultural"}
board = trade.missions(here, places, seed=1)         # places: the same dicts, with "jumps" and "haven"
```

The courier and the battleboat are fleet classes for trading games. The courier is a small freighter
with two forward guns, light shields and 120 t of hold. The battleboat is a warship whose crew
quarters were converted to a hold of the same size; it has heavy shields, two auto-targeting turrets
and four forward guns.

The superfreighter is a capital ship (size L) that works as a mobile base. It has a 3000 t hold,
eight auto-targeting turrets and the strongest shields of any class, but it is slow and has no
forward guns. Its hangar has three docking ports where the smaller ships land, and its drone bay
carries eight drones and flies four at once (stats `drones` and `drone_control`). It is too big to
dock at stations or planets. `walkable/spaceship` `superfreighter` builds its inside to walk round.

### Galactic Dominion: a galactic RTS

`procibattle.dominion` holds the rules of a real-time strategy game across four star systems. It has
no graphics, so a game draws it however it likes. Andopy's `galactic_dominion.py` example draws a
galaxy view, a system view and a planet view.

```python
from procibattle import dominion
w = dominion.new_game(seed=3, races=["human", "horror"])   # 2 to 4 factions; faction 0 is the player
me = w.player
w.train(me.bases()[0], "frigate")                     # paid now, built by the base's factory
w.order(me.units(kind="frigate"), "move", system=2, pos=(100.0, -50.0))
w.order([builder], "build", planet=w.systems[0].planets[1], building="mine")
w.order(miners, "mine", field=w.systems[0].field)
w.step(0.1)                                           # ships fly, mine, build and fight; the AIs think
w.pop_events()                                        # [("trained", unit), ("destroyed", thing, by), ...]
```

Each system has:

- a star;
- one asteroid field of alloy, which miners dig and carry home;
- two habitable planets with four building slots each: mines (alloy), power plants (energy) and
  defence batteries;
- a Lagrange point where a base stands. The base's factories build every ship, it has guns of its
  own and a small income;
- gates along the warp lanes. A ship sent to another system flies to the gate, crosses the lane
  and comes out at the far system's gate.

Each faction starts with a base. Constructors build on planets and can raise a new base at an empty
Lagrange point. A faction with no base, and no constructor that can afford one, is out; the last
one left wins.

Ships (`UNITS`) are the miner, constructor, fighter, gunship, frigate and cruiser. Each is drawn as
a `procibattle.fleet` class, and `Faction.look` (from `fleet.faction`) gives its model refs in the
race's style.

Research and designs. A faction starts with miners, constructors, fighters and gunships and the basic
shipyard parts. `w.research(faction, tech)` pays for a tech (`TECHS`) and works on it, one at a time
(`stop_research` gives the cost back). Techs unlock frigate and cruiser hulls, the race's own ship, more
parts (railguns, missiles, flak, lances, afterburners, ion drives, regenerating shields, ablative armour,
repair bays, hangars, antimatter cores, cloaks) and the Mk II and Mk III tiers of every part. Some need
others first (`faction.techs()` lists what can be started). A `procibattle.shipyard` design of a hull the
faction can train, with parts it has researched (`faction.problems(design)` says what's missing), becomes
trainable by name with `w.add_design(faction, design, name)`. It flies as that ship kind, with hull, shield,
damage, range and speed scaled by how it compares with the class's stock loadout, and costs more or less by
its price. The AIs research their race's way and refit their warships to each new tier.

```python
w.research(me, "frigate")                              # ("researched", me, "frigate") when done
d = sy.fit(me.stock("gunship"), "weapon1", "railgun_s1")    # after researching railguns
name = w.add_design(me, d, "Longshot")                 # None if it can't fly it
w.train(me.bases()[0], name)
```

Ships, bases and defence batteries carry shields (`shield`, `max_shield`). A shield takes damage
before the hull, and comes back at a tenth of its strength a second once the thing has gone
`SHIELD_DELAY` seconds without a hit. `soaked` adds up what the shield took, so a view can light the
shield up where shots land (Andopy draws a `procibattle.shields` oval) and then clear it. The world
sends `("shield_down", thing, by)` and `("shield_up", thing)` events. Robots have the strongest
shields and horrors the weakest; horror hulls grow back instead.

Races (`RACES`) change the numbers, and each has a ship and a planet building only it can build:

| Race | Numbers | Own ship | Own building |
|---|---|---|---|
| humans | balanced | carrier: launches and keeps a wing of four fighters | trade port: alloy and energy |
| furrians | fast, hard-hitting ships, thinner hulls and shields | prowler: fast raider, 2.5x damage to unarmed targets | lodge: raises up to three guard fighters |
| robots | tough hulls, strong shields, quick factories, rich mines, slow ships | mender: repairs the three most damaged ships near it | foundry: lots of alloy, burns energy |
| horrors | cheap hulls that grow back, weak shields, slower economy | leech: heals on the damage it deals | hive: armed, regrows its planet's buildings |

`Faction.unit_kinds()` and `building_kinds()` list what a faction may build; `train` and the
"build" order refuse the rest. A "build" order can name a `slot` (0 to 3) on the planet, and
`World.demolish(building)` pulls one down for half its cost back. `surface_ref(race, kind, seed)`
gives a model ref for a building as it stands on a planet's surface: `landing/outpost` and
`rts/building` pieces for humans, `settlement/building` in the race's style for the others.
Andopy's planet view uses it. A faction has at most `UNIT_CAP` ships (wings and lodge guards
aside).

The `AI` runs every faction that isn't the player's. It keeps miners working, builds on its
planets (its race's own building too), expands to empty Lagrange points, trains a fleet, defends
its systems and, once its fleet is strong enough, attacks the nearest rival. Each race plays its
own way (`RACES[race]["ai"]`): furrians attack early and raid miners and buildings first, robots
wait longer for a bigger fleet and build defences early, horrors swarm with fighters and leeches,
humans mix in carriers and cruisers. `new_game(..., difficulty="easy" | "normal" | "hard")` sets
the AIs' income (0.75x, 1x, 1.3x) and how big a fleet they wait for before attacking.
Everything is plain Python and deterministic for a seed.

### Arenas: interior battlefields for RTS games

`procibattle.arena` lays out a battlefield inside: one storey, no roof, seen from above. It has
big halls joined by wide corridors, narrow passages for choke points, raised platforms with
ramps for high ground, and pillars and crates for cover. Each of 2 to 4 players gets a base
hall and a resource site, and between each pair of neighbours is an expansion hall with a
resource site under a raised shelf. The layout is turned round the middle once per player, so
every player gets the same map:

- Two players face each other from opposite corners, the first in the low-x, high-z one.
- Three players sit a third of a turn apart.
- Four players take the four corners.

The map is a grid of 2 m cells holding what is walkable and how high it is, and it comes with
what a game needs to use it:

- the starts (each HQ site, the way to the middle, the base hall);
- the resource sites, the choke points (corridors are at least 8 m wide, so tanks get
  through), the halls, the platforms and the ramps;
- pathfinding: `field(goal)` gives a distance field (numpy, cached), `steer(pos, goal)` gives
  the point to head for now, `path(a, b)` gives a list of corners, and `line_clear` and
  `sight_clear` check whether a walk or a shot gets through;
- `image()` for a minimap and `to_dict()` for plain data.

`arena/interior` builds the level in the `rts` atlas, so it draws with the RTS kit's units.
Its variant is the look: `bunker` (concrete, hazard stripes, strip lights), `foundry` (rusted
steel), `ruins` (brick and stone) or `cavern` (rock and dirt). Its parameters are `players`,
`size` and `furnished` (props and resource deposits). `meta["arena"]` is the map and
`meta["spots"]` holds `start`, `resource` and `choke`. Andopy's `rts_skirmish` example offers
the four looks as maps: units find their way round the walls, platforms give more range,
and refineries go on the resource sites.

```python
from procibattle import arena, registry

a = arena.generate(players=2, seed=7, style="bunker")
route = a.path(a.starts[0]["pos"], a.resources[1]["pos"])     # [(x, z), ...] round the walls
level = registry.build("arena/interior", "bunker", 7)          # the same map as a model
```

```sh
python -m procibattle kit --kits arena --variants bunker,cavern --param players=4 --formats glb
```

![arenas: bunker and foundry for two players, ruins for four, a cavern for three](docs/arena.png)

![arena maps for two, three and four players: walls, floor, platforms, ramps, starts and resource sites](docs/arena_maps.png)

### Recipes

A recipe makes a new asset from a pack asset: it adds other assets or primitives at sockets, at
points on the model's bounds or at fixed spots, removes parts, swaps materials, scales and
weathers. Recipes are JSON files. Those in `recipes/` (or in the folders named by
`PROCIBATTLE_RECIPES`) become the `custom` kit, so the `kit` command, `scatter()` and other
recipes use them like any asset:

```json
{"format": "procibattle.recipe/1", "name": "shrine_rock", "seed": 0,
 "doc": "a weathered desert boulder with candles and a rune stone on top",
 "params": {"candles": {"default": 3, "lo": 0, "hi": 8, "doc": "candle clusters"}},
 "base": {"asset": "desert/rock", "variant": "red_boulder"},
 "steps": [
  {"id": "rune", "add": "kitbash/rune_stone", "variant": "standing", "scale": 0.45,
   "at": {"anchor": [0.5, 1, 0.5], "drop": true}},
  {"id": "candle", "add": "kitbash/light", "variant": "candles", "scale": 0.7,
   "at": {"anchor": [0.5, 1, 0.5], "drop": true}, "repeat": {"count": "$candles", "scatter": 0.6}},
  {"id": "age", "detail": {"wear": 0.5}}]}
```

Each step gets its own seed from the recipe seed and the step's id, and each repeated copy gets
its own as well. A new seed therefore changes the base and every added part, while the recipe
keeps its shape; `"seed"` on a step pins it. `"$name"` uses one of the recipe's params, and
`variants` are named sets of param values. The base's animations still play: parts hung from a
swaying crown sway with it. Added parts that move (a fan on a motor) get a `work` clip.
Each row of the image below is one of the example recipes at seeds 0 to 3.

```sh
python -m procibattle recipe new my_tree forest/tree --variant birch   # writes recipes/my_tree.json
python -m procibattle recipe info custom/my_tree                       # parts, sockets, params
python -m procibattle recipe build recipes/shrine_rock.json --seeds 0-3 --clips
python -m procibattle kit --kits custom --param candles=6              # like any kit
```

```python
from procibattle import recipe
r = recipe.load("recipes/lantern_oak.json")
model = recipe.build(r, seed=4, variant="lit")
clips = recipe.clips(r, seed=4)                 # sway, with the lanterns on
```

The full list of step kinds and placements is in the docstring of `procibattle/recipe.py`.

![the example recipes at four seeds](docs/recipes.png)

### GUI

```sh
python -m procibattle gui                 # opens http://127.0.0.1:8765/
python -m procibattle gui --port 9000 --no-browser --recipes my_recipes
```

A local web page (it serves only on this computer, with three.js bundled, so it works offline):

- **Browse** shows every kit as thumbnails; search finds assets, variants and tags.
- **Edit** loads one asset into a 3D view you can orbit, with its animations, textured, flat or
  clay styles, wireframe and its sockets. The seed slider and each param rebuild it live;
  **Variations** shows nine more seeds to pick from; **Download .glb** saves it.
- **Start a recipe** turns the asset into a [recipe](#recipes): add kitbash parts or any other
  asset, primitives, removals, material swaps and wear, as steps you can reorder. Place a piece on
  a socket (click a socket marker in the view), at a point on the model's bounds, or at a position
  with a move/rotate gizmo; parent it to a part so it follows the animation; repeat it in a ring,
  a scatter or a row. **Save recipe** writes `recipes/<name>.json` and adds it to the custom kit,
  where it can be edited again or used in other recipes. Since every step has its own seed, the
  seed slider still changes the base and every added part.
- **Pack** collects models (from the editor, or whole kits) with variants and seed ranges such as
  `0-3,7`, and builds a zip with `.glb`, `.obj` and `.vox` models, their atlases, any recipes and a
  manifest.

![the GUI editing a cyber delivery drone](docs/gui.png)

### Kitbash

![every kitbash part](docs/kitbash.png)

Parts for building your own models and props, in the same low-poly style. Each is a small model
with its own seed-driven colour scheme, standing on y = 0 (or lying in the plane it mounts to),
with **sockets** where other parts fit and **joints** on the parts that move.

- **Mechanical:** `joint` (clevis, hinge, knuckle, universal, ball, turntable), `piston`
  (hydraulic, pneumatic, telescopic), `link` (arms, link plates, dogbone, gusset, cam, L bracket),
  `gear` (spur, sprocket, pulley, ring, bevel, hand wheel), `rotor` (propeller, fan, turbine,
  impeller), `fastener` (bolts, nuts, rivets, screws, washers, stud rows), `cap` (discs, domes,
  hubs, vent caps, lenses, ports, a dish), `tool` (gripper, claw, drill, welder, magnet).
- **Surfaces and machinery:** `panel` (inset, armour, hex, vent, grille, screen, tread, louvre,
  hatch, crate), `housing` (motor, power cell, capsule, tank, junction box, servo, sensor, lamp,
  thruster, radiator, battery, generator), `pipe` (straight, elbows, tee, cross, reducer, valve,
  coupling, hose, cable, bundle).
- **Structure:** `beam` (I, H, C, angle, T, box, tube and round sections), `truss` (flat, box, triangle),
  `rail` (ladders, handrails, grab handles), `pylon` (stacked sci-fi pylon with fins, lattice
  mast, obelisk).
- **Architecture:** `column` (plain, fluted, square, clustered, twisted, broken), `arch` (round,
  pointed, segmental), `trim` (cornice, step, plinth, dentil, crenellation, chevron, bead, rope),
  `ornament` (finial, corbel, keystone, rosette, crest, spike, urn), `balustrade`,
  `window_frame` (gothic with stained glass, round, arrow slit, square), `buttress` (stepped,
  flying).
- **Fantasy:** `crystal`, `light` (brazier, lantern, torch, candles, sconce), `chain`,
  `rune_stone` (with glowing runes), `banner`.
- **Assemblies** (`assembly`): robot arm, saw arm, turret mount, mech leg, crane arm and sensor
  mast, snapped together from the parts above. They keep every joint, so their `work` clip moves
  the whole rig.
- **Greebles** (`greeble`): a plate packed with small parts that never overlap, in sci-fi,
  industrial, ornate or pipe styles. `kitbash.greeble_surface(width, depth, style, seed, density)`
  returns just the mesh, to merge onto any flat face of your own models.

![the kitbash assemblies](docs/kitbash_assemblies.png)

The `kitbash` atlas layout (8x16) has the shared materials plus painted and bare metals (chrome,
brass, copper, gold, bronze, iron), panels, vents, tread plate, hex mesh, carbon, screens, light
strips, hoses and cables, and stone, wood and fantasy materials (marble, sandstone, ashlar,
carved stone, moss, terracotta, runes, crystal, fire, stained glass, leather, cloth, bone,
obsidian). Screens, lamps, light strips, runes, fire, crystal and stained glass are emissive.

![the kitbash atlas: textured, flat and clay](docs/kitbash_atlas.png)

**Parameters.** Most parts take sizes as well as a variant and seed: a piston's `length`,
`radius` and `extend`, a gear's `radius` and `teeth`, a beam's `length`, a greeble's `width`,
`depth` and `density`, and so on. `python -m procibattle kits` lists them with their ranges.
Values outside the range are clamped, unknown names are an error, and the values used are kept
in `meta["params"]`.

```sh
python -m procibattle kit --kits kitbash --preview                   # everything, with a contact sheet
python -m procibattle kit --kits kitbash --assets piston --param length=3 --param extend=1
python -m procibattle kit --kits kitbash --assets greeble --param width=4 --param depth=1 --style clay
```

**Sockets.** A socket is a named frame on a part: a position, a `normal` pointing out of the
surface and an `up` direction, stored in `meta["sockets"]`. `assembly.attach` snaps one model's
socket onto another's, face to face with their `up` directions matching, and an optional `spin`
about the normal. The other model's parts are added under the socket's part (so they follow its
joint), the two sockets are used up, and the rest are added with a prefix so you can keep going.
GLB files carry each remaining socket as an empty node called `socket_<name>`, for attaching
things in the engine.

```python
from procibattle import assembly as asm
from procibattle.kits import kitbash as K

def make_arm():
    arm = K.joint("turntable", seed=0, size=0.9)
    asm.attach(arm, "arm", K.beam("box", 0, length=1.2), "end_a", prefix="upper/")
    asm.attach(arm, "upper/end_b", K.joint("clevis", 1, 0.4), "base", prefix="elbow/")
    asm.attach(arm, "elbow/arm", K.tool("gripper", 0), "base", spin=1.57, prefix="hand/")
    return arm

arm = make_arm()
asm.pose(arm, {"arm": 0.5, "elbow/arm": 1.1})     # radians, or metres for sliding joints
clips = asm.joint_clips(make_arm, frames=8)       # idle + a looping "work" clip (a fresh arm per frame)
```

**Prefabs.** `asm.scene(name, layout)` is an empty model; `asm.place(scene, model, pos, turn)`
puts a copy of a model into it under a group node. Placing the same model several times shares
its meshes, and the GLB exporters write a shared mesh once. A model from another atlas layout
is retargeted to the scene's layout (each missing material is replaced by its closest stand-in,
see `assembly.FALLBACK`), so a city bench can sit in a kitbash scene. Sockets and joints come
along, and `meta["instances"]` lists what was placed where.

![a prefab built from kitbash parts: textured, flat and clay](docs/kitbash_yard.png)

**Colliders.** Every model's `.json` has a `colliders` list: boxes in part space, one per part
unless you add your own with `asm.box_collider(model, part, lo, hi)`. The Godot export also adds
them to the GLB as `-convcolonly` nodes, which Godot imports as static collision shapes. It does
this only for assets that don't move (not units, vehicles or characters), whose colliders would
not follow the animation.

## Units

| kind | variants | moving parts |
|---|---|---|
| `tank` | `light` `medium` `heavy` `artillery` `apc` (wheeled) | `hull` > `turret` > `gun` |
| `plane` | `fighter` `prop` `bomber` | `fuselage` > `prop` / `prop_0..3` |
| `boat` | `patrol` `destroyer` `landing` `submarine` | `turret_N` > `gun_N`, `radar`, `ramp`, `prop` |
| `soldier` | `rifle` `rocket` `mg` `sniper` `officer` | `pelvis` > `torso` > `head`, arms, legs, `weapon` |

Models have roughly 130 to 1,300 triangles. The seed changes proportions and optional details
such as skirts, stowage, missiles, twin tails and extra turrets. Soldiers come in three poses:
`idle`, `walk` (with a `phase` from 0 to 1) and `aim`.

```sh
python -m procibattle models --kinds tank,plane --variants heavy,fighter --seeds 0-4 --scheme desert --team red
python -m procibattle models --kinds soldier --poses all --walk-frames 6
python -m procibattle preview --seeds 3 --scheme arctic --team purple    # one image to compare
```

## Buildings

![buildings](docs/buildings.png)

`hq`, `barracks`, `factory`, `airfield`, `shipyard`, `power_plant`, `refinery`, `radar`, `bunker`,
`gun_turret`, `watchtower`, `wall`, `gate`, `depot`, `lab`, `house` and `apartment`. Each one fits a
footprint of 4 m tiles, which is recorded in its `.json` along with its exit point and role.

![construction stages and ruin](docs/building_stages.png)

`buildings.build(name, seed, stage=0..1)` gives construction stages: a foundation, then walls rising
inside scaffolding. `ruined=True` gives the destroyed version. `--stages` exports all of them.
The gun turret and radar dish are pivoted parts, so they can turn.

## Props and scenery

![props](docs/props.png)

There are 24 props: trees (`pine`, `oak`, `palm`, `dead_tree`), `bush`, `rock`, `boulders`,
resource nodes (`ore_node`, `crystal_node`, `oil_seep`), `crate`, `crate_stack`, `barrels`,
`sandbag_wall`, `fence`, `tank_trap`, `barrier`, `tent`, `fuel_tank`, `lamp_post`,
`telephone_pole`, `ruin_wall`, `rubble_pile` and `crater`. The map generator scatters them for you.

## Textures

![atlases](docs/atlases.png)

Every model uses one 8 × 8 atlas, and every triangle's UVs point at one of its tiles. Unit
surfaces (camo paint, team colour, insignia, metal, treads, glass, skin, cloth…) and structure
surfaces (concrete, brick, roof tiles, windows, hazard stripes, sandbags, bark, leaves, rock,
ore, crystal…) share the same layout. So **any model works with any atlas**: to recolour a unit
for another team or camouflage, keep the mesh and bind a different atlas.

Schemes are `woodland`, `desert`, `arctic`, `navy` and `urban`. Teams are `red`, `blue`,
`green`, `yellow`, `purple`, `orange`, `cyan`, `white`, `black`, or any `#rrggbb`. The `glow`
tile marks lights and exhausts; draw it unlit or as emissive.

![world textures](docs/world.png)

The 14 seamless world textures are `grass`, `dirt`, `sand`, `rock`, `snow`, `water`, `mud`,
`asphalt`, `cobble`, `concrete`, `forest`, `gravel`, `lava` and `ice`. `--normals` adds a normal
map for each.

```sh
python -m procibattle textures --schemes woodland,desert --teams red,blue,"#ff66cc" --damaged
python -m procibattle textures --world grass,sand,water --world-size 512 --normals
```

## Sprite sheets

![tank](docs/tank_sheet.png)
![soldier](docs/soldier_sheet.png)

Columns are directions: column 0 faces the viewer, then the turn goes counter-clockwise on screen
(90° faces left, 180° away, 270° right). Rows are frames, and every cell uses the same framing.

- `--shadow auto` gives ground units a drop shadow and gives planes a separate `_shadow` sheet,
  so you can draw the shadow on the ground under a flying plane.
- `--wrecks` adds a wreck sheet, and `--stages` adds construction rows for buildings.

[`examples/pygame_sprites.py`](examples/pygame_sprites.py) is a small click-to-move demo.

```sh
python -m procibattle sprites --kinds tank,soldier --directions 16 --size 128 --elevation 45
pip install pygame && python examples/pygame_sprites.py
```

## Engine exports

![iso map](docs/iso_map.png)

`export` writes everything one engine needs into `<out>/<target>/`, matched in scale so units,
buildings and tiles line up:

| Target | 3D | 2D sprites | Tiles and maps | Extras |
|---|---|---|---|---|
| `gltf` | `.gltf` (node animation) and `skinned/*.glb` | – | – | for any glTF engine, including your own |
| `godot` | `.glb` (clips land in an AnimationPlayer) | `SpriteFrames` `.tres` | `TileSet` `.tres`, map `.json` + `.tmx` | `procibattle_map.gd`, sfx |
| `raylib` | skinned `.glb` (raylib plays skeletal clips) | C headers with frame rectangles | C headers with tile arrays | `raylib_demo.py` (pyray), sfx |
| `pygame` | – | `.json` per sheet | `.json` + `.tmx`/`.tsx` (pytmx) | `procibattle_pygame.py` loader, `pygame_demo.py`, sfx |
| `tiled` | – | – | `.tsx` with Wang autotile sets, `.tmx` | |
| `phaser` | – | TexturePacker JSON (with animations) | Tiled JSON `.tmj` | |
| `libgdx` | – | `.atlas` | `.tmx` / `.tsx` | |
| `sheets` | – | every sheet format | every tileset and map format | |

```sh
python -m procibattle export --target godot,pygame --views side,iso --kinds soldier,tank,building \
    --iso-tile 96 --topdown-tile 64 --side-ppm 32 --map-size 64 --map-style islands
```

With `--kits work,factory` the sheets carry a row per state (see [Work](#work-resources-skills-tools-and-activities):
`procibattle.sprites2d`) and `icons/work_icons.png` holds every skill, resource and tool icon.

Rendering the sheets is the slow part (about a minute per few units with every view). When you
export several targets in one command, each sheet is rendered once and copied into the others.

### Animation clips

`anim.clips(kind, variant)` gives the clips that every exporter shares:

| Kind | Clips |
|---|---|
| soldier | `idle`, `walk`, `run`, `aim`, `crouch` (kneeling aim), `jump`, `die` (falls backwards) |
| tank | `idle`, `fire` (gun recoil), `elevate` |
| plane | `idle`, `fly` (spinning propellers, on prop planes) |
| boat | `idle`, `radar`, `ramp` |
| building | `idle`, plus `build` (construction stages) and `ruin`, which change the mesh |

Clips that only move parts become glTF animations with `extras: {fps, loop}`. The node layout
keeps the part hierarchy (turret → gun) for engines that animate nodes. The skinned layout is one
mesh with a rigid joint per part, which is what raylib needs. Construction stages and ruins
are written as extra models (`building_factory_build0.glb`… and `_ruin.glb`).

### Side view (platformers and side-scrollers)

![side poses](docs/side_poses.png)
![side vehicles](docs/side_vehicles.png)

Side sheets have two columns, `e` (facing right) and `w` (facing left), and one row per frame of
each clip. The `.json` lists each clip's first row, frame count, fps and whether it loops. The
`anchor` is the pixel between the feet: put it on the ground line.

### Isometric and top-down

![tileset](docs/tileset.png)

- **Scale:** one map cell is 4 m. Top-down tiles of T px use T/4 px per metre. Iso tiles are
  T × T/2 diamonds (a 30° camera), and the sprites use T/(4√2) px per metre.
- **Iso layout:** map x runs down-right and y runs down-left from the top corner, the same as
  Tiled's isometric maps and Godot's `TILE_SHAPE_ISOMETRIC` with `TILE_LAYOUT_DIAMOND_DOWN`.
  Sprite column 0 faces the viewer; then the directions turn counter-clockwise on screen.
- **Tilesets** are corner-based Wang autotiles: one row per terrain (water, shallows, sand, mud,
  dirt, grass, forest, rock, snow), 18 columns. Tile id = `row * 18 + mask`, with mask bits
  NW = 1, NE = 2, SE = 4, SW = 8 telling which corners are that terrain. Columns 16 and 17 are full
  variants with details, and column 0 is empty. Edges match across tiles, and the `.tsx` carries
  the Wang sets, so Tiled's terrain brush works on them.
- **Maps** are drawn as stacked layers, lowest terrain first; `-1` means no tile. They come with
  the start positions, resources and props as objects (cell coordinates in `.json`, pixels in
  `.tmx`), plus `walkable` and `buildable` grids in the `.json`.
- Tank sheets also come split into `_hull` and `_turret` (16 directions) in the same frame, so
  the turret can aim on its own.

### Engine notes

- **Godot 4:** copy the target folder into the project root under its own name (`res://godot/…`),
  since the `.tres` files use those paths. For an `AnimatedSprite2D`, set
  `offset = cell / 2 - anchor` (both in the sheet's metadata). Animations are named
  `<clip>_<direction>`, e.g. `walk_e`. Load maps with
  `ProcibattleMap.build(self, "res://godot/maps/temperate_iso.json", load("res://godot/tiles/terrain_iso.tres"))`.
- **raylib:** load the skinned `.glb` with `LoadModel` and `LoadModelAnimations`, then call
  `UpdateModelAnimation` for each frame. From C, include the generated headers for the sheet
  rectangles and tile arrays. Run `python raylib_demo.py` (3D) or `--2d` from the bundle folder.
- **pygame:** `procibattle_pygame.Sheet` and `TileMap` load the `.json` files. They handle the
  anchors, frame timing, choosing a direction from a movement vector, and iso and orthogonal
  coordinates. Or load the `.tmx` with pytmx. Try it with
  `python pygame_demo.py --view iso|topdown|side`.
- **Your own engine:** the `gltf` target follows plain glTF 2.0 (validated with the Khronos
  validator), and the `sheets` target has every 2D format in one place.

From Python:

```python
from procibattle import anim, gltf, views, tiles, export, terrain, texgen

clips = anim.clips("soldier", "rocket", seed=4)
gltf.export(clips["idle"]["models"][0], "rocket.glb", clips=clips, skinned=True)

img, info = views.sheet(clips, texgen.atlas_image(), "side", ppm=32)
export.write_sheet("out", "rocket", img, info, ["json", "godot", "texturepacker"])

ts = tiles.tileset(96, "iso")
m = terrain.generate(64, 2, "river", seed=1)
export.write_tileset("out/tiles", "terrain", ts, ["tiled", "json"])
export.write_tilemap("out/maps", "river", m, ts, "../tiles/terrain.tsx", formats=["tiled", "json"])
```

### Ready-to-use levels

`level` (`procibattle.levelpack`) writes one level asset as a folder an engine can play right
away: the geometry, where to walk, the lights, and who and what is where. Any level asset works:
dungeons, walkable buildings, castles, pyramids and tombs, megablock storeys, arenas, rooms.

```sh
python -m procibattle level dungeon/dungeon crypt --seed 3 --level 2 --engine godot --res-root res://levels/crypt/
python -m procibattle level castle/castle fort --seed 2 --engine unity
python -m procibattle level walkable/modern office_block --engine web --difficulty hard
python -m procibattle level tomb/pyramid great --empty          # no enemies or loot
```

Every engine gets:

- `level.glb`: the level, textured (the atlas is inside), one node per part. Doors, lids and
  hatches keep their own nodes so they can open.
- `level.json` (`procibattle.level/1`, metres, y up). It holds:
  - the player's start;
  - lights, made where the level glows (fire, candles, lamps, light panels, neon) and coloured
    from the atlas;
  - markers: one per foe of each encounter (with its `rpg` stats, trigger, patrol, drops and any
    key it carries), plus loot (with contents), keys, locks, objectives and traps;
  - doors and their joints, the parts that move, rooms, and the whole encounter placement;
  - an ambient loop and a music mood;
  - the navmesh.
- `navmesh.obj` and `map.png`: the navmesh on its own, and a top view of it.

The navmesh comes from the walk grid. Flat runs of cells become rectangles and stairs go a tread
at a time. Polygons meet whole edge to whole edge, wound the way Godot and Recast expect. It
covers only what the player or a marker can reach, so the tops of walls are left out.

| Engine | Extra files | Notes |
|---|---|---|
| `godot` | `level.tscn`, `level.gd` | `level.tscn` holds the level, a `NavigationRegion3D` with the navmesh baked in, `OmniLight3D`s, a `WorldEnvironment`, and `Marker3D`s under `Markers/<Kind>` carrying the data as metadata. Static parts end in `-col`, so the importer gives them trimesh collision; doors don't get it. `level.gd` has `markers(kind)`, `player_start()` and `path(from, to)`. Checked in Godot 4.3: it imports, collides, and paths reach every floor. |
| `unity` | `ProcibattleLevel.cs`, `level_unity.json` | Import `level.glb` with glTFast and add the component. It adds the lights, `ProcibattleMarker`s and mesh colliders, and builds the navmesh as a `Mesh`. The JSON is in Unity's axes. |
| `web` | `index.html` | A three.js viewer with orbit controls, the lights and the markers; press N to show the navmesh. Serve the folder over http. |
| `gltf` | – | The common files, for any glTF engine. |

```python
from procibattle import levelpack, registry
m = registry.build("tomb/tomb", "rock_cut", 4)
data = levelpack.write(m, "levels/tomb", engine="godot", level=5, difficulty="hard")
data, grid = levelpack.pack(m, level=5)      # just the data, and the walk grid
```

![levels: a crypt, a castle and a rock-cut tomb; the navmesh shaded by height, lights in yellow rings, the start green, foes red, loot gold, keys cyan, locks blue, objectives white](docs/levels.png)

![the crypt in the web viewer](docs/level_web.png)

## Voxels

![models and their voxels](docs/voxel.png)

Any model from any kit can be voxelized: by default at 32 voxels per metre (3.125 cm voxels),
coloured from its textured, flat or clay atlas.

```sh
python -m procibattle kit --kits construction --formats glb,vox,voxglb            # .vox + voxel .glb
python -m procibattle kit --kits city --assets car --formats vox --vpm 16 --vox-clips
python -m procibattle kit --kits rts --assets tank --formats vox --vox-parts --vox-fill solid
```

| Format | What you get |
|---|---|
| `vox` | MagicaVoxel `.vox` (version 200, with a scene graph). A `.vox` model is at most 256 voxels a side, so bigger assets are split into chunks that the scene graph puts back in place. `--vox-parts` makes one named object per part (turret, wheels, boom…), posed as built. `--vox-clips` also writes every frame of every clip (`<model>_<clip>_<frame>.vox`), all sharing one palette. |
| `voxglb` | `<model>_vox.glb`: the voxels' outer faces as a mesh, merged into rectangles, with a palette texture. Each part is voxelized in its own frame, so the node hierarchy, sockets and animation clips still work. |

How it works:

- **Sampling.** Every triangle is sampled at under half a voxel's spacing. Each sample takes the atlas colour under it and lands in the voxel behind the surface, so a 1 m box is exactly 32 voxels across.
- **Colour.** A voxel is coloured from the outermost surface facing each of its open sides. A window 1 cm proud of a wall hides the wall, and a thin wall's inside never tints its outside.
- **Cutouts.** Texels that are see-through on cutout materials leave no voxels. Chain-link and netting are finer than a voxel at 32 per metre, so they come out as a speckled screen rather than a clean mesh.
- **Memory.** Everything is sparse, so a 50 m crane costs memory for its surface only (about 0.6 M voxels, 4 s).

`--vox-fill` sets what is inside:

| Fill | Result |
|---|---|
| `thin` (default) | Enclosed cavities shallower than 0.5 m along some axis are filled, so walls, slabs, panels and tubes are solid. Rooms, cabs and hulls stay hollow. |
| `solid` | Every voxel enclosed along all three axes is filled. |
| `shell` | Surfaces only. |

The palette has 255 colours in fixed ranges, so a renderer can tell the material from the index:

| Indices | Material |
|---|---|
| 1–223 | diffuse |
| 224–239 | emissive (lamps, neon, glow, fire): `.vox` `MATL` `_emit` |
| 240–255 | glass: `MATL` `_glass` |

**Axes.** Models are +Y up and face +Z. `.vox` is Z up, so `(x, y, z)` becomes `(x, -z, y)`, and a model faces -Y in MagicaVoxel.

```python
from procibattle import gltf, registry, texgen, voxel

asset = registry.get("construction/machine")
model = asset.build("excavator", 0)
img = texgen.atlas_image(tile=64, layout=asset.layout)
vox = voxel.voxelize(model, img, vpm=32, fill="thin")       # Voxels: objects of (name, ijk, palette index)
voxel.write_vox(vox, "excavator.vox")
frames = voxel.voxelize_frames(asset.clips("excavator", 0)["work"]["models"], img)  # one palette
vmodel, palette_png = voxel.voxel_model(model, img)          # parts kept: animate it like the original
gltf.export(vmodel, "excavator_vox.glb", texture_png=palette_png, clips=asset.clips("excavator", 0))
```

![voxel close-up](docs/voxel_closeup.png)

## LOD and damage

![lod chain and wreck](docs/lod_wreck.png)

- `lod.lod_chain(model, (1, 0.5, 0.25))` simplifies each part separately, so small parts survive
  until they are too small to see, and wide flat pieces such as turrets keep their height instead
  of collapsing. Small models stop above the target ratio once every visible piece is a coarse box.
  `models --lods 0.5,0.25` exports them.
- `damage.wreck(model, seed)` makes a wreck: tank turrets knocked askew, planes crashed, boats
  listing and sunk, soldiers fallen. `damage.damaged_atlas()` adds soot, scorch marks, rust and
  bullet holes to any atlas.

## Maps

![six map styles](docs/maps.png)

The six styles are `temperate`, `islands`, `desert`, `arctic`, `highlands` and `river`. Each map
gets erosion, rivers and biomes from height, slope and moisture. Start positions are spread
apart and flattened for a base. **Resources are fair:** every player gets the same fields at the
same distances, and contested fields sit between the players. The generator guarantees a land
route between every pair of starts, carving fords or cuttings where needed. Trees, rocks and
ruins are scattered by biome, and kept clear of bases and resources.

![colour map](docs/map_colour.png)

```sh
python -m procibattle map --style islands --players 4 --size 128 --seeds 0-2 --glb
```

Each map folder holds:

- `heightmap16.png` (16-bit) and `heightmap.png`
- `colour.png`, the terrain texture
- `minimap.png`, with start and resource markers
- `walkable.png` and `buildable.png` grids
- `tiles.txt`, one character per cell
- `map.json`, with starts, resources (with owners), props (with rotation and seed), the water level
  and the height scale
- `terrain.glb`, a textured mesh (with `--glb`)

```python
from procibattle import terrain
m = terrain.generate(size=128, players=4, style="highlands", seed=7)
m.walkable[y, x], m.starts, m.resources, m.props       # numpy grids and plain lists
```

## Regions

![six regions: coast, desert, highlands, autumn and swamp, in four eras](docs/regions.png)

`procibattle.region` generates a large area, 2 km across by default (256 cells of 8 m), and
settles it. The land comes from world-position noise, so regions on a grid meet without seams:
`at=(1, 0)` is the region east of `(0, 0)`, rivers and roads crossing between them. That is the
groundwork for populating planet surfaces later on.

- **Styles:** `temperate`, `autumn`, `highlands`, `coast`, `desert`, `arctic`, `swamp`, `jungle`
  and `wasteland` (cracked earth, wrecks and poisoned pools).
  Each has its own ground, trees and rocks. Rivers run in carved valleys, with tributaries.
  Other worlds have seven more (see [Planet landing](#planet-landing-from-orbit-to-the-ground)):
  `barren` (cratered dust), `rust` (red dust and dry riverbeds), `volcanic` (ash, basalt
  columns and rivers of lava), `toxic` (yellow mud, fungus forests and a poisonous sea),
  `crystal` (crystal groves), `frozen` (ice fields and ice spikes) and `dust` (dunes and
  hoodoos). They grow landing-kit rocks and plants, their seas and rivers hold their own liquid
  (`region.json`'s `liquid`), and nobody settles them unless `settlements=` asks.
- **Eras:** `modern`, `western`, `medieval` and `cyber`, and eight more settings: `norse`,
  `classical`, `eastern`, `bazaar`, `steampunk`, `gothic`, `wasteland` and `jungle`. Each uses
  the buildings, road tiles and props of its kits, and any era goes with any style.
- **Settlements:** farms, villages, towns and cities, laid on flattened ground with street
  grids. Their blocks are filled with houses, terraces, shops, offices or towers, parks and
  squares.
- **Landmarks:** big settlements get the large sites, within a budget that leaves room for
  ordinary blocks.
  - A modern city can have a general hospital, fire and police stations, an ambulance
    station, an indoor mall, a high school or a major-league stadium, an elementary school,
    a pool, a college and a strip mall.
  - A modern town gets the smaller versions: a clinic, a volunteer fire station, a police
    post, a strip mall, a small-league field and an outdoor pool.
  - Medieval towns get a castle and a curtain wall with towers and gates. Cyber cities get a
    megablock.
  - The other settings fill a town block with a scene of their own: a forum, a sanctuary, a
    theatre and an arena; a temple garden and a cherry park; a covered market and a caravanserai;
    a factory, an airfield and a foundry; a graveyard, haunted grounds and an abbey in ruins; a
    scrapyard and a glowing pool; pyramids, a palace and a ball court. In the middle of town is a
    paved square. Norse, bazaar and wasteland towns stand behind a palisade, a battlemented wall
    or sheets of scrap, with a gate on every road in, and so do eastern and gothic cities.
  - `decay` (0 to 1) abandons some of the sites: dead malls, abandoned schools and hospitals.
- **Roads:** a road network joins the settlements, with exits at the region's edges that
  match the next region's. Bridges cross rivers on piers. Roads are graded to the ground on
  sloped tiles, with crosswalks at junctions and street lamps. Farms get tracks and fields:
  rice paddies in the eastern setting, maize in the jungle's.

![a town in each of the eight settings](docs/region_settings.png)

Each setting is one table in `procibattle.regioneras`: its buildings by role, landmarks, farms,
crops, streets, square and walls. `regioneras.ERAS["norse"]["style"]` is the ground that suits it
best (`region/norse` starts there).

![a coast region's map](docs/region_map.png)

```sh
# writes out/regions/<style>_<era>_<seed>/
python -m procibattle region --styles coast,highlands --era modern --seeds 0-2 --chunks towns
python -m procibattle region --styles temperate --era medieval --seeds 2 --settlements "city=1,village=3" \
    --chunks "11,13;12,13" --engine godot --out out
python -m procibattle region --styles desert --era western --at 1,0 --decay 0.5 --no-nature
```

`--chunks` is `all`, `towns` (the chunks with settlements in them) or a list of chunks.
`--size` is cells across, in multiples of 16. `--density` scales how many settlements a region
gets. Each region folder holds:

- `region.json`: settlements (with their landmarks), roads, exits, the height range and a type
  grid, one character per cell.
- `map.png` and `heightmap16.png`.
- `instances.json`: every placed asset by chunk, each with its position, turn and `.glb` file,
  plus the trees, bushes and rocks.
- `chunks/<ci>_<cj>.glb`: each chosen chunk's ground, 128 m square on a 2 m grid, with water
  and bridge piers, in the `wilds` atlas.
- `assets/*.glb`: everything those chunks place, each in its own atlas.
- With `--engine godot`, also `region.tscn`, which instances the chunks and their assets, and
  `region.gd`.

![chunks: a city, a town, a bridge, a medieval walled town, a western town and a cyber city](docs/region_chunks.png)

```python
from procibattle import region

r = region.generate("coast", "modern", seed=0)             # at=None finds a stretch of coastline
for s in r.settlements:
    print(s.name, s.kind, [p["variant"] for p in s.landmarks])
r.height_at(120.0, -40.0), r.type_at(120.0, -40.0), r.water_at(120.0, -40.0)
c = r.chunk(3, 4)                     # {"rect", "ground": Model, "instances": [...]}
m = r.chunk_model(3, 4)               # one prefab, for a preview
img = r.map_image(px=4)
region.write(r, "out/coast", chunks="all", engine="godot")
east = region.generate("coast", "modern", seed=0, at=(r.at[0] + 1, r.at[1]))   # meets r exactly
```

The `region` kit puts one chunk in the registry (and the GUI) per era:
`registry.build("region/medieval", "temperate", 3, size=128)` is the chunk at the biggest
settlement, and `chunk_x` and `chunk_z` pick another.

## Landscapes, skies and water

3D ground to walk about on, for first- and third-person games (the RTS maps above are the
top-down kind). `procibattle.landscape` and `procibattle.sky` need numpy.

![eight landscape styles](docs/landscapes.png)

Above, left to right: `plains`, `hills`, `mountains`, `island`, then `canyon`, `dunes`, `swamp`,
`tundra`. Each style sets the shape, the relief in metres, the share of the land under water and
the snowline. Streams erode hills and mountains. Five splat layers (sand, grass, dirt, rock,
snow) come from height, slope and noise. A palette maps them to wilds-atlas materials:
`temperate`, `autumn`, `desert`, `dunes`, `swamp` and `arctic`.

```python
from procibattle import landscape
land = landscape.generate("hills", seed=3, size=64, cell=2.0)   # 128 m across, centred on 0
y = land.height_at(10.0, -4.5)                 # bilinear; takes arrays too
land.normal_at(x, z), land.slope()             # ground normal, rise over run per vertex
ok = land.walkable()                           # n x n cells: gentle and not under deep water
trees = land.scatter(40, "grass", spacing=4)   # (x, y, z) spots; "rock" for boulders
pos, nor, uv, weights, idx = land.arrays()     # one grid for a GL mesh, per-vertex layer weights
img = land.texture(px=8)                       # the layers blended into one texture (uv 0..1)
m = land.model(chunks=4)                       # flat-shaded parts in the wilds atlas, plus "water"
frames = landscape.water_frames(128, 16)       # looping, tileable water (RGBA)
normals = landscape.water_frames(128, 16, normals=True)   # matching normal maps for a shader
```

There are two ways to draw the land:

- `arrays()` with `texture()` gives one smooth mesh. Stretch the texture over it, or splat your
  own tiling textures in a shader with the weights.
- `model()` is a `Model` like every kit's, so any exporter or renderer takes it.

![blended textures](docs/landscape_textures.png)

![water and its normal maps](docs/water.png)

![skies](docs/skies.png)

Skies come in six presets: `day`, `dawn`, `dusk`, `night` (stars and a moon), `overcast` and
`storm`. Each has a gradient, a sun disc and glow, and fbm clouds on a flat layer overhead.
`cover`, `sun=(elevation, azimuth)` and `drift` (to move the clouds) override the preset.

```python
from procibattle import sky
s = sky.make("dusk", seed=2)
faces = s.cubemap(256)      # px nx py ny pz nz, in OpenGL's cubemap orientation
pano = s.panorama(1024)     # equirectangular, 1024 x 512
s.lighting()                # sun_dir, sun_colour, sun_intensity, ambient, ground, fog, fog_density
```

```sh
python -m procibattle landscape --styles hills,island --seeds 0-1 --glb
python -m procibattle sky --presets day,dusk,night --size 256
```

A landscape folder holds:

- `height.png` (16-bit)
- `texture.png`
- `landscape.json`, with the extent, height range, water level, materials, walk grid and scatter
  points
- `landscape.glb`, with `--glb`
- `water.png` and `water_normals.png`, with the frames side by side, when the style has water

A sky folder holds the six faces, `panorama.png` and `lighting.json`.

## Effects

![effects](docs/effects.png)

The effects are:

- **Combat**: `explosion`, `smoke`, `dust`, `fire` (loops), `muzzle_flash`, `splash`,
  `sparks`, `debris`, `impact`, `scorch` (a ground decal), `tracer`, `slash` (a sword's
  crescent swipe), `shield_flare` (a sphere of blue flame where a blow strikes a shield) and
  `shield_break` (a shield bursting into shards).
- **Fireworks**: `firework_peony`, `firework_willow` (drooping gold trails),
  `firework_ring`, `firework_crossette` (stars that split in four),
  `firework_chrysanthemum` (long trails) and `firework_palm`, each bursting, falling and
  fading, plus a `rocket` climbing on its sparks.
- **Water**: `ripple` (rings spreading, looping) and `wake` (a V behind a boat, looping).
- **Trails**: `foam_trail`, `smoke_trail`, `contrail` and `magic_trail` (additive). These
  are strips that tile along their height. `effects.ribbon(points, widths, up, tile)` builds
  a mesh along a path for them to scroll along: positions, uvs and triangles, with v running
  one repeat every `tile` metres.

Each one comes as a transparent sheet of frames, and `effects.json` gives its frame count, fps,
looping and blend mode (alpha or additive).

## Shields and force fields

![ward bubbles, a ship's oval lit where it was struck, and the flare and break effects](docs/shields.png)

`procibattle.shields` has what a game needs for force fields:

- `hex_sphere(level)` builds the bubble: the dual of an icosphere, so its cells are hexagons
  (with twelve pentagons). Level 3 has 642 cells. It comes as numpy arrays: positions, normals,
  uvs, colours and indices. Each cell is a triangle fan whose colour's red channel runs from 0 at
  the cell's centre to 1 on its edges, so a shader can draw the grid lines with a smoothstep. The
  green channel holds a random value per cell, for shimmer.
- `Shield` holds a shield's state, of one of two kinds:
  - `Shield.ship(capacity)` is an oval round a ship, invisible until struck. It soaks damage and
    recharges after a few quiet seconds. It collapses at zero and comes back up at a quarter
    charge.
  - `Shield.spell(capacity, duration, cooldown)` is a ward raised with `cast()`. It lasts until
    its time runs out or it has soaked its capacity, then cools down.

  `absorb(damage, direction)` returns the damage that gets through. The shield remembers its
  last eight hits as local directions with an age, so a renderer can ripple and flash the grid
  where each blow landed; `glow()` gives the overall visibility. `pop_events()` yields `up`,
  `hit`, `break` and `down` events, and `sound(event)` names the sound for each.
- `fit_box(lo, hi)` and `fit_points(points)` size an oval that wraps a model.
- `local_dir()` and `surface_point()` convert between world points and directions on the shield.
- `bubble_sprite(size, hit=None)` draws a hex bubble for 2D games, optionally lit round a hit.

The sounds are `shield_up`, `shield_hit` and `shield_down` for ships, and `ward_cast`, `ward_hit`
and `ward_break` for spells.

## Decals

![decals, with their normal maps under them](docs/decals.png)

`procibattle.decals` draws 22 marks to lay on the ground or a wall: `blood_splat`, `blood_pool`,
`bullet_hole`, `crack`, `scorch`, `puddle`, `oil_stain`, `moss`, `leaves`, `dirt`, `snow`,
`footprints`, `paw_prints`, `tyre_tracks`, `hoof_prints`, `bike_track`, `tank_treads`,
`skid_marks`, `claw_marks`, `rune_circle` (it glows: additive), `slime` and `paint_splat`. Each is a transparent RGBA image that fades out before its edges,
with a tangent-space normal map, and an info dict: its width in metres, the surface it suits
(ground, wall or any), its blend, and whether it tiles. Footprints, paw prints and tyre tracks
tile along the image's height, so a strip of them makes a trail. So do hoof prints, a bike's
track and tank treads. `atlas()` packs any of them
into one sheet with UVs.

```python
from procibattle import decals
img, info = decals.make("footprints", size=128, seed=2)   # info["tile"] == "v"
nrm = decals.normal("bullet_hole", 128)
sheet, uvs = decals.atlas(["puddle", "crack", "moss"])
```

```sh
python -m procibattle decals --decals blood_splat,puddle,crack --size 256
```

## Weather

![weather sprites, and the overlays two tiles wide](docs/weather.png)

`procibattle.weather` has:

- **Sprites** for particles: `rain` (streaks; stretch them along their speed), `snow` (flakes
  and soft clumps), `hail`, `ember` (additive), `ash`, `dust` and `fog` puffs as variants to pick
  from, and animations: a `leaf` tumbling, a `lightning` bolt that flashes, flickers and fades,
  a rain `ripple` on a puddle and a `splash`.
- **Overlays**, drawn over the screen: `rain`, `snow` (three layers that fall at different
  speeds), `fog` and blowing `sand` tile in both directions and loop; `frost` is a vignette of
  ice round the screen's edges.
- **Presets**: `clear`, `drizzle`, `rain`, `storm`, `snow`, `blizzard`, `hail`, `fog`,
  `sandstorm`, `ashfall`, `embers` and `autumn`. Each names its sprite, how dense it is, how fast
  it falls and the wind, its fog density and colour, how much to dim the sun, the sky preset
  to use, the ambient loop from the sounds (`amb_rain`, `amb_wind`...), its overlay, lightning
  strikes a minute, how wet or snowy the ground should look, and what to play where a drop
  lands.
- `Particles(preset)`: a box of particles round the camera (positions wrap, so it stays full),
  with each one's sprite variant and size, swaying for snow, ash and leaves, and the ones that
  landed on the last step. `lightning_times()` says when bolts strike.

```python
from procibattle import weather
p = weather.preset("storm")                      # {"sprite": "rain", "sky": "storm", ...}
sim = weather.Particles("storm", seed=1)
sim.step(1 / 30, camera_pos)                     # sim.pos, sim.variant, sim.size, sim.landed
frames, info = weather.overlay("rain", size=256)
```

```sh
python -m procibattle weather --sprites snow,rain,lightning --overlays rain,fog
```

## Walkable areas

![rooms, an entrance and a dungeon with their walkable floor in green and paths in yellow](docs/nav.png)

`procibattle.nav` works out where a walker can go in any model: a furnished room, a dungeon, an
entrance, a building, a landscape. The model is cut into cells (0.25 m by default), and each
cell can hold more than one floor, one above another (a tunnel under the ground, a gallery over
a hall). A floor is any face turned up no steeper than `max_slope`, with `agent_height` of room
above it. Floors in neighbouring cells join when their heights differ by at most `max_step`, so
stairs join up and table tops don't. The walkable area is then shrunk by `agent_radius` away
from walls and drops. Doors, hatches and lids (the model's joints) are left out, since they
open. Parts a model lists in `meta["not_floor"]` are never stood on but still count as
overhead: the dungeon's `caps` over the rock between rooms, so no one walks on the wall tops.

- `from_model(model, cell, agent_height, agent_radius, max_step, max_slope)` or
  `for_asset("interior/room", "tavern", seed)` builds a `NavGrid`.
- `path(start, goal)` runs A\* between two world points and gives `[(x, y, z), ...]`, with the
  corners cut where the straight line is clear, or `None`.
- `regions()` labels the areas that join up; `nearest`, `is_walkable` and `height_at` answer
  queries for a point.
- `to_dict()` is JSON for an engine: per layer, each cell's height and walk flag, plus the
  regions. `image()` and `ascii()` draw a top view.

```python
from procibattle import nav, registry
room = registry.build("interior/room", "tavern", 3)
grid = nav.from_model(room, agent_radius=0.3)
spots = room.meta["spots"]
route = grid.path(spots["door"][:3], spots["keeper"][:3])
```

```sh
python -m procibattle nav dungeon/dungeon --variant crypt --param size=24 --path "0,0,0;6,0,4"
```

Rooms are furnished so that the keeper, the hearth and every workplace can be reached from the
door.

## Emblems and flags

![emblems and flags](docs/emblems.png)

Each emblem is a shape (shield, roundel, hexagon, diamond, square or banner) with a field
division (pale, fess, quarterly, bend, chevron, cross, saltire, stripes, bordure), a charge
(star, sun, crescent, bolt, arrow, gear, crown, diamond, cross, ring or tower) and a colour set.
The charge colour is picked so that it stands out from the field. Flags reuse the emblem's design.

## UI and HUD

![ui kit](docs/ui.png)

Everything is themed from one colour (`ui.theme("red", style="steel"|"brass"|"light")`):

- Panels and button states, with 9-slice borders. `ui.nine_slice()` stretches them.
- Health, shield, progress, ammo and power bars, whole or as an empty frame plus a fill.
- Selection rings: ring, brackets, dashed and target, plus flattened versions for angled cameras.
- Minimap markers and a ping animation.
- 18 cursors, with hotspots.
- Resource and command icons, rank badges, and a 5 × 7 pixel font with a glyph sheet.

![portraits and build icons](docs/portraits.png)

`ui.portrait(model, atlas)` frames a soldier's head and chest, or a whole vehicle.
`ui.build_icon()` makes a build-menu button with a hotkey letter and an optional emblem.

```sh
python -m procibattle ui --team red --style brass --portraits all
```

### HUD extras

![hud extras](docs/hud.png)

`procibattle.hud` has the rest of a heads-up display. The pictures are drawn with signed distances,
so they stay clean at any size:

- crosshairs (`dot`, `cross`, `cross_dot`, `circle`, `chevron`, `brackets`, `diamond`, `scope`) and
  hit markers;
- waypoints (`diamond`, `pin`, `flag`, `skull`, `star`, `quest`, `turn_in`) and an arrow for the
  screen edge;
- 12 status icons, with buffs rimmed grey and debuffs rimmed red;
- key caps and touch glyphs (`tap`, `hold`, `swipe`, `drag`, `pinch`) for prompts;
- a compass tape that tiles sideways, a radar and its sweep, a gauge face and its needle, the red
  damage arc and a cooldown wipe.

The logic works in any engine: plain numbers go in and plain numbers come out.

| piece | what it does |
|---|---|
| `compass_marks(yaw, things)` | where things sit on a compass strip, and how far away they are |
| `radar_blips(centre, yaw, things, reach)` | things as points on a radar turned so ahead is up |
| `edge_marker(xy, behind, w, h)` | keeps an off-screen marker inside the edge and gives the angle to point |
| `DamageNumbers` | numbers that pop, rise and fade; quick hits on one target merge into one number |
| `GhostBar` | the trailing part of a health bar, which waits and then drains |
| `DamageArcs` | which way recent hits came from, fading |
| `Spread` | a crosshair that opens when firing or moving and settles back |
| `Feed` | a few lines of news (kills, pickups) that fade in turn |
| `Cooldown` | an ability's timer, and its fraction for `cooldown_mask` |

Yaw is a compass bearing in degrees: 0 looks along +z and 90 along +x.

```python
from procibattle import hud
numbers = hud.DamageNumbers()
numbers.add((x, 1.5, z), 24, "crit", target=foe_id)   # each frame: numbers.step(dt), draw numbers.view()
img, index = hud.sheet(48)                            # every picture on one texture, with its index
```

```sh
python -m procibattle ui --hud --hud-size 64          # writes ui/<theme>/hud/: pieces, sheet.png, sheet.json
```

### Bitmap fonts

![the font presets](docs/fonts.png)

`procibattle.fonts` makes typefaces for a game's own UI. Every printable ASCII character (upper
and lower case, digits and punctuation) is designed once as strokes on a small grid, and a style
turns the strokes into pixels at any size:

| style | look |
|---|---|
| `pixel` | the grid itself, a block per point: hand-made pixel art at whole-number sizes |
| `pixel_bold` | the same, two blocks wide |
| `rounded` | smooth strokes with round ends: menus, speech bubbles |
| `square` | straight chamfered strokes with square ends: terminals, sci-fi HUDs |
| `serif` | thick going down, thin across, with small serifs: books, signs, scrolls |
| `slab` | heavy square strokes with block serifs: titles, posters, scoreboards |

- `size` is a capital's height in pixels; `weight` thickens or thins the strokes; `italic` leans
  them (0.2 is a usual slant).
- `outline` and `outline_px` ring each glyph, `shadow` and `shadow_px` drop a copy behind it, and
  `gradient` shades the fill from a top colour to a bottom one. Fonts are white unless given a
  `colour`, so a game can tint them.
- `fonts.PRESETS` has ready-made looks: menu, hud, retro, retro_bold, storybook, title, score
  and terminal.
- `fonts.save()` writes the glyph sheet (.png), BMFont text (.fnt: libGDX, Godot, Phaser,
  MonoGame, raylib and most engines read it) and JSON with every glyph's place and metrics.
  `Font.render()` and `Font.measure()` draw and size strings directly.

```python
from procibattle import fonts

f = fonts.font("rounded", size=24, outline=(20, 20, 24), outline_px=2)
f.glyphs["A"]                      # {"x", "y", "w", "h", "xoffset", "yoffset", "xadvance"}
img = f.render("Score: 1200")      # RGBA
fonts.save(fonts.preset("title"), "out", "title")   # title.png, title.fnt, title.json
```

```sh
python -m procibattle font                                  # every preset
python -m procibattle font --style pixel,slab --size 32 --italic 0.2 --outline 2
```

![a glyph sheet](docs/fonts_sheet.png)

### Icon sets

![every icon in the four styles](docs/icons.png)

`procibattle.icons` draws game UI icons from signed-distance shapes, so each one is sharp at
any size. There are four sets:

| set | icons |
|---|---|
| `items` | sword, shield, bow, staff, potion, scroll, key, coin, gem, ring, amulet, helmet, armour, boots, gloves, bag, apple, meat, fish, arrows, bomb, book, map, torch, pickaxe, axe, hammer, chest |
| `stats` | health, mana, stamina, attack, defence, speed, luck, xp, level_up, gold, time, weight |
| `markers` | map pins: home, shop, inn, smith, quest, danger, portal, camp, dungeon, town, harbour, treasure, boss, save_point |
| `menu` | play, pause, stop, settings, close, confirm, back, forward, up, down, add, remove, home, menu, search, info, help, delete, save, lock, unlock, sound, mute, music, camera, refresh, download, upload, favourite, like, player, party, chat, notify, trophy, cart, gamepad, fullscreen, exit |

Each icon comes in four styles:

| style | look |
|---|---|
| `flat` | coloured parts with a dark outline, lit from above |
| `outline` | a line drawing, white unless given a `colour` |
| `glyph` | a one-colour silhouette with its details cut out, for tinting |
| `badge` | the glyph on a disc in its set's colour |

```python
from procibattle import icons

img = icons.icon("potion", 32, "flat")              # RGBA uint8
img, index = icons.sheet("menu", 24, "glyph")       # one sheet, {name: [x, y, w, h]}
icons.save("out", sets=["items"], sizes=[16, 32], styles=["flat", "badge"])
```

```sh
python -m procibattle icons --sets items,stats --styles flat,glyph --sizes 16,32,64
```

![icons from 16 to 64 pixels](docs/icons_sizes.png)

## Sound effects

The 23 battle sounds are `gunshot`, `mg_burst`, `cannon`, `explosion`, `small_explosion`,
`missile_launch`, `ricochet` and `splash`; looping `engine_tank`, `engine_truck`, `engine_prop`,
`engine_jet` and `engine_boat`; UI sounds `ui_click`, `ui_hover`, `ui_confirm` and `ui_error`;
`build_complete` and `alarm`; and unit voice blips `ack_select`, `ack_move`, `ack_attack` and
`unit_lost`. Each seed gives a variation, and `--pitch` sets a faction's voice.

Seven more are for racing games:
- looping `engine_race` (play it at a pitch that follows the revs), `tyre_squeal` and
  `amb_crowd`;
- `car_crash`;
- `start_beep` and `start_go` (the start lights);
- `crowd_cheer`.

`foley` adds 101 sounds for adventure, fantasy, working, platform and table games, all reached through `sfx.make` too:

| group | sounds |
|---|---|
| combat | `sword_swing`, `sword_hit`, `blunt_hit`, `flesh_hit`, `shield_block`, `bow_shot`, `arrow_hit`, `trap_spikes` |
| footsteps | `footstep_stone`, `footstep_wood`, `footstep_grass`, `footstep_gravel`, `footstep_water`, `footstep_carpet`, `footstep_tile`, `footstep_wet`, `footstep_grit` |
| doors and chests | `door_creak`, `door_slam`, `gate_rattle`, `chest_open`, `lever` |
| items | `coin`, `pickup`, `potion_drink`, `equip`, `page_turn` |
| magic | `spell_cast`, `magic_bolt`, `fireball`, `heal`, `curse`, `magic_explosion` |
| shields | `shield_up`, `shield_hit`, `shield_down` (ships), `ward_cast`, `ward_hit`, `ward_break` (spells) |
| creatures and people | `growl`, `roar`, `howl`, `hiss`, `rattle`, `squeak`, `squelch`, `buzz`, `grunt`, `hurt`, `death_cry` |
| work | `pick_rock`, `rock_break`, `chop`, `dig`, `anvil`, `quench`, `bellows`, `saw`, `bubble`, `pour`, `grind`, `snip`, `milk`, `harvest`, `craft_done`, `skill_up` |
| farm animals | `moo`, `baa` (pitch it up for a goat), `cluck`, `snort` |
| pets | `bark` (pitch it up for a small dog's yap), `whine`, `meow`, `purr`, `chirp`, `squawk` |
| sports | `ball_bounce`, `ball_kick`, `bat_crack`, `racket_hit`, `puck_hit`, `whistle` (a referee's), `net_swish`, `weights_clank` |
| trains | `chuff`, `steam_whistle`, `diesel_horn`, `rail_joint`, `coupling`, `rail_squeal`, `steam_hiss`, `crossing_bell`, `shovel_coal` |
| far futures | `laser`, `plasma_bolt`, `ray` (a beam held), `energy_blade`, `arc_weld`, `acid_spit`, `splatter`, `warp_in`, `burrow` |
| platformers | `jump`, `stomp` (landing on a foe), `bump` (a head on a block), `spring`, `gem` |
| table games | `card_flip`, `card_slide`, `shuffle`, `piece_tap` (a piece set on a board), `dice_roll`, `chips`, `match_chime` |
| the backrooms | `hum_lamps`, `hum_tubes`, `hum_pipes`, `hum_machines`, `hum_office`, `hum_hotel`, `hum_pools`, `anchor_hum`, `steam_jet` (loops), `lamps_out`, `valve_turn`, `torch_click`, `anchor_set`, `place_shift`, `swim_stroke`, `pool_splash`, `balls_wade`, and what's made by who lives there: `chair_leg`, `castor_squeak`, `pipe_knock`, `keys_jangle`, `reed_sigh`... |
| jingles | `level_up`, `quest_complete`, `discovery`, `fail` |
| weather | `thunder` (a close crack, then a roll), `thunder_far` (a low rumble far off) |
| ambient loops (12 s) | `amb_dungeon`, `amb_cave`, `amb_forest`, `amb_night`, `amb_rain`, `amb_rain_roof` (rain heard from under a roof), `amb_wind`, `amb_river`, `amb_tavern`, `amb_fire`, `amb_battle`, `amb_farm`, `amb_forge`, `amb_mine`, `amb_crowd` (a crowd at a match, with cheers) |

Every name in `sfx.LOOPING` (the engines, the alarm and the ambient loops) loops seamlessly. A
sound takes a few milliseconds to make and an ambient loop under half a second, so a game can
make them at start-up rather than ship them:

```python
from procibattle import sfx
step = sfx.make("footstep_gravel", seed=4)        # float32 mono at sfx.RATE
cave = sfx.make("amb_cave", seed=1)               # loop it under the level
```

```sh
python -m procibattle sfx --variants 3 --pitch 0.9
```

### Made-up voices

![Ten voices saying four lines in one invented language: a waveform each, the made-up words
above, word starts marked](docs/voices.png)

`procibattle.voices` gives characters voices without voice actors: they speak an invented
language, the way people mumble in many story games.

**Languages.** `voices.Language(seed, style)` is a small phonology: its consonants and vowels, how
syllables are built, how long words run. The styles are `soft`, `harsh`, `bright`, `round`,
`hiss` and `sing`. Each English word becomes a made-up word that stays the same every time it is
said, so a "come in, come in" repeats. `lang.translate(text)` spells a line, keeping its capitals
and punctuation, and `lang.name(seed)` makes a name that fits.

**Voices.** `voices.voice(kind, seed)` is a speaker of one of ten kinds: `child`, `woman`, `man`,
`elder`, `giant`, `goblin`, `sprite`, `robot`, `ghost`, `beast`. The seed varies it, so two
goblins differ. A voice has a pitch, a vocal tract size (which moves the vowels' formants), a
speed, a range of intonation, roughness, breath, vibrato, a source shape (a throat or a machine)
and some room echo. `voices.voice_for(name)` picks one from a name and keeps it, and
`voices.cast(chain)` voices everyone in a [quest chain](#quest-chains-and-dialogue): a role picks
the kind of voice, and a personality the mood (a gruff smith is angry, a weary one sad).

**Speech.** `voices.speak(text, voice, lang, mood=...)` says a line. Syllables are a buzzing
source through vowel formants, with stops, hisses, hums and liquids between them. The pitch
follows the punctuation: phrases drift down, a question rises at the end, a shout is high and
loud, and the stressed syllable of each word stands out. Moods (`calm`, `happy`, `angry`, `sad`,
`scared`, `sly`) change the pitch, pace, range and edge. The result has:
- `.audio`: float32 mono at `sfx.RATE`;
- `.made`: the line in the made-up language;
- `.words`: each English word with its made-up word and when it starts and ends;
- `.chars_at(t)`: how much of the English text to show `t` seconds in, so typewriter text keeps
  time with the voice;
- `.mouth(fps)`: how open the mouth is each frame, for lip flaps.

**Blips and emotes.** `voices.blips(voice)` gives a few short chirps of a voice to play as text
types out, for games that would rather not speak whole lines. `voices.emote(kind, voice)` makes
a wordless sound: `laugh`, `giggle`, `sigh`, `gasp`, `hmm`, `yes` (mm-hm), `no` (uh-uh), `huh`,
`ow`, `cheer`, `grumble` and `scream`.

**Barks and radio.** Barks are the short lines a unit, a crew or a controller says when something
happens: an order taken, a fight, a job done. `voices.Barks(voice, lang)` speaks one of an event's
lines from `voices.BARKS` (`select`, `move`, `attack`, `done`, `hurt`, `base`, `lost`, `ready`,
`built`, `kill`, `win`, `lose`), never the same one twice running, in a mood that suits it
(`BARK_MOODS`: under fire sounds scared), and keeps what it has made. Give it lines of your own
(`{"cleared": ["{name}, cleared to land."]}`, filled from `say()`'s words) for a pit wall, a harbour
master or a control tower. `radio=True`, or `voices.radio(audio)` on any line, puts it through a
handset: a narrow 450-3000 Hz band, a little crunch, hiss, and a squelch as the key goes down and up.

```python
from procibattle import voices
lang = voices.Language(seed=0)
lang.translate("Well met, traveller!")              # 'Fu wu, veni!'
line = voices.speak("Is that you?", voices.voice("elder", 2), lang, mood="happy")
line.audio, line.seconds, line.chars_at(0.5), line.mouth(30)
voices.emote("laugh", voices.voice("goblin"))
tank = voices.Barks(voices.voice("man", 3), voices.Language(4, style="harsh"), radio=True)
tank.say("move").text, tank.say("hurt").mood       # 'Moving out.', 'scared'
```

```sh
python -m procibattle voices --seeds 0-2             # voices/<style>_<seed>/: lines, blips, emotes, chart
python -m procibattle voices --say "Who goes there?" --kinds ghost,giant --mood scared --style hiss
python -m procibattle voices --say "Cleared to land." --kinds woman --radio   # over a radio
```

## Music

`music.compose(seed)` writes one score in one key and tempo, with a chord progression and an
A A′ B A melody. Its tracks are grouped into three intensity layers:

| layer | tracks |
|---|---|
| calm | pad, plucked arpeggio, soft bass |
| tension | + pulsing bass, strings, hi-hats and toms |
| battle | + brass lead, brass stabs, driving bass, full drums |

The three layers render to **stereo loops of identical length that loop seamlessly**, so a game
can crossfade between them as the fighting heats up. Victory and defeat stingers are in the same
key. The score is also written as a General MIDI file, if you would rather use your own
instruments.

```sh
python -m procibattle music --seeds 0-2 --scale phrygian --key E --tempo 120
```

`music.compose_mood(mood, seed)` writes a looping piece for a place, with harp, lute, flute,
fiddle, drone, bells and hand drums alongside the instruments above. Each mood has two layers,
which render and crossfade the same way:

| mood | metre, tempo | layers |
|---|---|---|
| village | 4/4, 84–100 | calm: harp, drone, bass; busy: + flute tune, strummed lute, hand drum |
| tavern | 3/4, 120–144 | quiet: oom-pa-pa lute, bass, hand drum and shaker; lively: + fiddle tune |
| dungeon | 4/4, 60–72 | calm: drone, distant bells; danger: + low strings, timpani rolls, heartbeat drum |
| exploration | 4/4, 80–96 | calm: pad, harp, flute tune; tension: + strings, pulsing bass, hi-hats |
| stealth | 4/4, 96–112 | hidden: drone, bells, soft bass; wary: + pulsing bass, hats, strings; alert: driving bass, timpani, stabs, drums |
| boss | 4/4, 132–150 | approach: drone, strings, timpani; fight: + pulsing bass, stabs, drums; fury: + driving bass, brass lead, hats |

```python
song = music.compose_mood("tavern", seed=2)
loops = music.render_layers(song)                 # {'quiet': stereo, 'lively': stereo}
```

```sh
python -m procibattle music --mood dungeon --seeds 0-1
```

`music.note(voice, pitch, seconds)` plays one note, for an instrument a character plays (see
[Instruments](#instruments)). `music.VOICES` adds piano, guitar, an overdriven e_guitar,
pluck_bass, organ, clarinet and mallet to the voices above, and `music.DRUMS` lists the drum
hits.

`music.stinger(kind, song)` makes short cues in a song's key and tempo: `victory` and `defeat`, `rise` (a
bar-long swell that lands on the next downbeat), `hit` (one accented chord) and `alert` (a sharp,
clashing chord for being spotted).

### Adaptive music

![A stealth score over 48 seconds: the intensity climbing from hidden to wary, a threat lifting it to alert with a hit, then easing back down, and each stem fading in and out with it](docs/adaptive_music.png)

`procibattle.adaptive` goes further than three fixed mixes. Every track becomes a **stem**, and the
stems fade in and out as the intensity changes.

- `Score(song)` turns the song's layers into an intensity range for each stem. Layer k of n sits at
  intensity k / (n - 1), and each stem fades in and out halfway between layers. A stem plays from the
  first layer it is in to the last, so a score climbs smoothly: the pulsing bass creeps in, the
  strings join, the soft bass gives way to the driving one, and the drums arrive. `gains(intensity)`
  gives every stem's level, and `layer_at(intensity)` the nearest layer.
- `render_stems(score)` renders every stem as a stereo loop of exactly the song's length. The stems
  share one level, so the stems of any layer add up to that layer's mix. `render_stingers(score)`
  renders the stingers in the same key.
- `Conductor(score)` turns a game's events into the intensity and keeps musical time:
  - `set(x)` sets the resting level. `threat(x)` lifts the music, holds it for a few seconds, then
    lets it ease back down. `calm()` ends a fight at once.
  - New targets wait for the next beat (or bar). The intensity rises quickly and falls slowly.
    Climbing into the top layer plays a `hit` on that beat, and `stinger(kind)` queues any cue for
    the next bar line.
  - `step(dt, clock=)` follows the playing loop's position and returns `beat`, `bar`, `loop`,
    `layer` and `stinger` events. `gains()` gives each stem's volume to set.
- `danger(near, attacking, spotted, health, boss)` turns a few game facts into an intensity.
- `render_adaptive(score, curve, seconds)` plays the whole system offline along an intensity curve,
  for a trailer, a preview or a game without its own mixer. `chart()` draws what it did, as above.

```python
from procibattle import adaptive, music
score = adaptive.Score(music.compose_mood("stealth", seed=4))
stems = adaptive.render_stems(score)                  # {track: stereo loop}, one length
band = adaptive.Conductor(score)
band.set(0.1)                                         # sneaking about
band.threat(adaptive.danger(spotted=True))            # seen: up to wary, held, then easing back
for event in band.step(dt, clock=voice.position):     # beats, bars, layer changes, stingers
    ...
volumes = band.gains()                                # {track: 0..1}
```

```sh
python -m procibattle music --mood boss --stems     # stem loops, stingers, score.json, a demo mix and chart
```

## Names

`names.Names(seed, style)` makes invented, pronounceable words in five styles: `hard`, `flowing`,
`clipped`, `grand` and `frost`. From them it builds faction names, map names (matched to the
terrain), places, operations, commanders, callsigns, unit names like "KT-7 Bulwark" and short
mission briefings.

## RPG content

`procibattle.rpg` writes the numbers and words an RPG needs, as plain JSON-ready dicts. It needs
only the standard library. Every item, enemy and NPC names the kit model that goes with it.

- **Items.** Stats for every weapon, shield, helmet, staff, consumable, tool and treasure in the
  items kit, scaled by level. There are five rarities (common to legendary) that add prefix and
  suffix affixes ("Venomous Longsword of the Fox") and raise the value. Legendaries get names
  of their own.
- **Enemies.** Health, damage, armour, attack rate and range, behaviour, resistances and
  weaknesses, XP and a loot table for all 35 creatures, in four tiers by level. Elites are
  named ("Ragash the Old") and tougher.
- **Human foes.** Fifteen more (`FOES`): bandits, cultists and dark knights; outlaws and
  gunslingers; thugs, gunmen and enforcers; gangers, netrunners, street samurai and corporate
  security. Each is played by a characters-kit model, so `enemy()` gives every foe a `model`
  (its asset and variant) to build.
- **Loot.** Weighted tables per creature family, plus chests, barrels and crates.
- **Heroes.** Starting stats and kit for the fantasy character classes, and an XP curve.
- **Quests.** Slay, boss, fetch, deliver, rescue and explore quests, with a title, the giver's
  pitch, objectives, rewards, and lines for accept, decline, progress and complete.
- **NPCs.** Ten roles (innkeeper, blacksmith, guard, priest...) with six personalities. Each NPC
  has greetings, rumours, a shop with prices, and a dialogue tree whose options carry actions
  (`open_shop`, `accept_quest:<id>`).
- **Names.** People in four cultures, plus towns, taverns, dungeons and regions.

```python
from procibattle import rpg
rpg.item("longsword", level=5, rarity="rare", seed=2)   # {"name": "Venomous Longsword of the Fox",
                                                        #  "asset": "items/melee", "stats": {...}, ...}
rpg.enemy("dire_wolf", level=6)          # health, damage, behaviour, xp, loot table...
rpg.loot("chest", level=3, seed=9)       # {"gold": 39, "items": [...]}
village = rpg.village(seed=1, level=2)   # town, tavern, dungeon, NPCs and their quests
npc = village["npcs"][0]
node = npc["tree"]["start"]              # {"text": ..., "options": [{"text", "next", "action"}]}
```

```sh
python -m procibattle rpg --seeds 0-2 --level 4   # village_<seed>.json and tables_level4.json
```

**Alien folk.** `rpg.npc(role, seed, race=..., era=..., people=...)` makes the NPC one of an
intelligent race (`rpg.ALIEN_RACES`: furrian, horror, cybernetic, robotic, humanoid). They get a
name in the race's tongue (robots a unit code), and greetings, gossip, sales talk and goodbyes in
the race's own voice. The visitor's questions change too: a robot trader answers "Query:
inventory." The shop sells the race's own food and medicine (a moss poultice, a pulsing gland, a
nanite shot, repair gel, sun tonic). With an `era`, traders also sell three loot weapons of that
era, from makers with names in the race's tongue. Human merchants, smiths and hunters stock
weapons the same way when you pass an `era`.

```python
rpg.npc("merchant", seed=4, race="robotic", era="scifi", people="Ossari")["tree"]["start"]
# {"text": "Your design is inefficient. Your currency is acceptable.",
#  "options": [{"text": "Query: what is this place?", ...}, ..., {"text": "Query: inventory.", ...}]}
```

### Quest chains and dialogue

![A relic chain: a theft, a cleared road, the hideout where you spare or kill the thieves'
leader, two ways into the lair, the homecoming, and the two endings](docs/story.png)

`procibattle.story` makes storylines and runs them.

**Chains.** `story.chain(seed, level, arc)` builds one of four arcs:

| arc | the story | the choice | endings |
|---|---|---|---|
| `relic` | a relic stolen from the chapel; a witness, a road to clear, the thieves' hideout | spare the thieves' leader (and use the hidden way into the lair) or kill them (and storm it) | 2 |
| `cult` | people vanishing; a witness, the cult's shrine, a captive to bring home | smash the cult's idol, or keep it (and it whispers) | 2 |
| `heir` | a ransom note; the innkeeper, a trail through the wilds, the kidnappers' camp | the heir ran away: bring them home, or let them go | 2 |
| `feud` | two houses near war; hear both sides, look over the burned barns | stand with one house, the other, or unmask who paid to set them at each other | 3 |

A chain has a cast with roles and personalities, the places (a town, a lair, a hideout, the wilds),
a named villain and their minions, a relic, five to seven quests, and an ending for each choice.
Quests only open when the ones before them are done and the story has gone their way. Each cast
member gets a dialogue tree for their part:
- the quests they give: an offer, news while it's under way, and the turn-in (where the choice
  sits in some arcs);
- a witness to win over with a charm check or a bribe;
- a scene of their own in the middle of someone else's quest (a cornered lieutenant, a runaway
  heir);
- small talk, and a greeting that changes once you've met them.

`story.walkthrough(chain, prefer=["spared"])` plays a chain through everyone's talk as a player
would, and the tests use it to check that every ending can be reached.

**Dialogue.** A talk is plain data: nodes with lines and options. Options can have conditions,
effects, skill checks and once-only use. The condition and effect language covers:

| conditions | effects |
|---|---|
| `flag`, `!flag`, `gold>=50`, `has:key`, `has:arrow>=10` | `set:flag`, `unset:flag`, `gold+50`, `gold-20`, `xp+30` |
| `quest:id=active\|ready`, `quest:id!=done`, `step:id>=1` | `give:key`, `give:arrow*20`, `take:key` |
| `seen:node`, `now:node` (this talk), `rep:guild>=5` | `start:id`, `done:id`, `fail:id`, `notify:kill:wolf` |
| `stat:charm>=2`, any number in `vars` (`tips>=3`) | `rep:guild+5`, `var:tips+1`, `event:anything`, `shop`, `end` |

Talks can be written by hand in a small script format. `story.parse` reads it, `story.script`
writes it back, `story.validate` finds broken links and nodes nothing reaches, and
`story.to_dot` draws the tree with Graphviz:

```text
@start
[if seen:start] Back again?
Ilsa: Well met, {player}. | Oh, a traveller.
> [if quest:mill=available] Is something wrong? -> offer
> [once] [do gold+5] Any work going? -> tip
> [if gold>=30] [do gold-30; give:map] Buy the old map (30) -> start
> [check charm 3 fail=cross] Surely he's just late? -> start
> Goodbye. -> END
```

**Running it.** A `State` holds flags, numbers, gold, xp, items, reputation, stats and a
`Journal`. In the journal, quests go locked, available, active, ready (go back to the giver), then
done or failed. `journal.notify("kill", "wolf")` moves the current objective on, and `journal.log()`
gives the lines for a quest panel. `Conversation(talk, state)` is one talk:
- `.speaker` and `.text`;
- `.options`, with the odds of a skill check in its label ("[Charm 65%] ...");
- `.choose(i)` and `.done`.

```python
from procibattle import story
ch = story.chain(seed=3, level=2, arc="relic")
state = story.new_game(ch, gold=50, stats={"charm": 2})
talk = story.Conversation(ch["talks"][ch["quests"][0]["giver"]], state)
talk.text, [o["text"] for o in talk.options]   # "I wondered when you would come.", ["You look worried.", ...]
state.journal.notify("kill", ch["minion"])     # the player fought; the journal keeps count
story.ending(ch, state)                         # {"title", "text"} once the last quest is done
```

```sh
python -m procibattle story --arc relic,feud --seeds 0-2 --level 3
# story/<arc>_<seed>/: chain.json, a .talk script for each of the cast, and chart.png
python -m procibattle story --arc heir --portraits   # and portraits/<name>_<mood>.png
```

**Moods and portraits.** A line can carry a mood: write `Ilsa (worried): ...` or put
`~ angry` on its own line in a node. `Conversation.mood` gives the current line's mood,
falling back to the talk's and then `neutral`. Generated chains set moods as they go:
worried offers, happy thanks, thoughtful news. Each cast member's talk also takes a mood from
their personality: cheerful, gruff, nervous, pompous, weary or mysterious.

`procibattle.portraits` turns a character model into a bust for a dialogue box. The moods
are neutral, happy, angry, sad, surprised, worried, smug and thinking. Each repaints the face
tiles with matching brows, eyes and mouth, in all three styles. Functions:

Children and elders keep their own faces in every mood.

- `portrait(model, atlas, mood, size)`: a framed bust on a backdrop tinted for the mood. It
  frames the face, so hats and helmets don't throw it off.
- `portrait_set(model, atlas, moods)` and `sheet(images)`: several moods at once, and a sheet
  of them.
- `dialogue_box(portrait, name, text, options=[...])`: the whole box, with a name plate,
  wrapped text and numbered choices.
- `story.portraits(chain)`: every cast member in each mood their talk uses.
- `story.save(chain, folder, with_portraits=True)`: also writes them as
  `portraits/<name>_<mood>.png`.

```python
from procibattle import portraits, registry, texgen
folk = texgen.atlas_image(layout="folk", tile=64)
face = portraits.portrait(registry.build("characters/fantasy", "merchant", 2, armed=False), folk, "worried")
box = portraits.dialogue_box(face, "Odrin Vale", "The caravan never reached the pass.",
                             options=["I'll go at first light.", "Not my problem."])
```

![four of a cast in each of the eight moods](docs/dialogue_portraits.png)
![a dialogue box](docs/dialogue_box.png)

### Loot weapons

![loot weapons: every role in every era](docs/gear.png)

`procibattle.gear` rolls weapons the way looter-shooters do, in any era. A roll has a **role**:
pistol, smg, rifle, shotgun, sniper, launcher or melee. It also has an **era**, which decides
what the role is:

| Role | tribal | fantasy | western | modern | cyber | scifi |
|---|---|---|---|---|---|---|
| pistol | short bow | hand crossbow | revolver | pistol | smart pistol | blaster |
| smg | blowgun | repeating crossbow | carbine | SMG | smart SMG | pulse carbine |
| rifle | hunting bow | recurve bow | lever rifle | assault rifle | pulse rifle | plasma rifle |
| shotgun | seed spitter | blunderbuss | scattergun | shotgun | flechette gun | scatter blaster |
| sniper | great bow | arbalest | buffalo rifle | sniper rifle | railgun | beam lance |
| launcher | atlatl | fire staff | powder mortar | rocket launcher | swarm launcher | plasma cannon |
| melee | spear | sword | hatchet | machete | mono-blade | energy blade |

Each weapon comes from one of five invented makers, and each maker has a habit. Halvard hits hard
and fires slow. Quessa is accurate and crits. Brannock has big magazines. Sorrel is always
elemental. Pellin reloads fast. The maker's name takes the era's form: "Halvard Kin", "Halvard
Guild", "Halvard & Sons", "Halvard Arms", "Halvard Dynamics", "Halvard Collective". Pass a
`race` and the names come out in that race's tongue.

A weapon is built from **parts**: barrel (long, snub, heavy, ported, twin), grip, sight (scope,
reflex), magazine (drum, quick, extended) and stock. Melee weapons have a blade, a grip and a
pommel instead. Each part trades one stat for another, and gives the weapon a word for its name:
"Keen Railgun", "Hungry Carbine".

**Rarity** (common, uncommon, rare, epic, legendary, as in `rpg`) sets the weapon's power. The
damage is worked out last, so that damage per second lands on the rarity's budget for the level,
within 5%, whatever the parts did to the rate of fire. Every roll is useful, and the rarities
never overlap: a rare is always stronger than any uncommon of its level. Rarer weapons are more
often **elemental**, with a name to match ("Searing Scatter Blaster", "Ember Atlatl"):

- fire burns for 4 s;
- acid corrodes for 3 s, and the foe takes 20% more damage meanwhile;
- cryo slows the foe by 40%;
- shock arcs to a second foe;
- void lands the hit again for half.

Legendaries get a name of their own, a flavour line and an **effect**. Vampire heals you for each
hit. Split fires every shot as three. Endless makes one shot in three free. Homing shots turn
towards foes. Frenzy speeds you up with each kill. Nova bursts on a kill.

![one gun at each rarity](docs/gear_rarity.png)

```python
from procibattle import gear
w = gear.roll("shotgun", era="western", level=8, rarity="epic", seed=3)
w["name"], w["manufacturer"], w["dps"]   # 'Quick Caustic Scattergun', 'Quessa & Sons', 42.04
w["stats"]        # damage [lo, hi] per pellet, rate, pellets, magazine, reload, spread, accuracy, range,
                  # speed, crit, crit_mult, splash, element {kind, chance, damage, seconds, ...}, effect
gear.card(w)      # the lines a loot card shows
gear.better(w, other)                          # 0.2: a fifth more DPS
gear.drop(level=8, seed=11, era="scifi", luck=1.0)   # a random role, its rarity rolled
gear.stock(level=8, seed=2, era="fantasy", count=3)  # a shop's rack
gear.era_of("megablock")                       # "cyber": eras from kit names, rpg settings and civ eras
```

The dict has `rpg.item()`'s shape (name, category `"weapon"`, rarity, colour, stats, value), so
the same code can show items and weapons. It names its model: `gear/weapon` builds the weapon
from its era's family. That can be a bow, crossbow, blowgun, seed spitter, atlatl, staff, spear
or sword. Otherwise it is a gun with the era's look: iron and brass, wood and blued steel,
polymer, carbon and neon, or white panels with glowing coils. The model shows the weapon's
parts, its maker's colours, a gem of its rarity's colour and a glowing cell of its element. Its
`"viewmodel"` names `fps/gear`, the first-person arms that hold it.

![loot weapons in first person](docs/gear_fps.png)

### Encounters and loot

`procibattle.encounters` fills a level with enemies, loot and things to do. The level can be any
level asset (a dungeon, a walkable building, a castle, a pyramid or tomb, a megablock storey) or
a dungeon map:

1. **The walk.** The level is walked from its entrance (with the nav grid, or over the map's
   cells), so every area gets a depth (metres from the door) and a danger from 0 to 1 that rises
   with it. An area's level is the party's `level` plus up to `spread` more at the far end.
2. **Enemies.** Enemies come from a pool for the level's theme (crypt, tomb, cave, mine, sewer,
   prison, castle, house, western, modern, cyber; `POOLS`), picked to suit each area's level.
   - Group shapes follow the leader's behaviour: packs and swarms come in numbers, archers
     bring melee friends, guardians stand alone.
   - Kinds: `group`, `patrol` (with a route), `ambush` (sprung when the player comes near),
     `guard` (on the level's guard spots) and `boss`. The boss is an elite and its followers,
     in the deepest important room (a tomb's burial chamber, a dungeon's exit room).
   - `density` sets the share of rooms with enemies; `difficulty` (easy, normal, hard, deadly)
     makes the same groups bigger.
   - Every spawn has `rpg.enemy` stats, a position, a facing and its rolled drops.
   - A region's level (`region/*`) is open country: it is parted into squares 32 m across, some
     with a group in them, and the ones by the road in stay quiet. Each of the newer settings has
     a pool of its own (`norse`, `bazaar`, `wasteland`...).
3. **Loot.** Loot goes in the level's loot spots and containers, in caches in quiet dead ends if
   there are too few, and in the boss's hoard. It is rolled with `rpg.loot`, richer the deeper
   it is.
4. **Locks and keys.** A door into the boss's room is locked. Its key is carried by the
   strongest foe the player can reach without going through that door. The best chest is
   locked too, with its key on the boss.
5. **Objectives.** Slay the boss, retrieve a relic from deep inside, rescue a captive (where
   the level has prisoners or cells) and get out.
6. **Hazards.** Traps already in the level come back as `hazards`, with damage and difficulty
   checks for the level.

```python
from procibattle import encounters, registry
m = registry.build("tomb/pyramid", "great", 2)
e = encounters.place(m, level=6, seed=1, difficulty="hard")
boss = e["encounters"][e["boss"]]          # {"kind": "boss", "spawns": [{"enemy", "pos", "yaw", "drops"}], ...}
e["loot"], e["keys"], e["locks"], e["objectives"], e["hazards"], e["totals"]
picture = encounters.image(e, scale=6)     # a top view
```

```sh
python -m procibattle encounters dungeon/dungeon --variant crypt --seed 3 --level 4 --difficulty hard
```

![encounters in a dungeon, a castle's ground floor and an office: danger shades the rooms; enemies red, the boss purple, loot gold, keys cyan, the relic white, a captive green](docs/encounters.png)

## 2D role-playing games

![A town, top-down and isometric; battle sprites; a dungeon floor](docs/jrpg.png)

`procibattle.jrpg` makes worlds for top-down and isometric role-playing games in the classic
style: a party walks a tile map, talks to people, shops, rests at the inn, opens chests and is
jumped by monsters in turn-based battles (`procibattle.battle`). Everything is data first (JSON-ready
dicts and text maps) and the same map draws in either view.

```python
from procibattle import jrpg, battle, rpg
w = jrpg.world(seed=3)              # overworld, 2 towns, 2 dungeons of 2 floors, every exit linked
m = w.maps[w.start_map]
m.walkable(x, y); m.exit_at(x, y); m.npc_at(x, y); m.object_at(x, y)
foes = m.encounter(x, y, rng)       # roll once per step: rpg.enemy dicts, or None
if (e := m.exit_at(x, y)) and e["to"]:
    m, x, y, facing = w.arrive(e)   # through a town gate, a dungeon's stairs...
print(m.ascii())
```

- **Overworld** (`jrpg.overworld`): terrain from `terrain.generate`, the largest piece of land kept,
  towns and dungeon entrances spread across it, dirt roads between them, forests of trees. Each
  walkable tile has an encounter zone: its biome (plains, forest, desert, marsh, snow) and a band
  from 1 to 4 by distance from the start, which sets the foes' tier and level and the chance of a
  fight per step (less on roads, none by the towns).
- **Towns** (`jrpg.town`): two streets of medieval buildings with their doors on the street, a
  square with a well and stalls, a ring of trees and a gate. People come from `rpg.village`, with
  their dialogue, shops and quests: the innkeeper, smith, merchant and priest stand at their doors,
  the others wander. A door is an exit with a `role` (inn, shop, smith, chapel, magic, home) that the
  game turns into a shop, a night's rest or a chat.
- **Dungeons** (`jrpg.dungeon_floor`): a `procibattle.dungeon` layout, each 2 m cell made 2 x 2 tiles,
  with its props, chests (loot table "chest"), stairs up and down between floors, monsters to suit
  the variant (crypts have the undead, caves bats and spiders...) and an elite boss guarding the
  last stairs.
- **Maps** are tiles of `CELL_M` = 0.7 m (a walker is about a tile and a half tall), x east and y
  south. `objects` (buildings, trees, props, chests, stairs, markers) have a `pos` (the model's
  ground origin, in tiles) and a `footprint`; buildings and trees are drawn at a smaller scale than
  people (`jrpg.SCALE`), as the genre does. `Map.to_dict()` / `World.to_dict()` and `from_dict()`
  save and load them.
- **Tiles**: `m.layers(jrpg.tileset(32, view))` gives `tiles`-style layers for the map's terrain,
  drawn in a priority order that makes roads, floors and paths win shared corners, so what you walk
  on is never drawn smaller than it is.
- **Views**: `"topdown"` draws square tiles straight down and sprites from a 40 degree tilt (the
  `oblique` view); `"iso"` draws 2:1 diamonds and sprites from 30 degrees, turned 45 degrees.
  `jrpg.screen(view, x, y, tile, rows)` and `to_tile()` convert between tiles and pixels,
  `Map.drawables(view)` sorts objects and people back to front, and `jrpg.preview(m, view)` draws a
  whole map.
- **Sprites**: `jrpg.walker_sheet(variant, view, tile)` renders a character (chibi by default) or
  a creature walking: rows idle (2 frames) and walk (4), columns s, w, n, e. `object_sheet()` draws
  a building, tree or prop at map scale, and `battler_sheet(model, "foe" or "party")` a battle
  sprite with idle, walk, attack, hit and die, foes facing right and the party left. Shadows are
  short and fall down and to the right.

`procibattle.battle` runs the fights, engine-agnostic and deterministic for a seed:

```python
party = battle.party(["knight", "mage", "cleric"], level=2)    # hero dicts that persist
b = battle.Battle(party, foes, seed=1, items={"health_potion": 3}, can_run=True)
while not b.over:
    who = b.next_actor()                         # turn order by speed, poison ticks here
    if who.side == "foe":
        events = b.act(*b.ai(who))
    else:                                        # your menu: b.options(who), b.targets(who, action)
        events = b.act(who, "firebolt", b.targets(who, "firebolt")[0])
    for e in events: print(battle.describe(e, b))
spoils = b.finish()     # {"xp", "gold", "items", "level_ups"}: heroes keep their hp and mp
battle.rest(party)      # the inn
```

Actions are attack, guard, run, items (`"item:health_potion"`) and skills (`battle.SKILLS`)
learned by class and level (`battle.LEARNS`): bash, cleave, aimed shot, backstab, venom, rage,
firebolt, frost nova, lightning, heal, mend all, cure, shield, ward, smite and revive. Ward wraps an
ally in a bubble of blue force that soaks damage until it breaks or fades (`warded` on the damage
event; `broke` when it shatters), for the game to draw with `procibattle.shields`. Damage follows
attack and defence with a little luck, critical hits, misses, the foes' weaknesses and resistances
from `rpg.enemy` (fire on wolves, holy on the undead), guarding, shields and poison. Each family of
foes has a special move (slime acid, undead drain, golem quake...). Events are dicts (damage, heal,
miss, ko, status, item, flee...) for the game to animate.

```
python -m procibattle jrpg --seeds 3 --views topdown,iso --previews all --sprites
# out: assets/jrpg/world_3/: world.json, a .txt map each, tilesets, previews, walking and battle sprites
```

## 2D platformers

![Levels in the five themes; a tileset; the player's and foes' side-view sprites](docs/platformer.png)

`procibattle.platformer` makes side-scrolling levels and the art to play them with. A level is a
tile grid, 18 tiles high and 150 to 230 long, plus a list of entities. Every level is proven
playable before it's returned: a planner simulates the jumps with the game's own physics and finds
a route from the start to the goal. Levels get harder further along.

```python
from procibattle import platformer as P
lv = P.generate("frost", seed=4)                 # themes: meadow, cavern, castle, frost, desert
print(lv.ascii())
player = P.Body(*lv.start)                       # feet at (x, y) in tiles, y down
# each frame, at 1/60 s:
for event in player.step(1 / 60, lv, move=1, jump=True, platforms=lv.platforms(t)):
    if event[0] == "bump":                       # its head hit a block from below
        got = lv.hit_block(event[1], event[2])   # ("coin" | "heart" | "shield" | "break", (c, r))
foes = [P.Foe(e) for e in lv.find("enemy")]      # step(dt, lv, player); touch(player): "stomp" | "hurt"
```

- **Tiles**: ground (`#`, autotiled by its open sides), ice (`I`, slippery), stone blocks (`X`), bricks
  that break when you hit them from below (`B`), bonus blocks marked with a diamond that give a coin,
  heart or shield and are used up (`$`, then `U`), one-way ledges you jump up through (`=`), ladders
  (`H`), spikes (`^`) and deadly water or lava (`~` and `w`).
- **Pieces**: flats, gaps over pits or water, steps up and down, stairs, pillars, floating
  platforms, rows of blocks, spike strips, a ladder to a ledge, a spring by a high wall, platforms
  that move across a lake or lift you up a cliff, pools with stepping stones, low tunnels (cavern,
  castle) and fights. Cavern and castle levels have a ceiling.
- **Entities**: `start`, `goal`, two `checkpoint`s, `coin`s along the jumps the route uses and above
  blocks, three `gem`s on the hardest-to-reach ledges off the route, `spring`s, moving `platform`s,
  `enemy`s (walker, hopper, flyer, shooter, spiker, each with the creature to draw it) and `decor`.
- **Physics** (`Body`, `PHYS`): run, jump about 3.3 tiles high, and a short hop if you let go
  early. It has coyote time, a jump buffer, ladders, slippery ice, springs, and moving platforms
  that carry you. `Body.step` returns `jump`, `land`, `bump`, `spring`, `hurt` and `dead` events.
- **Planning**: `solve(lv)` builds a graph of the places you can stand and the moves between them:
  walking, climbing, and jumps from a table simulated once with `Body` (standing, running, aimed and
  short jumps, drops, springs). It returns the cheapest route. `Bot` plays a level along that plan
  through the same physics, for tests and attract modes.
- **Art**: `tileset(theme, tile)` paints the theme's tiles, items (coins, gems, hearts, shields,
  flags, springs, platforms) and decorations into one sheet, with animations. `tile_name(lv, c, r)`
  says which tile to draw where. `backdrop(theme, w, h)` gives parallax layers, `render_tiles` and
  `preview` draw a level, and `to_tiled` exports it to Tiled.
- **Sprites**: `player_sheet(variant, tile)` gives a fantasy character's side-view sheet, with
  idle, run, jump, fall, climb, crouch, hit and die (`figure.PLATFORM_CLIPS` adds jump, fall, climb
  and crouch to every character). `enemy_sheet(asset, variant, tile)` gives a creature's sheet.

| Theme | Look | Foes |
|---|---|---|
| `meadow` | grass, blue sky, water | slime, fox, crow, beetle |
| `cavern` | stone under a rock ceiling, crystals and mushrooms | spider, purple slime, bat, scorpion |
| `castle` | grey stone, banners and torches, lava | skeleton, giant rat, giant bat, skeleton archer, goblin |
| `frost` | snow and ice | wolf, blue slime, crow, ice golem |
| `desert` | sand, mesas, cacti | lizard, giant rat, crow, scorpion, goblin archer |

```sh
python -m procibattle platformer --themes meadow,castle --seeds 0,1 --preview --sprites
```

## Scrolling shooters

`procibattle.shooter` is the rules of a scrolling shooter for the `shmup` kit's craft: flying, guns, waves,
bosses, power-ups, bombs, near misses and the score, with nothing drawn. A run crosses four stages (the
sea, a forest, a city and space), each with waves made from the seed and a boss at its end.

```python
from procibattle import shooter
run = shooter.Run(seed=3, ship="striker", level="normal")      # or mode="endless": round again, harder
while run.state in ("play", "clear"):
    if run.state == "clear":
        run.next_stage()
    run.step(1 / 60, move=(across, along), fire=True, bomb=False, focus=False)
    for e in run.pop_events():                                 # ("kill", "drone", x, z, 50), ("boss", "battleship")
        ...
```

- **The field** is flat and 20 by 34 m: `x` across, `z` the way you fly. `run.player`, `run.foes`,
  `run.shots`, `run.orbs` (theirs) and `run.items` have an `x` and a `z` to draw the kit's models at, and
  `run.scroll` says how far the ground has gone by. `nudge=(dx, dz)` moves the ship by metres, for a finger
  or a mouse, up to twice its own speed.
- **Ships** differ in their guns: the interceptor's row, the striker's fan, the gunship's wall and the
  delta's laser, which goes through things. Weapon power goes to 5, and from 3 homing missiles come too.
- **Waves**: clearing all of one drops what it carried. Drones weave, fighters turn away, darts dive at you,
  saucers zigzag, mines drift after you and carriers launch drones; ground guns go by with the land.
- **Bosses** go through phases as they're hurt, each with its own attacks (aimed shots, fans, rings,
  spirals, rain, escorts, the serpent's charge). Their turrets can be shot off, and `BOSS_WEAK` is where
  hits count for more.
- **Score**: gems and near misses raise the multiplier up to 8, and losing a ship halves it.
- `run.save()` is the run as its stage began, and `Run.load()` goes on from there. The same seed and the
  same steps give the same run. `autopilot(run)` plays it, for tests and title screens.

## Golf and minigolf

`procibattle.golf` is a game's rules and physics for both kinds of golf, with nothing drawn: courses made from
a seed, a ball that flies, bounces and rolls, the scoring, and players who plan their own shots.

```python
from procibattle import golf
course = golf.course(seed=3, theme="links", holes=9)      # or golf.mini_course(seed=3, holes=9)
r = golf.Round(course, [golf.Player("You"), golf.Player("Wren", "steady")])
if r.state == "aim":
    r.strike(r.suggest(), power=0.8, aim=r.bearing(), error=0.0)    # or r.strike(**golf.plan(r))
r.step(1 / 60)
for e in r.pop_events():                                  # ("bounce", "fairway", 4.1), ("holed", 3), ("turn", 1)
    ...
```

- **Courses** have 3, 9 or 18 holes, par 36 to the nine, in four settings: `parkland` (woods and ponds),
  `links` (dunes, wind and many bunkers), `desert` (sand waste past the grass, cacti) and `highland` (pines and
  steep ground). Holes bend, and have fairways, bunkers, water, trees and greens with slopes to read.
- **A `Hole`** has its `line`, `pin`, `bunkers`, `waters`, `trees` (kit assets to draw) and `wind`. `height(x, z)`
  is on the very triangles of its grid `H`, so a ball drawn on that mesh sits on it; `lie(x, z)` names the ground;
  `layers()` gives distances to each edge for painting it.
- **The ball** has drag, lift from its spin, wind that drops near the ground, bounces that bite or run by the
  ground and the spin, slopes, leaves and trunks, and a cup it can lip out of. Clubs run from the driver
  (232 m) to the sand wedge (74 m); `carry(club, power)` goes in proportion to the power. `error` turns a shot off
  line and curves it. Rough, sand and waste cost distance.
- **Minigolf** (`MINI`, 13 kinds) has rails, blocks, posts, ramps, humps, a windmill whose sails swat the ball
  back and a block that slides across.
- **`Round`** takes one to four players: the furthest from the pin plays next (at minigolf each plays the hole
  out), water and out of bounds cost a stroke and a drop, and a hole is given up in the end. `preview()` is a
  shot's path, `save()` and `Round.load()` keep a round between shots. `hold` and
  `settle(how, x, z)` follow a round played elsewhere, whose own program says how each shot ended (`fell`).
- **`plan(r)`** picks a shot: it tries clubs and landing places against the real physics, reads greens by putting in
  its head, and waits for the windmill. `think(r)` is the same a few milliseconds at a time. How well it is then
  hit depends on the player: `casual`, `steady` or `sharp`.

The characters kit's `golfer` has the clips to go with it: `golf_address`, `golf_swing` and `golf_putt`, side on to
the ball with both hands on the club. A clip's `contact` is the frame that meets the ball and `ball` is where it lies.

![a golfer's swing](docs/golf_swing.png)

## Fishing

`procibattle.fishing` is a fishing game's rules with nothing drawn: waters made from a seed, fish that live in them
and make up their own minds, a line that can go slack or snap, contests, and a career.

```python
from procibattle import fishing
water = fishing.Water("lake", seed=3)                     # pond, river, lake, ice or sea
trip = fishing.Outing(water, rod="willow", lure="worm", hour=6.5)
trip.cast(power=0.7, aim=0.1)
while trip.state != "caught":
    trip.step(1 / 30, reel=0.0, lean=0.0)                 # or **angler.play(), with angler = fishing.Angler(trip)
    for e in trip.pop_events():                           # ("nibble", fish), ("bite", fish), ("run", fish), ("snap", fish)
        if e[0] == "bite":
            trip.strike()
```

- **A `Water`** has its ground and bed on a grid (`H`, `height`, `depth`), weeds, lilies, snags and deep holes, a
  current if it's a river, three `stands` to fish from (banks, docks, a pier, boats, holes in the ice), and `plants`:
  kit assets to draw on its banks.
- **`SPECIES`** has 14 kinds, drawn by the fishing and coast kits. Each has its size, how deep it keeps, what it stays
  by, the hours it feeds, what it likes, how hard it fights and how wary it is. Every water also has one great fish,
  about at its own hours (`LEGENDS`).
- **Tackle**: four `RODS` with their reach, line and reel, and ten `LURES`. Baits hang still under a float at the depth
  you set; a spinner, a spoon and a diving plug are wound, each at its own speed and depth; a popper is twitched and a
  fly left to drift.
- **An `Outing`** is you at a water. A fish comes to what it likes the look of, at its own depth and hour. Strike while
  it only nibbles and it's gone; strike once it bites and it's on. It runs and rests: wind while it rests, let it take
  line when it pulls, and lean the rod against the way it goes to turn it and tire it. Too much on the line and it
  snaps; too little and the hook slips. A splash on its head frightens it, and rain makes it bolder.
- **`Contest`** is a match for the heaviest three fish, against rivals whose catches come in as the clock runs.
- **`Career`** keeps coins, renown, tackle, the journal of records and what people have asked for. Keep a fish and it's
  sold, or goes to whoever wanted one; put it back and your name grows, which is what opens the other waters.
- **`Angler`** plays it all by itself, for a demonstration or a test.
- **A water to your own plan**: `Water("pond", 3, plan)`, where `plan` has any of `PLAN`'s parts: what lives there and
  how much of it, how deep it is, the weeds, lilies, snags and holes, the places to fish from, and the great fish.
  `problems(kind, plan)` says what's wrong with one.

## A working farm

`procibattle.farmland` is a farming game's rules with nothing drawn: a farm made from a seed, fields worked a square
metre at a time by machines you drive, crops that follow the seasons, a market, and hired hands. The
[farm machinery](#farm-machinery) has the models.

```python
from procibattle import farmland
farm = farmland.Farm(seed=3)
tractor = farm.units[farm.at]                             # what you're driving, with the plough on
tractor.on = True                                         # lower it, and go
farm.step(1 / 30, throttle=1.0, steer=0.2)
farm.hire(tractor, farm.fields[0])                        # or have somebody drive it up and down for you
farm.fetch(farm.find("harrow"))                           # the next tool brought to the tractor, and hitched on
farm.sleep()                                              # on to the morning
print(farm.date(), farm.advice(), farm.pop_events())      # ("worked", field, job), ("full", unit), ("day", hire, milk)...
```

- **`Land`** is the ground (`height(x, z)` takes arrays), a lane, a yard with its buildings, seven fields with hedges
  and gates, trees, and places to unload. `props` are kit assets to draw; `push(x, z, r)` keeps things out of walls.
- **A `Field`** is a grid of cells with their soil, crop, growth, fertiliser and what lies cut on them. `can(job)` is
  where a job is ready to be done, `state()` says it in words, and `version` goes up when anything changes.
- **`CROPS`**: wheat, oilseed rape, maize, sunflowers, sugar beet and grass, each with its own seasons, seed, machine
  and price. Plough and harrow (or cultivate), sow, spread fertiliser while it's young, and cut it before it sheds. Rain
  helps it grow and stops the combine. Grass is mown, dried, baled, and grows again.
- **`MACHINES`**: four tractors, ten things to pull behind them, three trailers and three harvesters, to buy or to hire
  by the day. A tractor steers from its front wheels and a trailer follows on its own; a small one pulls a big tool
  slowly.
- **Hired hands**: `hire()` puts a `Hand` on a unit, who plans the rows still to do with room to turn between them, or a
  `Carter` if there's a trailer on, who empties the harvester as it works and carts the grain or the bales home.
- **The market**: prices drift, and fall when you sell a lot at once; people ask for things and pay well; the store
  waits for a better day. Cows give milk by how much hay they get. `to_dict()` and `from_dict()` keep it all.
- **Several people at once**: `visit("ann")` finds somebody a machine (or they bring a tractor of their own),
  `lead("ann", x, z, yaw, v, steer)` says where they've driven, working as they go, and `leave("ann")` sends them home.
  `changes()` and `change()` keep a copy of the farm somewhere else up to date, a few cells at a time.
- **A farm to your own plan**: `Farm(3, plan)`, where `plan` has any of `PLAN`'s parts: the fields either side of the
  lane (`FIELD`: where, how big, what they cost and what's on them), the machines in the yard, the coins, the season it
  starts in, the crops there are, the weather and how fast the days go. `problems(plan)` says what's wrong with one.


## Submarines and salvage

`procibattle.fathoms` is a submarine game's rules with nothing drawn: a sea made from a seed, from a sunny shelf down to
a trench, with wrecks to strip, animals to photograph, jobs to do and bases to dock at. The
[underwater kits](#underwater-bases) and `walkable/seabase` have the models.

```python
from procibattle import fathoms
sea = fathoms.Sea(seed=3)                              # docked at Tillet Reach, in the smallest boat
sea.undock()
sea.step(1 / 30, throttle=1.0, steer=0.2, rise=-0.5)   # steer: 1 is hard right; rise: -1 is straight down
sea.ping()                                             # sonar: what's about goes on the chart
sea.step(1 / 30, work=True)                            # the arms, on whatever sea.reach() says is in reach
sea.snap()                                             # a photograph of the animal ahead
if sea.berth():                                        # slow, and close to a dock
    sea.dock()
    sea.sell()
for e in sea.pop_events():                             # ("took", find), ("log", n), ("creak", metres)...
    print(sea.advice(), e)
```

- **The sea** is 1,280 metres each way (`ground.at(x, z)` is its floor). `sites` are eleven wrecks with their `finds`,
  `bases` four bases with level ground under them, `vents` hot springs that push a boat up, `wild` what lies about by
  itself, and `shoals` the 22 kinds of animal, whose places (`animals(shoal)`) are a sum of the time and need no stepping.
- **`BOATS`** are four, each with its speed, arms, hold and the depth it was built for. Below that the hull suffers. The
  battery and the air run down, and a dock or the surface puts them right. A boat in trouble comes up by itself and is
  towed home for a fee.
- **Salvage.** Small things go in the hold with the arms, heavy ones need a lift bag and shut ones the cutting torch.
  Every base pays its own prices.
- **Jobs** to carry, photograph, sample, mend, listen and fetch are always within what your hull will bear. Seven
  canisters left by a lost survey boat lead from wreck to wreck, and `advice()` says what's most worth doing next.
- **The big octopus** at the deeper wrecks comes for a light. It lets go of a boat that is dark and still.
- **`Pilot`** takes a boat anywhere by itself, or home to a dock (`Pilot.home(sea, "reach")`).
- **A sea to your own plan**: `Sea(3, plan)`, where `plan` has any of `PLAN`'s parts: the wrecks (`WRECK`: what they
  are, where they lie, what's written in a canister there), where the bases are, the boats and gear you begin with, the
  coins, the hour and the sorts of job there are. `problems(plan)` says what's wrong with one.

## Railways that run

`procibattle.railroad` is a train game's rules with nothing drawn: a ring of line made from a seed, points, signals and
other trains, vehicles that couple, five kinds of duty and a career. The [railway kit](#railways) has the models.

```python
from procibattle import railroad
line = railroad.Line(seed=3, theme="vale")                # vale, shore, canyon or fell
shift = railroad.Shift(line, railroad.duty(line, "local", seed=1), engine="tank")
while not shift.over:
    shift.step(1 / 30, handle=0.6)                        # or **driver.play(), with driver = railroad.Driver(shift)
    for e in shift.pop_events():                          # ("cleared", station), ("doors", open), ("coupled", n, speed)...
        print(shift.task(), e)
print(shift.result())                                     # stars, pay, renown and notes
```

- **A `Line`** is a closed ring with stations and their passing loops, works with a siding, a sorting yard, level
  crossings, bridges and tunnels, over ground that makes way for it (`height(x, z)`). It's made of `Road`s joined by
  `Points`; `walk(pos, far)` follows them the way they're set, and `beside(s, off)` is a place next to the track.
- **Plans.** `Line(seed, theme, plan)` has the parts of `railroad.PLAN` you give it: the stations, works and yard round
  the ring, in what order and called what; whether there's a river, a hill or a gorge; how high the hills are, and the
  speed. `duty(line, kind, **own)` can be told where to start and stop, how many coaches or wagons, which works, and how
  the yard stands and should. `problems(theme, plan)` says what's wrong with a plan.
- **Saving.** `Shift.to_dict()` keeps a duty that's under way, and `Shift(...).restore(d)` goes on with it.
- **`scenery()`** says what to stand along it: stations, works, villages, telegraph poles, plants, beasts and people
  waiting on the platforms, as kit assets with places. The kit's `track` pieces take `bare=True` to go with rails of
  your own.
- **A `Shift`** is a duty being worked. One handle runs from full power to full brake; `reverse()`, `doors()`,
  `throw()` (the points ahead), `uncouple(n)`, `whistle()` and `stoke()` are the rest. Heavy trains take longer to stop,
  wet rails slip, steam wants a fire, wagons couple when they're met gently, and signals keep trains apart.
- **Duties**: `local` and `express` trains to a timetable, `goods` to fetch from one siding and leave in another, `sort`
  to put a yard's wagons in order, and `free`. `sort_plan` finds the least shunting that does it.
- **`Driver`** works any of them by itself, or takes over half way through. **`ENGINES`** are four to buy, and
  **`Career`** keeps coins, renown, engines, their paint and the lines that have opened.

## Mechs at war

`procibattle.mechwar` is a mech game's rules with nothing drawn, and `procibattle.mechfield` the ground it's fought over.
You lead one walker of a small company for hire, and can climb out of it in power armour to go where it can't. The
[mech and armour kits](#mechs-power-armour-combat-mechs-and-titans) have the models.

```python
from procibattle import mechwar
co = mechwar.Company(seed=3)
fight = co.battle(co.offers()[0])                         # a Battle; level="easy", "normal" or "hard"
while not fight.over:
    fight.step(1 / 60, move=(0, 1), look=(yaw, pitch), fire=(True, False, False))   # or **Autopilot(fight).drive(dt)
    for e in fight.pop_events():                          # ("shot", unit, slot), ("part", unit, "left"), ("goal", g)...
        print(e)
print(co.settle(fight))                                   # stars, pay, salvage, mechs taken, what the repairs will cost
```

- **A mech** has a torso, two arms and legs, each with its own plating. An arm takes its weapon with it when it goes,
  and a mech without legs only limps. Legs and torso turn by themselves. Guns make heat, at 100 it shuts down, and
  water, cold country and a flush of coolant bring it back.
- **`step(legs=...)`** is for a mech with a stick for its legs and one for its body, as in virtual reality: all of it
  turns by `legs`, `move` steps aside and walks by them, and `look` turns the torso alone. `mark_next()` marks whoever's
  next in sight.
- **On foot** (`use=True`) you fit through gates a mech doesn't, throw switches and fetch cases. Somebody on foot can
  also board an enemy mech that is shut down or lamed, fight in it and bring it home. If yours is destroyed you're
  thrown clear, and it isn't over until you are.
- **Seven kinds of job** (`KINDS`): a shakedown, a raid, holding a relay against waves, hunting an ace, recovering cases,
  breaching a works behind a force field, and a convoy. Each is a short generator that sets goals and waits for them.
- **`Company`** keeps the money, the bays and the store: `fit` weapons within the tonnage, `tune` cooling and plating,
  `mend`, `buy`, `sell`, `hire` a wing for a job. `to_dict` and `from_dict` save it.
- **`mechfield.Field(theme, kind, seed)`** makes half a kilometre of moor, canyon, fell or ash with bases, walled yards,
  rocks and woods, every place reachable. `ray`, `sees`, `push` and `path` are what a battle asks of it, for bodies of
  any width; `wreck` and `fell` take buildings and trees out of the way.
- **`Autopilot`** plays any of it by itself.

## Turn-based tactics

`procibattle.tactics` is a small tactics game's rules with nothing drawn: a warband of four to six on a grid with real
height, twelve missions in three acts and as many more as you like after them. Nothing is rolled in a fight, so what
`preview` says is what `use` does.

```python
from procibattle import tactics
band = tactics.Warband(seed=3)              # who's with you, what they know and wear, gold, the road ahead
job = band.offers()[0]                      # a mission: kind, theme, level, pay, seed
b = band.battle(job)                        # easy, normal or hard as a second argument
u = b.heroes()[0]
b.reach(u)                                  # {cell: steps} it can walk to; b.path(u, cell) is the way there
b.move(u, cell); b.undo(u)                  # a walk can be taken back until something comes of it
b.targets(u, "strike")                      # where a skill can be used from here
b.preview(u, "strike", cell)                # what it would do to everybody, with why: behind, high, cover, falls...
b.use(u, "strike", cell)
b.end_turn()
while b.foe_step(): ...                     # the other side, one at a time; it plays by the same rules
for e in b.pop_events(): ...                # walk, act, hurt, push, down, fire, ice, burst...: to show, in order
band.settle(b)                              # pay, experience, wounds, and the next stage
```

* **Blows** are worth more from behind (half as much again, and no answer), from the side, and from above. Cover
  halves shots. Skills (`SKILLS`) rest for some rounds after use. There are seven classes (`CLASSES`), each with five
  or six skills to pick among as they grow.
* **The ground takes part**: fire runs through grass, brush and trees and sets oil barrels off; frost makes water into
  ice you can cross; lightning runs through everybody standing in the same water; shoves send people off ledges, into
  rivers and into each other.
* **Missions** (`KINDS`): rout, hold the standard, rescue, seize the seat, wreck the engines, hunt the captain. They
  play out on `THEMES`: meadow, wood, fell, marsh and crypt, made by `Field(theme, kind, seed)` and checked so that
  everybody can get everywhere and back. `Field.parse` reads one from rows of text, for hand-made maps.
* A mission can say more: `"foes"` names who's there, in the order of `field.posts` (a kind, or a dict with its `level`,
  `title` and `boss`), `"waves"` who comes later (`[[3, ["wolf", "wolf"]], ...]`), and `"limit"` how many rounds there
  are. `b.join("wolf", cell)` brings somebody in mid-fight, on either side.
* Two bands can fight each other: `Battle(mission, company(picks, level), field=Field.even(theme, seed),
  rivals=company(others, level, 1))`. `Field.even` makes ground that's as good from either end, `company` a band for
  one battle from `[{"cls": "mage", "skills": ["blink"]}, ...]`, and `b.side` says whose turn it is; each ends its own
  with `b.end_turn()`, and nobody calls `foe_step`.
* `Bot(b).turn()` plays your side. `b.to_dict()` saves a fight in the middle, `band.to_dict()` the band.

## Real-time strategy

`procibattle.warfront` is a futuristic real-time strategy game's rules with nothing drawn: ore and gas, bases, armies
of three peoples that work differently, sight and high ground, and an opponent that plays by the same rules.

```python
from procibattle import warfield, warfront
field = warfield.generate(seed=3, players=2, size=72, theme="rust")     # the same for everybody, every place reachable
w = warfront.World(field, [dict(people="compact"), dict(people="skarn", ai="normal")], seed=3)
base = w.of(0, "command")[0]
w.make(0, base.id, "rigger")                # "" if it's under way, else why not: "Not enough ore"
w.order(0, ids, ["attack", 40, 30])         # move, attack, patrol, hold, stop, follow, kill, gather, mend, trick
w.order(0, ids, ["build", "barracks", 20.5, 18.5], queue=True)          # after what they're at already
w.study(0, armoury.id, "surge")
w.step()                                    # a tenth of a second
for e in w.pop_events(): ...                # shot, burst, dead, built, made, learnt, trick, say...: to show and to hear
```

* **The peoples** (`warkinds`): the Meridian Compact builds by hand, mends its machines and gets most of a building's
  price back; the skarn heal by themselves, run on the mat round their hearts and burrow; the lattice has shields, sows
  buildings that finish themselves, and brings new units out at any beacon that's linked. `UNITS`, `BUILDINGS`,
  `STUDIES` and `TRICKS` hold every number.
* **Battlefields** (`warfield`): 2 to 4 players, 56 to 144 cells across, in `THEMES` rust, glacier, verdant, ash and
  deck. Three heights are joined by ramps; from below you can't see up, and a shot uphill does three quarters.
  `field.text()` and `warfield.parse` turn one into rows of text and back for hand-made maps, and `field.problems()`
  says what's wrong with it. `warfield.Brush(warfield.blank(72), mirror=2)` draws one: `ground`, `road` (with ramps where
  they're needed), `base`, `deposit`, `bar` (pools and rocks) and `lift`, done on every side at once so that it stays fair.
* **Your own numbers**: `warkinds.adjust({"trooper": {"title": "Guard", "hp": 60, "dmg": 8}})` changes units and
  buildings for the battles after it, and `adjust()` puts them back.
* **Opponents** (`warmind.LEVELS`): easy, normal, hard and brutal. Any side can have one, and sides can share a `team`.
* **Missions**: `story=[dict(when=dict(time=60), do=[["spawn", 1, "nipper", 6, 30, 20, ["attack", 12, 12], "wave"]])]`
  with `goals` to show, set off by time, place, losses, buildings, stores or flags.
  `warstory` has nine ready to play, three for each people: `warstory.build("boots", "normal")` gives the world, and
  `warstory.MISSIONS` their names, briefings and hints.
* **Pictures** (`warart`, from the `warfront` kit): `sheet("trooper", team="red")` draws every clip of a unit or a
  building sixteen ways round, seen from the south at 52 degrees, and says where each frame is and which pixel stands
  on the ground. `ground("rust")` gives textures that tile for the three heights, the cliffs and the pools, `mat()`
  what grows round a skarn heart, `icon(kind)` a picture for a button, and `battlefield(field)` a map's card.
  `place(x, y, height)` turns a cell into pixels. `export(folder)` writes the lot as PNG and JSON.
* **Playing together**: the same commands on the same steps give the same battle on every machine, so only commands
  need sending. `w.mark()` is a number to compare; `w.to_dict()` and `warfront.restore(d)` save one in the middle.

![the units of the three peoples](docs/warfront_units.png)
![their buildings](docs/warfront_buildings.png)
![building sites, wrecks, ore and obstacles](docs/warfront_rest.png)
![battlefields](docs/warfront_fields.png)

## Cliffs to climb

`procibattle.crag` makes a cliff to be climbed by hand, out of cubes a sixteenth of a metre across: the rock, ledges to
rest on, a way up it that can be climbed, more holds beside that, and crystals off the way. Nothing in it is drawn, but
the mesh it gives is ready to be. Game Maker's climbing games are played on them.

```python
from procibattle import crag
c = crag.Crag({"seed": 4, "grade": 2, "rock": "sandstone", "tall": 18})   # crag.PLAN has all there is to say
c.solid, c.stuff                            # [x, y, z] cubes, and what each is: a colour of crag.ROCKS
c.mesh()                                    # all of it as one mesh, faces alike made one: pos, nor, rock, idx
c.air(sun=(0.3, 0.8, 0.5))                  # how open each place is to the sky, and to the sun, for the light
c.grip((0.3, 1.7, 0.1))                     # what a hand there could hold, and for how long; or None
c.climb()                                   # how high a chain of holds in reach of each other goes (c.top: all the way)
plan = c.plan()                             # what the seed made of it, to change by hand: holds, ledges, bumps, crystals
crag.problems(plan)                         # what's wrong with one, in words
```

What can be held is worked out from the cubes: a lip two of them deep, or a crack a hand goes into. So a ledge or a
broken corner does as well as a hold, and a hold that's put where the rock buries it doesn't. There are five rocks
(granite, sandstone in beds, limestone, basalt in columns, ice) and five grades, from gentle to fierce.
`crag.greedy(cubes)` is the mesher by itself, for any box of voxels.

## Rooms without end

`procibattle.backrooms` makes places that go on for ever and don't stay as they were: yellow rooms, a wet garage, pipe
tunnels, brick corridors, an empty office, a hotel, and two that have no number, the poolrooms and the playrooms. They're
made a chunk of 19 m at a time round whoever's in there and let go of behind them. Every so many hours by the clock
they're made from the next seed, always so that the chunks still standing can be walked into. Nothing in it is drawn,
but all of it is ready to be. Now and then the yellow rooms open into a hall seven metres high, all pillars, with one
small chair in it. `luck` is how likely each of the hidden `ways` is to be in a chunk: a painted door ("funrooms"), a
tiled opening ("poolrooms") and somebody's front door ("street"). Game Maker's backrooms games are played in them.

```python
from procibattle import backrooms as B
w = B.World("garage", seed=7, clock=lambda: hours, period=3.0)     # clock: hours; after each period it shifts
new, gone = w.walk([(x, z)])                # where everybody is: the chunks that were made, and those let go of
w.ask("exit")                               # puts the way on somewhere, a few chunks off
w.ask("hub")                                # or an arch to somewhere else altogether: what's behind it is yours to say
w.plan(0, 0)                                # a chunk's cells, floors, lamps and spots
b = B.build(w, 0, 0)                        # its meshes, and how light its air is: b["hard"], ["soft"], ["over"], ["light"]
w.solid(x, z), w.push(x, z, 0.24), w.path(a, b), w.clear(ax, az, bx, bz), w.bright(x, z), w.depth(x, z)
a = w.anchor(x, z)                          # the chunks round this stay; w.base(a) is all that needs saving
one = B.lurkers.Lurker(w, "castor", x, z, rng)      # who lives there, and goes by what it hears and sees
one.step(dt, {"x": x, "z": z, "seen": 0.6}, noises=[(x, z, 8.0)])
shade, relief = B.surfaces.pictures(B.level("garage").looks, 512)
```

A level is a class: `backrooms/levels.py` says how to add one with `B.add`.

## Stealth

`procibattle.stealth` is a sneaking game's rules with nothing drawn: one of the walkable venues at night with side
doors and vents added, the people who watch it, what you came for, and an agency that takes things back for their
owners. Ten jobs tell a story and `contract(seed, rank)` makes as many more as you like.

```python
from procibattle import stealth
firm = stealth.Agency(seed=3)               # money, satchel, upgrades, stars
job = firm.offers()[0]                      # where, for whom, what to take, who's about
m = firm.mission(job)                       # builds the place: m.site, m.you, m.guards, m.tasks, m.loot
m.step(1 / 30, move=(0.0, 1.0), gait="sneak", use=False)   # move is in the world (x, z); hold use to do things
m.target()                                  # what the use button would do here, with its label
m.throw("coin", (x, z))                     # or a mouse, a dart, smoke, a jammer, a biscuit
for e in m.pop_events(): ...                # tread, huh, spotted, alarm, picked, task...: to show and to hear
m.retry()                                   # after being caught: back to the last quiet moment
firm.settle(m)                              # pay, stars, and the next job
```

* **Sight** is a cone, quicker and farther in the light and when you walk upright. Walls and shut doors stop it, glass
  and bars don't, and waist-high things hide you while you crouch. `site.fan` gives a cone's outline to draw.
* **Sound** goes round corners and through open doorways; a shut door takes most of it. A coin is a sound you choose.
* **People** (`PEOPLE`): watchmen, captains, clerks working late, and dogs, which go by nose and can be befriended.
  They look, search, tell each other, and wake anybody they find asleep. Nobody's round goes by the way in.
* **The place** can be used: light switches and fuse boxes, lockers to hide in (or to put somebody in), vents, locks to
  pick, cards to lift from a belt, cameras, beams, and the desk that turns them off.
* **By hand**: a job is a dict, and may say which `door` you come in by, the `rounds` guards go (points, or None), which
  rooms' `lamps` are lit, which rooms the `cameras` are in, a task's `room`, and how likely `side_doors` and the `dark`
  are. `problems(job)` says what's wrong with one. `m.to_dict()` and `m.restore(d)` keep a night in the middle.
* `Bot(m).step(dt)` plays it, not very well: `python -m pytest tests/test_stealth.py` has it finish the first jobs.

The `security/prop` asset has what goes with it: a camera, a safe, a locker, a vent, a fuse box, a light switch, a beam
post and a pedestal, with joints for whatever opens or turns.

## Cards, boards and puzzles

![Card faces (with portraits on the court cards), backs and a game card; the tabletop kit; a match-3 board, a solved maze, a nonogram picture and jigsaw pieces](docs/tabletop.png)

Four modules for parlour games:

- **`procibattle.puzzles`**: each puzzle comes with its rules and a way to check it, and is the same
  for the same seed.
  - `sudoku(seed, clues)` always has exactly one solution. It removes givens in pairs and keeps
    going only while the answer stays unique. It also has `check`, `hint` and `solved`.
  - `nonogram(seed, width)` makes a picture that can be solved line by line. It can also take an
    image to trace (`solve_nonogram` is the line solver).
  - `jigsaw(image, cols, rows)` cuts pieces with knobs and holes. Each piece has an RGBA cut-out,
    its place in the picture, and `snap`. `picture()` makes a landscape to cut.
  - `sliding(n)` makes a sliding-tile puzzle, shuffled by legal moves so it can always be solved.
  - `match3` starts with no lines and at least one move. `swap` clears lines, drops and refills in
    cascades, and returns each step for animating. `gem_images` draws eight cut gems.
  - `wordsearch`, `minesweeper` (the first click is safe and empty areas flood open) and `maze` (a
    perfect maze with `solve`; `braid` adds loops).
- **`procibattle.cards`** covers the deck (`Card`, `deck`, `parse`) and drawing:
  - `card_face(rank, suit)` draws pips in the usual places and corner indices. With `figures=True`,
    jacks, queens and kings get rendered portraits of fantasy characters.
  - `card_back(seed)` makes a lattice, rings, stripes or stars pattern with an emblem.
  - `deck_sheet` puts every card on one sheet with an index.
  - There are two suit styles: `classic` and `fable` (suns, moons, leaves and crowns).
  - `game_card(title, text, cost, stats, art)` frames a card for your own card game: kind, rarity, a
    picture, and wrapped rules text.
  - `Klondike` is patience with `draw`, `move`, `undo`, `hint` and `auto`. Its `play()` bot wins
    about half of its deals.
- **`procibattle.boardgames`** has `Draughts` (forced and chained captures, crowning), `Reversi` and
  `FourRow`. They share one interface (`moves`, `play`, `copy`, `winner`, `score`). `best(game,
  depth, blunder=)` is a minimax player with alpha-beta pruning; `blunder` makes it weaker.
- **`procibattle.tablegames`** plays board games from a description, so you can make up your own:
  - `BoardGame(rules)` takes the board (3 to 20 cells each way, with holes), the pieces and how each steps, slides,
    leaps, jumps or promotes, the setup as rows of letters, and what wins: taking everything or the royal piece, or
    reaching the far row or marked cells. Or stones are placed: a line of N, falling stones, or flipping.
  - `RULES` has ten to start from: chess (with castling, en passant, mate and stalemate; pawns always become queens),
    a 5 x 6 small chess, draughts, 10 x 10 draughts with flying kings, breakthrough, king's table, reversi, four and
    five in a row, and noughts and crosses.
  - `think(game, "easy" | "steady" | "sharp", seconds=)` plays any of them. `to_dict` and `from_dict` save a game.
  - `TrackGame(rules)` is roll-and-move: a path of spaces that send tokens on, back or to another space, cost a turn
    or give one, or draw a card; 2 to 4 players, 1 to 4 tokens each. `winding` and `ring` lay out paths.
- **`procibattle.patience`** is patience from a description: `Patience(rules, seed)`. `LAYOUTS` has Klondike (one or
  three at a time), free cells, spider, Yukon, golf and forty thieves. `solve` looks for a way to win a deal, and
  `fair_seed` finds a deal that has one.
- **`procibattle.cardduel`** is a duel with cards you make up: creatures, spells and relics with a cost, five words
  (guard, swift, ward, drain, venom) and effects. `check_card` says what's wrong with one, `card_text` writes its
  rules text, `Duel` keeps the rules and `think` plays.
- **The `tabletop` kit** builds pieces at real size, in metres:
  - Dice from d4 to d20, numbered so opposite faces add up. `meta["faces"]` and `face_up(model,
    matrix)` read a roll, and the `roll` clip tumbles the die.
  - Turned chess pieces in wood, marble or plastic; draughts; go stones; meeples, pawns, cubes,
    discs and cones in eight plastics.
  - Boards for chess, draughts, go (19x19), a roll-and-move track and hexes. `meta["squares"]` gives
    the centre of each square.
  - Hex terrain tiles with trees, hills and peaks on top; cards and decks; coins and poker chips; a
    sand timer; a felt table.
  - `chess_set` and `draughts_set` are complete starting positions.

```python
from procibattle import boardgames as B, cards as K, puzzles as Z, registry, tablegames
p = Z.sudoku(seed=3, clues=28)                   # p.grid, p.solution
m = Z.match3(8, 8, kinds=6, seed=1)
steps = m.swap(*m.moves()[0])                    # cleared, fell and new cells per cascade
face = K.card_face(12, 1, 120, figures=True)     # the queen of hearts
game = K.Klondike(seed=7); game.play()
g = B.Reversi(); g.play(B.best(g, depth=3))
own = {"cols": 5, "rows": 5, "goal": "reach", "setup": ["hhhhh", ".....", ".....", ".....", "HHHHH"],
       "pieces": {"H": {"name": "Hare", "steps": [{"dirs": "forward"}, {"dirs": "knight"}]}}}
t = tablegames.BoardGame(own); t.play(tablegames.think(t, "sharp"))
d20 = registry.build("tabletop/die", "d20", colour="dark")
```

```sh
python -m procibattle cards --styles classic,fable --figures --width 96
python -m procibattle puzzles --seeds 0-9 --clues 26
python -m procibattle kit --kits tabletop --seeds 0 --formats glb
```

## Cutscenes

![From above: an intro (establishing arc, orbit, crane down to the hero), a dialogue (two-shot, then shot and reverse shot) and a race track intro (arc, flyover, the grid), each with its strip of shots, subtitles and cues](docs/cutscene.png)

`procibattle.cutscene` moves a camera for cutscenes and gives a game everything to show each frame.

- **Paths**: `Path(points, closed)` is a centripetal Catmull-Rom curve (no loops or cusps when the
  points are unevenly spaced), walked by distance so `at(u)` moves at an even speed.
- **Shots**: a `Shot` moves the eye and the point it looks at along two paths, with easing
  (`linear`, `in`, `out`, `inout`, `smooth`, `back`), a zoom (`fov`), roll and hand-held `shake`.
  `follow` and `aim` name an actor whose position the game passes in each frame. The shot makers are
  `static`, `orbit`, `dolly`, `crane`, `push_in` (with `vertigo=True` for the dolly zoom), `flyby`,
  `establishing`, `over_shoulder`, `two_shot`, `follow` and `track_flyover`.
- **Timelines**: `Timeline.add(shot, transition)` places shots one after another with a `cut`, a
  `blend` (the two cameras mix) or a `dip` (through black). The timeline also holds `subtitle`s
  (shown long enough to read, with a typewriter reveal), `cue`s (sounds, voice lines, actor actions),
  fades and letterbox bars. A `ground` function keeps the camera above the land.
  - `sample(t, actors)` returns a `Frame`: position, target, up, fov, roll, the letterbox, the fade,
    the subtitle and whether it is done. `Frame.matrix()` is the view matrix.
  - `Playback(timeline).step(dt)` returns the frame and the cues that fired. `skip()` returns the
    cues that had not fired yet, so a game can still apply the ones that matter.
- **Whole cutscenes**: `intro(centre, size, seed, title, hero)` opens a level. `dialogue(a, b, lines,
  names)` cuts between shot and reverse shot over the listener's shoulder, pushes in when someone
  speaks twice, and adds a subtitle and a `voice` cue for every line. `track_intro(track)` flies over a
  `racetrack.Track` and comes down onto the grid.
- **Data**: `to_dict`/`from_dict` round-trip a timeline as JSON. `bake(fps)` gives keyframes (t,
  position, target, fov, roll) for engines that want them. `preview()` draws the paths from above.

```python
from procibattle import cutscene as C
tl = C.Timeline()
tl.add(C.establishing((0, 0, 0), size=80, seed=2))
tl.add(C.orbit((0, 0, 0), radius=20, height=6, sweep=120), "blend", 1.5)
tl.add(C.push_in((8, 1.7, 6), (0, 1.6, 0), vertigo=True), "dip", 0.8)
tl.subtitle(1.0, "Ninefold Hollow")
tl.cue(0.0, "sound", sound="amb_wind")
play = C.Playback(tl)
frame, cues = play.step(1 / 60, actors={"hero": (0, 0, 0)})   # frame.position, frame.target, frame.fov...
```

```sh
python -m procibattle cutscene --kind intro --seeds 0-3 --title "Ninefold Hollow"
python -m procibattle cutscene --kind dialogue --lines "You came back.|I said I would."
python -m procibattle cutscene --kind track --track rally --seeds 5
```

## Factions

![faction cards](docs/factions.png)

`faction.generate(seed)` builds a whole side and needs nothing but the standard library. It picks:

- a name, motto, commanders, homeland and capital
- a team colour and camouflage scheme
- an emblem and flag
- a **doctrine** such as Iron Wall, Lightning War, Precision Fire, Human Wave, Combined Arms or
  Shock Assault. Each doctrine's stat multipliers trade a strength for a weakness.
- favoured and neglected branches, which decide how much of each branch's roster it keeps and what
  those units cost
- named units with stats (hp, armour, speed, damage, reload, range, cost, build time, dps),
  hotkeys and model seeds, plus named buildings
- a UI style, a voice pitch, and a music key, scale and tempo

`faction.export(f, folder)` (numpy) writes all of the faction's assets into one folder:
`faction.json`, the emblem and flag, atlases, a UI kit, a GLB for every unit and building,
portraits, build icons, voice lines, and the music layers and stingers. `faction.card(f)` draws a
summary.

```sh
python -m procibattle faction --seeds 0-3
python -m procibattle faction --seeds 5 --json-only      # just the data, no numpy needed
```

The stats are a balanced starting point to tune in your game, not a finished balance.

## Using it from Python

```python
from procibattle import units, mesh, texgen, pngio, render

tank = units.tank("heavy", seed=3)                  # mesh.Model
tank.parts["turret"].rot = (0.0, 0.6, 0.0)          # traverse the turret (radians)
atlas_png = pngio.encode_png(texgen.atlas_image("desert", "red"))
mesh.export_glb(tank, "tank.glb", texture_png=atlas_png)

arrays = tank.to_arrays()       # raw buffers: positions, normals, uvs (atlas space, v down), colors
img = render.render(units.soldier("rocket", 2, "aim"), texgen.atlas_image(), size=128, azimuth=45)
```

`mesh.py` has the building blocks the generators use: `box`, `hexa`, `extrude`, `loft`,
`cylinder`, `sphere`, `wing` and `panel`, along with transforms and the `Model` hierarchy with
its exporters. Materials are the atlas slot names, and UVs are set for every face automatically,
so a new part is textured as soon as you build it. For architecture there are `flat_poly`,
`wall` and `prism`, which take any (also concave) footprint and tile the texture every `cell`
metres instead of stretching one tile over the whole face, plus `triangulate` and `arc`.

The registry builds any asset from any kit by name:

```python
from procibattle import registry, mesh, texgen, pngio

for asset in registry.assets(tags=["street"]):      # or registry.assets("city")
    print(asset.id, asset.variants)
bus = registry.build("city/car", "bus", seed=4)     # meta: atlas, kit, asset, variant, seed, tags
atlas = texgen.atlas_image(layout=bus.meta["atlas"], style="flat")
mesh.export_glb(bus, "bus.glb", texture_png=pngio.encode_png(atlas))
clips = registry.get("car").clips("bus", 4)         # {"idle": ..., "drive": ...}
```

To add a kit, write `procibattle/kits/<name>.py` with builder functions `(variant, seed)` that
return a `Model`, call `registry.register(kit, name, builder, variants, tags, layout)` for each
asset, and add the module name to `registry.KIT_MODULES`. Pass
`params={"length": registry.Param(2.0, 0.1, 30.0, "doc")}` for keyword arguments the builder
takes, and `clips=` for a function `(variant, seed)` that returns its animation clips.

`shapes.py` has the solids the kitbash parts are made from, all closed and facing outward:

- 2D outlines: `circle`, `ngon`, `rect`, `rounded_rect`, `stadium`, `gear`, `star`, `lobes`,
  `hull2d`, `offset` and `transform2d`.
- `plate(outline, thickness, holes=..., bevel=...)` extrudes an outline (with holes) along z.
- `lathe(profile, sides)` turns a `(radius, y)` profile around y. With `follow=True` it also
  makes hollow shells such as bowls and tubes.
- `sweep(path, profile, closed=...)` runs a profile along a 3D path with mitred joints, for
  pipes, cables, rails and mouldings.
- `bevel_box(sx, sy, sz, bevel)` is a box with chamfered edges.

Wrap building code in `with mesh.uv_density(0.5):` to tile textures every half metre instead of
stretching one tile over each face.

## Development

```sh
python -m unittest discover tests     # or: python -m pytest tests
python -m pytest tests --part 2/6     # the second of six even parts, as the GitHub checks run them
python tools/make_docs.py             # regenerate the images in docs/
python tools/make_docs.py kits        # only the kit images
python tools/make_docs.py towns       # only the suburbs, town, western and medieval images
python tools/make_docs.py wilds       # only the forest, desert and scatter images
python tools/make_docs.py cyber       # only the cyber city images
python tools/make_docs.py recipes     # only the recipe image
python tools/make_docs.py folk        # only the folk atlas, items and characters
python tools/make_docs.py creatures   # only the creature images
python tools/make_docs.py fps         # only the first-person weapon images
python tools/make_docs.py interiors   # only the interior and entrance images
python tools/make_docs.py walkable    # only the walkable building images
python tools/make_docs.py weather     # only the decal and weather images
python tools/make_docs.py nav         # only the walkable-area image
python tools/make_docs.py landscape   # only the landscape, sky and water images
```

`docs/gui.png` is a browser screenshot of `python -m procibattle gui`.

The tests check that:

- every model builds with outward-facing triangles, and the same seed gives the same model
- the GLB and OBJ exporters write valid files, and textures tile seamlessly
- buildings fit their footprints, and LODs keep their parts
- every sound and effect renders
- maps are fair and connected, and the music layers have identical lengths
- every faction's roster builds, and every doctrine trades a strength for a weakness
- glTF keyframes rebuild every clip frame exactly, in both the node and skinned layouts
- sheet anchors sit on the feet, tile edges match, and map layers cover every cell
- every engine format parses, and small bundles contain what each engine needs
- every kit asset builds in its atlas layout with UVs inside its tiles, road tiles connect on the
  sides they claim, sign plates match their designs, buildings fit their footprints, and cars
  have four wheels on the ground
- the town kits stand on the ground, runs chain on their sockets, gates, mills and wheels move,
  and every sign word is drawn at least 7 px tall on a 64 px tile
- the forest and desert kits stand on the ground in every season, trees drop their leaves and
  carry snow in winter, crowns sway gently about their pivots, and scatters keep their spacing,
  their clearances, their paths and keep-outs, and their items inside the patch
- the cyber kit builds in the neon atlas and stands on the ground; floors set tower heights;
  wall sockets sit on their faces and a recipe hangs a sign on one; block lots never overlap;
  hover vehicles bob and rotors spin; glyphs and words stay crisp at 64 px
- every creature builds in the folk atlas and stands on the ground (flyers hover); its clips keep
  the walking feet down, nothing sinks below the ground, and a dying body ends lying on it;
  `size` and `coat` work, and every voice names a real sound
- every first-person weapon has its hand on screen in front of the camera, the forearms meet
  the wrists in every frame, attacks and reloads end at rest, shots kick back, aiming centres the
  sights, and reloads drop the magazine
- interior walls fill their cell and leave their opening clear, furniture stands on the floor
  (wall pieces against it), rooms keep their furniture inside, apart and out of the doorway, and
  have seats, beds, a keeper and a workplace where they should; every entrance has a floor under
  foot and headroom all the way down its flight to the `inside` socket
- every decal fades out before its edges (or runs on into the next tile, for trails), with a
  flat normal map round it; weather overlays tile and loop, presets name real sprites, skies and
  sounds, and particles stay in their box round a moving camera
- walkable grids keep a walker out of walls and off table tops but up stairs, paths go round
  walls without cutting through them, every room's keeper, hearth and workplaces can be reached
  from its door, every entrance leads from its mouth down to its foot, dungeons join start to
  exit and room to room, and steep mountainsides are left out
- landscapes have their style's relief and water share, queries match the vertices, scatter
  spots keep their spacing above the water, meshes face up in the wilds atlas, water tiles and
  loops; sky faces meet at their edges and the sun is where the lighting says
- every RPG item, enemy, hero and NPC names a real kit model, and all 35 creatures have stats;
  rarity adds affixes and value; quest text has no gaps, and dialogue trees only lead to their
  own nodes
- recipes build the same model from the same seed, and a new seed changes both the base and the
  added parts; pieces stand on sockets and drop onto surfaces, scaling keeps joints working,
  added parts ride the base's animations, and recipes in a folder load as the custom kit, in
  the order they build on each other
- the GUI serves its page and three.js, builds GLBs with their clips, renders thumbnails, saves
  and registers recipes, and builds packs

The GLB and glTF files pass the Khronos glTF validator with no errors or warnings. The bundles
were also loaded in Godot 4.3 (sprite frames, tile sets, maps, GLB animations), in raylib 6.2
(skinned animation), in pygame with pytmx, and the C headers compile with `gcc -Wall -Wextra`.

## License

Procibattle is source-available under the [Procibattle License](LICENSE), not an open-source license.

- **Non-commercial use** of the code and of everything it generates is free.
- **Commercial use** is free until your products together have earned US$1,000 (counted over their
  whole lifetime, before costs). After that, any further commercial use needs a commercial license.
- **Andopy and TruVoxel products are royalty-free.** Games, apps and other programs made with
  [Andopy](https://github.com/balrogbob/Andopy) or [TruVoxel](https://github.com/balrogbob/truvoxel) may
  use the generated assets commercially, with no revenue limit and no royalties.
- **Never allowed without a separate license:** selling or sharing the assets as assets (asset packs,
  libraries, templates, exported files), or a wrapper around them. That covers a "game", viewer or
  exporter whose real purpose is to hand out the assets, or a thin Andopy or TruVoxel app made only to
  qualify for the exception. Splitting products or companies to stay under the limit doesn't count either.

The [LICENSE](LICENSE) file is the full text. If you're not sure whether a use is allowed, or you need a
commercial license, get in touch through [GitHub](https://github.com/balrogbob).
