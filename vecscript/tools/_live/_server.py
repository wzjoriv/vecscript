"""
The HTTP server under both live pages, and the feed that tells their pages when there is something new.
"""

from __future__ import annotations

import sys
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ._constants import EVENT_KEEPALIVE_SECONDS, EVENT_RETRY_MS

__all__ = ["ExclusiveServer", "VersionFeed"]


class ExclusiveServer(ThreadingHTTPServer):
    """Refuses a port another process listens on: Windows lets a reused address bind it twice."""

    allow_reuse_address = sys.platform != "win32"
    daemon_threads = True


class VersionFeed:
    """Tell open pages of a new version at once, over a server-sent event stream (``/events``).

    Each page keeps one stream open and gets the version as soon as it changes, so no page waits for a
    poll and a page in a background tab, whose timers the browser slows down, still hears of it. A page
    whose stream drops (the server stopped, a script run again) reconnects within
    :data:`EVENT_RETRY_MS <vecscript.tools._live._constants.EVENT_RETRY_MS>`.

    Parameters
    ----------
    version : callable
        The current version.

    Examples
    --------
    >>> from vecscript.tools._live import VersionFeed
    >>> feed = VersionFeed(lambda: 1)
    >>> feed.notify()
    >>> feed.close()
    """

    def __init__(self, version: Callable[[], int]) -> None:
        self.version = version
        self.closed = False
        self._changed = threading.Condition()

    def notify(self) -> None:
        """Wake every stream: the version changed."""
        with self._changed:
            self._changed.notify_all()

    def close(self) -> None:
        """End every stream."""
        with self._changed:
            self.closed = True
            self._changed.notify_all()

    def stream(self, handler: BaseHTTPRequestHandler) -> None:
        """Answer *handler*'s request with the version now and on each change, until closed or disconnected."""
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.send_header("Cache-Control", "no-store")
        handler.end_headers()
        handler.close_connection = True
        handler.wfile.write(f"retry: {EVENT_RETRY_MS}\n\n".encode())
        sent: int | None = None
        while not self.closed:
            current = self.version()
            handler.wfile.write(f"data: {current}\n\n".encode() if current != sent else b": \n\n")
            handler.wfile.flush()
            sent = current
            with self._changed:
                if self.version() == sent and not self.closed:
                    self._changed.wait(EVENT_KEEPALIVE_SECONDS)
