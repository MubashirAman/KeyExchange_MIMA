import React, { useEffect, useState } from "react";
import { ArrowRight, Download, FlaskConical, ShieldCheck, ShieldOff } from "lucide-react";
import { api, method, signature, modes } from "./lib";
import { Keys, Result } from "./Player";

export function Method({ signed = true }) {
  return (
    <>
      <label>
        Encryption method
        <input readOnly value={method} />
      </label>
      <label>
        Digital signature method
        <input readOnly value={signed ? signature : "Off"} />
      </label>
    </>
  );
}
export function Compare() {
  const [result, set] = useState(null),
    [error, fail] = useState("");
  useEffect(() => {
    let active = true;
    set(null);
    fail("");
    api("compare")
      .then((x) => active && set(x))
      .catch((e) => active && fail(e.message));
    return () => {
      active = false;
    };
  }, []);
  return (
    <>
      <div className="row mb-6">
        <div>
          <h1>Compare exchanges</h1>
          <p>See what happens when Mallory replaces both public keys.</p>
        </div>
      </div>
      {error ? (
        <p role="alert">{error}</p>
      ) : !result ? (
        <p>Calculating…</p>
      ) : (
        <div className="two">
          {[result.unsigned, result.signed].map((r) => (
            <section className="card compare" key={r.id}>
              <h2 className="flex gap-3 items-center">
                {r.authenticated ? <ShieldCheck /> : <ShieldOff />}
                {r.authenticated
                  ? "Ed25519 digital signature"
                  : "No authentication"}
              </h2>
              <Result run={r} />
              <Keys run={r} />
            </section>
          ))}
        </div>
      )}
    </>
  );
}
export function History({ open }) {
  const [list, set] = useState([]),
    [error, fail] = useState("");
  useEffect(() => {
    api("simulations")
      .then((d) => set(d.items))
      .catch((e) => fail(e.message));
  }, []);
  return (
    <>
      <h1>Run history</h1>
      <p>
        Latest 30 stored timelines. Messages are only available during live
        runs.
      </p>
      <section className="card mt-6 items">
        {list.map((r) => (
          <div className="row" key={r.id}>
            <button className="row flex-1" onClick={() => open(r.id)}>
              <b>{modes[r.scenario]}</b>
              <span className={r.status}>{r.status}</span>
              <time>{new Date(r.created).toLocaleString()}</time>
            </button>
            <a
              title="Download JSON"
              aria-label="Download JSON"
              className="icon"
              href={"/api/report/" + r.id}
            >
              <Download size={18} />
            </a>
          </div>
        ))}
        {!list.length && (
          <p>{error || "Run a simulation to add the first record."}</p>
        )}
      </section>
    </>
  );
}
export function Tests({ open }) {
  const [runs, setRuns] = useState([]),
    [busy, setBusy] = useState(false),
    [error, fail] = useState("");
  async function check() {
    setBusy(true);
    fail("");
    try {
      setRuns(
        await Promise.all(
          Object.keys(modes).map((scenario) =>
            api("simulations", { scenario }),
          ),
        ),
      );
    } catch (e) {
      fail(e.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="card guide">
      <h1>Check all three scenarios</h1>
      <button className="primary my-4" disabled={busy} onClick={check}>
        <FlaskConical />
        Run checks
      </button>
      {error && <p role="alert">{error}</p>}
      {runs.map((r) => (
        <div key={r.id}>
          <button className="link" onClick={() => open(r.id)}>
            {modes[r.scenario]} →
          </button>
          {r.status ===
          { S1: "secure", S3: "compromised", S5: "blocked" }[r.scenario] ? (
            <Result run={r} />
          ) : (
            <p role="alert">Unexpected result</p>
          )}
        </div>
      ))}
    </section>
  );
}

export function Learn() {
  return (
    <section className="card guide">
      <h1>How the exchange works</h1>
      {[
        [
          "A private conversation",
          "Each person keeps a private key and shares a public key. Each combines their private key with the other person’s public key to make the same secret key.",
          [
            "Share public keys",
            "Make matching secret keys",
            "Lock and unlock the message",
          ],
        ],
        [
          "How Mallory reads the message",
          "Mallory replaces both public keys. Each person unknowingly shares a different secret key with her.",
          [
            "Swap the keys",
            "Read or change the words",
            "Lock the message again",
          ],
        ],
        [
          "How a signature helps",
          "Each person signs the keys they saw. Both already know how to check the other person’s signature. A swapped key makes the check fail.",
          ["Sign the keys", "Spot the mismatch", "Stop the chat"],
        ],
      ].map(([title, text, steps]) => (
        <section key={title} className="mt-6">
          <h2>{title}</h2>
          <p>{text}</p>
          <div className="flow">
            {steps.map((t, i) => (
              <React.Fragment key={t}>
                {i > 0 && <ArrowRight />}
                <span>{t}</span>
              </React.Fragment>
            ))}
          </div>
        </section>
      ))}
    </section>
  );
}
