/* ===== v119d: ДРАМА — симуляция. Ядро то же (архетип выбирает поступки, удар в слабость, поворот только из увиденного «зеркала»,
   режиссёр по связности, голос Стиля), форма своя: нет злодея, обстоятельства давят по нарастающей, каждый этап — выбор между
   желанием и близкими, внутренний поворот, финал = столкновение внутреннего состояния с Самим собой / Временем / Прошлым. ===== */
function drRoll(rnd, hero){ // ролл досье: профессия, желание (по архетипу позже), близкие с ролями и профессиями
  const HD = DR.HEROES[hero], g = HD.f.gen, pick = a => a[Math.floor(rnd() * a.length)];
  const wp = (o) => { const ks = Object.keys(o).filter(k => o[k] > 0), t = ks.reduce((a, k) => a + o[k], 0); let r = rnd() * t; for (const k of ks){ r -= o[k]; if (r <= 0) return k; } return ks[ks.length - 1]; };
  const profs = Object.keys(DR.PROF).filter(k => !DR.PROF[k].only || DR.PROF[k].only === g), prof = pick(profs), P = DR.PROF[prof];
  let pool = Object.keys(DR.CLOSE).filter(k => !DR.CLOSE[k].for || DR.CLOSE[k].for === g), close = [];
  while (close.length < 3 && pool.length){ const id = pick(pool); pool = pool.filter(k => k !== id && !(DR.CLOSE[id].rel === "spouse" && DR.CLOSE[k].rel === "ex") && !(DR.CLOSE[id].rel === "ex" && DR.CLOSE[k].rel === "spouse"));
    const C = DR.CLOSE[id], age = HD.age + C.age + Math.round((rnd() - 0.5) * 6);
    const cp = age < 18 ? "pupil" : age < 22 ? (rnd() < 0.6 ? "student" : pick(Object.keys(DR.PROF).filter(k => k !== prof && DR.PROF[k].w < 2 && (!DR.PROF[k].only || DR.PROF[k].only === C.f.gen))))
      : age >= 64 && rnd() < 0.8 ? "retired" : pick(Object.keys(DR.PROF).filter(k => k !== prof && (!DR.PROF[k].only || DR.PROF[k].only === C.f.gen)));
    const role = wp({hurt:0.4, rock:0.35, prodigal:0.25 * (close.some(c => c.role === "prodigal") ? 0.3 : 1)});
    close.push({id, role, prof:cp, age}); }
  if (!close.some(c => c.role === "rock") && rnd() < 0.5) close[Math.floor(rnd() * close.length)].role = "rock";
  // обстоятельства: 3 разных, веса от достатка (деньги) и стресса (болезнь, бутылка)
  const cw = k => { const C = DR.CIRC[k]; return C.w[P.w] * C.s[P.s]; }, circ = [];
  let ks = Object.keys(DR.CIRC); while (circ.length < 3){ const o = {}; ks.forEach(k => o[k] = cw(k)); const k = wp(o); circ.push(k); ks = ks.filter(x => x !== k); }
  return {prof, close, circ};
}
const drProfName = (k, gen) => { const P = DR.PROF[k] || DR.PROF_X[k]; return P ? P.n[gen === "f" ? 1 : 0] : ""; };
const drWantPick = (rnd, ha, prof) => { const o = Object.assign({}, DR.WANTW[ha] || DR.WANTW.regular); if (DR.PROF[prof] && DR.PROF[prof].w === 2){ o.debt = (o.debt || 0) * 0.3; o.home = (o.home || 0) * 0.5; } if (DR.PROF[prof] && DR.PROF[prof].w === 0) o.debt = (o.debt || 0) * 1.4;
  const ks = Object.keys(o).filter(k => o[k] > 0), t = ks.reduce((a, k) => a + o[k], 0); let r = rnd() * t; for (const k of ks){ r -= o[k]; if (r <= 0) return k; } return ks[0]; };

function simDrama(inp){
  let s = (inp.seed >>> 0) || 1; const rnd = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const pick = a => a[Math.floor(rnd() * a.length)], lc = t => t.charAt(0).toLowerCase() + t.slice(1);
  const lcS = t => /^[{«"—A-Z]/.test(t) ? t : t.charAt(0).toLowerCase() + t.slice(1), jn = (a, b) => a ? a + " " + (/[.!?»]$/.test(a) ? b : lcS(b)) : b;
  const wpick = (items, wf) => { const ws = items.map(wf), sum = ws.reduce((a, b) => a + b, 0); let r = rnd() * sum; for (let i = 0; i < items.length; i++){ r -= ws[i]; if (r <= 0) return items[i]; } return items[items.length - 1]; };
  const HD = DR.HEROES[inp.hero], BK = inp.villain in DR.BOSS ? inp.villain : "time", BD = DR.BOSS[BK], sk = inp.skills || {};
  const chars = sk.chars || 5, plot = sk.plot || 5, cr = sk.creativity || 5, dl = sk.dialog || 5, sty = sk.style || 5;
  const roll = inp.dr || drRoll(rnd, inp.hero), P = DR.PROF[roll.prof], fem = HD.f.gen === "f";
  const ha = inp.ha && HD.arch.includes(inp.ha) ? inp.ha : wpick(HD.arch, a => 3 - HD.arch.indexOf(a) * 0.4);
  const HW = SIMF_ARCH[ha].w, kK = 0.3 + chars * 0.25, rareP = Math.max(0.05, Math.min(1, (cr - 2) / 6));
  const flaw = inp.flaw && DR.FLAW[inp.flaw] ? inp.flaw : pick(Object.keys(DR.FLAW)), FL = DR.FLAW[flaw];
  const wk = inp.want && DR.WANT[inp.want] ? inp.want : drWantPick(rnd, ha, roll.prof), WD = DR.WANT[wk];
  const log = [], L = (si, who, t) => log.push({si, who, t}), SN = DR.STAGES.map(x => x[0]);
  const cut = inp.end === "cut" ? inp.cutAt : 99, alive = si => si <= cut, end = inp.end || "open";
  L(0, "W", `Профессия: ${drProfName(roll.prof, HD.f.gen)} (достаток ${DR.WL[P.w]}, стресс ${DR.SL[P.s]}). Архетип: ${SIMF_ARCH[ha].name}. Желание: ${WD.txt}. Слабость: ${flaw}, потребность: ${FL.need}. Последовательность характера: ${chars}/10.`);
  L(0, "W", `Обстоятельства: ${roll.circ.map(k => DR.CIRC[k].t).join(", ")}. Финальный противник: ${BD.full}.`);

  // близкие: из боя (кто ушёл и когда) + роли с досье
  const bc = inp.comps || [], CL = roll.close.map((c, i) => { const D = DR.CLOSE[c.id], b = bc.find(x => x.id === c.id) || {};
    const pw = (DR.PROF[c.prof] || DR.PROF_X[c.prof] || {s:1}).s;
    return {id:c.id, role:c.role, prof:c.prof, f:D.f, s:D.s, gen:D.f.gen, w:DR.ROLE[c.role].w * (pw === 2 ? 0.8 : pw === 0 ? 1.15 : 1), leftSi:null, backSi:null, forceSi:null, hurtBy:0, careBy:0}; });
  (inp.stages || []).forEach(st => (st.dies || []).forEach(id => { const c = CL.find(x => x.id === id); if (c && c.forceSi == null && st.si < 10) c.forceSi = Math.max(1, st.si); }));
  L(0, "W", "Близкие: " + CL.map(c => `${c.f.n} (${DR.ROLE[c.role].n}, ${drProfName(c.prof, c.gen)})`).join("; ") + (CL.some(c => c.forceSi != null) ? ". В бою уходят: " + CL.filter(c => c.forceSi != null).map(c => c.s.n + " на этапе " + SN[c.forceSi]).join(", ") : ""));
  const here = (si) => CL.filter(c => !(c.leftSi != null && c.leftSi <= si && !(c.backSi != null && c.backSi <= si)));

  // завязка: с чего начинается история
  const hks = Object.keys(DR.HOOK).filter(k => { const K = DR.HOOK[k]; return (!K.prof || K.prof.includes(roll.prof)) && (!K.who || K.who(CL, () => 0.5)); });
  const hk = inp.hook && DR.HOOK[inp.hook] ? inp.hook : pick(hks), H0 = DR.HOOK[hk], hC = H0.who ? H0.who(CL, rnd) || null : null, sea = H0.season;
  const hsub = t => t.replace(/\{HC(\.\w)?\}/g, (m, c) => hC ? "{CN:" + hC.id + (c || "") + "}" : "кто-то").replace(/\{AGE\}/g, DR.AGEW[HD.age] || String(HD.age));
  L(0, "W", `Завязка: ${hk} (сезон ${DR.SEAI[sea].toLowerCase()})${hC ? ", про " + hC.s.n : ""}.`);
  const st = {curC:null, curI:null, curM:null, seen:new Set()}, seq = [];
  const E = (si, kind, text, o) => { if (!alive(si)) return null; const e = Object.assign({si, kind, text}, o || {}); seq.push(e); return e; };
  const fit = (tags) => tags.reduce((a, t) => a + (HW[t] || 1), 0) / tags.length;
  let want = 0, offc = 0, rareUsed = false, arc = "same", mirrorSeen = false, mirrorShown = false, argued = false, stuck = false, strikeFell = false;

  // ---------- 0 Быт ----------
  E(0, "start", pick(P.bio));
  const rock = CL.find(c => c.role === "rock"), hurt0 = CL.find(c => c.role === "hurt");
  const cl0 = CL.filter(c => c !== hC), c1 = rnd() < 0.5 ? (cl0.find(c => c.role === "rock") || cl0[0]) : (cl0.find(c => c.role === "hurt") || cl0[0]);
  const c2 = !hC && rnd() < 0.5 ? cl0.find(c => c !== c1) : null;
  [c1, c2].filter(Boolean).forEach(c => { let t = DR.CLOSE[c.id][c.role];
    if (rnd() < 0.6 && /^\{C\} /.test(t)){ const pn = c.prof === "retired" ? "давно на пенсии" : drProfName(c.prof, c.gen); t = t.replace(/^\{C\} /, "{C}, " + pn + ", "); }
    E(0, "close", t, {C:c}); });
  E(0, "want", pick(["{H} хочет одного: " + WD.txt + ".", "Больше всего на свете {H} хочет " + WD.txt + "."]), {cond:wk});
  E(0, "start", hsub(H0.t), {C:hC, hook:hk});
  // ---------- 1 Трещина ----------
  const cA = roll.circ[0], cB = roll.circ[1], cC = roll.circ[2];
  const arr = k => { const a = pick(DR.CIRC[k].arrive); return a === "@fired" ? P.fired : a; };
  E(1, "crack", jn(hsub(H0.link), arr(cA)), {I:cA, C:hC});
  // ---------- 2 Гордость: близкий предлагает помощь, слабость отвечает ----------
  { const C = rock || pick(CL), res = rnd() < 0.1 + chars * 0.04 - (["warrior","ruler","rebel"].includes(ha) ? 0.1 : 0);
    E(2, "pride", jn(pick(DR.LINK.pride), FL.offer) + " " + (res ? FL.res : FL.fell), {C, ok:res}); if (!res){ C.w -= 0.5; } L(2, "H", res ? "принимает помощь (не по слабости)" : "отказывается: слабость побеждает"); }
  // ---------- 3 Тень: первый проблеск финального противника ----------
  E(3, "shadow", jn(pick(DR.LINK.shadow), pick(BD.shadow)));
  // ---------- выборы: архетип выбирает между желанием и близкими ----------
  const choose = (si, ck, di, pre, lead) => {
    const D = DR.CIRC[ck].dil[di], forced = CL.find(c => c.forceSi === si && c.leftSi == null);
    const tgt = forced || here(si).filter(c => c.leftSi == null).sort((a, b) => (a.role === "hurt" ? -1 : 0) - (b.role === "hurt" ? -1 : 0) || a.w - b.w)[0] || null;
    st.curI = ck; st.curC = tgt;
    const fb = t => (t.includes(FL.tag) && arc === "same" ? 1.6 : 1);
    const wa = Math.pow(fit(D.a.tags), kK) * fb(D.a.tags) * (WD.money && DR.CIRC[ck].money ? 1.3 : 1), wb = Math.pow(fit(D.b.tags), kK) * fb(D.b.tags) * (tgt ? 1 : 0.2);
    let opt = forced ? "a" : rnd() * (wa + wb) < wa ? "a" : "b";
    if (!forced && !rareUsed && rnd() < rareP * 0.35){ rareUsed = true; want += 1; E(si, "choice", (lead ? lead + " " : "") + (pre && si === 5 ? pre + " " : "") + P.rare, {I:ck, C:tgt, rare:true, ok:true, opt:"r"}); L(si, "H", "редкий ход профессии"); return; }
    const pa = fit(D.a.tags), pb = fit(D.b.tags); if ((opt === "a" && pa < pb * 0.6) || (opt === "b" && pb < pa * 0.6)){ offc++; L(si, "H", "поступок не по характеру"); }
    if (!tgt) opt = "a";
    if (opt === "a"){ want += 1; if (tgt){ tgt.w -= 1; tgt.hurtBy = si; } } else { if (tgt){ tgt.w += 0.7; tgt.careBy = si; } }
    E(si, "choice", (lead ? lead + " " : "") + (pre == null ? D.intro + " " : pre ? pre + " " : "") + D[opt].t, {I:ck, C:tgt, ok:opt === "a", opt});
    L(si, "H", (opt === "a" ? "выбирает желание" : "выбирает близких") + (tgt ? `, задет ${tgt.s.n}` : ""));
  };
  const leaveCheck = (si, force) => { CL.forEach(c => { if (c.leftSi != null) return;
    if (c.forceSi === si || (force && c.w <= 0 && c.role !== "rock") || (force && c.w <= -1)){ c.leftSi = si; st.curC = c; E(si, "leave", pick(DR.LEAVE[c.role]), {C:c}); L(si, "H", `уходит ${c.s.n}${c.forceSi === si ? " (как в бою)" : ""}`); } }); };
  // ---------- 4 Давление ----------
  choose(4, cA, Math.floor(rnd() * 2), undefined, pick(DR.SEAS[(sea + 1) % 4])); leaveCheck(4);
  for (let si = 1; si <= 3; si++) leaveCheck(si);
  // ---------- 5 Цена: второй выбор и удар в слабость ----------
  choose(5, cB, 0, jn(pick(DR.LINK.arrive), arr(cB)));
  if (rnd() < 0.65){ const C = here(5).filter(c => c.leftSi == null)[0] || null; st.curC = C; st.curI = cB;
    const res = rnd() < 0.15 + chars * 0.05;
    E(5, "strike", FL.strike + " " + (res ? FL.sRes : FL.sFell), {I:cB, C, res, ok:res}); if (!res){ strikeFell = true; if (C) C.w -= 0.7; } else if (C) C.w += 0.5;
    L(5, "D", `${DR.CIRC[cB].t} бьёт в слабость (${flaw}): ${res ? "устоял" : "поддался"}`); }
  { const l5 = seq.filter(e => e.si === 5 && e.kind !== "leave").pop(); if (l5 && DR.CIRC[cC].seed) l5.text += " " + DR.CIRC[cC].seed; }
  leaveCheck(5);
  // ---------- 6 Зеркало ----------
  { const prod = here(6).find(c => c.role === "prodigal" && c.leftSi == null), M = prod ? null : pick(DR.STRANGER);
    st.curM = prod ? Object.assign({}, prod.f, {gen:prod.gen}) : M; st.curC = prod || st.curC;
    mirrorShown = true; mirrorSeen = rnd() < 0.3 + plot * 0.05;
    E(6, "mirror", jn(pick(DR.LINK.mirror[prod ? "close" : "stranger"]), FL.mir.replace(/^\{M\}/, "{M.n}")) + " " + pick(mirrorSeen ? DR.MIRROR_SEEN : DR.MIRROR_MISS), {C:prod || null, ok:mirrorSeen, mir:prod ? "close" : "stranger"});
    L(6, "D", `зеркало: ${prod ? prod.s.n : M.n} повторяет слабость героя; герой ${mirrorSeen ? "узнаёт себя" : "не замечает"}`); }
  leaveCheck(6);
  // ---------- 7 Дно ----------
  E(7, "low", jn(DR.SEAK[(sea + 2) % 4], DR.CIRC[cC].low), {I:cC}); choose(7, cC, 1, jn(pick(DR.LINK.dil7), DR.CIRC[cC].dil[1].intro)); leaveCheck(7, true);
  // ---------- 8 Тишина: разговор с тем, кто остался ----------
  { const C = here(8).filter(c => c.leftSi == null).sort((a, b) => (b.role === "rock") - (a.role === "rock") || b.w - a.w)[0];
    if (C){ st.curC = C; const band = dl >= 7 ? "hi" : dl >= 4 ? "mid" : "lo"; argued = dl >= 5; E(8, "argue", pick(DR.LINK.argue) + " " + FL.talk[band], {C, ok:argued, band}); L(8, "H", `разговор с ${C.s.i}, Диалоги ${dl} (${band})`); }
    else E(8, "alone", pick([DR.ALONE].concat(DR.ALONE2))); }
  leaveCheck(8);
  // ---------- 9 Поворот внутри: только из увиденного ----------
  { const base = mirrorSeen ? 0.25 + chars * 0.05 + (argued ? 0.2 : 0) + (strikeFell ? 0 : 0.1) : 0.04;
    let ch = rnd() < base;
    if (!mirrorSeen && ch){ stuck = true; L(9, "D", "поворот без зеркала: перемена из ниоткуда"); }
    arc = ch ? "changed" : "same";
    E(9, "turn", ch ? (mirrorSeen ? pick(DR.LINK.turnSeen) + " " + FL.turn : jn(pick(DR.LINK.turnCheat), FL.turn)) : (mirrorSeen ? pick(DR.LINK.staySeen) + " " + FL.stay.replace(/^\{H\} /, "") : jn(pick(DR.LINK.stay), FL.stay)), {ok:ch});
    if (ch){ const back = CL.find(c => c.leftSi != null && c.role !== "hurt") || CL.find(c => c.leftSi != null && rnd() < 0.4);
      if (back){ back.backSi = 9; st.curC = back; E(9, "back", pick(DR.BACK), {C:back}); L(9, "H", `возвращается ${back.s.n}`); } }
    L(9, "H", ch ? `меняется: ${FL.need}` : "остаётся прежним"); }
  // ---------- 10 Разговор: финал ----------
  let outer, deus = false;
  if (BK === "time") outer = end !== "lose" && end !== "cut" && (arc === "changed" || want >= 2);
  else outer = end === "win" ? want >= 1 : (end === "open" || end === "both") ? want >= 2 : want >= 3;
  if (!outer && plot <= 4 && rnd() < (5 - plot) * 0.12 && BK !== "time"){ deus = true; outer = true; }
  const band = dl >= 7 ? "hi" : dl >= 4 ? "mid" : "lo";
  const remain = here(10).filter(c => c.leftSi == null || (c.backSi != null)); st.curC = remain[0] || null;
  { let t = DR.LINK.finale[BK].replace("{SEA}", DR.SEAI[(sea + 3) % 4]) + " " + BD.line[band] + " " + (arc === "changed" ? BD.yes : BD.no);
    if (deus) t += " " + pick(DR.DEUS);
    if (BK !== "time") t += " " + (outer ? WD.win : WD.lose) + ".";
    E(10, "finale", t, {ok:outer, inner:arc === "changed", deus}); }
  // ---------- 11 Утро ----------
  { const k = (arc === "changed" ? "c" : "s") + (outer ? "w" : "l");
    let t = BK === "time" && DR.EPI.time[k] ? DR.EPI.time[k] : pick(wk === "start" && outer && DR.EPI_START[k] ? DR.EPI_START[k] : DR.EPI[k]);
    if (BK === "time") t = (outer ? WD.win : WD.lose) + ". " + t; else if (!/^Через год/.test(t)) t = jn(pick(DR.LINK.epi), t);
    { const hg = hC && hC.leftSi != null && hC.backSi == null; t += " " + hsub(hg && H0.echo.g ? H0.echo.g : H0.echo[arc === "changed" ? "c" : "s"]); }
    const stay = remain.filter(c => c.backSi == null), gone = CL.filter(c => c.leftSi != null && c.backSi == null), back = CL.filter(c => c.backSi != null);
    if (stay.length && arc === "changed") t += " " + capS(stay.map(c => "{CN:" + c.id + "}").join(", ").replace(/, ([^,]*)$/, " и $1")) + (stay.length > 1 ? " остаются рядом." : (stay[0].gen === "f" ? " остаётся рядом." : " остаётся рядом."));
    if (gone.length) t += " " + capS(gone.map(c => "{CN:" + c.id + "}").join(", ").replace(/, ([^,]*)$/, " и $1")) + (gone.length > 1 ? " так и не возвращаются." : " так и не возвращается.");
    E(11, "epi", t, {ok:outer, inner:arc === "changed"}); }
  if (inp.end === "cut") E(cut, "cut", "На этом рукопись обрывается.");

  // ---------- шаблонизатор ----------
  const forms = (o, c) => o ? (c ? o[c] || o.n : o.n) : "";
  const fill = (t) => {
    const C = st.curC, I = st.curI ? DR.CIRC[st.curI].f : null, M = st.curM;
    t = t.replace(/\{CN:(\w+)(?:\.(\w))?\}/g, (m, id, k) => { const c = CL.find(x => x.id === id); if (!c) return ""; if (!st.seen.has(id)){ st.seen.add(id); return forms(c.f, k); } return forms(c.s, k); });
    t = t.replace(/\{KEEP\}/g, capS(P.keep)).replace(/\{WWIN\}/g, WD.win).replace(/\{WLOSE\}/g, WD.lose).replace(/\{PAST\}/g, HD.past);
    t = t.replace(/\{([hcm]):([^|}]*)\|([^}]*)\}/g, (m, g, a, b) => { const gg = g === "h" ? HD.f.gen : g === "c" ? (C ? C.gen : "m") : (M ? M.gen : "m"); return gg === "f" ? b : a; });
    t = t.replace(/\{(HF|H|C|CI|M|JOB)(?:\.(\w))?\}/g, (m, k, c) => {
      switch (k){ case "HF": return c ? forms(HD.f, c) : HD.full; case "H": return forms(HD.f, c);
        case "C": if (!C) return c ? "близким" : "близкие"; if (!st.seen.has(C.id)){ st.seen.add(C.id); return forms(C.f, c); } return forms(C.s, c); case "CI": return I ? (c ? forms(I, c) : capS(I.n)) : "беда";
        case "M": return M ? (c ? forms(M, c) : capS(M.n)) : ""; case "JOB": return forms(P.job, c); }
      return m; });
    return t.replace(/(^|[\s(])([Сс]) (?=[Сс][бвгджзклмнпрстфхцчшщ]|[Зз][бвгдлмн]|[Шш][кмнт]|[Мм]но)/g, "$1$2о ").replace(/\s+/g, " ").trim();
  };
  seq.sort((a, b) => a.si - b.si);
  const out2 = [];
  seq.forEach(e => { st.curC = e.C || (e.kind === "finale" || e.kind === "epi" ? st.curC : st.curC); if (e.I) st.curI = e.I;
    if (e.kind === "mirror" && e.mir === "stranger"){ } out2.push(capS(fill(e.text)).replace(/([.!?] )([а-яё])/g, (m, x, y) => x + y.toUpperCase())); });
  // голос Стиля
  let voice = "ровный";
  const KMAP = {want:"goal", crack:"hook", pride:"refuse", shadow:"vtrace", press:"strike", choice:"hstep", strike:"strike", mirror:"twist", low:"death", leave:"death", alone:"argue", turn:"beat", back:"join", epi:"epi"};
  const fkOf = e => e.kind === "finale" ? (e.ok ? "win" : "lose") : e.kind === "turn" ? (e.ok ? "beat" : "x") : e.kind === "choice" ? (e.ok ? "hstep" : "fail") : KMAP[e.kind] || e.kind;
  const ST = DR_STYLE;
  if (sty <= 4){ const sv = {awfulAfter:SIMF_BAD.awfulAfter, badEcho:SIMF_BAD.badEcho, badAfter:SIMF_BAD.badAfter}; Object.assign(SIMF_BAD, DR.BAD); try { voice = simfBadVoice(out2, seq.map(e => Object.assign({}, e, {kind:({leave:"death", low:"strike", mirror:"twist", turn:"beat"})[e.kind] || e.kind})), sty <= 2 ? "awful" : "bad", rnd, pick, fill, {lc, fkOf, names:[HD.f.n].concat(CL.map(c => c.s.n))}); } finally { Object.assign(SIMF_BAD, sv); } }
  else if (sty >= 7){ voice = sty >= 9 ? "горькая ирония, забегания вперёд" : "ирония вполсилы";
    const maxA = sty >= 10 ? 3 : sty >= 9 ? 2 : 1, maxP = sty >= 9 ? 1 : 2, used = new Set(), fresh = Lx => Lx && Lx.some(x => !used.has(x)), pU = Lx => { const v = pick(Lx.filter(x => !used.has(x))); used.add(v); return v; }; let nA = 0, nP = 0;
    seq.forEach((e, i) => { const fk = fkOf(e); st.curC = e.C || st.curC;
      if (nA < maxA && fresh(ST.aside[fk]) && rnd() < 0.5){ out2[i] += " " + fill(pU(ST.aside[fk])); nA++; }
      else if (nP < maxP && fresh(ST.punch[fk]) && rnd() < 0.45){ out2[i] += " " + pU(ST.punch[fk]); nP++; } });
    if (sty >= 8){ const j = out2.findIndex((t, i) => i >= 2 && t.startsWith(HD.f.n + " ")); if (j >= 0) out2[j] = (fem ? "Наша героиня " : "Наш герой ") + out2[j].slice(HD.f.n.length + 1); }
    if (sty >= 9 && out2.length) out2[out2.length - 1] += " " + pick(ST.end); }
  const syn = out2.join(" ").replace(/\s+/g, " ").replace(/\.\./g, ".");
  const lines2 = log.map(x => `[${x.si} ${SN[x.si]}] ${({H:"ГЕРОЙ", D:"РЕЖИССЁР", W:"МИР"})[x.who]} · ${x.t}`);

  // ---------- события для перков и связность ----------
  const shown = k => seq.some(e => e.kind === k), pe = [];
  const left = CL.filter(c => c.leftSi != null), caused = left.filter(c => c.hurtBy && c.hurtBy <= c.leftSi).length;
  if (arc === "changed" && mirrorSeen) pe.push("mirror");
  if (arc === "changed") pe.push("arc");
  if (strikeFell) pe.push("sore");
  if (argued && shown("argue")) pe.push("argue");
  if (offc >= 2) pe.push("offchar");
  if (rareUsed) pe.push("fresh"); else if (cr <= 3) pe.push("trodden");
  if (deus) pe.push("deus");
  if (stuck) pe.push("dangle");
  if (caused) pe.push("compmem");
  if (outer && arc === "same" && left.length) pe.push("hollow");
  if (!outer && arc === "changed" && BK !== "time") pe.push("pyrrhic");
  L(11, "W", "События для перков: " + (pe.join(", ") || "нет"));
  const has = k => pe.includes(k) ? 1 : 0;
  const score = 2.5 * has("mirror") + 1.2 * has("arc") + 1 * has("argue") + 1 * caused + 0.6 * (mirrorSeen && arc === "same" ? 1 : 0) + 0.5 * has("fresh") + 0.4 * seq.filter(e => e.kind === "choice").length
    - 2 * has("dangle") - 2.5 * has("deus") - 0.6 * offc - 0.8 * (left.length && !caused ? 1 : 0);
  const pipe = [`Персонажи ${chars}: ${SIMF_ARCH[ha].name} ${offc === 0 ? "держится своего характера" : offc <= 1 ? "держится характера с отступлением" : "то и дело выходит из характера"}; слабость (${flaw}) ${strikeFell ? "сработала" : "не сработала"} в удар обстоятельств; ${arc === "changed" ? "герой меняется: " + FL.need : "герой остаётся прежним"}`,
    `Креативность ${cr}: редкий ход профессии с шансом ${Math.round(rareP * 35)}%, ${rareUsed ? "случился" : "не случился"}`,
    `Сюжет ${plot}: зеркало ${mirrorSeen ? "увидено" : "не увидено"}, поворот ${arc === "changed" ? (mirrorSeen ? "вырос из зеркала" : "из ниоткуда") : "не случился"}, ушло близких ${left.length} (по причине в тексте ${caused}), связность ${score.toFixed(1)}${deus ? ", дыра: спасение с неба" : ""}`,
    `Диалоги ${dl}: разговор в тишине ${shown("argue") ? ({hi:"на подтексте, с ремаркой", mid:"ровный", lo:"в лоб"})[band] : "не с кем"}`,
    `Стиль ${sty}: голос ${voice}`];
  const shape = BK === "time" ? (outer ? "успел" : "не успел") : arc === "changed" ? (outer ? "перемена" : "светлое поражение") : outer ? "пустая победа" : "трагедия";
  const beats = seq.map((e, i) => ({si:e.si, kind:e.kind, ok:e.ok, cond:e.cond || e.I || null, rare:!!e.rare, res:e.res, comp:e.C ? e.C.s.n : null, text:out2[i], opt:e.opt || null, band:e.band || null, inner:e.inner, deus:!!e.deus, last:false}));
  return {syn, log:lines2, ev:pe, shape, beats, card:{want:WD.txt, goal:BD.aim, why:BD.why, weak:FL.need, thread:""},
    meta:{voice, hookK:hk, season:sea, ha, va:null, vCun:false, gk:wk, goal:wk, hook:cA, flaw, arc:arc === "changed" ? "beat" : "fell", outer, inner:arc === "changed", boss:BK, score, pipe, deus, aim:BD.aim, why:BD.why, prof:roll.prof, circ:roll.circ, close:CL.map(c => ({id:c.id, role:c.role, left:c.leftSi, back:c.backSi})), fate:null, mirror:mirrorSeen}};
}

const DR_STYLE = {
  punch:{strike:["Бывает.", "Так это и работает."], death:["Тишина.", "Такие дела."], twist:["Вот оно что."], hstep:["Пока держится.", "Уже что-то."], fail:["Ну да."], hook:["Так это и начинается."], beat:["Наконец-то."], win:["Такие дела."], lose:["Такие дела."]},
  aside:{
    hook:["Беда в маленьких городах никогда не стучит. Она просто садится за твой стол и просит соль.", "Позже {H} скажет, что всё началось именно в тот день. Это неправда: всё началось гораздо раньше, просто тогда это было не так заметно."],
    goal:["Желания вообще опасная вещь: иногда они сбываются.", "Хотеть чего-то одного очень удобно. Не приходится замечать всё остальное."],
    refuse:["Гордость в Вальморе ценится высоко. Это единственное, что здесь стоит дорого и при этом никому не нужно.", "Люди отказываются от помощи с удивительным упорством. Это одно из немногих дел, которое у них получается хорошо."],
    strike:["Обстоятельства не злые. Им просто всё равно, и от этого почему-то хуже.", "Банки, болезни и соседи не плетут заговоров. Им не нужно: они и так приходят вовремя."],
    hstep:["Деньги — замечательная вещь. Их всегда не хватает ровно на одну жизнь.", "Близкие прощают многое. Но не всё и не бесконечно, и счёт они ведут точнее любого банка."],
    fail:["Это было правильное решение. Ну, одно из.", "Иногда отказаться от своего тоже поступок. Неприятный, как все поступки."],
    twist:["Чужие ошибки всегда видно лучше. Для этого их, видимо, и придумали.", "Люди редко учатся на чужих ошибках. Свои, впрочем, тоже не очень помогают."],
    death:["Люди уходят по-разному. Тише всего уходят те, кто ждал дольше всех.", "В Вальморе это случается каждый день. От этого не легче, просто привычнее."],
    argue:["Самые важные разговоры всегда о чём-то другом.", "Если бы люди говорили то, что думают, романы были бы втрое короче. И грустнее."],
    beat:["Люди меняются редко. Но иногда меняются, и тогда это слышно по тому, как они ставят чайник.", "Это было самое маленькое событие во всей истории. И единственное, которое имело значение."],
    join:["Иногда люди возвращаются. Не часто, но достаточно, чтобы про это писали книги."],
    win:["Победа оказалась тише, чем {H} думал{h:|а}. Победы вообще тише, чем о них пишут."], lose:["Так тоже бывает. Чаще, чем пишут в романах."],
    epi:["Вальмор, конечно, ничего не заметил. Городам вообще всё равно."]},
  end:["Такие дела.", "Часы на кухне, кстати, так и отстают на пять минут.", "Дождь, разумеется, к утру кончился. Ему тоже было всё равно."]};

