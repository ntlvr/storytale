/* ===== v98: арт Детектива ===== */
function SC_DIR(){ return (typeof ui !== "undefined" && (ui.genre === "detective" || ui.genre === "drama")) ? (ui.genre === "drama" ? "art/sc-drama/" : "art/sc-detective/") : "art/sc/"; }
Object.assign(PT_IMG, {inspector:"art/pt-inspector.jpg", reporter:"art/pt-reporter.jpg", coroner:"art/pt-coroner.jpg", widow:"art/pt-widow.jpg", banker:"art/pt-banker.jpg", professor:"art/pt-professor.jpg",
  "c-rookie":"art/cp-rookie.jpg", "c-informant":"art/cp-informant.jpg", "c-dog":"art/cp-dog.jpg", "c-cabbie":"art/cp-cabbie.jpg", "c-singer":"art/cp-singer.jpg", "c-newsboy":"art/cp-newsboy.jpg"});


/* ===== v99: Детектив — карточки, фото и перки для событий расследования ===== */
const DBI = {
  start:[["Начало","Город под дождём","Обычный вечер"], "", "Кто такой сыщик и как он жил до этого дела. Чем выше Стиль, тем ярче первая сцена."],
  hook:[["Тело","Убийство","Смерть в кабинете"], "", "Убийство, с которого начинается дело. Кто жертва, зависит от сыщика и злодея, а способ убийства уже что-то говорит об убийце."],
  "hook.missing":[["Пропажа","Человек исчез","Пустая комната"], "", "Дело начинается не с трупа, а с пропажи. Тело найдут позже."],
  "hook.theft":[["Кража","Пропавший сейф","Тихое дело"], "", "Сначала это просто кража. Убийство случится чуть позже, и кража окажется его началом."],
  "hook.blackmail":[["Шантаж","Письма без подписи","Плати или все узнают"], "", "Сначала к сыщику приходят с шантажом. Через несколько дней шантаж станет убийством."],
  "hook.fire":[["Пожар","Горит дом","Проводка?"], "", "Пожар, который прячет убийство. Пожарные верят в проводку, сыщик нет."],
  "hook.frame":[["Подстава","Улика против сыщика","Сыщик под подозрением"], "", "Убийца подбрасывает улику против самого сыщика. Теперь дело ещё и про его собственную шкуру."],
  found:[["Тело найдено","Поиски кончились","Теперь это убийство"], "", "Пропажа или кража оборачивается убийством."],
  link:[["Связь с сыщиком","Это личное","Не случайная жертва"], "g", "Выясняется, что жертва была связана с сыщиком и его старой историей. Связь открывают Персонажи."],
  "goal.frame":[["Своя шкура","Снять подозрение","Неделя до суда"], "", "Сыщик ищет убийцу, чтобы оправдаться самому."],
  goal:[["Дело взято","Личное дело","Сыщик берётся"], "", "Сыщик решает найти убийцу. Как именно он за это берётся, зависит от его архетипа."],
  refuse:[["Сыщик медлит"], "", "Сначала сыщик не хочет ввязываться. Так ведут себя Невинные и Славные малые."],
  suspects:[["Трое под подозрением","Три фамилии","Круг подозреваемых"], "", "В деле трое подозреваемых. Убийца один из них, и до поворота синопсис не называет его имени."],
  sign:[["Повод подозревать"], "", "Почему этого человека вообще подозревают."],
  lie:[["Первая ложь","Алиби трещит","Кто-то врёт"], "", "Один из подозреваемых врёт на допросе. Не обязательно потому, что убил: у каждого своя тайна."],
  OBJ:[["Улика","Мелочь на месте","Вещь не на месте"], "", "Сыщик находит вещь, которая потом щёлкнет на повороте. Хороший Сюжет показывает её заранее, но не объясняет."],
  PHYS:[["Тело говорит","След на теле","Экспертиза"], "", "Тело рассказывает больше, чем рапорт. Эта деталь потом укажет на убийцу."],
  WIT:[["Свидетель","Кто-то видел","Показания"], "", "Свидетель вспоминает деталь, которая пока ничего не значит, а потом решает всё."],
  PROOF:[["Доказательство","Железная улика","Козырь"], "", "Сыщик добывает то, чем можно прижать убийцу. Без этого правду можно знать, но нельзя доказать."],
  TRAP:[["Ловушка","Наживка","Убийца попался"], "", "Сыщик ставит ловушку, и убийца сам выходит на свет. Поздно, но лучше, чем никогда."],
  rare:[["Неожиданный ход","Ход конём","Никто не ждал"], "g", "Ход из биографии сыщика, с помощью напарника или ценой жертвы. Такие ходы открывает Креативность."],
  fail:[["Осечка","Тупик","Пустой след"], "b", "Шаг расследования не удался. Сыщику придётся искать другой путь."],
  vtrace:[["Кто-то заметает","Чужие следы","Тень убийцы"], "", "Читатель замечает, что убийца заметает следы. Хороший Сюжет потом это объяснит."],
  "vtrace.last":[["Убийца спешит","Часы тикают"], "", "Убийца делает последний шаг своего плана. Времени почти не осталось."],
  dangle:[["Оборванная нить"], "b", "Читатель видел след или ложь, но они так ничем и не кончились. Так ошибается слабый Сюжет."],
  false:[["Ложный след","Подброшенная улика","Слишком удобно"], "", "Улика указывает на невиновного. Её подбросил хитрый убийца."],
  accuse:[["Не тот человек","Арест","Дело закрыто?"], "", "Сыщик обвиняет не того. Низшая точка истории: настоящий убийца на свободе."],
  doubt:[["Чутьё","Сыщик не верит","Слишком гладко"], "g", "Сыщик не поверил слишком удобной улике. Сильный Сюжет и трезвый характер."],
  body2:[["Второе тело","Свидетеля убрали"], "", "Убийца убирает свидетеля. Теперь дело ещё и про вину сыщика."],
  mtrace:[["Странный напарник","Звонок из автомата","Лишние вопросы"], "", "Напарник сыщика ведёт себя странно. Внимательный читатель это запомнит."],
  "twist.click":[["Улика щёлкнула","Всё сходится","Имя названо"], "g", "Деталь, которую читатель видел раньше, вдруг указывает на убийцу. Так работает честный детектив."],
  "twist.trace":[["Маски сброшены","Скрытый ход"], "g", "Скрытый ход убийцы выходит наружу и называет его имя."],
  "twist.mole":[["Крот","Свой среди чужих","Удар в спину"], "g", "Напарник сыщика всё это время работал на убийцу. Редкий поворот, его открывает Креативность."],
  "twist.cheat":[["Крот из ниоткуда"], "b", "Напарник вдруг оказывается предателем, хотя ничто этого не предвещало."],
  cleared:[["Чужая тайна","Невиновен","Не за то"], "", "Выясняется, почему подозреваемый врал. Его тайна стыдная, но к убийству отношения не имеет."],
  motive:[["Мотив","Зачем он это сделал"], "", "Становится ясно, почему убийце понадобилась смерть жертвы."],
  "strike.c":[["Удар в больное","По старой ране","Яд сомнения"], "", "Хитрый убийца бьёт точно в слабость сыщика, и сыщик поддаётся."],
  "strike.res":[["Не поддался","Выстоял"], "g", "Убийца бил в слабость сыщика, но тот выдержал. Это заслуга Персонажей."],
  strike:[["Угроза","Ночные гости","Предупреждение"], "", "Прямой убийца давит силой: стрельба, погромы, засады."],
  beat:[["Победа над собой","Перелом","Другой человек"], "g", "Сыщик справляется со своей слабостью. Это его внутренняя арка."],
  argue:[["Разговор начистоту","Правда в лицо"], "g", "Напарник говорит сыщику в лицо о его слабости. Отвечают Диалоги."],
  join:[["Напарник","Новый союзник","Нас двое"], "", "К сыщику присоединяется напарник."],
  death:[["Потеря напарника","Пустое место"], "", "Напарник погибает. Теперь у разгадки есть цена."],
  react:[["Убийца огрызается","Ответный удар"], "", "Убийца понимает, что раскрыт, и отвечает."],
  "finale.win":[["Разоблачение","Лицом к лицу","Крыша"], "", "Сыщик и убийца сходятся лицом к лицу. Исход зависит от того, что сыщик успел доказать."],
  "finale.x":[["Убийца уходит","Проигранная крыша"], "", "Развязка не в пользу сыщика."],
  "finale.wrong":[["Не тот за решёткой"], "", "За чужое убийство сидит невиновный. Горький нуарный финал."],
  "finale.deus":[["Признание с неба"], "b", "Убийца сам во всём признаётся без единой улики. Так ошибается слабый Сюжет."],
  "epi":[["Что было потом","Утро после дождя"], "", "Что стало с сыщиком после дела."], "epi.x":[["Что осталось","Пустой стол"], "", "Что осталось от сыщика после дела."],
  cut:[["Рукопись обрывается"], "b", "Книга обрывается, не дойдя до развязки."]};
Object.assign(BEAT_SK, {suspects:"plot", sign:"chars", lie:"chars", false:"plot", accuse:"chars", doubt:"chars", body2:"plot", mtrace:"creativity", cleared:"plot", motive:"chars", found:"plot", link:"chars"});
function dBeatKey(b, R){
  switch (b.kind){
    case "hstep": return !b.ok ? "fail" : b.rare && b.cond !== "PROOF" && b.cond !== "TRAP" ? "rare" : b.cond;
    case "vtrace": return b.dangle ? "dangle" : b.last ? "vtrace.last" : "vtrace";
    case "lie": return b.dangle ? "dangle" : "lie";
    case "twist": return R.ev.includes("cheat") && b.tw === "mole" ? "twist.cheat" : "twist." + (b.tw || "click");
    case "strike": return R.meta.vCun ? (b.res ? "strike.res" : "strike.c") : "strike";
    case "finale": return R.meta.deus ? "finale.deus" : R.meta.wrong ? "finale.wrong" : b.ok ? "finale.win" : "finale.x";
    case "hook": return R.meta && R.meta.hook && R.meta.hook !== "murder" && DBI["hook." + R.meta.hook] ? "hook." + R.meta.hook : "hook"; // v171: у e2 hook = raid/take — таких ключей нет
    case "goal": return R.meta && R.meta.hook === "frame" ? "goal.frame" : "goal";
    case "epi": { const fin = R.beats.find(x => x.kind === "finale"); return fin && !fin.ok ? "epi.x" : "epi"; }
  }
  return b.kind;
}
const _v99BeatInfo = beatInfo;
beatInfo = function(b, R, S){
  if (SIMG_CUR !== "detective" || !R || !S) return _v99BeatInfo(b, R, S);
  const d = b.kind === "mono" ? (R.ev.includes("mono") ? [["Монолог по бумажке"], "b", "Убийца зачитывает свой план, как доклад. Так звучит злодей при слабых Диалогах."] : [[S.dialog >= 7 ? "Голос убийцы" : "Убийца объясняется"], S.dialog >= 7 ? "g" : "", "На крыше убийца говорит, зачем ему всё это. Чем выше Диалоги, тем живее звучит реплика."]) : DBI[dBeatKey(b, R)] || [[b.kind], "", ""];
  if (b._lab) return [b._lab, d[1], d[2]];
  if (ui._btR !== R){ ui._btR = R; ui._btUsed = new Set(); ui._btSalt = Math.floor(Math.random() * 997); }
  let lab = b.kind === "join" && b.comp ? capS(b.comp) + " рядом" : null;
  if (!lab){ const P = d[0], h = bHash(b.text + b.si + b.kind) + (ui._btSalt || 0); lab = P[h % P.length]; for (let i = 0; i < P.length && ui._btUsed.has(lab); i++) lab = P[(h + i + 1) % P.length]; }
  ui._btUsed.add(lab); b._lab = lab; return [lab, d[1], d[2]];
};
// фото для карточек Детектива (имена файлов из листов sc-detective)
const EDB_SCENE_D = ["village","book","book","thread","camp","sword","betray","gates","thread","shadow","duel","dawn"];
function dScene(b, R, fin, cp, vp){
  switch (b.kind){
    case "start": return ["village","dawn"]; case "hook": return R && R.meta && R.meta.hook === "fire" ? ["fire","book"] : ["book","shadow"]; case "found": return ["shadow","storm"]; case "link": return ["book","thread"]; case "goal": return ["oath","thread"]; case "refuse": return ["camp","village"];
    case "suspects": return ["thread","camp"]; case "sign": return ["camp"]; case "lie": return ["camp","speech"];
    case "hstep": if (!b.ok) return ["storm","thread"]; if (b.rare && b.comp) return [cp(b),"book"]; return ({OBJ:["book","sword"], PHYS:["book","sword"], WIT:["shadow","camp"], PROOF:["thread","book"], TRAP:["gates","shadow"]})[b.cond] || ["book"];
    case "vtrace": return ["shadow","fire"]; case "false": return ["sword","betray"]; case "accuse": return ["gates","army"]; case "doubt": return ["thread","book"];
    case "body2": return ["fire","storm"]; case "mtrace": return [cp(b),"betray","shadow"]; case "twist": return b.tw === "mole" ? [cp(b),"betray"] : ["thread","betray"];
    case "cleared": return ["dawn","gates"]; case "motive": return ["throne","book"]; case "strike": return ["betray","fire","army"]; case "react": return ["army","fire"];
    case "beat": return ["dawn","oath"]; case "argue": return ["camp",cp(b)]; case "join": return [cp(b),"camp"]; case "death": return [cp(b),"fire"];
    case "mono": return [vp,"speech"]; case "finale": return R && R.meta && R.meta.deus ? ["speech","duel"] : ["duel","storm"];
    case "epi": return fin && fin.ok === false ? ["throne","village"] : ["dawn","village"]; case "cut": return ["thread"];
  }
  return null;
}
// перки расследования
const _v99PerkDefs = simPerkDefs;
simPerkDefs = function(){ _v99PerkDefs();
  Object.assign(PERKS, {herring:["Ложный след", 2, 3, "Читатель вместе с сыщиком шёл по ложному следу, и разгадка его переворачивает."],
    mole:["Крот", 3, 2, "Напарник сыщика работал на убийцу, и следы этого были видны заранее."],
    cheat:["Крот из ниоткуда", -2, -2, "Напарник вдруг оказывается предателем, хотя ничто этого не предвещало."],
    wrongman:["Не тот человек", 2, 1, "За чужое убийство сидит невиновный. Горький нуарный финал."]});
  Object.assign(EVENT_PAIR, {herring:"invent", mole:"invent", cheat:"invent", wrongman:"psych"});
  Object.assign(SIM_STAGE, {herring:"Сюжет", mole:"Креативность", cheat:"Сюжет", wrongman:"Персонажи"});
};
Object.assign(SHAPE_TIP, {"чистое раскрытие":"Убийца пойман, и никто из близких сыщика не погиб.", "раскрыто ценой":"Убийца пойман, но сыщик потерял напарника.",
  "горькое раскрытие":"Убийца пойман, но слабость сыщика осталась при нём.", "правда без доказательств":"Сыщик знает, кто убил, но доказать не может.",
  "посадили не того":"За чужое убийство сидит невиновный.", "убийца ушёл":"Убийца остаётся на свободе."});
const _v99Reveal = simRevealHTML;
simRevealHTML = function(R, f){
  if (SIMG_CUR !== "detective") return _v99Reveal(R, f);
  const VD = SIMF_VILLAINS[f.setup.antag], HD = SIMF_HEROES[f.setup.protag]; if (!VD || !HD) return "";
  const fem = VD.f.gen === "f", mm = R.meta.mm && R.meta.mole ? ` <span>А придумал всё напарник сыщика.</span>` : "";
  return `<p class="syn-reveal" style="--d:${(ui.beatsDur || 1).toFixed(2)}s"><b>Убийца — ${esc(VD.full)}.</b> ${fem ? "Она хотела" : "Он хотел"} ${esc(R.meta.aim)}.${f.setup.skills.chars >= 4 ? ` <span>${esc(capS(R.meta.why))}.</span>` : ""}${mm}</p>`;
};
// машинка в бою Детектива печатает ту же историю, что потом окажется в синопсисе (бой и книга предпросчитаны по одному сиду)
const _v99Narrate = narrate;
narrate = function(e){
  if (e && e.t === "stage" && SIMG_CUR === "detective" && ui.f && ui.f.setup.genre === "detective" && ui.preBeats){
    const bs = ui.preBeats.filter(b => b.si === e.si && b.text && b.kind !== "finale" && b.kind !== "epi");
    if (bs.length) e = Object.assign({}, e, {text:bs.slice(0, 2).map(b => b.text).join(" ")});
  }
  return _v99Narrate(e);
};
// v114: в Детективе стычки — не драка, а допросы, блеф и давление. Кулаками может работать только инспектор Корд и только с громилами
function detPhys(){ const fo = ui.f && (ui.dispFoe || ui.f.foe); return ui.genre === "detective" && ui.protag === "inspector" && !!(fo && fo.minion); }
function detMind(){ return ui.genre === "detective" && !detPhys(); }
const _v114Narrate = narrate;
narrate = function(e){
  if (!e || ui.genre !== "detective" || !ui.f) return _v114Narrate(e);
  const H = HC(), C = CC(), N = fi => fi ? nm(fi) : "";
  moleCheck(e); mmCheck(e);
  const MC = ui.mmComp, MT = ui.moleTurn;
  // v118: перешедший к злодею крот/кукловод больше не помогает сыщику — ни в драке с громилами, ни в «союзниках» перед крышей
  if ((MT || MC) && /^comp(Hit|Hurt|Support|Save|Die)$/.test(e.t) && (e.c === MT || e.c === MC)){ bookEvent(e); return; }
  if ((MT || MC) && e.t === "raw" && e.text && /^Союзники \(/.test(e.text)){ const LB = {rookie:"кадет", informant:"информатор", cabbie:"таксистка"}, gone = [MT, MC].filter(Boolean).map(c => LB[c.id]).filter(Boolean);
    const m = e.text.match(/^Союзники \(([^)]*)\)/), left = m ? m[1].split(", ").filter(x => !gone.includes(x)) : [];
    if (!left.length){ bookEvent(e); return; } e = Object.assign({}, e, {text:e.text.replace(/^Союзники \([^)]*\)/, `Союзники (${left.join(", ")})`)}); }
  if (detPhys() && H.phys){ const s = H.ph, cl = COMP_LINES.detective, mh = C.minionHits, fo = ui.dispFoe || ui.f.foe, pl = fo && C.minions && fo.name === C.minions.mob; H.ph = H.phys; COMP_LINES.detective = COMP_LINES.any;
    if (pl) C.minionHits = ["{m} бьют исподтишка.", "{m} не дают пройти.", "{m} наседают.", "{m} заходят со спины."];
    if (e.t === "special" && e.a && e.a.side === "hero" && e.sp){ bookEvent(e); logLine("spec", `«${e.sp.name}». Корд бьёт первым, пока ${pl ? "громилы ещё переглядываются" : "противник ещё примеривается"}.`); return; }
    try { return _v114Narrate(e); } finally { H.ph = s; COMP_LINES.detective = cl; C.minionHits = mh; } }
  if (MT && !MC){
    if (e.t === "hit" && e.a === ui.f.foe && ui.f.foe.boss && Math.random() < 0.35){ const V = VC(), sv = V.ph, P = mmPh(MT); V.ph = Object.assign({}, sv, {hit:P.hit, crit:P.crit}); try { return _v114Narrate(e); } finally { V.ph = sv; } }
  }
  if (MC){
    const V = VC(), sv = V.ph; V.ph = mmPh(MC);
    try {
      if (e.t === "special" && e.a === ui.f.foe){ bookEvent(e); logLine("spec", `«Двойная игра». ${capS(MC.name)} выкладывает всё, что сыщик доверил ${mmG(MC, "ему", "ей")} за эти недели.`); return; }
      if (e.t === "end" || (e.t === "hit" && e.a === ui.f.foe)) return _v114Narrate(e);
    } finally { V.ph = sv; }
  }
  const minion = !!(ui.f.foe && ui.f.foe.minion), PL = fi => !!(fi && fi.minion && C.minions && fi.name === C.minions.mob), pv = (fi, a, b) => PL(fi) ? b : a;
  switch (e.t){
    case "miss": bookEvent(e); logLine("", pick1([`${N(e.a)} ${pv(e.a, "задаёт", "задают")} пустой вопрос.`, `${N(e.a)} не ${pv(e.a, "находит", "находят")} нужных слов.`])); return;
    case "dodge": bookEvent(e); logLine("", pick1([`${N(e.d)} ${pv(e.d, "уходит", "уходят")} от ответа.`, `${N(e.d)} ${pv(e.d, "пропускает", "пропускают")} это мимо ушей.`])); return;
    case "block": bookEvent(e); logLine("", "Вопрос повисает в воздухе: в дверь как раз стучат."); return;
    case "stun": bookEvent(e); logLine("", `${N(e.a)} ${pv(e.a, "теряется и молчит", "теряются и молчат")}.`); return;
    case "dot": bookEvent(e); logLine("", `Сомнения не дают покоя: ${N(e.who)} (−${Math.round(e.dmg)}).`); lowCheck(); return;
    case "special": if (minion && e.a && e.a.side === "hero" && H.min){ bookEvent(e); logLine("spec", `«${e.sp.name}». ${pick1(H.min)}`); return; } break;
    case "flee": if (PL(e.who)){ bookEvent(e); logLine("", `${e.who.name} отступают.`); return; } break;
    case "foeDown": if (PL(e.who)){ bookEvent(e); logLine("", `${e.who.name} расступаются: путь свободен.`); return; } break;
    case "raw": if (e.text){ let t = e.text;
      if (/^Союзники \(/.test(t)) t = t.replace(/ бьют первыми по \{t\}$/, " первыми берут в оборот: {t}");
      else if (/Это бьёт по \{t\}$/.test(t)) t = t.replace(/Это бьёт по \{t\}$/, "Досталось: {t}");
      else t = t.replace(/ (бьёт |бьют |задевает )?(по )?\{t\}$/, ". Досталось: {t}");
      return _v114Narrate(Object.assign({}, e, {text:t})); } break;
    case "hit":
      if (e.a === e.d){ bookEvent(e); logLine("", `${N(e.a)} проговаривается и сам${e.a.side === "hero" && HD_FEM() ? "а" : ""} себя выдаёт. (−${Math.round(e.dmg)})`); lowCheck(); return; }
      if (minion && e.a && e.a.minion && C.minionMind){ const s = C.minionHits; C.minionHits = PL(e.a) ? C.minionMindPl : C.minionMind; try { return _v114Narrate(e); } finally { C.minionHits = s; } }
      if (minion && e.a && e.a.side === "hero" && H.min){ const s = H.ph; H.ph = Object.assign({}, s, {hit:H.min, crit:H.min}); try { return _v114Narrate(e); } finally { H.ph = s; } }
  }
  return _v114Narrate(e);
};
function pick1(a){ return a[Math.floor(Math.random() * a.length)]; }
function HD_FEM(){ return ui.protag === "reporter"; }
if (typeof COMP_LINES !== "undefined" && COMP_LINES.detective){ const D = COMP_LINES.detective;
  D.hit = (D.hit || []).concat(["{c} {c?напоминает|напоминают} про алиби, которое не сходится.", "{c} {c?смотрит|смотрят} на собеседника так, что тот начинает оправдываться."]);
  D.hurt = ["Собеседник ловит на слове попутчика: {c}.", "{c} {c?теряется|теряются} под чужим взглядом."]; }

// v116: попутчик-кукловод становится боссом финала (только отображение: бой уже просчитан тем же сидом)
function mmG(c, m, f){ return (typeof genderOf === "function" ? genderOf("comp-detective-" + c.id) : "m") === "f" ? f : m; }
function mmPh(c){ const N = capS(c.name), g = (m, f) => mmG(c, m, f);
  return {hit:[`${N} спокойно перечисляет все промахи сыщика.`, `${N} напоминает, кто всё это время был рядом.`, `${N} смеётся: сыщик сам рассказывал ${g("ему", "ей")} все планы.`, `${N} бьёт в самое больное: в доверие.`],
    crit:[`${N} выкладывает то, что сыщик рассказал по секрету!`, "Одна фраза, и сыщик понимает, как давно его водили за нос!"], low:[`${N} впервые перестаёт улыбаться.`],
    win:`${N} уходит с крыши, даже не оглянувшись.`, lose:`${N} остаётся на краю крыши ${g("один", "одна")}. Играть больше не с кем.`}; }
function mmCheck(e){
  const f = ui.f; if (ui.mmComp || !f || ui.genre !== "detective" || !ui.preBeats || !f.foe || !f.foe.boss || (f.si || 0) < 9) return;
  if (!ui.preBeats.some(b => b.kind === "finale" && b.mm)) return;
  const tb = ui.preBeats.find(b => b.kind === "twist" && b.tw === "mole"), nm0 = tb && tb.comp ? tb.comp.toLowerCase() : "";
  const id0 = tb && tb.comp ? compIdByName("detective", tb.comp) : "", c = (f.comps || []).find(x => id0 && x.id === id0) || (f.comps || []).find(x => x.name.toLowerCase() === nm0) || (f.comps || []).find(x => /^(rookie|informant|cabbie|singer)$/.test(x.id) && x.alive);
  if (!c) return;
  ui.mmComp = c; const N = capS(c.name);
  f.foe.name = N; f.foe.role = "Кукловод"; f.foe.kinds = ["comp-detective-" + c.id, ...(f.foe.kinds || [])];
  if (wv && wv.cst && wv.cst[c.id]) wv.cst[c.id].deadAt = 0;
  setTimeout(() => { try { showOverlay("Кукловод", N, true); logLine("crit", `${N} переходит на другую сторону крыши. Всё это время ${mmG(c, "он", "она")} играл${mmG(c, "", "а")} против сыщика.`);
    const pt = PT_IMG["c-" + c.id], VD = SIMF_VILLAINS[ui.antag];
    document.querySelectorAll("img").forEach(im => { if (pt && PT_IMG[ui.antag] && im.getAttribute("src") && im.getAttribute("src").indexOf(PT_IMG[ui.antag].replace(/\?.*$/, "")) >= 0) im.setAttribute("src", pt); });
    document.querySelectorAll("b, div, span, h3, p").forEach(el => { if (el.children.length === 0 && VD && el.textContent.trim().toLowerCase() === VD.full.toLowerCase()) el.textContent = c.name; else if (el.children.length === 0 && VD && VD.L && el.textContent.trim() === capS(VD.L.n)) el.textContent = "Всегда рядом с сыщиком"; });
  } catch (x){} }, 900);
}
const _v116Start = startFight;
startFight = function(){ ui.mmComp = null; ui.moleTurn = null; return _v116Start.apply(this, arguments); };
const _v116Comps = drawComps;
drawComps = function(g, now){ const f = ui.f, X = ui.moleTurn || ui.mmComp; if (!X || !f || !f.comps) return _v116Comps(g, now);
  if (ui.moleTurn && !ui.mmComp && ui.dispFoe && !ui.dispFoe.minion){ try { wv.st.mole = wv.st.mole || fstate(); POS.mole = POS.villain + 26; drawFighter(g, "mole", ["comp-detective-" + ui.moleTurn.id], now); } catch (x){} }
  const o = f.comps; f.comps = o.filter(c => c !== ui.mmComp && c !== ui.moleTurn); try { return _v116Comps(g, now); } finally { f.comps = o; } };
const _v116Tags = compTags;
compTags = function(fi){ const f = ui.f; if (!(ui.mmComp || ui.moleTurn) || !f || !f.comps) return _v116Tags(fi); const o = f.comps; f.comps = o.filter(c => c !== ui.mmComp && c !== ui.moleTurn); try { return _v116Tags(fi); } finally { f.comps = o; } };
// шкалы: «Здоровье» только у инспектора Корда и у громил в его драке, у остальных «Воля»
if (typeof CAST !== "undefined" && CAST.detective) Object.defineProperty(CAST.detective, "bars", {configurable:true, get(){ return [ui.protag === "inspector" ? "Здоровье" : "Воля", (typeof detPhys === "function" && detPhys()) ? "Здоровье" : "Воля"]; }});
// v116: на итоге досье переходит на кукловода-попутчика
const _v116Layout = simLayout;
simLayout = function(f, r, title){ _v116Layout(f, r, title);
  try { const R = ui.simR; if (!R || !R.meta || !R.meta.mmBoss || !R.meta.mole || ui.genre !== "detective") return;
    const sec = document.querySelector(".edr"), VD = SIMF_VILLAINS[f.setup.antag]; if (!sec) return;
    const c = (f.comps || []).find(x => x.id === R.meta.mole), nmC = c ? capS(c.name) : "Напарник", fem = c && mmG(c, "m", "f") === "f";
    const h4 = sec.querySelector(".edr-l h4"); if (h4) h4.textContent = "Досье кукловода";
    const vn = sec.querySelector(".edr-vn"); if (vn) vn.textContent = nmC;
    const ph = sec.querySelector(".edr-l .ed-ph"); if (ph && c && PT_IMG["c-" + c.id]) ph.innerHTML = edPhoto("c", "c-" + c.id);
    const g = sec.querySelector(".ed-goal"); if (g) g.textContent = `Всё придумал${fem ? "а" : ""} ${fem ? "она" : "он"}. ${capS(VD ? VD.full : "Злодей")} лишь исполнял${VD && VD.f.gen === "f" ? "а" : ""}, чтобы ${R.meta.aim}.`;
  } catch (x){ console.warn("v116 mm layout", x); } };

// v117: раскрытый крот уходит к злодею и в финале стоит против героя
function moleCheck(e){
  const f = ui.f; if (ui.moleTurn || !f || ui.genre !== "detective" || !ui.preBeats || (f.si || 0) < 8) return;
  const tb = ui.preBeats.find(b => b.kind === "twist" && b.tw === "mole"); if (!tb) return;
  const nm0 = tb.comp ? tb.comp.toLowerCase() : "", id0 = tb.comp ? compIdByName("detective", tb.comp) : "", c = (f.comps || []).find(x => id0 && x.id === id0) || (f.comps || []).find(x => x.name.toLowerCase() === nm0); if (!c) return;
  ui.moleTurn = c; const N = capS(c.name);
  setTimeout(() => { try { showOverlay("Крот", N, true); logLine("crit", `${N} отходит от сыщика и встаёт рядом со злодеем. Всё это время ${mmG(c, "он", "она")} работал${mmG(c, "", "а")} на другую сторону.`); } catch (x){} }, 700);
}


