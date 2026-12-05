/* ===== v97: пакеты жанров. Движок один; жанр подменяет таблицы SIMF_* своими (формы те же) ===== */
// Фразы, которые раньше были зашиты в движок
const SIMF_TXT = {
  refuse:"Сначала {H} пытается убедить себя, что это не {h:его|её} дело, но к утру уже собирает мешок.",
  join:["В пути к {H.d} прибивается {CN}.", "С этого дня рядом с {hi} идёт {CN}."],
  mute:/^(raven|dragon)$/,
  forceHold:". Защитники держатся, но к утру их вдвое меньше.",
  forceLoss:", и {H} теряет половину припасов.",
  forcePunch:"Так начинаются плохие ночи.",
  beatGone:"{H} узнаёт, что знак подбросили, но попросить у {CG} прощения уже некому.",
  deus:["И тут, откуда ни возьмись, на помощь приходит отряд королевской стражи, о котором до этого не было ни слова.", "И тут в {V.a} ни с того ни с сего ударяет молния.", "В последний миг {V} почему-то спотыкается на ровном месте."],
  argueName:"Спор у костра"};
const SIMG_KEYS = ["HEROES","VILLAINS","HSTEPS","DESIRE","COND_NAME","STRIKE","ARGUE","STYLE","FATE","TXT"];
const SIMG_TAB = () => ({HEROES:SIMF_HEROES, VILLAINS:SIMF_VILLAINS, HSTEPS:SIMF_HSTEPS, DESIRE:SIMF_DESIRE, COND_NAME:SIMF_COND_NAME, STRIKE:SIMF_STRIKE, ARGUE:SIMF_ARGUE, STYLE:SIMF_STYLE, FATE:SIMF_FATE, TXT:SIMF_TXT});
const SIMG = {fantasy:(() => { const T = SIMG_TAB(), o = {}; SIMG_KEYS.forEach(k => o[k] = Object.assign({}, T[k])); return o; })()};
let SIMG_CUR = "fantasy";
function simUseGenre(g){
  if (!SIMG[g] || g === SIMG_CUR) return !!SIMG[g];
  const T = SIMG_TAB(), P = SIMG[g];
  SIMG_KEYS.forEach(k => { const t = T[k]; Object.keys(t).forEach(x => delete t[x]); Object.assign(t, P[k]); });
  for (const k in SIMF_GOALS) delete SIMF_GOALS[k]; for (const k in SIMF_GOAL_NAME) delete SIMF_GOAL_NAME[k];
  for (const k in SIMF_DESIRE){ SIMF_GOALS[k] = SIMF_DESIRE[k].conds; SIMF_GOAL_NAME[k] = SIMF_DESIRE[k].name; }
  if (typeof PERKS !== "undefined" && PERKS.argue) PERKS.argue[0] = SIMF_TXT.argueName;
  SIMG_CUR = g; return true;
}

