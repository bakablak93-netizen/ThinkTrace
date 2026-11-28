import { t, type Lang } from "./i18n";

export type Confidence = "low" | "medium" | "high";
export type BankLevel = "A" | "B" | "C";
export type Topic = "linear" | "diff_squares" | "exponents";
export type StepStatus = "correct" | "solved" | "error";

export interface StepView {
  event_id: number;
  text: string;
  latex: string;
  status: StepStatus | "recorded";   // "recorded": pilot exam line, correctness not shown
}

export interface ProblemView {
  id: string;
  kind: "main" | "transfer" | "exam";
  text: string;
  latex: string;
  current: string;
  solved: boolean;
  hints_enabled: boolean;
  steps: StepView[];
  bank_id: string | null;   // problem bank id (null for generated problems)
  level: BankLevel | null;
  topic?: Topic;
  phase?: PilotPhase | null;   // pilot: pre | practice | post
  finished?: boolean;          // pilot exam problems
}

export interface Candidate {
  bug_id: string;
  name: string;
  confidence: number;
  level: "exact" | "solution";
}

export interface Diagnosis {
  unknown: boolean;
  ambiguous: boolean;
  pattern: "first" | "repeated" | null;
  candidates: Candidate[];
}

export type HintSource = "llm" | "template";

export interface HintView {
  level: number;
  text: string;
  source: HintSource;
}

export type PilotPhase = "pre" | "practice" | "post" | "done";

export interface StartResult {
  session_id: string;
  token: string;
  pilot?: { cohort: string; phase: PilotPhase };
}

export interface PilotNext {
  phase: PilotPhase;
  problem: ProblemView | null;
  index?: number;
  total?: number;
}

export interface StepResult {
  status: StepStatus | "parse_error" | "recorded";   // "recorded": pilot exam, no feedback
  finished?: boolean;
  event_id?: number;
  message?: string;
  diagnosis?: Diagnosis;
  hint?: HintView;
  problem?: ProblemView;
  explain?: boolean;
}

export interface FindErrorTask {
  id: string;
  kind: "find_error";
  text: string;
  latex: string;
  steps: { index: number; text: string; latex: string }[];
  options: { bug_id: string; name: string }[];
  solved: boolean;
  error_index?: number;
  bug_id?: string;
}

export interface FindErrorResult {
  step_correct: boolean;
  type_correct: boolean;
  solved: boolean;
  problem: FindErrorTask;
}

export interface ExplainFeedback {
  source: HintSource;
  correct: string;
  attention: string;
  rule: string;
}

export interface ParseResult {
  ok: boolean;
  latex?: string;
  message?: string;
}

export interface ReportStep {
  event_id: number;
  t: number;
  text: string;
  status: StepStatus;
  self_confidence: Confidence;
  corrected: boolean;
  bugs: Candidate[];
  unknown: boolean;
  pattern: "first" | "repeated" | null;
  disagreed: boolean;
}

export interface ReportProblem {
  id: string;
  kind: "main" | "transfer" | "find_error" | "exam";
  phase?: PilotPhase | null;
  text: string;
  solved: boolean;
  duration_sec: number;
  steps: ReportStep[];
  hints: { t: number; level: number; kind: string; auto: boolean; source: HintSource }[];
  errors_by_bug: Record<string, number>;
  answers: { t: number; step_index: number; bug_id: string; step_correct: boolean; type_correct: boolean }[];
}

export interface TimelineItem {
  t: number;
  type: string;
  problem_kind: "main" | "transfer" | "find_error" | null;
  text?: string;
  status?: string;
  level?: number;
  auto?: boolean;
  source?: HintSource;
  step_correct?: boolean;
  type_correct?: boolean;
}

export interface Independence {
  value: number;
  partial: boolean;
  hints_requested: number;
  hints_component: number;
  steps_correct: number;
  steps_total: number;
  attempts_component: number;
  transfer_component: number | null;
}

export interface Report {
  note: string;
  summary: string;
  totals: { steps: number; errors: number; hints: number; corrections: number; disagreements: number };
  problems: ReportProblem[];
  transfer: { status: string; text: string };
  independence: Independence | null;
  timeline: TimelineItem[];
}

export class ApiError extends Error {
  constructor(public code: string, public status: number) {
    super(code);
  }
}

export function errorMessage(lang: Lang, err: unknown): string {
  if (!(err instanceof ApiError)) return t(lang, "err.network");
  if (err.code === "rate_limited") return t(lang, "err.rate_limited");
  return t(lang, "err.generic", { code: err.code });
}

async function call<T>(method: string, path: string, body?: unknown, extraHeaders?: Record<string, string>): Promise<T> {
  const headers: Record<string, string> = { ...extraHeaders };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(`/api${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(data.error ?? `http_${res.status}`, res.status);
  return data as T;
}

export const api = {
  start: (nickname: string, lang: Lang) =>
    call<StartResult>("POST", "/sessions", { nickname, lang }),
  startPilot: (cohort: string, lang: Lang) =>
    call<StartResult>("POST", "/sessions", { pilot: cohort, consent: true, lang }),
  pilotNext: (sid: string, post = false) => call<PilotNext>("POST", `/sessions/${sid}/pilot/next`, { post }),
  finishExam: (sid: string, pid: string) => call<{ finished: boolean }>("POST", `/sessions/${sid}/problems/${pid}/finish`),
  newProblem: (sid: string, demo: boolean, level?: BankLevel, after?: string | null, topic: Topic = "linear") =>
    call<ProblemView>("POST", `/sessions/${sid}/problems`,
      { demo, topic, ...(level ? { level } : {}), ...(after ? { after } : {}) }),
  transfer: (sid: string) => call<ProblemView>("POST", `/sessions/${sid}/transfer`),
  parse: (text: string, lang: Lang, topic: Topic = "linear") =>
    call<ParseResult>("POST", `/parse?lang=${lang}&topic=${topic}`, { text }),
  step: (sid: string, pid: string, text: string, confidence: Confidence, lang: Lang) =>
    call<StepResult>("POST", `/sessions/${sid}/problems/${pid}/steps?lang=${lang}`, { text, confidence }),
  hint: (sid: string, pid: string, lang: Lang) =>
    call<HintView>("POST", `/sessions/${sid}/problems/${pid}/hint?lang=${lang}`),
  explain: (sid: string, pid: string, stepEventId: number, text: string, lang: Lang) =>
    call<ExplainFeedback>("POST", `/sessions/${sid}/problems/${pid}/explain?lang=${lang}`,
      { step_event_id: stepEventId, text }),
  findError: (sid: string, lang: Lang) => call<FindErrorTask>("POST", `/sessions/${sid}/find-error?lang=${lang}`),
  findErrorAnswer: (sid: string, pid: string, stepIndex: number, bugId: string, lang: Lang) =>
    call<FindErrorResult>("POST", `/sessions/${sid}/find-error/${pid}/answer?lang=${lang}`,
      { step_index: stepIndex, bug_id: bugId }),
  findErrorHint: (sid: string, pid: string, lang: Lang) =>
    call<HintView>("POST", `/sessions/${sid}/find-error/${pid}/hint?lang=${lang}`),
  disagree: (sid: string, eventId: number) =>
    call<{ ok: boolean }>("POST", `/sessions/${sid}/disagree`, { event_id: eventId }),
  finish: (sid: string) => call<{ ok: boolean }>("POST", `/sessions/${sid}/finish`),
  deleteMyData: (sid: string, token: string) =>
    call<{ ok: boolean }>("DELETE", `/sessions/${sid}`, undefined, { "X-Session-Token": token }),
  report: (sid: string, lang: Lang) => call<Report>("GET", `/sessions/${sid}/report?lang=${lang}`),
};
