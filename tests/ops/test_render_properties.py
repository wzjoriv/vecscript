from __future__ import annotations

import numpy as np
import pytest

import vecscript as vs
from vecscript.types import ShapeRendering


def test_filter_on_a_mask_is_ignored() -> None:
    doc = vs.Document.from_string(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><defs>'
        '<filter id="f" filterUnits="userSpaceOnUse" x="0" y="0" width="100" height="100">'
        '<feOffset dx="50" dy="50"/></filter>'
        '<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="100" height="100" filter="url(#f)">'
        '<rect width="50" height="50" fill="white"/></mask></defs>'
        '<rect width="100" height="100" fill="lime" mask="url(#m)"/></svg>')
    pixels = doc.rasterize(background="white")
    assert np.allclose(pixels[25, 25], (0, 1, 0, 1), atol=0.02)
    assert np.allclose(pixels[75, 75], (1, 1, 1, 1), atol=0.02)


def test_visible_child_of_a_hidden_group_is_drawn() -> None:
    doc = vs.Document.from_string(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><g visibility="hidden">'
        '<rect width="50" height="100" fill="red"/><rect x="50" width="50" height="100" fill="lime" '
        'visibility="visible"/></g></svg>')
    pixels = doc.rasterize(background="white")
    assert np.allclose(pixels[50, 25], (1, 1, 1, 1), atol=0.02)
    assert np.allclose(pixels[50, 75], (0, 1, 0, 1), atol=0.02)


def test_elements_from_other_namespaces_are_not_drawn() -> None:
    doc = vs.Document.from_string(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100"><g xmlns:s="http://www.w3.org/2000/svg">'
        '<circle xmlns="http://example.org/other" cx="50" cy="50" r="50" fill="red"/>'
        '<s:rect width="50" height="50" fill="lime"/></g></svg>')
    pixels = doc.rasterize(background="white")
    assert np.allclose(pixels[25, 25], (0, 1, 0, 1), atol=0.02)
    assert np.allclose(pixels[75, 75], (1, 1, 1, 1), atol=0.02)


@pytest.mark.parametrize("overflow, outside", [("hidden", (1, 1, 1, 1)), ("visible", (0, 1, 0, 1))])
def test_nested_svg_clips_to_its_viewport(overflow: str, outside: tuple) -> None:
    doc = vs.Document.from_string(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
        f'<svg x="20" y="20" width="40" height="40" viewBox="0 0 20 20" overflow="{overflow}">'
        '<rect x="-10" y="-10" width="40" height="40" fill="lime"/></svg></svg>')
    pixels = doc.rasterize(background="white")
    assert np.allclose(pixels[40, 40], (0, 1, 0, 1), atol=0.02)
    assert np.allclose(pixels[10, 10], outside, atol=0.02)


def test_sliced_image_is_clipped_to_its_viewport() -> None:
    doc = vs.Document(100, 100)
    doc.add(vs.Image(np.ones((10, 20, 3)) * [0, 1, 0], 25, 25, 50, 50, preserve_aspect_ratio="xMidYMid slice"))
    pixels = doc.rasterize(background="white")
    assert np.allclose(pixels[50, 30], (0, 1, 0, 1), atol=0.02)
    assert np.allclose(pixels[50, 10], (1, 1, 1, 1), atol=0.02)


def test_pixelated_images_are_drawn_as_squares():
    doc = vs.Document(4, 2)
    doc.add(vs.Image(np.array([[[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]]), 0, 0, 4, 2, image_rendering="pixelated"))
    row = np.asarray(doc.rasterize(scale=4))[4, :, 0].astype(float)
    assert set(np.unique(row).tolist()) == {row.min(), row.max()}


def _edge_levels(pixels: np.ndarray) -> set[float]:
    """The distinct red levels of a black-on-white drawing: {0, 1} when no edge pixel is blended."""
    return set(np.round(pixels[..., 0], 3).ravel().tolist())


@pytest.mark.parametrize(("value", "crisp"), [("crispEdges", True), ("optimizeSpeed", True),
                                              ("geometricPrecision", False), ("auto", False), (None, False)])
def test_shape_rendering_turns_edge_antialiasing_off(value: str | None, crisp: bool) -> None:
    doc = vs.Document(20, 20)
    dot = doc.circle(10, 10, 7.3, fill="black")
    if value is not None:
        dot.set("shape_rendering", value)
    levels = _edge_levels(doc.rasterize(background="white"))
    assert (levels == {0.0, 1.0}) is crisp and {0.0, 1.0} <= levels


def test_crisp_edges_are_inherited_and_keep_paint_order() -> None:
    doc = vs.Document(20, 20)
    group = doc.add(vs.Group(shape_rendering="crispEdges"))
    group.add(vs.circle(10, 10, 7.3, fill="black"))
    doc.rect(0, 0, 10, 20, fill="white")  # drawn after the crisp circle, so it covers its left half
    pixels = doc.rasterize(background="white")
    assert _edge_levels(pixels) == {0.0, 1.0}
    assert pixels[10, 5, 0] == 1.0 and pixels[10, 15, 0] == 0.0


def test_crisp_edges_from_a_style_sheet() -> None:
    doc = vs.Document.from_string(
        '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20"><style>.c { shape-rendering: crispEdges }'
        '</style><circle class="c" cx="10" cy="10" r="7.3"/></svg>')
    assert _edge_levels(doc.rasterize(background="white")) == {0.0, 1.0}


def test_shape_painter_honours_crisp_edges() -> None:
    skia = pytest.importorskip("skia")
    from vecscript.ops._raster._shapes import paint_shapes

    def painted(value: ShapeRendering) -> set[float]:
        doc = vs.Document(20, 20)
        circle = doc.circle(10, 10, 7.3, fill="black", shape_rendering=value)
        surface = skia.Surface(20, 20)
        surface.getCanvas().clear(skia.ColorWHITE)
        paint_shapes(surface.getCanvas(), doc.root, [circle], vs.Matrix())
        pixels = surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType) / 255
        return _edge_levels(pixels)

    assert painted("crispEdges") == {0.0, 1.0}
    assert len(painted("geometricPrecision")) > 2
