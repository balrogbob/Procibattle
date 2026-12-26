"""Splits the tests into parts that run side by side, as the GitHub checks do:

    python -m pytest tests --part 2/6

Every test class is in exactly one part, whatever SECONDS says: that only keeps the parts about as long as each other.
"""
import pytest

# The classes that take longest on GitHub (seconds, roughly; the others are taken as USUAL).
SECONDS = {"test_school.py::BuildTest": 173, "test_orbital.py::BuildTest": 91, "test_sports.py::FieldTest": 91,
           "test_mall.py::BuildTest": 86, "test_platformer.py::BotTest": 82, "test_sprites2d.py::SheetTests": 80,
           "test_orbital.py::PlanTest": 76, "test_platformer.py::LevelTest": 63, "test_region.py::SettingsTest": 56,
           "test_emergency.py::BuildTest": 54, "test_castle.py::CastleTest": 48,
           "test_characters.py::CharacterKitTests": 44, "test_region.py::FootprintTest": 43, "test_ship.py::BuildTest":
           41, "test_megablock.py::BuildTest": 40, "test_engine.py::BundleTests": 40, "test_cave.py::EveryAssetTests":
           36, "test_walkable.py::WalkableTest": 36, "test_venues.py::BuildTest": 35, "test_cave.py::CarvedTests": 34,
           "test_leisure.py::GolfTests": 33, "test_ship.py::PlanTest": 31, "test_upland.py::PatchTests": 27,
           "test_settlement.py::KitTests": 27, "test_golf.py::test_minigolf_rounds": 25, "test_jungle.py::PatchTests":
           24, "test_systems.py::SoundTests": 22, "test_farm_sea.py::SeabaseTest": 21, "test_farm_sea.py::KitsTest":
           20, "test_mechwar.py::JobTests": 19, "test_railway.py::RollingStockTests": 19, "test_stealth.py::SiteTest":
           19, "test_space.py::KitTest": 19, "test_works.py::MilitaryTests": 18, "test_ember.py::PatchTests": 18,
           "test_works.py::EveryAssetTests": 18, "test_alien.py::SpeciesTests": 17, "test_megablock.py::PlanTest": 16,
           "test_modern.py::BuildingTest": 16, "test_pennant.py::SailTests": 16, "test_kits.py::CityTests": 16,
           "test_railway.py::EveryAssetTests": 16, "test_railroad.py::DutyTests": 15,
           "test_farmland.py::TestYears": 15, "test_fathoms.py::TestSea": 10}
USUAL = 1.3


def pytest_addoption(parser):
    parser.addoption("--part", metavar="K/N", help="run only the Kth of N parts of the tests")


def split(names, count):
    """names in `count` sets: the longest first, each to the part with least to do."""
    parts, load = [set() for _ in range(count)], [0] * count
    for name in sorted(names, key=lambda n: (-SECONDS.get(n, USUAL), n)):
        k = load.index(min(load))
        parts[k].add(name)
        load[k] += SECONDS.get(name, USUAL)
    return parts


def group(item):
    """What an item is split by: its file and class, which may share their setting up."""
    return "::".join(item.nodeid.replace("\\", "/").rsplit("/", 1)[-1].split("::")[:2])


def pytest_collection_modifyitems(config, items):
    part = config.getoption("--part")
    if not part:
        return
    try:
        k, count = (int(v) for v in part.split("/"))
    except ValueError:
        k = count = 0
    if not 1 <= k <= count:
        raise pytest.UsageError(f"--part takes K/N, with K from 1 to N, not {part}")
    mine = split({group(i) for i in items}, count)[k - 1]
    config.hook.pytest_deselected(items=[i for i in items if group(i) not in mine])
    items[:] = [i for i in items if group(i) in mine]
