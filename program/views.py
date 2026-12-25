"""The concept drawings: export/views/*.png.

    .venv/bin/python views.py            -> all of them
    .venv/bin/python views.py sections   -> one kind (sections, renders, mirror, carving, box)

Each concept gets a side view at three lid angles (drawn from linkage.py's positions, the mechanism over a section
through the box's middle) and three shaded pictures. Look at each before it goes out.
"""

import math
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon as Patch
from PIL import Image
from shapely.geometry import Polygon

import concepts as C
import linkage as L
import params as P
import render as R
import turtle as T

HERE = pathlib.Path(__file__).parent
OUT = HERE / "export" / "views"
INK = "#3a2c20"
BROWN, BROWN_CUT, DARK, INSIDE = "#d6b385", "#b8946a", "#2e2e33", "#44444b"     # the box's Wood (the name is older), cut, the black parts, the floor
GEAR, ROD, CAP = "#3b3b42", "#6a6a74", "#f4f2ec"
TURTLE, TURTLE_EDGE = "#9bd98a", "#3f7f3a"
GLASS = "#5b9bd5"
NAMES = {"gears": "Gears", "rods": "Side rods", "chest": "Chest"}

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.edgecolor": INK})


def save(fig, stem, dpi=150):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{stem}.png", dpi=dpi, facecolor="white")
    plt.close(fig)
    print("wrote", OUT / f"{stem}.png")


def fill(ax, geom, fc, ec=INK, lw=0.8, alpha=1.0, z=2):
    """A shapely polygon (or several), its holes left open."""
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path
    for g in getattr(geom, "geoms", [geom]):
        if g.is_empty:
            continue
        verts, codes = [], []
        for ring in [g.exterior] + list(g.interiors):
            xy = np.array(ring.coords)
            verts += xy.tolist()
            codes += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(verts, codes), fc=fc, ec=ec, lw=lw, alpha=alpha, zorder=z))


def poly(ax, pts, fc, ec=INK, lw=0.8, alpha=1.0, z=3):
    ax.add_patch(Patch(np.array(pts), closed=True, fc=fc, ec=ec, lw=lw, alpha=alpha, zorder=z))


def note(ax, text, xy, xytext, ha="left"):
    ax.annotate(text, xy=xy, xytext=xytext, ha=ha, va="center", fontsize=8, zorder=9,
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.6, shrinkA=1, shrinkB=1))


def dim_v(ax, y, z0, z1, text, ha="left"):
    ax.annotate("", xy=(y, z0), xytext=(y, z1), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.7), zorder=9)
    ax.text(y + (2 if ha == "left" else -2), (z0 + z1) / 2, text, ha=ha, va="center", fontsize=8, zorder=9)


def dim_h(ax, z, y0, y1, text):
    ax.annotate("", xy=(y0, z), xytext=(y1, z), arrowprops=dict(arrowstyle="<->", color=INK, lw=0.7), zorder=9)
    ax.text((y0 + y1) / 2, z - 3, text, ha="center", va="top", fontsize=8, zorder=9)


# -- the side views ----------------------------------------------------------------------------------------------------

def side(ax, name, deg, labels=False):
    s = C.state(name, deg)
    c, d = s["c"], s["drive"]
    ax.plot([-70, c["depth"] + 40], [0, 0], color=INK, lw=1.0, zorder=1)
    ax.add_patch(plt.Rectangle((P.WALL, P.BASE), c["depth"] - 2 * P.WALL, c["rim"] - P.BASE, fc="#fbf6ee", ec="none",
                               zorder=1))
    fill(ax, L.body_section(c), BROWN_CUT)
    fill(ax, L.lid_at(c, s["lid"]), BROWN_CUT)
    m0, m1 = L.mirror_at(c, s["lid"])
    ax.plot([m0[0], m1[0]], [m0[1], m1[1]], color=GLASS, lw=2.6, solid_capstyle="butt", zorder=4)
    py, pz = s["plate"]
    ax.add_patch(plt.Rectangle((py, pz), c["plate_len"], P.PLATE, fc=INSIDE, ec=INK, lw=0.8, zorder=3))
    r = P.PLATE_W / 2 - 2
    ax.add_patch(plt.Rectangle((s["turtle_y"] - r, pz + P.PLATE), 2 * r, P.TABLE, fc=INSIDE, ec=INK, lw=0.8, zorder=3))
    fill(ax, L.placed(L.turtle_poly(), c, s["rise"], s["sway"]), TURTLE, ec=TURTLE_EDGE, lw=1.0, z=3)
    for piv, pin in zip(s["pivots"], s["pins"]):                       # the arms, inside the wall
        poly(ax, C.bar_pts(piv, pin, C.ARM_W), DARK, alpha=0.45, lw=0.6, z=5)
        ax.plot(*piv, "o", ms=3.5, mfc="white", mec=INK, mew=0.8, zorder=7)
        ax.plot(*pin, "o", ms=3.0, mfc=INK, mec=INK, zorder=7)
    if "lugs" in s:                                                    # the chosen box: the lugs and the coupling bar
        for piv, lug in zip(s["pivots"], s["lugs"]):
            poly(ax, C.bar_pts(piv, lug, C.ARM_W), DARK, alpha=0.45, lw=0.6, z=5)
        poly(ax, C.bar_pts(s["lugs"][0], s["lugs"][1], 8.0), ROD, alpha=0.7, lw=0.6, z=5.5)
        for lug in s["lugs"]:
            ax.plot(*lug, "o", ms=3.0, mfc=INK, mec=INK, zorder=7)
    h = c["hinge"]
    ax.plot(*h, "o", ms=5, mfc="white", mec=INK, mew=1.0, zorder=8)
    ax.plot(*h, "+", ms=5, mec=INK, mew=0.8, zorder=8)
    if d["kind"] == "rods":
        poly(ax, C.bar_pts(s["A"], s["B"], C.CRANK_W), DARK, z=6)
        poly(ax, C.bar_pts(s["C"], s["B"], C.ROD_W), GEAR, z=6)
        for q in (s["A"], s["B"], s["C"]):
            ax.plot(*q, "o", ms=3.5, mfc=CAP, mec=INK, mew=0.7, zorder=8)
    elif d["kind"] == "stay":
        poly(ax, C.bar_pts(s["C"], s["B"], 8.0), GEAR, alpha=0.8, z=6)
        for q in (s["B"], s["C"]):
            ax.plot(*q, "o", ms=3.5, mfc=CAP, mec=INK, mew=0.7, zorder=8)
    else:
        for shp, cen in zip(C.gear_shapes(s), s["gears"]["centres"]):
            fill(ax, shp, GEAR, lw=0.5, z=6)
            ax.plot(*cen, "o", ms=3.0, mfc=CAP, mec=INK, mew=0.6, zorder=8)
        poly(ax, C.bar_pts(s["A"], s["B"], C.CRANK_W), DARK, z=7)
        poly(ax, C.bar_pts(s["C"], s["B"], C.ROD_W), ROD, z=7.5)
        for q in (s["A"], s["B"], s["C"]):
            ax.plot(*q, "o", ms=3.5, mfc=CAP, mec=INK, mew=0.7, zorder=8)
    ax.set_aspect("equal")
    ax.axis("off")
    return s


XLIM, YLIM = (-150, 246), (-16, 266)


def sections_sheet(name):
    c, drive = L.concepts()[name]
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 3.72))
    fig.subplots_adjust(left=0.005, right=0.995, top=0.86, bottom=0.0, wspace=0.0)
    for ax, deg in zip(axes, (0.0, c["lid_open"] / 2, c["lid_open"])):
        s = side(ax, name, deg)
        ax.set_xlim(*XLIM)
        ax.set_ylim(*YLIM)
        if deg == 0:
            title = "Lid shut"
        elif deg < c["lid_open"]:
            title = f"Lid at {deg:.0f}\N{DEGREE SIGN}: floor up {s['rise']:.0f} mm, {-s['sway']:.0f} mm rearward"
        else:
            title = f"Open, {deg:.0f}\N{DEGREE SIGN}: floor up {s['rise']:.0f} mm, feet at the rim"
        ax.set_title(title, fontsize=10, loc="left", x=0.04, y=0.93)
    a0, a1, a2 = axes
    dim_h(a0, -3, 0, c["depth"], f"{c['depth']:.0f}")
    dim_v(a0, c["depth"] + 8, 0, c["height"], f"{c['height']:.0f}")
    s0, s1, s2 = (C.state(name, d) for d in (0.0, c["lid_open"] / 2, c["lid_open"]))
    note(a0, "front", (c["depth"], c["rim"] * 0.3), (c["depth"] + 14, c["rim"] * 0.3))
    note(a0, "hinge", c["hinge"], (-70, c["hinge"][1] + 30), ha="left")
    note(a0, "mirror, in the lid", (c["turtle_y"], c["rim"] + c["lid_depth"]), (30, c["height"] + 34))
    note(a0, "floor and\nturntable", (c["plate_rear"] + 30, P.BASE + P.PLATE + 1), (-140, 40 if "lugs" not in s0 else 22))
    if drive["kind"] == "rods":
        note(a1, "pin in the\nlid's edge", s1["C"], (-140, s1["C"][1] + 60))
        mid = (np.array(s1["C"]) + np.array(s1["B"])) / 2
        note(a1, "rod, outside\nthe wall", mid, (-140, 30))
        note(a1, "crank on the rear\narm's shaft", s1["A"], (c["depth"] + 14, 26))
        note(a1, "two arms a side,\ninside the wall", (np.array(s1["pins"][1]) + s1["pivots"][1]) / 2, (c["depth"] + 14, 76))
        note(a2, "rod and lid pin in\nline with the hinge:\nthe floor's weight\ncannot shut the lid",
             np.array(s2["C"]) * 0.7 + np.array(s2["B"]) * 0.3, (-146, 36))
        dim_v(a2, c["depth"] + 8, P.FEET_SHUT, P.FEET_SHUT + s2["rise"], f"{s2['rise']:.0f}")
    elif drive["kind"] == "geared":
        g = s1["gears"]
        note(a0, "rail", (c["rail"] / 2, c["rim"] - 2), (-70, c["rim"] - 14))
        note(a0, "coupling bar between\nthe arms' lugs", (s0["lugs"][0][0] + 8, s0["lugs"][0][1]), (-146, 60))
        note(a1, "toothed quadrant\non the lid", np.array(g["centres"][0]) + (10, -14), (-146, 70))
        note(a1, "three idlers", np.array(g["centres"][2]) + (-16, -12), (-140, 34))
        note(a1, "crank wheel", np.array(g["centres"][4]) + (4, -16), (c["depth"] + 16, 6))
        note(a1, "rod", (np.array(s1["C"]) + np.array(s1["B"])) / 2, (c["depth"] + 16, 30))
        note(a1, "crank on the front\narm's shaft", s1["A"], (c["depth"] + 16, 62))
        note(a2, "the rod has passed the\nwheel's centre line: the\nfloor's weight holds the\nlid against its stop",
             (np.array(s2["C"]) + np.array(s2["B"])) / 2 + (-3, -4), (-146, 22))
        dim_v(a2, c["depth"] + 8, P.FEET_SHUT, P.FEET_SHUT + s2["rise"], f"{s2['rise']:.0f}")
    else:
        note(a1, "stay, inside: a lug in the\nlid to the floor's rear pin", (np.array(s1["C"]) + np.array(s1["B"])) / 2,
             (c["depth"] + 14, 22))
        note(a1, "tall lid", L.rot((c["depth"] * 0.8, c["height"] - 3), c["hinge"], math.radians(s1["lid"])),
             (c["depth"] + 14, 190))
        note(a2, "the lid's own weight,\nleaning back, holds it open", L.rot((c["depth"] / 2, c["height"]), c["hinge"],
                                                                         math.radians(s2["lid"])), (-146, 232))
        dim_v(a2, c["depth"] + 8, P.FEET_SHUT, P.FEET_SHUT + s2["rise"], f"{s2['rise']:.0f}")
    fig.suptitle(f"{NAMES[name]}: side view, the mechanism drawn over a section through the middle (mm)", fontsize=11,
                 x=0.012, y=0.975, ha="left")
    save(fig, f"section_{name}")


# -- the shaded pictures -----------------------------------------------------------------------------------------------

def cloud_at(at):
    cl = np.load(T.CLOUD)
    k = P.TURTLE["h"] / P.TURTLE["file_size"][2]                    # the file's turtle, grown to the measured height
    return cl["p"].astype(float) * k + np.array(at), cl["n"].astype(float), cl["c"].astype(float)


def frame(sets, az, el, pad=24.0):
    """View limits that hold every part of every state."""
    D, Rt, U = R.basis(az, el)
    xs, ys = [], []
    for parts in sets:
        for solid, _ in parts:
            b = solid.bounding_box()
            for x in (b.min.X, b.max.X):
                for y in (b.min.Y, b.max.Y):
                    for z in (b.min.Z, b.max.Z):
                        v = np.array([x, y, z])
                        xs.append(v @ Rt)
                        ys.append(v @ U)
    return (min(xs) - pad, max(xs) + pad), (min(ys) - pad, max(ys) + pad)


def renders(name, az=32.0, el=25.0, px=3.0):
    c, _ = L.concepts()[name]
    degs = (0.0, c["lid_open"] / 2, c["lid_open"])
    built = [C.build(name, d) for d in degs]
    xlim, ylim = frame([b[0] for b in built], az, el)
    ylim = (ylim[0], ylim[1] + 0)
    imgs = []
    for (parts, at, s), d in zip(built, degs):
        img = R.render(parts, cloud_at(at), az=az, el=el, xlim=xlim, ylim=ylim, px_per_mm=px,
                       shadow_at=(0, c["depth"] / 2, c["width"] * 0.60, c["depth"] * 0.60), mirror=s["mirror"])
        imgs.append(img)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.concatenate(imgs, axis=1)).save(OUT / f"render_{name}.png", optimize=True)
    print("wrote", OUT / f"render_{name}.png", imgs[0].shape)


# -- the mirror's sight lines ------------------------------------------------------------------------------------------

def mirror_sheet(names=("gears",)):
    fig, axes = plt.subplots(1, len(names), figsize=(6.6 * len(names) + 1.2, 4.75), squeeze=False)
    fig.subplots_adjust(left=0.005, right=0.995, top=0.90, bottom=0.0, wspace=0.0)
    for ax, name in zip(axes[0], names):
        c, _ = L.concepts()[name]
        side(ax, name, c["lid_open"])
        sg = L.sight(c, "seated")
        for E, hit, q in sg["rays"][::5]:
            ax.plot([q[0], hit[0], E[0]], [q[1], hit[1], E[1]], color="#c0392b", lw=0.5, alpha=0.75, zorder=8)
        seen = np.array([r[2] for r in sg["rays"]])
        back = np.array(sg["back"])
        ax.plot(back[:, 0], back[:, 1], ".", ms=2.5, color="#888888", zorder=8)
        if len(seen):
            ax.plot(seen[:, 0], seen[:, 1], ".", ms=4, color="#c0392b", zorder=9)
        E = sg["eye"]
        ax.plot(*E, "o", ms=7, mfc=INK, mec=INK, zorder=9)
        ax.text(E[0], E[1] - 14, "eye: 400 mm from the turtle,\n30\N{DEGREE SIGN} above level", ha="center", va="top", fontsize=8)
        ax.set_xlim(-120, 470)
        ax.set_ylim(-14, 372)
        st = L.sight(c, "standing")
        ax.set_title(f"{NAMES[name]}, lid at {c['lid_open']:.0f}\N{DEGREE SIGN}: {sg['share'] * 100:.0f} % of the back's "
                     f"outline seen seated (red), {st['share'] * 100:.0f} % standing", fontsize=10, loc="left", x=0.03)
    save(fig, "mirror")


# -- carving -----------------------------------------------------------------------------------------------------------

def _spiral(cx, cy, r, turns=2.2, hand=1, start=0.0, n=90):
    t = np.linspace(0.15, 1.0, n)
    a = start + hand * 2 * math.pi * turns * t
    return cx + r * t * np.cos(a), cy + r * t * np.sin(a)


def _flower(cx, cy, r, turn=0.0):
    """The shell's five-petal flower: pointed petals, a round middle, a vein down each petal."""
    out = []
    for k in range(5):
        a = turn + 2 * math.pi * k / 5
        t = np.linspace(0, 1, 30)
        half = 0.30 * r * np.sin(math.pi * t) ** 0.8
        along = 0.22 * r + 0.78 * r * t
        d, nrm = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        left = np.outer(along, d) + np.outer(half, nrm)
        right = np.outer(along, d) - np.outer(half, nrm)
        ring = np.vstack([left, right[::-1]])
        out.append((cx + ring[:, 0], cy + ring[:, 1]))
        out.append((cx + np.array([0.3 * r, 0.82 * r]) * d[0], cy + np.array([0.3 * r, 0.82 * r]) * d[1]))
    t = np.linspace(0, 2 * math.pi, 40)
    out.append((cx + 0.2 * r * np.cos(t), cy + 0.2 * r * np.sin(t)))
    return out


def _rrect(x0, y0, x1, y1, r, n=10):
    pts = []
    for (cx, cy), a0 in (((x1 - r, y1 - r), 0), ((x0 + r, y1 - r), 90), ((x0 + r, y0 + r), 180), ((x1 - r, y0 + r), 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(pts[0])
    p = np.array(pts)
    return p[:, 0], p[:, 1]


def _wave_band(x0, x1, z, r, n):
    """A running scroll: n spirals in a row, each one's tail rising as a crest to the next."""
    out = []
    pitch = (x1 - x0 - 2 * r) / (n - 1)
    for k in range(n):
        cx = x0 + r + k * pitch
        out.append(_spiral(cx, z, r, turns=1.75, hand=1, start=-math.pi / 2 - 2 * math.pi * 1.75))
        if k < n - 1:
            t = np.linspace(0, math.pi / 2, 24)
            out.append((cx + (pitch - r) * np.sin(t), z - r * np.cos(t)))
    return out


def carving(kind, w, d, h):
    """Lines to carve (0.6 to 0.8 mm deep, 45 degree sides): on the lid's top (x across, y deep) and on the front
    (x across, z up)."""
    lid, front = [], []
    lid.append(_rrect(-w / 2 + 6, 6, w / 2 - 6, d - 6, 7))
    if kind == "scrolls":
        lid.append(_rrect(-w / 2 + 9, 9, w / 2 - 9, d - 9, 5))
        lid += _flower(0, d / 2, 21, turn=math.pi / 2)
        for k in range(10):
            a = 2 * math.pi * (k + 0.5) / 10
            rx, ry = w / 2 - 24, d / 2 - 24
            lid.append(_spiral(rx * math.cos(a), d / 2 + ry * math.sin(a), 8.5, hand=1 if k % 2 else -1, start=a))
        front += _wave_band(-w / 2 + 8, w / 2 - 8, 22, 8.0, 6)
        front.append(([-w / 2 + 6, w / 2 - 6], [10, 10]))
        front.append(([-w / 2 + 6, w / 2 - 6], [34, 34]))
    elif kind == "scutes":
        t = np.linspace(0, 2 * math.pi, 80)
        ax_, ay_ = w / 2 - 20, d / 2 - 20
        ex = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.7 * ax_
        ey = d / 2 + np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.7 * ay_
        lid.append((ex, ey))
        for k in range(14):                                         # the marginal scutes, round the edge
            a = 2 * math.pi * (k + 0.5) / 14
            ix = np.sign(math.cos(a)) * abs(math.cos(a)) ** 0.7 * ax_
            iy = d / 2 + np.sign(math.sin(a)) * abs(math.sin(a)) ** 0.7 * ay_
            ox, oy = ix * 1.6, d / 2 + (iy - d / 2) * 1.6
            ox, oy = max(-w / 2 + 6, min(w / 2 - 6, ox)), max(6, min(d - 6, oy))
            lid.append(([ix, ox], [iy, oy]))
        hw, hh = 13.0, 13.5                                         # three scutes down the middle
        for j in (-1, 0, 1):
            cy = d / 2 + j * 2 * hh
            lid.append(([-hw, -hw / 2, hw / 2, hw, hw / 2, -hw / 2, -hw], [cy, cy + hh, cy + hh, cy, cy - hh, cy - hh, cy]))
        oval = lambda a: (np.sign(math.cos(a)) * abs(math.cos(a)) ** 0.7 * ax_,
                          d / 2 + np.sign(math.sin(a)) * abs(math.sin(a)) ** 0.7 * ay_)
        for sx in (-1, 1):                                          # the ribs between the side scutes
            for sy in (-1, 1):
                for (px, pz), deg in (((hw / 2, hh), 24.0), ((hw / 2, 3 * hh), 62.0)):
                    ex, ey = oval(math.radians(deg))
                    lid.append(([sx * px, sx * ex], [d / 2 + sy * pz, d / 2 + sy * (ey - d / 2)]))
        front.append(([-w / 2 + 6, w / 2 - 6], [8, 8]))
        front.append(([-w / 2 + 6, w / 2 - 6], [h - 17, h - 17]))
        front += _flower(0, (h - 9) / 2, 13, turn=math.pi / 2)
    else:
        lid += _flower(w / 2 - 26, 26, 12, turn=math.pi / 2)
        front.append(([-w / 2 + 6, w / 2 - 6], [8, 8]))
        front.append(([-w / 2 + 6, w / 2 - 6], [h - 17, h - 17]))
    return lid, front


CARVINGS = {"scrolls": "A  Scrolls and flower", "scutes": "B  Shell", "plain": "C  Plain"}


def _chosen(ax, w, d, h, z0):
    """The chosen look as it is drawn for printing (box.py): the lid and the rail from above, the front below.
    Across the page is the box seen from its front: the page's right is the box's -x."""
    import box as B
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    from matplotlib.patches import PathPatch
    from matplotlib.transforms import Affine2D
    from shapely.geometry import box as rect
    SH = P.SHELL
    line = "#8a6238"

    def top(shp, **kw):                                             # box (x, y) -> page (-x, d - y)
        for g in getattr(shp, "geoms", [shp]):
            xy = np.array(g.exterior.coords)
            ax.add_patch(Patch(np.column_stack([-xy[:, 0], d - xy[:, 1]]), closed=True, **kw))
            for hole in g.interiors:
                xy = np.array(hole.coords)
                ax.add_patch(Patch(np.column_stack([-xy[:, 0], d - xy[:, 1]]), closed=True, fc=BROWN, ec="none", zorder=kw.get("zorder", 2) + 0.1))

    ax.add_patch(plt.Rectangle((-w / 2, 0), w, d, fc=BROWN_CUT, ec=INK, lw=1.0))                 # the rail, lower
    lid = rect(-B.LID_HALF, B.BOX["lid_y0"], B.LID_HALF, d)
    for sx in (1, -1):
        x0, x1 = sorted((sx * B.NOTCH_X, sx * (B.LID_HALF + 1)))
        lid = lid.difference(rect(x0, 0, x1, B.NOTCH_Y))
    top(lid, fc=BROWN, ec=INK, lw=1.0, zorder=2)
    top(B.border_shape(), fc=line, ec="none", zorder=3)
    top(B.plug_shape(), fc=SH["green"], ec="none", zorder=4)
    ax.add_patch(plt.Rectangle((-w / 2, z0), w, h, fc=BROWN, ec=INK, lw=1.0))                   # the front
    ax.plot([-w / 2, w / 2], [z0 + B.BOX["rim"]] * 2, color=INK, lw=0.8)
    for z in SH["lines"]:
        ax.plot([-w / 2 + 6, w / 2 - 6], [z0 + z] * 2, color=line, lw=1.5, solid_capstyle="round")
    tw, th, _ = SH["thumb"]
    ax.add_patch(plt.Rectangle((-tw / 2, z0 + B.BOX["rim"] - th), tw, th, fc=BROWN_CUT, ec=INK, lw=0.6))
    prop = FontProperties(fname=SH["font"])
    for text, (z, size) in zip(P.INSCRIPTION, SH["text"]):
        tp = TextPath((0, 0), text, size=size, prop=prop)
        e = tp.get_extents()
        ax.add_patch(PathPatch(tp, fc=line, ec="none", zorder=3,
                               transform=Affine2D().translate(-(e.x0 + e.x1) / 2, z0 + z - 0.367 * size) + ax.transData))
    ax.annotate(f"the flower: its own part, dark green,\n{SH['flower_up']} mm proud like the words", xy=(B.LID_HALF - SH["flower"][0] + 9, SH["flower"][1] + 8), xytext=(w / 2 - 10, 70),
                fontsize=8, ha="right", arrowprops=dict(arrowstyle="-", color=INK, lw=0.6), zorder=10)
    ax.annotate("the rail (fixed), lower than the lid", xy=(0, d - 7), xytext=(0, d + 15), fontsize=8, ha="center",
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.6), zorder=10)
    ax.annotate("thumb notch", xy=(tw / 2, z0 + B.BOX["rim"] - th / 2), xytext=(w / 2 - 4, z0 + B.BOX["rim"] - 14), fontsize=8, ha="right",
                va="center", arrowprops=dict(arrowstyle="-", color=INK, lw=0.6), zorder=10)


def carving_sheet():
    c = P.geared()
    w, d, h = c["width"], c["depth"], c["height"]
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 7.4))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.01, wspace=0.03)
    for ax, (kind, title) in zip(axes, CARVINGS.items()):
        lid, front = carving(kind, w, d, h)
        z0 = -h - 16                                                # the front view, below the lid's top view
        if kind == P.CARVING:                                       # the chosen one: as drawn for printing
            _chosen(ax, w, d, h, z0)
            title += " (chosen)"
        else:
            ax.add_patch(plt.Rectangle((-w / 2, 0), w, d, fc=BROWN, ec=INK, lw=1.0))
            ax.add_patch(plt.Rectangle((-w / 2, z0), w, h, fc=BROWN, ec=INK, lw=1.0))
            ax.plot([-w / 2, w / 2], [z0 + c["rim"]] * 2, color=INK, lw=0.8)
            for x, y in lid:
                ax.plot(x, y, color="#8a6238", lw=1.5, solid_capstyle="round")
            for x, z in front:
                ax.plot(x, np.asarray(z) + z0, color="#8a6238", lw=1.5, solid_capstyle="round")
        ax.text(-w / 2, d + (22 if kind == P.CARVING else 5), f"{title}: the lid from above", fontsize=10, ha="left")
        ax.text(-w / 2, z0 + h + 4, "the front", fontsize=9, ha="left")
        ax.set_xlim(-w / 2 - 6, w / 2 + 6)
        ax.set_ylim(z0 - 4, d + 30)
        ax.set_aspect("equal")
        ax.axis("off")
    save(fig, "carving")


# -- the box as it is drawn for printing --------------------------------------------------------------------------------

def box_renders(px=3.5):
    """export/views/box.png: the real parts (box.py) in their colours, shut and open, with the turtle and its image
    in the mirror."""
    import box as B

    def colour(n):
        if n in ("mirror", "mirror bevel"):                           # the bevel shows no true image: a shade darker
            return C.GLASS if n == "mirror" else tuple(0.88 * g for g in C.GLASS)
        return C.STEEL if "screw" in n else C.RGB[B.colour_of(n)]

    hy, hz = B.BOX["hinge"]
    imgs = []
    for deg, az, el in ((0.0, 62.0, 22.0), (B.BOX["lid_open"], 14.0, 30.0)):
        a = B.assembly(deg, trial=False, both=True)
        parts = [(s, colour(n)) for n, s in a.items()]
        st = C.state("gears", deg)
        th = math.radians(st["lid"])
        u, v = B.MIR_Y - hy, B.MIRROR_FACE - hz                           # a point on the mirror's face, and its normal
        face = (0.0, hy + u * math.cos(th) - v * math.sin(th), hz + u * math.sin(th) + v * math.cos(th))
        xlim, ylim = frame([parts], az, el, pad=10)
        img = R.render(parts, cloud_at((0.0, st["turtle_y"], st["plate"][1] + P.PLATE + P.TABLE)), az=az, el=el, xlim=xlim,
                       ylim=ylim, px_per_mm=px, mirror=(list(a).index("mirror"), face, (0.0, math.sin(th), -math.cos(th))))
        imgs.append(img)
    tall = max(i.shape[0] for i in imgs)
    imgs = [np.pad(i, ((tall - i.shape[0], 0), (20, 20), (0, 0)), constant_values=255) for i in imgs]
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.concatenate(imgs, axis=1)).save(OUT / "box.png", optimize=True)
    print("wrote", OUT / "box.png")


def main(which=None):
    if which in (None, "sections"):
        for n in NAMES:
            sections_sheet(n)
    if which in (None, "mirror"):
        mirror_sheet()
    if which in (None, "carving"):
        carving_sheet()
    if which in (None, "box"):
        box_renders()
    if which in (None, "renders"):
        for n in NAMES:
            renders(n)
    if which in NAMES:                                              # one concept's pictures and side view
        sections_sheet(which)
        renders(which)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
