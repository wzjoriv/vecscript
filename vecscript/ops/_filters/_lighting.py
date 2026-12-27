"""
``feDiffuseLighting`` and ``feSpecularLighting`` as skia lighting image filters.
"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import TYPE_CHECKING, Any, Final

from ..._internal._backend import lazy_backend, on_switch
from .._constants import LIGHT_SOURCES, SPECULAR_SHADER, SPOT_CUTOFF

if TYPE_CHECKING:
    import skia
    import skia as sk

    from ...model.elements.core import Element
    from ._filter_frame import Frame
else:
    sk = lazy_backend(globals(), "rendering filters")

__all__ = ["lighting_filter"]

CHANNEL_MAX: Final = 255
PROBE_CONSTANT: Final = 0.5
"""The ``specularConstant`` of the probe light that finds where a surface faces away from a point or spot."""
PROBE_THRESHOLD: Final = 0.75
"""Probe alphas at or over this mark a surface facing away (skia saturates those, the rest stay under half)."""


def _color(primitive: Element, linear: bool) -> int:
    """The ``lighting-color`` of *primitive* as a skia color, in linear light when *linear*."""
    from ...model.attributes.cascade import computed
    from ...model.color.color import as_color

    text = str(computed(primitive, "lighting-color", "white", []))
    if text == "currentColor":
        text = str(computed(primitive, "color", "black", []))
    red, green, blue, _ = as_color(text).uint8
    color = sk.Color(red, green, blue)
    return sk.ColorFilters.SRGBToLinearGamma().filterColor(color) if linear else color


def _point(source: Element, names: tuple[str, str, str], frame: Frame) -> skia.Point3:
    """A light coordinate triple in user space (bounding-box fractions when ``primitiveUnits`` asks)."""
    x, y, z = (float(source.get(name, 0)) for name in names)
    if frame.bounding and frame.box is not None:
        box = frame.box
        x, y = box.x + x * box.width, box.y + y * box.height
        z *= math.sqrt((box.width ** 2 + box.height ** 2) / 2)
    return sk.Point3(x, y, z)


def _direction(source: Element) -> skia.Point3:
    azimuth = math.radians(float(source.get("azimuth", 0)))
    elevation = math.radians(float(source.get("elevation", 0)))
    return sk.Point3(math.cos(azimuth) * math.cos(elevation), math.sin(azimuth) * math.cos(elevation),
                       math.sin(elevation))


def lighting_filter(primitive: Element, first: Any, frame: Frame, linear: bool) -> Any:
    """``feDiffuseLighting`` or ``feSpecularLighting`` as a skia image filter reading *first*'s alpha.

    Parameters
    ----------
    primitive : Element
        The lighting primitive, holding one light source.
    first : skia.ImageFilter or None
        Its input (None is the layer being filtered).
    frame : Frame
        The filter's frame; light positions follow ``primitiveUnits``.
    linear : bool
        Colors mix in linear light, so ``lighting-color`` is converted.

    Returns
    -------
    skia.ImageFilter
        The lit surface; *first* unchanged when there is no light source.
    """
    light = next((child for child in primitive if getattr(child, "tag", None) in LIGHT_SOURCES), None)
    if light is None:
        return first
    color = _color(primitive, linear)
    scale = float(primitive.get("surfaceScale", 1))
    diffuse = primitive.tag == "feDiffuseLighting"
    if diffuse:
        shading: tuple[float, ...] = (float(primitive.get("diffuseConstant", 1)),)
    else:
        shading = (float(primitive.get("specularConstant", 1)), float(primitive.get("specularExponent", 1)))
    if light.tag == "feDistantLight":
        if diffuse:
            return sk.ImageFilters.DistantLitDiffuse(_direction(light), color, scale, *shading, first)
        constant = float(primitive.get("specularConstant", 1))
        exponent = float(primitive.get("specularExponent", 1))
        return _distant_specular(_direction(light), color, scale, constant, exponent, first)
    location = _point(light, ("x", "y", "z"), frame)
    if light.tag == "fePointLight":
        if diffuse:
            return sk.ImageFilters.PointLitDiffuse(location, color, scale, *shading, first)
        lit = sk.ImageFilters.PointLitSpecular(location, color, scale, *shading, first)
        return _facing_only(lit, location, scale, first)
    target = _point(light, ("pointsAtX", "pointsAtY", "pointsAtZ"), frame)
    cone = light.get("limitingConeAngle")
    cutoff = abs(float(cone)) if cone is not None else SPOT_CUTOFF
    spot = (location, target, float(light.get("specularExponent", 1)), cutoff, color, scale, *shading, first)
    if diffuse:
        return sk.ImageFilters.SpotLitDiffuse(*spot)
    return _facing_only(sk.ImageFilters.SpotLitSpecular(*spot), location, scale, first)


def _facing_only(lit: Any, location: skia.Point3, scale: float, first: Any) -> Any:
    """The point or spot specular filter *lit* kept where ``N.H > 0`` for a light at *location*.

    Skia saturates every pixel whose ``N.H`` is negative, so surfaces facing away from the light come out
    fully lit. A white point light with half strength and exponent 1 stays at or under half there wherever
    ``N.H >= 0``; a table turns its alpha into a step that masks *lit*.
    """
    probe = sk.ImageFilters.PointLitSpecular(location, sk.Color(255, 255, 255), scale, PROBE_CONSTANT, 1.0, first)
    cut = round(CHANNEL_MAX * PROBE_THRESHOLD)
    step = sk.TableColorFilter.MakeARGB([CHANNEL_MAX] * cut + [0] * (CHANNEL_MAX + 1 - cut), None, None, None)
    mask = sk.ImageFilters.ColorFilter(step, probe)
    return sk.ImageFilters.Xfermode(sk.BlendMode.kSrcIn, mask, lit)


def _distant_specular(direction: skia.Point3, color: int, scale: float, constant: float, exponent: float,
                      first: Any) -> Any:
    """``feSpecularLighting`` under a distant light: ``N.H`` from a white diffuse light along the halfway vector.

    The halfway vector of a distant light is constant, so a diffuse pass along it yields ``max(N.H, 0)``
    per pixel; a color filter raises it to *exponent*. Skia's own specular filter saturates pixels facing
    away from the halfway vector instead of leaving them dark.
    """
    x, y, z = direction.fX, direction.fY, direction.fZ + 1
    length = math.sqrt(x * x + y * y + z * z)
    halfway = sk.Point3(x / length, y / length, z / length) if length else sk.Point3(0, 0, 0)
    facing = sk.ImageFilters.DistantLitDiffuse(halfway, sk.Color(255, 255, 255), scale, 1.0, first)
    red, green, blue = (((color >> shift) & 0xFF) / 255 for shift in (16, 8, 0))
    effect = _specular_effect(SPECULAR_SHADER.format(constant=float(constant), exponent=float(exponent),
                                                     red=red, green=green, blue=blue))
    return sk.ImageFilters.ColorFilter(effect.makeColorFilter(sk.Data.MakeEmpty()), facing)


@lru_cache(maxsize=64)
def _specular_effect(source: str) -> Any:
    return sk.RuntimeEffect.MakeForColorFilter(source)


on_switch(_specular_effect.cache_clear)
