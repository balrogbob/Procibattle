"""Procedural RTS asset generator: low-poly unit meshes and procedural textures.

    from procibattle import units, mesh, texgen, render, pngio

    tank = units.tank("heavy", seed=3)              # a mesh.Model (needs only the stdlib)
    mesh.export_glb(tank, "tank.glb", texture_png=pngio.encode_png(texgen.atlas_image("desert", "red")))
    grass = texgen.world_texture("grass", 256)      # numpy uint8 RGB, tiles seamlessly

`units`, `mesh` and `atlas` need only the standard library; `texgen`,
`render` and `pngio` need numpy.
"""

__version__ = "0.1.0"
