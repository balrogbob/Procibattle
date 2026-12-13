"""The asset registry: every generator, grouped into kits.

A kit is a themed set of assets ("rts", "roads", "city", ...). An asset is
one generator with named variants, for example ("roads", "sign") with
variants stop, yield, speed... Each builds a mesh.Model for (variant, seed);
the command line, the sprite renderer and every engine exporter work from
this list, so a new generator only has to register itself.

    from procibattle import registry
    registry.kits()                              # ['city', 'roads', 'rts']
    registry.assets(kit="roads")                 # [Asset(...), ...]
    m = registry.build("roads/sign", "stop", seed=2)
    for a in registry.assets(tags=["vehicle"]): ...

Standard library only.
"""

import importlib

KIT_MODULES = ["rts", "roads", "city"]  # procibattle.kits.<name>; each registers its assets on import

_ASSETS = {}
_LOADED = False


class Asset:
    """One generator. builder(variant, seed, **kwargs) -> Model.
    clips(variant, seed) -> anim clips dict (default: a single "idle" frame)."""

    def __init__(self, kit, name, builder, variants, tags=(), layout="rts", clips=None, doc="", footprint=None):
        self.kit, self.name, self.builder = kit, name, builder
        self.variants = list(variants)
        self.tags = set(tags)
        self.layout = layout
        self._clips = clips
        self.doc = doc
        self.footprint = footprint

    @property
    def id(self):
        return f"{self.kit}/{self.name}"

    def __repr__(self):
        return f"Asset({self.id!r}, {len(self.variants)} variants)"

    def build(self, variant=None, seed=0, **kwargs):
        variant = variant or self.variants[0]
        if variant not in self.variants:
            raise ValueError(f"unknown variant {variant!r} of {self.id}: use one of {self.variants}")
        model = self.builder(variant, seed, **kwargs)
        model.meta.setdefault("atlas", self.layout)
        model.meta.setdefault("kit", self.kit)
        model.meta.setdefault("asset", self.name)
        model.meta.setdefault("variant", variant)
        model.meta.setdefault("seed", seed)
        if self.tags:
            model.meta.setdefault("tags", sorted(self.tags))
        return model

    def clips(self, variant=None, seed=0):
        if self._clips is not None:
            clips = self._clips(variant or self.variants[0], seed)
            for c in clips.values():
                for m in c["models"]:
                    m.meta.setdefault("atlas", self.layout)
            return clips
        return {"idle": {"models": [self.build(variant, seed)], "fps": 1, "loop": True, "rigid": True}}


def register(kit, name, builder, variants, tags=(), layout="rts", clips=None, doc="", footprint=None):
    asset = Asset(kit, name, builder, variants, tags, layout, clips, doc, footprint)
    _ASSETS[asset.id] = asset
    return asset


def _load():
    global _LOADED
    if not _LOADED:
        _LOADED = True
        for k in KIT_MODULES:
            importlib.import_module(f"procibattle.kits.{k}")


def kits():
    _load()
    return sorted({a.kit for a in _ASSETS.values()})


def assets(kit=None, tags=None, names=None):
    """Registered assets, optionally only those of `kit` (a name or a list), with
    any of `tags`, or named in `names`."""
    _load()
    kit_set = None if kit is None else ({kit} if isinstance(kit, str) else set(kit))
    out = []
    for a in _ASSETS.values():
        if kit_set is not None and a.kit not in kit_set:
            continue
        if tags and not (a.tags & set(tags)):
            continue
        if names and a.name not in names and a.id not in names:
            continue
        out.append(a)
    return sorted(out, key=lambda a: (a.kit, a.name))


def get(asset_id):
    """An asset by "kit/name", or by bare name when only one kit has it."""
    _load()
    if asset_id in _ASSETS:
        return _ASSETS[asset_id]
    matches = [a for a in _ASSETS.values() if a.name == asset_id]
    if len(matches) == 1:
        return matches[0]
    if matches:
        raise ValueError(f"{asset_id!r} is in several kits: use one of {[a.id for a in matches]}")
    raise ValueError(f"unknown asset {asset_id!r}")


def build(asset_id, variant=None, seed=0, **kwargs):
    return get(asset_id).build(variant, seed, **kwargs)
