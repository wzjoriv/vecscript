from __future__ import annotations

import pytest

import vecscript as vs


def _card(width: float = 100, height: float = 60) -> vs.Document:
    doc = vs.Document(width, height)
    doc.rect(0, 0, width, height, fill="tomato")
    return doc


class TestPlacedDocuments:
    @pytest.mark.parametrize("make", [vs.HStack, vs.VStack, vs.Overlay, vs.Group])
    def test_a_document_takes_up_its_page_size(self, make: type) -> None:
        container = make(_card())
        assert container[0].bbox == vs.BBox(0, 0, 100, 60)
        assert container[0][0].tag == "svg"

    def test_a_row_of_pages_spaces_them_by_their_sizes(self) -> None:
        row = vs.HStack(_card(), _card(40, 40), gap=20)
        assert [child.bbox.x for child in row] == [0, 120]
        assert row.bbox.width == 160

    def test_a_page_sized_in_millimeters_measures_in_pixels(self) -> None:
        placed = vs.Group(vs.Document(size="a6"))[0]
        assert placed.bbox.width == pytest.approx(vs.mm(105).to("px").value)

    def test_placement_methods_work_on_a_placed_page(self) -> None:
        group = vs.Group()
        poster = group.add(_card())
        badge = group.add(_card(20, 20))
        badge.right_of(poster, gap=5)
        assert badge.bbox.x == 105
        assert badge.center.y == poster.center.y

    def test_a_page_with_a_relative_size_takes_its_view_box(self) -> None:
        page = vs.Document("100%", "100%", view_box=(0, 0, 40, 30))
        assert vs.Group(page)[0].bbox == vs.BBox(0, 0, 40, 30)

    def test_the_document_added_is_not_changed(self) -> None:
        page = vs.Document()
        page.circle(10, 10, 5)
        vs.HStack(page)
        assert page.auto_size


class TestScaled:
    def test_the_copy_is_larger_and_shows_the_same_area(self) -> None:
        card = _card()
        double = card.scaled(2)
        assert double.size == (200, 120)
        assert double.view_box == card.view_box
        assert card.size == (100, 60)

    def test_a_scaled_page_takes_up_the_scaled_size_in_a_layout(self) -> None:
        row = vs.HStack(_card(), _card().scaled(0.5), gap=10)
        assert row[1].bbox == vs.BBox(110, 0, 50, 30)

    def test_a_physical_size_keeps_its_unit(self) -> None:
        assert vs.Document(size="a6").scaled(2).width == vs.mm(210)

    def test_a_page_without_a_size_is_fitted_first(self) -> None:
        page = vs.Document()
        page.rect(10, 10, 20, 10)
        tripled = page.scaled(3)
        assert tripled.size == (60, 30)
        assert tripled.view_box == vs.ViewBox(10, 10, 20, 10)

    @pytest.mark.parametrize("factor", [0, -1])
    def test_the_factor_is_above_zero(self, factor: float) -> None:
        with pytest.raises(ValueError, match="above 0"):
            _card().scaled(factor)
