import type { BankLevel, Topic } from "../api";
import { useFocusOnMount } from "../components/a11y";
import { t, type Lang } from "../i18n";

const LEVELS: BankLevel[] = ["A", "B", "C"];

export function Start({ lang, onPick, onLevel, onFindError, topic = "linear", onChangeTopic }: {
  lang: Lang; onPick: (demo: boolean) => void; onLevel: (level: BankLevel) => void; onFindError: () => void;
  topic?: Topic; onChangeTopic?: () => void;
}) {
  if (topic === "diff_squares") return <StartSquares lang={lang} onPick={onPick} onLevel={onLevel} onChangeTopic={onChangeTopic} />;
  const heading = useFocusOnMount<HTMLHeadingElement>();
  return (
    <div className="panel">
      <h2 className="label" ref={heading} tabIndex={-1}>{t(lang, "start.title")}</h2>
      <p className="ask" style={{ marginTop: 0 }}>{t(lang, "start.topic")}</p>
      <div className="row">
        <button className="btn" onClick={() => onPick(true)}>{t(lang, "start.demo")}</button>
        <button className="chip" onClick={() => onPick(false)}>{t(lang, "start.random")}</button>
        <button className="chip" onClick={onFindError}>{t(lang, "start.find_error")}</button>
      </div>
      <h3 className="label" id="levels-title" style={{ marginTop: "1.5rem" }}>{t(lang, "start.levels")}</h3>
      <ul className="list-plain" aria-labelledby="levels-title" style={{ marginTop: "0.75rem" }}>
        {LEVELS.map((lv) => (
          <li key={lv} className="row">
            <button className="chip" onClick={() => onLevel(lv)}>{t(lang, "start.level_btn", { level: lv })}</button>
            <span className="soft">{t(lang, `start.level_${lv}`)}</span>
          </li>
        ))}
      </ul>
      {onChangeTopic && <button type="button" className="link" onClick={onChangeTopic}>{t(lang, "topic.change")}</button>}
    </div>
  );
}

/** Start screen of the topic "difference of squares": first problem or a level. */
function StartSquares({ lang, onPick, onLevel, onChangeTopic }: {
  lang: Lang; onPick: (demo: boolean) => void; onLevel: (level: BankLevel) => void; onChangeTopic?: () => void;
}) {
  const heading = useFocusOnMount<HTMLHeadingElement>();
  return (
    <div className="panel">
      <h2 className="label" ref={heading} tabIndex={-1}>{t(lang, "start.title")}</h2>
      <p className="ask" style={{ marginTop: 0 }}>{t(lang, "topic.diff_squares")}</p>
      <p className="soft">{t(lang, "topic.diff_squares_desc")}</p>
      <div className="row">
        <button className="btn" onClick={() => onPick(true)}>{t(lang, "ds.first")}</button>
      </div>
      <h3 className="label" id="ds-levels-title" style={{ marginTop: "1.5rem" }}>{t(lang, "start.levels")}</h3>
      <ul className="list-plain" aria-labelledby="ds-levels-title" style={{ marginTop: "0.75rem" }}>
        {LEVELS.map((lv) => (
          <li key={lv} className="row">
            <button className="chip" onClick={() => onLevel(lv)}>{t(lang, "start.level_btn", { level: lv })}</button>
            <span className="soft">{t(lang, `ds.level_${lv}`)}</span>
          </li>
        ))}
      </ul>
      {onChangeTopic && <button type="button" className="link" onClick={onChangeTopic}>{t(lang, "topic.change")}</button>}
    </div>
  );
}
