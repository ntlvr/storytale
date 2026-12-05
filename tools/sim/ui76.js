/* ===== v97: бой без колеса пути; карточки битов всплывают в бою, в момент своего события ===== */
// Бой детерминирован по сиду (ENG.r), поэтому его можно прогнать заранее и узнать, какие карточки выпадут.
// Свой генератор у боя свой: тексты лога и прочие случайности его больше не сдвигают.
(function(){
  const REAL = new WeakSet(), _mf = makeFight, _st = step;
  makeFight = function(s){ if (ui.fightSeedNext != null) s = Object.assign({}, s, {seed:ui.fightSeedNext}); const f = _mf(s); f._r = ENG.r; REAL.add(f); ENG.r = Math.random; return f; };
  step = function(f){ if (!REAL.has(f)) return _st(f); const o = ENG.r; ENG.r = f._r; try { return _st(f); } finally { ENG.r = o; } };
})();
function preRunCards(){
  ui.preCards = null; ui.preSyn = null; ui.preBeats = null; ui.fightSeedNext = ui.bookSeedNext = null;
  if (!SIM_ON(ui.genre) || !ui.pre) return;
  const seed = Math.floor(Math.random() * 4294967296), bseed = Math.floor(Math.random() * 1e9), sF = ui.f, sB = ui.book, sT = SYN_TIPS_PENDING, sE = ui.edBeats;
  ui.fightSeedNext = seed; ui.bookSeedNext = bseed;
  try {
    const f = makeFight(setup()); ui.f = f; bookStart(f); f.noHints = true;
    let g = 0; while (!f.over && g++ < 700) step(f).forEach(bookEvent);
    const r = score(f), book = buildBook(f, r.type), R = simRun(f);
    if (book.retell && book.retell.card){ simPerkDefs(); const Cd = book.retell.card; Cd.simEv = R.ev; Cd.shape = R.shape; Object.assign(Cd, R.card); applyPerks(r, Cd, f); }
    r.perks = r.perks || [];
    simBeatsHTML(R, r, f, () => "");
    ui.preCards = ui.edBeats.map(b => Object.assign({}, b)); ui.preSyn = R.syn; ui.preBeats = R.beats;
  } catch (e){ console.warn("v97 preRun", e); ui.preCards = null; }
  ui.f = sF; ui.book = sB; SYN_TIPS_PENDING = sT; ui.edBeats = sE;
}
const _v97Start = startFight;
startFight = function(){ preRunCards(); ui.bcShown = new Set(); try { _v97Start(); } finally { ui.fightSeedNext = ui.bookSeedNext = null; } };
function bcardShow(b){
  const w = $("#world"); if (!w) return;
  let box = w.querySelector(".bcards"); if (!box){ box = document.createElement("div"); box.className = "bcards"; w.appendChild(box); }
  const el = document.createElement("div"); el.className = "bcard t-" + b.tier[0]; el.style.setProperty("--bc", b.col);
  el.innerHTML = `<small>${esc(b.st)}</small><b>${esc(b.lab)}</b><i>${esc(b.tier[1])}</i>${b.perks && b.perks.length ? `<em>${b.perks.map(p => esc(p.name)).join(" · ")}</em>` : ""}`;
  box.appendChild(el); requestAnimationFrame(() => requestAnimationFrame(() => el.classList.add("on")));
  const sp = Math.sqrt(ui.speed || 1); setTimeout(() => { el.classList.add("off"); setTimeout(() => el.remove(), 600); }, 3000 / sp);
}
const _v97StageUI = stageUI;
stageUI = function(e){ _v97StageUI(e);
  if (e.t !== "stage" || !ui.preCards || ui.finished) return;
  const sp = Math.sqrt(ui.speed || 1);
  ui.preCards.forEach((b, i) => { if (b.si !== e.si || ui.bcShown.has(i)) return; ui.bcShown.add(i);
    const k = [...ui.bcShown].filter(j => ui.preCards[j].si === e.si).length - 1;
    setTimeout(() => { if (ui.f && !ui.finished) bcardShow(b); }, (500 + k * 700) / sp); });
};
// подписи карточек выбираются от сида книги: в бою и на итоге они одинаковые
const _v97Beats = simBeatsHTML;
simBeatsHTML = function(R, r, f, pk, term){ const M = Math.random; Math.random = mulberry(((ui.book && ui.book.seed) || 1) * 3 + 777); try { return _v97Beats(R, r, f, pk, term); } finally { Math.random = M; } };
