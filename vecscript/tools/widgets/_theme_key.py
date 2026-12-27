"""
A control that varies one key of the theme in effect while the drawing function runs.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager, nullcontext
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from ...errors import ThemeError
from ._control import Control

if TYPE_CHECKING:
    from ...model.theme import Theme

__all__ = ["ThemeKey", "theme_applied", "theme_held"]


@dataclass(frozen=True)
class ThemeKey(Control):
    """A control that sets one theme key instead of passing an argument.

    While the drawing function runs, the theme in effect is the current one with *key* set to the control's
    value, so everything styled by the theme follows: roles, palette entries derived from the key, components.
    The function needs no parameter for it; the name given in :func:`controls` only names the panel field.

    Parameters
    ----------
    key : str
        A dotted theme key: ``"palette.primary"``, ``"dimensions.radius"``, ``"fonts.sizes.text"``,
        ``"roles.box.fill"``, ``"motion.duration"``, or a key of your own (see :attr:`Theme.data
        <vecscript.Theme.data>`) such as ``"brand.hue"``.
    control : Control
        The input that picks the value: a :class:`Slider`, :class:`ColorPicker`, :class:`Dropdown`, ...
    label : str, optional
        Shown beside the input. Defaults to None: the inner control's label, else the field name.

    Raises
    ------
    ThemeError
        When read for its starting value, if the theme in effect has no such key.

    See Also
    --------
    ThemePicker : Pick a whole theme of the project.

    Examples
    --------
    >>> import vecscript as vs
    >>> @vs.widgets.controls(fill=vs.widgets.ThemeKey("roles.box.fill", vs.widgets.ColorPicker()))
    ... def card(doc):
    ...     doc.rect(0, 0, 80, 50).as_role("box")
    >>> view = vs.explore(card, backend=vs.widgets.Recorder())
    >>> view.values
    {'fill': '#f4f6f8'}
    >>> "#ff6347" in view.update(fill="#ff6347").document.to_string()
    True
    >>> view.code()
    "card()  # theme: roles.box.fill='#ff6347'"

    Notes
    -----
    The starting value is the key's value in the theme in effect when the panel opens (a project page's
    theme in ``vecscript preview``), so it lives in the theme alone; give the inner control a ``value`` to
    start elsewhere. Static output (``vecscript build``, docs) draws at the starting value. A function that
    sets ``doc.theme`` itself replaces the varied theme.
    """

    key: str
    control: Control

    def __post_init__(self) -> None:
        if not self.key or "." not in self.key:
            raise ValueError(f"ThemeKey needs a dotted theme key such as 'palette.primary', got {self.key!r}")
        if not isinstance(self.control, Control) or isinstance(self.control, ThemeKey):
            raise TypeError(f"ThemeKey needs a control such as vs.widgets.Slider(...), got {self.control!r}")
        if self.label is None and self.control.label is not None:
            object.__setattr__(self, "label", self.control.label)

    @property
    def initial(self) -> Any:
        if getattr(self.control, "value", None) is not None:
            return self.control.initial
        from ...model.theme import Theme

        return self.check(_read(Theme.current(), self.key))

    def check(self, value: Any) -> Any:
        return self.control.check(value)

    def from_form(self, raw: Any) -> Any:
        return self.control.from_form(raw)

    def argument(self, value: Any) -> _Setting:
        return _Setting(self.key, self.control.argument(value))

    def code(self, value: Any) -> str:
        return self.control.code(value)

    def text(self, value: Any) -> str:
        return self.control.text(value)

    def starting_at(self, value: Any) -> ThemeKey:
        return dataclasses.replace(self, control=self.control.starting_at(value))


def theme_held(controls: Mapping[str, Control]) -> AbstractContextManager[Any]:
    """The theme in effect now, to enter around later redraws when *controls* hold a :class:`ThemeKey`.

    A live view or a sweep made inside ``with theme:`` keeps drawing in that theme after the block ends, so the
    keys its ThemeKey controls vary exist when a slider moves or a frame is drawn.
    """
    if not any(isinstance(control, ThemeKey) for control in controls.values()):
        return nullcontext()
    from ...model.theme import Theme

    return Theme.current()


@contextmanager
def theme_applied(arguments: Mapping[str, Any]) -> Iterator[dict[str, Any]]:
    """Hold the current theme varied by the :class:`ThemeKey` values among *arguments*; yield the others."""
    plain = {name: value for name, value in arguments.items() if not isinstance(value, _Setting)}
    settings = [value for value in arguments.values() if isinstance(value, _Setting)]
    if not settings:
        yield plain
        return
    from ...model.theme import Theme

    theme = Theme.current()
    for setting in settings:
        theme = _varied(theme, setting.key, setting.value)
    with theme:
        yield plain


@dataclass(frozen=True)
class _Setting:
    key: str
    value: Any


def _read(theme: Theme, key: str) -> Any:
    rows = theme.keys(key)
    for row in rows:
        if row.key == key:
            return row.value
    known = [row.key for row in theme.keys()]
    from ..._internal._messages import suggest

    raise ThemeError(f"theme {theme.name!r} has no key {key!r}{suggest(key, known)}")


def _varied(theme: Theme, key: str, value: Any) -> Theme:
    section, _, rest = key.partition(".")
    if section == "palette":
        return theme.replace(palette={rest: value})
    if section == "dimensions":
        return theme.replace(dimensions={rest: value})
    if section == "motion":
        return theme.replace(motion={rest: value})
    if section == "fonts":
        table, _, name = rest.partition(".")
        return theme.replace(fonts={table: {name: value}} if name else {table: value})
    if section == "roles":
        role, _, prop = rest.rpartition(".")
        return theme.replace(roles={role: {prop: value}})
    return theme.replace(data={key: value})
