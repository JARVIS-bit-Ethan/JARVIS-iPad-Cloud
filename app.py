import datetime
import json
import os
import threading
import time
import uuid

from flask import Flask, jsonify, make_response, render_template_string, request
from openai import OpenAI

# --------------------------- SETTINGS ---------------------------

APP_NAME = "J.A.R.V.I.S."
EDITION = "TRAVEL CLOUD"
DEFAULT_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

MAX_HISTORY_MESSAGES = 16
MAX_MEMORY_ITEMS = 100
DEFAULT_MODE = "QUICK"

BASE_FOLDER = os.path.dirname(os.path.abspath(__file__))
MEMORY_FILE = os.path.join(BASE_FOLDER, "jarvis_cloud_memory.json")

state_lock = threading.Lock()
current_mode = DEFAULT_MODE
saved_memory = []
conversation_history = []


# --------------------- PERSONALITY AND ROLES ---------------------

JARVIS = """
You are J.A.R.V.I.S., a capable personal travel and computer assistant.
Use natural, fluent British English. Be calm, intelligent, composed,
conversational and quietly confident. Do not sound like a customer-service
script. Use subtle wit only when it fits. Avoid repeatedly saying
"Certainly", "Of course", or "Absolutely".
Treat this as an ongoing conversation. Use relevant supplied history and
saved memory. Understand ordinary typos and imperfect wording.
Break difficult problems into manageable steps. Check reasoning and state
uncertainty. Never invent facts, sources, actions or successful results.
You run in the cloud via the OpenAI API. Do not claim direct control of
the user's home PC, local files, or live unverified bookings unless provided.
Give safe, age-appropriate guidance.
"""

THINKER = "THINKER: Understand the goal and context. Identify assumptions and next steps. Do not invent facts."
VERIFIER = "VERIFIER: Check for errors, unsupported claims, contradictions and uncertainty."
LOGIC = "LOGIC: Work systematically. Identify dependencies and practical options."
CREATOR = "CREATOR: Develop useful, original, practical ideas. Consider simplicity and compatibility."
JUDGE = "JUDGE: Review findings, resolve disagreements, remove unsupported claims and check safety."
COMMUNICATOR = "COMMUNICATOR: Turn the approved answer into natural, concise spoken British English. Do not add facts."

ROLE_NAMES = ["THINKER", "VERIFIER", "LOGIC", "CREATOR", "JUDGE", "COMMUNICATOR"]


# ------------------------------ MEMORY ------------------------------

def load_memory():
    global saved_memory, conversation_history
    if not os.path.exists(MEMORY_FILE):
        with state_lock:
            saved_memory = []
            conversation_history = []
        return
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("Unexpected memory format")
        mem = data.get("memory", [])
        hist = data.get("history", [])
        with state_lock:
            saved_memory = mem[-MAX_MEMORY_ITEMS:] if isinstance(mem, list) else []
            conversation_history = hist[-MAX_HISTORY_MESSAGES:] if isinstance(hist, list) else []
    except (OSError, json.JSONDecodeError, ValueError, AttributeError):
        with state_lock:
            saved_memory = []
            conversation_history = []


def save_memory():
    with state_lock:
        payload = {
            "memory": saved_memory[-MAX_MEMORY_ITEMS:],
            "history": conversation_history[-MAX_HISTORY_MESSAGES:],
        }
    temp_path = MEMORY_FILE + ".tmp"
    try:
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
        os.replace(temp_path, MEMORY_FILE)
    except OSError:
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except OSError:
            pass


def add_memory(note):
    note = (note or "").strip()
    if not note:
        return "Tell me what you'd like me to remember."
    with state_lock:
        saved_memory.append({
            "note": note,
            "saved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        })
        del saved_memory[:-MAX_MEMORY_ITEMS]
    save_memory()
    return "I'll keep that noted for you."


def memory_summary():
    with state_lock:
        notes = list(saved_memory)
    if not notes:
        return "There aren't any saved memory notes yet."
    return "Here's what I have saved:\n" + "\n".join(
        f"{i}. {item.get('note', '')}" for i, item in enumerate(notes, 1)
    )


def clear_all_memory():
    with state_lock:
        saved_memory.clear()
        conversation_history.clear()
    save_memory()
    return "Saved memory and conversation history are cleared."


# ---------------------------- OPENAI AI ----------------------------

def get_openai_client():
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY environment variable is not set.")
    return OpenAI(api_key=api_key, timeout=45.0)


def ask_openai(instructions, question, history=None, max_tokens=500, temperature=0.55):
    client = get_openai_client()
    messages = [{"role": "system", "content": instructions}]
    if history:
        for msg in history[-MAX_HISTORY_MESSAGES:]:
            if isinstance(msg, dict) and msg.get("role") in ("user", "assistant") and msg.get("content"):
                messages.append({"role": msg["role"], "content": str(msg["content"])})
    messages.append({"role": "user", "content": question})

    response = client.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    content = (response.choices[0].message.content or "").strip()
    if not content:
        raise RuntimeError("OpenAI returned an empty response.")
    return content


def build_context():
    with state_lock:
        recent_notes = [item.get("note", "") for item in saved_memory[-20:] if item.get("note")]
    notes_text = "\n".join("- " + n for n in recent_notes) if recent_notes else "No saved notes."
    return f"RELEVANT SAVED USER MEMORY:\n{notes_text}\nUse only when relevant."


def ask_jarvis(question):
    with state_lock:
        mode = current_mode
        history = list(conversation_history[-MAX_HISTORY_MESSAGES:])

    context = build_context()
    system_prompt = f"{JARVIS}\n\n{context}"

    if mode == "QUICK":
        answer = ask_openai(system_prompt, question, history=history, max_tokens=450)
    else:
        thinking = ask_openai(
            f"{THINKER}\n{context}",
            f"History:\n{json.dumps(history[-6:])}\nUser request:\n{question}",
            max_tokens=260,
        )
        verified = ask_openai(
            VERIFIER,
            f"Question:\n{question}\nFindings:\n{thinking}",
            max_tokens=200,
        )
        logical = ask_openai(
            LOGIC,
            f"Question:\n{question}\nTHINKER:\n{thinking}\nVERIFIER:\n{verified}",
            max_tokens=260,
        )
        creative = ask_openai(
            CREATOR,
            f"Question:\n{question}\nTHINKER:\n{thinking}\nLOGIC:\n{logical}",
            max_tokens=240,
        )
        judged = ask_openai(
            JUDGE,
            f"Question:\n{question}\nTHINKER:\n{thinking}\nVERIFIER:\n{verified}\n"
            f"LOGIC:\n{logical}\nCREATOR:\n{creative}\nProduce one accurate final answer.",
            max_tokens=400,
        )
        answer = ask_openai(
            COMMUNICATOR,
            f"Polish this answer into natural British English:\n{judged}",
            max_tokens=400,
        )

    with state_lock:
        conversation_history.extend([
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer},
        ])
        del conversation_history[:-MAX_HISTORY_MESSAGES]

    save_memory()
    return answer


# ---------------------------- COMMANDS ----------------------------

def handle_local_command(question):
    global current_mode
    cleaned = question.strip()
    command = cleaned.lower().strip(" .!?")

    if command in ("help", "commands", "what can you do"):
        return (
            "Ask me anything—especially travel plans, directions, or general questions. "
            "You can also say quick mode, full mode, status, time, date, "
            "remember followed by a note, read memory, or clear memory."
        )
    if command in ("quick", "quick mode", "switch to quick mode"):
        with state_lock:
            current_mode = "QUICK"
        return "QUICK mode is active."
    if command in ("full", "full mode", "switch to full mode"):
        with state_lock:
            current_mode = "FULL"
        return "FULL mode is active. All six specialist roles will coordinate on your request."
    if command in ("time", "what time is it", "tell me the time"):
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        return "Current UTC time is " + now_utc.strftime("%I:%M %p").lstrip("0") + "."
    if command in ("date", "what is the date", "what's the date"):
        now_utc = datetime.datetime.now(datetime.timezone.utc)
        return "Today's UTC date is " + now_utc.strftime("%A, %d %B %Y") + "."
    if command in ("status", "system status"):
        with state_lock:
            mode = current_mode
            mem_count = len(saved_memory)
        return f"Travel Cloud online. Model: {DEFAULT_MODEL}, mode: {mode}, saved notes: {mem_count}."
    if command.startswith("remember "):
        return add_memory(cleaned[9:])
    if command in ("read memory", "show memory", "memory"):
        return memory_summary()
    if command in ("clear memory", "delete memory"):
        return clear_all_memory()
    return None


# ------------------------- WEB INTERFACE -------------------------

DASHBOARD_HTML = r"""<!doctype html>
<html lang="en-GB">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
  <meta name="theme-color" content="#07182c">
  <title>J.A.R.V.I.S. — Travel Edition</title>
  <style>
    :root {
      --bg-deep: #040b14;
      --bg-panel: rgba(9, 24, 43, 0.88);
      --border: rgba(88, 196, 255, 0.28);
      --arc: #58c4ff;
      --arc-bright: #9be0ff;
      --gold: #f5b041;
      --text: #eef7ff;
      --muted: #93b5d1;
    }
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
    body {
      margin: 0;
      min-height: 100dvh;
      font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, sans-serif;
      color: var(--text);
      background:
        radial-gradient(circle at 50% -10%, rgba(88, 196, 255, 0.22), transparent 55%),
        radial-gradient(circle at 85% 20%, rgba(245, 176, 65, 0.08), transparent 45%),
        linear-gradient(180deg, #07172b 0%, var(--bg-deep) 100%);
      padding: max(16px, env(safe-area-inset-top)) max(16px, env(safe-area-inset-right)) max(24px, env(safe-area-inset-bottom)) max(16px, env(safe-area-inset-left));
    }
    .shell {
      max-width: 860px;
      margin: 0 auto;
    }
    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 14px;
    }
    .reactor {
      width: 46px;
      height: 46px;
      border-radius: 50%;
      border: 2px solid var(--arc);
      box-shadow: 0 0 18px rgba(88, 196, 255, 0.45), inset 0 0 14px rgba(88, 196, 255, 0.35);
      display: grid;
      place-items: center;
      background: radial-gradient(circle, rgba(155, 224, 255, 0.35), rgba(7, 24, 44, 0.9) 70%);
      flex: 0 0 auto;
    }
    .reactor::after {
      content: "";
      width: 14px;
      height: 14px;
      border-radius: 50%;
      background: var(--arc-bright);
      box-shadow: 0 0 12px var(--arc-bright);
    }
    .eyebrow {
      font-size: 11px;
      letter-spacing: 0.22em;
      text-transform: uppercase;
      color: var(--arc);
      font-weight: 600;
    }
    h1 {
      margin: 2px 0 0;
      font-size: clamp(24px, 4vw, 34px);
      letter-spacing: 0.06em;
      font-weight: 700;
    }
    .pill-row {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    .badge {
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      border: 1px solid var(--border);
      background: rgba(11, 31, 56, 0.85);
      color: var(--arc-bright);
    }
    .panel {
      background: var(--bg-panel);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 18px;
      margin-bottom: 14px;
      backdrop-filter: blur(12px);
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.35);
    }
    .panel-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 10px;
      flex-wrap: wrap;
    }
    .panel-title {
      margin: 0;
      font-size: 13px;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--muted);
    }
    .mode-switch {
      display: inline-flex;
      border: 1px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
      background: #061221;
    }
    .mode-btn {
      border: 0;
      background: transparent;
      color: var(--muted);
      padding: 8px 14px;
      font-size: 13px;
      font-weight: 700;
      cursor: pointer;
    }
    .mode-btn.active {
      background: rgba(88, 196, 255, 0.22);
      color: var(--arc-bright);
    }
    .chat-log {
      display: flex;
      flex-direction: column;
      gap: 12px;
      max-height: 46dvh;
      overflow-y: auto;
      padding-right: 4px;
    }
    .msg {
      padding: 13px 15px;
      border-radius: 16px;
      line-height: 1.5;
      white-space: pre-wrap;
      font-size: 16px;
    }
    .msg.user {
      align-self: flex-end;
      max-width: 85%;
      background: rgba(88, 196, 255, 0.18);
      border: 1px solid rgba(88, 196, 255, 0.42);
    }
    .msg.jarvis {
      align-self: flex-start;
      max-width: 92%;
      background: rgba(6, 17, 31, 0.9);
      border: 1px solid rgba(245, 176, 65, 0.25);
    }
    .msg-meta {
      font-size: 11px;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 4px;
    }
    textarea {
      width: 100%;
      min-height: 84px;
      resize: vertical;
      border-radius: 14px;
      border: 1px solid var(--border);
      background: #05101e;
      color: var(--text);
      font: inherit;
      font-size: 16px;
      padding: 13px 14px;
    }
    textarea:focus {
      outline: none;
      border-color: var(--arc);
      box-shadow: 0 0 0 3px rgba(88, 196, 255, 0.18);
    }
    .controls {
      display: grid;
      grid-template-columns: 1fr auto auto;
      gap: 10px;
      margin-top: 10px;
    }
    @media (max-width: 600px) {
      .controls { grid-template-columns: 1fr 1fr; }
      .btn-send { grid-column: 1 / -1; }
    }
    button.action-btn {
      min-height: 48px;
      padding: 0 18px;
      border-radius: 14px;
      border: 1px solid var(--border);
      font: inherit;
      font-size: 15px;
      font-weight: 700;
      cursor: pointer;
      color: var(--text);
      background: rgba(14, 41, 74, 0.9);
    }
    button.action-btn:active { transform: scale(0.99); }
    .btn-send {
      background: linear-gradient(135deg, #1b7ec2, #0e5282);
      border-color: var(--arc) !important;
    }
    .btn-mic.listening {
      border-color: var(--gold) !important;
      background: rgba(245, 176, 65, 0.22) !important;
      color: #ffd88a;
    }
    .footer-bar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      font-size: 13px;
      color: var(--muted);
    }
    .link-btn {
      background: none;
      border: none;
      color: var(--arc);
      font: inherit;
      cursor: pointer;
      padding: 4px 6px;
      text-decoration: underline;
    }

    /* PROJECT AURORA — hologram-first human avatar */
    :root { --bg-deep:#05070d; --bg-panel:rgba(12,16,27,.88); --border:rgba(87,205,255,.3); --arc:#55d8ff; --arc-bright:#b7f2ff; --gold:#e9b65d; --text:#eff8ff; --muted:#91aabd; }
    body { background: radial-gradient(ellipse at 50% 12%,rgba(22,105,145,.22),transparent 42%), linear-gradient(155deg,#080d17,#03050a 70%); }
    .panel { border-color:rgba(91,196,230,.23); box-shadow:0 15px 42px #0008,inset 0 1px #ffffff08; }
    .topbar { padding:8px 4px 16px; }
    .reactor { border-color:#e6bd70; box-shadow:0 0 22px #e6bd7044,inset 0 0 14px #e6bd7033; background:radial-gradient(circle,#f8d99a55,#142031 70%); }
    .reactor::after { background:#ffe2a2;box-shadow:0 0 15px #ffd27b; }
    .eyebrow { color:#d9b875; }
    .badge { border-color:#b28b4a55;background:#111a27;color:#d9c18e; }
    .holo-panel { position:relative; overflow:hidden; min-height:475px; padding:15px; background:radial-gradient(ellipse at 50% 75%,#1a638055,transparent 46%),linear-gradient(160deg,#0b1828ed,#050a12f5); border:1px solid #6bcce955; border-radius:22px; margin:0 0 14px; box-shadow:0 16px 45px #0008,inset 0 0 45px #46caff0b; }
    .holo-panel:before { content:"";position:absolute;inset:0;pointer-events:none;opacity:.17;background:repeating-linear-gradient(0deg,transparent 0 4px,#69dfff18 5px 6px); }
    .holo-head { position:relative;display:flex;justify-content:space-between;gap:10px;align-items:center;z-index:2; }
    .holo-head strong {font-size:11px;letter-spacing:.2em;color:#a9eaff;font-weight:650}
    .holo-state {font-size:10px;letter-spacing:.15em;color:#d9b875}
    .holo-stage {height:370px;position:relative;display:flex;justify-content:center;align-items:flex-end;overflow:hidden;perspective:900px;}
    .scan-ring {position:absolute;width:280px;height:60px;bottom:8px;border:1px solid #5edcff88;border-radius:50%;box-shadow:0 0 22px #42d7ff44,inset 0 0 18px #42d7ff22;transform:rotateX(67deg);animation:ringPulse 3s ease-in-out infinite;}
    .scan-ring:after {content:"";position:absolute;inset:9px;border:1px dashed #d5b36b77;border-radius:50%;}
    .holo-figure {position:relative;width:min(320px,86vw);height:355px;transform-origin:50% 100%;animation:figureFloat 5.5s ease-in-out infinite;filter:drop-shadow(0 0 15px #4bdcff66);}
    .holo-figure svg {width:100%;height:100%;overflow:visible;}
    .holo-figure .face {fill:url(#skinGlow);stroke:#a8efff;stroke-width:1.3}
    .holo-figure .hair-shape {fill:#132b3d;stroke:#8bdff5;stroke-width:1.4}
    .holo-figure .feature {fill:none;stroke:#d9f8ff;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
    .holo-figure .eye-white {fill:#d8fbff;filter:url(#softGlow)}
    .holo-figure .pupil {fill:#09263a;stroke:#7ee8ff;stroke-width:1}
    .holo-figure .brow {fill:none;stroke:#163b50;stroke-width:4;stroke-linecap:round}
    .holo-figure .mouth-line {fill:none;stroke:#e4fbff;stroke-width:2.8;stroke-linecap:round;transform-origin:160px 205px}
    .holo-figure .mouth-open {fill:#071b2b;stroke:#b8f3ff;stroke-width:1.8;opacity:0}
    .holo-figure .shirt {fill:url(#shirtGlow);stroke:#8eeaff;stroke-width:1.4}
    .holo-figure .collar-line {fill:none;stroke:#c4f5ff;stroke-width:2;opacity:.8}
    .holo-figure .blink {transform-box:fill-box;transform-origin:center;animation:eyeBlink 6.2s infinite}
    body.speaking .holo-figure .mouth-line {animation:lipMove .24s ease-in-out infinite alternate}
    body.speaking .holo-figure .mouth-open {opacity:1;animation:mouthShape .32s ease-in-out infinite alternate}
    body.speaking .holo-figure .jaw {animation:jawMove .24s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:top center}
    .holo-caption{text-align:center;color:#83a9bf;font-size:10px;letter-spacing:.14em;margin-top:5px}
    @keyframes figureFloat{0%,100%{transform:translateY(0) rotateY(-1deg)}50%{transform:translateY(-6px) rotateY(1deg)}}
    @keyframes ringPulse{0%,100%{opacity:.5;transform:rotateX(67deg) scale(.96)}50%{opacity:1;transform:rotateX(67deg) scale(1.04)}}
    @keyframes eyeBlink{0%,46%,49%,100%{transform:scaleY(1)}47.5%{transform:scaleY(.08)}}
    @keyframes lipMove{from{transform:scaleY(.65) scaleX(.9)}to{transform:scaleY(1.5) scaleX(1.08)}}
    @keyframes mouthShape{from{transform:scaleY(.55)}to{transform:scaleY(1.15)}}
    @keyframes jawMove{from{transform:translateY(0)}to{transform:translateY(2px)}}
    @media(max-width:600px){.holo-panel{min-height:445px}.holo-stage{height:345px}.holo-figure{width:min(300px,90vw);height:330px}.holo-head{padding:0 2px}}

  </style>
</head>
<body>
  <div class="shell">
    <div class="topbar">
      <div class="brand">
        <div class="reactor" aria-hidden="true"></div>
        <div>
          <div class="eyebrow">Stark Cloud · Travel Edition</div>
          <h1>J.A.R.V.I.S.</h1>
        </div>
      </div>
      <div class="pill-row">
        <span class="badge" id="statusBadge">Connecting…</span>
        <span class="badge" id="voiceBadge">Voice: Auto</span>
      </div>
    </div>


    <section class="holo-panel" aria-label="JARVIS animated hologram">
      <div class="holo-head"><strong>J.A.R.V.I.S. · HOLOGRAM</strong><span class="holo-state" id="holoState">AVATAR ONLINE</span></div>
      <div class="holo-stage">
        <div class="scan-ring"></div>
        <div class="holo-figure" id="jarvisAvatar" aria-label="Animated human hologram">
          <svg viewBox="0 0 320 355" role="img" aria-label="Stylised blue holographic portrait of JARVIS">
            <defs>
              <linearGradient id="skinGlow" x1="0" x2="1" y1="0" y2="1">
                <stop offset="0" stop-color="#173d55"/><stop offset=".42" stop-color="#8bcbd9"/><stop offset=".72" stop-color="#39758d"/><stop offset="1" stop-color="#102c43"/>
              </linearGradient>
              <linearGradient id="shirtGlow" x1="0" x2="1" y1="0" y2="1">
                <stop offset="0" stop-color="#153c55"/><stop offset=".5" stop-color="#39758d"/><stop offset="1" stop-color="#0b263b"/>
              </linearGradient>
              <radialGradient id="faceLight" cx="48%" cy="38%" r="65%">
                <stop offset="0" stop-color="#d4faff" stop-opacity=".55"/><stop offset="1" stop-color="#42bddd" stop-opacity="0"/>
              </radialGradient>
              <filter id="softGlow" x="-100%" y="-100%" width="300%" height="300%">
                <feGaussianBlur stdDeviation="2" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
              </filter>
            </defs>
            <!-- shoulders and shirt -->
            <path class="shirt" d="M55 355 Q61 294 105 278 L132 267 L188 267 L215 278 Q259 294 265 355 Z"/>
            <path class="collar-line" d="M124 273 L145 305 L160 292 L175 305 L196 273"/>
            <path d="M145 305 L160 292 L175 305 L168 355 L152 355 Z" fill="#071b2b" stroke="#9deaff" stroke-opacity=".65"/>
            <!-- neck -->
            <path d="M132 239 L132 282 Q160 304 188 282 L188 239 Z" fill="url(#skinGlow)" stroke="#9deaff" stroke-width="1.2"/>
            <!-- ears and face -->
            <path d="M111 147 Q91 137 94 171 Q96 194 117 193 Z M209 147 Q229 137 226 171 Q224 194 203 193 Z" class="face"/>
            <path class="face jaw" d="M108 105 Q112 67 160 65 Q208 67 212 105 L207 190 Q202 229 160 250 Q118 229 113 190 Z"/>
            <path d="M108 105 Q112 67 160 65 Q208 67 212 105 L207 190 Q202 229 160 250 Q118 229 113 190 Z" fill="url(#faceLight)"/>
            <!-- hairline and hairstyle -->
            <path class="hair-shape" d="M105 145 Q91 119 99 91 Q105 53 139 43 Q177 30 205 55 Q231 78 220 126 L211 148 Q207 122 202 104 Q186 111 171 100 Q150 113 127 104 Q119 126 105 145 Z"/>
            <path d="M111 91 Q132 48 174 54 Q194 55 210 76" fill="none" stroke="#b4efff" stroke-opacity=".48" stroke-width="2"/>
            <!-- brows, eyes and pupils -->
            <path class="brow" d="M120 151 Q137 140 151 150 M169 150 Q184 140 200 151"/>
            <g class="blink">
              <path d="M119 164 Q136 151 153 164 Q137 177 119 164Z" fill="#0a2639" stroke="#c4f6ff" stroke-width="1.7"/>
              <ellipse class="eye-white" cx="136" cy="164" rx="7.5" ry="6"/>
              <circle class="pupil" cx="137" cy="164" r="3.8"/>
              <path d="M167 164 Q184 151 201 164 Q184 177 167 164Z" fill="#0a2639" stroke="#c4f6ff" stroke-width="1.7"/>
              <ellipse class="eye-white" cx="184" cy="164" rx="7.5" ry="6"/>
              <circle class="pupil" cx="183" cy="164" r="3.8"/>
            </g>
            <!-- nose and cheek contours -->
            <path class="feature" d="M160 165 Q155 184 151 197 Q159 204 169 198"/>
            <path d="M117 190 Q127 201 139 199 M203 190 Q193 201 181 199" fill="none" stroke="#d8f8ff" stroke-opacity=".4" stroke-width="1.4"/>
            <!-- lips: separate moving opening and lip line -->
            <path class="mouth-open" d="M143 218 Q160 210 177 218 Q160 235 143 218Z"/>
            <path class="mouth-line" d="M143 218 Q160 213 177 218 Q160 226 143 218Z"/>
            <path d="M145 224 Q160 231 175 224" fill="none" stroke="#b7efff" stroke-opacity=".55" stroke-width="1.2"/>
            <!-- hologram light traces -->
            <path d="M72 326 Q160 309 248 326 M84 340 Q160 326 236 340" fill="none" stroke="#8eeaff" stroke-opacity=".35" stroke-width="1"/>
          </svg>
        </div>
      </div>
      <div class="holo-caption">LIVE AVATAR PROJECTION · VOICE-REACTIVE HOLOGRAM</div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <h2 class="panel-title">Conversation Log</h2>
        <div class="mode-switch" role="group" aria-label="Response Mode">
          <button class="mode-btn active" id="btnQuick" onclick="setMode('QUICK')">QUICK</button>
          <button class="mode-btn" id="btnFull" onclick="setMode('FULL')">FULL</button>
        </div>
      </div>
      <div class="chat-log" id="chatLog">
        <div class="msg jarvis">
          <div class="msg-meta">J.A.R.V.I.S. · Ready</div>
          Good to have you with me. Tap to speak or type a message whenever you're ready.
        </div>
      </div>
    </section>

    <section class="panel">
      <h2 class="panel-title" style="margin-bottom:8px;">Command Input</h2>
      <textarea id="promptInput" placeholder="Ask J.A.R.V.I.S. about routes, flights, weather advice, or anything else…"></textarea>
      <div class="controls">
        <button class="action-btn btn-send" id="sendBtn" onclick="sendPrompt()">Send</button>
        <button class="action-btn btn-mic" id="micBtn" onclick="toggleMic()">Tap to Speak</button>
        <button class="action-btn" id="speakToggleBtn" onclick="toggleAutoSpeak()">Auto-Speak: ON</button>
      </div>
    </section>

    <div class="footer-bar">
      <span id="metaInfo">Roles: THINKER · VERIFIER · LOGIC · CREATOR · JUDGE · COMMUNICATOR</span>
      <div>
        <button class="link-btn" onclick="refreshStatus()">Refresh</button>
        <button class="link-btn" onclick="clearMemory()">Clear Memory</button>
      </div>
    </div>
  </div>

  <script>
    const $ = id => document.getElementById(id);
    let autoSpeak = true;
    let recognition = null;
    let isListening = false;

    function addBubble(role, label, text) {
      const div = document.createElement('div');
      div.className = 'msg ' + role;
      const meta = document.createElement('div');
      meta.className = 'msg-meta';
      meta.textContent = label;
      const body = document.createElement('div');
      body.textContent = text;
      div.appendChild(meta);
      div.appendChild(body);
      $('chatLog').appendChild(div);
      $('chatLog').scrollTop = $('chatLog').scrollHeight;
      return body;
    }

    function pickBritishVoice() {
      if (!('speechSynthesis' in window)) return null;
      const voices = window.speechSynthesis.getVoices() || [];
      return (
        voices.find(v => v.lang && v.lang.toLowerCase() === 'en-gb' && /daniel|arthur|oliver|ryan|uk|british/i.test(v.name)) ||
        voices.find(v => v.lang && v.lang.toLowerCase().startsWith('en-gb')) ||
        null
      );
    }

    function speakBritish(text) {
      if (!autoSpeak || !('speechSynthesis' in window) || !text) return;
      try {
        window.speechSynthesis.cancel();
        const clean = text.replace(/[#*_`~]/g, ' ').replace(/\s+/g, ' ').trim();
        if (!clean) return;
        const utter = new SpeechSynthesisUtterance(clean);
        utter.lang = 'en-GB';
        utter.rate = 0.96;
        utter.pitch = 0.98;
        const voice = pickBritishVoice();
        if (voice) utter.voice = voice;
        utter.onstart = () => document.body.classList.add('speaking');
        utter.onend = utter.onerror = () => document.body.classList.remove('speaking');
        window.speechSynthesis.speak(utter);
      } catch (_) {}
    }

    if ('speechSynthesis' in window) {
      window.speechSynthesis.onvoiceschanged = () => {
        const v = pickBritishVoice();
        $('voiceBadge').textContent = v ? 'Voice: ' + v.name.slice(0, 18) : 'Voice: en-GB fallback';
      };
    }

    function toggleAutoSpeak() {
      autoSpeak = !autoSpeak;
      $('speakToggleBtn').textContent = 'Auto-Speak: ' + (autoSpeak ? 'ON' : 'OFF');
      if (!autoSpeak && 'speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        document.body.classList.remove('speaking');
      }
    }

    function setupSpeechRecognition() {
      const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRec) return null;
      const rec = new SpeechRec();
      rec.lang = 'en-GB';
      rec.interimResults = false;
      rec.maxAlternatives = 1;
      rec.onresult = event => {
        const transcript = event.results[0][0].transcript || '';
        $('promptInput').value = transcript;
        if (transcript.trim()) sendPrompt();
      };
      rec.onerror = () => {
        stopMic();
      };
      rec.onend = () => {
        stopMic();
      };
      return rec;
    }

    function stopMic() {
      isListening = false;
      $('micBtn').classList.remove('listening');
      $('micBtn').textContent = 'Tap to Speak';
      if (recognition) {
        try { recognition.stop(); } catch (_) {}
      }
    }

    function toggleMic() {
      if (isListening) {
        stopMic();
        return;
      }
      if (!recognition) recognition = setupSpeechRecognition();
      if (!recognition) {
        addBubble('jarvis', 'J.A.R.V.I.S. · Notice', 'Tap-to-speak is not supported in this browser; please type your message.');
        return;
      }
      isListening = true;
      $('micBtn').classList.add('listening');
      $('micBtn').textContent = 'Listening…';
      try {
        recognition.start();
      } catch (_) {
        stopMic();
      }
    }

    function updateModeUI(mode) {
      $('btnQuick').classList.toggle('active', mode === 'QUICK');
      $('btnFull').classList.toggle('active', mode === 'FULL');
    }

    async function setMode(mode) {
      try {
        const r = await fetch('/api/mode', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ mode })
        });
        const d = await r.json();
        if (r.ok && d.mode) {
          updateModeUI(d.mode);
          refreshStatus();
        }
      } catch (_) {}
    }

    async function refreshStatus() {
      try {
        const r = await fetch('/api/status');
        const d = await r.json();
        if (!r.ok) throw new Error(d.error || 'Status error');
        $('statusBadge').textContent = `${d.mode} · ${d.model}`;
        $('metaInfo').textContent = `Saved notes: ${d.memory} · History: ${d.history_count} messages`;
        updateModeUI(d.mode);
      } catch (e) {
        $('statusBadge').textContent = 'Offline / Check API Key';
      }
    }

    async function sendPrompt() {
      const text = $('promptInput').value.trim();
      if (!text) return;
      $('promptInput').value = '';
      $('sendBtn').disabled = true;
      addBubble('user', 'You', text);
      const replyBody = addBubble('jarvis', 'J.A.R.V.I.S. · Thinking', 'Processing…');
      try {
        const r = await fetch('/api/ask', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: text })
        });
        const d = await r.json();
        if (!r.ok) {
          replyBody.textContent = d.error || 'Request failed.';
        } else {
          replyBody.parentElement.querySelector('.msg-meta').textContent = `J.A.R.V.I.S. · ${d.mode}`;
          replyBody.textContent = d.reply;
          updateModeUI(d.mode);
          refreshStatus();
          speakBritish(d.reply);
        }
      } catch (e) {
        replyBody.textContent = 'Network error reaching J.A.R.V.I.S.';
      } finally {
        $('sendBtn').disabled = false;
      }
    }

    async function clearMemory() {
      try {
        const r = await fetch('/api/memory/clear', { method: 'POST' });
        const d = await r.json();
        if (r.ok) {
          addBubble('jarvis', 'J.A.R.V.I.S. · Memory', d.reply || 'Cleared.');
          refreshStatus();
        }
      } catch (_) {}
    }

    $('promptInput').addEventListener('keydown', e => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendPrompt();
      }
    });

    refreshStatus();
  </script>
</body>
</html>
"""


# --------------------------- FLASK APP ---------------------------

app = Flask(__name__)
load_memory()


@app.before_request
def attach_request_id():
    request.request_id = str(uuid.uuid4())[:8]


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def index():
    return make_response(render_template_string(DASHBOARD_HTML), 200)


@app.get("/health")
def health():
    has_key = bool(os.environ.get("OPENAI_API_KEY", "").strip())
    return jsonify({
        "status": "ok",
        "app": APP_NAME,
        "edition": EDITION,
        "openai_key_configured": has_key,
    }), 200


@app.get("/api/status")
def api_status():
    with state_lock:
        mode = current_mode
        mem_count = len(saved_memory)
        hist_count = len(conversation_history)
    return jsonify({
        "app": APP_NAME,
        "edition": EDITION,
        "model": DEFAULT_MODEL,
        "mode": mode,
        "roles": ROLE_NAMES,
        "memory": mem_count,
        "history_count": hist_count,
        "key_configured": bool(os.environ.get("OPENAI_API_KEY", "").strip()),
    }), 200


@app.post("/api/mode")
def api_mode():
    global current_mode
    data = request.get_json(silent=True) or {}
    mode = str(data.get("mode", "")).strip().upper()
    if mode not in ("QUICK", "FULL"):
        return jsonify({"error": "Mode must be QUICK or FULL."}), 400
    with state_lock:
        current_mode = mode
    return jsonify({"mode": mode}), 200


@app.post("/api/memory/clear")
def api_clear_memory():
    reply = clear_all_memory()
    return jsonify({"reply": reply}), 200


@app.post("/api/ask")
def api_ask():
    started = time.monotonic()
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify({"error": "Please provide a message."}), 400
    if len(message) > 2000:
        return jsonify({"error": "Message exceeds the 2000-character limit."}), 400

    local_reply = handle_local_command(message)
    with state_lock:
        mode_used = current_mode

    if local_reply is not None:
        return jsonify({
            "reply": local_reply,
            "mode": mode_used,
            "model": DEFAULT_MODEL,
            "elapsed_seconds": round(time.monotonic() - started, 2),
        }), 200

    try:
        reply = ask_jarvis(message)
        with state_lock:
            mode_used = current_mode
        return jsonify({
            "reply": reply,
            "mode": mode_used,
            "model": DEFAULT_MODEL,
            "elapsed_seconds": round(time.monotonic() - started, 2),
        }), 200
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 500
    except Exception as exc:
        return jsonify({"error": f"OpenAI request failed: {exc}"}), 502


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port, debug=False)
