# Projects: a folder per design

A project is a folder for one design: the code that draws it, its theme, its assets and the files it
builds. `vecscript new` starts one, `vecscript build` writes every output, and `vecscript preview` shows
them on a live browser page.

## Starting a project

```console
$ vecscript new my-poster --preset poster
$ cd my-poster
$ vecscript preview      # live page that redraws on every save and control change (Ctrl+C stops)
$ vecscript build        # writes every output listed in vecscript.toml into output/
```

`--preset` picks a starter folder (`vecscript presets` lists them, see [Presets](#presets)); `--theme`
names a built-in theme that `theme.toml` extends; `--size` takes a size name or `WIDTH,HEIGHT` (numbers
or lengths such as `50cm,70cm`); `--notebook` writes `main.ipynb` instead of `main.py`. Each defaults to
the preset's own. Left out in a terminal, `vecscript new` asks for them, with arrow-key prompts when the
`cli` extra is installed (`pip install "vecscript[cli]"`); input that is not a terminal never prompts.

`vs.Project` does the same from Python:

::::{tab-set}
:sync-group: interface
:::{tab-item} Command line
:sync: cli

```console
$ vecscript new my-poster --preset poster --theme dracula --size a3
$ cd my-poster
$ vecscript build
$ vecscript build --format png
```

:::
:::{tab-item} Python
:sync: python

```python
import vecscript as vs

project = vs.Project.new("my-poster", preset="poster", theme="dracula", size="a3")
print([path.name for path in project.build()])
print([path.name for path in project.build(["png"])])
```
:::
::::

`vs.Project.load(folder)` opens an existing project (the folder or one inside it), and
`project.serve(8001, open_browser=False)` is `vecscript preview --port 8001 --no-open`. A problem raises
`vs.errors.ProjectError` with the fix in its message.

## The folder

Every preset lays its folder out the same way:

```text
my-poster/
├─ vecscript.toml      project settings: entry, size, theme, outputs
├─ main.py             the entry: arranges the pieces, nothing more
├─ theme.toml          palette, fonts and roles: the only place colors are written
├─ data.py             reads assets/data/ into named tuples (presets with data)
├─ components/         reusable pieces: functions that take options and return what they made
│  ├─ __init__.py
│  ├─ title_block.py
│  └─ bar_chart.py
├─ scenes/             one Scene per file on a shared base (slides, animation)
├─ animations/         animation presets of this project (@vs.registry.animation)
├─ assets/
│  ├─ fonts/           registered before every build
│  ├─ images/
│  └─ data/            csv, toml or json the drawing reads
├─ output/             build results (git-ignored)
├─ README.md           what the project is, its layout and its commands
└─ .gitignore
```

`main.py` only arranges the pieces: its `build(doc)` receives an empty document with the
project's size and theme already set. Colors live in `theme.toml`, and code names a role
(`.as_role("accent")`), so a new palette is a one-file change. Components are functions that return what
they made, so a caller can animate or restyle a part without digging through `group.children`.

Builds run in the project folder with it on `sys.path`, and the project's own modules are imported fresh
on every build. `vs.Project.current()` is the project being built, else the one around the running script
or the current folder; its `asset(...)` finds a file in `assets/` the same way under `vecscript build`, in
a notebook and from `python my-poster/main.py`:

```python
import csv

import vecscript as vs

def read_rows():
    with vs.Project.current().asset("data/values.csv").open(encoding="utf-8") as file:
        return list(csv.DictReader(file))
```

## Building

The entry object in `vecscript.toml` decides what gets drawn:

| Entry object | Outputs |
|---|---|
| A function taking a `Document` | One page: `output/<name>.<ext>` per format |
| A list of such functions | One page each: one PDF or PowerPoint file, numbered files (`<name>-1.svg`) for other formats |
| A dict of such functions | One page each, named by its key: `<name>-<key>.svg`; a page function may return a document of its own size, and a `Scene` class in the dict is named by its key too |
| A `vs.FontBuilder` in a dict | The font in each font format listed (`otf`, `ttf`, `woff`, `woff2`): `<name>-<key>.otf`; other formats write its cheatsheet as a page |
| A `Scene` class (or a list) | GIF frames rendered in Python (no ffmpeg), animated SVG and PowerPoint with `step` and per-frame animations baked into SMIL, `mp4`/`webm`/`mov` through a video backend (the output option `encoder` picks one) |

Still formats (PDF, PNG) show a page or scene once its animations have ended; `png = { seconds = 0 }`
shows the start instead. Two formats collect a set of pages: `sprite` writes every page as a `<symbol>` of
one `<name>.sprite.svg`, and `webmanifest` writes `<name>.webmanifest` listing the PNG and SVG files as web
app icons, colored from the theme's `primary` and `background`.

### Outputs per page

An `[outputs.pages.<pattern>]` table gives the pages whose names match `<pattern>` (their keys in a dict
entry, or their numbers from 1 in a list; `*` and `?` are wildcards) formats and options of their own; a
scene goes by its key in the dict, or by its class name. `formats` replaces `[outputs] formats` for those
pages, each format table is laid over the one in `[outputs]` key by key, and every matching table applies,
in the order of the file:

```toml
[project]
entry = "main:outputs"          # {"showcase": ..., "print": ..., "sticker-tiger": ..., "font": FontBuilder}

[outputs]
formats = ["svg", "png"]
png = { scale = 2 }

[outputs.pages."sticker-*"]
formats = ["png"]
png = { pixels = 512 }          # with scale = 2 left in place: pixels wins

[outputs.pages.print]
formats = ["pdf"]
pdf = { icc = "coated-cmyk", standard = "pdf/x-4" }

[outputs.pages.font]
formats = ["otf", "woff2", "png"]   # the font, and its cheatsheet as a picture
```

A page no table names is written in every format of `[outputs]`.

### Expected losses

A still format cannot keep everything an SVG holds: a PNG has no hover states or links. Each format
reports what it dropped once per build as an `ExportLossWarning`. Name a loss that is by design in that
format's `expected_losses` and the warning leaves it out:

```toml
[outputs]
png = { dpi = 300, expected_losses = ["hover", "links"] }
```

A name matches the start of a loss's description by whole words: `"animations"` covers every loss that
starts with "animations".

## Live preview

`vecscript preview` serves `http://127.0.0.1:8000/` and opens it. The page shows the drawing with a tab
per page or scene, and beside it the controls the page declares with `@vs.widgets.controls` (see
{doc}`widgets`). Moving a control redraws only the pages that use it, in memory; saving a file reloads
the project's code and redraws. A second after a save the outputs are written as `vecscript build` writes
them, and the **Export** button writes them on demand with the current control values. Errors show their
traceback under the last drawing that worked.

In a notebook, `project.preview()` shows every built output inline, `project.draw(build, theme="dark")`
draws one page with control values and returns the document, and `project.explore(build)` puts the
drawing beside a live panel of its controls. A notebook project needs the `notebook` extra
(`pip install "vecscript[notebook]"`).

## Themes

`project.theme` names the project's look. `[themes]` names others it offers; a variant file can say
`extends = "theme.toml"` and hold only what differs (see [Theme files](custom-themes.md#theme-files)).
`vs.widgets.ThemePicker()` offers them as a control:

```python
import vecscript as vs

kit = vs.Project.new("kit")    # writes theme.toml
dark_theme = 'extends = "theme.toml"\n[palette]\nbackground = "#111827"\n'
(kit.root / "theme-dark.toml").write_text(dark_theme, encoding="utf-8")
with open(kit.root / "vecscript.toml", "a", encoding="utf-8") as manifest:
    manifest.write('\n[themes]\nlight = "theme.toml"\ndark = "theme-dark.toml"\n')
kit = vs.Project.load("kit")

with kit:    # main.py needs no `with`: builds and the preview make their project current
    @vs.widgets.controls(theme=vs.widgets.ThemePicker())
    def page(doc, *, theme=None):
        if theme is not None:
            doc.theme = theme
        doc.rect(0, 0, 100, 60).as_role("background")

dark_page = kit.draw(page, theme="dark")
print(list(kit.themes), kit.theme_name, dark_page.theme.palette["background"].hex)
dark_page
```

## vecscript.toml

```toml
[project]
name = "my-poster"          # output files are named after it; defaults to the folder name
entry = "main:build"        # module:object; also "main.ipynb:build"
size = "a4"                 # a size name (`vecscript sizes`) or [width, height], e.g. ["50cm", "70cm"]
theme = "theme.toml"        # a theme file in the project, or a built-in theme name such as "paper"
fonts = "assets/fonts"      # folder whose .ttf/.otf/.ttc files are registered
assets = "assets"           # folder that Project.asset() resolves against

[themes]                    # named looks the project offers (see Theme variants)
light = "theme.toml"
dark = "theme-dark.toml"

[outputs]
formats = ["pdf", "svg", "png"]
directory = "output"
png = { dpi = 150, expected_losses = ["hover", "links"] }   # exporter options, and losses not to warn about
gif = { fps = 12, scale = 0.5 }
pptx = { deck = true }      # every scene as one slide of a single deck
```

| Key | Default | Meaning |
|---|---|---|
| `project.name` | folder name | The project name; outputs are `output/<name>.<ext>` |
| `project.entry` | `"main:build"` | What draws the project (see below) |
| `project.size` | none (fits the content) | A [named size](export.md#page-sizes) or `[width, height]` |
| `project.theme` | first of `[themes]`, else none | A theme file or a registered theme name |
| `project.fonts` | `"assets/fonts"` | Font folder |
| `project.assets` | `"assets"` | The folder `Project.asset()` resolves against |
| `themes.<name>` | none | A theme file or registered theme name the project offers under *name* |
| `outputs.formats` | `["svg", "png"]` | Any export format name, plus `gif`, `mp4`, `webm`, `mov` for animations |
| `outputs.directory` | `"output"` | Where outputs go |
| `outputs.<format>` | none | Exporter options for that format, such as `png = { scale = 2 }` |
| `outputs.<format>.deck` | `false` | For formats with several pages (PowerPoint, PDF): write every scene of the project into one file, one page or slide each, instead of one file per scene |
| `outputs.<format>.sizes` | none | For PNG, JPEG and WebP: one file per width, `<name>-<width>.png`, keeping the page's proportions (`png = { sizes = [16, 32, 180] }`) |
| `outputs.<format>.expected_losses` | none | Losses that format is known to have, left out of its `ExportLossWarning` (see below) |
| `outputs.pages.<pattern>` | none | Formats and options of some pages only (see [Outputs per page](#outputs-per-page)) |
| `outputs.webmanifest` | none | Any [web app manifest](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Manifest) keys, over the defaults |


A `[preview]` table configures the live page:

```toml
[preview]
pages = ["cover", "cover-Intro"]   # which pages and scenes to show, in this order
background = "checker"            # "checker", "light", "dark" or a color such as "#20242c"
layout = "auto"                   # controls on the "right", at the "bottom", or "auto"
fit = "contain"                   # scale the drawing to its area, or "actual" size
port = 8000
open = true                       # open a browser on start
debounce_ms = 80                  # pause after a control moves before drawing
build_on_save = true              # write the outputs after a save
formats_on_build = ["svg"]        # what saves and Export write
```

An unknown key or a bad value stops the build with the file and the key in the message. A
`[tool.<name>]` table is ignored. A project that keeps a `pyproject.toml` can put the same tables under
`[tool.vecscript]` (`[tool.vecscript.project]`, `[tool.vecscript.outputs]`, ...); `vecscript.toml` wins
when both exist. Only `Project.load()`, `vecscript build` and `vecscript preview` read these files:
importing vecscript never does.

## Presets

| Preset | Starts as | Outputs |
|---|---|---|
| `blank` ![](../_static/presets/blank.png) | an 800 x 600 canvas: a title component that returns its lines, and a star moved by the project's own `my_rise` animation | svg, png |
| `poster` ![](../_static/presets/poster.png) | an A4 page drawn in millimeters: a bar chart from `assets/data/values.csv` (read by `data.py`), its tallest bar in the accent color | pdf, svg, png |
| `slides` ![](../_static/presets/slides.png) | a 16:9 deck of scenes in `scenes/` on a shared `Slide` base; points that fade in one by one become PowerPoint effects | pptx, pdf |
| `animation` ![](../_static/presets/animation.png) | a `Scene` in `scenes/intro.py`: a fading title, staggered `my_rise` dots and a bar grown in `step` | gif, svg |
| `social` ![](../_static/presets/social.png) | one card design drawn as a 1200 x 630 link preview and a 1080 x 1080 square post (a dict entry), its words in `assets/data/post.toml` | png, svg |
| `logo` ![](../_static/presets/logo.png) | a `logo(doc)` mark on a 512 x 512 square and every file a site or app needs from it | svg, png at 16, 32, 180, 192 and 512, ico (favicon), icns, webmanifest |
| `icons` ![](../_static/presets/icons.png) | four line icons on a 24 x 24 grid, one function each, every stroke styled by the theme's `icon` role | one svg per icon, sprite, 96 px png previews |
| `diagram` ![](../_static/presets/diagram.png) | boxes and arrows placed on a grid from `assets/data/flow.toml` | svg, png, pdf |
| `chart` ![](../_static/presets/chart.png) | a line chart from `assets/data/visits.csv` drawn with vecscript shapes: grid, value labels, area, points and the latest value | svg, png, pdf |

Every preset builds out of the box, with no other choice (`vecscript new NAME --preset logo`). Presets are a
registry, so a team can ship its own starter folder, laid over a built-in one: see
{doc}`extending/project-presets`.
