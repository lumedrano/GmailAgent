import * as React from "react";
import { useState, useEffect, useRef } from "react";
import { Lightbulb, Mic, Globe, Paperclip, ArrowUp } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";

const PLACEHOLDERS = [
  "Check my emails...",
  "Create a calendar event...",
  "Send an email to...",
  "What's on my calendar?",
  "Reply to...",
];

const AIChatInput = ({ onSend }) => {
  const [placeholderIndex, setPlaceholderIndex] = useState(0);
  const [showPlaceholder, setShowPlaceholder] = useState(true);
  const [isActive, setIsActive] = useState(false);
  const [thinkActive, setThinkActive] = useState(false);
  const [deepSearchActive, setDeepSearchActive] = useState(false);
  const [inputValue, setInputValue] = useState("");
  const [attachment, setAttachment] = useState(null);
  const wrapperRef = useRef(null);

  useEffect(() => {
    if (isActive || inputValue) return;
    const interval = setInterval(() => {
      setShowPlaceholder(false);
      setTimeout(() => {
        setPlaceholderIndex((prev) => (prev + 1) % PLACEHOLDERS.length);
        setShowPlaceholder(true);
      }, 400);
    }, 3000);
    return () => clearInterval(interval);
  }, [isActive, inputValue]);

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target)) {
        if (!inputValue) setIsActive(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [inputValue]);

  const handleActivate = () => setIsActive(true);

  const sendMessage = async () => {
    if (!inputValue.trim()) return;
    if (onSend) await onSend(inputValue, attachment);
    setInputValue("");
    setAttachment(null);
  };

  const containerVariants = {
    collapsed: {
      height: 58,
      boxShadow: "0 0 0 1px rgba(99,102,241,0.15), 0 2px 12px rgba(0,0,0,0.3)",
      transition: { type: "spring", stiffness: 120, damping: 18 },
    },
    expanded: {
      height: 112,
      boxShadow: "0 0 0 1px rgba(99,102,241,0.35), 0 8px 32px rgba(99,102,241,0.12)",
      transition: { type: "spring", stiffness: 120, damping: 18 },
    },
  };

  const placeholderContainerVariants = {
    initial: {},
    animate: { transition: { staggerChildren: 0.02 } },
    exit: { transition: { staggerChildren: 0.01, staggerDirection: -1 } },
  };

  const letterVariants = {
    initial: { opacity: 0, filter: "blur(8px)", y: 8 },
    animate: {
      opacity: 1, filter: "blur(0px)", y: 0,
      transition: { opacity: { duration: 0.2 }, filter: { duration: 0.3 }, y: { type: "spring", stiffness: 80, damping: 20 } },
    },
    exit: {
      opacity: 0, filter: "blur(8px)", y: -8,
      transition: { opacity: { duration: 0.15 }, filter: { duration: 0.25 }, y: { type: "spring", stiffness: 80, damping: 20 } },
    },
  };

  const hasContent = isActive || inputValue;

  return (
    <div style={{ width: "100%", display: "flex", justifyContent: "center" }}>
      <motion.div
        ref={wrapperRef}
        style={{
          width: "100%",
          overflow: "hidden",
          borderRadius: 28,
          background: "rgba(255,255,255,0.04)",
          backdropFilter: "blur(20px)",
          cursor: "text",
        }}
        variants={containerVariants}
        animate={hasContent ? "expanded" : "collapsed"}
        initial="collapsed"
        onClick={handleActivate}
      >
        <div style={{ display: "flex", flexDirection: "column", width: "100%", height: "100%" }}>

          {/* ── Input row ── */}
          <div style={{
            display: "flex",
            alignItems: "center",
            gap: "4px",
            padding: "8px 8px 8px 14px",
          }}>

            {/* Attach */}
            <label style={{
              padding: "8px",
              borderRadius: "50%",
              cursor: "pointer",
              color: "#475569",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              transition: "color 0.15s, background 0.15s",
              flexShrink: 0,
            }}
              onMouseEnter={e => { e.currentTarget.style.color = "#94a3b8"; e.currentTarget.style.background = "rgba(255,255,255,0.06)"; }}
              onMouseLeave={e => { e.currentTarget.style.color = "#475569"; e.currentTarget.style.background = "transparent"; }}
              title="Attach file"
            >
              <Paperclip size={17} />
              <input type="file" style={{ display: "none" }} onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) setAttachment(file);
              }} />
            </label>

            {/* Text input */}
            <div style={{ position: "relative", flex: 1 }}>
              <input
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onFocus={handleActivate}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); }
                }}
                style={{
                  width: "100%",
                  border: "none",
                  outline: "none",
                  background: "transparent",
                  color: "#e2e8f0",
                  fontSize: "14.5px",
                  fontFamily: "inherit",
                  padding: "6px 0",
                  position: "relative",
                  zIndex: 1,
                  caretColor: "#a5b4fc",
                }}
              />

              {/* Animated placeholder */}
              <div style={{
                position: "absolute", left: 0, top: 0, width: "100%", height: "100%",
                pointerEvents: "none", display: "flex", alignItems: "center",
              }}>
                <AnimatePresence mode="wait">
                  {showPlaceholder && !isActive && !inputValue && (
                    <motion.span
                      key={placeholderIndex}
                      style={{
                        position: "absolute", left: 0, top: "50%", transform: "translateY(-50%)",
                        color: "#334155", fontSize: "14.5px", whiteSpace: "nowrap",
                        overflow: "hidden", textOverflow: "ellipsis", userSelect: "none",
                      }}
                      variants={placeholderContainerVariants}
                      initial="initial"
                      animate="animate"
                      exit="exit"
                    >
                      {PLACEHOLDERS[placeholderIndex].split("").map((char, i) => (
                        <motion.span key={i} variants={letterVariants} style={{ display: "inline-block" }}>
                          {char === " " ? "\u00A0" : char}
                        </motion.span>
                      ))}
                    </motion.span>
                  )}
                </AnimatePresence>
              </div>
            </div>

            {/* Mic */}
            <button
              type="button"
              tabIndex={-1}
              title="Voice input"
              style={{
                padding: "8px", borderRadius: "50%", border: "none",
                background: "transparent", color: "#475569", cursor: "pointer",
                display: "flex", alignItems: "center", justifyContent: "center",
                transition: "color 0.15s, background 0.15s", flexShrink: 0,
              }}
              onMouseEnter={e => { e.currentTarget.style.color = "#94a3b8"; e.currentTarget.style.background = "rgba(255,255,255,0.06)"; }}
              onMouseLeave={e => { e.currentTarget.style.color = "#475569"; e.currentTarget.style.background = "transparent"; }}
            >
              <Mic size={17} />
            </button>

            {/* Send */}
            <motion.button
              type="button"
              title="Send"
              onClick={sendMessage}
              animate={{
                background: inputValue.trim()
                  ? "linear-gradient(135deg, #6366f1, #4f46e5)"
                  : "rgba(255,255,255,0.06)",
                scale: 1,
              }}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              style={{
                padding: "9px",
                borderRadius: "50%",
                border: "none",
                color: inputValue.trim() ? "#fff" : "#334155",
                cursor: inputValue.trim() ? "pointer" : "default",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                flexShrink: 0,
                transition: "color 0.2s",
                boxShadow: inputValue.trim() ? "0 2px 10px rgba(99,102,241,0.4)" : "none",
              }}
            >
              <ArrowUp size={17} />
            </motion.button>
          </div>

          {/* ── Attachment preview ── */}
          {attachment && (
            <div style={{ padding: "0 14px 6px" }}>
              <div style={{
                display: "inline-flex", alignItems: "center", gap: "8px",
                background: "rgba(99,102,241,0.1)", border: "1px solid rgba(99,102,241,0.25)",
                borderRadius: "20px", padding: "3px 10px 3px 8px",
                fontSize: "12px", color: "#a5b4fc", maxWidth: "100%",
              }}>
                <Paperclip size={12} />
                <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", maxWidth: 200 }}>
                  {attachment.name}
                </span>
                <button
                  onClick={() => setAttachment(null)}
                  style={{
                    background: "none", border: "none", color: "#64748b",
                    cursor: "pointer", padding: "0 2px", fontSize: "13px", lineHeight: 1,
                    display: "flex", alignItems: "center",
                  }}
                >✕</button>
              </div>
            </div>
          )}

          {/* ── Expanded controls ── */}
          <motion.div
            variants={{
              hidden: { opacity: 0, y: 12, pointerEvents: "none", transition: { duration: 0.2 } },
              visible: { opacity: 1, y: 0, pointerEvents: "auto", transition: { duration: 0.25, delay: 0.06 } },
            }}
            initial="hidden"
            animate={hasContent ? "visible" : "hidden"}
            style={{ padding: "0 14px 10px", display: "flex", gap: "8px", alignItems: "center" }}
          >
            {/* Think */}
            <button
              type="button"
              onClick={(e) => { e.stopPropagation(); setThinkActive(a => !a); }}
              style={{
                display: "flex", alignItems: "center", gap: "5px",
                padding: "4px 12px", borderRadius: "20px", border: "none",
                background: thinkActive ? "rgba(99,102,241,0.15)" : "rgba(255,255,255,0.05)",
                color: thinkActive ? "#a5b4fc" : "#475569",
                fontSize: "12px", fontWeight: 500, cursor: "pointer",
                outline: thinkActive ? "1px solid rgba(99,102,241,0.35)" : "1px solid rgba(255,255,255,0.08)",
                fontFamily: "inherit", transition: "all 0.15s",
              }}
              onMouseEnter={e => { if (!thinkActive) { e.currentTarget.style.color = "#64748b"; e.currentTarget.style.background = "rgba(255,255,255,0.08)"; }}}
              onMouseLeave={e => { if (!thinkActive) { e.currentTarget.style.color = "#475569"; e.currentTarget.style.background = "rgba(255,255,255,0.05)"; }}}
            >
              <Lightbulb size={13} style={{ color: thinkActive ? "#fbbf24" : "inherit" }} />
              Think
            </button>

            {/* Deep Search */}
            <motion.button
              type="button"
              onClick={(e) => { e.stopPropagation(); setDeepSearchActive(a => !a); }}
              initial={false}
              animate={{ width: deepSearchActive ? 110 : 32 }}
              style={{
                display: "flex", alignItems: "center", gap: "5px",
                padding: "4px 9px", borderRadius: "20px", border: "none",
                background: deepSearchActive ? "rgba(99,102,241,0.15)" : "rgba(255,255,255,0.05)",
                color: deepSearchActive ? "#a5b4fc" : "#475569",
                fontSize: "12px", fontWeight: 500, cursor: "pointer",
                outline: deepSearchActive ? "1px solid rgba(99,102,241,0.35)" : "1px solid rgba(255,255,255,0.08)",
                fontFamily: "inherit", overflow: "hidden", whiteSpace: "nowrap",
                transition: "background 0.15s, color 0.15s, outline 0.15s",
                justifyContent: "flex-start",
              }}
            >
              <Globe size={13} style={{ flexShrink: 0 }} />
              <motion.span
                animate={{ opacity: deepSearchActive ? 1 : 0 }}
                style={{ overflow: "hidden" }}
              >
                Deep Search
              </motion.span>
            </motion.button>
          </motion.div>

        </div>
      </motion.div>
    </div>
  );
};

export { AIChatInput };