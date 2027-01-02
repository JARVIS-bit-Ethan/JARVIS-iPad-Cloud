import os
import time
import json
import urllib.request
import urllib.error
from collections import defaultdict, deque
from flask import Flask, jsonify, request, render_template_string

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 64 * 1024
REQUESTS = defaultdict(deque)
RATE_LIMIT = 20
RATE_WINDOW = 60

PAGE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#06152a"><title>J.A.R.V.I.S. — Command Centre</title>
<style>
:root{--cyan:#61e7ff;--blue:#168bff;--bg:#030b18;--panel:rgba(5,23,46,.88);--line:rgba(85,223,255,.28);--muted:#91b8cb;--good:#65f5bd;--warn:#ffd477}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:radial-gradient(ellipse at 18% 25%,#0a3157 0,#06152c 32%,#020711 78%);color:#d9f7ff;font:14px/1.5 system-ui,-apple-system,Segoe UI,sans-serif;min-height:100vh}
header{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:14px 20px;border-bottom:1px solid var(--line);background:#031020dd;position:sticky;top:0;z-index:10;backdrop-filter:blur(14px)}.brand{font-weight:800;letter-spacing:.2em;color:var(--cyan);font-size:19px}.status{font-size:11px;color:var(--good);letter-spacing:.12em}.head-actions{display:flex;gap:8px;flex-wrap:wrap}
button,input,select,textarea{font:inherit;color:#e5fbff;background:#071b32;border:1px solid var(--line);border-radius:9px;padding:9px}button{cursor:pointer}button:hover{border-color:var(--cyan);box-shadow:0 0 12px #168bff55}button:disabled{opacity:.5;cursor:wait}.primary{background:#07508b;border-color:#45cfff}.danger{border-color:#a85a69}.muted{color:var(--muted)}
nav{display:flex;gap:7px;overflow:auto;padding:10px 16px;border-bottom:1px solid #17415c;scrollbar-width:thin}nav button{white-space:nowrap;font-size:12px;letter-spacing:.08em}.active{background:#0b4770;border-color:var(--cyan)}
main{max-width:1500px;margin:auto;padding:18px;display:grid;grid-template-columns:minmax(260px,.78fr) minmax(350px,1.22fr);gap:16px}.panel{border:1px solid var(--line);background:var(--panel);border-radius:16px;box-shadow:0 0 30px #0077ff18;padding:16px;min-width:0}.holo{min-height:490px;display:flex;flex-direction:column;align-items:center;justify-content:center;overflow:hidden;position:relative}.holo:before,.holo:after{content:"";position:absolute;border:1px solid #25caff35;border-radius:50%;width:270px;height:270px;animation:spin 18s linear infinite}.holo:after{width:330px;height:330px;border-style:dashed;animation-direction:reverse;animation-duration:30s}@keyframes spin{to{transform:rotate(360deg)}}figure{z-index:1;margin:0;width:min(76%,290px);filter:drop-shadow(0 0 18px #1baaff)}figure svg{width:100%;height:auto}.holo-label{z-index:1;color:var(--cyan);letter-spacing:.2em;font-size:11px;margin-top:12px}.telemetry{z-index:1;display:flex;gap:14px;margin-top:14px;color:var(--muted);font-size:10px;letter-spacing:.1em}
.chat{display:flex;flex-direction:column;min-height:490px}.section-title{font-size:12px;letter-spacing:.17em;color:var(--cyan);font-weight:700;margin:0 0 12px}.chatlog{height:330px;min-height:190px;max-height:48vh;overflow-y:auto;overscroll-behavior:contain;padding:4px 8px 4px 0;border-bottom:1px solid #17415c}.msg{padding:10px 12px;border:1px solid #1d6384;border-radius:10px;margin:8px 0;background:#071a30;white-space:pre-wrap;overflow-wrap:anywhere}.msg.user{border-color:#246fc0;background:#0a2140}.controls,.row{display:flex;gap:8px;margin:9px 0;flex-wrap:wrap}.sendrow{display:flex;gap:8px;margin-top:8px}.sendrow textarea{flex:1;min-height:54px;resize:vertical}.small{font-size:11px;color:var(--muted);margin-top:8px}
.workspace{grid-column:1/-1;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.tile{min-height:145px}.tile h3{margin:0 0 10px;color:var(--cyan);font-size:12px;letter-spacing:.12em}.field{display:grid;gap:5px;margin:8px 0}.field input,.field textarea,.field select{width:100%;min-width:0}.field textarea{min-height:68px}.list{display:grid;gap:7px;margin-top:10px}.item{display:flex;justify-content:space-between;align-items:center;gap:8px;background:#06182c;border:1px solid #16445f;border-radius:9px;padding:8px;overflow-wrap:anywhere}.item-main{min-width:0}.item small{display:block;color:var(--muted)}.item a{color:var(--cyan);text-decoration:none}.item-actions{display:flex;gap:5px;flex-shrink:0}.item-actions button{padding:5px 8px;font-size:11px}.hidden{display:none!important}.tab-content{grid-column:1/-1}.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.linkgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:9px}.linkcard{display:block;padding:13px;border:1px solid var(--line);border-radius:10px;background:#06182c;color:var(--cyan);text-decoration:none}.linkcard span{display:block;color:var(--muted);font-size:11px}.foot{max-width:1500px;margin:0 auto;padding:0 18px 24px;color:#7899ae;font-size:11px}
@media(max-width:850px){main{grid-template-columns:1fr;padding:10px}.holo{min-height:330px}.chat{min-height:420px}.workspace{grid-template-columns:repeat(2,minmax(0,1fr))}.chatlog{height:290px;max-height:42vh}}
@media(max-width:560px){header{padding:11px}.brand{font-size:16px}.status{display:none}.workspace,.grid2{grid-template-columns:1fr}.panel{padding:13px}.holo{min-height:300px}.head-actions button{font-size:11px;padding:7px}}

/* Human hologram and modular armour animation */
.jarvis-stage{width:min(100%,360px);height:440px;margin:0;position:relative;display:grid;place-items:center;isolation:isolate}
.jarvis-stage:before{content:"";position:absolute;width:245px;height:245px;bottom:3px;border:1px solid #48dfff66;border-radius:50%;box-shadow:0 0 28px #08aaff55,inset 0 0 22px #08aaff22;transform:perspective(260px) rotateX(68deg)}
#jarvisAvatar{width:100%;height:100%;overflow:visible;filter:drop-shadow(0 0 7px #22caff88);animation:avatarFloat 5s ease-in-out infinite}
@keyframes avatarFloat{0%,100%{transform:translateY(3px)}50%{transform:translateY(-5px)}}
.talkMouth{opacity:0;transform-box:fill-box;transform-origin:center;transition:opacity .08s}
#jarvisAvatar.is-speaking .talkMouth{opacity:1;animation:mouthTalk .19s ease-in-out infinite alternate}
#jarvisAvatar.is-speaking .mouthLine{opacity:.25}
@keyframes mouthTalk{from{transform:scaleY(.35) scaleX(.8)}to{transform:scaleY(2.7) scaleX(1.12)}}
.eyeGroup{transform-box:fill-box;transform-origin:center;animation:blink 5.7s infinite}
@keyframes blink{0%,45%,48%,100%{transform:scaleY(1)}46%,47%{transform:scaleY(.08)}}
.avatar-body{transition:opacity .45s,filter .45s}
.jarvis-stage.suited .avatar-body{opacity:.15;filter:blur(1px)}
.armourPiece{opacity:0;transform-box:fill-box;transform-origin:center;pointer-events:none}
.jarvis-stage.suited .armourPiece{opacity:1}
.jarvis-stage.suiting .helmet{animation:helmetIn .8s .05s both}
.jarvis-stage.suiting .leftArm{animation:leftIn .7s .25s both}
.jarvis-stage.suiting .rightArm{animation:rightIn .7s .38s both}
.jarvis-stage.suiting .leftShoulder{animation:leftIn .65s .55s both}
.jarvis-stage.suiting .rightShoulder{animation:rightIn .7s .68s both}
.jarvis-stage.suiting .chest{animation:chestIn .85s .85s both}
.jarvis-stage.suiting .waist{animation:chestIn .6s 1.15s both}
.jarvis-stage.suiting .legs{animation:legsIn .8s 1.35s both}
@keyframes helmetIn{from{opacity:0;transform:translateY(-190px) scale(.55) rotate(-15deg)}to{opacity:1;transform:none}}
@keyframes leftIn{from{opacity:0;transform:translate(-180px,30px) rotate(-45deg)}to{opacity:1;transform:none}}
@keyframes rightIn{from{opacity:0;transform:translate(180px,30px) rotate(45deg)}to{opacity:1;transform:none}}
@keyframes chestIn{from{opacity:0;transform:translateY(-100px) scale(.7)}to{opacity:1;transform:none}}
@keyframes legsIn{from{opacity:0;transform:translateY(170px) scale(.8)}to{opacity:1;transform:none}}
.jarvis-stage.unsuiting .armourPiece{animation:armourOut .55s ease-in both}
@keyframes armourOut{to{opacity:0;transform:translateY(-45px) scale(.7)}}
.suit-controls{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin-top:8px}
.suit-status{font-size:10px;letter-spacing:.12em;color:#8bdfff;margin-top:5px;text-align:center}
@media(max-width:850px){.jarvis-stage{height:315px;max-width:290px}.holo{min-height:390px}}

</style></head><body>
<header><div><div class="brand">J.A.R.V.I.S.</div><div class="muted" style="font-size:10px;letter-spacing:.16em">PERSONAL COMMAND CENTRE</div></div><div class="head-actions"><span class="status" id="systemStatus">● CHECKING SYSTEM</span><button id="backupTop">BACKUP</button><button id="restoreTop">RESTORE</button></div></header>
<nav id="nav"><button class="active" data-tab="home">HOME</button><button data-tab="contacts">CONTACTS</button><button data-tab="launcher">APP LAUNCHER</button><button data-tab="missions">MISSION CONTROL</button><button data-tab="intelligence">INTELLIGENCE</button><button data-tab="smart">SMART HOME</button><button data-tab="study">STUDY MODE</button><button data-tab="media">ENTERTAINMENT</button><button data-tab="memory">MEMORY</button><button data-tab="settings">SYSTEM</button></nav>
<main>
<section id="home" class="tab-content"><div class="grid2">
<section class="panel holo"><figure class="jarvis-stage" aria-label="Animated blue holographic JARVIS avatar">
<svg id="jarvisAvatar" viewBox="0 0 360 500" role="img" xmlns="http://www.w3.org/2000/svg">
<defs>
 <linearGradient id="skin" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#d7fbff" stop-opacity=".9"/><stop offset=".48" stop-color="#54c8ef" stop-opacity=".68"/><stop offset="1" stop-color="#1676bd" stop-opacity=".72"/></linearGradient>
 <linearGradient id="shirt" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#b9f5ff" stop-opacity=".55"/><stop offset="1" stop-color="#0879c5" stop-opacity=".25"/></linearGradient>
 <linearGradient id="armourRed" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffb0a0"/><stop offset=".35" stop-color="#d92d35"/><stop offset="1" stop-color="#64131f"/></linearGradient>
 <linearGradient id="armourGold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff0a2"/><stop offset=".45" stop-color="#e7a52d"/><stop offset="1" stop-color="#80501a"/></linearGradient>
 <radialGradient id="core"><stop stop-color="#fff"/><stop offset=".25" stop-color="#a8ffff"/><stop offset=".7" stop-color="#16caff"/><stop offset="1" stop-color="#0870d0" stop-opacity=".3"/></radialGradient>
 <filter id="holoGlow"><feGaussianBlur stdDeviation="4" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<g class="avatar-body" filter="url(#holoGlow)" stroke="#8beeff" stroke-linejoin="round">
 <!-- shoulders, shirt and torso -->
 <path d="M180 238 C145 238 111 250 82 269 C61 283 50 322 43 407 L317 407 C310 322 299 283 278 269 C249 250 215 238 180 238Z" fill="url(#shirt)" stroke-width="2.2"/>
 <path d="M145 242 L180 279 L215 242 L229 260 L180 300 L131 260Z" fill="#b9f5ff" fill-opacity=".22" stroke-width="1.6"/>
 <path d="M180 300 L180 405 M103 302 L91 400 M257 302 L269 400" fill="none" opacity=".55"/>
 <!-- neck -->
 <path d="M151 205 L151 250 Q180 272 209 250 L209 205Z" fill="url(#skin)" stroke-width="2"/>
 <!-- ears and head -->
 <ellipse cx="111" cy="145" rx="13" ry="23" fill="url(#skin)"/><ellipse cx="249" cy="145" rx="13" ry="23" fill="url(#skin)"/>
 <path d="M113 133 C112 75 139 39 180 39 C221 39 248 75 247 133 L240 183 C235 221 208 244 180 247 C152 244 125 221 120 183Z" fill="url(#skin)" stroke-width="2.3"/>
 <!-- hair silhouette -->
 <path d="M113 126 C104 83 122 38 164 27 C195 18 232 35 245 67 C251 83 250 105 247 122 C235 105 229 88 226 72 C202 91 164 96 128 89 C127 104 122 117 113 126Z" fill="#0b2942" fill-opacity=".9" stroke="#8beeff" stroke-width="2"/>
 <path d="M128 89 Q151 59 176 57 Q206 55 229 74" fill="none" stroke="#b9f8ff" stroke-width="2" opacity=".7"/>
 <!-- brows and eyes -->
 <path d="M132 132 Q151 119 168 132 M192 132 Q209 119 228 132" fill="none" stroke="#073b60" stroke-width="5" stroke-linecap="round"/>
 <g class="eyeGroup"><path d="M132 148 Q150 135 169 148 Q151 162 132 148Z M191 148 Q210 135 228 148 Q209 162 191 148Z" fill="#e5ffff" fill-opacity=".9" stroke="#0879b8" stroke-width="1.5"/>
 <ellipse cx="151" cy="148" rx="5" ry="7" fill="#063f68"/><ellipse cx="209" cy="148" rx="5" ry="7" fill="#063f68"/><circle cx="153" cy="145" r="1.8" fill="#fff"/><circle cx="211" cy="145" r="1.8" fill="#fff"/></g>
 <!-- nose, cheeks, mouth -->
 <path d="M180 151 L174 184 Q180 191 188 184" fill="none" stroke="#0b6799" stroke-width="2.4" stroke-linecap="round"/>
 <path d="M139 181 Q150 190 164 184 M196 184 Q210 190 221 181" fill="none" stroke="#8beeff" opacity=".55"/>
 <path class="mouthLine" d="M157 207 Q180 216 203 207" fill="none" stroke="#073b60" stroke-width="4" stroke-linecap="round"/>
 <ellipse class="talkMouth" cx="180" cy="208" rx="13" ry="2" fill="#06243c" stroke="#bafaff" stroke-width="1.5"/>
 <!-- shirt details -->
 <path d="M180 280 L167 300 L180 313 L193 300Z" fill="#c9fbff" fill-opacity=".35" stroke-width="1.5"/>
 <path d="M78 285 L110 322 M282 285 L250 322" fill="none" stroke-width="2" opacity=".7"/>
</g>
<!-- individually animated armour components, hidden until suit-up -->
<g class="armourPiece helmet" fill="url(#armourRed)" stroke="#ffd77c" stroke-width="2"><path d="M112 121 Q105 52 180 34 Q255 52 248 121 L229 109 L220 82 Q180 101 140 82 L131 109Z"/><path d="M132 142 Q180 126 228 142 L220 176 Q180 190 140 176Z" fill="url(#armourGold)"/><path d="M141 147h31m17 0h31" stroke="#75f4ff" stroke-width="4"/></g>
<g class="armourPiece chest" fill="url(#armourRed)" stroke="#ffd77c" stroke-width="2"><path d="M128 249 L180 282 L232 249 L267 275 L248 388 L112 388 L93 275Z"/><path d="M180 282 L180 387" fill="none" stroke="#ffcf68"/><circle cx="180" cy="324" r="25" fill="url(#core)" stroke="#c9ffff" stroke-width="3"/></g>
<g class="armourPiece leftArm" fill="url(#armourRed)" stroke="#ffd77c" stroke-width="2"><path d="M88 271 L56 296 L43 374 L72 392 L105 309Z"/></g>
<g class="armourPiece rightArm" fill="url(#armourRed)" stroke="#ffd77c" stroke-width="2"><path d="M272 271 L304 296 L317 374 L288 392 L255 309Z"/></g>
<g class="armourPiece leftShoulder" fill="url(#armourGold)" stroke="#ffe6a0" stroke-width="2"><path d="M92 262 Q115 242 145 251 L130 293 L82 302Z"/></g>
<g class="armourPiece rightShoulder" fill="url(#armourGold)" stroke="#ffe6a0" stroke-width="2"><path d="M268 262 Q245 242 215 251 L230 293 L278 302Z"/></g>
<g class="armourPiece waist" fill="url(#armourGold)" stroke="#ffe6a0" stroke-width="2"><path d="M112 385 H248 L239 414 H121Z"/></g>
<g class="armourPiece legs" fill="url(#armourRed)" stroke="#ffd77c" stroke-width="2"><path d="M122 408 H174 L168 485 H111Z M186 408 H238 L249 485 H192Z"/></g>
<g class="scanLines" stroke="#a7f6ff" opacity=".25"><path d="M40 98H320 M32 220H328 M30 420H330"/></g>
</svg>
</figure><div class="holo-label">J.A.R.V.I.S. · HOLOGRAPHIC AVATAR</div><div class="suit-controls"><button id="suitUp" class="primary">SUIT UP</button><button id="removeArmour">REMOVE ARMOUR</button></div><div id="suitStatus" class="suit-status">CASUAL ATTIRE · SYSTEM READY</div><div class="telemetry"><span>AI LINK <b id="aiState">CHECKING</b></span><span>VOICE <b id="voiceState">READY</b></span></div></section>
<section class="panel chat"><h2 class="section-title">SECURE ASSISTANT CHANNEL</h2><div id="messages" class="chatlog" aria-live="polite"><div class="msg">JARVIS: Systems ready. How may I assist?</div></div><div class="controls"><button id="quick" class="active">QUICK MODE</button><button id="full">FULL MODE</button><button id="voice">VOICE: ON</button><button id="mic">MIC</button></div><div class="sendrow"><textarea id="prompt" placeholder="Enter a message for JARVIS…"></textarea><button id="send" class="primary">SEND</button></div><div class="small">Chat stays in its own scroll area. Browser voice features vary by iPad and browser.</div></section></div></section>
<section id="contacts" class="tab-content hidden"><div class="panel"><h2 class="section-title">CONTACTS DATABASE</h2><div class="grid2"><div><div class="field"><label>Name</label><input id="cName" placeholder="Contact name"></div><div class="field"><label>Phone number</label><input id="cPhone" type="tel" placeholder="Phone number"></div><div class="field"><label>Email</label><input id="cEmail" type="email" placeholder="Email address"></div><button id="addContact" class="primary">SAVE CONTACT</button></div><div><p class="muted">Contacts are saved in this browser on this device. Use Backup to export a copy before clearing browser data.</p><div id="contactList" class="list"></div></div></div></div></section>
<section id="launcher" class="tab-content hidden"><div class="panel"><h2 class="section-title">APP & WEBSITE LAUNCHER</h2><div class="grid2"><div><div class="field"><label>Shortcut name</label><input id="lName" placeholder="e.g. Maps"></div><div class="field"><label>Website or app link</label><input id="lUrl" placeholder="https://… or supported app link"></div><button id="addLink" class="primary">ADD SHORTCUT</button></div><div><p class="muted">Shortcuts open links supported by iPadOS. A website cannot launch or control every installed app.</p><div id="linkList" class="list"></div></div></div><h3 class="section-title" style="margin-top:20px">QUICK LINKS</h3><div class="linkgrid"><a class="linkcard" target="_blank" rel="noopener" href="https://www.google.com/maps">Maps<span>Open maps</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.youtube.com">YouTube<span>Video</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.google.com">Search<span>Web search</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.wikipedia.org">Wikipedia<span>Reference</span></a></div></div></section>
<section id="missions" class="tab-content hidden"><div class="panel"><h2 class="section-title">MISSION CONTROL — TASKS & REMINDERS</h2><div class="grid2"><div><div class="field"><label>Mission / task</label><input id="taskText" placeholder="What needs doing?"></div><div class="field"><label>Due date (optional)</label><input id="taskDate" type="date"></div><button id="addTask" class="primary">ADD MISSION</button></div><div><div id="taskList" class="list"></div></div></div></div></section>
<section id="intelligence" class="tab-content hidden"><div class="panel"><h2 class="section-title">INTELLIGENCE CENTRE</h2><p class="muted">Open trusted information services. These links do not imply a live data feed inside JARVIS.</p><div class="linkgrid"><a class="linkcard" target="_blank" rel="noopener" href="https://www.bom.gov.au/sa/forecasts/victor-harbor.shtml">Local weather<span>Bureau of Meteorology</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.abc.net.au/news/">News<span>ABC News</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.google.com/maps/dir/">Travel planner<span>Directions and routes</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.timeanddate.com/calendar/">Calendar<span>Calendar reference</span></a></div><div class="field"><label>Travel notes / itinerary</label><textarea id="travelNotes" placeholder="Save trip notes, places to visit, or packing reminders…"></textarea></div><button id="saveTravel">SAVE TRAVEL NOTES</button></div></section>
<section id="smart" class="tab-content hidden"><div class="panel"><h2 class="section-title">SMART HOME CONTROL SHORTCUTS</h2><p class="muted">Add links to compatible smart-home dashboards. Actual device control requires a supported service and account connection.</p><div class="grid2"><div><div class="field"><label>Device / room name</label><input id="sName" placeholder="e.g. Living room lights"></div><div class="field"><label>Control page URL</label><input id="sUrl" placeholder="https://…"></div><button id="addSmart" class="primary">SAVE CONTROL LINK</button></div><div id="smartList" class="list"></div></div></div></section>
<section id="study" class="tab-content hidden"><div class="panel"><h2 class="section-title">STUDY MODE</h2><p class="muted">Ask JARVIS to explain a topic, make practice questions, or help you understand a problem step by step.</p><div class="field"><label>What are you studying?</label><textarea id="studyPrompt" placeholder="Explain fractions with a simple example…"></textarea></div><button id="studyAsk" class="primary">ASK JARVIS IN STUDY MODE</button></div></section>
<section id="media" class="tab-content hidden"><div class="panel"><h2 class="section-title">ENTERTAINMENT CENTRE</h2><div class="linkgrid"><a class="linkcard" target="_blank" rel="noopener" href="https://music.youtube.com">YouTube Music<span>Music service</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://open.spotify.com">Spotify<span>Music service</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.youtube.com">YouTube<span>Videos</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.apple.com/au/apple-arcade/">Apple Arcade<span>Games information</span></a></div><p class="muted">Playback and subscriptions are handled by the linked services.</p></div></section>
<section id="memory" class="tab-content hidden"><div class="panel"><h2 class="section-title">J.A.R.V.I.S. MEMORY NOTES</h2><p class="muted">These notes are stored locally in this browser, not automatically sent to the AI provider.</p><div class="field"><label>Memory note</label><textarea id="memoryText" placeholder="A project detail or preference to keep…"></textarea></div><button id="addMemory" class="primary">SAVE MEMORY</button><div id="memoryList" class="list"></div></div></section>
<section id="settings" class="tab-content hidden"><div class="panel"><h2 class="section-title">SYSTEM DIAGNOSTICS & RECOVERY</h2><div class="grid2"><div><div class="item"><span>Dashboard</span><b id="dashDiag">Checking</b></div><div class="item"><span>AI provider configuration</span><b id="providerDiag">Checking</b></div><div class="item"><span>Browser storage</span><b id="storageDiag">Checking</b></div><div class="item"><span>Speech synthesis</span><b id="speechDiag">Checking</b></div><div class="item"><span>Speech recognition</span><b id="recognitionDiag">Checking</b></div></div><div><p class="muted">Backups include contacts, shortcuts, missions, memory notes, smart-home links and travel notes. Keep a copy somewhere safe.</p><div class="row"><button id="backupBtn" class="primary">DOWNLOAD BACKUP</button><button id="restoreBtn">RESTORE BACKUP</button><input id="restoreFile" type="file" accept="application/json,.json" class="hidden"></div><button id="clearBtn" class="danger">CLEAR LOCAL DATA</button><p class="small">Clear local data cannot be undone unless you have a backup. This dashboard's app lock is not a replacement for your iPad passcode.</p></div></div></div></section>
</main><div class="foot">J.A.R.V.I.S. CLOUD INTERFACE · Keep private credentials out of chat and saved notes. This website cannot replace iPadOS or directly control all device features.</div>
<script>
const $=id=>document.getElementById(id);let mode='QUICK',voice=true;
const KEY='jarvisCommandCentreV1';const empty={contacts:[],links:[],tasks:[],memories:[],smart:[],travel:''};let db={...empty};
function load(){try{const v=JSON.parse(localStorage.getItem(KEY)||'{}');db={...empty,...v};}catch(e){db={...empty};}renderAll();}
function persist(){try{localStorage.setItem(KEY,JSON.stringify(db));$('storageDiag').textContent='Available';}catch(e){$('storageDiag').textContent='Unavailable';alert('Browser storage is unavailable. Download a backup if possible.');}}
function safeUrl(s){try{const u=new URL(s);return ['http:','https:','mailto:','tel:'].includes(u.protocol)?u.href:null;}catch(e){return null;}}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function itemRow(main,sub,actions=''){return `<div class="item"><div class="item-main">${main}${sub?`<small>${sub}</small>`:''}</div><div class="item-actions">${actions}</div></div>`;}
function renderContacts(){$('contactList').innerHTML=db.contacts.map((c,i)=>itemRow(`<b>${esc(c.name)}</b>`,`${esc(c.phone||'No phone')} · ${esc(c.email||'No email')}`,`${c.phone?`<a href="tel:${encodeURIComponent(c.phone)}">Call</a><a href="sms:${encodeURIComponent(c.phone)}">Text</a>`:''}${c.email?`<a href="mailto:${encodeURIComponent(c.email)}">Email</a>`:''}<button data-del="contacts" data-i="${i}">Delete</button>`)).join('')||'<p class="muted">No contacts saved yet.</p>';}
function renderLinks(){$('linkList').innerHTML=db.links.map((x,i)=>itemRow(`<b>${esc(x.name)}</b>`,`<a href="${esc(safeUrl(x.url)||'#')}" target="_blank" rel="noopener">${esc(x.url)}</a>`,`<button data-open="${i}">Open</button><button data-del="links" data-i="${i}">Delete</button>`)).join('')||'<p class="muted">No custom shortcuts saved.</p>';}
function renderTasks(){$('taskList').innerHTML=db.tasks.map((t,i)=>itemRow(`<label><input type="checkbox" data-task="${i}" ${t.done?'checked':''}> ${esc(t.text)}</label>`,esc(t.date||'No due date'),`<button data-del="tasks" data-i="${i}">Delete</button>`)).join('')||'<p class="muted">No missions yet.</p>';}
function renderMemories(){$('memoryList').innerHTML=db.memories.map((m,i)=>itemRow(esc(m), '',`<button data-del="memories" data-i="${i}">Delete</button>`)).join('')||'<p class="muted">No saved notes.</p>';}
function renderSmart(){$('smartList').innerHTML=db.smart.map((s,i)=>itemRow(`<b>${esc(s.name)}</b>`,`<a href="${esc(safeUrl(s.url)||'#')}" target="_blank" rel="noopener">Open control page</a>`,`<button data-del="smart" data-i="${i}">Delete</button>`)).join('')||'<p class="muted">No smart-home links saved.</p>';}
function renderAll(){renderContacts();renderLinks();renderTasks();renderMemories();renderSmart();$('travelNotes').value=db.travel||'';}
function addMsg(t,who='jarvis'){const d=document.createElement('div');d.className='msg '+(who==='user'?'user':'');d.textContent=(who==='user'?'YOU: ':'JARVIS: ')+t;$('messages').appendChild(d);$('messages').scrollTop=$('messages').scrollHeight;}
function speak(t){if(voice&&'speechSynthesis'in window){speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(t);u.lang='en-GB';u.rate=.94;const avatar=$('jarvisAvatar');u.onstart=()=>avatar&&avatar.classList.add('is-speaking');u.onend=()=>avatar&&avatar.classList.remove('is-speaking');u.onerror=()=>avatar&&avatar.classList.remove('is-speaking');speechSynthesis.speak(u);}}
async function ask(message,chosenMode=mode){if(!message.trim())return;addMsg(message,'user');$('send').disabled=true;try{const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,mode:chosenMode})});const data=await r.json();if(!r.ok)throw new Error(data.error||'Request failed');addMsg(data.reply||'I could not form a response.');speak(data.reply||'');}catch(e){addMsg('I could not reach the cloud AI service. '+e.message);}finally{$('send').disabled=false;}}
$('send').onclick=()=>{const v=$('prompt').value.trim();$('prompt').value='';ask(v);};$('prompt').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('send').click();}});
$('quick').onclick=()=>{mode='QUICK';$('quick').classList.add('active');$('full').classList.remove('active');addMsg('QUICK mode selected.');};$('full').onclick=()=>{mode='FULL';$('full').classList.add('active');$('quick').classList.remove('active');addMsg('FULL mode selected.');};
$('voice').onclick=()=>{voice=!voice;$('voice').textContent='VOICE: '+(voice?'ON':'OFF');if(!voice&&'speechSynthesis'in window)speechSynthesis.cancel();};
$('mic').onclick=()=>{const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){addMsg('Speech recognition is not supported in this browser. Use iPad keyboard dictation or type instead.');return;}const rec=new SR();rec.lang='en-GB';rec.interimResults=false;rec.onresult=e=>ask(e.results[0][0].transcript);rec.onerror=()=>addMsg('Microphone unavailable. Check browser microphone permission.');try{rec.start();}catch(e){addMsg('Could not start microphone. Try again or use keyboard dictation.');}};
$('nav').addEventListener('click',e=>{const b=e.target.closest('button[data-tab]');if(!b)return;document.querySelectorAll('.tab-content').forEach(x=>x.classList.add('hidden'));$(b.dataset.tab).classList.remove('hidden');document.querySelectorAll('nav button').forEach(x=>x.classList.toggle('active',x===b));});
$('addContact').onclick=()=>{const name=$('cName').value.trim(),phone=$('cPhone').value.trim(),email=$('cEmail').value.trim();if(!name){alert('Enter a contact name.');return;}db.contacts.push({name,phone,email});persist();renderContacts();$('cName').value=$('cPhone').value=$('cEmail').value='';};
$('addLink').onclick=()=>{const name=$('lName').value.trim(),url=safeUrl($('lUrl').value.trim());if(!name||!url){alert('Enter a name and a valid http, https, mailto or tel link.');return;}db.links.push({name,url});persist();renderLinks();$('lName').value=$('lUrl').value='';};
$('addTask').onclick=()=>{const text=$('taskText').value.trim();if(!text)return;db.tasks.push({text,date:$('taskDate').value,done:false});persist();renderTasks();$('taskText').value='';$('taskDate').value='';};
$('addMemory').onclick=()=>{const v=$('memoryText').value.trim();if(!v)return;db.memories.unshift(v);persist();renderMemories();$('memoryText').value='';};
$('addSmart').onclick=()=>{const name=$('sName').value.trim(),url=safeUrl($('sUrl').value.trim());if(!name||!url){alert('Enter a name and a valid URL.');return;}db.smart.push({name,url});persist();renderSmart();$('sName').value=$('sUrl').value='';};
$('saveTravel').onclick=()=>{db.travel=$('travelNotes').value;persist();alert('Travel notes saved on this device.');};
$('studyAsk').onclick=()=>{const v=$('studyPrompt').value.trim();if(v)ask('STUDY MODE: Please teach me this step by step, check my understanding, and do not simply give me answers to graded work. Topic: '+v,'FULL');};
document.addEventListener('click',e=>{const d=e.target.closest('[data-del]');if(d){const key=d.dataset.del;db[key].splice(Number(d.dataset.i),1);persist();renderAll();}const o=e.target.closest('[data-open]');if(o){const x=db.links[Number(o.dataset.open)];if(x)window.open(x.url,'_blank','noopener');}});
document.addEventListener('change',e=>{if(e.target.matches('[data-task]')){db.tasks[Number(e.target.dataset.task)].done=e.target.checked;persist();renderTasks();}});
function backup(){const blob=new Blob([JSON.stringify({format:'JARVIS_BACKUP_V1',created:new Date().toISOString(),data:db},null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='JARVIS_Backup_'+new Date().toISOString().slice(0,10)+'.json';a.click();URL.revokeObjectURL(a.href);}
function restore(file){const r=new FileReader();r.onload=()=>{try{const parsed=JSON.parse(r.result);const incoming=parsed.data||parsed;if(!incoming||typeof incoming!=='object')throw new Error('Invalid backup');db={...empty,...incoming};persist();renderAll();alert('Backup restored.');}catch(e){alert('That backup file could not be read.');}};r.readAsText(file);}
$('backupBtn').onclick=backup;$('backupTop').onclick=backup;$('restoreBtn').onclick=()=>$('restoreFile').click();$('restoreTop').onclick=()=>$('restoreFile').click();$('restoreFile').onchange=e=>{if(e.target.files[0])restore(e.target.files[0]);e.target.value='';};
$('clearBtn').onclick=()=>{if(confirm('Clear all JARVIS contacts, shortcuts, missions, notes and travel data from this browser? This cannot be undone without a backup.')){db={...empty};persist();renderAll();}};
async function diagnostics(){ $('dashDiag').textContent='Online';$('speechDiag').textContent=('speechSynthesis'in window)?'Available':'Unavailable';$('recognitionDiag').textContent=(window.SpeechRecognition||window.webkitSpeechRecognition)?'Available':'Not supported';$('voiceState').textContent=('speechSynthesis'in window)?'READY':'LIMITED';try{const r=await fetch('/api/status');const s=await r.json();$('providerDiag').textContent=s.configured?'Configured':'Needs setup';$('aiState').textContent=s.configured?'READY':'CHECK';$('systemStatus').textContent=s.configured?'● CLOUD AI READY':'● DASHBOARD ONLINE';}catch(e){$('providerDiag').textContent='Unreachable';$('aiState').textContent='OFFLINE';$('systemStatus').textContent='● PARTIAL CONNECTION';}}
load();diagnostics();

const holoStage=document.querySelector('.jarvis-stage');
function suitUp(){
 if(!holoStage)return;
 holoStage.classList.remove('unsuiting');holoStage.classList.remove('suited');
 void holoStage.offsetWidth;holoStage.classList.add('suiting');
 $('suitStatus').textContent='ARMOUR DEPLOYMENT · COMPONENTS LOCKING';
 window.setTimeout(()=>{holoStage.classList.remove('suiting');holoStage.classList.add('suited');$('suitStatus').textContent='IRON MAN ARMOUR · ALL SYSTEMS ONLINE';},2300);
}
function removeArmour(){
 if(!holoStage)return;
 holoStage.classList.remove('suiting');holoStage.classList.add('unsuiting');
 $('suitStatus').textContent='ARMOUR RETRACTION · STANDING BY';
 window.setTimeout(()=>{holoStage.classList.remove('unsuiting','suited');$('suitStatus').textContent='CASUAL ATTIRE · SYSTEM READY';},650);
}
$('suitUp')?.addEventListener('click',suitUp);
$('removeArmour')?.addEventListener('click',removeArmour);

</script></body></html>'''


def rate_limited(ip):
    now = time.time()
    q = REQUESTS[ip]
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        return True
    q.append(now)
    return False


@app.get('/')
def home():
    return render_template_string(PAGE)


@app.get('/health')
def health():
    return jsonify(status='ok')


@app.get('/api/status')
def status():
    return jsonify(status='online', provider=os.getenv('AI_PROVIDER_NAME', 'Cloud AI'), configured=bool(os.getenv('AI_API_KEY') and os.getenv('AI_BASE_URL') and os.getenv('AI_MODEL')))


@app.post('/api/ask')
def ask():
    ip = request.headers.get('X-Forwarded-For', request.remote_addr or 'unknown').split(',')[0].strip()
    if rate_limited(ip):
        return jsonify(error='Too many requests. Please wait a minute and try again.'), 429
    data = request.get_json(silent=True) or {}
    message = str(data.get('message', '')).strip()
    mode = str(data.get('mode', 'QUICK')).upper()
    if not message:
        return jsonify(error='Please enter a message.'), 400
    if len(message) > 4000:
        return jsonify(error='Message is too long.'), 400
    api_key = os.getenv('AI_API_KEY', '').strip()
    base_url = os.getenv('AI_BASE_URL', '').strip().rstrip('/')
    model = os.getenv('AI_MODEL', '').strip()
    if not api_key or not base_url or not model:
        return jsonify(error='Cloud AI is not configured. Check the service environment settings with the account owner.'), 503
    system_prompt = ('You are J.A.R.V.I.S., a calm, concise, refined British AI assistant. Be helpful, clear, and natural. Do not overuse formal filler. QUICK mode means answer briefly. FULL mode means explain with useful detail.')
    if mode == 'FULL':
        system_prompt += ' The user selected FULL mode; provide a more thorough, structured answer.'
    payload = {'model': model, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': message}], 'temperature': 0.6}
    req = urllib.request.Request(base_url + '/chat/completions', data=json.dumps(payload).encode('utf-8'), headers={'Authorization': 'Bearer ' + api_key, 'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            result = json.loads(response.read().decode('utf-8'))
        reply = result['choices'][0]['message']['content']
        if isinstance(reply, list):
            reply = ' '.join(str(part.get('text', '')) for part in reply if isinstance(part, dict))
        return jsonify(reply=str(reply).strip())
    except urllib.error.HTTPError as exc:
        return jsonify(error='The AI provider returned HTTP ' + str(exc.code) + '. Check provider status and configuration.'), 502
    except (urllib.error.URLError, TimeoutError):
        return jsonify(error='Could not connect to the AI provider. Try again shortly.'), 502
    except (KeyError, IndexError, ValueError, TypeError):
        return jsonify(error='The AI provider returned an unexpected response.'), 502
    except Exception:
        return jsonify(error='An unexpected server error occurred.'), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '5000')))
