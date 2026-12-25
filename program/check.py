"""Hard checks on the concepts (the sums only: nothing here is printed or tried).

    .venv/bin/python check.py
"""

import math
import pathlib
import re
import sys

import numpy as np
import shapely
import shapely.geometry

import box

import gears as G
import linkage as L
import params as P
import turtle as T

HERE = pathlib.Path(__file__).parent
BED = (330.0, 320.0, 325.0)          # the H3C
fails = []


def check(ok, text):
    print(("  ok    " if ok else "  FAIL  ") + text)
    if not ok:
        fails.append(text)


def main():
    o = T.outlines()
    t = P.TURTLE
    check(all(abs(a - b) < 0.2 for a, b in zip(o["size_xyz"], t["file_size"])),
          f"the turtle's size in the file is as params has it: {o['size_xyz']}")
    k = t["h"] / t["file_size"][2]
    check(abs(t["w"] - k * t["file_size"][0]) < 0.2 and abs(t["d"] - k * t["file_size"][1]) < 0.2,
          f"its width and length are the file's grown as its measured height ({t['h']} mm, {100 * (k - 1):.1f} % over): "
          f"{t['w']} x {t['d']} (to check)")
    check((P.PLATE_W - t["w"]) / 2 >= 3.0, f"the turtle has {(P.PLATE_W - t['w']) / 2:.1f} mm of floor each side (3 or more)")
    for name in L.concepts():
        s = L.study(name)
        c, m, q = s["box"], s["motion"], L.summary(s)
        print(name)
        want = t["h"] + P.HEAD_ROOM - c["lid_depth"]
        top = float(m["rise"].max())
        check(abs(top - want) < 0.1, f"the floor rises {top:.1f} mm at its highest: the feet reach the rim ({want:.0f})")
        i_top = int(np.argmax(m["rise"]))
        check(not np.isnan(m["arm"]).any() and (np.diff(m["rise"][:i_top + 1]) > -1e-6).all() and q["settle_mm"] <= 0.6,
              f"the floor only rises as the lid opens, and settles {q['settle_mm']} mm at the end (0.6 or less)")
        check(q["lid_gap_mm"] >= P.HEAD_ROOM - 0.05, f"the turtle clears the lid by {q['lid_gap_mm']} mm at the least "
              f"(at {q['lid_gap_at_deg']} deg; {P.HEAD_ROOM:.0f} or more)")
        check(q["wall_gap_mm"] >= 3.0, f"the turtle clears the walls by {q['wall_gap_mm']} mm in the side view (3 or more)")
        check(q["hand_max_n"] <= 3.0, f"the hand's force at the lid's edge is {q['hand_max_n']} N at most (3 or less)")
        check(q["tip_mm"] >= 10.0, f"lid open, the centre of mass is {q['tip_mm']} mm in front of the rear edge (10 or more)")
        check(q["seen_seated"] >= 0.5, f"a seated eye sees {q['seen_seated'] * 100:.0f} % of the back's outline in the mirror (50 or more)")
        check(max(c["width"], c["depth"], c["height"]) < min(BED), f"the box fits the bed: {q['outside_mm']}")
        check(q["hold_nm"] <= 0.0, f"lid open, hands off, the torque on it is {q['hold_nm']} N m (0 or less: it stays open)")
        check(q["transmission_min_deg"] >= 30.0, f"the rod never lies closer than {q['transmission_min_deg']} deg to its crank (30 or more)")
        d = s["drive"]
        centre, A, ratio = L.bar_of(c, d)
        if name in ("rods", "gears"):                               # the toggle: where it is, and that it is exact
            at = c["lid_open"] - (P.GEARS["over"] if name == "gears" else 0.0)
            C1 = L.rot(d["C0"], centre, math.radians(at * ratio))
            B1 = L.rot(d["B0"], A, -math.radians(2 * c["half"]))
            v, w = B1 - C1, centre - C1
            off = abs(v[0] * w[1] - v[1] * w[0]) / np.linalg.norm(v)
            check(off < 0.05, f"with the lid at {at:.0f} deg the rod's line passes {off:.3f} mm from its driver's centre (the toggle)")
            check(abs(np.linalg.norm(B1 - C1) - s["rod"]) < 0.01, "the rod's length is the same shut and at the toggle")
        if name == "rods":
            lid_top = c["rim"] + P.LID
            check(c["rim"] + 4.0 <= d["C0"][1] <= lid_top - 4.0 and d["C0"][0] >= 4.0,
                  f"the lid's pin ({d['C0'][0]:.1f}, {d['C0'][1]:.1f}) sits inside the lid's edge")
        if name == "gears":
            g = L.gear_train(c)
            mod, teeth, cen = g["module"], g["teeth"], g["centres"]
            check(min(teeth) >= 16, f"no gear has fewer than 16 teeth: {teeth}")
            for lid in (0.0, c["lid_open"] / 3, c["lid_open"]):     # each pair meshes without its outlines crossing
                td = [a + b for a, b in zip(g["tooth_deg"], G.turns(teeth, lid))]
                gaps = [G.mesh_gap(cen, teeth, mod, td, i) for i in range(len(teeth) - 1)]
                check(min(gaps) > 0.0 and max(gaps) < 0.35, f"lid at {lid:.0f} deg: the four meshes clear by "
                      f"{', '.join(f'{x:.2f}' for x in gaps)} mm (touching none, loose none)")
            R = [G.radii(n, mod)["tip"] for n in teeth]
            for i in range(len(teeth)):
                for k in range(i + 2, len(teeth)):
                    gap = np.linalg.norm(np.subtract(cen[i], cen[k])) - R[i] - R[k]
                    check(gap >= 1.5, f"{P.GEARS['names'][i]} and {P.GEARS['names'][k]} pass {gap:.1f} mm apart (1.5 or more)")
            span = g["quadrant_span"]
            back = min(cen[0][0] + R[0] * math.cos(math.radians(a)) for a in np.arange(span[0], span[1] + 0.1, 1.0))
            check(back >= 0.0, f"lid shut, the quadrant's teeth come no nearer the rear face than {back:.1f} mm inside it")
            for k in range(1, len(teeth)):
                lo, hi = cen[k][1] - R[k], cen[k][1] + R[k]
                check(lo >= 4.0 and cen[k][0] + R[k] <= c["depth"] - 3.0, f"{P.GEARS['names'][k]} is on the side: "
                      f"{lo:.1f} mm off the table, its top {c['rim'] - hi:+.1f} mm from the rim")
            shaft = np.array(A)
            for k in range(1, len(teeth) - 1):
                gap = np.linalg.norm(shaft - cen[k]) - R[k]
                check(gap >= 5.0, f"the arm's shaft is {gap:.1f} mm clear of {P.GEARS['names'][k]}'s teeth (5 or more)")
            check(P.GEARS["r"] + 5.0 <= G.radii(teeth[-1], mod)["root"] + 1.0, "the crank pin's pad is within the crank wheel")
            slot = c["plate_rear"] - c["rail"]
            check(0.5 <= slot <= 4.0, f"floor up, the slot behind it is {slot:.1f} mm (the rail covers the rest)")
    views = HERE / "export" / "views"
    for stem in [f"{k}_{n}" for n in L.concepts() for k in ("section", "render")] + ["mirror", "carving", "box"]:
        check((views / f"{stem}.png").exists(), f"export/views/{stem}.png is drawn")
    sheet = HERE / "export" / "sheet"
    for stem in ("BUILD_SHEET",):
        named = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", (sheet / f"{stem}.md").read_text())
        check(not (sheet / "BOX_SHEET.md").exists(), "there is one build sheet")
        text = (sheet / f"{stem}.md").read_text()
        part = lambda a, b: text[text.index(f"### {a}. "):text.index(f"### {b}. ")]
        check("crank_wheel_L" in part("A", "B") and "Gear pin from inside" not in part("C", "D"),
              "the sheet puts the crank wheel on in part A, before the lift: its pin cannot go in after (box.ways_in)")
        lost = [n for n in named if not (sheet / n).exists()]
        check(named and not lost, f"{stem}.md finds its {len(named)} pictures" + (f" (not {', '.join(lost)})" if lost else ""))
        blank = re.findall(r"\{[A-Za-z_][^}\n]*\}", (sheet / f"{stem}.md").read_text())
        check(not blank, f"{stem}.md has no unfilled value" + (f" ({', '.join(blank[:3])})" if blank else ""))
        loose = re.findall(r'<img[^>]*src="(?!data:)([^"]*)"', (sheet / f"{stem}.html").read_text())
        check(not loose, f"every picture is inside {stem}.html" + (f" (not {', '.join(loose)})" if loose else ""))
    # the lid: what is cut into it from below and from above must leave it whole
    W, M = P.SHELL, P.MECH
    top_left = P.LID - W["frame_deep"] - W["mirror_deep"]
    check(top_left - W["groove"][1] >= 2.5, f"over the mirror the lid's top is {top_left:.1f} mm, "
          f"{top_left - W['groove'][1]:.1f} under the border line (2.5 or more)")
    layers = lambda v: abs(v / W["layer"] - round(v / W["layer"])) < 1e-6
    levels = {"the pocket's ceiling": top_left, "the flower's step": top_left - W["flange"][1], "the frame's step": P.LID - W["frame_deep"],
              "the border line": W["groove"][1], "the screw holes' ends": P.LID - W["frame_deep"] - W["pilot_deep"], "its underside": P.LID}
    off = [k for k, v in levels.items() if not layers(v)]
    check(not off, "the lid prints top down: each of its level faces is a whole number of layers above the plate"
          + (f" (not {', '.join(off)})" if off else ""))
    flower = {"its flange": W["flange"][1], "its whole height": W["top"] + W["flower_up"]}
    off = [k for k, v in flower.items() if not layers(v)]
    check(not off, f"the flower prints flange down, {W['top'] + W['flower_up']:.1f} mm tall, its levels whole layers too"
          + (f" (not {', '.join(off)})" if off else ""))
    step = box.plug_shape(W["flange"][0] + W["flange_play"]).bounds
    px, py = box.POCKET
    inside = min(step[0] + px, px - step[2], step[1] - (box.MIR_Y - py), box.MIR_Y + py - step[3])
    check(inside >= 1.0, f"the flower's step lies in the pocket's ceiling, {inside:.1f} mm inside the pocket's edge at "
          f"the nearest (1.0 or more): the mirror covers it")
    from shapely.geometry import Point
    screw = min(box.plug_shape(W["flange"][0] + W["flange_play"]).distance(Point(x, y)) for x, y in box.FRAME_SCREWS) - M["pilot"] / 2
    check(screw >= 3.0, f"the flower's step is {screw:.1f} mm from the nearest of the frame's screw holes (3 or more)")
    held = W["flange"][0] - W["flange_play"] - max(W["flower_fits"])
    check(held >= 0.8, f"the flower's flange laps the step's edge by {held:.1f} mm at least, wherever it lies (0.8 or more): "
          f"it cannot come out through the lid's top")
    behind = box.MIRROR_BACK - box.CEILING
    check(-0.3 <= behind <= 0.0, f"behind the flower's flange the glass is {-behind:.2f} mm away, {W['mirror_deep'] - P.mirror_seat():.2f} at most: "
          f"pressed, the flower still stands {W['flower_up'] - (W['mirror_deep'] - P.mirror_seat()):.2f} mm off the lid")
    tip = P.LID - W["frame_deep"] - W["pilot_deep"]
    reach = P.MECH["frame_screw"] - W["boss"][1] - W["frame"][0]
    check(tip >= 1.2 and W["pilot_deep"] >= reach + P.MECH["screw_spare"] and reach >= 3.0 - 1e-6,
          f"the frame's M3 x {P.MECH['frame_screw']:.0f} go {reach:.1f} mm into the lid (3 or more), in holes {W['pilot_deep']} deep "
          f"that stop {tip:.1f} mm under its top: {W['pilot_deep'] - reach:.1f} mm to spare ({P.MECH['screw_spare']} or more)")
    lap_least = W["lap"] - W["mirror_play"]
    check(lap_least >= 1.5, f"the frame holds the mirror by {lap_least:.1f} mm at least, wherever it lies in its pocket (1.5 or more)")
    # the glass as Mike measured it: the frame's edge lies on its bevel, and the pocket is as deep as the glass there
    on_bevel = P.MIRROR_BEVEL - (W["lap"] + W["mirror_play"])
    check(on_bevel >= 1.0, f"the frame's edge lies on the mirror's bevel, {on_bevel:.1f} mm of it showing at least (1.0 or more)")
    room = W["mirror_deep"] - P.mirror_seat(W["mirror_play"])
    check(0.1 <= room <= 0.45, f"the pocket is {W['mirror_deep']} mm deep: the glass has {room:.2f} mm to spare under "
          f"the frame at its thickest there, {W['mirror_deep'] - P.mirror_seat():.2f} in the middle (0.1 to 0.45)")
    proud = P.MIRROR_T - P.mirror_seat(-W["mirror_play"])
    check(proud <= W["frame"][0] - 0.5, f"the glass's face stands {proud:.2f} mm down inside the frame's opening, "
          f"{W['frame'][0] - proud:.2f} short of the frame's own face (0.5 or more)")
    import json
    sl = json.loads((HERE / "export" / "print" / "slices.json").read_text())
    lid_kg = (sl["box_lid"]["grams"] + sl["box_frame"]["grams"] + 2 + 4) / 1000 + P.mirror_mass()
    check(abs(P.MASS["lid_geared"] - lid_kg) < 0.005,
          f"the lid's mass in the sums, {P.MASS['lid_geared'] * 1000:.0f} g, is the sliced lid and frame, the flower, four "
          f"screws and the glass ({P.mirror_mass() * 1000:.0f} g): {lid_kg * 1000:.0f} g")
    c = P.geared()
    check(W["frame_ends"][0] >= c["rail"] + 2.0 and W["frame_ends"][1] <= c["depth"] - P.WALL - 0.5,
          f"the frame lies between the rail and the front wall ({W['frame_ends'][0] - c['rail']:.1f} and "
          f"{c['depth'] - P.WALL - W['frame_ends'][1]:.1f} mm clear)")
    r = W["boss"][0] / 2
    check(W["frame_screws"][1] - r >= c["rail"] + 2.0 and W["frame_screws"][2] + r <= c["depth"] - P.WALL - 1.0
          and W["frame_screws"][0] + r <= P.PLATE_W / 2 + P.SIDE_GAP - 1.0,
          "the frame's bosses hang inside the box, clear of the rail and the walls")
    check(W["text"][0][0] + W["text"][0][1] / 2 < W["lines"][1] - 4 and W["text"][2][0] - W["text"][2][1] / 2 > W["lines"][0] + 4,
          "the inscription sits between the front's two carved lines")
    check(W["lines"][1] + W["groove"][1] < c["rim"] - W["thumb"][1], "the thumb notch is above the upper line")
    M = P.MECH
    skin = P.PLATE + P.TABLE - (box.TABLE_TIP + 0.3)
    check(skin >= 0.6 and box.TABLE_PILOT - 0.3 - box.STEM <= P.TABLE - 0.6,
          f"the turntable's M3 x {M['table_use']:.0f} has {M['table_use'] - M['cap'][1]:.1f} mm of thread in the turntable and "
          f"its hole stops {skin:.1f} mm under the turntable's top (0.6 or more)")
    check(M["pad"] - box.HEAD_UNDER >= 0.4, f"its head hangs {box.HEAD_UNDER:.1f} mm under the floor, {M['pad'] - box.HEAD_UNDER:.1f} mm "
          f"clear of the box's bottom with the floor on its {M['pad']} mm pads (0.4 or more)")
    check(P.PLATE - M["table_sink"] >= 3.0 and M["table_bore"] - M["table_stem"] >= 0.2,
          f"the stem turns in {P.PLATE - M['table_sink']:.1f} mm of floor, {M['table_bore'] - M['table_stem']:.1f} mm slack, "
          f"and the turntable lifts {M['table_play']} mm")
    # the coupling bar: what keeps the floor level
    free, held = L.level(c, bar=False), L.level(c)
    check(free["hold_min"] < 1.0, "the two arms alone do not hold the floor level at half height (as the trial showed): "
          f"their hold falls to {free['hold_min']:.0f} mm there")
    check(held["hold_min"] >= 20.0 and held["drop_max"] <= 1.5,
          f"with the coupling bar the hold is never under {held['hold_min']:.0f} mm (20 or more), and the floor's front edge "
          f"drops {held['drop_max']:.1f} mm at most, {held['drop_open']:.1f} mm with the lid open (1.5 or less; the slack is a guess)")
    r, psi = M["lug"]
    lugs = [L.lug_pins(c, a) for a in np.linspace(-c["half"], c["half"], 41)]
    front = max(p[1][0] for p in lugs) + M["lug_boss"] / 2
    high = max(p[1][1] for p in lugs) + M["lug_boss"] / 2
    check(front <= c["front_in"] - 2.5 and high <= c["rim"] - 2.5,
          f"the lugs stay inside the box: {c['front_in'] - front:.1f} mm from the box's front wall, "
          f"{c['rim'] - high:.1f} mm under the rim (2.5 or more each)")
    past = r * math.sin(math.radians(psi)) - box.SPAN * math.sin(math.radians(c["half"])) - M["arm_w"] / 2 - M["pin_d"] / 2
    check(past >= 1.5, f"the front arm passes the bar's rear peg with {past:.1f} mm to spare (1.5 or more)")
    slide = M["arm_gap"][2] + M["arm_gap"][1]                         # the bar out to the wall, the arm in to the next layer
    keep = min(box.PEG_REAR - M["half"][1], box.PEG_FRONT - M["arm_gap"][1]) - slide
    check(keep >= 2.0, f"the bar's pegs cannot leave the lugs: {keep:.1f} mm of peg is still in its hole with the bar against "
          "the wall and the arm as far from it as it goes (2 or more)")
    check(M["wall_play"] <= 0.25 and abs(box.XI - box.XA - box.HUB - M["wall_play"]) < 1e-6
          and abs(M["arm_gap"][2] - M["arm_boss"] - M["wall_play"]) < 1e-6,
          f"each arm has {M['wall_play']} mm of room toward the wall at its pivot (the rear arm's ring, the front arm's hub): "
          f"neither slides out of its layer into the other's ({M['arm_gap'][1]} mm apart)")
    under, room = M["head_under"], M["sink_room"]
    check(under >= M["arm_gap"][1] and under - M["wall_play"] >= 0.5,
          f"a pivot pin's and a shaft's head lie {under} mm under their arms' faces: {under - M['wall_play']:.1f} mm under still "
          f"with the arm against the wall, and the next layer is {M['arm_gap'][1]} mm off (0.5 or more under)")
    check(room >= 0.2 and P.ARM_T + M["arm_boss"] - box.SINK >= 2.0 and M["hub_d"] / 2 - M["cone"][0] / 2 - room >= 1.0,
          f"the heads' seats are {room} mm larger all round and {box.SINK:.2f} mm deep: {P.ARM_T + M['arm_boss'] - box.SINK:.2f} mm "
          f"of the rear arm is left on its pin (2 or more), {M['hub_d'] / 2 - M['cone'][0] / 2 - room:.2f} mm of rim round the seat")
    counts = {}
    for where, length, passes, deep, n in box.SCREW_FITS:
        reach = length - passes
        check(reach >= 4.0 - 1e-6 and (deep is None or deep - reach >= M["screw_spare"] - 1e-6),
              f"M3 x {length:.0f}, {where}: {reach:.1f} mm into " + ("a hole right through" if deep is None else
              f"a hole {deep:.1f} mm deep, {deep - reach:.1f} mm short of its end ({M['screw_spare']} or more)") + ", 4 or more of thread")
        counts[f"M3 x {length:.0f}"] = counts.get(f"M3 x {length:.0f}", 0) + n
    check(counts == {k: v[0] for k, v in P.SCREWS.items()}, f"the sheet's screws are the drawing's: {counts}")
    check(max(M["eye_strip"]) - min(M["eye_strip"]) <= 0.21 and M["eye"] in M["eye_strip"],
          f"the arms' eyes are {M['eye']} mm, and the strip has {', '.join(str(v) for v in M['eye_strip'])} to try on the floor's pins")
    check(M["rod_eye"] in M["eye_strip"] and M["rod_eye"] >= M["hole"] + 0.2 - 1e-9,
          f"a rod's holes are {M['rod_eye']} mm, an eye Mike tried on the strip, and looser than a pushed pin's {M['hole']}")
    # the floor's pins as they lie: a rear pin's tip, layer by layer from the plate up to its middle
    import printable
    tri = printable.read_stl(HERE / "export" / "stl" / "floor.stl")
    r, x0 = M["pin_d"] / 2, float(tri[:, :, 0].min())
    clear = P.ARM_T / 2 + M["lock"][0] / 2                              # from the pin's end to past its assembly pin's hole
    tip = shapely.geometry.box(x0 + clear + 0.2, -1e3, x0 + clear + 0.8, 1e3)   # and short of the pad: 1.0 past the hole
    half, out = [], 0.0
    for k in range(int(round(r / 0.2))):
        pin = max(shapely.get_parts(printable.section(tri, 0.2 * k + 0.1).intersection(tip)), key=lambda g: g.bounds[1])
        half.append((pin.bounds[3] - pin.bounds[1]) / 2)
        out = max(out, math.hypot(half[-1], r - 0.2 * k) - r)          # the layer's corner on the plate's side
    step = max(b - a for a, b in zip(half, half[1:]))
    check(out <= 0.05 and step <= 0.2 + 1e-6 and half[0] >= 0.39,
          f"the floor's pins, lying: {2 * half[0]:.1f} mm wide on the plate, each layer {step:.2f} mm at most past the one below "
          f"(45 degrees), and none more than {out:.2f} mm outside the pin's {M['pin_d']:.0f} mm circle (0.05)")
    tb = box.turtle_base()
    check(tb["reach"] + 3.0 <= M["table_d"] / 2,
          f"the turtle's base ({tb['across']:.0f} mm across, {tb['along']:.0f} nose to tail) lies on the turntable, "
          f"{M['table_d'] / 2 - tb['reach']:.1f} mm inside its edge at the nearest (3 or more): the tape under it is hidden")
    m, cone = P.MECH["mark"], P.MECH["cone"]
    rim = cone[0] / 2 - m[1] - (P.MECH["dee8"] + m[0] / 2)             # the head's edge at the line's depth, past the line
    check(m[1] < cone[1] and rim >= 0.8, f"the line on the shaft's head lies over its flat, {m[0]} wide and {m[1]} deep "
          f"in a {cone[1]} mm head, {rim:.1f} mm of head beyond it (0.8 or more)")
    import json
    sl = json.loads((HERE / "export" / "print" / "slices.json").read_text())
    check("on supports" not in sl["box_lid"]["note"] and sl["box_lid"]["filaments"] == ["WOOD"],
          "the lid's project is Wood alone, without supports")
    note = sl["box_flower"]["note"]
    top = note.split("; ")[2] if note.count("; ") >= 2 else ""
    check(top.endswith(f"then {W['mix'][0].lower()} 0.1"), f"sliced, the flower's face is 0.1 mm of {W['mix'][0].lower()} over the "
          f"{W['mix'][1].lower()}, as on the gauge ({top})")
    check(sl["box_flower"]["hotends"] == ["Standard"] * 2 and sl["box_gauge"]["hotends"][1:] == ["Standard"] * 2,
          "the flower's black and yellow print through Standard hotends, as the gauge's did")
    print("\n" + ("all checks pass" if not fails else f"{len(fails)} FAILED"))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
