"""
Reading the words for a side of an axis: ``start``, ``left``, ``middle`` and the rest.
"""

from __future__ import annotations

from collections.abc import Collection

from ._constants import AXIS_SIDES, CENTER_SPELLINGS, SIDE_DIRECTIONS

__all__ = ["preset_side", "side_choice"]


def preset_side(preset: str, side: object, choices: Collection[str]) -> str:
    """*side*, the first argument of an animation preset such as ``wipe_in``, checked against *choices*.

    Raises
    ------
    TypeError
        If *side* is a number: the duration given first, where the side goes.
    ValueError
        If *side* is another word.

    Examples
    --------
    >>> from vecscript._internal._sides import preset_side
    >>> preset_side("wipe_in", "top", ("left", "top"))
    'top'
    >>> preset_side("wipe_in", 1, ("left", "top"))
    Traceback (most recent call last):
    ...
    TypeError: wipe_in() takes the side first, then the duration: wipe_in('left', 1) or wipe_in(duration=1)
    """
    if isinstance(side, (int, float)) and not isinstance(side, bool):
        raise TypeError(f"{preset}() takes the side first, then the duration: {preset}('left', {side!r}) or "
                        f"{preset}(duration={side!r})")
    if side not in choices:
        raise ValueError(f"{preset} side {side!r}: use one of {', '.join(map(repr, choices))}")
    return str(side)


def side_choice(value: str, axis: int, choices: tuple[str, ...], owner: str, keyword: str = "align") -> str:
    """*value* spelled as *choices* spells it, where ``"start"`` and ``"end"`` and the sides of *axis* are one word.

    So ``"left"`` and ``"start"`` name the same edge of x, ``"top"`` and ``"start"`` of y; hyphens read as
    underscores, and ``"middle"`` and ``"centre"`` read as ``"center"``. The error names every choice with its other spelling, and says when the word belongs to the
    other axis.

    Parameters
    ----------
    value : str
        The word given.
    axis : int
        0 for x (left to right), 1 for y (top to bottom).
    choices : tuple of str
        The accepted words in their stored spelling.
    owner : str
        What takes the word, for the message (``"VStack"``, ``"right_of()"``).
    keyword : str, optional
        The keyword, for the message. Defaults to ``"align"``.

    Returns
    -------
    str
        The word from *choices*.

    Raises
    ------
    ValueError
        If the word is none of the choices or their other spellings.

    Examples
    --------
    >>> from vecscript._internal._sides import side_choice
    >>> side_choice("left", 0, ("start", "center", "end"), "VStack")
    'start'
    >>> side_choice("end", 1, ("center", "top", "bottom"), "right_of()")
    'bottom'
    >>> side_choice("middle", 1, ("center", "top", "bottom"), "right_of()")
    'center'
    >>> side_choice("top", 0, ("start", "center", "end"), "VStack")
    Traceback (most recent call last):
    ...
    ValueError: VStack takes align='start' (or 'left'), 'center', 'end' (or 'right'), not 'top', which is a vertical side
    """
    word = value.replace("-", "_") if isinstance(value, str) else value
    if word in CENTER_SPELLINGS:
        word = "center"
    start, end = AXIS_SIDES[axis]
    other = {"start": start, start: "start", "end": end, end: "end"}
    if word in choices:
        return word
    if other.get(word) in choices:
        return other[word]
    listing = ", ".join(f"{choice!r} (or {other[choice]!r})" if choice in other else repr(choice) for choice in choices)
    why = f", which is {SIDE_DIRECTIONS[1 - axis]}" if word in AXIS_SIDES[1 - axis] else ""
    raise ValueError(f"{owner} takes {keyword}={listing}, not {value!r}{why}")
