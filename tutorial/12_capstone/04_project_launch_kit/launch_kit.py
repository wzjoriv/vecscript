"""# Project: a launch kit

You will build: everything a small app needs on launch day, from one brand hue: a theme and a logo, an icon
set, store screenshots in phones and a landing page in a browser, a 3D hero image, charts of the beta, a promo
GIF and video, a pitch deck and a press sheet, with one slider that restyles all of it, and one
`vecscript build` that writes every file.

The app is Tideline, a made-up habit tracker. Run the lesson from this folder with ``python launch_kit.py``, or
open ``launch_kit.ipynb``. It needs the ``office`` and ``3d`` extras (``pip install "vecscript[office,3d]"``),
and ``widget`` for the slider.

Skills from the whole course: themes of your own (module 3), icons and layout (modules 2 and 6), mockups and
charts (module 11), 3D (module 8), scenes (module 7), PowerPoint and PDF (module 10), sliders (module 9), and
projects, logos and a brand from one hue (this module).
"""

import subprocess
import sys

from components import app_screen, beta

import vecscript as vs
from vecscript import scene3d

# %% [markdown]
# This folder is a project (lesson 12.1). `vecscript.toml` says what to build and names this very file as
# the entry: `vecscript build` imports `launch_kit.py` and draws the pages of its `outputs`. `theme.toml`
# holds the brand: a name, a tagline and one hue, with every color worked out from `{brand.hue}` as in
# lesson 12.3, so the hue is written once.
#
# ```toml
# [brand]
# name = "Tideline"
# tagline = "Small habits, steady tides"
# hue = 250
#
# [palette]
# primary = "=oklch(0.55, 0.15, {brand.hue})"
# accent = "=oklch(0.80, 0.14, {brand.hue} + 140)"
# ```
#
# `vs.Project.current()` is the project around this lesson, and its `theme` is that file, read.
# `components/` holds the app's screens and reads the beta numbers from `assets/data/`, so the lesson
# only shows the launch kit itself.

# %%
kit = vs.Project.current()
BRAND = kit.theme
NAME, TAGLINE, SITE = BRAND.data.brand.name, BRAND.data.brand.tagline, BRAND.data.brand.site
BRAND.palette

# %% [markdown]
# Every piece of the kit is a page of the project: a function that draws on the document it is given, in
# that document's theme. `HUE` is the slider (lesson 9.3) for all of them. It is a `vs.widgets.ThemeKey`: it
# sets the theme key `brand.hue` while a page draws, so every color worked out from `{brand.hue}` follows,
# and no page needs a hue parameter. It starts at the hue `theme.toml` gives.
#
# `kit.draw(page)` draws a page as `vecscript build` does: on a page of the project, in its theme. To use a
# page inside another, hand it a fresh `vs.Document()`, which takes the theme in effect.

# %%
HUE = vs.widgets.ThemeKey("brand.hue", vs.widgets.Slider(0, 360, step=1, format="{:.0f}°"))

# %% [markdown]
# The logo: the sun over two lines of tide on a rounded tile. The first wave sits a little below the tile's
# center, the second just under the first, and the sun hangs from the tile's top right corner.

# %%
@vs.widgets.controls(hue=HUE)
def logo(doc: vs.Document, size: float = 120) -> vs.Document:
    """The Tideline mark on a rounded tile, *size* wide."""
    palette = doc.theme.palette
    doc.width, doc.height = size, size
    tile = doc.rect(width=size, height=size, rx=size * 0.24, fill=palette.primary)
    wave = vs.paths.wave(0, 0, size * 0.56, amplitude=size * 0.06, wavelength=size * 0.28, fill="none",
                         stroke=palette.on_primary, stroke_width=size * 0.075, stroke_linecap="round")
    first = doc.add(wave)
    first.align(tile, "center", offset=(0, size * 0.1))
    second = doc.add(wave.clone())
    second.below(first, gap=size * 0.08)
    sun = doc.circle(r=size * 0.11, fill=palette.accent)
    sun.align(tile, "center", to="top_right", offset=(-size * 0.3, size * 0.3))
    return doc


kit.draw(logo)

# %% [markdown]
# One hue, many brands: the same logo at five hues. `BRAND.replace(data=...)` is the brand at another hue,
# and `with` makes it the theme in effect for the logo. Pick one you like and write it into `theme.toml`.

# %%
strip = vs.HStack(gap=16)
for hue in (10, 70, 150, 250, 310):
    with BRAND.replace(data={"brand": {"hue": hue}}):
        mark = logo(vs.Document(), 72)

    label = vs.text(f"{hue}°", font_size=13)
    strip.add(vs.VStack(mark, label, gap=8, align="center"))
row = vs.Document(theme=BRAND)
row.add(strip)
row.fit_to_content(padding=12)

# %% [markdown]
# The icon set: the app's four features, each a built-in icon (lesson 2.6) on a tile of the brand color,
# with its name under it.

# %%
FEATURES = {"Check in": "ui.check", "Streaks": "social.trophy", "Reminders": "ui.bell", "Insights": "data.line_chart"}


@vs.widgets.controls(hue=HUE)
def icons(doc: vs.Document) -> vs.Document:
    """The feature icons in a row, each on a tile with its name."""
    palette = doc.theme.palette
    row = vs.HStack(gap=28, padding=24, fill=palette.background)
    for name, icon in FEATURES.items():
        symbol = vs.icon(icon, size=36, color=palette.on_primary)
        tile = vs.Overlay(symbol, padding=18, fill=palette.primary, corner_radius=20)
        label = vs.text(name, font_size=14, fill=palette.ink)
        row.add(vs.VStack(tile, label, gap=10, align="center"))
    doc.add(row)
    return doc.fit_to_content()


kit.draw(icons)

# %% [markdown]
# Store screenshots: the app's two screens (from `components/app.py`) in phones (lesson 11.1's mockups),
# each under a line of what it does, on the brand color.

# %%
@vs.widgets.controls(hue=HUE)
def store(doc: vs.Document) -> vs.Document:
    """Two store screenshots side by side: a caption over a phone showing one screen of the app."""
    palette = doc.theme.palette
    shots = vs.HStack(gap=24)
    for caption, view in (("Every habit, one tap", "today"), ("See your streaks grow", "insights")):
        title = vs.text(caption, font_size=26, font_weight="bold", fill=palette.on_primary)
        phone = vs.mockups.Phone(app_screen(doc.theme, view))
        shots.add(vs.VStack(title, phone, gap=28, align="center", padding=(40, 32), fill=palette.primary,
                            corner_radius=28))
    doc.add(shots)
    return doc.fit_to_content()


kit.draw(store)

# %% [markdown]
# The landing page, in a browser: the name, the tagline and a button on the left, the app in a phone on the
# right. A `Spacer` pushes the two apart, so the page lays itself out at any width.

# %%
@vs.widgets.controls(hue=HUE)
def web(doc: vs.Document) -> vs.Document:
    """The landing page of the app in a browser window."""
    palette = doc.theme.palette
    words = vs.VStack(
        vs.HStack(logo(vs.Document(), 40), vs.text(NAME, font_size=24, font_weight="bold", fill=palette.ink), gap=12,
                  align="center"),
        vs.text(TAGLINE, font_size=40, font_weight="bold", fill=palette.ink),
        vs.text("A calm habit tracker for busy people.", font_size=18, fill=palette.muted),
        vs.HStack(vs.text("Join the beta", font_size=16, font_weight="bold", fill=palette.on_accent),
                  padding=(14, 24), fill=palette.accent, corner_radius=24),
        gap=22)
    phone = vs.mockups.Phone(app_screen(doc.theme), shape="punch_hole").scale(0.62)
    page = vs.HStack(words, vs.Spacer(), phone, width=1040, height=560, padding=(40, 72), align="center",
                     fill=palette.background)
    doc.add(vs.mockups.Browser(page, (1040, 560), address=f"https://{SITE}", tabs=[NAME]))
    return doc.fit_to_content(padding=16)


kit.draw(web)

# %% [markdown]
# The hero image is 3D (module 8): one block per habit, as tall as its beta streak, in a row that steps up
# toward the sun. The words sit over the view's top left corner.

# %%
@vs.widgets.controls(hue=HUE)
def hero(doc: vs.Document, width: float = 640, height: float = 360) -> vs.Document:
    """A 3D picture of the habit streaks under the sun, with the name and the tagline over it."""
    palette = doc.theme.palette
    world = scene3d.World(background=palette.background.hex)
    steps = world.add(scene3d.Stack3D(gap=0.2, align="start"))
    streaks = sorted(beta().habits.values())
    for index, days in enumerate(streaks):
        color = palette.primary.tint(0.45 - index * 0.15)
        steps.add(scene3d.box(0.8, days / 8, 0.8, material=scene3d.Lambert(color.hex)))
    tallest = steps.children[-1].world_bbox
    sun = world.add(scene3d.sphere(0.4, segments=24, rings=12, material=scene3d.Flat(palette.accent.hex)))
    spot = tallest.top_center + (0.2, 1.0, 0)
    sun.translate(spot.x, spot.y, spot.z)
    floor = scene3d.plane(9, 5, material=scene3d.Flat(palette.primary.tint(0.88).hex, double_sided=True))
    world.add(floor).translate(0, steps.bbox.bottom, 0)
    camera = scene3d.PerspectiveCamera(fov=32).orbit(azimuth=24, elevation=16, distance=12, target=(-1.4, 1.6, 0))
    doc.width, doc.height = width, height
    view = doc.add(scene3d.View3D(world, camera, width=width, height=height))
    words = doc.add(vs.VStack(vs.text(NAME, font_size=width / 16, font_weight="bold", fill=palette.ink),
                              vs.text(TAGLINE, font_size=width / 36, fill=palette.muted), gap=width / 64))
    words.align(view, "top_left", offset=(width / 18, width / 18))
    return doc


kit.draw(hero)

# %% [markdown]
# The beta in numbers (lesson 11.2): testers each week as bars, and the share still using the app as a line.
# Charts take their colors from the theme, so they follow the brand too.

# %%
@vs.widgets.controls(hue=HUE)
def results(doc: vs.Document) -> vs.Document:
    """Two charts of the beta under a title."""
    data = beta()
    testers = vs.charts.Bar(dict(zip(data.weeks, data.testers, strict=True)), highlight=data.weeks[-1], values=True,
                            y_label="Testers", width=360, height=220)
    kept = vs.charts.Line({"still using it (%)": data.kept}, labels=data.weeks, markers=True, width=360, height=220)
    board = vs.VStack(vs.charts.Title("Eight weeks of beta", subtitle=f"{data.testers[-1]} testers, rated {data.rating}"),
                      vs.HStack(testers, kept, gap=32), gap=14, padding=24, fill=doc.theme.palette.background)
    doc.add(board)
    return doc.fit_to_content()


kit.draw(results)

# %% [markdown]
# The promo is a scene (lesson 7.3): the logo pops in, the name and the tagline rise under it, then a phone
# slides up beside them. `vecscript build` writes it as a GIF and an MP4. A scene reads its theme while it
# plays, after the page has drawn, so it takes no `ThemeKey`: the hue is a parameter of the scene instead,
# with a slider of the same name, `hue`, and `vecscript preview` moves both together.

# %%
@vs.widgets.controls(hue=vs.widgets.Slider(0, 360, step=1, format="{:.0f}°"))
class Promo(vs.video.Scene):
    width, height, fps, duration = 480, 270, 12, 3.5

    def __init__(self, hue: float = BRAND.data.brand.hue) -> None:
        self.look = BRAND.replace(data={"brand": {"hue": hue}})
        super().__init__()

    def build(self, doc: vs.Document) -> None:
        palette = self.look.palette
        doc.theme = self.look
        stage = doc.rect(width=self.width, height=self.height, fill=palette.ink)
        mark = doc.add(logo(vs.Document(theme=self.look), 72)).align(stage, "center_left", offset=(48, -40))
        name = doc.text(NAME, font_size=34, font_weight="bold", fill=palette.background).below(mark, gap=14, align="left")
        line = doc.text(TAGLINE, font_size=15, fill=palette.accent).below(name, gap=8, align="left")
        phone = doc.add(vs.mockups.Phone(app_screen(self.look))).scale(0.42)
        phone.align(stage, "bottom_right", offset=(-48, 60))
        mark.animate.pop_in(0.6)
        name.animate.drift_in("bottom", 0.6, begin=0.5)
        line.animate.fade_in(0.6, begin=0.9)
        phone.animate.slide_in("bottom", 0.8, distance=200, begin=1.3)


Promo().snapshot(3.5)

# %% [markdown]
# The pitch deck: the hero image as its cover, then three slides on one frame. `slide` lays a small label
# and a headline out in a column and centers the content in the room left under them, so every slide
# places its parts the same way. The slides reuse the pieces above, each scaled to the room it has: a
# document goes into a layout as it is, and wrapped in a `vs.Overlay` (a plain box around it) it scales.

# %%
SLIDE = (960, 540)


def slide(doc: vs.Document, label: str, title: str, content: vs.Document, height: float) -> vs.Document:
    """A 16:9 slide on *doc*: a label and a headline, and *content* scaled to *height* and centered under them."""
    palette = doc.theme.palette
    doc.width, doc.height = SLIDE
    kicker = vs.text(label.upper(), font_size=14, font_weight="bold", letter_spacing=2, fill=palette.primary)
    headline = vs.text(title, font_size=40, font_weight="bold", fill=palette.ink)
    picture = vs.Overlay(content)
    picture.scale(height / content.view_box.height)
    room = vs.HStack(picture, width="100%", height="100%", justify="center", align="center")
    doc.add(vs.VStack(kicker, headline, room, width=SLIDE[0], height=SLIDE[1], padding=56, gap=18,
                      fill=palette.background))
    return doc


@vs.widgets.controls(hue=HUE)
def cover(doc: vs.Document) -> vs.Document:
    """The first slide: the hero image."""
    return hero(doc, *SLIDE)


@vs.widgets.controls(hue=HUE)
def features(doc: vs.Document) -> vs.Document:
    """The second slide: the icon set."""
    return slide(doc, "What it does", "Four things, done well", icons(vs.Document()), 200)


@vs.widgets.controls(hue=HUE)
def screens(doc: vs.Document) -> vs.Document:
    """The third slide: the store screenshots."""
    return slide(doc, "The app", "Built for one tap a day", store(vs.Document()), 330)


@vs.widgets.controls(hue=HUE)
def traction(doc: vs.Document) -> vs.Document:
    """The last slide: the beta charts."""
    return slide(doc, "Beta", "People kept coming back", results(vs.Document()), 320)


DECK = [cover, features, screens, traction]
grid = vs.Grid(columns=2, gap=12)
for make in DECK:
    small = vs.Overlay(kit.draw(make))
    small.scale(0.5)
    grid.add(small)
slides = vs.Document(theme=BRAND)
slides.add(grid)
slides.fit_to_content(padding=12)

# %% [markdown]
# The press sheet: one A4 page with the hero image, three numbers from the beta, a quote and the charts, for
# the PDF. An A4 document measures in millimeters (lesson 10.2), so the sizes here are millimeters too. The
# sheet needs a page of that size, so it starts one of its own, in the theme in effect, and returns it in
# place of the page it was given.

# %%
@vs.widgets.controls(hue=HUE)
def press(page: vs.Document) -> vs.Document:
    """A one-page press sheet in A4, measured in millimeters."""
    doc = vs.Document(size="a4")
    palette = doc.theme.palette
    data = beta()
    numbers = {f"{data.testers[-1]}": "beta testers", f"{data.kept[-1]}%": "still using it",
               f"{data.rating}": "average rating"}
    chart = results(vs.Document())
    charts = vs.Overlay(chart)
    charts.scale(174 / chart.view_box.width)
    facts = vs.HStack(gap=16)
    for value, label in numbers.items():
        big = vs.text(value, font_size=11, font_weight="bold", fill=palette.primary)
        small = vs.text(label, font_size=3.6, fill=palette.muted)
        facts.add(vs.VStack(big, small, gap=2))
    doc.add(vs.VStack(
        vs.HStack(logo(vs.Document(), 16), vs.text(NAME, font_size=8, font_weight="bold", fill=palette.ink), gap=4,
                  align="center"),
        vs.text("FOR RELEASE ON LAUNCH DAY", font_size=3.2, letter_spacing=0.5, fill=palette.muted),
        hero(vs.Document(), 174, 98),
        vs.text(f"{NAME} opens to everyone today", font_size=8.5, font_weight="bold", fill=palette.ink),
        vs.TextBlock(f"{NAME} is a calm habit tracker: one tap checks a habit off, and streaks show how far you "
                     f"have come. After eight weeks of beta it leaves testing with {data.testers[-1]} testers and a "
                     f"rating of {data.rating}.", width=174, font_size=4.2, text_fill=palette.ink),
        facts,
        vs.text(f"\u201c{data.quote}\u201d", font_size=5, font_style="italic", fill=palette.primary),
        charts,
        vs.Spacer(),
        vs.text(f"Press: press@{SITE}", font_size=3.6, fill=palette.muted),
        width=doc.width, height=doc.height, padding=18, gap=6, fill="white"))
    return doc


kit.draw(press)

# %% [markdown]
# One slider for the whole kit: every page has the `HUE` control, so `vecscript preview` shows one hue slider
# for every page and the promo, since they share its name. `outputs` is the entry `vecscript.toml` names: a dict, so every file is
# named after its key, and `[outputs.pages]` in `vecscript.toml` gives each its formats: the logo as SVG, PNGs
# and a favicon, the slides one PowerPoint deck, the press sheet a PDF and the promo a GIF and an MP4.

# %%
@vs.widgets.controls(hue=HUE)
def sheet(doc: vs.Document) -> vs.Document:
    """The whole kit on one sheet: logo, icons, hero, store screenshots and landing page."""
    picture = vs.Overlay(hero(vs.Document()))
    picture.scale(0.5)
    shots = vs.Overlay(store(vs.Document()))
    shots.scale(0.4)
    page = vs.Overlay(web(vs.Document()))
    page.scale(0.42)

    top = vs.HStack(logo(vs.Document()), icons(vs.Document()), picture, gap=24, align="center")
    bottom = vs.HStack(shots, page, gap=24, align="center")
    doc.add(vs.VStack(top, bottom, gap=24, padding=24, fill=doc.theme.palette.background))
    return doc.fit_to_content()


@vs.widgets.controls(hue=HUE)
def big_logo(doc: vs.Document) -> vs.Document:
    """The logo at 512 units, for the app icons."""
    return logo(doc, 512)


outputs = {"sheet": sheet, "logo": big_logo, "icons": icons, "store": store, "web": web, "hero": hero,
           "results": results, "promo": Promo}
number = 1
for make in DECK:
    outputs[f"slide-{number}"] = make
    number += 1
outputs["press"] = press

view = kit.explore(sheet)
view

# %% [markdown]
# Drag the slider (`pip install "vecscript[widget]"`) and the whole sheet takes the new hue. `view.update`
# moves it from code: here to a warm red.

# %%
view.update(hue=20)
view.document

# %% [markdown]
# Build everything. In a terminal, `vecscript build` in this folder does it; here the lesson runs the same
# command. The `if` keeps the build, which imports this file, from building again.
#
# ```console
# $ vecscript build
# ```
#
# This is the last lesson of the course: the [demos](https://github.com/wzjoriv/vecscript/tree/main/demos) show
# whole projects to explore next.

# %%
if __name__ == "__main__":
    kit.draw(sheet).save("12_launch_kit.svg")
    done = subprocess.run([sys.executable, "-m", "vecscript", "build"], check=True, capture_output=True, text=True)
    print(done.stdout.strip())
    for path in sorted(kit.output.iterdir()):
        print(path.name)
