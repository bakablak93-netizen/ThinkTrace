"""Topic "exponents": bank verified by SymPy, parsing, identity checking, simplest-form
detection, hints/guard, API flow, report/index. Linear and diff_squares are covered elsewhere."""
import json
import re

import pytest
import sympy
from fastapi.testclient import TestClient

from thinktrace.api import create_app
from thinktrace.expr import X, to_sympy, to_text
from thinktrace.llm import ProviderClient
from thinktrace.parser import ParseError, parse_equation, parse_expression, parse_power_expression
from thinktrace.topics import exponents as ex, topic_of_form

ALL = list(ex.BANK.values())


# ---------------- bank ----------------

def test_bank_size_and_levels():
    mains = ex.main_problems()
    assert len(mains) == 12 and len(ALL) == 24
    assert {p.level for p in mains} == {"A", "B", "C"}
    assert all(len(ex.main_problems(lv)) == 4 for lv in "ABC")


@pytest.mark.parametrize("p", ALL, ids=lambda p: p.id)
def test_answer_is_the_sympy_simplification(p):
    problem, answer = ex.parse(p.text), ex.parse(p.answer)
    assert sympy.simplify(to_sympy(problem) - to_sympy(answer)) == 0
    assert sympy.powsimp(sympy.cancel(to_sympy(problem))) == sympy.cancel(to_sympy(answer))
    assert ex.is_solved(answer, problem) and not ex.is_solved(problem, problem)
    assert ex.answer_text(problem) == to_text(answer)
    assert to_sympy(answer).has(X)                     # never a bare number: the guard needs x^k


@pytest.mark.parametrize("p", ex.main_problems(), ids=lambda p: p.id)
def test_twin_same_structure_other_numbers(p):
    t = ex.BANK[p.twin_id]
    shape = lambda s: re.sub(r"\d+", "n", s.replace(" ", ""))
    assert t.role == "twin" and t.twin_id == p.id and t.level == p.level
    assert shape(t.text) == shape(p.text)
    assert sympy.cancel(to_sympy(ex.parse(t.text)) - to_sympy(ex.parse(p.text))) != 0


def test_topic_of_form():
    assert topic_of_form("bank:EX-A1") == "exponents" and topic_of_form("bank:DS-A1") == "diff_squares"
    assert topic_of_form("bank:A1") == "linear"


# ---------------- parsing does not touch the other topics ----------------

@pytest.mark.parametrize("text", ["x^3 * x^4", "x³·x^4", "(x^2)^3", "x^7 / x^3", "x^0",
                                  "x^-2", "x^(-2)", "1/x^2", "2x^3 * 3x^4", "(x^3)^2 / (x^2 * x^5)"])
def test_power_expressions_parse_and_print_back(text):
    n = ex.parse(text)
    assert ex.parse(to_text(n)) == n                   # stored text is parsed again on every request


@pytest.mark.parametrize("text, code", [
    ("x = 3", "expr_has_equals"), ("2y", "bad_char_expr"), ("", "empty_pow"), ("x^0.5", "bad_exponent"),
    ("x^99", "bad_exponent"), ("x^(3+4)", "bad_exponent"), ("x^2^3", "chained_power"),
    ("x/(x - x)", "div_zero"), ("0^-1", "div_zero"), ("((x^20)^20)^20", "bad_exponent"),
])
def test_power_expression_errors(text, code):
    with pytest.raises(ParseError) as e:
        parse_power_expression(text)
    assert e.value.code == code


@pytest.mark.parametrize("text, code", [("x^0", "bad_power"), ("x^-2", "bad_power"), ("1/x", "not_linear")])
def test_diff_squares_parser_unchanged(text, code):
    with pytest.raises(ParseError) as e:
        parse_expression(text)
    assert e.value.code == code


@pytest.mark.parametrize("text, code", [("x^2 = 4", "bad_char"), ("x/x = 1", "not_linear")])
def test_linear_parser_unchanged(text, code):
    with pytest.raises(ParseError) as e:
        parse_equation(text)
    assert e.value.code == code


# ---------------- checking ----------------

@pytest.mark.parametrize("prev, step, ok", [
    ("x^3 * x^4", "x^(7)", True), ("x^3 * x^4", "x^12", False), ("x^3 * x^4", "2x^7", False),
    ("(x^2)^3", "x^6", True), ("(x^2)^3", "x^5", False), ("(x^2)^3", "x^8", False),
    ("x^7 / x^3", "x^4", True), ("x^7 / x^3", "x^10", False), ("x^7 / x^3", "x^2", False),
    ("x^5 * x^0 / x^2", "x^5 / x^2", True), ("x^5 * x^0 / x^2", "0", False), ("x^5 * x^0 / x^2", "x^5 * 0 / x^2", False),
    ("x^3 / x^5", "x^-2", True), ("x^3 / x^5", "1/x^2", True), ("x^3 / x^5", "x^2", False), ("x^3 / x^5", "-x^2", False),
    ("x^-2 * x^5", "x^3", True), ("x^-2 * x^5", "x^-10", False), ("x^-2 * x^5", "x^7", False),
    ("2x^3 * 3x^4", "6x^7", True), ("2x^3 * 3x^4", "5x^7", False), ("2x^3 * 3x^4", "6x^12", False),
])
def test_identity_check(prev, step, ok):
    assert ex.identical(ex.parse(prev), ex.parse(step)) is ok


@pytest.mark.parametrize("original, step, solved", [
    ("x^3 * x^4", "x^7", True), ("x^3 * x^4", "x^3 * x^4", False), ("x^3 * x^4", "x^(7)", True),
    ("x^3 * x^4", "x^7 * x^0", False), ("x^3 * x^4", "x^7 * 1", False), ("x^3 * x^4", "x^8 / x", False),
    ("x^3 / x^5", "1/x^2", True), ("x^3 / x^5", "x^-2", True), ("x^3 / x^5", "1/x^-2", False),
    ("x^3 / x^5", "x/x^3", False), ("2x^3 * 3x^4", "6x^7", True), ("2x^3 * 3x^4", "2*3x^7", False),
    ("(x^3)^2 / (x^2 * x^5)", "1/x", True), ("(x^3)^2 / (x^2 * x^5)", "x^-1", True),
    ("(x^3)^2 / (x^2 * x^5)", "x^6 / x^7", False), ("x^7 / x^3", "x^1 * x^3", False),
])
def test_solved_needs_simplest_form(original, step, solved):
    assert ex.is_solved(ex.parse(step), ex.parse(original)) is solved


@pytest.mark.parametrize("text, kind", [
    ("x^5 * x^0 / x^2", "zero"), ("(x^2)^3 * x", "power"), ("x^3 * x^4", "product"),
    ("x^7 / x^3", "quotient"), ("x^-2", "negative"),
])
def test_next_move_kind(text, kind):
    n = ex.parse(text)
    assert ex.next_move(n, n)[0] == kind


# ---------------- guard ----------------

@pytest.mark.parametrize("text, leak", [
    ("Получится x^7.", True), ("Ответ: x⁷", True), ("Запиши x^(3+4)", True), ("Показатель будет 7.", True),
    ("x в степени 7", True),
    ("Что происходит с показателями при умножении степеней?", False),
    ("Правило: a^m · a^n = a^(m+n).", False), ("Сравни показатели 3 и 4.", False),
    ("Подставь x = 2 в обе строки.", False),
])
def test_guard_blocks_the_simplified_power(text, leak):
    assert ex.leaks_power(text, ex.parse("x^3 * x^4"), ["x^3 * x^4"]) is leak


@pytest.mark.parametrize("text, leak", [
    ("Получится 1/x^2.", True), ("x^-2", True), ("x^(-2)", True), ("Показатель будет −2", True),
    ("Какой показатель больше: 3 или 5?", False), ("Подставь x = 2 в обе строки.", False),
])
def test_guard_negative_result(text, leak):
    assert ex.leaks_power(text, ex.parse("x^3 / x^5"), ["x^3 / x^5"]) is leak


def test_guard_coefficient_and_one_over_x():
    assert ex.leaks_power("Коэффициент 6.", ex.parse("2x^3 * 3x^4"), ["2x^3 * 3x^4"])
    o = ex.parse("(x^3)^2 / (x^2 * x^5)")
    assert ex.leaks_power("Получится 1/x.", o, [to_text(o)]) and ex.leaks_power("x^-1", o, [to_text(o)])


def test_guard_allows_numbers_the_student_already_wrote():
    o = ex.parse("x^3 * x^4")
    assert not ex.leaks_power("Проверь x^7 ещё раз", o, ["x^3 * x^4", "2x^7"])


# ---------------- API ----------------

class Fake(ProviderClient):
    def __init__(self, raw):
        self.raw, self.calls = raw, []

    def _complete(self, system, user, schema_name=None, schema=None):
        self.calls.append({"system": system, "user": json.loads(user)})
        return self.raw


def client(tmp_path, llm=None):
    return TestClient(create_app(str(tmp_path / "t.sqlite3"), static_dir=str(tmp_path / "none"), llm=llm))


def start(c, **body):
    sid = c.post("/api/sessions", json={"nickname": "ex_user"}).json()["session_id"]
    p = c.post(f"/api/sessions/{sid}/problems", json={"topic": "exponents", **body}).json()
    return sid, p


def step(c, sid, pid, text):
    return c.post(f"/api/sessions/{sid}/problems/{pid}/steps", json={"text": text, "confidence": "medium"}).json()


def test_full_flow_report_and_index(tmp_path):
    c = client(tmp_path)
    sid, p = start(c, level="B")                                   # EX-B1: (x^2)^3 * x
    assert p["bank_id"] == "EX-B1" and p["topic"] == "exponents" and p["level"] == "B"
    r = step(c, sid, p["id"], "x^5 * x")                           # wrong: added 2 + 3
    assert r["status"] == "error" and r["diagnosis"]["unknown"] and r["hint"]["level"] == 1
    assert "x = 2" in r["hint"]["text"]
    assert step(c, sid, p["id"], "x^6 * x")["status"] == "correct"
    r = step(c, sid, p["id"], "x^7")
    assert r["status"] == "solved" and r["problem"]["solved"] and r["explain"] is False
    t = c.post(f"/api/sessions/{sid}/transfer").json()             # final = twin
    assert t["bank_id"] == "EX-B1T" and t["text"] == "(x^4)²·x" and not t["hints_enabled"]
    rep = c.get(f"/api/sessions/{sid}/report").json()
    assert rep["problems"][0]["errors_by_bug"]
    assert rep["independence"]["steps_total"] == 3 and rep["independence"]["steps_correct"] == 2


def test_default_problem_next_and_bad_ids(tmp_path):
    c = client(tmp_path)
    sid, p = start(c)
    assert p["bank_id"] == "EX-A1" and p["text"] == "x³·x^4" and "x^{3}" in p["latex"]
    nxt = c.post(f"/api/sessions/{sid}/problems", json={"topic": "exponents", "level": "A", "after": "EX-A1"}).json()
    assert nxt["bank_id"] == "EX-A2"
    assert c.post(f"/api/sessions/{sid}/problems", json={"topic": "exponents", "after": "DS-A1"}).status_code == 400
    assert c.post(f"/api/sessions/{sid}/problems", json={"topic": "powers"}).status_code == 422


def test_parse_error_is_not_a_step(tmp_path):
    c = client(tmp_path)
    sid, p = start(c)
    r = step(c, sid, p["id"], "x^(3+4)")
    assert r["status"] == "parse_error" and "целое" in r["message"]
    assert c.get(f"/api/sessions/{sid}/report").json()["totals"]["steps"] == 0


def test_hint_ladder_and_level4_shows_simplest_form(tmp_path):
    c = client(tmp_path)
    sid, p = start(c, level="C", after="EX-C1")                    # EX-C2: x^3 / x^5
    stuck = c.post(f"/api/sessions/{sid}/problems/{p['id']}/hint").json()
    assert stuck["kind"] == "stuck" and stuck["source"] == "template" and "делятся" in stuck["text"]
    for _ in range(3):
        step(c, sid, p["id"], "x^2")                               # wrong: subtracted the wrong way
    h = c.post(f"/api/sessions/{sid}/problems/{p['id']}/hint").json()
    assert h["level"] == 4 and "1/x²" in h["text"]


@pytest.mark.parametrize("lang", ["ru", "en"])
@pytest.mark.parametrize("p", ex.main_problems(), ids=lambda p: p.id)
def test_template_hints_1_3_do_not_reveal_the_answer(tmp_path, lang, p):
    """Stuck hints 1-3 and error hints 1-3 (templates) never name the simplified form."""
    c = client(tmp_path)
    level_items = ex.main_problems(p.level)
    after = level_items[level_items.index(p) - 1].id if level_items.index(p) > 0 else None
    sid, prob = start(c, level=p.level, **({"after": after} if after else {}))
    assert prob["bank_id"] == p.id
    url = f"/api/sessions/{sid}/problems/{prob['id']}/hint?lang={lang}"
    texts = [c.post(url).json() for _ in range(3)]                      # stuck 1, 2, 3
    texts.append(step(c, sid, prob["id"], "x^19")["hint"])               # error 1 (automatic)
    texts += [c.post(url).json() for _ in range(2)]                      # error 2, 3
    assert [h["level"] for h in texts] == [1, 2, 3, 1, 2, 3]
    for h in texts:
        assert not ex.leaks_power(h["text"], ex.parse(p.text), [p.text, "x^19"]), (p.id, h)


def test_llm_goes_unknown_with_own_prompt_and_guard(tmp_path):
    fake = Fake('{"hint": "Возможно, показатели перемножены, а не сложены. Что делают с показателями при умножении?"}')
    c = client(tmp_path, fake)
    sid, p = start(c)                                              # EX-A1: x^3 * x^4
    r = step(c, sid, p["id"], "x^12")
    assert r["hint"]["source"] == "llm"
    call = fake.calls[-1]
    assert call["user"]["task"] == "unknown_error" and "error" not in call["user"]
    assert "SIMPLIFIES an expression with powers" in call["system"]
    for leak in ('{"hint": "Получится x^7."}', '{"hint": "Запиши x^(3+4)."}', '{"hint": "Показатель равен 7."}'):
        fake.raw = leak
        h = c.post(f"/api/sessions/{sid}/problems/{p['id']}/hint").json()
        assert h["source"] == "template" and "7" not in h["text"], leak


def test_explain_stays_linear(tmp_path):
    c = client(tmp_path)
    sid, p = start(c)
    step(c, sid, p["id"], "x^12")
    eid = step(c, sid, p["id"], "x^7")["event_id"]
    r = c.post(f"/api/sessions/{sid}/problems/{p['id']}/explain", json={"step_event_id": eid, "text": "ошибся"})
    assert r.status_code == 403


def test_parse_preview_by_topic(tmp_path):
    c = client(tmp_path)
    assert c.post("/api/parse?topic=exponents", json={"text": "x^-2"}).json()["latex"] == "x^{-2}"
    assert c.post("/api/parse?topic=diff_squares", json={"text": "x^-2"}).json()["code"] == "bad_power"
    assert c.post("/api/parse", json={"text": "x^2"}).json()["code"] == "bad_char"


def test_pilot_sessions_stay_linear(tmp_path):
    from thinktrace.pilot import PRE_IDS
    c = client(tmp_path)
    sid = c.post("/api/sessions", json={"pilot": "class7b", "consent": True}).json()["session_id"]
    for _ in PRE_IDS:
        prob = c.post(f"/api/sessions/{sid}/pilot/next", json={}).json()["problem"]
        c.post(f"/api/sessions/{sid}/problems/{prob['id']}/finish")
    r = c.post(f"/api/sessions/{sid}/problems", json={"topic": "exponents"})
    assert r.status_code == 409 and r.json() == {"error": "pilot_linear_only"}


def test_diff_squares_still_works_through_the_shared_path(tmp_path):
    c = client(tmp_path)
    sid = c.post("/api/sessions", json={"nickname": "ds2"}).json()["session_id"]
    p = c.post(f"/api/sessions/{sid}/problems", json={"topic": "diff_squares"}).json()
    assert p["bank_id"] == "DS-A1"
    assert step(c, sid, p["id"], "(x - 3)(x + 3)")["status"] == "solved"
