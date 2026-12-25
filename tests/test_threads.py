"""Models can be built on several threads at once, as games do while they're played."""
import subprocess
import sys
import threading
import unittest

from procibattle import registry
from procibattle.mesh import box, uv_density

SOME = [("walkable/seabase", "outpost"), ("ship/corridor", None), ("mech/walker", None), ("farming/tractor", None),
        ("city/car", None), ("walkable/seabase", None), ("dungeon/chest", None), ("kitbash/turret", None)]


def flat(model):
    return [t for _, p in sorted(model.parts.items()) for t in p.mesh.tris]


class ThreadsTest(unittest.TestCase):
    def test_same_on_several_threads(self):
        """What three threads make together is what one makes alone."""
        ids = {a.id for k in registry.kits() for a in registry.assets(k)}
        some = [(i, v if v in registry.get(i).variants else None) for i, v in SOME if i in ids]
        self.assertGreater(len(some), 4)
        alone = {q: flat(registry.build(*q, 3)) for q in some}
        wrong, start = [], threading.Barrier(3)

        def make(turn):
            start.wait()
            for q in some[turn:] + some[:turn]:
                try:
                    if flat(registry.build(*q, 3)) != alone[q]:
                        wrong.append((q, "isn't the same"))
                except Exception as e:                          # noqa: BLE001 (told below)
                    wrong.append((q, repr(e)))
        was = sys.getswitchinterval()
        sys.setswitchinterval(1e-5)                             # (they get in each other's way as much as they can)
        try:
            several = [threading.Thread(target=make, args=(n * 2,)) for n in range(3)]
            for t in several:
                t.start()
            for t in several:
                t.join()
        finally:
            sys.setswitchinterval(was)
        self.assertEqual(wrong, [])

    def test_density_is_the_threads_own(self):
        """One thread's `with uv_density` has nothing to do with another's faces."""
        got, inside, done = [], threading.Event(), threading.Event()

        def other():
            with uv_density(0.5):
                inside.set()
                done.wait(10)
        t = threading.Thread(target=other)
        plain = box(3, 1, 1, "steel").tris
        t.start()
        inside.wait(10)
        got = box(3, 1, 1, "steel").tris
        done.set()
        t.join()
        self.assertEqual(got, plain)

    def test_loading_from_two_threads(self):
        """The kits are all there for whoever asks first, and for whoever asks while they're being loaded."""
        code = ("import threading\nfrom procibattle import registry\nn = []\n"
                "ts = [threading.Thread(target=lambda: n.append(len(registry.kits()))) for _ in range(3)]\n"
                "[t.start() for t in ts]\n[t.join() for t in ts]\nprint(n)")
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr[-500:])
        n = eval(out.stdout)                                    # (our own program's list of numbers)
        self.assertEqual(n, [len(registry.kits())] * 3)


if __name__ == "__main__":
    unittest.main()
