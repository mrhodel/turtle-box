"""export/drive/: the folder that goes on the thumb drive in the box, for Jean (Mike, 2026-12-24: "The drive should
contain the concepts, design, build and anything else that may be of interest"). Copies of what the other scripts
made, and a start page. Nothing here is drawn or computed: run it last.

    .venv/bin/python drive.py      (after page.py and sheet.py)

It also writes `export/web/`, the same folder made to be served as a web site (Mike, 2026-12-25: to share with
friends "that doesn't involve unziping", Windows and iPhone): the start page is `index.html`, the three folders a
card opens (parts, program, photos) each have a page listing their files, since a web server shows no folder, and
every page asks search engines to leave it out. That folder is a git repository of its own (public,
github.com/mrhodel/turtle-box, served by GitHub Pages): its `.git` is kept when the folder is made again. See the
README for how it is sent.

The turtle's own file is its designer's and is not put on the drive. `drive_note.txt`, if Mike writes one, is his
own words to Jean and goes at the top of the start page: its last line is who it is from. `photos/`, if he fills
it, is shown under the note, side by side at one height; a picture of the same name in `photos/full/` is the one a
click opens (his two of 24 December: the crops he chose, cut again from the full-size ones, which lie in `full/`;
neither carries the camera's own data, which had the place in it). Neither is kept in the repo.
"""

import html
import json
import pathlib
import re
import shutil
import subprocess

import markdown
from PIL import Image

import box
import linkage as L
import params as P

HERE = pathlib.Path(__file__).parent
EXPORT = HERE / "export"
OUT = EXPORT / "drive"
WEB = EXPORT / "web"
START = "START HERE.html"
NOINDEX = '<meta name="robots" content="noindex">'
SITE = "https://mrhodel.github.io/turtle-box/"
FOLDERS = {            # a card that opens a folder: on the web, a page listing it
    "parts": ("The parts", "The shapes as STL files (<code>stl/</code>), and the projects sliced for a Bambu H3C "
                           "printer (<code>print/</code>), which Bambu Studio opens. The build sheet's part 2 says "
                           "which project is which colour and how each was printed."),
    "program": ("The program", "The Python files that draw the box, work out its motion and check it. "
                               "<code>README.md</code> is the log as it was written, <code>CLAUDE.md</code> the "
                               "project's own rules, <code>params.py</code> every dimension."),
    "photos": ("Photos", "The finished box, 24 December 2026: as shown on the start page, and whole in "
                         "<code>full/</code>."),
}
PICTURES = (".jpg", ".jpeg", ".png", ".webp")
PHOTO_ALT = {"1_open": "The box open: the turtle up on its turntable, its back in the lid's mirror",
             "2_shut": "The box shut, the gears on its side and the flower on its lid"}
PHOTO_CAPTION = "The box as built, 24 December 2026. Click a picture for the whole photo."

CSS = """
:root { --wood: #c8a27a; --dark: #2e2a26; --ink: #2b2623; --soft: #6d635b; --paper: #f7f2ea; --card: #fffdf9;
        --line: #e0d5c5; --green: #3f6b3a; }
* { box-sizing: border-box; }
body { margin: 0; background: var(--paper); color: var(--ink);
       font: 17px/1.55 Georgia, "DejaVu Serif", "Times New Roman", serif; }
main { max-width: 920px; margin: 0 auto; padding: 40px 22px 60px; }
h1 { font-size: 44px; line-height: 1.1; margin: 0 0 6px; letter-spacing: -0.5px; }
h2 { font-size: 24px; margin: 44px 0 10px; padding-top: 16px; border-top: 2px solid var(--wood); }
p { margin: 10px 0; }
.sub { color: var(--soft); font-size: 19px; margin: 0 0 22px; }
.note { background: var(--card); border-left: 4px solid var(--green); padding: 16px 20px; margin: 22px 0;
        font-size: 21px; font-style: italic; }
.note p { margin: 0; }
.note .from { font-style: normal; font-size: 17px; color: var(--soft); margin-top: 8px; text-align: right; }
.shots { display: flex; gap: 12px; align-items: flex-start; margin: 22px 0 6px; }
.shots a { display: block; min-width: 0; }
.shots img { width: 100%; height: auto; display: block; border-radius: 6px; }
@media (max-width: 560px) { .shots { display: block; } .shots a { margin-bottom: 12px; } }
figure { margin: 22px 0; }
figure img { max-width: 100%; height: auto; display: block; border-radius: 6px; background: #fff; }
figcaption, .cap { color: var(--soft); font-size: 15px; margin-top: 6px; }
.facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 10px; margin: 18px 0;
         padding: 0; list-style: none; }
.facts li { background: var(--card); border: 1px solid var(--line); border-radius: 6px; padding: 12px 14px; }
.facts b { display: block; font-size: 26px; line-height: 1.2; }
.facts span { color: var(--soft); font-size: 15px; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin: 16px 0; }
.cards a { display: block; background: var(--card); border: 1px solid var(--line); border-radius: 6px;
           padding: 16px 18px; color: inherit; text-decoration: none; }
.cards a:hover, .cards a:focus { border-color: var(--wood); box-shadow: 0 2px 10px rgba(80, 60, 30, 0.12); }
.cards b { display: block; font-size: 20px; color: var(--green); margin-bottom: 4px; }
.cards span { color: var(--soft); font-size: 15.5px; }
.who { border-collapse: collapse; width: 100%; }
.who th, .who td { text-align: left; vertical-align: top; padding: 8px 10px 8px 0; border-bottom: 1px solid var(--line); }
.who th { white-space: nowrap; width: 1%; padding-right: 22px; }
footer { color: var(--soft); font-size: 14.5px; margin-top: 46px; }
code { font: 0.9em "DejaVu Sans Mono", Consolas, monospace; background: #efe7da; padding: 1px 4px; border-radius: 3px; }
table { border-collapse: collapse; }
.log th, .log td { border: 1px solid var(--line); padding: 4px 8px; text-align: left; vertical-align: top; }
.log h1 { font-size: 34px; } .log h2 { font-size: 21px; }
.files td { border-bottom: 1px solid var(--line); padding: 6px 22px 6px 0; }
.log { overflow-wrap: anywhere; } .log table { display: block; overflow-x: auto; }
"""


def page(title, body, cls="", web=False):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">{NOINDEX if web else ""}'
            f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)}</title>'
            f'<style>{CSS}</style></head><body><main class="{cls}">\n{body}\n</main></body></html>\n')


def copy_all(src, dst, pattern):
    dst.mkdir(parents=True, exist_ok=True)
    names = sorted(p for p in src.glob(pattern) if p.is_file())
    for p in names:
        shutil.copy2(p, dst / p.name)
    return names


def size_words(n):
    return f"{n / 1e6:.1f} MB" if n >= 1e6 else f"{max(1, round(n / 1e3))} kB"


def folder_pages(out, start):
    """A page in each folder a card opens, and in each folder under it: its files, with their sizes."""
    for top, (title, words) in FOLDERS.items():
        if not (out / top).is_dir():
            continue
        for folder in [out / top] + sorted(p for p in (out / top).rglob("*") if p.is_dir()):
            rel = folder.relative_to(out)
            up = "../" * len(rel.parts)
            rows = [f'<tr><td><a href="{html.escape(p.name)}/">{html.escape(p.name)}/</a></td><td>folder</td></tr>'
                    for p in sorted(folder.iterdir()) if p.is_dir()]
            rows += [f'<tr><td><a href="{html.escape(p.name)}">{html.escape(p.name)}</a></td>'
                     f'<td>{size_words(p.stat().st_size)}</td></tr>'
                     for p in sorted(folder.iterdir()) if p.is_file() and p.name != "index.html"]
            back = (f'<p><a href="{up}{start}">&larr; the start page</a>'
                    + (f' &middot; <a href="../">{html.escape(rel.parts[-2])}/</a>' if len(rel.parts) > 1 else "") + "</p>")
            body = (f'{back}\n<h1>{title}{"" if folder == out / top else ": " + html.escape("/".join(rel.parts[1:]))}</h1>\n'
                    f'<p>{words}</p>\n<table class="files">\n' + "\n".join(rows) + "\n</table>")
            (folder / "index.html").write_text(page(f"The turtle box: {title.lower()}", body, "log", web=True))


def build(out=OUT, web=False):
    start = "index.html" if web else START
    here, this = ("here", "This page") if web else ("on this drive", "This drive")
    if out.exists():
        for p in out.iterdir():                    # the web folder's own .git stays
            if p.name != ".git":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
    out.mkdir(parents=True, exist_ok=True)

    # the ideas: the concepts page and its pictures, without its web fonts (the drive is read offline)
    page_ = (EXPORT / "concepts.html").read_text()
    page_ = re.sub(r'<link[^>]*fonts\.googleapis\.com[^>]*>\n?', "", page_)
    assert "googleapis" not in page_, "the concepts page still asks the web for something"
    (out / "ideas").mkdir()
    if web:
        page_ = page_.replace("<head>", "<head>" + NOINDEX, 1)
        assert NOINDEX in page_
    (out / "ideas" / "concepts.html").write_text(page_)
    views = copy_all(EXPORT / "views", out / "ideas" / "views", "*.png")

    # the build sheet: one file, its sketches inside it
    (out / "build").mkdir()
    sheet_ = (EXPORT / "sheet" / "BUILD_SHEET.html").read_text()
    if web:
        # the sheet is made for paper: on a phone it gets a page's width to lay itself out in, and a margin
        sheet_ = sheet_.replace("<head>", "<head>" + NOINDEX + '<meta name="viewport" content="width=device-width, '
                                'initial-scale=1"><style>@media screen and (max-width: 700px) { body { padding: 0 10px; } '
                                'img { max-width: 100%; height: auto; } }</style>', 1)
        assert NOINDEX in sheet_
    (out / "build" / "BUILD_SHEET.html").write_text(sheet_)

    # the parts, to print another
    stls = copy_all(EXPORT / "stl", out / "parts" / "stl", "*.stl")
    projects = copy_all(EXPORT / "print", out / "parts" / "print", "*_H3C.3mf")

    # the program that draws it, and its log
    sources = copy_all(HERE, out / "program", "*.py")
    for name in ("README.md", "CLAUDE.md", "requirements.txt"):
        shutil.copy2(HERE / name, out / "program" / name)
    for name in ("box.json", "linkage.json"):
        shutil.copy2(EXPORT / name, out / "program" / name)
    lost = [p.name for p in (out / "program").iterdir() if p.suffix in (".3mf", ".npz", ".stl")]
    assert not lost and not list(out.rglob("turtle_cloud*")), "the turtle's own file is not ours to hand on"
    log = markdown.markdown((HERE / "README.md").read_text(), extensions=["tables", "sane_lists"])
    (out / "log.html").write_text(page("The turtle box: the log", f'<p><a href="{start}">&larr; back</a></p>\n' + log, "log", web))

    # Mike's own: his note to Jean, his photos
    note = HERE / "drive_note.txt"
    note_html = ""
    if note.exists():
        lines = [x.strip() for x in note.read_text().splitlines() if x.strip()]
        words, sender = (lines[:-1], lines[-1]) if len(lines) > 1 else (lines, "")
        note_html = ('<div class="note">' + "".join(f"<p>{html.escape(x)}</p>" for x in words)
                     + (f'<p class="from">{html.escape(sender)}</p>' if sender else "") + "</div>")
    photos = []
    if (HERE / "photos").is_dir():
        photos = [p for p in sorted((HERE / "photos").iterdir()) if p.suffix.lower() in PICTURES]
        for p in photos:
            (out / "photos").mkdir(exist_ok=True)
            shutil.copy2(p, out / "photos" / p.name)
        if (HERE / "photos" / "full").is_dir():
            copy_all(HERE / "photos" / "full", out / "photos" / "full", "*")
    photos_html = ""
    if photos:
        shots = []
        for p in photos:
            with Image.open(p) as im:
                assert not im.getexif(), f"{p.name} still carries its camera's data"
                w, h = im.size
            full = f"photos/full/{p.name}" if (HERE / "photos" / "full" / p.name).exists() else f"photos/{p.name}"
            # a share of the row in proportion to its shape: the pictures come out one height
            shots.append(f'<a href="{html.escape(full)}" style="flex: {w / h:.3f}"><img src="photos/{html.escape(p.name)}" '
                         f'width="{w}" height="{h}" alt="{html.escape(PHOTO_ALT.get(p.stem, "The box"))}"></a>')
        photos_html = ('<div class="shots">\n' + "\n".join(shots) + "\n</div>\n"
                       f'<p class="cap">{PHOTO_CAPTION}</p>')

    # the numbers, from the drawing
    box_, _ = L.concepts()["gears"]
    slices = json.loads((EXPORT / "print" / "slices.json").read_text())
    whole = [k for k in box.JOBS if not k.startswith("trial_") and k != "box_gauge" and k not in box.REFIT_JOBS]
    pieces = sum(n for k in whole for n in box.JOBS[k][0].values()) - 2          # one flower of the three is used
    screws = sum(n for n, _ in P.SCREWS.values()) + sum(n for n, _ in P.SCREWS_BOX.values())
    hours = sum(slices[k]["time_s"] for k in whole) / 3600
    grams = sum(slices[k]["grams"] for k in whole)
    teeth = P.GEARS["teeth"]
    commit = subprocess.run(["git", "log", "-1", "--format=%h, %ad", "--date=format:%-d %B %Y"], cwd=HERE,
                            capture_output=True, text=True).stdout.strip()
    days = subprocess.run(["git", "log", "--reverse", "--format=%ad", "--date=format:%-d %B"], cwd=HERE,
                          capture_output=True, text=True).stdout.split("\n")[0]

    body = f"""<h1>The turtle box</h1>
<p class="sub">How it was made &middot; Christmas {P.INSCRIPTION[-1]}</p>
{note_html}
{photos_html}
<p>{this} goes with the box{', as the thumb drive in it did' if web else ''}. It holds everything behind it: the three ideas it started from, the sums and the
drawings, the sheet it was built from with what went wrong on the way, and the files to print another one.</p>

<ul class="facts">
<li><b>{box_['width']:.0f} &times; {box_['depth']:.0f} &times; {box_['height']:.0f}</b><span>millimetres</span></li>
<li><b>{box_['travel']:.0f} mm</b><span>the floor rises as the lid opens</span></li>
<li><b>{len(teeth)} a side</b><span>toothed parts: {', '.join(str(t) for t in teeth)} teeth</span></li>
<li><b>{pieces}</b><span>printed pieces</span></li>
<li><b>{screws}</b><span>screws, no glue</span></li>
<li><b>{hours:.0f} hours</b><span>of printing, {grams:.0f} g of PLA</span></li>
</ul>

<h2>How it works</h2>
<p>On each side a toothed quadrant on the lid turns three gears and a crank wheel. The wheel's pin drives a short rod
to a crank, whose shaft goes through the wall to an arm inside. Two arms a side carry the floor, so it stays level
as it rises, and the turtle arrives at the rim as the lid comes to rest at {box_['lid_open']:.0f} degrees. Just before
that the rod passes the wheel's centre, and from there the floor's own weight holds the lid open: there is no catch.
The mirror in the lid shows the turtle's back.</p>
<figure><img src="ideas/views/box.png" alt="The box as drawn, shut and open, with its gears on the side">
<figcaption>The box as it was drawn, shut and open.</figcaption></figure>
<figure><img src="ideas/views/section_gears.png" alt="Side view of the box at three lid angles, the gears and the lift drawn over a section through the middle">
<figcaption>From the side: shut, half open, open.</figcaption></figure>

<h2>What is {here}</h2>
<div class="cards">
<a href="ideas/concepts.html"><b>The ideas</b><span>Three ways to lift a turtle out of a box (gears, side rods, a
chest), their numbers, and why the gears won. The mirror, the carving, the colours.</span></a>
<a href="build/BUILD_SHEET.html"><b>The build sheet</b><span>What to print and how, every step of putting it together
with its sketches, the tests, and (part 7) what was found on the way, day by day.</span></a>
<a href="log.html"><b>The log</b><span>The project's own record from {days} on: each decision, each thing that did
not fit, and what was changed for it.</span></a>
<a href="parts/"><b>The parts</b><span>{len(stls)} shapes as STL files, and {len(projects)} projects sliced for a Bambu H3C
printer: enough to print the box again, or one piece of it.</span></a>
<a href="program/"><b>The program</b><span>The box is not drawn by hand: {len(sources)} Python files draw it, work out its
motion and check it. Every dimension is in <code>params.py</code>.</span></a>
{'<a href="photos/"><b>Photos</b><span>The finished box, as shown above and whole.</span></a>' if photos else ''}
</div>

<h2>Who did what</h2>
<table class="who">
<tr><th>Mike</th><td>The idea and every choice along the way; the printing, the assembly and each test on the bench.</td></tr>
<tr><th>Kim</th><td>The looks, with Mike: the plain carving, the words on the front, the colours.</td></tr>
<tr><th>Claude</th><td>An AI, made by Anthropic: the sums and the program that draws the parts, written with Mike over
six days.</td></tr>
<tr><th>The turtle</th><td>&ldquo;Colorful Little Turtle&rdquo; (kleine Schildkr&ouml;te), a model published on MakerWorld by
its designer, printed by Mike. Its file is its designer's and is not {here}.</td></tr>
</table>
<footer>The files as they stood at {commit}. To draw the parts again: Python 3.12, <code>pip install -r
program/requirements.txt</code>, then the scripts in the order <code>program/CLAUDE.md</code> gives.</footer>
"""
    (out / start).write_text(page("The turtle box: how it was made", body, web=web))
    if web:
        folder_pages(out, start)
        (out / ".nojekyll").write_text("")            # GitHub Pages: serve the files as they are
        (out / "README.md").write_text(f"# The turtle box\n\nA printed gift box that lifts a turtle as its lid opens: "
                                       f"how it was made.\n\nThe pages: {SITE}\n")
        for p in out.rglob("*.html"):
            assert NOINDEX in p.read_text(), f"{p} does not ask to be left out of search"

    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file() and ".git" not in p.parts)
    print(f"wrote {out}: {sum(1 for p in out.rglob('*') if p.is_file() and '.git' not in p.parts)} files, {size / 1e6:.0f} MB, "
          f"{len(views)} pictures, {len(stls)} STLs, {len(projects)} projects, {len(photos)} photos"
          + ("" if note.exists() else "; no drive_note.txt"))


if __name__ == "__main__":
    build()
    build(WEB, web=True)
