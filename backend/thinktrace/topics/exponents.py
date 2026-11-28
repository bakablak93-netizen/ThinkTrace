"""Topic "exponents": simplify an expression with powers of x step by step.

Rules covered: a^m·a^n = a^(m+n), (a^m)^n = a^(mn), a^m / a^n = a^(m-n), a^0 = 1,
a^(-n) = 1/a^n. One variable (x), integer exponents. Same scheme as diff_squares:
no bug catalog (every wrong step is UNKNOWN), deterministic checking:
  * correct  = identical to the previous line (SymPy: cancel(prev - step) == 0; as usual in
               school algebra x != 0 is assumed, so x^0 = 1 and x^5/x^5 = 1);
  * solved   = identical to the problem AND written in simplest form: a number, or c·x^k
               (k != 0, 1 written as x), or c/x^k with k > 0, e.g. x^7, 6x^7, 1/x^2, x^-2.
The answer guard (leaks_power) blocks any hint of levels 1-3 that names the simplified
power (x^k, the exponent k, the exponent sum like x^(3+4) or the new coefficient).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

import sympy

from ..expr import X, Div, Neg, Node, Num, Pow, Prod, Var, to_sympy, to_text
from ..parser import ParseError, parse_power_expression

Level = Literal["A", "B", "C"]
PREFIX = "ex"   # i18n key prefix


@dataclass(frozen=True)
class EXProblem:
    id: str
    text: str          # the expression to simplify
    answer: str        # simplest form
    level: Level
    twin_id: str
    role: Literal["main", "twin"] = "main"


# (id, level, text, answer, twin text, twin answer). Verified by SymPy in tests.
# A: one rule; B: two rules or coefficients; C: zero/negative exponents, result may be 1/x^k.
_DATA = [
    ("EX-A1", "A", "x^3 * x^4", "x^7", "x^5 * x^3", "x^8"),
    ("EX-A2", "A", "(x^2)^3", "x^6", "(x^4)^2", "x^8"),
    ("EX-A3", "A", "x^7 / x^3", "x^4", "x^9 / x^4", "x^5"),
    ("EX-A4", "A", "x^2 * x^3 * x", "x^6", "x^4 * x^2 * x", "x^7"),
    ("EX-B1", "B", "(x^2)^3 * x", "x^7", "(x^4)^2 * x", "x^9"),
    ("EX-B2", "B", "x^8 / (x^2)^3", "x^2", "x^9 / (x^3)^2", "x^3"),
    ("EX-B3", "B", "x^5 * x^0 / x^2", "x^3", "x^7 * x^0 / x^3", "x^4"),
    ("EX-B4", "B", "2x^3 * 3x^4", "6x^7", "4x^2 * 2x^5", "8x^7"),
    ("EX-C1", "C", "x^-2 * x^5", "x^3", "x^-3 * x^7", "x^4"),
    ("EX-C2", "C", "x^3 / x^5", "1/x^2", "x^2 / x^6", "1/x^4"),
    ("EX-C3", "C", "(x^-2)^3 * x^8", "x^2", "(x^-1)^4 * x^7", "x^3"),
    ("EX-C4", "C", "(x^3)^2 / (x^2 * x^5)", "1/x", "(x^2)^3 / (x^4 * x^4)", "1/x^2"),
]


def _build() -> dict[str, EXProblem]:
    out = {}
    for pid, level, text, ans, ttext, tans in _DATA:
        tid = pid + "T"
        out[pid] = EXProblem(pid, text, ans, level, tid)          # type: ignore[arg-type]
        out[tid] = EXProblem(tid, ttext, tans, level, pid, "twin")  # type: ignore[arg-type]
    return out


BANK: dict[str, EXProblem] = _build()
DEFAULT_ID = "EX-A1"


def main_problems(level: Level | None = None) -> list[EXProblem]:
    return [p for p in BANK.values() if p.role == "main" and (level is None or p.level == level)]


def next_problem(level: Level | None, after_id: str | None = None) -> EXProblem:
    items = main_problems(level)
    ids = [p.id for p in items]
    return items[(ids.index(after_id) + 1) % len(items)] if after_id in ids else items[0]


# ---------------- checking ----------------

def parse(text: str) -> Node:
    return parse_power_expression(text)


def identical(a: Node, b: Node) -> bool:
    return sympy.cancel(to_sympy(a) - to_sympy(b)) == 0


def _xpow(n: Node, positive: bool = False) -> bool:
    """x or x^k with k not 0/1 (positive: k > 1)."""
    if isinstance(n, Var):
        return True
    return (isinstance(n, Pow) and isinstance(n.base, Var) and n.exp not in (0, 1)
            and (n.exp > 0 or not positive))


def _mono(n: Node, positive: bool = False) -> bool:
    """x^k or c·x^k with one numeric coefficient written first."""
    if _xpow(n, positive):
        return True
    return (isinstance(n, Prod) and len(n.factors) == 2 and isinstance(n.factors[0], Num)
            and _xpow(n.factors[1], positive))


def is_simplest(step: Node) -> bool:
    node = step.arg if isinstance(step, Neg) else step
    if isinstance(node, Num) or _mono(node):
        return True
    if isinstance(node, Div):
        return ((isinstance(node.num, Num) and _mono(node.den, positive=True))
                or (_mono(node.num) and isinstance(node.den, Num) and node.den.value != 1))
    return False


def is_solved(step: Node, original: Node) -> bool:
    return is_simplest(step) and identical(step, original)


def answer_parts(original: Node) -> tuple[sympy.Rational, int]:
    """(c, k) with original == c·x^k."""
    c, k = sympy.cancel(to_sympy(original)).as_coeff_exponent(X)
    return sympy.Rational(c), int(k)


def answer_text(original: Node) -> str:
    c, k = answer_parts(original)
    sign, c = ("-" if c < 0 else ""), abs(c)
    coef = "" if c == 1 and k != 0 else str(c)
    if k == 0:
        body = str(c)
    elif k > 0:
        body = coef + ("x" if k == 1 else f"x^{k}")
    else:
        body = f"{c}/" + ("x" if k == -1 else f"x^{-k}")
    return to_text(parse(sign + body))


def _walk(n: Node):
    yield n
    for attr in ("arg", "base", "num", "den"):
        if hasattr(n, attr):
            yield from _walk(getattr(n, attr))
    if hasattr(n, "factors"):
        for f in n.factors:
            yield from _walk(f)
    if hasattr(n, "items"):
        for _, f in n.items:
            yield from _walk(f)


def _has_x(n: Node) -> bool:
    return to_sympy(n).has(X)


def next_move(prev: Node, original: Node) -> tuple[str, str]:
    """(kind of the rule to apply next, simplest form). Kinds: zero, power, product,
    quotient, negative. The simplest form is shown only on hint level 4."""
    nodes = list(_walk(prev))
    if any(isinstance(n, Pow) and n.exp == 0 for n in nodes):
        kind = "zero"
    elif any(isinstance(n, Pow) and isinstance(n.base, Pow) for n in nodes):
        kind = "power"
    elif any(isinstance(n, Prod) and sum(_has_x(f) for f in n.factors) >= 2 for n in nodes):
        kind = "product"
    elif any(isinstance(n, Div) and _has_x(n.num) and _has_x(n.den) for n in nodes):
        kind = "quotient"
    elif any(isinstance(n, Pow) and n.exp < 0 for n in nodes):
        kind = "negative"
    else:
        kind = "product"
    return kind, answer_text(original)


# ---------------- guard: never name the simplified power (levels 1-3) ----------------

_SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
_SUP_RUN = re.compile(r"([⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+)")
_XPOW = re.compile(r"(/?)\s*x\s*\^\s*\(?\s*(-?\d+)\s*\)?")
_EXP_EXPR = re.compile(r"\^\s*\(([^()]*)\)")
_NUM = re.compile(r"\d+")


def _norm(s: str) -> str:
    s = _SUP_RUN.sub(lambda m: "^" + m.group(1).translate(_SUP), s)
    return s.replace("−", "-").replace("–", "-").replace("·", "*").replace("×", "*")


def _powers(s: str) -> set[int]:
    return {(-int(e) if sl else int(e)) for sl, e in _XPOW.findall(_norm(s))}


_SUBST = re.compile(r"x\s*=\s*-?\d+")   # "put x = 2 into both lines" is a check, not the answer


def _numbers(s: str) -> set[int]:
    return {int(n) for n in _NUM.findall(_SUBST.sub(" ", _norm(s)))}


def leaks_power(text: str, original: Node, context: list[str]) -> bool:
    """True if `text` reveals the simplified form: x^k (also 1/x^|k| for k < 0, superscripts),
    an exponent expression equal to k such as x^(3+4), or the number |k| / the coefficient
    when they do not occur in the problem or the student's lines (`context`)."""
    c, k = answer_parts(original)
    t = _norm(text)
    seen_pow = set().union(*(_powers(x) for x in context)) if context else set()
    seen_num = set().union(*(_numbers(x) for x in context)) if context else set()
    if k not in (0, 1) and k in _powers(t) and k not in seen_pow:
        return True
    for inner in _EXP_EXPR.findall(t):
        if not re.search(r"[+*-]", inner.strip().lstrip("-")):
            continue   # a plain exponent like ^(-2) is handled above
        try:
            v = sympy.cancel(to_sympy(parse_power_expression(inner)))
        except (ParseError, Exception):
            continue
        if v.is_number and v == k:
            return True
    if k == -1 and re.search(r"1\s*/\s*x(?!\s*\^)", t) and not any(
            re.search(r"1\s*/\s*x(?!\s*\^)", _norm(x)) for x in context):
        return True
    secrets = {abs(k)} if abs(k) >= 2 else set()
    if c.q == 1 and abs(c) >= 2:
        secrets.add(abs(int(c)))
    return any(n in _numbers(t) and n not in seen_num for n in secrets)


leaks = leaks_power
