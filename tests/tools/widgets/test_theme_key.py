from __future__ import annotations

import pytest

import vecscript as vs
from vecscript.errors import ProjectError, ThemeError
from vecscript.tools.widgets import ColorPicker, Recorder, Slider, TextInput, ThemeKey, controls
from vecscript.tools.widgets._infer import controls_of


def _hue(doc) -> None:
    doc.circle(10, 10, vs.Theme.current().data.brand.hue)


def _radius(page: vs.Document) -> float | vs.Length:
    circle = page.find("circle")
    assert isinstance(circle, vs.Circle)
    return circle.r


def _fill(page: vs.Document) -> str:
    rect = page.find("rect")
    assert rect is not None
    return str(rect.get("fill"))


BRAND = vs.themes.get("default").replace(data={"brand": {"hue": 40}})


@pytest.mark.parametrize("key, control, value", [
    ("palette.primary", ColorPicker(), "#be123c"),
    ("roles.box.fill", ColorPicker(), "#fde68a"),
    ("dimensions.radius", Slider(0, 30), 20.0),
    ("fonts.sizes.text", Slider(8, 40), 22.0),
    ("fonts.family", TextInput(), "Georgia, serif"),
])
def test_each_section_starts_at_the_theme_and_varies_it(key, control, value) -> None:
    seen = []

    @controls(chosen=ThemeKey(key, control))
    def page(doc):
        seen.append(vs.Theme.current())
        doc.rect(0, 0, 10, 10).as_role("box")

    view = vs.explore(page, backend=Recorder())
    row = [row for row in vs.Theme.current().keys(key) if row.key == key][0]
    assert view.values["chosen"] == control.check(row.value)
    view.update(chosen=value)
    varied = [row for row in seen[-1].keys(key) if row.key == key][0].value
    assert control.check(varied) == control.check(value)
    assert vs.Theme.current().name == "default" and seen[-1] is not vs.Theme.current()


def test_keys_of_your_own_and_the_function_signature_stays_plain() -> None:
    page = controls(hue=ThemeKey("brand.hue", Slider(0, 360)), size=(1, 9))(
        lambda doc, size=3: _hue(doc))
    with BRAND:
        view = vs.explore(page, backend=Recorder())
        assert view.values == {"hue": 40, "size": 3}
        assert _radius(view.document) == 40
        assert _radius(view.update(hue=200).document) == 200
        assert view.code() == "<lambda>(size=3)  # theme: brand.hue=200.0"


def test_label_comes_from_the_inner_control_or_the_name() -> None:
    page = controls(hue=ThemeKey("brand.hue", Slider(0, 360)),
                    tint=ThemeKey("palette.primary", ColorPicker(label="brand color")))(_hue)
    found = controls_of(page)
    assert (found["hue"].label, found["tint"].label) == ("hue", "brand color")


def test_a_given_value_starts_there_without_reading_the_theme() -> None:
    key = ThemeKey("nothing.here", Slider(0, 10, value=4))
    assert key.initial == 4.0
    with pytest.raises(ThemeError, match="no key 'nothing.here'"):
        _ = ThemeKey("nothing.here", Slider(0, 10)).initial


@pytest.mark.parametrize("key, control, error", [
    ("hue", Slider(0, 1), ValueError), ("brand.hue", 5, TypeError),
    ("brand.hue", ThemeKey("brand.hue", Slider(0, 1)), TypeError),
])
def test_bad_declarations(key, control, error) -> None:
    with pytest.raises(error):
        ThemeKey(key, control)


def test_sweep_varies_the_theme_each_frame() -> None:
    page = controls(hue=ThemeKey("brand.hue", Slider(0, 360)))(_hue)
    with BRAND:
        assert vs.sweep(page, duration=1).fixed["hue"].value == 40
        swept = vs.sweep(page, hue=(0, 100), duration=1)
        assert swept.values_at(0.5)["hue"].value == 50
        assert vs.sweep(page, hue=7, duration=1).fixed["hue"].value == 7


def test_project_pages_read_and_vary_the_project_theme(tmp_path) -> None:
    project = vs.Project.new(tmp_path / "card")
    (project.root / "theme.toml").write_text('extends = "default"\n[brand]\nhue = 40\n')
    project = vs.Project.load(project.root)
    page = controls(hue=ThemeKey("brand.hue", Slider(0, 360)))(_hue)
    assert _radius(project.draw(page)) == 40
    assert _radius(project.draw(page, hue=99)) == 99


def test_scene_classes_refuse_theme_keys() -> None:
    from vecscript.tools.project._build import control_arguments

    @controls(hue=ThemeKey("brand.hue", Slider(0, 360)))
    class Spin(vs.video.Scene):
        pass

    with pytest.raises(ProjectError, match="ThemeKey"):
        control_arguments(Spin, {})


def test_forms_show_the_inner_input() -> None:
    from vecscript.tools._live._form import controls_form

    with BRAND:
        form = controls_form({"hue": ThemeKey("brand.hue", Slider(0, 360)).titled("hue")}, {})
    assert "type='range'" in form and "value='40.0'" in form.replace('"', "'")


def test_palette_computed_from_a_key_follows_the_control() -> None:
    hued = vs.themes.get("default").replace(data={"brand": {"hue": 40}},
                                            palette={"primary": "=oklch(0.55, 0.14, {brand.hue})"})

    @controls(hue=ThemeKey("brand.hue", Slider(0, 360)))
    def page(doc) -> None:
        doc.rect(0, 0, 9, 9, fill=vs.Theme.current().palette.primary)

    with hued:
        view = vs.explore(page, backend=Recorder())
        first = vs.Color(_fill(view.document)).hex
        second = vs.Color(_fill(view.update(hue=220).document)).hex
    assert first == hued.palette.primary.hex
    assert second == hued.replace(data={"brand": {"hue": 220}}).palette.primary.hex != first


def test_views_and_sweeps_keep_the_theme_they_were_made_in() -> None:
    page = controls(hue=ThemeKey("brand.hue", Slider(0, 360)))(_hue)
    with BRAND:
        view = vs.explore(page, backend=Recorder())
        swept = vs.sweep(page, hue=(0, 100), duration=1, fps=2)
    assert _radius(view.update(hue=99).document) == 99
    swept.step(1.0)
    assert _radius(swept.document) == 100


def test_project_explore_starts_at_the_project_theme(tmp_path) -> None:
    project = vs.Project.new(tmp_path / "card")
    (project.root / "theme.toml").write_text('extends = "default"\n[brand]\nhue = 40\n')
    project = vs.Project.load(project.root)
    page = controls(hue=ThemeKey("brand.hue", Slider(0, 360)))(_hue)
    view = project.explore(page, backend=Recorder())
    assert view.values["hue"] == 40
    assert _radius(view.update(hue=12).document) == 12
