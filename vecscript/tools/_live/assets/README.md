# Live preview assets

The files here make the page that `vecscript show` and `vecscript project` serve. They are written to be edited by
hand. When loaded (`vecscript/tools/_assets.py`), comments and layout are removed and each file is read once, so
the served page stays small. Edit freely: indent, add comments, put one rule or statement per line.

| File | What it is | Places filled in |
| --- | --- | --- |
| `page.html` | The page: document tabs, drawing, error text, inspector (controls), status bar | `{{ title }}`, `{{ style }}`, `{{ script }}`, `{{ layout }}`, `{{ fit }}`, `{{ backdrop }}`, `{{ backdrop_style }}`, `{{ panel_hidden }}`, `{{ state }}` |
| `page.css` | Colors (light and dark, following the system), the app layout and the controls' look; put in `{{ style }}` | none |
| `page.js` | Builds the tabs, draws the views, shows the controls of the selected tab, sends their values, follows file changes, runs the status bar, zoom and inspector folding; put in `{{ script }}` | none |

A place is written `{{ name }}` and is replaced by `render_page` in `vecscript/tools/_live/_page.py` (called from
`tools/show/_server.py` and `tools/project/_server.py`). A name with no value is an error. What each place means is
listed at the top of `page.html`.

Every tab (view) in the page state may carry its own controls (`form`, `readouts`, `error`): `page.js` keeps one
group of controls per tab, shows the selected tab's group and posts a group's values to `/values?view=<tab name>`,
which redraws that tab alone.

The page is laid out like an app window: a strip of document tabs on top (one per page, scene or `show()` picture;
the arrow keys, Home and End switch tabs, and the strip scrolls when the tabs do not fit), the drawing on its backdrop
in the middle, the inspector with the shown tab's controls at the right (below on narrow windows, or with
`layout = "bottom"`), and a status bar with the connection, the last render time, the drawing's size and the zoom
(fit or actual size, also the Z key). The inspector folds to a slim strip; the page remembers that in
`localStorage`. A form whose controls mix parameters and `ThemeKey` controls shows them under two headings.

`vecscript preview` serves the page before the project is first drawn: its state then says `loading` and lists no
tab, and `page.js` fetches `/state` once the version moves: the server sends each new version on the event stream
`/events` at once (the page polls `/version` only when it cannot keep a stream open). The canvas carries `aria-busy="true"` while what it shows is
not the latest drawing (loading, or a control moved and its drawing has not come back), so assistive technology and
browser tests can wait for the drawing itself instead of a fixed time.

Two more style sheets live next to other tools and follow the same rules:

| File | Where it is used |
| --- | --- |
| `vecscript/tools/project/assets/gallery.css` | The picture gallery shown in notebooks (`project/_gallery.py`) |
| `vecscript/tools/widgets/assets/drawing.css` | A drawing inside the notebook widget (`widgets/_ipywidgets.py`) |

Notes for editing:

- Ids that start with `vecscript-` link `page.html`, `page.css` and `page.js`; change them in all three.
- In `page.js` end every statement with a semicolon and keep comments on their own lines; only whole-line comments are
  removed.
- In `page.html` keep an attribute followed by a place on the same line (`id='x'{{ panel_hidden }}`), since the
  places supply their own leading space.
