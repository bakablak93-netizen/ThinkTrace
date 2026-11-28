import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ProblemView } from "../../api";

vi.mock("../../api", async (orig) => {
  const real = await orig<typeof import("../../api")>();
  return { ...real, api: { ...real.api, parse: () => Promise.resolve({ ok: false }) } };
});

import { Solve } from "../Solve";
import { TopicChoice } from "../TopicChoice";

describe("topic choice", () => {
  it("offers linear equations and difference of squares, no quadratic equations", () => {
    const onChoose = vi.fn();
    render(<TopicChoice lang="ru" onChoose={onChoose} />);
    const buttons = screen.getAllByRole("button");
    expect(buttons).toHaveLength(2);
    expect(screen.queryByText(/Квадратн/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: /Разность квадратов/ }));
    expect(onChoose).toHaveBeenCalledWith("diff_squares");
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
