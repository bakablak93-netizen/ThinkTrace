"""Topic "difference of squares": factor a² - b² = (a - b)(a + b) step by step.

Deterministic, no bug catalog (by design every wrong step is UNKNOWN and may go to the LLM
for a likely cause). A step is an EXPRESSION, not an equation:
  * correct  = identical to the previous line (SymPy: expand(prev - step) == 0);
  * solved   = written as a product with at least two factors linear in x (plus optional
               numeric factors) and identical to the problem, e.g. (3x - 4)(3x + 4),
               2(x - 3)(x + 3).
The answer guard (leaks_factor) blocks any hint that names a factor of the answer.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

import sympy

from ..expr import X, Neg, Node, Num, Prod, Sum, to_sympy, to_text
from ..parser import ParseError, parse_expression

Level = Literal["A", "B", "C"]
PREFIX = "ds"   # i18n key prefix


@dataclass(frozen=True)
class DSProblem:
    id: str
    text: str          # the expression to factor
    answer: str        # fully factored form
    level: Level
    twin_id: str
    role: Literal["main", "twin"] = "main"


# (id, level, text, answer, twin text, twin answer). Verified by SymPy in tests.
_DATA = [
    ("DS-A1", "A", "x² - 9", "(x - 3)(x + 3)", "x² - 16", "(x - 4)(x + 4)"),
    ("DS-A2", "A", "x² - 25", "(x - 5)(x + 5)", "x² - 49", "(x - 7)(x + 7)"),
    ("DS-B1", "B", "4x² - 9", "(2x - 3)(2x + 3)", "9x² - 4", "(3x - 2)(3x + 2)"),
    ("DS-B2", "B", "25x² - 16", "(5x - 4)(5x + 4)", "16x² - 25", "(4x - 5)(4x + 5)"),
    ("DS-C1", "C", "2x² - 18", "2(x - 3)(x + 3)", "3x² - 12", "3(x - 2)(x + 2)"),
    ("DS-C2", "C", "49 - x²", "(7 - x)(7 + x)", "36 - x²", "(6 - x)(6 + x)"),
]


def _build() -> dict[str, DSProblem]:
    out = {}
    for pid, level, text, ans, ttext, tans in _DATA:
        tid = pid + "T"
        out[pid] = DSProblem(pid, text, ans, level, tid)        # type: ignore[arg-type]
        out[tid] = DSProblem(tid, ttext, tans, level, pid, "twin")  # type: ignore[arg-type]
    return out


DS_BANK: dict[str, DSProblem] = _build()
DEFAULT_ID = "DS-A1"


def main_problems(level: Level | None = None) -> list[DSProblem]:
    return [p for p in DS_BANK.values() if p.role == "main" and (level is None or p.level == level)]


def next_problem(level: Level | None, after_id: str | None = None) -> DSProblem:
    items = main_problems(level)
    ids = [p.id for p in items]
    return items[(ids.index(after_id) + 1) % len(items)] if after_id in ids else items[0]


# ---------------- checking ----------------

def parse(text: str) -> Node:
    return parse_expression(text)


def identical(a: Node, b: Node) -> bool:
    return sympy.expand(to_sympy(a) - to_sympy(b)) == 0


def _linear_factor(n: Node) -> bool:
    e = sympy.expand(to_sympy(n))
    return e.is_polynomial(X) and sympy.degree(e, X) == 1


def is_factored(step: Node, original: Node) -> bool:
    """Product with >= 2 factors linear in x, other factors numbers, identical to the problem."""
    node = step.arg if isinstance(step, Neg) else step
    if not isinstance(node, Prod) or not identical(step, original):
        return False
    linear = [f for f in node.factors if isinstance(f, Sum) and _linear_factor(f)]
    others = [f for f in node.factors if f not in linear]
    return len(linear) >= 2 and all(not to_sympy(f).has(X) for f in others)


def answer_factors(original: Node) -> list[sympy.Expr]:
    """Linear factors of the answer (SymPy factorization over the rationals)."""
    _, factors = sympy.factor_list(sympy.expand(to_sympy(original)))
    return [f for f, mult in factors if sympy.degree(f, X) == 1 for _ in range(mult)]


def next_move(prev: Node, original: Node) -> tuple[str, str]:
    """(kind, text of a correct next line): common factor -> squares -> factored."""
    e = sympy.expand(to_sympy(prev))
    content, prim = sympy.Poly(e, X).primitive()
    a, c = prim.coeff_monomial(X**2), prim.coeff_monomial(1)
    if content != 1 and not _content_written(prev, content):
        inner = to_text(_poly_node(prim.as_expr()))
        return "common", f"{content}({inner})"
    p, q = sympy.sqrt(abs(a)), sympy.sqrt(abs(c))
    lead = f"{content}" if content != 1 else ""
    if a > 0 > c:      # p²x² - q²
        px = "x" if p == 1 else f"{p}x"
        return "factor", f"{lead}({px} - {q})({px} + {q})"
    px = "x" if p == 1 else f"{p}x"      # q² - p²x²
    return "factor", f"{lead}({q} - {px})({q} + {px})"


def _content_written(node: Node, content) -> bool:
    return isinstance(node, Prod) and any(isinstance(f, Num) and f.value == content for f in node.factors)


def _poly_node(expr) -> Node:
    return parse_expression(str(expr).replace("**", "^").replace("*", ""))


# ---------------- guard: never name a factor of the answer (levels 1-3) ----------------

_PAREN = re.compile(r"\(([^()]*)\)")


def leaks_factor(text: str, original: Node, context: list[str]) -> bool:
    """True if `text` contains (in brackets) a linear factor of the answer (up to sign and
    order of terms) that does not already appear in the problem or the student's lines."""
    targets = answer_factors(original)

    def factors_in(s: str) -> list[sympy.Expr]:
        out = []
        for inner in _PAREN.findall(s.replace("−", "-")):
            try:
                out.append(sympy.expand(to_sympy(parse_expression(inner))))
            except (ParseError, Exception):
                continue
        return out

    seen = [f for c in context for f in factors_in(c)]

    def same(f, g) -> bool:
        return sympy.expand(f - g) == 0 or sympy.expand(f + g) == 0

    for f in factors_in(text):
        for t in targets:
            if same(f, t) and not any(same(s, t) for s in seen):
                return True
    return False


# common interface of expression topics (see tutor._EXPR)
BANK = DS_BANK
is_solved = is_factored
leaks = leaks_factor
