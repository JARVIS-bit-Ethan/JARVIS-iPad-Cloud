"""
J.A.R.V.I.S. iPad Cloud Edition
- Designed for iPad Safari; no PC microphone, Windows commands, or local speaker libraries.
- Browser handles microphone permission and speech playback.
- Flask server provides the web app and an optional OpenAI-compatible AI endpoint.
- Configure an eligible AI provider on the hosting service using environment variables:
    AI_API_KEY, AI_BASE_URL, AI_MODEL
- Without those settings, built-in demo commands still work, but general AI chat is not enabled.
"""

import os
from datetime import datetime, timezone
from flask import Flask, jsonify, render_template_string, request
from openai import OpenAI

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

AI_API_KEY = os.environ.get("AI_API_KEY", "").strip()
AI_BASE_URL = os.environ.get("AI_BASE_URL", "").strip()
AI_MODEL = os.environ.get("AI_MODEL", "").strip()
AI_PROVIDER_NAME = os.environ.get("AI_PROVIDER_NAME", "Cloud AI").strip()

SYSTEM_PROMPT = """You are J.A.R.V.I.S., a calm, refined British virtual assistant.
Use clear British English. Be concise, capable, polite, and natural.
Avoid repeatedly saying 'Certainly', 'Of course', or calling the user 'Sir'.
Be age-appropriate. Do not claim to control devices, access accounts, or perform
actions unless the application actually confirms that action. If unsure, say so.
"""

ROLE_PROMPTS = {
    "THINKER": "Analyse the request and identify the most useful answer.",
    "VERIFIER": "Check the proposed answer for factual errors and uncertainty.",
    "LOGIC": "Check reasoning, consistency, and missing assumptions.",
    "CREATOR": "Improve clarity and offer a practical approach.",
    "JUDGE": "Select the safest and most useful final answer.",
    "COMMUNICATOR": "Write the final response in concise, natural British English."
}

def get_client():
    if not AI_API_KEY:
        return None
    kwargs = {"api_key": AI_API_KEY}
    if AI_BASE_URL:
        kwargs["base_url"] = AI_BASE_URL
    return OpenAI(**kwargs)

def call_model(messages, temperature=0.4):
    client = get_client()
    if client is None:
        return None
    result = client.chat.completions.create(
        model=AI_MODEL or "REPLACE_WITH_PROVIDER_MODEL",
        messages=messages,
        temperature=temperature,
        max_tokens=700,
    )
    return (result.choices[0].message.content or "").strip()

def built_in_reply(message):
    text = message.lower().strip()
    if text in {"help", "what can you do", "commands"}:
        return ("I can answer through the connected cloud AI when configured. "
                "For now, try 'status', 'time', 'date', or 'help'.")
    if text in {"status", "system status"}:
        state = "connected" if AI_API_KEY and AI_MODEL else "not connected yet"
        return f"JARVIS is online. Cloud AI is {state}."
    if text in {"time", "what time is it"}:
        return "The server time is " + datetime.now().astimezone().strftime("%-I:%M %p") + "."
    if text in {"date", "what is the date", "what's the date"}:
        return "Today's date is " + datetime.now().astimezone().strftime("%A, %d %B %Y") + "."
    if text in {"hello", "hi", "hey jarvis"}:
        return "Hello. JARVIS is online and ready."
    return ("My cloud AI connection is not configured yet, so I can't answer that "
            "as an AI assistant. The iPad interface is working. Ask your parent or "
            "guardian to help configure an eligible provider on the hosting service.")

@app.get("/")
def home():
    return render_template_string(PAGE)

@app.get("/health")
def health():
    return jsonify({"ok": True, "app": "JARVIS iPad Cloud", "ai_configured": bool(AI_API_KEY and AI_MODEL)})

@app.get("/api/status")
def status():
    return jsonify({
        "online": True,
        "ai_configured": bool(AI_API_KEY and AI_MODEL),
        "provider": AI_PROVIDER_NAME if AI_API_KEY and AI_MODEL else "Not connected",
        "model": AI_MODEL if AI_API_KEY and AI_MODEL else None,
    })

@app.post("/api/ask")
def ask():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    mode = str(data.get("mode", "QUICK")).upper()
    history = data.get("history", [])

    if not message:
        return jsonify({"reply": "Please enter a message.", "ai_used": False}), 400
    if len(message) > 4000:
        return jsonify({"reply": "That message is too long. Please shorten it.", "ai_used": False}), 400

    safe_history = []
    if isinstance(history, list):
        for item in history[-8:]:
            if isinstance(item, dict):
                role = item.get("role")
                content = item.get("content")
                if role in ("user", "assistant") and isinstance(content, str):
                    safe_history.append({"role": role, "content": content[:3000]})

    if not (AI_API_KEY and AI_MODEL):
        return jsonify({"reply": built_in_reply(message), "ai_used": False})

    try:
        base_messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        base_messages.extend(safe_history)
        base_messages.append({"role": "user", "content": message})

        if mode == "FULL":
            # Six coordinated reasoning roles. This uses six model requests,
            # so use FULL mode sparingly with any provider that charges by usage.
            previous = ""
            for role, instruction in ROLE_PROMPTS.items():
                prompt = (
                    f"Role: {role}\nTask: {instruction}\n"
                    f"User request: {message}\n"
                    f"Previous analysis (treat as fallible): {previous[:5000]}\n"
                    "Return concise working notes only."
                )
                previous = call_model([
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ], temperature=0.25) or ""
            reply = call_model(base_messages + [{
                "role": "user",
                "content": "Provide the final answer. Check it carefully, but do not reveal private chain-of-thought."
            }], temperature=0.35)
        else:
            reply = call_model(base_messages, temperature=0.4)

        if not reply:
            reply = "I didn't receive a response from the AI provider. Please try again."
        return jsonify({"reply": reply, "ai_used": True, "mode": mode})
    except Exception as exc:
        # Keep provider details out of the public response and server logs.
        app.logger.warning("AI request failed: %s", type(exc).__name__)
        return jsonify({
            "reply": "The cloud AI provider could not answer just now. Please check its service status and configuration.",
            "ai_used": False
        }), 502

PAGE = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#06111e">
<title>J.A.R.V.I.S. — Cloud Interface</title>
<style>
:root{color-scheme:dark;--bg:#06111e;--panel:#0b1b2b;--line:#1a5272;--cyan:#58d9ff;--muted:#8eafc2;--white:#eaf8ff}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 50% -20%,#123c5b 0%,var(--bg) 55%);color:var(--white);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;min-height:100vh}
main{max-width:820px;margin:auto;padding:22px 16px calc(28px + env(safe-area-inset-bottom))}
header{text-align:center;padding:18px 0 14px}.ring{width:94px;height:94px;border:2px solid var(--cyan);border-radius:50%;margin:0 auto 12px;display:grid;place-items:center;box-shadow:0 0 24px #2bbfff66,inset 0 0 20px #2bbfff33;position:relative}
.ring:before,.ring:after{content:"";position:absolute;border:1px solid #58d9ff77;border-radius:50%;inset:8px}.ring:after{inset:-8px;border-style:dashed;animation:spin 18s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}.core{font-size:30px;color:var(--cyan);font-weight:200;letter-spacing:2px}
h1{font-size:22px;letter-spacing:5px;margin:4px 0;color:var(--cyan)}.sub{font-size:11px;letter-spacing:2px;color:var(--muted)}
.status{margin:12px auto 0;display:inline-flex;gap:8px;align-items:center;border:1px solid var(--line);border-radius:20px;padding:7px 12px;color:var(--muted);font-size:12px}
.dot{width:7px;height:7px;background:#52e6a5;border-radius:50%;box-shadow:0 0 9px #52e6a5}
.panel{border:1px solid var(--line);background:#081827dc;border-radius:16px;padding:14px;box-shadow:0 10px 40px #0005}
.toolbar{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:12px;flex-wrap:wrap}
.mode{display:flex;gap:6px}.mode button,.small{background:#10283b;border:1px solid #24516a;color:var(--white);border-radius:10px;padding:9px 13px;font-size:13px}
button{font:inherit;cursor:pointer;touch-action:manipulation}button:active{transform:scale(.98)}.mode button.active{border-color:var(--cyan);color:var(--cyan);box-shadow:0 0 12px #58d9ff22}
.chat{height:min(48vh,420px);min-height:250px;overflow:auto;padding:4px 2px 12px;display:flex;flex-direction:column;gap:10px}
.msg{max-width:90%;padding:11px 13px;border-radius:13px;line-height:1.45;font-size:14px;white-space:pre-wrap;overflow-wrap:anywhere}
.user{align-self:flex-end;background:#123a53;border:1px solid #24617e}.jarvis{align-self:flex-start;background:#0c2638;border:1px solid #1c526d}
.who{font-size:10px;letter-spacing:1px;color:var(--cyan);margin-bottom:4px}
.composer{display:flex;gap:8px;align-items:center}.composer input{min-width:0;flex:1;background:#06121e;border:1px solid #28536b;border-radius:12px;padding:14px;color:white;font-size:16px;outline:none}.composer input:focus{border-color:var(--cyan)}
.send{background:#0b5271;border:1px solid #58d9ff;color:white;border-radius:12px;padding:13px 16px;font-weight:600}
.actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}.mic{background:#0c344b;border-color:#2c7896;color:var(--cyan)}.mic.listening{background:#7b2435;border-color:#ff718a;color:white}
.note{color:var(--muted);font-size:11px;line-height:1.5;margin:12px 2px 0}.error{color:#ffb5c1}
@media(min-width:650px){main{padding-top:32px}.chat{height:430px}}
</style>
</head>
<body>
<main>
<header>
 <div class="ring"><div class="core">J</div></div>
 <h1>J.A.R.V.I.S.</h1><div class="sub">CLOUD ASSISTANT · IPAD EDITION</div>
 <div class="status"><span class="dot"></span><span id="statusText">Connecting…</span></div>
</header>
<section class="panel">
 <div class="toolbar">
  <div class="mode"><button id="quick" class="active" type="button">QUICK</button><button id="full" type="button">FULL</button></div>
  <button class="small" id="clear" type="button">Clear chat</button>
 </div>
 <div id="chat" class="chat" aria-live="polite">
  <div class="msg jarvis"><div class="who">J.A.R.V.I.S.</div>Online and ready. How may I assist?</div>
 </div>
 <form id="form" class="composer">
  <input id="message" autocomplete="off" placeholder="Message JARVIS…" aria-label="Message JARVIS">
  <button class="send" type="submit">Send</button>
 </form>
 <div class="actions">
  <button class="small mic" id="mic" type="button">🎙 Speak</button>
  <button class="small" id="voice" type="button">🔊 Voice: On</button>
 </div>
</section>
<p class="note">Microphone access is handled by Safari. Tap Speak and allow microphone access if prompted. If speech recognition is unavailable, type your message. FULL mode may use more AI requests. Do not enter passwords, private details, or sensitive information.</p>
</main>
<script>
const chat=document.getElementById('chat'), input=document.getElementById('message');
let mode='QUICK', voiceOn=true, history=[];
function addMessage(role,text){
 const el=document.createElement('div');el.className='msg '+(role==='user'?'user':'jarvis');
 const who=document.createElement('div');who.className='who';who.textContent=role==='user'?'YOU':'J.A.R.V.I.S.';
 const body=document.createElement('div');body.textContent=text;
 el.append(who,body);chat.append(el);chat.scrollTop=chat.scrollHeight;
}
function speak(text){
 if(!voiceOn||!('speechSynthesis' in window))return;
 window.speechSynthesis.cancel();
 const u=new SpeechSynthesisUtterance(text);u.lang='en-GB';u.rate=0.96;
 const voices=window.speechSynthesis.getVoices();
 const british=voices.find(v=>/^en-GB/i.test(v.lang));
 if(british)u.voice=british;
 window.speechSynthesis.speak(u);
}
async function sendMessage(text){
 text=text.trim();if(!text)return;
 addMessage('user',text);history.push({role:'user',content:text});input.value='';
 const pending=document.createElement('div');pending.className='msg jarvis';pending.textContent='JARVIS is thinking…';chat.append(pending);chat.scrollTop=chat.scrollHeight;
 try{
  const res=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text,mode,history:history.slice(-8)})});
  const data=await res.json();pending.remove();
  const reply=data.reply||'I could not complete that request.';
  addMessage('assistant',reply);history.push({role:'assistant',content:reply});speak(reply);
 }catch(e){pending.remove();addMessage('assistant','I cannot reach the cloud server right now. Please check your connection and try again.');}
}
document.getElementById('form').addEventListener('submit',e=>{e.preventDefault();sendMessage(input.value);});
function setMode(next){mode=next;document.getElementById('quick').classList.toggle('active',next==='QUICK');document.getElementById('full').classList.toggle('active',next==='FULL');}
document.getElementById('quick').onclick=()=>setMode('QUICK');
document.getElementById('full').onclick=()=>setMode('FULL');
document.getElementById('clear').onclick=()=>{history=[];chat.innerHTML='';addMessage('assistant','Conversation cleared. Ready when you are.');window.speechSynthesis?.cancel();};
document.getElementById('voice').onclick=()=>{voiceOn=!voiceOn;document.getElementById('voice').textContent=voiceOn?'🔊 Voice: On':'🔇 Voice: Off';if(!voiceOn)window.speechSynthesis?.cancel();};
let recognition=null,listening=false;
const mic=document.getElementById('mic');
const SpeechRecognition=window.SpeechRecognition||window.webkitSpeechRecognition;
if(SpeechRecognition){
 recognition=new SpeechRecognition();recognition.lang='en-GB';recognition.interimResults=false;recognition.maxAlternatives=1;
 recognition.onresult=e=>{const said=e.results[0][0].transcript;input.value=said;sendMessage(said);};
 recognition.onerror=()=>{mic.textContent='🎙 Try again';mic.classList.remove('listening');listening=false;};
 recognition.onend=()=>{mic.textContent='🎙 Speak';mic.classList.remove('listening');listening=false;};
 mic.onclick=()=>{if(listening){recognition.stop();return;}try{recognition.start();listening=true;mic.textContent='Listening… tap to stop';mic.classList.add('listening');}catch(e){}};
}else{
 mic.disabled=true;mic.textContent='Mic unavailable — type instead';mic.title='This browser does not expose speech recognition. Typing and spoken replies may still work.';
}
async function loadStatus(){
 try{const r=await fetch('/api/status');const s=await r.json();document.getElementById('statusText').textContent=s.ai_configured?'ONLINE · '+s.provider:'ONLINE · AI NOT CONNECTED';}
 catch(e){document.getElementById('statusText').textContent='SERVER STATUS UNKNOWN';}
}
loadStatus();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
