// v63: подключение симуляции к синопсису. Пока только Фэнтези; остальные жанры идут старым движком.
const SIM_ON = g => !!SIMG[g] && simUseGenre(g); // v97: жанр с пакетом идёт новым движком
const SIM_DIRECTOR_N = 300; // v66: режиссёр истории (Сюжет) перебирает столько вариантов на одном бою
function simRun(f){
  const B = ui.book, max = B.max || f.hero.maxHp, FLM = {reckless:"temper", stubborn:"pride", greed:"distrust", naive:"past"};
  const stages = B.stages.filter(s => !s.dropped && !s.cut).map(s => { const ex = s.ex || [], ids = k => ex.filter(x => x.k === k).map(x => x.c.id);
    return {si:s.si, fight:s.type === "minion" || s.type === "meet", win:s.type === "meet" ? s.hmin / max > 0.3 : s.res === "down", low:s.hmin / max < 0.3, joins:ids("join"), dies:ids("die"), saves:ids("save")}; });
  const comps = f.comps.map(c => { const j = stages.find(s => s.joins.includes(c.id)), w = String(BOOK_NOUNS.ru["comp-" + f.setup.genre + "-" + c.id] || c.name).split("|");
    return {id:c.id, joinSi:j ? j.si : (c.si || 3), f:{n:w[0], g:w[1] || w[0], d:w[2] || w[0], a:w[3] || w[0], i:w[4] || w[0]}, gen:w[5] || "m"}; });
  const fl = B.plan && B.plan.flaw;
  return simDirect({n:SIM_DIRECTOR_N, hero:f.setup.protag, villain:f.setup.antag, seed:B.seed, skills:f.setup.skills, end:f.end, cutAt:f.cutAt, flaw:(ui.pre && ui.pre.key === simPreKey() && ui.pre.flaw) || FLM[fl] || fl, stages, comps, ha:ui.pre && ui.pre.key === simPreKey() ? ui.pre.ha : null, va:ui.pre && ui.pre.key === simPreKey() ? ui.pre.va : null, startI:ui.pre && ui.pre.key === simPreKey() ? ui.pre.startI : null});
}
// v64: перки из событий симуляции (перки качества от пар навыков остаются как были)
function simPerkDefs(){
  Object.assign(PERKS, {gun:["Чеховское ружьё", 3, 2, "Поворот объясняет след, который герой видел раньше: деталь из начала выстрелила."],
    sore:["Удар в больное", 2, 3, "Злодей бьёт точно в слабость героя, и это видно по поступкам."],
    payoff:["Средство сработало", 2, 2, "Найденное в середине книги решает финал."]});
  Object.assign(TROPES, {offchar:{g:["Неожиданный поступок", 2, 1, "Герой действует не по своему характеру, и это работает как открытие."], b:["Не в характере", -3, -2, "Герой то и дело поступает так, как ему не свойственно."]}});
  Object.assign(PERKS, {fresh:["Свежий ход", 2, 2, "Герой делает то, чего от жанра не ждёшь: ход из его собственной биографии или попутчика."],
    trodden:["Проторённая дорога", -2, -1, "Каждый шаг героя читатель угадывает за страницу."],
    argue:["Спор у костра", 2, 3, "Попутчик говорит герою в лицо о его слабости, и это меняет финал."],
    mono:["Монолог по бумажке", -2, -2, "Злодей перед боем зачитывает свой план, как доклад."]});
  Object.assign(EVENT_PAIR, {gun:"invent", sore:"psych", payoff:"invent", offchar:"types", compmem:"types", fresh:"invent", trodden:"invent", argue:"ear", mono:"wit"});
}
// v66: какой этап конвейера навыков отвечает за событие перка
const SIM_STAGE = {arc:"Персонажи", sore:"Персонажи", offchar:"Персонажи", revenge:"Персонажи", mentor:"Персонажи",
  fresh:"Креативность", trodden:"Креативность", compmem:"Креативность",
  gun:"Сюжет", payoff:"Сюжет", nouse:"Сюжет", deus:"Сюжет", dangle:"Сюжет",
  vmono:"Диалоги", argue:"Диалоги", mono:"Диалоги"};
