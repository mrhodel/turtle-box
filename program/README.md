# TurtleBox

A gift box for a printed turtle: open the lid and the floor lifts the turtle out, with a mirror in the lid showing
its back. Wood PLA, with black gears and white caps, carved. Due 25 December 2026.

## Status (2026-12-25): **given to Jean on 24 December** (Mike: "Santa delivered the gift yesterday"), built and working, with the thumb drive. The project is done. The drive's pages are also on the web, for friends: https://mrhodel.github.io/turtle-box/ (public). What follows is the record

**The pages on the web (Mike, 2026-12-25):** "How should I share the drive content with friends that doesn't involve
unziping. Windows users, iPhone would be nice. Ideally I'd serve the page on my NAS." Not from the NAS: reaching it
from outside means a port or a tunnel into the machine that holds the photo library. GitHub Pages instead, free
from a public repository ("yes, go ahead").

- **`drive.py` writes `export/web/` too**: the drive's folder made for a web server. The start page is
  `index.html`; parts, program and photos (and the folders under them) each have a page listing their files, since
  a server shows no folder; every page asks search engines to leave it out (a request, not a lock); the build sheet
  gets a phone's width and a margin. Looked at 390 px wide; every link checked.
- **It is a repository of its own**, public: `github.com/mrhodel/turtle-box`, served at
  https://mrhodel.github.io/turtle-box/ . This repository stays private. `export/web/.git` is kept when the folder
  is made again. Its commits carry the GitHub no-reply address, not his own (`git config` of that clone: `user.name
  mrhodel`, `user.email 26873843+mrhodel@users.noreply.github.com`).
- **To send a change** (his go each time: it is public): `.venv/bin/python drive.py`, then in `export/web`:
  `git add -A`, `git commit`, `git push`. If the folder is lost: `git clone git@github.com:mrhodel/turtle-box.git
  export/web`, set the two `git config` lines above in it, then `drive.py`.
- **What is public, as checked**: first names only (Mike, Kim, Jean; Jean's is on the box in the photos and the
  pictures); no surname, e-mail, street, home path, network address or printer's number in any page, source file,
  STL or sliced project (the projects' designer fields are empty); the photos without camera data. The site's
  address carries his GitHub user name, with whatever that account's own page shows: told. The log is
  this file as it stands, mistakes included. The turtle's file is not there; its designer is named.
- `drive.py` ran again for this, so `export/drive/` is no longer byte for byte what went onto Jean's drive: its log
  has these later entries.

**Built (Mike, 2026-12-24):** "The M3 x 16 was a red herring. Assembled and working nicely. Pictures attached. Note
'We hope you enjoy this little guy as much as we did designing it', Mike, Kim, and SantaClaud." Then, with two
pictures: "These are cropped. Full size in immich."

- **The M3 x 16:** nothing was wrong at the hinge. The sketch and step E.1 keep the straps' M3 x 12 named beside
  the hinge's M3 x 16.
- **The box works** with the turtle on, by his word and his photos (shut; open, the turtle up on its turntable
  and its back in the mirror). That is the first run of the coupling bars in the Wood box, the roofed pins, the
  assembly pins, the shorter screws and the Wood's fits. **No reading yet** for the tests one by one (T1 to T8, W1
  to W6), for which print of pins and cranks is in the box, or for the tape under the turtle.
- **The drive:** `drive_note.txt` holds his note (its last line is who it is from) and `photos/` his two pictures,
  neither in git. The full-size ones are the two uploads of that day in his immich library (mounted on this
  machine); they are copied to `photos/full/` turned upright and **without the
  camera's data, which had the place in it**, and `photos/1_open.jpg`, `photos/2_shut.jpg` are his own crops cut
  again from them. `drive.py` shows the two side by side under the note, each opening its full-size one, and
  refuses a picture that still carries camera data. The drawn picture moved down to "How it works". The folder
  was rebuilt on his giving the note and the pictures (he had said "dont update the drive folder yet" while they
  were not here).

**The Wood parts, one build sheet, a drive for Jean (Mike, 2026-12-24):** "Brim is there, bed at 65, aux fan off. Print complete,
fit and finish are great! Assembling now. What happened to the build sheet? Its missing the floor / turntable
assembly, maybe others?" Nothing was missing: the box's sheet sent him to the trial's sheet for the mechanism, and that
is the fault of two sheets. Then: "I'd like one build sheet instead of two. Also, I want to include a thumb drive with
the box for Jean. The drive should contain the concepts, design, build and anything else that may be of interest.
I'm considering posting this on Makerworld, FYI."

- **One sheet** (`sheet.py`, `BUILD_SHEET`): what to have, print, put together (A idlers, B floor and arms, C crank
  wheels and rods, D flower and mirror in the lid, E the lid onto the box), the tests (T1 to T8, W1 to W6), the
  turtle, the gear map, and part 7: what was found by day and what is untried. `BOX_SHEET` is gone. The trial's
  stand-in is a note in part 2. With the lid shut the turntable's top is 13 mm above the box's inside floor (30 a
  tooth out); the 15 and 32 of the old sheet were the stand-in's, whose bottom is 1.8 mm thinner.
- **The drive** (`drive.py`, `export/drive/`, not kept in git): a start page (`START HERE.html`), the concepts page
  without its web fonts, the build sheet, this log as a page, the STLs and sliced projects, the program. Not the
  turtle's file. `drive_note.txt` (Mike's own words to Jean) and `photos/` go in if he makes them; neither is in git.
- **MakerWorld**, if he posts it: the turtle is linked, not included; the front says "Merry Christmas Jean 2026"
  (`P.INSCRIPTION`), so a public body needs other words or none; the lid's pocket is drawn to his own mirror; the
  projects are set for his H3C's hotend rack; the fits are his printer's. Nothing done for it yet.

**The crank wheel's pin, and an M3 x 16 (Mike, 2026-12-24, assembling):** "Step C.1, the arm blocks the gear pin hole. A
M3 x 16 in the lid is too long."

- **The sheet's order was wrong** (Claude's error): it left the crank wheel and its gear pin for part C, after the
  lift. With the floor down the front arm lies across that hole, 5.4 mm off the wall, and the pin is 9.9 mm long;
  with the floor raised 18 mm or more the arm is clear, but the floor is then beside the hole or over it. Lid shut,
  the lift covers three of the four gear pins' ways in (`box.ways_in`, in `box.py check`): idler 2's (the coupling
  bar), idler 3's and the crank wheel's (the front arm). So all four go on in part A, and the lift came out once
  for it: filament pins back in, the cranks, spacers, caps, shafts and pivot pins off, the lift lifted out.
- **The M3 x 16:** not yet known which hole. The straps' holes in the lid's edge are 9 mm deep and take M3 x 12 (an
  x 16 stops 2 mm before its head is down); the hinge sketch named only the hinge's M3 x 16 and shows the straps'
  M3 x 12 now. The hinge's own M3 x 16 ends inside its nut by the drawing, 1 mm short of the pocket's end. Asked.
- The drive's folder is not rebuilt: "dont update the drive folder yet." His photos and note were not found on this
  machine.

Before that (2026-12-23): the floor and arms with assembly-pin holes are printed; the rods' holes go from 6.2 to 6.4 mm (the strip's middle eye, Mike) and the pins' screw holes from 2.85 to 2.9, both untried, `black_pins` and `black_cranks` once more. Before that (2026-12-22): the trial has its coupling bars, and the front arm caught on a pivot pin's head: the pins' screws were too long and the heads drawn flush, both mended and untried; the arms are tight on the floor's pins whatever their eyes (even 6.5 mm), so the pins, which print lying, are roofed on the plate's side now (trimming the old ones by hand cured it); with eyes that run free the arms fall off the floor's pins while the lift goes in, so each arm's tip and floor pin has a hole for an assembly pin of filament, untried; the gauge is printed and read; the box itself, its top-down lid and the lid's flower (a part of its own) are drawn and sliced

**The trial with the new arms (Mike, 2026-12-22, his photo):** "the pin head catches on the arm stopping the lid
from opening. I pressed it in as far as it would allow." The front arm passes over the rear arm's pivot with the
lid 23 to 48 degrees open, 0.6 mm from it by the drawing, and reaches the pin's head at 23. Two faults of the
drawing:

- **The pivot pins' M3 x 10 was longer than its hole**: it wants 8.4 mm and the hole was 7.8 deep, so it stopped
  on the hole's end 0.6 mm before its cap was down. The pin was never held against the wall and its head could
  stand 0.6 mm out of the arm. Pivot pins take an **M3 x 8** now, and `box.SCREW_FITS` sums every screw of the
  mechanism against its hole (`check.py`); the shafts' and crank wheels' holes had 0.2 mm to spare and are 10 deep.
  An M3 x 8 in the pins he has is the quick test of this (asked 2026-12-22).
- **The heads were drawn flush**, cone in cone with 0.1 mm of room, and nothing made up for a seat that printed
  small. A pivot pin's and a shaft's head now lie 0.8 mm under their arm's face (`head_under`) in a seat 0.25 mm
  larger all round; the front arm's hub reaches to 0.2 mm from the wall, as the rear arm's ring does (it had
  0.8 mm to slide into the rear arm's layer); and the arms' and bars' edges are cut back in 0.2 mm steps where they
  pass one another and the gear pins' flanges in the wall (`ease`).

**The floor's pins (Mike, 2026-12-22, later):** "The arms are still too tight on the floor pins. The largest of
the 3 eyes is even a bit tight." So 6.2, 6.3, 6.4 and 6.5 were all tight, and it was never the eyes. (My reading
that 6.5 had been "too loose" on 21 December was wrong: those arms were loose at their pivots.) The cause: the pins print lying on the plate, a round one touches it along a line, and its second layer
reaches 0.5 mm out over nothing and slumps onto the plate, 3.2 mm from the pin's middle where the round is 3.0;
`printable.py` let that pass, as it should for a shape that only has to print, but not for a fit. The pins are
roofed on that side now (`box.lying_pin`, `MECH['pin_roof']`: 0.8 mm wide on the plate, then 45 degrees out to
the round), which `check.py` reads layer by layer from the floor's STL. That side is the pin's top in the box;
the floor's weight is carried on the round half. Only `brown_floor` is printed again: the arms keep their 6.4 mm
eyes. Confirmed by hand: he cut the shoulders off the pins he had with a knife, and "Trimming worked. I'd like to
print it again. Strip try on booth. Befor trimming they were about same" (Mike, 2026-12-22): the Wood floor's
pins and the brown floor's were equally tight, so it was the shape and not the filament. A floor printed with
roofed pins is untried.

**Putting the lift in (Mike, 2026-12-22, evening):** "To drop the floor into the box all of the arms must be
attached. The problem is keeping the arms attchached until the pin and shaft are added. Rubber bands help but the
arm still comes off the floor pins as I minipulate floor to align ... I've been struggeling for the last hour on
this." Nothing in the drawing held an arm on its floor pin before the walls and shafts did: a rear arm is kept on
by the wall 0.8 mm behind it, but a front arm's pin is only as long as the arm is thick (the rear arm passes over
its end), and its tip has 5.4 mm of room to the wall, so it slides off even inside the box. The tight eyes had
held the arms on by friction, and the two earlier assemblies went in that way. Looked at and dropped: a keeper in
a groove round the pin (the groove takes the pin's bearing under its load), anything standing past an arm's face
(0.6 and 0.8 mm of room), a pad on the wall beside the front arm's tip (does nothing before the walls), rails
with the pins on that the floor drops onto (a new floor joint, too much for three days). Chosen: **assembly
pins**. A 2.4 mm hole goes down through each floor pin, in the middle of its arm, and across each arm's tip,
half-way through its thickness; the two are in line with the lid shut (`box._lock`, `MECH['lock']`). A piece of
1.75 mm filament dropped through holds the arm on and at that angle, within a few degrees, so the floor and its
four arms go in as one piece; the four come out once the pivot pins, shafts and cranks are on. `box.lock_pins()`
checks that a straight filament 80 mm long passes through both and touches nothing, in the trial and in the box.
It costs the floor and the four arms printed again (`brown_floor`, `black_arms`). Untried; 2.4 mm is Homebody's
sliding fit for filament and has not been tried through this hotend.

**The pins' screw holes (Mike, 2026-12-22, night):** "The screw hols for the new pins are too tight. Lets print
those again too." The gauge's 2.7 mm was found in a block; a hole along the middle of a 6 or 8 mm pin prints
smaller. Holes in pins (pivot pins, shafts, gear pins, the cranks' and crank wheels' pins) are `pilot_pin`,
2.85 mm: half-way between 2.7 (tight) and 3.0 (among the "most" that were loose on 21 December). Holes in blocks
and walls stay 2.7, and so do the hinge nuts' and the turntable stem's, of which he has said nothing. Untried;
`black_pins` and `black_cranks` are printed again.

**The rods and the pins' holes again (Mike, 2026-12-23):** "Prints completed. Two changes. 1. The holes in the 2
rods are too tight, I missed that last time. A good fit is from the middel eye on the strip. 2. The screw holes in
the pins are still a bit tight." The rods' holes were `hole`, 6.2 mm: the fit for a 6 mm pin pushed into a wall, which
I had drawn where a rod must turn. They are `rod_eye`, 6.4 mm, the strip's middle eye; the strip is as thick as a
rod and prints the same way. `pilot_pin` goes from 2.85 to 2.9: a small step, because a screw that is a bit tight
still holds and one that is loose (3.0) does not. Both untried. `black_cranks` now holds the two rods too;
`black_pins` and `black_cranks` are printed once more. The coupling bars' pegs turn in 6.2 mm holes in the arms'
lugs as well: Mike has not said they are tight, and they are left.

"Note: Step C.2 The rod can reach both pins in two different positions" (Mike, the same morning). With the floor
down the wheel's pin can be on either side of the line from the wheel's middle to the crank's pin, and the sheet
did not say which. The drawing's is below the wheel's middle and toward the front, the rod nearly upright; the
sheet's step says so now, with a side view (`sketches.rod_two_ways`).

**Shorter screws (Mike, 2026-12-23):** "Should the gear screws be M3 x 8?" Yes. The sums allowed a screw to stop
0.3 mm short of its hole's end, and the gears' M3 x 10 had 0.4: too little, for a screw's length is good to
0.3 mm, a printed hole's end to a layer, and what a screw cuts out of a hole collects at its end. A screw that
reaches the end stops before its head is down (the pivot pins', 2026-12-22). `MECH['screw_spare']` is 1.0 now and
`check.py` holds every screw to it. Four changed, no part with them: the gears' sleeves M3 x 8 (5.8 mm of thread,
2.4 to spare), the pivot pins' caps M3 x 6 (4.4, 2.6), the turntable's stem M3 x 6 (4.8, 2.3; its hole is still
the one drawn for an x 8), the mirror's frame M3 x 8 (3.0 in the lid, 2.4 to spare, where an x 10's tip came
within 0.4 mm of a hole's end 1.4 mm under the lid's top). The kit gives 3 of M3 x 6, 12 of M3 x 8, 6 of M3 x 10,
4 of M3 x 12, 2 of M3 x 16. Untried; Mike has not said what he saw at the gears.

**The box and lid printed, and lifted (Mike, 2026-12-23, evening):** "The x 10 bottomed out at the gears" (the
cause above is confirmed). "The body and [lid] printed but they both lifted from the plate a bit. The body could
work as is but the lid needs to be printed again. I'm low on PLA brown, I might be able to print the lid but not
the body. I cleaned the plate with dish soap and applyed glue before printing and let it cool when done... it pulled
from the plate about half way through the lid. The glass fits nicely and the flower (#2) fits good." So the mirror's
pocket and the flower's middle fit are found; the lid prints once more. As sliced it had no brim (`auto_brim` gave
none), the plate at 55 and the side fan at 60 %. `print3mf.JOB_OVERRIDES` and `JOB_FILAMENT` now give `box_lid` and
`box_body` a brim 8 mm wide, the plate at 65 (Bambu's range for PLA on textured PEI is 55 to 65) and the side fan
off, and `print3mf.py` reads all three back from the G-code. No glue on the textured plate (Bambu's table: none
for PLA; it would print into the lid's top). Untried. The photo he named did not reach me: which corners lifted
is not known. His photos came after: the lid's edge has a line at half its height, and "all four corners of the body
lifted", about a millimetre at the worst. Half the lid's height is the floor of the mirror's pocket: as sliced,
five solid layers in a row (3.6 to 4.4 mm) over sparse infill, 101 mm square. `box_lid` has three there now
(`THIN`: top shell layers 3, thickness 0.6; `print3mf.solid_run` reads the run from the G-code), and is 52 g. The
lid's top in his photo is good: the plate's texture, the border line, the flower. If the box's bottom lifted at its corners, the pads the floor rests on stand higher there and the
lid may not shut: file the pads, not the lid.

**Wood for the box and lid, black for the floor (Mike, 2026-12-23, evening):** "I have enough PLA Wood for both
parts. I can run them through the HF nozzle. BTW, I've already printed the floor and turntable in black." So
`body` and `lid` are WOOD (`box_body`, `box_lid`: Bambu PLA Wood @BBL H3C, whose profile covers the High Flow
hotend, with the brim, the 65 degree plate and the side fan off, and the lid's three solid layers); `floor` and
`turntable` are BLACK (`brown_floor` is `black_floor` now, and the hinge nuts are `brown_nuts`); the mirror's
frame is WOOD too ("The box frame should be wood as well", a little later; `box_frame`). No fit is tried in Wood (the Wood gauge of 2026-12-20 was never printed): the
sizes are the brown ones', and the Wood lid prints first as the gauge (glass, flowers, an M3 x 8 and an M3 x 12)
before the three-hour box. The pictures' Wood is a guess at his spool.

**The three Wood parts on one plate (Mike, 2026-12-23, night):** "I combined the 3 wood parts on one plate, they're
printing now. On inport into studio, the color was assigned but the the HF hotend was not. Instead, it assigend
nozzel 7 (black) when I sliced but allowed me to drag the nozzle from standard to HF." So a project's colour
reaches Studio and its rack does (the High Flow hotend was there to drag to), but the filament's place on the
High Flow hotend did not survive combining projects: he sets it by hand. Not known: which of a project's other
settings rode along onto the combined plate (the brim, the 65 degree plate, the side fan off, the lid's three
solid layers each belong to one project), and so whether this print has them. The lid did not go first as the
Wood's gauge: its fits and the box's are found together, and a correction is by hand.

**The lid is 0.6 mm wider than the body on each side** (`MECH['lid_over']`), flush at the front: the gears run on
0.6 mm rings on the walls, the quadrant is in their layer and its strap lies against the lid's edge. Mike asked
why (2026-12-23) and decided: "leave the lid as it is".

"Also the floor pins are a little tight (using the wood pla already printed)" (earlier that day): the eyes went
to 6.4, and `black_arms` carries `eye_strip`, three eyes of 6.3, 6.4 and 6.5. "The lid will not close completly without pressing
down on the floor. I tried with the weight of the turtle but didn't help": pressed shut, the lid "springs back
10 mm", and "the force to close the lid is more or less constant through the range, nothing binding near the
bottom. I'm thinking that looser floor pins is going to fix this" (Mike, 2026-12-22). So it is friction, the same
all the way, and the tight eyes are the likely place; I had also suspected the coupling bar working against the
arms near shut, or catching on a gear pin's flange, and a force that is even through the range speaks against
both. Not settled until the arms run free on the floor's pins. He also gave "~33 mm floor to top of table after it springs back":
by the drawing the turntable's top is 15 mm above the stand-in's inside floor with the lid shut and 20 mm with
it 10 mm open, and 32 mm if the lid is one tooth out, which tight arms holding the floor up while the lid went
on would do. Asked him to measure it with the lid held shut; the sheet's part D now has that check.

**The colours (Mike and Kim, 2026-12-21): "We've decided to go with black for the gears, pins, and arms. White for
the caps and brown for the rest. Flower still dark green. No more wood."** Everything is Bambu PLA Basic now
(`params.COLOURS`, each part's colour in `box.PARTS`), so the box and the lid take the fits the trial found
(6.2 mm pin holes, the seats, the nut pockets) and the gauge no longer tries them. My readings, to be confirmed:
"caps" is the caps and the gears' sleeves, the white rounds over each gear on his trial; rods and cranks are
black with the gears; the hinge nuts and the one cap under the floor are brown. A project is one colour, named by
it: `black_gears`, `black_pins`, `black_arms`, `white_caps`, `brown_floor` (the floor, the turntable, its cap, the
hinge nuts), the stand-ins `trial_body` and `trial_lid`, and the box's own `box_gauge`, `box_body`, `box_lid`,
`box_frame`. From his photo he has the brown stand-ins, the black gears and the white caps and sleeves; the pins
and arms he has are white.

**The trial's first run (Mike, 2026-12-21, with the old floor):** "without the Turtle the box lifts the floor okay.
With the turtle, the floor tilts to the front and gets stuck." That was the design, not a fit. At half height both
arms of a side lie level, so the floor's two pins and the arms' two pivots are in one line; the rear arm can only
push along itself, and there it cannot stop the floor tipping about its front pins (`linkage.level`: the hold falls
to nothing). The turtle's weight is 16 mm in front of the front pins. **The fix is a coupling bar:** each arm has a
41 mm lug standing off its pivot, 67 degrees from the arm, and a bar joins the two lugs' ends, a second
parallelogram that is never in line (hold 21 mm at least; front edge 1.1 mm low at most by the sums, with guessed
slack). The bar lies in the wall's layer between the lugs and the wall, its two pegs through the lugs: the wall,
0.8 mm behind it, is all that keeps it on. Where it crosses the rear arm's lug, both are cut to half. Only the
arms change; the box, the floor, the pins and the gears keep their places. The arms are now handed
(`arm_rear_L`, `arm_front_L`). Untried.

The same run: "Most of the screw holes are too loose": Homebody's 3.0 mm pilot does not hold through the High Flow
hotend. Pilots are 2.7 now, and the box's gauge, with 2.5, 2.7 and 2.9 upright and lying, confirmed it (Mike,
2026-12-22: "2.7 mm is good for both vert and horz"); the `pilot_bar` drawn for this was dropped unprinted. And "the arms are too loose, and sometimes catch on the other arm's pivot pin (it sticks out
a bit)": the eyes were made 6.3 (6.2 tight, 6.5 loose: my reading then, and wrong, see the floor's pins above), and a ring on the
rear arm leaves it 0.2 mm toward the wall, not 0.8. That was not what let the head stand out (above).
`black_arms` is the four arms and the two bars; `black_cranks` the crank wheels and cranks, for
their screw holes, and the two rods (2026-12-23); `black_pins` holds every pin.

**From the trial's assembly (Mike, 2026-12-21):** a shaft would not go home in its front arm's hub, standing about
2 mm proud: its flat was not lined up with the hub's, and nothing shows where the flat is once the shaft is in the
hub. Lined up, "the fit is fine" (8.0 in 8.2, the flats 0.1 apart: now a known fit in PLA Basic). The shaft's head
now carries a line over the flat. The pivot pins' heads were "not flush either": I took it for the arm's 0.8 mm of
room toward the wall; it was their screws (above). The arms were "tight on the floor's pins": those pins print lying down, and the arms' eyes were the
standing-pin fit (6.2); no eye up to 6.5 cured it, and the pins were reshaped instead (above).

**The turntable is screwed on (Mike, 2026-12-21: "Add the screw"),** so it cannot lift off when the box is carried:
a stem under it goes down through a hole in the floor, and a cap and one **M3 x 8** on the stem's end, in a recess
in the floor's underside, keep it there (0.3 mm of lift; the head hangs 2.0 mm under the floor, less than the
2.5 mm pads). An M3 x 10 does not fit: with its head it is 13 mm, and there are 12.2. The floor prints underside
up, the turntable top down. They print in `brown_floor`. Untried.

**The turtle is taped to the turntable (Mike, 2026-12-21: "Tape for the turtle"):** double-sided tape, two
strips under its base, which is flat, about 76 mm across where it touches, and all of it on the 90 mm turntable. It
goes on last, after the tests (`BUILD_SHEET`, part 5). Untried. The tape lifts the turtle by its
thickness, out of the 5 mm above its head: "The tape I have is 1.25 mm. Should I get thinner tape?" (Mike,
2026-12-23). No: `params.TAPE` is 1.25, `box.turtle_gap` stands the turtle on it, and 3.75 mm are left with the lid
shut (3 or more). The strips are kept 5 mm inside the base's edge so the gap under the turtle reads as a shadow.


**Mike's choices (2026-12-19):** gears ("Another gear would be nice. She likes gears."); then, "from the boss": the
plain carving (C) with "Merry Christmas Jean 2026" embossed on the front; the glass mirror (4 in square, 3 mm); dark
brown plain PLA for the mechanism. **The turtle weighs 70 g and is about 82 mm tall** (Mike), 2.5 % over its file's
80.0: its width and length are taken as grown the same (86.5 x 103.8) until he measures them.

The box is 124 x 150 x 112 mm (about 163 over the gears' screw heads). The floor rises 87 mm, so the turtle's feet
come level with the rim.

**The lift:** the floor on two parallel arms a side, inside the walls, pivots in front of its pins, and a coupling
bar between the two arms' lugs that keeps it level. It sways 15 mm rearward on the way up. The two arms of a side run in two layers (front arm by the floor, rear arm
by the wall): in one layer they cross, whatever their shape. Pin heads are cones sunk flush so each arm passes the
other's pivot. The floor rests 3 mm up on four pads, because the arms' tips reach below it.

**The drive (Claude's design calls):**

- Five toothed parts a side: a quadrant on the lid (26 teeth' worth), idlers of 18, 26 and 16 teeth, a 24-tooth
  crank wheel. Module 1.5, 20 degree teeth, 5 mm thick, no gear under 16 teeth.
- The crank wheel's pin (12 mm out) drives a 24.8 mm rod to a 12.6 mm crank on the front arm's shaft. The rod passes
  the wheel's centre line 5 degrees before the lid's stop at 96 degrees, so the floor's weight holds the lid open
  against two posts on the rail. No catch.
- The lid hangs on its quadrants, which pivot on studs through ears on the side walls, 15.5 mm in from the rear
  face; a strap on each quadrant screws to the lid's edge. A fixed rail 18 mm deep across the rear of the top covers
  all but 3 mm of the slot behind the floor.
- Every gear turns on a sleeve clamped to the wall by a flanged pin from inside and one M3 x 10: the wall has
  only clearance holes. Layers outside: gears, then the crank, then the rod.
- Lid force at its edge 1.7 N at most; the mirror shows a seated eye 66 % of the back's outline, standing 63 %
  (its flat alone, inside the bevel).

**The trial (plain PLA, `box.py`):** 27 different parts (the whole mechanism, and a stand-in body and lid), each
one body, each printable as it lies (`printable.py`), none sharing space with another at six lid angles
(`box.py check`). Seven sliced projects in `export/print/`, one colour each. Its sheet is
`export/sheet/BUILD_SHEET.html`. Screws: 16 M3 x 10, 4 M3 x 12, 2 M3 x 16.

**The box itself and its lid (2026-12-20, `box.py`; drawn for Wood PLA at Mike's word, "go ahead and draw the Wood
box and lid, dark green flower"; brown PLA Basic since 2026-12-21):**

- **The body:** 5 mm walls, a 3 mm bottom, the trial's holes, seats, ears and rail. On the front the inscription,
  raised 0.6 mm in DejaVu Serif Bold Italic (the regular's thin strokes are under one printed line), between two
  carved V lines, and a thumb notch under the lid's front edge (the lid is flush with the front).
- **The gauge, read (Mike, 2026-12-22):** "The glass edge is 1.5 mm thick. 2.7 mm is good for both vert and horz.
  The line and lettering look good. The green is good. I'd like the texture on the lid top. Why can't the flower
  print with the top down? I don't have a green spool. As an option, can we print a green flower and attach it?"
- **The lid prints top down**, its top on the textured plate: no supports, the pocket up. Every level face of it
  is a whole number of 0.2 mm layers above the plate (the frame's recess is 2.2 mm for that, the pocket 2.4, the
  top over the pocket 4.4). In its top a carved border line; through its top the flower's hole. From 2026-12-20
  to 22 it was drawn top up over supports, with the flower printed in its top.
- **The flower's green is the turtle's own, and it is no spool** (Mike, 2026-12-20: "Are you going to print the
  flower with CMYK, same as the one on the shell?"). The turtle's file has five plain filaments (black, white,
  magenta, yellow, cyan) and four mixed on the H3C from two of them; its dark green is yellow and black
  (`filament_mixed_components` "4,1"), laid as alternating 0.1 mm sublayers and graded with height. Ours is the
  same mix, half and half, ungraded (`params.SHELL["mix"]`, `print3mf.MIXES`). A mixed filament's first layer on
  the plate is one full 0.2 mm layer of one of them (sliced and read from the G-code: yellow), so the flower
  cannot be printed in the face of a lid lying top down. Face up, its top is 0.1 mm of black under 0.1 mm of
  yellow: the gauge's flower, which Mike found good.
- **The flower is a part of its own** (`box.lid_flower`; `flower_1` to `flower_3`): one solid five-petal shape
  23 mm across, its corners rounded to 0.6 mm so that it and its hole print alike, 5 mm tall, printed face up. It
  goes through the hole from inside the lid and stands 0.6 mm off the lid's top, like the words off the front. A
  flange round its back (1.5 wide, 1.2 thick) sits in a step in the pocket's ceiling, and the mirror lies 0.2 mm
  behind it: held by geometry, no glue; pressed, it gives 0.3 mm at most. It is 3.5 mm further from the front
  edge than the printed-in flower was, so that it and its step lie over the mirror's pocket. Three print
  together, 0.10, 0.18 and 0.26 mm smaller than the hole all round (a hole on the plate comes out a little small),
  told apart by how many petals' flange tips are cut away; Mike keeps the snuggest that goes in. `box_flower` is
  black, yellow and their mix, all through Standard hotends as the gauge's were. Untried.
- **The mirror, measured** (Mike, 2026-12-21: "mirror 101.5, 2.78 thick with beveled edges, 6.4 mm wide"; read as
  101.5 mm square, the bevel 6.4 mm wide; 2026-12-22: "The glass edge is 1.5 mm thick"). It lies in a pocket in the
  lid's underside (102.1 square, 0.3 mm of play a side; 4.4 mm of top over it). A brown frame, let in 0.2 mm under
  flush, holds its edges (2.8 mm a side) with four M3 x 10 and shows 95.9 mm: 88.7 mm of flat mirror and 3.6 mm of
  bevel all round. The frame's edge lies on the bevel, where the glass is 2.06 mm thick, so the pocket is 2.4 mm
  deep, not the glass's whole thickness: drawn for the whole 3 mm it would have left the mirror over a millimetre
  loose. The glass's face stands 0.7 mm down inside the frame's opening. The glass weighs 68 g by its size, and
  the lid in the sums is 142 g (sliced without supports it is 58 g, not 74). Each screw stands on a
  3 mm boss so its tip stops 1.8 mm under the lid's top: an M3 x 10 is longer than the lid can take from a flush
  head. The frame's rear corners are cut back like the lid's; uncut, they swung into the hinge nuts.
- **The fits are the trial's** (`box.FITS`). `gauge` was printed and read on 2026-12-22 (above); its project is
  kept.

## Next

1. Mike copies everything inside `export/drive/` onto the thumb drive and opens `START HERE.html` from it.
2. If he wants them on record: the sheet's tests, T1 to T8 and W1 to W6; the turtle taped on (part 5).
3. After Christmas, if wanted: a wind-up drive for the turntable (needs about 25 mm under the floor); MakerWorld.

## The page

`export/concepts.html`, a private Artifact: https://claude.ai/artifact/27yokQiwgiAy8ciCRr95iy
(republish to the same one: slug `09129bf6-3af8-4160-9aea-e0768c42baa2`).
