/* v131: новый движок «Герой — Злодей — Автор» (Фэнтези) встаёт на место simFantasy.
   Видимый бой задаёт исход финала, режиссёр (simDirect, 300 прогонов) выбирает вариант по связности.
   Переключатель «движок: новый / старый» на экране настройки героя, формат книги там же. */
(function(){
  if (typeof simFantasy !== "function" || !window.E2) return;
  const LS = (k, d) => { try { return localStorage.getItem(k) || d; } catch(e){ return d; } };
  const LSset = (k, v) => { try { localStorage.setItem(k, v); } catch(e){} };
  // план PV 2026-12-01: одна длина книги (15 тактов), переключатели формата и движка убраны
  ui.engine = "e2"; void LS; void LSset;
  ui.format = "book";
  const FMT = {story:"Рассказ", novella:"Повесть", novel:"Роман", book:"Книга"};
  // данные персонажей берём живыми из библий прототипа
  function cast(){
    const H = {}, V = {}, C = {}, D = {};
    for (const k in SIMF_HEROES){ const h = SIMF_HEROES[k]; H[k] = {full:h.full, f:h.f, close:h.close, elder:h.elder, past:h.past, end:h.end, start:h.start}; }
    for (const k in SIMF_VILLAINS){ const v = SIMF_VILLAINS[k]; V[k] = {full:v.full, f:v.f, M:v.M, M1:v.M1, L:v.L,
      weak:Object.fromEntries(Object.entries(v.weak).map(([w, x]) => [w, {secret:x.secret, has:x.has}])),
      goals:Object.fromEntries(Object.entries(v.goals).map(([g, x]) => [g, {aim:x.aim, done:x.done, why:x.why, quote:x.quote}]))}; }
    const pre = "comp-" + ui.genre + "-"; for (const k in BOOK_NOUNS.ru) if (k.startsWith(pre)) C[k.slice(pre.length)] = BOOK_NOUNS.ru[k];
    for (const k in SIMF_DESIRE){ const d = SIMF_DESIRE[k]; D[k] = {name:d.name, intro:d.intro, res:d.res, meet:d.meet, epi:d.epi}; }
    return {H, V, C, D};
  }
  let CASTv = null; const CASTg = {}; const E2G = ["fantasy", "detective"]; // жанры на движке e2
  const _old = simFantasy;
  simFantasy = function(inp){
    if (ui.engine !== "e2" || !E2G.includes(ui.genre) || !SIMF_HEROES[inp.hero] || !SIMF_VILLAINS[inp.villain]) return _old(inp);
    CASTv = CASTg[ui.genre] || (CASTg[ui.genre] = cast()); E2.syn.setCast(CASTv);
    let s = (inp.seed >>> 0) || 1; const rnd = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    const pick = a => a[Math.floor(rnd() * a.length)];
    const wpick = (items, wf) => { const ws = items.map(wf), sum = ws.reduce((a, b) => a + b, 0); if (!sum) return pick(items); let r = rnd() * sum; for (let i = 0; i < items.length; i++){ r -= ws[i]; if (r <= 0) return items[i]; } return items[items.length - 1]; };
    const HD = SIMF_HEROES[inp.hero], VD = SIMF_VILLAINS[inp.villain], sk = inp.skills || {};
    const skill = {plot:sk.plot || 5, cre:sk.creativity || 5, chars:sk.chars || 5}, sty = sk.style || 5, dl = sk.dialog || 5;
    const ha = inp.ha && SIMF_ARCH[inp.ha] ? inp.ha : HD.arch[0], va = inp.va && SIMF_ARCH[inp.va] ? inp.va : VD.arch[0];
    // цель злодея по его характеру, крючок, желание героя по характеру
    const gk = wpick(Object.keys(VD.goals), k => VD.goals[k].arch ? VD.goals[k].arch[va] || 0 : 0.3), VG = VD.goals[gk];
    const hook = ui.genre !== "detective" && VG.conds.some(c => c.take) && rnd() < 0.5 ? "take" : "raid"; // Детектив: всегда убийство и расследование
    const goal = wpick(Object.keys(SIMF_DESIRE).filter(k => SIMF_DESIRE[k].hook === hook), g => (SIMF_GOALW[ha] || {})[g] ?? 1);
    const comp = (inp.comps || []).find(c => CASTv.C[c.id]);
    const dies = (inp.stages || []).some(x => (x.dies || []).length);
    const end = inp.end === "cut" ? null : inp.end;
    const fateOf = (motive, R) => { const W = SIMF_FATE.w[ha] || {kill:1, spare:1, jail:1, yield:1}, vy = SIMF_FATE.vYield[va] || 1;
      const ks = ["kill", "jail"].concat(motive ? ["spare", "yield"] : []); const k = wpick(ks, k => (W[k] || 1) * (k === "yield" ? vy : 1));
      return {k, t:pick(SIMF_FATE.t[k])}; };
    const r = E2.run({seed:s, villain:inp.villain, hero:inp.hero, vgoal:gk, desire:goal, format:ui.format || "novella", skill,
      heroW:SIMF_ARCH[ha].w, villW:SIMF_ARCH[va].w, heroA:0, ph:0, pv:0, forceEnd:end, compId:inp.freeComp ? undefined : comp ? comp.id : null, compDies:dies, fateOf, choices:inp.choices || [], genre:ui.genre});
    r.ha = ha; r.startT = HD.start[inp.startI != null ? inp.startI % HD.start.length : 0];
    const items = E2.syn.synopsisItems(r);
    // Стиль: голос поверх готовых фраз (тот же, что у старого движка)
    const out2 = items.map(x => x.text), seq = items.map(x => ({kind:x.kind, ok:x.ok}));
    const NAMES = [HD.f.n, VD.f.n, VD.full, HD.full, HD.close.f.n, HD.elder.f.n].map(x => x.split(" ")[0]);
    const lc = t => NAMES.some(n => t.startsWith(n)) ? t : t.charAt(0).toLowerCase() + t.slice(1);
    const F = E2.syn.filler(r);
    const fkOf = e => e.kind === "finale" ? (r.end.startsWith("победа") ? "win" : r.end === "ничья" ? "open" : "lose") : e.kind === "hstep" ? (e.ok === false ? "fail" : "hstep") : e.kind;
    let voice = "ровный";
    if (sty <= 4) voice = simfBadVoice(out2, seq, sty <= 2 ? "awful" : "bad", rnd, pick, F, {lc, fkOf, names:NAMES});
    else if (sty >= 7){ voice = sty >= 9 ? "горькая ирония, забегания вперёд" : "ирония вполсилы"; const ST = SIMF_STYLE, used = new Set(); let nA = 0, nP = 0;
      const maxA = sty >= 10 ? 3 : sty >= 9 ? 2 : 1, maxP = sty >= 9 ? 1 : 2;
      // v135: у каждой реплики голоса есть посылка; реплика ставится, только если посылка верна для этого события
      const L0 = r.log, take0 = (L0[0].give || []).includes("близкий_похищен"), win0 = /победа/.test(r.end);
      const laterBad = i => items.some((y, j) => j > i && (y.kind === "strike" || (y.kind === "hstep" && y.ok === false) || (y.kind === "finale" && !win0)));
      const laterOk = i => items.some((y, j) => j > i && y.kind === "hstep" && y.ok !== false);
      const condFails = x => x.e && x.e.cond ? L0.filter(e => e.who === "герой" && e.ok === false && e.cond === x.e.cond).length : 0;
      const firstTry = x => x.e && x.e.ok !== false && !L0.some(e => e.i < x.e.i && e.who === "герой" && e.ok === false && x.e.cond && e.cond === x.e.cond);
      const isId = id => x => !!(x.e && x.e.id === id);
      const RULES = [[/^Вот и всё|^Конечно\./, () => false], [/первого раза/, firstTry], [/лучший день|^Пока везёт/, (x, i) => laterBad(i)],
        [/хитрый план/, () => false], [/^Злодеи редко бывают умными|умеют учиться/, isId("counter")], [/^Зря\.|^Это было ошибкой/, (x, i) => win0 && laterOk(i)],
        [/соседи/, () => take0], [/Вторая, впрочем, тоже/, x => condFails(x) >= 2], [/Люди меняются редко/, isId("rest")]];
      const fits = (v, i) => { const x = items[i]; for (const [re, ok] of RULES) if (re.test(v)) return !!ok(x, i); return true; };
      const EXTRA = {counter:ST.aside.react || [], coincidence:["Совпадения в книгах случаются чаще, чем в жизни. Читатели это замечают, но прощают."]};
      const fixG = v => v.replace("Но этот, к сожалению, был.", F("Но {v:этот|эта}, к сожалению, {v:был|была}."));
      seq.forEach((e, i) => { const fk = fkOf(e), ex = items[i].e && EXTRA[items[i].e.id] || [], A = (ST.aside[fk] || []).concat(ex).filter(x => !used.has(x) && fits(x, i)).map(fixG), P = (ST.punch[fk] || []).filter(x => !used.has(x) && fits(x, i));
        if (nA < maxA && A.length && rnd() < 0.4){ const v = pick(A); used.add(v); out2[i] += " " + F(v); nA++; }
        else if (nP < maxP && P.length && rnd() < 0.4){ const v = pick(P); used.add(v); out2[i] += " " + F(v); nP++; } });
      if (sty >= 8){ const j = out2.findIndex((t, i) => i >= 3 && t.startsWith(HD.f.n + " ")); if (j >= 0) out2[j] = (HD.f.gen === "f" ? "Наша героиня " : "Наш герой ") + out2[j].slice(HD.f.n.length + 1); } }
    // биты для ленты этапов и карточек: акт I → этапы 0–4, II → 5–8, III → 9–11
    const SI = [[0, 4], [5, 8], [9, 11]], cnt = [0, 1, 2].map(a => items.filter(x => x.act === a).length), seen = [0, 0, 0];
    const beats = items.map((x, i) => { const [a, z] = SI[x.act], n = cnt[x.act], k = seen[x.act]++;
      const usesC = x.kind === "argue" || x.kind === "join" || (x.e && x.e.tmpl && /\{C/.test(x.e.tmpl));
      return {si:Math.round(a + (z - a) * (n > 1 ? k / (n - 1) : 0)), kind:x.kind, ok:x.ok, rare:x.rare, cond:x.e && x.e.cond ? (SIMF_COND_NAME[x.e.cond] ? x.e.cond : "MEANS") : undefined, comp:usesC && comp ? comp.f.n : null, res:x.kind === "strike" ? null : undefined, text:out2[i].replace(/\s+/g, " ")}; });
    const syn = beats.map(b => b.text).join(" ");
    // события для перков (те же ключи, что у старого движка)
    const L = r.log, chain = new Set(r.chain), pe = [];
    const shownTw = items.filter(x => x.kind === "twist").map(x => x.e);
    if (shownTw.some(e => (e.src || []).some(i => L[i] && (L[i].id === "notice" || L.some(n => n.id === "notice" && (n.src || []).includes(i)))))) pe.push("gun");
    const fin = L.find(e => e.id === "finale");
    const hasMeans = L.some(e => (e.give || []).includes("есть_средство"));
    if (fin && fin.ok && hasMeans) pe.push("payoff");
    if (fin && !fin.ok && hasMeans) pe.push("nouse");
    if (goal === "avenge") pe.push("revenge");
    if (items.some(x => x.kind === "hstep" && x.e && x.e.tmpl && /\{C/.test(x.e.tmpl))) pe.push("compmem");
    const rareN = items.filter(x => x.rare).length; if (rareN || (skill.cre >= 7 && items.some(x => x.e && (x.e.tags || []).includes("sacrifice")))) pe.push("fresh"); else if (skill.cre <= 3) pe.push("trodden");
    if (r.coins && skill.plot <= 4) pe.push("deus");
    const dangles = L.filter(e => e.id === "notice" && !L.some(x => x.id === "reveal" && (x.src || []).some(i => i === e.i || (e.src || []).includes(i)))).length;
    if (dangles && skill.plot <= 5) pe.push("dangle");
    if (items.some(x => x.kind === "argue")) pe.push("argue");
    if (items.some(x => x.kind === "strike" && x.e && (x.e.drop || []).includes("знает_слабость"))) pe.push("sore");
    if (dl >= 7 && L.some(e => (e.give || []).includes("знает_цель_злодея"))) pe.push("vmono");
    // оценка для режиссёра: связность, раскрытые следы, средство в деле; минус совпадения, повисшие следы, заглохшая рукопись
    const stall = r.end === "не дописано";
    const score = 10 * r.density + 2 * (pe.includes("gun") ? 1 : 0) + 1.5 * (pe.includes("payoff") ? 1 : 0) + 0.5 * items.filter(x => x.kind === "strike").length
      - 2.5 * r.coins - 0.8 * dangles - 6 * (stall ? 1 : 0);
    const T = E2.FORMAT[ui.format || "novella"];
    const pipe = [`Персонажи ${skill.chars}: ${SIMF_ARCH[ha].name} и ${SIMF_ARCH[va].name}; Автор держит героя в характере с силой ${(0.3 + skill.chars * 0.25).toFixed(2)}`,
      `Креативность ${skill.cre}: фирменных ходов героя в истории ${rareN}`,
      `Сюжет ${skill.plot}: ${ui.format === "book" ? `тактов ${L[L.length - 1].t + 1} (по 5 на акт)` : `${FMT[ui.format || "novella"]}, тактов ${L[L.length - 1].t} из ${T.min}–${r.maxT}`}, осложнений Автора ${L.filter(e => ["hurdle", "counter", "skirmish"].includes(e.id)).length}, совпадений ${r.coins}, связность ${Math.round(r.density * 100)}%${stall ? ", рукопись заглохла" : ""}`,
      `Диалоги ${dl}: ${pe.includes("vmono") ? "злодей раскрывает свой мотив" : "монолога нет"}`,
      `Стиль ${sty}: голос ${voice}`];
    const out = stall ? "cut" : r.end.startsWith("победа") ? "win" : r.end === "ничья" || r.end === "без доказательств" ? "open" : r.end === "гибнут оба" ? "both" : "lose";
    const shape = stall ? "оборванная книга" : r.end === "не тот" ? "посадили не того" : r.end === "без доказательств" ? "без доказательств" : out === "open" ? "ничья" : out === "win" ? (dies ? "победа ценой" : /издыхании/.test(fin ? fin.text : "") ? "победа на грани" : "чистая победа") : r.end === "злодей победил досрочно" ? "злодей успел первым" : "падение";
    const W = VD.weak[r.weak] || {}, knowW = L.some(e => (e.give || []).includes("знает_слабость"));
    const lines = L.map(e => `[т${e.t}] ${({"герой":"ГЕРОЙ", "злодей":"ЗЛОДЕЙ", "автор":"АВТОР", "бой":"БОЙ", "мир":"МИР"})[e.who] || e.who} · ${e.ok === false ? "✗ " : ""}${e.text}${chain.has(e.i) ? " ●" : ""}${e.src && e.src.length ? "  ← " + e.src.map(i => "т" + L[i].t).join(",") : ""}`);
    return {_inp:inp, _run:r, _items:items, syn, log:lines, ev:pe, shape, beats, card:{want:SIMF_GOAL_NAME[goal], goal:VG.aim, why:VG.why, weak:knowW ? W.secret : "", thread:knowW ? W.has : ""},
      meta:{engine:"e2", fate:fin && fin.fateK || null, voice, ha, va, vCun:(SIMF_ARCH[va].w.cunning || 1) > (SIMF_ARCH[va].w.force || 1), gk, goal, hook, flaw:inp.flaw, wk:r.weak, arc:null,
        hDone:L.filter(e => e.who === "герой" && e.ok).length, vDone:L.filter(e => e.who === "злодей" && e.id !== "notice").length, score, pipe, deus:pe.includes("deus"), aim:VG.aim, why:VG.why,
        stall, density:r.density, ticks:L[L.length - 1].t, format:ui.format || "novella"}};
  };
  // синопсис на итоге: новый движок уже отобрал события по причинам, поэтому v128 больше ничего не вырезает
  if (typeof synHL === "function"){ const _syn = synHL; synHL = function(R, f){
    if (!R || !R.meta || R.meta.engine !== "e2" || !(R.beats || []).length) return _syn.apply(this, arguments);
    const PP = synPeople(f, R); ui.synPeople = PP;
    const stems = PP.flatMap(p => p.alias || [p.stem]).filter(Boolean).sort((a, b) => b.length - a.length).map(s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    const re = stems.length ? new RegExp(`(?<![А-Яа-яЁё])((?:Сэр |сэр )?(?:${stems.join("|")})[а-яё]{0,3})(?![А-Яа-яЁё])`, "g") : null;
    const nameUp = t => re ? t.replace(re, m => { const mm = m.replace(/^[Сс]эр /, ""), p = PP.find(x => (x.alias || []).some(a => mm === a)) || PP.find(x => mm.startsWith(x.stem)); return p ? `<b class="nm ${p.k}" data-nm="${PP.indexOf(p)}" tabindex="0">${m}</b>` : m; }) : t;
    const ACTS = [[0, 4], [5, 8], [9, 99]], NAMES = ["Акт I", "Акт II", "Акт III"];
    return ACTS.map(([a, z], ai) => { const bs = R.beats.filter(b => b.text && b.si >= a && b.si <= z); if (!bs.length) return "";
      return `<span class="syn-act"><b class="syn-an">${NAMES[ai]}.</b> ${bs.map(b => `<span class="skt sk-${BEAT_SK[b.kind] || "plot"}">${nameUp(esc(b.text.replace(/\.\./g, ".")))}</span>`).join(" ")}</span>`; }).join("");
  }; }
  // рукопись заглохла — минус к оценке
  if (typeof score === "function"){ const _sc = score; score = function(f){ const o = _sc.apply(this, arguments);
    try { const R = ui.simR; if (o && R && R.meta && R.meta.stall){ o.lit -= 10; o.read -= 8; (o.notes = o.notes || []).push("Рукопись не дописана: история заглохла на полпути."); } } catch(e){}
    return o; }; }
  // (v131–v170) переключатели формата и движка жили на экране настройки героя; экран вырезан, одна длина книги
  function addCtl(){
    if (!E2G.includes(ui.genre)) return;
    const host = document.querySelector("section.cc-h .cc-foot") || document.querySelector("section.cc .cc-foot"); if (!host || host.querySelector(".e2-ctl")) return;
    const T = E2.FORMAT, tip = k => `${FMT[k]}\nТактов истории от ${T[k].min} до ${T[k].max}: сколько из них автор вытянет, решают Сюжет, Креативность и Персонажи. Осложнений Автора ${T[k].comp[0]}–${T[k].comp[1]}.`;
    const d = document.createElement("div"); d.className = "e2-ctl";
    d.innerHTML = `<div class="e2-seg" role="group" aria-label="Формат книги"><span class="e2-l" data-etip="Формат книги\nРассказ короткий и прямой, роман длинный, с помехами и ответными ударами злодея. На низком навыке любой формат выходит коротким.">Формат</span>${Object.keys(FMT).map(k => `<button type="button" data-f="${k}" aria-pressed="${ui.format === k}" data-etip="${esc(tip(k))}">${FMT[k]}</button>`).join("")}</div>
      <div class="e2-seg" role="group" aria-label="Движок сюжета"><span class="e2-l" data-etip="Движок сюжета\nНовый: история растёт из фактов, Автор подкидывает помехи. Старый: этапы по номерам, для сравнения.">Движок</span><button type="button" data-e="e2" aria-pressed="${ui.engine === "e2"}">новый</button><button type="button" data-e="old" aria-pressed="${ui.engine !== "e2"}">старый</button></div>`;
    d.addEventListener("click", ev => { const b = ev.target.closest("button"); if (!b) return;
      if (b.dataset.f){ ui.format = b.dataset.f; LSset("chernila-format", ui.format); d.querySelectorAll("[data-f]").forEach(x => x.setAttribute("aria-pressed", x === b)); }
      if (b.dataset.e){ ui.engine = b.dataset.e; LSset("chernila-engine", ui.engine); d.querySelectorAll("[data-e]").forEach(x => x.setAttribute("aria-pressed", x === b)); } });
    host.prepend(d);
  }

  // v135: оценки по самой истории нового движка (раньше считались по статистике старого боя: развороты, смерть наставника и т. п.)
  if (typeof storyParts === "function"){ const _sp = storyParts; storyParts = function(f){
    const R = f && f.e2 && f.e2.R; if (!R || !R._run || !E2G.includes(f.setup.genre)) return _sp.apply(this, arguments);
    const r = R._run, it = R._items || [], s = f.setup.skills, B = r.battles || [], fin = B.filter(b => b.kind === "boss").pop(), ev = R.ev || [];
    const stall = !!(R.meta && R.meta.stall), n = k => it.filter(x => x.kind === k).length, cl = (x, a, b) => Math.max(a, Math.min(b, x));
    const dn = cl((r.density - 0.5) / 0.35, 0, 1), tw = Math.min(2, n("twist")), st = Math.min(3, n("strike")), rare = Math.min(3, it.filter(x => x.rare).length);
    const minHero = Math.min(...(r.tickHp || [1]).filter(x => x != null)), crits = B.reduce((a, b) => a + (b.crits || 0), 0);
    const L = r.log, compDied = L.some(e => e.compDied || (e.give || []).includes("попутчик_погиб")), bond = L.some(e => e.id === "rest");
    const elder = (L[0].give || []).includes("старший_погиб"), sacr = it.some(x => x.e && (x.e.tags || []).includes("sacrifice"));
    const type = classify(f), win = /победа/.test(r.end);
    const P = {
      intr: 5 + 6.5 * s.plot + 25 * dn + 5 * tw + 3 * st - 8 * Math.max(0, (r.coins || 0) - 1) - (stall ? 30 : 0),
      tens: 14 + 6 * s.plot + 2 * Math.min(4, B.length - 1) + 4 * Math.min(3, fin && fin.swings || 0) + (minHero < 0.3 ? 10 : minHero < 0.5 ? 5 : 0) + (fin && fin.close ? 8 : 0) + 3 * Math.min(4, st + (win ? 0 : 1)) - (stall ? 20 : 0),
      arcs: 5 + 6 * s.chars + (bond ? 8 : 0) + (compDied ? 10 : 0) + (elder ? 6 : 0) + (sacr ? 8 : 0) + (ev.includes("compmem") ? 6 : 0) + (stall ? -20 : 8),
      live: 16 + 5 * s.dialog + 4 * Math.min(5, B.length) + 1.5 * Math.min(8, crits) + 3 * rare,
      prose: 2 + 9.6 * s.style + ((f.live || 75) - 75) * 0.12,
      orig: 5 + 7.5 * s.creativity + 5 * rare + (ev.includes("fresh") ? 8 : 0) - (ev.includes("trodden") ? 8 : 0) - 8 * (f.setup.repeat || 0),
    };
    // Детектив: честная загадка (улики показаны до имени), крот со следами заранее, ложный след, «не тот»
    if (r.inv){ const sh = id => it.some(x => x.e && x.e.id === id), I = r.inv, clueShown = it.some(x => x.e && x.e.cat && x.e.id !== "click");
      if (sh("click")) P.intr += clueShown ? 8 : 3;
      if (I.mole && sh("molerev")) { P.intr += it.some(x => x.e && x.e.id === "moletrace") ? 6 : 2; P.arcs += 6; }
      if (I.mm) P.orig += 6;
      if (sh("plant")) P.intr += sh("doubt") ? 5 : 3;
      if (I.accused) { P.intr += 4; P.arcs += 5; }
      if (sh("bribe") || sh("threat")) P.tens += 4;
      if (sh("grill")) P.live += 4;
      if (r.end === "без доказательств") P.tens += 3; }
    for (const k in P) P[k] = Math.round(soft(P[k]));
    return {type, P}; }; }
})();
