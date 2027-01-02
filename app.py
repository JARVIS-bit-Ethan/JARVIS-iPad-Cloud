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
main{max-width:1500px;margin:auto;padding:18px;display:grid;grid-template-columns:minmax(260px,.78fr) minmax(350px,1.22fr);gap:16px}.panel{border:1px solid var(--line);background:var(--panel);border-radius:16px;box-shadow:0 0 30px #0077ff18;padding:16px;min-width:0}.holo{min-height:490px;display:flex;flex-direction:column;align-items:center;justify-content:center;overflow:hidden;position:relative}.holo:before,.holo:after{content:"";position:absolute;border:1px solid #25caff35;border-radius:50%;width:270px;height:270px;animation:spin 18s linear infinite}.holo:after{width:330px;height:330px;border-style:dashed;animation-direction:reverse;animation-duration:30s}@keyframes spin{to{transform:rotate(360deg)}}figure{z-index:1;margin:0;width:min(76%,290px);filter:drop-shadow(0 0 18px #1baaff)}figure svg{width:100%;height:auto}.holo-figure{width:min(88%,360px);position:relative;z-index:2;filter:drop-shadow(0 0 20px #25cfff88)}.holo-figure svg{overflow:visible}.holo-figure .scan{animation:scan 3.8s linear infinite}.holo-figure .pulse{animation:pulse 2.4s ease-in-out infinite}.holo-figure .armor{opacity:0;transform:translateY(-18px) scale(.94);transform-origin:center;transition:opacity .45s ease,transform .55s cubic-bezier(.2,.8,.2,1)}.holo-figure.suited .armor{opacity:1;transform:translateY(0) scale(1)}.holo-figure.suited .base-body{opacity:.16}.holo-figure .base-body{transition:opacity .5s ease}.holo-figure .armor-piece{transform-box:fill-box;transform-origin:center;opacity:0}.holo-figure.suited .armor-piece{opacity:1;animation:armorLock .55s both}.holo-figure.suited .helmet{animation-delay:.1s}.holo-figure.suited .chest{animation-delay:.45s}.holo-figure.suited .arms{animation-delay:.8s}.holo-figure.suited .legs{animation-delay:1.15s}@keyframes armorLock{0%{transform:translateY(-35px) scale(.82);opacity:0}65%{transform:translateY(4px) scale(1.025);opacity:1}100%{transform:translateY(0) scale(1);opacity:1}}@keyframes scan{0%{transform:translateY(-150px);opacity:0}20%,80%{opacity:.75}100%{transform:translateY(150px);opacity:0}}@keyframes pulse{50%{opacity:.45}}.holo-controls{z-index:3;display:flex;gap:8px;margin-top:10px;flex-wrap:wrap;justify-content:center}.holo-controls button{font-size:10px;letter-spacing:.1em;border-color:#48dfff88;background:#052746dd}.holo-controls .suit-btn{background:linear-gradient(110deg,#79231c,#c88a2c);border-color:#ffd47b;color:#fff4d1}.holo-label{z-index:1;color:var(--cyan);letter-spacing:.2em;font-size:11px;margin-top:12px}.telemetry{z-index:1;display:flex;gap:14px;margin-top:14px;color:var(--muted);font-size:10px;letter-spacing:.1em}
.chat{display:flex;flex-direction:column;min-height:490px}.section-title{font-size:12px;letter-spacing:.17em;color:var(--cyan);font-weight:700;margin:0 0 12px}.chatlog{height:330px;min-height:190px;max-height:48vh;overflow-y:auto;overscroll-behavior:contain;padding:4px 8px 4px 0;border-bottom:1px solid #17415c}.msg{padding:10px 12px;border:1px solid #1d6384;border-radius:10px;margin:8px 0;background:#071a30;white-space:pre-wrap;overflow-wrap:anywhere}.msg.user{border-color:#246fc0;background:#0a2140}.controls,.row{display:flex;gap:8px;margin:9px 0;flex-wrap:wrap}.sendrow{display:flex;gap:8px;margin-top:8px}.sendrow textarea{flex:1;min-height:54px;resize:vertical}.small{font-size:11px;color:var(--muted);margin-top:8px}
.workspace{grid-column:1/-1;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.tile{min-height:145px}.tile h3{margin:0 0 10px;color:var(--cyan);font-size:12px;letter-spacing:.12em}.field{display:grid;gap:5px;margin:8px 0}.field input,.field textarea,.field select{width:100%;min-width:0}.field textarea{min-height:68px}.list{display:grid;gap:7px;margin-top:10px}.item{display:flex;justify-content:space-between;align-items:center;gap:8px;background:#06182c;border:1px solid #16445f;border-radius:9px;padding:8px;overflow-wrap:anywhere}.item-main{min-width:0}.item small{display:block;color:var(--muted)}.item a{color:var(--cyan);text-decoration:none}.item-actions{display:flex;gap:5px;flex-shrink:0}.item-actions button{padding:5px 8px;font-size:11px}.hidden{display:none!important}.tab-content{grid-column:1/-1}.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.linkgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:9px}.linkcard{display:block;padding:13px;border:1px solid var(--line);border-radius:10px;background:#06182c;color:var(--cyan);text-decoration:none}.linkcard span{display:block;color:var(--muted);font-size:11px}.foot{max-width:1500px;margin:0 auto;padding:0 18px 24px;color:#7899ae;font-size:11px}
@media(max-width:850px){main{grid-template-columns:1fr;padding:10px}.holo{min-height:330px}.chat{min-height:420px}.workspace{grid-template-columns:repeat(2,minmax(0,1fr))}.chatlog{height:290px;max-height:42vh}}
@media(max-width:560px){header{padding:11px}.brand{font-size:16px}.status{display:none}.workspace,.grid2{grid-template-columns:1fr}.panel{padding:13px}.holo{min-height:300px}.head-actions button{font-size:11px;padding:7px}}
</style></head><body>
<header><div><div class="brand">J.A.R.V.I.S.</div><div class="muted" style="font-size:10px;letter-spacing:.16em">PERSONAL COMMAND CENTRE</div></div><div class="head-actions"><span class="status" id="systemStatus">● CHECKING SYSTEM</span><button id="backupTop">BACKUP</button><button id="restoreTop">RESTORE</button></div></header>
<nav id="nav"><button class="active" data-tab="home">HOME</button><button data-tab="contacts">CONTACTS</button><button data-tab="launcher">APP LAUNCHER</button><button data-tab="missions">MISSION CONTROL</button><button data-tab="intelligence">INTELLIGENCE</button><button data-tab="smart">SMART HOME</button><button data-tab="study">STUDY MODE</button><button data-tab="media">ENTERTAINMENT</button><button data-tab="memory">MEMORY</button><button data-tab="settings">SYSTEM</button></nav>
<main>
<section id="home" class="tab-content"><div class="grid2">
<section class="panel holo"><figure class="holo-figure" id="holoFigure" aria-label="Full-body cinematic holographic JARVIS avatar">
<svg viewBox="0 0 360 520" role="img" xmlns="http://www.w3.org/2000/svg">
<defs>
 <linearGradient id="skinHolo" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#d8fbff" stop-opacity=".9"/><stop offset=".35" stop-color="#4bcfff" stop-opacity=".52"/><stop offset="1" stop-color="#0872c8" stop-opacity=".18"/></linearGradient>
 <linearGradient id="suitRed" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffb35b"/><stop offset=".22" stop-color="#d9442e"/><stop offset=".7" stop-color="#791c25"/><stop offset="1" stop-color="#f06b37"/></linearGradient>
 <linearGradient id="suitGold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff0a0"/><stop offset=".4" stop-color="#e9ad42"/><stop offset="1" stop-color="#80501b"/></linearGradient>
 <radialGradient id="arcCore"><stop stop-color="#fff"/><stop offset=".28" stop-color="#b8faff"/><stop offset=".58" stop-color="#28dfff"/><stop offset="1" stop-color="#087cff" stop-opacity=".12"/></radialGradient>
 <filter id="holoBloom"><feGaussianBlur stdDeviation="4" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
 <filter id="metal"><feGaussianBlur stdDeviation="1.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
 <clipPath id="bodyClip"><path d="M180 30c-42 0-65 32-65 78 0 33 11 56 31 72l-4 26-53 22c-30 13-43 38-49 75L25 492h310l-15-189c-6-37-19-62-49-75l-53-22-4-26c20-16 31-39 31-72 0-46-23-78-65-78Z"/></clipPath>
</defs>
<!-- volumetric human silhouette -->
<g class="base-body" filter="url(#holoBloom)" stroke="#8deeff" stroke-linejoin="round" stroke-linecap="round">
 <!-- face, hair and neck: restored human hologram -->
 <path d="M180 30c-42 0-65 32-65 78 0 33 11 56 31 72l-4 26-53 22c-30 13-43 38-49 75L25 492h310l-15-189c-6-37-19-62-49-75l-53-22-4-26c20-16 31-39 31-72 0-46-23-78-65-78Z" fill="url(#skinHolo)" fill-opacity=".72" stroke-width="2.1"/>
 <path d="M115 105c-7-38 12-72 47-78 42-8 77 16 83 61l-5 28c-7-17-18-28-33-35-23 15-55 18-86 13l-6 28Z" fill="#65dfff" fill-opacity=".3" stroke-width="2.3"/>
 <path d="M116 94q8-52 63-52 47 0 63 47M119 81q19-35 58-34m8 0q39 3 55 35" fill="none" stroke-width="3"/>
 <path d="M113 112q-11-4-12 13 0 19 16 25m130-38q11-4 12 13 0 19-16 25" fill="none" stroke-width="2.2"/>
 <path d="M127 116q19-13 39-2m29 0q20-11 39 2" fill="none" stroke-width="4"/>
 <path d="M130 130q17-12 34-1m31 0q17-11 34 1" fill="none" stroke-width="2.5"/>
 <path d="M138 130q9 9 18 0m48 0q9 9 18 0" fill="none" stroke="#d9fbff" stroke-width="3"/>
 <ellipse cx="147" cy="131" rx="4" ry="5" fill="#c8faff" stroke="none"/><ellipse cx="213" cy="131" rx="4" ry="5" fill="#c8faff" stroke="none"/>
 <path d="M180 133q-3 22-11 38 10 7 21 0" fill="none" stroke-width="2.2"/>
 <path d="M159 184q21 10 42 0m-38 7q17 8 34 0" fill="none" stroke-width="2"/>
 <path d="M145 190q35 16 70 0l-4 28-31 15-31-15Z" fill="#48bce9" fill-opacity=".17" stroke-width="1.8"/>
 <!-- shirt collar and jacket make the avatar read as a person, not a wireframe -->
 <path d="M151 201l29 23 29-23 26 11 35 24-18 54-28-12-15 214H91L76 278l-28 12-18-54 35-24 26-11 28 10Z" fill="#4bbfe9" fill-opacity=".13" stroke-width="2"/>
 <path d="m151 201 29 23 29-23 16 17-22 29-23-23-23 23-22-29Z" fill="#b8faff" fill-opacity=".25" stroke-width="1.8"/>
 <path d="m151 201 29 23-18 31-25-37m72-17-29 23 18 31 25-37" fill="none" stroke-width="2"/>
 <path d="M90 232q90 33 180 0M72 278q108 36 216 0M61 330q119 29 238 0M49 386q131 25 262 0" fill="none" stroke-width="1.5" opacity=".85"/>
 <path d="M102 214 72 242 57 301 42 465m216-251 30 28 15 59 15 164M135 210l-18 91-13 164m121-255 18 91 13 164" fill="none" stroke-width="2"/>
 <path d="M151 252v44m58-44v44M115 314l65 18 65-18M105 379l75 14 75-14" fill="none" stroke-width="1.4" opacity=".75"/>
 <path d="M132 95q-7 15 0 28m96-28q7 15 0 28" fill="none" stroke-width="2.5"/>
</g>
<!-- subtle holographic scan sweep -->
<g class="scan" opacity=".6"><path d="M44 235h272" stroke="#b8faff" stroke-width="2"/><path d="M55 239h250" stroke="#24cfff" stroke-width="8" opacity=".12"/></g>
<!-- red and gold powered armour, staged in sections -->
<g class="armor" filter="url(#metal)" stroke="#ffd879" stroke-width="2" stroke-linejoin="round">
 <g class="armor-piece helmet"><path d="M116 105c0-50 23-75 64-75s64 25 64 75l-9 47-24 27-31 12-31-12-24-27Z" fill="url(#suitRed)"/><path d="M126 111q54-22 108 0l-8 29-22 13h-48l-22-13Z" fill="#132c42" stroke="#f4c66d"/><path d="M139 119q18-8 34-3m14 0q16-5 34 3" stroke="#8cf6ff" stroke-width="5"/><path d="M180 34v33m-44 15-10 27m98-27 10 27" fill="none" stroke="#ffdb83"/></g>
 <g class="armor-piece chest"><path d="M142 190 106 205 83 232l13 91 38 26 46-13 46 13 38-26 13-91-23-27-36-15-38 22Z" fill="url(#suitRed)"/><path d="m142 194 38 20 38-20 17 20-15 41-40 19-40-19-15-41Z" fill="url(#suitGold)"/><path d="M180 224l-22 22 22 23 22-23Z" fill="#f6c65c"/><circle cx="180" cy="246" r="19" fill="url(#arcCore)" stroke="#c5faff" stroke-width="3"/><path d="M111 250l22 15-6 49-25-10m145-54-22 15 6 49 25-10" fill="none" stroke="#ffd879" stroke-width="4"/></g>
 <g class="armor-piece arms"><path d="m91 224-25 19-14 53 14 45 25 5 19-41-7-57Zm178 0 25 19 14 53-14 45-25 5-19-41 7-57Z" fill="url(#suitRed)"/><path d="m65 281 35 8m160-8 35 8M68 328l30 8m164-8 30 8" fill="none" stroke="url(#suitGold)" stroke-width="8"/><path d="m58 350 30 10 8 53-26 16-21-28Zm244 0-30 10-8 53 26 16 21-28Z" fill="url(#suitGold)"/></g>
 <g class="armor-piece legs"><path d="m117 333 63 14 63-14 12 72-20 102h-48l-7-92-7 92h-48l-20-102Z" fill="url(#suitRed)"/><path d="m124 353 56 13 56-13-5 35-51 12-51-12Z" fill="url(#suitGold)"/><path d="m128 413 39 9-5 74h-43Zm84 9 39-9 9 83h-43Z" fill="url(#suitRed)"/><path d="M120 488h46l-2 16h-56Zm74 0h46l12 16h-56Z" fill="url(#suitGold)"/></g>
</g>
<g class="pulse" fill="none" stroke="#6deaff" opacity=".65"><ellipse cx="180" cy="500" rx="105" ry="9"/><ellipse cx="180" cy="500" rx="75" ry="5"/></g>
</svg></figure><div class="holo-controls"><button id="suitUp" class="suit-btn">INITIATE SUIT-UP</button><button id="removeSuit">HOLOGRAM ONLY</button></div><div class="holo-label" id="holoLabel">HOLOGRAPHIC AVATAR · STANDBY</div><div class="telemetry"><span>AI LINK <b id="aiState">CHECKING</b></span><span>VOICE <b id="voiceState">READY</b></span></div></section>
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
function speak(t){if(voice&&'speechSynthesis'in window){speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(t);u.lang='en-GB';u.rate=.94;speechSynthesis.speak(u);}}
async function ask(message,chosenMode=mode){if(!message.trim())return;addMsg(message,'user');$('send').disabled=true;try{const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,mode:chosenMode})});const data=await r.json();if(!r.ok)throw new Error(data.error||'Request failed');addMsg(data.reply||'I could not form a response.');speak(data.reply||'');}catch(e){addMsg('I could not reach the cloud AI service. '+e.message);}finally{$('send').disabled=false;}}
$('send').onclick=()=>{const v=$('prompt').value.trim();$('prompt').value='';ask(v);};$('prompt').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('send').click();}});
$('quick').onclick=()=>{mode='QUICK';$('quick').classList.add('active');$('full').classList.remove('active');addMsg('QUICK mode selected.');};$('full').onclick=()=>{mode='FULL';$('full').classList.add('active');$('quick').classList.remove('active');addMsg('FULL mode selected.');};
$('suitUp').onclick=()=>{const f=$('holoFigure');f.classList.remove('suited');void f.offsetWidth;f.classList.add('suited');$('holoLabel').textContent='ARMOUR ASSEMBLY · COMPLETE';addMsg('Armour sequence initiated. Protective systems online.');};$('removeSuit').onclick=()=>{$('holoFigure').classList.remove('suited');$('holoLabel').textContent='HOLOGRAPHIC AVATAR · STANDBY';};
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
