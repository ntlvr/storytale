/* ===== v72: экран боя «стол редактора» по рефу PV — лента этапов, сцена-фото, досье, машинка, «Слов сегодня» ===== */
const EDB_SCENE = ["village","fire","book","oath","gates","army","shadow","betray","sword","camp","duel","dawn"];
const EDB_ICON = ["🏠","🔔","✋","🧙","🚪","⚔️","🧭","🔥","💎","🛤️","💀","🏆"];
const EDB_GOAL = 3000, EDB_MON = ["янв.","фев.","марта","апр.","мая","июня","июля","авг.","сент.","окт.","нояб.","дек."];
// Креативность задаёт темп: сколько слов черновика рождает одна строка рукописи. Строка ≈ 600 слов сырья за бой: Креативность 5 даёт ~2500 из 3000, 8+ добивает цель.
const edbRate = cr => 2 + cr * 0.45;
function edbRestoreWorld(){ const w = $("#world"), v = $("#view"); if (w && v && w.parentNode !== v.parentNode) v.parentNode.insertBefore(w, v); }
function edbClock(){
  const D = ui.edbDate; if (!D) return; const m = D.min + Math.floor((ui.edbWords || 0) / 28), hh = Math.floor(m / 60) % 24, mm = m % 60;
  const el = $("#edbClock"); if (el) el.innerHTML = `<b>${D.d} ${EDB_MON[D.m]} ${D.y}</b><span>${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}</span>`;
}
function edbWordsUI(){
  const w = Math.min(EDB_GOAL, Math.round(ui.edbWords || 0)), el = $("#edbWords"); if (!el) return;
  el.querySelector("b").textContent = `${w} / ${EDB_GOAL}`; el.querySelector("i").style.width = (w / EDB_GOAL * 100).toFixed(1) + "%";
  el.classList.toggle("done", w >= EDB_GOAL); edbClock();
}
function edbType(text, cls){
  const box = $("#edbLine"); text = (text || "").replace(/\s*\((?:[+−-]?\d+[^)]*)\)/g, "").trim(); if (!box || !text) return;
  ui.edbRaw = (ui.edbRaw || 0) + text.split(/\s+/).filter(Boolean).length;
  ui.edbWords = (ui.edbWords || 0) + text.split(/\s+/).filter(Boolean).length * edbRate(ui.f ? ui.f.setup.skills.creativity : 5); edbWordsUI();
  const S = ui.f ? ui.f.setup.skills.style : 5, P = HC(), A = VC();
  // правки красным: имена подчёркнуты, при слабом Стиле повтор слова зачёркнут с пометкой на полях
  let words = text.split(" "), rep = -1;
  if (S <= 4){ const seen = {}; words.forEach((x, i) => { const k = x.toLowerCase().replace(/[^а-яёa-z]/g, ""); if (k.length > 3 && rep < 0){ if (seen[k] != null) rep = i; else seen[k] = i; } }); }
  const names = [P.name, A.name].join(" ").split(/\s+/).filter(n => n.length > 2).map(n => n.replace(/[«»"]/g, ""));
  const html = words.map((x, i) => { const e = esc(x); if (i === rep) return `<s>${e}</s>`; return names.some(n => x.includes(n)) ? `<u>${e}</u>` : e; });
  box.className = "edb-line" + (cls ? " " + cls : ""); box.innerHTML = ""; $("#edbMark").textContent = rep >= 0 ? "повтор!" : "";
  const tok = ui.edbTok = (ui.edbTok || 0) + 1; let i = 0;
  const tick = () => { if (tok !== ui.edbTok || !box.isConnected) return; i++; box.innerHTML = html.slice(0, i).join(" ") + `<span class="edb-cur"></span>`; if (i < html.length) setTimeout(tick, Math.max(18, 70 / (ui.speed || 1))); };
  tick();
}
function edbStrip(si, skip){
  const L = document.querySelectorAll(".edb-st"); if (!L.length) return;
  if (skip){ const c = L[si]; if (c) c.classList.add("skip"); return; }
  L.forEach((c, i) => { c.classList.toggle("cur", i === si); if (i < si && !c.classList.contains("skip")) c.classList.add("done"); });
}
function edbDos(side){
  const sim = SIM_ON(ui.genre) && ui.pre, P = HC(), A = VC();
  if (side === "h"){ const HD = sim && SIMF_HEROES[ui.protag];
    const rows = sim ? [["Архетип", SIMF_ARCH[ui.pre.ha].name.toUpperCase(), "stamp"], ["Хочет", ARCH_WANT[ui.pre.ha]], ["Слабость", FLAW_CARD[ui.pre.flaw]]] : [["Роль", P.role]];
    return `<div class="pp edb-dos h" style="--r:-1deg"><span class="pin"></span><h4>Герой</h4><div class="ed-ph">${edPhoto("h", ui.protag)}</div><p class="edb-nm">${esc(HD ? HD.full : P.name)}</p><div class="ed-fs">${edRows(rows)}</div></div>`; }
  const VD = sim && SIMF_VILLAINS[ui.antag];
  const rows = sim ? [["Логово", capS(VD.L.n)], ["Цель", "???", "stamp"]] : [["Цель", "???", "stamp"]];
  return `<div class="pp edb-dos v" style="--r:1deg"><span class="pin"></span><h4>Злодей</h4><div class="ed-ph">${edPhoto("v", ui.antag)}</div><p class="edb-nm">${esc(VD ? VD.full : A.name)}</p><div class="ed-fs">${edRows(rows)}</div></div>`;
}
const _edbStartFight = startFight;
startFight = function(){
  edbRestoreWorld(); _edbStartFight();
  const sheet = $("#sheet"), bat = document.querySelector(".battle"), wd = $("#world"); if (!bat || !wd) return;
  sheet.classList.add("mode-edb");
  ui.edbWords = 0; ui.edbRaw = 0; ui.edbTok = 0;
  ui.edbDate = {y:1950 + Math.floor(Math.random() * 10), m:Math.floor(Math.random() * 12), d:1 + Math.floor(Math.random() * 28), min:(21 + Math.floor(Math.random() * 2)) * 60 + Math.floor(Math.random() * 60)};
  const sec = document.createElement("section"); sec.className = "ed edb";
  sec.innerHTML = `<svg class="ed-str" aria-hidden="true"></svg>
    <div class="edb-strip"><span class="edb-rope" aria-hidden="true"></span><ol>${STAGES.map((S, i) => `<li class="edb-st a${S.act}" title="${esc(S.name)}"><span class="edb-ic" aria-hidden="true" style="background-image:url(${SC_DIR()}${(SIMG_CUR === "detective" || SIMG_CUR === "drama" ? EDB_SCENE_D : EDB_SCENE)[i]}.jpg)"></span><small>${esc(S.short)}</small></li>`).join("")}</ol></div>
    <div class="edb-meta"><div class="edb-clock" id="edbClock"></div><div class="pp edb-words" id="edbWords" style="--r:.6deg" title="Темп черновика зависит от Креативности"><span>Слов сегодня</span><b>0 / ${EDB_GOAL}</b><em><i></i></em></div></div>
    ${edbDos("h")}<div class="edb-photo"><span class="pin p1"></span><span class="pin p2"></span><span class="pin p3"></span><span class="pin p4"></span></div>${edbDos("v")}
    <div class="edb-tw"><div class="edb-paper"><span class="edb-mark" id="edbMark"></span><p class="edb-line" id="edbLine"></p></div><div class="edb-mach" aria-hidden="true"></div>
      <div class="edb-ctrl"></div></div>`;
  bat.parentNode.insertBefore(sec, bat);
  sec.querySelector(".edb-photo").appendChild(wd);
  sec.querySelector(".edb-ctrl").appendChild(bat.querySelector(".ctrl"));
  edbWordsUI();
  const L = $("#log"); if (L){ const last = [...L.querySelectorAll("p")].pop(); if (last) edbType(last.textContent, last.className); }
  clearTimeout(ui.setupAnim); setupTick();
};
const _edbLogLine = logLine;
logLine = function(cls, text){ _edbLogLine(cls, text); if (document.querySelector(".edb") && text) edbType(text, cls); };
const _edbStageUI = stageUI;
stageUI = function(e){ _edbStageUI(e); if (e.t === "stage") edbStrip(e.si); else if (e.t === "skip") edbStrip(e.si, true); };
const _edbFinish = finish;
finish = function(){
  ui.edbWordsEnd = Math.min(EDB_GOAL, Math.round(ui.edbWords || 0)); edbRestoreWorld(); $("#sheet").classList.remove("mode-edb"); _edbFinish();
};
const _edbRenderSetup = renderSetup;
renderSetup = function(){ edbRestoreWorld(); $("#sheet").classList.remove("mode-edb"); _edbRenderSetup(); };

// v94: личные сноски на каждую пару «персонаж + архетип» (27 пар × 3 варианта), вариант выбирается при каждом ролле
const EDI_PAIR = {
  "knight.warrior":["Рыцарь-Воин. Надёжно, как добрый клинок.", "Воин в латах. То, что нужно этой истории.", "Рыцарь и меч. Читатель поверит сразу."],
  "knight.caregiver":["Рыцарь-Опекун. Клятву защищать он принял всерьёз. Хорошо.", "Опекун в латах. За таким принцесса как за стеной.", "Защитник до мозга костей. Сильный выбор."],
  "knight.ruler":["Рыцарь метит в короли? Корону примерял уже?", "Правитель. Командовать он умеет, а слушать?", "Рыцарь-Правитель. Пахнет переворотом."],
  "knight.regular":["Рыцарь, но «обычный парень»? Плащ не жмёт?", "Простой парень в латах за триста золотых. Ну‑ну.", "Славный малый. Видимо, рыцарство ему досталось по ошибке."],
  "knight.lover":["Рыцарь-Любовник. Баллада сама себя не напишет.", "Рыцарь влюблён. Турнир будет нервный.", "Любовник в доспехах. Серенады через забрало? Смело."],
  "shepherd.innocent":["Невинный подмастерье. Чистый, честный, таким и сопереживают.", "Верит в лучшее. Вот за это его и полюбят.", "Простая добрая душа. Отличная основа для героя."],
  "shepherd.regular":["Простой парень из кузни. Лучшие герои такими и начинают.", "Славный малый с молотом. В него легко поверить.", "Обычный парень. Читатель узнает в нём себя."],
  "shepherd.caregiver":["Опекун. Сестра под защитой, кузня подождёт.", "Заботливый кузнец. Подковы куёт с любовью.", "Сначала Лия, потом всё остальное. Логично."],
  "shepherd.jester":["Шут у наковальни. Молот не урони.", "Шутит в кузне. Мастер ещё не выгнал?", "Шутник с молотом. Смеяться будут все. Кроме врагов."],
  "shepherd.seeker":["Кузнец-Искатель? Дальше ярмарки не был, а туда же.", "Искатель. Кузня ему тесная, видите ли.", "Хочет повидать мир. Мир, кажется, не готов."],
  "archer.rebel":["Разбойница-Бунтарка. Попадание в яблочко.", "Бунтарка с луком. Ей это к лицу.", "Против всех и в капюшоне. Живой характер."],
  "archer.seeker":["Искательница. Лесу её не удержать, и правильно.", "Одиночка в дороге. Ей это очень идёт.", "Ищет своё за опушкой. Хорошая героиня для пути."],
  "archer.warrior":["Разбойница-Воин. Стреляет, потом думает.", "Воин с луком. Ближний бой не её, но попробует.", "Воительница. Шериф, заказывайте новые латы."],
  "archer.jester":["Шутит, пока целится. Ну ладно.", "Шутница с луком. Смешно всем, кроме мишени.", "Разбойница-Шут. Стрелы с подковыркой."],
  "archer.lover":["Лесная разбойница влюбляется? Шериф будет в восторге.", "Любовь в лесу. Комары не мешают?", "Влюблена. Тетиву от волнения не порви."],
  "wizard.magician":["Колдунья-Маг. Сильный и цельный образ.", "Маг. Корона и чары в одних руках. Страшно и красиво.", "Колдунья, которая знает цену чуду. Отличный злодей."],
  "wizard.sage":["Колдунья-Мудрец. Умный враг стоит трёх армий.", "Мудрая и холодная. Вот такого злодея и боятся.", "Знает больше всех. Опасная и цельная."],
  "wizard.creator":["Колдунья-Творец. Лепит что-то. Надеюсь, не из людей.", "Творец. Её шедевр ещё всех напугает.", "Строит, творит, мастерит. Добром не кончится."],
  "wizard.ruler":["Колдунья на троне. Банально, но допустим.", "Правительница. Корона ей идёт, а народу?", "Королева-Правитель. Ну хоть корона не зря."],
  "darkknight.warrior":["Чёрный рыцарь-Воин. Чистая сталь, без лишнего.", "Воин в чёрном. Простой и по-настоящему страшный.", "Меч, латы и воля. Злодей что надо."],
  "darkknight.ruler":["Чёрный рыцарь, который хочет править. Логично и опасно.", "Правитель в чёрных латах. Такому трон к лицу.", "Метит на трон. Сильная, ясная угроза."],
  "darkknight.rebel":["Бунтарь в чёрных латах. Против кого бунтуем, против себя?", "Бунтарь. Против короля, а может, против отца.", "Чёрный рыцарь против системы. Система вздрогнула."],
  "darkknight.caregiver":["Чёрный рыцарь-Опекун? Он что, котят гладит между набегами?", "Заботится о ком-то. Об этом лучше не знать.", "Опекун в шипастых латах. Обнимашки отменяются."],
  "orc.warrior":["Орк-Воин. Честный злодей, всё по жанру.", "Орк с топором. Страшно и убедительно.", "Воин. Орк. Читатель поверит с первой строки."],
  "orc.ruler":["Орк-Правитель. Вождь, за которым идёт орда. Сильно.", "Орк, который строит царство. Хороший размах.", "Вождь в короне. Угроза для всего королевства."],
  "orc.caregiver":["Орк, который заботится. Читатель не поверит. Или поверит?", "Орк-Опекун. Своих не бросает. Чужих ест.", "Заботливый орк. Новинка сезона."],
  "orc.jester":["Орк-Шут. Ты серьёзно? Шут? Ну ладно...", "Орк шутит. Смеяться обязательно, иначе топор.", "Шут с клыками. Юмор у него тяжёлый."],
};

// v92: едкие заметки редактора на полях досье. Тон зависит от того, насколько выпавшее подходит персонажу:
// по характеру — коротко хвалит или ворчит, мимо характера — язвит
const EDI_FIT = {
  // самые «родные» архетипы персонажа
  top:{knight:"Рыцарь-Воин. Предсказуемо, зато надёжно.", shepherd:"Простой парень из кузни. Классика.", archer:"Разбойница-Бунтарка. А кто же ещё.",
    wizard:"Колдунья-Маг. Неожиданно, как снег зимой.", darkknight:"Чёрный рыцарь-Воин. Шаблон, но рабочий.", orc:"Орк-Воин. Хоть кто-то по жанру."},
  // странные сочетания: персонаж × архетип
  odd:{
    "knight.lover":"Рыцарь-Любовник. Баллада сама себя не напишет.", "knight.regular":"Рыцарь, но «обычный парень»? Плащ не жмёт?",
    "shepherd.seeker":"Кузнец-Искатель? Дальше ярмарки не был, а туда же.", "shepherd.jester":"Шут у наковальни. Молот не урони.",
    "archer.lover":"Лесная разбойница влюбляется? Шериф будет в восторге.", "archer.jester":"Шутит, пока целится. Ну ладно.",
    "wizard.ruler":"Колдунья на троне. Банально, но допустим.", "wizard.creator":"Колдунья-Творец. Лепит что-то. Надеюсь, не из людей.",
    "darkknight.caregiver":"Чёрный рыцарь-Опекун? Он что, котят гладит между набегами?", "darkknight.rebel":"Бунтарь в чёрных латах. Против кого бунтуем, против себя?",
    "orc.jester":"Орк-Шут. Ты серьёзно? Шут? Ну ладно...", "orc.caregiver":"Орк, который заботится. Читатель не поверит. Или поверит?"},
  // слабость героя × архетип: good — логично, odd — язвим
  flaw:{innocent:{odd:["pride","distrust","temper"], good:["past"]}, regular:{}, warrior:{good:["temper","pride"]}, caregiver:{good:["past"], odd:["distrust","temper"]},
    seeker:{good:["distrust","past"]}, rebel:{good:["temper","distrust","pride"]}, lover:{good:["past"], odd:["distrust"]}, jester:{good:["past"], odd:["temper"]},
    sage:{odd:["temper","pride"]}, magician:{good:["pride"]}, creator:{good:["pride"]}, ruler:{good:["pride","distrust"]}},
  fl:{pride:["слишком горд", "слишком горда"], distrust:["никому не верит", "никому не верит"], temper:["сначала бьёт", "сначала бьёт"], past:["живёт прошлым", "живёт прошлым"]},
  oddT:["{A}, а {F}? Ну‑ну.", "{A}, и {F}. Сам придумал?", "{A}, а {F}. Не верю, но пусть.", "{A}, а {F}? Смело. Посмотрим, кто кого."],
  goodT:["{A}, и {F}. Логично.", "Вот это на месте.", "{F}? Для {Ag} в самый раз."],
  // злодей: что скрывает, по характеру
  vhide:{magician:"Фокусы. Цена будет потом.", sage:"Слишком много знает. Это всегда плохо.", creator:"Что-то строит. Лучше бы не достроил.", ruler:"Порядок. Чей порядок?",
    warrior:"Скрывать ему нечего. Или так кажется.", rebel:"Против всех. Даже против себя?", caregiver:"Злодей, который о ком-то заботится? Подозрительно.", jester:"Смеётся. Кому-то будет не смешно."},
};
const EDI_AGEN = {innocent:"Невинного", regular:"Славного малого", warrior:"Воина", caregiver:"Опекуна", seeker:"Искателя", rebel:"Бунтаря", lover:"Любовника", creator:"Творца", jester:"Шута", sage:"Мудреца", magician:"Мага", ruler:"Правителя"};
const EDI_FITW = {g:"В точку", y:"Сойдёт", r:"Мимо"};
// v95: совпадение цветом. Архетип: первые два «родных» без странности — зелёный, странная пара — красный, остальное жёлтый
function ediFitArch(side, ak){
  const id = side === "h" ? ui.protag : ui.antag, D = side === "h" ? SIMF_HEROES[id] : SIMF_VILLAINS[id], L = D && D.arch || [];
  if (EDI_FIT.odd[id + "." + ak]) return "r";
  return L.indexOf(ak) >= 0 && L.indexOf(ak) < 2 ? "g" : "y";
}
function ediFitFlaw(ak, flaw){ const M = EDI_FIT.flaw[ak] || {}; return (M.odd || []).includes(flaw) ? "r" : (M.good || []).includes(flaw) ? "g" : "y"; }
function ediArchNote(side, ak, fem){
  if (!ak) return "";
  const id = side === "h" ? ui.protag : ui.antag, D = side === "h" ? SIMF_HEROES[id] : SIMF_VILLAINS[id], L = D && D.arch || [];
  const PV = EDI_PAIR[id + "." + ak]; if (PV){ if (ui.pre && ui.pre._nv == null) ui.pre._nv = Math.floor(Math.random() * 999); return PV[((ui.pre && ui.pre._nv) || 0) % PV.length]; }
  if (EDI_FIT.odd[id + "." + ak]) return EDI_FIT.odd[id + "." + ak];
  if (L[0] === ak && EDI_FIT.top[id]) return EDI_FIT.top[id];
  return (fem && EDI_NOTE_F[ak]) || EDI_NOTE[ak] || "";
}
function ediFlawNote(ak, flaw, fem){
  const M = EDI_FIT.flaw[ak] || {}, kind = (M.odd || []).includes(flaw) ? "odd" : (M.good || []).includes(flaw) ? "good" : null;
  if (!kind || !EDI_FIT.fl[flaw]) return ({pride:"Гордость. Посмотрим, надолго ли.", distrust:"Никому не верит. Даже мне?", temper:"Горячая голова. Держите воду рядом.", past:"Старая вина. Классика жанра."})[flaw] || "Чего боится?";
  const A = SIMF_ARCH[ak].name, T = kind === "odd" ? EDI_FIT.oddT : EDI_FIT.goodT, h = (A.length * 7 + flaw.length * 3 + (ui.pre && ui.pre.startI || 0)) % T.length;
  return T[h].replace("{A}", A).replace("{Ag}", (EDI_AGEN[ak] || A).toLowerCase()).replace("{kt}", fem ? "которая" : "который").replace("{F}", EDI_FIT.fl[flaw][fem ? 1 : 0]).replace(/^./, c => c.toUpperCase());
}

