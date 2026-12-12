"""Load procibattle sprite sheets and tilemaps in pygame (no other dependencies).

    import pygame, procibattle_pygame as pp
    tank = pp.Sheet("sprites/iso/tank_medium.json")
    world = pp.TileMap("maps/temperate_iso.json")
    ...
    world.draw(screen, camera=(cx, cy))
    tank.draw(screen, "idle", pp.direction(tank, dx, dy), frame, world.cell_to_screen(x, y, camera))

A sheet's anchor is the pixel where the unit touches the ground; draw() puts
that pixel on the position you give it.
"""

import json
import math
import os

import pygame


def direction(sheet, dx, dy):
    """Column whose facing is closest to the screen-space vector (dx, dy) (y down)."""
    if dx == 0 and dy == 0:
        return 0
    az = math.degrees(math.atan2(-dx, dy)) % 360  # 0 faces down the screen, 90 left, 270 right
    best = min(range(len(sheet.columns)),
               key=lambda i: abs((sheet.columns[i]["azimuth"] - az + 180) % 360 - 180))
    return best


class Sheet:
    def __init__(self, json_path):
        with open(json_path) as f:
            self.info = json.load(f)
        self.image = pygame.image.load(os.path.join(os.path.dirname(json_path), self.info["image"]))
        if pygame.display.get_surface() is not None:
            self.image = self.image.convert_alpha()
        self.cell_w, self.cell_h = self.info["cell"]
        self.anchor = self.info["anchor"]
        self.columns = self.info["columns"]
        self.animations = self.info["animations"]
        self._cache = {}

    def frame(self, animation, column, index):
        a = self.animations[animation]
        index = index % a["frames"] if a["loop"] else min(index, a["frames"] - 1)
        key = (animation, column, index)
        if key not in self._cache:
            rect = pygame.Rect(column * self.cell_w, (a["row"] + index) * self.cell_h, self.cell_w, self.cell_h)
            self._cache[key] = self.image.subsurface(rect)
        return self._cache[key]

    def frame_at(self, animation, column, seconds):
        """The frame to show `seconds` after the animation started."""
        a = self.animations[animation]
        return self.frame(animation, column, int(seconds * (a["fps"] or 1)))

    def draw(self, surface, animation, column, index, pos, flip=False):
        img = self.frame(animation, column, index)
        ax = self.cell_w - self.anchor[0] if flip else self.anchor[0]
        if flip:
            img = pygame.transform.flip(img, True, False)
        surface.blit(img, (round(pos[0] - ax), round(pos[1] - self.anchor[1])))


class TileMap:
    """A procibattle map .json (tile layers + objects), orthogonal or isometric."""

    def __init__(self, json_path, tileset_json=None):
        base = os.path.dirname(json_path)
        with open(json_path) as f:
            self.data = json.load(f)
        ts_path = tileset_json or os.path.join(base, os.path.splitext(self.data["tileset"])[0] + ".json")
        with open(ts_path) as f:
            self.tileset = json.load(f)
        self.image = pygame.image.load(os.path.join(os.path.dirname(ts_path), self.tileset["image"]))
        if pygame.display.get_surface() is not None:
            self.image = self.image.convert_alpha()
        self.tw, self.th = self.data["tile_width"], self.data["tile_height"]
        self.iso = self.data["orientation"] == "isometric"
        self.w, self.h = self.data["width"], self.data["height"]
        cols = self.tileset["columns"]
        self._tiles = {}
        for layer in self.data["layers"]:
            for row in layer["data"]:
                for t in row:
                    if t >= 0 and t not in self._tiles:
                        r, c = divmod(t, cols)
                        self._tiles[t] = self.image.subsurface((c * self.tw, r * self.th, self.tw, self.th))
        self.objects = self.data["objects"]
        self._baked = None

    def cell_to_screen(self, x, y, camera=(0, 0)):
        """Screen pixel of map position (x, y) in cells (fractions allowed)."""
        if self.iso:
            sx = (x - y) * self.tw / 2 + self.h * self.tw / 2
            sy = (x + y) * self.th / 2
        else:
            sx, sy = x * self.tw, y * self.th
        return sx - camera[0], sy - camera[1]

    def screen_to_cell(self, sx, sy, camera=(0, 0)):
        sx, sy = sx + camera[0], sy + camera[1]
        if self.iso:
            a = (sx - self.h * self.tw / 2) / (self.tw / 2)
            b = sy / (self.th / 2)
            return (a + b) / 2, (b - a) / 2
        return sx / self.tw, sy / self.th

    def bake(self):
        """Pre-render every layer into one surface (fast to draw every frame)."""
        if self.iso:
            size = ((self.w + self.h) * self.tw // 2, (self.w + self.h) * self.th // 2 + self.th)
        else:
            size = (self.w * self.tw, self.h * self.th)
        surf = pygame.Surface(size, pygame.SRCALPHA)
        for layer in self.data["layers"]:
            for y, row in enumerate(layer["data"]):
                for x, t in enumerate(row):
                    if t >= 0:
                        px, py = self.cell_to_screen(x, y)
                        surf.blit(self._tiles[t], (px - (self.tw / 2 if self.iso else 0), py))
        self._baked = surf
        return surf

    def draw(self, surface, camera=(0, 0)):
        if self._baked is None:
            self.bake()
        surface.blit(self._baked, (-camera[0], -camera[1]))
