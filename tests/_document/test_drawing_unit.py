from __future__ import annotations

import pytest

import vecscript as vs


class TestDrawingUnit:
    def test_a_paper_page_can_count_in_pixels(self) -> None:
        page = vs.Document(size="a4", unit="px")
        assert page.size == (vs.mm(210), vs.mm(297))
        assert page.view_box.width == pytest.approx(vs.mm(210).to("px").value)
        assert page.view_box.height == pytest.approx(vs.mm(297).to("px").value)

    def test_a_pixel_page_can_count_in_millimeters(self) -> None:
        page = vs.Document(800, 600, unit="mm")
        assert page.size == (800, 600)
        assert page.view_box.width == pytest.approx(vs.Length(800).to("mm").value)

    def test_lengths_with_units_convert_to_the_drawing_unit(self) -> None:
        page = vs.Document(size="a4", unit="px")
        band = page.rect(0, 0, vs.mm(10), 5)
        assert float(band.get("width", 0)) == pytest.approx(vs.mm(10).to("px").value, abs=1e-3)

    def test_without_a_unit_the_size_keeps_its_own(self) -> None:
        assert vs.Document(size="a4").view_box.width == 210
        assert vs.Document(size="letter").view_box.width == 8.5

    @pytest.mark.parametrize("name", ["a4", "letter-landscape", "slide-16:9"])
    def test_a_named_size_alone_is_the_size(self, name: str) -> None:
        assert vs.Document(name).root.to_string() == vs.Document(size=name).root.to_string()

    def test_a_page_size_alone_is_the_size(self) -> None:
        assert vs.Document(vs.sizes.a5).size == vs.Document(size="a5").size

    def test_a_length_alone_stays_the_width(self) -> None:
        assert vs.Document("60mm").width == vs.mm(60)

    def test_an_unknown_name_says_which_sizes_exist(self) -> None:
        with pytest.raises(vs.errors.UnknownNameError, match="a4"):
            vs.Document("a44")

    def test_a_unit_needs_a_size(self) -> None:
        with pytest.raises(ValueError, match="needs a page size"):
            vs.Document(unit="px")

    def test_a_unit_is_absolute(self) -> None:
        with pytest.raises(ValueError, match="absolute length unit"):
            vs.Document(10, 10, unit="%")

    def test_a_unit_and_a_view_box_conflict(self) -> None:
        with pytest.raises(TypeError, match="unit= or view_box="):
            vs.Document(10, 10, unit="px", view_box=(0, 0, 1, 1))

    def test_a_unit_takes_no_root(self) -> None:
        with pytest.raises(TypeError, match="root="):
            vs.Document(unit="px", root=vs.Svg())


class TestSizeNamesIgnoreCase:
    @pytest.mark.parametrize("name", ["A4", "Letter", "A4-Landscape", "SLIDE-16:9"])
    def test_any_case_reads_as_the_name(self, name: str) -> None:
        assert vs.Document(name).size == vs.Document(size=name.lower()).size
        assert vs.sizes.get(name) == vs.sizes.get(name.lower())

    def test_the_error_lists_the_names_as_registered(self) -> None:
        with pytest.raises(vs.errors.UnknownNameError, match="unknown size 'a44'; did you mean 'a4'"):
            vs.Document("A44")
