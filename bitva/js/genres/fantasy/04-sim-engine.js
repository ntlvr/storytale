/* ===== v63: движок-симуляция «два плана» — Фэнтези ===== */
// Вход: {hero, villain, flaw, skills, seed, stages:[{si, fight, win, low, joins, dies, saves}], end, cutAt, comps:[{id, forms}]}
// Выход: {log:[строки], syn:"синопсис", meta}
const SIMF_STAGE_NAMES = ["Обычный мир","Зов","Отказ","Наставник","Порог","Испытания","Подход","Испытание","Награда","Дорога","Финал","Эликсир"];
const SIMF_EARLIEST = {ENTER:8, MEANS:6};
// v88: желания героя живут в данных (SIMF_DESIRE), здесь только выжимка
const SIMF_GOALS = {}, SIMF_GOAL_NAME = {}; for (const k in SIMF_DESIRE){ SIMF_GOALS[k] = SIMF_DESIRE[k].conds; SIMF_GOAL_NAME[k] = SIMF_DESIRE[k].name; }
const SIMF_COND_NAME = {FIND:"найти логово", ENTER:"проникнуть внутрь", ARMY:"собрать защитников", WEAK:"узнать слабость", MEANS:"добыть средство",
  PRICE:"собрать выкуп", INSIDE:"найти своего человека внутри", ALLY:"найти союзника", PROOF:"добыть доказательства", ROAD:"найти дорогу через горы", PEOPLE:"уговорить людей уйти", PLAN:"разгадать замысел злодея", LEGACY:"разобрать дело старшего"};

function simFantasy(inp){
  let s = (inp.seed >>> 0) || 1; const rnd = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const pick = a => a[Math.floor(rnd() * a.length)];
  const wpick = (items, wf) => { const ws = items.map(wf), sum = ws.reduce((a, b) => a + b, 0); let r = rnd() * sum; for (let i = 0; i < items.length; i++){ r -= ws[i]; if (r <= 0) return items[i]; } return items[items.length - 1]; };
  const HD = SIMF_HEROES[inp.hero], VD = SIMF_VILLAINS[inp.villain], sk = inp.skills || {}, chars = sk.chars || 5, plot = sk.plot || 5, cr = sk.creativity || 5, dl = sk.dialog || 5, sty = sk.style || 5;
  const rareP = Math.max(0.05, Math.min(1, (cr - 2) / 6)), isRare = x => !!(x.sig || x.need === "comp" || (x.tags || []).includes("sacrifice"));
  const log = [], L = (si, who, t) => log.push({si, who, t});
  const cut = inp.end === "cut" ? inp.cutAt : 99, alive = si => si <= cut;
  const stg = si => (inp.stages || []).find(x => x.si === si) || {si};

  // 1) архетипы. Навык Персонажи — насколько последовательно персонаж держится своего архетипа
  // v67: архетипы могут прийти готовыми (их бросают на карточках героя и злодея до начала истории)
  const ha = inp.ha && HD.arch.includes(inp.ha) ? inp.ha : wpick(HD.arch, a => 3 - HD.arch.indexOf(a) * 0.4), va = inp.va && VD.arch.includes(inp.va) ? inp.va : wpick(VD.arch, a => 3 - VD.arch.indexOf(a) * 0.5);
  const HW = SIMF_ARCH[ha].w, VW = SIMF_ARCH[va].w, kK = 0.3 + chars * 0.25;
  const vCun = VW.cunning * VD.cunW > VW.force ? true : VW.cunning * VD.cunW < VW.force ? false : rnd() < 0.5;
  const fit = (tags, W) => tags.reduce((a, t) => a + (W[t] || 1), 0) / tags.length;
  L(0, "W", `Архетип героя: ${SIMF_ARCH[ha].name}. Архетип злодея: ${SIMF_ARCH[va].name} (${vCun ? "хитрый, бьёт в слабость" : "прямой, давит силой"}). Последовательность характеров: ${chars}/10.`);

  // 2) цель злодея из библии, его план и крючок истории
  const gk = wpick(Object.keys(VD.goals), k => VD.goals[k].arch ? VD.goals[k].arch[va] || 0 : 0.3), VG = VD.goals[gk];
  const flaw = inp.flaw && SIMF_STRIKE[inp.flaw] ? inp.flaw : pick(Object.keys(SIMF_STRIKE));
  const takeC = VG.conds.find(c => c.take), hook = takeC && rnd() < 0.5 ? "take" : "raid";
  const goal = wpick(Object.keys(SIMF_DESIRE).filter(k => SIMF_DESIRE[k].hook === hook), g => (SIMF_GOALW[ha] || {})[g] || 0), DS = SIMF_DESIRE[goal];
  const wk = pick(Object.keys(VD.weak)), W = VD.weak[wk];
  L(0, "V", `Цель злодея: ${VG.aim} (${gk}). Почему: ${VG.why}. План: ${VG.conds.map(c => c.c).join(" → ")}.`);
  L(0, "H", `Слабость героя: ${flaw}. Уязвимость злодея: ${wk}.`);

  // общий шаблонизатор
  const comps = inp.comps || [], cAt = si => comps.find(c => c.joinSi <= si && !(c.dieSi < si) && !(c.leftSi <= si && !(c.backSi <= si)));
  const st = {vNamed:false, curC:null};
  const forms = (o, c) => o ? (c ? o[c] : o.n) : "";
  const fill = (t, extra) => {
    const C = st.curC || cAt(99) || comps[0];
    t = t.replace(/\{(\w+)\}/g, (m, k) => k === "KREL" ? HD.close.rel : k === "PAST" ? HD.past : k === "AIM" ? VG.aim : m);
    return t.replace(/\{([A-Za-z]+1?)(?:\.(\w+))?\}|\{([hkcev]):([^|}]*)\|([^}]*)\}/g, (m, k, c, gk2, a, b) => {
      if (gk2){ const g = gk2 === "h" ? HD.f.gen : gk2 === "k" ? HD.close.f.gen : gk2 === "e" ? HD.elder.f.gen : gk2 === "v" ? VD.f.gen : C ? C.gen : "m"; return g === "f" ? b : a; }
      const hf = HD.f.gen === "f";
      switch (k){
        case "HF": return HD.full; case "H": return forms(HD.f, c);
        case "V": if (c === "p") return VD.f.gen === "f" ? VD.f.n : VD.f.n + "е"; if (!st.vNamed && (!c || c === "n")){ st.vNamed = true; return VD.full; } st.vNamed = true; return forms(VD.f, c);
        case "K": return forms(HD.close.f, c); case "KF": return forms(HD.close.full, c);
        case "E": return forms(HD.elder.f, c); case "EF": return forms(HD.elder.full, c);
        case "M": return forms(VD.M, c); case "M1": return VD.M1[c || "a"]; case "L": return forms(VD.L, c);
        case "W": return W.secret; case "Wcap": return W.secret.charAt(0).toUpperCase() + W.secret.slice(1);
        case "C": return C ? forms(C.f, c) : "";
        case "hp": return hf ? "она" : "он"; case "hP": return hf ? "Она" : "Он"; case "ha": case "hg": return hf ? "её" : "его"; case "hd": return hf ? "ей" : "ему";
        case "hi": return hf ? "ней" : "ним"; case "hpp": return hf ? "ней" : "нём"; case "hgn": return hf ? "неё" : "него"; case "hdn": return hf ? "ней" : "нему";
      }
      return m; });
  };

  // 3) поток событий
  const ev = []; // {si, kind, text, sal, subj:"H"|"x", rel}
  const E = (si, kind, text, sal, o) => ev.push(Object.assign({si, kind, text, sal}, o || {}));
  const flags = new Set(), tried = {}, vDone = new Set(), vSteps = [];
  let arc = null, motive = false, beatIdx = -1; // "fell" | "resist" | "beat"

  // крючок: стадия 0 — первый ход злодея (скрыт), стадия 1 — беда, которую видит герой
  const vMethod = cond => cond.m.length === 1 ? cond.m[0] : wpick(cond.m, m => Math.pow(fit(m.tags, VW) * (m.tags.includes("cunning") ? VD.cunW : 1), kK));
  const vStep = (si, cond, seenP) => {
    const m = vMethod(cond), seen = rnd() < seenP; vDone.add(cond.c);
    vSteps.push({si, cond, m, seen}); L(si, "V", `${cond.c}: ${m.log} [${m.tags.join("+")}] → выполнено; ${seen ? "герой видит след" : "след скрыт"}`);
    if (seen && m.trace) E(si, "vtrace", m.trace, cond.last ? 8 : 5, {subj:"x", last:!!cond.last});
    return m;
  };
  const order = VG.conds.filter(c => !(hook === "take" && c.take));
  const first = order.filter(c => !c.last)[0];
  L(0, "H", `${HD.full} в начале истории.`);
  E(0, "start", inp.startI != null && HD.start[inp.startI] ? HD.start[inp.startI] : pick(HD.start), 99, {subj:"H"});
  if (first) vStep(0, first, 0.15 + plot * 0.05);
  if (hook === "take"){
    vDone.add(takeC.c); L(1, "V", `${takeC.c}: ${takeC.takeLog.replace(/\{K\.a\}/g, HD.close.f.a)} → выполнено; это крючок истории`);
    E(1, "hook", takeC.takeTrace + (chars >= 6 ? " " + HD.close.rel : ""), 99, {subj:"x"});
  } else {
    L(1, "V", `набег: гибнет ${HD.elder.f.n} (это крючок истории)`);
    E(1, "hook", VD.raid, 99, {subj:"x"});
  }
  { const gt = DS.intro[ha] || DS.intro._; E(1, "goal", Array.isArray(gt) ? pick(gt) : gt, 99, {subj:"H"}); }
  L(1, "H", `Цель героя: ${SIMF_GOAL_NAME[goal]}. Условия: ${SIMF_GOALS[goal].map(c => SIMF_COND_NAME[c]).join(", ")}.`);
  // отказ: Невинный и Славный малый могут сначала не пойти
  if (alive(2) && ["innocent","regular"].includes(ha) && rnd() < 0.5){ E(2, "refuse", SIMF_TXT.refuse, 3, {subj:"H"}); L(2, "H", "сомневается (архетип), но идёт"); }

  // слоты злодея: середина и конец
  const mid = order.filter(c => !c.last && c !== first), last = order.find(c => c.last);
  const vSlots = {5:mid[0], 8:mid[1]};
  // слоты героя
  const hSlots = [3, 4, 5, 6, 8, 9], conds = SIMF_GOALS[goal].slice();
  const strikeSi = rnd() < 0.5 ? 6 : 7;
  let hDone = 0;
  const candidates = (cond, si) => {
    let c = (cond === "MEANS" ? W.steps.map((x, i) => Object.assign({id:"means" + i, log:"добывает средство: " + W.has}, x)) : SIMF_HSTEPS[cond].slice()).concat(HD.sig.filter(x => x.cond === cond).map((x, i) => Object.assign({id:"sig" + i, sig:true}, x)));
    c = c.filter(x => !(tried[cond] || []).includes(x.id) && (!x.need || (x.need === "comp" ? !!cAt(si) : flags.has(x.need))));
    // Креативность: редкие ходы (подпись героя, ход попутчика, жертва) приходят в голову не всякому автору
    const c2 = c.filter(x => !isRare(x) || rnd() < rareP);
    return c2.length ? c2 : c;
  };
  const hStep = si => {
    const cond = conds.find(c => !flags.has(c)); if (!cond) return;
    if (cond === "MEANS" && !flags.has("WEAK")) return;
    if (SIMF_EARLIEST[cond] > si) return;
    const cs = candidates(cond, si); if (!cs.length){ L(si, "H", `${SIMF_COND_NAME[cond]}: способы кончились`); return; }
    const m = wpick(cs, x => Math.pow(fit(x.tags, HW), kK) * (x.sig ? 1.6 : 1) * (isRare(x) ? 0.6 + cr * 0.08 : 1) * (x.w || 1) * (x.need === "comp" ? 1.15 : 1));
    const best = cs.reduce((a, x) => fit(x.tags, HW) > fit(a.tags, HW) ? x : a, cs[0]);
    (tried[cond] = tried[cond] || []).push(m.id);
    const S = stg(si), C = cAt(si);
    let p = 0.5 + plot * 0.035 + (m.tags.includes("group") && C ? 0.1 : 0) - (vCun && m.tags.includes("talk") ? 0.12 : 0) - (flags.has("hurt") ? 0.1 : 0);
    let ok = S.fight ? S.win && !S.low : rnd() < p;
    if (flags.has("strikeFail") && si === strikeSi){ ok = false; flags.delete("strikeFail"); }
    if (ok && m.need === "comp") C.role = 1;
    if (ok){ flags.add(cond); if (cond === "ARMY") flags.add("army"); hDone++; }
    st.curC = C || null;
    L(si, "H", `${SIMF_COND_NAME[cond]}: ${m.log} [${m.tags.join("+")}]${isRare(m) ? " (редкий ход)" : ""}${m !== best ? " (не по характеру)" : ""}${S.fight ? (S.win ? ", бой выигран" : ", бой проигран") : ""} → ${ok ? "успех" : "неудача"}`);
    E(si, "hstep", (ok ? m.ok : m.fail) + (ok && C && !C.helped && !m.need && !/\{h:один/.test(m.ok) && m.tags.includes("group") && rnd() < 0.7 && (C.helped = 1) ? " В этом {H.d} помогает " + C.f.n + "." : ""), ok ? 7 : (tried[cond].length === 1 ? 5 : 4), {subj:"H", ok, cond, retry:tried[cond].length > 1, C, rare:isRare(m)});
  };
  for (let si = 2; si <= 9 && alive(si); si++){
    const S = stg(si);
    // попутчики из боя
    (S.joins || []).forEach(id => { const c = comps.find(x => x.id === id); if (c){ L(si, "H", `к герою присоединяется ${c.f.n}`); E(si, "join", pick(SIMF_TXT.join).replace("{CN}", c.f.n), 4, {subj:"x", C:c}); } });
    // режиссёр злодея бьёт в слабость или давит силой
    if (si === strikeSi){
      const C0 = cAt(si), C = C0 && SIMF_TXT.mute.test(C0.id) && flaw === "distrust" ? null : C0; st.curC = C0 || null;
      if (vCun){
        const resist = rnd() < 0.15 + chars * 0.03, T = SIMF_STRIKE[flaw];
        const k = resist ? (flaw === "distrust" && !C ? "resist0" : "resist") : (flaw === "distrust" && !C ? "fall0" : flaw === "temper" && DS.place ? "fallD" : "fall");
        arc = resist ? "resist" : "fell";
        if (!resist){ if (flaw === "distrust"){ if (C){ C.leftSi = si; C.backSi = 99; } else flags.delete("army"), flags.delete("ARMY"); } else flags.add("strikeFail"); if (flaw === "pride") flags.add("hurt"); }
        L(si, "D", `режиссёр злодея бьёт в слабость «${flaw}» → ${resist ? "герой устоял" : "герой поддался"}`);
        E(si, "strike", T[k], 9, {subj:"x", C, res:resist});
      } else {
        const t = pick(DS.force); const dies = (S.dies || []).length;
        L(si, "D", `режиссёр злодея давит силой${dies ? ", гибнет попутчик" : ""}`);
        E(si, "strike", t + (dies ? ", и " + comps.find(x => x.id === S.dies[0]).f.n + " погибает, прикрывая отход." : S.low ? ", и {H} еле уходит {h:живым|живой}." : DS.place && flags.has("army") ? SIMF_TXT.forceHold : C && !/пробиваться/.test(t) && rnd() < 0.6 ? ", и только " + C.f.n + " успевает поднять тревогу." : /пробиваться/.test(t) ? "."  : SIMF_TXT.forceLoss), 9, {subj:"x", C:dies ? comps.find(x => x.id === S.dies[0]) : C, deathMarked:dies});
        if (S.low) flags.add("hurt");
      }
    }
    // Диалоги: спор с попутчиком о слабости героя
    if (si === 7 && dl >= 5){ const C = cAt(si); if (C && !SIMF_TXT.mute.test(C.id) && rnd() < 0.1 + dl * 0.05){ st.curC = C; flags.add("argued"); E(si, "argue", SIMF_ARGUE[flaw], 8, {subj:"x", C}); L(si, "H", `спорит с попутчиком (${C.f.n}) о своей слабости`); } }
    if (hSlots.includes(si)) hStep(si);
    // второе дно злодея: один скрытый шаг раскрывается на «Награде»
    if (si === 8){ const hid = vSteps.find(x => x.seen && x.m.reveal && x.si < 8) || (hook === "take" && rnd() < 0.6 ? {takeR:true} : null) || (hook === "raid" && rnd() < 0.5 ? {raidR:true} : null);
      if (hid){ const t = hid.takeR ? takeC.takeReveal : hid.raidR ? (VG.raidReveal || VD.raidReveal) : hid.m.reveal; E(8, "twist", t, 8, {subj:"x", trace:hid.m ? hid.m.trace : null}); L(8, "H", "узнаёт скрытый ход злодея (поворот)"); } }
    if (vSlots[si]){ vStep(si, vSlots[si], 0.4 + plot * 0.04); }
    // слабость: после падения — шанс её победить
    if (arc === "fell" && si >= 8 && (((S.saves || []).length) || rnd() < 0.2 + chars * 0.05 + (flags.has("argued") ? 0.25 : 0))){ arc = "beat"; const C = comps.find(c => c.leftSi) || cAt(si); st.curC = C || null;
      const T = SIMF_STRIKE[flaw], gone = C && C.dieSi && C.dieSi <= si; E(si, "beat", flaw === "distrust" && !C ? T.beat0 : gone ? SIMF_TXT.beatGone.replace("{CG}", C.f.g) : T.beat, 8, {subj:"H", C}); if (flaw === "distrust" && C) C.backSi = si; L(si, "H", `побеждает свою слабость «${flaw}»`); }
    // реакция злодея на успехи героя
    if (si === 9 && hDone >= 1 && rnd() < 0.7){ E(9, "react", VD.react[vCun ? "cunning" : "force"], 6, {subj:"x"}); L(9, "D", `злодей отвечает на успехи героя: ${vCun ? "подлостью" : "подкреплением"}`); }
    if (si === 9 && last){ vStep(9, last, 1); }
    // гибель попутчика в бою (если не досталась удару злодея)
    (S.dies || []).forEach(id => { if (si === strikeSi && !vCun) return; const c = comps.find(x => x.id === id); if (c){ c.dieSi = si; L(si, "H", `гибнет ${c.f.n}`); E(si, "death", c.leftSi && !(c.backSi <= si) ? "Оставшись без {H.g}, " + c.f.n + " погибает в первой же стычке." : "В одной из стычек погибает " + c.f.n + ".", 9, {subj:"x", C:c}); } });
  }

  // 4) финал: столкновение итоговых состояний
  const endK = inp.end, out = endK === "win" ? "win" : endK === "open" ? "open" : endK === "both" ? "both" : endK === "cut" ? "cut" : "lose";
  L(10, "W", `Состояние перед финалом: герой ${conds.filter(c => flags.has(c)).length}/${conds.length} (${conds.map(c => SIMF_COND_NAME[c] + (flags.has(c) ? " ✓" : " ✗")).join(", ")}), злодей ${vDone.size}/${VG.conds.length}, слабость: ${arc || "не проверялась"}. Исход боя: ${endK}.`);
  if (out !== "cut"){
    const fin = [], fP = (p, t) => fin.push([t, p]), hasMeans = flags.has("WEAK") && flags.has("MEANS"), vWon = vDone.has(last && last.c);
    fP(10, flags.has(DS.meet[0]) ? DS.meet[1] : DS.meet[2]);
    // Диалоги: монолог злодея. Мотив есть, если персонажи прописаны (chars ≥ 4); как он прозвучит, решают Диалоги
    const whyC = VG.why.charAt(0).toUpperCase() + VG.why.slice(1) + ".";
    let monoK = "нет";
    if (chars >= 4 && rnd() < 0.15 + dl * 0.07){ motive = true;
      if (dl >= 7){ monoK = "цитата"; st.monoI = fin.length; fP(8.5, VG.quote); }
      else if (dl >= 4){ monoK = "пересказ"; st.monoI = fin.length; fP(6, pick(["Перед боем {V} говорит, зачем всё это. ", "Только перед самым боем {H} узнаёт, зачем всё это было нужно {V.d}. "]) + whyC); }
      else { monoK = "по бумажке"; st.monoI = fin.length; fP(6, "Перед боем {V} долго и подробно объясняет свой план. " + whyC); } }
    st.mono = monoK;
    const FL = {pride:"{V} дразнит {H.a}, и {H}, как всегда, бросается вперёд {h:один|одна}.", distrust:"{H} не верит даже тем, кто пришёл помочь, и остаётся {h:один|одна}.",
      temper:"{V} доводит {H.a} до ярости, и {H} перестаёт думать.", past:"{V} напоминает {H.d} " + HD.past + ", и у {H.g} опускаются руки."};
    const FB = {pride:"На этот раз {H} не лезет на рожон и ждёт своего мига.", temper:"{V} пытается вывести {H.a} из себя, но {H} только улыбается.",
      past:"{V} напоминает {H.d} " + HD.past + ", но {H} больше этого не стыдится.", distrust:comps.find(c => c.joinSi <= 10 && !(c.dieSi <= 10)) ? "В решающий миг {H} впервые доверяет тому, кто рядом." : "В решающий миг {H} впервые доверяет людям, которые пришли с {hi}."};
    if (out !== "win" && arc === "fell") fP(8, FL[flaw]);
    if (!arc && out !== "cut"){ if (rnd() < (out === "win" ? 0.3 + chars * 0.05 : 0.15 + chars * 0.05) + (flags.has("argued") ? 0.2 : 0)){ arc = "beat"; beatIdx = fin.length; fP(8, FB[flaw]); } else { arc = "fell"; fP(8, FL[flaw]); } L(10, "H", "слабость проверяется в финале: " + arc); }
    const DEUS = SIMF_TXT.deus;
    if (out === "win" && !hasMeans && plot <= 4 && rnd() < 0.75){ st.deus = true; fP(9, pick(DEUS)); L(10, "D", "дыра сюжета: победа без подготовки, спасение с неба"); }
    else if (out === "win") fP(hasMeans ? 9 : 8, hasMeans ? W.use : !conds.includes("MEANS") && flags.has("WEAK") ? "{H} помнит то, что узнал{h:|а} " + (/^[АЕИОУЭЮЯ]/.test(VD.f.n) ? "об " : "о ") + VD.f.n + (VD.f.gen === "f" ? "" : "е") + ", и бьёт туда, куда нужно." : flags.has("WEAK") ? "Добыть средство против {V.g} {H} так и не {h:успел|успела}, и победа даётся очень тяжело." : "Слабого места {V.g} {H} так и не знает, и бой выходит долгим и страшным.");
    else if (out === "lose" && flags.has("WEAK") && !flags.has("MEANS") && conds.includes("MEANS")) fP(8, W.miss);
    else if (out === "lose" && hasMeans) fP(8, "И всё же, даже зная, куда бить, {H} не успевает ударить.");
    fP(10, DS.res[out]);
    // v90: судьба злодея после победы героя
    if (out === "win" && !st.deus){ const FW = SIMF_FATE.w[ha] || {kill:1, spare:1, jail:1, yield:1}, vy = SIMF_FATE.vYield[va] || 1;
      const fk = wpick(["kill","spare","jail","yield"], k => k === "spare" ? FW.spare * (motive ? 1 : 0.15) : k === "yield" ? (motive ? FW.yield * vy : 0) : FW[k]);
      st.fate = fk; fP(9.6, pick(SIMF_FATE.t[fk === "spare" && !motive ? "spare0" : fk]));
      if ((fk === "spare" || fk === "yield") && motive && st.monoI != null) fin[st.monoI][1] = 9.7;
      L(10, "H", `судьба злодея: ${({kill:"добит", spare:"пощажён", jail:"взят в плен", yield:"сдаётся сам"})[fk]}${fk === "spare" && !motive ? " (без мотива)" : ""}`); }
    const dead = comps.find(c => c.dieSi >= 9 || (c.dieSi === 10));
    if (dead && !ev.some(e => e.kind === "death" && e.C === dead)) fP(7, "Только " + dead.f.n + " до конца не доживает.");
    if (out === "lose" && vWon) fP(5, VG.done);
    // финал не длиннее четырёх фраз: встреча и исход обязательны, дальше по важности
    const cntS = t => (t.replace(/«[^»]*»/g, "Q").match(/[.!?…](\s|$)/g) || [1]).length; let room = 4 + (monoK === "цитата" ? 1 : 0) + (st.fate ? 1 : 0); const keepF = new Set();
    fin.map((x, i) => [x, i]).sort((a, b) => b[0][1] - a[0][1] || a[1] - b[1]).forEach(([x, i]) => { const c = cntS(x[0]); if (x[1] >= 10 || c <= room){ keepF.add(i); room -= c; } });
    if (!fin.some((x, i) => keepF.has(i) && (x[1] === 6 || x[1] === 8.5))) motive = false; if (!motive && monoK !== "нет") st.mono = monoK + ", но в финал не влез";
    if (beatIdx >= 0 && !keepF.has(beatIdx)) arc = "скрыта";
    E(10, "finale", fin.filter((x, i) => keepF.has(i)).map(x => x[0]).join(" "), 99, {subj:"x"});
    L(10, "H", `финал: ${out}${hasMeans ? ", средство против злодея сработало" : ""}`);
    if (out !== "both"){ const ek = out === "win" ? "win" : out === "open" ? "open" : "lose", EP = ((DS.epi || {})[ek] || []).slice(); if (!DS.noHeroEpi || !EP.length) EP.push(HD.end[ek]); E(11, "epi", pick(EP), 99, {subj:"H"}); }
  } else { E(cut, "cut", "На этом рукопись обрывается.", 99, {subj:"x"}); L(cut, "W", "рукопись оборвана"); }

  // 5) синопсис: только история героя, 4–6 ключевых шагов между завязкой и финалом
  const fixed = ev.filter(e => e.sal >= 99), midE = ev.filter(e => e.sal < 99);
  // приоритет: достигнутые условия героя, удар злодея, поворот, победа над слабостью, гибель попутчика; дальше по остатку
  const PRI = e => e.kind === "hstep" ? (e.ok ? 9 : 3) + (e.rare ? 0.3 + cr * 0.05 : 0) : e.kind === "strike" ? 10.5 : e.kind === "twist" ? 10 : e.kind === "beat" ? 8 : e.kind === "argue" ? 8 : e.kind === "death" ? 7 : e.kind === "vtrace" ? (e.sal >= 8 ? 5 : 2) : e.kind === "react" ? 4 : e.kind === "join" ? 2.5 : 1;
  const CAP = 6, keep = new Set(), nS = e => (e.text.match(/[.!?…](\s|$)/g) || [1]).length; let sN = 0;
  const add = e => { if (!e || keep.has(e)) return; keep.add(e);
    if (e.kind === "twist" && e.trace){ const tr = midE.find(x => x.kind === "vtrace" && x.text === e.trace); if (tr) keep.add(tr); }
    if (e.kind === "death" || e.deathMarked){ const j = midE.find(x => x.kind === "join" && x.C === e.C); if (j) keep.add(j); } };
  midE.slice().sort((a, b) => PRI(b) - PRI(a) || a.si - b.si).forEach(e => { if (keep.size < CAP && sN < 5){ const before = keep.size; add(e); [...keep].slice(before).forEach(x => sN += nS(x)); } });
  midE.filter(e => e.kind === "hstep" && e.ok && (e.cond === "WEAK" || e.cond === "MEANS" || e.cond === DS.meet[0])).forEach(e => keep.add(e));
  if (dl >= 7) midE.filter(e => e.kind === "argue").forEach(e => keep.add(e));
  // слабый Сюжет: автор начинает линию и бросает её (след злодея, который ничем не кончится)
  if (plot <= 3){ const dg = midE.find(e => e.kind === "vtrace" && !e.last && !midE.some(x => x.kind === "twist" && x.trace === e.text)); if (dg) keep.add(dg); }
  midE.filter(e => keep.has(e) && e.kind === "strike").forEach(e => { const b = midE.find(x => x.kind === "beat"); if (b) keep.add(b); });
  // успех со второй попытки тянет за собой первую неудачу, если есть место: видно, как герой меняет способ
  midE.filter(e => keep.has(e) && e.kind === "hstep" && e.ok && e.retry).forEach(e => { const pf = midE.find(x => x.kind === "hstep" && x.cond === e.cond && !x.ok && x.si < e.si); if (pf && keep.size < CAP + 1) keep.add(pf); });
  let seq = ev.filter(e => fixed.includes(e) || keep.has(e)).sort((a, b) => a.si - b.si || ev.indexOf(a) - ev.indexOf(b));
  { const tot = () => seq.reduce((a, e) => a + nS(e), 0); let guard = 20;
    while (tot() > (sty >= 9 ? 10 : sty >= 7 ? 11 : 12) && guard--){ const linked = new Set(seq.filter(e => e.kind === "twist" && e.trace).map(e => seq.find(x => x.kind === "vtrace" && x.text === e.trace)).filter(Boolean)); const mids = seq.filter(e => e.sal < 99 && !linked.has(e) && !(e.kind === "hstep" && e.ok && (e.cond === "WEAK" || e.cond === "MEANS" || e.cond === DS.meet[0])) && !(dl >= 7 && e.kind === "argue") && !(plot <= 3 && e.kind === "vtrace")); if (mids.length <= 2) break; const lo = mids.reduce((a, e) => PRI(e) < PRI(a) || (PRI(e) === PRI(a) && e.si > a.si) ? e : a, mids[0]); seq.splice(seq.indexOf(lo), 1); keep.delete(lo); } }
  const out2 = []; let prevH = false, prev = null;
  const NAMES = [HD.f.n, VD.f.n, VD.full, HD.full, HD.close.f.n, HD.elder.f.n].map(x => x.split(" ")[0]);
  const lc = t => NAMES.some(n => t.startsWith(n)) ? t : t.charAt(0).toLowerCase() + t.slice(1);
  seq.forEach((e, i) => {
    let t = e.text;
    if (e.kind === "start") t = t + " " + pick({pride:["Беда в том, что {hp} слишком горд{h:|а}, чтобы просить о помощи.", "Просить о помощи {hp} не умеет и не хочет."], distrust:["{hP} никому не верит, даже тем, кто идёт рядом.", "Доверять людям {hp} разучил{h:ся|ась} давно."], temper:["{hP} вспыльчив{h:|а}, сначала бьёт и только потом думает.", "Характер у {hgn} горячий, и {hp} сам{h:|а} это знает."], past:["{hP} так и не простил{h:|а} себе одну старую историю.", "Одну старую историю {hp} до сих пор вспоминает по ночам."]}[flaw]);
    if (e.kind === "twist" && /^Оказывается, /.test(t)){ const o = pick(["Оказывается, ", "Только теперь {H} понимает, что ", "Позже выясняется, что ", "Тут-то и становится ясно, что "]); t = o + t.slice(13); }
    if (prevH && /^\{H\} /.test(t) && rnd() < (sty <= 2 ? 0 : 0.6)) t = t.replace(/^\{H\} /, "{hP} ");
    st.curC = e.C || st.curC;
    let f = fill(t); if (f.includes(VD.f.n)) st.vNamed = true;
    const lastSame = out2.length && seq.slice(0, i).reverse().find(x => x.kind === "hstep" && x.cond === e.cond);
    if (/^Оказывается/.test(f)) {}
    else if (e.kind === "hstep" && e.ok && lastSame && !lastSame.ok && keep.has(lastSame)) f = (/^\{H\} /.test(t) ? pick(["Тогда ", "Со второй попытки "]) : "Тогда ") + lc(f);
    else if (e.kind === "hstep" && e.ok && prev && prev.kind === "goal" && /^\{H\} /.test(t) && rnd() < 0.4) f = "Для начала " + lc(f);
    else if (e.kind === "strike" && prev && prev.kind === "hstep" && prev.ok && !/, но /.test(f)) f = pick(["Но ", "И тут "]) + lc(f);
    else if (e.kind === "finale" && prev && prev.kind !== "vtrace" && !/наконец/.test(f) && rnd() < 0.5) f = "В конце концов " + lc(f);
    out2.push(f.replace(/^./, x => x.toUpperCase()));
    prevH = e.subj === "H" || /^(Он|Она) /.test(f); prev = e;
  });
  // Стиль: голос пересказа (поверх готовых фраз)
  let voice = "ровный";
  const ST = SIMF_STYLE, fkOf = e => e.kind === "finale" ? (out === "win" ? "win" : out === "open" ? "open" : "lose") : e.kind === "hstep" ? (e.ok ? "hstep" : "fail") : e.kind;
  if (sty <= 4){ voice = simfBadVoice(out2, seq, sty <= 2 ? "awful" : "bad", rnd, pick, fill, {lc, fkOf, names:NAMES}); }
  else if (sty >= 7){ voice = sty >= 9 ? "горькая ирония, забегания вперёд" : "ирония вполсилы";
    const maxA = sty >= 10 ? 3 : sty >= 9 ? 2 : 1, maxP = sty >= 9 ? 1 : 2, add = [], usedV = new Set(), fresh = L => L && L.some(x => !usedV.has(x)), pickU = L => { const v = pick(L.filter(x => !usedV.has(x))); usedV.add(v); return v; }; let nA = 0, nP = 0;
    seq.forEach((e, i) => { if (e.res) return; const fk = fkOf(e);
      if (nA < maxA && fresh(ST.aside[fk]) && !(e.kind === "strike" && !vCun) && rnd() < 0.5){ add.push([i, fill(pickU(ST.aside[fk]))]); nA++; }
      else if (nP < maxP && (fresh(ST.punch[fk]) || (e.kind === "strike" && !vCun && ST.punch[fk])) && rnd() < 0.5){ add.push([i, e.kind === "strike" && !vCun ? SIMF_TXT.forcePunch : pickU(ST.punch[fk])]); nP++; } });
    add.forEach(([i, t]) => { out2[i] += " " + t; });
    if (sty >= 8){ const j = out2.findIndex((t, i) => i >= 2 && t.startsWith(HD.f.n + " ")); if (j >= 0) out2[j] = (HD.f.gen === "f" ? "Наша героиня " : "Наш герой ") + out2[j].slice(HD.f.n.length + 1); } }
  const syn = out2.join(" ").replace(/\s+/g, " ").replace(/\.\./g, ".");
  const lines = log.map(x => `[${x.si} ${SIMF_STAGE_NAMES[x.si]}] ${({H:"ГЕРОЙ", V:"ЗЛОДЕЙ", D:"РЕЖИССЁР", W:"МИР"})[x.who]} · ${fill(x.t)}`);
  // события для перков: что реально случилось в показанной истории
  const shown = k => seq.some(e => e.kind === k), offc = log.filter(x => /не по характеру/.test(x.t)).length, dead = comps.filter(c => c.dieSi);
  const pe = [];
  if (seq.some(e => e.kind === "twist" && e.trace && seq.some(x => x.kind === "vtrace" && x.text === e.trace))) pe.push("gun");
  if (arc === "beat" && (seq.some(e => e.kind === "beat") || beatIdx >= 0)) pe.push("arc");
  if (seq.some(e => e.kind === "strike") && vCun && log.some(x => x.who === "D" && /поддался/.test(x.t))) pe.push("sore");
  if (offc >= 2) pe.push("offchar");
  if (goal === "avenge") pe.push("revenge");
  if (motive) pe.push("vmono");
  if (dead.some(c => c.id === "mentor")) pe.push("mentor");
  if (out === "win" && seq.some(e => e.kind === "finale" && e.text.includes(W.use))) pe.push("payoff");
  if (out === "lose" && flags.has("MEANS")) pe.push("nouse");
  if (seq.some(e => (e.kind === "hstep" && e.ok && /\{C/.test(e.text)) || (e.kind === "beat" && e.C && e.C.backSi < 99))) pe.push("compmem");
  const rareN = seq.filter(e => e.kind === "hstep" && e.rare).length, argued = shown("argue");
  if (rareN >= 2 || (rareN && cr >= 6)) pe.push("fresh"); else if (cr <= 3 && !rareN) pe.push("trodden");
  if (st.deus) pe.push("deus");
  const dangles = seq.filter(e => e.kind === "vtrace" && !e.last && !seq.some(x => x.kind === "twist" && x.trace === e.text)).length;
  if (dangles) pe.push("dangle");
  if (argued) pe.push("argue");
  if (motive && st.mono === "по бумажке"){ pe.splice(pe.indexOf("vmono"), 1); pe.push("mono"); }
  L(11, "W", "События для перков: " + (pe.join(", ") || "нет"));
  // оценка связности для режиссёра истории (Сюжет)
  const has = k => pe.includes(k) ? 1 : 0, condsMet = conds.filter(c => flags.has(c)).length;
  const score = 3 * condsMet + 2 * has("gun") + 1.5 * has("payoff") + 1.5 * has("arc") + 0.7 * (shown("twist") ? 1 : 0) + 0.5 * (shown("strike") ? 1 : 0) + 0.5 * argued
    - 1.5 * dangles - 1 * has("nouse") - 0.6 * has("offchar") - 2.5 * has("deus");
  const pipe = [`Персонажи ${chars}: ${SIMF_ARCH[ha].name} и ${SIMF_ARCH[va].name} ${offc === 0 ? "держатся своего характера крепко" : offc <= 2 ? "держатся характера с отступлениями" : "то и дело выходят из характера"} (поступков не по характеру: ${offc}), слабость героя: ${({fell:"поддался", resist:"устоял", beat:"победил"})[arc] || "не показана"}`,
    `Креативность ${cr}: редкие ходы приходят в голову с шансом ${Math.round(rareP * 100)}%, в истории их ${rareN}`,
    `Сюжет ${plot}: след злодея виден с шансом ${Math.round((0.15 + plot * 0.05) * 100)}–${Math.round((0.4 + plot * 0.04) * 100)}%, связность ${score.toFixed(1)}${st.deus ? ", дыра: спасение с неба" : ""}${dangles ? ", повисших следов: " + dangles : ""}`,
    `Диалоги ${dl}: монолог злодея: ${st.mono || "нет"}, спор у костра: ${argued ? "да" : "нет"}`,
    `Стиль ${sty}: голос ${voice}`];
  const shape = out === "cut" ? "оборванная книга" : out === "open" ? "ничья" : out === "win" ? (dead.length ? "победа ценой" : arc === "fell" ? "горькая победа" : "чистая победа") : arc === "beat" ? "светлое поражение" : "падение";
  const lines2 = log.map(x => `[${x.si} ${SIMF_STAGE_NAMES[x.si]}] ${({H:"ГЕРОЙ", V:"ЗЛОДЕЙ", D:"РЕЖИССЁР", W:"МИР"})[x.who]} · ${fill(x.t)}`);
  const beats = seq.map((e, i) => ({si:e.si, kind:e.kind, ok:e.ok, cond:e.cond, rare:!!e.rare, res:e.res, comp:e.C ? e.C.f.n : null, text:out2[i],
    dangle:e.kind === "vtrace" && !e.last && !seq.some(x => x.kind === "twist" && x.trace === e.text), last:!!e.last}));
  return {syn, log:lines2, ev:pe, shape, beats, card:{want:SIMF_GOAL_NAME[goal], goal:VG.aim, why:VG.why, weak:flags.has("WEAK") ? W.secret : "", thread:flags.has("WEAK") ? W.has : ""},
    meta:{fate:st.fate || null, voice, ha, va, vCun, gk, goal, hook, flaw, wk, arc, hDone, vDone:vDone.size, score, pipe, deus:!!st.deus, aim:VG.aim, why:VG.why}};
}

// v66: режиссёр истории. Сюжет прогоняет N вариантов на одном и том же бою и выбирает по перцентилю связности,
// разброс выбора даёт Креативность (смелые авторы иногда берут не самый гладкий вариант)
function simDirect(inp){
  const N = inp.n || 300, sk = inp.skills || {}, plot = sk.plot || 5, cr = sk.creativity || 5;
  const runs = [];
  for (let i = 0; i < N; i++){ const comps = JSON.parse(JSON.stringify(inp.comps || []));
    const r = simFantasy(Object.assign({}, inp, {seed:((inp.seed >>> 0) ^ Math.imul(i, 2654435761)) >>> 0 || 1, comps})); r.i = i; runs.push(r); }
  runs.sort((a, b) => a.meta.score - b.meta.score || a.i - b.i);
  let s = (inp.seed >>> 0) ^ 0x9E3779B9; const rnd = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const g = Math.sqrt(-2 * Math.log(rnd() || 1e-9)) * Math.cos(2 * Math.PI * rnd());
  const target = Math.max(0.05, Math.min(0.97, 0.05 + (plot - 1) * 0.1)), pct = Math.max(0, Math.min(1, target + g * (0.03 + cr * 0.015)));
  const r = runs[Math.round(pct * (N - 1))], sc = runs.map(x => x.meta.score);
  r.meta.pipe[2] += `. Режиссёр истории: ${N} вариантов, связность от ${sc[0].toFixed(1)} до ${sc[N - 1].toFixed(1)}, цель ${Math.round(target * 100)}-й перцентиль, выбран ${Math.round(pct * 100)}-й`;
  r.meta.pct = pct; r.meta.range = [sc[0], sc[N - 1]];
  return r;
}

