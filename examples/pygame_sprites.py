"""Drive generated sprite sheets around in pygame.

    python -m procibattle sprites --kinds tank,soldier --variants medium,rifle
    python examples/pygame_sprites.py

Click to send the units somewhere; they turn to face where they are heading.
"""

import json
import math
import os
import sys

import pygame

HERE = os.path.dirname(os.path.abspath(__file__))
SPRITES = os.path.join(HERE, "..", "assets", "sprites")


class SpriteSheet:
    """Cells of a sheet written by `python -m procibattle sprites`: rows are
    frames/poses (named in the .json), columns are directions."""

    def __init__(self, name):
        with open(os.path.join(SPRITES, name + ".json")) as f:
            self.info = json.load(f)
        image = pygame.image.load(os.path.join(SPRITES, name + ".png")).convert_alpha()
        w, h = self.info["cell"]
        self.directions = self.info["directions"]
        self.rows = {row: [image.subsurface((d * w, r * h, w, h)) for d in range(self.directions)]
                     for r, row in enumerate(self.info["rows"])}

    def frame(self, row, heading_degrees):
        """heading in screen terms: 0 = moving down the screen, 90 = left, 180 = up, 270 = right."""
        d = round(heading_degrees / (360.0 / self.directions)) % self.directions
        return self.rows[row][d]


class Unit:
    def __init__(self, sheet, x, y, speed, walk_rows=None):
        self.sheet, self.x, self.y, self.speed = sheet, x, y, speed
        self.tx, self.ty = x, y
        self.heading = 0.0
        self.walk_rows = walk_rows or ["idle"]
        self.t = 0.0

    def update(self, dt):
        dx, dy = self.tx - self.x, self.ty - self.y
        dist = math.hypot(dx, dy)
        self.moving = dist > 2
        if self.moving:
            step = min(dist, self.speed * dt)
            self.x += dx / dist * step
            self.y += dy / dist * step
            # screen-down is 0 and angles grow towards screen-left
            self.heading = math.degrees(math.atan2(-dx, dy)) % 360
            self.t += dt

    def draw(self, screen):
        row = self.walk_rows[int(self.t * 8) % len(self.walk_rows)] if self.moving else "idle"
        img = self.sheet.frame(row, self.heading)
        screen.blit(img, img.get_rect(center=(self.x, self.y)))


def main():
    pygame.init()
    screen = pygame.display.set_mode((960, 640))
    pygame.display.set_caption("procibattle sprites")
    try:
        tank = SpriteSheet("tank_medium_0")
        trooper = SpriteSheet("soldier_rifle_0")
    except FileNotFoundError:
        sys.exit("make the sprites first: python -m procibattle sprites --kinds tank,soldier --variants medium,rifle")
    walk = [r for r in trooper.info["rows"] if r.startswith("walk")]
    units = [Unit(tank, 300, 300, 90)] + [Unit(trooper, 420 + i * 30, 360, 45, walk) for i in range(4)]
    grass = None
    grass_path = os.path.join(SPRITES, "..", "textures", "world", "grass.png")
    if os.path.exists(grass_path):
        grass = pygame.image.load(grass_path).convert()
    clock = pygame.time.Clock()
    frames = int(os.environ.get("FRAMES", "0"))  # for headless smoke tests
    while True:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.MOUSEBUTTONDOWN:
                for i, u in enumerate(units):
                    u.tx, u.ty = event.pos[0] + (i % 3) * 36, event.pos[1] + (i // 3) * 36
        if grass:
            for gx in range(0, 960, grass.get_width()):
                for gy in range(0, 640, grass.get_height()):
                    screen.blit(grass, (gx, gy))
        else:
            screen.fill((70, 100, 50))
        for u in sorted(units, key=lambda u: u.y):
            u.update(dt)
            u.draw(screen)
        pygame.display.flip()
        if frames:
            frames -= 1
            if frames == 0:
                pygame.image.save(screen, os.environ.get("SCREENSHOT", "screenshot.png"))
                return


if __name__ == "__main__":
    main()
