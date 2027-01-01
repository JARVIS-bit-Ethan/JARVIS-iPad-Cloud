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

.jarvis-portrait{width:min(86%,340px);filter:drop-shadow(0 0 16px #36cfff);z-index:1;animation:avatarFloat 5.8s ease-in-out infinite}
.jarvis-portrait svg{width:100%;height:auto;overflow:visible}
.avatar-body{transform-origin:210px 290px;animation:avatarBreath 4.6s ease-in-out infinite}
.avatar-eyes{animation:avatarBlink 6.2s infinite}
.mouth-talk,.mouth-inner,.mouth-teeth,.mouth-tongue{transition:opacity .07s ease;transform-box:fill-box;transform-origin:center}
.holo.speaking .mouth-rest{opacity:0}
.holo.speaking .mouth-talk{opacity:.95;animation:mouthMove .24s ease-in-out infinite alternate}
.holo.speaking .mouth-inner{opacity:.75}
.holo.speaking .mouth-teeth{opacity:.9}
.holo.speaking .mouth-tongue{opacity:.85;animation:tongueMove .24s ease-in-out infinite alternate}
.holo.speaking .jarvis-portrait{animation:avatarFloat 3.1s ease-in-out infinite,avatarSpeak .42s ease-in-out infinite alternate}
@keyframes avatarFloat{0%,100%{transform:translateY(2px)}50%{transform:translateY(-5px)}}
@keyframes avatarBreath{0%,100%{transform:scaleY(1)}50%{transform:scaleY(1.008)}}
@keyframes avatarSpeak{from{filter:drop-shadow(0 0 12px #36cfff)}to{filter:drop-shadow(0 0 24px #a7f6ff)}}\n@keyframes mouthMove{from{transform:scaleY(.55)}to{transform:scaleY(1.08)}}\n@keyframes tongueMove{from{transform:scaleY(.5);opacity:.35}to{transform:scaleY(1);opacity:.9}}
@keyframes avatarBlink{0%,46%,49%,100%{opacity:1}47%,48%{opacity:.15}}
@media(prefers-reduced-motion:reduce){.jarvis-portrait,.avatar-body,.avatar-eyes{animation:none!important}}

@media(max-width:850px){main{grid-template-columns:1fr;padding:10px}.holo{min-height:330px}.chat{min-height:420px}.workspace{grid-template-columns:repeat(2,minmax(0,1fr))}.chatlog{height:290px;max-height:42vh}}
@media(max-width:560px){header{padding:11px}.brand{font-size:16px}.status{display:none}.workspace,.grid2{grid-template-columns:1fr}.panel{padding:13px}.holo{min-height:300px}.head-actions button{font-size:11px;padding:7px}}
</style></head><body>
<header><div><div class="brand">J.A.R.V.I.S.</div><div class="muted" style="font-size:10px;letter-spacing:.16em">PERSONAL COMMAND CENTRE</div></div><div class="head-actions"><span class="status" id="systemStatus">● CHECKING SYSTEM</span><button id="backupTop">BACKUP</button><button id="restoreTop">RESTORE</button></div></header>
<nav id="nav"><button class="active" data-tab="home">HOME</button><button data-tab="contacts">CONTACTS</button><button data-tab="launcher">APP LAUNCHER</button><button data-tab="missions">MISSION CONTROL</button><button data-tab="intelligence">INTELLIGENCE</button><button data-tab="smart">SMART HOME</button><button data-tab="study">STUDY MODE</button><button data-tab="media">ENTERTAINMENT</button><button data-tab="memory">MEMORY</button><button data-tab="settings">SYSTEM</button></nav>
<main>
<section id="home" class="tab-content"><div class="grid2">
<section class="panel holo" id="holoPanel">
<figure class="jarvis-portrait" aria-label="Human male JARVIS holographic avatar">
<svg viewBox="0 0 420 560" role="img" xmlns="http://www.w3.org/2000/svg">
<defs>
 <linearGradient id="skin" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#d9fbff" stop-opacity=".9"/><stop offset=".48" stop-color="#4bc9ef" stop-opacity=".48"/><stop offset="1" stop-color="#0879c9" stop-opacity=".25"/></linearGradient>
 <linearGradient id="suit" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#8af0ff" stop-opacity=".42"/><stop offset="1" stop-color="#0877c5" stop-opacity=".08"/></linearGradient>
 <radialGradient id="faceLight" cx="50%" cy="38%" r="65%"><stop stop-color="#d9ffff" stop-opacity=".65"/><stop offset="1" stop-color="#138cce" stop-opacity=".1"/></radialGradient>
 <filter id="holoGlow"><feGaussianBlur stdDeviation="3.4" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
 <clipPath id="faceClip"><path d="M133 121Q137 62 210 59Q283 62 287 121L280 207Q271 279 210 295Q149 279 140 207Z"/></clipPath>
</defs>
<g class="avatar-body" filter="url(#holoGlow)" stroke="#79eaff" stroke-linecap="round" stroke-linejoin="round">
 <!-- shoulders and tailored jacket -->
 <path d="M210 292Q168 299 132 319Q82 340 66 403L48 542H372L354 403Q338 340 288 319Q252 299 210 292Z" fill="url(#suit)" stroke-width="2.2"/>
 <path d="M132 321L177 365L210 333L243 365L288 321M177 365L158 542M243 365L262 542" fill="none" stroke-width="2"/>
 <path d="M177 365L210 333L243 365L226 401H194Z" fill="#3ac9f4" fill-opacity=".13" stroke-width="1.5"/>
 <path d="M194 401L210 420L226 401M210 420V542" fill="none" stroke-width="1.5"/>
 <path d="M66 403Q103 388 158 405M354 403Q317 388 262 405" fill="none" stroke-width="1.2" opacity=".65"/>
 <!-- neck -->
 <path d="M179 256L179 316Q210 344 241 316L241 256Z" fill="url(#skin)" stroke-width="1.8"/>
 <!-- ears and head -->
 <path d="M140 160Q112 143 117 184Q121 216 145 215M280 160Q308 143 303 184Q299 216 275 215" fill="url(#skin)" stroke-width="2"/>
 <path d="M133 121Q137 62 210 59Q283 62 287 121L280 207Q271 279 210 295Q149 279 140 207Z" fill="url(#faceLight)" stroke-width="2.5"/>
 <!-- hair silhouette -->
 <path d="M134 151Q119 106 139 82Q155 48 208 47Q265 45 283 83Q301 111 286 153L276 122Q266 110 260 91Q236 108 207 104Q172 105 151 91Q150 119 134 151Z" fill="#9deeff" fill-opacity=".2" stroke-width="2"/>
 <path d="M145 88Q164 57 205 58Q250 55 271 86M153 75Q190 42 239 61M169 64Q207 45 246 66" fill="none" stroke-width="1.2"/>
 <!-- face planes -->
 <g clip-path="url(#faceClip)" stroke-width="1.2" opacity=".75">
  <path d="M145 158Q165 142 190 154M230 154Q255 142 275 158M153 220Q178 238 194 227M226 227Q245 238 267 220" fill="none"/>
  <path d="M210 143L210 211L199 224L210 230L221 224" fill="none"/>
  <path d="M168 260Q210 276 252 260" fill="none"/>
 </g>
 <!-- brows -->
 <path d="M157 158Q176 144 195 157M225 157Q244 144 263 158" fill="none" stroke-width="3"/>
 <!-- eyes with eyelids -->
 <g class="avatar-eyes">
  <path d="M155 177Q174 160 197 177Q176 196 155 177ZM223 177Q246 160 265 177Q244 196 223 177Z" fill="#051b32" fill-opacity=".8" stroke-width="1.7"/>
  <ellipse cx="177" cy="177" rx="5.5" ry="8" fill="#a8f7ff" stroke="none"/><ellipse cx="243" cy="177" rx="5.5" ry="8" fill="#a8f7ff" stroke="none"/>
  <circle cx="177" cy="177" r="2.2" fill="#05243a" stroke="none"/><circle cx="243" cy="177" r="2.2" fill="#05243a" stroke="none"/>
  <path class="blink-line" d="M155 177Q176 177 197 177M223 177Q244 177 265 177" fill="none" stroke="#c8fbff" stroke-width="5" opacity="0"/>
 </g>
 <!-- nose -->
 <path d="M210 180L204 213Q202 222 211 224Q219 224 222 218" fill="none" stroke-width="1.8"/>
 <!-- cheeks and jaw -->
 <path d="M151 207Q155 242 177 259M269 207Q265 242 243 259M169 244Q210 261 251 244" fill="none" opacity=".65"/>
 <!-- mouth: separate paths animate between resting and speaking -->
 <g class="avatar-mouth">
  <path class="mouth-rest" d="M185 246Q210 255 235 246" fill="none" stroke-width="2.8"/>
  <path class="mouth-talk" d="M184 245Q210 265 236 245Q230 272 210 273Q190 270 184 245Z" fill="#061b2c" fill-opacity=".8" stroke-width="2" opacity="0"/>
  <path class="mouth-inner" d="M194 251Q210 256 226 251Q219 261 210 261Q201 260 194 251Z" fill="#8ceeff" stroke="none" opacity="0"/>
  <path class="mouth-teeth" d="M194 250Q210 255 226 250" fill="none" stroke="#e4ffff" stroke-width="2" opacity="0"/>
  <path class="mouth-tongue" d="M199 262Q210 256 221 262Q217 270 210 270Q203 270 199 262Z" fill="#75dff5" stroke="none" opacity="0"/>
 </g>
 <!-- subtle facial scan details -->
 <path d="M143 190h-10m154 0h-10M160 286l-10 20m110-20 10 20" fill="none" stroke-width="1" opacity=".55"/>
</g>
<g class="scan-lines" stroke="#b8f7ff" opacity=".2"><path d="M65 115H355M52 310H368M45 468H375" stroke-dasharray="2 8"/></g>
</svg></figure>
<div class="holo-label">J.A.R.V.I.S. · HOLOGRAPHIC AVATAR</div>
<div class="telemetry"><span>AI LINK <b id="aiState">CHECKING</b></span><span>VOICE <b id="voiceState">READY</b></span></div>
</section><div class="holo-label">HOLOGRAPHIC ASSISTANT</div><div class="telemetry"><span>AI LINK <b id="aiState">CHECKING</b></span><span>VOICE <b id="voiceState">READY</b></span></div></section>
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
function speak(t){const holo=$('holoPanel');if(voice&&'speechSynthesis'in window){speechSynthesis.cancel();const u=new SpeechSynthesisUtterance(t);u.lang='en-GB';u.rate=.94;u.onstart=()=>holo.classList.add('speaking');u.onend=()=>holo.classList.remove('speaking');u.onerror=()=>holo.classList.remove('speaking');speechSynthesis.speak(u);}else{holo.classList.remove('speaking');}}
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
