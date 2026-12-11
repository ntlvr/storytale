/* ===== v99: Детектив — симуляция расследования. Ядро то же (архетипы, удар в слабость, поворот только из виденного следа,
   режиссёр по связности, голос Стиля), но форма истории своя: убийство уже случилось, виновный прячется среди трёх подозреваемых,
   улики «щёлкают» на повороте, до разоблачения убийца в синопсисе безымянный. Выход — как у simFantasy. */
function simDetective(inp){
  let s = (inp.seed >>> 0) || 1; const rnd = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const pick = a => a[Math.floor(rnd() * a.length)];
  const wpick = (items, wf) => { const ws = items.map(wf), sum = ws.reduce((a, b) => a + b, 0); let r = rnd() * sum; for (let i = 0; i < items.length; i++){ r -= ws[i]; if (r <= 0) return items[i]; } return items[items.length - 1]; };
  const shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--){ const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
  const HD = SIMF_HEROES[inp.hero], VD = SIMF_VILLAINS[inp.villain], CR = SIMI.CRIME[inp.villain], sk = inp.skills || {};
  const chars = sk.chars || 5, plot = sk.plot || 5, cr = sk.creativity || 5, dl = sk.dialog || 5, sty = sk.style || 5;
  const rareP = Math.max(0.05, Math.min(1, (cr - 2) / 6)), isRare = x => !!(x.sig || x.need === "comp" || (x.tags || []).includes("sacrifice"));
  const log = [], L = (si, who, t) => log.push({si, who, t});
  const cut = inp.end === "cut" ? inp.cutAt : 99, alive = si => si <= cut;
  const stg = si => (inp.stages || []).find(x => x.si === si) || {si};
  const SN = SIMI.STAGES.map(x => x[0]);

  // 1) архетипы и характер злодея — как в ядре
  const ha = inp.ha && HD.arch.includes(inp.ha) ? inp.ha : wpick(HD.arch, a => 3 - HD.arch.indexOf(a) * 0.4), va = inp.va && VD.arch.includes(inp.va) ? inp.va : wpick(VD.arch, a => 3 - VD.arch.indexOf(a) * 0.5);
  const HW = SIMF_ARCH[ha].w, VW = SIMF_ARCH[va].w, kK = 0.3 + chars * 0.25;
  const vCun = VW.cunning * VD.cunW > VW.force ? true : VW.cunning * VD.cunW < VW.force ? false : rnd() < 0.5;
  const fit = (tags, W) => tags.reduce((a, t) => a + (W[t] || 1), 0) / tags.length;
  L(0, "W", `Архетип сыщика: ${SIMF_ARCH[ha].name}. Архетип убийцы: ${SIMF_ARCH[va].name} (${vCun ? "хитрый: подбрасывает улики, бьёт в слабость" : "прямой: запугивает и убирает свидетелей"}). Последовательность характеров: ${chars}/10.`);

  // 2) скрытое прошлое: зачем убийца это сделал, что прячет, чем его можно прижать
  const gk = wpick(Object.keys(VD.goals), k => VD.goals[k].arch ? VD.goals[k].arch[va] || 0 : 0.3), VG = VD.goals[gk];
  const flaw = inp.flaw && SIMF_STRIKE[inp.flaw] ? inp.flaw : pick(Object.keys(SIMF_STRIKE));
  const wk = pick(Object.keys(VD.weak)), W = VD.weak[wk];
  const ids = Object.keys(SIMI.SUS).filter(k => SIMF_VILLAINS[k]), others = ids.filter(k => k !== inp.villain);
  const sLie = pick(others), sPlant = vCun ? pick(others) : null, SL = shuffle(ids), WIT = pick(SIMI.WIT);
  // v114: жертва и завязка зависят от героя и злодея
  const VIC = wpick(["friend","colleague","s0","s1"], k => k === "friend" ? 0.25 : k === "colleague" ? (SIMI.VIC.colleague[inp.hero] ? 0.2 : 0) : 0.275);
  const VX = VIC === "friend" ? {f:HD.elder.f, full:HD.elder.full, gen:"m", room:"office", type:"friend"} : VIC === "colleague" ? Object.assign({type:"colleague"}, SIMI.VIC.colleague[inp.hero]) : Object.assign({type:"stranger"}, SIMI.VIC.stranger[inp.villain][+VIC.charAt(1)]);
  const RM = SIMI.ROOM[VX.room] || SIMI.ROOM.office;
  const kind = inp.kind && SIMI.KIND[inp.kind] ? inp.kind : wpick(Object.keys(SIMI.KIND), k => SIMI.KIND[k].w[inp.villain] || 0.5), KD = SIMI.KIND[kind];
  const motive0 = VX.gen === "m" ? (VG.raidReveal || VD.raidReveal || "").replace(/^Оказывается, \{E\} (погиб|умер) не (случайно|от сердца)\. /, "") : "";
  L(0, "W", `Жертва: ${VX.full.n} (${{friend:"старый друг героя", colleague:"коллега героя", stranger:"чужой человек, связь с героем всплывёт по ходу"}[VX.type]}). Завязка: ${{murder:"убийство", missing:"пропажа", theft:"кража", blackmail:"шантаж", fire:"поджог", frame:"подставили героя"}[kind]}.`);
  L(0, "V", `Убийство уже случилось: ${VX.full.n} ${VX.gen === "f" ? "мертва" : "мёртв"}. Убийца: ${VD.full}. Зачем: ${VG.why}. Цель: ${VG.aim} (${gk}). Почему пришлось убить: ${motive0 || "—"}`);
  L(0, "H", `Слабость сыщика: ${flaw}. Чем можно прижать убийцу: ${W.has}. Подозреваемые: ${SL.map(k => SIMI.CRIME[k].full.n).join(", ")}. Врёт ради своей тайны: ${SIMI.CRIME[sLie].full.n}${sPlant ? `. Ложный след убийца поведёт на: ${SIMI.CRIME[sPlant].full.n}` : ""}.`);

  // шаблонизатор: до разоблачения убийца безымянный
  const comps = inp.comps || [], cAt = si => comps.find(c => c.joinSi <= si && !(c.dieSi < si) && !(c.leftSi <= si && !(c.backSi <= si)));
  const st = {vRev:false, vNamed:false, curC:null, curS:null};
  const forms = (o, c) => o ? (c ? o[c] : o.n) : "";
  const fill = (t) => {
    const C = st.curC || cAt(99) || comps[0], S = st.curS ? SIMI.CRIME[st.curS].full : null;
    t = t.replace(/\{(\w+)\}/g, (m, k) => k === "KREL" ? HD.close.rel : k === "PAST" ? HD.past : k === "AIM" ? VG.aim : k === "SL" ? SL.map(x => SIMI.CRIME[x].full.n).join(", ").replace(/, ([^,]*)$/, " и $1") : k === "SEC" ? (st.curS ? fill(SIMI.SUS[st.curS].secret) : "") : m);
    t = t.replace(/\{([A-Za-z]+1?)(?:\.(\w+))?\}|\{([hkcevsw]):([^|}]*)\|([^}]*)\}/g, (m, k, c, gk2, a, b) => {
      if (gk2){ const g = gk2 === "h" ? HD.f.gen : gk2 === "k" ? HD.close.f.gen : gk2 === "e" ? VX.gen : gk2 === "v" ? (st.vAsC && mole ? mole.gen : VD.f.gen) : gk2 === "s" ? (S ? S.gen : "m") : gk2 === "w" ? WIT.gen : C ? C.gen : "m"; return g === "f" ? b : a; }
      const hf = HD.f.gen === "f";
      switch (k){
        case "HF": return HD.full; case "H": return forms(HD.f, c);
        case "V": if (st.vAsC && mole) return forms(mole.f, c); if (!st.vRev) return SIMI.ANON[c || "n"]; if (!st.vNamed){ st.vNamed = true; return forms(CR.full, c); } return forms(VD.f, c);
        case "VS": return forms(CR.full, c); case "VF": return st.vAsC && mole ? forms(mole.f, c) : forms(CR.full, c);
        case "K": return forms(HD.close.f, c); case "KF": return forms(HD.close.full, c);
        case "E": return forms(VX.f, c); case "EF": return forms(VX.full, c);
        case "R": return RM[c || "n"] || RM.a; case "RADJ": return RM.adj || "ую"; case "RPR": return RM.adj ? "его" : "её"; case "FR": return SIMI.FRAME[inp.hero] || "чужая перчатка";
        case "M": return st.vRev ? forms(VD.M, c) : SIMI.ANON_M[c || "n"]; case "M1": return VD.M1[c || "a"];
        case "S": return forms(S, c); case "SN": return S ? S.n : "";
        case "WIT": return forms(WIT.f, c); case "WITC": return WIT.f.n.charAt(0).toUpperCase() + WIT.f.n.slice(1);
        case "W": return W.secret; case "Wcap": return W.secret.charAt(0).toUpperCase() + W.secret.slice(1);
        case "C": return C ? forms(C.f, c) : "";
        case "hp": return hf ? "она" : "он"; case "hP": return hf ? "Она" : "Он"; case "ha": case "hg": return hf ? "её" : "его"; case "hd": return hf ? "ей" : "ему";
        case "hi": return hf ? "ней" : "ним"; case "hpp": return hf ? "ней" : "нём"; case "hgn": return hf ? "неё" : "него"; case "hdn": return hf ? "ней" : "нему";
      }
      return m; });
    return t.replace(/([.!?…] )([а-яё])/g, (m, a, b) => a + b.toUpperCase());
  };

  // 3) поток событий
  const ev = [], E = (si, kind, text, sal, o) => { const e = Object.assign({si, kind, text, sal}, o || {}); ev.push(e); return e; };
  const flags = new Set(), tried = {}, vDone = new Set(), vSteps = [], found = {}, clueEv = [];
  let arc = null, motive = false, beatIdx = -1, revealed = false, wrongS = null, mole = null, moleMM = false, moleTr = [];
  const vMethod = cond => cond.m.length === 1 ? cond.m[0] : wpick(cond.m, m => Math.pow(fit(m.tags, VW) * (m.tags.includes("cunning") ? VD.cunW : 1), kK));
  const vStep = (si, cond, seenP) => {
    const m = vMethod(cond), seen = rnd() < seenP; vDone.add(cond.c);
    vSteps.push({si, cond, m, seen}); L(si, "V", `${cond.c}: ${m.log} [${m.tags.join("+")}] → выполнено; ${seen ? "сыщик видит след" : "след скрыт"}`);
    if (seen && m.trace) vSteps[vSteps.length - 1].e = E(si, "vtrace", m.trace, cond.last ? 8 : 5, {subj:"x", last:!!cond.last});
    return m;
  };
  const order = VG.conds.filter(c => !c.take), first = order.filter(c => !c.last)[0], mid = order.filter(c => !c.last && c !== first), last = order.find(c => c.last);

  E(0, "start", inp.startI != null && HD.start[inp.startI] ? HD.start[inp.startI] : pick(HD.start), 99, {subj:"H"});
  L(1, "W", `Тело: ${VX.full.n}. Способ убийцы виден по телу, но имени не называет.`);
  const late = b => { b = b.replace(/^(Ночью|Утром) /, ""); return b.startsWith("{") ? b : b.charAt(0).toLowerCase() + b.slice(1); };
  if (kind === "murder") E(1, "hook", pick(CR.body), 99, {subj:"x"});
  else if (kind === "frame") E(1, "hook", pick(CR.body) + KD.tail, 99, {subj:"x", frame:true});
  else if (kind === "fire") E(1, "hook", pick(KD.hook), 99, {subj:"x", fire:true});
  else { E(1, "hook", pick(KD.hook), 99, {subj:"x", pre:kind});
    if (kind === "missing") E(2, "found", pick(KD.found), 99, {subj:"x"});
    else E(1, "found", pick(KD.found) + late(pick(CR.body).replace(/\{EF/g, "{E")), 99, {subj:"x"}); }
  if (kind === "missing") E(2, "goal", pick(SIMI.FINDGOAL), 99, {subj:"H"});
  else if (kind === "theft" || kind === "blackmail") E(1, "goal", pick(SIMI.FINDGOAL2), 99, {subj:"H"});
  else E(1, "goal", pick(kind === "frame" ? SIMI.FRAMEGOAL : SIMI.CASE[ha] || ["{H} берётся за дело."]), 99, {subj:"H"});
  L(1, "H", `Цель сыщика: ${kind === "frame" ? "снять подозрение с себя и " : ""}найти, кто убил ${VX.f.a}. Нужны три улики (вещь, тело, свидетель) и доказательство.`);
  if (alive(2) && ["innocent","regular"].includes(ha) && rnd() < 0.5){ E(2, "refuse", SIMF_TXT.refuse, 3, {subj:"H"}); L(2, "H", "сомневается (архетип), но берётся"); }
  if (first) vStep(2, first, 0.15 + plot * 0.05);

  // шаги сыщика: каждая удача — «немая» улика, которая потом щёлкнет
  const cats = rnd() < 0.5 ? ["OBJ","PHYS","WIT"] : ["PHYS","OBJ","WIT"];
  const strikeSi = rnd() < 0.5 ? 6 : 7;
  const candidates = (cat, si) => {
    let c = SIMI.STEPS[cat].slice().concat((SIMI.SIG[inp.hero] || []).filter(x => x.cat === cat).map((x, i) => Object.assign({id:"sig" + cat + i, sig:true}, x)));
    c = c.filter(x => !(tried[cat] || []).includes(x.id) && (!x.need || (x.need === "comp" ? !!cAt(si) && !(mole && cAt(si) === mole && si >= 8) : flags.has(x.need))));
    const c2 = c.filter(x => !isRare(x) || rnd() < rareP); return c2.length ? c2 : c;
  };
  const hStep = (si, catF) => {
    const cat = catF || cats.find(c => !found[c]); if (!cat) return;
    const cs = candidates(cat, si); if (!cs.length){ L(si, "H", `${cat}: способы кончились`); return; }
    const m = wpick(cs, x => Math.pow(fit(x.tags, HW), kK) * (x.sig ? 1.6 : 1) * (isRare(x) ? 0.6 + cr * 0.08 : 1) * (x.need === "comp" ? 1.15 : 1));
    const best = cs.reduce((a, x) => fit(x.tags, HW) > fit(a.tags, HW) ? x : a, cs[0]);
    (tried[cat] = tried[cat] || []).push(m.id);
    const S = stg(si), C = cAt(si);
    const p = 0.5 + plot * 0.035 + (m.tags.includes("group") && C ? 0.1 : 0) - (flags.has("hurt") ? 0.1 : 0);
    let ok = S.fight ? S.win && !S.low : rnd() < p;
    if (flags.has("strikeFail") && si === strikeSi){ ok = false; flags.delete("strikeFail"); }
    if (ok) found[cat] = true;
    st.curC = C || null;
    const nm = {OBJ:"улика-вещь", PHYS:"улика на теле", WIT:"свидетель", TRAP:"ловушка", PROOF:"доказательство"}[cat];
    L(si, "H", `${nm}: ${m.log || m.id} [${m.tags.join("+")}]${isRare(m) ? " (редкий ход)" : ""}${m !== best ? " (не по характеру)" : ""}${S.fight ? (S.win ? ", бой выигран" : ", бой проигран") : ""} → ${ok ? "успех" : "неудача"}`);
    const CL = CR.clue[cat] ? CR.clue[cat][0] : "";
    const e = E(si, "hstep", (ok ? m.ok : m.fail).replace("{CL}", CL), ok ? 7 : (tried[cat].length === 1 ? 5 : 4), {subj:"H", ok, cond:cat, retry:tried[cat].length > 1, C, rare:isRare(m), offc:m !== best});
    if (ok && CR.clue[cat]) clueEv.push(e);
    return e;
  };

  for (let si = 2; si <= 9 && alive(si); si++){
    const S = stg(si);
    (S.joins || []).forEach(id => { const c = comps.find(x => x.id === id); if (c){ L(si, "H", `к сыщику присоединяется ${c.f.n}`); E(si, "join", pick(SIMF_TXT.join).replace("{CN}", c.f.n), 4, {subj:"x", C:c}); } });
    if (si === 3){
      E(3, "suspects", pick(SIMI.SUSLIST), 99, {subj:"x"});
      shuffle(ids).forEach(k => E(3, "sign", pick(SIMI.SUS[k].sign), 3.5, {subj:"x", S:k}));
      L(3, "H", "в деле трое подозреваемых: " + SL.map(k => SIMI.CRIME[k].full.n).join(", "));
    }
    if (si === 4){ E(4, "lie", SIMI.SUS[sLie].lie, 6, {subj:"x", S:sLie}); L(4, "H", `${SIMI.CRIME[sLie].full.n} врёт на допросе (прячет свою тайну, не убийство)`); }
    // крот выбирается, когда рядом есть попутчик-человек
    if (si >= 4 && si <= 6 && !mole && !st.moleTried){ const c = cAt(si); if (c && SIMI.MOLE_OK.test(c.id)){ st.moleTried = true; const FMM = typeof DET_FORCE_MM !== "undefined" && DET_FORCE_MM, FM = typeof DET_FORCE_MOLE !== "undefined" && DET_FORCE_MOLE; if (FMM || FM || rnd() < 0.2 + Math.max(0, cr - 4) * 0.05){ mole = c; moleMM = FMM || (!FM && cr >= 5 && rnd() < 0.2 + (cr - 5) * 0.08); L(si, "D", `режиссёр: ${c.f.n} работает на убийцу${moleMM ? " и на самом деле всё придумал" : ""} (крот)`); } } }
    if (mole && si >= 5 && si <= 7 && cAt(si) === mole){ const seen = (typeof DET_FORCE_MM !== "undefined" && DET_FORCE_MM) || (typeof DET_FORCE_MOLE !== "undefined" && DET_FORCE_MOLE) || rnd() < 0.3 + plot * 0.06; L(si, "V", `крот сливает убийце планы сыщика; ${seen ? "сыщик видит странность" : "незаметно"}`);
      if (seen){ const tx = pick(SIMI.MOLE_TR.filter(x => !moleTr.some(e => e.text === x))); moleTr.push(E(si, "mtrace", tx, 5, {subj:"x", C:mole})); } }
    if (si === 5 && VX.type === "stranger" && rnd() < 0.55 + chars * 0.05){ E(5, "link", pick(SIMI.LINK), 6.5, {subj:"x"}); L(5, "H", "всплывает связь жертвы с сыщиком"); }
    if (si === 6 && sPlant){ E(6, "false", pick(SIMI.SUS[sPlant].plant), 8, {subj:"x", S:sPlant}); L(6, "V", `подбрасывает улику: ${SIMI.CRIME[sPlant].full.n}`); }
    // режиссёр убийцы: хитрый бьёт в слабость, прямой давит силой
    if (si === strikeSi){
      const C0 = cAt(si), C = C0 && SIMF_TXT.mute.test(C0.id) && flaw === "distrust" ? null : C0; st.curC = C0 || null;
      if (vCun){
        const resist = rnd() < 0.15 + chars * 0.03, T = SIMF_STRIKE[flaw];
        const k = resist ? (flaw === "distrust" && !C ? "resist0" : "resist") : (flaw === "distrust" && !C ? "fall0" : flaw === "temper" && T.fallD && rnd() < 0.3 ? "fallD" : "fall");
        arc = resist ? "resist" : "fell";
        if (!resist){ if (flaw === "distrust"){ if (C){ C.leftSi = si; C.backSi = 99; } } else flags.add("strikeFail"); if (flaw === "pride") flags.add("hurt"); }
        L(si, "D", `режиссёр убийцы бьёт в слабость «${flaw}» → ${resist ? "сыщик устоял" : "сыщик поддался"}`);
        E(si, "strike", T[k] || T.fall, 9, {subj:"x", C, res:resist});
      } else {
        const dies = (S.dies || []).length;
        L(si, "D", `режиссёр убийцы давит силой${dies ? ", гибнет попутчик" : ""}`);
        E(si, "strike", pick(SIMI.FORCE) + (dies ? ", и " + comps.find(x => x.id === S.dies[0]).f.n + " погибает, прикрывая {H.a}." : S.low ? ", и {H} еле уходит {h:живым|живой}." : "."), 9, {subj:"x", C:dies ? comps.find(x => x.id === S.dies[0]) : C, deathMarked:dies});
        if (S.low) flags.add("hurt");
      }
    }
    if (si === 7){
      // кого обвинить: того, на кого показывает подброшенная улика, иначе лжеца
      const tgt = sPlant || sLie, nF = Object.keys(found).length;
      const doubtP = 0.1 + plot * 0.04 + (nF >= 2 ? 0.25 : 0) + (["sage","seeker","magician"].includes(ha) ? 0.1 : 0) - (["warrior","rebel","ruler"].includes(ha) ? 0.1 : 0);
      if (rnd() < doubtP){ E(7, "doubt", pick(SIMI.DOUBT), 7.5, {subj:"H", S:tgt}); L(7, "H", `не верит слишком удобной улике против: ${SIMI.CRIME[tgt].full.n}`); }
      else { wrongS = tgt; E(7, "accuse", pick(SIMI.ACCUSE), 9, {subj:"H", S:tgt}); L(7, "H", `обвиняет не того: ${SIMI.CRIME[tgt].full.n} (низшая точка)`); }
      if (found.WIT && (!vCun || rnd() < 0.35)){ E(7, "body2", pick(SIMI.BODY2), 8, {subj:"x"}); L(7, "V", `убирает свидетеля: ${WIT.f.n}`); }
      if (dl >= 5){ const C = cAt(7); if (C && C !== mole && !SIMF_TXT.mute.test(C.id) && rnd() < 0.1 + dl * 0.05){ st.curC = C; flags.add("argued"); E(7, "argue", SIMF_ARGUE[flaw], 8, {subj:"x", C}); L(7, "H", `разговор начистоту с попутчиком (${C.f.n}) о своей слабости`); } }
    }
    if ([2, 4, 5].includes(si) || (si === 6 && !found[cats[0]])) hStep(si);
    // поворот: щёлкает то, что читатель уже видел
    if (si === 8){
      let tw = null;
      if (mole && cAt(8) === mole){ tw = moleTr.length ? {kind:"mole", text:pick(SIMI.MOLE_REV), src:moleTr} : cr >= 6 ? {kind:"mole", text:SIMI.MOLE_NOTR, src:[], cheat:true} : null; }
      if (!tw && clueEv.length){ const ce = pick(clueEv); tw = {kind:"click", text:pick(SIMI.TWIST_O) + "{CLICK}", click:CR.clue[ce.cond][1], src:[ce]}; }
      if (!tw){ const hid = vSteps.find(x => x.seen && x.m.reveal && x.si < 8); if (hid) tw = {kind:"trace", text:hid.m.reveal, src:[hid.e].filter(Boolean)}; }
      if (tw){ revealed = true; const e = E(8, "twist", tw.text, 8, {subj:"x", tw:tw.kind, click:tw.click, src:tw.src, cheat:!!tw.cheat, reveal:true, C:tw.kind === "mole" ? mole : null});
        if (tw.kind === "mole"){ mole.leftSi = 8; mole.backSi = 99; }
        L(8, "H", `поворот (${({mole:"крот", click:"улика щёлкнула", trace:"скрытый ход убийцы"})[tw.kind]}): убийца — ${VD.full}`);
        if (motive0 && chars >= 5 && rnd() < 0.3 + chars * 0.05) E(8, "motive", "Становится ясно и другое: " + motive0.replace(/^Он /, "{E} ").replace(/^Она /, "{E} ").replace(/ про него\./, " про {E.a}."), 6, {subj:"x"});
        // невиновного выпускают не всегда: без доказательств комиссар не спешит признавать ошибку
        if (wrongS ? rnd() < 0.45 + plot * 0.03 : true){ const cs = wrongS || sLie; E(8, "cleared", pick(SIMI.CLEAR) + (wrongS ? SIMI.CLEAR_FREE : ""), 7, {subj:"x", S:cs, freed:!!wrongS}); }
        else L(8, "H", `${SIMI.CRIME[wrongS].full.n} так и сидит: комиссар не признаёт ошибку`);
      } else L(8, "H", "поворота нет: ни одна улика не щёлкнула");
    }
    if (si === 5 && mid[0]) vStep(5, mid[0], 0.4 + plot * 0.04);
    // ловушка или доказательство
    if (si === 9){
      if (revealed){ const cs = W.steps.map((x, i) => Object.assign({id:"proof" + i, log:"добывает доказательство: " + W.has}, x)).filter(x => !x.need || x.need !== "comp" || cAt(9));
        const m = wpick(cs, x => Math.pow(fit(x.tags, HW), kK)), S9 = stg(9), ok = S9.fight ? S9.win && !S9.low : rnd() < 0.45 + plot * 0.04;
        if (ok) found.PROOF = true; L(9, "H", `доказательство: ${W.has} [${m.tags.join("+")}] → ${ok ? "успех" : "неудача"}`);
        E(9, "hstep", "Слабое место убийцы {H.d} уже известно: {W}. " + (ok ? m.ok : m.fail), ok ? 7.5 : 4, {subj:"H", ok, cond:"PROOF", rare:isRare(m)});
      } else { const cs = SIMI.STEPS.TRAP.filter(x => !x.tags.includes("sacrifice") || rnd() < rareP + 0.2), m = wpick(cs.length ? cs : SIMI.STEPS.TRAP, x => Math.pow(fit(x.tags, HW), kK)), ok = rnd() < 0.35 + plot * 0.05;
        if (ok){ revealed = true; flags.add("trap"); } L(9, "H", `ловушка для убийцы [${m.tags.join("+")}] → ${ok ? "убийца попался, имя известно" : "никто не пришёл"}`);
        E(9, "hstep", ok ? m.ok : m.fail, ok ? 9 : 4, {subj:"H", ok, cond:"TRAP", reveal:ok});
        if (ok && wrongS && !ev.some(e => e.kind === "cleared")) E(9, "cleared", pick(SIMI.CLEAR) + SIMI.CLEAR_FREE, 6.5, {subj:"x", S:wrongS, freed:true});
      }
      if (revealed && rnd() < 0.6) { E(9, "react", VD.react[vCun ? "cunning" : "force"], 5, {subj:"x"}); L(9, "D", "убийца понимает, что раскрыт, и отвечает"); }
      if (last) vStep(9, last, revealed ? 1 : 0.5);
    }
    if (si === 8 && mid[1]) vStep(8, mid[1], 0.4 + plot * 0.04);
    if (arc === "fell" && si >= 8 && (((S.saves || []).length) || rnd() < 0.2 + chars * 0.05 + (flags.has("argued") ? 0.25 : 0))){ arc = "beat"; const C = comps.find(c => c.leftSi && c !== mole) || cAt(si); st.curC = C || null;
      const T = SIMF_STRIKE[flaw], gone = C && C.dieSi && C.dieSi <= si; E(si, "beat", flaw === "distrust" && !C ? T.beat0 : gone ? SIMF_TXT.beatGone.replace("{CG}", C.f.g) : T.beat, 8, {subj:"H", C}); if (flaw === "distrust" && C) C.backSi = si; L(si, "H", `побеждает свою слабость «${flaw}»`); }
    (S.dies || []).forEach(id => { if (si === strikeSi && !vCun) return; const c = comps.find(x => x.id === id); if (c){ c.dieSi = si; L(si, "H", `гибнет ${c.f.n}`); E(si, "death", "В одной из ночных перестрелок погибает " + c.f.n + ".", 9, {subj:"x", C:c}); } });
  }

  // 4) развязка
  const endK = inp.end, out = endK === "win" ? "win" : endK === "open" ? "open" : endK === "both" ? "both" : endK === "cut" ? "cut" : "lose";
  const nClues = ["OBJ","PHYS","WIT"].filter(c => found[c]).length, proof = !!found.PROOF;
  L(10, "W", `Перед развязкой: улик ${nClues}/3${proof ? " + доказательство" : ""}, убийца ${revealed ? "назван" : "не назван"}, ${wrongS ? "за решёткой невиновный (" + SIMI.CRIME[wrongS].full.n + ")" : "невиновных не сажали"}, слабость: ${arc || "не проверялась"}. Исход боя: ${endK}.`);
  let freed = ev.some(e => e.kind === "cleared" && e.freed);
  if (out !== "cut"){
    const fin = [], fP = (p, t, o) => fin.push([t, p, o || {}]);
    let lateRev = false;
    if (revealed) fP(10, pick(SIMI.MEET.rev));
    else if (out === "win" && plot <= 4 && nClues === 0 && rnd() < 0.75){ st.deus = true; lateRev = true; fP(10, pick(SIMI.MEET.deus), {reveal:true}); L(10, "D", "дыра сюжета: убийца признаётся сам, без единой улики"); }
    else if (out === "lose" && rnd() < 0.5){ fP(10, pick(SIMI.MEET.dark)); }
    else { lateRev = true; fP(10, pick(SIMI.MEET.late), {reveal:true}); L(10, "H", "убийца назван только на крыше: поздно, без поворота"); }
    const named = revealed || lateRev;
    if (moleMM && named && mole && ev.some(e => e.kind === "twist" && e.tw === "mole")){ st.curC = mole; st.mmBoss = true; const sv = st.vRev; st.vRev = true; st.vNamed = true;
      fin.length = 0; fP(10, fill(pick(SIMI.MOLE_MM_B)), {C:mole}); { const mt = pick(SIMI.MEET.mm); fP(10, wrongS && !freed && out !== "win" ? SIMI.MEET.mm[1] : mt, {C:mole}); } st.vRev = sv; L(10, "H", `кукловод: всё придумал ${mole.f.n}, на крыше сыщик сходится с ним`); }
    if (!st.mmBoss && named && mole && ev.some(e => e.kind === "twist" && e.tw === "mole")){ st.curC = mole; fP(9.4, pick(SIMI.MOLE_SIDE), {C:mole}); L(10, "H", `крот ${mole.f.n} на крыше на стороне убийцы`); }
    const whyC = VG.why.charAt(0).toUpperCase() + VG.why.slice(1) + ".";
    let monoK = "нет";
    if (named && !st.mmBoss && chars >= 4 && rnd() < 0.15 + dl * 0.07){ motive = true;
      if (dl >= 7){ monoK = "цитата"; st.monoI = fin.length; fP(8.5, VG.quote); }
      else if (dl >= 4){ monoK = "пересказ"; st.monoI = fin.length; fP(6, pick(["На краю крыши {V} говорит, зачем всё это было. ", "Только теперь {H} узнаёт, зачем всё это было нужно {V.d}. "]) + whyC); }
      else { monoK = "по бумажке"; st.monoI = fin.length; fP(6, "На краю крыши {V} долго и подробно объясняет, как всё устроил{v:|а}. " + whyC); } }
    st.mono = monoK;
    const FL = {pride:"{V} дразнит {H.a}, и {H}, как всегда, лезет вперёд {h:один|одна}.", distrust:"{H} не верит даже тем, кто пришёл помочь, и остаётся {h:один|одна}.", temper:"{V} доводит {H.a} до ярости, и {H} перестаёт думать.", past:"{V} напоминает {H.d} " + HD.past + ", и у {H.g} опускаются руки."};
    const FB = {pride:"На этот раз {H} не лезет на рожон и ждёт своего мига.", temper:"{V} пытается вывести {H.a} из себя, но {H} только закуривает.", past:"{V} напоминает {H.d} " + HD.past + ", но {H} больше этого не стыдится.", distrust:"В решающий миг {H} впервые доверяет тем, кто рядом."};
    if (named){
      if (out !== "win" && arc === "fell") fP(8, FL[flaw]);
      if (!arc){ if (rnd() < (out === "win" ? 0.3 + chars * 0.05 : 0.15 + chars * 0.05) + (flags.has("argued") ? 0.2 : 0)){ arc = "beat"; beatIdx = fin.length; fP(8, FB[flaw]); } else { arc = "fell"; fP(8, FL[flaw]); } L(10, "H", "слабость проверяется на крыше: " + arc); }
    }
    if (out === "win" && !st.deus) fP(proof ? 9 : 8, st.mmBoss ? (proof ? SIMI.MM_PROOF : SIMI.NOPROOF) : proof ? W.use : SIMI.NOPROOF);
    else if (out === "lose" && named && !st.mmBoss) fP(8, proof ? "И всё же доказательства у {H.g} есть, а суда не будет." : W.miss);
    const wrongStays = wrongS && !freed;
    if (out === "win" && wrongStays){ st.curS = wrongS; fP(7.5, "Утром {S.a} выпускают, и комиссар даже извиняется.", {S:wrongS}); }
    if ((out === "open" || out === "both") && wrongStays){ st.curS = wrongS; st.wrongman = true; fP(9.2, "А {S.n} так и сидит за чужое убийство.", {S:wrongS}); }
    if (out === "lose" && wrongStays){ st.curS = wrongS; fP(10, named ? SIMI.RES.wrongV : SIMI.RES.wrong, {S:wrongS}); st.wrongman = true; }
    else fP(10, out === "win" ? pick(SIMI.RES.win) : pick(SIMI.RES[out]));
    if (out === "win" && !st.deus){ const FW = SIMF_FATE.w[ha] || {kill:1, spare:1, jail:1, yield:1}, vy = SIMF_FATE.vYield[va] || 1;
      const fk = wpick(["kill","spare","jail","yield"], k => k === "spare" ? FW.spare * (motive ? 0.6 : 0.1) : k === "yield" ? (motive ? FW.yield * vy * 1.3 : 0) : k === "jail" ? FW.jail * (proof ? 1.6 : 0.5) : FW.kill);
      st.fate = fk; fP(9.6, fk === "kill" ? pick(SIMI.FALL) : pick(SIMF_FATE.t[fk === "spare" && !motive ? "spare0" : fk]));
      if ((fk === "spare" || fk === "yield") && motive && st.monoI != null) fin[st.monoI][1] = 9.7;
      L(10, "H", `судьба убийцы: ${({kill:"срывается с крыши", spare:"отпущен", jail:"арестован", yield:"признаётся сам"})[fk]}`); }
    const dead = comps.find(c => c.dieSi >= 9);
    if (dead && !ev.some(e => e.kind === "death" && e.C === dead)) fP(7, "Только " + dead.f.n + " до конца не доживает.");
    if (out === "lose" && named && !wrongStays && !st.mmBoss) fP(5, VG.done);
    const cntS = t => (t.replace(/«[^»]*»/g, "Q").match(/[.!?…](\s|$)/g) || [1]).length; let room = 3 + (monoK === "цитата" ? 1 : 0) + (st.fate ? 1 : 0) + (mole ? 1 : 0); const keepF = new Set();
    fin.map((x, i) => [x, i]).sort((a, b) => b[0][1] - a[0][1] || a[1] - b[1]).forEach(([x, i]) => { const c = cntS(x[0]); if (x[1] >= 10 || c <= room){ keepF.add(i); room -= c; } });
    if (!fin.some((x, i) => keepF.has(i) && (x[1] === 6 || x[1] === 8.5))) motive = false; if (!motive && monoK !== "нет") st.mono = monoK + ", но в финал не влез";
    if (beatIdx >= 0 && !keepF.has(beatIdx)) arc = "скрыта";
    const FF = fin.filter((x, i) => keepF.has(i));
    E(10, "finale", FF.map(x => x[0]).join(" "), 99, {mm:!!st.mmBoss, subj:"x", ok:out === "win", reveal:lateRev, S:wrongS && !freed ? wrongS : null, C:(FF.find(x => x[2].C) || [0, 0, {}])[2].C || null});
    if (lateRev) revealed = true;
    L(10, "H", `развязка: ${out}${proof ? ", доказательство сработало" : ""}${st.wrongman ? ", невиновный остаётся за решёткой" : ""}`);
    if (out !== "both"){ const ek = out === "win" ? "win" : out === "open" ? "open" : "lose";
      if (st.wrongman && rnd() < 0.6) E(11, "epi", SIMI.EPI_WRONG, 99, {subj:"H", S:wrongS}); else E(11, "epi", HD.end[ek], 99, {subj:"H"}); }
  } else { E(cut, "cut", "На этом рукопись обрывается.", 99, {subj:"x"}); L(cut, "W", "рукопись оборвана"); }

  // 5) синопсис: расследование глазами сыщика
  const fixed = ev.filter(e => e.sal >= 99), midE = ev.filter(e => e.sal < 99);
  const PRI = e => e.kind === "twist" ? 11 : e.kind === "accuse" ? 10 : e.kind === "strike" ? 9 : e.kind === "hstep" ? (e.ok ? (e.cond === "TRAP" ? 9.5 : e.cond === "PROOF" ? 8.5 : 8) : 3) + (e.rare ? 0.3 + cr * 0.05 : 0)
    : e.kind === "body2" ? 8.5 : e.kind === "false" ? 8 : e.kind === "doubt" ? 8 : e.kind === "beat" ? 8 : e.kind === "argue" ? 7.5 : e.kind === "cleared" ? 7 : e.kind === "death" ? 7 : e.kind === "lie" ? 6.5
    : e.kind === "link" ? 8.8 : e.kind === "motive" ? 6 : e.kind === "mtrace" ? 5 : e.kind === "vtrace" ? (e.sal >= 8 ? 5 : 3) : e.kind === "sign" ? 3.5 : e.kind === "react" ? 3 : e.kind === "join" ? 2.5 : 1;
  const CAP = 5, keep = new Set(), nS = e => (e.text.replace(/«[^»]*»/g, "Q").match(/[.!?…](\s|$)/g) || [1]).length;
  const add = e => { if (!e || keep.has(e)) return; keep.add(e);
    if (e.kind === "twist") (e.src || []).forEach(x => keep.add(x));
    if (e.kind === "accuse"){ const f = midE.find(x => x.kind === "false"); if (f) keep.add(f); else { const l = midE.find(x => x.kind === "lie"); if (l) keep.add(l); } const c = midE.find(x => x.kind === "cleared"); if (c) keep.add(c); }
    if (e.kind === "cleared" && !e.freed){ const l = midE.find(x => x.kind === "lie"); if (l) keep.add(l); }
    if (e.kind === "body2"){ const w = midE.find(x => x.kind === "hstep" && x.ok && x.cond === "WIT"); if (w) keep.add(w); }
    if (e.kind === "death" || e.deathMarked){ const j = midE.find(x => x.kind === "join" && x.C === e.C); if (j) keep.add(j); } };
  midE.slice().sort((a, b) => PRI(b) - PRI(a) || a.si - b.si).forEach(e => { if (keep.size < CAP) add(e); });
  // поворот без показанного следа — слабый Сюжет; сильный Сюжет всегда держит улику, которая щёлкнет
  if (plot <= 3){ const dg = midE.find(e => e.kind === "vtrace" && !e.last && !midE.some(x => x.kind === "twist" && (x.src || []).includes(e))); if (dg) keep.add(dg); }
  midE.filter(e => keep.has(e) && e.kind === "strike").forEach(e => { const b = midE.find(x => x.kind === "beat"); if (b) keep.add(b); });
  // доказательство, которое сработает в финале, должно появиться заранее
  const lkE = midE.find(e => e.kind === "link"); if (lkE){ keep.add(lkE); lkE.must = true; }
  const prE = midE.find(e => e.kind === "hstep" && e.cond === "PROOF" && e.ok); if (prE && out === "win") { keep.add(prE); prE.must = true; }
  let seq = ev.filter(e => fixed.includes(e) || keep.has(e)).sort((a, b) => a.si - b.si || ev.indexOf(a) - ev.indexOf(b));
  { const linked = () => { const s2 = new Set(); seq.forEach(e => { if (e.kind === "twist") (e.src || []).forEach(x => s2.add(x)); if (e.kind === "accuse"){ seq.filter(x => x.kind === "false" || x.kind === "cleared").forEach(x => s2.add(x)); } if (e.kind === "body2") seq.filter(x => x.kind === "hstep" && x.cond === "WIT" && x.ok).forEach(x => s2.add(x)); }); return s2; };
    const tot = () => seq.reduce((a, e) => a + nS(e), 0); let guard = 24;
    while (tot() > (sty >= 9 ? 14 : 15) && guard--){ const lk = linked(); const mt = seq.filter(x => x.kind === "mtrace"); mt.slice(1).forEach(x => lk.delete(x)); seq.filter(x => x.kind === "cleared" && !x.freed).forEach(x => lk.delete(x)); const mids = seq.filter(e => e.sal < 99 && !lk.has(e) && !e.must && !["twist","accuse"].includes(e.kind) && !(plot <= 3 && e.kind === "vtrace")); if (mids.length <= 1) break; const lo = mids.reduce((a, e) => PRI(e) < PRI(a) || (PRI(e) === PRI(a) && e.si > a.si) ? e : a, mids[0]); seq.splice(seq.indexOf(lo), 1); keep.delete(lo); } }
  // ложь без объяснения не оставляем висеть, если объяснение было, но не влезло
  if (seq.some(e => e.kind === "lie") && !seq.some(e => e.kind === "cleared") && ev.some(e => e.kind === "cleared") && !seq.some(e => e.kind === "accuse" && e.S === sLie)) seq = seq.filter(e => e.kind !== "lie");
  const out2 = []; let prevH = false, prev = null;
  const NAMES = [HD.f.n, VD.f.n, HD.full, VX.f.n, VX.full.n, WIT.f.n, ...ids.map(k => SIMI.CRIME[k].full.n), ...ids.map(k => SIMF_VILLAINS[k].f.n)].map(x => x.split(" ")[0]);
  const lc = t => NAMES.some(n => t.startsWith(n)) ? t : t.charAt(0).toLowerCase() + t.slice(1);
  seq.forEach((e, i) => {
    st.vAsC = !!e.mm; let t = e.text;
    if (e.kind === "start") t = t + " " + pick({pride:["Беда в том, что {hp} слишком горд{h:|а}, чтобы просить о помощи.", "Просить о помощи {hp} не умеет и не хочет."], distrust:["{hP} никому не верит, даже тем, кто рядом.", "Доверять людям {hp} разучил{h:ся|ась} давно."], temper:["{hP} вспыльчив{h:|а}, сначала бьёт и только потом думает.", "Характер у {hgn} горячий, и {hp} сам{h:|а} это знает."], past:["{hP} так и не простил{h:|а} себе одну старую историю.", "Одну старую историю {hp} до сих пор вспоминает по ночам."]}[flaw]);
    if (e.kind === "twist" && e.tw === "click") t = t.replace("{CLICK}", lc(e.click));
    if (e.kind === "twist" && e.tw === "trace" && /^Оказывается, /.test(t)){ const o = pick(["Оказывается, ", "Только теперь {H} понимает, что ", "И тут становится ясно, что "]); t = o + t.slice(13); }
    if (prevH && /^\{H\} /.test(t) && rnd() < (sty <= 2 ? 0 : 0.6)) t = t.replace(/^\{H\} /, "{hP} ");
    st.curC = e.C || st.curC; st.curS = e.S || null;
    if (e.reveal && e.kind !== "finale") st.vRev = true;
    if (e.kind === "finale" && e.reveal){ // имя звучит внутри финала: всё, что после первой фразы, уже с именем
      st.vAsC = !!e.mm;
      const parts = t.split(/(?<=[.!?…])\s+/); let f0 = fill(parts[0]); st.vRev = true; t = null; out2.push((f0 + " " + fill(parts.slice(1).join(" "))).trim().replace(/^./, x => x.toUpperCase())); st.vAsC = false; prevH = false; prev = e; return; }
    let f = fill(t); if (st.vRev && Object.values(CR.full).some(x => typeof x === "string" && x.length > 3 && f.includes(x))) st.vNamed = true;
    if (e.kind === "hstep" && e.ok && e.retry && prev && prev.kind === "hstep" && !prev.ok && prev.cond === e.cond) f = (/^\{H\} /.test(t) ? pick(["Тогда ", "Со второй попытки "]) : "Тогда ") + lc(f);
    else if (e.kind === "hstep" && e.ok && prev && prev.kind === "goal" && /^\{H\} /.test(t) && rnd() < 0.4) f = "Для начала " + lc(f);
    else if (e.kind === "strike" && prev && prev.kind === "hstep" && prev.ok && !/, но /.test(f)) f = pick(["Но ", "И тут "]) + lc(f);
    else if (e.kind === "cleared" && prev && prev.kind === "twist" && rnd() < 0.5) f = "А заодно " + lc(f);
    out2.push(f.replace(/^./, x => x.toUpperCase()));
    prevH = e.subj === "H" || /^(Он|Она) /.test(f); prev = e;
  });
  // голос Стиля — общий механизм, новые события сводятся к ближайшим ключам
  let voice = "ровный";
  const ST = SIMF_STYLE, KMAP = {accuse:"fail", doubt:"beat", cleared:"twist", body2:"death", mtrace:"vtrace", lie:"vtrace", false:"vtrace", suspects:"hook", found:"hook", link:"vtrace", sign:"vtrace", motive:"twist"};
  const fkOf = e => e.kind === "finale" ? (out === "win" ? "win" : out === "open" ? "open" : "lose") : e.kind === "hstep" ? (e.ok ? "hstep" : "fail") : KMAP[e.kind] || e.kind;
  if (sty <= 4){ voice = simfBadVoice(out2, seq, sty <= 2 ? "awful" : "bad", rnd, pick, fill, {lc, fkOf, names:NAMES}); }
  else if (sty >= 7){ voice = sty >= 9 ? "горькая ирония, забегания вперёд" : "ирония вполсилы";
    const maxA = sty >= 10 ? 3 : sty >= 9 ? 2 : 1, maxP = sty >= 9 ? 1 : 2, adds = [], usedV = new Set(), fresh = Lx => Lx && Lx.some(x => !usedV.has(x)), pickU = Lx => { const v = pick(Lx.filter(x => !usedV.has(x))); usedV.add(v); return v; }; let nA = 0, nP = 0;
    st.vRev = false; st.vNamed = true;
    seq.forEach((e, i) => { if (e.reveal) st.vRev = true; if (e.res) return; const fk = fkOf(e);
      if (nA < maxA && fresh(ST.aside[fk]) && !(e.kind === "strike" && !vCun) && rnd() < 0.5){ adds.push([i, fill(pickU(ST.aside[fk]))]); nA++; }
      else if (nP < maxP && fresh(ST.punch[fk]) && rnd() < 0.5){ adds.push([i, pickU(ST.punch[fk])]); nP++; } });
    adds.forEach(([i, t]) => { out2[i] += " " + t; });
    if (sty >= 8){ const j = out2.findIndex((t, i) => i >= 2 && t.startsWith(HD.f.n + " ")); if (j >= 0) out2[j] = (HD.f.gen === "f" ? "Наша героиня " : "Наш герой ") + out2[j].slice(HD.f.n.length + 1); } }
  if (sty >= 5) out2.forEach((t, i) => { out2[i] = (t.charAt(0).toUpperCase() + t.slice(1)).replace(/([.!?…] )([а-яё])/g, (m, x, y) => x + y.toUpperCase()); });
  st.vAsC = false;
  const syn = out2.join(" ").replace(/\s+/g, " ").replace(/\.\./g, ".");
  st.vRev = true;
  const lines2 = log.map(x => `[${x.si} ${SN[x.si]}] ${({H:"СЫЩИК", V:"УБИЙЦА", D:"РЕЖИССЁР", W:"МИР"})[x.who]} · ${fill(x.t)}`);

  // события для перков
  const shown = k => seq.some(e => e.kind === k), offc = log.filter(x => /не по характеру/.test(x.t)).length, dead = comps.filter(c => c.dieSi), pe = [];
  const twE = seq.find(e => e.kind === "twist"), twSrcShown = twE && (twE.src || []).some(x => seq.includes(x) && seq.indexOf(x) < seq.indexOf(twE));
  if (twE && twSrcShown) pe.push("gun");
  if (twE && twE.tw === "mole"){ if ((twE.src || []).filter(x => seq.includes(x)).length >= 1 && !twE.cheat) pe.push("mole"); else pe.push("cheat"); }
  if ((shown("false") || shown("lie") || shown("accuse")) && (shown("cleared") || shown("doubt"))) pe.push("herring");
  if (st.wrongman && seq.some(e => e.kind === "finale")) pe.push("wrongman");
  if (arc === "beat" && (shown("beat") || beatIdx >= 0)) pe.push("arc");
  if (shown("strike") && vCun && log.some(x => x.who === "D" && /поддался/.test(x.t))) pe.push("sore");
  if (offc >= 2) pe.push("offchar");
  if (motive) pe.push("vmono");
  if (out === "win" && seq.some(e => e.kind === "finale" && e.text.includes(W.use))) pe.push("payoff");
  if (out === "lose" && proof) pe.push("nouse");
  if (seq.some(e => (e.kind === "hstep" && e.ok && /\{C/.test(e.text)) || (e.kind === "beat" && e.C && e.C.backSi < 99))) pe.push("compmem");
  const rareN = seq.filter(e => e.kind === "hstep" && e.rare).length, argued = shown("argue");
  if (rareN >= 2 || (rareN && cr >= 6)) pe.push("fresh"); else if (cr <= 3 && !rareN) pe.push("trodden");
  if (st.deus) pe.push("deus");
  const dangles = seq.filter(e => (e.kind === "vtrace" && !e.last && !seq.some(x => x.kind === "twist" && (x.src || []).includes(e))) || (e.kind === "lie" && !shown("cleared") && !st.wrongman) || (e.kind === "accuse" && !shown("cleared") && !st.wrongman && !(out === "win" && wrongS && !freed))).length;
  if (dangles) pe.push("dangle");
  if (argued) pe.push("argue");
  if (motive && st.mono === "по бумажке"){ pe.splice(pe.indexOf("vmono"), 1); pe.push("mono"); }
  L(11, "W", "События для перков: " + (pe.join(", ") || "нет"));
  const has = k => pe.includes(k) ? 1 : 0;
  const score = 3 * nClues + 2 * (proof ? 1 : 0) + 2 * has("gun") + 1.5 * has("payoff") + 1.5 * has("arc") + 1.5 * has("herring") + 1.5 * has("mole") + 0.7 * (twE ? 1 : 0) + 0.5 * (shown("strike") ? 1 : 0) + 0.5 * argued
    - 1.5 * dangles - 1 * has("nouse") - 0.6 * has("offchar") - 2.5 * has("deus") - 2 * has("cheat");
  const pipe = [`Персонажи ${chars}: ${SIMF_ARCH[ha].name} и ${SIMF_ARCH[va].name} ${offc === 0 ? "держатся своего характера крепко" : offc <= 2 ? "держатся характера с отступлениями" : "то и дело выходят из характера"} (поступков не по характеру: ${offc}), слабость сыщика: ${({fell:"поддался", resist:"устоял", beat:"победил"})[arc] || "не показана"}`,
    `Креативность ${cr}: редкие ходы с шансом ${Math.round(rareP * 100)}%, в истории их ${rareN}${mole ? `; крот: ${mole.f.n}${moleMM ? ", он же кукловод" : ""}` : ""}`,
    `Сюжет ${plot}: улик ${nClues}/3${proof ? " + доказательство" : ""}, поворот ${twE ? ({mole:"через крота", click:"щёлкнувшая улика", trace:"скрытый ход убийцы"})[twE.tw] + (twSrcShown ? ", след показан заранее" : ", следа заранее не было") : "не случился"}, связность ${score.toFixed(1)}${st.deus ? ", дыра: признание с неба" : ""}${dangles ? ", повисших линий: " + dangles : ""}`,
    `Диалоги ${dl}: монолог убийцы: ${st.mono || "нет"}, разговор начистоту: ${argued ? "да" : "нет"}`,
    `Стиль ${sty}: голос ${voice}`];
  const shape = out === "cut" ? "оборванная книга" : out === "open" ? "правда без доказательств" : out === "win" ? (dead.length ? "раскрыто ценой" : arc === "fell" ? "горькое раскрытие" : "чистое раскрытие") : st.wrongman ? "посадили не того" : arc === "beat" ? "светлое поражение" : "убийца ушёл";
  const beats = seq.map((e, i) => ({si:e.si, kind:e.kind, ok:e.ok, cond:e.cond, rare:!!e.rare, res:e.res, comp:e.C ? e.C.f.n : null, text:out2[i], tw:e.tw || null, sus:e.S || null, mm:!!e.mm,
    dangle:(e.kind === "vtrace" && !e.last && !seq.some(x => x.kind === "twist" && (x.src || []).includes(e))) || (e.kind === "lie" && !shown("cleared") && !st.wrongman), last:!!e.last}));
  return {syn, log:lines2, ev:pe, shape, beats, card:{want:(kind === "frame" ? "снять с себя подозрение и найти, кто убил " : "найти, кто убил ") + VX.f.a, goal:VG.aim, why:VG.why, weak:proof ? W.secret : "", thread:proof ? W.has : ""},
    meta:{fate:st.fate || null, voice, ha, va, vCun, gk, goal:kind === "frame" ? "clear" : "solve", hook:kind, vic:VX.type, victim:VX.full.n, flaw, wk, arc, hDone:nClues, vDone:vDone.size, score, pipe, deus:!!st.deus, aim:VG.aim, why:VG.why, mole:mole ? mole.id : null, mm:moleMM, mmBoss:!!st.mmBoss, wrong:st.wrongman ? wrongS : null, revealed}};
}

// подключение: режиссёр (simDirect) зовёт simFantasy по имени; для Детектива подменяем вызов, ядро Фэнтези не трогаем
const _simFantasyCore = simFantasy;
simFantasy = function(inp){ return SIMG_CUR === "detective" && SIMI.CRIME[inp.villain] ? simDetective(inp) : _simFantasyCore(inp); };
// названия этапов на ленте и в логе — свои у Детектива
const SIMF_STAGE_FAN = SIMF_STAGE_NAMES.slice();
let STAGES_FAN = null;
const _simUseGenreCore = simUseGenre;
simUseGenre = function(g){ const was = SIMG_CUR, r = _simUseGenreCore(g);
  if (r && was !== SIMG_CUR){ const D = SIMG_CUR === "detective";
    SIMF_STAGE_NAMES.splice(0, 12, ...(D ? SIMI.STAGES.map(x => x[0]) : SIMF_STAGE_FAN));
    if (typeof ACT_NAMES !== "undefined") ACT_NAMES[1] = D ? "Расследование" : "Испытания";
    if (typeof STAGES !== "undefined"){ if (!STAGES_FAN) STAGES_FAN = STAGES.map(x => [x.name, x.short]); STAGES.forEach((x, i) => { const n = D ? SIMI.STAGES[i] : STAGES_FAN[i]; if (!n) return; x.name = n[0]; x.short = n[1]; }); /* v171: в бою e2 этапов может быть 15 */ } }
  return r; };

// v63: подключение симуляции к синопсису. Пока только Фэнтези; остальные жанры идут старым движком.
const SIM_ON = g => !!SIMG[g] && simUseGenre(g); // v97: жанр с пакетом идёт новым движком
const SIM_DIRECTOR_N = 300; // v66: режиссёр истории (Сюжет) перебирает столько вариантов на одном бою
function simRun(f){
  const B = ui.book, max = B.max || f.hero.maxHp, FLM = {reckless:"temper", stubborn:"pride", greed:"distrust", naive:"past"};
  const stages = B.stages.filter(s => !s.dropped && !s.cut).map(s => { const ex = s.ex || [], ids = k => ex.filter(x => x.k === k).map(x => x.c.id);
    return {si:s.si, fight:s.type === "minion" || s.type === "meet", win:s.type === "meet" ? s.hmin / max > 0.3 : s.res === "down", low:s.hmin / max < 0.3, joins:ids("join"), dies:ids("die"), saves:ids("save")}; });
  const comps = f.comps.map(c => { const j = stages.find(s => s.joins.includes(c.id)), w = String(BOOK_NOUNS.ru["comp-" + f.setup.genre + "-" + c.id] || c.name).split("|");
    return {id:c.id, joinSi:j ? j.si : (c.si || 3), f:{n:w[0], g:w[1] || w[0], d:w[2] || w[0], a:w[3] || w[0], i:w[4] || w[0]}, gen:w[5] || "m"}; });
  const fl = B.plan && B.plan.flaw;
  return simDirect({n:SIM_DIRECTOR_N, hero:f.setup.protag, villain:f.setup.antag, seed:B.seed, skills:f.setup.skills, end:f.end, cutAt:f.cutAt, flaw:(ui.pre && ui.pre.key === simPreKey() && ui.pre.flaw) || FLM[fl] || fl, stages, comps, ha:ui.pre && ui.pre.key === simPreKey() ? ui.pre.ha : null, va:ui.pre && ui.pre.key === simPreKey() ? ui.pre.va : null, startI:ui.pre && ui.pre.key === simPreKey() ? ui.pre.startI : null});
}
// v64: перки из событий симуляции (перки качества от пар навыков остаются как были)
function simPerkDefs(){
  Object.assign(PERKS, {gun:["Чеховское ружьё", 3, 2, "Поворот объясняет след, который герой видел раньше: деталь из начала выстрелила."],
    sore:["Удар в больное", 2, 3, "Злодей бьёт точно в слабость героя, и это видно по поступкам."],
    payoff:["Средство сработало", 2, 2, "Найденное в середине книги решает финал."]});
  Object.assign(TROPES, {offchar:{g:["Неожиданный поступок", 2, 1, "Герой действует не по своему характеру, и это работает как открытие."], b:["Не в характере", -3, -2, "Герой то и дело поступает так, как ему не свойственно."]}});
  Object.assign(PERKS, {fresh:["Свежий ход", 2, 2, "Герой делает то, чего от жанра не ждёшь: ход из его собственной биографии или попутчика."],
    trodden:["Проторённая дорога", -2, -1, "Каждый шаг героя читатель угадывает за страницу."],
    argue:["Спор у костра", 2, 3, "Попутчик говорит герою в лицо о его слабости, и это меняет финал."],
    mono:["Монолог по бумажке", -2, -2, "Злодей перед боем зачитывает свой план, как доклад."]});
  Object.assign(EVENT_PAIR, {gun:"invent", sore:"psych", payoff:"invent", offchar:"types", compmem:"types", fresh:"invent", trodden:"invent", argue:"ear", mono:"wit"});
}
// v66: какой этап конвейера навыков отвечает за событие перка
const SIM_STAGE = {arc:"Персонажи", sore:"Персонажи", offchar:"Персонажи", revenge:"Персонажи", mentor:"Персонажи",
  fresh:"Креативность", trodden:"Креативность", compmem:"Креативность",
  gun:"Сюжет", payoff:"Сюжет", nouse:"Сюжет", deus:"Сюжет", dangle:"Сюжет",
  vmono:"Диалоги", argue:"Диалоги", mono:"Диалоги"};

