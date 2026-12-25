"""The build sheet's sketches: export/sheet/*.png. Each shows a group of parts drawn apart along their way in, numbered
as the sheet's steps name them; one shows every part as it lies on the bed. Look at each before the sheet goes out.

    .venv/bin/python sketches.py
"""

import math
import pathlib

import build123d as bd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import box
import concepts as CC
import params as P
import render as R

OUT = pathlib.Path(__file__).parent / "export" / "sheet"
# the parts' own colours (params.COLOURS). Black is drawn as a dark grey, so a part's holes and steps still show.
# The floor and the turntable are black too (2026-12-23), and drawn lighter than the arms so that the arms show on them.
BROWN, BLACK, WHITE, FLOOR, STEEL = CC.BROWN, (0.27, 0.27, 0.30), CC.WHITE, (0.50, 0.50, 0.54), CC.STEEL
WOOD = CC.WOOD
RGB = {"WOOD": WOOD, "BROWN": BROWN, "BLACK": BLACK, "WHITE": WHITE, "GREEN": CC.GREEN}
GREEN, GLASS = CC.GREEN, (0.72, 0.84, 0.92)
INK = "#3a2c20"
PIN = (0.95, 0.55, 0.10)                    # the assembly pins: a piece of filament, drawn orange
WIDTH_IN = 7.3


def patch(solid, y0, y1, z0, z1, x0=None):
    """A piece of the body: the right wall (and what is on it) between y0..y1 and z0..z1."""
    x0 = box.XI - 0.01 if x0 is None else x0
    return solid & (bd.Pos((x0 + box.W2 + 2) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(box.W2 + 2 - x0, y1 - y0, z1 - z0))


def screw(yz, x_head, length):
    """An M3 socket screw for the pictures, its thread toward the wall, the underside of its head at x_head."""
    s = (box.cyl(5.5, 3.0) + box.cyl(3.0, length, -length)).rotate(bd.Axis.X, 180)
    return box.place(s, yz, x_head + 3.0, flip=True).mirror(bd.Plane.YZ).mirror(bd.Plane.YZ)


def apart(stem, items, az=20.0, el=20.0, px=6.0, below=(), axis=(1.0, 0.0, 0.0), beside=False, font=9, crop=False):
    """items: [(number or '', solid, colour, shift along the axis)]. Parts are moved out along x (their way in:
    outside is to the left, inside to the right), drawn looking along the wall, and numbered above (or, if in
    `below`, under) their middles; beside: to their right, for parts moved apart upward. The sheet's text carries
    the legend."""
    D, Rt, U = R.basis(az, el)
    at = {it[0]: np.array(it[4], float) + np.array(axis) * it[3] for it in items if len(it) > 4}   # where a number points
    moved = [(it[0], bd.Pos(*(np.array(axis) * it[3])) * it[1], it[2]) for it in items]
    spans = []
    for n, s, _ in moved:
        b = s.bounding_box()
        pts = [np.array([x, y, z]) for x in (b.min.X, b.max.X) for y in (b.min.Y, b.max.Y) for z in (b.min.Z, b.max.Z)]
        mid = sum(pts) / 8
        spans.append((min(q @ Rt for q in pts), max(q @ Rt for q in pts), min(q @ U for q in pts), max(q @ U for q in pts),
                      mid @ Rt, mid @ U))
    pad = 12.0
    xlim = (min(a[0] for a in spans) - pad, max(a[1] for a in spans) + pad)
    ylim = (min(a[2] for a in spans) - pad, max(a[3] for a in spans) + pad)
    img = R.render([(s, c) for _, s, c in moved], az=az, el=el, xlim=xlim, ylim=ylim, px_per_mm=px)
    if crop:                                    # parts that lie askew leave their boxes' corners empty: cut that off
        ink = np.asarray(img)[..., :3].min(axis=2) < 0.98 * np.asarray(img).max()
        rows, cols = np.where(ink.any(axis=1))[0], np.where(ink.any(axis=0))[0]
        k = img.shape[0] / (ylim[1] - ylim[0])
        r0, r1 = max(rows[0] - int(18 * k), 0), min(rows[-1] + int(10 * k), img.shape[0])
        c0, c1 = max(cols[0] - int(10 * k), 0), min(cols[-1] + int(10 * k), img.shape[1])
        img = img[r0:r1, c0:c1]
        xlim, ylim = (xlim[0] + c0 / k, xlim[0] + c1 / k), (ylim[1] - r1 / k, ylim[1] - r0 / k)
    w, h = xlim[1] - xlim[0], ylim[1] - ylim[0]
    fig_w = min(WIDTH_IN, max(3.2, w / 25.4 * 1.25))
    fig = plt.figure(figsize=(fig_w, fig_w * h / w))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(img, extent=(xlim[0], xlim[1], ylim[0], ylim[1]), interpolation="lanczos")
    for (n, s, _), (x0, x1, y0, y1, mx, my) in zip(moved, spans):
        if n == "":
            continue
        up = n not in below
        if n in at:
            mx, my = at[n] @ Rt, at[n] @ U
        ax.annotate(str(n), xy=(mx, my), xytext=(xlim[1] - 6.0, my) if beside else (mx, y1 + 7.0 if up else y0 - 7.0),
                    ha="center", va="center", fontsize=font, color=INK,
                    bbox=dict(boxstyle="circle,pad=0.25", fc="white", ec=INK, lw=0.8),
                    arrowprops=dict(arrowstyle="-", color=INK, lw=0.7, shrinkA=7, shrinkB=0))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.axis("off")
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{stem}.png", dpi=170, facecolor="white")
    plt.close(fig)
    print("wrote", OUT / f"{stem}.png")


def gear_on_wall():
    a = box.assembly(0.0)
    c = box.CEN[2]
    wall = patch(a["body"], c[0] - 26, c[0] + 26, c[1] - 26, min(c[1] + 26, box.BOX["rim"]))
    apart("gear_on_wall", [(4, screw(c, box.X1 + box.T + 1.5, P.MECH["sleeve_screw"]), STEEL, 62), (3, a["sleeve 2"], WHITE, 40),
                           (2, a["idler 2"], BLACK, 18), ("", wall, WOOD, 0), (1, a["pin 2"], BLACK, -24)])


def table_screw():
    """The turntable screwed on from under the floor, as it is done on the bench: everything upside down."""
    M = P.MECH
    table, floor = box.PARTS["turntable"][0](), box.PARTS["floor"][0]()
    fb = floor.bounding_box()
    cx, cy = (fb.min.X + fb.max.X) / 2, box.BOX["turtle_y"] - box.BOX["plate_rear"]      # the hole, as the floor lies
    table = bd.Pos(cx - M["table_d"] / 2, cy - M["table_d"] / 2, 0) * table
    top = P.TABLE + P.PLATE                                                             # the floor's underside, up here
    cap = bd.Pos(cx, cy, top - box.TABLE_CAP - M["cap"][1]) * box.cap()
    scr = bd.Pos(cx, cy, top - box.TABLE_CAP) * (box.cyl(*M["head"]) + box.cyl(3.0, M["table_use"], -M["table_use"]))
    U = R.basis(-35.0, 50.0)[2]                                                         # the floor hides the disc: number
    down = -np.array([U[0], U[1]]) / np.hypot(U[0], U[1]) * 42.0                        # its stem's end, in the recess,
    apart("table_screw", [(1, table, BLACK, 0, (cx, cy, P.TABLE + box.STEM)),            # and the floor lower down
                          (2, bd.Pos(0, 0, P.TABLE) * floor, FLOOR, 0, (cx + down[0], cy + down[1], top)),
                          (3, cap, BLACK, 16), (4, scr, STEEL, 34)], az=-35.0, el=50.0, px=4.5, axis=(0.0, 0.0, 1.0),
          beside=True, font=13)


def lift_inside():
    a = box.assembly(0.0)
    p0, p1 = box.BOX["pivots"]
    wall = patch(a["body"], 8, box.BOX["depth"] - 6, 1.5, p1[1] + 34)
    half = a["floor"] & (bd.Pos(box.XE - 12, 75, 30) * bd.Box(40, 200, 80))
    s = CC.state("gears", 0.0)
    lug = lambda i, x: (x, s["lugs"][i][0], s["lugs"][i][1])
    apart("lift_inside", [("", wall, WOOD, 0), (4, a["coupling bar"], BLACK, -14),
                          (2, a["rear arm"], BLACK, -34, lug(0, box.XB + 2.0)), (3, a["front arm"], BLACK, -70, lug(1, box.XA + 2.0)),
                          (1, half, FLOOR, -100), (5, a["pivot pin"], BLACK, -144), (6, a["shaft"], BLACK, -160)],
          az=-30.0, el=24.0, px=4.5, below=(1,))        # seen from inside the box: the wall is behind the parts


def bar_on_arms():
    """One side's two arms and their coupling bar, seen from the wall's side, the bar drawn off its lugs."""
    a = box.assembly(0.0)
    s = CC.state("gears", 0.0)
    mid = lambda p, q, x: (x, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    lug = lambda i, x: (x, s["lugs"][i][0], s["lugs"][i][1] + 5.0)
    xb = box.XB + P.ARM_T / 2
    apart("bar_on_arms", [(1, a["rear arm"], BLACK, 0, lug(0, xb)), (2, a["front arm"], BLACK, 0, lug(1, box.XA + P.ARM_T / 2)),
                          (3, a["coupling bar"], BLACK, 24, mid(s["lugs"][0], s["lugs"][1], xb))],
          az=38.0, el=26.0, px=5.0, crop=True)


def arms_pinned():
    """One side of the floor with its two arms held on by their assembly pins, seen from outside."""
    a = box.assembly(0.0)
    s = CC.state("gears", 0.0)
    half = a["floor"] & (bd.Pos(box.XE - 12, 75, 30) * bd.Box(40, 200, 80))
    (_, thick, long), deg = P.MECH["lock"], math.radians(box._angles(0.0)[1])
    rods = []
    for x, i in ((box.XB + P.ARM_T / 2, box.PLAIN), (box.XA + P.ARM_T / 2, box.DRIVEN)):
        y, z = np.array(s["pivots"][i]) + box.BOX["arm"] * np.array([math.cos(deg), math.sin(deg)])
        rods.append(box.cyl(thick, 0.6 * long, z - P.MECH["arm_w"] / 2 - 1.0, (x, y)))
    apart("arms_pinned", [(1, half, FLOOR, 0), (2, a["rear arm"], BLACK, 0), (3, a["front arm"], BLACK, 0),
                          (4, rods[0], PIN, 0), ("", rods[1], PIN, 0)], az=58.0, el=22.0, px=5.0, below=(1,))


def lift_outside():
    a = box.assembly(0.0)
    p0, p1 = box.BOX["pivots"]
    wall = patch(a["body"], p0[0] - 22, p1[0] + 22, p1[1] - 24, p1[1] + 24)
    apart("lift_outside", [("", wall, WOOD, 0), ("", a["pivot pin"], BLACK, 0), ("", a["shaft"], BLACK, 0),
                           (1, a["pivot cap"], WHITE, 14), (2, screw(p0, box.W2 + 1.2, P.MECH["pivot_screw"]), STEEL, 30),
                           (3, a["spacer"], BLACK, 44), (4, a["crank"], BLACK, 66), (5, a["shaft cap"], WHITE, 88),
                           (6, screw(p1, box.W2 + box.SHAFT_OUT + 1.2, 10), STEEL, 108)], az=30.0, el=22.0, below=(1, 2))


def crank_and_rod():
    a = box.assembly(0.0)
    c, p1 = box.CEN[4], box.BOX["pivots"][1]
    wall = patch(a["body"], c[0] - 26, p1[0] + 20, 1.5, p1[1] + 22)
    apart("crank_and_rod", [("", wall, WOOD, 0), ("", a["shaft"], BLACK, 0), ("", a["spacer"], BLACK, 0), ("", a["crank"], BLACK, 0),
                            (1, a["pin 4"], BLACK, -22), (2, a["crank wheel"], BLACK, 26), (3, a["sleeve 4"], WHITE, 54),
                            (4, a["rod"], BLACK, 76), (5, a["wheel pin cap"], WHITE, 92), (6, a["crank pin cap"], WHITE, 92)],
          az=24.0, el=22.0, px=5.0, below=(5,))


def rod_two_ways():
    """The right side from outside, floor down: the rod reaches from the crank wheel's pin to the crank's pin with the
    wheel in two places (Mike, 2026-12-23). The right one drawn solid, the other dashed."""
    from shapely.geometry import LineString
    K, C, B = (np.array(box.DRIVE[k], float) for k in ("K", "C0", "B0"))
    A = np.array(CC.state("gears", 0.0)["A"], float)              # the front arm's shaft
    u = (B - K) / np.linalg.norm(B - K)
    wrong = K + 2 * np.dot(C - K, u) * u - (C - K)                 # the pin's other place: mirrored in the line K to B
    assert abs(np.linalg.norm(wrong - B) - box.ROD) < 1e-6 and abs(np.linalg.norm(wrong - K) - np.linalg.norm(C - K)) < 1e-6
    fig, ax = plt.subplots(figsize=(WIDTH_IN * 0.62, WIDTH_IN * 0.62 * 0.86), dpi=200)
    bar = lambda a, b, w, **kw: ax.fill(*LineString([a, b]).buffer(w / 2, 16).exterior.xy, **kw)
    ax.add_patch(plt.Circle(K, P.GEARS["module"] * box.TEETH[4] / 2, fc="#d9d9de", ec=INK, lw=1.0))
    ax.add_patch(plt.Circle(K, 5.0, fc="white", ec=INK, lw=0.8))
    bar(A, B, P.MECH["crank_w"], fc="#9a9aa2", ec=INK, lw=1.0)
    bar(wrong, B, P.MECH["rod_w"], fc="none", ec="#c0392b", lw=1.2, ls=(0, (4, 3)))
    ax.add_patch(plt.Circle(wrong, 3.0, fc="none", ec="#c0392b", lw=1.2, ls=(0, (4, 3))))
    bar(C, B, P.MECH["rod_w"], fc=BLACK, ec=INK, lw=1.0)
    for at in (C, B):
        ax.add_patch(plt.Circle(at, 5.0, fc="white", ec=INK, lw=0.8))
    ax.add_patch(plt.Circle(A, 3.0, fc="white", ec=INK, lw=0.8))
    note = lambda n, at, to: ax.annotate(str(n), at, to, ha="center", va="center", fontsize=11, color=INK, weight="bold",
                                         arrowprops=dict(arrowstyle="-", color=INK, lw=0.7, shrinkB=1))
    note(1, K + (-11, -9), K + (-27, -20))
    note(2, C + (0, -5), C + (4, -15))
    note(3, (C + B) / 2 + (4.5, 0), (C + B) / 2 + (19, -6))
    note(4, (A + B) / 2 + (2, 5), (A + B) / 2 + (2, 17))
    ax.text(*(wrong + (-4, 9)), "not this", color="#c0392b", fontsize=10, ha="center", style="italic")
    ax.annotate("front", (K[0] + 44, K[1] - 24), (K[0] + 26, K[1] - 24), va="center", fontsize=10, color=INK,
                arrowprops=dict(arrowstyle="->", color=INK, lw=0.9))
    ax.set_xlim(K[0] - 31, K[0] + 46), ax.set_ylim(K[1] - 28, K[1] + 46)
    ax.set_aspect("equal"), ax.axis("off")
    fig.savefig(OUT / "rod_two_ways.png", bbox_inches="tight", pad_inches=0.05, facecolor="white")
    plt.close(fig)


def lid_and_hinge():
    a = box.assembly(0.0)
    hy, hz = box.BOX["hinge"]
    ear = patch(a["body"], 0.5, hy + 62, hz - 38, hz + 14, x0=box.XI - 12)
    lid = a["lid"] & (bd.Pos(box.W2 - 16, hy + 34, hz) * bd.Box(40, 70, 40))
    rim, (s1, s2) = box.BOX["rim"], P.MECH["strap_holes"]              # the strap's two screws, into the lid's edge
    strap = [screw((hy + y, rim + P.LID / 2), box.X1 + box.T, 12) for y in (s1, s2)]
    apart("lid_and_hinge", [(5, screw(box.CEN[0], box.X1 + box.T + 1.5, 16), STEEL, 74), (4, a["hinge stud"], BLACK, 50),
                            (3, strap[0], STEEL, 48), ("", strap[1], STEEL, 48),
                            (2, a["quadrant"], BLACK, 22), ("", ear, WOOD, 0), ("", a["idler 1"], BLACK, 0),
                            (6, a["hinge nut"], (0.54, 0.34, 0.25), -22), (1, lid, WOOD, -52)],
          az=24.0, el=26.0, px=5.0, below=(6,))


def mirror_in_lid():
    """The lid turned over, its flower, the mirror, its frame and the four screws, drawn apart upward."""
    over = lambda part: part.rotate(bd.Axis.Y, 180)
    screws = None
    z = -box.FRAME_Z + P.SHELL["frame"][0] + P.SHELL["boss"][1]            # the bosses' tops, turned over
    for x, y in box.FRAME_SCREWS:
        one = box.cyl(5.5, 3.0, z, (-x, y)) + box.cyl(3.0, P.MECH["frame_screw"], z - P.MECH["frame_screw"], (-x, y))
        screws = one if screws is None else screws + one
    from shapely.geometry import box as rect
    px_, py_ = box.POCKET                                               # the two recesses' floors, tinted to show
    pocket = rect(-px_ + 0.1, box.MIR_Y - py_ + 0.1, px_ - 0.1, box.MIR_Y + py_ - 0.1)
    step = box.plug_shape(P.SHELL["flange"][0] + P.SHELL["flange_play"])
    deep = box.FRAME_Z + P.SHELL["mirror_deep"]
    floors = [("", over(box.slab(pocket.difference(step), deep - 0.1, deep)), (0.66, 0.55, 0.42), 0),
              ("", over(box.slab(box.frame_outline().difference(pocket.buffer(0.2)), box.FRAME_Z - 0.1, box.FRAME_Z)), (0.76, 0.65, 0.51), 0)]
    az, el = 28.0, 38.0
    _, Rt, U = R.basis(az, el)
    right = lambda *pts: max(pts, key=lambda q: np.array(q) @ Rt)       # the one furthest right in the picture
    high = lambda *pts: max(pts, key=lambda q: np.array(q) @ U)         # the one furthest up
    my = box.MIR_Y
    rim, fy = box.BOX["rim"], box.FRAME_SCREWS[0][1]
    apart("mirror_in_lid", [(1, over(box.lid()), WOOD, 0, right((58, 110, -rim), (-58, 110, -rim)))] + floors + [
              (2, over(box.lid_flower()), GREEN, 22, (-box.FLOWER_AT[0] + 11, box.FLOWER_AT[1] + 3, -box.CEILING)),
              (3, over(box.mirror()), GLASS, 52, right(*[(sx * 47, my + sy * 47, -box.FRAME_Z) for sx in (1, -1) for sy in (1, -1)])),
              (4, over(box.mirror_frame()), (0.74, 0.60, 0.43), 82, right((50.5, 100, -box.FRAME_Z + 2), (-50.5, 100, -box.FRAME_Z + 2))),
              (5, screws, STEEL, 112, high(*[(-x, y, z + 1.5) for x, y in box.FRAME_SCREWS]))],
          az=az, el=el, px=3.2, axis=(0.0, 0.0, 1.0), beside=True, font=15)   # a tall sketch: the sheet shows it small


def labelled(ax, parts, az, el, labels, px=7.0, pad=16.0):
    """A part (and what is inlaid in it), with words at points on it: parts = [(solid, colour)], the first sets
    the frame; labels = [(text, the point, where the text goes from it (right, up))]."""
    D, Rt, U = R.basis(az, el)
    b = parts[0][0].bounding_box()
    pts = [np.array([x, y, z]) for x in (b.min.X, b.max.X) for y in (b.min.Y, b.max.Y) for z in (b.min.Z, b.max.Z)]
    xlim = (min(q @ Rt for q in pts) - pad, max(q @ Rt for q in pts) + pad)
    ylim = (min(q @ U for q in pts) - pad, max(q @ U for q in pts) + pad)
    ax.imshow(R.render(parts, az=az, el=el, xlim=xlim, ylim=ylim, px_per_mm=px),
              extent=(xlim[0], xlim[1], ylim[0], ylim[1]), interpolation="lanczos")
    for text, at, (dx, dy) in labels:
        q = np.array(at, float)
        ax.annotate(text, xy=(q @ Rt, q @ U), xytext=(q @ Rt + dx, q @ U + dy), ha="center", va="center", fontsize=7.5, color=INK,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=INK, lw=0.6),
                    arrowprops=dict(arrowstyle="-", color=INK, lw=0.7, shrinkA=0, shrinkB=0))
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")


def gauge():
    """The gauge, from outside (the word's side) and from inside, each feature named as the sheet's table does."""
    g = [(box.gauge(), BROWN), (box.gauge_flower(), GREEN)]
    top, mid = P.LID, P.LID / 2
    fx, fy = box.GAUGE_FLOWER
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH_IN, 2.7))
    fig.subplots_adjust(left=0.0, right=1.0, top=0.93, bottom=0.0, wspace=0.0)
    labelled(axes[0], g, 205.0, 18.0, [("G3 the line", (48, 0, 15.5), (12, 10)), ("G3 the word", (20, 0, 7), (-8, -15))])
    axes[0].set_title("from outside: G3", fontsize=8, color=INK)
    labelled(axes[1], g, 20.0, 38.0, [("G4 the flower", (fx, fy, top), (-4, 22)), ("G1  2.5", (10, 17, top), (18, 6)),
                                      ("2.7", (20, 17, top), (26, 16)), ("2.9", (30, 17, top), (34, 26)),
                                      ("G2  2.5", (10, 30, mid), (12, -13)), ("2.7", (20, 30, mid), (4, -15)),
                                      ("2.9", (30, 30, mid), (-4, -17))])
    axes[1].set_title("from inside: G1, G2 and the flower", fontsize=8, color=INK)
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "gauge.png", dpi=170, facecolor="white")
    plt.close(fig)
    print("wrote", OUT / "gauge.png")


def parts_sheet(names=None, stem="parts", cols=6):
    """Every part as it lies on the bed, named, with how many."""
    names = list(box.TRIAL_PARTS) if names is None else [n for n in names if n not in box.INLAID]
    rows = math.ceil(len(names) / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(WIDTH_IN, 1.28 * rows))
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01, wspace=0.05, hspace=0.25)
    for ax in axes.ravel():
        ax.axis("off")
    for ax, name in zip(axes.ravel(), names):
        make, n, mat, what = box.PARTS[name]
        s = make()
        b = s.bounding_box()
        s = bd.Pos(-(b.min.X + b.max.X) / 2, -(b.min.Y + b.max.Y) / 2, -b.min.Z) * s
        r = max(b.max.X - b.min.X, b.max.Y - b.min.Y, b.max.Z - b.min.Z)
        span = max(r * 0.78, 9.0)
        inlays = [k for k, host in box.INLAID.items() if host == name]
        if inlays:                                                     # with its flower in it, as it prints
            flower = box.PARTS[inlays[0]][0]()
            parts = [(s, BROWN), (bd.Pos(-(b.min.X + b.max.X) / 2, -(b.min.Y + b.max.Y) / 2, -b.min.Z) * flower, GREEN)]
        else:
            parts = [(s, RGB[mat])]
        img = R.render(parts,
                       az=35, el=32, xlim=(-span, span), ylim=(-span * 0.55, span * 0.95), px_per_mm=min(260 / (2 * span), 12))
        ax.imshow(img, extent=(-span, span, -span * 0.55, span * 0.95), interpolation="lanczos")
        ax.set_title(f"{name}  x{n}", fontsize=7, color=INK, pad=2)
        ax.set_xlim(-span, span)
        ax.set_ylim(-span * 0.55, span * 0.95)
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{stem}.png", dpi=170, facecolor="white")
    plt.close(fig)
    print("wrote", OUT / f"{stem}.png")


def main(only=None):
    if only:                                                            # sketches.py gauge mirror_in_lid ...
        for name in only:
            globals()[name]()
        return
    parts_sheet()
    parts_sheet(box.BOX_PARTS, "box_parts")
    gauge()
    mirror_in_lid()
    gear_on_wall()
    table_screw()
    bar_on_arms()
    arms_pinned()
    lift_inside()
    lift_outside()
    crank_and_rod()
    rod_two_ways()
    lid_and_hinge()


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
