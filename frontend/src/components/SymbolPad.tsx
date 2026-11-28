import { useEffect, useState, type RefObject } from "react";
import { t, type Lang } from "../i18n";

/** On phones (< 600 px) the app keypad is the ONLY keyboard: it has digits, operations,
 *  backspace and "check", and the input gets inputmode="none" so the system keyboard does
 *  not open (caret and selection still work). Keypad buttons never move focus to the input
 *  (that is what used to open the system keyboard after every key). If the student wants
 *  the phone keyboard, the "⌨" key switches to it explicitly and hides the keypad, so the
 *  two keyboards never compete. On wider screens nothing changes. */

const NARROW = "(max-width: 599px)";

function useNarrow(): boolean {
  const get = () => typeof window.matchMedia === "function" && window.matchMedia(NARROW).matches;
  const [narrow, setNarrow] = useState(get);
  useEffect(() => {
    if (typeof window.matchMedia !== "function") return;
    const mq = window.matchMedia(NARROW);
    const on = () => setNarrow(mq.matches);
    mq.addEventListener?.("change", on);
    return () => mq.removeEventListener?.("change", on);
  }, []);
  return narrow;
}

export interface Keypad {
  /** the app keypad is the active keyboard (phone, not switched to the system keyboard) */
  padActive: boolean;
  /** value for the input's inputMode attribute */
  inputMode: "none" | "text";
  systemKeyboard: boolean;
  setSystemKeyboard: (on: boolean) => void;
}

export function useKeypad(): Keypad {
  const narrow = useNarrow();
  const [systemKeyboard, setSystemKeyboard] = useState(false);
  const padActive = narrow && !systemKeyboard;
  return { padActive, inputMode: padActive ? "none" : "text", systemKeyboard, setSystemKeyboard };
}

type Key = { sym: string; insert: string | null; label?: string; cls?: string };

const DIGITS = (d: string): Key => ({ sym: d, insert: d });
const OPS: Record<string, Key> = {
  "(": { sym: "(", insert: "(", label: "pad.open" }, ")": { sym: ")", insert: ")", label: "pad.close" },
  "×": { sym: "×", insert: "*", label: "pad.times" }, "÷": { sym: "÷", insert: "/", label: "pad.divide" },
  "+": { sym: "+", insert: "+", label: "pad.plus" }, "−": { sym: "−", insert: "-", label: "pad.minus" },
  ",": { sym: ",", insert: ",", label: "pad.comma" }, "x": { sym: "x", insert: "x", label: "pad.x" },
  "=": { sym: "=", insert: "=", label: "pad.equals" }, "²": { sym: "²", insert: "²", label: "pad.square" },
  "^": { sym: "^", insert: "^", label: "pad.power" }, "⌫": { sym: "⌫", insert: null, label: "pad.backspace" },
};
const row = (...k: string[]): Key[] => k.map((s) => (/\d/.test(s) ? DIGITS(s) : OPS[s]));

const LINEAR_KEYS = [...row("7", "8", "9", "(", ")"), ...row("4", "5", "6", "×", "÷"),
  ...row("1", "2", "3", "+", "−"), ...row("0", ",", "x", "=", "⌫")];
const SQUARES_KEYS = [...row("7", "8", "9", "(", ")"), ...row("4", "5", "6", "×", "÷"),
  ...row("1", "2", "3", "+", "−"), ...row("0", "²", "x", "^", "⌫")];

export function SymbolPad({ lang, inputRef, value, onChange, squares = false, keypad, onSubmit, submitDisabled, submitLabel }: {
  lang: Lang; inputRef: RefObject<HTMLInputElement>; value: string; onChange: (v: string) => void;
  squares?: boolean; keypad: Keypad; onSubmit: () => void; submitDisabled?: boolean; submitLabel?: string;
}) {
  function press(insert: string | null) {
    const el = inputRef.current;
    // the input keeps its last caret/selection even when it is not focused
    const start = el?.selectionStart ?? value.length;
    const end = el?.selectionEnd ?? value.length;
    let next: string, caret: number;
    if (insert === null) {
      const from = start === end ? Math.max(0, start - 1) : start;
      next = value.slice(0, from) + value.slice(end);
      caret = from;
    } else {
      next = value.slice(0, start) + insert + value.slice(end);
      caret = start + insert.length;
    }
    onChange(next);
    // move the caret WITHOUT focusing (focus is what opened the system keyboard)
    requestAnimationFrame(() => { try { el?.setSelectionRange(caret, caret); } catch { /* not supported */ } });
  }

  // keep focus where it is: a tap on a keypad key must not blur / focus anything
  const noFocus = (e: React.PointerEvent | React.MouseEvent) => e.preventDefault();

  if (keypad.systemKeyboard) {
    return (
      <div className="symbols" role="group" aria-label={t(lang, "pad.title")}>
        <button type="button" className="wide5" onPointerDown={noFocus}
          onClick={() => { keypad.setSystemKeyboard(false); inputRef.current?.blur(); }}>
          {t(lang, "pad.back")}
        </button>
      </div>
    );
  }
  return (
    <div className="symbols" role="group" aria-label={t(lang, "pad.title")}>
      {(squares ? SQUARES_KEYS : LINEAR_KEYS).map((k) => (
        <button key={k.sym} type="button" onPointerDown={noFocus} onMouseDown={noFocus} onClick={() => press(k.insert)}
          aria-label={k.label ? `${k.sym} ${t(lang, k.label)}` : k.sym}>
          {k.sym}
        </button>
      ))}
      <button type="button" className="wide2 system" onPointerDown={noFocus}
        aria-label={`ABC, ${t(lang, "pad.system")}`}
        onClick={() => { keypad.setSystemKeyboard(true); requestAnimationFrame(() => inputRef.current?.focus()); }}>
        ⌨ ABC
      </button>
      <button type="button" className="wide3 enter" onPointerDown={noFocus} onMouseDown={noFocus}
        disabled={submitDisabled} onClick={onSubmit}>
        ↵ {submitLabel ?? t(lang, "solve.check")}
      </button>
    </div>
  );
}
