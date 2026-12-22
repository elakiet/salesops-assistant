import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ask } from "./api";
import Trace from "./Trace";

const SUGGESTIONS = [
  { q: "Which region has the highest Closed Won revenue?", kind: "data" },
  { q: "Top 3 reps by won deal value this year", kind: "data" },
  { q: "Who needs to approve a 25% discount?", kind: "knowledge" },
  { q: "My CRM dashboard shows wrong numbers and it's blocking a deal this week", kind: "request" },
];

const TOOLS = [
  { id: "data", label: "Sales database", hint: "Answers numbers with SQL" },
  { id: "knowledge", label: "Playbooks", hint: "Searches policies and guides" },
  { id: "request", label: "Request routing", hint: "Opens a ticket for the right team" },
];

const INTENT_LABEL = { data: "Sales database", knowledge: "Playbooks", request: "Request routing", general: "General" };
const THINKING = ["Reading your question", "Choosing a tool", "Looking it up", "Writing the answer"];

function greeting() {
  const h = new Date().getHours();
  if (h < 12) return "Good morning";
  if (h < 18) return "Good afternoon";
  return "Good evening";
}

function Thinking() {
  const [step, setStep] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setStep((s) => Math.min(s + 1, THINKING.length - 1)), 1100);
    return () => clearInterval(t);
  }, []);
  return (
    <div className="turn assistant">
      <span className="avatar" aria-hidden="true" />
      <div className="thinking"><span key={step} className="shimmer">{THINKING[step]}</span></div>
    </div>
  );
}

function Composer({ value, onChange, onSubmit, loading, large }) {
  return (
    <form className={`composer ${large ? "large" : ""}`} onSubmit={onSubmit}>
      <textarea
        rows={large ? 2 : 1}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            onSubmit(e);
          }
        }}
        placeholder="Ask about revenue, policies, or raise a request…"
        aria-label="Ask a question"
      />
      <button type="submit" disabled={loading || value.trim().length < 3} aria-label="Send">
        <svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true"><path d="M10 15V5M5 10l5-5 5 5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" /></svg>
      </button>
    </form>
  );
}

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const endRef = useRef(null);
  const nextId = useRef(1);

  useEffect(() => {
    if (messages.length) endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, loading]);

  const last = [...messages].reverse().find((m) => m.result);
  const active = last ? last.result.intents : [];

  async function send(question) {
    const q = question.trim();
    if (!q || loading) return;
    setInput("");
    setMessages((m) => [...m, { id: nextId.current++, role: "user", text: q }]);
    setLoading(true);
    try {
      const result = await ask(q);
      setMessages((m) => [...m, { id: nextId.current++, role: "assistant", text: result.answer, result }]);
    } catch (err) {
      setMessages((m) => [...m, { id: nextId.current++, role: "assistant", text: err.message, error: true }]);
    } finally {
      setLoading(false);
    }
  }

  function onSubmit(e) {
    e.preventDefault();
    send(input);
  }

  const started = messages.length > 0;

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <span className="mark" aria-hidden="true" />
          <span>Sales Ops <i>Assistant</i></span>
        </div>

        <button className="new-chat" onClick={() => setMessages([])} disabled={!started || loading}>
          <span aria-hidden="true">+</span> New conversation
        </button>

        <p className="side-label">Tools</p>
        <ul className="tool-list">
          {TOOLS.map((t) => (
            <li key={t.id} className={`${t.id} ${active.includes(t.id) ? "on" : ""}`}>
              <span className="tool-dot" />
              <div>
                <strong>{t.label}</strong>
                <small>{t.hint}</small>
              </div>
            </li>
          ))}
        </ul>

        <p className="side-label">Sources</p>
        <ul className="source-list">
          <li><span>sales.db</span><small>220 deals · read-only</small></li>
          <li><span>Playbooks</span><small>5 internal documents</small></li>
        </ul>

        <div className="side-foot">
          <span className="status" /> Powered by Claude
        </div>
      </aside>

      <main className="main">
        <div className="mobile-bar">
          <span className="mark" aria-hidden="true" />
          <span>Sales Ops <i>Assistant</i></span>
          {started && <button onClick={() => setMessages([])} disabled={loading}>New</button>}
        </div>
        {!started ? (
          <section className="welcome">
            <h1>{greeting()}.<br /><em>What would you like to know?</em></h1>
            <p className="lede">Ask about pipeline and revenue, check a policy, or raise a request. Every answer shows how it was found.</p>
            <Composer value={input} onChange={setInput} onSubmit={onSubmit} loading={loading} large />
            <div className="suggestions">
              {SUGGESTIONS.map((s, i) => (
                <button key={s.q} className={`suggestion ${s.kind}`} style={{ animationDelay: `${0.2 + i * 0.06}s` }} onClick={() => send(s.q)}>
                  <span className="sdot" />{s.q}
                </button>
              ))}
            </div>
          </section>
        ) : (
          <>
            <div className="thread">
              {messages.map((m) =>
                m.role === "user" ? (
                  <div key={m.id} className="turn user"><p>{m.text}</p></div>
                ) : (
                  <div key={m.id} className={`turn assistant ${m.error ? "error" : ""}`}>
                    <span className="avatar" aria-hidden="true" />
                    <div className="body">
                      {m.result && (
                        <div className="meta">
                          {m.result.intents.map((i) => (
                            <span key={i} className={`intent ${i}`}><span className="tool-dot" />{INTENT_LABEL[i]}</span>
                          ))}
                          <span className="latency">{(m.result.latency_ms / 1000).toFixed(1)}s</span>
                        </div>
                      )}
                      {m.error ? <p className="error-text">{m.text}</p> : (
                        <div className="answer"><ReactMarkdown remarkPlugins={[remarkGfm]}>{m.text}</ReactMarkdown></div>
                      )}
                      {m.result && <Trace calls={m.result.trace} />}
                    </div>
                  </div>
                )
              )}
              {loading && <Thinking />}
              <div ref={endRef} />
            </div>
            <div className="dock">
              <Composer value={input} onChange={setInput} onSubmit={onSubmit} loading={loading} />
              <p className="fine">Answers come from sample company data. Check important numbers before sharing.</p>
            </div>
          </>
        )}
      </main>
    </div>
  );
}