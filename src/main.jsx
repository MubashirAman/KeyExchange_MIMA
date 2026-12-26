import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  BookOpen,
  History as Clock,
  Columns2,
  FlaskConical,
  Activity,
  Database,
  Download,
  CircleHelp,
  Sun,
  Moon,
  Play,
  SlidersHorizontal,
  X,
} from "lucide-react";
import { api, preset, sample, modes } from "./lib";
import Player from "./Player";
import { Compare, Learn, Tests, History, Method } from "./Views";
import "./style.css";

const tabs = [
  ["Simulator", Activity],
  ["Compare", Columns2],
  ["Tests", FlaskConical],
  ["Guide", BookOpen],
  ["History", Clock],
];
function Help({ close }) {
  const ref = useRef();
  useEffect(() => {
    ref.current.showModal();
  }, []);
  return (
    <dialog ref={ref} onClose={close} aria-label="How to use KeyExchange">
      <div className="row">
        <img width="43" alt="" src="/mark.svg" />
        <button className="icon" aria-label="Close help" onClick={close}>
          <X />
        </button>
      </div>
      <h1>How to use KeyExchange</h1>
      <p>
        1. Pick a scenario to see a private chat, an attack or a blocked attack.
      </p>
      <p>
        2. Select Run simulation. Follow each packet, read the explanation and
        compare Key IDs.
      </p>
      <p>
        3. Use Space to pause, ← and → to step, and + or − to change speed.
        Click any segment to jump.
      </p>
      <p>
        Use made-up names and messages. This demonstration runs on your
        computer.
      </p>
      <button className="primary w-full mt-5" onClick={close}>
        Explore the simulator
      </button>
    </dialog>
  );
}
function Config({ start, busy, config: q, change }) {
  return (
    <div className="card config">
      <div className="configrow">
        <label>
          Scenario
          <select
            value={q.scenario}
            onChange={(e) => change(preset(q, e.target.value))}
          >
            {Object.entries(modes).map(([s, label]) => (
              <option key={s} value={s}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <Method signed={q.authenticated} />
        <button className="primary run" onClick={start} disabled={busy}>
          <Play size={16} />
          {busy ? "Running…" : "Run simulation"}
        </button>
      </div>
      <details>
        <summary>
          <SlidersHorizontal size={15} />
          Message &amp; participants{" "}
          <span>
            · {q.alice} → {q.bob}
          </span>
        </summary>
        <div className="fields">
          {[
            ["alice", "Sender name"],
            ["bob", "Receiver name"],
            ["message", "Message"],
            ["replacement", "Mallory’s replacement (optional)"],
          ].map(([k, title], i) => (
            <label key={k}>
              {title}
              <input
                value={q[k]}
                maxLength={i < 2 ? 16 : 240}
                placeholder={i === 3 ? "Blank to forward unchanged" : title}
                onChange={(e) => change({ ...q, [k]: e.target.value })}
              />
            </label>
          ))}
        </div>
        <p>
          Use sample data. Names appear in history. Message text is excluded.
          The names label fixed roles.
        </p>
      </details>
    </div>
  );
}
function App() {
  const [view, page] = useState("Simulator"),
    [q, change] = useState(sample),
    [run, setRun] = useState(),
    [auto, setAuto] = useState(false);
  const [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [db, store] = useState("Connecting");
  const [light, theme] = useState(localStorage.theme !== "medium"),
    [help, show] = useState(!localStorage.kxHelp);
  useEffect(() => {
    document.documentElement.classList.toggle("light", light);
    localStorage.theme = light ? "light" : "medium";
  }, [light]);
  async function load(config, id, go = true) {
    wait(true);
    fail("");
    try {
      const v = await (id
        ? api("simulations/" + id)
        : api("simulations", {
            ...config,
            replacement: config.replacement.trim() || null,
          }));
      if (id)
        change({
          ...sample,
          ...preset({ ...sample, method: v.method }, v.scenario),
          alice: v.alice,
          bob: v.bob,
        });
      setRun(v);
      setAuto(go);
      page("Simulator");
    } catch (e) {
      fail(e.message);
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    api("health")
      .then((x) => store(x.database === "postgresql" ? "PostgreSQL" : "SQLite"))
      .catch(() => store("Offline"));
    load(sample, null, false);
  }, []);
  function open(id) {
    load(null, id, false);
  }
  return (
    <>
      <header>
        <div className="shell header">
          <div className="brand">
            <img src="/mark.svg" width="34" alt="" />
            KeyExchange
          </div>
          <nav>
            {tabs.map(([name, I]) => (
              <button
                key={name}
                aria-current={view === name ? "page" : undefined}
                onClick={() => {
                  if (view !== name) setAuto(false);
                  page(name);
                  fail("");
                }}
              >
                <I />
                {name}
              </button>
            ))}
          </nav>
          <div className="tools flex gap-1 items-center">
            <span className="db">
              <Database size={14} />
              {db}
            </span>
            <button
              title="Change theme"
              aria-label="Change theme"
              className="icon"
              onClick={() => theme(!light)}
            >
              {light ? <Moon /> : <Sun />}
            </button>
            <button
              className="icon"
              title="How to use"
              aria-label="How to use"
              onClick={() => show(true)}
            >
              <CircleHelp />
            </button>
          </div>
        </div>
      </header>
      <main className="shell">
        {error && (
          <div className="card p-4 mb-3 attack" role="alert">
            {error}
          </div>
        )}
        {view === "Simulator" ? (
          <>
            <div className="row heading">
              <div>
                <h1>Exchange simulator</h1>
                <p>Trace a key exchange and see who can read the message.</p>
              </div>
              {run && (
                <a className="outline" href={"/api/report/" + run.id} download>
                  <Download size={16} />
                  Download JSON report
                </a>
              )}
            </div>
            <Config
              config={q}
              change={change}
              busy={busy}
              start={() => load(q)}
            />
            {run && (
              <div className="runlabel">
                Current run · {modes[run.scenario]}
              </div>
            )}
            {run ? (
              <Player run={run} key={run.id} auto={auto} />
            ) : (
              <p>Preparing the lab…</p>
            )}
          </>
        ) : view === "Compare" ? (
          <Compare />
        ) : view === "Tests" ? (
          <Tests open={open} />
        ) : view === "Guide" ? (
          <Learn />
        ) : (
          <History open={open} />
        )}
      </main>
      <footer className="shell row">
        <span>CSC-252 · Namal InfoSec Suite · Local simulation only</span>
        <a className="link" href="/docs" target="_blank" rel="noreferrer">
          REST API ↗
        </a>
      </footer>
      {help && (
        <Help
          close={() => {
            localStorage.kxHelp = "1";
            show(false);
          }}
        />
      )}
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
