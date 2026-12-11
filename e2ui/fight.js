/* v133: экран боя идёт по тактам истории нового движка.
   История считается до боя (режиссёр, 300 прогонов), лента этапов = такты, стычки и финал на экране —
   повтор настоящих боёв истории удар в удар. Исход книги и экрана один и тот же. */
(function(){
  if (!window.E2 || typeof startFight !== "function") return;
  // v135: новые противники для стычек Фэнтези (статы как у battle.js, спрайты и фоны в art/manifest.json)
  try {
    const NEWM = {drowned:["Болотные утопцы", 0.34, 0.7, "Нежить", "болотные утопцы|болотных утопцев|болотным утопцам|болотных утопцев|болотными утопцами|pl", "the drowned|the drowned's|pl"],
      xbow:["Наёмный арбалетчик", 0.3, 0.78, "Стрелок", "наёмный арбалетчик|наёмного арбалетчика|наёмному арбалетчику|наёмного арбалетчика|наёмным арбалетчиком|m", "the crossbowman|the crossbowman's|m"],
      warg:["Стая варгов", 0.4, 0.74, "Звери", "стая варгов|стаи варгов|стае варгов|стаю варгов|стаей варгов|f", "the wargs|the wargs'|pl"],
      skel:["Костяной страж", 0.42, 0.7, "Нежить", "костяной страж|костяного стража|костяному стражу|костяного стража|костяным стражем|m", "the skeleton guard|the skeleton's|m"],
      golem:["Каменный голем", 0.58, 0.8, "Страж логова", "каменный голем|каменного голема|каменному голему|каменного голема|каменным големом|m", "the stone golem|the golem's|m"]};
    for (const k in NEWM){ const [n, hp, atk, role, ru, en] = NEWM[k];
      MINION_STATS[k] = {hp, atk, role}; CAST.fantasy.minions[k] = n;
      if (typeof BOOK_NOUNS !== "undefined"){ if (BOOK_NOUNS.ru) BOOK_NOUNS.ru["fantasy-" + k] = ru; if (BOOK_NOUNS.en) BOOK_NOUNS.en["fantasy-" + k] = en; } }
  } catch(e){}
  const ORIG = STAGES.map(s => Object.assign({}, s));
  const restore = () => { STAGES.length = 0; ORIG.forEach(s => STAGES.push(Object.assign({}, s))); };
  const ON = () => ui.engine === "e2" && ["fantasy", "detective"].includes(ui.genre) && SIM_ON(ui.genre);
  const IDS = [["ordinary", "call", "mentor", "threshold"], ["trials", "approach", "ordeal", "reward"], ["road", "road", "road"]];
  const TITLE = {FIND:["По следу", "След"], WEAK:["Слабое место", "Слабость"], ARMY:["Плечом к плечу", "Люди"], ENTER:["В логово", "Логово"], MEANS:["Оружие найдено", "Средство"],
    PRICE:["Выкуп", "Выкуп"], INSIDE:["Свой человек", "Свой"], ALLY:["Союзник", "Союз"], PROOF:["Доказательство", "Улика"], ROAD:["Тропа", "Тропа"], PEOPLE:["Люди согласны", "Люди"],
    PLAN:["Замысел врага", "Замысел"], LEGACY:["Наследие", "Наследие"]};
  const LOC = {FIND:"@pass", ROAD:"@pass", WEAK:"@library", PLAN:"@library", LEGACY:"@library", PROOF:"@library", MEANS:"@forge",
    PRICE:"@market", PEOPLE:"@market", ARMY:"@market", ALLY:"@tavern", INSIDE:"@lair", ENTER:"@lair"};
  // Детектив: свои названия этапов
  const TITLE_D = {FIND:["Адрес", "Адрес"], WEAK:["Слабое место", "Слабость"], ARMY:["Свои люди", "Люди"], ENTER:["Внутрь", "Внутрь"], MEANS:["Козырь", "Козырь"],
    PRICE:["Деньги", "Деньги"], INSIDE:["Свой человек", "Свой"], ALLY:["Союзник", "Союз"], PROOF:["Улика", "Улика"], ROAD:["Дорога из города", "Дорога"], PEOPLE:["Свидетели", "Свидетели"],
    PLAN:["Замысел", "Замысел"], LEGACY:["Записи", "Записи"]};
  // план PV 2026-12-01: 15 тактов, по 5 на акт; такт = тик истории (такт 1 = завязка, тик 0), роли тактов 1/5/10/15 закреплены
  const FIX15 = R => !!(R && R.meta && R.meta.format === "book");
  const ROLE = {0:["Завязка", "hook"], 4:["Порог", "turn1"], 9:["Кризис", "turn2"], 14:["Развязка", "finale"]};
  const IDS15 = ["ordinary", "call", "mentor", "mentor", "threshold", "trials", "approach", "approach", "approach", "ordeal", "road", "road", "road", "road", "resurrection"];
  function buildStages(R){
    const DET = R._run.genre === "detective", TT = DET ? TITLE_D : TITLE, FIX = FIX15(R);
    const r = R._run, F = E2.syn.filler(r), sent = e => E2.syn.sentence(e, r, F), T = r.targetT || r.maxT, L = r.log;
    const actOf = t => t / T < 0.25 ? 0 : t / T < 0.75 ? 1 : 2;
    const items = R._items, intro = items.filter(x => x.act === 0 && ["start", "hook", "goal"].includes(x.kind)).map(x => x.text);
    const out = [{t:0, act:0, title:DET ? "Звонок среди ночи" : "Беда на пороге", short:DET ? "Звонок" : "Беда", text:intro.join(" "), comp:L.some(e => e.id === "comp") ? r.compId : null}];
    const lastT = L[L.length - 1].t;
    for (let t = 1; t <= lastT; t++){
      const E = L.filter(e => e.t === t);
      const fights = E.filter(e => e.who === "бой");
      const calm = E.filter(e => e.who !== "бой" && e.id !== "notice" && e.id !== "stall");
      const INVT = {grill:["Допрос", "Допрос"], bribe:["Подкуп", "Подкуп"], threat:["Угроза", "Угроза"], click:["Имя убийцы", "Имя"], accuse:["Не тот", "Не тот"], molerev:["Крот", "Крот"], plant:["Ложный след", "След"], silence:["Свидетель", "Свидетель"], sweep:["Следы заметены", "Заметены"], lie:["Первая ложь", "Ложь"], doubt:["Сомнение", "Сомнение"], moletrace:["Странность", "Странно"]};
      const rank = e => ["click", "accuse", "molerev"].includes(e.id) ? 9.5 : ["plant", "silence", "sweep"].includes(e.id) ? 8.5 : e.id === "lie" ? 6.5 : e.id === "reveal" ? 9 : e.id === "hurdle" || e.id === "counter" ? 8 : e.who === "герой" ? (e.ok ? 7 : 5) : e.who === "злодей" ? 4 : e.id === "rest" ? 3 : e.id === "coincidence" ? 6 : 1;
      const S = calm.map(e => ({e, s:sent(e)})).filter(x => x.s).sort((a, b) => rank(b.e) - rank(a.e)).slice(0, 2);
      const head = S[0] ? S[0].e : null;
      const ttl = !head ? ["Затишье", "Пауза"] : DET && INVT[head.id] ? INVT[head.id] : DET && head.sus && head.who === "герой" ? (/^grill/.test(head.id) ? ["Допрос", "Допрос"] : ["Алиби", "Алиби"]) : DET && head.cond === "HONEST" ? ["Честный коп", "Коп"] : DET && head.cond === "CLUE" ? (head.ok === false ? ["Осечка", "Осечка"] : ["Улика", "Улика"]) : head.id === "reveal" ? ["Поворот", "Поворот"] : head.id === "hurdle" ? ["Помеха", "Помеха"] : head.id === "counter" ? ["Ответный удар", "Удар"]
        : head.id === "rest" ? (DET ? ["Передышка", "Передышка"] : ["Привал", "Привал"]) : head.id === "coincidence" ? ["Случай", "Случай"] : head.who === "злодей" ? ["Тень злодея", "Тень"]
        : head.ok === false ? ["Осечка", "Осечка"] : TT[head.cond] || ["Шаг", "Шаг"];
      const txt = S.map(x => x.s.replace(/([^.!?»])$/, "$1.")).join(" ");
      // место действия этапа — по главному событию (фон сцены)
      const loc = !head || DET ? null : head.id === "rest" ? "@camp" : head.id === "counter" || head.who === "злодей" ? "@burned" : head.id === "reveal" ? "@library"
        : head.id === "hurdle" || head.id === "coincidence" ? null : LOC[head.cond] || null;
      if (FIX){ // один такт = один этап: бой (если был) и мирные события такта вместе
        const b = fights.find(x => x.id === "finale") || fights[0];
        if (b) out.push({t, act:0, title:b.id === "finale" ? "Финальный бой" : b.chase ? "Погоня" : ttl[0] === "Затишье" ? "Стычка" : ttl[0], short:b.id === "finale" ? "Босс" : b.chase ? "Погоня" : "Стычка",
          text:(txt + " " + sent(b)).trim(), fight:r.battles[b.battle], ev:b, boss:b.id === "finale", loc});
        else if (t === lastT && L.some(e => e.t === t && e.id === "stall")) {} // обрыв рукописи — ниже, отдельным тактом
        else if (E.some(e => e.id === "vwin")){ const vs = sent(E.find(e => e.id === "vwin")) || ""; out.push({t, act:0, title:"Злодей успел", short:"Конец", text:txt.includes(vs) ? txt : (txt + " " + vs).trim(), loc}); }
        else out.push({t, act:0, title:ttl[0], short:ttl[1], text:txt || "Несколько дней ничего не происходит.", loc});
        continue; }
      fights.forEach((b, k) => {
        if (k === 0 && fights.length === 1 && b.id === "skirmish"){ out.push({t, act:actOf(t), title:b.chase ? "Погоня" : ttl[0] === "Затишье" ? "Стычка" : ttl[0], short:b.chase ? "Погоня" : "Стычка", text:(txt + " " + sent(b)).trim(), fight:r.battles[b.battle], ev:b}); return; }
        if (txt && k === 0) out.push({t, act:actOf(t), title:ttl[0], short:ttl[1], text:txt, loc});
        out.push({t, act:b.id === "finale" ? 2 : actOf(t), title:b.id === "finale" ? "Финальный бой" : b.chase ? "Погоня" : "Стычка", short:b.id === "finale" ? "Босс" : b.chase ? "Погоня" : "Стычка", text:sent(b), fight:r.battles[b.battle], ev:b, boss:b.id === "finale"});
      });
      if (!fights.length && (txt || t < lastT)) out.push({t, act:actOf(t), title:ttl[0], short:ttl[1], text:txt || "Несколько дней ничего не происходит.", loc});
    }
    const st = L.find(e => e.id === "stall"), vw = L.find(e => e.id === "vwin");
    if (st) out.push({t:lastT, act:2, title:"Рукопись заглохла", short:"Обрыв", text:sent(st), stall:true});
    if (vw && !FIX) out.push({t:lastT, act:2, title:"Злодей успел", short:"Конец", text:sent(vw)});
    const epi = items.find(x => x.kind === "epi");
    if (FIX){ // эпилог — не отдельный такт: дописывается к последнему (после боя, на итоге он есть в синопсисе)
      const z = out[out.length - 1]; if (epi && z) z.epi = epi.text;
      out.forEach((s, i) => { s.act = i < 5 ? 0 : i < 10 ? 1 : 2; s.tact = i + 1; if (ROLE[i]) s.role = ROLE[i][1]; });
    } else if (epi) out.push({t:lastT, act:2, title:"Эпилог", short:"Эпилог", text:epi.text, last:true});
    // v152 (PV): акты делятся по числу этапов, а не по времени истории (иначе второй акт начинался уже на шаге 2–3):
    // ~30% этапов — завязка, финальный бой и всё после него — третий акт, ещё ~1–2 этапа перед боссом тоже в третьем.
    if (!FIX){ const n = out.length, bi = out.findIndex(s => s.boss || s.stall), end = bi >= 0 ? bi : n - 1, a0 = Math.max(2, Math.round(n * .3)), a2 = Math.max(a0 + 1, Math.min(end, Math.round(n * .72)));
      out.forEach((s, i) => { s.act = i < a0 ? 0 : i >= a2 || i >= end ? 2 : 1; }); }
    // v139: место действия держится, пока герой реально не переходит: бой переносит сразу, мирная сцена — только после 2+ этапов на старом месте
    // v143 (PV): место держится весь акт и меняется только со сменой акта; исключение — финал в логове злодея.
    // Место акта = место его первой стычки (чтобы бой совпал с фоном), иначе место первого события акта.
    const actPlace = {};
    out.forEach(s => { if (actPlace[s.act] && actPlace[s.act].fight) return;
      if (s.fight && !s.boss) actPlace[s.act] = {p:"@" + s.fight.kind, fight:true};
      else if (!actPlace[s.act] && s.loc && !(s.loc === "@lair" && s.act < 2)) actPlace[s.act] = {p:s.loc}; }); // в логово герой попадает не раньше III акта
    let lair = false;
    out.forEach(s => { if (s.boss) lair = true; s.place = lair ? "@lair" : actPlace[s.act] ? actPlace[s.act].p : null; });
    // v146: развилки героя (r.forks) — этап, с которого начинается выбор, помечается fork:k
    (r.forks || []).forEach(fk => { const st = FIX ? out.find(x => x.t === fk.t) : out.find(x => x.t >= fk.t && !x.fight && x.t > 0); if (st && st.fork == null) st.fork = fk.k; });
    return out;
  }
  function useStages(list){
    STAGES.length = 0; const n = [0, 0, 0];
    if (list.length && list[0].tact){ list.forEach((s, i) => STAGES.push({id:s.boss ? "resurrection" : IDS15[i] || "road", name:(ROLE[i] ? `Такт ${i + 1} · ${ROLE[i][0]}: ` : `Такт ${i + 1}: `) + s.title, short:s.short, act:s.act, boss:!!s.boss, last:i === list.length - 1, role:s.role})); return; }
    list.forEach(s => { const ids = IDS[s.act]; STAGES.push({id:s.boss ? "resurrection" : s.last ? "return" : ids[Math.min(n[s.act]++, ids.length - 1)], name:s.title, short:s.short, act:s.act, boss:!!s.boss, last:!!s.last}); });
  }
  const _sf = startFight;
  startFight = function(){
    ui.e2Next = null;
    if (!ON()){ restore(); return _sf.apply(this, arguments); }
    try {
      rollPre(false); const P = ui.pre && ui.pre.key === simPreKey() ? ui.pre : {};
      const R = simDirect({n:SIM_DIRECTOR_N, hero:ui.protag, villain:ui.antag, seed:Math.floor(Math.random() * 4294967296), skills:{...ui.skills}, end:null, stages:[], comps:[], freeComp:true,
        flaw:P.flaw, ha:P.ha, va:P.va, startI:P.startI});
      const list = buildStages(R); useStages(list); ui.e2Next = {R, list};
    } catch(err){ console.warn("e2 fight", err); restore(); ui.e2Next = null; }
    const out = _sf.apply(this, arguments);
    if (ui.e2Next && ui.f && !ui.f.e2){ ui.f.e2 = {R:ui.e2Next.R, list:ui.e2Next.list, beat:0, q:[]}; ui.f.noHints = true; }
    document.querySelectorAll('#world .wheelov').forEach(x => x.remove());
    // v136: карточки битов — из самой истории e2, этап = такт, в котором событие случилось
    if (ui.f && ui.f.e2) try { e2Cards(ui.f); } catch(err){ console.warn("e2 cards", err); }
    const ed = document.querySelector(".edb-strip ol"); if (ed && ui.e2Next) ed.style.gridTemplateColumns = `repeat(${Math.min(STAGES.length, 15)},minmax(0,1fr))`;
    return out;
  };
  function e2Cards(f){
    const R = f.e2.R, list = f.e2.list, items = R._items || [], sE = ui.edBeats, sT = SYN_TIPS_PENDING;
    try { simBeatsHTML(R, {perks:[]}, f, () => ""); } catch(e){ ui.edBeats = sE; SYN_TIPS_PENDING = sT; return; }
    const cards = ui.edBeats.map(b => Object.assign({}, b)); ui.edBeats = sE; SYN_TIPS_PENDING = sT;
    const boss = list.findIndex(s => s.boss), epi = list.findIndex(s => s.last), stageOf = x => {
      if (!x) return 0; if (x.kind === "epi") return epi >= 0 ? epi : list.length - 1; if (["start", "hook", "goal"].includes(x.kind)) return 0;
      const e = x.e; if (!e) return 0; let k = list.findIndex(s => s.ev === e); if (k >= 0) return k;
      if (x.kind === "finale") return boss >= 0 ? boss : list.length - 1;
      k = list.findIndex(s => s.t === e.t && !s.fight); if (k < 0) k = list.findIndex(s => s.t === e.t); return k < 0 ? 0 : k; };
    let j = 0;
    cards.forEach(c => { if (c.kind === "mono"){ c.si = boss >= 0 ? boss : list.length - 1; } else { while (j < items.length && items[j].kind !== c.kind) j++; c.si = stageOf(items[j]); j++; }
      c.st = (list[c.si] || {}).title || c.st; });
    // план PV 2026-12-01: в каждом такте ровно одна карточка, случайная из событий такта; пустой такт — карточка самого такта
    if (FIX15(R) && cards.length){ const rnd = typeof mulberry === "function" ? mulberry((((ui.book && ui.book.seed) || 1) * 7 + 4242) >>> 0) : Math.random, one = [];
      list.forEach((s, si) => { const mine = cards.filter(c => c.si === si);
        if (mine.length){ one.push(mine[Math.floor(rnd() * mine.length)]); return; }
        const like = cards.filter(c => (list[c.si] || {}).act === s.act), src = (like.length ? like : cards)[Math.floor(rnd() * (like.length ? like : cards).length)];
        one.push(Object.assign({}, src, {si, st:s.title, lab:s.title, kind:s.fight ? "fight" : "tact", text:s.text, perks:[], tact:true})); });
      ui.preCards = one; ui.bcShown = new Set(); return; }
    ui.preCards = cards; ui.bcShown = new Set();
  }
  // v138–139: фон сцены = место действия; смена места — через затемнение с подписью
  const PLACE = {"@pass":"Горный перевал", "@camp":"Лагерь у костра", "@market":"Рыночная площадь", "@forge":"Кузня гномов", "@library":"Монастырская библиотека",
    "@burned":"Сожжённая деревня", "@tavern":"Таверна", "@guard":"Старый мост", "@mob":"Овраг", "@lt":"Двор крепости", "@warg":"Лесная чаща", "@drowned":"Болото",
    "@skel":"Склеп", "@xbow":"Старый мост", "@golem":"Подступы к логову"};
  let shown = null, fading = false;
  function fadeTo(key, name){ const w = document.getElementById("world"); fading = true;
    if (!w){ shown = key; fading = false; return; }
    const o = document.createElement("div"); o.className = "loc-fade"; o.innerHTML = name ? `<span>${esc(name)}</span>` : ""; w.appendChild(o);
    requestAnimationFrame(() => o.classList.add("on"));
    setTimeout(() => { shown = key; }, 380);
    setTimeout(() => { o.classList.add("off"); fading = false; }, name ? 1500 : 700);
    setTimeout(() => o.remove(), name ? 2100 : 1300); }
  if (typeof pickBg === "function"){ const _pb = pickBg;
    pickBg = function(genre, act){
      const f = ui.f, X = f && f.e2, cur = X && X.list[f.si];
      if (!cur || genre !== "fantasy"){ shown = null; return _pb.apply(this, arguments); }
      let key = cur.place || null; if (key === "@lair") key = "@lair-" + ui.antag;
      if (key && !(ART.bgv[genre + key] && ART.bgv[genre + key][0] && ART.bgv[genre + key][0].length)) key = null;
      if (key !== shown && !fading && !ui.finished){ const nm = key ? (key.startsWith("@lair") && cur.boss ? "Финал · " + cap(CAST_LAIR()) : "Акт " + ["I","II","III"][cur.act] + " · " + (key.startsWith("@lair") ? cap(CAST_LAIR()) : PLACE[key])) : ""; fadeTo(key, nm); }
      if (shown){ const L = ART.bgv[genre + shown]; const w = document.querySelector(".world.rainy"); if (w) w.classList.remove("rainy");
        return {im:L[0][0], act:STAGES[Math.min(f.si, STAGES.length - 1)].act, ground:shown === "@guard" ? 107 : undefined}; }
      return _pb.apply(this, arguments); }; }
  const CAST_LAIR = () => { try { const r = ui.f.e2.R._run; const n = E2.syn.filler(r)('{L}'); return n && !n.includes('{') ? n : "Логово злодея"; } catch(e){ return "Логово злодея"; } };
  // ход боя по сценарию истории
  const _step = step;
  step = function(f){
    if (!f.e2) return _step(f);
    const ev = [], X = f.e2, h = f.hero;
    if (f.over) return ev;
    const cur = X.list[f.si];
    if (f.phase === "fork") return ev; // ждём выбора игрока (E2branch)
    if (f.phase === "start"){
      if (!cur){ finishE2(f, ev); return ev; }
      // развилка: если есть интерфейс выбора (карта-колесо), история ждёт его решения
      if (cur.fork != null && !(X.decided || (X.decided = {}))[cur.fork] && typeof window.onE2Fork === "function"){
        X.decided[cur.fork] = "wait"; f.phase = "fork"; ev.push({t:"fork", si:f.si, k:cur.fork});
        try { window.onE2Fork(f, cur.fork); } catch(err){ console.warn("onE2Fork", err); X.decided[cur.fork] = true; f.phase = "start"; }
        return ev; }
      if (cur.act !== f.act){ f.act = cur.act; ev.push({t:"act", act:cur.act}); }
      f.foe = null; X.q = []; X.left = 2;
      const r = X.R._run; h.hp = Math.max(1, (r.tickHp[cur.t] ?? h.hp / h.maxHp) * h.maxHp);
      if (cur.fight){ const b = cur.fight;
        const foe = cur.boss ? f.villain : makeMinion(f, b.kind);
        foe.hp = foe.maxHp * b.foeStart; h.hp = Math.max(1, h.maxHp * b.heroStart);
        f.foe = foe; X.b = b; X.q = b.beats.slice(); f.fights++; }
      f.story.push({si:f.si, title:cur.title, text:cur.text});
      ev.push({t:"stage", si:f.si, title:cur.title, text:cur.text, hkey:"e2." + f.si});
      if (cur.comp && !f.comps.length) recruit(f, ev, compDef(ui.genre, cur.comp));
      f.phase = "run"; f.beat++; return ev;
    }
    if (f.foe && X.q.length){
      const b = X.b, x = X.q.shift(), foe = f.foe, c = aliveComps(f)[0];
      const toFoe = d => d / b.foeMax * foe.maxHp, toHero = d => d / b.heroMax * h.maxHp;
      if (x[0] === "h"){ const d = toFoe(x[1]); foe.hp -= d; if (x[2]) f.crits++; ev.push({t:"hit", a:h, d:foe, dmg:d, crit:!!x[2]}); }
      else if (x[0] === "c" && c){ const d = toFoe(x[1]); foe.hp -= d; ev.push({t:"compHit", c, d:foe, dmg:d}); }
      else if (x[0] === "v"){ const d = toHero(x[1]); h.hp -= d; ev.push({t:"hit", a:foe, d:h, dmg:d, crit:!!x[2]}); }
      else if (x[0] === "miss") ev.push({t:"miss", a:foe, d:h});
      else if (x[0] === "ch" && c){ const d = toHero(x[1]); c.hp -= d; ev.push({t:"compHurt", c, a:foe, dmg:d, crit:false}); }
      else if (x[0] === "cdie" && c){ c.alive = false; c.diedAt = f.si; f.compDeaths++; ev.push({t:"compDie", c, by:foe}); }
      else if (x[0] === "save" && c){ c.saved = true; f.saves++; ev.push({t:"compSave", c}); heal(h, h.maxHp * 0.15, ev); }
      f.minHero = Math.min(f.minHero, Math.max(0, h.hp / h.maxHp)); f.turn++;
      if (!X.q.length){ // исход стычки или финала — как в истории
        if (b.win){ foe.hp = Math.min(foe.hp, 0); ev.push({t:"foeDown", who:foe}); }
        else if (cur.boss){ h.hp = Math.min(h.hp, 0); }
        else ev.push({t:"flee", who:h});
        if (cur.boss){ f.bossResult = b.win ? "win" : "lose"; f.finalHero = Math.max(0, h.hp / h.maxHp); f.finalBoss = Math.max(0, foe.hp / foe.maxHp); }
        h.hp = Math.max(cur.boss ? h.hp : 1, h.hp);
      }
      f.beat++; return ev;
    }
    if (--X.left > 0){ f.beat++; return ev; }
    f.si++; f.phase = "start"; f.foe = null;
    if (f.si >= X.list.length) finishE2(f, ev);
    f.beat++; return ev;
  };
  // v146: развилки. E2preview(f,k) → [{pick, label, give, stages:[{title,short,place,fight,text}]} ×2];
  // E2branch(f,k,pick) — перепрогон той же истории (тот же seed и входы) с выбором pick на развилке k:
  // пройденные этапы не меняются, этапы с развилки и дальше берутся из новой ветки.
  function branchRun(f, k, pick){ const X = f.e2, R0 = X.R, fk = (R0._run.forks || [])[k]; if (!fk || !R0._inp) return null;
    X.cache = X.cache || {}; const key = k + ":" + pick; if (X.cache[key]) return X.cache[key];
    const prev = (R0._run.forks || []).slice(0, k).map(x => x.chosen);
    const R1 = simFantasy(Object.assign({}, R0._inp, {choices:prev.concat([pick])}));
    if (R0.meta && R1.meta){ R1.meta.tech = R0.meta.tech; }
    const list1 = buildStages(R1); return (X.cache[key] = {R:R1, list:list1, t:fk.t}); }
  window.E2preview = function(f, k){ f = f || ui.f; if (!f || !f.e2) return null; const fk = (f.e2.R._run.forks || [])[k]; if (!fk) return null;
    const F = E2.syn.filler(f.e2.R._run);
    return fk.opts.map((_, pick) => { const b = branchRun(f, k, pick), o = fk.opts[pick]; let label = o.tmpl ? F(o.tmpl) : o.text; if (/\{/.test(label)) label = o.text; label = label.charAt(0).toUpperCase() + label.slice(1);
      const nx = b ? b.list.filter(s => s.t >= fk.t).slice(0, 3) : [];
      return {pick, label, short:o.text, give:o.give, tags:o.tags, cond:o.cond, auto:pick === fk.chosen,
        stages:nx.map(s => ({title:s.title, short:s.short, place:s.place, fight:s.fight ? (s.boss ? "boss" : s.fight.kind) : null, text:s.text, fork:s.fork}))}; }); };
  window.E2branch = function(f, k, pick){ f = f || ui.f; if (!f || !f.e2) return false; const X = f.e2;
    const b = (pick === X.R._run.forks[k].chosen && !X.R._run.forks[k].picked) ? null : branchRun(f, k, pick);
    if (b){ const keep = X.list.slice(0, f.si), tail = b.list.filter(s => s.t >= b.t);
      tail.forEach(s => { if (s.fork != null && s.fork <= k) delete s.fork; });
      { const a0 = keep.length ? keep[keep.length - 1].act : 0; tail.forEach(s => { if (s.act < a0) s.act = a0; }); } // v152: акт не откатывается назад после развилки
      X.R = b.R; X.list = keep.concat(tail); X.cache = {}; useStages(X.list); ui.e2Next = {R:X.R, list:X.list};
      try { const shown = new Set(); e2Cards(f); (ui.preCards || []).forEach((c, i) => { if (c.si < f.si) shown.add(i); }); ui.bcShown = shown; } catch(err){ console.warn("e2 cards", err); }
      const ol = document.querySelector(".edb-strip ol");
      if (ol){ const lis = [...ol.children]; const tpl = lis[lis.length - 1];
        STAGES.forEach((S, i) => { if (i < f.si) return; let li = ol.children[i]; if (!li && tpl){ li = tpl.cloneNode(true); li.classList.remove("done", "cur"); ol.appendChild(li); }
          if (!li) return; li.title = S.name; li.className = li.className.replace(/\ba\d\b/, "a" + S.act); const sm = li.querySelector("small"); if (sm) sm.textContent = S.short; });
        while (ol.children.length > STAGES.length) ol.lastElementChild.remove();
        ol.style.gridTemplateColumns = `repeat(${Math.min(STAGES.length, 15)},minmax(0,1fr))`; } }
    X.decided = X.decided || {}; X.decided[k] = true; if (f.phase === "fork") f.phase = "start";
    return true; };
  function finishE2(f, ev){
    if (f.over) return; const R = f.e2.R, out = R.meta.stall ? "cut" : R._run.end.startsWith("победа") ? "win" : "lose";
    f.end = out; if (out === "cut") f.cutAt = f.si; f.over = true; ev.push({t:"end"});
  }
  // итог: история уже посчитана до боя
  const _sr = simRun;
  simRun = function(f){ if (f && f.e2) return f.e2.R; return _sr.apply(this, arguments); };
  // вернуть 12 этапов, когда игрок уходит с экрана боя
  const _ed = edIntro;
  edIntro = function(){ restore(); return _ed.apply(this, arguments); };
  // v171: и при возврате на экран выбора (иначе смена жанра правила названия 15 этапов боя как 12 старых)
  if (typeof renderSetup === "function"){ const _rs = renderSetup; renderSetup = function(){ if (!ui.f || ui.finished) restore(); return _rs.apply(this, arguments); }; }
})();
