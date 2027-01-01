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
main{max-width:1500px;margin:auto;padding:18px;display:grid;grid-template-columns:minmax(260px,.78fr) minmax(350px,1.22fr);gap:16px}.panel{border:1px solid var(--line);background:var(--panel);border-radius:16px;box-shadow:0 0 30px #0077ff18;padding:16px;min-width:0}.holo{min-height:490px;display:flex;flex-direction:column;align-items:center;justify-content:center;overflow:hidden;position:relative}.holo:before,.holo:after{content:"";position:absolute;border:1px solid #25caff35;border-radius:50%;width:270px;height:270px;animation:spin 18s linear infinite}.holo:after{width:330px;height:330px;border-style:dashed;animation-direction:reverse;animation-duration:30s}@keyframes spin{to{transform:rotate(360deg)}}figure{z-index:1;margin:0;width:min(76%,290px);filter:drop-shadow(0 0 18px #1baaff)}figure svg{width:100%;height:auto;overflow:visible}.holo figure{animation:holoFloat 5.5s ease-in-out infinite;transform-origin:50% 80%}.holo.speaking figure{animation:holoFloat 2.2s ease-in-out infinite}.holo-label{z-index:1;color:var(--cyan);letter-spacing:.2em;font-size:11px;margin-top:12px}.telemetry{z-index:1;display:flex;gap:14px;margin-top:14px;color:var(--muted);font-size:10px;letter-spacing:.1em}
.chat{display:flex;flex-direction:column;min-height:490px}.section-title{font-size:12px;letter-spacing:.17em;color:var(--cyan);font-weight:700;margin:0 0 12px}.chatlog{height:330px;min-height:190px;max-height:48vh;overflow-y:auto;overscroll-behavior:contain;padding:4px 8px 4px 0;border-bottom:1px solid #17415c}.msg{padding:10px 12px;border:1px solid #1d6384;border-radius:10px;margin:8px 0;background:#071a30;white-space:pre-wrap;overflow-wrap:anywhere}.msg.user{border-color:#246fc0;background:#0a2140}.controls,.row{display:flex;gap:8px;margin:9px 0;flex-wrap:wrap}.sendrow{display:flex;gap:8px;margin-top:8px}.sendrow textarea{flex:1;min-height:54px;resize:vertical}.small{font-size:11px;color:var(--muted);margin-top:8px}
.workspace{grid-column:1/-1;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}.tile{min-height:145px}.tile h3{margin:0 0 10px;color:var(--cyan);font-size:12px;letter-spacing:.12em}.field{display:grid;gap:5px;margin:8px 0}.field input,.field textarea,.field select{width:100%;min-width:0}.field textarea{min-height:68px}.list{display:grid;gap:7px;margin-top:10px}.item{display:flex;justify-content:space-between;align-items:center;gap:8px;background:#06182c;border:1px solid #16445f;border-radius:9px;padding:8px;overflow-wrap:anywhere}.item-main{min-width:0}.item small{display:block;color:var(--muted)}.item a{color:var(--cyan);text-decoration:none}.item-actions{display:flex;gap:5px;flex-shrink:0}.item-actions button{padding:5px 8px;font-size:11px}.hidden{display:none!important}.tab-content{grid-column:1/-1}.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.linkgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:9px}.linkcard{display:block;padding:13px;border:1px solid var(--line);border-radius:10px;background:#06182c;color:var(--cyan);text-decoration:none}.linkcard span{display:block;color:var(--muted);font-size:11px}.foot{max-width:1500px;margin:0 auto;padding:0 18px 24px;color:#7899ae;font-size:11px}

.globe-wrap{display:grid;place-items:center;min-height:360px;background:radial-gradient(circle,#0b4770 0,#04172d 48%,#020914 75%);border:1px solid var(--line);border-radius:14px;overflow:hidden}.globe{width:min(72vw,310px);aspect-ratio:1;border-radius:50%;position:relative;overflow:hidden;background:radial-gradient(circle at 32% 28%,#75eaff 0,#1675ad 18%,#07345d 58%,#010b1b 82%);box-shadow:inset -24px -10px 40px #000b,inset 10px 4px 24px #8beeff66,0 0 35px #168bff66;animation:globeSpin 24s linear infinite}.globe:before{content:"";position:absolute;inset:-8%;background:repeating-linear-gradient(90deg,transparent 0 29px,#69eaff55 30px 31px,transparent 32px 59px);border-radius:50%;transform:scaleX(.58);animation:globeGrid 12s linear infinite}.globe:after{content:"";position:absolute;inset:0;background:repeating-linear-gradient(0deg,transparent 0 28px,#69eaff35 29px 30px,transparent 31px 58px);border-radius:50%}@keyframes globeSpin{to{filter:hue-rotate(25deg)}}@keyframes globeGrid{to{transform:scaleX(.58) translateX(60px)}}.meter{height:9px;border-radius:20px;background:#09243c;overflow:hidden;border:1px solid var(--line)}.meter span{display:block;height:100%;background:linear-gradient(90deg,#0878ff,#6ff4ff);width:0}.workcanvas{width:100%;height:280px;background:#041326;border:1px solid var(--line);border-radius:12px;touch-action:none}.brief-card{border:1px solid var(--line);border-radius:12px;padding:13px;background:#06182c;margin:8px 0}.brief-card strong{color:var(--cyan)}.status-good{color:var(--good)}.status-warn{color:var(--warn)}


/* Enhanced human-like JARVIS hologram */
@keyframes holoFloat{0%,100%{transform:translateY(0) rotateY(-2deg)}50%{transform:translateY(-7px) rotateY(2deg)}}
@keyframes facePulse{0%,100%{opacity:.72}50%{opacity:1}}
@keyframes eyeGlow{0%,100%{filter:drop-shadow(0 0 3px #75efff)}50%{filter:drop-shadow(0 0 9px #75efff)}}
@keyframes jawTalk{0%,100%{transform:scaleY(.25)}35%{transform:scaleY(1)}65%{transform:scaleY(.48)}}
@keyframes chestPulse{0%,100%{opacity:.72;transform:scale(.96)}50%{opacity:1;transform:scale(1.06)}}
.holo .face-lines{animation:facePulse 4s ease-in-out infinite}.holo .eyes{animation:eyeGlow 3s ease-in-out infinite}.holo .mouth{transform-box:fill-box;transform-origin:center;transform:scaleY(.18)}.holo.speaking .mouth{animation:jawTalk .24s ease-in-out infinite}.holo .reactor{transform-box:fill-box;transform-origin:center;animation:chestPulse 2.4s ease-in-out infinite}.holo .scan{animation:scanPass 4s linear infinite}@keyframes scanPass{from{transform:translateY(-190px);opacity:0}15%{opacity:.65}85%{opacity:.65}to{transform:translateY(190px);opacity:0}}
@media(max-width:850px){main{grid-template-columns:1fr;padding:10px}.holo{min-height:330px}.chat{min-height:420px}.workspace{grid-template-columns:repeat(2,minmax(0,1fr))}.chatlog{height:290px;max-height:42vh}}
@media(max-width:560px){header{padding:11px}.brand{font-size:16px}.status{display:none}.workspace,.grid2{grid-template-columns:1fr}.panel{padding:13px}.holo{min-height:300px}.head-actions button{font-size:11px;padding:7px}}
</style></head><body>
<header><div><div class="brand">J.A.R.V.I.S.</div><div class="muted" style="font-size:10px;letter-spacing:.16em">PERSONAL COMMAND CENTRE</div></div><div class="head-actions"><span class="status" id="systemStatus">● CHECKING SYSTEM</span><button id="backupTop">BACKUP</button><button id="restoreTop">RESTORE</button></div></header>
<nav id="nav"><button class="active" data-tab="home">HOME</button><button data-tab="contacts">CONTACTS</button><button data-tab="launcher">APP LAUNCHER</button><button data-tab="missions">MISSION CONTROL</button><button data-tab="intelligence">INTELLIGENCE</button><button data-tab="smart">SMART HOME</button><button data-tab="study">STUDY MODE</button><button data-tab="media">ENTERTAINMENT</button><button data-tab="memory">MEMORY</button><button data-tab="settings">SYSTEM</button><button data-tab="briefing">DAILY BRIEFING</button><button data-tab="globe">WORLD GLOBE</button><button data-tab="workshop">HOLOGRAPHIC WORKSHOP</button><button data-tab="control">CONTROL CENTRE</button><button data-tab="security">SECURITY</button><button data-tab="commands">VOICE COMMANDS</button></nav>
<main>
<section id="home" class="tab-content"><div class="grid2">
<section class="panel holo"><figure aria-label="Detailed blue holographic JARVIS avatar"><svg viewBox="0 0 420 560" role="img" xmlns="http://www.w3.org/2000/svg" aria-label="Armoured human hologram with illuminated eyes and chest reactor">
<defs>
 <linearGradient id="hSkin" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#d8fbff"/><stop offset=".42" stop-color="#65cfff"/><stop offset="1" stop-color="#1765b7"/></linearGradient>
 <linearGradient id="hArmour" x1="0" y1="0" x2=".9" y2="1"><stop stop-color="#a8f5ff" stop-opacity=".68"/><stop offset=".32" stop-color="#167ac5" stop-opacity=".46"/><stop offset=".7" stop-color="#092c60" stop-opacity=".82"/><stop offset="1" stop-color="#69eaff" stop-opacity=".35"/></linearGradient>
 <linearGradient id="hHair" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#e3fdff"/><stop offset=".35" stop-color="#55caff"/><stop offset="1" stop-color="#12518f"/></linearGradient>
 <radialGradient id="hCore"><stop stop-color="#fff"/><stop offset=".22" stop-color="#bffaff"/><stop offset=".55" stop-color="#36dfff"/><stop offset="1" stop-color="#087cff" stop-opacity=".12"/></radialGradient>
 <filter id="hGlow"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
 <filter id="hSoft"><feGaussianBlur stdDeviation="10"/></filter>
 <clipPath id="hFace"><path d="M151 91Q210 54 269 91L279 174Q274 238 210 270Q146 238 141 174Z"/></clipPath>
</defs>
<!-- holographic silhouette and shoulder aura -->
<ellipse cx="210" cy="510" rx="158" ry="22" fill="#24cfff" opacity=".12" filter="url(#hSoft)"/>
<g stroke="#5deaff" stroke-linecap="round" stroke-linejoin="round" filter="url(#hGlow)">
 <!-- torso and neck -->
 <path d="M176 239L171 278 126 296Q82 310 66 365L48 487Q210 533 372 487L354 365Q338 310 294 296L249 278 244 239Z" fill="url(#hArmour)" stroke-width="2.5"/>
 <path d="M176 249Q210 272 244 249L249 292Q210 320 171 292Z" fill="#0b3970" fill-opacity=".8" stroke-width="2"/>
 <!-- shoulder armour -->
 <path d="M126 296Q91 298 73 334L48 402Q84 424 123 407L157 337Z" fill="url(#hArmour)" stroke-width="2.5"/>
 <path d="M294 296Q329 298 347 334L372 402Q336 424 297 407L263 337Z" fill="url(#hArmour)" stroke-width="2.5"/>
 <path d="M78 350l42 14-13 42-52-5m287-51-42 14 13 42 52-5" fill="none" stroke-width="1.6" opacity=".85"/>
 <!-- chest plates -->
 <path d="M126 309L174 294 210 319 246 294 294 309 279 402 210 433 141 402Z" fill="#0a2d5b" fill-opacity=".7" stroke-width="2.3"/>
 <path d="M143 324l38-13 29 20 29-20 38 13-12 62-55 25-55-25Z" fill="none" stroke-width="1.6"/>
 <path d="M94 430Q210 466 326 430M81 459Q210 495 339 459" fill="none" stroke-width="1.4" opacity=".75"/>
 <!-- neck-side details -->
 <path d="M165 270l-21 36m111-36 21 36M181 282l-11 30m69-30 11 30" fill="none" stroke-width="2"/>
 <!-- head and jaw -->
 <path d="M210 54Q145 54 139 126L144 190Q151 244 210 271Q269 244 276 190L281 126Q275 54 210 54Z" fill="url(#hSkin)" fill-opacity=".25" stroke-width="2.8"/>
 <!-- ears -->
 <path d="M145 151Q124 137 128 174Q132 202 151 199M275 151Q296 137 292 174Q288 202 269 199" fill="#1678ba" fill-opacity=".45" stroke-width="2"/>
 <!-- hair silhouette, swept-back -->
 <path d="M141 147Q126 97 153 64Q174 35 219 43Q270 39 283 91Q290 113 279 151L267 125Q257 106 244 99Q215 119 174 105L153 135Z" fill="url(#hHair)" stroke-width="2.8"/>
 <path d="M150 102Q173 47 218 56Q247 55 270 92M158 120Q178 77 205 70M190 102Q224 75 256 91M244 111Q266 117 279 145" fill="none" stroke-width="2" opacity=".9"/>
 <!-- face planes -->
 <g class="face-lines" clip-path="url(#hFace)" fill="none" stroke="#d5fbff" stroke-width="1.5" opacity=".85">
  <path d="M148 154Q171 137 193 153M227 153Q249 137 272 154M158 211Q210 239 262 211"/>
  <path d="M210 145L202 188Q210 197 220 188M184 221Q210 231 236 221" opacity=".7"/>
 </g>
 <!-- brows and eyes -->
 <g class="eyes" fill="none" stroke="#e0ffff" stroke-width="3">
  <path d="M160 151Q181 137 198 151M222 151Q240 137 260 151"/>
  <path d="M164 164Q181 154 198 164M222 164Q239 154 256 164" stroke="#66efff" stroke-width="4"/>
 </g>
 <g fill="#dfffff" filter="url(#hGlow)"><ellipse cx="181" cy="163" rx="5" ry="3"/><ellipse cx="239" cy="163" rx="5" ry="3"/></g>
 <!-- nose and mouth/jaw -->
 <path d="M210 163L204 197Q210 203 217 197" fill="none" stroke="#c6faff" stroke-width="2" opacity=".85"/>
 <path d="M187 218Q210 226 233 218" fill="none" stroke="#baf8ff" stroke-width="2.3"/>
 <ellipse class="mouth" cx="210" cy="222" rx="16" ry="5" fill="#031a3b" stroke="#c4fbff" stroke-width="1.6"/>
 <!-- cheek and temple circuitry -->
 <path d="M151 177l13 9-6 20m111-29-13 9 6 20M160 202l-8 18m108-18 8 18" fill="none" stroke-width="1.4" stroke-dasharray="3 4"/>
 <!-- chest reactor -->
 <circle cx="210" cy="355" r="37" fill="#0a3c72" fill-opacity=".7" stroke-width="2.5"/>
 <circle class="reactor" cx="210" cy="355" r="27" fill="url(#hCore)" stroke="#c9ffff" stroke-width="2.5"/>
 <circle cx="210" cy="355" r="12" fill="#eaffff" opacity=".82"/>
 <!-- armour seams -->
 <path d="M126 315l20 14-10 33m158-47-20 14 10 33M145 397l-20 20m150-20 20 20M181 302l-9 24m67-24 9 24" fill="none" stroke-width="1.5" opacity=".8"/>
</g>
<!-- HUD annotations and scanning light -->
<g fill="none" stroke="#55eaff" opacity=".72"><path d="M28 110h62l20 20M392 110h-62l-20 20M24 450h54l22-18M396 450h-54l-22-18"/><path d="M36 86h28m-14-14v28M356 86h28m-14-14v28" stroke-width="1.5"/><path class="scan" d="M70 280H350" stroke-width="2" opacity=".7"/></g>
<g fill="#9af5ff" font-family="monospace" font-size="9" letter-spacing="2" opacity=".8"><text x="20" y="58">NEURAL AVATAR</text><text x="302" y="58">LIVE LINK</text><text x="24" y="535">HOLO / 3D</text><text x="323" y="535">ACTIVE</text></g>
</svg></figure><div class="holo-label">HOLOGRAPHIC ASSISTANT</div><div class="telemetry"><span>AI LINK <b id="aiState">CHECKING</b></span><span>VOICE <b id="voiceState">READY</b></span></div></section>
<section class="panel chat"><h2 class="section-title">SECURE ASSISTANT CHANNEL</h2><div id="messages" class="chatlog" aria-live="polite"><div class="msg">JARVIS: Systems ready. How may I assist?</div></div><div class="controls"><button id="quick" class="active">QUICK MODE</button><button id="full">FULL MODE</button><button id="voice">VOICE: ON</button><button id="mic">MIC</button></div><div class="sendrow"><textarea id="prompt" placeholder="Enter a message for JARVIS…"></textarea><button id="send" class="primary">SEND</button></div><div class="small">Chat stays in its own scroll area. Browser voice features vary by iPad and browser.</div></section></div></section>
<section id="contacts" class="tab-content hidden"><div class="panel"><h2 class="section-title">CONTACTS DATABASE</h2><div class="grid2"><div><div class="field"><label>Name</label><input id="cName" placeholder="Contact name"></div><div class="field"><label>Phone number</label><input id="cPhone" type="tel" placeholder="Phone number"></div><div class="field"><label>Email</label><input id="cEmail" type="email" placeholder="Email address"></div><button id="addContact" class="primary">SAVE CONTACT</button></div><div><p class="muted">Contacts are saved in this browser on this device. Use Backup to export a copy before clearing browser data.</p><div id="contactList" class="list"></div></div></div></div></section>
<section id="launcher" class="tab-content hidden"><div class="panel"><h2 class="section-title">APP & WEBSITE LAUNCHER</h2><div class="grid2"><div><div class="field"><label>Shortcut name</label><input id="lName" placeholder="e.g. Maps"></div><div class="field"><label>Website or app link</label><input id="lUrl" placeholder="https://… or supported app link"></div><button id="addLink" class="primary">ADD SHORTCUT</button></div><div><p class="muted">Shortcuts open links supported by iPadOS. A website cannot launch or control every installed app.</p><div id="linkList" class="list"></div></div></div><h3 class="section-title" style="margin-top:20px">QUICK LINKS</h3><div class="linkgrid"><a class="linkcard" target="_blank" rel="noopener" href="https://www.google.com/maps">Maps<span>Open maps</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.youtube.com">YouTube<span>Video</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.google.com">Search<span>Web search</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.wikipedia.org">Wikipedia<span>Reference</span></a></div></div></section>
<section id="missions" class="tab-content hidden"><div class="panel"><h2 class="section-title">MISSION CONTROL — TASKS & REMINDERS</h2><div class="grid2"><div><div class="field"><label>Mission / task</label><input id="taskText" placeholder="What needs doing?"></div><div class="field"><label>Due date (optional)</label><input id="taskDate" type="date"></div><button id="addTask" class="primary">ADD MISSION</button></div><div><div id="taskList" class="list"></div></div></div></div></section>
<section id="intelligence" class="tab-content hidden"><div class="panel"><h2 class="section-title">INTELLIGENCE CENTRE</h2><p class="muted">Open trusted information services. These links do not imply a live data feed inside JARVIS.</p><div class="linkgrid"><a class="linkcard" target="_blank" rel="noopener" href="https://www.bom.gov.au/sa/forecasts/victor-harbor.shtml">Local weather<span>Bureau of Meteorology</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.abc.net.au/news/">News<span>ABC News</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.google.com/maps/dir/">Travel planner<span>Directions and routes</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.timeanddate.com/calendar/">Calendar<span>Calendar reference</span></a></div><div class="field"><label>Travel notes / itinerary</label><textarea id="travelNotes" placeholder="Save trip notes, places to visit, or packing reminders…"></textarea></div><button id="saveTravel">SAVE TRAVEL NOTES</button></div></section>
<section id="smart" class="tab-content hidden"><div class="panel"><h2 class="section-title">SMART HOME CONTROL SHORTCUTS</h2><p class="muted">Add links to compatible smart-home dashboards. Actual device control requires a supported service and account connection.</p><div class="grid2"><div><div class="field"><label>Device / room name</label><input id="sName" placeholder="e.g. Living room lights"></div><div class="field"><label>Control page URL</label><input id="sUrl" placeholder="https://…"></div><button id="addSmart" class="primary">SAVE CONTROL LINK</button></div><div id="smartList" class="list"></div></div></div></section>
<section id="study" class="tab-content hidden"><div class="panel"><h2 class="section-title">STUDY MODE</h2><p class="muted">Ask JARVIS to explain a topic, make practice questions, or help you understand a problem step by step.</p><div class="field"><label>What are you studying?</label><textarea id="studyPrompt" placeholder="Explain fractions with a simple example…"></textarea></div><button id="studyAsk" class="primary">ASK JARVIS IN STUDY MODE</button></div></section>
<section id="media" class="tab-content hidden"><div class="panel"><h2 class="section-title">ENTERTAINMENT CENTRE</h2><div class="linkgrid"><a class="linkcard" target="_blank" rel="noopener" href="https://music.youtube.com">YouTube Music<span>Music service</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://open.spotify.com">Spotify<span>Music service</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.youtube.com">YouTube<span>Videos</span></a><a class="linkcard" target="_blank" rel="noopener" href="https://www.apple.com/au/apple-arcade/">Apple Arcade<span>Games information</span></a></div><p class="muted">Playback and subscriptions are handled by the linked services.</p></div></section>
<section id="memory" class="tab-content hidden"><div class="panel"><h2 class="section-title">J.A.R.V.I.S. MEMORY NOTES</h2><p class="muted">These notes are stored locally in this browser, not automatically sent to the AI provider.</p><div class="field"><label>Memory note</label><textarea id="memoryText" placeholder="A project detail or preference to keep…"></textarea></div><button id="addMemory" class="primary">SAVE MEMORY</button><div id="memoryList" class="list"></div></div></section>
<section id="settings" class="tab-content hidden"><div class="panel"><h2 class="section-title">SYSTEM DIAGNOSTICS & RECOVERY</h2><div class="grid2"><div><div class="item"><span>Dashboard</span><b id="dashDiag">Checking</b></div><div class="item"><span>AI provider configuration</span><b id="providerDiag">Checking</b></div><div class="item"><span>Browser storage</span><b id="storageDiag">Checking</b></div><div class="item"><span>Speech synthesis</span><b id="speechDiag">Checking</b></div><div class="item"><span>Speech recognition</span><b id="recognitionDiag">Checking</b></div></div><div><p class="muted">Backups include contacts, shortcuts, missions, notes, smart-home links, travel notes, workshop blueprints, voice commands and activity log. Keep a copy somewhere safe.</p><div class="row"><button id="backupBtn" class="primary">DOWNLOAD BACKUP</button><button id="restoreBtn">RESTORE BACKUP</button><input id="restoreFile" type="file" accept="application/json,.json" class="hidden"></div><button id="clearBtn" class="danger">CLEAR LOCAL DATA</button><p class="small">Clear local data cannot be undone unless you have a backup. This dashboard's app lock is not a replacement for your iPad passcode.</p></div></div></div></section>
<section id="briefing" class="tab-content hidden"><div class="panel"><h2 class="section-title">DAILY BRIEFING</h2><p class="muted" id="briefDate"></p><div id="briefContent"></div><button id="refreshBrief" class="primary">GENERATE BRIEFING</button><button id="speakBrief">READ BRIEFING ALOUD</button></div></section>
<section id="globe" class="tab-content hidden"><div class="panel"><h2 class="section-title">GLOBAL POSITIONING & WORLD VIEW</h2><div class="globe-wrap"><div class="globe" aria-label="Animated holographic globe"></div></div><div class="grid2"><div class="field"><label>Find a country or city</label><input id="globePlace" placeholder="e.g. Tokyo, Japan"></div><button id="globeSearch" class="primary">LOOK UP LOCATION</button></div><p class="muted">The globe is a visual interface. Location lookup opens a web search; it does not track your position.</p><div id="globeResult" class="brief-card">Select a location to look it up.</div></div></section>
<section id="workshop" class="tab-content hidden"><div class="panel"><h2 class="section-title">HOLOGRAPHIC WORKSHOP</h2><p class="muted">Sketch ideas and save project blueprints locally on this device.</p><div class="field"><label>Blueprint title</label><input id="blueprintTitle" placeholder="Project name"></div><canvas id="blueCanvas" class="workcanvas" width="1000" height="560"></canvas><div class="row"><button id="clearCanvas">CLEAR CANVAS</button><button id="saveBlueprint" class="primary">SAVE BLUEPRINT</button><button id="exportBlueprint">EXPORT IMAGE</button></div><div id="blueprintList" class="list"></div></div></section>
<section id="control" class="tab-content hidden"><div class="panel"><h2 class="section-title">SYSTEM CONTROL CENTRE</h2><div class="grid2"><div class="brief-card"><strong>Website connection</strong><div id="ctlConnection">Checking…</div></div><div class="brief-card"><strong>AI service</strong><div id="ctlAI">Checking…</div></div><div class="brief-card"><strong>Browser network</strong><div id="ctlNetwork">Checking…</div></div><div class="brief-card"><strong>Local storage</strong><div id="ctlStorage">Checking…</div></div></div><button id="runControlScan" class="primary">RUN SYSTEM SCAN</button><h3 class="section-title" style="margin-top:20px">ACTIVITY LOG</h3><div id="activityList" class="list"></div><button id="clearActivity">CLEAR ACTIVITY LOG</button></div></section>
<section id="security" class="tab-content hidden"><div class="panel"><h2 class="section-title">SECURITY CENTRE</h2><p class="muted">A privacy and safety overview for this browser session. This is not a firewall, antivirus, account login, or protection against someone with access to the device.</p><div id="securityChecks" class="list"></div><h3 class="section-title" style="margin-top:18px">PRIVACY CHECKLIST</h3><div class="brief-card">Keep API credentials in Render environment variables, never in this page or saved notes. Use a strong iPad passcode and do not share backup files containing personal contacts.</div><button id="securityRefresh">REFRESH CHECKS</button></div></section>
<section id="commands" class="tab-content hidden"><div class="panel"><h2 class="section-title">VOICE COMMAND BUILDER</h2><p class="muted">Create custom phrases that switch JARVIS panels or start supported actions. Voice recognition depends on browser support.</p><div class="grid2"><div><div class="field"><label>Spoken phrase</label><input id="cmdPhrase" placeholder="e.g. open mission control"></div><div class="field"><label>Action</label><select id="cmdAction"><option value="tab:home">Open Home</option><option value="tab:missions">Open Mission Control</option><option value="tab:briefing">Open Daily Briefing</option><option value="tab:globe">Open World Globe</option><option value="tab:workshop">Open Workshop</option><option value="tab:control">Open Control Centre</option><option value="briefing">Read Daily Briefing</option><option value="scan">Run System Scan</option></select></div><button id="addCommand" class="primary">SAVE VOICE COMMAND</button></div><div id="commandList" class="list"></div></div><button id="testCommand">TEST VOICE COMMANDS WITH MICROPHONE</button></div></section>
</main><div class="foot">J.A.R.V.I.S. CLOUD INTERFACE · Keep private credentials out of chat and saved notes. This website cannot replace iPadOS or directly control all device features.</div>
<script>
const $=id=>document.getElementById(id);let mode='QUICK',voice=true;
const KEY='jarvisCommandCentreV1';const empty={contacts:[],links:[],tasks:[],memories:[],smart:[],travel:'',blueprints:[],commands:[],activity:[]};let db={...empty};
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
function renderAll(){renderContacts();renderLinks();renderTasks();renderMemories();renderSmart();$('travelNotes').value=db.travel||'';renderBlueprints();renderCommands();renderActivity();briefing();securityChecks();}
function logActivity(text){db.activity.unshift({text,at:new Date().toLocaleString()});db.activity=db.activity.slice(0,60);persist();renderActivity();}
function renderActivity(){$('activityList').innerHTML=(db.activity||[]).map(x=>itemRow(esc(x.text),esc(x.at))).join('')||'<p class="muted">No activity recorded yet.</p>';}
function briefing(){const open=db.tasks.filter(t=>!t.done),done=db.tasks.filter(t=>t.done);$('briefDate').textContent=new Date().toLocaleDateString(undefined,{weekday:'long',day:'numeric',month:'long',year:'numeric'});$('briefContent').innerHTML=`<div class="brief-card"><strong>Mission overview</strong><p>${open.length} outstanding task(s), ${done.length} completed.</p><div class="meter"><span style="width:${db.tasks.length?Math.round(done.length/db.tasks.length*100):0}%"></span></div></div><div class="brief-card"><strong>Next priorities</strong>${open.length?'<ul>'+open.slice(0,6).map(t=>`<li>${esc(t.text)}${t.date?' — '+esc(t.date):''}</li>`).join('')+'</ul>':'<p>No outstanding tasks. You are clear.</p>'}</div><div class="brief-card"><strong>Travel notes</strong><p>${esc(db.travel||'No travel notes saved.')}</p></div><div class="brief-card"><strong>System note</strong><p>Weather and news are opened through external information services; they are not live feeds in this briefing.</p></div>`;}
function readBriefing(){const text=`Daily briefing. ${db.tasks.filter(t=>!t.done).length} outstanding tasks. `+db.tasks.filter(t=>!t.done).slice(0,5).map(t=>t.text).join('. ')+'. '+(db.travel?'Travel notes: '+db.travel:'No travel notes saved.');speak(text);logActivity('Daily briefing read aloud');}
function renderBlueprints(){$('blueprintList').innerHTML=(db.blueprints||[]).map((b,i)=>itemRow(`<b>${esc(b.title)}</b>`,`Saved ${esc(b.at)}`,`<button data-blueprint="${i}">View</button><button data-del="blueprints" data-i="${i}">Delete</button>`)).join('')||'<p class="muted">No blueprints saved.</p>';}
function renderCommands(){$('commandList').innerHTML=(db.commands||[]).map((c,i)=>itemRow(`<b>${esc(c.phrase)}</b>`,esc(c.action),`<button data-del="commands" data-i="${i}">Delete</button>`)).join('')||'<p class="muted">No custom commands saved.</p>';}
function securityChecks(){const rows=[['HTTPS connection',location.protocol==='https:'?'Secure connection':'Not using HTTPS'],['Browser storage','Local browser storage is enabled when available'],['AI credentials','Stored on server environment, not in this page'],['Microphone','Only used after you press the microphone control'],['Device access','JARVIS cannot inspect other apps or control iPadOS']];$('securityChecks').innerHTML=rows.map(x=>itemRow(esc(x[0]),esc(x[1]))).join('');}
async function runControlScan(){ $('ctlNetwork').textContent=navigator.onLine?'Online':'Offline';$('ctlStorage').textContent='Checking…';try{if(navigator.storage&&navigator.storage.estimate){const q=await navigator.storage.estimate();$('ctlStorage').textContent=`${Math.round((q.usage||0)/1024/1024*10)/10} MB used`; }else $('ctlStorage').textContent='Estimate unavailable';const r=await fetch('/health',{cache:'no-store'});$('ctlConnection').textContent=r.ok?'Online':'HTTP '+r.status;const a=await fetch('/api/status',{cache:'no-store'});const j=await a.json();$('ctlAI').textContent=j.configured?'Configured':'Not configured';logActivity('System scan completed');}catch(e){$('ctlConnection').textContent='Connection error';$('ctlAI').textContent='Unavailable';logActivity('System scan failed');}}
function runCustomCommand(phrase){const c=(db.commands||[]).find(x=>x.phrase.toLowerCase()===phrase.toLowerCase());if(!c)return false;if(c.action.startsWith('tab:')){const tab=c.action.slice(4);const b=document.querySelector(`nav button[data-tab="${tab}"]`);if(b)b.click();}else if(c.action==='briefing'){briefing();readBriefing();}else if(c.action==='scan'){runControlScan();}logActivity('Voice command: '+c.phrase);return true;}
function addMsg(t,who='jarvis'){const d=document.createElement('div');d.className='msg '+(who==='user'?'user':'');d.textContent=(who==='user'?'YOU: ':'JARVIS: ')+t;$('messages').appendChild(d);$('messages').scrollTop=$('messages').scrollHeight;}
function speak(t){if(voice&&'speechSynthesis'in window){speechSynthesis.cancel();const holo=document.querySelector('.holo');const u=new SpeechSynthesisUtterance(t);u.lang='en-GB';u.rate=.94;u.onstart=()=>holo&&holo.classList.add('speaking');u.onend=u.onerror=()=>holo&&holo.classList.remove('speaking');speechSynthesis.speak(u);}}
async function ask(message,chosenMode=mode){if(!message.trim())return;addMsg(message,'user');$('send').disabled=true;try{const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,mode:chosenMode})});const data=await r.json();if(!r.ok)throw new Error(data.error||'Request failed');addMsg(data.reply||'I could not form a response.');speak(data.reply||'');}catch(e){addMsg('I could not reach the cloud AI service. '+e.message);}finally{$('send').disabled=false;}}
$('send').onclick=()=>{const v=$('prompt').value.trim();$('prompt').value='';ask(v);};$('prompt').addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();$('send').click();}});
$('quick').onclick=()=>{mode='QUICK';$('quick').classList.add('active');$('full').classList.remove('active');addMsg('QUICK mode selected.');};$('full').onclick=()=>{mode='FULL';$('full').classList.add('active');$('quick').classList.remove('active');addMsg('FULL mode selected.');};
$('voice').onclick=()=>{voice=!voice;$('voice').textContent='VOICE: '+(voice?'ON':'OFF');if(!voice&&'speechSynthesis'in window){speechSynthesis.cancel();document.querySelector('.holo')?.classList.remove('speaking');}};
$('mic').onclick=()=>{const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){addMsg('Speech recognition is not supported in this browser. Use iPad keyboard dictation or type instead.');return;}const rec=new SR();rec.lang='en-GB';rec.interimResults=false;rec.onresult=e=>ask(e.results[0][0].transcript);rec.onerror=()=>addMsg('Microphone unavailable. Check browser microphone permission.');try{rec.start();}catch(e){addMsg('Could not start microphone. Try again or use keyboard dictation.');}};
$('nav').addEventListener('click',e=>{const b=e.target.closest('button[data-tab]');if(!b)return;document.querySelectorAll('.tab-content').forEach(x=>x.classList.add('hidden'));$(b.dataset.tab).classList.remove('hidden');document.querySelectorAll('nav button').forEach(x=>x.classList.toggle('active',x===b));});
$('addContact').onclick=()=>{const name=$('cName').value.trim(),phone=$('cPhone').value.trim(),email=$('cEmail').value.trim();if(!name){alert('Enter a contact name.');return;}db.contacts.push({name,phone,email});persist();renderContacts();$('cName').value=$('cPhone').value=$('cEmail').value='';};
$('addLink').onclick=()=>{const name=$('lName').value.trim(),url=safeUrl($('lUrl').value.trim());if(!name||!url){alert('Enter a name and a valid http, https, mailto or tel link.');return;}db.links.push({name,url});persist();renderLinks();$('lName').value=$('lUrl').value='';};
$('addTask').onclick=()=>{const text=$('taskText').value.trim();if(!text)return;db.tasks.push({text,date:$('taskDate').value,done:false});persist();renderTasks();logActivity('Mission added: '+text);$('taskText').value='';$('taskDate').value='';};
$('addMemory').onclick=()=>{const v=$('memoryText').value.trim();if(!v)return;db.memories.unshift(v);persist();renderMemories();$('memoryText').value='';};
$('addSmart').onclick=()=>{const name=$('sName').value.trim(),url=safeUrl($('sUrl').value.trim());if(!name||!url){alert('Enter a name and a valid URL.');return;}db.smart.push({name,url});persist();renderSmart();$('sName').value=$('sUrl').value='';};
$('saveTravel').onclick=()=>{db.travel=$('travelNotes').value;persist();alert('Travel notes saved on this device.');};
$('studyAsk').onclick=()=>{const v=$('studyPrompt').value.trim();if(v)ask('STUDY MODE: Please teach me this step by step, check my understanding, and do not simply give me answers to graded work. Topic: '+v,'FULL');};
document.addEventListener('click',e=>{const d=e.target.closest('[data-del]');if(d){const key=d.dataset.del;db[key].splice(Number(d.dataset.i),1);persist();renderAll();}const o=e.target.closest('[data-open]');if(o){const x=db.links[Number(o.dataset.open)];if(x)window.open(x.url,'_blank','noopener');}});
document.addEventListener('change',e=>{if(e.target.matches('[data-task]')){db.tasks[Number(e.target.dataset.task)].done=e.target.checked;persist();renderTasks();briefing();logActivity('Mission status changed');}});
$('refreshBrief').onclick=()=>{briefing();logActivity('Daily briefing refreshed');};$('speakBrief').onclick=readBriefing;
$('globeSearch').onclick=()=>{const q=$('globePlace').value.trim();if(!q)return;$('globeResult').textContent='Opening a location search for '+q+'.';window.open('https://www.google.com/maps/search/'+encodeURIComponent(q),'_blank','noopener');logActivity('Location lookup: '+q);};
const canvas=$('blueCanvas'),ctx=canvas.getContext('2d');let drawing=false;function canvasPos(e){const r=canvas.getBoundingClientRect();return{x:(e.clientX-r.left)*canvas.width/r.width,y:(e.clientY-r.top)*canvas.height/r.height};}ctx.strokeStyle='#62eaff';ctx.lineWidth=4;ctx.lineCap='round';canvas.addEventListener('pointerdown',e=>{drawing=true;const p=canvasPos(e);ctx.beginPath();ctx.moveTo(p.x,p.y);canvas.setPointerCapture(e.pointerId);});canvas.addEventListener('pointermove',e=>{if(!drawing)return;const p=canvasPos(e);ctx.lineTo(p.x,p.y);ctx.stroke();});canvas.addEventListener('pointerup',()=>drawing=false);canvas.addEventListener('pointercancel',()=>drawing=false);
$('clearCanvas').onclick=()=>ctx.clearRect(0,0,canvas.width,canvas.height);$('saveBlueprint').onclick=()=>{const title=$('blueprintTitle').value.trim();if(!title){alert('Enter a blueprint title.');return;}db.blueprints.unshift({title,at:new Date().toLocaleString(),image:canvas.toDataURL('image/png')});persist();renderBlueprints();logActivity('Blueprint saved: '+title);};$('exportBlueprint').onclick=()=>{const a=document.createElement('a');a.href=canvas.toDataURL('image/png');a.download='JARVIS_Blueprint.png';a.click();};
$('runControlScan').onclick=runControlScan;$('securityRefresh').onclick=securityChecks;$('clearActivity').onclick=()=>{db.activity=[];persist();renderActivity();};
$('addCommand').onclick=()=>{const phrase=$('cmdPhrase').value.trim(),action=$('cmdAction').value;if(!phrase){alert('Enter a spoken phrase.');return;}if((db.commands||[]).some(x=>x.phrase.toLowerCase()===phrase.toLowerCase())){alert('That phrase already exists.');return;}db.commands.push({phrase,action});persist();renderCommands();$('cmdPhrase').value='';logActivity('Voice command added: '+phrase);};
$('testCommand').onclick=()=>{const SR=window.SpeechRecognition||window.webkitSpeechRecognition;if(!SR){addMsg('Speech recognition is unavailable in this browser.');return;}const rec=new SR();rec.lang='en-GB';rec.interimResults=false;rec.onresult=e=>{const heard=e.results[0][0].transcript.trim();addMsg('Heard: '+heard);if(!runCustomCommand(heard))addMsg('No exact custom command matched.');};rec.onerror=()=>addMsg('Microphone permission or recognition error.');try{rec.start();}catch(e){addMsg('Could not start microphone.');}};
document.addEventListener('click',e=>{const b=e.target.closest('[data-blueprint]');if(b){const x=db.blueprints[Number(b.dataset.blueprint)];if(x){const w=window.open();if(w){w.document.write('<title>'+esc(x.title)+'</title><img style="max-width:100%" src="'+x.image+'">');w.document.close();}}}});
function backup(){const blob=new Blob([JSON.stringify({format:'JARVIS_BACKUP_V1',created:new Date().toISOString(),data:db},null,2)],{type:'application/json'});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='JARVIS_Backup_'+new Date().toISOString().slice(0,10)+'.json';a.click();URL.revokeObjectURL(a.href);}
function restore(file){const r=new FileReader();r.onload=()=>{try{const parsed=JSON.parse(r.result);const incoming=parsed.data||parsed;if(!incoming||typeof incoming!=='object')throw new Error('Invalid backup');db={...empty,...incoming};persist();renderAll();alert('Backup restored.');}catch(e){alert('That backup file could not be read.');}};r.readAsText(file);}
$('backupBtn').onclick=backup;$('backupTop').onclick=backup;$('restoreBtn').onclick=()=>$('restoreFile').click();$('restoreTop').onclick=()=>$('restoreFile').click();$('restoreFile').onchange=e=>{if(e.target.files[0])restore(e.target.files[0]);e.target.value='';};
$('clearBtn').onclick=()=>{if(confirm('Clear all JARVIS contacts, shortcuts, missions, notes and travel data from this browser? This cannot be undone without a backup.')){db={...empty};persist();renderAll();}};
async function diagnostics(){ $('dashDiag').textContent='Online';$('speechDiag').textContent=('speechSynthesis'in window)?'Available':'Unavailable';$('recognitionDiag').textContent=(window.SpeechRecognition||window.webkitSpeechRecognition)?'Available':'Not supported';$('voiceState').textContent=('speechSynthesis'in window)?'READY':'LIMITED';try{const r=await fetch('/api/status');const s=await r.json();$('providerDiag').textContent=s.configured?'Configured':'Needs setup';$('aiState').textContent=s.configured?'READY':'CHECK';$('systemStatus').textContent=s.configured?'● CLOUD AI READY':'● DASHBOARD ONLINE';}catch(e){$('providerDiag').textContent='Unreachable';$('aiState').textContent='OFFLINE';$('systemStatus').textContent='● PARTIAL CONNECTION';}}
load();diagnostics();runControlScan();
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
