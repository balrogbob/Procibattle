"""FBX files read: still things, looks, skins, clips, and files that are broken or mean harm."""
import math
import struct
import time
import zlib

import numpy as np
import pytest

from fbxfile import Fbx, binary, text
from procibattle import convert, fbxin, made, modelin, pngio
from procibattle.fbxin import SECOND, Branch

BOX = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
SIDES = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def points(s, name, clip=None, t=0.0):
    i = next(k for k, n in enumerate(s.nodes) if n.name == name)
    return np.concatenate([q.pos for q in s.nodes[i].prims]) @ s.worlds(clip, t)[i][:3, :3].T \
        + s.worlds(clip, t)[i][:3, 3]


def box(f, name="box", parent=None, *layers, **props):
    m = f.model(name, parent, "Mesh", **props)
    return m, f.mesh(m, BOX, SIDES, *layers)


@pytest.mark.parametrize("version, as_text, squeeze", [(7400, False, True), (7500, False, True), (7400, False, False),
                                                       (7400, True, True), (7700, True, True)])
def test_every_way_its_written(tmp_path, version, as_text, squeeze):
    f = Fbx(version)
    box(f, "a \"quoted\" box", Lcl_Translation=(1.0, 2.0, 3.0))
    p = f.save(tmp_path / "a.fbx", as_text, **({} if as_text else {"squeeze": squeeze}))
    s = modelin.read(p)
    w = points(s, 'a "quoted" box')
    assert np.allclose([w.min(0), w.max(0)], [(1, 2, 3), (2, 3, 4)])
    assert sum(len(q.tris) for n in s.nodes for q in n.prims) == 12


def test_which_way_is_up_and_how_big(tmp_path):
    f = Fbx(UpAxis=2, FrontAxis=1, FrontAxisSign=-1, UnitScaleFactor=2.54)           # (inches, z up)
    box(f, Lcl_Scaling=(1.0, 1.0, 10.0))
    w = points(modelin.read(f.save(tmp_path / "a.fbx")), "box")
    assert np.allclose(np.ptp(w, 0), (0.0254, 0.254, 0.0254))
    f = Fbx(UnitScaleFactor=1.0)                                                     # (centimetres, as it usually is)
    box(f)
    assert np.allclose(np.ptp(points(modelin.read(f.save(tmp_path / "b.fbx")), "box"), 0), 0.01)


def test_where_a_node_is(tmp_path):
    """Turns in any order, about a pivot, with more turning before and after; and sizes that don't go on down."""
    a, b, c = (math.radians(q) for q in (20, 50, 80))
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    f = Fbx()
    for k, name in enumerate(("XYZ", "XZY", "YZX", "YXZ", "ZXY", "ZYX")):
        box(f, name, None, RotationOrder=k, RotationActive=1, Lcl_Rotation=(20.0, 50.0, 80.0))
    box(f, "pivot", None, Lcl_Rotation=(0.0, 0.0, 90.0), RotationPivot=(1.0, 0.0, 0.0), Lcl_Translation=(5.0, 0.0, 0.0))
    box(f, "before", None, RotationActive=1, PreRotation=(20.0, 0.0, 0.0), Lcl_Rotation=(0.0, 50.0, 0.0))
    box(f, "idle", None, RotationActive=0, PreRotation=(20.0, 0.0, 0.0), Lcl_Rotation=(0.0, 50.0, 0.0))
    box(f, "own", None, GeometricTranslation=(0.0, 3.0, 0.0), GeometricScaling=(2.0, 1.0, 1.0))
    top = f.model("big", Lcl_Scaling=(3.0, 3.0, 3.0))
    for name, kind in (("takes", 1), ("not", 2)):
        box(f, name, top, InheritType=kind, Lcl_Translation=(1.0, 0.0, 0.0))
    s = modelin.read(f.save(tmp_path / "a.fbx"))
    P = np.array(BOX, float)
    R = dict(X=X, Y=Y, Z=Z)

    def same(name, want):
        got = points(s, name)
        assert np.abs(got[:, None] - np.asarray(want)[None]).sum(2).min(0).max() < 1e-6, name
    for name in ("XYZ", "XZY", "YZX", "YXZ", "ZXY", "ZYX"):
        same(name, P @ (R[name[2]] @ R[name[1]] @ R[name[0]]).T)
    same("pivot", np.stack([-P[:, 1] + 6, P[:, 0] - 1, P[:, 2]], 1))
    same("before", P @ (X @ Y).T)
    same("idle", P @ Y.T)
    same("own", P * (2, 1, 1) + (0, 3, 0))
    same("takes", P * 3 + (3, 0, 0))
    same("not", P + (3, 0, 0))


def test_faces_of_many_corners(tmp_path):
    f = Fbx()
    ell = [(0, 0, 0), (2, 0, 0), (2, 1, 0), (1, 1, 0), (1, 2, 0), (0, 2, 0), (9, 9, 9), (4, 0, 0), (6, 0, 0),
           (4.5, .5, 0), (4, 2, 0)]
    f.mesh(f.model("ell"), ell, [(0, 1, 2, 3, 4, 5), (7, 8, 9, 10), (0, 1)])           # (an L, a dart, and a line)
    q, = modelin.read(f.save(tmp_path / "a.fbx")).nodes[0].prims
    a, b, c = (q.pos[q.tris[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    assert len(q.tris) == 6 and (n[:, 2] > 0).all() and np.isclose(n[:, 2].sum() / 2, 3 + 1)


def test_what_things_look_like(tmp_path):
    png = np.zeros((4, 4, 3), np.uint8)
    png[:2, :2] = 255, 0, 0
    (tmp_path / "textures").mkdir()
    (tmp_path / "textures" / "far.png").write_bytes(pngio.encode_png(png))
    for as_text in (False, True):
        f = Fbx()
        f.usual["Material"] = dict(DiffuseColor=(1.0, 0.0, 0.0), DiffuseFactor=1.0, Shininess=25.0)
        uv = np.array([(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)])
        uvs = Fbx.layer("UV", "UV", uv.ravel(), "ByPolygonVertex", "UVIndex", [0, 1, 2, 3] * 6)
        nor = Fbx.layer("Normal", "Normals", np.repeat([(0.0, 1.0, 0.0)], 24, 0).ravel(), "ByPolygonVertex")
        col = Fbx.layer("Color", "Colors", np.array([(0.5, 0.25, 1.0, 1.0)]).ravel(), "AllSame")
        mat = Fbx.layer("Material", "Materials", np.array([0, 1, 2, 3, 9, 0], "<i4"), "ByPolygon")
        m, _ = box(f, "box", None, uvs, nor, col, mat)
        f.add("Material", "usual", "", m)
        f.add("Material", "lamp", "", m, None, EmissiveColor=(0.0, 1.0, 0.0), EmissiveFactor=2.0)
        inside = f.add("Material", "inside", "", m, None, DiffuseColor=(1.0, 1.0, 1.0))
        beside = f.add("Material", "beside", "", m, None, Opacity=0.5)
        for to, file, data in ((inside, "C:\\nowhere\\near.png", pngio.encode_png(png)),
                               (beside, "C:\\somewhere\\else\\far.png", None)):
            t = f.add("Texture", "t", "", to, "DiffuseColor", [Branch("FileName", [file])])
            if data is not None and not as_text:
                f.add("Video", "v", "Clip", t, None, [Branch("Content", [data])])
            elif data is not None:
                import base64
                f.add("Video", "v", "Clip", t, None, [Branch("Content", [base64.b64encode(data).decode()])])
        s = modelin.read(f.save(tmp_path / "a.fbx", as_text))
        by = {s.materials[q.material].name: (s.materials[q.material], q) for q in s.nodes[0].prims}
        usual, lamp, near, far = (by[k][0] for k in ("usual", "lamp", "inside", "beside"))
        assert np.allclose(usual.colour, (1, 0, 0)) and math.isclose(usual.rough, 0.5) and usual.picture is None
        assert lamp.glow == 2.0 and lamp.colour[1] > lamp.colour[0]
        assert far.clear and not near.clear and len(by) == 5             # (and the one with a number of nothing)
        for k in ("inside", "beside"):
            look, q = by[k]
            assert np.array_equal(np.asarray(look.picture)[:, :, :3], png), k
            assert q.uv is not None and np.allclose(sorted(q.uv[:, 1]), (0, 0, 1, 1))
        q = by["usual"][1]
        assert np.allclose(q.nor, (0, 1, 0)) and np.allclose(q.colour[0], (0.5, 0.25, 1, 1)) and len(q.tris) == 4


def test_a_picture_from_elsewhere_isnt_fetched(tmp_path):
    (tmp_path / "secret.png").write_bytes(pngio.encode_png(np.zeros((4, 4, 3), np.uint8)))
    (tmp_path / "in").mkdir()
    for name in ("../secret.png", str(tmp_path / "secret.png"), "..\\secret.png"):
        f = Fbx()
        m, _ = box(f)
        f.add("Texture", "t", "", f.add("Material", "a", "", m), "DiffuseColor", [Branch("FileName", [name])])
        s = modelin.read(f.save(tmp_path / "in" / "a.fbx"))
        assert all(k.picture is None for k in s.materials) and any("secret.png" in n for n in s.notes), name


def test_a_broken_picture_is_only_left_out(tmp_path):
    png = bytearray(pngio.encode_png(np.zeros((4, 4, 3), np.uint8)))
    png[10:20] = b"\0" * 10
    f = Fbx()
    m, _ = box(f)
    t = f.add("Texture", "t", "", f.add("Material", "a", "", m), "DiffuseColor", [Branch("FileName", ["a.png"])])
    f.add("Video", "v", "Clip", t, None, [Branch("Content", [bytes(png)])])
    s = modelin.read(f.save(tmp_path / "a.fbx"))
    assert all(k.picture is None for k in s.materials) and any("a.png" in n for n in s.notes)


def arm(f, as_bones=3):
    """A post with bones in it, that bends; and its clip."""
    m, g = f.model("skin", None, "Mesh"), None
    p = [(x, y / 2, z) for y in range(7) for x, z in ((-.2, -.2), (.2, -.2), (.2, .2), (-.2, .2))]
    g = f.mesh(m, p, [(4 * k + i, 4 * k + 4 + i, 4 * k + 4 + (i + 1) % 4, 4 * k + (i + 1) % 4)
                      for k in range(6) for i in range(4)])
    skin, bones, up = f.add("Deformer", "", "Skin", g), [], None
    for k in range(as_bones):
        up = f.model(f"bone{k}", up, "LimbNode", Lcl_Translation=(0.0, 1.0 if k else 0.0, 0.0))
        i = [n for n in range(len(p)) if min(int(p[n][1]), as_bones - 1) == k]
        to = np.eye(4)
        to[3, 1] = -k
        c = f.add("Deformer", "", "Cluster", skin, None, [
            Branch("Indexes", [np.array(i, "<i4")]), Branch("Weights", [np.ones(len(i))]),
            Branch("Transform", [to.ravel()]), Branch("TransformLink", [np.linalg.inv(to).ravel()])])
        f.join(up, c)
        bones.append(up)
    st = f.add("AnimationStack", "Rig|bend", LocalStart=SECOND, LocalStop=2 * SECOND)
    return bones, f.add("AnimationLayer", "one", "", st)


@pytest.mark.parametrize("as_text", [False, True])
def test_skins_and_clips(tmp_path, as_text):
    f = Fbx()
    bones, layer = arm(f)
    n = f.move(layer, bones[1], "Lcl Rotation", (0, 0, 0))
    f.curve(n, "Z", [1, 2], [0, 90])
    n = f.move(layer, bones[0], "Lcl Translation", (0, 7, 0))
    f.curve(n, "X", [1, 1.5, 2], [0, 1, 5], how=2)                       # (by steps; and y, with no curve, is 7)
    s = modelin.read(f.save(tmp_path / "a.fbx", as_text))
    joints, back = s.skins[0]
    clip = s.clips["bend"]
    assert math.isclose(clip.length, 1.0) and len(joints) == 4
    me = next(n for n in s.nodes if n.prims)
    q = me.prims[0]

    def skinned(t, c=clip):
        W = s.worlds(c, t)
        M = np.einsum("nk,nkij->nij", q.weights, np.stack([W[j] @ b for j, b in zip(joints, back)])[q.joints])
        return np.einsum("nij,nj->ni", M, np.c_[q.pos, np.ones(len(q.pos))])[:, :3]
    assert np.allclose(skinned(0, None), q.pos)
    top = q.pos[:, 1] > 2.9
    assert np.allclose(skinned(0.25)[top].mean(0)[2], 0) and np.allclose(skinned(0)[q.pos[:, 1] < .9] - q.pos[
        q.pos[:, 1] < .9], (0, 7, 0))
    assert np.allclose(skinned(0.6)[0] - skinned(0)[0], (1, 0, 0))
    assert np.allclose(skinned(1.0)[top].mean(0), (5 - 2, 8, 0), atol=1e-6)
    r = convert.convert(str(tmp_path / "a.fbx"))
    assert r.worst < 0.02 and set(r.clips) == {"bend"}


def test_curves(tmp_path):
    f = Fbx()
    m, _ = box(f)
    la = f.add("AnimationLayer", "l", "", f.add("AnimationStack", "go"))
    n = f.move(la, m, "Lcl Translation", (0, 0, 0))
    f.curve(n, "X", [0, 1], [0, 1], slopes=[0.0, 0.0])
    f.curve(n, "Y", [0, 1], [0, 1])
    f.curve(n, "Z", [0, 1], [0, 1], slopes=[-3.0, 2.0])
    for as_text in (False, True):
        s = modelin.read(f.save(tmp_path / "a.fbx", as_text))
        got = np.array([s.worlds(s.clips["go"], t)[0][:3, 3] for t in (0.0, 0.25, 0.5, 1.0, 3.0)])
        t = np.array([0, 0.25, 0.5, 1, 1])
        bent = (t ** 3 - 2 * t ** 2 + t) * -3 + 3 * t ** 2 - 2 * t ** 3 + (t ** 3 - t ** 2) * 2
        assert np.allclose(got, np.stack([3 * t ** 2 - 2 * t ** 3, t, bent], 1), atol=1e-3), as_text


def test_what_stays_behind(tmp_path):
    f = Fbx()
    box(f, "seen")
    box(f, "hidden", None, Visibility=0.0)
    lod = f.model("lod", None, "LodGroup")
    for k in range(3):
        box(f, f"lod{k}", lod, Lcl_Translation=(float(k), 0.0, 0.0))
    s = modelin.read(f.save(tmp_path / "a.fbx"))
    assert {n.name for n in s.nodes if n.prims} == {"seen", "lod0"}
    assert any("hidden" in n for n in s.notes) and any("nearest" in n for n in s.notes)


def test_mirrored_parts_face_out(tmp_path):
    f = Fbx()
    box(f, "box", None, Lcl_Scaling=(-1.0, 1.0, 1.0), Lcl_Translation=(2.0, 0.0, 0.0))
    r = convert.convert(f.save(tmp_path / "a.fbx"))
    a = made.load(r.path).solid().arrays()
    t = np.asarray(a["pos"]).reshape(-1, 3)[np.asarray(a["idx"]).reshape(-1, 3)].astype(float)
    t -= np.asarray(a["pos"]).reshape(-1, 3).mean(0)
    assert np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0


def test_broken_files_only_say_so(tmp_path):
    f = Fbx()
    arm(f)
    for as_text in (False, True):
        good = text(f.top()) if as_text else binary(f.top())
        rng = np.random.default_rng(3)
        tried = [good[:k] for k in range(0, len(good), max(1, len(good) // 60))]
        for _ in range(150):
            b = bytearray(good)
            for k in rng.integers(0, len(b), 4):
                b[k] = rng.integers(0, 256)
            tried.append(bytes(b))
        fine = 0
        for data in tried:
            p = tmp_path / "b.fbx"
            p.write_bytes(data)
            try:
                modelin.read(str(p))
                fine += 1
            except modelin.ModelError:
                pass
        assert fine < len(tried)


def test_files_that_mean_harm(tmp_path):
    def read(data):
        p = tmp_path / "h.fbx"
        p.write_bytes(data)
        t = time.perf_counter()
        try:
            return modelin.read(str(p))
        finally:
            assert time.perf_counter() - t < 5
    f = Fbx()
    m, g = box(f)
    bomb = b"d" + struct.pack("<III", 1 << 28, 1, 0)
    squeezed = zlib.compress(bytes(1 << 26))
    for many in (1 << 28, 3):                            # (it says too much is in it; or too little, for what's in it)
        raw = bomb[:1] + struct.pack("<III", many, 1, len(squeezed)) + squeezed
        name = b"Vertices"
        at = 27 + 13 + len(name) + len(raw)
        data = fbxin.MAGIC + b"\x1a\0" + struct.pack("<I", 7400) + struct.pack("<IIIB", at, 1, len(raw), 8) + name + raw
        with pytest.raises(modelin.ModelError):
            read(data + b"\0" * 13)
    deep = b"FBXHeaderExtension: {\n}\n" + b"a1: {\n" * 100000
    with pytest.raises(modelin.ModelError):
        read(deep)
    old = bytearray(binary(f.top()))
    old[23:27] = struct.pack("<I", 6100)
    with pytest.raises(modelin.ModelError, match="Blender"):
        read(bytes(old))
    a = f.model("a")                                     # (each in the other, and one in itself)
    b = f.model("b", a)
    f.join(a, b)
    f.join(b, b)
    s = read(binary(f.top()))
    assert len(s.worlds()) == 3
