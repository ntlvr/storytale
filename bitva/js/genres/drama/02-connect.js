/* ===== v119d: ДРАМА — подключение: пакет жанра, досье (профессия, близкие), бой (близкие со старта, давление, уход, забота), карточки ===== */
// герои для досье и интерфейса: биография берётся из выпавшей профессии
Object.keys(DR.HEROES).forEach(k => { const H = DR.HEROES[k];
  Object.defineProperty(H, "start", {configurable:true, get(){ const pr = ui.pre && ui.pre.dr && ui.pre.key === simPreKey() ? ui.pre.dr.prof : "writer"; return DR.PROF[pr].bio; }});
  Object.defineProperty(H, "close", {configurable:true, get(){ const d = ui.pre && ui.pre.dr; const n = d ? d.close.map(c => DR.CLOSE[c.id].f.n + " (" + DR.ROLE[c.role].lab[DR.CLOSE[c.id].f.gen === "f" ? 1 : 0] + ")").join(", ") : "трое близких";
    return {full:{n, g:n, d:n, a:n, i:n, gen:"pl"}, f:{n:"близкие", g:"близких", d:"близким", a:"близких", i:"близкими", gen:"pl"}, rel:""}; }});
  H.elder = {full:DFM("сосед|соседа|соседу|соседа|соседом","m"), f:DFM("сосед|соседа|соседу|соседа|соседом","m"), rel:""};
  H.sig = []; H.end = {win:"", lose:"", open:""}; });
const DR_VILL = {}; Object.keys(DR.BOSS).forEach(k => { const B = DR.BOSS[k]; DR_VILL[k] = {full:B.full, f:B.f, arch:B.arch, L:B.L, M:B.M, M1:{a:B.M.a}, goals:{}, weak:{}, cunW:1, aim:B.aim, why:B.why}; });
SIMG.drama = {HEROES:DR.HEROES, VILLAINS:DR_VILL, HSTEPS:{}, DESIRE:Object.fromEntries(Object.keys(DR.WANT).map(k => [k, {name:DR.WANT[k].name, conds:[]}])),
  COND_NAME:{}, STRIKE:Object.assign({}, SIMG.fantasy.STRIKE), ARGUE:Object.assign({}, SIMG.fantasy.ARGUE), STYLE:Object.assign({}, SIMG.fantasy.STYLE), FATE:Object.assign({}, SIMG.fantasy.FATE), TXT:Object.assign({}, SIMG.fantasy.TXT)};
// движок: режиссёр зовёт simFantasy по имени — для Драмы подменяем вызов
const _v119Sim = simFantasy;
simFantasy = function(inp){ return SIMG_CUR === "drama" && DR.HEROES[inp.hero] ? simDrama(inp) : _v119Sim(inp); };
const _v119Use = simUseGenre;
simUseGenre = function(g){ const was = SIMG_CUR, r = _v119Use(g);
  if (r && was !== SIMG_CUR && SIMG_CUR === "drama"){ SIMF_STAGE_NAMES.splice(0, 12, ...DR.STAGES.map(x => x[0]));
    if (typeof ACT_NAMES !== "undefined") ACT_NAMES[1] = "Обстоятельства";
    if (typeof STAGES !== "undefined"){ if (!STAGES_FAN) STAGES_FAN = STAGES.map(x => [x.name, x.short]); STAGES.forEach((x, i) => { if (!DR.STAGES[i]) return; x.name = DR.STAGES[i][0]; x.short = DR.STAGES[i][1]; }); } }
  return r; };
// досье: профессия, желание по архетипу, близкие
const _v119Roll = rollPre;
rollPre = function(force){ _v119Roll(force);
  if (ui.genre !== "drama" || !ui.pre || !DR.HEROES[ui.protag]) return;
  if (!force && ui.pre.dr) return;
  ui.pre.dr = drRoll(Math.random, ui.protag); ui.pre.want = drWantPick(Math.random, ui.pre.ha, ui.pre.dr.prof); ui.pre.startI = Math.floor(Math.random() * 2); };
const _v119Direct = simDirect;
simDirect = function(inp){ if (SIMG_CUR === "drama" && ui.pre && ui.pre.dr) inp = Object.assign({}, inp, {dr:ui.pre.dr, want:ui.pre.want}); return _v119Direct(inp); };
const _v119Folder = ediFolder;
ediFolder = function(side){
  if (ui.genre !== "drama" || !ui.pre || !ui.pre.dr) return _v119Folder(side);
  const ak = ui.pre.ha, W = ARCH_WANT[ak]; ARCH_WANT[ak] = capS(DR.WANT[ui.pre.want].txt);
  let h; try { h = _v119Folder(side); } finally { ARCH_WANT[ak] = W; }
  const HD = DR.HEROES[ui.protag], P = DR.PROF[ui.pre.dr.prof], fem = HD.f.gen === "f";
  const prof = capS(drProfName(ui.pre.dr.prof, HD.f.gen)) + ". Достаток: " + DR.WL[P.w] + ", стресс: " + DR.SL[P.s];
  const close = ui.pre.dr.close.map(c => { const D = DR.CLOSE[c.id], g = D.f.gen === "f" ? 1 : 0; return capS(D.f.n) + ", " + (c.prof === "retired" ? "на пенсии" : drProfName(c.prof, D.f.gen)) + " — " + DR.ROLE[c.role].lab[g]; }).join("; ");
  if (side === "h"){
    h = h.replace(/(<span class="edi-lb"[^>]*>)Дорогой человек:(<\/span>(?:<span[^>]*><\/span>)?<i data-full=")[^"]*"/, (m, a, b) => a + "Близкие:" + b + esc(close) + '"');
    h = h.replace(/(<span class="edi-lb"[^>]*>)Прошлое:(<\/span>(?:<span[^>]*><\/span>)?<i data-full=")[^"]*"/, (m, a, b) => a + "Профессия:" + b + esc(prof) + '"');
  } else {
    h = h.replace(">Злодей<", ">Противник<").replace(/>Логово:</, ">Где прячется:<").replace(/>Слуги:</, ">Чем давит:<").replace("план злодея откроется в самом конце", "противник обстоятельств не выбирает");
  }
  return h; };
// главные лица на итоге
const _v119People = synPeople;
synPeople = function(f, R){
  if (f.setup.genre !== "drama" || !ui.pre || !ui.pre.dr) return _v119People(f, R);
  const HD = DR.HEROES[f.setup.protag], BD = DR.BOSS[f.setup.antag], L = [];
  L.push({k:"h", stem:HD.f.n, name:HD.full, role:capS(drProfName(ui.pre.dr.prof, HD.f.gen)), arch:SIMF_ARCH[ui.pre.ha] && SIMF_ARCH[ui.pre.ha].name, line:"Хочет: " + DR.WANT[ui.pre.want].txt, photo:["h", f.setup.protag]});
  ui.pre.dr.close.forEach(c => { const D = DR.CLOSE[c.id], g = D.f.gen === "f" ? 1 : 0, m = R && R.meta && R.meta.close ? R.meta.close.find(x => x.id === c.id) : null;
    L.push({k:"c", stem:D.s.n, alias:[D.s.n, D.s.g, D.s.d, D.s.a, D.s.i, D.f.n, capS(D.f.n)], name:capS(D.f.n), role:DR.ROLE[c.role].lab[g] + (m && m.left != null ? (m.back != null ? " · ушёл и вернулся".replace("ушёл", g ? "ушла" : "ушёл") : " · " + (g ? "ушла" : "ушёл")) : "")}); });
  if (BD) L.push({k:"v", stem:BD.full, name:BD.full, role:"Финальный противник", line:"Хочет: " + BD.aim, photo:["v", f.setup.antag]});
  return L; };
const _v119Reveal = simRevealHTML;
simRevealHTML = function(R, f){
  if (f.setup.genre !== "drama") return _v119Reveal(R, f);
  const BD = DR.BOSS[f.setup.antag]; if (!BD) return "";
  const t = {self:"Настоящим противником был сам герой.", time:"Настоящим противником было Время. Его нельзя победить, только успеть.", past:"Настоящим противником было Прошлое. От него нельзя уехать, только закрыть."}[f.setup.antag];
  return `<p class="syn-reveal" style="--d:${(ui.beatsDur || 1).toFixed(2)}s"><b>${esc(t)}</b>${f.setup.skills.chars >= 4 && R.card && R.card.weak ? ` <span>Герою нужно было ${esc(R.card.weak)}.</span>` : ""}</p>`; };

// ---------- карточки битов ----------
const DBI_R = {
  start:[["Быт","Обычная жизнь","Как всё было"], "", "Кто такой герой и как он жил до беды. Профессия выпадает на досье, Стиль отвечает за то, насколько ярко это написано."],
  close:[["Близкие","Свои","Кто рядом"], "", "Люди, которые рядом с героем с первой страницы. Кто они и какая у них роль, решает ролл досье."],
  want:[["Желание","Чего хочет","Одна цель"], "", "Чего герой хочет. В Драме это почти никогда не то, что ему на самом деле нужно."],
  crack:[["Трещина","Первое письмо","Беда на пороге"], "", "Первое обстоятельство. Не злодей и не человек: просто жизнь начинает давить."],
  pride:[["Помощь рядом","Протянутая рука"], "", "Близкий предлагает помощь, и слабость героя отвечает за него. Отвечают Персонажи."],
  shadow:[["Тень","Первый знак"], "", "Первый знак финального противника: Время, Прошлое или сам герой."],
  choice:[["Выбор","Цена","Или — или"], "", "Выбор между желанием и близкими. Правильного ответа нет. Как выберет герой, решает архетип."],
  "choice.a":[["Ради цели","Чужой ценой","Сначала дело"], "", "Герой выбирает желание. Цель ближе, а близкий, которого это задело, это запомнит."],
  "choice.b":[["Ради своих","Рядом","Сначала люди"], "g", "Герой выбирает близких. Цель дальше, зато рядом есть кто-то, кто останется."],
  "choice.r":[["Неожиданный ход","Ход из профессии"], "g", "Ход, которого не ждёшь: из самой профессии героя. Такие ходы открывает Креативность."],
  strike:[["Удар в больное","По слабому месту"], "", "Обстоятельства бьют точно в слабость героя, и герой поддаётся."],
  "strike.res":[["Не поддался","Выстоял"], "g", "Обстоятельства били в слабость, но герой выдержал. Это заслуга Персонажей."],
  mirror:[["Зеркало","Чужая ошибка","Как в зеркале"], "g", "Кто-то другой повторяет ошибку героя, и герой узнаёт себя. Без этого внутреннего поворота не будет. Отвечает Сюжет."],
  "mirror.x":[["Зеркало мимо","Не узнал"], "", "Кто-то повторяет ошибку героя, но герой не видит сходства. Поворот теперь почти невозможен."],
  low:[["Дно","Хуже некуда"], "", "Низшая точка истории: третье обстоятельство бьёт сильнее всех."],
  leave:[["Уход","Пустой стул","Дверь закрылась"], "", "Близкий уходит. В бою у него кончилась Воля, в синопсисе видно, почему."],
  argue:[["Разговор","Тихий разговор"], "", "Разговор с тем, кто остался. На высоких Диалогах правда прячется в ремарке, на низких всё говорится в лоб."],
  "argue.g":[["Подтекст","Между строк"], "g", "Реплика говорит одно, а ремарка выдаёт другое. Так пишут сильные Диалоги."],
  alone:[["Одиночество","Не с кем"], "b", "Поговорить уже не с кем: все ушли."],
  turn:[["Поворот","Перемена","Другой человек"], "g", "Внутренний поворот: герой меняется. Он вырастает только из увиденного зеркала."],
  "turn.x":[["Всё как было","Не изменился"], "", "Герой остаётся прежним. Это тоже финал, просто грустный."],
  "turn.cheat":[["Перемена из ниоткуда"], "b", "Герой вдруг меняется, хотя ничто к этому не вело: зеркала он так и не увидел."],
  back:[["Возвращение","На пороге"], "g", "Ушедший близкий возвращается, потому что герой изменился."],
  "finale.self":[["Отражение","Лицом к себе"], "", "Финальный разговор с самим собой: тем, кем герой может стать."], "finale.time":[["Время","Последние минуты"], "", "Время побеждает всегда. Важно, что герой успел."],
  "finale.past":[["Прошлое","Старый долг"], "", "Старая вина приходит за своим. Её можно закрыть или снова сбежать."],
  "finale.deus":[["Спасение с неба"], "b", "Беда решилась сама: наследство, лотерея, чек от анонима. Так ошибается слабый Сюжет."],
  epi:[["Утро","Что было потом"], "", "Что стало с героем и его близкими. Четыре исхода: изменился или нет, добился или нет."],
  cut:[["Рукопись обрывается"], "b", "Книга обрывается, не дойдя до финала."]};
Object.assign(BEAT_SK, {close:"chars", want:"chars", crack:"plot", pride:"chars", shadow:"plot", choice:"chars", mirror:"plot", low:"plot", leave:"chars", alone:"dialog", turn:"chars", back:"creativity"});
function rBeatKey(b, R){
  switch (b.kind){
    case "choice": return "choice." + (b.opt === "r" ? "r" : b.opt === "b" ? "b" : "a");
    case "strike": return b.res ? "strike.res" : "strike";
    case "mirror": return b.ok ? "mirror" : "mirror.x";
    case "argue": return b.band === "hi" ? "argue.g" : "argue";
    case "turn": return !b.ok ? "turn.x" : R.ev.includes("dangle") ? "turn.cheat" : "turn";
    case "finale": return b.deus ? "finale.deus" : "finale." + ((R.meta && R.meta.boss) || "time");
  }
  return b.kind;
}
const _v119Beat = beatInfo;
beatInfo = function(b, R, S){
  if (SIMG_CUR !== "drama" || !R || !S) return _v119Beat(b, R, S);
  const d = DBI_R[rBeatKey(b, R)] || DBI_R[b.kind] || [[b.kind], "", ""];
  if (b._lab) return [b._lab, d[1], d[2]];
  if (ui._btR !== R){ ui._btR = R; ui._btUsed = new Set(); ui._btSalt = Math.floor(Math.random() * 997); }
  let lab = (b.kind === "leave" || b.kind === "back") && b.comp ? capS(b.comp) + (b.kind === "leave" ? " уходит" : " вернулся") : null;
  if (!lab){ const P = d[0], h = bHash(b.text + b.si + b.kind) + (ui._btSalt || 0); lab = P[h % P.length]; for (let i = 0; i < P.length && ui._btUsed.has(lab); i++) lab = P[(h + i + 1) % P.length]; }
  ui._btUsed.add(lab); b._lab = lab; return [lab, d[1], d[2]]; };
// фото для карточек: пока нуарные снимки Детектива
const _v119Scene = dScene;
dScene = function(b, R, fin, cp, vp){
  if (SIMG_CUR !== "drama") return _v119Scene(b, R, fin, cp, vp);
  return ({start:["village","dawn"], close:["camp","village"], want:["oath","thread"], crack:["book","storm"], pride:["camp","speech"], shadow:["shadow","throne"], choice:["thread","book"],
    strike:["betray","storm"], mirror:["speech","betray"], low:["storm","fire"], leave:["betray","gates"], argue:["camp","speech"], alone:["shadow"], turn:["dawn","oath"], back:["camp","dawn"],
    finale:["duel","storm"], epi:fin && fin.ok === false ? ["village","throne"] : ["dawn","village"], cut:["thread"]})[b.kind] || ["book"]; };
const _v119Perk = simPerkDefs;
simPerkDefs = function(){ _v119Perk();
  Object.assign(PERKS, {mirror:["Зеркало", 3, 2, "Герой увидел свою ошибку в чужой, и из этого вырос внутренний поворот."],
    hollow:["Пустая победа", 1, 2, "Герой добился своего, но не изменился и растерял близких."],
    pyrrhic:["Светлое поражение", 2, 1, "Герой проиграл обстоятельствам, но изменился, и это главное."]});
  Object.assign(EVENT_PAIR, {mirror:"invent", hollow:"psych", pyrrhic:"psych"});
  Object.assign(SIM_STAGE, {mirror:"Сюжет", hollow:"Персонажи", pyrrhic:"Персонажи"}); };
Object.assign(SHAPE_TIP, {"перемена":"Герой изменился и добился своего.", "светлое поражение":"Герой изменился, но обстоятельства победили.", "пустая победа":"Герой добился своего, но остался прежним.",
  "трагедия":"Герой не изменился и проиграл.", "успел":"Время взяло своё, но герой успел главное.", "не успел":"Время взяло своё, и главное так и осталось несказанным."});

// ---------- бой ----------
if (typeof CAST !== "undefined" && CAST.drama){
  Object.defineProperty(CAST.drama, "minions", {configurable:true, get(){ const c = (ui.pre && ui.pre.dr && ui.pre.dr.circ) || ["debt","fired","illness"]; return {guard:DR.CIRC[c[0]].t, mob:DR.CIRC[c[1]].t, lt:DR.CIRC[c[2]].t}; }});
}
COMP_RAR.DH = {name:"близкий", hp:0.26, atk:0.08, heal:0.02, save:0.08, aggro:0.34, w:0.4};
COMP_RAR.DR = {name:"опора", hp:0.42, atk:0.06, heal:0.04, save:0.16, aggro:0.28, w:0.5};
COMP_RAR.DP = {name:"в беде", hp:0.3, atk:0.3, heal:0, save:0.05, aggro:0.36, w:0.4};
const DR_CARE = {caregiver:0.55, lover:0.45, innocent:0.45, regular:0.35, sage:0.3, jester:0.25, creator:0.2, seeker:0.15, rebel:0.15, warrior:0.1, ruler:0.15, magician:0.15};
const DR_PRESS = [1.018, 1.03, 1.045]; // рост давления за ход по стрессу профессии
const drOn = f => f && f.setup && f.setup.genre === "drama" && ui.pre && ui.pre.dr;
const _v119MF = makeFight;
makeFight = function(s){ const f = _v119MF(s);
  if (drOn(f)){ const P = DR.PROF[ui.pre.dr.prof];
    f.hero.maxHp = Math.round(f.hero.maxHp * [0.92, 1, 1.08][P.w]); f.hero.hp = f.hero.maxHp;
    ui.pre.dr.close.forEach((c, i) => { const D = DR.CLOSE[c.id], rar = c.role === "rock" ? "DR" : c.role === "prodigal" ? "DP" : "DH", R = COMP_RAR[rar];
      const pw = (DR.PROF[c.prof] || DR.PROF_X[c.prof] || {s:1}).s, k = pw === 2 ? 0.82 : pw === 0 ? 1.15 : 1;
      const x = {id:c.id, name:capS(D.f.n), rar, role:c.role === "prodigal" ? "fight" : "support", ally:null, join:"", fb:D.f.gen === "f" ? "rebel" : "common", side:"comp", slot:i,
        maxHp:Math.round(f.hero.maxHp * R.hp * k), atk:f.hero.atk * R.atk, alive:true, saved:false, si:0, drRole:c.role};
      x.hp = x.maxHp; f.comps.push(x); }); }
  return f; };
const _v119Minion = makeMinion;
makeMinion = function(f, role){ const m = _v119Minion(f, role);
  if (drOn(f)){ const ck = ui.pre.dr.circ[{guard:0, mob:1, lt:2}[role] || 0], C = DR.CIRC[ck], P = DR.PROF[ui.pre.dr.prof];
    m.kinds = ["drama-" + ck, "shadow", ...(m.kinds || [])]; m.drCirc = ck; m.role = "Обстоятельство";
    if (C.money){ const k = [1.2, 1, 0.7][P.w]; m.maxHp = Math.round(m.maxHp * k); m.hp = m.maxHp; } }
  return m; };
const _v119Attack = attack;
attack = function(f, a, d, ev){
  if (drOn(f) && a === f.hero && f.comps && f.comps.length){
    const al = f.comps.filter(c => c.alive && c.hp < c.maxHp * 0.65).sort((x, y) => x.hp / x.maxHp - y.hp / y.maxHp)[0];
    if (al && rnd() < (DR_CARE[ui.pre.ha] || 0.25)){ const before = al.hp; al.hp = Math.min(al.maxHp, al.hp + al.maxHp * 0.3); ev.push({t:"drCare", c:al, amt:al.hp - before}); return; } }
  return _v119Attack(f, a, d, ev); };
const _v119Step = step;
step = function(f){ const ev = _v119Step(f);
  if (drOn(f) && f.foe){ const P = DR.PROF[ui.pre.dr.prof]; f.foe.st.mul = Math.min(2.4, f.foe.st.mul * DR_PRESS[P.s]);
    if (f.foe.boss && f.setup.antag === "time" && f.foe.hp < f.foe.maxHp * 0.06) f.foe.hp = f.foe.maxHp * 0.06; }
  return ev; };
const _v119Intercept = compsIntercept;
compsIntercept = function(f, a, ev){ const n = f.compDeaths || 0, r = _v119Intercept(f, a, ev);
  if (drOn(f) && (f.compDeaths || 0) > n){ f.hero.st.mul /= 1.1; f.hero.hp -= f.hero.maxHp * 0.06; } // уход близкого не злит, а опустошает
  return r; };
if (typeof COMP_LINES !== "undefined") COMP_LINES.drama = {hit:["{c} {c?встаёт|встают} рядом с {h.i}.", "{c} {c?говорит|говорят} то, что боялись сказать другие.", "{c} {c?берёт|берут} часть беды на себя."],
  hurt:["Давление достаётся и близким: {c}.", "{c} {c?молчит|молчат} весь вечер.", "{c} {c?плачет|плачут} на кухне, думая, что никто не слышит."],
  die:["{c} {c?уходит|уходят}.", "{c} {c?собирает|собирают} вещи."], sup:["{c} {c?ставит|ставят} чайник.", "Рядом {c}, и становится чуть легче."], save:["В последний миг {c} {c?приходит|приходят} и просто {c?садится|садятся} рядом."]};
// машинка в бою печатает ту же историю, что потом будет в синопсисе
const _v119Narrate = narrate;
narrate = function(e){
  if (!e || !ui.f || ui.f.setup.genre !== "drama") return _v119Narrate(e);
  if (e.t === "stage" && ui.preBeats){ const bs = ui.preBeats.filter(b => b.si === e.si && b.text && b.kind !== "finale" && b.kind !== "epi");
    if (bs.length) e = Object.assign({}, e, {text:bs.slice(0, 2).map(b => b.text).join(" ")}); }
  if (e.t === "drCare"){ const c = e.c; logLine("", pick1(DR.CARE).replace(/\{h\}/g, HC().short).replace(/\{c\.(\w)\}/g, (m, k) => { const D = DR.CLOSE[c.id]; return D ? D.s[k] : c.name; }) + ` (+${Math.round(e.amt)} Воли)`); return; }
  if (e.t === "compDie"){ bookEvent(e); logLine("low", `${e.c.name} ${({hurt:"уходит, не попрощавшись.", rock:"больше не может и уходит.", prodigal:"исчезает вместе с деньгами из банки."})[e.c.drRole] || "уходит."}`); showOverlay("Уход", e.c.name, true); return; }
  return _v119Narrate(e); };
if (typeof CAST !== "undefined" && CAST.drama) Object.defineProperty(CAST.drama, "bars", {configurable:true, get(){ return ["Воля", "Давление"]; }});

// v119d: подписи — роль героя = выпавшая профессия, заголовок черновика, досье в бою и на итоге
Object.keys(CAST.drama.heroes).forEach(k => { const H = CAST.drama.heroes[k], r0 = H.role;
  Object.defineProperty(H, "role", {configurable:true, get(){ return ui.genre === "drama" && ui.protag === k && ui.pre && ui.pre.dr ? capS(drProfName(ui.pre.dr.prof, DR.HEROES[k].f.gen)) : r0; }}); });
SIMG.drama.TXT.argueName = "Разговор начистоту";
const _v119Title = synTitle;
synTitle = function(f, r, fk){ if (f.setup.genre === "drama" && ui.pre && ui.pre.dr){ const a = (DR.ACC[ui.pre.dr.prof] || "").split("|"); ROLE_ACC["drama." + f.setup.protag] = a[DR.HEROES[f.setup.protag].f.gen === "f" ? 1 : 0] || a[0]; } return _v119Title(f, r, fk); };
const _v119Dos = edbDos;
edbDos = function(side){
  if (ui.genre !== "drama" || !ui.pre || !ui.pre.dr) return _v119Dos(side);
  const ak = ui.pre.ha, W = ARCH_WANT[ak]; ARCH_WANT[ak] = capS(DR.WANT[ui.pre.want].txt);
  let h; try { h = _v119Dos(side); } finally { ARCH_WANT[ak] = W; }
  return side === "h" ? h : h.replace("<h4>Злодей</h4>", "<h4>Противник</h4>").replace(/>Логово</, ">Где прячется<"); };
const _v119Layout = simLayout;
simLayout = function(f, r, title){ _v119Layout(f, r, title);
  if (!f || f.setup.genre !== "drama") return;
  try { const h4 = document.querySelector(".edr .edr-l h4"); if (h4 && /злодея/.test(h4.textContent)) h4.textContent = "Досье противника"; } catch (x){} };

