"""The turtle's size, outlines and colours, read from its MakerWorld 3mf (in memory: the file is never copied here).

    .venv/bin/python turtle.py [path-to-3mf]   -> export/turtle/outlines.json (size and three outlines: kept)
                                                  scratch/turtle_cloud.npz (points for the renders: not kept)

The turtle stands as it does in the box: x across, +y its nose (the box's front), z up from its feet. In the file its
nose is toward -y, so it is turned half round about z.
"""

import json
import os
import pathlib
import re
import sys
import zipfile

import numpy as np
import shapely
from shapely.geometry import Polygon

import params as P

HERE = pathlib.Path(__file__).parent
OUT = HERE / "export" / "turtle" / "outlines.json"
CLOUD = HERE / "scratch" / "turtle_cloud.npz"
CELL = 0.4

# The file's nine filaments (four of them blends that grade with height), as colours for the renders. The gradients
# are read off Mike's photo of the printed turtle, not from the file's curves.
PLAIN = {1: "#141414", 2: "#FFFFFF", 3: "#EC1C8C", 4: "#F4EE2A", 5: "#0086D6", 7: "#3F6A2A", 9: "#3F6A2A"}
GRADED = {6: ("#C04CC0", "#6E6CD0"),          # the shell: magenta-violet low, blue-violet high
          8: ("#12B4DC", "#6FD44A")}          # the body: cyan low, green high


def _rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0


def _state(code: str) -> int:
    """The filament a painted triangle carries (Bambu's paint_color: nibbles from the string's end; a triangle that
    is split takes its first leaf's)."""
    nib = [int(c, 16) for c in reversed(code)]
    i = 0
    while i < len(nib):
        n = nib[i]
        i += 1
        if n & 3:                     # split: its children follow; take the first leaf met
            continue
        s = n >> 2
        if s == 3 and i < len(nib):
            s = 3 + nib[i]
        return s
    return 0


def read(path):
    """Vertices (N, 3) in mm as printed and placed for the box, triangles (M, 3), and each triangle's filament."""
    z = zipfile.ZipFile(os.path.expanduser(path))
    name = next(n for n in z.namelist() if n.startswith("3D/Objects/") and n.endswith(".model"))
    vp = re.compile(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"')
    tp = re.compile(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"(?: paint_color="([0-9A-F]+)")?')
    V, T, C = [], [], []
    codes = {}
    with z.open(name) as f:
        tail = b""
        while True:
            b = f.read(1 << 24)
            if not b:
                break
            b = tail + b
            k = b.rfind(b"\n")
            tail, b = b[k + 1:], b[:k + 1]
            v = vp.findall(b)
            if v:
                V.append(np.array(v, dtype=float))
            t = tp.findall(b)
            if t:
                T.append(np.array([x[:3] for x in t], dtype=np.int64))
                for x in t:
                    c = x[3].decode()
                    if c not in codes:
                        codes[c] = _state(c) if c else 0
                C.append(np.array([codes[x[3].decode()] for x in t], dtype=np.int16))
    V = np.concatenate(V) * P.TURTLE["scale"]
    V[:, :2] *= -1                                         # half a turn about z: the nose to +y
    V[:, 0] -= (V[:, 0].min() + V[:, 0].max()) / 2
    V[:, 1] -= (V[:, 1].min() + V[:, 1].max()) / 2
    V[:, 2] -= V[:, 2].min()
    return V, np.concatenate(T), np.concatenate(C)


def outline(a, b):
    """The silhouette of the points (a, b) as rings: the largest piece, its holes kept."""
    ij = np.unique(np.stack([np.floor(a / CELL), np.floor(b / CELL)], axis=1).astype(int), axis=0)
    cells = shapely.box(ij[:, 0] * CELL, ij[:, 1] * CELL, (ij[:, 0] + 1) * CELL, (ij[:, 1] + 1) * CELL)
    g = shapely.unary_union(cells).buffer(0.6).buffer(-0.6).simplify(0.12)
    if g.geom_type == "MultiPolygon":
        g = max(g.geoms, key=lambda p: p.area)
    holes = [h for h in g.interiors if Polygon(h).area > 2.0]
    return {"outer": np.round(np.array(g.exterior.coords), 2).tolist(),
            "holes": [np.round(np.array(h.coords), 2).tolist() for h in holes]}


def main(path=None):
    path = path or P.TURTLE["file"]
    V, T, C = read(path)
    size = (V.max(0) - V.min(0)).round(2).tolist()
    out = {"source": os.path.basename(os.path.expanduser(path)), "size_xyz": size,
           "side": outline(V[:, 1], V[:, 2]), "front": outline(V[:, 0], V[:, 2]), "top": outline(V[:, 0], V[:, 1])}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out))
    # the cloud: each triangle's middle, its normal and its colour
    A, B, D = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    mid = (A + B + D) / 3
    n = np.cross(B - A, D - A)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    col = np.tile(_rgb(GRADED[8][1]), (len(T), 1))
    for k, h in PLAIN.items():
        col[C == k] = _rgb(h)
    t = np.clip(mid[:, 2] / size[2], 0, 1)[:, None]
    for k, (lo, hi) in GRADED.items():
        m = C == k
        col[m] = (_rgb(lo) * (1 - t) + _rgb(hi) * t)[m]
    CLOUD.parent.mkdir(exist_ok=True)
    np.savez_compressed(CLOUD, p=mid.astype(np.float32), n=n.astype(np.float32), c=col.astype(np.float32))
    used = {int(k): int((C == k).sum()) for k in np.unique(C)}
    print(f"turtle: {size[0]} x {size[1]} x {size[2]} mm, {len(V)} vertices, {len(T)} triangles, filaments {used}")
    return out


def outlines():
    return json.loads(OUT.read_text())


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
