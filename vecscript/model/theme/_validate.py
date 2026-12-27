"""
Checks on resolved role styles: known property names, paints that parse and values that stay inside their declaration.
"""

from __future__ import annotations

import re
import warnings
from collections.abc import Iterable

from ..._internal._constants import CSS_FILTER_FUNCTIONS
from ..._internal._messages import suggest
from ...errors import ThemeError, ThemeWarning
from ..attributes.names import PRESENTATION_ATTRIBUTES
from ..color.color import Color
from ._constants import (
    EXTRA_ROLE_PROPERTIES,
    MOTION_PROPERTIES,
    PAINT_PROPERTIES,
    RENAMED_ROLES,
    ROLE_ATTRIBUTES,
    TYPO_LENGTH,
    UNSAFE_VALUE_RE,
)

__all__ = ["check_property", "check_value", "renamed_role", "role_hint", "warn_misspelled"]

ROLE_PROPERTIES = PRESENTATION_ATTRIBUTES | ROLE_ATTRIBUTES | EXTRA_ROLE_PROPERTIES
_FILTER_ITEM_RE = re.compile(r"\s*(?:url\([^()]*\)|([a-z-]+)\([^()]*\))\s*")


def renamed_role(name: str) -> str | None:
    """The current name of a former role (``"frame.bezel"`` -> ``"mockup.bezel"``), roles below it too, else None.

    Examples
    --------
    >>> from vecscript.model.theme._validate import renamed_role
    >>> renamed_role("frame.bezel"), renamed_role("frame.icon.hover"), renamed_role("frame.photo")
    ('mockup.bezel', 'mockup.icon.hover', None)
    """
    head, _, rest = name.partition(".")
    middle, _, tail = rest.partition(".")
    now = RENAMED_ROLES.get(f"{head}.{middle}")
    return None if now is None else f"{now}.{tail}" if tail else now


def role_hint(name: str, roles: Iterable[str]) -> str:
    """``"; it is now 'x'"`` for a former role name, else the closest *roles* (:func:`suggest`)."""
    now = renamed_role(name)
    return f"; it is now {now!r}" if now is not None else suggest(name, roles)


def warn_misspelled(section: str, given: Iterable[str], builtin: Iterable[str], *, stacklevel: int = 3) -> None:
    """Warn (:class:`~vecscript.errors.ThemeWarning`) for each new name of *given* that looks like a built-in one.

    A name warns when it is not built in, a built-in name is one edit from it (two letters swapped; one changed,
    missing or extra in names of at least ``TYPO_LENGTH`` letters) and that built-in is not also given, so a
    deliberate color of one's own beside the built-in stays quiet.

    Parameters
    ----------
    section : {"palette", "roles"}
        Which table the names are from.
    given : iterable of str
        The names written (dotted, as flattened).
    builtin : iterable of str
        The built-in names of the table.
    stacklevel : int, optional
        Passed to :func:`warnings.warn`. Defaults to 3.

    Examples
    --------
    >>> import warnings
    >>> from vecscript.model.theme._validate import warn_misspelled
    >>> with warnings.catch_warnings(record=True) as caught:
    ...     warnings.simplefilter("always")
    ...     warn_misspelled("roles", ["titel", "badge"], ["title", "text"])
    >>> [str(w.message) for w in caught]
    ["roles key 'titel' looks like 'title'; a new role 'titel' was added"]
    """
    names = set(given)
    known = list(builtin)
    kind = "color" if section == "palette" else "role"
    for name in sorted(names.difference(known)):
        close = next((other for other in known if _one_edit(name, other)), None)
        if close is not None and close not in names:
            warnings.warn(f"{section} key {name!r} looks like {close!r}; a new {kind} {name!r} was added",
                          ThemeWarning, stacklevel=stacklevel)


def check_property(where: str, prop: str) -> None:
    """Raise ThemeError unless *prop* is a presentation property a role can set."""
    if prop in MOTION_PROPERTIES:
        raise ThemeError(f"{where}: roles cannot set {prop!r}; animate with element.animate presets, whose "
                         "defaults come from the theme's [motion] table, and style states with roles such as "
                         "'button.hover'")
    if prop not in ROLE_PROPERTIES:
        raise ThemeError(f"{where}: unknown property {prop!r}{suggest(prop, ROLE_PROPERTIES)}")


def _valid_filter(text: str) -> bool:
    if text.strip() == "none":
        return True
    position, found = 0, False
    while position < len(text):
        match = _FILTER_ITEM_RE.match(text, position)
        if match is None or match.end() == position or (match.group(1) and match.group(1) not in CSS_FILTER_FUNCTIONS):
            return False
        position, found = match.end(), True
    return found


def check_value(where: str, prop: str, value: object, *, palette: Iterable[str] = ()) -> None:
    """Raise ThemeError if a resolved *value* could break out of its CSS declaration or is not a valid paint; a
    paint that is not a color suggests the closest *palette* names first."""
    if isinstance(value, Color) or not isinstance(value, str):
        return
    if UNSAFE_VALUE_RE.search(value) or value.count('"') % 2 or value.count("'") % 2:
        raise ThemeError(f"{where}: {value!r} is not a safe CSS value; braces, ';', '<', '>', '@', '\\', "
                         "comments and unbalanced quotes are not allowed")
    if prop == "filter" and not _valid_filter(value):
        raise ThemeError(f"{where}: {value!r} is not a CSS filter list; use a filter function such as "
                         "blur(2px) or url(#id), or name a filter preset with the role's 'effect' key")
    if prop in PAINT_PROPERTIES:
        from ..color import NAMED_COLORS
        from ..color.paint import parse_paint

        try:
            parse_paint(value)
        except ValueError:
            hint = (suggest(value.strip(), palette) or suggest(value.strip().lower(), NAMED_COLORS)
                    or "; use a palette name, a color name, #rrggbb, rgb(...), none or url(#id)")
            raise ThemeError(f"{where}: {value!r} is not a color{hint}") from None


def _one_edit(name: str, other: str) -> bool:
    """Whether *name* is *other* with one letter changed, two neighbours swapped, or one letter missing or extra."""
    if len(name) == len(other):
        diff = [index for index, (a, b) in enumerate(zip(name, other, strict=True)) if a != b]
        swapped = (len(diff) == 2 and diff[1] == diff[0] + 1 and name[diff[0]] == other[diff[1]]
                   and name[diff[1]] == other[diff[0]])
        return swapped or (len(diff) == 1 and len(name) >= TYPO_LENGTH)
    short, long = sorted((name, other), key=len)
    if len(long) - len(short) != 1 or len(short) < TYPO_LENGTH:
        return False
    return any(long[:index] + long[index + 1:] == short for index in range(len(long)))
