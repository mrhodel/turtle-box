"""The build sheet, export/sheet/BUILD_SHEET.md and .html: one sheet for the whole box, from printing to the turtle
(until 24 December there were two, the trial's and the box's; Mike: "I'd like one build sheet instead of two"). The
.html is the copy to print: one file, its sketches inside it. Never edit the sheet by hand: change this and run it
again. `HAVE` says what Mike has printed, `RESULTS` what he read off the gauge.

    .venv/bin/python sheet.py      (after box.py, print3mf.py and sketches.py)
"""

import base64
import json

import numpy as np
import pathlib
import re

import markdown

import box
import linkage as L
import params as P

HERE = pathlib.Path(__file__).parent
OUT = HERE / "export" / "sheet"
# Mike's readings, by test name
RESULTS = {
    "edge": "1.5 mm (22 December)",
    "G1": "2.7 is good", "G2": "2.7 is good", "G3": "the line and the lettering look good", "G4": "the green is good",
    "G5": "the plate's texture, for the lid's top",
}

CSS = """
@page { size: letter; margin: 14mm 14mm 16mm; }
body { font: 10.5pt/1.4 "DejaVu Sans", Arial, sans-serif; color: #222; max-width: 7.3in; margin: 0 auto; }
h1 { font-size: 17pt; margin: 0 0 4pt; }
h2 { font-size: 13pt; margin: 14pt 0 4pt; break-after: avoid; border-top: 1.5pt solid #222; padding-top: 6pt; }
h3 { font-size: 11pt; margin: 10pt 0 3pt; break-after: avoid; }
p, li { margin: 2pt 0; }
ol, ul { margin: 2pt 0 6pt; padding-left: 18pt; }
li { break-inside: avoid; }
table { border-collapse: collapse; width: 100%; margin: 4pt 0 8pt; break-inside: avoid; font-size: 9.5pt; }
th, td { border: 0.6pt solid #888; padding: 2.5pt 5pt; text-align: left; vertical-align: top; }
th { background: #eee; }
img { max-width: 100%; max-height: 3.0in; display: block; margin: 4pt auto; break-inside: avoid; }
img[alt="the parts"], img[alt="side view"], img[alt="the box's own parts"] { max-height: none; }
img[alt="the flower and the mirror in the lid"] { max-height: 4.3in; }
.check { margin-left: 14pt; }
.check::before { content: "\\2610  "; }
.keep { break-inside: avoid; }
.nb { white-space: nowrap; }
"""


def write(stem, title, text):
    """The sheet as Markdown, and as one HTML file with every picture it names inside it."""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{stem}.md").write_text(text)
    body = markdown.markdown(text, extensions=["tables", "md_in_html", "sane_lists"])

    def inside(m):
        data = base64.b64encode((OUT / m.group(1)).read_bytes()).decode()
        return f'src="data:image/png;base64,{data}"'
    body = re.sub(r'src="([^"]+\.png)"', inside, body)
    html = f"<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><title>{title}</title>" \
           f"<style>{CSS}</style></head><body>\n{body}\n</body></html>\n"
    (OUT / f"{stem}.html").write_text(html)
    print("wrote", OUT / f"{stem}.md", "and", OUT / f"{stem}.html", len(html) // 1024, "KiB")


# what Mike has printed, by project (24 December, the box assembled)
HAVE = {
    "box_body": "yes: in Wood, 24 December",
    "box_lid": "yes: in Wood, 24 December",
    "box_frame": "yes: in Wood, 24 December",
    "box_flower": "yes: flower 2 fits",
    "box_gauge": "yes, and read (22 December): not needed again",
    "trial_body": "yes: the stand-in, not part of the box",
    "trial_lid": "yes: the stand-in, not part of the box",
    "black_floor": "yes (23 December)",
    "brown_nuts": "yes",
    "black_gears": "yes. Its cranks, crank wheels and rods are the old ones: `black_cranks` has the new",
    "black_pins": "yes: in the box as assembled (24 December). For the pins alone, delete the hinge studs and the "
                  "spacers from the plate: they have no screw hole",
    "black_arms": "yes, with the holes for the assembly pins (23 December)",
    "black_cranks": "yes: in the box as assembled (24 December)",
    "white_caps": "yes",
}
COLOUR_WORDS = {"GREEN": "yellow and black, mixed", "BROWN+GREEN": "brown, and the mix"}


def build():
    box_, drive = L.concepts()["gears"]
    q = L.summary(L.study("gears"))
    SH, M = P.SHELL, P.MECH
    slices = json.loads((HERE / "export" / "print" / "slices.json").read_text())
    teeth = P.GEARS["teeth"]
    level = L.level(box_)
    rise = box_["travel"]
    force_g = q["hand_max_n"] / 9.81 * 1000
    mo = L.motion(box_, drive)
    table_shut = P.FLOOR_REST + P.PLATE + P.TABLE               # the turntable's top above the box's inside floor,
    table_tooth = table_shut + float(np.interp(360.0 / teeth[0], mo["lid"], mo["rise"]))   # lid shut, and a tooth out
    thinner = P.BASE - M["trial_base"]                          # the stand-in's bottom is this much thinner
    # the box as it is built: every project but the stand-in, the gauge and the reprints
    whole = [k for k in box.JOBS if not k.startswith("trial_") and k != "box_gauge" and k not in box.REFIT_JOBS]
    others = [k for k in box.JOBS if k not in whole]
    hours = sum(slices[k]["time_s"] for k in whole) / 3600
    grams = lambda want: sum(slices[k]["grams"] for k in whole if box.JOBS[k][1] == want)
    colour = lambda k: COLOUR_WORDS.get(box.JOBS[k][1], box.JOBS[k][1].lower())
    rows = lambda names: "\n".join(
        f"| `{k}_H3C.3mf` | {colour(k)} | {', '.join(f'{p} x{n}' for p, n in slices[k]['copies'].items())} | "
        f"<span class=\"nb\">{slices[k]['time_s'] / 60:.0f} min</span> | <span class=\"nb\">{slices[k]['grams']:.0f} g</span> | "
        f"{HAVE[k]} |" for k in names)
    screws = {k: (n, what) for k, (n, what) in P.SCREWS.items()}
    for k, (n, what) in P.SCREWS_BOX.items():
        screws[k] = (screws[k][0] + n, f"{screws[k][1]} ({screws[k][0]}); {what} ({n})")
    pocket, deep = 2 * box.POCKET[0], SH["mirror_deep"]
    shows = P.MIRROR[0] - 2 * SH["lap"]
    flat = P.MIRROR[0] - 2 * P.MIRROR_BEVEL
    proud = P.MIRROR_T - P.mirror_seat()                   # the glass's face, down inside the frame's opening
    give = deep - P.mirror_seat()                          # how far the flower can be pressed in: the glass's slack
    gap = min(box.turtle_gap(float(d))[0] for d in range(0, int(box_["lid_open"]) + 1, 4))
    base, strip = box.turtle_base(), 50
    found = lambda k: RESULTS.get(k, "")

    head = f"""# Turtle box: the build sheet

A gift box, {box_['width']:.0f} x {box_['depth']:.0f} x {box_['height']:.0f} mm, for the printed turtle. Open the lid and the floor lifts the turtle
{rise:.0f} mm to the rim, driven by the gears on both sides; a mirror in the lid shows its back.

**One sheet now** (24 December). There were two, the trial's and the box's, and the box's sent you to the trial's
for the mechanism. Everything is here, in the order it is done. **The box was built from this sheet on 24 December**
("Assembled and working nicely"). Part 7 lists what was found, day by day, and what has had no reading yet.

**Colours:** {"; ".join(f"**{k.lower()}** for {v}" for k, v in P.COLOURS.items())}.

## 1. What to have

| | how many | for |
|---|---|---|
| Bambu PLA Wood | about {grams('WOOD'):.0f} g | the box, the lid, the mirror's frame |
| black PLA Basic | about {grams('BLACK'):.0f} g | the gears, pins, arms, floor and turntable |
| white PLA Basic | {grams('WHITE'):.0f} g | the sleeves and caps |
| brown PLA Basic | {grams('BROWN'):.0f} g | the two hinge nuts |
| yellow and black PLA Basic, the turtle's | {grams('GREEN'):.0f} g together | the flowers: the printer mixes them into the green |
| the mirror | 1 | yours: {P.MIRROR[0]} mm square, {P.MIRROR_T} mm thick, its bevel {P.MIRROR_BEVEL} mm wide, {P.MIRROR_EDGE} mm at its edge |
""" + "\n".join(f"| {k} socket-head screw | {n} | {what} |" for k, (n, what) in screws.items()) + f"""
| your double-sided tape, {P.TAPE} mm thick | two strips, {strip} mm each | the turtle onto the turntable |
| 2.5 mm hex key | 1 | every screw |
| small flat screwdriver | 1 | holds a pivot pin by the slot in its head |
| filament, any colour | 4 pieces, {M['lock'][2]:.0f} mm | assembly pins: they hold the arms on the floor while it goes in, and come out again |
| the turtle, a ruler, a kitchen scale | | the tests |

**Screws** go straight into printed holes: no tap, no inserts. Snug, not hard. A hole in a wall, a block or the lid
is {M['pilot']} mm; a hole along the middle of a pin prints smaller and is {M['pilot_pin']} mm (part 7). Use the
length named and no longer: every screw stops {M['screw_spare']:.0f} mm or more short of its hole's end, and one that
reaches the end stops before its head is down ("The x 10 bottomed out at the gears", 23 December).

**The mirror.** The lid is drawn to your mirror as you measured it. Its pocket is {pocket:.1f} mm square, and the
frame shows {shows:.1f} mm of the glass: {flat:.1f} mm of flat mirror with {P.MIRROR_BEVEL - SH['lap']:.1f} mm of bevel
round it. The frame's edge lies on the bevel, where the glass is about {P.mirror_seat():.1f} mm thick, so the pocket
is only {deep:.1f} mm deep and the glass's face stands about {proud:.1f} mm down inside the frame's opening.

## 2. Print

The projects are in `export/print/`, one colour each. The whole box is {hours:.1f} hours of printing.

| project | colour | prints | time | PLA | printed? |
|---|---|---|---|---|---|
{rows(whole)}

Not part of the box:

| project | colour | prints | time | PLA | printed? |
|---|---|---|---|---|---|
{rows(others)}

`trial_body` and `trial_lid` are a plain stand-in for the box and lid, with the same holes: the mechanism was tried
on them (21 to 23 December) before the box was printed. Parts A, B, C and E below are the same on either.
`box_gauge` is a small slab that tried the screw holes, the lettering and the green before the box.
`black_cranks` holds parts that `black_gears` holds too: it is there to print those alone.

Settings (each one that differs from Studio's preset is listed in its project, so it should survive opening; look
for it anyway):

- Through the **High Flow hotend**, 0.4 mm, 0.20 mm Standard, textured PEI plate: PLA Basic, and PLA Wood for the
  box, the lid and the frame. Each project says the printer has your hotends (seven Standard, one High Flow, one
  TPU 285) and puts its filament on the High Flow one. Point that filament at the project's colour as it is loaded.
- **Several projects on one plate** (the three Wood parts, 24 December): the colour came along, the High Flow
  hotend did not, and you dragged the filament onto it by hand. The settings against lifting belong to each
  project too: look for them on the combined plate.
- **Wall loops: 3** (the preset has 2).
- **No supports, anywhere.** Every part is drawn to print as it lies, and checked layer by layer.
- Do not let Studio turn the parts over (auto-orient off): they are exported lying the right way up.
- In the preview: gears and arms lie flat; the crank wheels and cranks have their pins pointing up; pins and shafts
  stand on their heads (wide end down); the box stands upright; the lid lies **top down**, its pocket up and a
  flower-shaped hole through it, so its top takes the plate's texture; the frame lies with its four bosses up; the
  three flowers stand on their flanges, faces up.
- Let a plate cool before its parts come off.
- **Against lifting**, in `box_lid` and `box_body` (23 December: in brown both "lifted from the plate a bit", with
  no brim, the plate at 55 degrees and the side fan at 60 %; Wood's own settings are the same): **a brim 8 mm wide**
  all round (Others, Brim: outer brim only), **the plate at 65** (the filament's Textured PEI Plate temperatures,
  both), **the side (auxiliary) fan at 0** (the filament's Cooling). So printed in Wood, 24 December: "Brim is
  there, bed at 65, aux fan off. Print complete, fit and finish are great!"
- **The lid only: 3 top shell layers, top shell thickness 0.6** (Strength), for 5 and 1.0. The brown lid let go at
  half its height, where the mirror's pocket has its floor: five solid layers in a row, 101 mm square, laid over
  sparse infill, each shrinking as it cools and pulling the corners up. Three there now. That floor is behind the
  mirror. Whether this setting reached the plate of 24 December is not known.

To print the lid or the box:

1. Wash the plate with dish soap and hot water, dry it with a clean paper towel, and touch only its edges after.
   **No glue**: Bambu's own table says none for PLA on the textured plate, and glue would print into the lid's top.
2. Open the project and slice. In the preview the part has a flat skirt 8 mm wide round its whole outline,
   joined to it, in the first layer only.
3. Before sending, look at the Wood filament's settings: Textured PEI Plate **65 / 65**, auxiliary fan **0**.
   If Studio shows 55 or 60 %, set them by hand and slice again.
4. Keep draughts off the printer while it prints (a window, a heater's vent, a room fan).
5. Leave it on the plate until the plate is cold. Peel the brim off; a fingernail along the edge takes off what
   stays.

<p class="check">While the lid prints, look at its four corners when it is half-way (layers 20 to 22 of 45, the
solid floor of the pocket going down): each still lies on the plate.</p>

**`box_flower` has three filaments.** It is the gauge's arrangement, which gave the green you liked:

| filament | what | hotend |
|---|---|---|
| 1 | black PLA Basic | Standard |
| 2 | yellow PLA Basic | Standard |
| 3 | the mix of 2 and 1, half and half, in 0.1 mm sublayers: the three flowers | theirs |

1. Open the project. It holds one object of three parts, the three flowers, all on filament 3.
2. Point filaments 1 and 2 at the black and the yellow as they are loaded.
3. Slice.

<p class="check">Filament 3 shows as a mix of yellow and black. If it shows as a plain filament, stop and tell
me.</p>
<p class="check">In the preview each flower is {SH['top'] + SH['flower_up']:.0f} mm tall, in black and yellow sublayers. Its
first layer alone is plain yellow: that is the flange's back, which the mirror hides.</p>

The flower is a part of its own because the green is mixed from thin yellow and black layers, and the first layer
on the plate is always one whole layer of a single filament: printed in the face of a lid lying top down, the
flower would be yellow. The three flowers differ only in how tightly they fit the lid's hole: **1** is the
snuggest, **2** the middle, **3** the easiest. They lie 1, 2, 3 from the left on the plate, and each has that many
of its petals' flange tips cut away.

Every part of the mechanism as it lies on the bed, with the stand-in:

![the parts](parts.png)

The box, the lid, the frame and the flowers:

![the box's own parts](box_parts.png)
"""
    middle = """
<div class="keep" markdown="1">

## 3. Put it together

Work on one side, then the other: the left side is the mirror of the right. Parts marked `_L` are the left side's.
"Inside" is inside the box. The front of the box is the end away from the rail (the strip across the top).

### A. The three idlers and the crank wheel, each side

![a gear on the wall](gear_on_wall.png)

1 gear pin, its flat up &nbsp; 2 the gear &nbsp; 3 sleeve &nbsp; 4 M3 x 8

1. From inside, push a gear pin through the wall, turned so its flange drops into its seat (the flat is at the top).
2. Put the gear on a sleeve and slide both over the pin from outside.
3. Screw the sleeve to the pin with an **M3 x 8**: snug, not hard.
4. Do this for all four, each side: """ + f"idler 1 ({teeth[1]} teeth), idler 2 ({teeth[2]} teeth, spoked), idler 3 ({teeth[3]} teeth) and the crank wheel ({teeth[4]} teeth" + """,
   a pin standing out of its face: `crank_wheel` right, `crank_wheel_L` left, the pin pointing out). Going forward
   from the ear at the rear: idler 1 is just under the rim, idler 2 beside it, idler 3 below and in front of
   idler 2, the crank wheel straight below idler 3, in the lowest hole. Part 6 shows them.

**All four pins go in now.** Once the floor is in, its arms lie across three of the four holes, and no pin can be
put in from inside.

<p class="check">Each sleeve's head is down on its pin's side: the sleeve cannot be turned or rocked with a finger.</p>
<p class="check">Each gear spins freely at a flick and rattles a little on its sleeve (0.3 mm of play).</p>
<p class="check">Turning one turns the next with no tight spot. If a pair binds, loosen one sleeve, ease the gears
apart a hair, and tighten again: the holes leave 0.1 mm for that.</p>
</div>

<div class="keep" markdown="1">

### B. The floor and its arms

![the turntable, screwed on from under the floor](table_screw.png)

1 the turntable's stem (the turntable lies under the floor, top down) &nbsp; 2 floor, underside up &nbsp; 3 cap &nbsp; 4 M3 x 6

The turntable goes on first: its screw cannot be reached once the floor is in the box.

1. Lay the turntable top down, stem up. Lower the floor onto it **underside up** (the round recess up), the stem
   through the hole.
2. Drop a cap into the recess, onto the stem's end (the one that printed with the floor; no one sees it).
   An **M3 x 6** through the cap into the stem: snug, then stop.

<p class="check">The turntable turns by a finger and lifts a hair (""" + f"{M['table_play']}" + """ mm) off the floor. The screw's head
stands """ + f"{box.HEAD_UNDER:.0f}" + """ mm out of the floor's underside, less than the pads the floor rests on (""" + f"{M['pad']}" + """ mm).</p>
</div>

<div class="keep" markdown="1">

![one side's arms and their coupling bar, from the wall's side](bar_on_arms.png)

1 rear arm &nbsp; 2 front arm &nbsp; 3 coupling bar, its two pegs toward the arms

Each arm is an L: a long leg to the floor's pin and a short one, the lug, with a hole at its end. The coupling bar
joins the two lugs of a side. It is what keeps the floor level: without it the floor tips forward at half height.

3. Stand the floor the right way up, turntable up. Put a rear arm (flat, a ring round its big eye on one face and
   a cone-shaped seat on the other) on each of the two **long** pins, its long leg pointing to the floor's front
   (the end away from the long pins): the seat faces the floor and the lug points up. Each of the two rear arms
   does both on one side only.
4. Put a front arm (tall hub) on each of the two **short** pins, its long leg pointing forward too: the hub points
   away from the floor, the lug up. Each fits one side only, too.

<p class="check">Hold the floor up by its middle: each arm hangs straight down and swings when flicked. One that
stays where you put it is too tight on the floor's pin; one that flops sideways is too loose.</p>

The floor's pins are round below and have a ridge on top: that is how they are meant to be (they print with
the ridge on the plate). If the arms are tight or loose, try the **strip of three eyes** that printed with the arms on a pin of the floor: its
eyes are """ + ", ".join(str(v) for v in M["eye_strip"]) + """ mm, the smallest at the end with the cut corner (the arms' are """ + f"{M['eye']}" + """). Tell me
which one swings freely without rattling.

![the arms held on the floor by their assembly pins](arms_pinned.png)

1 floor &nbsp; 2 rear arm &nbsp; 3 front arm &nbsp; 4 assembly pin (a piece of filament)

5. Cut four pieces of filament, """ + f"{M['lock'][2]:.0f}" + """ mm long, and straighten them between your fingers. Bend the last 10 mm
   of each over: that is its handle, and it stops the piece falling through.
6. One arm at a time: swing the arm forward and up, about 40 degrees, until the small hole across its tip stands
   upright over the hole in the floor's pin. Push a filament down through tip and pin until its handle rests on the arm.

<p class="check">All four arms point forward and up, side by side, and none comes off its pin when you pull on
it. They are loose in their pins by a few degrees: that is meant, and helps in step 9.</p>

7. On each side, lay a coupling bar across the two lugs from outside: its pegs go through the lugs' holes, toward
   the floor, and its thin end lies on the rear arm's thin lug.

<p class="check">Each bar lies flat on both lugs.</p>
</div>

<div class="keep" markdown="1">

![the lift, seen from inside the box](lift_inside.png)

1 floor &nbsp; 2 rear arm &nbsp; 3 front arm &nbsp; 4 coupling bar &nbsp; 5 pivot pin &nbsp; 6 shaft

8. Pick the whole lift up with both hands, a thumb and finger pinching each bar onto its lugs, and lower it into
   the box, long pins toward the rail, until the floor sits on the four pads. Let go: between the walls the bars
   cannot come off (the wall is """ + f"{M['arm_gap'][2]}" + """ mm behind them), and the filaments hold the arms.
9. Slide the floor toward the rail or away from it, and lift it a millimetre or two, until a rear arm's big eye is
   over its hole in the wall. From inside, push a pivot pin through the eye into the wall until it stops. Then the
   other side's.
10. From inside, push a shaft through each front arm's hub into the wall. **The line on its head lies over its
    flat**, and the hub's flat is on the side of the arm's long end: turn the shaft so the line runs across the arm,
    on that side, before you push. It goes in by hand; if it stops short, the flats are not lined up.

<p class="check">Each shaft's head sits down in its seat, <b>under</b> the arm's face, its line across the arm and
toward the arm's long end.</p>
<p class="check">Outside: each pivot pin's end is just inside its hole (0.4 mm), and each shaft stands
""" + f"{box.SHAFT_OUT:.1f}" + """ mm out of the wall.</p>
</div>

<div class="keep" markdown="1">

![the lift, outside](lift_outside.png)

1 cap &nbsp; 2 M3 x 6 &nbsp; 3 spacer &nbsp; 4 crank &nbsp; 5 cap &nbsp; 6 M3 x 10

11. Outside, on each pivot pin: a cap and an **M3 x 6** (not a x 10: it is longer than the pin's hole is deep, and
    stops before the cap is down; a x 8 has only 0.6 mm to spare). Hold the pin from inside with the screwdriver in its slot. Tight: this pin does
    not turn.

<p class="check">The cap is hard against the wall and cannot be turned with a finger.</p>
<p class="check">Inside, each pivot pin's head lies <b>under</b> the rear arm's face, about """ + f"{M['head_under'] - M['wall_play']:.1f} to {M['head_under']}" + """ mm: a
fingernail drawn across the arm does not catch on it.</p>

12. Outside, on each shaft: the spacer, then the crank on the shaft's flat with its pin pointing out (`crank` on
    the right, `crank_L` on the left), then a cap and an M3 x 10. The screw stops on the shaft's end, so the
    crank keeps a little play.
13. **Pull the four filaments out**, straight up by their handles.

<p class="check">Four filaments are on the bench. The floor will not rise with one left in.</p>

<p class="check">Lift the floor by hand from the middle: it rises """ + f"{rise:.0f} mm" + """ to the rim, stays level, and swings
about """ + f"{q['sway_mm']:.0f} mm" + """ toward the rail and back on the way. Let go: it falls back freely.</p>
<p class="check">Press down on the floor's front edge at half height: it gives about a millimetre and no more.</p>
<p class="check">Both cranks turn together as it rises. No arm or bar touches another, a pin or the wall.</p>
</div>

<div class="keep" markdown="1">

### C. The crank wheels and the rods

![the crank wheel and the rod](crank_and_rod.png)

1 gear pin, 2 crank wheel, 3 sleeve (on already, from part A) &nbsp; 4 rod &nbsp; 5, 6 caps

1. Floor down. The crank wheel is on already, from part A: flick it, and it spins on its sleeve.
2. Turn the crank wheel until the rod reaches from its pin to the crank's pin, and drop the rod onto both. The rod
   reaches in **two** places of the wheel, and only one is right: the wheel's pin **below the wheel's middle and
   toward the front**, the rod standing nearly upright from it to the crank's pin. In the other place the pin is
   above the middle and toward the rear, and the rod lies nearly flat.
3. A cap and an M3 x 10 on each of the two pins.

![the rod's two places](rod_two_ways.png)

The right side from outside, the floor down: 1 crank wheel &nbsp; 2 its pin &nbsp; 3 rod &nbsp; 4 crank on the shaft.
The left side is this picture mirrored, its front to the left.

<p class="check">On both sides the wheel's pin is below the wheel's middle and the rod stands nearly upright.</p>

<p class="check">Each rod drops onto its two pins without pushing, and swings freely on either one with its screw snug.</p>

<p class="check">Turn idler 1 by hand, top toward the front: the floor rises. Near the top the rod lines up with the crank
wheel's centre, and just past that the floor settles """ + f"{q['settle_mm']:.1f} mm" + """ and stays up by itself.</p>
<p class="check">Turn it back: the floor comes down. Both sides do the same.</p>
</div>
"""
    tail = f"""
<div class="keep" markdown="1">

### D. The flower and the mirror in the lid

![the flower and the mirror in the lid](mirror_in_lid.png)

1 the lid, top down &nbsp; 2 the flower, face down &nbsp; 3 the mirror &nbsp; 4 the frame, bosses up &nbsp; 5 M3 x 8

1. Lay the lid top down on a cloth.
2. Press **flower 2** into its hole from inside, face down, with a thumb: it is the one that fitted the brown lid
   (23 December). If it will not go into the Wood lid, try 3; if it is loose, 1. It goes in five ways, all the
   same. Push until its flange is down in its step.
3. Lay the mirror in its pocket, the reflecting side and its bevel up.
4. Lay the frame over it, bosses up. It fits one way: its two cut-back corners go to the lid's notched end.
5. Put in the four **M3 x 8**, each a little at a time, until the frame is down. Snug, not hard: it is glass, and
   Wood PLA is weaker than plain.

<p class="check">After step 2, a fingernail drawn across the flange does not catch: it is level with the pocket's
floor, or just under. The mirror must lie flat over it.</p>
<p class="check">The frame lies just under flush with the lid. If it stands proud, do not tighten it down onto the
glass: take it off and tell me.</p>
<p class="check">The bevel shows about equally wide on all four sides.</p>
<p class="check">Turn the lid over. The flower stands about {SH['flower_up']} mm off the lid, evenly all round. Pressed
with a finger it gives {give:.1f} mm at most and no further: the mirror is behind it. If it moves by itself, tell me:
a snugger flower takes {slices['box_flower']['time_s'] / 60:.0f} minutes to print.</p>
<p class="check">Shake the lid gently: the mirror does not rattle. If it does, take the frame off and lay a piece of
card behind the mirror, clear of the flower.</p>
</div>

<div class="keep" markdown="1">

### E. The lid onto the box

![the lid's right rear corner](lid_and_hinge.png)

1 lid &nbsp; 2 quadrant &nbsp; 3 M3 x 12 &nbsp; 4 hinge stud &nbsp; 5 M3 x 16 &nbsp; 6 hinge nut

1. Screw a quadrant to each edge of the lid with two **M3 x 12** through its strap (`quadrant` right, `quadrant_L`
   left): teeth hanging down, at the notched end of the lid. Not an M3 x 16: the holes in the lid's edge are
   {M['strap_pilot']:.0f} mm deep, and it stops on the hole's end before its head is down.
2. Drop a hinge nut into the pocket at each end of the rail, just inside each ear.
3. Floor down: **press it down** until the turntable's top is {table_shut:.0f} mm above the box's inside floor, by the ruler
   (tight arms can hold it higher, and the lid then goes on a tooth out). Lower the lid flat onto the box so each
   quadrant's hub lines up with its ear and its teeth drop into idler 1. If the teeth land tip to tip, lift the
   floor a millimetre or two and try again.
4. Push a hinge stud through each quadrant and ear, and screw it into the nut with an **M3 x 16**. Tight.

<p class="check">Hold the lid shut, flat on the rim all round: the turntable's top is {table_shut:.0f} mm above the box's inside
floor. If it is about {table_tooth:.0f} mm, the lid is one tooth out: take the hinge studs out, lift the lid, press the floor
down and put it on again. (On the stand-in, whose bottom is thinner, {table_shut + thinner:.0f} and {table_tooth + thinner:.0f} mm.)</p>
<p class="check">Open the lid: the floor rises with it. The lid stops against the two posts on the rail at about
{box_['lid_open']:.0f} degrees.</p>
</div>

<div class="keep" markdown="1">

## 4. The tests

Do them empty first, then with the turtle on the turntable, facing the front, not yet taped.

| | test | expect | found |
|---|---|---|---|
| T1 | Open the lid fully and let go. | It stays open. A light push shuts it. | |
| T2 | Lid open: the turntable's top against the rim, with a ruler across the box. | Level with the rim, within 1 mm, front and back. | |
| T3 | Hook the kitchen scale under the lid's front edge and lift slowly. | About {force_g:.0f} g at most, with the turtle on (friction will add some). | |
| T4 | Turtle in: shut the lid slowly. | It shuts flat on the rim and touches nothing: the top of the turtle's head is {P.HEAD_ROOM:.0f} mm below the lid's underside. | |
| T5 | Open slowly, watching the tail and the rail. | The tail passes the rail with about {q['wall_gap_mm']:.0f} mm to spare; the lid never touches the turtle. | |
| T6 | Open and shut ten times. | No tooth skips, nothing loosens, the lid shuts flat each time. | |
| T7 | Measure the turtle: across its widest, and nose to tail. | {P.TURTLE['w']:.1f} and {P.TURTLE['d']:.1f} mm (the file's sizes, grown as its height came out). | |
| T8 | Turtle on: open slowly and stop when the floor is half-way up. | The floor is level: its front edge at most {level['drop_max'] + 0.5:.1f} mm lower than its rear. It does not tip, and goes on up when the lid does. | |
| W1 | Lid shut: look along the rim, and at the gap to the rail. | The lid lies flat on the rim all round; the gap is even. | |
| W2 | A thumb in the notch, under the lid's front edge. | The lid lifts without a fingernail. | |
| W3 | Open slowly with the turtle in, watching the mirror's frame and its screws. | Nothing comes nearer the turtle than about {gap:.0f} mm. | |
| W4 | Sit in front of the open box. | The turtle's back shows in the mirror. | |
| W5 | Read the front. | The words are whole and sit level between the two lines. | |
| W6 | Look at the lid's top. | The plate's texture all over, the border line whole, the flower green and standing evenly. | |

Tell me what you find, and anything that binds, rattles too much or looks wrong.
</div>

<div class="keep" markdown="1">

## 5. The turtle, last

After the tests, the turtle is taped to the turntable (21 December: "Tape for the turtle"), so it stays put when
the box is carried or tipped. **Untried**: no word yet on how it holds.

1. Open the lid. Stand the turtle on the turntable, facing the front, and centre it, looking straight down: the
   same sliver of the turntable shows on its left and right, and its nose and tail stand out over the turntable's
   edge by the same amount.
2. Lift it off. Stick two strips of the tape, about {strip} mm long, side by side across the middle of its base.
   Keep them 5 mm or more inside the base's edge all round (it touches the turntable over about {base['across']:.0f} mm
   across): the tape holds the turtle {P.TAPE} mm off the turntable, and set back like that the gap is a shadow.
3. Peel the tape's backing. Set the turtle down where it stood in step 1 and press it down for ten seconds.

<p class="check">Shut the lid and hold it shut. Turn the box onto each of its four sides and back. Open it: the turtle stands where it stood.</p>
<p class="check">The turntable still turns by a finger, and the turtle with it. Then W3 once more: nothing comes
nearer the turtle than about {gap:.0f} mm.</p>

The tape is the one you have, {P.TAPE} mm thick (23 December). It lifts the turtle by that, out of the {P.HEAD_ROOM:.0f} mm
above its head: {P.HEAD_ROOM - P.TAPE:.2f} mm are left with the lid shut, and 3 is the least I allow. If it lets go, tell me
before reaching for a thicker tape.
</div>

<div class="keep" markdown="1">

## 6. Which gear goes where

![side view](../views/section_gears.png)
</div>

## 7. What was found, and what is untried

| day | found | so |
|---|---|---|
| 21 December | The stand-in, first run: "without the Turtle the box lifts the floor okay. With the turtle, the floor tilts to the front and gets stuck." | A coupling bar joins each side's two arms and holds the floor level. |
| 21 December | "Most of the screw holes are too loose" (3.0 mm). | {M['pilot']} mm, which the gauge showed to hold. |
| 21 December | A shaft would not go home in its hub: "the flats were not aligned." | A line on the shaft's head, over its flat. |
| 22 December | The gauge: screws, {found('G1')}; {found('G3')}; {found('G4')}; {found('G5')}. | The lid prints top down, and the flower became a part of its own. |
| 22 December | "The pin head catches on the arm stopping the lid from opening." | The pivot pins' screws were too long to pull the cap down: shorter. Heads lie {M['head_under']} mm under the arm's face. |
| 22 December | "The arms are still too tight on the floor pins. The largest of the 3 eyes is even a bit tight." Then: "Trimming worked." | The pins print lying and slumped onto the plate: each has a roof on that side now. |
| 22 December | "The arm still comes off the floor pins as I manipulate floor to align." An hour lost. | An assembly pin of filament through each arm's tip and its pin (part B). |
| 22 and 23 December | The screw holes along the pins: "too tight" at {M['pilot']} mm, "still a bit tight" at 2.85. | {M['pilot_pin']} mm. |
| 23 December | "The holes in the 2 rods are too tight" ({M['hole']} mm, the fit of a pin pushed into a wall). | {M['rod_eye']} mm, the strip's middle eye, which you found good. |
| 23 December | "The rod can reach both pins in two different positions." | Part C, step 2, and its picture. |
| 23 December | "The x 10 bottomed out at the gears." | Every screw stops {M['screw_spare']:.0f} mm short of its hole's end: the gears' sleeves M3 x 8, the pivot pins' caps and the turntable's stem M3 x 6, the frame M3 x 8. |
| 23 December | The box and lid in brown: "they both lifted from the plate a bit"; "the glass fits nicely and the flower (#2) fits good." | Brim, plate at 65, side fan off, three solid layers under the pocket. The brown ran short: Wood. |
| 24 December | The box, the lid and the frame in Wood, on one plate: "Brim is there, bed at 65, aux fan off. Print complete, fit and finish are great!" | |
| 24 December | "Step C.1, the arm blocks the gear pin hole." The sheet had left the crank wheel's pin for after the floor. | The crank wheel goes on in part A, with the idlers. The lift came out once for it. |
| 24 December | "A M3 x 16 in the lid is too long." | The straps' screws into the lid's edge are M3 x 12; the picture at that step named only the hinge's M3 x 16, and shows both now. Then: "The M3 x 16 was a red herring." Nothing was wrong at the hinge. |
| 24 December | "Assembled and working nicely." His two photos: the box shut, and open with the turtle up on its turntable and its back in the mirror. | |

**As built, 24 December:** the box is assembled and "working nicely", by your word and your photos, with the
turtle on. That is the first run of the coupling bars in the Wood box, of the roofed pins, the assembly pins and the
shorter screws, and of the Wood's holes with their pins, screws, glass and flower in them.

**No reading yet:** the tests of part 4 one by one (T1 to T8, W1 to W6), among them the lid staying open by itself
and shutting flat; whether the pins and cranks in the box are the prints of 23 December ({M['pilot_pin']} mm screw holes,
{M['rod_eye']} mm rods) or the ones before; the tape under the turtle, and how the box takes being carried.
"""
    write("BUILD_SHEET", "Turtle box: the build sheet", head + middle + tail)
    for old in ("BOX_SHEET.md", "BOX_SHEET.html"):          # the box's own sheet, until 24 December
        (OUT / old).unlink(missing_ok=True)


if __name__ == "__main__":
    build()
