# v58: гибридные герои и злодеи пар
rep('/* ===== v55: мультижанр', open(S + '/v25_hyb.js').read() + open(S + '/v25_fix.js').read() + open(S + '/v26_heroes.js').read() + open(S + '/v26_villains.js').read() + open(S + '/v26_villains_i.js').read() + '''
function applyHyb(k){ const Y = HYB[k], G = SDG[k], C = CAST[k], N = BOOK_NOUNS.ru, H = HOME[k], A = gParts(k)[0]; if (!Y || G.hybed) return; G.hybed = true;
  const hs = {};
  for (const [id, base, name, short, forms, role, acc, sp, hit, crit, low, win, lose, st, echo] of Y.h){
    hs[id] = {base, sprite:id, name, short, role, sp, hyb:true, ph:{hit, crit:[crit], low:[low], win, lose}};
    if (!N[short]) N[short] = forms; ROLE_ACC[k + "." + id] = acc; H["h:" + id] = A;
    G.starts["hy_" + id] = {who:[id], s:st, echo, seam:1}; setRow(k + ".bib.start.hy_" + id, ["{h} — " + st + "."]); }
  if (typeof HYB_H3 !== "undefined" && HYB_H3[k]){ const [id, base, name, short, forms, role, acc, sp, hit, crit, low, win, lose, st, echo] = HYB_H3[k];
    hs[id] = {base, sprite:id, name, short, role, sp, hyb:true, ph:{hit, crit:[crit], low:[low], win, lose}};
    if (!N[short]) N[short] = forms; ROLE_ACC[k + "." + id] = acc; H["h:" + id] = A;
    G.starts["hy_" + id] = {who:[id], s:st, echo, seam:1}; setRow(k + ".bib.start.hy_" + id, ["{h} — " + st + "."]); }
  for (const s in G.starts) if (!s.startsWith("hy_")) delete G.starts[s]; // у гибрида одна предыстория — своя
  C.heroes = hs; // в паре только её гибриды, оригиналы жанров убраны (просьба PV)
  const VS = [Y.v, ...((typeof HYB_V23 !== "undefined" && HYB_V23[k]) || [])], fs = {}, SMx = SEAM[k];
  for (const V of VS){
  fs[V.id] = {base:V.base, sprite:V.id, name:V.name, role:V.role, sp:V.sp, hyb:true, act3:V.act3, ph:{hit:V.hit, crit:[V.crit], low:[V.low], win:V.win, lose:V.lose}};
  N[k + "-" + V.id] = V.forms; H["v:" + V.id] = V.home || A;
  const pre = V === Y.v ? "hy_" : "hy_" + V.id + "_";
  const weak = {}; for (const w in V.weak) weak[pre + w] = {...V.weak[w], seam:1};
  const goals = {}; for (const g in V.goals) goals[g] = {...V.goals[g], seam:1};
  // общие цели и улики шва гибридам не даём: они писались под оригинальных злодеев и не ложатся на чужую библию
  G.vill[V.id] = {falsewin:V.falsewin, cause:V.cause, goals, weak};
  const LX = {...SD_LEX0, ...((SDG[V.home || A] || {}).lex || {})};
  for (const w in weak){ if (!w.startsWith("hy_")) continue; const x = weak[w], P = k + ".plot.weak." + w + ".";
    setRow(P + "plant", [LX.rumor + x.what + "."]); const talk = /^разговор /.test(x.means), mm = x.means.replace(/^разговор /, "");
    setRow(P + "find", [talk ? "{h} добивается разговора " + mm + "." : "{h} добывает " + x.means + "."]); setRow(P + "find.comp", [talk ? "Попутчик устраивает {h.d} разговор " + mm + "." : "Попутчик отдаёт {h.d} " + x.means + "."]);
    setRow(P + "use.win", ["{h} " + x.strike + "."]); setRow(P + "use.spare", ["{h} " + (x.spare || x.strike) + "."]); setRow(P + "use.lose", ["{h} пытается: " + x.strike + LX.fail + "."]); setRow(P + "miss", ["{h} " + LX.knows + "."]); }
  }
  C.foes = fs;
}
/* ===== v55: мультижанр''')
rep('''  applySeam(k);
  return k;''', '''  applySeam(k); applyHyb(k);
  return k;''')
# при выборе второго жанра по умолчанию ставим гибридов пары
rep('''      if (ui.g2){ const [A, B] = gParts(ui.genre), C = CAST[ui.genre];''', '''      if (ui.g2 && HYB[ui.genre]){ ui.protag = HYB[ui.genre].h[0][0]; ui.antag = HYB[ui.genre].v.id; }
      else if (ui.g2){ const [A, B] = gParts(ui.genre), C = CAST[ui.genre];''')

# в паре любовные мотивации — только когда злодей из любовного романа (иначе «уехать до того, как мать…»)
rep('''  if (SM && CO[0] < 0.55){''', '''  if (SD.genre.includes("+") && homeOf(SD.genre, "v", av) !== "romance"){ const NL = W.filter(k => SD.wants[k].frame !== "love"); if (NL.length) W = NL; }
  if (SM && CO[0] < 0.55){''')
rep('''const PW = Object.keys(SD.wants).filter(k => SD.wants[k].seam && !WANT_MEM.prev.includes(k));''', '''const PW = Object.keys(SD.wants).filter(k => SD.wants[k].seam && !WANT_MEM.prev.includes(k) && (SD.wants[k].frame !== "love" || homeOf(SD.genre, "v", av) === "romance") && (!SD.wants[k].vill || SD.wants[k].vill.includes(av)) && (!hero || !SD.wants[k].who || SD.wants[k].who.includes(hero)));''')

# v59: экран выбора держит порядок игрока (основной жанр — якорь), пара нормализуется только внутри
rep('''${(ui.g1 = gParts(ui.genre)[0], ui.g2 = gParts(ui.genre)[1] || "", chipRow(''', '''${((ui.g1 && comboKey(ui.g1, ui.g2 || "") === ui.genre) || (ui.g1 = gParts(ui.genre)[0], ui.g2 = gParts(ui.genre)[1] || ""), chipRow(''')

# v60: род прилагательного в названии — по грамматическому роду слова роли, а не по полу героя («циничную техномага»)
rep('''  const tr = (FLAW_ADJ[fk] || ["", ""])[hg];
  return rarAdj(rarityOf(r.lit, r.read)[1], ng) + " " + noun + " про " + (tr ? tr + " " : "") + (ROLE_ACC[f.setup.genre + "." + f.setup.protag] || roleAcc(f.hero.role)); }''', '''  const acc = ROLE_ACC[f.setup.genre + "." + f.setup.protag] || roleAcc(f.hero.role), w0 = (acc.split(/[\\s,]/)[0] || "").split("-")[0];
  const ag = /(ую|юю|[уюь])$/.test(w0) ? 1 : /(ого|его|[ая])$/.test(w0) ? 0 : hg;
  const tr = (FLAW_ADJ[fk] || ["", ""])[ag];
  return rarAdj(rarityOf(r.lit, r.read)[1], ng) + " " + noun + " про " + (tr ? tr + " " : "") + acc; }''')

# v60: в паре — желания про злодея только из его родного жанра, и без примет чужого мира (станок в Фэнтези, звездолёт в Драме)
rep('''  if (SD.genre.includes("+") && homeOf(SD.genre, "v", av) !== "romance"){ const NL = W.filter(k => SD.wants[k].frame !== "love"); if (NL.length) W = NL; }
  if (SM && CO[0] < 0.55){''', '''  if (SD.genre.includes("+")){ const VH = homeOf(SD.genre, "v", av), keep = f => { const NW = W.filter(f); if (NW.length) W = NW; };
    if (VH !== "romance"){ const NL = W.filter(k => SD.wants[k].frame !== "love"); if (NL.length) W = NL; else W = W.filter(k => !/\\{v/.test(SD.wants[k].want || "")).length ? W.filter(k => !/\\{v/.test(SD.wants[k].want || "")) : W; }
    keep(k => !SD.wants[k].home || SD.wants[k].home === VH || !/\\{v/.test(SD.wants[k].want || ""));
    keep(k => worldOk(SD.genre, SD.wants[k].want || "")); }
  if (SM && CO[0] < 0.55){''')
rep('''function sdPlan0(r, frame, hero, av){''', '''const WORLD_RX = {modern:/станк|фабрик|завод|вокзал|поезд|газет|телефон|трамва|радио|метро|Вальмор|лотере|развод|полици|револьвер|(^|[^а-яё])снос/, magic:/(^|[^а-яё])маги[ияю]|дракон|эльф|ведьм|курган|цитадел|пророчеств/, space:/звездол|(^|[^а-яё])станци|колони|кислород|Земл|космос|Тритон|галактик|орбит|андроид|(^|[^а-яё])клон|имплант/};
function worldOk(g, txt){ const P = g.split("+"), mg = P.includes("fantasy"), sp = P.includes("scifi");
  if (mg && WORLD_RX.modern.test(txt) && !sp) return false;
  if (!mg && WORLD_RX.magic.test(txt)) return false;
  if (!sp && WORLD_RX.space.test(txt)) return false;
  return true; }
function sdPlan0(r, frame, hero, av){''')

# v60: мелкая грамматика, найденная при чтении 280 синопсисов
rep('похитил {v}"', 'похитил{v?|а|о} {v}"', src.count('похитил {v}"'))
rep('должен{h?|на}', '{h?должен|должна}')
rep('" Рука " + o.heroG + " дрогнет."', '" Теперь у " + o.heroG + " дрожит рука."')
rep('fail:", но {v} выкручивается"', 'fail:", но {v?он|она|оно} снова выкручивается"')
rep('находит {h.a} самого"', 'находит {h.a} {h?самого|саму}"')
rep('cause:"{h} когда-то обещал{h?|а} ей жениться"', 'cause:"{h} когда-то обещал{h?|а} вернуться за ней и не вернул{h?ся|ась}"')
rep('работал{h?|а} у неё батраком и', 'работал{h?|а} у неё на ранчо и')
rep('means:"петушиный крик"', 'means:"петуха из деревни"')
rep('"Голем К-9","Голем","Голем|Голема|Голему|Голема|Големом|m"', '"Голем К-9","К-9","К-9|К-9|К-9|К-9|К-9|m"')

# v60b: правки после второго чтения 280 синопсисов
for a, b in [
 ('after:"теперь {h} не может доверять даже своим"', 'after:"{h} больше не может доверять даже своим"'),
 ('и {h} решает, нужен ли {h.d} такой меч"', 'и {h} решает, нужен ли {h?ему|ей} такой меч"'),
 ('ушёл{h?|ла} из дома', '{h?ушёл|ушла} из дома'),
 ('twist:"{v} тоже был{v?|а|о} в браке и тоже никому об этом не говорит", after:"им обоим нечего прятать, и от этого только страшнее"', 'twist:"{h?бывшая жена|бывший муж} до сих пор хранит ключ от их квартиры", after:"{h} решает, сменить ли замок или открыть дверь"'),
 ('corridor:{frame:"redemption"', 'corridor:{vill:["mother"], frame:"redemption"'),
 ('want:"вернуться с {v.i} на Землю", twist:"Земля не примет тех, кто родился на станции", after:"{h} ищет дом там, где есть {v}"', 'want:"вернуться на Землю, которую {h} помнит только по записям", twist:"Земля не примет тех, кто родился на станции", after:"{h} ищет дом там, где {h.a} ждут"'),
 ('"бортовой ИИ, который впервые узнал страх"', '"бортовая система, которая впервые узнала страх"'),
 ('родил{h?ся|ась} в её смену, и она сама принимала роды', 'родил{h?ся|ась} в её смену, и Рут сама принимала роды'),
 ('falsewin:"{h} уходит от Кобры, но она уже идёт по следу импланта"', 'falsewin:"{h} уходит от Кобры, но Кобра уже идёт по следу импланта"'),
 ('what:"Вальтер ничего не может отказать сыну"', 'what:"Вальтер ни в чём не может отказать сыну"'),
 ('what:"он сверяет каждое убийство с книгой обряда"', 'what:"Человек в цилиндре сверяет каждое убийство с книгой обряда"'),
 ('twist:"отец в тюрьме по её доносу"', 'twist:"отец сидит по доносу самой Лолы"'),
 ('twist:"людей сдал её помощник"', 'twist:"людей сдал помощник самой Лолы"'),
 ('what:"её помощник уже договорился с полицией", means:"признание её помощника"', 'what:"помощник Лолы уже договорился с полицией", means:"признание помощника Лолы"'),
 ('what:"чернила в его дневнике моложе экспедиции"', 'what:"чернила в дневнике Хартли моложе экспедиции"'),
 ('what:"старый король помнит её лицо"', 'what:"старый король помнит лицо Селены"'),
 ('what:"в бортовом журнале его голос"', 'what:"в бортовом журнале древнего флота записан голос Нокса"'),
 ('twist:"зерно гниёт в его подвалах"', 'twist:"зерно гниёт в подвалах самого регента"'),
 ('twist:"чуму принесла она сама"', 'twist:"чуму принесла сама настоятельница"'),
 ('strike:"показывает квитанцию невесте"', 'strike:"показывает квитанцию хозяйке острова"'),
 ('twist:"на неё уже донесли"', 'twist:"на фрау Беккер уже донесли"'),
 ('twist:"заговор придумал он сам"', 'twist:"заговор придумал сам Штайн"'),
 ('what:"отец оставил ему письмо"', 'what:"отец перед смертью оставил Петеру письмо"'),
 ('what:"доносы Петера написаны его почерком"', 'what:"анонимные доносы на семью написаны почерком Петера"'),
 ('twist:"одна из вдов знает, кто её убил"', 'twist:"одна из вдов давно знает, что Зора — обманщица, и подыгрывает ей"'),
 ('what:"Кира не выносит голоса матери", means:"запись приказа адмирала", strike:"включает запись на общей связи"', 'what:"Кира не выносит голоса матери", means:"старую запись голоса её матери", strike:"включает голос матери на общей связи"'),
 ('twist:"горючее в цистерне отравлено"}', 'twist:"цистерну отравили люди правителя, чтобы банда погибла в пути"}'),
 ('what:"Штайн тоже в списке"', 'what:"Штайн тайком вписан в тот же список"'),
 ('means:"ночной допрос", strike:"сам ведёт с ним ночной разговор"', 'means:"разрешение на ночной допрос", strike:"{h?сам|сама} ведёт с ним ночной допрос"'),
 ('falsewin:"{h} увозит невесту с острова, но сеньора Монтес встречает их в порту"', 'falsewin:"{h} первым находит пещеру, но сеньора Монтес уже ждёт у входа со своими людьми"'),
 ('falsewin:"{h} обгоняет Дюрана, но невеста уже на его борту"', 'falsewin:"{h} обгоняет Дюрана, но тот срезает путь через рифы и приходит первым"'),
 ('fail:", но {v?он|она|оно} снова выкручивается"', 'fail:", но {v?тот|та|то} снова выкручивается"'),
]:
  if a == b: continue
  rep(a, b, src.count(a) if src.count(a) else 1)
# в проигрыше удар не доходит до результата: «зовёт её именем, и трясина отпускает, но не успевает» → без «и трясина отпускает»
rep('''setRow(P + "use.lose", ["{h} пытается: " + x.strike + LX.fail + "."])''', '''setRow(P + "use.lose", ["{h} пытается: " + x.strike.replace(/, и [^,]*$/, "") + LX.fail + "."])''', 2)
# «бродягу» — общий род: прилагательное по полу героя
rep('''const ag = /(ую|юю|[уюь])$/.test(w0)''', '''const ag = /^(бродяг|сирот|пьяниц|убийц|коллег|судь)/.test(w0) ? hg : /(ую|юю|[уюь])$/.test(w0)''')
# мир: в космосе (кроме киберпанка) нет земных городских примет и домов с привидениями
rep('''  if (!sp && WORLD_RX.space.test(txt)) return false;''', '''  if (!sp && WORLD_RX.space.test(txt)) return false;
  if (sp && !P.includes("dystopia") && (WORLD_RX.modern.test(txt) || WORLD_RX.earth.test(txt))) return false;''')
rep('''const WORLD_RX = {''', '''const WORLD_RX = {earth:/привидени|проклят[а-я]* дом|часовн|прежни[а-я]* жильц|хозяйки дома|подвал собственного|самолёт|Канальн|водител|такси|пароход|джунгл|домовладел|покер/, ''')
rep('''setRow(P + "use.lose", ["{h} пытается: " + w.strike + LX.fail + "."]);''', '''setRow(P + "use.lose", ["{h} пытается: " + w.strike.replace(/, и [^,]*$/, "") + LX.fail + "."]);''', 2)
rep('не пришёл{h?|ла} на свидание', 'не {h?пришёл|пришла} на свидание')
# неудачный удар не доходит до результата: «пытается: зовёт её именем, и трясина отпускает, но не успевает»
rep('''    return out.map(x => linkC(link(x))).join(" "); })();''', '''    return out.map(x => linkC(link(x))).join(" ").replace(/(пытается: [^,<]*), и [^,<]*((?:<\\/span>)?,\\s*но )/g, "$1$2"); })();''')

# v61: очеловеченный синопсис (scratchpad/syn_h.js) вместо анкетной сборки
_i = src.index('  const BS = (() => { const H = C.hero'); _j = src.index('  const html = `<section class="syn syn-')
src = src[:_i] + open(S + '/syn_h.js').read() + src[_j:]
rep('''thread:TH.state === "have" ? (TH.from''', '''fromN:TH.from ? R2(CE(TH.from).f.n) : "", thread:TH.state === "have" ? (TH.from''')
# v61: слабости в синопсисе — человеческими словами и в нескольких вариантах (правим BOOK_HAND в рантайме)
rep('/* ===== v55: мультижанр', '''/* v61: слабости человеческими словами */
(function(){ const M = {
 "flaw.distrust":["никому не верит", "привык{h?|ла} рассчитывать только на себя", "никому не доверяет, особенно тем, кто клянётся в дружбе"],
 "flaw.fear":["боится, и чем ближе цель, тем сильнее", "трусит и сам{h?|а} это знает", "с детства боится темноты"],
 "flaw.lonely":["давно ни с кем не говорит по душам", "привык{h?|ла} жить од{h?ин|на} и уже не умеет иначе"],
 "flaw.past":["никак не может отпустить прошлое", "до сих пор живёт одним давним днём", "живёт прошлым и перебирает его, как чётки"],
 "flaw.pride":["слишком горд{h?|а}, чтобы просить о помощи", "не умеет проигрывать", "скорее утонет, чем попросит о помощи"],
 "flaw.temper":["вспыхивает от одного слова", "сначала бьёт, а потом думает"]};
 for (const k in M){ if (HAND[k]) HAND[k].mid = M[k]; if (BOOK_HAND[k]) BOOK_HAND[k].mid = M[k]; } })();
/* ===== v55: мультижанр''')
rep('"flaw.fear":["боится сильнее, чем готов{h?|а} признать",', '"flaw.fear":["трусит и сам{h?|а} это знает",')
# v61: попутчики под мир пары — без таксиста в Фэнтези и машинистки на звездолёте
rep('''  C.foes = fs;
}''', '''  C.foes = fs;
  const P2 = k.split("+"), MG = P2.includes("fantasy") && !P2.includes("scifi"), SP = P2.includes("scifi") && !P2.includes("dystopia") && !P2.includes("fantasy");
  const CM = MG ? {cabbie:"извозчик|извозчика|извозчику|извозчика|извозчиком|m", typist:"писарь|писаря|писарю|писаря|писарем|m", hacker:"девчонка-воровка|девчонки-воровки|девчонке-воровке|девчонку-воровку|девчонкой-воровкой|f",
      journalist:"летописец|летописца|летописцу|летописца|летописцем|m", chief:"капитан стражи|капитана стражи|капитану стражи|капитана стражи|капитаном стражи|m", doctor:"знахарь|знахаря|знахарю|знахаря|знахарем|m",
      scholar:"книжник|книжника|книжнику|книжника|книжником|m", pilot:"кормчий|кормчего|кормчему|кормчего|кормчим|m", oldcop:"старый следопыт|старого следопыта|старому следопыту|старого следопыта|старым следопытом|m", printer:"старый переписчик|старого переписчика|старому переписчику|старого переписчика|старым переписчиком|m"}
    : SP ? {cabbie:"пилот челнока|пилота челнока|пилоту челнока|пилота челнока|пилотом челнока|m", typist:"связистка|связистки|связистке|связистку|связисткой|f", monkey:"дрон-разведчик|дрона-разведчика|дрону-разведчику|дрона-разведчика|дроном-разведчиком|m",
      priest:"корабельный капеллан|корабельного капеллана|корабельному капеллану|корабельного капеллана|корабельным капелланом|m", chief:"комендант станции|коменданта станции|коменданту станции|коменданта станции|комендантом станции|m",
      maid:"стюардесса|стюардессы|стюардессе|стюардессу|стюардессой|f", granny:"старая навигаторша|старой навигаторши|старой навигаторше|старую навигаторшу|старой навигаторшей|f", neighbors:"соседи по отсеку|соседей по отсеку|соседям по отсеку|соседей по отсеку|соседями по отсеку|pl"} : {};
  for (const id in CM) N["comp-" + k + "-" + id] = CM[id];
}''')

# v62: PV — тестируем только Фэнтези. Остальные жанры и пары выключены флагом, данные на месте
rep('const ACTIVE_GENRES = null;', 'const ACTIVE_GENRES = ["fantasy"];')
rep('''chipRow(Object.fromEntries(BASE_G.map(k => [k, GENRES[k]])), "g1", o => o.label))}
      <div class="prompt" style="margin-top:10px">И немного… <small>(второй жанр по желанию)</small></div>${chipRow(Object.fromEntries([["", {label:"ничего"}], ...BASE_G.filter(k => k !== ui.g1).map(k => [k, GENRES[k]])]), "g2", o => o.label)}''', '''chipRow(Object.fromEntries(BASE_G.filter(k => !ACTIVE_GENRES || ACTIVE_GENRES.includes(k)).map(k => [k, GENRES[k]])), "g1", o => o.label))}
      ${ACTIVE_GENRES ? "" : `<div class="prompt" style="margin-top:10px">И немного… <small>(второй жанр по желанию)</small></div>${chipRow(Object.fromEntries([["", {label:"ничего"}], ...BASE_G.filter(k => k !== ui.g1).map(k => [k, GENRES[k]])]), "g2", o => o.label)}`}''')
# v63: движок-симуляция «два плана» для Фэнтези: синопсис — история героя, лог — оба трека
rep('/* ===== v55: мультижанр', open(S + '/sim_f_data.js').read() + '\n' + open(S + '/sim_f_goals.js').read() + '\n' + open(S + '/sim_f_goals2.js').read() + '\n' + open(S + '/sim_f_voice.js').read() + '\n' + open(S + '/sim_f_badvoice.js').read() + '\n' + open(S + '/sim_f_engine.js').read() + '\n' + ''.join(open(S + '/' + f + '.js').read() + '\n' for f in ['sim_g_switch','sim_d_data','sim_d_villains','sim_d_goals','sim_d_inv','sim_d_engine']) + open(S + '/sim_f_hook.js').read() + '\n/* ===== v55: мультижанр')
rep('  const html = `<section class="syn syn-', '  const SIMR = SIM_ON(f.setup.genre) ? simRun(f) : null;\n  const html = `<section class="syn syn-')
rep('    <p class="syn-brief">${BS}</p>', '    <p class="syn-brief">${SIMR ? linkC(link(esc(SIMR.syn))) : BS}</p>')
rep('''    ${acts}
    </details></section>`;''', '''    ${SIMR ? `<details class="sim-log"><summary>Лог симуляции: оба трека (игроку не показываем)</summary><ol>${SIMR.log.map(x => `<li>${esc(x)}</li>`).join("")}</ol></details>` : acts}
    </details></section>`;''')
rep('.syn-more[open]>summary{margin-bottom:8px}', '.syn-more[open]>summary{margin-bottom:8px}.sim-log{margin-top:10px;font-size:12.5px}.sim-log summary{cursor:pointer;font-weight:600}.sim-log ol{margin:6px 0 0;padding-left:1.4em;font-family:ui-monospace,Menlo,monospace;line-height:1.45}.sim-log li{margin:2px 0}')
rep('seed, plan:bookPlan(f.setup.genre, seed)}; }', 'seed, plan:bookPlan(f.setup.genre, seed)}; if (SIM_ON(f.setup.genre)){ const M = {reckless:"temper", stubborn:"pride", greed:"distrust", naive:"past"}; if (M[ui.book.plan.flaw]) ui.book.plan.flaw = M[ui.book.plan.flaw]; } }')
# v64: перки из событий симуляции; симуляция считается до перков и переиспользуется в синопсисе
rep('  const book = buildBook(f, r.type);', '''  const book = buildBook(f, r.type);
  ui.simR = SIM_ON(f.setup.genre) ? simRun(f) : null;
  if (ui.simR && book.retell && book.retell.card){ simPerkDefs(); const Cd = book.retell.card; Cd.simEv = ui.simR.ev; Cd.shape = ui.simR.shape; Object.assign(Cd, ui.simR.card); }''')
rep('  plot.push(...tr);', '''  plot.push(...tr);
  if (C.simEv){ plot.length = 0; C.simEv.forEach(k => { if (TROPES[k]){ const T = TROPES[k], P = PS[EVENT_PAIR[k]], g = rng() < P.s / 10, v = g ? T.g : T.b; plot.push({k, name:v[0], lit:v[1], read:v[2], hint:v[3], sk:"pair", pair:P.name, bad:!g, trope:true, ev:true}); } else if (PERKS[k]) plot.push(mk(k)); }); }''')
rep('    if (GW && GW.frame === "revenge" && !tr.some', '    if (!C.simEv && GW && GW.frame === "revenge" && !tr.some')
rep('  const SIMR = SIM_ON(f.setup.genre) ? simRun(f) : null;', '  const SIMR = SIM_ON(f.setup.genre) ? (ui.simR || simRun(f)) : null;')
# v65: PV — влияние игрока (карты автора, чернила, подсказки Режиссёра) выключено флагом; бой и симуляция идут сами
rep('const DIRECTOR = {n:300};', 'const DIRECTOR = {n:300};\nconst PLAYER_HAND = false; // PV, 2026-11-27: карты автора и мана «Чернила» временно выключены; вернуть — true')
rep('  f.hints = f.noHints ? [] : advise(', '  f.hints = f.noHints || !PLAYER_HAND ? [] : advise(')
rep('  if (/^[1-4]$/.test(e.key) && document.querySelector(".battle")){', '  if (PLAYER_HAND && /^[1-4]$/.test(e.key) && document.querySelector(".battle")){')
rep('''            <div class="meter"><div class="row"><span class="label">Чернила</span><b id="inkNum"></b></div><div class="drops" id="inkDrops">${"<i></i>".repeat(10)}</div></div>''',
    '''            ${PLAYER_HAND ? `<div class="meter"><div class="row"><span class="label">Чернила</span><b id="inkNum"></b></div><div class="drops" id="inkDrops">${"<i></i>".repeat(10)}</div></div>` : ""}''')
rep('''      <div class="dirhint" id="dirHint" hidden></div>
      <div class="hand" id="hand"></div>
      <div class="handhint" id="handHint"></div>''', '''      ${PLAYER_HAND ? `<div class="dirhint" id="dirHint" hidden></div>
      <div class="hand" id="hand"></div>
      <div class="handhint" id="handHint"></div>` : ""}''')
rep('  $("#inkNum").textContent = f.ink;', '  if ($("#inkNum")) $("#inkNum").textContent = f.ink;')
rep('История идёт сама по колесу пути героя. Копите чернила и вмешивайтесь картами. Пробел ставит паузу.', 'История идёт сама по колесу пути героя. ${PLAYER_HAND ? "Копите чернила и вмешивайтесь картами. " : ""}Пробел ставит паузу.')
rep('''            <div class="meter"><div class="row"><span class="label">Живость истории</span><b id="liveNum"></b></div><div class="liveline"><b id="liveBar"></b></div></div>''', '''            ${PLAYER_HAND ? `<div class="meter"><div class="row"><span class="label">Живость истории</span><b id="liveNum"></b></div><div class="liveline"><b id="liveBar"></b></div></div>` : ""}''')
rep('  $("#liveNum").textContent = f.live + "%";', '  if ($("#liveNum")){ $("#liveNum").textContent = f.live + "%";')
rep('''  $("#liveBar").style.background = f.live > 66 ? "var(--ok)" : f.live > 33 ? "var(--gold)" : "var(--red)";''', '''  $("#liveBar").style.background = f.live > 66 ? "var(--ok)" : f.live > 33 ? "var(--gold)" : "var(--red)"; }''')
# v66: конвейер навыков — этап на перке, конвейер в «Подробнее»
rep('''  if (C.simEv){ plot.length = 0; C.simEv.forEach(k => {''', '''  if (C.simEv){ plot.length = 0; C.simEv.forEach(k => {''')
rep('''else if (PERKS[k]) plot.push(mk(k)); }); }''', '''else if (PERKS[k]) plot.push(mk(k)); }); plot.forEach(p => { if (SIM_STAGE[p.k]){ p.stage = SIM_STAGE[p.k]; p.hint = "Этап конвейера: " + p.stage + ". " + p.hint; } }); }''')
rep('''${p.wild ? " · перекос" : p.trope ? " · троп" : ""}</div>''', '''${p.wild ? " · перекос" : p.trope ? " · троп" : ""}${p.stage ? " · " + p.stage : ""}</div>''')
rep('''    ${SIMR ? `<details class="sim-log"><summary>Лог симуляции''', '''    ${SIMR && SIMR.meta.pipe ? `<div class="sim-pipe"><b>Конвейер навыков</b><ol>${SIMR.meta.pipe.map(x => `<li>${esc(x)}</li>`).join("")}</ol></div>` : ""}
    ${SIMR ? `<details class="sim-log"><summary>Лог симуляции''')
rep('.sim-log{margin-top:10px;font-size:12.5px}', '.sim-log{margin-top:10px;font-size:12.5px}.sim-pipe{margin-top:10px;font-size:13px}.sim-pipe ol{margin:4px 0 0;padding-left:1.4em;line-height:1.45}.sim-pipe li{margin:2px 0}')
# v66: этап конвейера на фишке перка и в подсказке
rep('''p.hint = "Этап конвейера: " + p.stage + ". " + p.hint;''', '')
rep('''  const pk = p => term(`${esc(p.name)} <i>''', '''  const pk = p => term(`${p.stage ? `<em class="pk-st">${p.stage}</em>` : ""}${esc(p.name)} <i>''')
rep('''<div class="tip-k">${esc(skl(p))}</div><p>${esc(p.hint)}</p><p class="tip-d">${fmtD(p.lit)} критики''', '''<div class="tip-k">${esc(skl(p))}${p.stage ? " · этап конвейера: " + p.stage : ""}</div><p>${esc(p.hint)}</p><p class="tip-d">${fmtD(p.lit)} критики''')
rep('.sim-pipe{margin-top:10px;font-size:13px}', '.sim-pipe{margin-top:10px;font-size:13px}.pk-st{font-style:normal;font-size:10px;text-transform:uppercase;letter-spacing:.04em;opacity:.7;margin-right:5px;padding:1px 4px;border:1px solid currentColor;border-radius:3px}')
# v66b: сохранённая связка жанров (например, «Трагическое фэнтези») не должна восстанавливаться, пока включено только Фэнтези
rep('if (ui.comboWant){ const [a, b] = gParts(ui.comboWant);', 'if (ui.comboWant && !ACTIVE_GENRES){ const [a, b] = gParts(ui.comboWant);')
# v67: подача PV — выпадающие списки, карточки героя и злодея, лента структуры, синопсис под раскрывашкой
rep('/* ===== v55: мультижанр', open(S + '/ui67.js').read() + '\n/* ===== v55: мультижанр')
rep('.sim-log{margin-top:10px;font-size:12.5px}', '.sim-log{margin-top:10px;font-size:12.5px}' + open(S + '/ui67.css').read().replace('\n', ''))
rep('  ui.f = makeFight(setup()); bookStart(ui.f);', '  rollPre(false); ui.f = makeFight(setup()); bookStart(ui.f);')
rep('''      <div class="journey">
        <div class="evbox">''', '''      ${SIM_ON(ui.genre) && ui.pre ? `<div class="cmini-row">${cardHTML("h", true)}${cardHTML("v", true)}</div>` : ""}<div class="beats-wrap"><div class="label">Структура истории</div><div class="beats" id="beats"></div></div>
      <div class="journey">
        <div class="evbox">''')
rep('    if ($("#evTitle")){ $("#evTitle").textContent = e.title;', '    beatLive(e);\n    if ($("#evTitle")){ $("#evTitle").textContent = e.title;')
rep('<section class="syn syn-${rk[0]}"', '<section class="syn syn-${rk[0]}${SIMR ? " sim" : ""}"')
rep('''    <p class="syn-brief">${SIMR ? linkC(link(esc(SIMR.syn))) : BS}</p>
    <div class="syn-legend">Цвет — навык, который сработал: <span class="lg skd-plot">Сюжет</span><span class="lg skd-chars">Персонажи</span><span class="lg skd-dialog">Диалоги</span><span class="lg bf-err">ошибка</span></div>''',
'''    ${SIMR && SIMR.beats ? simBeatsHTML(SIMR, r, f, pk) + simRevealHTML(SIMR, f) + `<details class="syn-read"><summary>Прочитать синопсис</summary><p class="syn-brief">${linkC(link(esc(SIMR.syn)))}</p></details>` : `<p class="syn-brief">${SIMR ? linkC(link(esc(SIMR.syn))) : BS}</p>
    <div class="syn-legend">Цвет — навык, который сработал: <span class="lg skd-plot">Сюжет</span><span class="lg skd-chars">Персонажи</span><span class="lg skd-dialog">Диалоги</span><span class="lg bf-err">ошибка</span></div>`}''')
rep('  if (SHOW_CHART) drawChart(f); synWire();', '  if (SHOW_CHART) drawChart(f); synWire(); simLayout();')
# v68: подсказки к блокам структуры
rep('  SYN_TIPS = T; return html;', '  SYN_TIPS = Object.assign(T, SYN_TIPS_PENDING); SYN_TIPS_PENDING = {}; return html;')
rep('e.target.matches("b[data-tip]")', 'e.target.matches("b[data-tip], li[data-tip]")')
# v69: экран выбора по рефу PV
rep('/* ===== v55: мультижанр', open(S + '/ui69.js').read() + '\n/* ===== v55: мультижанр')
rep('.sim-log{margin-top:10px;font-size:12.5px}', '.sim-log{margin-top:10px;font-size:12.5px}' + open(S + '/ui69.css').read().replace('\n', ''))
rep('  rollPre(false); ui.f = makeFight(setup()); bookStart(ui.f);', '  $("#sheet").classList.remove("mode-setup"); rollPre(false); ui.f = makeFight(setup()); bookStart(ui.f);')
# v70: экран выбора «стол редактора»
rep('/* ===== v55: мультижанр', open(S + '/ui70.js').read() + '\n/* ===== v55: мультижанр')
rep('.sim-log{margin-top:10px;font-size:12.5px}', '.sim-log{margin-top:10px;font-size:12.5px}' + open(S + '/ui70.css').read().replace('\n', ''))
rep('  $("#sheet").classList.remove("mode-setup"); rollPre(false);', '  $("#sheet").classList.remove("mode-setup", "mode-ed"); rollPre(false);')
# v71: экран итога «стол редактора»
rep('/* ===== v55: мультижанр', open(S + '/ui71.js').read() + '\n/* ===== v55: мультижанр')
rep('.sim-log{margin-top:10px;font-size:12.5px}', '.sim-log{margin-top:10px;font-size:12.5px}' + open(S + '/ui71.css').read().replace('\n', ''))
rep('synWire(); simLayout();', 'synWire(); simLayout(f, r, title);')
# v72: Морвен — женщина; экран боя «стол редактора»
rep('wizard:{name:"Морвен", role:"Злой колдун"', 'wizard:{name:"Морвен", role:"Королева-колдунья"')
rep('wizard:{base:"wizard", name:"Морвен", role:"Злой колдун"', 'wizard:{base:"wizard", name:"Морвен", role:"Королева-колдунья"')
rep('"Посох Морвена плюётся фиолетовой молнией."', '"Посох Морвен плюётся фиолетовой молнией."')
rep('"Борода Морвена дымится. Он впервые выглядит испуганным."', '"Корона Морвен съезжает набок. Она впервые выглядит испуганной."')
rep('"Ирма не верит в магию. Морвену всё равно."', '"Ирма не верит в магию. Морвен всё равно."')
rep('"fantasy-wizard":"Морвен|Морвена|Морвену|Морвена|Морвеном|m"', '"fantasy-wizard":"Морвен|Морвен|Морвен|Морвен|Морвен|f"')
# v80: Томас — ученик кузнеца (портрет PV)
rep('name:"Томас Грей", short:"Томас", role:"Пастух"', 'name:"Томас Грей", short:"Томас", role:"Ученик кузнеца"')
rep('"fantasy-shepherd":["пастух|пастуха|пастуху|пастуха|пастухом|m"]', '"fantasy-shepherd":["ученик кузнеца|ученика кузнеца|ученику кузнеца|ученика кузнеца|учеником кузнеца|m"]')
rep('Object.assign(ROLE_ACC, {"scifi.pilot":', 'Object.assign(ROLE_ACC, {"fantasy.shepherd":"ученика кузнеца", "scifi.pilot":')
# v87: у фона может быть своя линия земли
rep('if (bgImg){ GY = G.ground;', 'if (bgImg){ GY = bgImg.ground || G.ground;')
# v83: атаки с рывком: ближний бой подходит на дистанцию удара и возвращается, стрелки и маги делают замах и выпад на месте
rep('if (lt < 280){ x += Math.sin(lt/280*Math.PI) * 14 * dir; pose = "atk"; }', 'const rng = /archer|wizard|rebel|mage|witch/.test(kind), LT = rng ? 340 : 440; if (lt < LT){ const t = lt / LT; if (rng) x += (t < 0.25 ? -t / 0.25 * 5 : t < 0.42 ? -5 + (t - 0.25) / 0.17 * 13 : 8 * (1 - (t - 0.42) / 0.58)) * dir; else { const reach = Math.max(0, POS.villain - POS.hero - 34), o = t < 0.28 ? 1 - Math.pow(1 - t / 0.28, 3) : t < 0.58 ? 1 : 1 - Math.pow((t - 0.58) / 0.42, 2); x += o * reach * dir; } pose = t > (rng ? 0.22 : 0.18) && t < 0.72 ? "atk" : "idle"; }')
rep('if (kt < 200) x -= Math.sin(kt/200*Math.PI) * 4 * dir;', 'if (kt < 260) x -= Math.sin(kt/260*Math.PI) * 9 * dir;')
rep('if (e.crit) wv.shake = 7; }, 140);', 'wv.shake = Math.max(wv.shake, e.crit ? 8 : 3); }, 140);')
rep('if (lt < 280){ x += Math.sin(lt/280*Math.PI) * 8; pose = "atk"; }', 'const crng = /elf|dragon|bard|dwarf/.test(c.id), CLT = crng ? 340 : 440; if (lt < CLT){ const t = lt / CLT; if (crng) x += (t < 0.25 ? -t / 0.25 * 4 : t < 0.42 ? -4 + (t - 0.25) / 0.17 * 10 : 6 * (1 - (t - 0.42) / 0.58)); else { const reach = Math.max(0, POS.villain - x - 30), o = t < 0.28 ? 1 - Math.pow(1 - t / 0.28, 3) : t < 0.58 ? 1 : 1 - Math.pow((t - 0.58) / 0.42, 2); x += o * reach; } pose = t > 0.2 && t < 0.72 ? "atk" : "idle"; }')
# v81: попутчики — кадры «ранен» и «повержен», если они есть в листе
rep('g.drawImage(art.im, (pose === "atk" && art.atk != null ? art.atk : 0) * art.fw,', 'g.drawImage(art.im, (!c.alive && art.dead != null ? art.dead : now < s.flash && art.hurt != null ? art.hurt : pose === "atk" && art.atk != null ? art.atk : 0) * art.fw,')
rep('/* ===== v55: мультижанр', open(S + '/ui72.js').read() + '\n/* ===== v55: мультижанр')
rep('.sim-log{margin-top:10px;font-size:12.5px}', '.sim-log{margin-top:10px;font-size:12.5px}' + open(S + '/ui72.css').read().replace('\n', ''))
# v73: окно «Действующие лица» перед боем
rep('/* ===== v55: мультижанр', open(S + '/ui73.js').read() + '\n/* ===== v55: мультижанр')
rep('.sim-log{margin-top:10px;font-size:12.5px}', '.sim-log{margin-top:10px;font-size:12.5px}' + open(S + '/ui73.css').read().replace('\n', ''))
# v74: UI-кит PV поверх всех экранов (в самом конце стилей)
rep('</style>', open(S + '/ui74.css').read().replace('\n', '') + '</style>')
rep('/* ===== v55: мультижанр', open(S + '/ui74.js').read() + '\n/* ===== v55: мультижанр')
# v93: машинописный шрифт TT2020 (OFL) + подсказки к заголовкам досье
rep('</style>', open(S + '/ui75fonts.css').read() + open(S + '/ui75.css').read().replace('\n', '') + '</style>')
rep('/* ===== v55: мультижанр', open(S + '/ui75.js').read() + '\n/* ===== v55: мультижанр')

# v97: бой без колеса, карточки битов в бою; пакет Детектива
rep('История идёт сама по колесу пути героя. ', 'История пишется сама. ')
rep('потом история идёт сама по колесу пути героя.', 'потом история пишется сама.')
rep('</style>', open(S + '/ui76.css').read().replace('\n', '') + '</style>')
i = src.rindex('</script>'); src = src[:i] + open(S + '/ui76.js').read() + '\n' + src[i:]
rep('function bookStart(f){ const seed = Math.floor(Math.random()*1e9);', 'function bookStart(f){ const seed = ui.bookSeedNext != null ? ui.bookSeedNext : Math.floor(Math.random()*1e9);')
exec(open(S + '/v97_det.py').read())
exec(open(S + '/v98_art.py').read())
rep('const ACTIVE_GENRES = ["fantasy"];', 'const ACTIVE_GENRES = ["fantasy","detective"];')
i = src.rindex('</script>'); src = src[:i] + open(S + '/ui76b.js').read() + '\n' + src[i:]
exec(open(S + '/v99_ui.py').read())
i = src.rindex('</script>'); src = src[:i] + open(S + '/ui76c.js').read() + '\n' + src[i:]
