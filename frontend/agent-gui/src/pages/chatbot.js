// import React, { useState, useEffect, useRef } from "react";
// import { marked } from "marked";
// import DOMPurify from "dompurify";
// import { AIChatInput } from "../components/ui/ai-chat-input";
// import { TextShimmer } from "../components/ui/text-shimmer";
// import logo from "../components/images/logo.png";
// import { CheckCircle2Icon, XCircleIcon, LogOutIcon, ZapIcon } from "lucide-react";
// import { GoogleLogin } from "@react-oauth/google";

// const BASE_URL = "http://127.0.0.1:8000";

// export default function Chatbot() {
//   const [user, setUser] = useState(null);
//   const [messages, setMessages] = useState([
//     {
//       text: "Hi there! 👋 Welcome to Echo Beta. Give me any task like sending an email, checking unread emails, creating a calendar event, or replying to one.",
//       type: "incoming",
//     },
//   ]);
//   const [isTyping, setIsTyping] = useState(false);
//   const [displayedText, setDisplayedText] = useState("");
//   const [toolStatus, setToolStatus] = useState([]);
//   const chatboxRef = useRef(null);

//   const scrollToBottom = () => {
//     chatboxRef.current?.scrollTo({ top: chatboxRef.current.scrollHeight, behavior: "smooth" });
//   };

//   useEffect(() => {
//     scrollToBottom();
//   }, [messages, displayedText, toolStatus, isTyping]);

//   const handleGoogleSuccess = async (credentialResponse) => {
//     try {
//       const res = await fetch(`${BASE_URL}/login`, {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({ id_token: credentialResponse.credential }),
//       });
//       const data = await res.json();
//       if (res.ok) setUser({ email: data.email, name: data.name });
//       else alert("Login failed: " + data.error);
//     } catch (e) { alert("Login error: " + e.message); }
//   };

//   const handleLogout = async () => {
//     try {
//       await fetch(`${BASE_URL}/logout`, {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({ user_email: user.email }),
//       });
//     } catch (_) {}
//     setUser(null);
//     setMessages([{ text: "Hi there! 👋 Welcome to Echo Beta. Give me any task like sending an email, checking unread emails, creating a calendar event, or replying to one.", type: "incoming" }]);
//   };

//   const typeWriterEffect = (text, onFinish) => {
//     let index = 0;
//     setDisplayedText("");
//     const interval = setInterval(() => {
//       setDisplayedText((prev) => prev + text[index]);
//       index++;
//       if (index === text.length) { clearInterval(interval); onFinish(); }
//     }, 18);
//   };

//   const formatResponse = (response) => {
//     if (!response) return "No response from server.";
//     if (typeof response === "string") return response;
//     let out = "";
//     if (response.briefing) out += `${response.briefing}\n\n`;
//     if (response.needs_action_today?.length) {
//       out += `**🔴 Needs action today (${response.needs_action_today.length})**\n`;
//       response.needs_action_today.forEach((e) => {
//         out += `- **${e.subject}** from ${e.from}\n  ${e.action}${e.has_draft ? " _(draft ready)_" : ""}\n`;
//       });
//       out += "\n";
//     }
//     if (response.fyi_this_week?.length) {
//       out += `**🟡 FYI this week (${response.fyi_this_week.length})**\n`;
//       response.fyi_this_week.forEach((e) => { out += `- **${e.subject}** from ${e.from} — ${e.summary}\n`; });
//       out += "\n";
//     }
//     if (response.calendar_proposals?.length) {
//       out += `**📅 Meeting requests (${response.calendar_proposals.length})**\n`;
//       response.calendar_proposals.forEach((p) => {
//         out += `- ${p.proposed_summary} on ${p.proposed_date || "TBD"}${p.conflict ? " ⚠️ conflict" : ""}\n`;
//       });
//       out += "\n";
//     }
//     if (response.ignored?.length) out += `_${response.ignored.length} emails ignored (newsletters/automated)_\n`;
//     return out.trim();
//   };

//   const sendMessage = async (userMsg) => {
//     if (!userMsg.trim()) return;
//     if (!user) { setMessages((msgs) => [...msgs, { text: "Please sign in with Google first.", type: "incoming" }]); return; }
//     setMessages((msgs) => [...msgs, { text: userMsg, type: "outgoing" }]);
//     setIsTyping(true);
//     setToolStatus([]);
//     try {
//       const res = await fetch(`${BASE_URL}/chat`, {
//         method: "POST",
//         headers: { "Content-Type": "application/json" },
//         body: JSON.stringify({ message: userMsg, user_email: user.email, user_name: user.name }),
//       });
//       const data = await res.json();
//       if (data.steps?.length) {
//         setToolStatus(data.steps.map((s) => ({ tool: `${s.agent}: ${s.action}`, done: true, status: s.status })));
//       }
//       const reply = formatResponse(data.response) || "No response from server.";
//       typeWriterEffect(reply, () => {
//         setMessages((msgs) => [...msgs, { text: reply, type: "incoming" }]);
//         setDisplayedText("");
//         setIsTyping(false);
//       });
//     } catch {
//       setMessages((msgs) => [...msgs, { text: "Error communicating with server.", type: "incoming" }]);
//       setIsTyping(false);
//     }
//   };

//   const loadingTexts = ["Thinking...", "Checking your inbox...", "Generating response...", "Summoning AI magic..."];

//   // ── Login screen ──────────────────────────────────────────────────
//   if (!user) {
//     return (
//       <div style={{
//         minHeight: "100vh",
//         background: "#0d0d1a",
//         display: "flex",
//         flexDirection: "column",
//         alignItems: "center",
//         justifyContent: "center",
//         gap: "28px",
//         fontFamily: "'Inter', -apple-system, sans-serif",
//         position: "relative",
//         overflow: "hidden",
//       }}>
//         {/* Background orbs */}
//         <div style={{ position: "absolute", width: 500, height: 500, borderRadius: "50%", background: "radial-gradient(circle, rgba(99,102,241,0.12) 0%, transparent 65%)", top: "10%", left: "50%", transform: "translateX(-50%)", pointerEvents: "none" }} />
//         <div style={{ position: "absolute", width: 300, height: 300, borderRadius: "50%", background: "radial-gradient(circle, rgba(139,92,246,0.08) 0%, transparent 65%)", bottom: "15%", right: "20%", pointerEvents: "none" }} />

//         <div style={{ position: "relative", display: "flex", flexDirection: "column", alignItems: "center", gap: "22px" }}>
//           {/* Logo ring */}
//           <div style={{ position: "relative" }}>
//             <div style={{ width: 92, height: 92, borderRadius: "50%", padding: 3, background: "linear-gradient(135deg, #6366f1, #8b5cf6, #a78bfa)" }}>
//               <img src={logo} alt="Echo" style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover", display: "block", background: "#0d0d1a" }} />
//             </div>
//             {/* Pulse ring */}
//             <div style={{ position: "absolute", inset: -6, borderRadius: "50%", border: "1px solid rgba(99,102,241,0.25)", animation: "pulse 2.5s ease-in-out infinite" }} />
//           </div>

//           {/* Title */}
//           <div style={{ textAlign: "center" }}>
//             <h1 style={{
//               margin: 0,
//               fontSize: "48px",
//               fontWeight: 700,
//               letterSpacing: "-0.04em",
//               background: "linear-gradient(135deg, #e0e7ff 0%, #a5b4fc 50%, #818cf8 100%)",
//               WebkitBackgroundClip: "text",
//               WebkitTextFillColor: "transparent",
//               lineHeight: 1.1,
//             }}>Echo</h1>
//             <p style={{ margin: "8px 0 0", fontSize: "13px", color: "#475569", letterSpacing: "0.08em", textTransform: "uppercase", fontWeight: 500 }}>
//               AI Email Assistant
//             </p>
//           </div>

//           {/* Feature pills */}
//           <div style={{ display: "flex", gap: "10px", flexWrap: "wrap", justifyContent: "center" }}>
//             {["Inbox triage", "Smart drafts", "Calendar sync"].map((f) => (
//               <span key={f} style={{
//                 fontSize: "11.5px",
//                 padding: "4px 12px",
//                 borderRadius: "20px",
//                 border: "1px solid rgba(99,102,241,0.25)",
//                 background: "rgba(99,102,241,0.08)",
//                 color: "#a5b4fc",
//                 fontWeight: 500,
//               }}>{f}</span>
//             ))}
//           </div>

//           {/* Login card */}
//           <div style={{
//             marginTop: "8px",
//             padding: "24px 32px",
//             borderRadius: "20px",
//             border: "1px solid rgba(255,255,255,0.07)",
//             background: "rgba(255,255,255,0.02)",
//             backdropFilter: "blur(20px)",
//             display: "flex",
//             flexDirection: "column",
//             alignItems: "center",
//             gap: "14px",
//           }}>
//             <p style={{ margin: 0, fontSize: "13px", color: "#64748b", textAlign: "center" }}>
//               Sign in to access your inbox
//             </p>
//             <GoogleLogin
//               onSuccess={handleGoogleSuccess}
//               onError={() => alert("Google login failed")}
//               theme="filled_black"
//               shape="pill"
//               size="large"
//             />
//           </div>
//         </div>
//       </div>
//     );
//   }

//   // ── Main chat UI ──────────────────────────────────────────────────
//   return (
//     <div style={{
//       minHeight: "100vh",
//       background: "#0d0d1a",
//       fontFamily: "'Inter', -apple-system, sans-serif",
//       color: "#e2e8f0",
//       display: "flex",
//       flexDirection: "column",
//     }}>

//       {/* Header */}
//       <header style={{
//         position: "fixed",
//         top: 0, left: 0, right: 0,
//         zIndex: 100,
//         height: "56px",
//         display: "flex",
//         alignItems: "center",
//         justifyContent: "space-between",
//         padding: "0 20px",
//         borderBottom: "1px solid rgba(255,255,255,0.06)",
//         background: "rgba(13,13,26,0.92)",
//         backdropFilter: "blur(20px)",
//       }}>
//         <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
//           <div style={{ width: 30, height: 30, borderRadius: "50%", padding: 2, background: "linear-gradient(135deg, #6366f1, #8b5cf6)", flexShrink: 0 }}>
//             <img src={logo} alt="Echo" style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover", display: "block" }} />
//           </div>
//           <span style={{
//             fontSize: "16px",
//             fontWeight: 700,
//             letterSpacing: "-0.02em",
//             background: "linear-gradient(135deg, #e0e7ff, #a5b4fc)",
//             WebkitBackgroundClip: "text",
//             WebkitTextFillColor: "transparent",
//           }}>Echo</span>
//           <span style={{
//             fontSize: "9.5px",
//             fontWeight: 600,
//             padding: "2px 7px",
//             borderRadius: "20px",
//             background: "rgba(99,102,241,0.18)",
//             color: "#a5b4fc",
//             border: "1px solid rgba(99,102,241,0.28)",
//             letterSpacing: "0.06em",
//             textTransform: "uppercase",
//           }}>Beta</span>
//         </div>

//         <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
//           <div style={{
//             width: 28, height: 28, borderRadius: "50%",
//             background: "linear-gradient(135deg, #4f46e5, #7c3aed)",
//             display: "flex", alignItems: "center", justifyContent: "center",
//             fontSize: "11px", fontWeight: 700, color: "#e0e7ff", flexShrink: 0,
//           }}>
//             {user.name?.[0]?.toUpperCase() || "U"}
//           </div>
//           <span style={{ fontSize: "13px", color: "#64748b", fontWeight: 500 }}>{user.name}</span>
//           <button
//             onClick={handleLogout}
//             style={{
//               display: "flex", alignItems: "center", gap: "5px",
//               padding: "5px 11px", borderRadius: "8px",
//               border: "1px solid rgba(255,255,255,0.1)",
//               background: "transparent", color: "#64748b",
//               fontSize: "12px", cursor: "pointer",
//               fontFamily: "inherit", transition: "all 0.15s",
//             }}
//             onMouseEnter={e => { e.currentTarget.style.color = "#94a3b8"; e.currentTarget.style.borderColor = "rgba(255,255,255,0.2)"; }}
//             onMouseLeave={e => { e.currentTarget.style.color = "#64748b"; e.currentTarget.style.borderColor = "rgba(255,255,255,0.1)"; }}
//           >
//             <LogOutIcon style={{ width: 11, height: 11 }} />
//             Logout
//           </button>
//         </div>
//       </header>

//       {/* Messages area */}
//       <div style={{ flex: 1, display: "flex", flexDirection: "column", maxWidth: "740px", width: "100%", margin: "0 auto", paddingTop: "56px", paddingBottom: "88px", boxSizing: "border-box" }}>
//         <ul
//           ref={chatboxRef}
//           style={{
//             flex: 1, overflowY: "auto",
//             padding: "28px 20px 16px",
//             display: "flex", flexDirection: "column", gap: "12px",
//             listStyle: "none", margin: 0,
//             scrollbarWidth: "thin",
//             scrollbarColor: "rgba(99,102,241,0.2) transparent",
//           }}
//         >
//           {messages.map((msg, i) => (
//             <li key={i} style={{
//               display: "flex",
//               justifyContent: msg.type === "outgoing" ? "flex-end" : "flex-start",
//               alignItems: "flex-end",
//               gap: "8px",
//               listStyle: "none",
//               animation: "msgIn 0.22s ease-out",
//             }}>
//               {msg.type === "incoming" && (
//                 <div style={{ width: 28, height: 28, borderRadius: "50%", padding: 2, background: "linear-gradient(135deg, #6366f1, #8b5cf6)", flexShrink: 0, marginBottom: "2px" }}>
//                   <img src={logo} alt="Bot" style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover", display: "block" }} />
//                 </div>
//               )}
//               <div
//                 style={{
//                   padding: "10px 15px",
//                   borderRadius: msg.type === "outgoing" ? "18px 18px 5px 18px" : "18px 18px 18px 5px",
//                   maxWidth: "76%",
//                   fontSize: "14.5px",
//                   lineHeight: "1.65",
//                   wordBreak: "break-word",
//                   background: msg.type === "outgoing"
//                     ? "linear-gradient(135deg, #6366f1, #4f46e5)"
//                     : "rgba(255,255,255,0.055)",
//                   color: msg.type === "outgoing" ? "#fff" : "#dde4f0",
//                   border: msg.type === "incoming" ? "1px solid rgba(255,255,255,0.07)" : "none",
//                   boxShadow: msg.type === "outgoing" ? "0 2px 12px rgba(99,102,241,0.3)" : "none",
//                 }}
//                 dangerouslySetInnerHTML={{
//                   __html: DOMPurify.sanitize(marked.parse(msg.text, { breaks: true }).replace(/<\/?p>/g, "")),
//                 }}
//               />
//             </li>
//           ))}

//           {/* Tool status chips */}
//           {toolStatus.length > 0 && (
//             <li style={{ listStyle: "none", paddingLeft: "36px", animation: "msgIn 0.22s ease-out" }}>
//               <div style={{ display: "flex", alignItems: "center", gap: "5px", marginBottom: "8px", color: "#3f4a5e", fontSize: "10.5px", fontWeight: 600, letterSpacing: "0.07em", textTransform: "uppercase" }}>
//                 <ZapIcon style={{ width: 10, height: 10 }} />
//                 Agent steps
//               </div>
//               <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
//                 {toolStatus.map((item, idx) => (
//                   <div key={idx} style={{
//                     display: "inline-flex", alignItems: "center", gap: "5px",
//                     padding: "3px 10px", borderRadius: "20px",
//                     fontSize: "11px",
//                     fontFamily: "'SF Mono', 'Fira Code', 'Cascadia Code', monospace",
//                     fontWeight: 500,
//                     border: item.status === "error" ? "1px solid rgba(239,68,68,0.3)" : "1px solid rgba(99,102,241,0.28)",
//                     background: item.status === "error" ? "rgba(239,68,68,0.07)" : "rgba(99,102,241,0.07)",
//                     color: item.status === "error" ? "#f87171" : "#8b9cf7",
//                   }}>
//                     {item.status === "error"
//                       ? <XCircleIcon style={{ width: 10, height: 10, flexShrink: 0 }} />
//                       : <CheckCircle2Icon style={{ width: 10, height: 10, flexShrink: 0 }} />
//                     }
//                     {item.tool}
//                   </div>
//                 ))}
//               </div>
//             </li>
//           )}

//           {/* Typewriter bubble */}
//           {displayedText && (
//             <li style={{ display: "flex", justifyContent: "flex-start", alignItems: "flex-end", gap: "8px", listStyle: "none" }}>
//               <div style={{ width: 28, height: 28, borderRadius: "50%", padding: 2, background: "linear-gradient(135deg, #6366f1, #8b5cf6)", flexShrink: 0, marginBottom: "2px" }}>
//                 <img src={logo} alt="Bot" style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover", display: "block" }} />
//               </div>
//               <div
//                 style={{
//                   padding: "10px 15px", borderRadius: "18px 18px 18px 5px",
//                   maxWidth: "76%", fontSize: "14.5px", lineHeight: "1.65", wordBreak: "break-word",
//                   background: "rgba(255,255,255,0.055)", color: "#dde4f0",
//                   border: "1px solid rgba(255,255,255,0.07)",
//                 }}
//                 dangerouslySetInnerHTML={{
//                   __html: DOMPurify.sanitize(marked.parse(displayedText, { breaks: true }).replace(/<\/?p>/g, "")),
//                 }}
//               />
//             </li>
//           )}

//           {/* Typing indicator */}
//           {isTyping && !displayedText && (
//             <li style={{ display: "flex", justifyContent: "flex-start", alignItems: "center", gap: "8px", listStyle: "none" }}>
//               <div style={{ width: 28, height: 28, borderRadius: "50%", padding: 2, background: "linear-gradient(135deg, #6366f1, #8b5cf6)", flexShrink: 0 }}>
//                 <img src={logo} alt="Bot" style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover", display: "block" }} />
//               </div>
//               <TextShimmer duration={1.2} className="font-mono text-sm" style={{ color: "#475569", fontSize: "13px" }}>
//                 {loadingTexts[Math.floor(Math.random() * loadingTexts.length)]}
//               </TextShimmer>
//             </li>
//           )}
//         </ul>
//       </div>

//       {/* Input bar */}
//       <div style={{
//         position: "fixed",
//         bottom: 0, left: 0, right: 0,
//         padding: "12px 20px 18px",
//         background: "rgba(13,13,26,0.95)",
//         backdropFilter: "blur(20px)",
//         borderTop: "1px solid rgba(255,255,255,0.05)",
//       }}>
//         <div style={{ maxWidth: "740px", margin: "0 auto" }}>
//           <AIChatInput onSend={sendMessage} />
//         </div>
//       </div>

//       <style>{`
//         @keyframes msgIn {
//           from { opacity: 0; transform: translateY(8px); }
//           to   { opacity: 1; transform: translateY(0); }
//         }
//         @keyframes pulse {
//           0%, 100% { opacity: 0.4; transform: scale(1); }
//           50%       { opacity: 0.8; transform: scale(1.04); }
//         }
//         ::-webkit-scrollbar { width: 4px; }
//         ::-webkit-scrollbar-track { background: transparent; }
//         ::-webkit-scrollbar-thumb { background: rgba(99,102,241,0.2); border-radius: 4px; }
//         ::-webkit-scrollbar-thumb:hover { background: rgba(99,102,241,0.35); }
//         a { color: #a5b4fc; }
//         strong { color: #c7d2fe; }
//         code { background: rgba(99,102,241,0.12); padding: 1px 5px; border-radius: 4px; font-size: 13px; color: #a5b4fc; }
//       `}</style>
//     </div>
//   );
// }


import React, { useState, useEffect, useRef, useCallback } from "react";
import { marked } from "marked";
import DOMPurify from "dompurify";
import { AIChatInput } from "../components/ui/ai-chat-input";
import { TextShimmer } from "../components/ui/text-shimmer";
import logo from "../components/images/logo.png";
import { CheckCircle2Icon, XCircleIcon, LogOutIcon, ZapIcon } from "lucide-react";
import { GoogleLogin } from "@react-oauth/google";

const BASE_URL = "http://127.0.0.1:8000";

// How fast characters are revealed — lower = faster (ms per character)
const TYPEWRITER_SPEED = 12;

export default function Chatbot() {
  const [user, setUser] = useState(null);
  const [messages, setMessages] = useState([
    {
      text: "Hi there! 👋 Welcome to Echo Beta. Give me any task like sending an email, checking unread emails, creating a calendar event, or replying to one.",
      type: "incoming",
    },
  ]);
  const [isTyping, setIsTyping] = useState(false);
  const [displayedText, setDisplayedText] = useState("");  // what's visible in the bubble
  const [toolStatus, setToolStatus] = useState([]);
  const chatboxRef = useRef(null);

  // Token queue — Ollama tokens land here, interval drains them char by char
  const tokenQueueRef = useRef([]);       // array of characters waiting to be shown
  const intervalRef = useRef(null);       // the drain interval
  const isStreamDoneRef = useRef(false);  // true once "done" event received
  const displayedRef = useRef("");        // mirrors displayedText without stale closure

  const scrollToBottom = () => {
    chatboxRef.current?.scrollTo({ top: chatboxRef.current.scrollHeight, behavior: "smooth" });
  };

  useEffect(() => { scrollToBottom(); }, [messages, displayedText, toolStatus, isTyping]);

  // ─── Typewriter drain ─────────────────────────────────────────────
  // Starts the interval that pops chars from the queue one by one.
  // When the queue is empty AND the stream is done, commits the message.

  const startDrain = useCallback(() => {
    if (intervalRef.current) return; // already running

    intervalRef.current = setInterval(() => {
      if (tokenQueueRef.current.length > 0) {
        const char = tokenQueueRef.current.shift();
        displayedRef.current += char;
        setDisplayedText(displayedRef.current);
      } else if (isStreamDoneRef.current) {
        // Queue empty + stream finished → commit
        clearInterval(intervalRef.current);
        intervalRef.current = null;

        const finalText = displayedRef.current;
        setMessages((msgs) => [...msgs, { text: finalText, type: "incoming" }]);
        setDisplayedText("");
        displayedRef.current = "";
        isStreamDoneRef.current = false;
      }
      // else: queue empty but stream still going — just wait
    }, TYPEWRITER_SPEED);
  }, []);

  const stopDrain = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  // Cleanup on unmount
  useEffect(() => () => stopDrain(), [stopDrain]);

  // ─── Auth ─────────────────────────────────────────────────────────

  const handleGoogleSuccess = async (credentialResponse) => {
    try {
      const res = await fetch(`${BASE_URL}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id_token: credentialResponse.credential }),
      });
      const data = await res.json();
      if (res.ok) setUser({ email: data.email, name: data.name });
      else alert("Login failed: " + data.error);
    } catch (e) { alert("Login error: " + e.message); }
  };

  const handleLogout = async () => {
    try {
      await fetch(`${BASE_URL}/logout`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_email: user.email }),
      });
    } catch (_) {}
    stopDrain();
    tokenQueueRef.current = [];
    displayedRef.current = "";
    isStreamDoneRef.current = false;
    setUser(null);
    setMessages([{ text: "Hi there! 👋 Welcome to Echo Beta. Give me any task like sending an email, checking unread emails, creating a calendar event, or replying to one.", type: "incoming" }]);
  };

  // ─── Send + stream ────────────────────────────────────────────────

  const sendMessage = async (userMsg) => {
    if (!userMsg.trim()) return;
    if (!user) {
      setMessages((msgs) => [...msgs, { text: "Please sign in with Google first.", type: "incoming" }]);
      return;
    }

    // Reset state
    stopDrain();
    tokenQueueRef.current = [];
    displayedRef.current = "";
    isStreamDoneRef.current = false;
    setDisplayedText("");
    setToolStatus([]);
    setIsTyping(true);

    setMessages((msgs) => [...msgs, { text: userMsg, type: "outgoing" }]);

    try {
      const res = await fetch(`${BASE_URL}/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMsg, user_email: user.email, user_name: user.name }),
      });

      if (!res.ok) throw new Error(`Server error ${res.status}`);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop();

        for (const event of events) {
          const line = event.trim();
          if (!line.startsWith("data: ")) continue;

          try {
            const parsed = JSON.parse(line.slice(6));

            if (parsed.type === "steps") {
              setToolStatus(parsed.steps.map((s) => ({
                tool: `${s.agent}: ${s.action}`,
                done: true,
                status: s.status,
              })));
              setIsTyping(false);
              // Start drain as soon as we know tokens are coming
              startDrain();
            }

            else if (parsed.type === "token") {
              // Push every character of the token into the queue
              for (const char of parsed.text) {
                tokenQueueRef.current.push(char);
              }
              // Start drain if somehow not started yet
              startDrain();
            }

            else if (parsed.type === "done") {
              // Signal drain to commit once queue empties
              isStreamDoneRef.current = true;
            }

            else if (parsed.type === "error") {
              stopDrain();
              tokenQueueRef.current = [];
              displayedRef.current = "";
              setDisplayedText("");
              setMessages((msgs) => [...msgs, { text: `Error: ${parsed.message}`, type: "incoming" }]);
              setIsTyping(false);
            }

          } catch (_) {}
        }
      }

      // Reader finished — mark stream done in case "done" event was missed
      isStreamDoneRef.current = true;

    } catch (e) {
      stopDrain();
      tokenQueueRef.current = [];
      displayedRef.current = "";
      setDisplayedText("");
      setMessages((msgs) => [...msgs, { text: "Error communicating with server.", type: "incoming" }]);
      setIsTyping(false);
    }
  };

  // ─── Render helpers ───────────────────────────────────────────────

  const renderMarkdown = (text) =>
    DOMPurify.sanitize(marked.parse(text, { breaks: true }).replace(/<\/?p>/g, ""));

  const loadingTextRef = useRef(
    ["Routing request...", "Checking your inbox...", "Thinking...", "Summoning AI magic..."][
      Math.floor(Math.random() * 4)
    ]
  );

  // ─── Login screen ─────────────────────────────────────────────────

  if (!user) {
    return (
      <div style={{ minHeight: "100vh", background: "#0d0d1a", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: "28px", fontFamily: "'Inter', -apple-system, sans-serif", position: "relative", overflow: "hidden" }}>
        <div style={{ position: "absolute", width: 500, height: 500, borderRadius: "50%", background: "radial-gradient(circle, rgba(99,102,241,0.12) 0%, transparent 65%)", top: "10%", left: "50%", transform: "translateX(-50%)", pointerEvents: "none" }} />
        <div style={{ position: "absolute", width: 300, height: 300, borderRadius: "50%", background: "radial-gradient(circle, rgba(139,92,246,0.08) 0%, transparent 65%)", bottom: "15%", right: "20%", pointerEvents: "none" }} />
        <div style={{ position: "relative", display: "flex", flexDirection: "column", alignItems: "center", gap: "22px" }}>
          <div style={{ position: "relative" }}>
            <div style={{ width: 92, height: 92, borderRadius: "50%", padding: 3, background: "linear-gradient(135deg, #6366f1, #8b5cf6, #a78bfa)" }}>
              <img src={logo} alt="Echo" style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover", display: "block", background: "#0d0d1a" }} />
            </div>
            <div style={{ position: "absolute", inset: -6, borderRadius: "50%", border: "1px solid rgba(99,102,241,0.25)", animation: "pulse 2.5s ease-in-out infinite" }} />
          </div>
          <div style={{ textAlign: "center" }}>
            <h1 style={{ margin: 0, fontSize: "48px", fontWeight: 700, letterSpacing: "-0.04em", background: "linear-gradient(135deg, #e0e7ff 0%, #a5b4fc 50%, #818cf8 100%)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent", lineHeight: 1.1 }}>Echo</h1>
            <p style={{ margin: "8px 0 0", fontSize: "13px", color: "#475569", letterSpacing: "0.08em", textTransform: "uppercase", fontWeight: 500 }}>AI Email Assistant</p>
          </div>
          <div style={{ display: "flex", gap: "10px", flexWrap: "wrap", justifyContent: "center" }}>
            {["Inbox triage", "Smart drafts", "Calendar sync"].map((f) => (
              <span key={f} style={{ fontSize: "11.5px", padding: "4px 12px", borderRadius: "20px", border: "1px solid rgba(99,102,241,0.25)", background: "rgba(99,102,241,0.08)", color: "#a5b4fc", fontWeight: 500 }}>{f}</span>
            ))}
          </div>
          <div style={{ marginTop: "8px", padding: "24px 32px", borderRadius: "20px", border: "1px solid rgba(255,255,255,0.07)", background: "rgba(255,255,255,0.02)", backdropFilter: "blur(20px)", display: "flex", flexDirection: "column", alignItems: "center", gap: "14px" }}>
            <p style={{ margin: 0, fontSize: "13px", color: "#64748b" }}>Sign in to access your inbox</p>
            <GoogleLogin onSuccess={handleGoogleSuccess} onError={() => alert("Google login failed")} theme="filled_black" shape="pill" size="large" />
          </div>
        </div>
      </div>
    );
  }

  // ─── Main chat UI ─────────────────────────────────────────────────

  return (
    <div style={{ minHeight: "100vh", background: "#0d0d1a", fontFamily: "'Inter', -apple-system, sans-serif", color: "#e2e8f0", display: "flex", flexDirection: "column" }}>

      {/* Header */}
      <header style={{ position: "fixed", top: 0, left: 0, right: 0, zIndex: 100, height: "56px", display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 20px", borderBottom: "1px solid rgba(255,255,255,0.06)", background: "rgba(13,13,26,0.92)", backdropFilter: "blur(20px)" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <div style={{ width: 30, height: 30, borderRadius: "50%", padding: 2, background: "linear-gradient(135deg, #6366f1, #8b5cf6)", flexShrink: 0 }}>
            <img src={logo} alt="Echo" style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover", display: "block" }} />
          </div>
          <span style={{ fontSize: "16px", fontWeight: 700, letterSpacing: "-0.02em", background: "linear-gradient(135deg, #e0e7ff, #a5b4fc)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }}>Echo</span>
          <span style={{ fontSize: "9.5px", fontWeight: 600, padding: "2px 7px", borderRadius: "20px", background: "rgba(99,102,241,0.18)", color: "#a5b4fc", border: "1px solid rgba(99,102,241,0.28)", letterSpacing: "0.06em", textTransform: "uppercase" }}>Beta</span>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
          <div style={{ width: 28, height: 28, borderRadius: "50%", background: "linear-gradient(135deg, #4f46e5, #7c3aed)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: "11px", fontWeight: 700, color: "#e0e7ff", flexShrink: 0 }}>
            {user.name?.[0]?.toUpperCase() || "U"}
          </div>
          <span style={{ fontSize: "13px", color: "#64748b", fontWeight: 500 }}>{user.name}</span>
          <button onClick={handleLogout}
            style={{ display: "flex", alignItems: "center", gap: "5px", padding: "5px 11px", borderRadius: "8px", border: "1px solid rgba(255,255,255,0.1)", background: "transparent", color: "#64748b", fontSize: "12px", cursor: "pointer", fontFamily: "inherit" }}
            onMouseEnter={e => { e.currentTarget.style.color = "#94a3b8"; e.currentTarget.style.borderColor = "rgba(255,255,255,0.2)"; }}
            onMouseLeave={e => { e.currentTarget.style.color = "#64748b"; e.currentTarget.style.borderColor = "rgba(255,255,255,0.1)"; }}
          >
            <LogOutIcon style={{ width: 11, height: 11 }} />
            Logout
          </button>
        </div>
      </header>

      {/* Messages */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", maxWidth: "740px", width: "100%", margin: "0 auto", paddingTop: "56px", paddingBottom: "88px", boxSizing: "border-box" }}>
        <ul ref={chatboxRef} style={{ flex: 1, overflowY: "auto", padding: "28px 20px 16px", display: "flex", flexDirection: "column", gap: "12px", listStyle: "none", margin: 0, scrollbarWidth: "thin", scrollbarColor: "rgba(99,102,241,0.2) transparent" }}>

          {messages.map((msg, i) => (
            <li key={i} style={{ display: "flex", justifyContent: msg.type === "outgoing" ? "flex-end" : "flex-start", alignItems: "flex-end", gap: "8px", listStyle: "none", animation: "msgIn 0.22s ease-out" }}>
              {msg.type === "incoming" && (
                <div style={{ width: 28, height: 28, borderRadius: "50%", padding: 2, background: "linear-gradient(135deg, #6366f1, #8b5cf6)", flexShrink: 0, marginBottom: "2px" }}>
                  <img src={logo} alt="Bot" style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover", display: "block" }} />
                </div>
              )}
              <div
                style={{
                  padding: "10px 15px",
                  borderRadius: msg.type === "outgoing" ? "18px 18px 5px 18px" : "18px 18px 18px 5px",
                  maxWidth: "76%", fontSize: "14.5px", lineHeight: "1.65", wordBreak: "break-word",
                  background: msg.type === "outgoing" ? "linear-gradient(135deg, #6366f1, #4f46e5)" : "rgba(255,255,255,0.055)",
                  color: msg.type === "outgoing" ? "#fff" : "#dde4f0",
                  border: msg.type === "incoming" ? "1px solid rgba(255,255,255,0.07)" : "none",
                  boxShadow: msg.type === "outgoing" ? "0 2px 12px rgba(99,102,241,0.3)" : "none",
                }}
                dangerouslySetInnerHTML={{ __html: renderMarkdown(msg.text) }}
              />
            </li>
          ))}

          {/* Tool chips */}
          {toolStatus.length > 0 && (
            <li style={{ listStyle: "none", paddingLeft: "36px", animation: "msgIn 0.22s ease-out" }}>
              <div style={{ display: "flex", alignItems: "center", gap: "5px", marginBottom: "8px", color: "#3f4a5e", fontSize: "10.5px", fontWeight: 600, letterSpacing: "0.07em", textTransform: "uppercase" }}>
                <ZapIcon style={{ width: 10, height: 10 }} />
                Agent steps
              </div>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
                {toolStatus.map((item, idx) => (
                  <div key={idx} style={{
                    display: "inline-flex", alignItems: "center", gap: "5px",
                    padding: "3px 10px", borderRadius: "20px",
                    fontSize: "11px", fontFamily: "'SF Mono', 'Fira Code', monospace", fontWeight: 500,
                    border: item.status === "error" ? "1px solid rgba(239,68,68,0.3)" : "1px solid rgba(99,102,241,0.28)",
                    background: item.status === "error" ? "rgba(239,68,68,0.07)" : "rgba(99,102,241,0.07)",
                    color: item.status === "error" ? "#f87171" : "#8b9cf7",
                  }}>
                    {item.status === "error" ? <XCircleIcon style={{ width: 10, height: 10 }} /> : <CheckCircle2Icon style={{ width: 10, height: 10 }} />}
                    {item.tool}
                  </div>
                ))}
              </div>
            </li>
          )}

          {/* Live typewriter bubble */}
          {displayedText && (
            <li style={{ display: "flex", justifyContent: "flex-start", alignItems: "flex-end", gap: "8px", listStyle: "none" }}>
              <div style={{ width: 28, height: 28, borderRadius: "50%", padding: 2, background: "linear-gradient(135deg, #6366f1, #8b5cf6)", flexShrink: 0, marginBottom: "2px" }}>
                <img src={logo} alt="Bot" style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover", display: "block" }} />
              </div>
              <div
                style={{
                  padding: "10px 15px", borderRadius: "18px 18px 18px 5px",
                  maxWidth: "76%", fontSize: "14.5px", lineHeight: "1.65", wordBreak: "break-word",
                  background: "rgba(255,255,255,0.055)", color: "#dde4f0",
                  border: "1px solid rgba(255,255,255,0.07)",
                }}
                dangerouslySetInnerHTML={{
                  __html: renderMarkdown(displayedText) + '<span style="display:inline-block;width:2px;height:1em;background:#a5b4fc;margin-left:1px;vertical-align:text-bottom;animation:blink 0.8s step-end infinite;border-radius:1px;"></span>'
                }}
              />
            </li>
          )}

          {/* Loading shimmer — while pipeline runs before tokens start */}
          {isTyping && !displayedText && (
            <li style={{ display: "flex", justifyContent: "flex-start", alignItems: "center", gap: "8px", listStyle: "none" }}>
              <div style={{ width: 28, height: 28, borderRadius: "50%", padding: 2, background: "linear-gradient(135deg, #6366f1, #8b5cf6)", flexShrink: 0 }}>
                <img src={logo} alt="Bot" style={{ width: "100%", height: "100%", borderRadius: "50%", objectFit: "cover", display: "block" }} />
              </div>
              <TextShimmer duration={1.2} className="font-mono text-sm" style={{ color: "#475569", fontSize: "13px" }}>
                {loadingTextRef.current}
              </TextShimmer>
            </li>
          )}

        </ul>
      </div>

      {/* Input */}
      <div style={{ position: "fixed", bottom: 0, left: 0, right: 0, padding: "12px 20px 18px", background: "rgba(13,13,26,0.95)", backdropFilter: "blur(20px)", borderTop: "1px solid rgba(255,255,255,0.05)" }}>
        <div style={{ maxWidth: "740px", margin: "0 auto" }}>
          <AIChatInput onSend={sendMessage} />
        </div>
      </div>

      <style>{`
        @keyframes msgIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
        @keyframes pulse { 0%, 100% { opacity: 0.4; transform: scale(1); } 50% { opacity: 0.8; transform: scale(1.04); } }
        @keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0; } }
        ::-webkit-scrollbar { width: 4px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: rgba(99,102,241,0.2); border-radius: 4px; }
        ::-webkit-scrollbar-thumb:hover { background: rgba(99,102,241,0.35); }
        a { color: #a5b4fc; }
        strong { color: #c7d2fe; }
        code { background: rgba(99,102,241,0.12); padding: 1px 5px; border-radius: 4px; font-size: 13px; color: #a5b4fc; }
      `}</style>
    </div>
  );
}
