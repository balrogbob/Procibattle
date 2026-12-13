"""The GUI's JSON API, served on a free local port."""

import base64
import io
import json
import os
import shutil
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import zipfile

from procibattle import recipe, registry
from procibattle.gui import server

PNG = b"\x89PNG\r\n\x1a\n"


class GuiApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp()
        cls.httpd = server.make_server(0, cls.dir)
        cls.url = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        registry._ASSETS.pop("custom/gui_test_kiosk", None)
        shutil.rmtree(cls.dir)

    def call(self, method, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.url + path, data, method=method,
                                     headers={"Content-Type": "application/json"} if data else {})
        with urllib.request.urlopen(req, timeout=120) as res:
            raw = res.read()
            return json.loads(raw) if "json" in res.headers["Content-Type"] else raw

    def test_page_and_three_are_served(self):
        page = self.call("GET", "/").decode()
        self.assertIn('src="/app.js"', page)
        self.assertIn(b"WebGLRenderer", self.call("GET", "/vendor/three/build/three.module.js"))
        self.assertIn(b"GLTFLoader", self.call("GET", "/app.js"))
        with self.assertRaises(urllib.error.HTTPError) as e:
            self.call("GET", "/../server.py")
        self.assertEqual(e.exception.code, 404)

    def test_catalogue(self):
        cat = self.call("GET", "/api/kits")
        kits = {k["kit"]: k for k in cat["kits"]}
        self.assertIn("cyber", kits)
        tower = next(a for a in kits["cyber"]["assets"] if a["id"] == "cyber/tower")
        self.assertEqual(tower["params"]["floors"]["type"], "int")
        self.assertIn("neon", cat["layouts"])
        self.assertEqual(cat["primitives"], recipe.PRIMITIVES)

    def test_build_returns_a_glb_with_its_clips(self):
        out = self.call("POST", "/api/build", {"asset": "cyber/vehicle", "variant": "delivery_drone", "seed": 3})
        glb = base64.b64decode(out["glb"])
        self.assertEqual(glb[:4], b"glTF")
        self.assertIn("hover", out["clips"])
        self.assertEqual(out["meta"]["atlas"], "neon")
        self.assertIn("base", out["meta"]["sockets"])
        # other params still animate the joints, under the asset's own clip name
        out = self.call("POST", "/api/build", {"asset": "cyber/vehicle", "variant": "delivery_drone",
                                               "params": {"hover": 1.2}})
        self.assertIn("hover", out["clips"])

    def test_bad_specs_are_400(self):
        with self.assertRaises(urllib.error.HTTPError) as e:
            self.call("POST", "/api/build", {"asset": "cyber/nothing"})
        self.assertEqual(e.exception.code, 400)

    def test_images(self):
        self.assertEqual(self.call("GET", "/api/thumb?asset=cyber/prop&variant=vending&size=64")[:8], PNG)
        self.assertEqual(self.call("GET", "/api/atlas/neon.png?style=flat&tile=32")[:8], PNG)
        self.assertEqual(self.call("POST", "/api/render", {"asset": "cyber/sign", "variant": "blade", "size": 64})[:8], PNG)

    def test_recipe_save_registers_an_asset(self):
        r = recipe.new("gui_test_kiosk", "cyber/prop", "holo_kiosk", seed=4)
        r["steps"] = [{"id": "plinth", "primitive": "box", "size": [1.5, 0.2, 1.5], "material": "wet_paving",
                       "at": {"pos": [0, -0.2, 0]}}]
        built = self.call("POST", "/api/build", {"recipe": r, "seed": 9})
        self.assertIn("plinth/body", built["meta"]["parts"])
        out = self.call("PUT", "/api/recipes/gui_test_kiosk", r)
        self.assertEqual(out["id"], "custom/gui_test_kiosk")
        self.assertTrue(os.path.isfile(os.path.join(self.dir, "gui_test_kiosk.json")))
        self.assertEqual(self.call("GET", "/api/recipes/gui_test_kiosk")["base"]["asset"], "cyber/prop")
        self.assertIn("gui_test_kiosk", [x["name"] for x in self.call("GET", "/api/recipes")])
        with self.assertRaises(urllib.error.HTTPError):  # the name in the url must match
            self.call("PUT", "/api/recipes/other_name", r)

    def test_seed_lists(self):
        self.assertEqual(server.seeds_of("0-2, 7"), [0, 1, 2, 7])
        self.assertEqual(server.seeds_of(""), [0])

    def test_pack_job(self):
        job = self.call("POST", "/api/pack", {
            "items": [{"spec": {"asset": "cyber/sign", "variant": "bar"}, "seeds": "0-1"},
                      {"spec": {"asset": "cyber/prop"}, "variants": ["bollard", "trash"], "seeds": "2"}],
            "options": {"formats": ["glb", "obj"], "style": "flat", "tile": 32}})
        for _ in range(600):
            job = self.call("GET", f"/api/jobs/{job['id']}")
            if job["status"] in ("done", "failed"):
                break
            time.sleep(0.1)
        self.assertEqual(job["status"], "done", job["error"])
        self.assertEqual(job["total"], 4)
        z = zipfile.ZipFile(io.BytesIO(self.call("GET", f"/api/jobs/{job['id']}/pack.zip")))
        names = set(z.namelist())
        self.assertIn("models/cyber_sign_bar_1.glb", names)
        self.assertIn("models/cyber_prop_trash_2.obj", names)
        self.assertIn("textures/atlas_neon_flat.png", names)
        self.assertEqual(len(json.loads(z.read("manifest.json"))["models"]), 4)


if __name__ == "__main__":
    unittest.main()
