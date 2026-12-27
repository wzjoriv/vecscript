"""
Notebook entries: ``main.ipynb`` written from a ``# %%`` script, and read as a module for ``vecscript build``.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from ...errors import ProjectError
from ._config import ProjectConfig
from ._constants import (
    CELL_MAGIC,
    CELL_MARKER,
    KERNEL,
    MAGIC_PREFIXES,
    MAIN_GUARD,
    MARKDOWN_TAG,
    NBFORMAT,
    NBFORMAT_MINOR,
    PREVIEW_CELLS,
)

__all__ = ["kernel_object", "notebook_module", "notebook_of"]


def _cells(text: str) -> list[tuple[str, str]]:
    """``(kind, source)`` cells: the module docstring and ``# %% [markdown]`` blocks as markdown, ``# %%`` blocks as code."""
    tree = ast.parse(text)
    first = tree.body[0] if tree.body else None
    cells: list[tuple[str, str]] = []
    if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
        cells.append(("markdown", (ast.get_docstring(tree) or "").strip()))
        text = "".join(text.splitlines(keepends=True)[first.end_lineno:])
    kind, block = "code", []
    for line in [*text.splitlines(keepends=True), CELL_MARKER]:
        if line.startswith(CELL_MARKER):
            if kind == "markdown":
                body = "\n".join(row.rstrip("\n").removeprefix("#").removeprefix(" ") for row in block).strip("\n")
            else:
                body = "".join(block).strip("\n")
            if body.strip() and MAIN_GUARD not in body:
                cells.append((kind, body))
            kind, block = ("markdown" if line[len(CELL_MARKER):].strip().startswith(MARKDOWN_TAG) else "code"), []
        else:
            block.append(line)
    return cells


def notebook_of(script: str) -> dict[str, Any]:
    """An nbformat 4 notebook from a ``# %%`` script, ending with cells that preview and build the project."""
    cells = []
    for index, (kind, source) in enumerate([*_cells(script), *PREVIEW_CELLS]):
        cell: dict[str, Any] = {"cell_type": kind, "id": f"cell-{index}", "metadata": {}, "source": source}
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)
    return {"cells": cells,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": KERNEL},
                         "language_info": {"name": "python"}},
            "nbformat": NBFORMAT, "nbformat_minor": NBFORMAT_MINOR}


def kernel_object(name: str) -> object | None:
    """The notebook's own *name* when called from inside a Jupyter kernel that defines it, else None."""
    main = sys.modules.get("__main__")
    if "ipykernel" not in sys.modules or main is None:
        return None
    return getattr(main, name, None)


def notebook_module(config: ProjectConfig, notebook: Path) -> ModuleType:
    """Run *notebook*'s code cells as a module named after the file, skipping the cells that only show things.

    A cell whose every statement is an expression (``doc``, ``vs.explore(build)``, ``project.preview()``)
    is left out, and so are IPython magics (``%`` and ``!`` lines, ``%%`` cells), so a build runs the
    definitions the entry needs and nothing it only displays.
    """
    if not notebook.is_file():
        raise ProjectError(f"{config.source}: project.entry {config.entry!r}: no notebook {notebook.name} in "
                           f"{config.root}")
    try:
        cells = json.loads(notebook.read_text(encoding="utf-8"))["cells"]
    except (ValueError, KeyError, TypeError) as error:
        raise ProjectError(f"{notebook}: not a notebook ({error})") from None
    module = ModuleType(notebook.stem)
    module.__file__ = str(notebook)
    sys.modules[notebook.stem] = module
    for number, cell in enumerate(cells, 1):
        if cell.get("cell_type") != "code":
            continue
        source = _plain_python(cell.get("source", ""))
        tree = ast.parse(source, f"{notebook.name} cell {number}")
        if tree.body and not all(isinstance(statement, ast.Expr) for statement in tree.body):
            exec(compile(tree, f"{notebook.name} cell {number}", "exec"), module.__dict__)
    return module


def _plain_python(source: str | list[str]) -> str:
    """A cell's source without IPython magics; a ``%%`` cell magic leaves nothing."""
    text = "".join(source) if isinstance(source, list) else source
    if text.lstrip().startswith(CELL_MAGIC):
        return ""
    return "".join(line for line in text.splitlines(keepends=True) if not line.lstrip().startswith(MAGIC_PREFIXES))
