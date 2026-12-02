import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from 'remark-gfm';
import './App.css'

const API="http://127.0.0.1:8000";

function getToken() {
  const fromHash=new URLSearchParams(window.location.hash.slice(1)).get('token');
  if (fromHash){
    localStorage.setItem('token',fromHash);
    window.history.replaceState(null,'',window.location.pathname);
    return fromHash;
  }
  return localStorage.getItem("token");
}

async function api(path,token,options={}){
  const res=await fetch(`${API}${path}`,{
    ...options,
    headers:{
      "Content-Type":"application/json",
      Authorization:`Bearer ${token}`,
    },
  });
  if (res.status==401) throw new Error("unauthorized");
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return res.json();
}

function formatTime(iso){
  return new Date(iso).toLocaleString([],{
    weekday:"short",
    day:'numeric',
    month:"short",
    hour:'2-digit',
    minute:'2-digit',
  });
}

export default function App(){
  const [token,setToken]=useState(getToken);
  const [messages, setMessages]=useState([]);
  const [events,setEvents]=useState([]);
  const [input, setInput] = useState("");
  const [sending,setSending]=useState(false);
  const bottomRef=useRef(null);

  function logout() {
    localStorage.removeItem("token");
    setToken(null);
    setMessages([]);
    setEvents([]);
  }
  async function loadEvents(){
    try{
      setEvents(await api("/events/",token));
    }catch(err){
      if(err.message=="unauthorized")logout();
    }
  }

  useEffect(()=>{
    if(token) loadEvents();
  },[token]);

  useEffect(()=>{
    bottomRef.current?.scrollIntoView({behaviour:'smooth'});
  },[messages]);

  async function send(e){
    e.preventDefault();
    const text=input.trim();
    if (!text || sending) return;
    setInput("");
    setMessages((m)=>[...m,{role:'user',text}]);
    setSending(true);
    try{
      const data = await api("/chat",token,{
        method:'POST',
        body: JSON.stringify({message:text}),
      });
      setMessages((m)=>[...m,{role:'assistant',text:data.reply}]);
      loadEvents();
    }catch(err){
      if(err.message=="unauthorized"){
        logout();
        return;
      }
      setMessages((m)=>[...m,{role:"assistant",text:"something went wrong try again"}])
    } finally{
      setSending(false);
    }
  }
  if(!token){
    return(
      <div className="login">
        <h1>AI calendar</h1>
        <p>Add and manage events by chatting</p>
       <a className="btn" href={`${API}/auth/login`}>Sign in with Google</a>
      </div>
    );
  }
   const upcoming = events.filter((e) => new Date(e.end_time) > new Date());

  return (
    <div className="app">
      <section className="chat">
        <div className="header">
          <span>AI Calendar</span>
          <button className="link" onClick={logout}>Sign out</button>
        </div>
        <div className="messages">
          {messages.length === 0 && (
            <div className="empty">
              Try: “Add dentist next Friday at 4pm”<br />
              “What’s on tomorrow?”<br />
              “Move the dentist to 5pm”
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
          {sending && <div className="msg assistant">Thinking…</div>}
          <div ref={bottomRef} />
        </div>
        <form className="input" onSubmit={send}>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Type a message…"
            disabled={sending}
          />
          <button className="btn" disabled={sending || !input.trim()}>Send</button>
        </form>
      </section>

      <aside className="side">
        <div className="header">Upcoming</div>
        <div className="events">
          {upcoming.length === 0 && <div className="empty">No upcoming events</div>}
          {upcoming.map((e) => (
            <div key={e.id} className="event">
              {e.title}
              <small>{formatTime(e.start_time)}</small>
            </div>
          ))}
        </div>
      </aside>
    </div>
  );
}
