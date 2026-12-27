# Projects: a folder per design

A project is a folder for one design: the code that draws it, its theme and the files it builds. Three
commands cover it: `vecscript new` starts one, `vecscript preview` shows it live, `vecscript build`
writes its files.

## Start a project

```console
$ vecscript new my-poster --preset poster
created my-poster from the poster preset
next: cd my-poster, then vecscript preview (a live page) or vecscript build (writes output/)
$ cd my-poster
```

Without `--preset`, a terminal asks for the preset, theme and size. `vecscript presets` lists the
presets (see [Presets](#presets) for pictures). The folder holds:

```text
my-poster/
├─ vecscript.toml      project settings: entry, size, theme, outputs
├─ main.py             build(doc): draws the page
├─ theme.toml          colors, fonts and role styles
├─ components/         pieces main.py arranges (some presets)
├─ assets/             fonts (registered before every build), images and data
├─ output/             what vecscript build writes (git-ignored)
└─ README.md           the project's commands and layout
```

`main.py`'s `build(doc)` receives an empty document with the project's size and theme already set.
Code names a role (`.as_role("accent")`) and `theme.toml` says what each role looks like, so a new
palette is a one-file change.

## Build

```console
$ vecscript build
wrote 3 files to output/: my-poster.pdf, my-poster.svg, my-poster.png
$ vecscript build --format png
wrote 1 file to output/: my-poster.png
```

A build runs in the project folder, so relative paths such as `assets/data/values.csv` work, and it
always imports the current files. It calls only the page functions the entry names: a `vs.show(...)` or
`vs.explore(...)` left at the top of `main.py` shows nothing during a build, and with a notebook entry
the cells that only show something are skipped.

When something goes wrong the error is one line that names the file and the fix:

```text
vecscript: error: vecscript.toml: unknown key 'project.sise'; did you mean 'size'?
vecscript: error: main.py:24 in build: ZeroDivisionError: division by zero
```

## Preview

```console
$ vecscript preview
previewing my-poster at http://127.0.0.1:8000/ (Ctrl+C stops)
```

The page opens in a browser and shows a tab per page or scene. Saving any file in the project redraws
it, and a second later the output files are written as `vecscript build` writes them. Controls declared
with `@vs.widgets.controls` (see {doc}`widgets`) appear in a panel beside the drawing. A failing
drawing shows its traceback under the last drawing that worked. `--port 8001` and `--no-open` change
where and whether it opens.

## Theme

`theme.toml` holds the project's look. It extends a built-in theme, so it only lists what changes:

```toml
name = "my-poster"
extends = "print"          # any built-in theme: default, paper, dracula, ...

[palette]
primary = "#4f46e5"
accent = "#f59e0b"

[fonts]
family = "Inter, Helvetica, sans-serif"
```

`vecscript theme keys print --prefix palette` lists the colors you can set, and `vecscript theme check
theme.toml` checks the file. To use a built-in theme as it is, set `theme = "paper"` in
`vecscript.toml` and delete `theme.toml`. Font files dropped into `assets/fonts/` can be named in
`[fonts]`. {doc}`custom-themes` covers every key.

## Config

`vecscript.toml`:

```toml
[project]
name = "my-poster"          # output files are named after it
entry = "main:build"        # module:function that draws the page
size = "a4"                 # a size name (`vecscript sizes`) or [width, height]
theme = "theme.toml"        # a theme file, or a built-in theme name such as "paper"

[outputs]
formats = ["pdf", "svg", "png"]
png = { dpi = 150 }         # options for one format

[preview]                   # optional
background = "checker"
```

| Key | Default | Meaning |
|---|---|---|
| `project.name` | folder name | The project name; outputs are `output/<name>.<ext>` |
| `project.entry` | `"main:build"` | What draws the project: `module:function`, also `main.ipynb:build` (see [Entries](#entries)) |
| `project.size` | none (fits the content) | A [named size](export.md#page-sizes) or `[width, height]`, such as `["50cm", "70cm"]` |
| `project.theme` | first of `[themes]`, else none | A theme file in the project or a built-in theme name |
| `project.fonts` | `"assets/fonts"` | Folder whose `.ttf`, `.otf` and `.ttc` files are registered |
| `project.assets` | `"assets"` | The folder `Project.asset()` resolves against |
| `themes.<name>` | none | Other looks the project offers (see [Theme variants](#theme-variants)) |
| `outputs.formats` | `["svg", "png"]` | Any export format, plus `gif`, `mp4`, `webm`, `mov` for animations |
| `outputs.directory` | `"output"` | Where outputs go |
| `outputs.<format>` | none | Options for that format, such as `png = { scale = 2 }` or `png = { sizes = [16, 32] }` |
| `preview.background` | `"checker"` | `"checker"`, `"light"`, `"dark"` or a color |
| `preview.layout` | `"auto"` | Controls on the `"right"`, at the `"bottom"`, or `"auto"` |
| `preview.fit` | `"contain"` | Scale the drawing to fit, or `"actual"` size |
| `preview.pages` | all | Pages and scenes to show, in order |
| `preview.port` | `8000` | Local port |
| `preview.open` | `true` | Open a browser on start |
| `preview.build_on_save` | `true` | Write the outputs after a save |
| `preview.formats_on_build` | `outputs.formats` | What a save writes |
| `preview.debounce_ms` | `80` | Pause after a control moves before redrawing |

A misspelled key or a bad value stops the build with the file, the key and a suggestion. A project
with a `pyproject.toml` can put the same tables under `[tool.vecscript]`; `vecscript.toml` wins when
both exist.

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

`vecscript new` also takes `--theme` (the built-in theme `theme.toml` extends), `--size` (a size name or
`WIDTH,HEIGHT`) and `--notebook` (writes `main.ipynb` instead of `main.py`). A team can ship its own
preset: see {doc}`extending/project-presets`.

## More

### From Python

`vs.Project` does what the commands do:

```python
import vecscript as vs

project = vs.Project.new("my-poster", preset="poster", theme="dracula", size="a3")
print([path.name for path in project.build()])
print([path.name for path in project.build(["png"])])
```

`vs.Project.load(folder)` opens an existing project, and `project.serve(8001, open_browser=False)` is
`vecscript preview --port 8001 --no-open`. In a notebook, `project.preview()` shows the built files
inline, `project.draw(build, theme="dark")` draws one page, and `project.explore(build)` puts it beside
its controls. A problem raises `vs.errors.ProjectError` with the fix in its message.

`vs.Project.current()` is the project being built, else the one around the running script or the
current folder; its `asset(...)` finds a file in `assets/` the same way under `vecscript build`, in a
notebook and from `python my-poster/main.py`:

```python
import csv

import vecscript as vs

def read_rows():
    with vs.Project.current().asset("data/values.csv").open(encoding="utf-8") as file:
        return list(csv.DictReader(file))
```

### Entries

The entry object decides what gets drawn:

| Entry object | Outputs |
|---|---|
| A function taking a `Document` | One page: `output/<name>.<ext>` per format |
| A list of such functions | One page each: one PDF or PowerPoint file, numbered files (`<name>-1.svg`) for other formats |
| A dict of such functions | One page each, named by its key: `<name>-<key>.svg`; a page function may return a document of its own size |
| A `vs.FontBuilder` in a dict | The font in each font format listed (`otf`, `ttf`, `woff`, `woff2`); other formats write its cheatsheet |
| A `Scene` class (or a list) | GIF frames, animated SVG and PowerPoint with animations baked in, `mp4`/`webm`/`mov` through a video backend |

Still formats (PDF, PNG) show a page or scene once its animations have ended; `png = { seconds = 0 }`
shows the start instead. `sprite` writes every page as a `<symbol>` of one `<name>.sprite.svg`, and
`webmanifest` writes `<name>.webmanifest` listing the PNG and SVG files as web app icons. With
`pptx = { deck = true }` every scene becomes one slide of a single deck.

### Theme variants

`[themes]` names other looks the project offers; a variant file can say `extends = "theme.toml"` and
hold only what differs (see [Theme files](custom-themes.md#theme-files)). `vs.widgets.ThemePicker()`
offers them as a control:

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

### Outputs per page

An `[outputs.pages.<pattern>]` table gives the pages whose names match `<pattern>` (their keys in a dict
entry, or their numbers from 1 in a list; `*` and `?` are wildcards) formats and options of their own. A
page no table names is written in every format of `[outputs]`.

```toml
[outputs]
formats = ["svg", "png"]

[outputs.pages."sticker-*"]
formats = ["png"]
png = { pixels = 512 }

[outputs.pages.print]
formats = ["pdf"]
pdf = { icc = "coated-cmyk", standard = "pdf/x-4" }
```

### Expected losses

A still format cannot keep everything an SVG holds: a PNG has no hover states or links. Each format
reports what it dropped once per build as an `ExportLossWarning`. Name a loss that is by design in that
format's `expected_losses` and the warning leaves it out (a name matches the start of a loss's
description by whole words):

```toml
[outputs]
png = { dpi = 300, expected_losses = ["hover", "links"] }
```
