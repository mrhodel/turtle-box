"""Can each part print as it lies on the bed, without supports? (Copied from Homebody's printable.py, 2026-12-19, not
imported: written there after a first print came out as spaghetti.)

    .venv/bin/python printable.py      -> every exported STL, its layers and its worst overhangs

Slices each STL (as exported: on the bed) into 0.2 mm layers, keeps of each what a 0.42 mm line can print, and compares
each layer with the one below. Wherever a layer reaches more than ALLOW past the layer below it, that region prints
over air:
  - an island with nothing printed below it (above the first layer): spaghetti, always;
  - a bridge, where every line across it in some direction starts and ends on something: fine up to BRIDGE across;
  - otherwise an overhang, held at one edge only: fails if it reaches more than REACH out in one layer.
A part must also be one body: `bodies` counts the STL's separate shells.
"""

import math
import pathlib
import struct

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon
from shapely.ops import polylabel

ROOT = pathlib.Path(__file__).parent
LAYER = 0.2
ALLOW = LAYER * math.tan(math.radians(50))     # 0.24: what a layer may reach past the one below (a 50 deg overhang)
REACH = 1.0                                    # a one-sided overhang may reach this far in one layer
BRIDGE = 16.0                                  # a bridge may span this far
MIN_AREA = 0.3                                 # mm2: smaller is the slicer's noise
LINE = 0.42                                    # the slicer's line width: anything narrower is not printed


def read_stl(path) -> np.ndarray:
    """(n, 3, 3) triangles from a binary STL."""
    b = pathlib.Path(path).read_bytes()
    n = struct.unpack("<I", b[80:84])[0]
    rec = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    return np.frombuffer(b, dtype=rec, count=n, offset=84)["v"].astype(np.float64)


def bodies(tri: np.ndarray) -> list[float]:
    """The volume of each separate shell of the mesh, largest first (shells joined by any shared corner are one). A
    hollow inside a part is a shell too, with a negative volume: none of ours has one."""
    pts, idx = np.unique(np.round(tri.reshape(-1, 3), 4), axis=0, return_inverse=True)
    idx = idx.reshape(-1, 3)
    root = np.arange(len(pts))

    def find(i):
        while root[i] != i:
            root[i] = root[root[i]]
            i = root[i]
        return i
    for a, b, c in idx:
        ra, rb, rc = find(a), find(b), find(c)
        root[rb] = ra
        root[find(rc)] = ra
    vol = {}
    signed = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])) / 6.0
    for k, (a, _, _) in enumerate(idx):
        r = find(a)
        vol[r] = vol.get(r, 0.0) + signed[k]
    return sorted((round(float(v), 1) for v in vol.values()), reverse=True)


def section(tri: np.ndarray, z: float):
    """The solid's cross-section at height z, as a shapely (Multi)Polygon."""
    zs = tri[:, :, 2]
    hit = tri[(zs.min(axis=1) < z) & (zs.max(axis=1) > z)]
    if not len(hit):
        return Polygon()
    pts = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, c = hit[:, i], hit[:, j]
        # the same edge from both its triangles gives the same point: order its ends the same way first
        swap = (a[:, 2] > c[:, 2]) | ((a[:, 2] == c[:, 2]) & (a[:, 0] > c[:, 0]))
        lo, hi = np.where(swap[:, None], c, a), np.where(swap[:, None], a, c)
        cross = (lo[:, 2] < z) & (hi[:, 2] > z)
        t = np.where(cross, (z - lo[:, 2]) / np.where(cross, hi[:, 2] - lo[:, 2], 1.0), 0.0)
        p = lo[:, :2] + t[:, None] * (hi[:, :2] - lo[:, :2])
        pts.append((cross, np.round(p, 6)))
    segs = []
    for k in range(len(hit)):
        e = [tuple(p[k]) for cross, p in pts if cross[k]]
        if len(e) == 2 and e[0] != e[1]:
            segs.append(e)
    faces = shapely.polygonize([LineString(s) for s in segs])
    out = Polygon()
    for f in shapely.get_parts(faces):           # even-odd: holes are faces too
        out = out.symmetric_difference(Polygon(f.exterior))
    return out.buffer(0)


def printed(layer):
    """What the slicer can lay down: nothing narrower than a line (an opening by half a line)."""
    return layer.buffer(-LINE / 2).buffer(LINE / 2)


def _reach(region, below) -> float:
    """How far the region reaches from the layer below: its farthest point."""
    rings = [region.exterior] + list(region.interiors)
    far = max(below.distance(shapely.Point(q)) for r in rings for q in r.segmentize(0.2).coords)
    # the middle of a region can be farther than its edge (a disc over a hole): its pole of inaccessibility
    return max(far, below.distance(polylabel(region, tolerance=0.05)))


def _bridge(region, held) -> float | None:
    """A bridge: some direction in which (nearly) every line across the region starts and ends on an edge that rests
    on the layer below. Its span in the best such direction, or None. A ring round a hole is not one: every line
    across it ends at the hole. A line held at one end only still counts if it is no longer than REACH (2026-12-16: the
    1.8 mm strip that closes a pin hole's roof, bitten by the keeper's hole, was called an overhang)."""
    zone = held.buffer(0.15)
    x0, y0, x1, y1 = region.bounds
    cx, cy, half = (x0 + x1) / 2, (y0 + y1) / 2, math.hypot(x1 - x0, y1 - y0) / 2 + 1
    best = None
    for deg in range(0, 180, 15):
        ux, uy = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        total = good = 0
        span = 0.0
        for k in range(-int(half / 0.4), int(half / 0.4) + 1):
            ox, oy = cx - uy * k * 0.4, cy + ux * k * 0.4
            line = LineString([(ox - ux * half, oy - uy * half), (ox + ux * half, oy + uy * half)])
            for c in shapely.get_parts(region.intersection(line)):
                if c.geom_type != "LineString" or c.length < 0.3:
                    continue
                total += 1
                ends = [zone.contains(shapely.Point(c.coords[e])) for e in (0, -1)]
                if all(ends):
                    good += 1
                    span = max(span, c.length)
                elif any(ends) and c.length <= REACH:
                    good += 1                                  # a stub: no longer than a one-sided overhang may be
        if span and good >= 0.9 * total:
            best = span if best is None else min(best, span)
    return best


# A part printed with another's body inside it, in a second filament (TurtleBox, 2026-12-20: the gauge and its
# inlaid flower): its layers are the two together, so the inlay's bed is not a hole in the first layer.
WITH = {"gauge": ["gauge_flower"]}
# A part that prints over supports up to a height: what hangs at or under it is left to the slicer's supports, and
# above it the part must still print as it lies. None now: the lid was one while it printed top up (2026-12-20 to
# 22), its pocket toward the plate.
SUPPORTED = {}


def scan(path) -> dict:
    """Every layer of one STL against the one below: the worst island, overhang and bridge (z, mm or mm2)."""
    path = pathlib.Path(path)
    tri = read_stl(path)
    inlays = [read_stl(path.with_name(f"{n}.stl")) for n in WITH.get(path.stem, [])]
    held_to = SUPPORTED.get(path.stem, 0.0)
    top = tri[:, :, 2].max()
    below = None
    worst = {"island": None, "overhang": (0.0, 0.0), "bridge": (0.0, 0.0), "layers": 0, "bodies": bodies(tri)}
    z = LAYER / 2
    while z < top:
        here = section(tri, z + 1e-4)
        for extra in inlays:
            here = here.union(section(extra, z + 1e-4))
        here = printed(here)
        if below is not None and not here.is_empty and z <= held_to:
            over = here.difference(below.buffer(ALLOW))
            worst["supported"] = max(worst.get("supported", 0.0), round(float(over.area), 0))
        elif below is not None and not here.is_empty:
            for r in shapely.get_parts(here.difference(below.buffer(ALLOW))):
                if r.area < MIN_AREA or r.geom_type != "Polygon":
                    continue
                held = r.boundary.intersection(below.buffer(ALLOW + 0.05))
                if held.length < 0.3:
                    if worst["island"] is None or r.area > worst["island"][1]:
                        worst["island"] = (round(z, 1), round(r.area, 1))
                    continue
                reach = _reach(r, below)
                span = _bridge(r, held) if reach > REACH else None
                key, v = ("bridge", span) if span is not None else ("overhang", reach)
                if v > worst[key][1]:
                    worst[key] = (round(z, 1), round(v, 2))
        below = here
        z += LAYER
        worst["layers"] += 1
    return worst


def verdict(w: dict) -> tuple[bool, str]:
    bad = []
    if len(w.get("bodies", [0])) > 1:
        bad.append(f"{len(w['bodies'])} separate bodies ({', '.join(f'{v:.0f}' for v in w['bodies'])} mm3): one would "
                   f"print loose")
    if w["island"]:
        bad.append(f"an island over air at z {w['island'][0]} ({w['island'][1]} mm2)")
    if w["overhang"][1] > REACH:
        bad.append(f"an overhang reaching {w['overhang'][1]:.1f} mm at z {w['overhang'][0]}")
    if w["bridge"][1] > BRIDGE:
        bad.append(f"a bridge {w['bridge'][1]:.1f} mm across at z {w['bridge'][0]}")
    ok = not bad
    good = f"prints over supports under {w['supported']:.0f} mm2 (its pocket), the rest as it lies" if w.get("supported") \
        else "prints unsupported"
    return ok, good if ok else "; ".join(bad)


def stls() -> list[pathlib.Path]:
    return sorted((ROOT / "export/stl").glob("*.stl"))


if __name__ == "__main__":
    import sys
    import time
    names = sys.argv[1:]
    inlaid = {n: host for host, inside in WITH.items() for n in inside}
    for p in stls():
        if names and p.stem not in names:
            continue
        if p.stem in inlaid:
            w = scan(p)
            one = len(w["bodies"]) == 1
            print(f"{'ok  ' if one else 'FAIL'} {p.stem}: printed inside {inlaid[p.stem]} and checked with it"
                  + ("" if one else f"; {len(w['bodies'])} separate bodies"))
            continue
        t = time.time()
        w = scan(p)
        ok, msg = verdict(w)
        print(f"{'ok  ' if ok else 'FAIL'} {p.stem}: {msg}  "
              f"[worst overhang {w['overhang'][1]:.2f}, bridge {w['bridge'][1]:.1f}; {time.time() - t:.1f} s]")
