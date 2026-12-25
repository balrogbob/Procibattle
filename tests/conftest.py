"""Splits the tests into parts that run side by side, as the GitHub checks do:

    python -m pytest tests --part 2/6

Every test class is in exactly one part, whatever SECONDS says: that only keeps the parts about as long as each other.
"""
import pytest

SECONDS = {}
USUAL = 5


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
