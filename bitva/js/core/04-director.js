/* ---------- Режиссёр ----------
   Перед каждой главой (актом) и после каждой карты автора: из текущего положения тайком прогоняем N случайных дублей
   до конца книги, оцениваем каждую историю, сортируем. Талант автора в жанре задаёт целевой перцентиль
   (слабый ≈ 15-й, средний ≈ 50-й, мастер ≈ 90-й), Креативность — ширину разброса (риск). Выбранный дубль
   воспроизводится вживую до конца главы: тот же сид даёт те же события. Детерминировано по сиду книги. */
const DIRECTOR = {n:300};
const PLAYER_HAND = false; // PV, 2026-11-27: карты автора и мана «Чернила» временно выключены; вернуть — true
function cloneFight(f){
  const hist = f.hist, keep = new Set([f.setup, f.hero.kit, f.villain.kit, MINION_KIT, f.cur]), seen = new Map();
  f.hist = null;
  const cl = o => {
    if (o === null || typeof o !== "object" || keep.has(o)) return o;
    if (seen.has(o)) return seen.get(o);
    const c = Array.isArray(o) ? [] : {}; seen.set(o, c);
    for (const k in o) c[k] = cl(o[k]);
    return c;
  };
  const g = cl(f); f.hist = hist; g.hist = []; g.sim = true; g.dir = []; return g;
}
function gauss(r){ let u = 0, v = 0; while (!u) u = r(); while (!v) v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
function direct(f, why){
  const n = f.setup.dirSims || DIRECTOR.n, s = f.setup.skills, id = f.dirN++;
  const takes = [];
  for (let k = 0; k < n; k++){
    const seed = hashI(f.seed, id, k), g = cloneFight(f);
    ENG.r = mulberryE(seed);
    let guard = 0; while (!g.over && guard++ < 700) step(g);
    takes.push({seed, sc:storyScore(g).total});
  }
  takes.sort((a, b) => a.sc - b.sc || a.seed - b.seed);
  const r = mulberryE(hashI(f.seed, id, 0xD1EC));
  const base = (talentOf(f.setup) - 0.5) / 10, sigma = 0.04 + 0.025 * s.creativity;
  const p = clamp(base + gauss(r) * sigma, 0.01, 0.99), rank = Math.round(p * (n - 1)), t = takes[rank];
  f.dir.push({act:f.act, si:f.si, why:why || "act", p, rank, n, sc:t.sc, lo:takes[0].sc, hi:takes[n - 1].sc});
  f.hints = f.noHints || !PLAYER_HAND ? [] : advise(f, t.seed, takes[Math.round(0.75 * (n - 1))].sc).map(h => ({...h, dirN:f.dirN})); // «сильный финал» = лучше 3/4 дублей
  ENG.r = mulberryE(t.seed);
}
/* ---------- Подсказки режиссёра ----------
   Выбранный дубль прогоняется ещё раз до конца главы. В переломные моменты (герой на грани, встреча со злодеем,
   начало финальной битвы) пробуем каждую карту из руки на героя и на противника: после карты режиссёр
   переснял бы остаток. Шанс = доля вариантов продолжения (одни и те же сиды с картой и без), где книга выходит
   сильнее текущего дубля. Подсказка — только если карта заметно поднимает шанс. Не больше 2 за главу. */
const ADVISOR = {m:24, perAct:2, minGain:0.12};
function chanceAbove(g, bar, seeds){ // доля вариантов продолжения, где книга выходит сильнее текущего дубля
  let up = 0;
  for (const sd of seeds){ const h = cloneFight(g); ENG.r = mulberryE(sd); let q = 0; while (!h.over && q++ < 700) step(h); if (storyScore(h).total > bar) up++; }
  return up / seeds.length;
}
function advise(f, seed, bar){
  const ids = (f.handIds || []).filter((x, i, a) => x && a.indexOf(x) === i); if (!ids.length) return [];
  const used = f.hintAct && f.hintAct[STAGES[f.si] ? STAGES[f.si].act : f.act] || 0; if (used >= ADVISOR.perAct) return [];
  const rr = mulberryE(seed), r = mulberryE(hashI(seed, 0xADF)), g = cloneFight(f), act = STAGES[f.si] ? STAGES[f.si].act : f.act, out = [];
  let lowSeen = g.hero.hp / g.hero.maxHp < 0.4, guard = 0, metSeen = false, bossSeen = false;
  while (!g.over && guard++ < 400 && out.length < 3){
    ENG.r = rr; step(g);
    if (g.over || (STAGES[g.si] && STAGES[g.si].act !== act)) break;
    let why = null;
    const hp = g.hero.hp / g.hero.maxHp;
    if (g.foe && !lowSeen && hp < 0.4 && hp > 0){ why = "brink"; lowSeen = true; }
    else if (g.foe && g.foe.boss && STAGES[g.si].boss && g.bossBeat === 2 && !bossSeen){ why = "boss"; bossSeen = true; }
    else if (g.foe && g.foe.boss && !STAGES[g.si].boss && g.foeBeat === 1 && !metSeen){ why = "meet"; metSeen = true; }
    if (!why) continue;
    const seeds = Array.from({length:ADVISOR.m}, () => Math.floor(r() * 4294967296)), pt = cloneFight(g), base = chanceAbove(pt, bar, seeds);
    let best = null;
    for (const id of ids){
      const c = CARDS[id]; if (!cardUsable(pt, id)) continue;
      for (const side of c.noTarget ? [null] : ["hero", "villain"]){
        const h = cloneFight(pt); if (!c.noTarget && !targetOf(h, side)) continue;
        if (!playCard(h, id, side) || h.over && false) continue;
        const ch = chanceAbove(h, bar, seeds);
        if (!best || ch > best.ch) best = {id, side, ch};
      }
    }
    if (best && best.ch - base >= ADVISOR.minGain) out.push({beat:g.beat, si:g.si, why, id:best.id, side:best.side, ch:best.ch, base, foe:g.foe && g.foe.boss ? "boss" : "minion"});
  }
  ENG.r = mulberryE(seed);
  return out.sort((a, b) => (b.ch - b.base) - (a.ch - a.base)).slice(0, ADVISOR.perAct - used).sort((a, b) => a.beat - b.beat);
}


function simulate(setup, n){
  const count = {}; let lit = 0, read = 0, wins = 0, bossIn = 0, bossN = 0;
  for (let i = 0; i < n; i++){
    const f = makeFight({dirSims:40, ...setup});
    let guard = 0;
    while (!f.over && guard++ < 500){ step(f); if (f.foe && f.foe.boss && STAGES[f.si].boss && f.bossBeat === 1){ bossIn += f.hero.hp / f.hero.maxHp; bossN++; } }
    const r = score(f); count[r.type] = (count[r.type] || 0) + 1; lit += r.lit; read += r.read;
    if (f.end === "win" || f.end === "both") wins++;
  }
  return {count, lit:lit/n, read:read/n, wins:wins/n, bossIn:bossN ? bossIn/bossN : 0};
}
/*ENGINE-END*/

