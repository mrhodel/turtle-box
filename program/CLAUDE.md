# CLAUDE.md: TurtleBox (a gift box that lifts the turtle)

A printed gift box for the turtle Mike printed (MakerWorld "kleine Schildkröte / Colorful Little Turtle", 80 mm
tall): body, lid and mirror frame in Bambu PLA Wood with carving (Mike, 2026-12-23: the brown PLA Basic of 2026-12-21 ran short; the trial's stand-ins and the hinge nuts are brown), black gears, pins, arms, floor and turntable, white caps, a floor that rises as the lid opens, a mirror in the lid that shows the turtle's back.
For an adult (Jean); **due 25 December 2026**. Looks are decided by Mike and Kim: show options. Claude designs and writes the CAD; Mike prints and assembles. `README.md`
holds the status and the decisions.

## Files

| file | what |
|---|---|
| `params.py` | every dimension and guess: the turtle (from its file), the chosen box (`geared()`: gears, a rail, the hinge on it) and the two not chosen (`flat()`, `chest()`), the drives' points (`GEARS`, `RODS`, `STAY`), `MECH` (the mechanism's fits), `COLOURS` (which parts are brown, black, white, green), `SHELL` (the body's and lid's own sizes: the mirror's pocket and frame, the carving, the flower and its mix), masses (all guesses until weighed) |
| `gears.py` | involute outlines (module 1.5, 20 degrees), how a train's teeth sit against each other (`phases`), spoked shapes |
| `turtle.py` | reads the turtle's 3mf in memory: `export/turtle/outlines.json` (kept) and `scratch/turtle_cloud.npz` (points and colours for the renders, not kept) |
| `linkage.py` | each concept's motion against the lid's angle in the side view: rise, sway, the gap to the lid, the hand's force, what holds the lid open, tipping, what the mirror shows, how far the floor can tip (`level`: the two arms alone do not hold it level at half height, the coupling bar between their lugs does); `synth` is the search that chose the rods' and stay's points (the gears' was `scratch/search_gears.py`, not kept); `export/linkage.json` |
| `concepts.py` | coarse solids of the three concepts at any lid angle (pictures only, not printable parts) |
| `render.py` | the small z-buffer renderer (adapted from Homebody's, copied): solids, the turtle splatted from its cloud, its reflection in the mirror |
| `views.py` | `export/views/*.png`: side views at three lid angles, shaded pictures, the mirror's sight lines, the carving options (the chosen one from `box.py`'s shapes), `box.png` (the real parts in their colours, shut and open) |
| `page.py` | `export/concepts.html`, the private Artifact https://claude.ai/artifact/27yokQiwgiAy8ciCRr95iy |
| `box.py` | the printable parts, each as it lies on the bed (`PARTS`, `JOBS`), `assembly(lid_deg, trial)`, `clashes()` (every part against every other), `turtle_gap()` (the turtle's points against the lid and what hangs from it), `lock_pins()` (the assembly pins of filament through the arms' tips and the floor's pins), `write_stl` (copied from Homebody), `export/stl/`, `export/box.json`. Each part has its colour, and a project is one colour (`black_gears`, `white_caps`, `black_floor`, ...); the flowers are the mixed green, the gauge brown with it. The trial set: the mechanism and `body_trial`, `lid_trial`. The box's own (`BOX_PARTS`, `box_*` projects): `body`, `lid` (top down), the lid's flower in three fits (`flower_1` to `flower_3`, a part of its own that goes in from inside), `mirror_frame`, `gauge` with `gauge_flower` (printed 2026-12-22). `FITS`: the body's and lid's, the trial's own. `INLAID`: a part printed inside another |
| `printable.py` | every STL sliced in 0.2 mm layers as it lies: islands, overhangs, bridges, one body (copied from Homebody). `WITH`: a part checked together with the body inlaid in it (the gauge and its flower). `SUPPORTED`: a part allowed supports, and up to what height (none now) |
| `print3mf.py` | sliced H3C projects `export/print/*_H3C.3mf` and `slices.json`, through the Bambu Studio flatpak (copied from Homebody's `mule_print.py`). A project of several filaments (`box_flower`, `box_gauge`) is put together as one object, then its settings are made those of a plate with that many filaments, then it is sliced (see its top: left alone, the command line fails). `MIXES`: a filament mixed on the printer from two others; `mix_order()` reads from the G-code what it lays on top |
| `sketches.py` | the sheets' sketches, `export/sheet/*.png`: every part as it lies, groups drawn apart along their way in, numbered, the gauge with its features named, `rod_two_ways` (a side view: the rod's right place and its wrong one). `sketches.py gauge` draws one |
| `sheet.py` | `export/sheet/BUILD_SHEET.md` and `.html`: the one build sheet, from printing to the turtle (Mike, 2026-12-24: one sheet, not a trial's and a box's); the `.html` is the copy Mike prints; `HAVE` says what he has printed, `RESULTS` takes his readings |
| `drive.py` | `export/web/` (the same folder as a web site, a public repository of its own: see the rule below) and `export/drive/` (not in git): the folder for the thumb drive that goes to Jean with the box: `START HERE.html`, the concepts page, the build sheet, the README as a page, STLs, projects, the program; `drive_note.txt` (Mike's words, the last line who it is from) and `photos/` (the pictures shown, without camera data; `photos/full/` what a click opens), neither in git |
| `check.py` | hard checks on the sums; `box.py check` is the parts' own |

Run with `.venv/bin/python` from the repo root (Python 3.12; `requirements.txt`). Never name a module after a
standard one.

## Rules

- **The turtle's mesh is its designer's**: read it from `~/Downloads`, never copy it or its cloud into the repo. Only
  its size and outlines are kept. Pictures of it on the page are fine.
- **Regenerate after every change**: `turtle.py` (only if the file changed), `linkage.py`, `box.py` (STLs and its
  checks), `printable.py`, `print3mf.py` (name the projects whose parts changed), `views.py`, `sketches.py`,
  `sheet.py`, `page.py`, `drive.py`, then `check.py` must pass. Never hand-edit the build sheet. Look at every drawing before it goes out. Republish the page to the same Artifact
  (`export/concepts.html` as `index.html`, `export/views/*.png` as `views/*.png`).
- **Mark the untried as untried.** Everything is, until Mike's trial print with the turtle on it.
- Homebody's printing rules hold when parts are drawn (`~/Projects/Homebody/CLAUDE.md`): STLs through a copied
  `write_stl`, every part printable as it lies (`printable.py`) and one body, slicer changes listed in the project, a
  build sheet as one HTML with sketches, parts keyed so they fit one way, pins that go in by hand. Known PLA Basic
  fits: 6.1 / 6.2 mm holes for 6 mm pins, 2.4 mm for sliding filament. Homebody's 3.0 mm M3 pilot is too loose
  here, through the High Flow hotend (Mike, 2026-12-21): 2.7 holds, upright and lying (the gauge, 2026-12-22),
  in a block; along the middle of a pin 2.7 is too tight (2026-12-22), 2.85 a bit tight (2026-12-23) and `MECH['pilot_pin']` is 2.9, untried.
  A hole a part turns on is not the hole a pin is pushed into: 6.2 holds a pin, 6.4 runs on one (the rods, 2026-12-23).
  A fit found in a block is not a fit in a thin part.
  The body and lid are Wood (2026-12-23) with the trial's fits (`box.FITS`), found in PLA Basic and untried in Wood:
  the three Wood parts printed together on 2026-12-24 ("fit and finish are great").
- **A big flat part lifts off the plate** (the brown body and lid, 2026-12-23): `auto_brim` gives none, so a project
  of one asks for its brim, the plate at 65 and the side fan off (`print3mf.JOB_OVERRIDES`, `JOB_FILAMENT`), and no
  run of more than three solid layers above the plate (`solid_run`). No glue on the textured plate.
- **A level face is a whole number of 0.2 mm layers above the plate** as its part lies: one that falls half-way
  comes out a layer high or low, which is the whole of a 0.2 mm fit (the lid's pocket, 2026-12-22).
- **A pin that prints lying is roofed toward the plate** (`box.lying_pin`): a round one slumps onto the plate there
  and no eye fits it, whatever its size (the floor's pins, 2026-12-22). `printable.py` passing a part says it
  prints, not that it fits.
- **Mike's H3C has a High Flow hotend** (slot 2), and he prints through it. Every project says so
  (`print3mf.RACK`, `MAIN`): left to itself the slicer's command line writes nine Standard hotends, and Studio then
  has no High Flow one to offer. The rack, slot by slot (Mike's picture, 2026-12-20): Std, HF, Std, Std, Std, Std,
  Std, TPU 285, Std, all 0.4.
- **The turtle's colours are mixed on the H3C** from black, white, magenta, yellow and cyan (its file's settings
  say how). A colour of ours that should match one of them is the same mix, never a guessed spool. A mix laid on
  the plate starts with one full layer of one filament: a mixed colour must face up.
- **Running the slicer leaves `result.json` and `plate_1.gcode`** where it ran: `print3mf.py` clears its own; a
  hand run must clear them too.
- **Prove before buying**: the mirror is the only bought part; real prices, which Mike checks.
- **Screws are from Mike's M3 socket-head kit**: 6, 8, 10, 12, 16, 20, 25 and 30 mm, with flat washers, nuts and
  lock washers. Before a screw goes into the drawing, sum its head (3 mm) and length against the room it has.
  And against its hole: one longer than its hole is deep stops before its head is down and clamps nothing (the
  pivot pins', 2026-12-22). Every screw of the mechanism is a row of `box.SCREW_FITS`, which `check.py` sums:
  each stops `MECH['screw_spare']` (1 mm) short of its hole's end or more (0.3 was too little: the gears', 2026-12-23).
- **Nothing is drawn flush where another part passes.** A head or a flange that must stay out of a part's way
  lies well under the face it sits in (`MECH['head_under']`), and what holds it there is named.
- **Every part stays where it is put until the next one holds it.** For each step of a sheet, name what keeps
  the parts already on from falling off: a fit that runs free holds nothing (the arms on the floor's pins,
  2026-12-22: an hour lost, then assembly pins of filament, `MECH['lock']`, `box.lock_pins()`).
- **A part goes in while its way in is free.** For each step of the sheet, name what is already in the box and
  whether it lies across the part's way: the crank wheel's gear pin was left for after the lift, and the front arm
  covers its hole at every floor height that leaves it in reach (2026-12-24: the lift came out again). Every gear
  pin goes in before the lift (`box.ways_in`, `BEFORE_LIFT`). A sketch names every screw it shows, with its length.
- **`export/web/` is public**: `github.com/mrhodel/turtle-box`, served at https://mrhodel.github.io/turtle-box/ for
  Mike's friends (2026-12-25). Anyone can read what is pushed there, and it stays in that repository's history. No
  surname, e-mail, street, path or address of his machines, printer's number or camera data goes in; its commits
  carry the no-reply author (README). Pushing it is Mike's go, each time. This repository stays private.
- No fiddly rigs: hold the lid by geometry, not by a tuned catch or rubber band.
