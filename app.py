import os, time
from collections import defaultdict, deque
from datetime import datetime
from flask import Flask, jsonify, render_template_string, request
from openai import OpenAI

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
AI_API_KEY = os.environ.get("AI_API_KEY", "").strip()
AI_BASE_URL = os.environ.get("AI_BASE_URL", "").strip()
AI_MODEL = os.environ.get("AI_MODEL", "").strip()
AI_PROVIDER_NAME = os.environ.get("AI_PROVIDER_NAME", "Cloud AI").strip()
SYSTEM_PROMPT = (
    "You are J.A.R.V.I.S., a calm, refined British virtual assistant. "
    "Use clear British English; be concise, capable, polite and natural. "
    "Do not repeatedly say Certainly or Of course, and do not call the user Sir. "
    "Be age-appropriate. Never claim to control a device, access contacts, send "
    "messages, or retrieve live data unless a real integration confirms it. "
    "Never request passwords, API keys or PINs."
)
_windows = defaultdict(deque)

def allowed(key, limit=12, seconds=60):
    now = time.monotonic()
    q = _windows[key]
    while q and now - q[0] > seconds:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    return True

def get_client():
    if not AI_API_KEY:
        return None
    args = {"api_key": AI_API_KEY}
    if AI_BASE_URL:
        args["base_url"] = AI_BASE_URL
    return OpenAI(**args)

def built_in_reply(message):
    m = message.lower().strip()
    now = datetime.now().astimezone()
    if m in {"help", "commands", "what can you do"}:
        return "I can chat through the configured cloud AI. I can also provide local time and date. Some HUD panels require browser permissions or connected services."
    if m in {"status", "system status"}:
        return "JARVIS is online. Cloud AI is " + ("configured." if AI_API_KEY and AI_MODEL else "not configured.")
    if m in {"time", "what time is it"}:
        return "The server time is " + now.strftime("%I:%M %p").lstrip("0") + "."
    if m in {"date", "what is the date", "what's the date"}:
        return "Today's date is " + now.strftime("%A, %d %B %Y") + "."
    if m in {"hello", "hi", "hey jarvis"}:
        return "JARVIS is online and ready."
    return "The cloud AI connection is not configured. The interface is online, but general AI chat needs a working provider connection."

@app.get("/")
def home():
    return render_template_string(PAGE)

@app.get("/health")
def health():
    return jsonify({"ok": True, "app": "JARVIS iPad Cloud", "ai_configured": bool(AI_API_KEY and AI_MODEL)})

@app.get("/api/status")
def status():
    ready = bool(AI_API_KEY and AI_MODEL)
    return jsonify({"online": True, "ai_configured": ready,
                    "provider": AI_PROVIDER_NAME if ready else "Not connected",
                    "model": AI_MODEL if ready else None})

@app.post("/api/ask")
def ask():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    if not allowed(ip):
        return jsonify({"reply": "Request limit reached. Please wait and try again.", "ai_used": False}), 429
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    mode = str(data.get("mode", "QUICK")).upper()
    history = data.get("history", [])
    if not message:
        return jsonify({"reply": "Please enter a message.", "ai_used": False}), 400
    if len(message) > 4000:
        return jsonify({"reply": "That message is too long. Please shorten it.", "ai_used": False}), 400
    if not (AI_API_KEY and AI_MODEL):
        return jsonify({"reply": built_in_reply(message), "ai_used": False})
    safe = []
    if isinstance(history, list):
        for item in history[-8:]:
            if isinstance(item, dict) and item.get("role") in ("user", "assistant") and isinstance(item.get("content"), str):
                safe.append({"role": item["role"], "content": item["content"][:2500]})
    detail = "Answer directly and concisely." if mode != "FULL" else "Give a considered answer with brief reasoning, uncertainty and practical next steps."
    try:
        client = get_client()
        messages = [{"role": "system", "content": SYSTEM_PROMPT + " " + detail}]
        messages.extend(safe)
        messages.append({"role": "user", "content": message})
        result = client.chat.completions.create(model=AI_MODEL, messages=messages,
                                                temperature=0.4, max_tokens=800 if mode == "FULL" else 500)
        reply = (result.choices[0].message.content or "").strip() or "I did not receive a usable response."
        return jsonify({"reply": reply, "ai_used": True, "provider": AI_PROVIDER_NAME})
    except Exception:
        app.logger.exception("Cloud AI request failed")
        return jsonify({"reply": "The cloud AI provider could not answer just now. Please try again shortly.", "ai_used": False}), 502

PAGE = r'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#030b16"><title>J.A.R.V.I.S. — Stark Interface</title>
<style>
:root{--c:#63e7ff;--bg:#030b16;--panel:rgba(5,22,39,.86);--line:rgba(80,211,255,.32);--muted:#91b9ca}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 22% 35%,#0b2942,#061525 40%,#020711 85%);color:#e7faff;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;min-height:100vh}
body:before{content:"";position:fixed;inset:0;pointer-events:none;opacity:.18;background-image:linear-gradient(rgba(83,202,255,.12) 1px,transparent 1px),linear-gradient(90deg,rgba(83,202,255,.12) 1px,transparent 1px);background-size:34px 34px}
header{display:flex;justify-content:space-between;align-items:center;padding:13px 18px;border-bottom:1px solid var(--line);background:#010811cc;position:sticky;top:0;z-index:4;backdrop-filter:blur(12px)}
.brand{letter-spacing:.22em;font-weight:800;color:var(--c);font-size:14px}.sub{font-size:9px;color:#84aebf;letter-spacing:.16em;margin-top:4px}.sys{text-align:right;font-size:10px;color:#9ccbd9}.live{color:#6dffcf}
main{max-width:1250px;margin:auto;padding:16px;display:grid;grid-template-columns:minmax(250px,.9fr) minmax(300px,1.1fr);gap:15px}
.panel,.feature{border:1px solid var(--line);background:var(--panel);border-radius:17px;overflow:hidden;box-shadow:0 0 30px #00aeff12}
.ph{padding:12px 15px;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;color:var(--c);font-size:10px;letter-spacing:.17em}
.holo{min-height:440px;display:flex;align-items:center;justify-content:center;position:relative;background:radial-gradient(ellipse, #0f88be33,transparent 60%);overflow:hidden}
.ring{position:absolute;width:270px;height:270px;border:1px solid #40d3ff55;border-radius:50%;animation:spin 18s linear infinite}.ring:after{content:"";position:absolute;inset:-27px;border:1px dashed #40d3ff44;border-radius:50%}
@keyframes spin{to{transform:rotate(360deg)}}@keyframes float{0%,100%{transform:translateY(5px)}50%{transform:translateY(-9px)}}
.avatar{width:min(75%,290px);height:370px;z-index:1;animation:float 4s ease-in-out infinite;filter:drop-shadow(0 0 13px #29cfff99)}
.avatar.thinking{animation:float 2s ease-in-out infinite;filter:drop-shadow(0 0 24px #29cfff)}.avatar.speaking{animation:float 1.3s ease-in-out infinite}
.scan{position:absolute;left:0;right:0;top:10%;height:1px;background:#75edff;box-shadow:0 0 12px #28cfff;opacity:.6;animation:scan 4s linear infinite}@keyframes scan{to{top:90%}}
.state{position:absolute;bottom:16px;color:var(--c);font-size:10px;letter-spacing:.2em}
.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:7px;padding:9px}.metric{border:1px solid #50d3ff33;border-radius:9px;padding:8px;text-align:center}.metric b{display:block;color:var(--c);font-size:11px}.metric span{font-size:8px;color:var(--muted)}
.toolbar,.actions{display:flex;gap:7px;flex-wrap:wrap;padding:11px 12px}.toolbar{justify-content:space-between}
button,.link{border:1px solid #287b9a;background:#0b3850;color:#e3faff;border-radius:9px;padding:10px 12px;font-weight:650;font-size:10px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;justify-content:center}
button.active{background:#116887;border-color:#69eaff}.mic.listening{background:#792638;border-color:#ff8093}
.chat{height:310px;overflow:auto;padding:13px;display:flex;flex-direction:column;gap:9px}.msg{padding:10px 12px;border-radius:11px;line-height:1.45;font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere;max-width:95%}.bot{background:#09283b;border:1px solid #1b607b;align-self:flex-start}.user{background:#10364d;border:1px solid #27718d;align-self:flex-end}.who{font-size:9px;color:var(--c);letter-spacing:.15em;margin-bottom:4px}
form{display:flex;gap:7px;padding:11px;border-top:1px solid var(--line)}input{min-width:0;background:#061421;border:1px solid #28566d;color:white;border-radius:9px;padding:11px;font:inherit}#message{flex:1;font-size:15px}.hint{padding:0 13px 12px;color:#88aebe;font-size:10px}
.features{grid-column:1/-1;display:grid;grid-template-columns:repeat(4,1fr);gap:9px}.feature{padding:12px;min-height:105px}.feature h3{font-size:10px;letter-spacing:.12em;color:var(--c);margin:0 0 7px}.feature p{font-size:10px;color:#a3c3d0;line-height:1.4;margin:0 0 8px}.feature input{width:100%;padding:8px;font-size:12px;margin-bottom:6px}.row{display:flex;gap:6px;flex-wrap:wrap}
#toast{display:none;position:fixed;bottom:12px;left:50%;transform:translateX(-50%);background:#0a3449;border:1px solid var(--c);padding:9px 13px;border-radius:9px;font-size:11px;z-index:8}
@media(max-width:760px){main{grid-template-columns:1fr;padding:9px}.holo{min-height:340px}.avatar{height:300px}.features{grid-template-columns:repeat(2,1fr)}.chat{height:290px}}
@media(max-width:420px){.features{grid-template-columns:1fr 1fr}.feature{padding:9px}}
</style></head><body>
<header><div><div class="brand">J.A.R.V.I.S.</div><div class="sub">STARK INTERFACE · IPAD CLOUD EDITION</div></div><div class="sys"><span class="live">● ONLINE</span><div id="clock">--:--</div><div id="date"></div></div></header>
<main>
<section class="panel"><div class="ph"><span>HOLOGRAPHIC AVATAR</span><span id="avatarMode">IDLE</span></div>
<div class="holo"><div class="ring"></div><div class="scan"></div>
<svg id="avatar" class="avatar" viewBox="0 0 260 390" role="img" aria-label="Blue holographic human figure">
<ellipse cx="130" cy="368" rx="80" ry="10" fill="none" stroke="#49dfff" opacity=".6"/>
<path d="M106 48Q130 24 154 48L160 91Q153 111 130 115Q107 111 100 91Z" fill="#168bc855" stroke="#6deaff" stroke-width="2.2"/>
<path d="M107 77Q130 67 153 77M115 93Q130 101 145 93M130 51V65" fill="none" stroke="#b6f7ff" stroke-width="1.5"/>
<path d="M101 118Q130 106 159 118L185 143L205 220L185 229L166 171L170 258L190 351L151 351L132 270L112 351L72 351L91 258L94 171L75 229L55 220L75 143Z" fill="#26b5eb20" stroke="#6deaff" stroke-width="2.2"/>
<path d="M101 124L130 151L159 124M130 151V266M96 185L113 205H147L164 185M94 258L130 266L170 258M75 143L47 206L55 220M185 143L213 206L205 220" fill="none" stroke="#b6f7ff" stroke-width="1.5"/>
<circle cx="119" cy="81" r="3" fill="#a8f8ff"/><circle cx="141" cy="81" r="3" fill="#a8f8ff"/>
</svg><div id="holoState" class="state">AWAITING INSTRUCTION</div></div>
<div class="metrics"><div class="metric"><b id="aiState">READY</b><span>AI LINK</span></div><div class="metric"><b id="voiceState">STANDBY</b><span>VOICE</span></div><div class="metric"><b id="memState">LOCAL</b><span>MEMORY</span></div></div></section>
<section class="panel"><div class="ph"><span>COMMUNICATIONS</span><span id="provider">CONNECTING</span></div>
<div class="toolbar"><div><button id="quick" class="active">QUICK</button> <button id="full">FULL</button></div><button id="clear">CLEAR CHAT</button></div>
<div id="chat" class="chat" aria-live="polite"><div class="msg bot"><div class="who">J.A.R.V.I.S.</div>Fully operational and at your service. How may I assist you?</div></div>
<form id="form"><input id="message" placeholder="Message JARVIS…" autocomplete="off" aria-label="Message JARVIS"><button>SEND</button></form>
<div class="actions"><button id="mic" class="mic">🎙 SPEAK</button><button id="voice">🔊 VOICE ON</button><button id="fullScreen">⛶ FULLSCREEN</button></div>
<div class="hint">Push-to-talk only. Safari speech recognition support varies; typing remains available.</div></section>
<section class="features">
<article class="feature"><h3>MEMORY CORE</h3><p>Notes stored locally in this browser on this iPad.</p><input id="note" placeholder="Add a note…"><div class="row"><button id="saveNote">SAVE</button><button id="viewNotes">VIEW</button><button id="wipeNotes">CLEAR</button></div></article>
<article class="feature"><h3>WEATHER & TRAVEL</h3><p>Open weather or map searches for a destination.</p><input id="destination" placeholder="Town or destination"><div class="row"><button id="weather">WEATHER</button><button id="maps">MAPS</button></div></article>
<article class="feature"><h3>MUSIC SYSTEM</h3><p>Launch a music service; playback is controlled by that service.</p><div class="row"><a class="link" href="https://music.apple.com/" target="_blank" rel="noopener">APPLE MUSIC</a><a class="link" href="https://open.spotify.com/" target="_blank" rel="noopener">SPOTIFY</a></div></article>
<article class="feature"><h3>SMART HOME</h3><p>Real device control needs an authenticated compatible integration.</p><a class="link" href="https://www.home-assistant.io/" target="_blank" rel="noopener">HOME ASSISTANT</a></article>
<article class="feature"><h3>CONTACTS & MESSAGES</h3><p>Open a message composer; review and send it yourself.</p><input id="contact" placeholder="Phone number or email"><div class="row"><button id="sms">NEW SMS</button><button id="email">NEW EMAIL</button></div></article>
<article class="feature"><h3>DEVICE CONTROLS</h3><p>Browser actions only; Safari cannot change arbitrary iPad settings.</p><div class="row"><button id="copy">COPY STATUS</button><button id="reload">RELOAD</button></div></article>
<article class="feature"><h3>CUSTOM HUD</h3><p>Adjust hologram motion and interface colour.</p><div class="row"><button id="motion">MOTION: ON</button><button id="colour">GLOW: BLUE</button></div></article>
<article class="feature"><h3>SYSTEM LOG</h3><p id="log">System initialised. Awaiting instruction.</p></article>
</section></main><div id="toast"></div>
<script>
const $=id=>document.getElementById(id);let mode="QUICK",voiceOn=true,recognition=null,listening=false,motion=true,violet=false,history=[];
const noteKey="jarvis_ipad_notes_v1";
function toast(t){$("toast").textContent=t;$("toast").style.display="block";setTimeout(()=>$("toast").style.display="none",2300)}
function state(s){$("avatarMode").textContent=s;$("holoState").textContent=s;$("avatar").classList.toggle("thinking",s==="THINKING");$("avatar").classList.toggle("speaking",s==="SPEAKING");$("log").textContent="Current state: "+s}
function add(who,text,cls){let d=document.createElement("div");d.className="msg "+cls;let h=document.createElement("div");h.className="who";h.textContent=who;let b=document.createElement("div");b.textContent=text;d.append(h,b);$("chat").append(d);$("chat").scrollTop=$("chat").scrollHeight}
function say(t){if(!voiceOn||!window.speechSynthesis)return;speechSynthesis.cancel();let u=new SpeechSynthesisUtterance(t);u.lang="en-GB";u.rate=.94;u.pitch=.95;u.onstart=()=>state("SPEAKING");u.onend=()=>state("IDLE");speechSynthesis.speak(u)}
async function send(t){t=t.trim();if(!t)return;add("YOU",t,"user");history.push({role:"user",content:t});$("message").value="";state("THINKING");try{let r=await fetch("/api/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:t,mode,history:history.slice(-8)})});let j=await r.json();let a=j.reply||"No response received.";add("J.A.R.V.I.S.",a,"bot");history.push({role:"assistant",content:a});say(a)}catch(e){add("J.A.R.V.I.S.","Cloud connection unavailable. Please try again.","bot");state("OFFLINE")}}
$("form").onsubmit=e=>{e.preventDefault();send($("message").value)};
$("quick").onclick=()=>{mode="QUICK";$("quick").classList.add("active");$("full").classList.remove("active")};
$("full").onclick=()=>{mode="FULL";$("full").classList.add("active");$("quick").classList.remove("active")};
$("clear").onclick=()=>{$("chat").innerHTML="";history=[];add("J.A.R.V.I.S.","Conversation cleared.","bot");state("IDLE")};
$("voice").onclick=()=>{voiceOn=!voiceOn;$("voice").textContent=voiceOn?"🔊 VOICE ON":"🔇 VOICE OFF";if(!voiceOn&&window.speechSynthesis)speechSynthesis.cancel()};
$("fullScreen").onclick=()=>{if(!document.fullscreenElement)document.documentElement.requestFullscreen?.().catch(()=>toast("Fullscreen unavailable."));else document.exitFullscreen?.()};
function notes(){try{return JSON.parse(localStorage.getItem(noteKey)||"[]")}catch(e){return []}}
$("saveNote").onclick=()=>{let t=$("note").value.trim();if(!t)return toast("Enter a note first.");let n=notes();n.push(t);localStorage.setItem(noteKey,JSON.stringify(n.slice(-100)));$("note").value="";$("memState").textContent=n.length;toast("Saved on this iPad.")};
$("viewNotes").onclick=()=>{let n=notes();add("MEMORY CORE",n.length?n.map((x,i)=>(i+1)+". "+x).join("\\n"):"No saved notes.","bot")};
$("wipeNotes").onclick=()=>{if(confirm("Clear notes saved in this browser?")){localStorage.removeItem(noteKey);$("memState").textContent="LOCAL";toast("Notes cleared.")}};
function dest(){return $("destination").value.trim()}
$("weather").onclick=()=>{if(!dest())return toast("Enter a town first.");open("https://www.google.com/search?q="+encodeURIComponent("weather "+dest()),"_blank","noopener")};
$("maps").onclick=()=>{if(!dest())return toast("Enter a destination.");open("https://www.google.com/maps/search/?api=1&query="+encodeURIComponent(dest()),"_blank","noopener")};
$("sms").onclick=()=>{let v=$("contact").value.trim();if(v)location.href="sms:"+encodeURIComponent(v);else toast("Enter a phone number.")};
$("email").onclick=()=>{let v=$("contact").value.trim();if(v)location.href="mailto:"+encodeURIComponent(v);else toast("Enter an email address.")};
$("copy").onclick=()=>navigator.clipboard?.writeText("J.A.R.V.I.S. status: online").then(()=>toast("Status copied.")).catch(()=>toast("Clipboard unavailable."));
$("reload").onclick=()=>location.reload();
$("motion").onclick=()=>{motion=!motion;$("motion").textContent="MOTION: "+(motion?"ON":"OFF");$("avatar").style.animation=motion?"":"none";document.querySelector(".ring").style.animation=motion?"":"none"};
$("colour").onclick=()=>{violet=!violet;document.documentElement.style.setProperty("--c",violet?"#a99aff":"#63e7ff");$("colour").textContent="GLOW: "+(violet?"VIOLET":"BLUE")};
$("mic").onclick=()=>{let SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR)return toast("Speech recognition unavailable in this browser. Type instead.");if(listening){recognition.stop();return}recognition=new SR();recognition.lang="en-GB";recognition.interimResults=false;recognition.maxAlternatives=1;recognition.onstart=()=>{listening=true;$("mic").classList.add("listening");$("mic").textContent="● LISTENING";$("voiceState").textContent="LISTENING";state("LISTENING")};recognition.onresult=e=>send(e.results[0][0].transcript);recognition.onerror=e=>toast("Microphone: "+e.error+". Check Safari permission.");recognition.onend=()=>{listening=false;$("mic").classList.remove("listening");$("mic").textContent="🎙 SPEAK";$("voiceState").textContent="STANDBY";if($("avatarMode").textContent==="LISTENING")state("IDLE")};try{recognition.start()}catch(e){toast("Could not start microphone.")}};
function tick(){let d=new Date();$("clock").textContent=d.toLocaleTimeString("en-AU");$("date").textContent=d.toLocaleDateString("en-AU",{weekday:"short",day:"numeric",month:"short"})}tick();setInterval(tick,1000);$("memState").textContent=notes().length||"LOCAL";
fetch("/api/status").then(r=>r.json()).then(s=>{$("provider").textContent=s.ai_configured?s.provider.toUpperCase():"DEMO MODE";$("aiState").textContent=s.ai_configured?"LINKED":"DEMO"}).catch(()=>{$("provider").textContent="OFFLINE";$("aiState").textContent="OFFLINE"});
</script></body></html>'''
