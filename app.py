import os
import time
import json
import urllib.request
import urllib.error
from collections import defaultdict, deque

from flask import Flask, jsonify, request, render_template_string

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024

# Lightweight in-memory limits. These reset when the service restarts.
REQUESTS = defaultdict(deque)
RATE_LIMIT = 20
RATE_WINDOW = 60

PAGE = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>J.A.R.V.I.S. — Interface</title>
<style>
:root{--cyan:#55dfff;--blue:#168bff;--bg:#030b18;--panel:rgba(5,23,46,.82);--line:rgba(85,223,255,.35)}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 22% 45%,#092b52 0,#06152c 28%,#020711 72%);color:#d9f7ff;font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;min-height:100vh}
header{display:flex;justify-content:space-between;align-items:center;padding:18px 24px;border-bottom:1px solid var(--line);letter-spacing:.18em;color:var(--cyan)}
.brand{font-size:20px;font-weight:700}.status{font-size:11px;color:#8beaff}
main{max-width:1200px;margin:auto;padding:24px;display:grid;grid-template-columns:minmax(240px,.85fr) minmax(320px,1.15fr);gap:22px}
.panel{border:1px solid var(--line);background:var(--panel);border-radius:16px;box-shadow:0 0 30px #0077ff18;padding:20px;min-width:0}
.holo{min-height:510px;display:flex;flex-direction:column;align-items:center;justify-content:center;overflow:hidden;position:relative}
.holo:before,.holo:after{content:"";position:absolute;border:1px solid #25caff35;border-radius:50%;width:290px;height:290px;animation:spin 18s linear infinite}
.holo:after{width:340px;height:340px;border-style:dashed;animation-direction:reverse;animation-duration:30s}
@keyframes spin{to{transform:rotate(360deg)}}
figure{z-index:1;margin:0;width:min(76%,300px);filter:drop-shadow(0 0 18px #1baaff)}
figure svg{width:100%;height:auto}
.holo-label{z-index:1;color:var(--cyan);letter-spacing:.2em;font-size:12px;margin-top:14px}
.chat{display:flex;flex-direction:column;min-height:510px}
h2{font-size:13px;letter-spacing:.18em;color:var(--cyan);font-weight:600;margin:0 0 14px}
#messages{flex:1;overflow:auto;max-height:390px;padding-right:5px}
.msg{padding:12px 14px;border:1px solid #1d6384;border-radius:10px;margin:9px 0;background:#071a30;white-space:pre-wrap;overflow-wrap:anywhere}
.msg.user{border-color:#246fc0;background:#0a2140}
.controls{display:flex;gap:8px;margin:12px 0;flex-wrap:wrap}
button,select,textarea{font:inherit;color:#e5fbff;background:#071b32;border:1px solid var(--line);border-radius:9px;padding:10px}
button{cursor:pointer}button:hover{border-color:var(--cyan);box-shadow:0 0 12px #168bff55}
textarea{width:100%;min-height:70px;resize:vertical}
.sendrow{display:flex;gap:8px;margin-top:8px}.sendrow button{min-width:84px}
.small{font-size:11px;color:#91b8cb;margin-top:12px}
a{color:var(--cyan)}
@media(max-width:760px){main{grid-template-columns:1fr;padding:12px}.holo{min-height:340px}.chat{min-height:440px}header{padding:14px}}
</style>
</head>
<body>
<header><div class="brand">J.A.R.V.I.S.</div><div class="status">● CLOUD SYSTEM ONLINE</div></header>
<main>
<section class="panel holo">
<figure aria-label="Blue holographic assistant">
<svg viewBox="0 0 260 390" role="img">
<defs><linearGradient id="g" x1="0" x2="1"><stop stop-color="#167bff"/><stop offset=".5" stop-color="#9cf5ff"/><stop offset="1" stop-color="#167bff"/></linearGradient></defs>
<g fill="none" stroke="url(#g)" stroke-width="2.4">
<path d="M130 22c-35 0-55 28-55 65 0 24 9 39 21 51l-9 25-34 18c-19 10-27 30-31 54l-10 94h236l-10-94c-4-24-12-44-31-54l-34-18-9-25c12-12 21-27 21-51 0-37-20-65-55-65z" fill="#0a6dbb" fill-opacity=".16"/>
<path d="M83 81c15-18 79-18 94 0M96 111h23m22 0h23M130 138v26m-22 17h44M91 191l-20 91m98-91 20 91M108 183l-8 91m52-91 8 91M48 238h164M41 268h178"/>
<path d="M111 66q19-12 38 0M112 116q18 10 36 0" stroke-width="1.4"/>
</g>
<g fill="#8ceeff"><circle cx="106" cy="111" r="3"/><circle cx="154" cy="111" r="3"/><circle cx="130" cy="164" r="3"/></g>
</svg>
</figure>
<div class="holo-label">HOLOGRAPHIC ASSISTANT</div>
</section>
<section class="panel chat">
<h2>SECURE ASSISTANT CHANNEL</h2>
<div id="messages"><div class="msg">JARVIS: Systems ready. How may I assist?</div></div>
<div class="controls">
<button id="quick" type="button">QUICK MODE</button>
<button id="full" type="button">FULL MODE</button>
<button id="voice" type="button">VOICE: ON</button>
</div>
<textarea id="prompt" placeholder="Enter a message for JARVIS..."></textarea>
<div class="sendrow"><button id="send" type="button">SEND</button><button id="mic" type="button">MIC</button></div>
<div class="small">Voice input depends on browser support. Do not enter passwords, API keys, or private information.</div>
</section>
</main>
<script>
let mode="QUICK", voice=true;
const messages=document.getElementById("messages"), promptBox=document.getElementById("prompt");
function add(text,who){const d=document.createElement("div");d.className="msg "+(who==="user"?"user":"");d.textContent=(who==="user"?"YOU: ":"JARVIS: ")+text;messages.appendChild(d);messages.scrollTop=messages.scrollHeight;}
function speak(t){if(voice&&"speechSynthesis" in window){speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(t);u.lang="en-GB";u.rate=.94;speechSynthesis.speak(u);}}
async function send(){const message=promptBox.value.trim();if(!message)return;promptBox.value="";add(message,"user");document.getElementById("send").disabled=true;
try{const r=await fetch("/api/ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message,mode})});const data=await r.json();if(!r.ok)throw new Error(data.error||"Request failed");add(data.reply||"I couldn't form a response.","jarvis");speak(data.reply||"");}
catch(e){add("I couldn't reach the cloud AI service. "+e.message,"jarvis");}
finally{document.getElementById("send").disabled=false;}}
document.getElementById("send").onclick=send;
promptBox.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();send();}});
document.getElementById("quick").onclick=()=>{mode="QUICK";add("QUICK mode selected.","jarvis");};
document.getElementById("full").onclick=()=>{mode="FULL";add("FULL mode selected.","jarvis");};
document.getElementById("voice").onclick=e=>{voice=!voice;e.target.textContent="VOICE: "+(voice?"ON":"OFF");if(!voice&&"speechSynthesis"in window)speechSynthesis.cancel();};
document.getElementById("mic").onclick=()=>{const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){add("Speech recognition is not supported in this browser. You can type instead.","jarvis");return;}const rec=new SR();rec.lang="en-GB";rec.interimResults=false;rec.onresult=e=>{promptBox.value=e.results[0][0].transcript;send();};rec.onerror=()=>add("Microphone unavailable. Check browser microphone permission.","jarvis");rec.start();};
</script>
</body></html>
"""

def rate_limited(ip):
    now = time.time()
    q = REQUESTS[ip]
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        return True
    q.append(now)
    return False

@app.get("/")
def home():
    return render_template_string(PAGE)

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/api/status")
def status():
    return jsonify(
        status="online",
        provider=os.getenv("AI_PROVIDER_NAME", "Cloud AI"),
        configured=bool(os.getenv("AI_API_KEY"))
    )

@app.post("/api/ask")
def ask():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown").split(",")[0].strip()
    if rate_limited(ip):
        return jsonify(error="Too many requests. Please wait a minute and try again."), 429

    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    mode = str(data.get("mode", "QUICK")).upper()
    if not message:
        return jsonify(error="Please enter a message."), 400
    if len(message) > 4000:
        return jsonify(error="Message is too long."), 400

    api_key = os.getenv("AI_API_KEY", "").strip()
    base_url = os.getenv("AI_BASE_URL", "").strip().rstrip("/")
    model = os.getenv("AI_MODEL", "").strip()
    if not api_key or not base_url or not model:
        return jsonify(error="Cloud AI is not configured. Check the service environment settings with the account owner."), 503

    system_prompt = (
        "You are J.A.R.V.I.S., a calm, concise, refined British AI assistant. "
        "Be helpful, clear, and natural. Do not overuse formal filler. "
        "QUICK mode means answer briefly. FULL mode means explain with useful detail."
    )
    if mode == "FULL":
        system_prompt += " The user selected FULL mode; provide a more thorough, structured answer."

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": message}
        ],
        "temperature": 0.6
    }
    url = base_url + "/chat/completions"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json"
        },
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            result = json.loads(response.read().decode("utf-8"))
        reply = result["choices"][0]["message"]["content"]
        if isinstance(reply, list):
            reply = " ".join(str(part.get("text", "")) for part in reply if isinstance(part, dict))
        return jsonify(reply=str(reply).strip())
    except urllib.error.HTTPError as exc:
        # Do not return provider response bodies; they may contain sensitive diagnostics.
        return jsonify(error="The AI provider returned HTTP " + str(exc.code) + ". Check provider status and configuration."), 502
    except (urllib.error.URLError, TimeoutError):
        return jsonify(error="Could not connect to the AI provider. Try again shortly."), 502
    except (KeyError, IndexError, ValueError, TypeError):
        return jsonify(error="The AI provider returned an unexpected response."), 502
    except Exception:
        return jsonify(error="An unexpected server error occurred."), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
