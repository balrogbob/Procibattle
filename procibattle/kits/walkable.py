"""Walkable buildings: whole houses you can go into, built from a plan
(procibattle.plan). Every storey has its rooms, furnished, with doors that
open (each leaf a joint, the "open" clip swings them), windows, stairs up
(straight flights, spiral stairs or ladders) through holes in the floor above
with rails round them, ceilings, and a roof on top; the outside matches the
inside because both come from the same plan.

  medieval   cottage, townhouse, tavern, smithy, chapel, watch_tower
             (atlas "rustic": the medieval kit's walls and roofs, the
             interiors kit's furniture)

Parts are named by storey ("f0_walls", "f1_room3/...", "f1_door_2", "roof"),
so cutaway(model, floor) leaves out everything above a storey (and that
storey's ceiling) for a camera looking down into it. meta holds the plan,
each storey's height, the rooms (kind, world rectangle, their own spots),
the doors (part, rooms, where), the links, and spots for the whole building:
"entrance" (outside the front door), "keeper", "hearth", "seats", "beds",
"work" (each a list of [x, y, z, yaw]).

Build one storey at a time with build(plan, style, floors=[k]): a tall
building's storeys come from the same plan, so they can be made as needed.
"""

import math

from .. import assembly as asm
from .. import plan as P
from ..mesh import Mesh, apply, box, compose, cylinder, flat_poly, rot_y, translate
from ..registry import Param, register
from . import houses as H
from . import interiors as I
from . import items
from . import medieval as M

C = P.C
T = I.THICK
SLAB = 0.12
TURN = {"s": 0.0, "n": math.pi, "e": math.pi / 2, "w": -math.pi / 2}   # local +z toward the side
RISE = {"n": 0.0, "s": math.pi, "e": -math.pi / 2, "w": math.pi / 2}   # local -z toward the side


def _dir(side):
    return P.SIDES[side]


# --------------------------------------------------------------------------- styles and programs

STYLES = {
    "medieval": {
        "layout": "rustic", "inner": "plaster", "ceiling": "beamed", "glass": "window_leaded",
        "outer": [["stone", "timber"], ["timber"]],      # choices for the ground storey, then the ones above
        "floor": {"default": "planks", "smithy": "dirt", "chapel": "ashlar", "kitchen": "cobble",
                  "guardroom": "cobble", "store": "planks"},
        "roofs": M.ROOFS, "gable": M.INFILL,
    },
}

PROGRAMS = {
    "medieval": {
        "cottage": {"size": ((4, 5), (3, 4)), "floors": [("split", [("cottage", 3), ("bedroom", 2)])],
                    "entry": ["cottage"]},
        "townhouse": {"size": ((4, 4), (5, 6)), "link": "straight", "entry": ["shop"], "sign": "key",
                      "floors": [("split", [("shop", 2), ("store", 1)]),
                                 ("split", [("cottage", 2), ("bedroom", 1)]),
                                 ("split", [("bedroom", 1), ("bedroom", 1)])]},
        "tavern": {"size": ((6, 8), (6, 7)), "link": "straight", "entry": ["tavern"], "sign": "tankard",
                   "floors": [("split", [("tavern", 3), ("kitchen", 1)]), ("corridor", [("bedroom", 1)] * 4)]},
        "smithy": {"size": ((4, 5), (3, 4)), "entry": ["smithy"], "sign": "anvil",
                   "floors": [("split", [("smithy", 3), ("store", 1)])]},
        "chapel": {"size": ((4, 5), (6, 7)), "height": 4.5, "entry": ["chapel"], "ground_windows": 0.8,
                   "floors": [("single", [("chapel", 1)])]},
        "watch_tower": {"size": ((4, 4), (4, 4)), "link": "spiral", "roof": "hip", "windows": 0.7,
                        "floors": [("single", [("guardroom", 1)])] * 3 + [("single", [("lookout", 1)])]},
    },
}


# --------------------------------------------------------------------------- pieces

def _prism(m, pts, y0, y1, mat):
    """A flat-topped slab over the polygon pts ((x, z), counter-clockwise or not) from y0 to y1."""
    flat_poly(pts, y1, mat, mesh=m)
    flat_poly(pts, y0, mat, up=False, mesh=m)
    cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    for a, b in zip(pts, pts[1:] + pts[:1]):
        mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        m.poly([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], mat,
               outward=(mx + (mx - cx), (y0 + y1) / 2, mz + (mz - cz)))


def _angle(side):
    dx, dz = _dir(side)
    return math.atan2(dx, dz)


def spiral_mesh(height, entry, exit_, radius=1.9, post=0.16):
    """A spiral stair in a 2 x 2 cell block centred on the origin: its first
    tread reaches out toward the `entry` side, it climbs three quarters of a
    turn, and its last tread (flush with the floor above, `height` up) toward `exit_`."""
    m = Mesh()
    n = max(int(round(height / 0.25)), 8)
    a0, a1 = _angle(entry), _angle(exit_)
    sweep = 1.5 * math.pi
    sgn = 1.0 if abs(((a0 + sweep - a1) + math.pi) % (2 * math.pi) - math.pi) < 1e-6 else -1.0
    step = sweep / (n - 1)
    def wedge(lo, hi, y, r, segs=3):
        arc = [lo + (hi - lo) * t / segs for t in range(segs + 1)]
        pts = ([(math.sin(lo) * post, math.cos(lo) * post)] + [(math.sin(t) * r, math.cos(t) * r) for t in arc]
               + [(math.sin(hi) * post, math.cos(hi) * post)])
        _prism(m, pts, y - 0.07, y, "planks")

    for k in range(n):
        a = a0 + sgn * k * step
        lo, hi = sorted((a - sgn * (step / 2 + 0.02), a + sgn * (step / 2 + 0.02)))
        wedge(lo, hi, height * (k + 1) / n, 2.0 if k in (0, n - 1) else radius)  # the end treads reach the block's edge
    # the quarter left open, at the top: a landing between the way off this
    # stair and the way onto the next one up (stacked in the same block)
    lo, hi = sorted((a0 + sgn * (sweep + step / 2), a0 + sgn * (2 * math.pi - step / 2)))
    wedge(lo, hi, height, 2.0, 4)
    m.merge(cylinder(post, post, height + 1.0, "dark_wood", 8, "y", (0.0, (height + 1.0) / 2, 0.0)))
    rail = []
    for k in range(2, n - 2):  # a handrail round the outside (clear of the ends), posts every third tread
        a = a0 + sgn * k * step
        y = height * (k + 1) / n
        x, z = math.sin(a) * (radius - 0.08), math.cos(a) * (radius - 0.08)
        rail.append((x, y + 0.9, z))
        if k % 3 == 2:
            m.merge(box(0.05, 0.9, 0.05, "oak", center=(x, y + 0.45, z)))
    if len(rail) > 1:
        m.merge(items.tube(rail, 0.03, "dark_wood", 5))
    return m


def _rail(m, a, b, y, mat="oak"):
    """A rail along (x, z) a to b at floor height y: posts, a top and a middle rail."""
    (ax, az), (bx, bz) = a, b
    length = math.hypot(bx - ax, bz - az)
    turn = math.atan2(bx - ax, bz - az)
    for t in (0.0, 0.5, 1.0):
        m.merge(box(0.07, 1.0, 0.07, mat, center=(ax + (bx - ax) * t, y + 0.5, az + (bz - az) * t)))
    for h in (1.0, 0.5):
        m.merge(box(0.06, 0.06, length, "dark_wood").transformed(
            compose(translate((ax + bx) / 2, y + h, (az + bz) / 2), rot_y(turn))))


# --------------------------------------------------------------------------- furnishing

def _f_kitchen(p, w, d, rng):
    p.wall("fireplace:cooking", "w")
    p.group("table", "chair", (0.3, 0.0))
    p.wall("cupboard", "n", 0.0)
    for k in range(2):
        p.wall("barrel", "e", -d / 2 + 0.8 + 1.0 * k, k=k)
    p.wall("sacks", "n", w / 2 - 0.8)


def _f_store(p, w, d, rng):
    for k, (name, side) in enumerate([("barrel", "n"), ("crate", "n"), ("sacks", "e"), ("crate", "w"),
                                      ("barrel", "e"), ("sacks", "w"), ("crate", "e")]):
        p.wall(name, side, rng.uniform(-w / 3, w / 3) if side in "ns" else rng.uniform(-d / 3, d / 3), k=k)


def _f_guardroom(p, w, d, rng):
    p.wall("weapon_rack", "n", 0.0)
    p.group("table", "chair", (0.0, 0.0))
    p.wall("chest", "e", 0.0)
    p.wall("barrel", "w", 0.0)


def _f_lookout(p, w, d, rng):
    p.wall("barrel", "n", 0.0)


FILLS = {"kitchen": _f_kitchen, "store": _f_store, "guardroom": _f_guardroom, "lookout": _f_lookout}


def _local(turn, centre, x, z):
    """World (x, z) into a room's frame (turned `turn` about y, origin at centre)."""
    dx, dz = x - centre[0], z - centre[1]
    c, s = math.cos(turn), math.sin(turn)
    return dx * c - dz * s, dx * s + dz * c


def _world(turn, centre, x, z):
    c, s = math.cos(turn), math.sin(turn)
    return centre[0] + x * c + z * s, centre[1] - x * s + z * c


def _door_side(plan, room, door):
    """(cell in the room, side of it) of a door of the room."""
    c = tuple(door["cell"])
    if door["rooms"][0] == room.id:
        return c, door["side"]
    return plan.neighbour(c, door["side"]), P.OPPOSITE[door["side"]]


def furnish(plan, room, seed, spots):
    """A scene of the room's furniture in its own frame (its main door in the
    local south wall), its turn and centre; adds its spots (world) to `spots`."""
    kind = room.kind
    if kind in P.PASSAGES or (kind not in I.ROOMS and kind not in FILLS):
        return None
    i0, j0, i1, j1 = room.rect
    x0, x1 = plan.x(i0) - C / 2 + T / 2, plan.x(i1 - 1) + C / 2 - T / 2
    z0, z1 = plan.z(j0) - C / 2 + T / 2, plan.z(j1 - 1) + C / 2 - T / 2
    centre = ((x0 + x1) / 2, (z0 + z1) / 2)
    doors = plan.doors_of(room)
    doors.sort(key=lambda d: d["rooms"][1] is not None)  # the way in from outside first
    y = plan.floors[room.floor]["y"]
    if doors:
        cell, side = _door_side(plan, room, doors[0])
        turn = TURN[side]
        ex, _, ez = plan.edge(room.floor, cell, side)
    else:  # reached only by a stair or ladder: the way in is where it lands
        cells = room.cells
        ends = [c for k in plan.links for c in (k.landing if k.floor + 1 == room.floor else
                                                k.approach if k.floor == room.floor else []) if c in cells]
        if not ends:
            return None
        turn = 0.0
        ex, _, ez = plan.centre(room.floor, ends[0])
    w, d = (x1 - x0, z1 - z0) if abs(math.sin(turn)) < 0.5 else (z1 - z0, x1 - x0)
    scene = asm.scene(f"room_{room.floor}_{room.id}", I.LAYOUT)
    rng = I.rng_for("walkable", plan.name, seed, room.floor, room.id)
    if doors:
        dx, _ = _local(turn, centre, ex, ez)
        p = I._Placer(scene, w, d, seed + room.id, (dx, d / 2 - 1.0))
        p.keep_out(dx - 1.0, d / 2 - 1.6, dx + 1.0, d / 2)
    else:
        lx, lz = _local(turn, centre, ex, ez)
        p = I._Placer(scene, w, d, seed + room.id, (lx, lz))
        p.keep_out(lx - 1.0, lz - 1.0, lx + 1.0, lz + 1.0)
    for other in doors[1:]:
        oc, os_ = _door_side(plan, room, other)
        ox, _, oz = plan.edge(room.floor, oc, os_)
        lx, lz = _local(turn, centre, ox - _dir(os_)[0] * 0.8, oz - _dir(os_)[1] * 0.8)
        p.keep_out(lx - 1.0, lz - 1.0, lx + 1.0, lz + 1.0)
    gone = plan.holes(room.floor) | plan.stairs(room.floor)
    for c in room.cells:
        if c in plan.reserved(room.floor):
            corners = [_local(turn, centre, plan.x(c[0]) + sx * C / 2, plan.z(c[1]) + sz * C / 2)
                       for sx in (-1, 1) for sz in (-1, 1)]
            r = (min(q[0] for q in corners), min(q[1] for q in corners), max(q[0] for q in corners),
                 max(q[1] for q in corners))
            p.keep_out(r[0] - 0.1, r[1] - 0.1, r[2] + 0.1, r[3] + 0.1)
            if c in gone:  # no floor (or a flight): kept clear of, like furniture
                p.blocked |= p._cells(r)
    if kind in FILLS:
        FILLS[kind](p, w, d, rng)
    else:
        I._fill(p, kind, w, d, rng, "w")
    own = {}
    for name, val in p.spots.items():
        for s in (val if val and isinstance(val[0], list) else [val] if val else []):
            wx, wz = _world(turn, centre, s[0], s[2])
            got = [round(wx, 3), round(y, 3), round(wz, 3), round(s[3] + turn, 4)]
            own.setdefault(name, []).append(got)
            spots.setdefault(name, []).append(got)
    return scene, turn, centre, own


# --------------------------------------------------------------------------- building

def _edge_matrix(plan, f, cell, side, out_by):
    """The matrix putting a wall piece (x along it, front +z) on a cell's edge,
    its front facing `side` and standing out_by metres past the edge."""
    ex, y, ez = plan.edge(f, cell, side)
    dx, dz = _dir(side)
    return compose(translate(ex + dx * out_by, y, ez + dz * out_by), rot_y(TURN[side]))


def build(plan, style="medieval", seed=0, floors=None, furnished=True, roof=True, name=None, extras=None):
    """A model of the plan (or only some storeys of it) in a STYLES style."""
    st = STYLES[style] if isinstance(style, str) else style
    rng = H.rng_for("walkable", plan.name, seed)
    want = set(range(len(plan.floors))) if floors is None else set(floors)
    top = len(plan.floors) - 1
    out = H.model(name or f"{plan.name}_{seed}", "walkable", st["layout"], style=style if isinstance(style, str)
                  else "custom")
    outer = [rng.pick(st["outer"][min(f, len(st["outer"]) - 1)]) for f in range(len(plan.floors))]
    windows = {(f, tuple(c), s) for f, c, s in plan.windows}
    door_at = {}
    for d in plan.doors:
        door_at[(d["floor"], tuple(d["cell"]), d["side"])] = d
        if d["rooms"][1] is not None:
            door_at[(d["floor"], plan.neighbour(tuple(d["cell"]), d["side"]), P.OPPOSITE[d["side"]])] = d
    spots, rooms_meta, doors_meta = {}, [], []
    x0, z0, x1, z1 = plan.extent
    n_door = 0
    if 0 in want:
        found = Mesh()
        found.merge(box(x1 - x0 + 2 * T + 0.2, 0.3, z1 - z0 + 2 * T + 0.2, "fieldstone",
                        center=(0.0, -0.17, 0.0)))  # just under the floor (no z-fighting)
        out.add("foundation", found)
        asm.box_collider(out, "foundation", (x0 - T, -0.3, z0 - T), (x1 + T, 0.0, z1 + T))
    for f in sorted(want):
        fl = plan.floors[f]
        y, h = fl["y"], fl["height"]
        pre = f"f{f}_"
        holes, stairs = plan.holes(f), plan.stairs(f)
        # floors
        slab = Mesh()
        for r in plan.rooms_on(f):
            mat = I._floor_mat(st["floor"].get(r.kind, st["floor"]["default"]))
            for c in r.cells:
                if c in holes:
                    continue
                cx, cz = plan.x(c[0]), plan.z(c[1])
                flat_poly([(cx - C / 2, cz - C / 2), (cx + C / 2, cz - C / 2), (cx + C / 2, cz + C / 2),
                           (cx - C / 2, cz + C / 2)], y, mat, cell=C, mesh=slab)
                for side in P.SIDES:  # the slab's edge round a hole
                    if plan.neighbour(c, side) in holes:
                        ex, _, ez = plan.edge(f, c, side)
                        dx, dz = _dir(side)
                        a = (ex - dz * C / 2, ez + dx * C / 2)
                        b = (ex + dz * C / 2, ez - dx * C / 2)
                        slab.poly([(a[0], y - SLAB, a[1]), (b[0], y - SLAB, b[1]), (b[0], y, b[1]), (a[0], y, a[1])],
                                  "dark_wood", outward=(ex + dx, y - SLAB / 2, ez + dz))
        out.add(pre + "floor", slab)
        for r in plan.rooms_on(f):
            for c in r.cells:
                if c not in holes:
                    asm.box_collider(out, pre + "floor", (plan.x(c[0]) - C / 2, y - SLAB, plan.z(c[1]) - C / 2),
                                     (plan.x(c[0]) + C / 2, y, plan.z(c[1]) + C / 2))
        # outer walls, with windows and the front door
        walls = Mesh()
        for c, side in plan.outer_edges():
            if plan.room_at(f, c) is None:
                continue
            d = door_at.get((f, c, side))
            opening = "door" if d else "window" if (f, c, side) in windows else "none"
            piece, leaf = I.wall_mesh(outer[f], opening, h, st["glass"])
            mat = _edge_matrix(plan, f, c, side, T)
            walls.merge(piece.transformed(mat))
            if leaf is not None:
                n_door += 1
                part = f"{pre}door_{n_door}"
                out.add(part, leaf, apply(mat, (-I.DOOR_W / 2 + 0.02, 0.0, -0.05)), (0.0, TURN[side], 0.0))
                H.joint(out, part, "y", 0.0, 1.6)  # swings in
                ex, _, ez = plan.edge(f, c, side)
                doors_meta.append({"part": part, "floor": f, "rooms": [d["rooms"][0], None],
                                   "pos": [round(ex, 3), round(y, 3), round(ez, 3)], "side": side})
            ex, _, ez = plan.edge(f, c, side)
            dx, dz = _dir(side)
            lo = (min(ex, ex + dx * T) - abs(dz), y, min(ez, ez + dz * T) - abs(dx))
            hi = (max(ex, ex + dx * T) + abs(dz), y + h, max(ez, ez + dz * T) + abs(dx))
            if opening != "door":
                asm.box_collider(out, pre + "walls", lo, hi)
        wall_face = "dark_wood" if outer[f] == "timber" else I._WALL_FACE[outer[f]]
        for sx in (-1, 1):  # corner posts
            for sz in (-1, 1):
                px = (x1 if sx > 0 else x0) + sx * T / 2
                pz = (z1 if sz > 0 else z0) + sz * T / 2
                walls.merge(box(T, h, T, wall_face, center=(px, y + h / 2, pz)))
        # partitions between rooms, with posts where they meet
        inner_h = h - SLAB
        posts = set()
        for r in plan.rooms_on(f):
            for c in r.cells:
                for side in ("s", "e"):
                    n = plan.neighbour(c, side)
                    other = plan.room_at(f, n)
                    if other is None or other is r:
                        continue
                    d = door_at.get((f, c, side))
                    piece, leaf = I.wall_mesh(st["inner"], "door" if d else "none", inner_h, st["glass"])
                    # its front toward c's room, its middle on the edge
                    ex, _, ez = plan.edge(f, c, side)
                    dx, dz = _dir(side)
                    mat = compose(translate(ex - dx * T / 2, y, ez - dz * T / 2), rot_y(TURN[P.OPPOSITE[side]]))
                    walls.merge(piece.transformed(mat))
                    if leaf is not None:
                        n_door += 1
                        part = f"{pre}door_{n_door}"
                        out.add(part, leaf, apply(mat, (-I.DOOR_W / 2 + 0.02, 0.0, -0.05)),
                                (0.0, TURN[P.OPPOSITE[side]], 0.0))
                        H.joint(out, part, "y", 0.0, -1.6)
                        doors_meta.append({"part": part, "floor": f, "rooms": list(d["rooms"]),
                                           "pos": [round(ex, 3), round(y, 3), round(ez, 3)], "side": side})
                    else:
                        lo = (min(ex - abs(dz), ex - dx * T / 2), y, min(ez - abs(dx), ez - dz * T / 2))
                        hi = (max(ex + abs(dz), ex + dx * T / 2), y + inner_h, max(ez + abs(dx), ez + dz * T / 2))
                        asm.box_collider(out, pre + "walls", lo, hi)
                    for t in (-1, 1):
                        posts.add((round(ex + dz * t * C / 2, 3), round(ez + dx * t * C / 2, 3)))
        for px, pz in posts:
            walls.merge(box(T, inner_h, T, "dark_wood", center=(px, y + inner_h / 2, pz)))
        out.add(pre + "walls", walls)
        # rails round the holes (not across the way off the stairs)
        rails = Mesh()
        open_edges = set()
        for k in plan.links:
            if k.floor == f - 1:
                open_edges |= {c for c in k.landing}
            if k.floor == f:
                open_edges |= {c for c in k.approach}
        floor_cells = plan.floor_cells(f) | stairs
        for c in holes:
            for side in P.SIDES:
                n = plan.neighbour(c, side)
                if n in floor_cells and n not in open_edges and n not in holes:
                    ex, _, ez = plan.edge(f, c, side)
                    dx, dz = _dir(side)
                    ex, ez = ex - dx * 0.05, ez - dz * 0.05
                    _rail(rails, (ex - dz * C / 2, ez + dx * C / 2), (ex + dz * C / 2, ez - dx * C / 2), y)
        if rails.tris:
            out.add(pre + "rails", rails)
        # the ceiling: under the storey above (or the attic)
        ceil = Mesh()
        above = plan.holes(f + 1) if f < top else set()
        under = "plaster" if st["ceiling"] == "plaster" else "planks"
        for c in [c for r in plan.rooms_on(f) for c in r.cells]:
            if c in above:
                continue
            cx, cz = plan.x(c[0]), plan.z(c[1])
            yc = y + h - SLAB
            flat_poly([(cx - C / 2, cz - C / 2), (cx + C / 2, cz - C / 2), (cx + C / 2, cz + C / 2),
                       (cx - C / 2, cz + C / 2)], yc, under, cell=C, up=False, mesh=ceil)
            if st["ceiling"] == "beamed":
                ceil.merge(box(C, 0.2, 0.18, "dark_wood", center=(cx, yc - 0.1, cz)))
        out.add(pre + "ceiling", ceil)
        # the ways up
        for k in plan.links:
            if k.floor != f:
                continue
            if k.kind == "straight":
                mid = ((plan.x(k.cells[0][0]) + plan.x(k.cells[1][0])) / 2,
                       (plan.z(k.cells[0][1]) + plan.z(k.cells[1][1])) / 2)
                asm.place(out, I.stairs("straight", seed, h), (mid[0], y, mid[1]), RISE[k.exit], f"{pre}stairs")
            elif k.kind == "spiral":
                xs = [plan.x(c[0]) for c in k.cells]
                zs = [plan.z(c[1]) for c in k.cells]
                cx, cz = sum(xs) / 4, sum(zs) / 4
                out.add(f"{pre}stairs", spiral_mesh(h, k.entry, k.exit), (cx, y, cz))
            else:
                ex, _, ez = plan.edge(f, k.cells[0], k.exit)
                asm.place(out, I.stairs("ladder", seed, h), (ex, y, ez), RISE[k.exit], f"{pre}ladder")
        # furniture
        for r in plan.rooms_on(f):
            got = furnish(plan, r, seed, spots) if furnished else None
            own = {}
            if got is not None:
                scene, turn, centre, own = got
                if scene.parts:
                    asm.place(out, scene, (centre[0], y, centre[1]), turn, f"{pre}room{r.id}")
            i0, j0, i1, j1 = r.rect
            rooms_meta.append({"id": r.id, "floor": f, "kind": r.kind,
                               "rect": [round(plan.x(i0) - C / 2, 3), round(plan.z(j0) - C / 2, 3),
                                        round(plan.x(i1 - 1) + C / 2, 3), round(plan.z(j1 - 1) + C / 2, 3)],
                               "y": y, "spots": own})
    if roof and top in want:
        rf = Mesh()
        yt = plan.floors[top]["y"] + plan.floors[top]["height"]
        mat = extras.get("roof") if extras and extras.get("roof") else rng.pick(st["roofs"])
        hip = (extras or {}).get("roof_shape") == "hip"
        ridge = "x" if (x1 - x0) >= (z1 - z0) else "z"
        rise = min(x1 - x0, z1 - z0) * 0.45
        M._roof(rf, x0 - T, z0 - T, x1 + T, z1 + T, yt, rise, mat, rng.pick(st["gable"]), ridge=ridge, hip=hip)
        out.add("roof", rf)
    if extras and extras.get("sign") and 0 in want:
        d = next((d for d in plan.doors if d["rooms"][1] is None), None)
        if d and d["side"] == "s":
            ex, _, ez = plan.edge(0, tuple(d["cell"]), "s")
            sign = M.hanging_sign(extras["sign"], ex + 1.0, 2.6, ez + T)
            out.add("sign", sign)
    front = next((d for d in plan.doors if d["rooms"][1] is None), None)
    if front is not None:
        ex, _, ez = plan.edge(0, tuple(front["cell"]), front["side"])
        dx, dz = _dir(front["side"])
        spots["entrance"] = [[round(ex + dx * 1.5, 3), 0.0, round(ez + dz * 1.5, 3),
                              round(math.atan2(-dx, -dz), 4)]]
    out.meta.update(plan=plan.to_dict(), spots=spots, rooms=rooms_meta, doors=doors_meta,
                    floors=[{"index": f, "y": fl["y"], "height": fl["height"], "prefix": f"f{f}_"}
                            for f, fl in enumerate(plan.floors)],
                    links=[dict(k.to_dict(), bottom=[list(plan.centre(k.floor, c)) for c in k.approach],
                                top=[list(plan.centre(k.floor + 1, c)) for c in k.landing]) for k in plan.links],
                    built=sorted(want))
    _to_layout(out, st["layout"])
    return out


def _to_layout(model, layout_name):
    """Swap, in place, any material the layout lacks for its closest stand-in."""
    meshes = {id(p.mesh): p.mesh for p in model.parts.values()}
    mats = {t[6] for m in meshes.values() for t in m.tris}
    mapping = asm.material_map(mats, layout_name)
    for m in meshes.values():
        if any(mapping[t[6]] != t[6] for t in m.tris):
            m.tris = [t[:6] + (mapping[t[6]],) for t in m.tris]


def cutaway(model, floor):
    """A copy of a walkable building without the storeys above `floor`, the roof
    or that storey's ceiling: for looking down into it."""
    from ..views import without_parts
    drop = ["roof", f"f{floor}_ceiling"]
    for fl in model.meta.get("floors", []):
        if fl["index"] > floor:
            drop += [n for n in model.parts if n.startswith(fl["prefix"])]
    return without_parts(model, [n for n in drop if n in model.parts])


# --------------------------------------------------------------------------- assets

def plan_for(style, variant, seed=0, floors=0, cols=0, rows=0):
    """The plan a walkable building of this style and variant is built from."""
    return P.generate(PROGRAMS[style][variant], seed, f"{style}_{variant}", cols, rows, floors)


def medieval(variant="cottage", seed=0, floors=0, furnished=True, cutaway_floor=-1):
    """A walkable medieval building (see the module docstring), front door toward +z."""
    prog = PROGRAMS["medieval"][variant]
    p = plan_for("medieval", variant, seed, floors)
    m = build(p, "medieval", seed, furnished=furnished, name=f"walkable_medieval_{variant}_{seed}",
              extras={"sign": prog.get("sign"), "roof_shape": prog.get("roof"),
                      "roof": "slate" if variant in ("watch_tower", "chapel") else None})
    m.meta["variant"] = variant
    return cutaway(m, cutaway_floor) if cutaway_floor >= 0 else m


def _clips(variant, seed, **params):
    from .dungeon import _joint_frames
    return _joint_frames(medieval(variant, seed, **params))


register("walkable", "medieval", medieval, list(PROGRAMS["medieval"]), ("walkable", "building", "medieval", "interior"),
         "rustic", clips=_clips,
         params={"floors": Param(0, 0, 6, "storeys (0: the building's own)"),
                 "furnished": Param(True, doc="put the furniture in"),
                 "cutaway_floor": Param(-1, -1, 6, "leave out what is above this storey (-1: the whole building)")})
