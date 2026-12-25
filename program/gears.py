"""Spur gears for the box's train: involute outlines and how the teeth of a train sit against each other.

Module 1.5, pressure angle 20 degrees, no gear under 16 teeth (so none is undercut to speak of), each tooth thinned
by THIN so a printed pair runs free. Pure numpy: used by the pictures and by the printable parts alike.
"""

import math

import numpy as np

PA = math.radians(20.0)
THIN = 0.12            # mm off each tooth's thickness at the pitch circle
ADD, DED = 1.0, 1.25   # addendum and dedendum, in modules


def radii(n, m):
    r = m * n / 2
    return {"pitch": r, "base": r * math.cos(PA), "tip": r + ADD * m, "root": r - DED * m}


def _inv(a):
    return math.tan(a) - a


def tooth_half_angle(n, m, rho):
    """Half the angle a tooth subtends at radius rho (radians)."""
    R = radii(n, m)
    rho = max(rho, R["base"])
    at_pitch = math.pi / (2 * n) - THIN / (2 * R["pitch"])
    return at_pitch + _inv(PA) - _inv(math.acos(R["base"] / rho))


def outline(n, m, tooth_deg=0.0, span=None, steps=7):
    """The gear's outline as (x, y) points, counter-clockwise, about its own centre, with a tooth centred on
    tooth_deg. span = (from_deg, to_deg), counter-clockwise: only the teeth whose centres lie in it (a sector's toothed
    edge: the caller closes the shape). Returns an (N, 2) array."""
    R = radii(n, m)
    pitch = 2 * math.pi / n
    t0 = math.radians(tooth_deg)
    if span is None:
        ks = range(n)
    else:
        a0, a1 = math.radians(span[0]), math.radians(span[1])
        k0 = math.ceil((a0 - t0) / pitch - 1e-9)
        k1 = math.floor((a1 - t0) / pitch + 1e-9)
        ks = range(k0, k1 + 1)
    rhos = np.linspace(max(R["base"], R["root"]), R["tip"], steps)
    pts = []
    for k in ks:
        c = t0 + k * pitch
        half_root = tooth_half_angle(n, m, R["base"])
        pts.append((R["root"], c - half_root))                       # up the right flank (radial below the base circle)
        for rho in rhos:
            pts.append((rho, c - tooth_half_angle(n, m, rho)))
        for rho in rhos[::-1]:                                       # over the tip, down the left flank
            pts.append((rho, c + tooth_half_angle(n, m, rho)))
        pts.append((R["root"], c + half_root))
    p = np.array(pts)
    return np.stack([p[:, 0] * np.cos(p[:, 1]), p[:, 0] * np.sin(p[:, 1])], axis=1)


def phases(centres, teeth, first_tooth_deg):
    """For a train of gears in mesh, each with the next: the angle (deg) of one tooth's centre on each gear, given the
    first gear's. A tooth of one gear at the line of centres faces a gap of the next."""
    out = [first_tooth_deg]
    for i in range(len(teeth) - 1):
        d = np.subtract(centres[i + 1], centres[i])
        mu = math.degrees(math.atan2(d[1], d[0]))
        pa, pb = 360.0 / teeth[i], 360.0 / teeth[i + 1]
        ea = (out[i] - mu) % pa                                      # a tooth of gear i at mu + ea
        out.append(mu + 180.0 - ea * teeth[i] / teeth[i + 1] + pb / 2)
    return out


def turns(teeth, first_turn_deg):
    """How far each gear of the train has turned when the first has turned first_turn_deg."""
    out = [first_turn_deg]
    for i in range(len(teeth) - 1):
        out.append(-out[-1] * teeth[i] / teeth[i + 1])
    return out


def mesh_gap(centres, teeth, m, tooth_deg, i, samples=40):
    """The least distance between gear i's outline and gear i+1's (both placed and phased): negative never, since
    it is a distance; 0 means the outlines touch or cross."""
    from shapely.geometry import Polygon
    a = Polygon(outline(teeth[i], m, tooth_deg[i]) + np.asarray(centres[i]))
    b = Polygon(outline(teeth[i + 1], m, tooth_deg[i + 1]) + np.asarray(centres[i + 1]))
    return 0.0 if a.intersects(b) else a.distance(b)


def shape(n, m, tooth_deg=0.0, spokes=0, span=None, hub=7.0, boss=None, spoke_w=5.0, rim=3.2):
    """A gear as a shapely polygon about its own centre, a tooth centred on tooth_deg. spokes > 0 cuts that many
    windows between the hub and the rim (the first spoke lies along tooth_deg, or along the boss); boss = (radius,
    angle_deg, boss radius) keeps a round pad there, for the crank wheel's pin; span makes a sector with a hub."""
    from shapely.geometry import Point, Polygon
    R = radii(n, m)
    pts = outline(n, m, tooth_deg, span)
    if span is not None:
        g = Polygon(np.vstack([pts, [[0.0, 0.0]]])).buffer(0)
        return g.union(Point(0, 0).buffer(hub, 24))
    g = Polygon(pts)
    if not spokes:
        return g
    r_in, r_out = hub, R["root"] - rim
    base = math.radians(boss[1] if boss else tooth_deg)
    for k in range(spokes):
        a0, a1 = base + 2 * math.pi * k / spokes, base + 2 * math.pi * (k + 1) / spokes
        ring = []
        for rad, order in ((r_out, 1), (r_in, -1)):
            off = math.asin(min(spoke_w / 2 / rad, 0.99))
            angs = np.linspace(a0 + off, a1 - off, 16)[::order]
            ring += [(rad * math.cos(a), rad * math.sin(a)) for a in angs]
        win = Polygon(ring).buffer(-1.2).buffer(1.2, 8)
        if boss:
            bx, by = boss[0] * math.cos(math.radians(boss[1])), boss[0] * math.sin(math.radians(boss[1]))
            win = win.difference(Point(bx, by).buffer(boss[2], 20))
        g = g.difference(win)
    return g
