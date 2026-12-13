// =====================================================================================
// СИМУЛЯТОР БАЛАНСА · sim.js — один забег 20 → 70 лет
// -------------------------------------------------------------------------------------
// run(file, стиль, seed) → итог забега (объект final() из bot.js + samples[] + errs[]).
//   1) game.load — свежая песочница с игрой, Math.random на seed;
//   2) newGame(имя, -, стартовый жанр, коронный навык) — как кнопка «Начать» (src/js/08-new-game.js);
//   3) каждую неделю: bot.week(стиль) → 7 × dayTick() (день; на 7-й день внутри weekTick: деньги, издатели, продажи);
//   4) до S.ended (70 лет, weekTick ставит) или 51 года игрового времени.
// Ошибки игры/бота не роняют забег: копятся в errs (их показывает отчёт — это тоже находки).
// Из консоли: node tools/sim/balance/sim.js dist/ekonomika.html <стиль> [seed] — краткая сводка одного забега.
// С чем связано: ← run.js (пачка забегов в потоках), ← game.js, bot.js, styles.json.
// =====================================================================================
const path=require('path');const {load}=require('./game.js');const {BOT}=require('./bot.js');
const STY=require('./styles.json');
function run(file,style,seed,opt={}){
 const P=STY[style];if(!P)throw new Error('нет стиля '+style+' в styles.json');
 const {ev}=load(file,seed);
 ev(`newGame('Бот',null,${JSON.stringify(P.startG)},${JSON.stringify(P.crown)})`);
 const bot=ev('('+BOT.toString()+')()');   // политика бота живёт внутри игры (см. шапку bot.js)
 const samples=[];const every=opt.every||13;const errs=[];
 for(let w=0;w<52*51&&!ev('S.ended');w++){
  try{bot.week(P)}catch(e){errs.push('бот, неделя '+w+': '+e.message);if(errs.length>20)break}
  try{ev('for(let d=0;d<7&&!S.ended;d++)dayTick()')}catch(e){errs.push('игра, неделя '+w+': '+e.message);if(errs.length>20)break}
  if(w%every===0)samples.push(bot.sample())}
 samples.push(bot.sample());
 const fin=bot.final();fin.style=style;fin.seed=seed;fin.errs=errs;fin.samples=samples;
 fin.ver=ev('VER');   // версия прототипа (js/15-runlog.js)
 return fin}
module.exports={run};
if(require.main===module){const [file,style,seed]=process.argv.slice(2);const t=Date.now();const r=run(path.resolve(file),style||'grafoman',+(seed||1));
 const {samples,books,tree,perks,own,mssLeft,...rest}=r;console.log(JSON.stringify(rest));
 console.log('книг',books.length,'узлов дерева',Object.keys(tree).length,'перков',perks.length,'—',Date.now()-t,'мс')}
