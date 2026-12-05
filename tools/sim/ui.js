const { chromium } = require('playwright');
(async () => {
  const cfg = JSON.parse(process.argv[2]);
  const b = await chromium.launch(); const p = await b.newPage({viewport:{width:1280,height:900}});
  const errs = []; p.on('pageerror', e => errs.push('PAGEERR '+String(e))); p.on('console', m => { if ((m.type()==='error' && !/404/.test(m.text())) || m.type()==='warning') errs.push(m.type()+' '+m.text()); });
  await p.addInitScript(c => { window.DET_FORCE_MOLE = !!c.mole; window.DET_FORCE_MM = !!c.mm; if (c.seed){ let s = c.seed>>>0; Math.random = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; } }, cfg);
  await p.goto('file://' + __dirname + '/' + (cfg.page||'v119d.html')); await p.waitForTimeout(1500);
  const btns = async () => p.evaluate(() => [...document.querySelectorAll('button')].filter(e => e.offsetParent).map(e => e.textContent.trim().slice(0,30)).filter(Boolean));
  await p.click(`.gn2[data-g="${cfg.genre}"]`); await p.waitForTimeout(400);
  await p.click(`.pt2.h[data-id="${cfg.hero}"]`); await p.waitForTimeout(200);
  await p.click(`.pt2.v[data-id="${cfg.villain}"]`); await p.waitForTimeout(200);
  for (const k of ['creativity','plot','chars','dialog','style']) { const el = await p.$(`[data-sk="${k}"][data-v="${cfg.sk}"]`); if (el) await el.click(); }
  await p.waitForTimeout(300);
  await p.screenshot({path:`${__dirname}/h/${cfg.tag}-0.png`});
  console.log('B0', JSON.stringify(await btns()));
  // advance through screens by clicking primary-looking buttons
  for (let step = 0; step < 20; step++) {
    const inFight = await p.evaluate(() => !!(window.ui && ui.f && !ui.f.over && document.querySelector('#world')));
    if (inFight) break;
    const clicked = await p.evaluate((words) => { const bs = [...document.querySelectorAll('button')].filter(e => e.offsetParent); for (const w of words){ const b = bs.find(x => x.textContent.trim().toLowerCase().includes(w)); if (b){ b.click(); return b.textContent.trim(); } } return null; }, cfg.words || ['пропустить анимацию','начать','далее','в печать','к бою']);
    console.log('click', clicked); await p.waitForTimeout(1200);
    if (!clicked) { console.log('B', JSON.stringify(await btns())); break; }
  }
  await p.evaluate(sp => { ui.speed = sp; const o = logLine; window.__L = []; logLine = function(c, t){ window.__L.push((ui.f ? ui.f.si : '') + ' ' + c + ' | ' + t); return o.apply(this, arguments); }; }, cfg.speed || 4);
  console.log('pre', JSON.stringify(await p.evaluate(() => { const tw = (ui.preBeats||[]).find(b => b.kind === 'twist'); return {tw: tw && tw.tw, comp: tw && tw.comp, mm: (ui.preBeats||[]).some(b => b.mm)}; })));
  const shots = cfg.shots || {}; let last = -1, shot = new Set(), t0 = Date.now();
  while (Date.now() - t0 < (cfg.maxMs || 160000)) {
    await p.waitForTimeout(300);
    const st = await p.evaluate(() => ({si: ui.f ? ui.f.si : -1, over: ui.f && ui.f.over, mole: ui.moleTurn ? ui.moleTurn.id : null, mm: ui.mmComp ? ui.mmComp.id : null, foe: ui.f && ui.f.foe ? ui.f.foe.name + (ui.f.foe.boss?'*':'') : null, res: !!document.querySelector('.edr')}));
    const key = st.si + '|' + st.foe + '|' + st.mole + '|' + st.mm;
    if (key !== last) { console.log(JSON.stringify(st)); last = key; }
    for (const [k, v] of Object.entries(shots)) {
      const [cond, delay] = v; let ok = false;
      if (cond === 'mole') ok = !!st.mole; else if (cond === 'mm') ok = !!st.mm; else if (cond === 'boss') ok = !!(st.foe && st.foe.endsWith('*')); else if (cond === 'res') ok = st.res; else ok = st.si >= cond;
      if (!shot.has(k) && ok) { shot.add(k); await p.waitForTimeout(delay || 0); await p.screenshot({path: `${__dirname}/h/${cfg.tag}-${k}.png`}); console.log('shot', k); }
    }
    if (st.res && shot.has("res")) { if (cfg.scroll) { await p.waitForTimeout(cfg.scroll); await p.evaluate(() => { const b = document.querySelector(".edr-tab"); if (b) b.click(); }); await p.waitForTimeout(800); await p.screenshot({path: `${__dirname}/h/${cfg.tag}-full.png`, fullPage: true}); } break; }
  }
  const log = await p.evaluate(() => window.__L);
  require('fs').writeFileSync(`${__dirname}/h/${cfg.tag}-log.json`, JSON.stringify(log, null, 1));
  require('fs').writeFileSync(`${__dirname}/h/${cfg.tag}-errs.json`, JSON.stringify(errs,null,1));
  console.log(errs.slice(0,5));
  await b.close();
})();
