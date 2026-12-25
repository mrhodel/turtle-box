"""Every dimension and assumption of the turtle's gift box. Millimetres, kilograms, degrees.

Axes: x across the box (0 at its middle), y from the rear outside face toward the front, z up from the table.
The side sections are drawn from the box's +x side: the front is on the right.
"""

import math

# -- the turtle (MakerWorld "kleine Schildkroete / Colorful Little Turtle", printed by Mike at 100 %) -------------------
TURTLE = {
    "file": "~/Downloads/H3C_80mm_0.16.3mf",   # read, never copied here: it is its designer's model
    "scale": 0.68375511,                        # the file's build transform
    "file_size": (84.4, 101.3, 80.0),           # across, nose to tail, tall, as the file has it
    "h": 82.0,                                  # measured (Mike, 2026-12-19: "~82 mm tall"): 2.5 % over the file
    "w": 86.5, "d": 103.8,                      # not measured: the file's, grown as the height came out (to check)
    "mass": 0.070,                              # weighed (Mike, 2026-12-19)
}

# -- the box, common to every concept ----------------------------------------------------------------------------------
WALL = 5.0            # the box's walls, carving 0.8 deep at most
BASE = 3.0            # the box's bottom
PLATE = 6.0           # the rising floor's plate; its pins are at half its thickness
TABLE = 4.0           # the turntable disc on the plate: the turtle stands on it
LID = 9.0             # the lid's top, the mirror let into its underside
HEAD_ROOM = 5.0       # closed: the turtle's top to the mirror
TAPE = 1.25           # the double-sided tape under the turtle, the one Mike has (2026-12-23): it lifts the turtle
                      # by this, out of the head room. `box.turtle_gap` stands the turtle on it
MARGIN = 5.5          # the plate past the turtle, front and rear
PLATE_W = 94.0        # the plate across (the turtle is 84.4)
SIDE_GAP = 10.0       # between the plate and each side wall: two layers of arms (the front arm by the floor, the
                      # rear arm by the wall: in one layer they would cross), 4 mm each, and three gaps
GAP = 1.0             # running clearance, plate to wall
ARM_T = 4.0
PIN_D = 6.0
RAIL = 18.0           # the chosen box: a fixed strip of the top along the rear. The hinge is on its front edge, the
                      # lid's quadrant swings beside it without passing the rear face, and it covers the slot the
                      # floor's sway leaves behind it
HINGE_Y = 15.5        # the chosen box's hinge, this far in from the rear face, on top of the rail: far enough in that
                      # the lid's quadrant (19.5 mm pitch radius) never passes the rear face, no further, so the lid
                      # clears the turtle's tail and the mirror stands well behind it
RAIL_T = 5.0          # its thickness; under it a 45 degree cove, so it prints without support
RAIL_HINGE_UP = 2.5   # the hinge's axis above the rim: low enough that the ear round its pin (7 mm) stands no
                      # higher than the lid's top
LID_GAP = 0.4
REAR_MARGIN = 13.5    # the floor past the turtle's tail in the chosen box (6 mm more than in front: the tail passes
                      # the rail on the way up)
RAIL_CHAMFER = 3.0    # off the rail's lower front corner, where the floor's rear edge passes
HINGE_BACK = 3.5      # the hinge's axis behind the rear face
HINGE_UP = 1.5        # and above the rim (the chest)
HINGE_LOW = -8.0      # the flat lid's: below the rim, on a skirt down the lid's back. With the axis that low a pin in
                      # the lid's own edge can make the rods' toggle (none exists with the axis above the rim)
# The glass mirror Mike chose (2026-12-19), as he measured it (2026-12-21: "mirror 101.5, 2.78 thick with beveled
# edges, 6.4 mm wide"): read as 101.5 mm square, the bevel 6.4 mm wide round its face.
MIRROR = (101.5, 101.5)
MIRROR_T = 2.78       # its thickness, inside the bevel
MIRROR_BEVEL = 6.4    # the bevel's width, in from each edge
MIRROR_EDGE = 1.5     # the glass at its very edge (Mike, 2026-12-22: "The glass edge is 1.5 mm thick")
GLASS = 2.5e-6        # kg per mm3

FLOOR_REST = 3.0      # lid shut, the plate is this far above the box's bottom: the arms' tips are 10 mm wide round
                      # pins at the plate's mid-height, so they reach 2 mm under it. The plate rests on four pads
FEET_SHUT = BASE + FLOOR_REST + PLATE + TABLE      # 16: where the turtle's feet are with the lid shut
PIN_SHUT = BASE + FLOOR_REST + PLATE / 2           # 9

# masses for the sums (all guesses until parts are weighed)
MASS = {"floor": 0.08,        # plate, turntable, pins, half the arms
        "lid_flat": 0.14,     # a flat lid with an acrylic mirror
        "lid_geared": 0.135,  # the chosen box's: the lid sliced at 52 g (2026-12-23: three solid layers under the
                              # pocket, not five, and a brim that comes off; it was 58 g), its frame at 9 g, the flower 2 g, four
                              # screws, and the glass, 68 g from its measured size
        "lid_chest": 0.21,    # the chest's tall lid with the same mirror
        "body": 0.30}
G = 9.81
HAND_R = 0.9          # the hand lifts the lid at this share of its length from the hinge
MU = 0.3              # PLA on PLA, for the pins: stated, not in the sums

EYE = {"seated": (400.0, 30.0), "standing": (600.0, 50.0)}   # distance from the turtle's middle, degrees above level


def flat(lid_open=98.0, arm=70.0):
    """The flat-lidded box: the floor rises the turtle's whole height, feet to the rim."""
    travel = TURTLE["h"] + HEAD_ROOM                                  # 84: the feet come level with the rim
    return _box("flat", rim=FEET_SHUT + travel, lid_depth=0.0, travel=travel, arm=arm, lid_open=lid_open,
                pins=(5.0, 49.0), lid_mass=MASS["lid_flat"], hinge_up=HINGE_LOW)


def chest(lid_open=100.0, arm=42.0):
    """The chest: a tall lid holds the turtle's top half, so the floor rises half as far."""
    lid_depth = 42.0
    travel = TURTLE["h"] + HEAD_ROOM - lid_depth                      # 42
    return _box("chest", rim=FEET_SHUT + travel, lid_depth=lid_depth, travel=travel, arm=arm, lid_open=lid_open,
                pins=(5.0, 60.0), lid_mass=MASS["lid_chest"])


def geared(lid_open=96.0, arm=70.0):
    """The chosen box (Mike, 2026-12-19: gears): a flat lid hinged on a fixed rail along the rear of the top."""
    travel = TURTLE["h"] + HEAD_ROOM
    return _box("geared", rim=FEET_SHUT + travel, lid_depth=0.0, travel=travel, arm=arm, lid_open=lid_open,
                pins=(5.0, 49.0), lid_mass=MASS["lid_geared"], hinge_up=RAIL_HINGE_UP, rail=RAIL, rear_margin=REAR_MARGIN,
                hinge_y=HINGE_Y)


def _box(kind, rim, lid_depth, travel, arm, lid_open, pins, lid_mass, hinge_up=HINGE_UP, rail=0.0, rear_margin=MARGIN,
         hinge_y=0.0):
    """The floor swings up on two parallel arms a side (pivots in front of its pins), so it stays level and moves
    `sway` toward the rear at half height and back again."""
    half = math.degrees(math.asin(travel / 2 / arm))                  # the arms swing +- this about level
    reach = arm * math.cos(math.radians(half))                        # pin to pivot, along y, at either end
    sway = arm - reach
    plate_len = TURTLE["d"] + MARGIN + rear_margin
    rear_in = WALL
    plate_rear = rear_in + GAP + sway                                 # at either end of the travel
    front_in = plate_rear + plate_len + GAP
    depth = front_in + WALL
    width = PLATE_W + 2 * SIDE_GAP + 2 * WALL
    pivot_z = PIN_SHUT + travel / 2
    pin_y = [plate_rear + p for p in pins]
    return {
        "kind": kind, "rim": rim, "lid_depth": lid_depth, "travel": travel, "arm": arm, "half": half, "reach": reach,
        "sway": sway, "plate_len": plate_len, "plate_rear": plate_rear, "front_in": front_in, "depth": depth,
        "width": width, "height": rim + lid_depth + LID, "pivot_z": pivot_z, "pin_y": pin_y,
        "pivots": [(y + reach, pivot_z) for y in pin_y],
        "hinge": (hinge_y, rim + hinge_up) if rail else (-HINGE_BACK, rim + hinge_up),
        "lid_open": lid_open, "lid_mass": lid_mass, "rail": rail,
        "lid_y0": hinge_y + LID_GAP if rail else 0.0,                    # where the lid's rear edge is, shut
        "turtle_y": plate_rear + rear_margin + TURTLE["d"] / 2,       # the turtle's middle, at either end
        "mirror_y": (hinge_y + LID_GAP + depth) / 2 if rail else plate_rear + rear_margin + TURTLE["d"] / 2,
        # the chosen box's mirror as it is built: its face this far up inside the lid (it lies on the frame by its
        # bevel, so its face stands down inside the frame's opening), and only its flat inside the bevel counted
        "mirror_up": SHELL["frame_deep"] - (MIRROR_T - mirror_seat()) if rail else 0.0,
        "mirror_lap": MIRROR_BEVEL if rail else 0.0,
    }


# -- the colours (Mike and Kim, 2026-12-21: "We've decided to go with black for the gears, pins, and arms. White for
# the caps and brown for the rest. Flower still dark green. No more wood.") ------------------------------------------
# All Bambu PLA Basic: the box takes the fits the trial found. "Caps" is read as every round head that shows over a
# gear or a pin's end: the caps and the gears' sleeves (white on Mike's trial). Rods and cranks go with the gears.
# 2026-12-23 (Mike): the brown ran short after a box and a lid that lifted from the plate, so the box and the lid are
# Bambu PLA Wood ("I have enough PLA Wood for both parts. I can run them through the HF nozzle"), and the floor and
# the turntable are black ("I've already printed the floor and turntable in black"). No fit is tried in Wood.
# The mirror's frame too: "The box frame should be wood as well" (the same evening).
COLOURS = {"WOOD": "the box, the lid and the mirror's frame (Bambu PLA Wood)",
           "BROWN": "the hinge nuts, out of sight in the rail's ends (and the trial's stand-ins)",
           "BLACK": "the gears, cranks and rods; every pin, stud, shaft and spacer; the arms and their coupling bars; "
                    "the floor and the turntable",
           "WHITE": "the caps and the gears' sleeves",
           "GREEN": "the flower: yellow and black, mixed by the printer as on the turtle's shell"}

# -- the body and lid themselves (2026-12-20; untried) -------------------------------------------------------------------
# The lid, from its underside up: the mirror's frame, let in just under flush (2 mm in 2.2); the mirror's pocket;
# the lid's top. The frame's edge lies on the glass's bevel, 2.8 mm in from its edge, where the glass is thinner
# than at its middle (`mirror_seat`): the pocket is that deep and a little more, not the glass's whole thickness,
# and the glass's face stands down inside the frame's opening. The frame's four screws are M3 x 8 (`frame_screw`):
# each stands on a 3 mm boss, and its tip stops well short of its hole's end, which is 1.4 mm under the lid's top.
# The lid prints top down, on the plate (Mike, 2026-12-22, with the gauge in hand: "I'd like the texture on the lid
# top"): no supports, and every level face of it is a whole number of 0.2 mm layers above the plate. The turtle's
# dark green is no spool (Mike: "I don't have a green spool"): its file mixes it on the H3C from yellow and black,
# in alternating 0.1 mm sublayers, and a mixed filament's first layer on the plate is one full layer of one of them
# (sliced here: yellow), so a flower printed in the lid's face would show yellow. So the flower is its own part
# (Mike: "can we print a green flower and attach it?"), printed face up, which is the green he found good on the
# gauge. It goes through a flower-shaped hole in the lid from inside, a flange round its back in a step in the
# pocket's ceiling, and the mirror lies behind it: held by geometry, no glue. Its face stands off the lid like the
# words off the front.
SHELL = {
    "mix": ("YELLOW", "BLACK", 0.5),   # the flower's green, as the turtle's file makes it: the two filaments, and
                              # the first's share (the file's grades with height, 0.1 to 0.9; 0.5 is its middle)
    "layer": 0.2,
    "frame_deep": 2.2,        # the frame's recess in the lid's underside
    "flower_up": 0.6,         # the flower's face above the lid's top
    "flange": (1.5, 1.2),     # round the flower's back: wide, thick; its step in the pocket's ceiling is as deep
    "flange_play": 0.3,       # round the flange in its step
    "flower_fits": (0.10, 0.18, 0.26),   # three flowers are printed, this much smaller than the hole all round: Mike
                              # keeps the snuggest that goes in (a hole on the plate comes out a little small)
    "pilots": (2.5, 2.7, 2.9),      # the gauge's screw holes, upright and lying (Mike, 2026-12-22: "2.7 mm is good
                              # for both vert and horz")
    "mirror_play": 0.3,       # round the mirror in its pocket, each side (0.6 before it was measured): what it lies
                              # off the middle shows as an uneven bevel inside the frame
    "mirror_slack": 0.2,      # the pocket is at least this much deeper than the glass under the frame's edge
    "frame": (2.0, 0.2),      # the mirror's frame: thick, and its play all round in its recess
    "lap": 2.8,               # the frame over the mirror's edge, each side
    "frame_side": 1.8,        # the frame past the pocket at the sides (no further: the strap screws' holes are there)
    "frame_ends": (20.5, 144.0),     # the frame's rear and front edges (y): clear of the rail, short of the front wall
    "boss": (8.0, 3.0),       # under each of the frame's screws: across, tall
    "frame_screws": (45.0, 25.5, 139.5),   # their places: off the middle, and the rear and front rows (y)
    "pilot_deep": 5.4,        # the screws' holes in the lid, above the frame's recess: 1.4 mm of top is left
    "groove": (1.0, 0.6),     # the carved lines: wide, deep
    "border": (6.0, 7.0),     # the lid's border line: in from its edges, its corners' radius
    "flower": (26.0, 29.5, 12.0),    # the flower: in from the lid's right edge, from its front edge (26 until it
                              # became a part: 3.5 mm further in, it and its flange lie over the mirror's pocket),
                              # its radius
    "inlay": 0.6,             # the gauge's flower, printed in its top: three layers (six sublayers of the mix)
    "lines": (8.0, 95.0),     # the front's two carved lines, above the table
    "text_up": 0.6,           # the inscription stands this far off the front
    "text": ((74.0, 9.1), (51.5, 12.7), (30.0, 9.1)),      # each line's middle above the table, and its size
    "font": "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf",   # as drawn on the page, in bold: the
                              # regular's thin strokes (0.3 mm at this size) are less than one printed line
    "thumb": (26.0, 5.0, 3.0),       # a notch in the front wall's top, under the lid's edge: wide, tall, deep
    "green": "#3F6A2A",       # the flower's colour in the drawings: the shell's dark green, read off Mike's photo
}


def mirror_seat(off=0.0):
    """How thick the glass is where the frame's edge lies on its bevel. off: the mirror this far off the middle of
    its pocket, toward that edge."""
    share = min(1.0, (SHELL["lap"] + off) / MIRROR_BEVEL)
    return MIRROR_EDGE + (MIRROR_T - MIRROR_EDGE) * share


def mirror_mass():
    """The glass, from its measured size (kg)."""
    w, d = MIRROR
    a0, a1 = w * d, (w - 2 * MIRROR_BEVEL) * (d - 2 * MIRROR_BEVEL)
    return GLASS * (MIRROR_EDGE * a0 + (MIRROR_T - MIRROR_EDGE) / 3 * (a0 + a1 + math.sqrt(a0 * a1)))


# the lid's top over the pocket: the most whole layers that leave the glass its slack; the pocket is the rest
SHELL["top"] = round(math.floor((LID - SHELL["frame_deep"] - mirror_seat() - SHELL["mirror_slack"]) / SHELL["layer"] + 1e-6)
                     * SHELL["layer"], 2)
SHELL["mirror_deep"] = round(LID - SHELL["frame_deep"] - SHELL["top"], 2)   # the pocket, above the frame's recess
SCREWS_BOX = {"M3 x 8": (4, "the mirror's frame, into the lid")}

# -- the drives (chosen from `linkage.py synth`, 2026-12-19; untried) ------------------------------------------------
# rods: the lid's pin is `a` from the hinge and `alpha` above level with the lid shut (so it sits in the lid's own
# edge); the crank is on the rear arm's shaft, outside the wall. linkage.rods_drive() finds the crank's exact radius
# near `b` so that the rod lies along the hinge's line at full open.
RODS = {"A": 0, "a": 16.0, "alpha": 52.0, "b": 14.2, "far": True}
# chest: the stay runs from a lug inside the lid, `cz` above the table and near `cy`, to the floor's rear pin (the
# arm's tip: `b` is the arm's length). linkage.stay_drive() finds cy.
STAY = {"A": 0, "b": 42.0, "cz": 59.0, "cy": 37.7}
# gears, the chosen drive (Mike, 2026-12-19: "Gears ... Another gear would be nice. She likes gears."): on each side
# the lid's quadrant, three idlers and a crank wheel, then a rod from the wheel's pin to a crank on the front arm's
# shaft. `teeth` and `dirs` (the direction from each gear's centre to the next, degrees) place the train; the rod
# toggles just before full open (linkage.geared_drive() finds the shaft crank's exact radius near `b`). From the
# search of 2026-12-19 (scratch/search_gears.py; 9 layouts kept both arm pivots clear of every gear, the shaft's
# crank clear of the gears' screw caps, and the pins' flanges inside clear of the arms): the train runs forward under
# the rim and down the front to the crank wheel, and the rod goes forward to a crank on the front arm's shaft.
GEARS = {"module": 1.5, "teeth": [26, 18, 26, 16, 24], "dirs": [-33.0, -15.0, -40.0, -90.0],
         "A": 1, "r": 12.0, "alpha": 324.0, "b": 12.57, "far": True,
         "over": 5.0,        # the rod passes its dead centre this many lid degrees before the lid's stop: past it the
                             # floor's weight turns the lid open, against the stop. 5, not 3: the stop is the lid's
                             # top edge on two horns on the rail, 10 mm from the hinge, so 0.2 mm there is a degree
         "thick": 5.0, "names": ["quadrant", "idler 1", "idler 2", "idler 3", "crank wheel"]}

# -- how the mechanism is built (2026-12-19; untried) --------------------------------------------------------------------
# Every running fit is between plain-PLA parts: a gear turns on a sleeve, the sleeve and a flanged pin clamp the wall
# between them with one M3 x 10, so the holes in the wall are clearance holes. Fits are Homebody's, found
# there in PLA Basic: a 6 mm pin in a 6.2 hole by hand, an M3 in a 3.0 pilot with no tap.
MECH = {
    "ring": 0.6, "ring_d": 14.0,          # a raised ring on the wall round each gear's pin: the gear runs against it
    "gear_bore": 9.2, "sleeve_d": 9.0, "sleeve_head": (12.0, 1.2), "sleeve_play": 0.3,
    "pin_d": 6.0, "hole": 6.2, "flange": (10.0, 1.2), "pin_short": 1.0,   # the pin ends this far inside the sleeve's head
    "flange_flat": 4.0,                   # a gear pin's flange has a flat (up, in the wall) so its screw cannot turn it
    "nut": (10.0, 11.0, 4.5),             # the hinge stud's nut: tall, long (front to back), thick
    "pilot": 2.7,                         # for an M3, no tap. 3.0 (Homebody's) came out loose through the High Flow
                                          # hotend ("Most of the screw holes are too loose", Mike, 2026-12-21). 2.7,
                                          # found on the gauge, upright and lying, of 2.5, 2.7 and 2.9 (Mike,
                                          # 2026-12-22: "2.7 mm is good for both vert and horz")
    "pilot_pin": 2.9,                     # the same, along the middle of a pin (pivot pins, shafts, gear pins, the
                                          # cranks' and crank wheels' pins): a hole in a 6 or 8 mm pin prints
                                          # smaller than the same hole in a block. At 2.7 "the screw hols for the
                                          # new pins are too tight" (Mike, 2026-12-22); at 2.85 "still a bit
                                          # tight" (2026-12-23); at 3.0 they were among the "most" that were too
                                          # loose (2026-12-21). 2.9: a third of the way from a bit tight to loose,
                                          # because a tight screw still holds and a loose one does not. Untried
    "rod_eye": 6.4,                       # a rod's two holes, on the crank wheel's pin and the crank's, where it
                                          # must turn. They were `hole`, 6.2, which is the fit for a pin pushed
                                          # into a wall: "The holes in the 2 rods are too tight... A good fit is
                                          # from the middel eye on the strip" (Mike, 2026-12-23). The strip is as
                                          # thick as a rod and prints as it does. A rod printed so is untried
    "clear": 3.4, "cap": (10.0, 1.2),
    "layer_gap": 0.6, "crank_t": 4.0, "rod_t": 4.0, "rod_w": 9.0, "crank_w": 10.0,
    "shoulder_d": 9.0,                    # under the rod, on the crank wheel's pin and on the shaft crank's pin
    "arm_w": 10.0, "arm_gap": (0.6, 0.6, 0.8),      # the floor to the front arm, to the rear arm, to the wall
    "pivot_d": 8.0, "pivot_bore": 8.2,
    "eye": 6.4,                           # an arm's tip eye, on the floor's pin: 6.2 was "tight on the floor's
                                          # pins", 6.3 "a little tight", 6.4 "still too tight", and "the largest
                                          # of the 3 eyes [6.5] is even a bit tight" (Mike, 2026-12-21 and 22). So
                                          # it was never the eye: it was the pin (`pin_roof`). (My reading that 6.5
                                          # had been loose was wrong: the arms were loose at their pivots.) 6.4 on
                                          # a roofed pin is untried; `eye_strip` has 6.3, 6.4 and 6.5 to try on it
    "pin_roof": 0.3,                      # the floor's pins print lying on the plate. A round one touches the plate
                                          # along a line, and its second layer reaches 0.5 mm out past the first,
                                          # over nothing: it slumps onto the plate, 3.2 mm from the pin's middle
                                          # where the round is 3.0. So on the plate's side a pin is a roof instead:
                                          # this half-width on the plate, then 45 degrees out to the round, every
                                          # layer inside the 6 mm circle. That side is the pin's top in the box,
                                          # and the floor's weight is carried on the round half. The cause is
                                          # confirmed: Mike cut the shoulders off the pins he had with a knife and
                                          # "Trimming worked" (2026-12-22), Wood and brown floors alike ("Befor
                                          # trimming they were about same"). A pin printed roofed is untried
    "eye_strip": (6.3, 6.4, 6.5),
    "lock": (2.4, 1.75, 80.0),            # nothing holds an arm on its floor pin until the walls and the shafts
                                          # do, and a front arm has 5.4 mm to slide off its 4.6 mm pin even between
                                          # the walls: with eyes that run free "the arm still comes off the floor
                                          # pins as I manipulate floor to align" (Mike, 2026-12-22, an hour lost).
                                          # So a hole this wide goes down through each arm's tip and its floor pin,
                                          # in line with the lid shut: a piece of filament (this thick, this long)
                                          # dropped through holds the arm on and at that angle while the lift goes
                                          # in, and is pulled out after. 2.4 is Homebody's sliding fit. Untried
    # The coupling bar (2026-12-21). At half height both arms lie level: the floor's two pins and the arms' two
    # pivots are then in one line, and the rear arm, which can only push along itself, cannot stop the floor
    # tipping about its front pins. With the turtle on "the floor tilts to the front and gets stuck" (Mike). So each
    # arm has a lug standing off its pivot, and a bar joins the two lugs' ends: a second parallelogram, which is in
    # line only when the lugs lie level, and they never do.
    "lug": (41.0, 67.0),                  # a lug: how long, and its angle from the arm, toward the lid. Longer or
                                          # more upright and its end nears the front wall with the floor up (the real
                                          # wall: the trial's is thin); shorter or flatter and the front arm no longer
                                          # passes the bar's rear peg
    "lug_boss": 12.0,                     # round its hole
    "link_w": 8.0,                        # the coupling bar's width
    "half": (1.9, 0.2),                   # where the bar meets the rear arm's lug both are in the wall's layer: each
                                          # is cut to this, with this between them
    "lug_thin": 21.0,                     # the rear lug is that thin within this of its hole
    "peg_past": 2.0,                      # the bar's rear peg ends this far past the lug
    "wall_play": 0.2,                     # an arm at its pivot fills its room out to the wall but for this: the
                                          # rear arm by a ring round its pivot, the front arm by its hub. With
                                          # 0.8 mm there an arm slides off its layer into the other's
    "arm_boss": 0.6,                      # the rear arm's ring: arm_gap[2] less wall_play
    "head_under": 0.8,                    # a pivot pin's and a shaft's head lies this far under its arm's face.
                                          # Drawn flush in a seat 0.1 mm larger, the heads stood out (Mike,
                                          # 2026-12-21: "not flush either"; 2026-12-22, new arms with the ring:
                                          # "the pin head catches on the arm stopping the lid from opening. I
                                          # pressed it in as far as it would allow"). The front arm passes over
                                          # the rear pivot with the lid 23 to 48 degrees open, 0.6 mm from it
    "sink_room": 0.25,                    # round a head's cone in its seat (was 0.1: a cone in a cone, both in
                                          # 0.2 mm steps and the seat an overhang, wants more)
    "ease": (0.4, 0.6),                   # edges cut back in 0.2 mm steps where one layer's parts pass another's
                                          # or the pins in the wall: the rear arm's and the bar's, the front arm's
    "slack": (0.3, 0.1),                  # for the sums: how far off its place an arm's two joints let its tip be
                                          # (the eye's and the pivot's half clearances), and a peg of the bar in
                                          # its hole. The load is one way, so each is taken up once
    "cone": (11.0, 1.5),                  # a pivot pin's and a shaft's head: a cone, sunk in the arm's face
                                          # (head_under), so the other arm passes it (and a cone prints where a
                                          # step would not)
    "hub_d": 14.0,                        # an arm's pivot end, and the front arm's hub out to the wall
    "dee8": 3.5, "dee6": 2.4,             # the shaft's flats, from its centre (the bores' are 0.1 further out).
                                          # The fit is fine (Mike, 2026-12-21, once the flats were lined up)
    "mark": (1.0, 0.6),                   # a line across the shaft's head, over its flat: wide, deep. Without it the
                                          # flat cannot be seen once the shaft is in the hub (Mike, 2026-12-21)
    "pad": 2.5, "pad_d": 8.0,              # four pads on the box's bottom: the floor rests on them, lid shut
    "table_stem": 8.0, "table_bore": 8.3, "table_d": 90.0,   # the turntable's stem, down through the floor's hole
    "table_sink": 2.5,                    # the recess in the floor's underside for the stem's cap and its screw's head
    "table_play": 0.3,                    # the stem ends this far out of the recess's ceiling: the turntable lifts so far
    "screw_spare": 1.0,                   # a screw stops this far short of its hole's end, at least. The sums once
                                          # allowed 0.3: a screw's length is good to 0.3 mm, a printed hole's end to a
                                          # layer, and what a screw cuts out of a hole with an end goes to that end.
                                          # "Should the gear screws be M3 x 8?" (Mike, 2026-12-23): yes, the x 10 had
                                          # 0.4 to spare there. So also the pivot pins' (x 8, 0.6 to spare: x 6), the
                                          # turntable's (x 8, 0.3: x 6) and the frame's (x 10, 0.4: x 8). No hole
                                          # moved: only which screw goes in. Untried
    "pivot_screw": 6.0, "sleeve_screw": 8.0, "frame_screw": 8.0,
    "table_use": 6.0,                     # the screw that goes into the turntable's stem; its hole is the one drawn
                                          # for `table_screw`, which is no longer the screw
    "table_screw": 8.0,                   # an M3 x 8 from under the floor (Mike, 2026-12-21: his kit has 6 to 30 mm).
                                          # An M3 x 10 with its head is 13 mm, and there are 12.2: 2.5 under the floor
                                          # on its pads, the plate's 6, the turntable's 4, less 0.3 clear of the bottom
    "head": (5.5, 3.0),                   # an M3 socket head: across, tall
    "ear_r": 7.0, "ear_ring_d": 12.0,
    "lid_over": 0.6,                      # the lid past each side wall: the quadrant's strap lies against its edge
    "notch": 4.8,                         # the lid's rear corners, cut back past the ears' inner faces by this: room
                                          # for the hinge stud's cap and screw head
    "strap": (44.0, 7.0), "strap_holes": (20.0, 38.0), "strap_pilot": 9.0, "hub_r": 8.0,
    "horn": (8.0, 10.0, 30.0),            # the lid's stops on the rail: wide, tall, their middles this far off centre
    "trial_wall": 1.6, "trial_base": 1.2, # the trial's front, rear and bottom: thin, to print fast
}
SCREWS = {"M3 x 6": (3, "one a pivot pin's cap (2), and the turntable's stem, from under the floor"),
          "M3 x 8": (8, "one a gear's sleeve"),
          "M3 x 10": (6, "one a cap on a shaft, a crank's pin and a wheel's pin"),
          "M3 x 12": (4, "two a quadrant's strap, into the lid's edge"),
          "M3 x 16": (2, "one a hinge stud")}

# -- the look (Mike and Kim, 2026-12-19: "Change from the boss (wife ;). Use C, Plain. Embos 'Merry Christmas Jean
# 2026' on the front.") -------------------------------------------------------------------------------------------------
CARVING = "plain"                                    # one border line on the lid, a small flower in its corner:
                                                     # dark green, like the one on the turtle's shell (Mike, 2026-12-20)
INSCRIPTION = ("Merry Christmas", "Jean", "2026")    # raised on the front, 0.6 to 0.8 mm
