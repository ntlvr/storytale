/* v141: экран боя Фэнтези (движок e2) — раскадровка. Акт = страница комикса, событие = панель.
   Текущая панель живая: в неё копируется сцена с холста (фон места, спрайты, бой). Готовая панель
   застывает: картинка события (если есть иллюстрация бита) или кадр сцены, плюс подпись события.
   Панели остаются на странице, поэтому на перемотке видно всю цепочку. Конец акта: карточки, затем
   страница переворачивается. */
(function(){
  if (typeof loop !== "function" || typeof stageUI !== "function") return;
  const ROM = ["I", "II", "III", "IV"];
  let SB = null; // {act, page, panels:[{si, el, cv}], live, pendingAct}
  const on = () => ui.f && ui.f.e2 && ui.genre === "fantasy" && !ui.sbOff;
  const W = () => document.getElementById("world");
  function caption(s){ let t = String((s && s.text) || "").replace(/\s+/g, " ").trim();
    if (t.length > 230) t = t.slice(0, 227).replace(/\s\S*$/, "") + "…";
    return t.charAt(0).toUpperCase() + t.slice(1); }
  function photoFor(si){ if (typeof bcPhoto !== "function" || !ui.preCards) return null; const L = ui.f.e2.list[si];
    if (L && L.fight) return null; // бой — кадр самой сцены
    const used = new Set((SB ? SB.panels : []).map(q => q.photo).filter(Boolean));
    for (const b of ui.preCards) if (b.si === si){ const p = bcPhoto(b); if (p && !used.has(p)) return p; } return null; } // одна картинка — один раз на странице
  function stagesOf(act){ const r = []; STAGES.forEach((s, i) => { if (s.act === act) r.push(i); }); return r; }
  function build(act, flip){
    const w = W(); if (!w) return; let pg = w.querySelector(".sb-page");
    if (pg && flip){ const old = pg; old.classList.add("flip-out"); setTimeout(() => old.remove(), 650); pg = null; } else if (pg) pg.remove();
    const sis = stagesOf(act), n = sis.length, cols = n <= 2 ? n : n <= 4 ? 2 : n <= 6 ? 3 : 4, rows = Math.ceil(n / cols);
    pg = document.createElement("div"); pg.className = "sb-page" + (flip ? " flip-in" : "");
    pg.innerHTML = `<div class="sb-head"><b>Акт ${ROM[act] || act + 1}</b><span>${n} ${n === 1 ? "сцена" : n < 5 ? "сцены" : "сцен"}</span></div><div class="sb-grid" style="--c:${cols};--r:${rows}"></div>`;
    const grid = pg.querySelector(".sb-grid"), panels = [];
    sis.forEach((si, k) => { const el = document.createElement("div"); el.className = "sb-pan empty" + ((k + 1) % cols && k < n - 1 ? " arr" : "") + (k < n - 1 && (k + 1) % cols === 0 ? " arr-down" : "");
      el.innerHTML = `<i class="sb-n">${k + 1}</i><div class="sb-pic"></div><p class="sb-cap"></p>`; grid.appendChild(el); panels.push({si, el}); });
    w.appendChild(pg); w.classList.add("sb");
    SB = {act, page:pg, panels, live:null, pendingAct:null};
  }
  function panelOf(si){ return SB && SB.panels.find(p => p.si === si); }
  function activate(si){ const p = panelOf(si); if (!p) return; const L = ui.f.e2.list[si];
    p.el.classList.remove("empty"); p.el.classList.add("live");
    const pic = p.el.querySelector(".sb-pic"); pic.innerHTML = ""; const c = document.createElement("canvas"); c.width = 480; c.height = 270; pic.appendChild(c); p.cv = c;
    p.el.querySelector(".sb-cap").textContent = caption(L);
    p.el.title = (L && L.title ? L.title + ": " : "") + ((L && L.text) || "");
    SB.live = p; }
  function freeze(p){ if (!p || !p.el.classList.contains("live")) return; p.el.classList.remove("live"); p.el.classList.add("done");
    const pic = p.el.querySelector(".sb-pic"), ph = photoFor(p.si); p.photo = ph;
    if (ph){ pic.innerHTML = ""; const d = document.createElement("div"); d.className = "sb-img"; d.style.backgroundImage = `url("${ph}")`; pic.appendChild(d); }
    else if (p.cv){ p.cv.classList.add("sb-still"); }
    if (SB && SB.live === p) SB.live = null; }
  // кадр сцены: середина холста, без верхней плашки героя и нижней подписи акта
  const SRC = {x:0, y:30, w:960, h:470};
  function copy(){ const p = SB && SB.live; if (!p || !p.cv) return; const cv = document.getElementById("cv"); if (!cv) return;
    const g = p.cv.getContext("2d"); try { g.drawImage(cv, SRC.x, SRC.y, SRC.w, SRC.h, 0, 0, p.cv.width, p.cv.height); } catch(e){} }
  function teardown(){ const w = W(); if (w){ w.classList.remove("sb"); const pg = w.querySelector(".sb-page"); if (pg) pg.remove(); } SB = null; }

  const _st = stageUI;
  stageUI = function(e){
    if (!(e && e.t === "stage" && on())) return _st.apply(this, arguments);
    const act = STAGES[e.si] ? STAGES[e.si].act : 0;
    if (!SB) build(act, false);
    if (SB.live) freeze(SB.live);
    const r = _st.apply(this, arguments);
    if (act !== SB.act){ SB.pendingAct = {act, si:e.si}; } else activate(e.si);
    return r; };
  const _loop = loop;
  loop = function(now){ const r = _loop(now);
    if (SB){ if (!on()) teardown();
      else { if (SB.pendingAct && !(ui.cardWait > 0)){ const pa = SB.pendingAct; build(pa.act, true); activate(pa.si); }
        copy(); } }
    return r; };
  // конец боя: последняя панель застывает, страница остаётся до итога
  if (typeof finish === "function"){ const _fin = finish; finish = function(){ if (SB && SB.live) freeze(SB.live); return _fin.apply(this, arguments); }; }
  const _sf = startFight; startFight = function(){ teardown(); return _sf.apply(this, arguments); };
  if (typeof edIntro === "function"){ const _ed = edIntro; edIntro = function(){ teardown(); return _ed.apply(this, arguments); }; }
})();
