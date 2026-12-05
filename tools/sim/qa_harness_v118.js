window.__run = (o) => {
  let s = (o.seed >>> 0) || 1; const R0 = Math.random;
  Math.random = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  window.DET_FORCE_MOLE = !!o.mole; window.DET_FORCE_MM = !!o.mm;
  try {
    ui.genre = o.genre; ui.protag = o.hero; ui.antag = o.villain; ui.skills = Object.assign({}, ui.skills, o.skills || {}); ui.biblio = [];
    SIM_ON(ui.genre); ui.pre = null; rollPre(true);
    const f = makeFight(setup()); ui.f = f; bookStart(f); f.noHints = true;
    let g = 0; while (!f.over && g++ < 700) step(f).forEach(bookEvent);
    const r = score(f), book = buildBook(f, r.type), R = simRun(f);
    const tb = R.beats.find(b => b.kind === "twist" && b.tw === "mole"); return {tbId: tb && tb.comp ? compIdByName("detective", tb.comp) : null, o, end: f.end, type: r.type, comps: (f.comps||[]).map(c => c.id), syn: R.syn, log: R.log, ev: R.ev, shape: R.shape, meta: Object.assign({}, R.meta, {pipe: undefined}), beats: R.beats};
  } catch (e) { return {o, err: String(e && e.stack || e)}; }
  finally { Math.random = R0; }
};
window.__batch = (c) => { const out = []; for (const o of c.runs) out.push(window.__run(o)); return out; };
