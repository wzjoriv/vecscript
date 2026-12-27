"""
How long a document's animations run, without loading the video stack.
"""

from __future__ import annotations

import math
import re
import sys
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from ..document import Document

__all__ = ["TIMECOUNT_RE", "TIME_SCALE", "VIDEO_MODULE", "animation_duration", "clock_seconds"]

TIMECOUNT_RE: Final = re.compile(r"^\s*([+-]?\d*\.?\d+)\s*(ms|s|min|h)?\s*$")
"""A plain SMIL clock value: a number with an optional ``ms``, ``s``, ``min`` or ``h`` unit."""
TIME_SCALE: Final = {"ms": 0.001, "s": 1.0, "min": 60.0, "h": 3600.0, None: 1.0}
"""Seconds per unit of a clock value."""
VIDEO_MODULE: Final = "vecscript.motion.video._element"
"""The module defining ``vs.video.Video``; a document holds no video until it is imported."""


def clock_seconds(value: object) -> float | None:
    """A plain clock value (``"1.5s"``, ``"200ms"``) in seconds, else None.

    Examples
    --------
    >>> from vecscript.motion._duration import clock_seconds
    >>> clock_seconds("200ms"), clock_seconds("indefinite")
    (0.2, None)
    """
    match = TIMECOUNT_RE.match(str(value))
    if match is None:
        return None
    return float(match.group(1)) * TIME_SCALE[match.group(2)]


def animation_duration(document: Document) -> float | None:
    """End of the last SMIL animation (``begin + dur``) or playing video in seconds.

    Only plain clock values count; event or syncbase timings are ignored. A video counts when it plays
    without looping, until its footage runs out.

    Parameters
    ----------
    document : Document
        The drawing to inspect.

    Returns
    -------
    float or None
        The end time in seconds, or None when no animation qualifies.

    See Also
    --------
    vecscript.video.frames : Uses this as the default duration.

    Examples
    --------
    >>> import vecscript as vs
    >>> from vecscript.motion.video import animation_duration
    >>> doc = vs.Document(10, 10)
    >>> animation_duration(doc) is None
    True
    """
    from .._internal._constants import MOTION_3D
    from ..model.elements.animation import AnimationElement

    ends = []
    for element in document.root.find_all(AnimationElement):
        dur = clock_seconds(element.get("dur", ""))
        if dur is not None:
            ends.append((clock_seconds(element.get("begin", 0)) or 0.0) + dur)
    for node in document.root.iter():
        for track in node.__dict__.get(MOTION_3D, ()):
            if math.isfinite(track.end):
                ends.append(track.end)
    video = sys.modules.get(VIDEO_MODULE)
    for element in document.root.find_all(video.Video) if video is not None else ():
        end = element._ends_at()
        if end is not None:
            ends.append(end)
    return max(ends) if ends else None
