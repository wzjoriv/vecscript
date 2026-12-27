from __future__ import annotations

import re
import subprocess
import sys
import warnings
from collections.abc import Iterator

import pytest

import vecscript as vs


@pytest.fixture
def meter_class() -> Iterator[type[vs.Group]]:
    @vs.component("test.anim.meter")
    class Meter(vs.Group):
        value: float = 0.5
        width: float = 80
        label: str = "load"
        steps: int = 1

        def draw(self) -> dict[str, vs.Element]:
            return {"track": vs.rect(0, 0, self.width, 8, fill="#e2e8f0"),
                    "bar": vs.rect(0, 0, self.width * self.value, 8, fill="teal"),
                    "caption": vs.text(self.label, x=0, y=20)}

    yield Meter
    vs.registry.component.unregister("test.anim.meter")


def _bar_width(doc: vs.Document, seconds: float, index: int = 0) -> float:
    return float(doc.snapshot(seconds)[index][1].get("width"))


def _animations(element: vs.Element) -> list[vs.Element]:
    return [node for node in element.iter() if isinstance(node, vs.elements.AnimationElement)]


def test_parameter_method_writes_smil_on_the_changed_part(meter_class: type[vs.Group]) -> None:
    doc = vs.Document(100, 30)
    meter = doc.add(meter_class(0.2))
    assert meter.animate.value(0.9, 1).element is meter
    bar = meter.parts.bar
    assert [node.get("attributeName") for node in _animations(meter)] == ["width"]
    assert _animations(bar)[0].get("values") == "16;72"
    assert _bar_width(doc, 0) == pytest.approx(16) and _bar_width(doc, 0.5) == pytest.approx(44)
    assert _bar_width(doc, 2) == pytest.approx(72)
    assert meter.value == 0.2


def test_tweens_chain_from_where_the_last_ended(meter_class: type[vs.Group]) -> None:
    doc = vs.Document(100, 30)
    meter = doc.add(meter_class(0.0))
    meter.animate.value(1.0, 1).value(0.5, 1, begin=1)
    assert [_bar_width(doc, t) for t in (0, 1, 1.5, 3)] == pytest.approx([0, 80, 60, 40])


def test_tween_of_a_parameter_name(meter_class: type[vs.Group]) -> None:
    doc = vs.Document(100, 30)
    meter = doc.add(meter_class())
    meter.animate.tween("value", 0, 1, duration=2, ease="ease-in")
    assert _bar_width(doc, 1) < 40
    with pytest.raises(ValueError, match="tweens once"):
        meter.animate.tween("value", 0, 1, duration=1, repeat=2)


def test_text_and_whole_number_parameters_switch(meter_class: type[vs.Group]) -> None:
    doc = vs.Document(100, 30)
    meter = doc.add(meter_class())
    meter.animate.label("busy", 1)
    texts = [node for node in meter.iter() if node.tag == "text"]
    assert ["".join(map(str, node.children[-1:])) for node in texts] == ["load", "busy"]
    assert str(doc.snapshot(0.75)[0][2].get("visibility")) == "hidden"


def test_freeze_false_returns(meter_class: type[vs.Group]) -> None:
    doc = vs.Document(100, 30)
    meter = doc.add(meter_class(0.0))
    meter.animate.value(1.0, 1, freeze=False)
    assert _bar_width(doc, 0.5) == pytest.approx(40) and _bar_width(doc, 2) == pytest.approx(0)


def test_part_edits_and_own_animations_survive(meter_class: type[vs.Group]) -> None:
    doc = vs.Document(100, 30)
    meter = doc.add(meter_class(0.2))
    meter.parts.bar.fill = "crimson"
    meter.animate.fade_in(0.5)
    meter.animate.value(0.9, 1).value(0.1, 1, begin=1)
    assert str(meter.parts.bar.fill) == "crimson"
    assert [node.get("attributeName") for node in meter.children if isinstance(node, vs.elements.AnimationElement)] == \
        ["opacity"]
    assert len(_animations(meter.parts.bar)) == 1


def test_setting_a_parameter_starts_a_new_timeline(meter_class: type[vs.Group]) -> None:
    doc = vs.Document(100, 30)
    meter = doc.add(meter_class(0.0))
    meter.animate.value(1.0, 1)
    meter.value = 0.5
    assert not _animations(meter)
    meter.animate.value(0.0, 1, begin=1)
    assert [_bar_width(doc, t) for t in (0.5, 1.5, 2)] == pytest.approx([40, 20, 0])


def test_hover_starts_and_plays_back(meter_class: type[vs.Group]) -> None:
    doc = vs.Document(100, 30)
    meter = doc.add(meter_class(0.2))
    meter.animate.on("hover").value(0.9, 0.5)
    begins = re.findall(r'begin="([^"]+)"', doc.to_string())
    assert begins == [f"{meter.id}.mouseenter", f"{meter.id}.mouseleave"]
    assert _bar_width(doc, 1) == pytest.approx(16)


def test_event_tween_of_a_parameter_and_of_an_attribute(meter_class: type[vs.Group]) -> None:
    doc = vs.Document(100, 30)
    button = doc.rect(0, 0, 5, 5, id="go")
    meter = doc.add(meter_class(0.2))
    meter.animate.on("click", button).tween("value", 0.2, 0.6, duration=1, begin=0.5)
    meter.animate.on("click", button).tween("opacity", 1, 0.5, duration=1)
    begins = re.findall(r'begin="([^"]+)"', doc.to_string())
    assert begins == ["go.click", "go.click"]
    assert meter.parts.bar.children[0].get("keyTimes").startswith("0;0.33")


def test_one_trigger_per_component(meter_class: type[vs.Group]) -> None:
    meter = meter_class()
    meter.animate.value(1.0, 1)
    with pytest.raises(ValueError, match="on the clock"):
        meter.animate.on("click").value(0.0, 1)


def test_negative_timing_is_refused(meter_class: type[vs.Group]) -> None:
    with pytest.raises(ValueError, match="0 or more"):
        meter_class().animate.value(1.0, -1)


def test_presets_win_and_parameters_are_listed(meter_class: type[vs.Group]) -> None:
    meter = meter_class()
    assert {"value", "label", "fade_in"} <= set(dir(meter.animate))
    assert meter.animate.value.__name__ == "value"
    with pytest.raises(vs.errors.UnknownNameError):
        vs.rect(0, 0, 1, 1).animate.value(1)


def test_whole_number_parameter_stays_whole() -> None:
    @vs.component("test.anim.dots")
    class Dots(vs.Group):
        count: int = 1

        def draw(self) -> list[vs.Element]:
            return [vs.circle(10 * i, 0, 2) for i in range(self.count)]

    try:
        seen: list[object] = []
        dots = Dots()
        original = type(dots).draw

        def spy(self: Dots) -> list[vs.Element]:
            seen.append(self.count)
            return original(self)

        type.__setattr__(Dots, "draw", spy)
        dots.animate.count(4, 1)
        assert all(isinstance(count, int) for count in seen) and max(seen) == 4  # type: ignore[type-var]
        assert len([node for node in dots.iter() if node.tag == "circle"]) == 4
    finally:
        vs.registry.component.unregister("test.anim.dots")


def test_chart_data_animates_quietly() -> None:
    chart = vs.charts.Bar([3, 1, 2])
    doc = vs.Document(300, 200)
    doc.add(chart)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        chart.animate.data([1, 2, 3], 1)
    assert _animations(chart)
    assert repr(chart.parts) == "<parts of Bar: x_axis, y_axis, series>"


def test_in_a_scene_the_scene_redraws_each_frame(meter_class: type[vs.Group]) -> None:
    class Fill(vs.video.Scene):
        width, height, fps, duration = 100, 30, 4, 1.0

        def build(self, doc: vs.Document) -> None:
            self.meter = doc.add(meter_class(0.0))
            self.meter.animate.value(1.0, 1)

    scene = Fill()
    assert not _animations(scene.meter)
    assert float(scene.snapshot(0.5)[0][1].get("width")) == pytest.approx(40)
    assert scene.meter.value == pytest.approx(0.5)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        baked = scene.bake()
    assert [node.get("values") for node in _animations(baked[0])] == ["0;80"]


def test_a_parameter_tween_in_a_fresh_process_loads_its_player():
    code = ("import sys, vecscript as vs\n"
            "bars = vs.charts.Bar([1, 4, 2])\n"
            "bars.animate.data([3, 2, 4], 0.6)\n"
            "print('animate' in vs.Document(bars).to_string())")
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert result.stdout.split() == ["True"]


@pytest.fixture
def load_class() -> Iterator[type[vs.Group]]:
    @vs.component("test.anim.load")
    class Load(vs.Group):
        value: float = 0.3
        width: float = 80

        def draw(self) -> dict[str, vs.Element]:
            return {"track": vs.rect(0, 0, self.width, 8, fill="#e2e8f0"),
                    "bar": vs.rect(0, 0, self.width * self.value, 8, fill="teal"),
                    "label": vs.text(f"{self.value:.0%}", x=self.width + 4, y=8, font_size=8)}

    yield Load
    vs.registry.component.unregister("test.anim.load")


def _shown_labels(doc: vs.Document, seconds: float, events: list | None = None) -> list[str]:
    frame = doc.snapshot(seconds, events=events or [])
    return [text.text_content for text in frame.root.find_all(vs.Text)
            if str(text.get("visibility", "visible")) != "hidden"]


def _written_labels(doc: vs.Document) -> list[tuple[str | None, list[tuple[str | None, str | None, str | None]]]]:
    from xml.etree import ElementTree

    svg = "{http://www.w3.org/2000/svg}"
    root = ElementTree.fromstring(doc.to_string().encode())
    return [(node.get("visibility"), [(s.get("begin"), s.get("end"), s.get("to")) for s in node.iter(f"{svg}set")])
            for node in root.iter(f"{svg}text")]


@pytest.mark.parametrize("event", ["hover", "click"])
def test_event_tween_shows_only_the_first_frame_until_the_event(load_class: type[vs.Group], event: str) -> None:
    doc = vs.Document(120, 20)
    doc.add(load_class(value=0.3)).animate.on(event).value(1.0, 0.4)
    written = _written_labels(doc)
    assert len(written) > 2
    assert written[0][0] is None and all(shown == "hidden" for shown, _ in written[1:])
    assert _shown_labels(doc, 0) == _shown_labels(doc, 5) == ["30%"]


def test_event_tween_frames_each_end_at_the_next_frame(load_class: type[vs.Group]) -> None:
    doc = vs.Document(120, 20)
    card = doc.add(load_class(value=0.3))
    card.animate.on("click").value(1.0, 0.4)
    for _, sets in _written_labels(doc)[1:-1]:
        (begin, end, _), = sets
        assert begin is not None and end is not None
        assert begin.startswith(f"{card.id}.click+") and end.startswith(f"{card.id}.click+")
    click = [(card.id, "click", 1.0)]
    assert _shown_labels(doc, 1.2, click) == ["65%"]
    assert _shown_labels(doc, 2, click) == ["100%"]


def test_hover_tween_frames_play_back_on_mouseleave(load_class: type[vs.Group]) -> None:
    doc = vs.Document(120, 20)
    card = doc.add(load_class(value=0.3))
    card.animate.on("hover").value(1.0, 0.4)
    for _, sets in _written_labels(doc)[1:-1]:
        forward, back = sets
        assert forward[1] is not None and back[0] is not None and back[1] is not None
        assert forward[1].endswith(f";{card.id}.mouseleave")
        assert back[0].startswith(f"{card.id}.mouseleave") and back[1].endswith(f";{card.id}.mouseenter")
    hover = [(card.id, "mouseover", 1.0), (card.id, "mouseout", 2.0)]
    assert _shown_labels(doc, 1.2, hover) == ["65%"]
    assert _shown_labels(doc, 1.9, hover) == ["100%"]
    assert _shown_labels(doc, 2.25, hover) == ["53%"]
    assert _shown_labels(doc, 3, hover) == ["30%"]


def test_clock_tween_shows_the_first_frame_at_the_start(load_class: type[vs.Group]) -> None:
    doc = vs.Document(120, 20)
    doc.add(load_class(value=0.3)).animate.value(1.0, 0.4)
    assert _shown_labels(doc, 0) == ["30%"]
    assert _shown_labels(doc, 0.2) == ["65%"]
    assert _shown_labels(doc, 1) == ["100%"]


def test_event_tween_renders_like_the_component_at_rest(load_class: type[vs.Group]) -> None:
    np = pytest.importorskip("numpy")
    animated, plain = vs.Document(120, 20), vs.Document(120, 20)
    animated.add(load_class(value=0.3)).animate.on("hover").value(1.0, 0.4)
    plain.add(load_class(value=0.3))
    assert np.array_equal(np.asarray(animated.rasterize()), np.asarray(plain.rasterize()))
