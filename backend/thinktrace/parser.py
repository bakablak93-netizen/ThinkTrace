"""Parse a student's text step (e.g. "2x+3=14", "2(x+3) = 14") into an Equation tree.

Own recursive-descent parser instead of sympy.parse_expr:
  * parse_expr uses eval() on input -- not acceptable for text typed by strangers;
  * it loses the written structure (-(x+3) is auto-distributed, terms reordered),
    which the bug diagnosis depends on.

Supports: integers/decimals, x, + - * /, brackets, implicit multiplication (2x, 2(x+1),
x(x+1) is rejected as non-linear). Only linear equations in x are accepted.
Errors are raised as ParseError(code, **params); codes map to i18n messages.

Grammar:
  equation := expr '=' expr
  expr     := ['+'|'-'] term (('+'|'-') term)*
  term     := unary (('*'|'/') unary | <implicit> unary)*   implicit before 'x' or '('
  unary    := ('-'|'+') unary | atom
  atom     := NUMBER | 'x' | '(' expr ')'
"""
from __future__ import annotations

import re
from fractions import Fraction

import sympy

from .expr import X, Div, Equation, Neg, Node, Num, Prod, Sum, Var, make_sum, to_sympy  # noqa: F401

MAX_LEN = 80
MAX_DIGITS = 6

_NORMALIZE = {
    "−": "-", "–": "-", "—": "-",
    "×": "*", "·": "*", "∙": "*", "⋅": "*",
    "÷": "/", ":": "/",
    ",": ".", "X": "x", "х": "x", "Х": "x",  # Cyrillic kha typed by mistake
}
_ALLOWED = set("0123456789.x+-*/()=")


class ParseError(ValueError):
    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code = code
        self.params = params


def normalize(text: str) -> str:
    out = "".join(_NORMALIZE.get(ch, ch) for ch in text)
    return re.sub(r"\s+", "", out)


_POWER_CHARS = {"^": None, "²": 2, "³": 3}


def _tokenize(s: str, powers: bool = False) -> list[tuple[str, str]]:
    """powers=True only for the "difference of squares" topic: also ^n, ², ³.
    The linear-equation path never sets it, so its tokens and errors are unchanged."""
    tokens = []
    i = 0
    while i < len(s):
        ch = s[i]
        if powers and ch in _POWER_CHARS:
            tokens.append(("POW", ch))
            i += 1
            continue
        if ch.isdigit() or ch == ".":
            m = re.match(r"\d+(\.\d+)?|\.\d+", s[i:])
            if not m:
                raise ParseError("bad_number", pos=i)
            digits = m.group(0).replace(".", "")
            if len(digits) > MAX_DIGITS:
                raise ParseError("bad_number", pos=i)
            tokens.append(("NUM", m.group(0)))
            i += len(m.group(0))
            continue
        if ch not in _ALLOWED:
            raise ParseError("bad_char", char=ch)
        kind = {"x": "X", "(": "LP", ")": "RP", "=": "EQ"}.get(ch, "OP")
        tokens.append((kind, ch))
        i += 1
    return tokens


class _Parser:
    def __init__(self, tokens):
        self.t = tokens
        self.i = 0
        self.powers = any(k == "POW" for k, _ in tokens)

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else ("EOF", "")

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def expr(self) -> Node:
        items: list[tuple[int, Node]] = []
        sign = 1
        if self.peek() in (("OP", "-"), ("OP", "+")):
            sign = -1 if self.take()[1] == "-" else 1
        items.append((sign, self.term()))
        while self.peek() in (("OP", "-"), ("OP", "+")):
            sign = -1 if self.take()[1] == "-" else 1
            items.append((sign, self.term()))
        return make_sum(items)

    def term(self) -> Node:
        factors = [self.unary()]
        while True:
            kind, val = self.peek()
            if (kind, val) == ("OP", "*"):
                self.take()
                factors.append(self.unary())
            elif (kind, val) == ("OP", "/"):
                self.take()
                left = factors[0] if len(factors) == 1 else Prod(tuple(factors))
                factors = [Div(left, self.unary())]
            elif kind in ("X", "LP"):
                factors.append(self.unary())
            else:
                break
        return factors[0] if len(factors) == 1 else Prod(tuple(factors))

    def unary(self) -> Node:
        if self.peek() == ("OP", "-"):
            self.take()
            return Neg(self.unary())
        if self.peek() == ("OP", "+"):
            self.take()
            return self.unary()
        return self.power() if self.powers else self.atom()

    def power(self) -> Node:
        """atom (^ n | ² | ³)*: only reached when the input has power tokens."""
        from .expr import Pow
        node = self.atom()
        chained = False
        while self.peek()[0] == "POW":
            _, sym = self.take()
            if getattr(self, "int_powers", False):
                if chained:   # x^2^3: x^(2^3) or (x^2)^3? ask for brackets
                    raise ParseError("chained_power")
                chained = True
                node = Pow(node, self._int_exponent() if sym == "^" else _POWER_CHARS[sym])
                continue
            if sym == "^":
                kind, val = self.take()
                if kind != "NUM" or "." in val or not 1 <= int(val) <= 9:
                    raise ParseError("bad_power")
                exp = int(val)
            else:
                exp = _POWER_CHARS[sym]
            node = Pow(node, exp)
        return node

    def _int_exponent(self) -> int:
        """Topic "exponents" only: ^n, ^-n, ^(n), ^(-n) with an integer |n| <= MAX_EXPONENT."""
        paren = self.peek() == ("LP", "(")
        if paren:
            self.take()
        sign = 1
        if self.peek() == ("OP", "-"):
            self.take()
            sign = -1
        kind, val = self.take()
        if kind != "NUM" or "." in val or int(val) > MAX_EXPONENT:
            raise ParseError("bad_exponent", max=MAX_EXPONENT)
        if paren and self.take()[0] != "RP":
            raise ParseError("bad_exponent", max=MAX_EXPONENT)
        return sign * int(val)

    def atom(self) -> Node:
        kind, val = self.take()
        if kind == "NUM":
            return Num(Fraction(val))
        if kind == "X":
            return Var()
        if kind == "LP":
            inner = self.expr()
            if self.take()[0] != "RP":
                raise ParseError("unbalanced")
            return inner
        if kind == "RP":
            raise ParseError("unbalanced")
        if kind == "EOF":
            raise ParseError("incomplete")
        raise ParseError("unexpected", char=val)


def _check_divisions(node: Node, allow_x: bool = False) -> None:
    """Denominators must be non-zero constants (allow_x: topic "exponents", x may be in a
    denominator, which must still not be identically zero)."""
    from .expr import Pow
    if isinstance(node, Div):
        den = sympy.cancel(to_sympy(node.den))
        if den.has(X) and not allow_x:
            raise ParseError("not_linear")
        if den == 0:
            raise ParseError("div_zero")
        _check_divisions(node.num, allow_x)
        _check_divisions(node.den, allow_x)
    elif isinstance(node, Neg):
        _check_divisions(node.arg, allow_x)
    elif isinstance(node, Sum):
        for _, n in node.items:
            _check_divisions(n, allow_x)
    elif isinstance(node, Prod):
        for f in node.factors:
            _check_divisions(f, allow_x)
    elif isinstance(node, Pow):
        _check_divisions(node.base, allow_x)


def parse_side(text: str) -> Node:
    tokens = _tokenize(text)
    if not tokens:
        raise ParseError("empty_side")
    p = _Parser(tokens)
    node = p.expr()
    if p.peek()[0] != "EOF":
        kind, val = p.peek()
        raise ParseError("unbalanced" if kind == "RP" else "unexpected", char=val)
    return node


def parse_equation(text: str) -> Equation:
    s = normalize(text or "")
    if not s:
        raise ParseError("empty")
    if len(s) > MAX_LEN:
        raise ParseError("too_long", max=MAX_LEN)
    _tokenize(s)  # report bad characters before structural problems
    parts = s.split("=")
    if len(parts) == 1:
        raise ParseError("no_equals")
    if len(parts) > 2:
        raise ParseError("many_equals")
    if not parts[0] or not parts[1]:
        raise ParseError("empty_side")
    eq = Equation(parse_side(parts[0]), parse_side(parts[1]))
    for side in (eq.lhs, eq.rhs):
        _check_divisions(side)
        e = sympy.expand(to_sympy(side))
        if not e.is_polynomial(X) or sympy.degree(e, X) > 1:
            raise ParseError("not_linear")
    return eq


# ---------------- topic "difference of squares": expressions, not equations ----------------

MAX_EXPR_DEGREE = 2


def parse_expression(text: str) -> Node:
    """An algebraic expression in x with powers (x², x^2, (3x)²), no "=".
    Used only by the "difference of squares" topic."""
    s = normalize(text or "")
    if not s:
        raise ParseError("empty_expr")
    if len(s) > MAX_LEN:
        raise ParseError("too_long", max=MAX_LEN)
    if "=" in s:
        raise ParseError("expr_has_equals")
    allowed = _ALLOWED | set(_POWER_CHARS)
    bad = next((ch for ch in s if ch not in allowed), None)
    if bad is not None:
        raise ParseError("bad_char_expr", char=bad)
    tokens = _tokenize(s, powers=True)
    p = _Parser(tokens)
    p.powers = True
    node = p.expr()
    if p.peek()[0] != "EOF":
        kind, val = p.peek()
        raise ParseError("unbalanced" if kind == "RP" else "unexpected", char=val)
    _check_divisions(node)
    e = sympy.expand(to_sympy(node))
    if not e.is_polynomial(X) or sympy.degree(e, X) > MAX_EXPR_DEGREE:
        raise ParseError("not_poly2")
    return node


# ---------------- topic "exponents": monomial expressions with integer powers ----------------

MAX_EXPONENT = 20
MAX_POWER_CHAIN = 400   # product of |exponents| along nested powers: keeps SymPy work small


def _power_chain(node: Node) -> int:
    from .expr import Pow
    if isinstance(node, Pow):
        return max(1, abs(node.exp)) * _power_chain(node.base)
    kids: list[Node] = []
    if isinstance(node, Neg):
        kids = [node.arg]
    elif isinstance(node, Sum):
        kids = [n for _, n in node.items]
    elif isinstance(node, Prod):
        kids = list(node.factors)
    elif isinstance(node, Div):
        kids = [node.num, node.den]
    return max([_power_chain(k) for k in kids], default=1)


def parse_power_expression(text: str) -> Node:
    """An expression in x with integer powers (also 0 and negative: x^0, x^-2, x^(-2)) and
    x allowed in denominators, no "=". Used only by the topic "exponents"."""
    s = normalize(text or "")
    if not s:
        raise ParseError("empty_pow")
    if len(s) > MAX_LEN:
        raise ParseError("too_long", max=MAX_LEN)
    if "=" in s:
        raise ParseError("expr_has_equals")
    allowed = _ALLOWED | set(_POWER_CHARS)
    bad = next((ch for ch in s if ch not in allowed), None)
    if bad is not None:
        raise ParseError("bad_char_expr", char=bad)
    p = _Parser(_tokenize(s, powers=True))
    p.powers = True
    p.int_powers = True
    node = p.expr()
    if p.peek()[0] != "EOF":
        kind, val = p.peek()
        raise ParseError("unbalanced" if kind == "RP" else "unexpected", char=val)
    if _power_chain(node) > MAX_POWER_CHAIN:
        raise ParseError("bad_exponent", max=MAX_EXPONENT)
    _check_divisions(node, allow_x=True)
    if sympy.cancel(to_sympy(node)) is sympy.zoo or sympy.cancel(to_sympy(node)).has(sympy.zoo, sympy.nan):
        raise ParseError("div_zero")
    return node
