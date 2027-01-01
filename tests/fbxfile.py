"""The least there is of an FBX writer (binary and text), for files as other programs make them: see test_fbx.py."""
import struct
import zlib

import numpy as np

from procibattle import fbxin
from procibattle.fbxin import Branch

ROWS = {"f4": b"f", "f8": b"d", "i8": b"l", "i4": b"i"}


def _value(v, squeeze):
    if isinstance(v, np.ndarray):
        raw = v.tobytes()
        packed = zlib.compress(raw) if squeeze else raw
        return ROWS[v.dtype.str[1:]] + struct.pack("<III", len(v), squeeze, len(packed)) + packed
    if isinstance(v, bool):
        return b"C" + struct.pack("<?", v)
    if isinstance(v, int):
        return b"L" + struct.pack("<q", v)
    if isinstance(v, float):
        return b"D" + struct.pack("<d", v)
    raw = v.encode() if isinstance(v, str) else v
    return (b"S" if isinstance(v, str) else b"R") + struct.pack("<I", len(raw)) + raw


def binary(top, version=7400, squeeze=True):
    head = struct.Struct("<QQQB" if version >= 7500 else "<IIIB")
    none = b"\0" * head.size

    def put(b, at):
        name, values = b.name.encode(), b"".join(_value(v, squeeze) for v in b.values)
        out = name + values
        at += head.size
        inner = b""
        for c in b.inner:
            inner += put(c, at + len(out) + len(inner))
        if b.inner:
            inner += none
        return head.pack(at + len(out) + len(inner), len(b.values), len(values), len(name)) + out + inner
    data = fbxin.MAGIC + b"\x1a\0" + struct.pack("<I", version)
    for b in top.inner:
        data += put(b, len(data))
    return data + none


def text(top, version=7400):
    out = [f"; FBX {version / 1000:.1f} project file", "; ----------", ""]

    def put(b, deep):
        tab, rows, row = "\t" * deep, [], None
        for v in b.values:
            if isinstance(v, np.ndarray):
                row = v
            elif isinstance(v, str):
                name, kind = (v.split("\0\1") + [None])[:2]
                rows.append('"' + (f"{kind}::{name}" if kind else v).replace('"', "&quot;") + '"')
            else:
                rows.append(str(int(v)) if isinstance(v, bool) else repr(v))
        if row is not None:
            row = [repr(q) for q in row.tolist()]
            if b.name == "KeyAttrDataFloat":             # (in text it's their bits, as whole numbers)
                row = [str(k) for k in b.values[0].view("<i4").tolist()]
            out.extend([f"{tab}{b.name}: *{len(row)} {{", f"{tab}\ta: " + ",".join(row), tab + "} "])
        elif b.inner or not b.values:
            out.append(f"{tab}{b.name}: {', '.join(rows)} {{")
            for c in b.inner:
                put(c, deep + 1)
            out.append(tab + "}")
        else:
            out.append(f"{tab}{b.name}: {','.join(rows)}")
    for b in top.inner:
        put(b, 0)
    return "\n".join(out).encode()


def told(**props):
    """A Properties70: names with _ for spaces."""
    rows = []
    for k, v in props.items():
        v = list(v) if isinstance(v, (tuple, list)) else [v]
        kind = "KString" if isinstance(v[0], str) else "int" if isinstance(v[0], int) else \
            "Vector3D" if len(v) == 3 else "double"
        rows.append(Branch("P", [k.replace("_", " ") if k.startswith("Lcl") else k, kind, "", "A", *v]))
    return Branch("Properties70", [], rows)


class Fbx:
    def __init__(self, version=7400, creator="a test", **settings):
        self.version, self.objects, self.joined, self.n = version, Branch("Objects"), Branch("Connections"), 1000
        self.settings = {"UpAxis": 1, "UpAxisSign": 1, "FrontAxis": 2, "FrontAxisSign": 1, "CoordAxis": 0,
                         "CoordAxisSign": 1, "UnitScaleFactor": 100.0, **settings}
        self.creator, self.usual = creator, {}

    def add(self, kind, name="", what="", to=None, prop=None, inner=(), values=None, **props):
        """An object, joined to another. Returns its number."""
        self.n += 1
        label = {"Model": "Model", "AnimationStack": "AnimStack", "AnimationLayer": "AnimLayer",
                 "AnimationCurveNode": "AnimCurveNode", "AnimationCurve": "AnimCurve", "Deformer": "Deformer",
                 }.get(kind, kind)
        rows = ([told(**props)] if props else []) + list(inner)
        self.objects.inner.append(Branch(kind, [self.n, f"{name}\0\1{label}", what], rows))
        self.join(self.n, to or 0, prop)
        return self.n

    def join(self, a, b, prop=None):
        self.joined.inner.append(Branch("C", ["OO", a, b] if prop is None else ["OP", a, b, prop]))

    def model(self, name, parent=None, what="Null", **props):
        return self.add("Model", name, what, parent, None, [Branch("Version", [232]), Branch("Shading", [True]),
                                                            Branch("Culling", ["CullingOff"])], **props)

    def mesh(self, model, points, faces, *layers, **props):
        idx = []
        for f in faces:
            idx += [*f[:-1], ~f[-1]]
        rows = [Branch("Vertices", [np.asarray(points, float).ravel()]),
                Branch("PolygonVertexIndex", [np.array(idx, "<i4")]), Branch("GeometryVersion", [124]), *layers]
        rows.append(Branch("Layer", [0], [Branch("Version", [100])] + [
            Branch("LayerElement", [], [Branch("Type", [r.name]), Branch("TypedIndex", [0])]) for r in layers]))
        return self.add("Geometry", "", "Mesh", model, None, rows, **props)

    @staticmethod
    def layer(kind, data, rows, how, index=None, to=None, name=""):
        """LayerElementUV and the like."""
        inner = [Branch("Version", [101]), Branch("Name", [name]), Branch("MappingInformationType", [how]),
                 Branch("ReferenceInformationType", ["Direct" if to is None else "IndexToDirect"]),
                 Branch(data, [np.asarray(rows)])]
        if to is not None and index:
            inner.append(Branch(index, [np.asarray(to, "<i4")]))
        return Branch("LayerElement" + kind, [0], inner)

    def curve(self, node, axis, times, values, how=4, slopes=None):
        n = len(times)
        if slopes is None:
            flags, data, many = [how], [0.0] * 4, [n]
        else:
            flags, many = [8 | 0x400] * n, [1] * n
            data = np.array([[slopes[k], slopes[min(k + 1, n - 1)], 0, 0] for k in range(n)]).ravel()
            packed = np.array([int(0.3333 * 9999) | int(0.3333 * 9999) << 16], "<u4").view("<f4")[0]
            data = data.astype("<f4")
            data[2::4] = packed
        return self.add("AnimationCurve", "", "", node, "d|" + axis, [
            Branch("Default", [float(values[0])]), Branch("KeyVer", [4009]),
            Branch("KeyTime", [(np.asarray(times) * fbxin.SECOND).astype("<i8")]),
            Branch("KeyValueFloat", [np.asarray(values, "<f4")]), Branch("KeyAttrFlags", [np.array(flags, "<i4")]),
            Branch("KeyAttrDataFloat", [np.array(data, "<f4")]), Branch("KeyAttrRefCount", [np.array(many, "<i4")])])

    def move(self, layer, model, path, usual):
        """A curve node: for curve()."""
        kind = {"Lcl Translation": "T", "Lcl Rotation": "R", "Lcl Scaling": "S"}[path]
        n = self.add("AnimationCurveNode", kind, "", layer, None, **{"d|" + a: float(v) for a, v in zip("XYZ", usual)})
        self.join(n, model, path)
        return n

    def top(self):
        count = {}
        for b in self.objects.inner:
            count[b.name] = count.get(b.name, 0) + 1
        kinds = [Branch("ObjectType", [k], [Branch("Count", [n])] + (
            [Branch("PropertyTemplate", ["Fbx"], [told(**self.usual[k])])] if k in self.usual else []))
            for k, n in count.items()]
        return Branch("", [], [
            Branch("FBXHeaderExtension", [], [Branch("FBXHeaderVersion", [1003]), Branch("FBXVersion", [self.version]),
                                              Branch("Creator", [self.creator])]),
            Branch("GlobalSettings", [], [Branch("Version", [1000]), told(**self.settings)]),
            Branch("Definitions", [], [Branch("Version", [100]), *kinds]), self.objects, self.joined])

    def save(self, path, as_text=False, **how):
        with open(path, "wb") as f:
            f.write(text(self.top(), self.version) if as_text else binary(self.top(), self.version, **how))
        return str(path)
