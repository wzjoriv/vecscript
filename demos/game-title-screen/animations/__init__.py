"""This project's animation presets; importing the package registers them for ``element.animate.<name>()``."""

from .scroll import scroll
from .sprite_frame import sprite_frame
from .twinkle import twinkle

__all__ = ["scroll", "sprite_frame", "twinkle"]
