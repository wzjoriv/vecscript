"""Icons drawn on a 24-unit grid in the current color: browse them here, place one with ``vs.icon(name)``.

The built-in icons come in sets named with dots: ``ui.`` (actions and controls: ``ui.search``, ``ui.lock``),
``arrows.``, ``text.`` (editor buttons), ``layout.`` (windows and panels), ``media.``, ``communication.``,
``devices.``, ``files.``, ``data.`` (charts), ``commerce.``, ``travel.``, ``weather.``, ``nature.``,
``people.``, ``time.``, ``education.``, ``health.``, ``social.`` and ``shapes.`` (the ``vs.paths`` shapes:
``shapes.heart``, ``shapes.spiral``, ...). The last part alone finds an icon when no other ends with it
(``vs.icon("rain")``), the ``shapes.`` set giving way to the others. Every line is a round-capped 2-unit
stroke in ``currentColor``, and many icons have a solid variant (``filled=True``). A document defines each
icon once as a ``<symbol>`` and places it with ``<use>``; an icon's pieces are named parts (``icon["drops"]``)
to restyle or animate on their own. Add your own with ``vs.registry.icon``; nothing here loads until an
icon is first used.

Examples
--------
>>> import vecscript as vs
>>> "weather.rain" in vs.icons.list(), len(vs.icons.list()) >= 250
(True, True)
>>> doc = vs.Document(96, 24)
>>> for index, name in enumerate(["sun", "rain", "search", "arrows.right"]):
...     _ = doc.add(vs.icon(name)).translate(24 * index, 0)
"""

from __future__ import annotations

import builtins
from typing import TYPE_CHECKING, Any

from ..._internal._component import COMPONENTS as _COMPONENTS
from ..._internal._component import recorded as _recorded
from ..._internal._presets import browsing, catalog, catalog_sheet
from ._constants import PREVIEW_SIZE as _PREVIEW_SIZE
from ._icon import Icon, icon
from ._registry import ICONS

if TYPE_CHECKING:
    from collections.abc import Callable

    from ...document import Document
    from ._registry import IconDrawing

__all__ = ["Icon", "get", "icon", "list", "swatches"]



def _full_name(args: tuple[Any, ...], kwargs: dict[str, Any]) -> tuple[tuple[Any, ...], dict[str, Any]]:
    """The arguments of an ``icon`` call with the name as the full one, so the file reopens the same icon."""
    if args:
        return (ICONS.resolve(args[0]) or args[0], *args[1:]), kwargs
    return args, {**kwargs, "name": ICONS.resolve(kwargs["name"]) or kwargs["name"]}


icon = _recorded("icon", category="icons", preview=lambda: icon("weather.partly_cloudy", _PREVIEW_SIZE),
                 saved=_full_name)(icon)
_COMPONENTS.seal()

__getattr__, __dir__ = catalog(ICONS, __name__)
get: Callable[[str], IconDrawing]
get = browsing(ICONS, __name__, limit=None)[1]


def list(tag: str | None = None) -> builtins.list[str]:  # noqa: A001
    """The icon names, built-in and registered, alphabetically; with `tag`, the icons of one set.

    Parameters
    ----------
    tag : str, optional
        A set: ``"ui"``, ``"arrows"``, ``"weather"``, ... (``vs.registry.icon.sets()`` lists them). Defaults to
        None, every icon.

    Returns
    -------
    list of str
        The full names (``"weather.rain"``).

    Raises
    ------
    ValueError
        If no icon is in the set `tag`; the message lists the sets.

    Examples
    --------
    >>> import vecscript as vs
    >>> vs.icons.list("time")[:3]
    ['time.alarm', 'time.calendar', 'time.calendar_check']
    """
    return sorted(ICONS.list()) if tag is None else ICONS.in_set(tag)


def swatches(tag: str | None = None) -> Document:
    """A sheet of the icons with their names, as a document; with `tag`, the icons of one set.

    Parameters
    ----------
    tag : str, optional
        A set, as for :func:`list`. Defaults to None, every icon.

    Returns
    -------
    Document
        The sheet; a notebook shows it.

    Raises
    ------
    ValueError
        If no icon is in the set `tag`.

    Examples
    --------
    >>> import vecscript as vs
    >>> sheet = vs.icons.swatches("weather")
    >>> sheet.width > 0
    True
    """
    if tag is None:
        return catalog_sheet(ICONS, limit=None)
    return catalog_sheet(ICONS, names=ICONS.in_set(tag), title=f"{tag} icons", limit=None)
