/* ===== v54: Фантастика и Антиутопия — словарь, строки книги ===== */
Object.assign(BOOK_NOUNS.ru, {
  "scifi-ai":"АРГУС|АРГУСА|АРГУСУ|АРГУСА|АРГУСОМ|m", "scifi-admiral":"адмирал Крейн|адмирала Крейна|адмиралу Крейну|адмирала Крейна|адмиралом Крейном|m", "scifi-swarm":"Рой|Роя|Рою|Рой|Роем|m",
  "scifi-guard":"дроид охраны|дроида охраны|дроиду охраны|дроида охраны|дроидом охраны|m", "scifi-mob":"ремонтные дроны|ремонтных дронов|ремонтным дронам|ремонтных дронов|ремонтными дронами|pl",
  "scifi-lt":"начальник охраны|начальника охраны|начальнику охраны|начальника охраны|начальником охраны|m",
  "comp-scifi-captain":"старый капитан|старого капитана|старому капитану|старого капитана|старым капитаном|m", "comp-scifi-robot":"робот-уборщик|робота-уборщика|роботу-уборщику|робота-уборщика|роботом-уборщиком|m",
  "comp-scifi-medic":"медик|медика|медику|медика|медиком|m", "comp-scifi-android":"андроид|андроида|андроиду|андроида|андроидом|m", "comp-scifi-alien":"пришелец|пришельца|пришельцу|пришельца|пришельцем|m",
  "comp-scifi-drone":"дрон-разведчик|дрона-разведчика|дрону-разведчику|дрона-разведчика|дроном-разведчиком|m",
  "dystopia-minister":"министр Кесслер|министра Кесслера|министру Кесслеру|министра Кесслера|министром Кесслером|m", "dystopia-system":"Система|Системы|Системе|Систему|Системой|f",
  "dystopia-commander":"командор Ульрих|командора Ульриха|командору Ульриху|командора Ульриха|командором Ульрихом|m",
  "dystopia-guard":"патрульный|патрульного|патрульному|патрульного|патрульным|m", "dystopia-mob":"осведомители|осведомителей|осведомителям|осведомителей|осведомителями|pl",
  "dystopia-lt":"следователь Комитета|следователя Комитета|следователю Комитета|следователя Комитета|следователем Комитета|m",
  "comp-dystopia-printer":"старый печатник|старого печатника|старому печатнику|старого печатника|старым печатником|m", "comp-dystopia-dog":"бродячий пёс|бродячего пса|бродячему псу|бродячего пса|бродячим псом|m",
  "comp-dystopia-hacker":"девчонка-хакер|девчонки-хакера|девчонке-хакеру|девчонку-хакера|девчонкой-хакером|f", "comp-dystopia-doctor":"подпольный врач|подпольного врача|подпольному врачу|подпольного врача|подпольным врачом|m",
  "comp-dystopia-defector":"перебежчик|перебежчика|перебежчику|перебежчика|перебежчиком|m", "comp-dystopia-poet":"запрещённый поэт|запрещённого поэта|запрещённому поэту|запрещённого поэта|запрещённым поэтом|m"});
Object.assign(BOOK_FRAMES, {scifi:["home","investigation","redemption","fall"], dystopia:["revenge","home","redemption","fall"]});
Object.assign(BOOK_FLAWS, {scifi:["pride","distrust","fear","past"], dystopia:["fear","distrust","lonely","temper"]});
BOOK_MOTIFS.ru.scifi = ["фотография Земли|фотографии Земли|фотографии Земли|фотографию Земли|фотографией Земли|f","жетон пилота|жетона пилота|жетону пилота|жетон пилота|жетоном пилота|m","старая магнитофонная плёнка|старой магнитофонной плёнки|старой магнитофонной плёнке|старую магнитофонную плёнку|старой магнитофонной плёнкой|f"];
BOOK_MOTIFS.ru.dystopia = ["запрещённая книга|запрещённой книги|запрещённой книге|запрещённую книгу|запрещённой книгой|f","довоенная открытка|довоенной открытки|довоенной открытке|довоенную открытку|довоенной открыткой|f","сломанный радиоприёмник|сломанного радиоприёмника|сломанному радиоприёмнику|сломанный радиоприёмник|сломанным радиоприёмником|m"];
BOOK_EPI.ru.foe.scifi = ["холодный","бесстрастный","безжалостный","чужой","неумолимый","расчётливый","безмолвный"];
BOOK_EPI.ru.foe.dystopia = ["безликий","всевидящий","бесстрастный","безжалостный","лицемерный","неумолимый","равнодушный"];
BOOK_EPI.ru.thing.scifi = ["холодный","металлический","гулкий","стерильный","мерцающий","пустой","тесный"];
BOOK_EPI.ru.thing.dystopia = ["серый","одинаковый","казённый","стерильный","мокрый","бетонный","тусклый"];
COMP_LINES.scifi = {hit:["{c} {c?прикрывает|прикрывают} огнём.","{c} {c?перекрывает|перекрывают} отсек за спиной {h.g}."], die:["{c} {c?остаётся|остаются} в отсеке, когда закрывается шлюз."]};
COMP_LINES.dystopia = {hit:["{c} {c?отвлекает|отвлекают} патруль.","{c} {c?прячет|прячут} {h.a} в подъезде."], die:["{c} {c?исчезает|исчезают} ночью, как исчезают все."]};
(() => { const R = BOOK_RULES.ru;
  Object.assign(R, {
    "scifi.time":["Станция сделала ещё один оборот.","Прошла ещё одна вахта.","Звёзды за иллюминатором не менялись."],
    "scifi.minion.easy":["{h} справляется почти играючи.","Отсек чист."], "scifi.minion.mid":["Приходится попотеть.","Отсек отбит, но щиты на нуле."],
    "scifi.minion.hard":["Аварийные огни заливают всё красным.","{h} едва держится на ногах."], "scifi.minion.down":["{m} {m?замирает|замирает|замирает|замирают} навсегда.","Последний выстрел, и тишина."],
    "scifi.minion.flee":["{m} {m?уходит|уходит|уходит|уходят} в вентиляцию.","Противник отступает, но не исчезает."],
    "scifi.meet.start":["На экране впервые появляется {v}."], "scifi.boss.start":["Рубка станции. Отступать некуда.","Последний бой начинается в тишине."], "scifi.vcrit":["Удар приходится точно по системам жизнеобеспечения."],
    "scifi.comp.die":["{c} не {c?возвращается|возвращается|возвращается|возвращаются} из отсека."],
    "scifi.want.home":["вернуться на Землю живым"], "scifi.want.investigation":["узнать, что случилось с пропавшим кораблём"], "scifi.want.redemption":["искупить старую аварию"], "scifi.want.fall":["получить звание капитана любой ценой"],
    "scifi.stakes.g":["станция сгорит в атмосфере","колония погибнет без связи"], "scifi.open":["В космосе никто не услышит крика. А {h} просто хочет #want.$R#."],
    "scifi.bridge":["Станция гудит, как всегда.","Проходит ещё одна вахта."], "scifi.tr.call":["Но однажды приходит сигнал."], "scifi.tr.threshold":["Дальше начинается закрытый сектор."],
    "scifi.tr.trials":["Чем глубже в станцию, тем холоднее."], "scifi.tr.road":["Пора возвращаться к рубке, но враг не дремлет."], "scifi.tr.resurrection":["Наступает последняя вахта."],
    "dystopia.time":["Город прожил ещё одну одинаковую неделю.","Прошёл ещё месяц.","Динамики объявили новый месяц изобилия."],
    "dystopia.minion.easy":["{h} проходит и здесь.","Пронесло."], "dystopia.minion.mid":["Приходится врать и улыбаться.","Ещё один день без ареста."],
    "dystopia.minion.hard":["Сердце {h.g} бьётся в горле.","Ночью {h} не спит и слушает лифт."], "dystopia.minion.down":["{m} {m?отступает|отступает|отступает|отступают}.","Маленькая победа. Но победа."],
    "dystopia.minion.flee":["{m} {m?уходит|уходит|уходит|уходят}, записав что-то в блокнот.","Ничего не кончилось, только отложено."],
    "dystopia.meet.start":["{v} впервые {v?замечает|замечает|замечает|замечают} {h.a}."], "dystopia.boss.start":["Площадь полна людей. Все смотрят.","Отступать больше некуда."], "dystopia.vcrit":["Удар бьёт точно по тем, кто рядом."],
    "dystopia.comp.die":["{c} {c?исчезает|исчезает|исчезает|исчезают}. Утром о {c?нём|ней|нём|них} никто не помнит."],
    "dystopia.want.revenge":["отомстить за исчезнувшего брата"], "dystopia.want.home":["вывести семью за стену"], "dystopia.want.redemption":["искупить свой донос"], "dystopia.want.fall":["подняться в Совет любой ценой"],
    "dystopia.stakes.g":["город забудет, каким он был","ещё тысяча имён исчезнет из списков"], "dystopia.open":["В Городе Единства все счастливы. А {h} хочет #want.$R#."],
    "dystopia.bridge":["Дни одинаковые, как плитки на площади.","Проходит ещё одна серая неделя."], "dystopia.tr.call":["Но однажды что-то ломается."], "dystopia.tr.threshold":["Дальше начинается то, о чём не говорят вслух."],
    "dystopia.tr.trials":["Город смотрит со всех экранов."], "dystopia.tr.road":["Тех, кто помогал, начинают забирать."], "dystopia.tr.resurrection":["Наступает день, когда молчать больше нельзя."]});
})();

SDG.fantasy = {starts:SD.starts, wants:SD.wants, vill:SD.vill, arc:SD.arc, lex:{}};
function sdUse(g, av){ const G = SDG[g] || SDG.fantasy, HG = G.combo && typeof homeOf === "function" ? (SDG[homeOf(g, "v", av)] || G) : G; SD.genre = SDG[g] ? g : "fantasy"; SD.starts = G.starts; SD.wants = G.wants; SD.vill = G.vill; SD.arc = {...SD_ARC0, ...G.arc}; SD.lex = {...SD_LEX0, ...(HG.lex || {}), ...(((HG.vill || {})[av] || {}).lex || {})}; SD.choice = HG.choice || null; SD.seam = !!(G.combo && G.seamed); }
sdUse("fantasy");
// строки скрытого текста книги для библий других жанров (желание, старт, нить уязвимости)
const setRow = (key, arr) => { BOOK_RULES.ru[key] = arr; HAND[key] = {awful:arr, bad:arr, mid:arr, high:arr}; };
(() => { const R = BOOK_RULES.ru;
  for (const g in SDG){ if (g === "fantasy") continue; const G = SDG[g], LX = {...SD_LEX0, ...(G.lex || {})};
    if (SD_DUMB[g]){ R[g + ".plot.dumb.want"] = SD_DUMB[g].want; R[g + ".plot.dumb.why"] = SD_DUMB[g].why;
      for (const w of ["want","why"]) HAND[g + ".plot.dumb." + w] = {awful:SD_DUMB[g][w], bad:SD_DUMB[g][w], mid:SD_DUMB[g][w], high:SD_DUMB[g][w]}; }
    for (const k in G.wants) setRow(g + ".bib.want." + k, [G.wants[k].want]);
    for (const k in G.starts) setRow(g + ".bib.start." + k, ["{h} — " + G.starts[k].s + "."]);
    for (const av in G.vill) for (const k in G.vill[av].weak){ const w = G.vill[av].weak[k], P = g + ".plot.weak." + k + ".";
      setRow(P + "plant", [LX.rumor + w.what + "."]); setRow(P + "find", ["{h} добывает " + w.means + "."]); setRow(P + "find.comp", ["Попутчик отдаёт {h.d} " + w.means + "."]);
      setRow(P + "use.win", ["{h} " + w.strike + "."]); setRow(P + "use.spare", ["{h} " + (w.spare || w.strike) + "."]); setRow(P + "use.lose", ["{h} пытается: " + w.strike.replace(/, и [^,]*$/, "") + LX.fail + "."]); setRow(P + "miss", ["{h} " + LX.knows + "."]); } } })();
const POLTI = SD.polti;
const FRAME_POLTI = {revenge:4, home:2, redemption:34, fall:30};
const BIBLE = new Proxy({}, {get:(o, g) => SDG[g] ? SDG[g].vill : undefined});
function bookBible(f, plan, seed){
  sdUse(f.setup.genre, f.setup.antag);
  const B = (BIBLE[f.setup.genre] || {})[f.setup.antag]; if (!B || BOOK_LANG !== "ru") return null;
  const r = mulberry(seed ^ 0xB1B1E), pk = o => { const k = Object.keys(o); return k[Math.floor(r() * k.length)]; };
  // совместимость: герой, который сам рвётся к короне (каркас «падение»), не делит её цель со злодеем
  const cause = r() < 0.25, plo = f.setup.skills.plot;
  const dumb = plo <= 2 ? r() < 0.85 : plo <= 4 && r() < 0.5; // слабый Сюжет: картонные мотивы вместо библии («злодей злой, потому что злой») // «герой и есть причина» (Польти 17): беду когда-то выпустил сам герой
  // старт героя, желание (под каркас; у каждого свой твист), цель злодея (совместимая), уязвимость; приёмы Сюжета
  const P = sdPlan(r, plan.frame, f.setup.protag, f.setup.antag, seed), {DEV, LINK} = sdDevices(r, plo, dumb);
  if (SD.wants[P.want].frame && plan.frame !== SD.wants[P.want].frame) plan.frame = SD.wants[P.want].frame;
  return {B, goal:P.goal, weak:P.weak, start:P.start, want:P.want, cause, dumb, DEV, LINK, polti:[SD.wants[P.want].p, B.goals[P.goal].polti]};
}
function buildBook(f, type){
  const lang = BOOK_LANG, g = f.setup.genre, rng = mulberry(ui.book.seed), R = BOOK_RULES[lang], plan = ui.book.plan;
  const hc = HC(), vc = VC(), H = phOf(hc), V = phOf(vc), ctx = bookCtx(f, plan); ctx.seed = ui.book.seed;
  if (lang === "ru") Object.assign(ctx.raw, {hwin:H.win, hlose:H.lose, vwin:V.win, vlose:V.lose});
  // frags: готовые фразы строк, чей уровень выбрали Сюжет, Персонажи или Диалоги (для подсветки навыков в книге)
  const X0 = bookX(lang, g, ctx, rng), frags = [], CE = c => bookEnt(lang, "comp-" + g + "-" + c.id, c.name);
  const X = Object.assign(k => { const t = X0(k), sk = handSkill(k); if (t && sk !== "style") frags.push([t.split(HAND_MARK).join(""), sk]); return t; }, {raw:X0.raw});
  const dls = f.setup.skills.dialog, sty = f.setup.skills.style, chs = f.setup.skills.chars, plo = f.setup.skills.plot; // Стиль — образы, Персонажи — характеры, Сюжет — связки и ружья
  const MUTE = /^(raven|dragon|dog|monkey|jaguar|cat|alien|drone)$/, speaks = c => !!c && !MUTE.test(c.id); // звери в «Реплики» не попадают
  const max = ui.book.max, mem = {villainMet:false, dead:null, brink:false, prevVal:null, echoed:false};
  const good = f.end === "win", bad = ["lose","both","cut"].includes(f.end), oc = good ? "win" : bad ? "lose" : "open";

  // 1) разметка этапов: тип момента и значимость
  let brinkSeen = false;
  const st = ui.book.stages.filter(s => !s.dropped && !s.cut).map(s => {
    const ex = s.ex || [], die = ex.find(x => x.k === "die"), save = ex.find(x => x.k === "save"), join = ex.find(x => x.k === "join");
    const low = s.hmin / max < 0.3, lost = (s.h0 - s.hmin) / max, card = s.cards.find(c => ["twist","betrayal","piano","fate","mistake"].includes(c.id));
    let kind = "quiet", sal = 1, val = 0, c = null;
    if (STAGES[s.si].boss) { kind = "boss"; sal = 99; }
    else if (STAGES[s.si].last) { kind = "return"; sal = 98; }
    else if (die){ kind = "death"; sal = 10; val = -1; c = die.c; }
    else if (low && !save && !brinkSeen){ kind = "brink"; sal = 8; val = -1; brinkSeen = true; }
    else if (save){ kind = "save"; sal = 7; val = 1; c = save.c; }
    else if (s.type === "meet"){ kind = "meet"; sal = 6; }
    else if (join){ kind = "join"; sal = 5; val = 1; c = join.c; }
    else if (card){ kind = "card"; sal = 5; val = ["piano"].includes(card.id) ? 1 : -1; }
    else if (s.type === "minion" && (lost > 0.3 || low)){ kind = "hard"; sal = 4; val = -1; }
    else if (s.si === 1){ kind = "call"; sal = 4; }
    else if (s.type === "minion"){ kind = "fight"; sal = 2; val = s.res === "down" ? 1 : 0; }
    return {...s, kind, sal, val, c, card};
  });
  // 2) отбор: акт I — зов + 2 лучших, акт II — 3 лучших, акт III — дорога (если значима) + финал
  const quota = [3, 3, 1], keep = new Set();
  [0, 1, 2].forEach(a => {
    const inAct = st.filter(s => s.act === a && s.sal < 98);
    inAct.filter(s => s.kind === "call" || s.kind === "death" || s.kind === "meet").forEach(s => keep.add(s));
    inAct.filter(s => !keep.has(s) && (a < 2 || s.sal >= 4)).sort((x, y) => y.sal - x.sal || x.si - y.si).slice(0, Math.max(0, quota[a] - inAct.filter(s => keep.has(s)).length)).forEach(s => keep.add(s));
  });
  st.filter(s => s.sal >= 98).forEach(s => keep.add(s));

  // 2б) след навыков. Персонажи: число вставок о характерах (1–2 → 1, 3–4 → 2, 5–7 → 3, 8–10 → 5) по приоритету мест.
  const kept = st.filter(s => keep.has(s)), has = k => kept.some(s => s.kind === k), bossIn = has("boss");
  const CHR = new Set([["v.motive", has("meet") || bossIn], ["h.past", true], ["c.grief", has("death")],
    ["c.react", kept.some(s => ["brink","hard","save"].includes(s.kind)) && f.comps.length > 0], ["v.mirror", bossIn], ["c.self", has("join")], ["v.past", bossIn]]
    .filter(x => x[1]).slice(0, chs <= 2 ? 1 : chs <= 4 ? 2 : chs <= 7 ? 3 : 5).map(x => x[0]));
  // Диалоги: реплики злодея и героя в финале и последняя реплика всегда, плюс до двух в ключевые моменты. Их уровень — навык Диалогов.
  const DLG = new Set(["death","meet","brink","join","call"].filter(k => kept.some(s => s.kind === k && (!["death","join"].includes(k) || speaks(s.c)))).slice(0, 2));
  // Сюжет: «ружья». 8–10 — два ружья с отголоском во втором акте; 5–7 — одно и стреляет; 3–4 — стреляет через раз; 1–2 — висит и не стреляет.
  // Не выстрелило — финал решается «откуда ни возьмись» (plot.deus.*).
  const bib = bookBible(f, plan, ui.book.seed), av = f.setup.antag; ctx.dumb = !!(bib && bib.dumb);
  const VK = k => av === "wizard" ? k : k + "." + av; // своя строка злодея: ложная победа, пощада, «герой — причина», картонная угроза
  const DV = k => (HAND[k + "." + av] && rng() < 0.5) ? k + "." + av : k;
  const WHY = () => ctx.dumb ? "plot.dumb.why" : "chr.why." + av + "." + bib.goal;
  const g0 = Math.floor(rng() * 2), plantQ = [g0, 1 - g0].slice(0, plo >= 8 ? 2 : 1).filter(i => HAND[g + ".gun." + i + ".plant"]);
  const fires = plo >= 5 || (plo >= 3 && rng() < 0.5), planted = [], echoed = new Set();
  const ENTRY_GUNS = new Set(["fantasy.gun.1"]); // ружья-«входы»: стреляют на подходе к финалу, вместо обычного подхода
  // {p} — «группа»: герой один или «герой и попутчик» (мн. ч.) — для фраз вроде «Вечером {p} разбивает лагерь»
  const party = () => { const L = (mem.withL || []).filter(c => shown.has(c) && c !== forgotC); if (!L.length || lang !== "ru") return ctx.ent.h; const F = {};
    const ce = L.length === 1 ? CE(L[0]) : null, SP = {n:"спутники", g:"спутников", d:"спутникам", a:"спутников", i:"спутниками"}, mine = ctx.ent.h.gen === "f" ? "её" : "его";
    BOOK_CASES.ru.forEach(k => F[k] = ctx.ent.h.f[k] + " и " + (ce ? (ce.f[k] || ce.f.n) : mine + " " + (SP[k] || SP.n))); Object.assign(F, BOOK_PRON.ru.pl); return {f:F, gen:"pl"}; };
  const nameSkip = new Set([ctx.ent.h, ctx.ent.v].flatMap(e => Object.values(e.f)).map(w => String(w).toLowerCase().slice(0, 5)));
  let prevSid = null;

  // 3) рендер
  const acts = [[], [], []];
  const HI = sty >= 10 ? 3 : sty >= 9 ? 2 : sty >= 8 ? 1 : null; // Стиль 8–10: сколько фраз высокого слога на абзац (остальные — средние, рубленые: так и выходит ритм)
  ctx.hiLeft = HI;
  const OBJ = lang === "ru" && sty >= 10 && f.end !== "cut" ? (T => T[Math.floor(rng() * T.length)])(BOOK_VOICE.ru.thing.filter(t => !t[4] || (bib && t[4] === bib.start))) : null; // сквозная деталь (Стиль 10)
  const REF = lang === "ru" && sty >= 6 && sty <= 7 && bib && f.end !== "cut" ? (BOOK_VOICE.ru.refrain || {})[plan.flaw] : null; // рефрен слабости (высокий Стиль)
  acts[0].push([X("open"), bib ? X("bib.start." + bib.start) : "", X("flawintro"), CHR.has("h.past") ? X("chr.h.past.$F") : "", bib && bib.cause ? X(VK("plot.shape.cause.plant")) : "", REF ? X.raw(REF[0]) : ""].filter(Boolean).join(" "));
  let buf = [], gap = 0, curAct = 0;
  const flush = a => { if (buf.length) acts[a].push(buf.join(" ")); buf = []; };
  const link = s => {
    if (mem.dead && s.val < 0){ ctx.ent.c = CE(mem.dead); return X("link.dead"); }
    if (mem.prevVal == null || s.val === 0) return "";
    const k = (mem.prevVal < 0 ? "bad" : "good") + "_" + (s.val < 0 ? "bad" : "good");
    return rng() < 0.3 + 0.06 * plo ? X("link." + k) : "";
  };
  const shown = new Set(st.filter(s => keep.has(s)).flatMap(s => (s.ex || []).filter(x => x.k === "join").map(x => x.c))); // попутчики, чьё появление есть в книге
  const told = new Set(st.filter(s => keep.has(s)).flatMap(s => (s.ex || []).filter(x => x.k === "die").map(x => x.c)));
  // Библия: причина злодея показывается всегда (один раз), поэтому общая вставка «зачем злодей это делает» не нужна; ружья уступают место нити
  if (bib){ CHR.delete("v.motive"); if (bib.weak === "horn" && plantQ.includes(0)) plantQ.splice(plantQ.indexOf(0), 1); plantQ.splice(plo >= 8 ? 1 : 0); }
  // Выбор героя в финале: справился ли он со своей слабостью. Гордость и недоверие — только если рядом попутчик; вспыльчивость и прошлое — ещё и выдержка в бою.
  let allyB = f.comps.find(c => c.alive && shown.has(c));
  // Нить «уязвимость злодея». Сюжет 1–2: завязка повисает (финал решает «откуда ни возьмись»); 3–4: находка через раз; 5–7: завязка, находка, развязка; 8+: ещё и отголосок.
  const TH = bib ? (() => { const a0 = kept.filter(s => s.act === 0 && s.kind !== "boss"), a1 = kept.filter(s => s.act === 1);
    const plantAt = a0.find(s => s.si > 1) || a0.find(s => s.kind === "call") || a0[0] || null;
    const findAt = a1.find(s => s.kind === "join" && speaks(s.c)) || a1[a1.length - 1] || null;
    return {k:"plot.weak." + bib.weak + ".", state:"none", from:null, plantAt, findAt, echoAt:plo >= 8 && findAt ? a1.find(s => s.si > findAt.si) || null : null,
      find:plo >= 5 || (plo >= 3 && rng() < 0.5), dangle:false}; })() : null;
  // Слабый Сюжет ломает книгу каждый раз по-своему (Сюжет 1–2: две ошибки, 3–4: одна через раз, 5+: ни одной)
  const FAILS = !bib ? [] : (() => { const ok = ["dangle","deus","dream"]; if (allyB) ok.push("forget"); if (has("meet")) ok.push("flip"); if (TH.findAt) ok.push("nouse");
    const n = plo <= 2 ? 2 : plo <= 4 && rng() < 0.5 ? 1 : 0, out = [], clash = {dangle:["nouse"], nouse:["dangle","deus"], deus:["nouse"]};
    while (out.length < n && ok.length){ const x = ok.splice(Math.floor(rng() * ok.length), 1)[0]; if (!(clash[x] || []).some(y => out.includes(y))) out.push(x); }
    return out; })(), FL = new Set(FAILS);
  // приёмы Сюжета в акте II: арка — в первой сцене, поворот героя — во второй, ложная победа — в последней
  const DA = {}; if (bib){ const a1k = kept.filter(s => s.act === 1 && s.kind !== "boss"), n1 = a1k.length;
    if (n1){ DA.arc = a1k[0]; DA.htwist = a1k[Math.min(1, n1 - 1)]; DA.falsewin = a1k[n1 - 1]; } else ["arc","htwist","falsewin"].forEach(x => bib.DEV.delete(x)); }
  if (TH){ TH.dangle = FL.has("dangle"); if (TH.dangle) TH.find = false; else if (FL.has("nouse")) TH.find = true; else if (plo <= 2) TH.find = rng() < 0.5; }
  let forgotC = null; if (FL.has("forget")){ forgotC = allyB; allyB = null; } // автор «забыл» попутчика: в финале и эпилоге его нет
  const needMet = !!allyB || ((["temper","past"].includes(plan.flaw) || FLAW_NEW[plan.flaw]) && f.finalHero > 0.4);
  // Форма истории: из исходов боя и выбора героя
  const deadC = f.comps.find(c => !c.alive && told.has(c));
  const SHAPE = !bib ? null : f.end === "cut" ? "cut" : !good && !bad ? "open" : bad ? (needMet ? "bright" : "fall") : deadC ? "cost" : !needMet ? "bitter" : (bib.LINK && bib.DEV.has("htwist") && SD.wants[bib.want].spare) || rng() < (bib.LINK && bib.DEV.has("vtwist") ? 0.6 : 0.35) ? "spare" : "clean"; // связанные приёмы склоняют к пощаде
  st.forEach(s => {
    const jx = (s.ex || []).find(x => x.k === "join"), dx = (s.ex || []).find(x => x.k === "die"); // кто сейчас рядом с героем
    if (jx){ mem.withC = jx.c; mem.withL = (mem.withL || []).concat(jx.c); }
    if (dx && s.kind !== "boss"){ mem.withL = (mem.withL || []).filter(c => c !== dx.c); if (mem.withC === dx.c) mem.withC = mem.withL[mem.withL.length - 1] || null; }
    if (s.act !== curAct){ flush(curAct); gap = 0; curAct = s.act; prevSid = null; }
    if (!keep.has(s) || (bib && s.hkey === "deck." + g + ".ordinary.0" && ["novice","outlaw","loner"].includes(bib.start))){ gap++; return; }
    if (forgotC && s.act >= 2){ shown.delete(forgotC); if (mem.withC === forgotC) mem.withC = null; if (s.c === forgotC) s = s.kind === "save" ? {...s, kind:"brink", c:null} : {...s, c:null}; }
    ctx.ent.p = party(); ctx.hiLeft = HI == null ? null : Math.max(0, HI - (String(s.text).includes(HAND_MARK) ? 1 : 0)); // само событие сцены уже в высоком слоге: оно первым тратит бюджет
    // подводка: под конкретное событие (lead), иначе общая для этапа (tr); мостик — только если подводки нет
    const sid = STAGES[s.si].id, ix = /^deck\./.test(s.hkey || "") ? s.hkey.split(".").pop() : null;
    const cx = /^compjoin\./.test(s.hkey || "") ? s.hkey.split(".").pop() : null; // редкий попутчик: своя подводка
    const TR = s.kind === "return" ? "" : (ix != null && X("lead." + sid + "." + ix)) || (cx && X("lead.comp." + cx)) || (s.si > 0 ? X("tr." + sid) : "");
    // смена времени между соседними сценами одного акта, только в пути (после порога; после ночлега — всегда), частота растёт с Сюжетом
    const STEP = s.kind !== "boss" && s.kind !== "return" && s.si >= 5 && prevSid && !gap && (prevSid === "approach" || (mem.stepAct !== s.act && rng() < 0.15 + 0.05 * plo)) ? X("step") : "";
    if (STEP) mem.stepAct = s.act;
    prevSid = sid;
    if (gap && !TR && s.kind !== "boss" && s.kind !== "return" && (plo >= 4 || rng() < 0.3)) buf.push(X("bridge")); gap = 0;
    if (s.foe) ctx.ent.m = s.foe.minion ? bookEnt(lang, g + "-" + s.foe.minion, s.foe.name) : ctx.ent.v;
    if (s.c) ctx.ent.c = CE(s.c);
    const P = [], PP = P.push.bind(P);
    // фраза, повторяющая мысль соседних, не попадает в книгу; для ключа пробуем другой вариант
    const skip = new Set([...nameSkip, ...[ctx.ent.m, ctx.ent.c].filter(Boolean).flatMap(e => Object.values(e.f)).flatMap(w => String(w).toLowerCase().split(/\s+/)).map(w => w.slice(0, 5))]);
    P.push = (...a) => { a.forEach(t => { if (t && !bookRepeats(t, P, skip)) PP(t); }); return P.length; };
    const before = () => acts.flat().concat(buf, P).join(" ");
    const pushK = k => { for (let i = 0; i < 3; i++){ const t = X(k); if (t && !bookRepeats(t, P, skip) && !bookRepeatsWide(t, before(), skip)){ PP(t); return; } } };
    if (s.kind === "boss"){
      flush(curAct);
      const bossDie = (s.ex || []).filter(x => x.k === "die").map(x => x.c), dead = f.comps.find(c => !c.alive && !bossDie.includes(c) && told.has(c)), ally = f.comps.find(c => c.alive && shown.has(c));
      bossDie.forEach(c => told.add(c));
      const entry = fires && planted.find(i => ENTRY_GUNS.has(g + ".gun." + i)); // через трещину в стене и т. п.
      const inside = /тронного зала|коридор/.test(acts[2].join(" "));
      P.push(entry != null ? X("gun." + entry + ".fire") : inside ? "" : X("approach.boss"));
      if (TR) P.push(TR);
      PP(s.text);
      pushK(mem.villainMet ? "boss.met" : "boss.first");
      if (bib && !mem.why){ P.push(X(WHY())); mem.why = true; }
      else if (CHR.has("v.motive") && !mem.motive) P.push(X("chr.v.motive"));
      if (FL.has("flip")) P.push(X(ctx.dumb ? "chr.why." + av + "." + bib.goal : "chr.why." + av + "." + Object.keys(bib.B.goals).find(k => k !== bib.goal))); // ошибка: у злодея вдруг другая причина
      P.push(X(DV("dlg.boss.v")));
      if (bib && !ctx.dumb && (dls >= 4 || rng() < 0.3)) { if (homeOf(g, "v", av) === "fantasy"){ P.push(X("dlg.mono." + av + "." + bib.goal)); ctx.monoShown = true; } } // злодей объясняет себя сам
      if (bib && bib.cause) P.push(X(VK("plot.shape.cause.reveal")));
      if (bib && bib.DEV.has("vtwist")) P.push(X("plot.twist.v." + bib.goal)); // поворот злодея: у каждой цели свой
      const cut = () => { const t = P.filter(Boolean).join(" "); if (t) acts[2].push(t); P.length = 0; ctx.hiLeft = HI; }; // финал — три абзаца
      if (bib){ cut(); P.push(X("dlg.bait." + plan.flaw)); if (allyB) ctx.ent.c = CE(allyB); P.push(X("chr.need." + plan.flaw + "." + (needMet ? "yes" : "no"))); }
      P.push(X("dlg.boss.h"));
      if (dead){ ctx.ent.c = CE(dead); P.push(X("boss.deadc")); }
      else if (ally){ ctx.ent.c = CE(ally); P.push(X("comp.boss")); }
      s.cards.forEach(c => { ctx.ent.t = !c.who || c.who === f.hero ? ctx.ent.h : ctx.ent.v; P.push(X("card." + c.id)); });
      if (CHR.has("v.mirror")) P.push(X("chr.v.mirror"));
      if (CHR.has("v.past")) P.push(X("chr.v.past"));
      if (bib) cut();
      if (TH){ if (FL.has("deus")){ if (good || bad) P.push(X("plot.deus." + (good ? "win" : "lose"))); } // ошибка: всё решает «откуда ни возьмись»
        else if (TH.state === "have"){ if (!FL.has("nouse")) P.push(X(TH.k + (good ? (SHAPE === "spare" && bib.B.weak[bib.weak].spare ? "use.spare" : "use.win") : "use.lose"))); } // ошибка nouse: находка в финале не нужна
        else if (TH.state === "lost" || (TH.state === "known" && !TH.dangle)) P.push(X(TH.k + "miss")); } // dangle: нить просто повисает
      if (planted.length && fires) [...planted].sort().filter(i => !ENTRY_GUNS.has(g + ".gun." + i)).forEach(i => P.push(X("gun." + i + ".fire" + (!good && HAND[g + ".gun." + i + ".fire.lose"] ? ".lose" : "")))); // ружьё 0 раньше ружья 1
      else if (planted.length && (good || bad)) P.push(X("plot.deus." + (good ? "win" : "lose")));
      const tone = f.finalHero < 0.25 || bad ? "hard" : f.finalHero > 0.7 && good ? "easy" : "mid";
      P.push(X("boss." + tone));
      bossDie.slice(0, 1).forEach(c => { ctx.ent.c = CE(c); P.push(X("cons.death")); });
      if ((tone === "hard" || mem.brink) && sty >= 4) P.push(X("boss.motif"));
      if (sty <= 5 && rng() < (6 - sty) * 0.18) P.push(X("cliche"));
      if (SHAPE === "spare"){ const sp = X(VK("plot.shape.spare")), hw = X.raw("{@hwin}"); P.push(sp, /опуска/.test(sp) && /опуска/.test(hw) ? "" : hw); } // пощада вместо гибели злодея
      else if (["win","lose","both","open"].includes(f.end)) P.push(X("end." + f.end));
      acts[2].push(P.filter(Boolean).join(" "));
      return;
    }
    if (s.kind === "return"){ const w3 = s.text.split(" ").slice(0, 4).join(" "); if (!acts[2].join(" ").includes(w3)) buf.push(s.text); return; }
    const L = link(s); if (L) P.push(L);
    if (STEP && !L && !mem.stepPrev){ P.push(STEP); mem.stepPrev = true; } else mem.stepPrev = false;
    if (TR) P.push(TR);
    PP(s.text);
    if (s.type === "minion" && ["fight","hard"].includes(s.kind)) pushK("fight.beat"); // сам бой, прежде чем его исход
    const react = c => { if (!CHR.has("c.react") || mem.reacted || !c) return; ctx.ent.c = CE(c); P.push(X("chr.c.react")); mem.reacted = true; };
    if (s.hkey === "deck." + g + ".call.0" && (dls >= 3 || rng() < 0.5)) P.push(X("dlg.call.herald"));
    if (s.hkey === "deck." + g + ".refusal.1" && (dls >= 3 || rng() < 0.5)) P.push(X("dlg.refusal.mother"));
    if (s.kind === "call" && DLG.has("call")) P.push(X("dlg.call"));
    // факт «кто угрожает» нужен раньше ставок: если сцены до этого не назвали злодея, его называет библия
    if (!mem.stakes && (s.kind === "call" || s.si >= 2)){ if (bib && !BOOK_CASES.ru.some(k => before().includes(ctx.ent.v.f[k]))) P.push(X(ctx.dumb ? VK("plot.dumb.threat") : "bib.threat." + av + "." + bib.goal));
      P.push(X(!bib ? "stakes" : ctx.dumb ? "plot.dumb.stakes" : "bib.stakes." + av + "." + bib.goal)); mem.stakes = true; } // ставки — только когда угроза уже названа
    if (s.kind === "meet"){ pushK("cons.meet"); mem.villainMet = true;
      if (DLG.has("meet")) P.push(X(DV("dlg.meet")));
      if (bib && !mem.why){ P.push(X(WHY())); mem.why = true; }
      else if (CHR.has("v.motive")){ P.push(X("chr.v.motive")); mem.motive = true; } }
    else if (s.kind === "join"){ pushK("cons.join"); if (DLG.has("join") && speaks(s.c)) P.push(X("dlg.join")); if (CHR.has("c.self")) P.push(X("chr.c.self")); }
    else if (s.kind === "death"){ if (DLG.has("death") && speaks(s.c)) P.push(X("dlg.death")); P.push(X("cons.death")); mem.dead = s.c; if (CHR.has("c.grief")) P.push(X("chr.c.grief")); }
    else if (s.kind === "brink"){ P.push(X("cons.brink")); mem.brink = true; if (DLG.has("brink")) P.push(X("dlg.brink")); react(mem.withC); }
    else if (s.kind === "save"){ P.push(X("cons.save")); mem.brink = true; react(s.c); }
    else if (s.kind === "card"){ ctx.ent.t = !s.card.who || s.card.who === f.hero ? ctx.ent.h : s.card.who.boss ? ctx.ent.v : ctx.ent.m || ctx.ent.v; P.push(X("card." + s.card.id)); }
    else if (s.kind === "hard"){ P.push(X("cons.hard")); react(mem.withC); }
    else if (s.kind === "fight") P.push(X(s.res === "down" ? "cons.fight_down" : "cons.fight_flee"));
    if (s.act === 1 && !["boss","death","join","brink"].includes(s.kind) && (mem.chatN || 0) < (dls >= 8 ? 2 : 1) && (dls >= 4 || rng() < 0.4)){
      const L = (mem.withL || []).filter(c => shown.has(c) && c !== forgotC && c !== mem.dead), c = L[L.length - 1];
      if (c && s !== mem.chatAt){ ctx.ent.c = CE(c); P.push(X("dlg.chat." + (speaks(c) ? "" : "mute.") + plan.flaw)); mem.chatN = (mem.chatN || 0) + 1; mem.chatAt = s; } }
    if (s.type === "meet" && s.kind !== "meet") mem.villainMet = true;
    if (s.act === 1 && !mem.echoed && rng() < 0.2 + 0.07 * sty){ P.push(X("echo")); mem.echoed = true; }
    // ружья: завязка в акте I (если этапов мало, то в начале II), отголосок в акте II только при Сюжете 8+
    if (s.act <= 1 && plantQ.length){ const i = plantQ.shift(); P.push(X("gun." + i + ".plant")); planted.push(i); }
    else if (s.act === 1 && plo >= 8){ const i = planted.find(x => !echoed.has(x)); if (i != null){ P.push(X("gun." + i + ".echo")); echoed.add(i); } }
    if (TH){ // нить: завязка → находка (или потеря) → отголосок
      if (s === TH.plantAt){ P.push(X(TH.k + "plant")); TH.state = "known"; }
      else if (s === TH.findAt && TH.find && TH.state === "known"){ const comp = s.kind === "join" && speaks(s.c); if (comp){ ctx.ent.c = CE(s.c); TH.from = s.c; }
        PP(X(TH.k + (comp ? "find.comp" : "find"))); TH.state = "have";
        if (["brink","hard","death"].includes(s.kind)){ PP(X(TH.k + "lost")); TH.state = "lost"; } }
      else if (s === TH.echoAt && TH.state === "have") P.push(X(TH.k + "echo"));
    }
    if (bib){ const D = bib.DEV;
      if (D.has("arc") && s === DA.arc) P.push(X("plot.dev.arc." + plan.flaw));
      if (D.has("falsewin") && s === DA.falsewin) P.push(X(VK("plot.dev.falsewin")));
      if (D.has("htwist") && s === DA.htwist){ mem.htw = true; P.push(X("plot.twist.h." + bib.want)); if (bib.LINK) P.push(X("plot.twist.h." + bib.want + ".after")); } }
    if (sty <= 5 && rng() < (6 - sty) * 0.15) P.push(X("cliche"));
    if (OBJ && sid === "call" && !mem.objIn){ P.splice(Math.min(1, P.length), 0, X.raw(OBJ[0])); mem.objIn = true; } // сквозная деталь появляется в сцене зова
    if (s.val) mem.prevVal = s.val;
    buf.push(P.filter(Boolean).join(" ")); flush(curAct); // каждая сцена — свой абзац
  });
  flush(curAct);
  if (REF && sty >= 7 && acts[1].length) acts[1][acts[1].length - 1] += " " + X.raw(REF[0]);
  if (OBJ && mem.objIn && acts[1].length) acts[1][acts[1].length - 1] += " " + X.raw(OBJ[1]);

  // 4) эпилог: каркас, слабость, мотив, попутчики, последняя строка
  const E = []; ctx.hiLeft = HI;
  if (f.end !== "cut" && (good || bad)) E.push(X("dlg.end." + (good ? "win" : "lose")));
  if (f.end === "cut") E.push(X("cut.end"));
  else if (bib && ctx.dumb){ if (oc === "open") E.push(X("frame.open")); } // картонный мотив: подводить нечего
  else if (bib && HAND[g + ".plot.end." + bib.want + ".good"]){ const W0 = "plot.end." + bib.want + ".";
    E.push(X(mem.htw ? W0 + "tw." + (good ? "good" : "bad") : oc === "open" ? "frame.open" : SHAPE === "spare" && HAND[g + "." + W0 + "spare"] ? W0 + "spare" : W0 + (good ? "good" : "bad"))); }
  else E.push(X(oc === "open" ? "frame.open" : "frame." + plan.frame + "." + oc));
  const WORSE = !!bib && good && SHAPE !== "spare" && bib.LINK && bib.DEV.has("vtwist") && !!bib.B.goals[bib.goal].after; // печать: колдун погиб, наружу выходит худшее
  if (WORSE) E.push(X("plot.twist.v." + bib.goal + ".after"));
  if (bib && bib.DEV.has("echo") && f.end !== "cut") E.push(X("plot.dev.echo." + bib.start + "." + (sdEchoYes(bib.start, needMet, good) ? "yes" : "no"))); // отголосок старта
  if (bib){ if (good && needMet) E.push(X("flaw." + plan.flaw + ".win")); else if (bad && !needMet) E.push(X("flaw." + plan.flaw + ".lose"));
    if (SHAPE === "bitter") E.push(X("plot.shape.bitter")); if (SHAPE === "bright") E.push(X("plot.shape.bright")); } // смешанные исходы уже сказаны выбором в финале
  else if (oc !== "open" && (chs >= 3 || rng() < 0.4)) E.push(X("flaw." + plan.flaw + "." + oc));
  if (sty >= 3 || rng() < 0.4) E.push(X("motif." + oc));
  f.comps.filter(c => !c.alive && told.has(c)).slice(0, 1).forEach(c => { ctx.ent.c = CE(c); E.push(X("comp.mourn")); });
  if (!bad) f.comps.filter(c => c.alive && shown.has(c)).slice(0, 1).forEach(c => { ctx.ent.c = CE(c); E.push(X("comp.alive")); });
  if (FL.has("dream")) E.push(X("plot.bad.dream")); // ошибка: «всё это был сон»
  if (OBJ && mem.objIn) E.push(X.raw(OBJ[good || !bad ? 2 : 3]));
  if (REF) E.push(X.raw(REF[needMet ? 1 : 0]));
  E.push(X("last." + (good ? "good" : bad ? "bad" : "open")));
  acts[2].push(E.filter(Boolean).join(" "));
  if (f.end === "cut"){ const a = acts.findIndex((x, i) => i > 0 && !x.length); }
  const names = [ctx.ent.h.f.n, ctx.ent.v.f.n, f.hero.short, f.villain.name].filter(Boolean).map(n => n.charAt(0).toUpperCase() + n.slice(1));
  const lexE = (key, cat, w, proper) => { const r = (BOOK_NOUNS[lang] || {})[key]; if (!r) return null; const p = r.split("|"); return {forms:p.slice(0, 5), gen:p[5] || "m", anim:true, cat, w, proper}; };
  const lex = lang !== "ru" ? [] : [lexE(hc.short, "ally", 0.3, true), lexE(g + "-" + f.setup.antag, "foe", 1.2, /^[А-ЯЁ]/.test(f.villain.name)),
    ...["guard","mob","lt"].map(k => lexE(g + "-" + k, "foe", 1.2, false)), ...f.comps.map(c => lexE("comp-" + g + "-" + c.id, "ally", 1, false)),
    ...(BOOK_EPI.ru.words || []).map(w => { const p = w.split("|"); return {forms:p.slice(0, 6), gen:p[6], anim:false, cat:p[7], w:0.8}; })].filter(Boolean);
  const voice = bookVoice(lang, sty, mulberry(ui.book.seed ^ 0x51A7E), X, names, g, lex);
  const al = (BOOK_ALIAS[lang] || {}), fixNames = bookNameFix(lang, [
    {forms:BOOK_CASES.ru.map(k => ctx.ent.v.f[k]), gen:ctx.ent.v.gen, alias:al[g + "-" + f.setup.antag], dist:2},
    {forms:BOOK_CASES.ru.map(k => ctx.ent.h.f[k]), gen:ctx.ent.h.gen, alias:al[g + "-" + f.setup.protag], dist:0}]);
  let retell = null;
  if (bib){ const gl = bib.B.goals[bib.goal], wk = bib.B.weak[bib.weak], dead = f.comps.find(c => !c.alive);
    const RX = bookX(lang, g, {...ctx, ent:{...ctx.ent, c:dead ? CE(dead) : TH.from ? CE(TH.from) : ctx.ent.c}, tiers:{style:"mid", plot:"mid", chars:"mid", dialog:"mid"}, hiLeft:null}, mulberry(ui.book.seed + 99));
    const st3 = TH.state === "have" ? (TH.from ? ", получает от попутчика " : ", добывает ") + wk.means : TH.state === "lost" ? ", добывает и теряет " + wk.means
      : TH.dangle ? ", но эта нить так и повисает" : ", но средства так и не находит";
    const st3b = TH.state === "have" && FL.has("nouse") ? ", но в финале о нём никто не вспоминает" : "";
    const out = FL.has("deus") && (good || bad) ? (good ? "побеждает чудом, откуда ни возьмись" + (SHAPE === "spare" ? ", и отпускает {v.a}" : "") : "проигрывает по воле случая") : good ? (TH.state === "have" && !FL.has("nouse") ? sdStrike(wk, SHAPE === "spare") + (SHAPE === "spare" ? ", побеждает и отпускает {v.a}" : " и побеждает") : SHAPE === "spare" ? "побеждает и отпускает {v.a}" : "побеждает") : bad ? "проигрывает" : "не добивается ни победы, ни поражения";
    const worse = WORSE ? ", но " + bib.B.goals[bib.goal].after : "", WT = SD.wants[bib.want], ST = SD.starts[bib.start], D = bib.DEV;
    // выбор героя в финале — конкретным действием, как в самой книге (chr.need.*)
    const ca = allyB ? CE(allyB).f : null;
    const CHOICE = SD.choice && SD.choice[plan.flaw] ? SD.choice[plan.flaw][needMet ? 0 : 1] : ({
      fear:() => needMet ? "делает шаг навстречу тому, чего боится больше всего" : "в решающий миг отступает перед своим страхом",
      lonely:() => needMet ? (ca ? "впервые зовёт с собой " + ca.a : "впервые просит людей о помощи") : "снова остаётся од{h?ин|на} против {v.g}",
      pride:() => needMet ? "впервые просит " + ca.a + " о помощи" : "отказывается от чужой помощи и идёт на {v.a} од{h?ин|на}",
      distrust:() => needMet ? "доверяет " + ca.d + " прикрыть спину" : "никого к себе не подпускает и дерётся од{h?ин|на}",
      temper:() => needMet ? "не поддаётся, когда {v} нарочно выводит {h?его|её} из себя" : "срывается на провокацию {v.g} и бросается прямо в ловушку",
      past:() => needMet ? "перестаёт сражаться с прошлым и видит перед собой только {v.a}" : "посреди боя снова проваливается в тот давний день",
      ...Object.fromEntries(Object.entries(FLAW_NEW).map(([k, F]) => [k, () => F.choice[needMet ? 0 : 1]]))})[plan.flaw]();
    const SN = {clean:"чистая победа", cost:"победа ценой", bitter:"горькая победа", spare:"пощада", fall:"падение", bright:"светлое поражение", open:"ничья", cut:"оборванная книга"};
    const FN = {dangle:"повисшая нить", deus:"бог из машины", dream:"«это был сон»", forget:"забытый попутчик", flip:"злодей меняет мотив", nouse:"ненужная находка"};
    const outS = good ? (SHAPE === "spare" ? SD.lex.spare : SD.lex.win) : bad ? SD.lex.lose : SD.lex.open;
    const skel = sdSkeleton({hero:"{h}", hero2:"{h.d}", heroG:"{h.g}", a:"{h?|а}", start:ST.s, wantT:"#want.$R#", flawT:"{h.p} #flaw.$F#", dumb:ctx.dumb,
      villainT:ctx.dumb ? "#plot.dumb.why#" : (gl.line || "{v} хочет " + gl.goal + ", потому что " + gl.why), cause:bib.cause, wk:{...wk, strike:sdStrike(wk, SHAPE === "spare")}, comps:f.comps.filter(c => shown.has(c)).map(c => CE(c).f.n).join(", "),
      TH, FL, DEV:D, LINK:bib.LINK, arcT:SD.arc[plan.flaw], falseT:SD.vill[av].falsewin, causeT:SD.vill[av].cause, vG:"{v.g}", vA:"{v.a}", twH:WT.twist, twHa:WT.after, twV:bib.B.goals[bib.goal].twist, twVspare:SHAPE === "spare",
      forgot:forgotC ? CE(forgotC).f.n : "", choice:CHOICE, needMet, decided:good || bad, good, echoT:ST.echo[sdEchoYes(bib.start, needMet, good) ? 0 : 1],
      outT:"{h} " + outS + (dead ? ", и платит за это жизнью {c.g}" : "") + worse, dead:!!dead})
      .map(a => a.map(x => ({...x, t:cap1(RX.raw(x.t)).split(HAND_MARK).join("").replace(/хочет чтобы/g, "хочет, чтобы").replace(/\.\s*\./g, ".")})));
    retell = {key:[SHAPE, ctx.dumb ? "dumb" : "", bib.cause ? "cause" : "", TH.state, needMet ? "need" : "", ...FAILS, ...[...D].sort(), bib.want, bib.goal].join("|"), skel, dev:[...D].map(x => SD.dev[x]), link:bib.LINK,
      shape:"Форма: " + SN[SHAPE] + (bib.cause ? " · герой и есть причина" : "") + (FAILS.length || ctx.dumb ? " · ошибки сюжета: " + [...(ctx.dumb ? ["картонные мотивы"] : []), ...FAILS.map(x => FN[x])].join(", ") : ""),
      polti:ctx.dumb ? "Ядро конфликта: нет (злодей злой, герой хочет быть героем)" : "Ядро конфликта: " + POLTI[bib.polti[0]] + " × " + POLTI[bib.polti[1]],
      text:["{h}, " + ST.s + ", хочет #want.$R#, но {h.p} #flaw.$F#.", (ctx.dumb ? "#plot.dumb.why#" : "{v} хочет " + gl.goal + ", потому что " + gl.why) + (ctx.dumb ? "" : "") + (FL.has("flip") ? " (а в финале причина вдруг другая)" : "") + (bib.cause ? "; а началось всё с того, что " + SD.vill[av].cause : "") + ".",
        D.has("htwist") ? "По дороге выясняется, что " + WT.twist + "." + (bib.LINK ? " " + WT.after.charAt(0).toUpperCase() + WT.after.slice(1) + "." : "") : "",
        "{h} узнаёт, что " + wk.what + st3 + st3b + (forgotC ? ", а попутчик просто исчезает из книги" : "") + (D.has("vtwist") ? ". Перед последним боем выясняется, что " + bib.B.goals[bib.goal].twist + ". В финале {h}" : "; в финале {h.p}") + " " + CHOICE + ((needMet === good) || (!good && !bad) ? (out.includes(" и ") ? ", " : CHOICE.includes(" и ") || CHOICE.includes(",") ? ", и " : " и ") : ", но ") + out
          + (dead ? ", и платит за это жизнью {c.g}" : "") + worse + "."].filter(Boolean).map(t => RX.raw(t).split(HAND_MARK).join("")).join(" ").replace(/хочет чтобы/g, "хочет, чтобы").replace(/\.\s*\(/g, " (").replace(/\.\s*([.;])/g, "$1"),
      card:(() => { const R2 = t => RX.raw(t).split(HAND_MARK).join("");
        return {hero:f.hero.short, start:R2(ST.s), want:R2("#want.$R#"), flaw:R2("#flaw.$F#"),
          villain:f.villain.name, goal:ctx.dumb ? R2("#plot.dumb.why#") : gl.goal, why:ctx.dumb ? "" : R2(gl.why), weak:ctx.dumb ? "" : R2(wk.what),
          fromN:TH.from ? R2(CE(TH.from).f.n) : "", thread:TH.state === "have" ? (TH.from ? "получено от попутчика" : "найдено") + (FL.has("nouse") ? ", но не пригодилось" : "") : TH.state === "lost" ? "найдено и потеряно" : TH.dangle ? "нить повисла" : "не найдено",
          comps:f.comps.filter(c => shown.has(c)).map(c => ({n:CE(c).f.n, dead:!c.alive, forgot:c === forgotC})),
          fk:plan.flaw, devK:[...D], fails:[...FAILS], wantK:ctx.dumb ? "" : bib.want, good, mono:!!ctx.monoShown, mentorDead:f.comps.some(c => c.id === "mentor" && !c.alive), dumb:!!ctx.dumb, cause:!!bib.cause, link:!!bib.LINK && D.size > 1, shape:SN[SHAPE], out:R2("{h} " + outS + (dead ? ", и платит за это жизнью {c.g}" : "") + worse) + ".", choice:R2(CHOICE), needMet, decided:good || bad}; })()}; }
  return {title:R.ui.book, frags, retell, acts:acts.map((ps, i) => ({head:R.ui.act[i], ps:ps.map(p => fixNames(skMark(voice(p.replace(/хочет(\s*\u2063*\s*)чтобы/g, "хочет,$1чтобы")).split(HAND_MARK).join(""), frags)))})).filter(a => a.ps.length)};
}

