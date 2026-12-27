"""
Constants of the live page shared by ``vecscript preview`` and ``show()``: control sizing, the version feed and dropped connections.
"""

from __future__ import annotations

from typing import Final

__all__ = [
    "DISCONNECTS",
    "EVENT_KEEPALIVE_SECONDS",
    "EVENT_RETRY_MS",
    "FORM_SECTIONS",
    "OPTION_CHARACTER",
    "OPTION_PADDING",
    "VERSION_POLL_MS",
]

OPTION_CHARACTER: Final = 1.15
OPTION_PADDING: Final = 18
FORM_SECTIONS: Final = ("Parameters", "Theme")
"""Headings of a form's two sections, when its controls mix parameters and theme keys."""
VERSION_POLL_MS: Final = 700
"""How often the page asks for the version when the browser cannot keep an event stream open."""
EVENT_RETRY_MS: Final = 100
"""How soon the page reconnects its event stream after the server went away, such as a script run again."""
EVENT_KEEPALIVE_SECONDS: Final = 15.0
"""Longest quiet spell on the event stream before a keep-alive line, which also notices a closed tab."""
DISCONNECTS: Final = (BrokenPipeError, ConnectionAbortedError, ConnectionResetError)
