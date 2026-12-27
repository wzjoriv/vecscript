"""
Reading TOML into plain values: the standard library's ``tomllib`` where it has one (Python 3.11 on), else tomlkit.
"""

from __future__ import annotations

from typing import Any

__all__ = ["loads"]


def loads(text: str, error: type[Exception], where: str) -> dict[str, Any]:
    """The TOML *text* as plain values; invalid TOML raises *error* with ``"<where>: <reason>"``.

    Comments and layout are not kept (tomlkit's ``parse`` keeps them for writing a file back).

    Parameters
    ----------
    text : str
        The TOML text.
    error : type of Exception
        What to raise for invalid TOML.
    where : str
        What the text is, leading the message (a path, ``"invalid theme file"``).

    Returns
    -------
    dict
        The tables and values.

    Examples
    --------
    >>> from vecscript._internal._toml import loads
    >>> loads('a = 1\n[b]\nc = "d"', ValueError, "example")
    {'a': 1, 'b': {'c': 'd'}}
    >>> loads("a = ", ValueError, "example")
    Traceback (most recent call last):
    ...
    ValueError: example: Invalid value (at end of document)
    """
    try:
        import tomllib
    except ImportError:
        import tomlkit
        from tomlkit.exceptions import TOMLKitError

        try:
            return tomlkit.parse(text).unwrap()
        except TOMLKitError as reason:
            raise error(f"{where}: {reason}") from None
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as reason:
        raise error(f"{where}: {reason}") from None
