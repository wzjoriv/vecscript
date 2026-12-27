"""Make this checkout's ``vecscript`` the one that is imported.

An editable install points at one checkout; in a git worktree the developer commands, the processes they start
and the notebook kernels must import the worktree's own package instead. Importing this module puts the
repository root first on ``sys.path`` and ``PYTHONPATH``, so it has to be imported before ``vecscript``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

__all__ = ["use_checkout"]

ROOT = Path(__file__).resolve().parents[2]


def use_checkout() -> None:
    """Put the repository root first on ``sys.path`` (this process) and ``PYTHONPATH`` (processes it starts)."""
    root = str(ROOT)
    sys.path[:] = [root, *(path for path in sys.path if path != root)]
    others = [path for path in os.environ.get("PYTHONPATH", "").split(os.pathsep) if path and path != root]
    os.environ["PYTHONPATH"] = os.pathsep.join([root, *others])


use_checkout()
