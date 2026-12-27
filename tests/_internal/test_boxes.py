"""Kept boxes: reused while nothing changes, inside a layout pass only for that pass."""

import vecscript as vs
from vecscript._internal._boxes import cached_box
from vecscript.model.layout._pass import layout_pass


def counter():
    calls = []
    return calls, lambda: calls.append(1) or len(calls)


def test_a_box_read_twice_in_one_pass_is_measured_once():
    dot = vs.circle(0, 0, 1)
    calls, compute = counter()
    with layout_pass():
        cached_box(dot, "test", compute)
        assert cached_box(dot, "test", compute) == 1
    assert len(calls) == 1


def test_a_box_from_a_pass_stays_in_it_and_one_from_outside_serves_every_pass():
    dot = vs.circle(0, 0, 1)
    calls, compute = counter()
    with layout_pass():
        cached_box(dot, "test", compute)
    assert cached_box(dot, "test", compute) == 2
    with layout_pass():
        assert cached_box(dot, "test", compute) == 2


def test_an_edit_inside_a_pass_measures_again():
    dot = vs.circle(0, 0, 1)
    with layout_pass():
        first = dot.local_bbox
        dot.r = 3
        assert dot.local_bbox.width == 6 != first.width


def laid_out(texts):
    from vecscript.model.elements.text import _textlayout

    calls = []
    original = _textlayout._layout

    def counting(text, rules):
        calls.append(text)
        return original(text, rules)

    _textlayout._layout = counting
    return calls, lambda: setattr(_textlayout, "_layout", original)


def test_a_layout_sizing_its_box_lays_each_text_out_once():
    card = vs.VStack(vs.text("Streaks", font_size=16), vs.text("12-day streak"), padding=12, fill="white", width=200)
    calls, restore = laid_out(card)
    try:
        assert card.bbox.width == 200 and card.visual_bbox.width == 200
    finally:
        restore()
    assert len(calls) == 2


def test_a_reshaped_shape_others_can_name_measures_them_again():
    from vecscript._internal._boxes import reshape
    from vecscript._internal._generation import shape_generation

    named, marked = vs.rect(0, 0, 1, 1, id="tile"), vs.rect(0, 0, 1, 1)
    vs.Marker(marked)
    for shape in (named, marked):
        before = shape_generation()
        reshape(shape, "width", 4)
        assert shape_generation() is not before and shape.get("width") == 4
    plain = vs.rect(0, 0, 1, 1)
    width, before = plain.local_bbox.width, shape_generation()
    reshape(plain, "width", 4)
    assert shape_generation() is before and plain.local_bbox.width == 4 != width
