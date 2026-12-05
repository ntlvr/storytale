/* ---------- Попутчики ----------
   До 2 у героя. role: fight (бьёт вместе с героем) | support (лечит после этапа и один раз спасает на грани).
   Чем реже, тем сильнее. Могут погибнуть: враг иногда бьёт попутчика вместо героя. */
const COMP_RAR = {
  C:{name:"обычный", hp:0.28, atk:0.14, heal:0.02, save:0.1, aggro:0.22, w:1},
  R:{name:"редкий", hp:0.38, atk:0.22, heal:0.035, save:0.15, aggro:0.19, w:1.25},
  L:{name:"легендарный", hp:0.55, atk:0.32, heal:0.05, save:0.22, aggro:0.16, w:1.5},
};
const COMP_SCALE = {boss:0.26, minion:0.2}; // злодей тоже копит силы: +HP за каждого живого попутчика (вес по редкости)
const COMP_ODDS = {L:0.035, R:0.11}; // шанс, что на этапе «Наставник» или «Испытания» придёт редкий/легендарный вместо обычного
// id, имя, редкость, роль, слово из колоды (обычные), текст встречи (редкие), запасной спрайт
const COMPANIONS = {
  fantasy:[
    ["mentor","Старый мастер","C","fight","мастер","","knight"], ["raven","Ворон","C","support","ворон","","bird"], ["elf","Эльфийка","C","fight","эльф","","rebel"],
    ["bard","Бард","R","support",null,"В таверне бард поёт про {h.a}. Немного привирает, но идёт следом.","common"],
    ["dwarf","Гном-кузнец","R","support",null,"Гном-кузнец за одну ночь перековывает клинок {h.g} и решает, что дальше без него никак.","orc"],
    ["dragon","Дракончик","L","fight",null,"Из яйца в разорённом гнезде вылупляется дракон. Маленький, но уже свой.","beast"]],
  detective:[
    ["rookie","Кадет Бенни","C","fight","кадет","","detective"], ["informant","Хромой Фрэнки","C","support","информатор","","common"], ["cabbie","Таксистка Роза","C","support","таксистка","","rebel"],
    ["singer","Певица Лулу","R","support",null,"В «Синей лампе» Лулу допевает последнюю песню, прячет в сумочку маленький пистолет и говорит, что тоже хочет посмотреть, чем всё кончится.","rebel"],
    ["newsboy","Газетчик Пип","R","support",null,"Мальчишка-газетчик Пип три дня ходит за {h.i} по пятам, и прогнать его уже бесполезно.","common"],
    ["dog","Пёс Барон","L","fight",null,"Бродячий пёс-ищейка берёт след у дома жертвы и больше не отходит от {h.g}.","beast"]],
  adventure:[
    ["guide","Проводник","C","support","проводник","","common"], ["monkey","Обезьянка","C","fight","обезьяна","","beast"], ["tribe","Вождь племени","C","fight","племя","","orc"],
    ["pilot","Пилот","R","support",null,"Гидроплан чихает, но садится на реку. Пилот готов лететь куда угодно за долю в находке.","rebel"],
    ["scholar","Профессор","R","support",null,"Старый профессор читает надписи, которые никто не может прочесть, и просит взять его с собой.","scientist"],
    ["jaguar","Ягуар","L","fight",null,"Ягуар, которого {h} вытащил{h?|а} из капкана, идёт следом и не отстаёт.","beast"]],
  romance:[
    ["granny","Бабушка","C","support","бабушка","","scientist"], ["friend","Лучший друг","C","support","друг","","common"], ["maid","Горничная","C","fight","горничная","","rebel"],
    ["poet","Поэт","R","fight",null,"Поэт из кафе продаёт стихи по поцелую за строчку и берётся помочь бесплатно.","common"],
    ["dog","Её собака","R","support",null,"Её собака выбирает {h.a} раньше, чем она сама.","beast"],
    ["matchmaker","Сваха","L","fight",null,"Старая сваха устроила сорок свадеб и уверена, что эта будет сорок первой.","wizard"]],
  horror:[
    ["neighbor","Соседка","C","support","соседка","","scientist"], ["cat","Чёрный кот","C","support","кот","","beast"], ["priest","Священник","C","fight","священник","","detective"],
    ["kid","Мальчик","R","support",null,"Соседский мальчик рисует то, что живёт в доме. Рисунки совпадают.","common"],
    ["medium","Медиум","R","fight",null,"Медиум говорит голосами тех, кто ушёл. Один из них просит помочь {h.d}.","wizard"],
    ["ghost","Добрый призрак","L","support",null,"Не все в этом доме враги. Девочка в старом платье берёт {h.a} за руку.","ghost"]],
  drama:[
    ["wife","Жена Мэй","DH","support",null,"","rebel"], ["husband","Муж Гарри","DH","support",null,"","common"], ["son","Сын Томми","DH","support",null,"","common"], ["daughter","Дочь Джун","DH","support",null,"","rebel"],
    ["mother","Мать Агата","DH","support",null,"","scientist"], ["father","Отец Сайлас","DH","support",null,"","common"], ["friend","Старый друг Мак","DH","support",null,"","common"], ["sister","Сестра Айрис","DH","support",null,"","rebel"],
    ["exwife","Бывшая жена Лорейн","DH","support",null,"","rebel"], ["exhusband","Бывший муж Рэй","DH","support",null,"","common"]],
};
const compDef = (g, id) => (COMPANIONS[g] || []).map(a => ({id:a[0], name:a[1], rar:a[2], role:a[3], ally:a[4], join:a[5], fb:a[6]})).find(c => c.id === id);
const compList = g => (COMPANIONS[g] || []).map(a => compDef(g, a[0]));

function recruit(f, ev, def){
  if (!def || f.comps.length >= 2 || f.comps.some(c => c.id === def.id)) return;
  const R = COMP_RAR[def.rar];
  const c = {...def, side:"comp", slot:f.comps.length, maxHp:Math.round(f.hero.maxHp * R.hp), atk:f.hero.atk * R.atk, alive:true, saved:false, si:f.si};
  c.hp = c.maxHp; f.comps.push(c);
  if (!def.ally) f.allies.push(def.name.toLowerCase());
  ev.push({t:"compJoin", c});
}
function recruitByAlly(f, ev, word){ recruit(f, ev, compList(f.setup.genre).find(c => c.ally === word)); }
function rareCompEvent(f){
  const S = STAGES[f.si]; if (!["mentor","trials"].includes(S.id) || f.comps.length >= 2) return null;
  const r = rnd(), rar = r < COMP_ODDS.L ? "L" : r < COMP_ODDS.L + COMP_ODDS.R ? "R" : null; if (!rar) return null;
  const pool = compList(f.setup.genre).filter(c => c.rar === rar && !f.comps.some(x => x.id === c.id)); if (!pool.length) return null;
  const c = pick(pool);
  return {title:c.name, text:c.join, hkey:"compjoin." + f.setup.genre + "." + c.id, beats:3, fn:(f, ev) => recruit(f, ev, c)};
}
const aliveComps = f => (f.comps || []).filter(c => c.alive);
function compsAssist(f, ev){ // ход героя: боевые попутчики бьют следом
  for (const c of aliveComps(f)) if (c.role === "fight" && f.foe && f.foe.hp > 0 && rnd() < 0.5){
    const dmg = c.atk * ACT_MULT[f.act] * (0.85 + rnd()*0.3); f.foe.hp -= dmg; ev.push({t:"compHit", c, d:f.foe, dmg});
  }
}
function compsIntercept(f, a, ev){ // ход врага: иногда удар достаётся попутчику
  const al = aliveComps(f); if (!al.length) return false;
  const c = al.find(c => rnd() < COMP_RAR[c.rar].aggro * (c.role === "fight" ? 1.3 : 0.8)); if (!c) return false;
  const crit = rnd() < (a.crit || 0.1), dmg = a.atk * ACT_MULT[f.act] * a.st.mul * (0.9 + rnd()*0.3) * (crit ? 1.6 : 1);
  c.hp -= dmg; ev.push({t:"compHurt", c, a, dmg, crit});
  if (c.hp <= 0){ c.alive = false; c.diedAt = f.si; f.compDeaths = (f.compDeaths || 0) + 1; f.hero.st.mul *= 1.1; f.allies = f.allies.filter(n => n !== c.name.toLowerCase()); ev.push({t:"compDie", c, by:a}); }
  return true;
}
function compsStageEnd(f, ev){ // после этапа: поддержка лечит
  if (f.hero.hp <= 0) return;
  for (const c of aliveComps(f)) if (c.role === "support" && f.hero.hp < f.hero.maxHp){ ev.push({t:"compSupport", c}); heal(f.hero, f.hero.maxHp * COMP_RAR[c.rar].heal, ev); }
}
function compsSave(f, ev){ // один раз вытаскивает героя с грани
  if (f.hero.hp <= 0 || f.hero.hp / f.hero.maxHp >= 0.22) return;
  const c = aliveComps(f).find(c => c.role === "support" && !c.saved); if (!c) return;
  c.saved = true; f.saves++; ev.push({t:"compSave", c}); heal(f.hero, f.hero.maxHp * COMP_RAR[c.rar].save, ev);
}

function makeMinion(f, role){
  const g = f.setup.genre, M = MINION_STATS[role];
  return fighter("villain", {name:CAST[g].minions[role], role:M.role, kit:MINION_KIT, minion:role, kinds:[g + "-" + role, role + "-" + g, role],
    maxHp:Math.round(f.hero.maxHp * M.hp * (1 + COMP_SCALE.minion * aliveComps(f).reduce((s, c) => s + COMP_RAR[c.rar].w, 0))), atk:f.hero.atk * M.atk, crit:0.08, special:0});
}

function startStage(f, ev, avoid){
  const S = STAGES[f.si];
  if (S.act !== f.act){ f.act = S.act; ev.push({t:"act", act:S.act}); }
  f.hero.st.actMul = 1;
  let deck = CAST[f.setup.genre].decks[S.id].filter(e => !e.when || e.when(f));
  if (avoid && deck.length > 1) deck = deck.filter(e => e !== avoid);
  if (!deck.length){ f.si++; f.phase = "start"; return; }
  const e = (!avoid && rareCompEvent(f)) || pick(deck);
  f.cur = e; f.left = e.beats || 3; f.foeBeat = 0;
  const mName = e.fight && e.fight !== "villain" && e.fight !== "boss" ? CAST[f.setup.genre].minions[e.fight] : "";
  const hkey = e.hkey || "deck." + f.setup.genre + "." + S.id + "." + CAST[f.setup.genre].decks[S.id].indexOf(e);
  const text = fillT(f, handPick(f, hkey, e.text), mName);
  f.story.push({si:f.si, title:e.title, text});
  ev.push({t:"stage", si:f.si, title:e.title, text, hkey});
  if (e.fn) e.fn(f, ev);
  if (e.ally) f.allies.push(e.ally);
  if (e.fight === "villain"){ f.foe = f.villain; f.foeCap = 4; }
  else if (e.fight === "boss"){
    const v = f.villain;
    v.hp = Math.min(v.hp, v.maxHp * (1 - Math.min(0.3, f.bossMalus)));
    v.st.stun = 0; v.st.miss = 0; v.st.buff = []; v.st.dot = [];
    if (!v.compScaled){ v.compScaled = true; const k = 1 + COMP_SCALE.boss * aliveComps(f).reduce((s, c) => s + COMP_RAR[c.rar].w, 0); v.maxHp = Math.round(v.maxHp * k); v.hp *= k; }
    f.foe = v; f.foeCap = 34; f.turn = 0;
    if (f.allies.length){ dealRaw(f, v, v.maxHp * 0.06 * Math.min(3, f.allies.length), ev, `Союзники (${f.allies.join(", ")}) бьют первыми по {t}`); }
  }
  else if (e.fight){ f.foe = makeMinion(f, e.fight); f.foeCap = 14; f.turn = 0; }
  if (e.fight) f.fights++;
  f.phase = "run";
  after(f, ev);
}
function genderOf(key){ try { return (BOOK_NOUNS.ru[key] || "m").split("|").pop(); } catch(e){ return "m"; } }
function fillT(f, t, m){ t = genderFill(f, t);
  return t.replace(/\{h\}/g, f.hero.short).replace(/\{v\}/g, f.villain.name).replace(/\{m\}/g, m || ""); }
function genderFill(f, t){
  const G = {h:genderOf(f.hero.short), v:genderOf(f.setup.genre + "-" + f.setup.antag)}, I = {m:0, f:1, n:2, pl:3};
  const K = {h:f.hero.short, v:f.setup.genre + "-" + f.setup.antag}, C = {n:0, g:1, d:2, a:3, i:4};
  return t.replace(/\{([hv])\?([^}]*)\}/g, (_, e, o) => { const a = o.split("|"); return a[Math.min(I[G[e]] || 0, a.length - 1)]; })
    .replace(/\{([hv])\.([gdai])\}/g, (m, e, c) => { try { const r = BOOK_NOUNS.ru[K[e]]; if (r) return r.split("|")[C[c]]; } catch(x){} return e === "h" ? f.hero.short : f.villain.name; });
}

function endStage(f, ev){
  compsStageEnd(f, ev);
  if (f.foe && !f.foe.boss && f.foe.hp > 0) ev.push({t:"flee", who:f.foe});
  if (f.foe && f.foe.boss && f.foe.hp > 0 && STAGES[f.si].boss){ f.bossResult = "open"; snapshot(f); }
  f.foe = null;
  f.si++;
  if (f.si >= STAGES.length || (STAGES[f.si].last && !f.bossResult)){ finishStory(f, ev); return; }
  f.phase = "start";
}
function snapshot(f){ f.finalHero = Math.max(0, f.hero.hp / f.hero.maxHp); f.finalBoss = Math.max(0, f.villain.hp / f.villain.maxHp); }
function finishStory(f, ev){ if (f.over) return; f.over = true; f.end = f.end || f.bossResult || "open"; ev.push({t:"end"}); }

function skipStage(f, ev){
  const last = f.story[f.story.length - 1];
  if (last && last.si === f.si){ last.skipped = true; }
  f.skipped.push(f.si);
  ev.push({t:"skip", si:f.si});
  endStage(f, ev);
}
function redraftStage(f, ev){
  const last = f.story[f.story.length - 1];
  if (last && last.si === f.si) f.story.pop();
  if (f.foe && !f.foe.boss) f.foe = null;
  if (f.foe && f.foe.boss) f.foe = null; // встреча в первом акте отменяется
  f.redrafts++;
  ev.push({t:"redraft", si:f.si});
  startStage(f, ev, f.cur);
}

function attack(f, a, d, ev){
  if (a.st.miss > 0){ a.st.miss--; ev.push({t:"miss", a, d}); return; }
  if (d.st.dodge > 0){ d.st.dodge--; ev.push({t:"dodge", a, d}); return; }
  let m = ACT_MULT[f.act] * a.st.mul * a.st.actMul * (a.kit.atkMod ? a.kit.atkMod(f, a) : 1);
  for (const b of a.st.buff){ m *= b.m; b.n--; }
  a.st.buff = a.st.buff.filter(b => b.n > 0);
  let dmg = a.atk * a.form * m * (0.55 + rnd()*0.9);
  const crit = rnd() < a.crit;
  if (crit){ dmg *= 1.8; f.crits++; }
  let sp = null;
  if (rnd() < a.special){ sp = a.kit.sp; f.specials++; ev.push({t:"special", a, d, sp}); dmg = a.kit.special(f, a, d, dmg, ev); }
  if (dmg <= 0) return;
  let target = d;
  if (a.st.mirror > 0){ a.st.mirror--; target = a; ev.push({t:"mirror", a}); }
  if (target.st.shield > 0){ target.st.shield--; ev.push({t:"block", a, d:target}); return; }
  if (target.kit.id === "time") dmg *= 0.33;
  target.hp -= dmg;
  ev.push({t:"hit", a, d:target, dmg, crit, sp});
}

function step(f){
  const ev = [];
  if (f.over) return ev;
  if (f.phase === "start"){ if (!f.sim && STAGES[f.si] && STAGES[f.si].act !== f.dirAct){ f.dirAct = STAGES[f.si].act; direct(f); } startStage(f, ev); f.beat++; pushHist(f); return ev; }
  if (f.foe){
    const a = f.turn % 2 === 0 ? f.hero : f.foe, d = a === f.hero ? f.foe : f.hero;
    for (const x of a.st.dot){ a.hp -= x.dmg; x.n--; ev.push({t:"dot", who:a, dmg:x.dmg}); }
    a.st.dot = a.st.dot.filter(x => x.n > 0);
    if (a.st.stun > 0){ a.st.stun--; ev.push({t:"stun", a}); }
    else if (a === f.hero){ attack(f, a, d, ev); compsAssist(f, ev); }
    else if (!compsIntercept(f, a, ev)) attack(f, a, d, ev);
    f.turn++; f.foeBeat++;
    if (f.foe.boss && STAGES[f.si].boss){ f.bossBeat++; if (f.foe.kit.id === "time") f.foe.hp -= 1.9; }
    after(f, ev);
    if (!f.over && f.foe && f.foeBeat >= f.foeCap) endStage(f, ev);
  } else {
    f.left--;
    if (f.left <= 0) endStage(f, ev);
  }
  f.beat++;
  if (f.beat % 2 === 0) f.ink = Math.min(10, f.ink + 1);
  pushHist(f);
  return ev;
}

function pushHist(f){
  const hp = Math.max(0, f.hero.hp / f.hero.maxHp);
  const bp = f.foe && f.foe.boss && STAGES[f.si] && STAGES[f.si].boss ? Math.max(0, f.foe.hp / f.foe.maxHp) : null;
  f.hist.push([hp, bp, f.beat, Math.min(f.si, STAGES.length - 1)]);
}

function after(f, ev){
  if (!f.over) compsSave(f, ev);
  const hp = Math.max(0, f.hero.hp / f.hero.maxHp);
  f.minHero = Math.min(f.minHero, hp);
  const isBoss = f.foe && f.foe.boss && STAGES[f.si].boss;
  if (isBoss){
    const vp = Math.max(0, f.foe.hp / f.foe.maxHp);
    const lead = hp - vp > 0.08 ? 1 : vp - hp > 0.08 ? -1 : 0;
    if (lead !== 0 && f.leader !== 0 && lead !== f.leader) f.swings++;
    if (lead !== 0) f.leader = lead;
  }
  if (f.over) return;
  const hd = f.hero.hp <= 0, fd = f.foe && f.foe.hp <= 0;
  if (isBoss && (hd || fd)){
    snapshot(f);
    if (hd){ f.end = fd ? "both" : "lose"; f.bossResult = f.end; finishStory(f, ev); return; }
    f.bossResult = "win"; ev.push({t:"foeDown", who:f.foe}); f.foe = null; f.left = 2; return;
  }
  if (hd){ f.end = "cut"; f.cutAt = f.si; finishStory(f, ev); return; }
  if (fd){
    if (f.foe.boss){ f.foe.hp = 1; ev.push({t:"flee", who:f.foe}); f.foe = null; f.left = 1; return; }
    ev.push({t:"foeDown", who:f.foe}); f.foe = null; f.left = 2;
  }
}

function targetOf(f, side){ return side === "hero" ? f.hero : f.foe; }
function cardCost(f, id, side){ return CARDS[id].ink + (side === "villain" && f.foe && f.foe.kit.id === "narrator" ? 1 : 0); }
function liveCost(f, id){ return Math.round(CARDS[id].live * (1 + 0.5 * (f.used[id] || 0)) * (1.25 - 0.05 * f.setup.skills.dialog)); }
function cardUsable(f, id){
  const c = CARDS[id];
  if (f.over || f.phase !== "run" || f.ink < c.ink) return false;
  if (c.needsFoe && !f.foe) return false;
  if (c.noBoss && (STAGES[f.si].boss || STAGES[f.si].last)) return false;
  return true;
}

function playCard(f, id, side){
  const c = CARDS[id];
  if (!cardUsable(f, id)) return null;
  const t = c.noTarget ? null : targetOf(f, side);
  if (!c.noTarget && !t) return null;
  const cost = cardCost(f, id, side);
  if (f.ink < cost) return null;
  const ev = [];
  const loss = liveCost(f, id);
  f.ink -= cost; f.live = Math.max(0, f.live - loss); f.used[id] = (f.used[id] || 0) + 1; f.cards++;
  ev.push({t:"card", id, side:c.noTarget ? null : side, who:t, loss});
  const bossBefore = f.foe && f.foe.boss && STAGES[f.si].boss;
  c.apply(f, t, ev);
  after(f, ev);
  if (bossBefore && f.bossResult && f.bossResult !== "open") f.cardKill = true;
  if (!f.sim && !f.over) direct(f, id); // рука автора меняет положение дел: режиссёр переснимает остаток главы с нового места
  return ev;
}

const OUTCOMES = {
  epic:{name:"Эпос", lit:68, read:90, desc:"Герой победил, когда от него почти ничего не осталось. Читатели будут пересказывать последнюю главу друг другу."},
  saga:{name:"Героическая история", lit:55, read:76, desc:"Классика: тяжёлая, но честная победа. Такие книги читают в поездах и дарят на праздники."},
  solid:{name:"Крепкий приключенческий роман", lit:40, read:60, desc:"Герой победил с запасом. Читать приятно, но за героя никто не волновался."},
  cardboard:{name:"Картонный злодей", lit:20, read:34, desc:"Злодей не представлял угрозы. Критики спросят, зачем он вообще был нужен."},
  pyrrhic:{name:"Пиррова победа", lit:86, read:72, desc:"Герой и злодей пали в одной сцене. Финал, о котором спорят."},
  tragedy:{name:"Трагедия", lit:90, read:58, desc:"Герой погиб в шаге от победы. Критики в восторге, читатели плачут."},
  drama:{name:"Драма", lit:64, read:44, desc:"Герой проиграл, но заставил злодея заплатить. Горькая, взрослая книга."},
  rout:{name:"Разгром", lit:24, read:18, desc:"Злодей смял героя без борьбы. Читатель закрывает книгу на середине."},
  open:{name:"Открытый финал", lit:58, read:36, desc:"Оба выжили, конфликт остался висеть. Часть читателей ждёт продолжения, часть злится."},
  cut:{name:"Оборванная история", lit:34, read:16, desc:"Герой погиб, так и не встретив главного злодея. Читатель чувствует себя обманутым, критики называют это смелостью."},
};

function classify(f){
  if (f.end === "cut") return "cut";
  if (f.end === "both") return "pyrrhic";
  if (f.end === "open") return "open";
  const hp = f.finalHero, vp = f.finalBoss;
  if (f.end === "win") return hp <= 0.12 ? "epic" : hp <= 0.35 ? "saga" : hp <= 0.6 ? "solid" : "cardboard";
  return vp <= 0.12 ? "tragedy" : vp <= 0.35 ? "drama" : "rout";
}

