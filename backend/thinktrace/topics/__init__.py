"""Learning topics. "linear" is the original core (equations, bug catalog, pilot) and is not
routed through here; other topics plug in their own parse / check / solved / hints."""
from __future__ import annotations

LINEAR = "linear"
DIFF_SQUARES = "diff_squares"
EXPONENTS = "exponents"
TOPICS = (LINEAR, DIFF_SQUARES, EXPONENTS)


def topic_of_form(form: str) -> str:
    """Topic of a stored problem from its form ("bank:DS-A1" -> diff_squares, "bank:EX-A1" ->
    exponents)."""
    if form.startswith("bank:DS-"):
        return DIFF_SQUARES
    if form.startswith("bank:EX-"):
        return EXPONENTS
    return LINEAR
