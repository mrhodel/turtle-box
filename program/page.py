"""export/concepts.html: the three concepts, their numbers and my pick, for Mike to choose from.

    .venv/bin/python page.py     (after linkage.py and views.py)

Published as a private Artifact from export/ (concepts.html as index.html, views/*.png beside it).
"""

import html
import json
import pathlib

import box as drawn
import linkage as L
import params as P

HERE = pathlib.Path(__file__).parent
OUT = HERE / "export" / "concepts.html"

MIRRORS = [   # prices as the shops' listings showed them on 2026-12-19: Mike checks before buying
    ("Glass, 4 in (101.6 mm) square, 3 mm, bevelled edge", "Plymor, pack of 2", "$13.64", "Walmart",
     "https://www.walmart.com/ip/Plymor-4-Square-3mm-Thick-Beveled-Glass-Mirror-Pack-of-6/928616852",
     "Drops into a square pocket as it comes. The link opens the pack of 6 ($24.09); the pack of 2 is a size option "
     "on the same listing. Heavier, and it is glass."),
    ("Acrylic mirror sheet, 12 x 12 in, 1/8 in (3 mm)", "Falken Design", "$16.88", "Home Depot",
     "https://homedepot.com/p/Falken-Design-12-in-x-12-in-x-0-125-in-Thick-Acrylic-Mirror-Silver-Sheet-Falken-Design-ACRYLIC-MIR-S-1-8-1212/308669957",
     "Scored and snapped to the lid's own size (up to 104 x 120 mm fits), so more of the turtle shows. Light and "
     "unbreakable; scratches if rubbed."),
]

CONCEPTS = {
    "gears": {
        "title": "Gears", "tag": "chosen",
        "lead": "On each side a toothed quadrant on the lid turns three idlers and a crank wheel. The wheel's pin "
                "drives a short rod to a crank on the front lift arm's shaft, which goes through the wall.",
        "points": [
            "Five toothed parts a side, one more than the first sketch: the quadrant (26 teeth' worth of arc), idlers "
            "of 18, 26 and 16 teeth, and a 24-tooth crank wheel. Two are spoked. The teeth are 3.4 mm deep, easy to "
            "print and to see.",
            "The lid holds itself open, with no catch. Five degrees before the lid's stop the rod passes the "
            "crank wheel's centre line; from there the floor's weight turns the lid open, against two small posts on "
            "the rail. The floor settles {settle:.1f} mm as it does.",
            "Nothing passes the rear face. The lid hangs on its two quadrants, which pivot on studs through small "
            "ears on the side walls, {hinge_y:.1f} mm in from the back. A fixed rail across the rear of the top "
            "covers the slot the floor's sway leaves behind it: {slot:.1f} mm of it remains.",
            "The lid opens to {lid_open:.0f} degrees, the angle at which a seated eye sees most of the shell in the "
            "mirror.",
            "Every gear turns on a sleeve, clamped to the wall by a pin from inside and one screw. Over the gears' "
            "screw heads the box is {over_gears:.0f} mm wide.",
            "Inside, the two lift arms on each side run in two layers, one beside the other: in one layer they "
            "would cross. That made the box {width:.0f} mm wide. A coupling bar joins the two arms of a side and "
            "keeps the floor level (added 21 December, after the trial's floor tipped under the turtle).",
            "The colours: black gears, pins, arms, floor and turntable, white caps, the box and lid in Wood PLA "
            "(23 December, the brown having run short), the flower in the shell's dark green. 27 different parts, all drawn, all checked to print "
            "without support and to clear each other through the lid's whole swing.",
        ],
    },
    "rods": {
        "title": "Side rods", "tag": "not chosen",
        "lead": "A pin in each edge of the lid drives a rod down the outside of the box to a small crank on the rear "
                "lift arm's shaft.",
        "points": [
            "Its toggle, which holds the lid open by geometry, is now part of the gear design.",
        ],
    },
    "chest": {
        "title": "Chest", "tag": "fallback",
        "lead": "A tall lid holds the turtle's top half, so the floor only rises {travel:.0f} mm. One stay a side, "
                "inside, runs from a lug in the lid to the floor's rear pin.",
        "points": [
            "Fewest parts (8 moving) and nothing on show. Still the fallback if the gears' trial goes badly.",
        ],
    },
}

ROWS = [
    ("Outside, shut (wide x deep x tall)", lambda s: "{} x {} x {} mm".format(*[round(v) for v in s["outside_mm"]])),
    ("Floor rises", lambda s: f"{s['travel_mm']:.0f} mm"),
    ("Sways rearward on the way", lambda s: f"{s['sway_mm']:.0f} mm"),
    ("Lid opens to", lambda s: f"{s['lid_open_deg']:.0f}\N{DEGREE SIGN}"),
    ("Closest the turtle comes to the lid", lambda s: f"{s['lid_gap_mm']:.1f} mm (at {s['lid_gap_at_deg']:.0f}\N{DEGREE SIGN})"),
    ("Hand's force at the lid's edge, most", lambda s: f"{s['hand_max_n']:.1f} N"),
    ("Lid open, hands off", lambda s: "stays open" if s["hold_nm"] <= 0 else f"falls shut: needs a {s['catch_n']:.2f} N catch"),
    ("Floor risen by half lid", lambda s: f"{s['rise_at_half_lid_mm']:.0f} mm"),
    ("Shell's back seen in the mirror, seated", lambda s: f"{s['seen_seated'] * 100:.0f} %"),
    ("Moving printed parts", None),
]
PARTS = {"rods": "10", "gears": "18, on 20 pins and sleeves", "chest": "8"}

CSS = """
:root {
  /* layout: one reading column, drawings on white plates wider than the text */
  --paper: #f4f6f5; --plate: #ffffff; --ink: #1f2a2b; --muted: #5b6a6b; --line: #d3dbd9;
  --accent: #0b7a83; --accent-soft: #dff0f0;
  --display: "Bricolage Grotesque", "Segoe UI", system-ui, sans-serif;
  --body: "IBM Plex Sans", "Segoe UI", system-ui, sans-serif;
  color-scheme: light;
}
* { box-sizing: border-box; }
html { background: var(--paper); }
body { margin: 0; background: var(--paper); color: var(--ink); font: 16px/1.55 var(--body); }
main { max-width: 1080px; margin: 0 auto; padding: 32px 20px 72px; display: flex; flex-direction: column; gap: 44px; }
header p, section > p, section > ul, section > ol, .text { max-width: 68ch; }
h1 { font: 600 2.1rem/1.15 var(--display); margin: 0 0 10px; text-wrap: balance; }
h2 { font: 600 1.45rem/1.2 var(--display); margin: 0 0 10px; text-wrap: balance; }
h3 { font: 600 1.08rem/1.25 var(--display); margin: 0 0 6px; }
p { margin: 0 0 10px; }
ul, ol { margin: 0; padding-left: 1.2em; display: flex; flex-direction: column; gap: 6px; }
a { color: var(--accent); }
a:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.lede { font-size: 1.1rem; }
.note { color: var(--muted); font-size: 0.93rem; }
.tag { display: inline-block; font: 600 0.74rem/1 var(--body); letter-spacing: 0.04em; text-transform: uppercase;
       padding: 4px 8px; border-radius: 4px; background: var(--accent); color: #fff; vertical-align: middle;
       margin-left: 8px; }
.tag.quiet { background: var(--accent-soft); color: var(--accent); }
figure { margin: 14px 0 0; background: var(--plate); border: 1px solid var(--line); border-radius: 6px; padding: 10px;
         overflow-x: auto; }
figure img { display: block; max-width: 100%; height: auto; margin: 0 auto; }
figure.wide img { min-width: 720px; }
figcaption { color: var(--muted); font-size: 0.9rem; padding: 8px 4px 2px; max-width: 80ch; }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; margin-top: 14px; }
.fact { background: var(--plate); border: 1px solid var(--line); border-radius: 6px; padding: 12px 14px; }
.fact b { display: block; font: 600 1.35rem/1.2 var(--display); font-variant-numeric: tabular-nums; }
.fact span { color: var(--muted); font-size: 0.9rem; }
.concept { border-top: 2px solid var(--ink); padding-top: 18px; }
.tablewrap { overflow-x: auto; margin-top: 12px; }
table { border-collapse: collapse; width: 100%; min-width: 640px; background: var(--plate); font-variant-numeric: tabular-nums; }
th, td { text-align: left; padding: 9px 12px; border-bottom: 1px solid var(--line); vertical-align: top; }
thead th { font: 600 0.95rem var(--display); border-bottom: 2px solid var(--ink); }
td.pick, th.pick { background: var(--accent-soft); }
.ask { background: var(--plate); border: 1px solid var(--line); border-left: 4px solid var(--accent); border-radius: 6px;
       padding: 16px 18px; }
"""


def esc(t):
    return html.escape(t, quote=False)


def build():
    import math
    data = json.loads(L.OUT.read_text())
    box, chest = P.geared(), P.chest()
    t = P.TURTLE
    a = math.radians(chest["lid_open"])
    corners = [(0, chest["rim"]), (0, chest["height"]), (chest["depth"], chest["height"]), (chest["depth"], chest["rim"])]
    extra = {"lid_back": -min(L.rot(c, chest["hinge"], a)[0] for c in corners), "hinge_y": box["hinge"][0],
             "slot": box["plate_rear"] - box["rail"], "over_gears": box["width"] + 2 * 19.4, "width": box["width"],
             "settle": data["gears"]["settle_mm"]}
    slices = json.loads((HERE / "export" / "print" / "slices.json").read_text())
    trial = {k: v for k, v in slices.items() if k in drawn.TRIAL_JOBS}
    own = {k: v for k, v in slices.items() if k in drawn.BOX_JOBS}
    hours, grams = sum(v["time_s"] for v in trial.values()) / 3600, sum(v["grams"] for v in trial.values())
    w_hours, w_grams = sum(v["time_s"] for v in own.values()) / 3600, sum(v["grams"] for v in own.values())
    SH = P.SHELL
    pocket = P.MIRROR[0] + 2 * SH["mirror_play"]
    own_rows = "\n".join(
        f"<tr><td><code>{k}_H3C.3mf</code></td><td>{', '.join(v['copies'])}</td><td class=\"num\">{v['time_s'] / 3600:.1f} h</td>"
        f"<td class=\"num\">{v['grams']:.0f} g</td></tr>" for k, v in own.items())
    g = data["gears"]
    level = L.level(box)

    out = [f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Turtle box concepts</title>
<meta name="claude:search" content="The design of a 3D-printed gift box whose floor lifts a printed turtle figure as the lid opens, driven by a train of gears on each side, with a mirror inside the lid. Shows shaded pictures and side-view drawings of the chosen gear mechanism at three lid angles, its computed numbers, the box as drawn for printing with a green flower set into its lid, the mirror's sight lines, carving options, and the two concepts not chosen. A design review page, like a concept sheet or options paper.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600&family=IBM+Plex+Sans:wght@400;600&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body>
<main>
<header>
<h1>Turtle box: the gear design</h1>
<p class="lede">You chose gears, the plain carving with an inscription on the front and the glass mirror; and, on
21 December, the colours: black for the gears, pins and arms, white for the caps, brown for the rest, the flower
still in the shell's dark green, and no Wood filament. On 23 December the brown ran short: the box and the lid are
Bambu PLA Wood now, and the floor and the turntable black. This is the design as now drawn, down to its printable parts,
in those colours. The trial of the mechanism was printed and put together on 21 December: empty, its floor rose;
with the turtle on, the floor tipped forward and stuck. New arms with a coupling bar went on, on 22 December, and
the front arm then caught on the head of the rear arm's pivot pin, so the lid stopped part open. Two faults of the
drawing: that pin's screw was longer than its hole, so it never held the pin against the wall, and the pins' heads
were drawn flush. The screw is an M3 x 6 now, and the heads lie {P.MECH['head_under']} mm under the arms' faces; that is not tried
yet. The lid also sprang back 10 mm when shut, with an even drag all the way: the arms are tight on the floor's pins,
and stayed tight whatever the size of their eyes, up to 6.5 mm. So it is the pins: they print lying on the plate,
and a round one slumps there into two shoulders outside its 6 mm. Each pin now has a 45 degree roof on that side
(its top, in the box), inside the 6 mm; the arms keep their {P.MECH['eye']} mm eyes. Trimming the old pins' shoulders off by hand cured them (22 December); a
floor printed with the new pins is not tried yet. With eyes that run free, the arms then fell off the floor's pins
while the lift went into the box: nothing held them on until the walls and shafts did. Each arm's tip and each
floor pin now has a small hole, in line with the lid shut; a piece of filament dropped through holds the arm on
while the lift goes in, and is pulled out after. Not tried yet. The box itself and its lid are drawn and sliced, not printed.</p>
<div class="facts">
<div class="fact"><b>{t['h']:.0f} mm tall, {t['mass'] * 1000:.0f} g</b><span>the turtle, as you measured it: 2.5 % over its file. Its width and length are taken as grown the same ({t['w']:.1f} x {t['d']:.1f} mm) until measured.</span></div>
<div class="fact"><b>{box['width']:.0f} x {box['depth']:.0f} x {box['height']:.0f} mm</b><span>the box, shut (wide, deep, tall); {extra['over_gears']:.0f} mm wide over the gears</span></div>
<div class="fact"><b>{box['travel']:.0f} mm</b><span>the floor's rise: the turtle's feet come level with the rim</span></div>
<div class="fact"><b>5 gears a side</b><span>quadrant, three idlers, crank wheel; then a rod and a crank</span></div>
</div>
</header>
"""]

    def concept(name, heading):
        cdef, s = CONCEPTS[name], data[name]
        fmt = dict(rise_half=s["rise_at_half_lid_mm"], travel=s["travel_mm"], catch=s["catch_n"],
                   lid_open=s["lid_open_deg"], **extra)
        tag = f'<span class="tag{"" if cdef["tag"] == "chosen" else " quiet"}">{cdef["tag"]}</span>' if cdef["tag"] else ""
        pts = "\n".join(f"<li>{esc(p.format(**fmt))}</li>" for p in cdef["points"])
        return f"""<section class="concept">
<{heading}>{cdef['title']}{tag}</{heading}>
<p>{esc(cdef['lead'].format(**fmt))}</p>
<figure class="wide"><img src="views/render_{name}.png" alt="{cdef['title']}: the box shut, half open and open, with the turtle risen and its back in the mirror" width="1500">
<figcaption>Shut, half open, open. The turtle is drawn from its file, in its own colours; the mirror shows its true reflection from this viewpoint.</figcaption></figure>
<figure class="wide"><img src="views/section_{name}.png" alt="{cdef['title']}: side view at three lid angles" width="1980">
<figcaption>Side view, front to the right. Pale arms are inside the wall; solid parts are outside it.</figcaption></figure>
<ul class="text" style="margin-top:14px">
{pts}
</ul>
</section>
"""

    out.append(concept("gears", "h2"))
    out.append(f"""<section>
<h2>The box itself, as drawn for printing</h2>
<p>The box and its lid, in Bambu PLA Wood since 23 December: printed in brown that day, both lifted from the
plate a little and the brown ran short. The glass fitted its pocket and the middle flower its hole. The floor and the
turntable are black; the mirror's frame is Wood like the lid. No fit has been tried in Wood, so the lid prints first, as the
Wood's gauge. On 22 December, with the gauge in hand, you chose the plate's texture
for the lid's top, so the lid prints top down and the flower is a part of its own, in the dark green of the one on
the turtle's shell. These are the parts as they will print, in their colours, not a sketch.</p>
<figure class="wide"><img src="views/box.png" alt="The Wood box shut, with black gears and white caps on its side, with the border and the green flower on its lid and the inscription on its front; and open, the turtle risen and its back in the framed mirror" width="1500">
<figcaption>The printable parts, shut and open. The turtle is drawn from its file; the mirror shows its true reflection from this viewpoint.</figcaption></figure>
<ul class="text" style="margin-top:14px">
<li><b>Why the flower cannot print in a lid lying top down:</b> its green is not a spool. The turtle's file mixes
it on the printer from yellow and black, in alternating 0.1 mm sublayers, but the first layer on the plate is one
whole layer of a single filament (sliced and read from the G-code: yellow). In the lid's face it would be yellow.</li>
<li><b>The flower</b> is one solid five-petal shape, {2 * SH['flower'][2] - 1:.0f} mm across, in the lid's front right corner,
printed by itself, face up, which is the green you found good on the gauge. It goes through a flower-shaped hole
in the lid from inside and stands {SH['flower_up']} mm off the lid's top, like the words off the front. A flange round
its back sits in a step in the mirror's pocket, and the mirror lies behind it: it cannot come out, and there is no
glue. It moved {SH['flower'][1] - 26:.1f} mm in from the front edge, so that all of it lies over the mirror.</li>
<li><b>Three flowers print together</b>, {SH['flower_fits'][0]}, {SH['flower_fits'][1]} and {SH['flower_fits'][2]} mm smaller than the hole all
round: a hole printed on the plate comes out a little small, by an amount only a print shows. You keep the
snuggest that goes in: flower 2, in the lid as built (24 December).</li>
<li><b>No supports any more:</b> top down, the mirror's pocket faces up. Every level face of the lid is a whole
number of layers above the plate.</li>
<li><b>The lid</b> has one carved border line. Its rear corners are cut back round the hinge ears, as in the trial.</li>
<li><b>The mirror</b> lies in a pocket in the lid's underside, {pocket:.1f} mm square, drawn to the glass as you
measured it. A frame of the lid's own Wood, let in just under flush, holds it by its edges with four M3 x 8 and shows
{P.MIRROR[0] - 2 * SH['lap']:.1f} mm of it: {P.MIRROR[0] - 2 * P.MIRROR_BEVEL:.1f} mm of flat mirror and
{P.MIRROR_BEVEL - SH['lap']:.1f} mm of its bevel all round. The frame's edge lies on the bevel, where the glass is
thinner ({P.MIRROR_EDGE} mm at its very edge, as you measured), so the pocket is {SH['mirror_deep']:.1f} mm deep, not the
glass's whole {P.MIRROR_T} mm. Each screw stands on a small boss so that its tip stops under the lid's top.</li>
<li><b>The front</b> carries the inscription, raised {SH['text_up']} mm, between two carved lines. It is in DejaVu Serif Bold
Italic: the regular weight on the earlier drawing has strokes thinner than one printed line. There is a thumb notch
under the lid's front edge: the lid is flush with the front, and needs somewhere to be lifted from.</li>
<li><b>The walls</b> are {P.WALL:.0f} mm, the bottom {P.BASE:.0f} mm, with the same holes, seats and rail as the trial's stand-in.</li>
<li><b>The fits are the trial's</b>, found in brown plain PLA. The box, the lid and the frame were printed in Wood
on 24 December, all three on one plate, with a brim, the plate at 65 degrees and the side fan off: "Print complete,
fit and finish are great!"</li>
<li><b>The gauge, printed 22 December:</b> {P.MECH['pilot']} mm screw holes hold, upright and lying, so every screw hole
is {P.MECH['pilot']} now, but for those along the middle of a pin, which came out too tight at that, a bit tight at 2.85, and are
{P.MECH['pilot_pin']} (not tried yet); the line and the lettering look good; the green is good; and the
plate's texture won for the lid's top.</li>
</ul>
<div class="scroll"><table>
<thead><tr><th>project</th><th>prints</th><th class="num">time</th><th class="num">filament</th></tr></thead>
<tbody>
{own_rows}
</tbody></table></div>
<p class="note" style="margin-top:10px">{w_hours:.1f} hours and {w_grams:.0f} g in all, the gauge included (it is printed). The
flowers' project has black, yellow and their mix, and no brown: the gauge's arrangement. Checked in the drawing: every part is one body and prints as it lies, without supports; no two parts share
space at six lid angles; the turtle stays 5 mm or more from the lid, the frame and its screws through the whole swing.
The build sheet, one for the whole box, is <code>export/sheet/BUILD_SHEET.html</code>.</p>
</section>
""")
    out.append(f"""<section>
<h2>How the floor rises</h2>
<p>The floor has to rise {box['travel']:.0f} mm in a box about {box['rim']:.0f} mm deep inside, which leaves no room
under it for a rack or a scissor. So the floor hangs on two parallel arms each side, inside the walls, pivoted in
front of its pins. The arms swing through level, so
the floor moves {box['sway']:.0f} mm toward the rear on the way up and comes back: the turtle rises with a small
sway. It is up {g['rise_at_half_lid_mm']:.0f} mm by half lid and eases into place.</p>
<p>I had written here that parallel arms keep the floor level whatever the turtle's weight does. They do not, and
the trial showed it: at half height both arms lie level, in one line with the floor's pins, and there the rear arm
cannot stop the floor tipping forward. So each arm now has a short lug near its pivot, and a bar joins the two lugs
of a side. The bar holds the rear arm to the front arm's angle all the way up; by the sums the floor's front edge
then sits {level['drop_max']:.1f} mm low at most. Only the four arms change, and two bars are added. In the box as built, with the turtle on: &ldquo;Assembled and working nicely&rdquo; (24 December).</p>
</section>
""")

    order = ["gears", "rods", "chest"]
    head = "".join(f'<th class="{"pick" if n == "gears" else ""}">{CONCEPTS[n]["title"]}</th>' for n in order)
    body = []
    for label, f in ROWS:
        cells = "".join(f'<td class="{"pick" if n == "gears" else ""}">{esc(f(data[n]) if f else PARTS[n])}</td>' for n in order)
        body.append(f"<tr><th>{esc(label)}</th>{cells}</tr>")
    mass = (P.TURTLE["mass"] + P.MASS["floor"]) * 1000
    out.append(f"""<section>
<h2>The numbers</h2>
<div class="tablewrap"><table>
<thead><tr><th></th>{head}</tr></thead>
<tbody>
{chr(10).join(body)}
</tbody></table></div>
<p class="note" style="margin-top:10px">Computed in the side view only, with guessed masses: the turtle {P.TURTLE['mass'] * 1000:.0f} g,
the floor {P.MASS['floor'] * 1000:.0f} g ({mass:.0f} g lifted), the chosen box's lid {P.MASS['lid_geared'] * 1000:.0f} g with its glass ({P.mirror_mass() * 1000:.0f} g, from its size), the other flat lid {P.MASS['lid_flat'] * 1000:.0f} g, the chest's
{P.MASS['lid_chest'] * 1000:.0f} g. Friction is left out, and five gears a side will add some. 1 N is about the weight of 100 g. The closest
approach to the lid is the {P.HEAD_ROOM:.0f} mm of head room with the lid shut: once it starts to open, the lid always gains on the turtle.</p>
</section>

<section>
<h2>The mirror</h2>
<p>You chose the glass one, and measured it on 21 December: {P.MIRROR[0]} mm square, {P.MIRROR_T} mm thick, with a
bevel {P.MIRROR_BEVEL} mm wide round its face. It lies in a pocket in the lid's underside. Only the flat inside the
bevel, {P.MIRROR[0] - 2 * P.MIRROR_BEVEL:.1f} mm square, shows a true image, and the sums count only that. From a
chair, 400 mm away and 30 degrees above level, it shows about {g['seen_seated'] * 100:.0f} % of the outline of the turtle's back:
the top of the shell and the back of the head. The tail end, low down, stays hidden behind the shell itself.
Standing shows more ({g['seen_standing'] * 100:.0f} %).</p>
<figure><img src="views/mirror.png" alt="Sight lines from a seated eye to the mirror and on to the turtle's back" width="1170">
<figcaption>Red: the parts of the back a seated eye sees in the mirror. Grey: the parts it cannot.</figcaption></figure>
<div class="tablewrap" style="margin-top:14px"><table>
<thead><tr><th>Mirror</th><th>Maker</th><th>Price</th><th>Shop</th><th>Notes</th></tr></thead>
<tbody>
{chr(10).join(f'<tr><th>{esc(m[0])}</th><td>{esc(m[1])}</td><td>{esc(m[2])}</td><td><a href="{m[4]}">{esc(m[3])}</a></td><td>{esc(m[5])}</td></tr>' for m in MIRRORS[:1])}
</tbody></table></div>
<p class="note" style="margin-top:10px">Price as the listing showed it on 19 December 2026. You have the mirror
now; the lid's pocket is drawn to it, {pocket:.1f} mm square and {SH['mirror_deep']} mm deep.</p>
</section>

<section>
<h2>Carving</h2>
<p>You chose C, Plain: one border line on the lid and a small five-petal flower in its corner, the turtle's own, now
in the shell's dark green. On the front, raised {SH['text_up']} mm: "{' '.join(P.INSCRIPTION)}", on three lines. The box prints upright, so the
layers run round it like grain, and raised letters on an upright wall print without support.</p>
<figure class="wide"><img src="views/carving.png" alt="Three carving options: scrolls and flower, shell, and the chosen plain one with the green flower and the inscription" width="1980">
<figcaption>C is the one chosen, shown as it is drawn for printing: the lid stops short of the fixed rail at the rear, and the typeface is the one that prints. A and B are the earlier sketches. Each: the lid from above, and the front.</figcaption></figure>
</section>

<section>
<h2>Turning the turtle</h2>
<p>The turtle stands on a turntable on the floor. A stem under the turntable goes down through the floor, and a cap and one screw on its end, under the floor, keep it there: it turns but cannot lift off when the box is carried. The turtle itself is held on the turntable by thin double-sided tape under its base, put on last. For the 25th it turns by a finger. A wind-up drive can go
under it later, two ways: a bought music-box movement with a turning shaft (it plays as it turns), or a printed spring
and gear train. Both need about 25 mm under the floor that this box does not have, so either means a taller box. I
would decide that after Christmas, with the box in hand.</p>
</section>

<section>
<h2>The two not chosen</h2>
<p class="note">Kept for the record. The Chest stays the fallback.</p>
</section>
""")
    out.append(concept("rods", "h3"))
    out.append(concept("chest", "h3"))
    out.append(f"""<section class="ask">
<h2>Where it stands</h2>
<ol>
<li><b>The box is built</b> (24 December): the box, the lid and the mirror's frame in Wood, the rest in black and
white, put together from the one build sheet, <code>export/sheet/BUILD_SHEET.html</code>. Your words:
&ldquo;Assembled and working nicely.&rdquo;</li>
<li>One fault of the sheet was found on the way: it left the crank wheel's gear pin for after the lift, and the
front arm lies across that hole. The lift came out once; the sheet puts all four gear pins in first now, and the
drawing checks it.</li>
<li>No reading yet for the sheet's tests one by one (T1 to T8, W1 to W6), nor for the tape under the turtle.</li>
<li>The thumb drive for Jean: <code>export/drive</code>, with your note and your two photos of the finished box.</li>
<li>After Christmas, if wanted: a wind-up drive for the turntable.</li>
</ol>
</section>
</main>
</body>
</html>
""")
    OUT.write_text("".join(out))
    print("wrote", OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    build()
