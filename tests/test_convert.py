"""Other programs' models made into code: the reader, the shape finder, what's written, and what it builds."""
import base64
import json
import math
import struct

import numpy as np
import pytest

from procibattle import atlas, convert, gltf, made, modelin, pngio, registry, shapefit, texgen


class Glb:
    """The least there is of a glTF writer, for files as other programs make them."""

    def __init__(self):
        self.doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": []}], "nodes": [], "meshes": [],
                    "accessors": [], "bufferViews": [], "materials": []}
        self.data = b""

    def view(self, data, **more):
        self.data += b"\0" * (-len(self.data) % 4)
        self.doc["bufferViews"].append({"buffer": 0, "byteOffset": len(self.data), "byteLength": len(data), **more})
        self.data += data
        return len(self.doc["bufferViews"]) - 1

    def put(self, a, dtype="<f4", kind=None, **more):
        a = np.asarray(a, dtype)
        a = a.reshape(len(a), -1)
        code = {"i1": 5120, "u1": 5121, "i2": 5122, "u2": 5123, "u4": 5125, "f4": 5126}[np.dtype(dtype).str[1:]]
        kind = kind or {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4", 16: "MAT4"}[a.shape[1]]
        self.doc["accessors"].append({"bufferView": self.view(a.tobytes()), "componentType": code, "count": len(a),
                                      "type": kind, **more})
        return len(self.doc["accessors"]) - 1

    def material(self, name, colour=(1, 1, 1, 1), picture=None, **more):
        pbr = {"baseColorFactor": list(colour), "metallicFactor": 0}
        if picture is not None:
            self.doc.setdefault("images", []).append({"bufferView": self.view(pngio.encode_png(picture)),
                                                      "mimeType": "image/png"})
            self.doc.setdefault("textures", []).append({"source": len(self.doc["images"]) - 1})
            pbr["baseColorTexture"] = {"index": len(self.doc["textures"]) - 1}
        self.doc["materials"].append({"name": name, "pbrMetallicRoughness": pbr, **more})
        return len(self.doc["materials"]) - 1

    def mesh(self, *prims):
        self.doc["meshes"].append({"primitives": list(prims)})
        return len(self.doc["meshes"]) - 1

    def prim(self, shape, material=None, uv=None, index="<u2", **attributes):
        p, faces = shape
        q = {"attributes": {"POSITION": self.put(p), **attributes},
             "indices": self.put(made.cut(p, faces).ravel(), index)}
        if uv is not None:
            q["attributes"]["TEXCOORD_0"] = self.put(uv)
        if material is not None:
            q["material"] = material
        return q

    def node(self, name, mesh=None, parent=None, **more):
        self.doc["nodes"].append({"name": name, **({} if mesh is None else {"mesh": mesh}), **more})
        k = len(self.doc["nodes"]) - 1
        if parent is None:
            self.doc["scenes"][0]["nodes"].append(k)
        else:
            self.doc["nodes"][parent].setdefault("children", []).append(k)
        return k

    def save(self, path):
        self.doc["buffers"] = [{"byteLength": len(self.data)}]
        doc = json.dumps(self.doc).encode()
        doc += b" " * (-len(doc) % 4)
        data = self.data + b"\0" * (-len(self.data) % 4)
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(doc) + len(data))
                         + struct.pack("<I4s", len(doc), b"JSON") + doc
                         + struct.pack("<I4s", len(data), b"BIN\0") + data)
        return str(path)


def _quat(axis, degrees):
    a = math.radians(degrees) / 2
    return [*(math.sin(a) * v for v in axis), math.cos(a)]


def _volume(m):
    t = np.concatenate([q[0] for q in m._corners()])
    return float((np.cross(t[:, 0], t[:, 1]) * t[:, 2]).sum() / 6)


SHAPES = {
    "box": made.shape_box((1, 2, 3)), "tapered": made.shape_box((1, 2, 3), (0.5, 0.7), (0.1, 0)),
    "bevelled": made.shape_box((1, 2, 3), bevel=0.1), "cylinder": made.shape_lathe([(1, -1), (1, 1)], 12),
    "cone": made.shape_lathe([(1, -1), (0, 1)], 8, phase=10), "ball": made.shape_ball(1, 8, 12),
    "egg": made.shape_ball((1, 2, 0.6), 8, 12), "open": made.shape_lathe([(1, -1), (1, 1)], 12, ends=(False, True)),
    "cup": made.shape_lathe([(0, 0), (0.5, 0), (0.6, 1), (0.55, 1), (0.45, 0.1), (0, 0.1)], 16),
    "tyre": made.shape_lathe([(1, 0), (1.2, 0.2), (1, 0.4), (0.8, 0.2)], 16, loop=True),
    "angle": made.shape_prism([(0, 0), (2, 0), (2, 1), (1, 1), (1, 2), (0, 2)], 0.5)}
KINDS = {"tapered": "box", "bevelled": "box", "cone": "cylinder", "egg": "ball", "open": "cylinder", "cup": "lathe",
         "tyre": "lathe", "angle": "prism"}


@pytest.mark.parametrize("name", SHAPES)
@pytest.mark.parametrize("turn", [(0, 0, 0), (30, 0, 0), (20, 40, 10), (90, 0, 90)])
def test_every_shape_is_found_however_its_turned(name, turn):
    p, faces = SHAPES[name]
    t = made.cut(p, faces)
    t = t[np.random.default_rng(3).permutation(len(t))]
    q = p @ made.turned(turn).T + (1, 2, 3)
    q, t = shapefit.tidy(*shapefit.weld(q[t].reshape(-1, 3), np.arange(t.size).reshape(-1, 3), 1e-5))
    fit = shapefit.fit(q, t, 1e-3)
    assert fit is not None and fit.call == KINDS.get(name, name)


def test_a_lumpy_shape_isnt_taken_for_a_ball():
    p, faces = SHAPES["ball"]
    p = p + np.random.default_rng(1).normal(size=p.shape) * 0.05
    assert shapefit.fit(p, made.cut(p, faces), 1e-3) is None


def test_a_table_comes_back_as_boxes_in_a_loop(tmp_path):
    g = Glb()
    wood, iron = g.material("Oak wood", (0.4, 0.2, 0.1, 1)), g.material("Iron", (0.2, 0.2, 0.2, 1))
    g.doc["materials"][iron]["pbrMetallicRoughness"]["metallicFactor"] = 1
    top = g.mesh(g.prim(made.shape_box((1.2, 0.05, 0.8)), wood))
    leg = g.mesh(g.prim(made.shape_lathe([(0.03, 0), (0.03, 0.7)], 12), iron, index="u1"))
    root = g.node("table", top, translation=[5, 0.725, 5])
    for x, z in ((-0.5, -0.3), (0.5, -0.3), (0.5, 0.3), (-0.5, 0.3)):
        g.node("leg", leg, root, translation=[x, -0.725, z])
    out = tmp_path / "table.py"
    r = convert.convert(g.save(tmp_path / "table.glb"), str(out))
    text = out.read_text()
    assert r.shapes == {"box": 1, "cylinder": 4} and not r.packed and r.worst < 1e-4
    assert "for name, place in" in text and text.count(".cylinder(") == 1 and "'oak_wood': ('composite'" in text
    assert "'iron': ('metal', (0.485, 0.485, 0.485))" in text                 # (linear light made a screen's)
    lo, hi = r.made.bounds()
    assert np.allclose(lo, (-0.6, 0, -0.4), atol=1e-4) and np.allclose(hi, (0.6, 0.75, 0.4), atol=1e-4)
    assert _volume(r.made) > 0.04 and all(len(line) <= 120 for line in text.splitlines())
    r = convert.convert(str(tmp_path / "table.glb"), str(out), height=1.5, place=True)
    assert np.allclose(r.made.bounds()[1], (11.2, 1.5, 10.8), atol=1e-3)


def test_mirrored_and_stretched_nodes(tmp_path):
    g = Glb()
    m = g.mesh(g.prim(SHAPES["angle"]))
    g.node("left", m, scale=[-1, 1, 1], translation=[-1, 0, 0])
    g.node("right", m, scale=[2, 1, 1], rotation=_quat((0, 1, 0), 30), translation=[1, 0, 0])
    r = convert.convert(g.save(tmp_path / "a.glb"), place=True)
    assert r.shapes == {"prism": 2} and r.worst < 1e-3
    assert _volume(r.made) == pytest.approx(3 * 0.5 * (1 + 2), rel=1e-3)


def _arm(path, soft=True):
    """A tube on two bones that bends in the middle, with a clip."""
    g = Glb()
    p, faces = made.shape_lathe([(0.1, k / 8) for k in range(9)], 8)
    w = np.clip((p[:, 1] - 0.3) / 0.4, 0, 1) if soft else (p[:, 1] > 0.5).astype(float)
    joints = np.tile([0, 1, 0, 0], (len(p), 1))
    weights = np.column_stack([1 - w, w, 0 * w, 0 * w])
    m = g.mesh(g.prim((p, faces), JOINTS_0=g.put(joints, "u1"), WEIGHTS_0=g.put(weights)))
    low = g.node("LowerArm")
    high = g.node("UpperArm", None, low, translation=[0, 0.5, 0])
    back = np.tile(np.eye(4), (2, 1, 1))
    back[1, 1, 3] = -0.5
    g.doc["skins"] = [{"joints": [low, high],
                       "inverseBindMatrices": g.put(back.transpose(0, 2, 1).reshape(2, 16))}]
    g.node("skin", m, skin=0)
    g.doc["animations"] = [{"name": "Rig|Walking", "samplers": [{
        "input": g.put([[0.0], [0.5], [1.0]]),
        "output": g.put([_quat((1, 0, 0), a) for a in (0, 80, 0)])}],
        "channels": [{"sampler": 0, "target": {"node": high, "path": "rotation"}}]}]
    return g.save(path)


def test_a_skin_bends_as_it_did(tmp_path):
    path = _arm(tmp_path / "arm.glb")
    r = convert.convert(path)
    m = r.made
    assert r.clips == ["walk"] and list(m.parts) == ["lower_arm", "upper_arm"] and len(m.skins) == 1
    scene = modelin.read(path)
    a, pose = m.arrays(), m.pose("walk", 0.5)
    b, w = a["bones"].astype(int), a["weights"]
    mats = np.einsum("nk,nkij->nij", w, pose[b])
    pos = np.asarray(a["pos"], float).reshape(-1, 3)
    now = np.einsum("nij,nj->ni", mats, np.column_stack([pos, np.ones(len(pos))]))
    skin = next(i for i, n in enumerate(scene.nodes) if n.prims)
    prim = scene.nodes[skin].prims[0]
    job = convert._Job(scene, "x", convert.Report(), None, 1.0, "y", False, True, 9999)
    was = job._skinned(skin, prim, scene.worlds(scene.clips["Rig|Walking"], 0.5))
    was = was @ job.fix[:3, :3].T + job.fix[:3, 3]
    assert shapefit.gap(now, was) < 0.012 and np.ptp(now[:, 2]) > 0.4
    model = m.model()
    assert model.meta["soft"] and any(w > 0 for p in model.parts.values() for f in p.mesh.soft for _, _, w in f)


def test_what_is_on_one_bone_alone_is_a_shape_of_that_part(tmp_path):
    g = Glb()
    boxes = [made.shape_box((0.2, 0.4, 0.2)), made.shape_box((0.1, 0.4, 0.1))]
    p = np.concatenate([boxes[0][0], boxes[1][0] + (0, 0.5, 0)])
    faces = list(boxes[0][1]) + [[i + 8 for i in f] for f in boxes[1][1]]
    j = np.repeat([[0, 0, 0, 0], [1, 0, 0, 0]], 8, 0)
    m = g.mesh(g.prim((p, faces), JOINTS_0=g.put(j, "<u2"), WEIGHTS_0=g.put(np.tile([255, 0, 0, 0], (16, 1)), "u1",
                                                                          normalized=True)))
    a = g.node("a")
    b = g.node("b", None, a)
    g.doc["skins"] = [{"joints": [a, b]}]
    g.node("robot", m, skin=0)
    r = convert.convert(g.save(tmp_path / "robot.glb"))
    assert r.shapes == {"box": 2} and not r.made.skins and list(r.made.parts) == ["a", "b"]


def _checks(n=8, size=64):
    k = np.arange(size) * n // size
    img = np.full((size, size, 4), 255, np.uint8)
    img[..., :3] = np.where(((k[:, None] + k) % 2)[..., None], (220, 40, 40), (30, 30, 120))
    return img


def _square(repeat=1.0):
    p = np.array([(-1, 0, 1), (1, 0, 1), (1, 0, -1), (-1, 0, -1)], float)
    return (p, [[0, 1, 2, 3]]), np.array([(0, 1), (1, 1), (1, 0), (0, 0)], float) * repeat


def test_pictures_come_along_or_become_colours(tmp_path):
    g = Glb()
    shape, uv = _square()
    g.node("floor", g.mesh(g.prim(shape, g.material("Tiles", picture=_checks()), uv)))
    path = g.save(tmp_path / "floor.glb")
    r = convert.convert(path)
    assert list(r.made.pictures) == ["tiles"] and r.triangles == (2, 2)
    img = texgen.atlas_image(tile=64, layout=r.made.model().meta["atlas"])
    assert {tuple(c) for c in img.reshape(-1, img.shape[-1])[:, :3]} >= {(220, 40, 40), (30, 30, 120)}
    r = convert.convert(path, pictures=False)
    assert not r.made.pictures and len(r.made.colours) == 1


def test_a_repeated_picture_is_cut_at_its_edges(tmp_path):
    g = Glb()
    shape, uv = _square(3.0)
    g.node("floor", g.mesh(g.prim(shape, g.material("Tiles", picture=_checks()), uv)))
    r = convert.convert(g.save(tmp_path / "floor.glb"))
    assert 18 <= r.triangles[1] <= 40 and r.worst < 1e-4
    g = Glb()
    shape, uv = _square(400.0)
    g.node("floor", g.mesh(g.prim(shape, g.material("Tiles", picture=_checks()), uv)))
    r = convert.convert(g.save(tmp_path / "far.glb"))
    assert not r.made.pictures and any("repeats" in n for n in r.notes)


def test_a_palette_picture_becomes_plain_colours(tmp_path):
    g = Glb()
    pal = np.full((4, 4, 4), 255, np.uint8)
    pal[0, 0, :3], pal[0, 1, :3] = (200, 30, 30), (30, 160, 40)
    mat = g.material("palette", picture=pal)
    for k in (0, 1):
        s = made.shape_box((1, 1, 1))
        s = (s[0] + (3 * k, 0, 0), s[1])
        g.node(f"b{k}", g.mesh(g.prim(s, mat, np.tile([(k + 0.5) / 4, 0.125], (8, 1)))))
    r = convert.convert(g.save(tmp_path / "p.glb"))
    assert not r.made.pictures and set(r.made.colours) == {"red", "green"} and r.shapes == {"box": 2}


def test_vertex_colours_strips_and_sparse_numbers(tmp_path):
    g = Glb()
    p = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 2, 0), (9, 9, 9)], float)
    pos = g.put(p)
    g.doc["accessors"][pos]["sparse"] = {
        "count": 1, "indices": {"bufferView": g.view(b"\5"), "componentType": 5121},
        "values": {"bufferView": g.view(np.array([(1, 2, 0)], "<f4").tobytes())}}
    col = g.put(np.tile([65535, 0, 0, 65535], (6, 1)), "<u2", normalized=True)
    g.node("strip", g.mesh({"attributes": {"POSITION": pos, "COLOR_0": col}, "mode": 5}))
    s = modelin.read(g.save(tmp_path / "s.glb"))
    prim = s.nodes[0].prims[0]
    t = prim.pos[prim.tris]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    assert len(t) == 4 and (n[:, 2] > 0).all() and prim.pos.max() == 2
    r = convert.convert(str(tmp_path / "s.glb"))
    assert list(r.made.colours.values())[0][1] == (1.0, 0.0, 0.0)


def test_gltf_with_its_data_beside_it_or_inside(tmp_path):
    g = Glb()
    g.node("box", g.mesh(g.prim(made.shape_box((1, 1, 1)))))
    g.save(tmp_path / "a.glb")
    for uri in ("a data.bin", "data:application/octet-stream;base64," + base64.b64encode(g.data).decode()):
        doc = dict(g.doc, buffers=[{"byteLength": len(g.data), "uri": uri.replace(" ", "%20")}])
        (tmp_path / "a data.bin").write_bytes(g.data)
        (tmp_path / "b.gltf").write_text(json.dumps(doc))
        assert convert.convert(str(tmp_path / "b.gltf")).shapes == {"box": 1}
    doc["buffers"][0]["uri"] = "../a.bin"
    (tmp_path / "b.gltf").write_text(json.dumps(doc))
    with pytest.raises(modelin.ModelError, match="beside"):
        modelin.read(str(tmp_path / "b.gltf"))


def test_an_obj_with_its_colours(tmp_path):
    p, faces = made.shape_box((1, 2, 1))
    (tmp_path / "m.mtl").write_text("newmtl Red Paint\nKd 0.8 0.1 0.1\nNs 200\n")
    (tmp_path / "a.obj").write_text("mtllib m.mtl\no Crate One\nusemtl Red Paint\n"
                                    + "".join(f"v {x} {y} {z}\n" for x, y, z in p)
                                    + "".join("f " + " ".join(str(i - 8) for i in f) + "\n" for f in faces)
                                    + "f 1 2 99\n")
    r = convert.convert(str(tmp_path / "a.obj"))
    assert r.shapes == {"box": 1} and r.made.colours == {"red_paint": ("paint", (0.8, 0.1, 0.1))}
    assert list(r.made.parts) == ["crate_one"] and any("made no sense" in n for n in r.notes)
    r = convert.convert(str(tmp_path / "a.obj"), up="z")
    assert np.allclose(np.ptp(np.array(r.made.bounds()), 0), (1, 1, 2), atol=1e-4)


def test_heavy_models_are_thinned(tmp_path):
    p, faces = made.shape_ball(1, 60, 80)
    p = p * (1 + 0.1 * np.sin(5 * p[:, :1]) * np.cos(4 * p[:, 1:2]))
    g = Glb()
    g.node("rock", g.mesh(g.prim((p, faces))))
    r = convert.convert(g.save(tmp_path / "rock.glb"), most=1500)
    assert r.triangles[0] > 9000 and 1000 < r.triangles[1] <= 1500 and r.worst < 0.01


def test_files_that_cant_be_read_say_why(tmp_path):
    for name, data, why in (("a.fbx", b"", "Blender"), ("a.stl", b"", "can't read"), ("a.glb", b"glTF\2\0", "whole"),
                            ("a.gltf", b"{", "whole"), ("a.obj", b"v 0 0 0\n", "no triangles"),
                            ("b.gltf", b'{"extensionsRequired":["KHR_draco_mesh_compression"]}', "Draco")):
        (tmp_path / name).write_bytes(data)
        with pytest.raises(modelin.ModelError, match=why):
            convert.convert(str(tmp_path / name))
    assert not list(tmp_path.glob("*.py")) and not list(tmp_path.glob("*.part"))


def test_names_from_a_file_cant_be_code(tmp_path):
    g = Glb()
    bad = "x'''\"\"\"\nimport os #\\"
    g.node(bad, g.mesh(g.prim(made.shape_box((1, 1, 1)), g.material(bad))))
    g.node("class", g.mesh(g.prim(SHAPES["ball"])), translation=[3, 0, 0])
    r = convert.convert(g.save(tmp_path / "x.glb"))
    text = open(r.path).read()
    assert "\nimport os" not in text and r.shapes == {"box": 1, "ball": 1}


def test_our_own_people_there_and_back(tmp_path):
    a = registry.get("creatures/humanoid")
    m = a.build(None, 1)
    png = pngio.encode_png(texgen.atlas_image(tile=32, layout=m.meta["atlas"]))
    path = str(tmp_path / "man.glb")
    gltf.export(m, path, texture_png=png, skinned=True, clips=a.clips(None, 1))
    r = convert.convert(path)
    assert r.worst < 1e-3 and {"idle", "walk", "attack", "die"} <= set(r.clips)
    assert sum(r.shapes.values()) > 15


def test_it_registers_and_exports_like_the_kits(tmp_path):
    r = convert.convert(_arm(tmp_path / "arm.glb"))
    try:
        name = made.register(r.path).id
        assert name == "mine/arm"
        model = registry.build(name)
        assert set(registry.get(name).clips()) == {"idle", "walk"}
        lay = atlas.layout(model.meta["atlas"])
        assert all(t[6] in lay.slots for p in model.parts.values() for t in p.mesh.tris)
        assert len(r.made.solid().arrays()["pos"])
        gltf.export(model, str(tmp_path / "back.glb"), clips=registry.get(name).clips())
        assert len(modelin.read(str(tmp_path / "back.glb")).clips) == 2
    finally:
        made.forget()
    with pytest.raises(ValueError):
        registry.get("mine/arm")


def test_the_command_line(tmp_path, capsys):
    from procibattle.__main__ import main
    _arm(tmp_path / "Long Arm.glb")
    (tmp_path / "bad.fbx").write_bytes(b"Kaydara FBX Binary  \0")
    main(["convert", str(tmp_path / "Long Arm.glb"), "--height", "2", "--colours"])
    assert "nearness" in capsys.readouterr().out
    m = made.load(str(tmp_path / "long_arm.py"))
    lo, hi = m.bounds()
    assert abs(hi[1] - lo[1] - 2) < 1e-3
    main(["convert", str(tmp_path / "Long Arm.glb"), "-o", str(tmp_path / "out")])
    assert (tmp_path / "out" / "long_arm.py").exists()
    with pytest.raises(SystemExit, match="Blender"):
        main(["convert", str(tmp_path / "bad.fbx")])
