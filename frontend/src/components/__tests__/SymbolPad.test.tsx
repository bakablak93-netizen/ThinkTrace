import { act, fireEvent, render, screen } from "@testing-library/react";
import { useRef, useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { SymbolPad, useKeypad } from "../SymbolPad";

function mockWidth(narrow: boolean) {
  vi.stubGlobal("matchMedia", (q: string) => ({
    matches: q.includes("max-width: 599px") ? narrow : false, media: q,
    addEventListener: () => {}, removeEventListener: () => {},
  }));
}
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

function Harness({ onSubmit = () => {} }: { onSubmit?: () => void }) {
  const [v, setV] = useState("");
  const ref = useRef<HTMLInputElement>(null);
  const kp = useKeypad();
  return (
    <form onSubmit={(e) => { e.preventDefault(); onSubmit(); }}>
      <input aria-label="step" ref={ref} value={v} onChange={(e) => setV(e.target.value)} inputMode={kp.inputMode} />
      <SymbolPad lang="ru" inputRef={ref} value={v} onChange={setV} keypad={kp}
        onSubmit={() => ref.current?.form?.requestSubmit()} />
    </form>
  );
}

describe("phone keypad", () => {
  it("phone: the input never opens the system keyboard (inputmode=none) and keys do not move focus", () => {
    mockWidth(true);
    const focus = vi.spyOn(HTMLElement.prototype, "focus");
    render(<Harness />);
    const input = screen.getByLabelText("step") as HTMLInputElement;
    expect(input.getAttribute("inputmode")).toBe("none");
    for (const k of ["2", "x", "+", "6", "=", "1", "4"]) fireEvent.click(screen.getByRole("button", { name: new RegExp(`^${k.replace("+", "\\+")}( |$)`) }));
    expect(input.value).toBe("2x+6=14");
    expect(focus).not.toHaveBeenCalled();
    expect(document.activeElement).not.toBe(input);
  });

  it("has digits and a check key that submits the form", async () => {
    mockWidth(true);
    const onSubmit = vi.fn();
    render(<Harness onSubmit={onSubmit} />);
    for (const d of "0123456789") expect(screen.getByRole("button", { name: d })).toBeTruthy();
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: /Проверить/ })); });
    expect(onSubmit).toHaveBeenCalledTimes(1);
  });

  it("inserts at the caret and backspace deletes before it", () => {
    mockWidth(true);
    render(<Harness />);
    const input = screen.getByLabelText("step") as HTMLInputElement;
    fireEvent.change(input, { target: { value: "2x=8" } });
    input.setSelectionRange(2, 2);
    fireEvent.click(screen.getByRole("button", { name: /^\+ / }));
    expect(input.value).toBe("2x+=8");
    input.setSelectionRange(3, 3);
    fireEvent.click(screen.getByRole("button", { name: /⌫/ }));
    expect(input.value).toBe("2x=8");
  });

  it("'⌨ ABC' switches to the phone keyboard explicitly and hides the keypad; '123' brings it back", () => {
    mockWidth(true);
    render(<Harness />);
    const input = screen.getByLabelText("step") as HTMLInputElement;
    fireEvent.click(screen.getByRole("button", { name: /клавиатуру телефона/ }));
    expect(input.getAttribute("inputmode")).toBe("text");
    expect(screen.queryByRole("button", { name: "7" })).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: /Вернуть клавиатуру приложения/ }));
    expect(input.getAttribute("inputmode")).toBe("none");
    expect(screen.getByRole("button", { name: "7" })).toBeTruthy();
  });

  it("desktop: the normal keyboard (inputmode=text)", () => {
    mockWidth(false);
    render(<Harness />);
    expect((screen.getByLabelText("step") as HTMLInputElement).getAttribute("inputmode")).toBe("text");
  });
});
