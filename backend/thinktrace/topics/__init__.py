"""Learning topics. "linear" is the original core (equations, bug catalog, pilot) and is not
routed through here; other topics plug in their own parse / check / solved / hints."""
from __future__ import annotations

LINEAR = "linear"
DIFF_SQUARES = "diff_squares"
TOPICS = (LINEAR, DIFF_SQUARES)


def topic_of_form(form: str) -> str:
    """Topic of a stored problem from its form ("bank:DS-A1" -> diff_squares)."""
    return DIFF_SQUARES if form.startswith("bank:DS-") else LINEAR
