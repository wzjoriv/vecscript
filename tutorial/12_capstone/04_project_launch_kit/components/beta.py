"""The numbers of the beta, read from ``assets/data/beta.json``."""

import json
from typing import NamedTuple

import vecscript as vs


class Beta(NamedTuple):
    """Eight weeks of the beta: testers each week, the share still using the app, and streaks by habit."""

    weeks: list[str]
    testers: list[int]
    kept: list[int]
    habits: dict[str, int]
    rating: float
    quote: str


def beta() -> Beta:
    """The beta numbers, as the data file holds them."""
    with vs.Project.current().asset("data/beta.json").open(encoding="utf-8") as file:
        data = json.load(file)
    return Beta(data["weeks"], data["testers"], data["kept"], data["habits"], data["rating"], data["quote"])
