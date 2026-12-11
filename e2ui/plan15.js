/* v171 (план PV 2026-12-01): Детектив без выбора злодея. Убийца — один из трёх подозреваемых,
   его выбирает сама история при «Начать историю». На экране выбора три злодея Детектива показаны
   как «Подозреваемые» (не нажимаются), досье злодея — «???». Досье злодея перед боем у Детектива нет. */
(function(){
  if (typeof renderSetup !== "function" || typeof edIntro !== "function") return;
  const DET = () => ui.genre === "detective";
  function rollVillain(){
    let L = []; try { L = Object.keys(CC().foes || {}); } catch(e){}
    if (L.length) ui.antag = L[Math.floor(Math.random() * L.length)];
    try { fixCast(); } catch(e){}
  }
  function hideVillain(){
    const tag = document.querySelector(".ed .ed-tag.v");
    if (tag){ const tx = [...tag.childNodes].reverse().find(n => n.nodeType === 3 && n.textContent.trim()); if (tx) tx.textContent = "Подозреваемые"; }
    document.querySelectorAll(".ed .pt2.v").forEach(b => {
      b.classList.remove("sel"); b.setAttribute("aria-pressed", "false"); b.setAttribute("aria-disabled", "true"); b.tabIndex = -1;
      b.style.pointerEvents = "none"; b.title = "Один из троих — убийца. Кто именно, решит история";
      b.querySelectorAll(".pen").forEach(x => x.remove()); });
    const dv = document.querySelector(".ed .ed-dv");
    if (dv){ const ph = dv.querySelector(".ed-ph"), fs = dv.querySelector(".ed-fs");
      if (ph) ph.innerHTML = `<div class="p15-q" aria-hidden="true">?</div>`;
      if (fs) fs.innerHTML = edRows([["Имя", "???"], ["Роль", "убийца"]]) + `<p class="ed-note">кто из троих — узнаешь по ходу дела</p>`; }
    const ms = document.querySelector(".ed .ed-ms p");
    if (ms){ let HN = ""; try { HN = (SIMF_HEROES[ui.protag] || {}).full || HC().name; } catch(e){} if (HN) ms.textContent = `${capS(HN)} ещё не знает, кто из троих убийца. Это решит история.`; }
  }
  const _rs = renderSetup;
  renderSetup = function(){ const r = _rs.apply(this, arguments); try { if (DET()) hideVillain(); } catch(e){ console.warn("plan15", e); } return r; };
  const _ei = edIntro;
  edIntro = function(step){
    if (DET()){
      if (!step) rollVillain();
      else { const sh = document.getElementById("sheet"); if (sh) sh.classList.remove("mode-ed"); startFight(); return; } // досье убийцы не показываем
    }
    const r = _ei.apply(this, arguments);
    if (DET() && !step){ const c = document.querySelector(".edi-closed.v"); if (c){ const l = c.querySelector(".edi-lbl"), s = c.querySelector("small");
      if (l) l.textContent = "Убийца"; if (s) s.textContent = "имя назовёт расследование"; } }
    return r;
  };
  // досье злодея на столе боя: у Детектива — «Убийца ???», пока история не назовёт имя (или до финала)
  const named = () => { try { const f = ui.f, L = f.e2.list; return L.slice(0, f.si + 1).some(x => x.boss || x.title === "Имя убийцы"); } catch(e){ return true; } };
  if (typeof edbDos === "function"){ const _dos = edbDos;
    edbDos = function(side){ if (side !== "v" || !DET() || ui.p15rev) return _dos.apply(this, arguments);
      return `<div class="pp edb-dos v" style="--r:1deg"><span class="pin"></span><h4>Убийца</h4><div class="ed-ph"><div class="p15-q" aria-hidden="true">?</div></div><p class="edb-nm">???</p><div class="ed-fs">${edRows([["Кто", "один из троих"], ["Цель", "???", "stamp"]])}</div></div>`; }; }
  const _sf = startFight;
  startFight = function(){ ui.p15rev = false; return _sf.apply(this, arguments); };
  const _stUI = stageUI;
  stageUI = function(e){ const r = _stUI.apply(this, arguments);
    try { if (e && e.t === "stage" && DET() && !ui.p15rev && named()){ ui.p15rev = true; const d = document.querySelector(".edb-dos.v");
      if (d){ const t = document.createElement("div"); t.innerHTML = edbDos("v"); const n = t.firstElementChild; if (n){ d.replaceWith(n); n.querySelectorAll("canvas").forEach(c => { try { drawPortrait(c, "v", ui.antag, 0); } catch(err){} }); } } } } catch(err){ console.warn("plan15", err); }
    return r; };
  const st = document.createElement("style");
  st.textContent = `.ed .p15-q{display:grid;place-items:center;width:100%;aspect-ratio:3/4;background:#2a2119;color:#e9dcc0;font:700 64px/1 "TT2020","PT Mono",monospace;filter:sepia(.4)}
.ed .pt2.v[aria-disabled="true"]{cursor:default}`;
  document.head.appendChild(st);
})();
