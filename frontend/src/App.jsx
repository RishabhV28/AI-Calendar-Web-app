import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import "./App.css";

// Use 127.0.0.1 (not localhost) so it matches the Google redirect URI and the login cookie.
const API = "http://127.0.0.1:8000";

const EXAMPLES = [
  "Add gym tomorrow at 7am",
  "What's on tomorrow?",
  "Add team lunch on Friday at 1pm",
];

function getToken() {
  const fromHash = new URLSearchParams(window.location.hash.slice(1)).get("token");
  if (fromHash) {
    localStorage.setItem("token", fromHash);
    window.history.replaceState(null, "", window.location.pathname); // remove the token from the URL
    return fromHash;
  }
  return localStorage.getItem("token");
}

async function api(path, token, options = {}) {
  const res = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
  });
  if (res.status === 401) throw new Error("unauthorized");
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return res.json();
}

const clock = (iso) =>
  new Date(iso).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });

function dayLabel(iso) {
  const d = new Date(iso);
  const today = new Date();
  const tomorrow = new Date();
  tomorrow.setDate(today.getDate() + 1);
  if (d.toDateString() === today.toDateString()) return "Today";
  if (d.toDateString() === tomorrow.toDateString()) return "Tomorrow";
  return d.toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" });
}

// Events arrive sorted by start time, so consecutive events on the same day group together.
function groupByDay(events) {
  const groups = [];
  for (const e of events) {
    const key = new Date(e.start_time).toDateString();
    let group = groups[groups.length - 1];
    if (!group || group.key !== key) {
      group = { key, label: dayLabel(e.start_time), items: [] };
      groups.push(group);
    }
    group.items.push(e);
  }
  return groups;
}

function overlaps(event, all) {
  const start = new Date(event.start_time);
  const end = new Date(event.end_time);
  return all.some(
    (other) =>
      other.id !== event.id &&
      new Date(other.start_time) < end &&
      new Date(other.end_time) > start
  );
}

export default function App() {
  const [token, setToken] = useState(getToken);
  const [messages, setMessages] = useState([]);
  const [events, setEvents] = useState([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef(null);

  function logout() {
    localStorage.removeItem("token");
    setToken(null);
    setMessages([]);
    setEvents([]);
  }

  async function loadEvents() {
    try {
      const data = await api("/events/", token);
      setEvents(Array.isArray(data) ? data : []);
    } catch (err) {
      if (err.message === "unauthorized") logout();
    }
  }

  useEffect(() => {
    if (token) loadEvents();
  }, [token]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  async function sendMessage(text) {
    const clean = text.trim();
    if (!clean || sending) return;
    setMessages((m) => [...m, { role: "user", text: clean }]);
    setSending(true);
    try {
      const data = await api("/chat", token, {
        method: "POST",
        body: JSON.stringify({ message: clean }),
      });
      setMessages((m) => [...m, { role: "assistant", text: data.reply }]);
      loadEvents(); // refresh the agenda after every message
    } catch (err) {
      if (err.message === "unauthorized") {
        logout();
        return;
      }
      setMessages((m) => [
        ...m,
        { role: "assistant", text: "That didn't go through. Check that the server is running, then try again." },
      ]);
    } finally {
      setSending(false);
    }
  }

  function onSubmit(e) {
    e.preventDefault();
    const text = input;
    setInput("");
    sendMessage(text);
  }

  if (!token) {
    return (
      <div className="login">
        <div>
          <h1>Tell cally what's coming up.</h1>
          <p>
            Type something like “dentist next Friday at 4pm” and it lands on your
            schedule. Move or delete events the same way.
          </p>
          <a className="btn" href={`${API}/auth/login`}>Sign in with Google</a>
        </div>
        <div className="demo" aria-hidden="true">
          <div className="msg user">Dentist next Friday at 4pm</div>
          <div className="msg assistant">
            <p>Done. Dentist is on your calendar for Friday, 16:00 to 17:00.</p>
          </div>
          <div className="slot">
            <div className="when">16:00<small>17:00</small></div>
            <div className="what"><div className="title">Dentist</div></div>
          </div>
        </div>
      </div>
    );
  }

  const upcoming = events.filter((e) => new Date(e.end_time) > new Date());
  const groups = groupByDay(upcoming);

  return (
    <div className="shell">
      <main className="chat-pane">
        <header className="topbar">
          <span className="brand">Cally</span>
          <button className="link" onClick={logout}>Sign out</button>
        </header>

        <div className="messages">
          <div className="thread">
            {messages.length === 0 && (
              <div className="welcome">
                <h2>What's coming up?</h2>
                <p>Ask about your schedule or tell it what to add. Try one of these.</p>
                <div className="chips">
                  {EXAMPLES.map((text) => (
                    <button
                      key={text}
                      className="chip"
                      onClick={() => sendMessage(text)}
                      disabled={sending}
                    >
                      {text}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m, i) => (
              <div key={i} className={`msg ${m.role}`}>
                {m.role === "assistant" ? (
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.text}</ReactMarkdown>
                ) : (
                  m.text
                )}
              </div>
            ))}

            {sending && (
              <div className="typing" role="status" aria-label="Assistant is replying">
                <span /><span /><span />
              </div>
            )}
            <div ref={bottomRef} />
          </div>
        </div>

        <div className="composer">
          <form onSubmit={onSubmit}>
            <input
              aria-label="Message"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Add, move or delete an event"
              disabled={sending}
            />
            <button className="send" disabled={sending || !input.trim()}>Send</button>
          </form>
        </div>
      </main>

      <aside className="agenda">
        <h2>Coming up</h2>
        {upcoming.length === 0 ? (
          <p className="hint">
            Nothing scheduled yet. Ask the assistant to add an event and it will show up here.
          </p>
        ) : (
          <p className="sub">
            {upcoming.length} {upcoming.length === 1 ? "event" : "events"}
          </p>
        )}

        {groups.map((group) => (
          <section className="day" key={group.key}>
            <h3>{group.label}</h3>
            {group.items.map((e) => {
              const clash = overlaps(e, upcoming);
              return (
                <div key={e.id} className={`slot${clash ? " clash" : ""}`}>
                  <div className="when">
                    {clock(e.start_time)}
                    <small>{clock(e.end_time)}</small>
                  </div>
                  <div className="what">
                    <div className="title">{e.title}</div>
                    {clash && <div className="note">Overlaps another event</div>}
                  </div>
                </div>
              );
            })}
          </section>
        ))}
      </aside>
    </div>
  );
}