/* ===== v79: уникальные карточки битов, фото без повторов, три оценки качества ===== */
const bHash = t => { let h = 7; for (const c of String(t || "")) h = (h * 31 + c.charCodeAt(0)) >>> 0; return h; };
function compIdByName(g, name){ const cd = (COMPANIONS[g] || []).find(a => String(BOOK_NOUNS.ru["comp-" + g + "-" + a[0]] || a[1]).split("|")[0] === name); return cd ? cd[0] : ""; }
const BT_POOL = {
  "start.g":["Сильное начало","Яркий пролог","Мир на ладони"], "start.b":["Вялое начало","Скучный пролог"], "start":["Начало","Тихая жизнь","Пока всё спокойно"],
  hook:["Беда на пороге","Гром среди ясного неба","Конец спокойной жизни","Ночь, когда всё началось"],
  "goal.avenge":["Клятва мести","Кровь за кровь","Счёт к злодею"], "goal.ransom":["Выкуп","Цена за близкого","Торг"], "goal.swap":["Обмен","Последняя цена","Жизнь за жизнь"], "goal.free_all":["Свободу всем","Ни одного пленника","Открытые клетки"], "goal.steal":["Тихая кража","Из-под носа","Ночной вор"], "goal.expose":["Правда наружу","Долина должна знать","Улики"], "goal.unite":["Одно знамя","Вся долина","Союз хуторов"], "goal.lead_out":["Исход","Через перевал","Дорога прочь"], "goal.stop_plan":["Разгадать замысел","Пока не поздно","Чужой план"], "goal.legacy":["Дело наставника","Наследство","Недописанное"], goal:["Герой решается","Путь выбран","Дело чести"],
  refuse:["Герой медлит","Не моя война","Шаг назад"],
  FIND:["По следу","Карта и слухи","Где он прячется"], WEAK:["Слабое место врага","Ахиллесова пята","Тайна злодея"], ARMY:["Плечом к плечу","Знамя поднято","Союзники"],
  ENTER:["В логово","За стену","Чёрный ход"], PRICE:["Выкуп собран","Последние деньги","Цена свободы"], INSIDE:["Свой человек","Весточка изнутри","Ключи от решётки"], ALLY:["Новый союзник","Рука помощи","Не в одиночку"], PROOF:["Улика","Свидетель","Доказательство"], ROAD:["Тропа найдена","Через горы","Путь открыт"], PEOPLE:["Люди согласны","Узлы собраны","Пора уходить"], PLAN:["Замысел раскрыт","Картина сложилась","Вот что он задумал"], LEGACY:["Дело наставника","Записи старика","Наследство"], MEANS:["Оружие найдено","Клинок для врага","Ключ к победе"],
  rare:["Неожиданный ход","Ход конём","Никто не ждал"], fail:["Осечка","Мимо цели","Тупик","Не вышло"],
  vtrace:["Тень злодея","Чужая игра","Шёпот в темноте","Следы на снегу"], "vtrace.last":["Злодей у цели","Часы тикают"],
  "strike.c":["Удар в больное","По старой ране","Яд сомнения"], "strike.res":["Не поддался","Выстоял"], strike:["Натиск злодея","Набег","Осада","Засада"],
  twist:["Сюжетный поворот","Маски сброшены","Всё было иначе"], beat:["Победа над собой","Перелом","Другой человек"],
  "argue.g":["Отличный диалог","Слово в лоб","Правда у костра"], argue:["Разговор у костра","Спор в пути"],
  join:["Встреча компаньона","Новый попутчик","Нас стало больше"], death:["Потеря друга","Цена победы","Пустое место у костра"],
  react:["Злодей огрызается","Ответный удар","Злодей замечает"], finale:["Решающий бой","Лицом к лицу","Последняя схватка"], "finale.x":["Проигранный бой","Тьма побеждает"],
  epi:["Что было потом","Новый рассвет","Тихий эпилог"], "epi.x":["Что осталось","Пепел"]};
// v96: запасные названия для «@»-карточек, чтобы в одной книге не было трёх «Спутник выручает»
const BT_ALT = {"Спутник выручает":["Плечо друга", "Не в одиночку", "Помощь в пути", "Вовремя рядом"], "Тень прошлого":["Старый долг", "Эхо прошлого", "Из глубины лет"], "Цена хода":["Дорогая цена", "Чем заплачено", "Жертва ради цели"]};
function beatPoolKey(b, R, S, lab){
  switch (b.kind){
    case "start": return S.style >= 7 ? "start.g" : S.style <= 3 ? "start.b" : "start";
    case "goal": return BT_POOL["goal." + R.meta.goal] ? "goal." + R.meta.goal : "goal";
    case "hstep": if (!b.ok) return "fail"; if (b.rare) return /прошл|отц|мат|детств|юност/i.test(b.text) ? "@Тень прошлого" : /жертв|цен[аоуы]/i.test(b.text) ? "@Цена хода" : b.comp ? "@Спутник выручает" : "rare"; return b.cond;
    case "vtrace": return b.dangle ? null : b.last ? "vtrace.last" : "vtrace";
    case "strike": return R.meta.vCun ? (b.res ? "strike.res" : "strike.c") : "strike";
    case "argue": return S.dialog >= 7 ? "argue.g" : "argue";
    case "join": return b.comp ? "@" + capS(b.comp) + " в отряде" : "join";
    case "finale": return R.meta.deus ? null : b.ok === false ? "finale.x" : "finale";
    case "epi": { const fin = R.beats.find(x => x.kind === "finale"); return fin && fin.ok === false ? "epi.x" : "epi"; }
    case "hook": case "refuse": case "twist": case "beat": case "death": case "react": return b.kind;
  }
  return null;
}
const _v79BeatInfo = beatInfo;
beatInfo = function(b, R, S){
  const x = _v79BeatInfo(b, R, S); if (!R || !S) return x;
  if (b._lab){ x[0] = b._lab; return x; }
  if (ui._btR !== R){ ui._btR = R; ui._btUsed = new Set(); ui._btSalt = Math.floor(Math.random() * 997); }
  const key = beatPoolKey(b, R, S, x[0]); let lab = x[0];
  if (key && key[0] === "@"){ lab = key.slice(1); const A = BT_ALT[lab]; if (A && ui._btUsed.has(lab)){ const h = bHash(b.text + b.si) + (ui._btSalt || 0); for (let i = 0; i < A.length; i++){ const c = A[(h + i) % A.length]; if (!ui._btUsed.has(c)){ lab = c; break; } } } }
  else if (key && BT_POOL[key]){ const P = BT_POOL[key], h = bHash(b.text + b.si + b.kind) + (ui._btSalt || 0); lab = P[h % P.length];
    for (let i = 0; i < P.length && ui._btUsed.has(lab); i++) lab = P[(h + i + 1) % P.length]; }
  ui._btUsed.add(lab); b._lab = lab; x[0] = lab; return x;
};
// фото на карточках: кандидаты по типу бита, без повторов в одной книге; попутчики и злодей своими портретами
const SC_ALL = ["village","fire","oath","shadow","army","book","sword","camp","gates","betray","speech","duel","storm","thread","dawn","throne"];
function edrPhotos(EB, R, f){
  const used = new Set(), g = f.setup.genre, fin = EB.find(x => x.kind === "finale");
  const cp = b => { const id = b.comp && compIdByName(g, b.comp); return id && PT_IMG["c-" + id] ? "@" + PT_IMG["c-" + id] : null; };
  const vp = PT_IMG[f.setup.antag] ? "@" + PT_IMG[f.setup.antag].replace(/\?.*$/, "") : null;
  const C = b => { if (SIMG_CUR === "detective" || SIMG_CUR === "drama"){ const d = dScene(b, R, fin, cp, vp); if (d) return d; } switch (b.kind){
    case "start": return ["village","dawn"]; case "hook": return ["fire","storm"]; case "goal": return ["oath","sword"]; case "refuse": return ["thread","book","village"];
    case "vtrace": return ["shadow","thread","speech"]; case "react": return ["army","betray"];
    case "hstep": if (!b.ok) return ["storm","thread"]; if (b.rare) return [cp(b),"book","speech"];
      return ({MEANS:["sword","gates"], WEAK:["book","shadow"], ENTER:["gates","throne"], FIND:["thread","shadow","camp"], ARMY:["army","camp"], PRICE:["camp","village"], INSIDE:["gates","speech"], ALLY:["speech","army","camp"], PROOF:["book","thread"], ROAD:["dawn","camp","thread"], PEOPLE:["speech","village"], PLAN:["book","shadow","thread"], LEGACY:["book","oath"]})[b.cond] || ["camp"];
    case "join": return [cp(b),"camp"]; case "argue": return ["camp",cp(b)]; case "beat": return ["dawn","oath","camp"]; case "death": return [cp(b),"fire","storm"];
    case "strike": return ["betray","army","fire"]; case "twist": return ["shadow","book","betray"]; case "mono": return [vp,"speech"];
    case "finale": return R && R.meta && R.meta.deus ? ["storm","duel"] : ["duel","throne"]; case "epi": return fin && fin.ok === false ? ["throne","village"] : ["dawn","village"];
    case "cut": return ["thread"]; } return []; };
  EB.forEach(b => { const L = C(b).filter(Boolean); let pick = L.find(x => !used.has(x)) || SC_ALL.find(x => !used.has(x)) || L[0] || "book"; used.add(pick);
    b.ph = pick[0] === "@" ? pick.slice(1) : SC_DIR() + pick + ".jpg"; b.phPortrait = pick[0] === "@"; });
}
// три оценки качества: производные от навыков и уже посчитанных перков, движок не трогаем
function edrQual(R, r, f){
  const S = f.setup.skills, P = k => r.perks.find(p => p.k === k), good = k => P(k) && !P(k).bad, bad = k => P(k) && P(k).bad, EB = ui.edBeats || [];
  const n = k => EB.filter(b => b.kind === k).length, rare = EB.filter(b => b.kind === "hstep" && b.rare && b.ok).length, dangles = EB.filter(b => b.kind === "vtrace" && /Оборванная/.test(b.lab)).length;
  const cl = x => Math.max(1, Math.min(10, Math.round(x * 10) / 10));
  const Q = [
    ["Мир", cl(S.creativity * 0.6 + S.style * 0.4 + Math.min(2, rare) * 0.4 + (good("fresh") ? 0.5 : 0) + (good("compmem") ? 0.3 : 0) - (R.meta.deus ? 1 : 0)),
      "Лор и вселенная: насколько мир живой и свой. Считается от Креативности (60%) и Стиля (40%), плюс неожиданные ходы и памятные спутники, минус «бог из машины»."],
    ["Персонажи", cl(S.chars * 0.6 + S.dialog * 0.4 + (n("beat") ? 0.7 : 0) + (good("argue") ? 0.4 : 0) + (good("vmono") ? 0.4 : 0) + (n("death") ? 0.3 : 0) - (bad("mono") || R.ev.includes("mono") ? 0.7 : 0)),
      "Живые ли герой и злодей. От Персонажей (60%) и Диалогов (40%), плюс внутренняя арка героя, спор у костра, голос злодея и цена потерь, минус монолог по бумажке."],
    ["Интрига", cl(S.plot * 0.6 + S.creativity * 0.4 + (good("gun") ? 0.8 : 0) + (good("payoff") ? 0.5 : 0) + (n("twist") ? 0.3 : 0) - dangles * 0.8 - (R.meta.deus ? 1.2 : 0) - (bad("nouse") ? 0.5 : 0) - (n("cut") ? 2 : 0)),
      "Связность, повороты и напряжение. От Сюжета (60%) и Креативности (40%), плюс выстрелившее ружьё и поворот, минус оборванные нити, «бог из машины» и обрыв рукописи."]];
  const word = v => v < 4 ? "слабо" : v < 6 ? "сносно" : v < 8 ? "крепко" : "блестяще";
  Q.forEach(([t, v, d], i) => { SYN_TIPS["q" + i] = `<div class="tip-h">${t}: ${v.toFixed(1)} из 10</div><p>${esc(d)}</p>`; });
  return `<div class="edr-q">${Q.map(([t, v], i) => `<div class="pp edr-qi" data-tip="q${i}" role="button" tabindex="0" style="--r:${[-1.2, .8, -.5][i]}deg;--v:${v * 10}%"><span class="pin"></span><span class="q-t">${t}</span><b>${v.toFixed(1)}</b><em><i></i></em><small>${word(v)}</small></div>`).join("")}</div>`;
}
// v84: стартовый фон акта I по герою (manifest bg "fantasy@<protag>"), рыцарь остаётся в замке
const _v84PickBg = pickBg;
pickBg = function(genre, act){
  if (act === 0 && ui.protag){ const L = ART.bgv[genre + "@" + ui.protag]; if (L && L[0] && L[0].length) return {im:L[0][0], act:0}; }
  return _v84PickBg(genre, act);
};
// v86: фон акта II по событию этапа: миньон → его место, встреча со злодеем → подступы к логову, новый попутчик → таверна; низшая точка = ливень (как было)
const _v86PickBg = pickBg;
pickBg = function(genre, act){
  const f = ui.f;
  if (act === 1 && f && (genre === "fantasy" || genre === "detective")){
    const h = f.hero, low = f.si === 7 || (h && h.maxHp && h.hp / h.maxHp < 0.35) || (f.compDeaths || 0) > 0;
    if (!low){
      const foe = ui.dispFoe, B = ui.book, cur = B && B.cur;
      let key = foe && foe.minion ? "@" + foe.minion : foe && foe.boss ? "@lair-" + ui.antag : cur && (cur.ex || []).some(x => x.k === "join") ? "@tavern" : null;
      if (key) ui.bgStage = {si:f.si, key}; else if (ui.bgStage && ui.bgStage.si === f.si) key = ui.bgStage.key;
      const L = key && ART.bgv[genre + key];
      if (L && L[0] && L[0].length){ const w = document.querySelector(".world.rainy"); if (w) w.classList.remove("rainy"); return {im:L[0][0], act:1, ground:genre === "fantasy" ? ({"@guard":107})[key] : undefined}; }
    }
  }
  return _v86PickBg(genre, act);
};

