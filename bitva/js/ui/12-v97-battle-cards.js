/* ===== v97: бой без колеса пути; карточки битов всплывают в бою, в момент своего события ===== */
// Бой детерминирован по сиду (ENG.r), поэтому его можно прогнать заранее и узнать, какие карточки выпадут.
// Свой генератор у боя свой: тексты лога и прочие случайности его больше не сдвигают.
(function(){
  const REAL = new WeakSet(), _mf = makeFight, _st = step;
  makeFight = function(s){ if (ui.fightSeedNext != null) s = Object.assign({}, s, {seed:ui.fightSeedNext}); const f = _mf(s); f._r = ENG.r; REAL.add(f); ENG.r = Math.random; return f; };
  step = function(f){ if (!REAL.has(f)) return _st(f); const o = ENG.r; ENG.r = f._r; try { return _st(f); } finally { ENG.r = o; } };
})();
function preRunCards(){
  ui.preCards = null; ui.preSyn = null; ui.preBeats = null; ui.fightSeedNext = ui.bookSeedNext = null;
  if (!SIM_ON(ui.genre) || !ui.pre) return;
  const seed = Math.floor(Math.random() * 4294967296), bseed = Math.floor(Math.random() * 1e9), sF = ui.f, sB = ui.book, sT = SYN_TIPS_PENDING, sE = ui.edBeats;
  ui.fightSeedNext = seed; ui.bookSeedNext = bseed;
  try {
    const f = makeFight(setup()); ui.f = f; bookStart(f); f.noHints = true;
    let g = 0; while (!f.over && g++ < 700) step(f).forEach(bookEvent);
    const r = score(f), book = buildBook(f, r.type), R = simRun(f);
    if (book.retell && book.retell.card){ simPerkDefs(); const Cd = book.retell.card; Cd.simEv = R.ev; Cd.shape = R.shape; Object.assign(Cd, R.card); applyPerks(r, Cd, f); }
    r.perks = r.perks || [];
    simBeatsHTML(R, r, f, () => "");
    ui.preCards = ui.edBeats.map(b => Object.assign({}, b)); ui.preSyn = R.syn; ui.preBeats = R.beats;
  } catch (e){ console.warn("v97 preRun", e); ui.preCards = null; }
  ui.f = sF; ui.book = sB; SYN_TIPS_PENDING = sT; ui.edBeats = sE;
}
const _v97Start = startFight;
startFight = function(){ preRunCards(); ui.bcShown = new Set(); try { _v97Start(); } finally { ui.fightSeedNext = ui.bookSeedNext = null; } };
function bcardShow(b){
  const w = $("#world"); if (!w) return;
  let box = w.querySelector(".bcards"); if (!box){ box = document.createElement("div"); box.className = "bcards"; w.appendChild(box); }
  const el = document.createElement("div"); el.className = "bcard t-" + b.tier[0]; el.style.setProperty("--bc", b.col);
  el.innerHTML = `<small>${esc(b.st)}</small><b>${esc(b.lab)}</b><i>${esc(b.tier[1])}</i>${b.perks && b.perks.length ? `<em>${b.perks.map(p => esc(p.name)).join(" · ")}</em>` : ""}`;
  box.appendChild(el); requestAnimationFrame(() => requestAnimationFrame(() => el.classList.add("on")));
  const sp = Math.sqrt(ui.speed || 1); setTimeout(() => { el.classList.add("off"); setTimeout(() => el.remove(), 600); }, 3000 / sp);
}
const _v97StageUI = stageUI;
stageUI = function(e){ _v97StageUI(e);
  if (e.t !== "stage" || !ui.preCards || ui.finished) return;
  const sp = Math.sqrt(ui.speed || 1);
  ui.preCards.forEach((b, i) => { if (b.si !== e.si || ui.bcShown.has(i)) return; ui.bcShown.add(i);
    const k = [...ui.bcShown].filter(j => ui.preCards[j].si === e.si).length - 1;
    setTimeout(() => { if (ui.f && !ui.finished) bcardShow(b); }, (500 + k * 700) / sp); });
};
// подписи карточек выбираются от сида книги: в бою и на итоге они одинаковые
const _v97Beats = simBeatsHTML;
simBeatsHTML = function(R, r, f, pk, term){ const M = Math.random; Math.random = mulberry(((ui.book && ui.book.seed) || 1) * 3 + 777); try { return _v97Beats(R, r, f, pk, term); } finally { Math.random = M; } };

/* v97: досье Детектива — сноски редактора на пары «персонаж + архетип» */
Object.assign(EDI_PAIR, {
  "inspector.seeker":["Сыщик-Искатель. Один, под дождём, с вопросами. То, что надо.", "Ищет правду и не ждёт напарника. Хороший нуар.", "Одиночка с жетоном. Читатель пойдёт за ним."],
  "inspector.warrior":["Инспектор-Воин. Сначала стреляет, отчёт пишет потом. Работает.", "Крепкий кулак и револьвер. Честный жанр.", "Воин в плаще. Город его побаивается, и правильно."],
  "inspector.caregiver":["Инспектор-Опекун? Он что, носит свидетелям суп?", "Заботливый коп. Начальство в шоке.", "Опекун с револьвером. Дочь хотя бы обрадуется."],
  "inspector.rebel":["Инспектор против системы, в которой служит. Пенсию не ждёт, видимо.", "Бунтарь с жетоном. Жетон, кстати, скоро отберут.", "Против всех, включая начальника. Ну-ну."],
  "inspector.jester":["Инспектор-Шут. Шутит над трупами? Смело.", "Остряк из отдела убийств. Начальство не смеётся.", "Шут в плаще. Хоть свидетелям повеселее."],
  "reporter.jester":["Репортёрша-Шут. Язык острее пера. Отлично.", "Шутит, пока снимает. Ей идёт.", "Остра на язык. Редактор бы ей это простил."],
  "reporter.seeker":["Ищет сенсацию и найдёт. Хорошая героиня.", "Искательница с блокнотом. Город от неё не спрячется.", "Нос по ветру, камера наготове. В точку."],
  "reporter.rebel":["Бунтарка из «Курьера». Против всех, кто врёт. То есть против всех.", "Пишет то, что запрещено. Редактор седеет.", "Бунтарка с камерой. Шуму будет много."],
  "reporter.lover":["Репортёрша влюбляется в главного подозреваемого? Классика, но я против.", "Любовь в редакции. Сроки сорваны.", "Влюблена. Камеру хоть не урони."],
  "reporter.innocent":["Невинная репортёрша? В «Курьере»? Не смеши.", "Верит людям. В Портсити. Ага.", "Наивная журналистка. Неделю продержится, если повезёт."],
  "coroner.sage":["Судмедэксперт-Мудрец. Мёртвые ему всё расскажут. Сильно.", "Знает больше всех и молчит. Отличный образ.", "Мудрый доктор при морге. Именно так."],
  "coroner.creator":["Доктор-Творец. Собирает правду по кусочкам. Красиво.", "Изобретатель в халате. Лаборатория ждёт.", "Творец в морге. Звучит жутко, работает отлично."],
  "coroner.caregiver":["Опекун. Живых он тоже лечит, если попросить.", "Заботливый доктор. Жене повезло.", "Сначала жена, потом трупы. Разумно."],
  "coroner.regular":["Судмедэксперт «как все»? Как все режет трупы по утрам?", "Обычный парень из морга. Обычный, говоришь?", "Славный малый со скальпелем. Ну-ну."],
  "coroner.magician":["Судмедэксперт-Маг. Воскрешать будем?", "Маг в морге. Мёртвые, держитесь.", "Фокусник со скальпелем. Я начинаю волноваться."],
  "widow.lover":["Роковая вдова из-за любви. Нуар доволен.", "Любила, потеряла, мстит. Всё на месте.", "Вдова-Любовница. Сильно и красиво."],
  "widow.magician":["Вдова-Маг. Плетёт сети, как паук. Отличный злодей.", "Манипуляторша в перчатках. То, что нужно.", "Фокусы, письма, улыбки. Опасно и цельно."],
  "widow.caregiver":["Вдова, которая о ком-то заботится? Подозрительно.", "Опекунша в трауре. Кому-то от этой заботы будет плохо.", "Заботится. Любой ценой. Страшненько."],
  "widow.ruler":["Вдова на троне порта. Корона из жемчуга?", "Правительница в чёрном. Порт, держись.", "Хочет командовать. Покойный муж бы удивился."],
  "banker.ruler":["Банкир-Правитель. Город в кармане. Сильная угроза.", "Хозяин города в дорогом костюме. Именно так.", "Правит деньгами. Ясный, страшный злодей."],
  "banker.warrior":["Банкир-Воин? Тростью машет?", "Воин с золотой тростью. Ладно, бывает.", "Банкир лезет в драку сам. Охрана в отпуске?"],
  "banker.creator":["Банкир-Творец. Строит новый город на чужих костях. Размах.", "Творец с чековой книжкой. Хороший злодей.", "Строит империю. Красиво и жутко."],
  "banker.caregiver":["Банкир-Опекун? Он раздаёт кредиты сиротам?", "Заботится о сыне. Остальным не повезло.", "Опекун с сейфом. Звучит как анекдот."],
  "professor.sage":["Профессор-Мудрец. Знает больше всех. Самый опасный вид злодея.", "Холодный ум в тёмных очках. Отлично.", "Мудрец с клинком в трости. Сильно."],
  "professor.creator":["Профессор-Творец. Что-то строит в подвале. Добром не кончится. Отлично.", "Творец со склянками. Жуткий и цельный.", "Изобретает страшное с гордостью. В точку."],
  "professor.magician":["Профессор-Маг? Наука, а потом вдруг фокусы?", "Маг в твидовом пиджаке. Ну, допустим.", "Фокусник с кафедры. Студенты в ужасе."],
  "professor.rebel":["Старик-Бунтарь. В семьдесят лет против всех? Бодро.", "Бунтарь в твиде. Протестует против деканата?", "Бунтарь с тростью. Революция по расписанию."],
});
Object.assign(EDI_FIT.top, {inspector:"Сыщик-Искатель. Предсказуемо, зато по жанру.", reporter:"Репортёрша-Шут. А кто же ещё.", coroner:"Доктор-Мудрец. Классика.",
  widow:"Роковая вдова. Неожиданно, как дождь в Портсити.", banker:"Банкир-Правитель. Шаблон, но рабочий.", professor:"Профессор-Мудрец. Хоть кто-то по жанру."});
["inspector.jester","inspector.caregiver","reporter.innocent","reporter.lover","coroner.magician","coroner.regular","widow.caregiver","widow.ruler","banker.caregiver","banker.warrior","professor.magician","professor.rebel"].forEach(k => { EDI_FIT.odd[k] = EDI_PAIR[k][0]; });
Object.assign(OPH_T, {inspector:-1.1, reporter:0.8, coroner:-0.5, widow:1.0, banker:-0.8, professor:0.6});
// подписи карточек: нуарные варианты там, где фэнтезийные не подходят
const BT_DET = {
  "goal.defend":["Гавань не продаётся","Свой квартал","Держать оборону"], "goal.expose":["Правда наружу","Первая полоса","Вывести на чистую воду"], "goal.unite":["Все заодно","Весь квартал","Город встаёт"],
  "goal.lead_out":["Билет на север","Вывезти свидетелей","Последний поезд"], "goal.legacy":["Последнее дело","Бумаги старшего","Незакрытое дело"],
  FIND:["По следу","Адрес найден","Где он прячется"], ARMY:["Плечом к плечу","Свои люди","Подмога"], ENTER:["В логово","Чёрный ход","Через крышу"],
  INSIDE:["Свой человек","Весточка изнутри","Открытая дверь"], ROAD:["Дорога найдена","Из города","Путь открыт"], PEOPLE:["Люди согласны","Чемоданы собраны","Пора уезжать"],
  LEGACY:["Последнее дело","Записи старшего","Наследство"], MEANS:["Козырь найден","Улика против врага","Ключ к победе"],
  vtrace:["Тень злодея","Чужая игра","Шёпот в темноте","Следы под дождём"], strike:["Натиск злодея","Налёт","Засада","Ночной визит"],
  "argue.g":["Отличный диалог","Слово в лоб","Разговор начистоту"], argue:["Разговор в закусочной","Спор в машине"],
  death:["Потеря друга","Цена победы","Пустой стул в закусочной"], "finale.x":["Проигранный бой","Город побеждает"],
  epi:["Что было потом","Утро после дождя","Тихий эпилог"], "epi.x":["Что осталось","Мокрый пепел"]};
const BT_FAN = {}; for (const k in BT_DET) BT_FAN[k] = BT_POOL[k];
const _v97BeatInfo = beatInfo;
beatInfo = function(b, R, S){ const D = SIMG_CUR === "detective"; for (const k in BT_DET) BT_POOL[k] = D ? BT_DET[k] : BT_FAN[k]; return _v97BeatInfo(b, R, S); };

