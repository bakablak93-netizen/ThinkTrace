"""Topic "difference of squares": bank verified by SymPy, identity checking, solved
detection, hints/guard, API flow, report/index. Linear behaviour is covered elsewhere."""
import json
import re

import pytest
import sympy
from fastapi.testclient import TestClient

from thinktrace.api import create_app
from thinktrace.expr import X, to_sympy, to_text
from thinktrace.llm import ProviderClient
from thinktrace.parser import ParseError, parse_equation, parse_expression
from thinktrace.topics import diff_squares as ds

ALL = list(ds.DS_BANK.values())


# ---------------- bank ----------------

def test_bank_size_and_levels():
    mains = ds.main_problems()
    assert len(mains) == 6 and len(ALL) == 12
    assert {p.level for p in mains} == {"A", "B", "C"}


@pytest.mark.parametrize("p", ALL, ids=lambda p: p.id)
def test_answer_is_the_sympy_factorization(p):
    problem, answer = ds.parse(p.text), ds.parse(p.answer)
    assert ds.identical(problem, answer)
    assert sympy.factor(to_sympy(problem)) == sympy.factor(to_sympy(answer))
    assert ds.is_factored(answer, problem) and not ds.is_factored(problem, problem)
    assert len(ds.answer_factors(problem)) == 2


@pytest.mark.parametrize("p", ds.main_problems(), ids=lambda p: p.id)
def test_twin_same_structure_other_numbers(p):
    t = ds.DS_BANK[p.twin_id]
    shape = lambda s: re.sub(r"\d+", "n", to_text(ds.parse(s)))
    assert t.role == "twin" and t.twin_id == p.id and t.level == p.level
    assert shape(t.text) == shape(p.text) and shape(t.answer) == shape(p.answer)
    assert sympy.expand(to_sympy(ds.parse(t.text)) - to_sympy(ds.parse(p.text))) != 0


# ---------------- parsing does not touch the linear path ----------------

@pytest.mark.parametrize("text", ["x² - 9", "x^2 - 9", "(3x)² - 4²", "(3x - 4)(3x + 4)", "2(x - 3)(x + 3)"])
def test_expressions_parse(text):
    ds.parse(text)


@pytest.mark.parametrize("text, code", [("x = 3", "expr_has_equals"), ("x³", "not_poly2"), ("2y", "bad_char_expr"),
                                        ("x^0.5", "bad_power"), ("", "empty_expr")])
def test_expression_errors(text, code):
    with pytest.raises(ParseError) as e:
        parse_expression(text)
    assert e.value.code == code


@pytest.mark.parametrize("text, code", [("x^2 = 4", "bad_char"), ("x² = 4", "bad_number"), ("x*x = 4", "not_linear")])
def test_linear_parser_still_rejects_powers_as_before(text, code):
    with pytest.raises(ParseError) as e:
        parse_equation(text)
    assert e.value.code == code


# ---------------- checking ----------------

@pytest.mark.parametrize("prev, step, ok", [
    ("9x² - 16", "(3x)² - 4²", True), ("9x² - 16", "(3x - 4)(3x + 4)", True),
    ("9x² - 16", "(3x - 4)(3x - 4)", False), ("9x² - 16", "(9x - 16)(9x + 16)", False),
    ("2x² - 18", "2(x² - 9)", True), ("2x² - 18", "(x - 3)(x + 3)", False),
    ("49 - x²", "(x - 7)(x + 7)", False), ("49 - x²", "(7 - x)(7 + x)", True),
])
def test_identity_check(prev, step, ok):
    assert ds.identical(ds.parse(prev), ds.parse(step)) is ok


@pytest.mark.parametrize("step, solved", [
    ("(3x - 4)(3x + 4)", True), ("(3x + 4)(3x - 4)", True), ("(3x)² - 4²", False), ("9x² - 16", False),
    ("-(4 - 3x)(3x + 4)", True),
])
def test_solved_detection(step, solved):
    original = ds.parse("9x² - 16")
    assert ds.is_factored(ds.parse(step), original) is solved


def test_common_factor_must_be_factored_completely():
    o = ds.parse("2x² - 18")
    assert not ds.is_factored(ds.parse("2(x² - 9)"), o)
    assert ds.is_factored(ds.parse("2(x - 3)(x + 3)"), o)
    assert ds.next_move(o, o) == ("common", "2(x² - 9)")
    assert ds.next_move(ds.parse("2(x² - 9)"), o) == ("factor", "2(x - 3)(x + 3)")


# ---------------- guard ----------------

@pytest.mark.parametrize("text, leak", [
    ("Попробуй (3x - 4)(3x + 4).", True), ("Один из множителей (3x + 4)", True), ("(4 + 3x)?", True),
    ("Квадратом чего является 9x²?", False), ("Проверь скобки (9x - 16)", False),
])
def test_guard_blocks_answer_factors(text, leak):
    assert ds.leaks_factor(text, ds.parse("9x² - 16"), ["9x² - 16"]) is leak


def test_guard_allows_factor_the_student_already_wrote():
    assert not ds.leaks_factor("Проверь (3x - 4)", ds.parse("9x² - 16"), ["(3x - 4)(3x - 4)"])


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
    sid = c.post("/api/sessions", json={"nickname": "ds_user"}).json()["session_id"]
    p = c.post(f"/api/sessions/{sid}/problems", json={"topic": "diff_squares", **body}).json()
    return sid, p


def step(c, sid, pid, text):
    return c.post(f"/api/sessions/{sid}/problems/{pid}/steps", json={"text": text, "confidence": "medium"}).json()


def test_full_flow_report_and_index(tmp_path):
    c = client(tmp_path)
    sid, p = start(c, level="B")                                   # DS-B1: 4x² - 9
    assert p["bank_id"] == "DS-B1" and p["topic"] == "diff_squares" and p["text"] == "4x² - 9"
    r = step(c, sid, p["id"], "(4x - 9)(4x + 9)")                  # wrong
    assert r["status"] == "error" and r["diagnosis"]["unknown"] and r["hint"]["level"] == 1
    assert step(c, sid, p["id"], "(2x)² - 3²")["status"] == "correct"
    r = step(c, sid, p["id"], "(2x - 3)(2x + 3)")
    assert r["status"] == "solved" and r["problem"]["solved"] and r["explain"] is False
    t = c.post(f"/api/sessions/{sid}/transfer").json()             # final = twin
    assert t["bank_id"] == "DS-B1T" and t["text"] == "9x² - 4" and not t["hints_enabled"]
    rep = c.get(f"/api/sessions/{sid}/report").json()
    assert rep["problems"][0]["errors_by_bug"]                     # counted as an error (not in catalog)
    assert rep["independence"]["steps_total"] == 3 and rep["independence"]["steps_correct"] == 2


def test_default_problem_and_next(tmp_path):
    c = client(tmp_path)
    sid, p = start(c)
    assert p["bank_id"] == "DS-A1"
    nxt = c.post(f"/api/sessions/{sid}/problems", json={"topic": "diff_squares", "level": "A", "after": "DS-A1"}).json()
    assert nxt["bank_id"] == "DS-A2"
    assert c.post(f"/api/sessions/{sid}/problems", json={"topic": "diff_squares", "after": "A1"}).status_code == 400


def test_hint_ladder_and_level4_shows_next_step(tmp_path):
    c = client(tmp_path)
    sid, p = start(c, level="C")                                   # DS-C1: 2x² - 18
    stuck = c.post(f"/api/sessions/{sid}/problems/{p['id']}/hint").json()
    assert stuck["kind"] == "stuck" and stuck["source"] == "template"
    for _ in range(3):
        step(c, sid, p["id"], "(x - 3)(x + 3)")                     # wrong: lost the 2
    h = c.post(f"/api/sessions/{sid}/problems/{p['id']}/hint").json()
    assert h["level"] == 4 and "2(x² - 9)" in h["text"]


@pytest.mark.parametrize("lang", ["ru", "en"])
@pytest.mark.parametrize("p", ds.main_problems(), ids=lambda p: p.id)
def test_template_hints_1_3_do_not_reveal_the_factors(tmp_path, lang, p):
    """Stuck hints 1-3 and error hints 1-3 (templates) never name a factor of the answer."""
    c = client(tmp_path)
    level_items = ds.main_problems(p.level)
    after = level_items[level_items.index(p) - 1].id if level_items.index(p) > 0 else None
    sid, prob = start(c, level=p.level, **({"after": after} if after else {}))
    assert prob["bank_id"] == p.id
    url = f"/api/sessions/{sid}/problems/{prob['id']}/hint?lang={lang}"
    texts = [c.post(url).json() for _ in range(3)]                      # stuck 1, 2, 3
    texts.append(step(c, sid, prob["id"], "(x + 100)(x - 100)")["hint"])  # error 1 (automatic)
    texts += [c.post(url).json() for _ in range(2)]                      # error 2, 3
    assert [h["level"] for h in texts] == [1, 2, 3, 1, 2, 3]
    for h in texts:
        assert not ds.leaks_factor(h["text"], ds.parse(p.text), [p.text]), (p.id, h)


def test_llm_goes_unknown_with_own_prompt_and_guard(tmp_path):
    fake = Fake('{"hint": "Возможно, ты возвёл в квадрат не те числа. Квадратом чего является 9?"}')
    c = client(tmp_path, fake)
    sid, p = start(c, level="B", after="DS-B1")                    # DS-B2: 25x² - 16
    r = step(c, sid, p["id"], "(25x - 16)(25x + 16)")
    assert r["hint"]["source"] == "llm"
    call = fake.calls[-1]
    assert call["user"]["task"] == "unknown_error" and "error" not in call["user"]
    assert "FACTORS an expression" in call["system"]
    # a model answer that names a factor is replaced by the template
    fake.raw = '{"hint": "Получится (5x - 4)(5x + 4)."}'
    h = c.post(f"/api/sessions/{sid}/problems/{p['id']}/hint").json()
    assert h["source"] == "template" and "(5x - 4)" not in h["text"]


def test_explain_and_find_error_stay_linear(tmp_path):
    c = client(tmp_path)
    sid, p = start(c)
    step(c, sid, p["id"], "(x - 9)(x + 9)")
    eid = step(c, sid, p["id"], "(x - 3)(x + 3)")["event_id"]
    r = c.post(f"/api/sessions/{sid}/problems/{p['id']}/explain", json={"step_event_id": eid, "text": "ошибся"})
    assert r.status_code == 403


def test_parse_preview_by_topic(tmp_path):
    c = client(tmp_path)
    assert c.post("/api/parse?topic=diff_squares", json={"text": "9x^2 - 16"}).json()["latex"] == "9x^{2} - 16"
    assert c.post("/api/parse", json={"text": "9x^2 - 16"}).json()["code"] == "bad_char"   # linear default unchanged


def test_linear_default_is_unchanged(tmp_path):
    c = client(tmp_path)
    sid = c.post("/api/sessions", json={"nickname": "lin"}).json()["session_id"]
    p = c.post(f"/api/sessions/{sid}/problems", json={"demo": True}).json()
    assert p["text"] == "2(x + 3) = 14" and p["topic"] == "linear"
    r = step(c, sid, p["id"], "2x+3=14")
    assert r["diagnosis"]["candidates"][0]["bug_id"] == "DIST_FIRST_ONLY"


def test_pilot_sessions_stay_linear(tmp_path, monkeypatch):
    """The pilot (pre/practice/post) is about linear equations only."""
    from thinktrace.pilot import PRE_IDS
    c = client(tmp_path)
    sid = c.post("/api/sessions", json={"pilot": "class7b", "consent": True}).json()["session_id"]
    for _ in PRE_IDS:
        prob = c.post(f"/api/sessions/{sid}/pilot/next", json={}).json()["problem"]
        c.post(f"/api/sessions/{sid}/problems/{prob['id']}/finish")
    assert c.post(f"/api/sessions/{sid}/pilot/next", json={}).json()["phase"] == "practice"
    r = c.post(f"/api/sessions/{sid}/problems", json={"topic": "diff_squares"})
    assert r.status_code == 409 and r.json() == {"error": "pilot_linear_only"}
    assert c.post(f"/api/sessions/{sid}/problems", json={"demo": True}).status_code == 200
