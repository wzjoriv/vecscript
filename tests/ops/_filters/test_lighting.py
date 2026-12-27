from __future__ import annotations

import numpy as np
import pytest

import vecscript as vs

LIGHT_UP = ('<filter id="f"><feDiffuseLighting surfaceScale="10" lighting-color="{color}">'
            '<feDistantLight elevation="90"/></feDiffuseLighting></filter>')


def draw(body: str) -> np.ndarray:
    doc = vs.Document.from_string(f'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="60">{body}</svg>')
    return doc.rasterize(background="white")


def test_diffuse_light_darkens_the_rim_of_a_shape() -> None:
    pixels = draw(LIGHT_UP.format(color="lime") + '<circle cx="30" cy="30" r="15" fill="red" filter="url(#f)"/>')
    rim = pixels[30, 13:19, 1].min()
    assert pixels[30, 30, 1] == pytest.approx(1.0, abs=0.02) and rim < 0.5


def test_a_later_sibling_keeps_the_lit_rim() -> None:
    pixels = draw(LIGHT_UP.format(color="lime") + '<g><circle cx="30" cy="30" r="15" fill="red" filter="url(#f)"/>'
                  '<circle cx="80" cy="30" r="10" fill="red"/></g>')
    assert pixels[30, 13:19, 1].min() < 0.5 and np.allclose(pixels[30, 80], (1, 0, 0, 1), atol=0.02)


def test_lighting_color_survives_the_linear_light_round_trip() -> None:
    pixels = draw(LIGHT_UP.format(color="#808080") + '<rect width="100" height="60" filter="url(#f)"/>')
    assert pixels[30, 50, 0] == pytest.approx(128 / 255, abs=0.02)


def test_point_light_is_placed_in_user_space() -> None:
    pixels = draw('<filter id="f" x="0" y="0" width="1" height="1"><feDiffuseLighting lighting-color="white">'
                  '<fePointLight x="10" y="30" z="10"/></feDiffuseLighting></filter>'
                  '<rect width="100" height="60" filter="url(#f)"/>')
    assert pixels[30, 10, 0] > pixels[30, 90, 0] + 0.3


def test_specular_rim_facing_away_from_a_distant_light_stays_dark() -> None:
    pixels = draw('<filter id="f"><feSpecularLighting surfaceScale="10" lighting-color="lime">'
                  '<feDistantLight elevation="180"/></feSpecularLighting></filter>'
                  '<circle cx="30" cy="30" r="15" fill="red" filter="url(#f)"/>')
    lit, away = pixels[30, 13:19, 0].min(), pixels[30, 41:48, 0].max()
    assert lit < 0.5 and away > 0.95


@pytest.mark.parametrize("light", ['<fePointLight x="-40" y="30" z="10"/>',
                                   '<feSpotLight x="-40" y="30" z="10" pointsAtX="30" pointsAtY="30" '
                                   'specularExponent="1.5" limitingConeAngle="60"/>'])
@pytest.mark.parametrize("exponent", ["1", "2", "20.5"])
def test_specular_rim_facing_away_from_a_point_or_spot_light_stays_dark(light: str, exponent: str) -> None:
    pixels = draw(f'<filter id="f"><feGaussianBlur stdDeviation="3"/><feSpecularLighting surfaceScale="30" '
                  f'specularExponent="{exponent}" lighting-color="lime">{light}</feSpecularLighting></filter>'
                  '<circle cx="30" cy="30" r="15" fill="red" filter="url(#f)"/>')
    lit, away = pixels[30, 18:23, 0].min(), pixels[30, 40:50, 0].min()
    assert lit < 0.5 and away > 0.95
