"""Each concept's motion against the lid's angle, in the side section (y forward, z up).

    .venv/bin/python linkage.py          -> export/linkage.json, and a table
    .venv/bin/python linkage.py synth    -> the search that chose params.RODS and params.STAY

The lift is the same in all three: the floor on two parallel arms a side, pivots in front of its pins, so it rises
`travel` and sways toward the rear at half height. The two arms alone do not keep it level: at half height they lie
level, in line with the floor's pins, and the floor can tip about its front pins (found on the trial, 2026-12-21:
`level`). The chosen box has a coupling bar between the two arms of a side for that (`lug_pins`); the two concepts
not chosen were never given one. The concepts differ in how the lid turns the arms:

  rods    a pin on the lid's cheek, a rod, a crank on the front arm's shaft: all outside the wall. At full open the rod
          lies along the line through the hinge (a toggle), so the floor's weight cannot turn the lid.
  gears   (chosen) a toothed quadrant on the lid, three idlers and a crank wheel; a rod from the wheel's pin to a
          crank on the front arm's shaft, which toggles just before full open. Its lid hinges on a rail.
  chest   a tall lid; a stay inside from a lug in the lid to the rear arm.

Everything here is two-dimensional: parts at different x may cross in this view without meeting. The sweep in three
dimensions belongs to the detailed design.
"""

import json
import math
import pathlib
import sys

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import gears as G
import params as P
import turtle as T

HERE = pathlib.Path(__file__).parent
OUT = HERE / "export" / "linkage.json"
STEPS = 197


def u(a):
    return np.array([math.cos(a), math.sin(a)])


def rot(p, c, a):
    """p turned a radians counter-clockwise about c."""
    p, c = np.asarray(p, float), np.asarray(c, float)
    s, k = math.sin(a), math.cos(a)
    d = p - c
    return c + np.array([k * d[0] - s * d[1], s * d[0] + k * d[1]])


# -- the four-bar: lid point C, rod, crank point B on a shaft at A -----------------------------------------------------

def fourbar(H, A, C0, B0, lid_deg):
    """The crank's turn (radians, counter-clockwise from shut) at each lid angle, following on from shut; nan where
    the rod cannot reach."""
    H, A, C0, B0 = (np.asarray(v, float) for v in (H, A, C0, B0))
    b, c = np.linalg.norm(B0 - A), np.linalg.norm(C0 - B0)
    start = math.atan2(*(B0 - A)[::-1])
    out, prev = [], start
    for th in np.radians(lid_deg):
        v = rot(C0, H, th) - A
        D = np.linalg.norm(v)
        k = (b * b + D * D - c * c) / (2 * b * D)
        if abs(k) > 1.0 + 1e-9:
            out.append(math.nan)
            continue
        tau, eta = math.acos(max(-1.0, min(1.0, k))), math.atan2(v[1], v[0])
        cand = [eta + tau, eta - tau]
        cand = [prev + (x - prev + math.pi) % (2 * math.pi) - math.pi for x in cand]
        prev = min(cand, key=lambda x: abs(x - prev))
        out.append(prev - start)
    return np.array(out)


def transmission(H, A, C0, B0, lid_deg, turn):
    """The angle between the rod and the crank at B (90 is best; near 0 or 180 the rod cannot turn the crank)."""
    out = []
    for th, t in zip(np.radians(lid_deg), turn):
        C, B = rot(C0, H, th), rot(B0, A, t)
        a, b = C - B, np.asarray(A, float) - B
        out.append(math.degrees(math.acos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1))))
    return np.array(out)


def toggle_crank(H, A, C0, lid_open, swing, b, far):
    """The crank point B0 (at shut) on a crank of radius b at A, such that at full open B lies on the line through the
    hinge and the lid's pin (the toggle). `swing` is the crank's turn from shut to open (radians, signed). Returns
    (B0, the rod-length mismatch): the search drives the mismatch to zero."""
    H, A, C0 = (np.asarray(v, float) for v in (H, A, C0))
    C1 = rot(C0, H, math.radians(lid_open))
    d = (C1 - H) / np.linalg.norm(C1 - H)
    w = H - A                                        # |w + t d| = b
    bq, cq = 2 * (w @ d), w @ w - b * b
    disc = bq * bq - 4 * cq
    if disc < 0:
        return None, math.nan
    t = (-bq + (1 if far else -1) * math.sqrt(disc)) / 2
    B1 = H + t * d
    B0 = rot(B1, A, -swing)
    return B0, np.linalg.norm(C0 - B0) - np.linalg.norm(C1 - B1)


# -- a concept's motion ------------------------------------------------------------------------------------------------

def motion(c, drive):
    """Lid angle (deg) -> the arms' angle about level (deg), the floor's rise and sway, for box c (params.flat() or
    chest(), geared()) under `drive`: {"kind": "rods" | "stay" | "geared", "A": i, "C0":, "B0":} (geared: "K", "ratio" too)."""
    lid = np.linspace(0.0, c["lid_open"], STEPS)
    centre, A, ratio = bar_of(c, drive)
    turn = fourbar(centre, A, drive["C0"], drive["B0"], lid * ratio)
    arm = -c["half"] - np.degrees(turn)               # the arms point rearward: a clockwise crank raises them
    a = np.radians(arm)
    rise = c["arm"] * (np.sin(a) + math.sin(math.radians(c["half"])))
    sway = c["reach"] - c["arm"] * np.cos(a)          # negative: toward the rear
    return {"lid": lid, "arm": arm, "rise": rise, "sway": sway}


def lug_pins(c, arm_deg):
    """The coupling bar's two pins (rear, front) with the arms `arm_deg` above level. Each is on a lug that stands
    off its arm's pivot: MECH['lug'] is its length and its angle from the arm, turned toward the lid."""
    r, psi = P.MECH["lug"]
    a = math.radians(180.0 - arm_deg - psi)            # the arms point rearward: 180 - arm_deg in this view
    return [(y + r * math.cos(a), z + r * math.sin(a)) for y, z in c["pivots"]]


def level(c, bar=True):
    """How far the floor can tip, against the arms' angle. The front arm is on the driven shaft and carries the
    load. The rear arm only keeps the floor level, by two things that each hold the rear arm to the front arm's
    angle: the floor between the two pins (it has a hold of arm x sin(arm's angle), nothing when the arms are
    level) and the coupling bar between the two lugs (lug x sin(the lug's angle above level)). Each has slack; the
    rear arm can be off by the least of slack / hold, and the floor's front edge drops by that times arm x
    cos(angle) / (the pins' spacing) x (the edge's distance from the front pin), plus the front arm's own slack."""
    arm, (r, psi), (s_arm, s_peg) = c["arm"], P.MECH["lug"], P.MECH["slack"]
    pins = [p - c["plate_rear"] for p in c["pin_y"]]
    span, ahead = pins[1] - pins[0], c["plate_len"] - pins[1]
    a = np.radians(np.linspace(-c["half"], c["half"], 155))
    hold_floor = arm * np.abs(np.sin(a))
    hold_bar = r * np.abs(np.sin(math.pi - a - math.radians(psi))) if bar else np.zeros_like(a)
    with np.errstate(divide="ignore"):
        off = np.minimum(2 * s_arm / hold_floor, 2 * s_peg / hold_bar if bar else np.inf)
    off = np.minimum(off, 0.5)                          # radians: past this it is not slack, it has fallen
    drop = off * arm * np.cos(a) / span * ahead + s_arm
    return {"arm_deg": np.degrees(a), "hold_floor": hold_floor, "hold_bar": hold_bar, "drop": drop,
            "hold_min": float(np.maximum(hold_floor, hold_bar).min()), "drop_max": float(drop.max()),
            "drop_open": float(drop[-1])}


def lid_section(c):
    """The lid, shut, in the side section: its top, and for the chest its rear and front walls."""
    top = box(c["lid_y0"], c["rim"] + c["lid_depth"], c["depth"], c["rim"] + c["lid_depth"] + P.LID)
    if not c["lid_depth"]:
        return top
    return unary_union([top, box(0.0, c["rim"], P.WALL, c["rim"] + c["lid_depth"]),
                        box(c["depth"] - P.WALL, c["rim"], c["depth"], c["rim"] + c["lid_depth"])])


def rail_section(c):
    """The rail along the rear of the top and the cove under it (empty for a box with none)."""
    if not c["rail"]:
        return Polygon()
    r, z = c["rail"], c["rim"]
    k = P.RAIL_CHAMFER
    return Polygon([(P.WALL - 0.01, z), (r, z), (r, z - P.RAIL_T + k), (r - k, z - P.RAIL_T),
                    (P.WALL - 0.01, z - P.RAIL_T - (r - k - P.WALL))])


def body_section(c):
    return unary_union([box(0.0, 0.0, c["depth"], P.BASE), box(0.0, 0.0, P.WALL, c["rim"]),
                        box(c["depth"] - P.WALL, 0.0, c["depth"], c["rim"]), rail_section(c)])


def turtle_poly():
    """The turtle's side outline, grown from the file's size to the measured height (all over, until the other two
    sizes are measured)."""
    o = T.outlines()
    k = P.TURTLE["h"] / o["size_xyz"][2]
    return affinity.scale(Polygon(o["side"]["outer"], o["side"]["holes"]), k, k, origin=(0, 0))


def placed(poly, c, rise, sway):
    return affinity.translate(poly, c["turtle_y"] + sway, P.FEET_SHUT + rise)


def lid_at(c, deg):
    return affinity.rotate(lid_section(c), deg, origin=c["hinge"])


def clearances(c, m):
    """The least gap between the turtle and the swinging lid, and between the turtle and the box's walls."""
    tp, body = turtle_poly(), body_section(c)
    lid_gap, wall_gap = [], []
    for th, r, s in zip(m["lid"], m["rise"], m["sway"]):
        t = placed(tp, c, r, s)
        lid_gap.append(t.distance(lid_at(c, th)))
        wall_gap.append(t.distance(body))
    i = int(np.argmin(lid_gap))
    return {"lid_gap": float(min(lid_gap)), "lid_gap_at": float(m["lid"][i]), "wall_gap": float(min(wall_gap)),
            "lid_gap_curve": lid_gap}


def lid_com(c):
    """The lid's centre of mass from the hinge, shut (y forward, z up): guessed from its section."""
    h = c["hinge"]
    if c["lid_depth"]:
        return (c["depth"] / 2 - h[0], c["rim"] + 0.62 * c["lid_depth"] - h[1])
    return ((c["lid_y0"] + c["depth"]) / 2 - h[0], c["rim"] + P.LID / 2 - h[1])


def torques(c, m):
    """About the hinge, positive closing the lid (N m): the floor's weight through the drive, and the lid's own."""
    w = (P.TURTLE["mass"] + P.MASS["floor"]) * P.G
    th = np.radians(m["lid"])
    floor = w * np.gradient(m["rise"], th) / 1000.0
    cy, cz = lid_com(c)
    lid = c["lid_mass"] * P.G * (cy * np.cos(th) - cz * np.sin(th)) / 1000.0
    hand_r = P.HAND_R * (c["depth"] - c["hinge"][0]) / 1000.0
    total = floor + lid
    return {"floor": floor, "lid": lid, "hand_n": total / hand_r,
            "hand_max_n": float(np.max(total / hand_r)), "hold_nm": float(total[-1]),
            "catch_n": float(max(total[-1], 0.0) / hand_r)}


def tip(c):
    """With the lid open: how far in front of the box's rear edge the whole thing's centre of mass is (mm)."""
    cy, cz = lid_com(c)
    a = math.radians(c["lid_open"])
    lid_y = c["hinge"][0] + cy * math.cos(a) - cz * math.sin(a)
    parts = [(c["lid_mass"], lid_y), (P.MASS["body"], c["depth"] / 2),
             (P.MASS["floor"] + P.TURTLE["mass"], c["turtle_y"])]
    return sum(mm * y for mm, y in parts) / sum(mm for mm, _ in parts)


# -- the mirror --------------------------------------------------------------------------------------------------------

def mirror_at(c, deg):
    """The mirror's two ends in the side section with the lid at deg: what shows of it inside its frame."""
    z = c["rim"] + c["lid_depth"] + c["mirror_up"]
    mid, half = c["mirror_y"], P.MIRROR[1] / 2 - c["mirror_lap"]
    a, b = (mid - half, z), (mid + half, z)
    return rot(a, c["hinge"], math.radians(deg)), rot(b, c["hinge"], math.radians(deg))


def _back_points(poly, step=1.0):
    """Points along the turtle's outline that someone behind and above it could see: its back."""
    ring = poly.exterior
    pts = [ring.interpolate(d) for d in np.arange(0.0, ring.length, step)]
    d = u(math.radians(150.0)) * 400.0
    inner = poly.buffer(-0.3)
    return [p for p in pts if not LineString([(p.x + d[0] * 0.002, p.y + d[1] * 0.002),
                                              (p.x + d[0], p.y + d[1])]).intersects(inner)]


def sight(c, eye="seated", deg=None):
    """What an eye in front sees of the turtle's back in the mirror: the share of the back's outline, the lowest
    height seen (above the feet), and the rays for the drawing."""
    deg = c["lid_open"] if deg is None else deg
    dist, el = P.EYE[eye]
    t = placed(turtle_poly(), c, c["travel"], 0.0)
    mid = np.array([c["turtle_y"], c["rim"] + P.TURTLE["h"] / 2])
    E = mid + dist * u(math.radians(el))
    m0, m1 = mirror_at(c, deg)
    mdir = (m1 - m0) / np.linalg.norm(m1 - m0)
    nrm = np.array([-mdir[1], mdir[0]])
    blockers = unary_union([t.buffer(-0.3), body_section(c)])
    back = _back_points(t)
    seen, rays = [], []
    for p in back:
        q = np.array([p.x, p.y])
        img = q - 2 * ((q - m0) @ nrm) * nrm                       # its image behind the mirror
        den = (img - E) @ nrm
        if abs(den) < 1e-9:
            continue
        k = ((m0 - E) @ nrm) / den
        hit = E + k * (img - E)
        along = (hit - m0) @ mdir
        if not (0.0 <= along <= np.linalg.norm(m1 - m0)) or not (0.0 < k < 1.0):
            continue
        back_off = q + (hit - q) / np.linalg.norm(hit - q) * 0.6
        if LineString([E, hit]).intersects(blockers) or LineString([hit, back_off]).intersects(blockers):
            continue
        seen.append(q)
        rays.append((E.tolist(), hit.tolist(), q.tolist()))
    low = min((q[1] for q in seen), default=math.nan) - c["rim"]
    return {"share": len(seen) / max(len(back), 1), "lowest": float(low), "eye": E.tolist(),
            "mirror": [m0.tolist(), m1.tolist()], "rays": rays, "back": [(p.x, p.y) for p in back]}


# -- the three concepts ------------------------------------------------------------------------------------------------

def _root(f, lo, hi):
    flo = f(lo)
    assert np.isfinite(flo) and flo * f(hi) < 0, "no root in the bracket"
    for _ in range(60):
        md = (lo + hi) / 2
        lo, hi = (md, hi) if f(md) * flo > 0 else (lo, md)
    return (lo + hi) / 2


def rods_drive(c):
    """The rods' points from params.RODS: the crank's radius solved so the toggle is exact."""
    r = P.RODS
    H, A = np.array(c["hinge"]), c["pivots"][r["A"]]
    C0 = H + r["a"] * u(math.radians(r["alpha"]))
    swing = -math.radians(2 * c["half"])
    b = _root(lambda x: toggle_crank(H, A, C0, c["lid_open"], swing, x, r["far"])[1], r["b"] - 1.0, r["b"] + 1.0)
    B0 = toggle_crank(H, A, C0, c["lid_open"], swing, b, r["far"])[0]
    return dict(kind="rods", A=r["A"], C0=C0.tolist(), B0=B0.tolist(), crank=b)


def stay_drive(c):
    """The chest's stay from params.STAY: the lug's place along the lid solved so the arms end where they should."""
    s = P.STAY
    A = np.array(c["pivots"][s["A"]])
    B0 = A + s["b"] * u(math.radians(180.0 + c["half"]))
    swing = -math.radians(2 * c["half"])
    cy = _root(lambda y: fourbar(c["hinge"], A, (y, s["cz"]), B0, [0.0, c["lid_open"]])[-1] - swing,
               s["cy"] - 3.0, s["cy"] + 3.0)
    return dict(kind="stay", A=s["A"], C0=[cy, s["cz"]], B0=B0.tolist())


def gear_train(c):
    """The train in the side view: centres, pitch radii, teeth, each gear's tooth angle with the lid shut, and how far
    the crank wheel turns for the lid's whole swing."""
    g = P.GEARS
    m, teeth = g["module"], g["teeth"]
    radii = [m * n / 2 for n in teeth]
    cen = [np.array(c["hinge"], float)]
    for k, mu in enumerate(g["dirs"]):
        cen.append(cen[-1] + (radii[k] + radii[k + 1]) * u(math.radians(mu)))
    ratio = teeth[0] / teeth[-1] * (-1) ** (len(teeth) - 1)            # the crank wheel's turn per lid turn
    return {"centres": [x.tolist() for x in cen], "radii": radii, "teeth": teeth, "module": m, "ratio": ratio,
            "tooth_deg": G.phases(cen, teeth, g["dirs"][0]), "crank_turn": c["lid_open"] * ratio,
            "toggle_turn": (c["lid_open"] - g["over"]) * ratio,
            "quadrant_span": (g["dirs"][0] - c["lid_open"] - 7.0, g["dirs"][0] + 7.0)}


def geared_drive(c):
    """The chosen drive from params.GEARS: the crank wheel's pin, the rod, the crank on the arm's shaft (its radius
    solved so the rod lies on the wheel's centre line at full open: the toggle)."""
    g, tr = P.GEARS, gear_train(c)
    K, A = np.array(tr["centres"][-1]), c["pivots"][g["A"]]
    C0 = K + g["r"] * u(math.radians(g["alpha"]))
    swing = -math.radians(2 * c["half"])
    f = lambda x: toggle_crank(K, A, C0, tr["toggle_turn"], swing, x, g["far"])[1]
    b = _root(f, g["b"] - 0.4, g["b"] + 0.8)        # just under this the rod's line misses the crank's circle
    B0 = toggle_crank(K, A, C0, tr["toggle_turn"], swing, b, g["far"])[0]
    return dict(kind="geared", A=g["A"], K=K.tolist(), ratio=tr["ratio"], C0=C0.tolist(), B0=B0.tolist(), crank=b)


def concepts():
    flat, chest, geared = P.flat(), P.chest(), P.geared()
    return {"rods": (flat, rods_drive(flat)), "gears": (geared, geared_drive(geared)), "chest": (chest, stay_drive(chest))}


def bar_of(c, drive):
    """The four-bar inside a drive: (the driving centre, the shaft, the driver's turn per lid degree)."""
    return np.array(drive.get("K", c["hinge"]), float), c["pivots"][drive["A"]], drive.get("ratio", 1.0)


def study(name):
    c, drive = concepts()[name]
    m = motion(c, drive)
    out = {"box": c, "drive": drive, "motion": m, "clear": clearances(c, m), "torque": torques(c, m),
           "tip": tip(c), "sight": {e: sight(c, e) for e in P.EYE}}
    centre, A, ratio = bar_of(c, drive)
    turn = fourbar(centre, A, drive["C0"], drive["B0"], m["lid"] * ratio)
    out["transmission"] = transmission(centre, A, drive["C0"], drive["B0"], m["lid"] * ratio, turn)
    out["rod"] = float(np.linalg.norm(np.subtract(drive["C0"], drive["B0"])))
    return out


def summary(s):
    c, m, t = s["box"], s["motion"], s["torque"]
    return {
        "outside_mm": [round(c["width"], 1), round(c["depth"], 1), round(c["height"], 1)],
        "travel_mm": round(float(m["rise"][-1]), 1), "sway_mm": round(float(-m["sway"].min()), 1),
        "settle_mm": round(float(m["rise"].max() - m["rise"][-1]), 2),
        "arm_end_deg": round(float(m["arm"][-1]), 1), "lid_open_deg": c["lid_open"],
        "lid_gap_mm": round(s["clear"]["lid_gap"], 1), "lid_gap_at_deg": round(s["clear"]["lid_gap_at"]),
        "wall_gap_mm": round(s["clear"]["wall_gap"], 1),
        "hand_max_n": round(t["hand_max_n"], 2), "hold_nm": round(t["hold_nm"], 3), "catch_n": round(t["catch_n"], 2),
        "rise_at_half_lid_mm": round(float(np.interp(c["lid_open"] / 2, m["lid"], m["rise"])), 1),
        "tip_mm": round(s["tip"], 1),
        "seen_seated": round(s["sight"]["seated"]["share"], 2), "seen_standing": round(s["sight"]["standing"]["share"], 2),
        "transmission_min_deg": round(float(np.nanmin(s["transmission"][:-12])), 1),
        "rod_mm": round(s["rod"], 1),
        "level_drop_mm": round(level(c, bar=c["kind"] == "geared")["drop_max"], 1),
    }


# -- the search that chose the rods' and the stay's points ---------------------------------------------------------------

def synth_rods(c=None, top=8):
    """Every (lid pin, crank) pair that makes a toggle at full open, scored by the hand's force and the rod's angle."""
    c = c or P.flat()
    H, swing = np.array(c["hinge"]), -math.radians(2 * c["half"])
    lid = np.linspace(0.0, c["lid_open"], 99)
    found = []
    for ai, A in enumerate(c["pivots"]):
        for a in np.arange(12.0, 34.1, 2.0):
            for alpha in np.radians(np.arange(-60.0, 61.0, 4.0)):
                C0 = H + a * u(alpha)
                if C0[0] < 2.0 or not (c["rim"] - 26.0 <= C0[1] <= c["rim"] + P.LID - 3.0):
                    continue                              # the pin sits on the lid's cheek, beside the box's top
                for far in (False, True):
                    bs = np.arange(10.0, 44.1, 0.5)
                    g = [toggle_crank(H, A, C0, c["lid_open"], swing, b, far)[1] for b in bs]
                    for i in range(len(bs) - 1):
                        if not (np.isfinite(g[i]) and np.isfinite(g[i + 1])) or g[i] * g[i + 1] > 0:
                            continue
                        lo, hi = bs[i], bs[i + 1]
                        for _ in range(40):
                            md = (lo + hi) / 2
                            gm = toggle_crank(H, A, C0, c["lid_open"], swing, md, far)[1]
                            lo, hi = (md, hi) if gm * g[i] > 0 else (lo, md)
                        b = (lo + hi) / 2
                        B0 = toggle_crank(H, A, C0, c["lid_open"], swing, b, far)[0]
                        turn = fourbar(H, A, C0, B0, lid)
                        if np.isnan(turn).any() or abs(turn[-1] - swing) > 0.02 or (np.diff(turn) > 1e-4).any():
                            continue
                        path = np.array([rot(B0, A, t) for t in turn])
                        if path[:, 1].max() > c["rim"] - 6 or path[:, 1].min() < 8 or path[:, 0].min() < 6 \
                                or path[:, 0].max() > c["depth"] - 6:
                            continue
                        tr = transmission(H, A, C0, B0, lid, turn)
                        drive = dict(kind="rods", A=ai, C0=C0.tolist(), B0=B0.tolist())
                        m = motion(c, drive)
                        tq = torques(c, m)
                        found.append((tq["hand_max_n"], dict(A=ai, a=a, alpha=round(math.degrees(alpha)), b=round(b, 2),
                                                             far=far, rod=round(float(np.linalg.norm(C0 - B0)), 1),
                                                             tr_min=round(float(tr[:-8].min()), 1),
                                                             tr_max=round(float(tr[:-8].max()), 1),
                                                             hand=round(tq["hand_max_n"], 2),
                                                             C0=np.round(C0, 2).tolist(), B0=np.round(B0, 2).tolist())))
    found.sort(key=lambda f: f[0])
    return [f[1] for f in found[:top]], len(found)


def synth_stay(c=None, top=8):
    """The chest's stay: a lug point in the lid and a point on the rear arm, the arms ending level with the rim's
    travel; scored by the least closing torque at full open and a fair rod angle."""
    c = c or P.chest()
    H, A = np.array(c["hinge"]), np.array(c["pivots"][0])
    swing = -math.radians(2 * c["half"])
    lid = np.linspace(0.0, c["lid_open"], 99)
    found = []
    arm_dir = u(math.radians(180.0 + c["half"]))            # the arm at shut: rearward and down
    for b in np.arange(12.0, c["arm"] + 0.1, 3.0):
        B0 = A + b * arm_dir
        for cz in np.arange(c["rim"] + 4.0, c["rim"] + c["lid_depth"] - 2.0, 4.0):
            ys = np.arange(8.0, c["depth"] - 8.0, 1.0)
            g = []
            for cy in ys:
                t = fourbar(H, A, (cy, cz), B0, [0.0, c["lid_open"]])
                g.append(t[-1] - swing)
            for i in range(len(ys) - 1):
                if not (np.isfinite(g[i]) and np.isfinite(g[i + 1])) or g[i] * g[i + 1] > 0:
                    continue
                lo, hi = ys[i], ys[i + 1]
                for _ in range(30):
                    md = (lo + hi) / 2
                    gm = fourbar(H, A, (md, cz), B0, [0.0, c["lid_open"]])[-1] - swing
                    lo, hi = (md, hi) if gm * g[i] > 0 else (lo, md)
                C0 = np.array([(lo + hi) / 2, cz])
                turn = fourbar(H, A, C0, B0, lid)
                if np.isnan(turn).any() or abs(turn[-1] - swing) > 0.02 or (np.diff(turn) > 1e-4).any():
                    continue
                tr = transmission(H, A, C0, B0, lid, turn)
                if tr.min() < 25 or tr.max() > 160:
                    continue
                drive = dict(kind="stay", A=0, C0=C0.tolist(), B0=B0.tolist())
                m = motion(c, drive)
                tq = torques(c, m)
                found.append((tq["hold_nm"], dict(b=b, rod=round(float(np.linalg.norm(C0 - B0)), 1),
                                                  tr_min=round(float(tr.min()), 1), tr_max=round(float(tr.max()), 1),
                                                  hand=round(tq["hand_max_n"], 2), hold=round(tq["hold_nm"], 3),
                                                  C0=np.round(C0, 2).tolist(), B0=np.round(B0, 2).tolist())))
    found.sort(key=lambda f: f[0])
    return [f[1] for f in found[:top]], len(found)


def _plain(o):
    if isinstance(o, dict):
        return {k: _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    if isinstance(o, np.ndarray):
        return np.round(o, 3).tolist()
    if isinstance(o, (np.floating, np.integer)):
        return float(o)
    return o


def report():
    out = {}
    for name in concepts():
        out[name] = summary(study(name))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(_plain(out), indent=1))
    keys = list(next(iter(out.values())))
    print(f"{'':24}" + "".join(f"{n:>18}" for n in out))
    for k in keys:
        print(f"{k:24}" + "".join(f"{str(out[n][k]):>18}" for n in out))
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "synth":
        for f in (synth_rods, synth_stay):
            best, n = f()
            print(f.__name__, n, "found")
            for b in best:
                print("  ", b)
    else:
        report()
