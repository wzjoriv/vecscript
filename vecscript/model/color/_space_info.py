"""
What each color space's channels are: names, nominal ranges and which one is a hue; the one table behind channel
lookup by name, ``clamp``, hue wrapping and hue interpolation.

The built-in spaces are written out here (short and long channel names, clip bounds, hue channel), so channel
lookup never loads ``lcms2``; a test keeps the names and hues equal to lcms2's. Device and registered spaces are
read from their profile or registration on first use, then kept.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Final

from ._space import ColorSpace
from ._spaces import REGISTERED, color_space

__all__ = ["SPACE_INFO", "SpaceInfo", "forget", "space_channel", "space_channel_names", "space_info"]

Range = tuple[float | None, float | None]


@dataclass(frozen=True)
class SpaceInfo:
    """One color space: its channel names (short name first, then accepted long names), ranges and hue channel.

    A channel range is ``(low, high)`` with None for an open end; the hue channel has no range and wraps at 360.
    """

    name: str
    names: tuple[tuple[str, ...], ...]
    ranges: tuple[Range, ...]
    hue: int | None = None

    def channel(self, name: str) -> int:
        """The index of the channel called *name* (any case); KeyError listing the names otherwise."""
        key = name.lower()
        for index, names in enumerate(self.names):
            if key in names:
                return index
        known = ", ".join(names[0] + (f" ({'/'.join(names[1:])})" if len(names) > 1 else "") for names in self.names)
        raise KeyError(f"{self.name} has no channel {name!r}; it has {known} (and 'alpha')")


_UNIT: Final[Range] = (0.0, 1.0)
_OPEN: Final[Range] = (None, None)
_POSITIVE: Final[Range] = (0.0, None)
_HUE: Final[Range] = (None, None)
_PERCENT: Final[Range] = (0.0, 100.0)
_NO_EXTRA: Final = ((), (), ())
_RGB_EXTRA: Final = (("red",), ("green",), ("blue",))
_LIGHTNESS: Final = (("lightness",), (), ())
_POLAR_EXTRA: Final = (("lightness",), ("chroma",), ("hue",))
_RGB: Final = ("r", "g", "b")
_LAB: Final = ("l", "a", "b")
_LCH: Final = ("l", "c", "h")
_XYZ: Final = ("x", "y", "z")
_POLAR_HUE: Final = 2
_RGB_SPACES: Final = ("srgb", "srgb-linear", "display-p3", "display-p3-linear", "a98-rgb", "a98-rgb-linear",
                      "rec2020", "rec2020-linear")


@dataclass(frozen=True)
class _Row:
    """One built-in space: short channel names, extra spellings per channel, clip bounds and hue index."""

    short: tuple[str, str, str]
    extra: tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]
    ranges: tuple[Range, Range, Range]
    hue: int | None = None


_ROWS: Final[dict[str, _Row]] = {
    **{name: _Row(_RGB, _RGB_EXTRA, (_UNIT, _UNIT, _UNIT)) for name in _RGB_SPACES},
    "lab": _Row(_LAB, _LIGHTNESS, (_PERCENT, _OPEN, _OPEN)),
    "oklab": _Row(_LAB, _LIGHTNESS, (_UNIT, _OPEN, _OPEN)),
    "lch": _Row(_LCH, _POLAR_EXTRA, (_PERCENT, _POSITIVE, _HUE), _POLAR_HUE),
    "oklch": _Row(_LCH, _POLAR_EXTRA, (_UNIT, _POSITIVE, _HUE), _POLAR_HUE),
    "hsl": _Row(("h", "s", "l"), (("hue",), ("saturation",), ("lightness",)), (_HUE, _UNIT, _UNIT), 0),
    "hwb": _Row(("h", "w", "b"), (("hue",), ("whiteness",), ("blackness",)), (_HUE, _UNIT, _UNIT), 0),
    "xyz-d65": _Row(_XYZ, _NO_EXTRA, (_POSITIVE, _POSITIVE, _POSITIVE)),
    "xyz-d50": _Row(_XYZ, _NO_EXTRA, (_POSITIVE, _POSITIVE, _POSITIVE)),
}


def _build(name: str) -> SpaceInfo:
    row = _ROWS[name]
    names = tuple((first, *(spelling for spelling in extra if spelling != first))
                  for first, extra in zip(row.short, row.extra, strict=True))
    return SpaceInfo(name, names, row.ranges, row.hue)


def _device(space: ColorSpace) -> SpaceInfo:
    """Device values: one ``0..1`` channel per ink or device channel, named as the profile spells it."""
    names = tuple((channel.lower(),) for channel in space.channels)
    return SpaceInfo(str(space), names, ((0.0, 1.0),) * len(names))


def _registered(name: str) -> SpaceInfo:
    """A space registered in ``vs.registry.color_space``: its own channel names, ranges and hue."""
    space = REGISTERED[name]
    ranges = space.ranges or ((None, None),) * len(space.channels)
    return SpaceInfo(name, tuple((channel,) for channel in space.channels), ranges, space.hue)


class _Table(Mapping[str, SpaceInfo]):
    """The spaces by canonical name; each :class:`SpaceInfo` is built from lcms2 on first lookup and kept."""

    def __init__(self) -> None:
        self._built: dict[str, SpaceInfo] = {}

    def __getitem__(self, name: str) -> SpaceInfo:
        try:
            return self._built[name]
        except KeyError:
            if isinstance(name, ColorSpace) and name.device:
                return self._built.setdefault(name, _device(name))
            if name in REGISTERED:
                return self._built.setdefault(name, _registered(name))
            if name not in _ROWS:
                raise
            return self._built.setdefault(name, _build(name))

    def __iter__(self) -> Iterator[str]:
        return iter([*_ROWS, *REGISTERED])

    def __len__(self) -> int:
        return len(_ROWS) + len(REGISTERED)


SPACE_INFO: Final[Mapping[str, SpaceInfo]] = _Table()
"""Every color space by canonical name."""


def forget(name: str) -> None:
    """Drop the kept :class:`SpaceInfo` of *name* (a registered space that was replaced or removed)."""
    SPACE_INFO._built.pop(name, None)  # type: ignore[attr-defined]


def space_info(space: str) -> SpaceInfo:
    """The :class:`SpaceInfo` of a CSS color space name (``-`` or ``_``); ValueError if unknown."""
    return SPACE_INFO[color_space(space)]


def space_channel_names(space: str) -> tuple[str, ...]:
    """The short channel names of a CSS color space, e.g. ``("l", "c", "h")`` for ``"oklch"``."""
    return tuple(names[0] for names in space_info(space).names)


def space_channel(space: str, name: str) -> int:
    """The index of the channel called *name* (any case, short or long) in a CSS color space; KeyError otherwise."""
    return space_info(space).channel(name)
