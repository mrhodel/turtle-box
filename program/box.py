"""The box's printable parts, each as it lies on the bed, and the box put together at any lid angle.

    .venv/bin/python box.py          -> export/stl/*.stl, export/box.json (sizes, volumes), and the checks
    .venv/bin/python box.py check    -> the checks only (fits, and every part against every other as the lid opens)

The trial set (2026-12-19) is the whole mechanism on a plain stand-in for the body and lid (`body_trial`,
`lid_trial`). The box's own set (2026-12-20) is the body and the lid themselves (`body`, `lid`, `mirror_frame`),
the lid's flower, a part of its own in three fits (`flower_1` to `flower_3`, 2026-12-22), and `gauge`, which showed
the flower's green and the carving before they were printed.
Everything is Bambu PLA Basic (2026-12-21, "No more wood"): each part's colour is in PARTS, a project is one colour
(the gauge: brown with the flower's mixed green), and the body and lid take the trial's fits.

How it goes together, on each side (x is outward on the right side; the left is its mirror):
  inside the wall   the floor's edge, the front arm, the rear arm and the coupling bar between the two arms' lugs
                    (the bar's pegs go through the lugs toward the floor), the wall
  in the wall       6.2 mm holes: five gear pins (one in the ear, for the lid's quadrant), the rear arm's pivot pin,
                    the front arm's shaft
  outside, layer 1  gears on sleeves; a sleeve and its pin clamp the wall with one screw
           layer 2  the crank on the shaft
           layer 3  the rod, on the crank wheel's pin and the crank's pin
A part's own frame is how it prints: z up from the bed. `place()` stands it in the box.
"""

import json
import math
import pathlib
import sys

import build123d as bd
import numpy as np
from shapely.geometry import LineString, Point

import concepts as CC
import gears as G
import linkage as L
import params as P

HERE = pathlib.Path(__file__).parent
STL = HERE / "export" / "stl"
BOX, DRIVE = L.concepts()["gears"]
TRAIN = L.gear_train(BOX)
M, GR, SH = P.MECH, P.GEARS, P.SHELL
MOD, TEETH, CEN = TRAIN["module"], TRAIN["teeth"], TRAIN["centres"]
W2 = BOX["width"] / 2
XI = W2 - P.WALL                                            # the wall's inner face
T = GR["thick"]
X1 = W2 + M["ring"]                                         # layer 1: the gears' inner faces
X2 = X1 + T + M["layer_gap"]                                # layer 2: the shaft's crank
X3 = X2 + M["crank_t"] + M["layer_gap"]                     # layer 3: the rod
XE = P.PLATE_W / 2                                          # the floor's edge
XA = XE + M["arm_gap"][0]                                   # layer A, by the floor: the front arms' inner faces
XB = XA + P.ARM_T + M["arm_gap"][1]                         # layer B, by the wall: the rear arms' inner faces
assert abs(XB + P.ARM_T + M["arm_gap"][2] - XI) < 1e-6, "the two arms and their gaps must fill the side gap"
HUB = XI - M["wall_play"] - XA                              # the front arm at its shaft: both layers and out to the wall, 9.2
assert abs(M["arm_gap"][2] - M["arm_boss"] - M["wall_play"]) < 1e-6, "the rear arm's ring leaves wall_play too"
DRIVEN, PLAIN = GR["A"], 1 - GR["A"]                        # which arm is on the shaft
assert (DRIVEN, PLAIN) == (1, 0), "the layers are drawn for a shaft on the front arm"


# -- small solids ------------------------------------------------------------------------------------------------------

def cyl(d, h, z0=0.0, at=(0.0, 0.0)):
    return bd.Pos(at[0], at[1], z0 + h / 2) * bd.Cylinder(d / 2, h)


def pin(d, h, z0=0.0, at=(0.0, 0.0), nose=0.5):
    """A round pin with a tapered nose at its top."""
    return cyl(d, h - nose, z0, at) + bd.Pos(at[0], at[1], z0 + h - nose / 2) * bd.Cone(d / 2, d / 2 - nose, nose)


def dee(d, h, z0, flat, at=(0.0, 0.0), turn=0.0):
    """A round with one flat, `flat` from its centre on the side `turn` degrees from +x."""
    cut = bd.Pos(flat + d, 0, z0 + h / 2) * bd.Box(2 * d, 2 * d, h + 0.02)
    return bd.Pos(at[0], at[1], 0) * (cyl(d, h, z0) - cut).rotate(bd.Axis.Z, turn)


def slab(shp, z0, z1):
    """A shapely polygon as a solid between z0 and z1, its holes cut through."""
    def face(ring):
        pts = [(float(x), float(y)) for x, y in list(ring.coords)[:-1]]
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
            pts = pts[::-1]
        return bd.extrude(bd.Pos(0, 0, z0) * bd.Polygon(*pts, align=None), z1 - z0)
    out = face(shp.exterior)
    for h in shp.interiors:
        out -= face(h)
    return out


def eased(shp, z0, z1, under=0.0, over=0.0, step=0.2):
    """slab(shp, z0, z1) with its lower edge cut back by `under` and its upper by `over`, in steps of one layer:
    what a 45 degree chamfer prints as. A part that passes another, or a pin's flange in the wall, rides over it
    on such an edge where a square one would catch."""
    lo, hi = round(under / step), round(over / step)
    out = slab(shp, z0 + lo * step, z1 - hi * step)
    for i in range(lo):
        out += slab(shp.buffer(-(lo - i) * step, 16), z0 + i * step, z0 + (i + 1) * step)
    for i in range(hi):
        out += slab(shp.buffer(-(i + 1) * step, 16), z1 - (hi - i) * step, z1 - (hi - i - 1) * step)
    return out


def prism_x(pts, x0, x1):
    """A solid whose section in the box's (y, z) plane is pts, from x0 to x1."""
    from shapely.geometry import Polygon
    return slab(Polygon(pts), x0, x1).rotate(bd.Axis((0, 0, 0), (1, 1, 1)), 120)


def place(solid, yz, x, deg=0.0, flip=False):
    """A part in its own frame (z up from the bed) stood on the box's right side: its origin at (x, y, z), its z
    along +x (or -x, flipped), turned deg counter-clockwise as the side views show it."""
    s = solid.rotate(bd.Axis.X, 180) if flip else solid
    s = s.rotate(bd.Axis.Z, -deg if flip else deg).rotate(bd.Axis((0, 0, 0), (1, 1, 1)), 120)
    return bd.Pos(x, yz[0], yz[1]) * s


def mirrored(solid):
    return solid.mirror(bd.Plane.YZ)


# -- pins, sleeves, caps -----------------------------------------------------------------------------------------------

PIN_LEN = P.WALL - M["flange"][1] + M["ring"] + T + M["sleeve_play"] - M["pin_short"]     # past its flange: 8.7


def gear_pin():
    """Pushed through the wall from inside, its flange sunk in the wall's inner face. One a gear (not the lid's
    quadrant: its stud goes in from outside)."""
    f = M["flange"]
    s = dee(f[0], f[1], 0, M["flange_flat"]) + pin(M["pin_d"], PIN_LEN, f[1])     # the flat stops it turning with its screw
    return s - cyl(M["pilot_pin"], PIN_LEN - 0.5, f[1] + 0.5)


STUD = M["ring"] + P.WALL - 0.4                             # the hinge stud's spigot, into the ear


def hinge_stud():
    """The lid's hinge, one a side: through the quadrant's hub and the ear from outside, head out. An M3 x 16 goes
    through it into the nut inside the ear (a key cannot reach a screw head there: the hinge line runs along the
    lid's rear edge)."""
    hd, run = M["sleeve_head"], T + M["sleeve_play"]
    s = cyl(hd[0], hd[1]) + cyl(M["sleeve_d"], run, hd[1]) + pin(M["pin_d"], STUD, hd[1] + run)
    return s - cyl(M["clear"], hd[1] + run + STUD)


def hinge_nut():
    """The hinge stud's nut: a block that drops into its pocket in the rail's end, inside the ear, and cannot turn."""
    n = M["nut"]
    return bd.Pos(0, 0, n[2] / 2) * bd.Box(n[0], n[1], n[2]) - cyl(M["pilot"], n[2])


def sleeve():
    """What a gear turns on: slipped over the pin from outside, head out, and screwed to it (M3 x 8)."""
    hd, tube = M["sleeve_head"], T + M["sleeve_play"]
    s = cyl(hd[0], hd[1]) + cyl(M["sleeve_d"], tube, hd[1])
    return s - cyl(M["hole"], tube + 0.01, hd[1]) - cyl(M["clear"], hd[1])


def cap():
    return cyl(M["cap"][0], M["cap"][1]) - cyl(M["clear"], M["cap"][1])


SPACER = X2 - W2 - 0.15                                     # on the shaft, between the wall and the crank


def spacer():
    return cyl(10.0, SPACER) - cyl(M["hole"] + 0.1, SPACER)


def cone(z0=0.0):
    """A pin's sunk head: wide at the bed, narrowing to the pivot's diameter."""
    c = M["cone"]
    return bd.Pos(0, 0, z0 + c[1] / 2) * bd.Cone(c[0] / 2, M["pivot_d"] / 2, c[1])


PIVOT_LEN = XI - XB - M["head_under"]                       # the rear arm's pin, head and all, to the wall: 4.0
PIVOT_SHORT = 0.4                                           # its end, inside the wall's outer face
PIVOT_PILOT = PIVOT_LEN + P.WALL - PIVOT_SHORT - 1.6        # its screw hole's depth: 7.0, to 1.6 from the head's face


def pivot_pin():
    """The rear arm's pivot: from inside, its head sunk under the arm's face, its shoulder against the wall, a cap
    and a screw outside (an M3 x 6: a x 10 is longer than the hole is deep, a x 8 has 0.6 mm to spare)."""
    c = M["cone"]
    s = cone() + cyl(M["pivot_d"], PIVOT_LEN - c[1], c[1]) + pin(M["pin_d"], P.WALL - PIVOT_SHORT, PIVOT_LEN)
    s -= bd.Pos(0, 0, 0.4) * bd.Box(M["cone"][0] + 1, 1.2, 0.8)       # a slot in its head, for a screwdriver to hold it
    return s - cyl(M["pilot_pin"], PIVOT_PILOT, 1.6)


PILOT_DEEP = 10.0                                           # a screw hole in a shaft's or a crank wheel's pin's end: an
                                                            # M3 x 10 through a cap goes 8.8 in (9.0 left it 0.2)
SHAFT_IN = XI - XA - M["head_under"]                        # the shaft inside the wall, head and all: 8.6
SHAFT_OUT = X2 + M["crank_t"] + 0.3 - W2                    # past the wall's outer face: 10.5


def shaft():
    """The front arm's shaft: a head sunk in the arm's face, a flat for the arm, round through the wall, a flat for
    the crank outside. Both flats are on the same side (+x here), and a line across the head lies over them: it is
    all that shows of the flat once the shaft is in the hub."""
    c, mk = M["cone"], M["mark"]
    s = cone() + dee(M["pivot_d"], SHAFT_IN - c[1], c[1], M["dee8"]) + cyl(M["pin_d"], P.WALL, SHAFT_IN)
    s += dee(M["pin_d"], SHAFT_OUT, SHAFT_IN + P.WALL, M["dee6"])
    s -= bd.Pos(M["dee8"], 0, mk[1] / 2) * bd.Box(mk[0], c[0] + 1, mk[1])
    top = SHAFT_IN + P.WALL + SHAFT_OUT
    return s - cyl(M["pilot_pin"], PILOT_DEEP, top - PILOT_DEEP)


# -- the lift ----------------------------------------------------------------------------------------------------------

SINK = M["head_under"] + M["cone"][0] / 2 + M["sink_room"] - M["pivot_bore"] / 2     # the seat's depth: 2.45


def _sink():
    """The seat for a pin's sunk head, cut in an arm's bed face: straight down as far as the head lies under the
    face, then a cone like the head's, sink_room larger all round, down to the bore."""
    r, under = M["cone"][0] / 2 + M["sink_room"], M["head_under"]
    return cyl(2 * r, under) + bd.Pos(0, 0, (under + SINK) / 2) * bd.Cone(r, M["pivot_bore"] / 2, SINK - under)


# An arm's lug, in the arm's own frame: the arm lies along +x, and -y is toward the lid once it stands in the box.
LUG = (M["lug"][0] * math.cos(math.radians(M["lug"][1])), -M["lug"][0] * math.sin(math.radians(M["lug"][1])))
SPAN = BOX["pivots"][1][0] - BOX["pivots"][0][0]             # between a side's two pivots, and so the bar's two pegs: 44


def _arm_outline(length):
    """An arm from above: 10 mm wide, its pivot end a 14 mm round (room for the pin's sunk head, 11 mm), and its
    lug, as wide, standing off the pivot to a round for the coupling bar's peg. The inside corner is rounded."""
    arm = LineString([(0, 0), (length, 0)]).buffer(M["arm_w"] / 2, 16).union(Point(0, 0).buffer(M["hub_d"] / 2, 24))
    lug = LineString([(0, 0), LUG]).buffer(M["arm_w"] / 2, 16).union(Point(*LUG).buffer(M["lug_boss"] / 2, 24))
    return arm.union(lug).buffer(4.0, 16).buffer(-4.0, 16)


def _lock(length):
    """The hole for an arm's assembly pin (MECH['lock']): through its tip, across its eye, half-way through its
    thickness, and upright in the box when the lid is shut. The floor's pin has the same hole (`floor`)."""
    turn = 90.0 - _angles(0.0)[1]
    return bd.Pos(length, 0, P.ARM_T / 2) * bd.Rot(0, 0, turn) * bd.Rot(0, 90, 0) * bd.Cylinder(M["lock"][0] / 2, M["arm_w"] + 8.0)


def arm_rear():
    """A rear lift arm, by the wall: its pivot eye at the origin, sunk for the pin's head, its tip eye BOX['arm']
    along +x, its lug to -y. The sunk face is the one toward the floor: down on the bed. Toward the wall a ring
    round the pivot takes up the arm's room there. The lug's end is cut to half, the half toward the floor: the
    coupling bar lies over it, in the same layer. The right side's: `arm_rear_L` is its mirror image."""
    length, (hf, _) = BOX["arm"], M["half"]
    e = M["ease"][0]                                           # both faces: the front arm passes one, the wall's pins the other
    s = eased(_arm_outline(length), 0, P.ARM_T, e, e) + cyl(M["hub_d"] - 2.0, M["arm_boss"], P.ARM_T)
    s -= cyl(2 * M["lug_thin"], P.ARM_T - hf + 0.01, hf, LUG)
    s -= cyl(M["pivot_bore"], P.ARM_T + M["arm_boss"]) + _sink() + cyl(M["eye"], P.ARM_T, 0, (length, 0))
    return s - cyl(M["hole"], P.ARM_T, 0, LUG) - _lock(length)


def arm_front():
    """A front lift arm, by the floor: at the origin a hub out to the wall with the shaft's D bore (its flat toward
    the tip) and the seat for the shaft's head; its tip eye BOX['arm'] along +x, its lug to -y. Hub up on the bed.
    The right side's: `arm_front_L` is its mirror image."""
    length = BOX["arm"]
    s = eased(_arm_outline(length), 0, P.ARM_T, over=M["ease"][1]) + cyl(M["hub_d"], HUB)   # eased toward the rear arm
    s -= dee(M["pivot_bore"], HUB, 0, M["dee8"] + 0.1) + _sink() + cyl(M["eye"], P.ARM_T, 0, (length, 0))
    return s - cyl(M["hole"], P.ARM_T, 0, LUG) - _lock(length)


PEG_REAR = M["half"][1] + M["half"][0] + M["peg_past"]      # the bar's rear peg: through the lug's half and past it, 4.1
PEG_FRONT = M["arm_gap"][1] + P.ARM_T                       # its front peg: across the gap and through the front lug, 4.6


def link():
    """The coupling bar, by the wall, between the two lugs of a side: its rear peg at the origin, its front peg
    SPAN along +x. It lies with its wall face down; both pegs stand up, toward the floor, and go through the lugs'
    holes. The wall is 0.8 mm behind the bar, so the pegs cannot come out: nothing else holds it. Its rear end is
    cut to half (the half toward the wall) where it lies over the rear arm's lug. The same part serves both sides."""
    (hf, gap), w = M["half"], M["link_w"]
    shp = LineString([(0, 0), (SPAN, 0)]).buffer(w / 2, 16)
    shp = shp.union(Point(0, 0).buffer(M["lug_boss"] / 2, 24)).union(Point(SPAN, 0).buffer(M["lug_boss"] / 2, 24))
    s = eased(shp, 0, P.ARM_T, under=M["ease"][0])             # eased toward the wall, where the gears' pins sit
    s -= cyl(2 * (M["lug_thin"] + 1.0), P.ARM_T - hf + 0.01, hf)
    return s + pin(M["pin_d"], PEG_REAR, hf) + pin(M["pin_d"], PEG_FRONT, P.ARM_T, (SPAN, 0))


EYE_STRIP = (36.0, 12.0)                                    # the strip of eyes: long, wide


def eye_strip():
    """A strip as thick as an arm with three eyes, MECH['eye_strip'], the smallest at the end with the cut corner:
    to try on the floor's pins if the arms' eyes turn out tight or loose there."""
    from shapely.geometry import Polygon
    n, w = EYE_STRIP
    s = slab(Polygon([(0, 3), (3, 0), (n, 0), (n, w), (0, w)]), 0, P.ARM_T)
    for i, d in enumerate(M["eye_strip"]):
        s -= cyl(d, P.ARM_T, 0, (n / 2 + (i - 1) * 11.0, w / 2))
    return s


STUB_REAR = XB + P.ARM_T - XE                               # from the floor's edge to the rear arm's outer face: 9.2
STUB_FRONT = XA + P.ARM_T - XE                              # and to the front arm's: 4.6


# The turntable is held from under the floor: its stem comes down through the plate, and a cap screwed to the stem's
# end turns with it in a recess in the plate's underside. Heights here are above the plate's underside.
STEM = P.PLATE - M["table_sink"] + M["table_play"]          # the stem, under the disc: 3.8
TABLE_CAP = P.PLATE - STEM - M["cap"][1]                    # the cap's lower face, where the screw's head sits: 1.0
HEAD_UNDER = M["head"][1] - TABLE_CAP                       # the head, below the plate's underside: 2.0
TABLE_TIP = TABLE_CAP + M["table_screw"]                    # the screw's tip: 9.0, of the 10 to the turntable's top
TABLE_PILOT = TABLE_TIP + 0.3 - (P.PLATE - STEM)            # the pilot's depth from the stem's end: 7.1


def lying_pin(length):
    """One of the floor's pins, along +x from the origin, its axis at z 0: round below and a roof above. Above is
    the side that lies on the plate (the floor prints underside up): MECH['pin_roof'] to each side there, then 45
    degrees out to the round, so no layer reaches past the one before it by more than its own height and none
    lies outside the pin's circle."""
    from shapely.geometry import Polygon
    r, w = M["pin_d"] / 2, M["pin_roof"]
    shp = Point(0, 0).buffer(r, 32).intersection(Polygon([(-w, r), (w, r), (w + 2 * r, -r), (-w - 2 * r, -r)]))
    return slab(shp, 0, length).rotate(bd.Axis.X, 90).rotate(bd.Axis.Z, 90)     # the shape's x to y, its y to z


def floor():
    """The rising floor: a plate with a pin on each side for each arm's tip, and in the middle a hole for the
    turntable's stem with a recess under it for the stem's cap. The rear pins are long, with a pad that keeps the
    rear arm out by the wall. The pins are roofed on top (`lying_pin`), and each has a hole down through it, in the
    middle of its arm, for the assembly pin (MECH['lock']). Its origin is the middle of its rear lower edge. It
    prints underside up."""
    n = BOX["plate_len"]
    s = bd.Pos(0, n / 2, P.PLATE / 2) * bd.Box(P.PLATE_W, n, P.PLATE)
    for y, reach, pad in ((BOX["pin_y"][0] - BOX["plate_rear"], STUB_REAR, XB - XE - 0.2),
                          (BOX["pin_y"][1] - BOX["plate_rear"], STUB_FRONT, M["arm_gap"][0] - 0.2)):
        for sx in (1, -1):
            s += bd.Pos(sx * (XE + pad / 2), y, P.PLATE / 2) * bd.Box(pad, 9.0, P.PLATE)
            s += bd.Pos(XE if sx > 0 else -XE - reach, y, P.PLATE / 2) * lying_pin(reach)
            s -= cyl(M["lock"][0], P.PLATE + 2.0, -1.0, (sx * (XE + reach - P.ARM_T / 2), y))   # the assembly pin's hole
    at = (0.0, BOX["turtle_y"] - BOX["plate_rear"])
    return s - cyl(M["table_bore"], P.PLATE, 0, at) - cyl(M["cap"][0] + 0.6, M["table_sink"], 0, at)


def turntable():
    """The disc the turtle stands on, its underside at z 0 and its stem below: the stem turns in the floor's hole,
    and a cap and an M3 x 6 on its end, under the floor, keep it there. It prints top down, stem up."""
    s = cyl(M["table_d"], P.TABLE) + cyl(M["table_stem"], STEM, -STEM)
    return s - cyl(M["pilot"], TABLE_PILOT, -STEM)


# -- the train ---------------------------------------------------------------------------------------------------------

def idler(i):
    """Idler i (1 to 3): a tooth along +x."""
    s = slab(G.shape(TEETH[i], MOD, 0.0, spokes=CC.SPOKES[i], hub=7.5), 0, T)
    return s - cyl(M["gear_bore"], T)


CRANK_SHOULDER = X3 - (X1 + T)                              # the crank wheel's pin, under the rod: 5.2
ROD_PIN = M["rod_t"] + 0.4


def crank_wheel():
    """The crank wheel: its pin along +x, the teeth phased to mesh with idler 3 when the pin is where the rod needs
    it with the lid shut. Not its own mirror image: the left side's is `crank_wheel_L`."""
    tooth = TRAIN["tooth_deg"][-1] - GR["alpha"]
    s = slab(G.shape(TEETH[-1], MOD, tooth, spokes=CC.SPOKES[-1], hub=7.5, boss=(GR["r"], 0.0, 5.0)), 0, T)
    s -= cyl(M["gear_bore"], T)
    at = (GR["r"], 0.0)
    s += cyl(M["shoulder_d"], CRANK_SHOULDER, T, at) + pin(M["pin_d"], ROD_PIN, T + CRANK_SHOULDER, at)
    return s - cyl(M["pilot_pin"], PILOT_DEEP, T + CRANK_SHOULDER + ROD_PIN - PILOT_DEEP, at)


def quadrant():
    """The lid's toothed quadrant, its hub at the origin as it stands with the lid shut, and the strap that lies
    along the lid's edge and screws to it. Handed: `quadrant_L`."""
    from shapely.geometry import box as rect
    st, hz = M["strap"], BOX["hinge"][1] - BOX["rim"]
    shp = G.shape(TEETH[0], MOD, TRAIN["tooth_deg"][0], span=TRAIN["quadrant_span"], hub=M["hub_r"])
    z0 = (P.LID - st[1]) / 2 - hz                              # the strap, centred on the lid's edge
    shp = shp.union(rect(0.0, z0, st[0] - st[1] / 2, z0 + st[1])).union(
        Point(st[0] - st[1] / 2, z0 + st[1] / 2).buffer(st[1] / 2, 12))
    s = slab(shp, 0, T) - cyl(M["gear_bore"], T)
    for x in M["strap_holes"]:
        s -= cyl(M["clear"], T, 0, (x, P.LID / 2 - hz))
    return s


CRANK = DRIVE["crank"]
ROD = float(np.linalg.norm(np.subtract(DRIVE["C0"], DRIVE["B0"])))


def _angles(lid=0.0):
    """Side-view angles (deg) at a lid angle: the arms' axis from pivot to tip, the crank from shaft to pin, the rod
    from the wheel's pin to the crank's pin."""
    s = CC.state("gears", lid)
    b = np.subtract(s["B"], s["A"])
    r = np.subtract(s["B"], s["C"])
    return s, 180.0 - s["arm"], math.degrees(math.atan2(b[1], b[0])), math.degrees(math.atan2(r[1], r[0]))


def crank():
    """The crank on the shaft: its D bore at the origin, its pin along +x. The bore's flat is where the shaft's is
    when the arm is down and the pin is where the rod needs it. Handed: `crank_L`."""
    _, arm_deg, crank_deg, _ = _angles(0.0)
    s = slab(LineString([(0, 0), (CRANK, 0)]).buffer(M["crank_w"] / 2, 16), 0, M["crank_t"])
    s -= dee(M["hole"], M["crank_t"], 0, M["dee6"] + 0.1, turn=arm_deg - crank_deg)
    at = (CRANK, 0.0)
    s += cyl(M["shoulder_d"], M["layer_gap"], M["crank_t"], at) + pin(M["pin_d"], ROD_PIN, M["crank_t"] + M["layer_gap"], at)
    return s - cyl(M["pilot_pin"], M["crank_t"] + M["layer_gap"] + ROD_PIN, 0, at)


def rod():
    s = slab(LineString([(0, 0), (ROD, 0)]).buffer(M["rod_w"] / 2, 16), 0, M["rod_t"])
    return s - cyl(M["rod_eye"], M["rod_t"]) - cyl(M["rod_eye"], M["rod_t"], 0, (ROD, 0))


# Every screw of the mechanism: where, its length, what it passes before its hole begins, how deep the hole is (None:
# right through), how many. One that is longer than its hole stops on the hole's end before its head is down, and what it
# should clamp stays loose: the pivot pins' M3 x 10 did, by 0.6 mm (found 2026-12-22), and that much play let the
# pins' heads stand out into the front arms' way. Each stops MECH['screw_spare'] short of its hole's end, or more.
SCREW_FITS = [
    ("a gear's sleeve, into its pin", M["sleeve_screw"], M["sleeve_head"][1] + M["pin_short"], PIN_LEN - 0.5, 8),
    ("a pivot pin's cap", M["pivot_screw"], M["cap"][1] + PIVOT_SHORT, PIVOT_PILOT, 2),
    ("a shaft's cap", 10, M["cap"][1], PILOT_DEEP, 2),
    ("a crank wheel's pin's cap", 10, M["cap"][1], PILOT_DEEP, 2),
    ("a crank's pin's cap", 10, M["cap"][1], None, 2),
    ("a hinge stud, into its nut", 16, M["sleeve_head"][1] + T + M["sleeve_play"] + STUD, None, 2),
    ("a quadrant's strap, into the lid's edge", 12, T, M["strap_pilot"], 4),
    ("the turntable's stem, through its cap", M["table_use"], M["cap"][1], TABLE_PILOT, 1),
]


# -- the body and the lid ----------------------------------------------------------------------------------------------

FITS = {"hole": M["hole"], "seat": 0.3, "nut_play": 0.4, "pilot": M["pilot"]}   # the body's and the lid's, stand-in or
                                                                                # not: PLA Basic's, as the trial found them


def inscription():
    """The front's raised words, in the box's own frame: read from the front, standing SH['text_up'] off it."""
    out = None
    for line, (z, size) in zip(P.INSCRIPTION, SH["text"]):
        t = bd.extrude(bd.Text(line, font_size=size, font_path=SH["font"]), SH["text_up"] + 0.3)
        b = t.bounding_box()                                          # its ink centred across; up, its capitals are
        t = bd.Pos(-(b.min.X + b.max.X) / 2, 0, 0) * t
        t = bd.Pos(0, BOX["depth"] - 0.3, z) * t.rotate(bd.Axis.X, 90).rotate(bd.Axis.Z, 180)
        out = t if out is None else out + t
    return out


def body(trial=False):
    """The box: the side walls with their holes, rings and ears, the rail along the rear of the top with the lid's
    two stops on it. trial: a thin front, rear and bottom, to print fast. Otherwise the box itself: full walls,
    and on the front two carved lines, the raised inscription and a thumb
    notch under the lid's edge."""
    w, d, rim = BOX["width"], BOX["depth"], BOX["rim"]
    tw = M["trial_wall"] if trial else P.WALL
    base = M["trial_base"] if trial else P.BASE
    fit = FITS
    s = bd.Pos(0, d / 2, rim / 2) * bd.Box(w, d, rim)
    s -= bd.Pos(0, d / 2, base + rim / 2) * bd.Box(w - 2 * P.WALL, d - 2 * tw, rim)
    r, k, t = BOX["rail"], P.RAIL_CHAMFER, P.RAIL_T                   # the rail and its cove
    s += prism_x([(tw - 0.01, rim), (r, rim), (r, rim - t + k), (r - k, rim - t), (tw - 0.01, rim - t - (r - k - tw))],
                 -XI - 0.01, XI + 0.01)
    hy, hz = BOX["hinge"]
    ear = M["ear_r"]
    lean = math.radians(BOX["lid_open"])                              # the stops: where the lid's top comes to rest
    top_rel = rim + P.LID - hz
    face = lambda z: hy - (top_rel - (z - hz) * math.cos(lean)) / math.sin(lean)
    hw, hh, hx = M["horn"]
    for sx in (1, -1):
        e = bd.Pos(sx * (XI + P.WALL / 2), hy, hz) * bd.Rot(0, 90, 0) * bd.Cylinder(ear, P.WALL)
        e += bd.Pos(sx * (XI + P.WALL / 2), hy, (rim - 2 + hz) / 2) * bd.Box(P.WALL, 2 * ear, hz - rim + 2)
        s += e
        s += prism_x([(1.0, rim - 0.01), (face(rim), rim - 0.01), (face(rim + hh), rim + hh), (1.0, rim + hh)],
                     sx * hx - hw / 2, sx * hx + hw / 2)
        for i, c in enumerate(CEN):                                   # a ring round each gear's pin
            dia = M["ear_ring_d"] if i == 0 else M["ring_d"]
            s += bd.Pos(sx * (W2 + M["ring"] / 2), c[0], c[1]) * bd.Rot(0, 90, 0) * bd.Cylinder(dia / 2, M["ring"])
        for c in list(CEN) + list(BOX["pivots"]):
            s -= bd.Pos(sx * (XI + P.WALL / 2), c[0], c[1]) * bd.Rot(0, 90, 0) * bd.Cylinder(fit["hole"] / 2, P.WALL + 2.0)
        f, seat_play = M["flange"], fit["seat"]
        for c in CEN[1:]:                                             # the gear pins' flanges, sunk in the inner face,
            seat = bd.Pos(sx * (XI + (f[1] + 0.1) / 2 - 0.01), c[0], c[1]) * bd.Rot(0, 90, 0) \
                * bd.Cylinder(f[0] / 2 + seat_play, f[1] + 0.1)
            s -= seat & (bd.Pos(sx * XI, c[0], c[1] + M["flange_flat"] + seat_play - 10) * bd.Box(6, 20, 20))    # flat up
        n, play = M["nut"], fit["nut_play"]                           # the hinge nut's pocket in the rail's end
        s -= bd.Pos(sx * (XI - (n[2] + play) / 2 + 0.01), hy, hz - n[1] / 2 - 0.2 + 10) * bd.Box(n[2] + play, n[0] + play, 20)
        for y in (BOX["plate_rear"] + 14, BOX["plate_rear"] + BOX["plate_len"] - 14):   # the floor's rests
            s += bd.Pos(sx * 28, y, base + M["pad"] / 2 - 0.01) * bd.Cylinder(M["pad_d"] / 2, M["pad"])
    if not trial:
        gw, gd = SH["groove"]
        for z in SH["lines"]:                                         # the carved lines: a V, so nothing overhangs
            s -= prism_x([(d + 0.01, z - gd - 0.01), (d - gd, z), (d + 0.01, z + gd + 0.01)], -w / 2 + 6, w / 2 - 6)
        tw_, th_, td_ = SH["thumb"]                                   # the thumb's notch: its bottom slopes up inward
        s -= prism_x([(d + 0.01, rim - th_), (d - td_, rim - th_ + td_), (d - td_, rim + 0.01), (d + 0.01, rim + 0.01)],
                     -tw_ / 2, tw_ / 2)
        s += inscription()
    return s


LID_HALF = W2 + M["lid_over"]
NOTCH_X = XI - M["notch"]                                             # the lid's rear corners stop here
NOTCH_Y = BOX["hinge"][0] + M["ear_r"] + 2.2             # past the ear and the hinge nut's corners as the lid swings


MIR_Y = BOX["mirror_y"]                                               # the mirror's middle
POCKET = (P.MIRROR[0] / 2 + SH["mirror_play"], P.MIRROR[1] / 2 + SH["mirror_play"])   # its pocket's half sizes
FRAME_X = POCKET[0] + SH["frame_side"]                                # the frame's half width
FRAME_Z = BOX["rim"] + SH["frame_deep"]                               # the frame's recess ends here: the frame's back
CEILING = FRAME_Z + SH["mirror_deep"]                                 # the pocket's ceiling
FRAME_SCREWS = [(sx * SH["frame_screws"][0], y) for y in SH["frame_screws"][1:] for sx in (1, -1)]
assert FRAME_X + SH["frame"][1] <= LID_HALF - M["strap_pilot"], "the frame's recess must stop short of the strap screws' holes"
FLOWER_AT = (-(LID_HALF - SH["flower"][0]), BOX["depth"] - SH["flower"][1])   # front right, seen from the front


def flower_shape():
    """The flower, from above, in the box's frame: five pointed petals joined at a round middle, one solid shape
    like the one on the turtle's shell. One petal points to the rear."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    r = SH["flower"][2]
    t = np.linspace(0.0, 1.0, 40)
    half, along = 0.30 * r * np.sin(math.pi * t) ** 0.8, 0.05 * r + 0.95 * r * t
    parts = [Point(0, 0).buffer(0.24 * r, 32)]
    for k in range(5):
        a = -math.pi / 2 + 2 * math.pi * k / 5
        dr, nr = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        ring = np.vstack([np.outer(along, dr) + np.outer(half, nr), (np.outer(along, dr) - np.outer(half, nr))[::-1]])
        parts.append(Polygon(ring).buffer(0))
    from shapely.affinity import translate
    return translate(unary_union(parts).simplify(0.01), *FLOWER_AT)


def frame_outline(grow=0.0):
    """The mirror's frame from above: a rectangle, its rear corners cut back like the lid's (the hinge nuts are
    there as the lid swings). grow: its recess in the lid is this much larger all round."""
    from shapely.geometry import box as rect
    f0, f1 = SH["frame_ends"]
    shp = rect(-FRAME_X, f0, FRAME_X, f1)
    for sx in (1, -1):
        x0, x1 = sorted((sx * (NOTCH_X - 0.8), sx * (FRAME_X + 1)))
        shp = shp.difference(rect(x0, f0 - 1, x1, NOTCH_Y + 0.8))
    return shp.buffer(grow, join_style=2) if grow else shp


def plug_shape(grow=0.0):
    """The flower as a part and as its hole in the lid: `flower_shape` with every corner rounded to 0.6 mm, the
    petals' tips and the notches between them, so that a nozzle can print both and one goes into the other."""
    shp = flower_shape().buffer(0.6, 16).buffer(-1.2, 16).buffer(0.6, 16)
    return shp.buffer(grow, 16) if grow else shp


FLOWER_SEAT = CEILING + SH["flange"][1]                                # the step in the pocket's ceiling ends here


def lid_flower(fit=None, marks=0):
    """The flower, a part of its own, in the box's frame as it sits with the lid shut: through its hole in the
    lid from inside, its face SH['flower_up'] above the lid's top, a flange round its back in the step in the
    pocket's ceiling, the mirror behind it. It prints as it lies here, flange down, in the turtle's green (yellow
    and black, mixed), so the mix faces up. fit: this much smaller than the hole all round. marks: the flange is
    cut away beyond this many petals' tips, to tell the three fits apart."""
    fit = SH["flower_fits"][1] if fit is None else fit
    wide, thick = SH["flange"]
    flange, r = plug_shape(wide), SH["flower"][2]
    for k in range(marks):
        a = -math.pi / 2 + 2 * math.pi * k / 5
        flange = flange.difference(Point(FLOWER_AT[0] + (r + 1.3) * math.cos(a), FLOWER_AT[1] + (r + 1.3) * math.sin(a)).buffer(1.9))
    body = plug_shape(-fit)
    return slab(flange.union(body), CEILING, FLOWER_SEAT) + slab(body, FLOWER_SEAT, BOX["rim"] + P.LID + SH["flower_up"])


def border_shape():
    """The lid's carved border, from above: a line SH['groove'] wide, round-cornered, inside the lid's edges and
    the notches at its rear corners."""
    from shapely.geometry import box as rect
    inset, r = SH["border"]
    line = rect(-LID_HALF + inset, NOTCH_Y + inset, LID_HALF - inset, BOX["depth"] - inset).buffer(-r).buffer(r, 16)
    return line.buffer(SH["groove"][0] / 2, 8).difference(line.buffer(-SH["groove"][0] / 2, 8))


def lid(trial=False):
    """The lid, as it lies shut, in the box's own frame (how it prints: `lid_on_bed`). Its rear corners
    are cut back round the ears; the quadrants' straps screw into its edges. trial: an open frame, no mirror.
    Otherwise the lid itself: in its underside the mirror's pocket and, round it, the recess for the mirror's frame
    with four screw holes, and in the pocket's ceiling the step for the flower's flange; in its top the border line;
    through its top the flower's hole."""
    y0, d, rim = BOX["lid_y0"], BOX["depth"], BOX["rim"]
    pilot = FITS["pilot"]
    s = bd.Pos(0, (y0 + d) / 2, rim + P.LID / 2) * bd.Box(2 * LID_HALF, d - y0, P.LID)
    for sx in (1, -1):
        s -= bd.Pos(sx * (NOTCH_X + 10), (y0 - 1 + NOTCH_Y) / 2, rim + P.LID / 2) * bd.Box(20, NOTCH_Y - y0 + 1, P.LID + 1)
        for x in M["strap_holes"]:
            s -= bd.Pos(sx * (LID_HALF - M["strap_pilot"] / 2), BOX["hinge"][0] + x, rim + P.LID / 2) * bd.Rot(0, 90, 0) \
                * bd.Cylinder(pilot / 2, M["strap_pilot"] + 0.02)
    if trial:
        s -= bd.Pos(0, (NOTCH_Y + 14 + d - 14) / 2, rim + P.LID / 2) * bd.Box(2 * LID_HALF - 32, d - 28 - NOTCH_Y, P.LID + 1)
        return s
    s -= slab(frame_outline(SH["frame"][1]), rim - 1, FRAME_Z)
    s -= bd.Pos(0, MIR_Y, FRAME_Z + SH["mirror_deep"] / 2 - 0.01) * bd.Box(2 * POCKET[0], 2 * POCKET[1], SH["mirror_deep"] + 0.02)
    for x, y in FRAME_SCREWS:
        s -= cyl(pilot, SH["pilot_deep"] + 0.01, FRAME_Z - 0.01, (x, y))
    top = rim + P.LID
    s -= slab(border_shape(), top - SH["groove"][1], top + 0.01)
    s -= slab(plug_shape(), CEILING - 0.01, top + 0.01)
    s -= slab(plug_shape(SH["flange"][0] + SH["flange_play"]), CEILING - 0.01, FLOWER_SEAT)
    return s


def mirror_frame():
    """The mirror's frame, in the box's frame as it sits with the lid shut: let into the lid's underside over the
    mirror's edges, a boss under each of its four screws. It prints the other way up: bosses up."""
    t, lap = SH["frame"][0], SH["lap"]
    z0 = FRAME_Z - t                                                  # its face, toward the turtle
    s = slab(frame_outline(), z0, FRAME_Z)
    ox, oy = P.MIRROR[0] / 2 - lap, P.MIRROR[1] / 2 - lap
    s -= bd.Pos(0, MIR_Y, z0 + t / 2) * bd.Box(2 * ox, 2 * oy, t + 1)
    inner = [e for e in s.edges() if abs(e.center().Z - z0) < 1e-6 and abs(e.center().X) < ox + 0.01
             and abs(e.center().Y - MIR_Y) < oy + 0.01]
    s = bd.chamfer(inner, 0.8)                                        # the opening's edge, eased toward the turtle
    bw, bh = SH["boss"]
    for x, y in FRAME_SCREWS:
        s += cyl(bw, bh + 0.01, z0 - bh, (x, y))
    for x, y in FRAME_SCREWS:
        s -= cyl(M["clear"], bh + t + 0.02, z0 - bh - 0.01, (x, y))
    return s


MIRROR_BACK = (FRAME_Z + P.mirror_seat() + CEILING) / 2                # the glass's back, in the middle of its slack
MIRROR_FACE = MIRROR_BACK - P.MIRROR_T                                 # and its face, down inside the frame's opening


def mirror(part=None):
    """The glass (bought, not printed), for the pictures and the clash check: bevelled round its face, lying by its
    bevel on the frame's edge. part: "flat", its flat middle alone (what shows a true image); "bevel", the rest."""
    (w, d), t, e, b = P.MIRROR, P.MIRROR_T, P.MIRROR_EDGE, P.MIRROR_BEVEL
    flat = bd.Pos(0, MIR_Y, MIRROR_BACK - t / 2) * bd.Box(w - 2 * b, d - 2 * b, t)
    if part == "flat":
        return flat
    whole = bd.Pos(0, MIR_Y, MIRROR_BACK - e / 2) * bd.Box(w, d, e)
    whole += bd.loft([bd.Pos(0, MIR_Y, MIRROR_BACK - e) * bd.Rectangle(w, d),
                      bd.Pos(0, MIR_Y, MIRROR_FACE) * bd.Rectangle(w - 2 * b, d - 2 * b)])
    return whole - flat if part == "bevel" else whole


def frame_screw_heads():
    """The frame's four screw heads, under their bosses (socket heads: 5.5 across, 3 tall)."""
    z = FRAME_Z - SH["frame"][0] - SH["boss"][1]
    return [cyl(5.5, 3.0, z - 3.0, at) for at in FRAME_SCREWS]


def gauge():
    """Printed before the box and the lid, in their brown: what only a print can show. A slab like the lid (9 mm)
    with a piece of wall like the body's (5 mm) standing on one edge. On the wall, outside: a carved line and a
    raised word, as on the front. In the slab: three upright screw holes (2.5, 2.7, 2.9) as the mirror frame's,
    three lying ones in its edge (the same) as the strap screws', and the flower's bed in its top (`gauge_flower`).
    The slab's top is how the lid's top will look; its underside is the plate's texture. The pin holes, the seat
    and the nut's pocket it had for Wood are gone: in this filament the trial has shown them."""
    L_, W_, H_ = GAUGE
    s = bd.Pos(L_ / 2, W_ / 2, P.LID / 2) * bd.Box(L_, W_, P.LID)
    s += bd.Pos(27.0, P.WALL / 2, H_ / 2) * bd.Box(54.0, P.WALL, H_)                   # the wall: its outside is y = 0
    gd = SH["groove"][1]                                               # a carved line and a word, on the outside
    line = prism_x([(0.01, -gd - 0.01), (-gd, 0.0), (0.01, gd + 0.01)], 4.0, 50.0)
    s -= bd.Pos(0, 0, 15.5) * line.mirror(bd.Plane.XZ)
    word = bd.extrude(bd.Text(P.INSCRIPTION[1], font_size=SH["text"][0][1], font_path=SH["font"]), SH["text_up"] + 0.3)
    s += bd.Pos(27.0, 0.3, 7.0) * word.rotate(bd.Axis.X, 90)
    for x, dia in zip((10.0, 20.0, 30.0), SH["pilots"]):              # upright, as the frame's screws go in
        s -= cyl(dia, SH["pilot_deep"] + 0.01, P.LID - SH["pilot_deep"], (x, 17.0))
        s -= bd.Pos(x, W_ - M["strap_pilot"] / 2, P.LID / 2) * bd.Rot(90, 0, 0) * bd.Cylinder(dia / 2, M["strap_pilot"] + 0.02)
    return s - gauge_flower(0.01)


GAUGE = (82.0, 30.0, 21.0)                                            # the gauge: long, deep, tall
GAUGE_FLOWER = (68.0, 16.0)                                           # its flower's middle


def gauge_flower(over=0.0):
    """The flower in the gauge's top: the lid's own, the same size and depth, printed in the same mix."""
    from shapely.affinity import translate
    shp = translate(flower_shape(), GAUGE_FLOWER[0] - FLOWER_AT[0], GAUGE_FLOWER[1] - FLOWER_AT[1])
    return slab(shp, P.LID - SH["inlay"], P.LID + over)


# -- the parts list ----------------------------------------------------------------------------------------------------

def on_bed(solid, turn_over=False):
    """Stand a solid on the bed, its bounding box's corner at the origin."""
    if turn_over:
        solid = solid.rotate(bd.Axis.Y, 180)
    b = solid.bounding_box()
    return bd.Pos(-b.min.X, -b.min.Y, -b.min.Z) * solid


def flower_on_bed(i):
    """The i-th of the three flowers (0: the snuggest), flange down, each in its own place: the three are one
    project, put together as they lie here, 1 to 3 from the left."""
    return bd.Pos(32.0 * i, 0, 0) * on_bed(lid_flower(SH["flower_fits"][i], i + 1))


# name: (how to make it on the bed, how many, what it prints in, what it is)
PARTS = {
    "body_trial": (lambda: on_bed(body(trial=True)), 1, "BROWN", "the trial's stand-in for the box: upright"),
    "lid_trial": (lambda: on_bed(lid(trial=True)), 1, "BROWN", "the trial's stand-in for the lid: an open frame, flat"),
    "floor": (lambda: on_bed(floor(), turn_over=True), 1, "BLACK", "the rising floor: flat, its underside (the round recess) up"),
    "turntable": (lambda: on_bed(turntable(), turn_over=True), 1, "BLACK", "the disc the turtle stands on, top down, stem up"),
    "arm_rear": (lambda: on_bed(arm_rear()), 1, "BLACK", "the right rear lift arm, flat: the sunk eye down, the ring up"),
    "arm_rear_L": (lambda: on_bed(arm_rear().mirror(bd.Plane.XZ)), 1, "BLACK", "the left side's"),
    "arm_front": (lambda: on_bed(arm_front()), 1, "BLACK", "the right front lift arm, on its shaft: a D bore in a tall hub, hub up"),
    "arm_front_L": (lambda: on_bed(arm_front().mirror(bd.Plane.XZ)), 1, "BLACK", "the left side's"),
    "link": (lambda: on_bed(link()), 2, "BLACK", "the coupling bars, one a side, between the two arms' lugs: pegs up"),
    "eye_strip": (eye_strip, 1, "BLACK", "three eyes to try on the floor's pins: flat"),
    "pivot_pin": (pivot_pin, 2, "BLACK", "the rear arms' pivots: head down"),
    "shaft": (shaft, 2, "BLACK", "the front arms' shafts: head down"),
    "spacer": (spacer, 2, "BLACK", "on each shaft, between the wall and the crank"),
    "gear_pin": (gear_pin, 8, "BLACK", "one a gear, through the wall from inside: flange down"),
    "sleeve": (sleeve, 8, "WHITE", "one a gear, over its pin from outside: head down"),
    "hinge_stud": (hinge_stud, 2, "BLACK", "the lid's hinge, through each quadrant and ear from outside: head down"),
    "hinge_nut": (hinge_nut, 2, "BROWN", "the hinge studs' nuts: they drop into the rail's ends"),
    "cap": (cap, 9, "WHITE", "under a screw's head: each pivot pin, shaft, crank pin and wheel pin, and the turntable's stem"),
    "idler_1": (lambda: idler(1), 2, "BLACK", f"{TEETH[1]} teeth"),
    "idler_2": (lambda: idler(2), 2, "BLACK", f"{TEETH[2]} teeth, five spokes"),
    "idler_3": (lambda: idler(3), 2, "BLACK", f"{TEETH[3]} teeth"),
    "crank_wheel": (crank_wheel, 1, "BLACK", f"{TEETH[4]} teeth, four spokes, its pin up: the right side's"),
    "crank_wheel_L": (lambda: mirrored(crank_wheel()), 1, "BLACK", "the left side's"),
    "quadrant": (lambda: on_bed(quadrant()), 1, "BLACK", "the lid's toothed quadrant and strap: the right side's"),
    "quadrant_L": (lambda: on_bed(mirrored(quadrant())), 1, "BLACK", "the left side's"),
    "crank": (crank, 1, "BLACK", "on the shaft, its pin up: the right side's"),
    "crank_L": (lambda: mirrored(crank()), 1, "BLACK", "the left side's"),
    "rod": (rod, 2, "BLACK", "from the crank wheel's pin to the crank's"),
    "gauge": (gauge, 1, "BROWN", "printed before the box and lid: screw holes, a carved line, a raised word, the flower"),
    "gauge_flower": (gauge_flower, 1, "GREEN", "the flower in the gauge's top: yellow and black, mixed"),
    "body": (lambda: on_bed(body()), 1, "WOOD", "the box: upright"),
    "lid": (lambda: on_bed(lid(), turn_over=True), 1, "WOOD", "the lid: top down, the mirror's pocket up"),
    **{f"flower_{i + 1}": (lambda i=i: flower_on_bed(i), 1, "GREEN", f"the lid's flower, face up: {what}")
       for i, what in enumerate(("the snuggest fit, one petal's flange cut", "the middle fit, two cut", "the easiest fit, three cut"))},
    "mirror_frame": (lambda: on_bed(mirror_frame(), turn_over=True), 1, "WOOD", "holds the mirror in the lid: bosses up"),
}
ARMS = ("arm_rear", "arm_rear_L", "arm_front", "arm_front_L", "link", "eye_strip")
INLAID = {"gauge_flower": "gauge"}                                     # a part printed inside another, in its top layers
FLOWERS = ("flower_1", "flower_2", "flower_3")
BOX_PARTS = ["gauge", "gauge_flower", "body", "lid", *FLOWERS, "mirror_frame"]    # the box's own
TRIAL_PARTS = [k for k in PARTS if k not in BOX_PARTS]                 # the mechanism and the trial's stand-ins
GEARS = ("idler_1", "idler_2", "idler_3", "crank_wheel", "crank_wheel_L", "quadrant", "quadrant_L", "crank", "crank_L", "rod")

# project: ({part: copies on the plate}, its colour). One colour a plate, but for the gauge: a project of two
# colours is one object of two parts, the second in the mixed green (print3mf.MIXES). The lid's flowers are the
# mixed green alone.
JOBS = {
    "trial_body": ({"body_trial": 1}, "BROWN"),
    "trial_lid": ({"lid_trial": 1}, "BROWN"),
    "black_floor": ({"floor": 1, "turntable": 1, "cap": 1}, "BLACK"),   # the cap is the one under the floor, where no
                                                                      # one sees it. Brown until 2026-12-23
    "brown_nuts": ({"hinge_nut": 2}, "BROWN"),
    "black_gears": ({k: PARTS[k][1] for k in GEARS}, "BLACK"),
    "black_pins": ({k: PARTS[k][1] for k in ("gear_pin", "hinge_stud", "pivot_pin", "shaft", "spacer")}, "BLACK"),
    "black_arms": ({k: PARTS[k][1] for k in ARMS}, "BLACK"),
    "white_caps": ({"sleeve": 8, "cap": 8}, "WHITE"),
    "black_cranks": ({"crank_wheel": 1, "crank_wheel_L": 1, "crank": 1, "crank_L": 1, "rod": 2}, "BLACK"),   # of
                                    # black_gears, the four with screw holes and the rods, for gears printed before
    "box_gauge": ({"gauge": 1, "gauge_flower": 1}, "BROWN+GREEN"),
    "box_body": ({"body": 1}, "WOOD"),
    "box_lid": ({"lid": 1}, "WOOD"),
    "box_flower": ({k: 1 for k in FLOWERS}, "GREEN"),
    "box_frame": ({"mirror_frame": 1}, "WOOD"),
}
REFIT_JOBS = ["black_cranks"]                                          # parts that another project holds too
BOX_JOBS = [k for k in JOBS if k.startswith("box_")]
TRIAL_JOBS = [k for k in JOBS if k not in BOX_JOBS and k not in REFIT_JOBS]
for _job, (_parts, _mat) in JOBS.items():                              # a plate of one colour holds parts of that colour
    assert all(PARTS[p][2] in _mat.split("+") or (p, _job) == ("cap", "black_floor") for p in _parts), _job


# -- the box put together ----------------------------------------------------------------------------------------------

def assembly(lid_deg=0.0, trial=True, both=False):
    """{name: solid} with the lid at lid_deg: the body, the lid, the floor, and the right side's mechanism (both: the
    left side's too, mirrored)."""
    s, arm_deg, crank_deg, rod_deg = _angles(lid_deg)
    hy, hz = BOX["hinge"]
    out = {"body": body(trial)}
    swing = lambda part: part.rotate(bd.Axis((0, hy, hz), (1, 0, 0)), s["lid"])
    out["lid"] = swing(lid(trial))
    if not trial:
        out["flower"] = swing(lid_flower())
        out["mirror"] = swing(mirror("flat"))
        out["mirror bevel"] = swing(mirror("bevel"))
        out["mirror frame"] = swing(mirror_frame())
        for i, h in enumerate(frame_screw_heads(), 1):
            out[f"frame screw {i}"] = swing(h)
    py, pz = s["plate"]
    out["floor"] = bd.Pos(0, py, pz) * floor()
    out["turntable"] = bd.Pos(0, s["turtle_y"], pz + P.PLATE) * turntable()
    out["table cap"] = bd.Pos(0, s["turtle_y"], pz + TABLE_CAP) * cap()
    out["table screw"] = bd.Pos(0, s["turtle_y"], pz - HEAD_UNDER) * cyl(*M["head"])
    side = {}
    side["rear arm"] = place(arm_rear(), s["pivots"][PLAIN], XB, arm_deg)
    side["front arm"] = place(arm_front(), s["pivots"][DRIVEN], XA, arm_deg)
    side["coupling bar"] = place(link(), s["lugs"][PLAIN], XB + P.ARM_T, flip=True)
    side["pivot pin"] = place(pivot_pin(), s["pivots"][PLAIN], XB + M["head_under"])
    side["pivot cap"] = place(cap(), s["pivots"][PLAIN], W2)
    side["shaft"] = place(shaft(), s["pivots"][DRIVEN], XA + M["head_under"], arm_deg)
    side["spacer"] = place(spacer(), s["pivots"][DRIVEN], W2 + 0.05)
    side["crank"] = place(crank(), s["pivots"][DRIVEN], X2, crank_deg)
    side["shaft cap"] = place(cap(), s["pivots"][DRIVEN], W2 + SHAFT_OUT)
    turn = G.turns(TEETH, s["lid"])
    head_out = X1 + T + M["sleeve_play"] + M["sleeve_head"][1]         # the sleeves' and the studs' outer faces
    side["hinge stud"] = place(hinge_stud(), CEN[0], head_out, flip=True)
    side["hinge nut"] = place(hinge_nut(), CEN[0], XI, flip=True)
    for i, c in enumerate(CEN[1:], 1):
        side[f"pin {i}"] = place(gear_pin(), c, XI, 90.0)
        side[f"sleeve {i}"] = place(sleeve(), c, head_out, flip=True)
    side["quadrant"] = place(quadrant(), CEN[0], X1, s["lid"])
    for i in (1, 2, 3):
        side[f"idler {i}"] = place(idler(i), CEN[i], X1, TRAIN["tooth_deg"][i] + turn[i])
    side["crank wheel"] = place(crank_wheel(), CEN[4], X1, GR["alpha"] + turn[4])
    side["rod"] = place(rod(), s["C"], X3, rod_deg)
    side["wheel pin cap"] = place(cap(), s["C"], X3 + ROD_PIN)
    side["crank pin cap"] = place(cap(), s["B"], X3 + ROD_PIN)
    out.update(side)
    if both:
        out.update({k + " (left)": mirrored(v) for k, v in side.items()})
    return out


def colour_of(name):
    """The colour (params.COLOURS) of a part of `assembly`, by its name there."""
    n = name.replace(" (left)", "")
    if n in ("body", "lid", "mirror frame"):
        return "WOOD"
    if n == "hinge nut":
        return "BROWN"
    if n == "flower":
        return "GREEN"
    return "WHITE" if n.endswith("cap") or n.startswith("sleeve") else "BLACK"


def turtle_gap(lid_deg, every=7):
    """The least distance (mm) from the turtle, standing on its tape on the turntable with the lid at lid_deg, to the lid's
    underside and what hangs from it (the frame's bosses and screw heads), and what it is nearest to. The
    turtle is its file's points, grown to the height Mike measured; they are in scratch/ (run turtle.py)."""
    import turtle as T
    cl = np.load(T.CLOUD)
    s = CC.state("gears", lid_deg)
    k = P.TURTLE["h"] / P.TURTLE["file_size"][2]
    p = cl["p"][::every].astype(float) * k + np.array([0.0, s["turtle_y"], s["plate"][1] + P.PLATE + P.TABLE + P.TAPE])
    hy, hz = BOX["hinge"]
    a = math.radians(s["lid"])                                         # into the lid's own frame: the lid shut
    y, z = p[:, 1] - hy, p[:, 2] - hz
    q = np.stack([p[:, 0], hy + y * math.cos(a) + z * math.sin(a), hz - y * math.sin(a) + z * math.cos(a)], axis=1)

    def to_box(lo, hi):
        d = np.maximum(np.maximum(np.subtract(lo, q), q - np.array(hi)), 0.0)
        return float(np.linalg.norm(d, axis=1).min())

    rim, low = BOX["rim"], FRAME_Z - SH["frame"][0] - SH["boss"][1] - 3.0
    gaps = {"the lid": to_box((-LID_HALF, BOX["lid_y0"], rim), (LID_HALF, BOX["depth"], rim + P.LID))}
    for i, (x, y0) in enumerate(FRAME_SCREWS, 1):
        r = SH["boss"][0] / 2
        gaps[f"frame screw {i}"] = to_box((x - r, y0 - r, low), (x + r, y0 + r, rim))
    name = min(gaps, key=gaps.get)
    return gaps[name], name


def turtle_base(every=3):
    """How far (mm) the turtle's base, where it touches the turntable (its lowest 0.3 mm), reaches from the turtle's
    middle: across, toward the tail and nose, and at most. Its points are in scratch/ (run turtle.py)."""
    import turtle as T
    k = P.TURTLE["h"] / P.TURTLE["file_size"][2]
    p = np.load(T.CLOUD)["p"][::every].astype(float) * k
    b = p[p[:, 2] < 0.3]
    return {"across": float(b[:, 0].max() - b[:, 0].min()), "along": float(b[:, 1].max() - b[:, 1].min()),
            "reach": float(np.hypot(b[:, 0], b[:, 1]).max())}


def clashes(lid_deg, trial=True):
    """Every pair of parts whose solids share more than a sliver (0.5 mm3) with the lid at lid_deg. Parts that fit
    one in another are drawn with their clearances, so they share nothing either."""
    a = assembly(lid_deg, trial)
    names = list(a)
    boxes = {n: a[n].bounding_box() for n in names}
    bad = []
    for i, n1 in enumerate(names):
        for n2 in names[i + 1:]:
            b1, b2 = boxes[n1], boxes[n2]
            if b1.min.X > b2.max.X or b2.min.X > b1.max.X or b1.min.Y > b2.max.Y or b2.min.Y > b1.max.Y \
                    or b1.min.Z > b2.max.Z or b2.min.Z > b1.max.Z:
                continue
            common = a[n1] & a[n2]
            vol = common.volume if common is not None and hasattr(common, "volume") else 0.0
            if vol > 0.5:
                bad.append((n1, n2, round(vol, 1)))
    return bad


def lock_pins(trial=True):
    """The four assembly pins with the lid shut (the right side's two): each a straight piece of filament standing in
    its arm's tip and the floor's pin, from just under the tip upward. Returns [(name, the most it shares with any
    part but the lid, that part)]: nothing, if the holes line up and its tail is clear of everything."""
    a = assembly(0.0, trial)
    s = CC.state("gears", 0.0)
    (hole, thick, long), out = M["lock"], []
    for name, x, i in (("rear", XB + P.ARM_T / 2, PLAIN), ("front", XA + P.ARM_T / 2, DRIVEN)):
        y, z = np.array(s["pivots"][i]) + BOX["arm"] * np.array([math.cos(math.radians(_angles(0.0)[1])),
                                                                  math.sin(math.radians(_angles(0.0)[1]))])
        rod = cyl(thick, long, z - M["arm_w"] / 2 - 1.0, (x, y))
        worst = (0.0, "")
        for n, part in a.items():
            if n == "lid" or n.startswith(("mirror", "flower", "frame screw", "quadrant")):
                continue
            common = rod & part
            vol = common.volume if common is not None and hasattr(common, "volume") else 0.0
            worst = max(worst, (round(vol, 2), n))
        out.append((name, *worst))
    return out


BEFORE_LIFT = ("pin 1", "pin 2", "pin 3", "pin 4")       # what the sheet puts in from inside before the lift (its part A)


def ways_in(trial=False):
    """Lid shut, the lift in: for each gear pin, which parts of the lift lie in its way in (its own length, straight
    in from the wall's inner face). A pin with something in its way must be in the wall before the lift is: the
    crank wheel's was left for after it until 2026-12-24, and the front arm lies across its hole (Mike: "Step C.1,
    the arm blocks the gear pin hole"). No floor height frees it: raised, the floor is beside the hole or over it."""
    a = assembly(0.0, trial)
    f, out = M["flange"], {}
    need = f[1] + PIN_LEN
    for i, c in enumerate(CEN[1:], 1):
        way = bd.Pos(XI - need / 2 - 0.05, c[0], c[1]) * bd.Rot(0, 90, 0) * bd.Cylinder(f[0] / 2, need)
        hit = []
        for n in ("rear arm", "front arm", "coupling bar", "floor", "turntable"):
            common = a[n] & way
            if common is not None and hasattr(common, "volume") and common.volume > 0.5:
                hit.append(n)
        out[f"pin {i}"] = hit
    return out


def sizes():
    out = {}
    for name, (make, n, mat, what) in PARTS.items():
        s = make()
        b = s.bounding_box()
        out[name] = {"copies": n, "material": mat, "what": what, "volume_cm3": round(s.volume / 1000, 2),
                     "bed_mm": [round(b.max.X - b.min.X, 1), round(b.max.Y - b.min.Y, 1), round(b.max.Z - b.min.Z, 1)],
                     "solids": len(s.solids()), "on_bed": abs(b.min.Z) < 0.01 or name in INLAID}
    return out


def write_stl(shape, path, chord=0.01, angle=0.2):
    """A binary STL whose flats stay within `chord` of the true surface (copied from Homebody's mule.write_stl:
    build123d's own export takes its tolerance as relative, and round things came out with 63 flats). A part that
    has not changed keeps its file and its date."""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.StlAPI import StlAPI_Writer
    BRepTools.Clean_s(shape.wrapped)
    BRepMesh_IncrementalMesh(shape.wrapped, chord, False, angle, True).Perform()
    w = StlAPI_Writer()
    w.ASCIIMode = False
    path = pathlib.Path(path)
    new = path.with_name(path.name + ".new")
    ok = w.Write(shape.wrapped, str(new))
    if ok and path.exists() and path.read_bytes() == new.read_bytes():
        new.unlink()
    elif ok:
        new.replace(path)
    return ok


def export():
    STL.mkdir(parents=True, exist_ok=True)
    for old in STL.glob("*.stl"):                     # a part no longer drawn leaves no file behind
        if old.stem not in PARTS:
            old.unlink()
    for name, (make, n, mat, what) in PARTS.items():
        assert write_stl(make(), STL / f"{name}.stl"), name
    info = sizes()
    (HERE / "export" / "box.json").write_text(json.dumps(info, indent=1))
    return info


def checks(angles=(0.0, 20.0, 45.0, 70.0, 91.0, 96.0)):
    ok = True
    info = sizes()
    for name, d in info.items():
        good = d["solids"] == 1 and d["on_bed"] and max(d["bed_mm"][:2]) <= 320 and d["bed_mm"][2] <= 325
        ok &= good
        print(f"  {'ok  ' if good else 'FAIL'}  {name:14} x{d['copies']:<2} {d['bed_mm']} mm, {d['volume_cm3']} cm3, "
              f"{d['solids']} body" + ("" if d["on_bed"] else ", not on the bed"))
    for trial, what in ((True, "the trial"), (False, "the box itself")):
        for lid_deg in angles:
            bad = clashes(lid_deg, trial)
            ok &= not bad
            print(f"  {'ok  ' if not bad else 'FAIL'}  {what}, lid at {lid_deg:.0f} deg: " + ("no two parts share space" if not bad else
                  "; ".join(f"{a} and {b} share {v} mm3" for a, b, v in bad)))
    for trial, what in ((True, "the trial"), (False, "the box itself")):
        pins = lock_pins(trial)
        good = all(v <= 0.01 for _, v, _ in pins)
        ok &= good
        print(f"  {'ok  ' if good else 'FAIL'}  {what}, lid shut: a straight {M['lock'][1]} mm filament, {M['lock'][2]:.0f} mm long, "
              f"stands in each arm's tip and its floor pin and touches nothing" + ("" if good else
              ": " + "; ".join(f"the {n} one shares {v} mm3 with {p}" for n, v, p in pins)))
    ways = ways_in()
    late = [n for n, hit in ways.items() if hit and n not in BEFORE_LIFT]
    ok &= not late
    names = dict(zip(ways, P.GEARS["names"][1:]))
    print(f"  {'ok  ' if not late else 'FAIL'}  lid shut, the lift lies across the way in of "
          + ", ".join(f"{names[n]}'s pin ({' and '.join(hit)})" for n, hit in ways.items() if hit)
          + ": every gear pin goes in before the lift" + ("" if not late else f" (not {', '.join(late)})"))
    gaps = [(turtle_gap(float(deg)), deg) for deg in range(0, int(BOX["lid_open"]) + 1, 4)]
    (least, name), at = min(gaps)
    good = least >= 3.0
    ok &= good
    print(f"  {'ok  ' if good else 'FAIL'}  the turtle, on its {P.TAPE} mm of tape, is never nearer than {least:.1f} mm to the lid and its mirror's "
          f"frame and screws (nearest: {name}, lid at {at} deg; 3 or more)")
    return ok


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] != "check":
        export()
        print("wrote", STL)
    sys.exit(0 if checks() else 1)
