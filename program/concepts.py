"""Coarse models of the three concepts at any lid angle, for the pictures (not printable parts).

`state(name, lid_deg)` gives every moving point in the side section (from linkage.py); `build(name, lid_deg)` makes
the solids from it. The colours are the box's own (params.COLOURS): Wood, black gears, arms and floor, white caps.
"""

import math

import build123d as bd
import numpy as np

import gears as G
import linkage as L
import params as P

BROWN = (0.62, 0.40, 0.29)            # for the pictures: a guess at Mike's brown, off his photo of the trial
BLACK = (0.17, 0.17, 0.19)            # not quite black, so a part's shading still shows
WHITE = (0.93, 0.92, 0.90)
GREEN = (0.25, 0.42, 0.16)
GLASS = (0.74, 0.84, 0.92)
STEEL = (0.60, 0.60, 0.62)
WOOD = (0.84, 0.70, 0.52)             # Bambu PLA Wood, the box and the lid (2026-12-23): a guess at Mike's spool
INSIDE = (0.26, 0.26, 0.29)           # the floor and the turntable: black, drawn a little lighter than the arms
RGB = {"WOOD": WOOD, "BROWN": BROWN, "BLACK": BLACK, "WHITE": WHITE, "GREEN": GREEN}

ROD_W, CRANK_W, ARM_W = 9.0, 10.0, 10.0


def state(name, lid_deg):
    """The side section's moving points with the lid at lid_deg."""
    c, drive = L.concepts()[name]
    m = L.motion(c, drive)
    lid_deg = min(lid_deg, c["lid_open"])
    arm = float(np.interp(lid_deg, m["lid"], m["arm"]))
    rise = float(np.interp(lid_deg, m["lid"], m["rise"]))
    sway = float(np.interp(lid_deg, m["lid"], m["sway"]))
    a = math.radians(arm)
    s = {"c": c, "drive": drive, "lid": lid_deg, "arm": arm, "rise": rise, "sway": sway,
         "pins": [(y + sway, P.PIN_SHUT + rise) for y in c["pin_y"]], "pivots": c["pivots"],
         "plate": (c["plate_rear"] + sway, P.PIN_SHUT + rise - P.PLATE / 2),          # its rear lower corner
         "feet": P.FEET_SHUT + rise, "turtle_y": c["turtle_y"] + sway}
    centre, A, ratio = L.bar_of(c, drive)
    s["C"] = L.rot(drive["C0"], centre, math.radians(lid_deg * ratio)).tolist()
    s["B"] = L.rot(drive["B0"], A, math.radians(-c["half"] - arm)).tolist()
    s["A"] = A
    if drive["kind"] == "geared":
        s["lugs"] = L.lug_pins(c, arm)                                # the coupling bar's pins: rear, front
        s["gears"] = L.gear_train(c)
        s["gear_turn"] = G.turns(s["gears"]["teeth"], lid_deg)       # degrees, counter-clockwise, each gear
    return s


# -- solids from side-section outlines ---------------------------------------------------------------------------------

def prism(pts, x0, x1):
    """A solid whose section in the (y, z) plane is the polygon pts, from x0 to x1."""
    pts = [(float(p[0]), float(p[1])) for p in pts]
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts = pts[::-1]                    # clockwise: its face would look down and the solid would go the wrong way
    face = bd.Polygon(*pts, align=None)
    s = bd.extrude(bd.Pos(0, 0, x0) * face, x1 - x0)
    return s.rotate(bd.Axis((0, 0, 0), (1, 1, 1)), 120)           # (u, v, w) -> (x = w, y = u, z = v)


def both(pts, x0, x1):
    return [prism(pts, x0, x1), prism(pts, -x1, -x0)]


def bar_pts(p, q, w, n=10):
    """A link from p to q, w wide, round at both ends."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    out = [q + w / 2 * L.u(a - math.pi / 2 + math.pi * i / n) for i in range(n + 1)]
    out += [p + w / 2 * L.u(a + math.pi / 2 + math.pi * i / n) for i in range(n + 1)]
    return out


def disc_pts(c, r, n=40):
    return [np.asarray(c, float) + r * L.u(2 * math.pi * i / n) for i in range(n)]


def gear_pts(c, r, teeth, turn_deg=0.0, m=1.25, span=None):
    """A gear's outline (trapezoid teeth: a picture, not a tooth form). span = (from, to) degrees makes it a sector
    with a hub; angles are in the gear's own frame, turned by turn_deg."""
    c = np.asarray(c, float)
    ro, rr = r + m, r - 1.25 * m
    pitch = 2 * math.pi / teeth
    t0 = math.radians(turn_deg)
    if span is None:
        ks = range(teeth)
        base = 0.0
    else:
        base = math.radians(span[0])
        ks = range(int(round(math.radians(span[1] - span[0]) / pitch)))
    out = []
    for k in ks:
        a = t0 + base + k * pitch
        for f, rad in ((0.0, rr), (0.25, rr), (0.36, ro), (0.64, ro), (0.75, rr)):
            out.append(c + rad * L.u(a + f * pitch))
    if span is not None:
        a_end = t0 + base + len(ks) * pitch
        out.append(c + rr * L.u(a_end))
        hub = 7.0
        out += [c + hub * L.u(a_end + (2 * math.pi - (a_end - t0 - base)) * i / 12) for i in range(1, 12)]
    return out


SPOKES = [0, 0, 5, 0, 4]          # idler 2 and the crank wheel are spoked


def gear_shapes(s):
    """The train's five gears as shapely polygons in the side view, turned as the lid stands."""
    from shapely import affinity
    g, c = s["gears"], s["c"]
    m, out = g["module"], []
    pin_deg = P.GEARS["alpha"] + s["gear_turn"][-1]
    for i, (cen, n, t0, turn) in enumerate(zip(g["centres"], g["teeth"], g["tooth_deg"], s["gear_turn"])):
        if i == 0:
            sp = (g["quadrant_span"][0] + turn, g["quadrant_span"][1] + turn)
            shp = G.shape(n, m, t0 + turn, span=sp, hub=8.0)
        elif i == len(g["teeth"]) - 1:
            shp = G.shape(n, m, t0 + turn, spokes=SPOKES[i], boss=(P.GEARS["r"], pin_deg, 5.0))
        else:
            shp = G.shape(n, m, t0 + turn, spokes=SPOKES[i])
        out.append(affinity.translate(shp, cen[0], cen[1]))
    return out


def prisms(shp, x0, x1):
    """Solids, both sides of the box, from a shapely polygon (its holes cut through)."""
    out = []
    for sx0, sx1 in ((x0, x1), (-x1, -x0)):
        solid = prism(list(shp.exterior.coords)[:-1], sx0, sx1)
        for h in shp.interiors:
            solid -= prism(list(h.coords)[:-1], sx0 - 0.5, sx1 + 0.5)
        out.append(solid)
    return out


def build(name, lid_deg):
    """[(solid, rgb)] for the picture, and where the turtle stands (x, y, z of its feet's middle)."""
    s = state(name, lid_deg)
    c = s["c"]
    w2 = c["width"] / 2
    hinge = c["hinge"]
    parts = []

    body = bd.Pos(0, c["depth"] / 2, c["rim"] / 2) * bd.Box(c["width"], c["depth"], c["rim"])
    body -= bd.Pos(0, c["depth"] / 2, P.BASE + c["rim"] / 2) * bd.Box(c["width"] - 2 * P.WALL,
                                                                     c["depth"] - 2 * P.WALL, c["rim"])
    parts.append((body, WOOD))
    if c["rail"]:
        rail = list(L.rail_section(c).exterior.coords)[:-1]
        parts.append((prism(rail, -(w2 - P.WALL), w2 - P.WALL), WOOD))
    if s["lid"] < 1.0:                                              # shut: a dark line where the lid meets the box
        seam = bd.Pos(0, c["depth"] / 2, c["rim"]) * bd.Box(c["width"] + 0.3, c["depth"] + 0.3, 0.9)
        parts.append((seam, (0.42, 0.33, 0.23)))

    turn = lambda pts: [L.rot(p, hinge, math.radians(s["lid"])) for p in pts]
    top = c["rim"] + c["lid_depth"]
    if c["lid_depth"]:
        outer = [(0, c["rim"]), (c["depth"], c["rim"]), (c["depth"], top + P.LID), (0, top + P.LID)]
        ushape = [(0, c["rim"]), (P.WALL, c["rim"]), (P.WALL, top), (c["depth"] - P.WALL, top),
                  (c["depth"] - P.WALL, c["rim"]), (c["depth"], c["rim"]), (c["depth"], top + P.LID), (0, top + P.LID)]
        parts.append((prism(turn(ushape), -(w2 - P.WALL), w2 - P.WALL), WOOD))
        parts += [(p, WOOD) for p in both(turn(outer), w2 - P.WALL, w2)]
    else:
        y0 = c["lid_y0"]
        slab = [(y0, c["rim"]), (c["depth"], c["rim"]), (c["depth"], top + P.LID), (y0, top + P.LID)]
        parts.append((prism(turn(slab), -w2, w2), WOOD))
        if c["rail"]:                                              # the hinge's barrel, on the rail
            parts.append((prism(disc_pts(hinge, 4.0, 24), -(w2 - 14), w2 - 14), WOOD))
        else:
            skirt = [(-7.5, hinge[1] - 4.5), (0, hinge[1] - 4.5), (0, top + P.LID), (-7.5, top + P.LID)]
            parts.append((prism(turn(skirt), -w2, w2), WOOD))
    my = c["mirror_y"]
    mirror = [(my - P.MIRROR[1] / 2, top - 0.6), (my + P.MIRROR[1] / 2, top - 0.6),
              (my + P.MIRROR[1] / 2, top + 0.2), (my - P.MIRROR[1] / 2, top + 0.2)]
    parts.append((prism(turn(mirror), -P.MIRROR[0] / 2, P.MIRROR[0] / 2), GLASS))
    face = L.rot((my, top - 0.6), hinge, math.radians(s["lid"]))
    down = L.rot((0.0, -1.0), (0.0, 0.0), math.radians(s["lid"]))
    s["mirror"] = (len(parts) - 1, (0.0, face[0], face[1]), (0.0, down[0], down[1]))

    py, pz = s["plate"]
    plate = [(py, pz), (py + c["plate_len"], pz), (py + c["plate_len"], pz + P.PLATE), (py, pz + P.PLATE)]
    parts.append((prism(plate, -P.PLATE_W / 2, P.PLATE_W / 2), INSIDE))
    table = bd.Pos(0, s["turtle_y"], pz + P.PLATE + P.TABLE / 2) * bd.Cylinder(P.PLATE_W / 2 - 2, P.TABLE)
    parts.append((table, INSIDE))

    ax0 = P.PLATE_W / 2 + P.GAP                                    # the arms, in the gap beside the plate
    for piv, pin in zip(s["pivots"], s["pins"]):
        parts += [(p, BLACK) for p in both(bar_pts(piv, pin, ARM_W), ax0, ax0 + P.ARM_T)]
    if "lugs" in s:                                                # the chosen box: the arms' lugs and their coupling bar
        for piv, lug in zip(s["pivots"], s["lugs"]):
            parts += [(p, BLACK) for p in both(bar_pts(piv, lug, ARM_W), ax0, ax0 + P.ARM_T)]
        parts += [(p, BLACK) for p in both(bar_pts(s["lugs"][0], s["lugs"][1], 8.0), ax0 + P.ARM_T + 0.6, ax0 + 2 * P.ARM_T + 0.6)]

    d = s["drive"]
    if d["kind"] == "rods":
        parts += [(p, BLACK) for p in both(bar_pts(s["A"], s["B"], CRANK_W), w2 + 0.6, w2 + 4.6)]
        parts += [(p, BLACK) for p in both(bar_pts(s["C"], s["B"], ROD_W), w2 + 5.2, w2 + 9.2)]
        for q in (s["A"], s["B"], s["C"]):
            parts += [(p, WHITE) for p in both(disc_pts(q, 2.6, 20), w2 + 9.2, w2 + 10.4)]
        parts += [(p, WOOD) for p in both(disc_pts(s["C"], 4.2, 24), w2, w2 + 5.2)]
    elif d["kind"] == "stay":
        parts += [(p, BLACK) for p in both(bar_pts(s["C"], s["B"], 8.0), ax0 - 0.2, ax0 + P.ARM_T + 0.2)]
    else:                                                           # gears against the wall, then the crank, then the rod
        g = s["gears"]
        for shp, cen in zip(gear_shapes(s), g["centres"]):
            parts += [(p, BLACK) for p in prisms(shp, w2 + 0.6, w2 + 0.6 + P.GEARS["thick"])]
            parts += [(p, WHITE) for p in both(disc_pts(cen, 2.4, 20), w2 + 5.6, w2 + 6.3)]
        parts += [(p, BLACK) for p in both(bar_pts(s["A"], s["B"], CRANK_W), w2 + 6.2, w2 + 10.2)]
        parts += [(p, BLACK) for p in both(bar_pts(s["C"], s["B"], ROD_W), w2 + 10.8, w2 + 14.8)]
        parts += [(p, WHITE) for p in both(disc_pts(s["A"], 2.6, 20), w2 + 10.2, w2 + 11.2)]
        for q in (s["B"], s["C"]):
            parts += [(p, WHITE) for p in both(disc_pts(q, 2.6, 20), w2 + 14.8, w2 + 16.0)]
    return parts, (0.0, s["turtle_y"], s["feet"]), s
