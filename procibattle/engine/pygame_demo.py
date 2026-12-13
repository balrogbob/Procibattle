"""pygame demo for a procibattle bundle (python -m procibattle export --target pygame).

    python pygame_demo.py                # isometric map with units; click to move the tank
    python pygame_demo.py --view topdown
    python pygame_demo.py --view side    # side-scroller: arrows run, up jumps, down crouches
    python pygame_demo.py --gallery      # every sheet in the bundle; left/right turn, space next animation

Bundles without the rts kit (no map or tank) open the gallery.

Run it from inside the bundle folder.
"""

import argparse
import math
import os
import sys

import pygame

import procibattle_pygame as pp

HERE = os.path.dirname(os.path.abspath(__file__))


def first(pattern_dir, prefix):
    for name in sorted(os.listdir(pattern_dir)):
        if name.startswith(prefix) and name.endswith(".json") and "_hull" not in name and "_turret" not in name:
            return os.path.join(pattern_dir, name)
    return None


def run_map(view, frames, shot):
    screen = pygame.display.set_mode((1024, 640))
    maps = os.path.join(HERE, "maps")
    world = pp.TileMap(first(maps, f"temperate_{view}") or first(maps, ""))
    sprites = os.path.join(HERE, "sprites", view)
    tank = pp.Sheet(os.path.join(sprites, "tank_medium.json"))
    soldier = pp.Sheet(os.path.join(sprites, "soldier_rifle.json"))
    trees = {}
    start = world.objects[0]
    pos = [start["x"] + 2.0, start["y"] + 2.0]
    goal = list(pos)
    cam = list(world.cell_to_screen(*pos))
    cam = [cam[0] - 512, cam[1] - 320]
    clock = pygame.time.Clock()
    t, heading = 0.0, 0
    for i in range(frames or 10 ** 9):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            if e.type == pygame.MOUSEBUTTONDOWN:
                goal = list(world.screen_to_cell(e.pos[0], e.pos[1], cam))
        dt = clock.tick(60) / 1000 if not frames else 1 / 30
        t += dt
        dx, dy = goal[0] - pos[0], goal[1] - pos[1]
        dist = math.hypot(dx, dy)
        if dist > 0.05:
            step = min(dist, 2.0 * dt)
            pos[0] += dx / dist * step
            pos[1] += dy / dist * step
            a = world.cell_to_screen(*pos)
            b = world.cell_to_screen(pos[0] + dx, pos[1] + dy)
            heading = pp.direction(tank, b[0] - a[0], b[1] - a[1])
        screen.fill((20, 22, 26))
        world.draw(screen, cam)
        drawn = []
        for o in world.objects:
            if o["type"] == "prop" and o["prop"] in ("pine", "oak", "palm", "bush", "rock", "boulders"):
                path = os.path.join(sprites, f"prop_{o['prop']}.json")
                if os.path.exists(path):
                    trees.setdefault(o["prop"], pp.Sheet(path))
                    drawn.append((o["y"] + o["x"], trees[o["prop"]], "idle", 0, 0, (o["x"], o["y"])))
        drawn.append((pos[0] + pos[1], tank, "idle", heading, 0, tuple(pos)))
        for k in range(3):
            sx, sy = start["x"] + 0.6 * k, start["y"] + 3.2
            drawn.append((sx + sy, soldier, "walk", 6, int(t * 10) + k * 3, (sx, sy)))
        for _, sheet, anim_name, col, f, cell in sorted(drawn, key=lambda d: d[0]):  # back to front
            sheet.draw(screen, anim_name, col, f, world.cell_to_screen(cell[0], cell[1], cam))
        pygame.display.flip()
    if shot:
        pygame.image.save(screen, shot)


def run_side(frames, shot):
    screen = pygame.display.set_mode((960, 400))
    sprites = os.path.join(HERE, "sprites", "side")
    soldier = pp.Sheet(os.path.join(sprites, "soldier_rifle.json"))
    tank = pp.Sheet(os.path.join(sprites, "tank_medium.json"))
    ground = 330
    x, vy, y, facing, t, state_t = 300.0, 0.0, 0.0, 0, 0.0, 0.0
    clock = pygame.time.Clock()
    for i in range(frames or 10 ** 9):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
        keys = pygame.key.get_pressed()
        dt = clock.tick(60) / 1000 if not frames else 1 / 30
        t += dt
        move = (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]) if not frames else 1
        if move:
            facing = 0 if move > 0 else 1  # columns: 0 = facing right ("e"), 1 = left ("w")
            x += move * 220 * dt
        if keys[pygame.K_UP] and y == 0:
            vy, state_t = 520.0, 0.0
        vy -= 1400 * dt
        y = max(0.0, y + vy * dt)
        state_t += dt
        if y > 0:
            anim_name, f = "jump", int(state_t * 10)
        elif keys[pygame.K_DOWN]:
            anim_name, f = "crouch", 0
        elif move:
            anim_name, f = "run", int(t * 14)
        else:
            anim_name, f = "idle", 0
        screen.fill((150, 186, 214))
        pygame.draw.rect(screen, (84, 110, 60), (0, ground, 960, 70))
        tank.draw(screen, "idle", 1, 0, (760, ground))
        soldier.draw(screen, anim_name, facing, f, (x % 960, ground - y))
        pygame.display.flip()
    if shot:
        pygame.image.save(screen, shot)


def run_gallery(view, frames, shot):
    """Every sprite sheet of a view (kit sub-folders included) in a grid."""
    screen = pygame.display.set_mode((1024, 640))
    root = os.path.join(HERE, "sprites", view)
    paths = sorted(os.path.join(d, n) for d, _, names in os.walk(root) for n in names
                   if n.endswith(".json") and "_hull" not in n and "_turret" not in n)
    sheets = [pp.Sheet(p) for p in paths]
    scroll, column, pick, t = 0, 0, 0, 0.0
    clock = pygame.time.Clock()
    for i in range(frames or 10 ** 9):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            if e.type == pygame.KEYDOWN:
                column += {pygame.K_RIGHT: 1, pygame.K_LEFT: -1}.get(e.key, 0)
                pick += e.key == pygame.K_SPACE
                scroll += {pygame.K_DOWN: 200, pygame.K_UP: -200}.get(e.key, 0)
            if e.type == pygame.MOUSEWHEEL:
                scroll -= e.y * 60
        t += clock.tick(60) / 1000 if not frames else 1 / 30
        screen.fill((40, 44, 52))
        x, y, row_h = 0, -scroll, 0
        for sheet in sheets:
            if x + sheet.cell_w > 1024 and x:
                x, y, row_h = 0, y + row_h, 0
            names = list(sheet.animations)
            anim_name = names[pick % len(names)]
            sheet.draw(screen, anim_name, column % len(sheet.columns),
                       int(t * (sheet.animations[anim_name]["fps"] or 1)), (x + sheet.anchor[0], y + sheet.anchor[1]))
            x += sheet.cell_w
            row_h = max(row_h, sheet.cell_h)
        pygame.display.flip()
    if shot:
        pygame.image.save(screen, shot)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--view", default="iso", choices=["iso", "topdown", "side"])
    p.add_argument("--gallery", action="store_true", help="show every sheet instead of the map demo")
    p.add_argument("--frames", type=int, default=0, help="run this many frames then quit (for testing)")
    p.add_argument("--screenshot", help="save the last frame here")
    args = p.parse_args()
    pygame.init()
    pygame.display.set_caption("procibattle")
    sprites = os.path.join(HERE, "sprites", args.view)
    if args.gallery or not os.path.exists(os.path.join(sprites, "tank_medium.json")) or (
            args.view != "side" and not os.path.isdir(os.path.join(HERE, "maps"))):
        run_gallery(args.view, args.frames, args.screenshot)
    elif args.view == "side":
        run_side(args.frames, args.screenshot)
    else:
        run_map(args.view, args.frames, args.screenshot)
    pygame.quit()


if __name__ == "__main__":
    sys.exit(main())
