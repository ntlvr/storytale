/* v152 (PV): журнал боя для отладки. Кнопка «Лог боя» в углу сцены (и клавиша L) открывает окно с JSON:
   настройки, история e2, ход боя по секундам, события и ошибки. Можно скопировать или скачать файлом. */
(function(){
  if (typeof loop !== "function") return;
  const LOG = {t0:Date.now(), errs:[], tl:[], ev:[]}; window.__boylog = LOG;
  const now = () => Math.round((Date.now() - LOG.t0) / 100) / 10;
  const err = (kind, m) => { LOG.errs.push({t:now(), kind, m:String(m).slice(0, 400)}); if (LOG.errs.length > 80) LOG.errs.shift(); };
  window.addEventListener("error", e => err("error", (e.message || "") + " @" + (e.filename || "").split("/").pop() + ":" + e.lineno + "\n" + (e.error && e.error.stack || "")));
  window.addEventListener("unhandledrejection", e => err("promise", e.reason && (e.reason.stack || e.reason)));
  const cw = console.warn, ce = console.error;
  console.warn = function(){ err("warn", [...arguments].join(" ")); return cw.apply(console, arguments); };
  console.error = function(){ err("console", [...arguments].join(" ")); return ce.apply(console, arguments); };

  let last = 0, sig = "";
  const hp = u => u ? Math.round(u.hp) + "/" + Math.round(u.maxHp) : null;
  function snap(){ const f = ui.f; if (!f) return null; const X = f.e2 || {}, K = window.__karta && window.__karta();
    return {si:f.si, ph:f.phase, beat:f.beat, turn:f.turn, over:!!f.over, end:f.end || null, fin:!!ui.finished, paused:!!ui.paused, speed:ui.speed,
      hero:hp(f.hero), foe:f.foe ? (f.foe.name || "") + " " + hp(f.foe) : null, q:X.q ? X.q.length : null, left:X.left,
      cards:document.querySelectorAll("#world .bcard").length, cardWait:document.querySelectorAll("#world .bcard.wait").length,
      karta:K ? {si:K.si, hold:!!K.hold, wait:!!K.wait, walk:!!K.walking, shown:!!K.shown, go:!!K.go, fork:!!K.fork} : null, auto:!!ui.kartaAuto, hint:!!ui.hint, holdMs:Math.round((ui.holdUntil || 0) - performance.now()), fp:window.__cards ? window.__cards() : null, finPend:!!ui.finishPending}; }
  let wbeat = -1, wt = Date.now(), flagged = false;
  function watch(){ const f = ui.f; if (!f || f.over || ui.finished){ wt = Date.now(); return; }
    const K = window.__karta && window.__karta(), userWait = ui.paused || f.phase === "fork" || (K && K.wait) || document.querySelector("#world .bcard.wait, #world .k-fork, .boylog");
    if (f.beat !== wbeat || userWait){ wbeat = f.beat; wt = Date.now(); if (flagged){ flagged = false; const b = document.querySelector("#world .bl-btn"); if (b) b.classList.remove("hot"); } return; }
    if (Date.now() - wt > 15000 && !flagged){ flagged = true; const s = snap(); s.t = now(); s.watchdog = true; LOG.tl.push(s); err("watchdog", "история стоит 15 с без видимой причины");
      const b = document.querySelector("#world .bl-btn"); if (b){ b.classList.add("hot"); b.textContent = "Застряло? Лог боя"; } } }
  setInterval(watch, 1000);
  const _lp = loop;
  loop = function(t){
    try { if (ui.f && Date.now() - last > 1000){ last = Date.now(); const s = snap(); const k = JSON.stringify(s);
        if (k !== sig){ sig = k; s.t = now(); LOG.tl.push(s); if (LOG.tl.length > 900) LOG.tl.shift(); } } } catch(e){}
    return _lp.apply(this, arguments);
  };
  if (typeof step === "function"){ const _st = step;
    step = function(f){ const ev = _st.apply(this, arguments);
      try { (ev || []).forEach(e => { if (/^(stage|act|fork|foeDown|flee|compDie|end|finish)$/.test(e.t) || e.t === "hit" && e.crit)
        LOG.ev.push({t:now(), si:f.si, e:e.t, title:e.title, k:e.k, crit:e.crit, dmg:e.dmg && Math.round(e.dmg)}); if (LOG.ev.length > 400) LOG.ev.shift(); }); } catch(e){}
      return ev; }; }

  function dump(){ const f = ui.f || {}, X = f.e2 || {};
    let story = null; try { story = (X.list || []).map((s, i) => ({i, act:s.act, t:s.t, title:s.title, fight:s.fight ? {kind:s.fight.kind, win:s.fight.win, beats:(s.fight.beats || []).length} : null, boss:!!s.boss, fork:s.fork, text:s.text})); } catch(e){}
    return JSON.stringify({ver:"v152", when:new Date().toISOString(), ua:navigator.userAgent, genre:ui.genre, hero:ui.protag, villain:ui.antag,
      skills:ui.skills, setup:f.setup, seed:f.seed, cards:ui.handIds || f.handIds, end:f.end, bossResult:f.bossResult,
      now:snap(), story, timeline:LOG.tl, events:LOG.ev, errors:LOG.errs}, null, 1); }

  function open(){ let o = document.querySelector(".boylog"); if (o){ o.remove(); return; }
    const w = document.getElementById("world") || document.body, txt = dump();
    o = document.createElement("div"); o.className = "boylog";
    o.innerHTML = '<div class="bl-in"><b>Лог боя</b><p>Скопируй или скачай и пришли в чат.</p><textarea readonly></textarea><div class="bl-b"><button type="button" class="bl-c">Скопировать</button><button type="button" class="bl-d">Скачать .json</button><button type="button" class="bl-x">Закрыть</button></div></div>';
    o.querySelector("textarea").value = txt; w.appendChild(o);
    const ta = o.querySelector("textarea");
    o.querySelector(".bl-c").onclick = e => { ta.select(); let ok = false; try { ok = document.execCommand("copy"); } catch(_){}
      if (navigator.clipboard) navigator.clipboard.writeText(txt).then(() => e.target.textContent = "Скопировано", () => { if (ok) e.target.textContent = "Скопировано"; });
      else if (ok) e.target.textContent = "Скопировано"; };
    o.querySelector(".bl-d").onclick = () => { try { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([txt], {type:"application/json"})); a.download = "chernila-boy-" + Date.now() + ".json"; document.body.appendChild(a); a.click(); a.remove(); } catch(e){ ta.select(); } };
    o.querySelector(".bl-x").onclick = () => o.remove(); }
  window.boyLog = open;

  function btn(){ const w = document.getElementById("world"); if (!w || w.querySelector(".bl-btn")) return;
    const b = document.createElement("button"); b.type = "button"; b.className = "bl-btn"; b.textContent = "Лог боя"; b.title = "Журнал боя для отладки (клавиша L)"; b.onclick = open; w.appendChild(b); }
  setInterval(btn, 1500);
  document.addEventListener("keydown", e => { if ((e.key === "l" || e.key === "L" || e.key === "д" || e.key === "Д") && !/INPUT|TEXTAREA/.test((document.activeElement || {}).tagName || "") && ui.f) open(); });
})();

/* v155 (PV, временно, для отладки): кнопка «⚡ Сразу к колесу» на экране выбора истории —
   Фэнтези, случайные герой/злодей, случайные ползунки и карточки, все экраны до боя пролистываются сами. */
(function(){
  const R = n => Math.floor(Math.random() * n), vis = el => el && el.offsetParent !== null;
  const randRanges = () => document.querySelectorAll('input[type=range]').forEach(r => { if (!vis(r)) return;
    const mn = +r.min || 0, mx = +r.max || 100, st = +r.step || 1; r.value = mn + Math.round(Math.random() * (mx - mn) / st) * st;
    r.dispatchEvent(new Event("input", {bubbles:true})); r.dispatchEvent(new Event("change", {bubbles:true})); });
  async function go(btn){
    btn.disabled = true; btn.textContent = "Генерирую…";
    const wait = ms => new Promise(r => setTimeout(r, ms));
    const cur = document.querySelector(".gn2.sel"), keep = cur && /Детектив/.test(cur.textContent); // v159: Детектив тоже (если выбран)
    const g = keep ? cur : [...document.querySelectorAll(".gn2")].find(b => /Фэнтези/.test(b.textContent)); if (g && !g.classList.contains("sel")) g.click(); await wait(200);
    const hs = [...document.querySelectorAll(".pt2.h")].filter(vis), vs = [...document.querySelectorAll(".pt2.v")].filter(vis);
    if (hs.length) hs[R(hs.length)].click(); await wait(100); if (vs.length) vs[R(vs.length)].click(); await wait(100);
    randRanges(); await wait(100);
    let cardsDone = false;
    for (let k = 0; k < 40; k++){
      if (typeof ui !== "undefined" && ui.f && ui.f.e2) break;
      randRanges();
      if (!cardsDone){ const cs = [...document.querySelectorAll(".cc-card")].filter(c => vis(c) && !c.disabled);
        if (cs.length){ cardsDone = true; for (let j = 0; j < 3 && cs.length; j++){ cs.splice(R(cs.length), 1)[0].click(); await wait(120); } } }
      for (const id of ["#startBtn", "#ccGo", "#skipIntro", "#goBtn"]){ const b = document.querySelector(id); if (vis(b) && !b.disabled){ b.click(); break; } }
      await wait(700);
    }
    btn.disabled = false; btn.textContent = "⚡ Сразу к колесу";
  }
  function place(){ const s = document.getElementById("startBtn"); let b = document.querySelector(".dbg-go");
    if (!vis(s)){ if (b) b.style.display = "none"; return; }
    if (!b){ b = document.createElement("button"); b.type = "button"; b.className = "dbg-go"; b.textContent = "⚡ Сразу к колесу"; b.title = "Отладка: всё случайно, сразу в бой на карте (Фэнтези или выбранный Детектив)"; b.onclick = () => go(b); document.body.appendChild(b); }
    b.style.display = ""; }
  setInterval(place, 800);
})();
