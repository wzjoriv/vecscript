"""Video: drawings rendered into video files through the video backends, and video files read back as footage.

A video backend writes frames into a file, reads a file back as frames, or both: ``ffmpeg`` (the ffmpeg
program), ``pyav`` (the optional ``av`` package), ``webcodecs`` (the browser's encoder and decoder) and
``builtin`` (GIF, APNG and numbered PNG frames, everywhere). A call uses its ``encoder=`` or ``decoder=``, else
the session's ``backends.use(...)``, else the first of ``backends.order`` that runs here and handles the file;
``vecscript doctor`` shows which that is. :class:`VideoBackend` is the interface for adding one.

In the browser, where ffmpeg cannot run, GIF and APNG are written by the built-in encoders and MP4 and WebM by
the page's WebCodecs encoder (``await doc.save_async("x.webm")``, ``await scene.save_async(...)``); footage is
read through its decoder (``await footage.load_async()``).

``doc.to_video()`` and ``scene.to_video()`` render frame by frame and return a :class:`Footage`, kept in a
cache by content so the same video is never rendered twice (:func:`clear_cache` empties it);
``doc.save("x.mp4")`` saves one directly. A *renderer* is any callable ``renderer(document, seconds)``
returning PNG bytes or an ``(height, width, 4)`` uint8 RGBA array; ``"raster"`` is built in. A
:class:`Scene` subclass bundles a drawing, its ``step`` and its settings, so one file can hold several
animations. :class:`Footage` reads video files lazily, and :class:`Video` places footage in a drawing.

Example
-------
>>> import vecscript as vs
>>> class Grow(vs.video.Scene):
...     width, height, duration = 64, 64, 1.0
...     def build(self, doc):
...         self.dot = doc.circle(32, 32, 4, fill="tomato")
...     def step(self, seconds):
...         self.dot.r = 4 + 20 * seconds
>>> Grow().to_video().save("grow.mp4")  # doctest: +SKIP
>>> vs.video.backends.order
['ffmpeg', 'pyav', 'webcodecs', 'builtin']
"""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING, Any, Final

from . import per_frame

if TYPE_CHECKING:
    from ._animation import DEFAULT_FPS, animation_duration, frames, renderers
    from ._backends import VideoBackend, backends
    from ._cache import clear_cache
    from ._element import Video
    from ._ffmpeg import find_ffmpeg
    from ._footage import Footage
    from ._frames import Frame, RGBAArray, frame_times
    from ._loader import load_scenes
    from ._scene import Scene

__all__ = [
    "Scene",
    "per_frame",
    "Footage",
    "Video",
    "VideoBackend",
    "backends",
    "DEFAULT_FPS",
    "renderers",
    "Frame",
    "RGBAArray",
    "animation_duration",
    "clear_cache",
    "find_ffmpeg",
    "frame_times",
    "frames",
    "load_scenes",
]


_LAZY: Final = {
    "DEFAULT_FPS": "_animation", "animation_duration": "_animation", "frames": "_animation", "renderers": "_animation",
    "VideoBackend": "_backends", "backends": "_backends", "clear_cache": "_cache", "Video": "_element",
    "find_ffmpeg": "_ffmpeg", "Footage": "_footage", "Frame": "_frames", "RGBAArray": "_frames",
    "frame_times": "_frames", "load_scenes": "_loader", "Scene": "_scene",
}
"""The module of each name, imported on first use so pages that never touch video do not load it."""


def __getattr__(name: str) -> Any:
    if name not in _LAZY:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}", name=name)
    value = getattr(importlib.import_module(f".{_LAZY[name]}", __name__), name)
    globals()[name] = value
    return value


from ..._internal._namespace import public_dir as _public_dir  # noqa: E402

__dir__ = _public_dir(globals())
