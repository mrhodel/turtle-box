"""Bambu Studio projects (.3mf, sliced) for the box's parts on the H3C, from export/stl (run box.py first).

    .venv/bin/python print3mf.py             -> export/print/*_H3C.3mf and slices.json (time and grams)
    .venv/bin/python print3mf.py black_gears -> only the named projects

Copied from Homebody's mule_print.py (2026-12-19), itself from the Lift's: Studio's command line through the flatpak,
the H3C's system 0.4 machine and 0.20mm Standard process, flattened from the system profiles, three wall loops. Mike
slices each project again in Studio on Windows and picks the filament there, so the slice here is for the time and
the grams; every setting that must reach the printer is listed in the project (mark_changed) and stated on the sheet.

Every project goes in two steps, found 2026-12-20 by comparing with a project Studio's window had saved (the
turtle's own):
  1. laid out on the plate, unsliced (a project of several filaments: its parts put together as one object, each on
     its filament);
  2. its settings made those of Mike's printer and of a plate with that many filaments (`plate_settings`), then
     sliced from the project.
Left to itself the command line writes a hotend rack of nine Standard and no High Flow, every filament on Standard:
Studio, opening such a project, has no High Flow hotend to offer (Mike, 2026-12-20: "something in the 3MF file you
create disables the HF hotend"; every project before that day was so). And it writes the per-filament lists for one
filament: a second one stops it at "No valid nozzle found", then at "Flush volumes matrix do not match", or kills it.
What a project needs: the rack by kind (`extruder_nozzle_stats`, RACK), each filament's kind of hotend given by hand
(`filament_volume_map`, with `filament_map_mode` Manual: on automatic the slicer takes Standard for all), a colour
a filament, and a flush table of the right size. Studio keeps only how many hotends of each kind a project has, not
which slot holds which: it rewrote a slot-by-slot list.
A mixed filament (MIXES: the turtle's green is yellow and black) is defined as the turtle's file defines its own:
`filament_is_mixed`, `filament_mixed_components`, `filament_mixed_sublayer_ratios`, `enable_mixed_color_sublayer`.
The slicer then lays it as 0.1 mm sublayers of its two filaments, except on the plate, where its first layer is one
full layer of one of them. `mix_order()` reads from the G-code what ends up on top.
"""

import json
import os
import re
import subprocess
import sys
import zipfile

import box

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.join(HERE, "export", "stl")
OUT = os.path.join(HERE, "export", "print")
CLI = ["flatpak", "run", "com.bambulab.BambuStudio"]
MACHINE = "Bambu Lab H3C 0.4 nozzle"
PROCESS = "0.20mm Standard @BBL H3C"
FILAMENTS = {m: "Bambu PLA Basic @BBL H3C" for m in ("BROWN", "BLACK", "WHITE", "GREEN", "YELLOW")}   # no Wood (2026-12-21),
FILAMENTS["WOOD"] = "Bambu PLA Wood @BBL H3C"         # then Wood for the box and the lid, the brown having run short (2026-12-23)
COLOURS = {"WOOD": "#C8A27A", "BROWN": "#9D432C", "WHITE": "#FFFFFF", "GREEN": "#4B782D", "YELLOW": "#F4EE2A", "BLACK": "#000000"}   # as Studio
                                                      # shows them (the last three are the turtle file's own; the
                                                      # brown is Bambu's "Brown", a guess at Mike's spool)
MIXES = {"GREEN": box.P.SHELL["mix"]}                  # a filament mixed on the printer: its two filaments, the first's share
# Mike's H3C (2026-12-20: "I have a HF hotend in slot 2 ... Bambu says its compatible with all of the filaments we're
# using"): its nine hotends by kind, from his picture of Studio's hotend list the same day. Slot by slot: Std, HF,
# Std, Std, Std, Std, Std, TPU 285, Std (all 0.4). That day yellow was on slot 5's and black on slots 6 and 7's.
RACK = {"Standard": 7, "High Flow": 1, "TPU285": 1}
KIND = {"Standard": "0", "High Flow": "1"}            # as `filament_volume_map` numbers them
MAIN = "High Flow"                                    # a project's first filament (its own colour) prints through this
OTHERS = "Standard"                                   # the rest (the flower's black and yellow) through these
_stats = "|".join(f"{k}#{n}" for k, n in RACK.items())
NOZZLES = {"extruder_nozzle_stats": [_stats], "extruder_nozzle_stats_new": [_stats], "extruder_nozzle_count": [str(sum(RACK.values()))],
           "nozzle_volume_type": ["Hybrid"]}          # Hybrid: a rack of more than one kind
# a project's own process settings, over OVERRIDES. The lid had supports on while it printed top up; none now.
# The body and the lid "both lifted from the plate a bit" and the lid has to be printed again (Mike, 2026-12-23: plate
# washed, glue on it, left to cool). As sliced then: no brim (`auto_brim` gave none), the plate at 55, the side fan
# at 60 %. So a brim all round, the plate at the top of what Bambu gives for PLA on textured PEI (55 to 65), and the
# side fan, which blows across the plate from one side, off. Untried.
FLAT = {"brim_type": "outer_only", "brim_width": "8"}
# The lid let go "about half way through", and its edge shows a line at half its height (his photo). That is where
# the mirror's pocket has its floor: as sliced, five solid layers in a row (3.6 to 4.4 mm: a bridge, three solid, a
# top surface) over sparse infill, 101 mm square, each shrinking as it cools and lifting the corners. Three layers
# there instead of five: that floor is behind the mirror. `solid_run` reads the run back from the G-code.
THIN = {"top_shell_layers": "3", "top_shell_thickness": "0.6"}
JOB_OVERRIDES = {"box_lid": {**FLAT, **THIN}, "box_body": FLAT}
# a project's own filament settings, for its first filament
WARM = {"textured_plate_temp": ["65"], "textured_plate_temp_initial_layer": ["65"], "additional_cooling_fan_speed": ["0"]}
JOB_FILAMENT = {"box_lid": WARM, "box_body": WARM}
OVERRIDES = {"wall_loops": "3"}
PLATE = "Textured PEI Plate"


def profiles_dir():
    """The newer of Bambu Studio's synced system profiles and the set the flatpak ships (as in the Lift)."""
    found = []
    for d in ("~/.var/app/com.bambulab.BambuStudio/config/BambuStudio/system",
              "~/.local/share/flatpak/app/com.bambulab.BambuStudio/current/active/files/share/BambuStudio/profiles",
              "/var/lib/flatpak/app/com.bambulab.BambuStudio/current/active/files/share/BambuStudio/profiles"):
        d = os.path.expanduser(d)
        try:
            with open(os.path.join(d, "BBL.json")) as f:
                found.append((tuple(int(x) for x in json.load(f)["version"].split(".")), os.path.join(d, "BBL")))
        except (OSError, KeyError, ValueError):
            pass
    return max(found)[1]


PROFILES = profiles_dir()


def flatten(kind, name):
    """A system profile with its inherits chain and include templates merged in (child keys win)."""
    def load(n):
        with open(os.path.join(PROFILES, kind, f"{n}.json")) as f:
            return json.load(f)
    out, n = {}, name
    while n:
        j = load(n)
        for k, v in j.items():
            out.setdefault(k, v)
        for inc in j.get("include", []):
            for k, v in load(inc).items():
                if k not in ("name", "instantiation"):
                    out.setdefault(k, v)
        n = j.get("inherits", "")
    out.pop("include", None)
    out["name"], out["inherits"] = name, ""
    return out


def write(path, d):
    with open(path, "w") as f:
        json.dump(d, f, indent=1)
    return path


def mark_changed(path, keys, process=None, filament=()):
    """Record in a sliced 3mf which process settings differ from the system preset. Studio's window, opening a
    project, starts from the system preset named in `inherits_group` and applies only the keys listed in
    `different_settings_to_system`; the command line leaves that list empty, so every override here (the seam, even
    the three walls) was dropped when Mike opened the file and showed the preset's value (2026-11-25: "aligned not
    random"). Projects Studio saved itself (in ~/Downloads) carry the system preset's name and that list, so these do
    too. Confirmed by Mike the same day ("random sticks now")."""
    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "Metadata/project_settings.config":
                cfg = json.loads(data)
                diff = cfg.get("different_settings_to_system") or [""]
                diff[0] = ";".join(sorted(set(filter(None, diff[0].split(";"))) | set(keys)))
                if filament:                                  # the list's second entry is the first filament's
                    diff[1] = ";".join(sorted(set(filter(None, diff[1].split(";"))) | set(filament)))
                cfg["different_settings_to_system"] = diff
                cfg["print_settings_id"] = process or PROCESS  # as Studio saves one: the system preset's own name,
                if cfg.get("inherits_group"):                 # nothing inherited, the changed keys listed
                    cfg["inherits_group"][0] = ""
                data = json.dumps(cfg, indent=4).encode()
            zout.writestr(item, data)
    os.replace(tmp, path)
    return diff[0]


def filament_list(mats):
    """A project's filaments in order: the plain ones, then each mix's two (the second first, as sliced and read
    2026-12-20), then the mixes. For [BROWN, GREEN]: BROWN, BLACK, YELLOW, GREEN."""
    out = [m for m in mats if m not in MIXES]
    for m in mats:
        if m in MIXES:
            out += [c for c in reversed(MIXES[m][:2]) if c not in out]
    return out + [m for m in mats if m in MIXES]


def kinds_of(fils):
    """Each filament's kind of hotend: the project's own colour through MAIN, a mix and its two filaments through
    OTHERS (as the gauge printed, 2026-12-22, whose green Mike found good)."""
    mixed = set(MIXES) | {c for m in MIXES.values() for c in m[:2]}
    return [MAIN if i == 0 and m not in mixed else OTHERS for i, m in enumerate(fils)]


def plate_settings(path, fils):
    """Make an unsliced project's settings those of Mike's printer and of a plate with these filaments (see the
    top): the rack, each filament's kind of hotend, their colours, the flush table, and what a mixed one is."""
    n = len(fils)
    kinds = [KIND[k] for k in kinds_of(fils)]
    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "Metadata/project_settings.config":
                cfg = json.loads(data)
                cfg["filament_colour"] = cfg["filament_multi_colour"] = [COLOURS[m] for m in fils]
                for k in ("filament_map", "filament_map_2", "filament_nozzle_map", "filament_volume_map"):
                    if k in cfg:
                        cfg[k] = cfg[k][:1] * n
                cfg.update(NOZZLES)
                cfg["filament_map_mode"], cfg["filament_volume_map"] = "Manual", kinds
                cfg["flush_volumes_matrix"] = ["0" if a == b else "280" for a in range(n) for b in range(n)]
                cfg["flush_volumes_vector"] = ["140"] * (2 * n)
                mixed = [m in MIXES for m in fils]
                if any(mixed):
                    part = lambda m: ",".join(str(fils.index(c) + 1) for c in MIXES[m][:2])
                    share = lambda m: f"{MIXES[m][2]:.4f},{1 - MIXES[m][2]:.4f}"
                    cfg["enable_mixed_color_sublayer"] = "1"
                    cfg["filament_colour_type"] = ["1" if x else "2" for x in mixed]
                    cfg["filament_is_mixed"] = ["1" if x else "0" for x in mixed]
                    cfg["filament_mixed_components"] = [part(m) if m in MIXES else "" for m in fils]
                    cfg["filament_mixed_sublayer_ratios"] = [share(m) if m in MIXES else "" for m in fils]
                    for k in ("filament_mixed_gradient", "filament_mixed_gradient_per_part"):
                        cfg[k] = ["0"] * n                # one colour throughout: the turtle's grades with height
                    for k in ("filament_mixed_gradient_curve", "filament_mixed_gradient_range"):
                        cfg[k] = [""] * n
                data = json.dumps(cfg, indent=4).encode()
            if item.filename == "Metadata/model_settings.config":     # the plate says it again
                text = data.decode()
                for key, value in (("filament_map_mode", "Manual"), ("filament_maps", " ".join(["1"] * n)),
                                   ("filament_volume_maps", " ".join(kinds))):
                    if f'key="{key}"' in text:
                        text = re.sub(rf'(<metadata key="{key}" value=")[^"]*', lambda m: m.group(1) + value, text)
                    else:
                        text = text.replace("<plate>", f'<plate>\n    <metadata key="{key}" value="{value}"/>', 1)
                data = text.encode()
            zout.writestr(item, data)
    os.replace(tmp, path)


def hotends(path):
    """[the kind of hotend each filament of a sliced project prints through], as its slice says."""
    with zipfile.ZipFile(path) as z:
        info = z.read("Metadata/slice_info.config").decode()
    return re.findall(r'<filament id="\d+"[^>]*volume_type="([^"]*)"', info)


def mix_order(path, fils, first=1):
    """What a sliced project's G-code does with its mixed filament: [(height above the plate, [(filament's name,
    its layer's thickness)])] for the lowest and the highest layer in which a filament from number first + 1 on
    prints (first = 1: anything but the project's own colour)."""
    with zipfile.ZipFile(path) as z:
        gcode = z.read("Metadata/plate_1.gcode").decode(errors="replace")
    z_now, tool, layers, inside, feature = None, 0, {}, False, False
    for line in gcode.splitlines():
        if line.startswith("; Z_HEIGHT:"):
            z_now, feature = float(line.split(":")[1]), False         # the layer's own thickness follows: not a part's
        elif line.startswith("; FEATURE:"):
            feature = True                            # a part's thickness is written after its feature's name
        elif line.startswith("; WIPE_TOWER_START"):
            inside = True
        elif line.startswith("; WIPE_TOWER_END"):
            inside = False
        elif re.fullmatch(r"T\d+\s*", line) and int(line[1:]) < len(fils):
            tool = int(line[1:])
        elif re.fullmatch(r"; LAYER_HEIGHT: \d+\.\d{6}", line):      # the prime tower's own, written before it starts
            feature = False
        elif line.startswith("; LAYER_HEIGHT:") and feature and not inside and tool >= first and z_now is not None:
            feature = False
            row = layers.setdefault(z_now, [])
            if not row or row[-1][0] != fils[tool]:
                row.append((fils[tool], round(float(line.split(":")[1]), 2)))
    heights = sorted(layers)
    return [(h, layers[h]) for h in (heights[:1] + heights[-1:])] if heights else []


def supports(path):
    """Whether a sliced project's G-code lays supports."""
    with zipfile.ZipFile(path) as z:
        return b"; FEATURE: Support" in z.read("Metadata/plate_1.gcode")


def _gcode(path):
    with zipfile.ZipFile(path) as z:
        return z.read("Metadata/plate_1.gcode").decode(errors="replace")


def brim(path):
    """Whether a sliced project's G-code lays a brim."""
    return "; FEATURE: Brim" in _gcode(path)


def plate_and_fan(path):
    """A sliced project's plate temperature (the highest it waits for) and the side fan's highest speed (0 to 255)."""
    g = _gcode(path)
    return (max(int(v) for v in re.findall(r"^M190 S(\d+)", g, re.M)),
            max([int(v) for v in re.findall(r"^M106 P2 S(\d+)", g, re.M)] or [0]))


def solid_run(path, least=400.0):
    """The longest run of layers in a row, above the first three, that each lay more than `least` mm of solid
    filament (bridge, solid infill or top surface), and the height it ends at."""
    best, run = (0, 0.0), 0
    for n, layer in enumerate(re.split(r"; CHANGE_LAYER", _gcode(path))[1:], 1):
        z, cur, solid = re.search(r"; Z_HEIGHT: ([\d.]+)", layer), None, 0.0
        for line in layer.splitlines():
            if line.startswith("; FEATURE: "):
                cur = line[11:]
            elif cur in ("Bridge", "Internal solid infill", "Top surface") and line.startswith("G1"):
                m = re.search(r" E([\d.]+)", line)
                solid += float(m.group(1)) if m else 0.0
        run = run + 1 if n > 3 and solid > least else 0
        best = max(best, (run, float(z.group(1)) if z else 0.0))
    return best


def parts_of(path):
    """[(part's name, its filament)] of each object in a project."""
    with zipfile.ZipFile(path) as z:
        cfg = z.read("Metadata/model_settings.config").decode()
    return [re.findall(r'<part [^>]*>\s*<metadata key="name" value="([^"]*)"/>.*?<metadata key="extruder" value="(\d+)"/>', o, re.S)
            for o in re.findall(r"<object .*?</object>", cfg, re.S)]


def slice_info(path):
    """Print time (s) and filament (g) from a sliced 3mf."""
    with zipfile.ZipFile(path) as z:
        info = z.read("Metadata/slice_info.config").decode()
    t = re.search(r'key="prediction" value="(\d+)"', info)
    g = re.search(r'key="weight" value="([\d.]+)"', info)
    return (int(t.group(1)) if t else None), (float(g.group(1)) if g else None)


def main(only=None):
    """Slice box.JOBS: {project: ({part: copies}, material)}."""
    os.makedirs(OUT, exist_ok=True)
    work = os.path.join(OUT, ".work")                 # inside $HOME: the flatpak cannot see /tmp
    os.makedirs(work, exist_ok=True)
    machine = write(os.path.join(work, "machine.json"), {**flatten("machine", MACHINE), **NOZZLES})
    proc = flatten("process", PROCESS)
    proc.update(OVERRIDES)
    proc.update({"curr_bed_type": PLATE, "name": f"{PROCESS} (turtle box)", "inherits": PROCESS, "from": "User"})
    process = write(os.path.join(work, "process.json"), proc)
    only = sys.argv[1:] if only is None else only
    bad = [j for j in only if j not in box.JOBS]
    if bad:
        sys.exit(f"unknown project {bad}; projects: {list(box.JOBS)}")
    summary = {}
    if only and os.path.exists(os.path.join(OUT, "slices.json")):
        with open(os.path.join(OUT, "slices.json")) as f:
            summary = {k: v for k, v in json.load(f).items() if k in box.JOBS}
    for old in os.listdir(OUT):                       # a project no longer in box.JOBS leaves no file behind
        if old.endswith("_H3C.3mf") and old[:-len("_H3C.3mf")] not in box.JOBS:
            os.remove(os.path.join(OUT, old))
    for name, (parts, mat) in box.JOBS.items():
        if only and name not in only:
            continue
        mats = mat.split("+")
        fils = filament_list(mats)
        files = [write(os.path.join(work, f"filament_{m}.json"), flatten("filament", FILAMENTS[m])) for m in fils]
        warm = JOB_FILAMENT.get(name, {})
        if warm:
            files[0] = write(os.path.join(work, f"filament_{fils[0]}_{name}.json"), {**flatten("filament", FILAMENTS[fils[0]]), **warm})
        srcs = [(os.path.join(STL, f"{p}.stl"), box.PARTS[p][2]) for p, n in parts.items() for _ in range(n)]
        path = os.path.join(OUT, f"{name}_H3C.3mf")
        extra = JOB_OVERRIDES.get(name, {})
        proc_job = process
        if extra:
            proc_job = write(os.path.join(work, f"process_{name}.json"), {**proc, **extra})

        def studio(args, out):
            r = subprocess.run(CLI + args + ["--outputdir", OUT, "--export-3mf", os.path.basename(out)],
                               capture_output=True, text=True, cwd=OUT)
            if r.returncode != 0 or not os.path.exists(out):
                print(r.stdout[-3000:], r.stderr[-3000:], sep="\n")
                sys.exit(f"Bambu Studio failed on {name} (exit {r.returncode})")

        note = []
        loose = os.path.join(OUT, f"{name}_loose.3mf")              # Studio writes beside the others: not kept
        lay = ["--load-settings", f"{machine};{proc_job}", "--load-filaments", ";".join(files), "--orient", "0", "--arrange", "1"]
        if len(fils) > 1:                             # one object, a part a filament
            ids = [str(fils.index(m) + 1) for _, m in srcs]
            lay += ["--load-filament-ids", ",".join(ids), "--assemble"]
        studio(lay + [src for src, _ in srcs], loose)
        plate_settings(loose, fils)
        if len(fils) > 1:
            got = parts_of(loose)
            want = [[(os.path.basename(src), i) for (src, _), i in zip(srcs, ids)]]
            assert got == want, f"{name}: the project's parts and filaments are {got}, not {want}"
        studio(["--slice", "0", loose], path)
        os.remove(loose)
        through = hotends(path)
        assert through == kinds_of(fils)[:len(through)], f"{name}: sliced through {through}"
        if len(fils) > 1:
            order = mix_order(path, fils, 1 if kinds_of(fils)[0] == MAIN else 0)
            note.append("filaments " + ", ".join(f"{i + 1} {m.lower()}" for i, m in enumerate(fils)))
            for h, row in order:
                note.append(f"at {h:g} mm: " + " then ".join(f"{m.lower()} {t:g}" for m, t in row))
        t, g = slice_info(path)
        assert supports(path) == (extra.get("enable_support") == "1"), f"{name}: supports are not as asked"
        if extra.get("enable_support") == "1":
            note.append("on supports from the plate")
        if "brim_width" in extra:
            assert brim(path), f"{name}: no brim in its G-code"
            note.append(f"a brim {extra['brim_width']} mm wide")
        if "top_shell_layers" in extra:
            run, z = solid_run(path)
            assert run <= int(extra["top_shell_layers"]), f"{name}: {run} solid layers in a row, ending at {z} mm"
            note.append(f"{run} solid layers under the pocket, to {z:g} mm")
        if warm:
            got = plate_and_fan(path)
            want = (int(warm["textured_plate_temp"][0]), round(int(warm["additional_cooling_fan_speed"][0]) * 2.55))
            assert got == want, f"{name}: the plate and the side fan are {got} in its G-code, not {want}"
            note.append(f"the plate at {want[0]} C, the side fan {warm['additional_cooling_fan_speed'][0]} %")
        mark_changed(path, {**OVERRIDES, **extra}, PROCESS, warm)
        summary[name] = {"copies": parts, "material": mat, "filaments": fils, "filament": [FILAMENTS[m] for m in fils],
                         "hotends": through, "time_s": t, "grams": g, "note": "; ".join(note)}
        print(f"{name:20} {mat:10}  {t / 3600 if t else 0:5.1f} h  {g or 0:6.0f} g  {'; '.join(note)}")
    for f in os.listdir(OUT):                         # the slicer's leftovers
        if f.endswith((".gcode", ".json", "_loose.3mf")) and not f.startswith("slices"):
            os.remove(os.path.join(OUT, f))
    summary = {k: summary[k] for k in box.JOBS if k in summary}        # in the projects' own order
    with open(os.path.join(OUT, "slices.json"), "w") as f:
        json.dump(summary, f, indent=1)


if __name__ == "__main__":
    main()
