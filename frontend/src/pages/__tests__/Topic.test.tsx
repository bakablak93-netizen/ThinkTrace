import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ProblemView } from "../../api";

vi.mock("../../api", async (orig) => {
  const real = await orig<typeof import("../../api")>();
  return { ...real, api: { ...real.api, parse: () => Promise.resolve({ ok: false }) } };
});

import { Solve } from "../Solve";
import { Start } from "../Start";
import { TopicChoice } from "../TopicChoice";

describe("topic choice", () => {
  it("offers linear equations, difference of squares and exponents, no quadratic equations", () => {
    const onChoose = vi.fn();
    render(<TopicChoice lang="ru" onChoose={onChoose} />);
    const buttons = screen.getAllByRole("button");
    expect(buttons).toHaveLength(3);
    expect(screen.queryByText(/Квадратн/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: /Разность квадратов/ }));
    expect(onChoose).toHaveBeenCalledWith("diff_squares");
    fireEvent.click(screen.getByRole("button", { name: /Свойства степеней.*x³ · x⁴ = x⁷/ }));
    expect(onChoose).toHaveBeenCalledWith("exponents");
  });
});

describe("solve screen for difference of squares", () => {
  const p: ProblemView = { id: "p", kind: "main", text: "9x² - 16", latex: "9x^{2} - 16", current: "9x² - 16",
    solved: false, hints_enabled: true, steps: [], bank_id: "DS-B1", level: "B", topic: "diff_squares" };

  it("uses the factoring wording, placeholder and a ² key", () => {
    render(<Solve lang="ru" sid="s" problem={p} onProblem={() => {}} onTransfer={() => {}} onReport={() => {}} />);
    expect(screen.getByText(/Разложи на множители/)).toBeTruthy();
    expect(screen.getByPlaceholderText(/\(x − 3\)\(x \+ 3\)/)).toBeTruthy();
    expect(screen.getByRole("button", { name: /² в квадрате/ })).toBeTruthy();
    expect(screen.queryByRole("button", { name: /= равно/ })).toBeNull();
  });

  it("linear problems keep the equation wording and the = key", () => {
    render(<Solve lang="ru" sid="s" problem={{ ...p, topic: "linear", text: "2(x + 3) = 14" }}
      onProblem={() => {}} onTransfer={() => {}} onReport={() => {}} />);
    expect(screen.getByText(/Реши уравнение/)).toBeTruthy();
    expect(screen.getByRole("button", { name: /= равно/ })).toBeTruthy();
  });
});

describe("topic exponents", () => {
  const p: ProblemView = { id: "p", kind: "main", text: "x³·x^4", latex: "x^{3} \\cdot x^{4}", current: "x³·x^4",
    solved: false, hints_enabled: true, steps: [], bank_id: "EX-A1", level: "A", topic: "exponents" };

  it("start screen: first problem and three levels with their own descriptions", () => {
    const onPick = vi.fn(), onLevel = vi.fn();
    render(<Start lang="ru" topic="exponents" onPick={onPick} onLevel={onLevel} onFindError={() => {}} />);
    expect(screen.getByText("Свойства степеней")).toBeTruthy();
    expect(screen.getByText(/отрицательные показатели/)).toBeTruthy();
    expect(screen.queryByText(/Найди ошибку/)).toBeNull();          // find-the-error is linear only
    fireEvent.click(screen.getByRole("button", { name: "Первая задача" }));
    expect(onPick).toHaveBeenCalledWith(true);
    fireEvent.click(screen.getByRole("button", { name: "Уровень C" }));
    expect(onLevel).toHaveBeenCalledWith("C");
  });

  it("solve screen: simplify wording, placeholder and a ^ key", () => {
    render(<Solve lang="ru" sid="s" problem={p} onProblem={() => {}} onTransfer={() => {}} onReport={() => {}} />);
    expect(screen.getByText(/Упрости выражение/)).toBeTruthy();
    expect(screen.getByText("x³·x⁴")).toBeTruthy();                 // ^4 shown as a superscript
    expect(screen.getByPlaceholderText(/x\^7 или 1\/x\^2/)).toBeTruthy();
    expect(screen.getByRole("button", { name: /\^ степень/ })).toBeTruthy();
  });

  it("english texts exist for every new key", () => {
    render(<Start lang="en" topic="exponents" onPick={() => {}} onLevel={() => {}} onFindError={() => {}} />);
    expect(screen.getByText("Laws of exponents")).toBeTruthy();
    expect(screen.getByText(/negative exponents/)).toBeTruthy();
  });
});
