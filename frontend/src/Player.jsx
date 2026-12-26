import React, { useEffect, useRef, useState } from "react";
import {
  UserRound,
  VenetianMask,
  Globe,
  RotateCcw,
  StepBack,
  StepForward,
  Pause,
  Play,
  Lightbulb,
  Plus,
  Minus,
  ShieldCheck,
  ShieldAlert,
  ShieldOff,
  KeyRound,
  Radio,
  LockKeyhole,
} from "lucide-react";
import { story, verdict } from "./story";
import { actors, label, method, signature } from "./lib";
const colors = {
  Alice: "alice",
  Bob: "bob",
  Mallory: "mallory",
  Network: "network",
};
const x = { Alice: 16, Mallory: 50, Network: 50, Bob: 84 };
const fmt = (i) => String(i).padStart(2, "0");
const resultNames = {
  secure: "Secure",
  compromised: "Compromised",
  blocked: "Attack detected and blocked",
};
export function Result({ run }) {
  const Icon = {
    secure: ShieldCheck,
    compromised: ShieldOff,
    blocked: ShieldAlert,
  }[run.status];
  return (
    <div className={"result " + run.status} role="status">
      <Icon size={23} />
      <div>
        <strong>Final result · {resultNames[run.status]}</strong>
        <p>{verdict[run.status]}</p>
      </div>
    </div>
  );
}
function Diagram({ run: r, step: s, detail, progress }) {
  const mid = r.attack ? "Mallory" : "Network";
  const from = x[s.actor],
    to = s.to && x[s.to];
  const pos = from + (to - from) * Math.min(1, progress * 1.5);
  const hold = progress >= 2 / 3;
  return (
    <div className="diagram">
      <div className="wire" />
      <div className="wire wire2" />
      {["Alice", mid, "Bob"].map((a) => {
        const I =
          a === "Mallory" ? VenetianMask : a === "Network" ? Globe : UserRound;
        return (
          <div
            style={{ left: x[a] + "%" }}
            key={a}
            className={
              "station " + colors[a] + (s.actor === a ? " active" : "")
            }
          >
            <div className="halo">
              <I size={32} />
            </div>
            <b>{label(r, a)}</b>
            <small>
              {a === "Alice"
                ? "Sender"
                : a === "Bob"
                  ? "Receiver"
                  : a === "Network"
                    ? "Channel"
                    : "Attacker"}
            </small>
          </div>
        );
      })}
      {s.to ? (
        <>
          <div
            aria-hidden
            className={"packet " + colors[s.actor]}
            style={{ left: pos + "%", opacity: hold ? 0 : 1 }}
          >
            <span style={{ transform: from > to ? "rotate(180deg)" : "none" }}>
              ➜
            </span>
          </div>
          <div className={"caption " + colors[s.actor]}>
            {label(r, s.actor)} → {label(r, s.to)} · {detail.packet}
            {hold ? " delivered" : ""}
          </div>
        </>
      ) : (
        <div className={"caption " + colors[s.actor]}>{detail.title}</div>
      )}
    </div>
  );
}
function Entry({ line }) {
  return (
    <span
      className={/^[a-f0-9]{512}$/.test(line.value) ? "publicValue" : undefined}
    >
      {line.text}
      {line.value && <code>{line.value}</code>}
    </span>
  );
}
export function Keys({
  run: r,
  index = r.steps.length - 1,
  scenes = story(r),
}) {
  const visible = scenes.slice(0, index + 1);
  const s = r.steps[index];
  return (
    <div className="keyarea">
      <h3>
        <KeyRound size={16} />
        Who has what, step by step
      </h3>
      <p className="legend">
        Public key = an open padlock that is safe to share. Private key = a
        secret that never leaves its owner. Secret key = the shared key that
        locks and unlocks messages. Key ID = a short code to compare keys
        without revealing them.
      </p>
      <div className="keygrid">
        {actors
          .filter((role) => r.attack || role !== "Mallory")
          .map((role) => (
            <section key={role} className={colors[role]}>
              <b>{label(r, role)}</b>
              {visible.map(({ lines }, i) =>
                lines
                  .filter((l) => l.role === role)
                  .map((line, j) => (
                    <div
                      key={i + "-" + j}
                      className={"event" + (index === i ? " current" : "")}
                    >
                      <Entry line={line} />
                      <small>Step {i + 1}</small>
                    </div>
                  )),
              )}
            </section>
          ))}
      </div>
      {((s.keys.Alice.Session && s.keys.Bob.Session) ||
        s.status === "blocked") && (
        <p className={"verdict " + r.status}>{verdict[r.status]}</p>
      )}
    </div>
  );
}
function IconButton({ title, onClick, children, disabled }) {
  return (
    <button
      title={title}
      aria-label={title}
      onClick={onClick}
      disabled={disabled}
      className="icon"
    >
      {children}
    </button>
  );
}
export default function Player({ run: r, auto = true }) {
  const [idx, seek] = useState(0),
    [playing, play] = useState(auto),
    [manual, mode] = useState(!auto),
    [speed, setSpeed] = useState(1);
  const [fraction, set] = useState(0),
    time = useRef(0);
  const scenes = React.useMemo(() => story(r), [r]);
  const detail = scenes[idx];
  const s = r.steps[idx],
    max = r.steps.length - 1;
  function jump(i, go = false) {
    time.current = 0;
    set(0);
    seek(Math.max(0, Math.min(max, i)));
    play(go);
  }
  function toggle() {
    if (playing) play(false);
    else {
      mode(false);
      if (idx === max) jump(0, true);
      else play(true);
    }
  }
  const adjust = (step) =>
    setSpeed((v) => Math.min(4, Math.max(0.25, v + step)));
  useEffect(() => {
    const fn = (e) => {
      if (
        e.target.closest("input,select,textarea,summary,dialog,a") ||
        document.querySelector("dialog[open]") ||
        e.ctrlKey ||
        e.metaKey ||
        e.altKey ||
        (e.key === " " && e.target.closest("button"))
      )
        return;
      const action = {
        " ": toggle,
        ArrowLeft: () => {
          mode(true);
          jump(idx - 1);
        },
        ArrowRight: () => {
          mode(true);
          jump(idx + 1);
        },
        "+": () => adjust(0.25),
        "=": () => adjust(0.25),
        "-": () => adjust(-0.25),
      }[e.key];
      if (
        Object.hasOwn(
          { " ": 1, ArrowLeft: 1, ArrowRight: 1, "+": 1, "=": 1, "-": 1 },
          e.key,
        )
      ) {
        e.preventDefault();
        action();
      }
    };
    window.addEventListener("keydown", fn);
    return () => window.removeEventListener("keydown", fn);
  });
  useEffect(() => {
    if (!playing && !manual) return;
    let id,
      prev = performance.now();
    function tick(now) {
      time.current = Math.min(
        1,
        time.current + (Math.min(120, now - prev) * speed) / 3400,
      );
      prev = now;
      set(time.current);
      if (time.current < 1) id = requestAnimationFrame(tick);
      else if (playing) {
        if (idx < max) jump(idx + 1, true);
        else play(false);
      }
    }
    id = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(id);
  }, [idx, speed, playing, manual]);
  const show = (action) =>
    r.steps.slice(0, idx + 1).some((step) => step.action === action);
  return (
    <>
      {idx === max && <Result run={r} />}
      <div className="stage">
        <div className="card overflow-hidden">
          <div className="row sectionTitle">
            <h3>
              <Radio size={17} />
              Live exchange
            </h3>
            <span className="meta">
              {method}
              {r.authenticated && " · " + signature}
            </span>
          </div>
          <Diagram run={r} step={s} detail={detail} progress={fraction} />
          <div className="player">
            <div className="row">
              <strong>
                Step {fmt(idx + 1)}{" "}
                <span className="muted">/ {fmt(max + 1)}</span>
              </strong>
              <div className="tabs">
                {["Auto", "Manual"].map((t, i) => (
                  <button
                    key={t}
                    aria-pressed={manual === !!i}
                    onClick={() => {
                      mode(!!i);
                      play(!i && idx < max);
                    }}
                  >
                    {t}
                  </button>
                ))}
              </div>
            </div>
            <div className="timeline">
              {r.steps.map((step, i) => (
                <button
                  key={i}
                  aria-label={"Step " + (i + 1) + ": " + scenes[i].title}
                  aria-current={idx === i ? "step" : undefined}
                  title={scenes[i].title}
                  onClick={() => {
                    mode(true);
                    jump(i);
                  }}
                  className={i < idx ? "past" : i === idx ? "now" : ""}
                >
                  <span />
                </button>
              ))}
            </div>
            <div className="row controls">
              <div className="flex items-center gap-1">
                <IconButton title="Restart" onClick={() => jump(0, playing)}>
                  <RotateCcw />
                </IconButton>
                <IconButton
                  disabled={!idx}
                  title="Previous step"
                  onClick={() => {
                    mode(true);
                    jump(idx - 1);
                  }}
                >
                  <StepBack />
                </IconButton>
                <button className="primary play" onClick={toggle}>
                  {playing ? <Pause /> : <Play />}
                  {playing ? "Pause" : "Play"}
                </button>
                <IconButton
                  disabled={idx === max}
                  title="Next step"
                  onClick={() => {
                    mode(true);
                    jump(idx + 1);
                  }}
                >
                  <StepForward />
                </IconButton>
              </div>
              <div className="speed flex items-center">
                <IconButton title="Slower" onClick={() => adjust(-0.25)}>
                  <Minus />
                </IconButton>
                <input
                  type="range"
                  min=".25"
                  max="4"
                  step=".25"
                  aria-label="Playback speed"
                  value={speed}
                  onChange={(e) => setSpeed(+e.target.value)}
                />
                <IconButton title="Faster" onClick={() => adjust(0.25)}>
                  <Plus />
                </IconButton>
                <b>{speed}×</b>
              </div>
            </div>
          </div>
          <Keys index={idx} scenes={scenes} run={r} />
        </div>
        <aside className="card explainer">
          <div className="row">
            <h3>
              <Lightbulb size={17} />
              Step explainer
            </h3>
            <span className={"status " + s.status}>
              {s.status === "warning" ? "Info" : s.status}
            </span>
          </div>
          <div aria-live="polite">
            <h2 className="mt-5">{detail.title}</h2>
            <p>{detail.description}</p>
            {detail.lines
              .filter((l) => l.value)
              .map((line, i) => (
                <div className="value" key={i}>
                  <Entry line={line} />
                </div>
              ))}
          </div>
        </aside>
      </div>
      <div className="lower">
        <section className="card messages">
          <h3>
            <LockKeyhole size={16} />
            Message delivery
          </h3>
          {!r.delivery ? (
            <p>
              {idx < max
                ? "Waiting for the exchange to finish."
                : r.status === "blocked"
                  ? "The attack was blocked before the message was sent."
                  : "History excludes the original message text."}
            </p>
          ) : (
            Object.entries(r.delivery).map(([k, v]) => {
              const [actor, event] = {
                sent: ["Alice", "encrypt"],
                read: ["Mallory", "read"],
                received: ["Bob", "receive"],
              }[k];
              return (
                <div key={k}>
                  <b className={colors[actor]}>
                    {label(r, actor)} · {k}
                  </b>
                  <p>{show(event) ? v : "Waiting for this step…"}</p>
                </div>
              );
            })
          )}
          {idx < max && (
            <button className="link" onClick={() => jump(max)}>
              Jump to result →
            </button>
          )}
        </section>
      </div>
    </>
  );
}
