"""Backend message dictionary for ru / kk / en.

ru is the reference language; a missing kk/en key falls back to ru.
kk texts are added in stage 2 and must be reviewed by a native speaker.
"""
from __future__ import annotations

LANGS = ("ru", "kk", "en")

MESSAGES: dict[str, dict[str, str]] = {
    # ---- parse errors ----
    "parse.empty": {"ru": "Введите шаг, например 2x + 6 = 14.", "en": "Enter a step, e.g. 2x + 6 = 14."},
    "parse.too_long": {"ru": "Слишком длинная запись (максимум {max} символов).", "en": "Too long (max {max} characters)."},
    "parse.bad_char": {"ru": "Недопустимый символ «{char}». Можно: цифры, x, + - * / ( ) =.", "en": "Character “{char}” is not allowed. Use digits, x, + - * / ( ) =."},
    "parse.no_equals": {"ru": "В шаге должен быть знак «=».", "en": "A step must contain “=”."},
    "parse.many_equals": {"ru": "Знак «=» должен быть ровно один.", "en": "Use exactly one “=”."},
    "parse.empty_side": {"ru": "Одна из частей уравнения пустая.", "en": "One side of the equation is empty."},
    "parse.unbalanced": {"ru": "Проверьте скобки: не хватает открывающей или закрывающей.", "en": "Check the brackets: one is missing."},
    "parse.incomplete": {"ru": "Запись не закончена: после знака действия ничего нет.", "en": "Incomplete: nothing after an operator."},
    "parse.unexpected": {"ru": "Не удалось разобрать запись рядом с «{char}».", "en": "Could not read the input near “{char}”."},
    "parse.not_linear": {"ru": "Поддерживаются только линейные уравнения (без x·x и деления на x).", "en": "Only linear equations are supported (no x·x, no division by x)."},
    "parse.div_zero": {"ru": "Деление на ноль.", "en": "Division by zero."},
    "parse.bad_number": {"ru": "Некорректное или слишком длинное число.", "en": "Invalid or too long number."},

    # ---- generic hints (used when the bug is unknown or ambiguous) ----
    "hint.general.1": {
        "ru": "Проверь этот шаг ещё раз: какое действие ты выполнил и сделал ли ты его с обеими частями уравнения одинаково?",
        "en": "Check this step again: what did you do, and did you do the same to both sides of the equation?",
    },
    "hint.general.2": {
        "ru": "Ошибка появилась при переходе «{prev}» → «{step}». Предыдущая строка была верной.",
        "en": "The error appeared going from “{prev}” to “{step}”. The previous line was correct.",
    },
    "hint.focus.2": {
        "ru": "Ошибка появилась при переходе «{prev}» → «{step}». {focus_hint}",
        "en": "The error appeared going from “{prev}” to “{step}”. {focus_hint}",
    },
    "hint.general.3": {
        "ru": "Правило: каждое преобразование должно сохранять равенство. Что делаешь с одной частью, делай и с другой; раскрывая скобки, умножай каждое слагаемое; при переносе через «=» меняй знак.",
        "en": "Rule: every step must keep the equality. Do the same to both sides; when expanding, multiply every term; when moving a term across “=”, change its sign.",
    },
    "hint.level4": {
        "ru": "Разберём подробно. {rule} Верный вариант этого действия: «{prev}» → «{correct}». Дальше продолжи сам.",
        "en": "Let's go through it. {rule} The correct version of this step: “{prev}” → “{correct}”. Continue from there yourself.",
    },
    "hint.level4.next": {
        "ru": "Разберём подробно. {rule} Верный следующий шаг: «{prev}» → «{correct}». Дальше продолжи сам.",
        "en": "Let's go through it. {rule} A correct next step: “{prev}” → “{correct}”. Continue from there yourself.",
    },

    # ---- mode "find the error" ----
    "finderr.hint.1": {
        "ru": "Проверь переходы по очереди: на каком шаге обе части перестают быть равны при одном и том же x?",
        "en": "Check the steps one by one: at which step do the two sides stop being equal for the same x?",
    },

    # ---- "what next?" hints (no error yet, the student is stuck) ----
    "stuck.expand.1": {"ru": "Что можно сделать со скобками, чтобы упростить уравнение?", "en": "What could you do with the brackets to simplify the equation?"},
    "stuck.expand.2": {"ru": "Начни с раскрытия скобок.", "en": "Start by expanding the brackets."},
    "stuck.expand.3": {"ru": "Правило: k(a + b) = k·a + k·b — множитель умножается на каждое слагаемое.", "en": "Rule: k(a + b) = k·a + k·b — the factor multiplies every term."},
    "stuck.collect.1": {"ru": "x есть в обеих частях. Как собрать все слагаемые с x в одной части?", "en": "x is on both sides. How can you collect all x-terms on one side?"},
    "stuck.collect.2": {"ru": "Перенеси слагаемые с x в одну часть, а числа — в другую.", "en": "Move the x-terms to one side and the numbers to the other."},
    "stuck.collect.3": {"ru": "Правило: при переносе через «=» знак слагаемого меняется на противоположный.", "en": "Rule: a term moved across “=” changes its sign."},
    "stuck.move.1": {"ru": "Какое число мешает x остаться одному в своей части?", "en": "Which number keeps x from being alone on its side?"},
    "stuck.move.2": {"ru": "Перенеси число из части с x в другую часть.", "en": "Move the number from the x side to the other side."},
    "stuck.move.3": {"ru": "Правило: при переносе через «=» знак слагаемого меняется на противоположный.", "en": "Rule: a term moved across “=” changes its sign."},
    "stuck.divide.1": {"ru": "Перед x стоит число. Каким действием можно получить просто x?", "en": "There is a number in front of x. Which operation leaves just x?"},
    "stuck.divide.2": {"ru": "Раздели обе части уравнения на коэффициент при x.", "en": "Divide both sides by the coefficient of x."},
    "stuck.divide.3": {"ru": "Правило: обе части уравнения делят на одно и то же ненулевое число.", "en": "Rule: divide both sides by the same non-zero number."},
    "stuck.simplify.1": {"ru": "Можно ли упростить числовую часть?", "en": "Can you simplify the numeric part?"},
    "stuck.simplify.2": {"ru": "Вычисли значение числовой части.", "en": "Compute the numeric part."},
    "stuck.simplify.3": {"ru": "Ответ записывают в виде x = число, без невычисленных действий.", "en": "The answer is written as x = number, with nothing left to compute."},

    # ---- topic "difference of squares" ----
    "parse.empty_expr": {"ru": "Введи шаг, например (x − 3)(x + 3).", "en": "Enter a step, e.g. (x − 3)(x + 3)."},
    "parse.expr_has_equals": {"ru": "Здесь нужно выражение без знака «=».", "en": "An expression without “=” is expected here."},
    "parse.bad_char_expr": {"ru": "Недопустимый символ «{char}». Можно: цифры, x, + - * / ( ), степень ² или ^.", "en": "Character “{char}” is not allowed. Use digits, x, + - * / ( ), power ² or ^."},
    "parse.not_poly2": {"ru": "Поддерживаются выражения с x не выше второй степени.", "en": "Only expressions with x up to the second power are supported."},
    "parse.bad_power": {"ru": "После ^ должна быть степень от 1 до 9.", "en": "^ must be followed by a power from 1 to 9."},
    "ds.err.1": {"ru": "Проверь этот шаг: если раскрыть скобки, получится ли снова предыдущая строка?", "en": "Check this step: if you multiply the brackets out, do you get the previous line again?"},
    "ds.err.2": {"ru": "Ошибка появилась при переходе «{prev}» → «{step}». Предыдущая строка была верной.", "en": "The error appeared going from “{prev}” to “{step}”. The previous line was correct."},
    "ds.rule": {"ru": "Правило: a² − b² = (a − b)(a + b). Сначала запиши каждое слагаемое как квадрат, а если у слагаемых есть общий множитель, вынеси его за скобки.", "en": "Rule: a² − b² = (a − b)(a + b). First write each term as a square; if the terms have a common factor, take it out of the brackets first."},
    "ds.level4": {"ru": "Разберём подробно. {rule} Верный следующий шаг: «{prev}» → «{correct}». Проверь его, раскрыв скобки.", "en": "Let's go through it. {rule} A correct next step: “{prev}” → “{correct}”. Check it by multiplying out."},
    "ds.stuck.common.1": {"ru": "Есть ли у обоих слагаемых общий множитель?", "en": "Do both terms have a common factor?"},
    "ds.stuck.common.2": {"ru": "Вынеси общий числовой множитель за скобки.", "en": "Take the common numeric factor out of the brackets."},
    "ds.stuck.common.3": {"ru": "Правило: ka − kb = k(a − b). После этого в скобках может остаться разность квадратов.", "en": "Rule: ka − kb = k(a − b). After that a difference of squares may remain in the brackets."},
    "ds.stuck.factor.1": {"ru": "Квадратом какого выражения является каждое слагаемое?", "en": "Each term is the square of what?"},
    "ds.stuck.factor.2": {"ru": "Запиши выражение в виде a² − b² и примени формулу разности квадратов.", "en": "Write the expression as a² − b² and apply the difference of squares formula."},
    "ds.stuck.factor.3": {"ru": "Правило: a² − b² = (a − b)(a + b).", "en": "Rule: a² − b² = (a − b)(a + b)."},
    "parse.empty_pow": {"ru": "Введи шаг, например x^7.", "en": "Enter a step, e.g. x^7."},
    "parse.bad_exponent": {"ru": "Показатель степени — целое число от −{max} до {max}: x^3, x^-2 или x^(-2).", "en": "The exponent must be a whole number from −{max} to {max}: x^3, x^-2 or x^(-2)."},
    "parse.chained_power": {"ru": "Две степени подряд: поставь скобки, например (x^2)^3.", "en": "Two powers in a row: add brackets, e.g. (x^2)^3."},
    "ex.err.1": {"ru": "Проверь этот шаг: подставь, например, x = 2 в предыдущую строку и в новую. Получилось одно и то же число?", "en": "Check this step: put, for example, x = 2 into the previous line and into the new one. Do you get the same number?"},
    "ex.err.2": {"ru": "Ошибка появилась при переходе «{prev}» → «{step}». Предыдущая строка была верной.", "en": "The error appeared going from “{prev}” to “{step}”. The previous line was correct."},
    "ex.rule": {"ru": "Правила: aᵐ·aⁿ = aᵐ⁺ⁿ, (aᵐ)ⁿ = aᵐⁿ, aᵐ : aⁿ = aᵐ⁻ⁿ, a⁰ = 1, a⁻ⁿ = 1/aⁿ (a ≠ 0). Числовые множители перемножаются отдельно.", "en": "Rules: aᵐ·aⁿ = aᵐ⁺ⁿ, (aᵐ)ⁿ = aᵐⁿ, aᵐ / aⁿ = aᵐ⁻ⁿ, a⁰ = 1, a⁻ⁿ = 1/aⁿ (a ≠ 0). Numeric factors are multiplied separately."},
    "ex.level4": {"ru": "Разберём подробно. {rule} Упрощённый вид: «{prev}» = «{correct}». Проверь, подставив x = 2.", "en": "Let's go through it. {rule} The simplified form: “{prev}” = “{correct}”. Check it by putting x = 2."},
    "ex.stuck.product.1": {"ru": "Здесь степени с одинаковым основанием перемножаются. Что при этом происходит с показателями?", "en": "Powers with the same base are multiplied here. What happens to the exponents?"},
    "ex.stuck.product.2": {"ru": "Сначала собери все степени x в одну, а числа перемножь отдельно.", "en": "First combine all powers of x into one, and multiply the numbers separately."},
    "ex.stuck.product.3": {"ru": "Правило: aᵐ·aⁿ = aᵐ⁺ⁿ — показатели складываются.", "en": "Rule: aᵐ·aⁿ = aᵐ⁺ⁿ — the exponents are added."},
    "ex.stuck.power.1": {"ru": "Здесь степень возводится в степень. Что происходит с показателями?", "en": "A power is raised to a power here. What happens to the exponents?"},
    "ex.stuck.power.2": {"ru": "Начни со скобки: запиши (xᵐ)ⁿ как одну степень x.", "en": "Start with the bracket: write (xᵐ)ⁿ as a single power of x."},
    "ex.stuck.power.3": {"ru": "Правило: (aᵐ)ⁿ = aᵐⁿ — показатели перемножаются.", "en": "Rule: (aᵐ)ⁿ = aᵐⁿ — the exponents are multiplied."},
    "ex.stuck.quotient.1": {"ru": "Здесь степени с одинаковым основанием делятся. Что происходит с показателями?", "en": "Powers with the same base are divided here. What happens to the exponents?"},
    "ex.stuck.quotient.2": {"ru": "Запиши частное как одну степень x. Если показатель получится отрицательным, это нормально.", "en": "Write the quotient as a single power of x. A negative exponent is fine."},
    "ex.stuck.quotient.3": {"ru": "Правило: aᵐ : aⁿ = aᵐ⁻ⁿ — показатели вычитаются.", "en": "Rule: aᵐ / aⁿ = aᵐ⁻ⁿ — the exponents are subtracted."},
    "ex.stuck.zero.1": {"ru": "Чему равна любая степень с нулевым показателем?", "en": "What is any power with exponent zero equal to?"},
    "ex.stuck.zero.2": {"ru": "Замени множитель с показателем 0 и упрости дальше.", "en": "Replace the factor with exponent 0 and simplify further."},
    "ex.stuck.zero.3": {"ru": "Правило: a⁰ = 1 при a ≠ 0.", "en": "Rule: a⁰ = 1 for a ≠ 0."},
    "ex.stuck.negative.1": {"ru": "Как записать степень с отрицательным показателем без минуса?", "en": "How can you write a power with a negative exponent without the minus?"},
    "ex.stuck.negative.2": {"ru": "Ответ можно оставить как x в отрицательной степени или записать дробью.", "en": "You can leave the answer as x to a negative power or write it as a fraction."},
    "ex.stuck.negative.3": {"ru": "Правило: a⁻ⁿ = 1/aⁿ.", "en": "Rule: a⁻ⁿ = 1/aⁿ."},

    # ---- report ----
    "report.note": {
        "ru": "Диагноз системы вероятностный: он основан на сравнении шагов с типичными ошибками и может ошибаться. Одна ошибка ничего не говорит о способностях человека.",
        "en": "The system's diagnosis is probabilistic: it compares steps with typical errors and can be wrong. A single error says nothing about a person's abilities.",
    },
    "report.summary": {
        "ru": "Решено задач: {solved} из {total}. Неверных шагов: {errors}. Подсказок: {hints}.",
        "en": "Problems solved: {solved} of {total}. Wrong steps: {errors}. Hints: {hints}.",
    },
    "report.transfer.ok": {"ru": "Задача на перенос решена без ошибок.", "en": "The transfer problem was solved without errors."},
    "report.transfer.errors": {"ru": "В задаче на перенос были неверные шаги: {errors}.", "en": "The transfer problem had wrong steps: {errors}."},
    "report.transfer.repeat": {"ru": "В задаче на перенос снова встретилась ошибка «{name}» — эту тему стоит повторить.", "en": "The error “{name}” appeared again in the transfer problem — worth revisiting."},
    "report.transfer.none": {"ru": "Задача на перенос не решалась.", "en": "The transfer problem was not attempted."},
    "report.transfer.unsolved": {"ru": "Задача на перенос начата, но не решена.", "en": "The transfer problem was started but not solved."},
    "report.unknown_error": {"ru": "Ошибка не из каталога", "en": "Error not in the catalog"},
}


def tr(key: str, lang: str = "ru", **params) -> str:
    entry = MESSAGES.get(key, {})
    text = entry.get(lang) or entry.get("ru") or key
    return text.format(**params) if params else text


def pick(d: dict[str, str], lang: str) -> str:
    """Pick a language from an inline {lang: text} dict (catalog entries), ru fallback."""
    return d.get(lang) or d["ru"]
