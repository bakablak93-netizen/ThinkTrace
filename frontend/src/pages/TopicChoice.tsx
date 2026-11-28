import type { Topic } from "../api";
import { useFocusOnMount } from "../components/a11y";
import { t, type Lang } from "../i18n";

const TOPICS: { id: Topic; example: string }[] = [
  { id: "linear", example: "2(x + 3) = 14" },
  { id: "diff_squares", example: "9x² − 16 = (3x − 4)(3x + 4)" },
  { id: "exponents", example: "x³ · x⁴ = x⁷" },
];

/** Topic choice before solving. Same design system: surfaces without borders, tokens. */
export function TopicChoice({ lang, onChoose }: { lang: Lang; onChoose: (topic: Topic) => void }) {
  const heading = useFocusOnMount<HTMLHeadingElement>();
  return (
    <section aria-labelledby="topic-title" className="stack">
      <h2 className="label" id="topic-title" ref={heading} tabIndex={-1}>{t(lang, "topic.title")}</h2>
      <ul className="topic-grid">
        {TOPICS.map((tp) => (
          <li key={tp.id}>
            <button type="button" className="topic-card" onClick={() => onChoose(tp.id)}>
              <span className="ask">{t(lang, `topic.${tp.id}`)}</span>
              <span className="mono topic-example">{tp.example}</span>
              <span className="soft small">{t(lang, `topic.${tp.id}_desc`)}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
