// Автобой для нового движка: те же числа, что в прототипе (makeFight/attack), но бой — событие истории.
// Факты мира меняют стартовые условия боя, исход боя возвращается фактами.
const HEROES={knight:{name:'Сэр Эдвин',hp:1.1,atk:1},shepherd:{name:'Томас Грей',hp:1,atk:0.95},archer:{name:'Мара Сойер',hp:0.95,atk:1.1},
  inspector:{name:'Лео Корд',hp:1.1,atk:1},reporter:{name:'Дот Келли',hp:0.95,atk:1.05},coroner:{name:'Винсент Морган',hp:1,atk:1}};
const FOES={wizard:{name:'Морвен',hp:1,atk:1.15,crit:0.13},darkknight:{name:'Чёрный Ульрих',hp:1.1,atk:1,crit:0.13},orc:{name:'Гроннак',hp:1.15,atk:0.95,crit:0.08},
  widow:{name:'Эленор Блэк',hp:1,atk:1.12,crit:0.12},banker:{name:'Хольт',hp:1.1,atk:0.98,crit:0.1},professor:{name:'Кесслер',hp:0.95,atk:1.15,crit:0.13}};
const MIN_NAME={detective:{guard:'Вышибала клуба',mob:'Портовые громилы',lt:'Наёмный стрелок'}};
const MINIONS={guard:{name:'Страж моста',hp:0.32,atk:0.72,tier:0},mob:{name:'Гоблины',hp:0.4,atk:0.7,tier:1},lt:{name:'Тролль-палач',hp:0.55,atk:0.85,tier:2},
  drowned:{name:'Болотные утопцы',hp:0.34,atk:0.7,tier:0},xbow:{name:'Наёмный арбалетчик',hp:0.3,atk:0.78,tier:0},
  warg:{name:'Стая варгов',hp:0.4,atk:0.74,tier:1},skel:{name:'Костяной страж',hp:0.42,atk:0.7,tier:1},golem:{name:'Каменный голем',hp:0.58,atk:0.8,tier:2}};
const ACT_MULT=[1,1.25,1.6];

function makeHero(id,ph){ const P=HEROES[id]; const maxHp=Math.round(140*P.hp*(1+0.05*ph)); return {name:P.name,maxHp,hp:maxHp,atk:4*P.atk*(1+0.06*ph),crit:0.165}; }

// R — генератор движка; act 0..2; mods — из фактов мира
function encounter(R,hero,kind,o){
  const act=o.act, mods=o.mods||{};
  let foe;
  if(kind==='boss'){ const A=FOES[o.villain]; foe={name:A.name,maxHp:Math.round(120*A.hp*(1+0.05*(o.pv||0))),atk:4.24*A.atk*(1+0.06*(o.pv||0)),crit:A.crit}; }
  else { const M=MINIONS[kind]; foe={name:(MIN_NAME[o.genre]||{})[kind]||M.name,maxHp:Math.round(hero.maxHp*M.hp*0.55),atk:hero.atk*M.atk,crit:0.08}; }
  foe.hp=foe.maxHp;
  const heroStart=hero.hp/hero.maxHp;
  if(mods.vpower) foe.hp*=1+0.12*mods.vpower;  // злодей усилился по своему плану
  if(mods.means) foe.hp*=0.75;                 // средство против слабости
  if(mods.army&&kind==='boss') foe.hp*=0.9;  // войско связывает слуг
  const foeStart=foe.hp/foe.maxHp; const hAtk=hero.atk*(mods.hardened?1.1:1), miss0=mods.knowsGoal?2:0;
  const comp=mods.comp?{hp:Math.round(hero.maxHp*0.28),atk:hero.atk*0.14,save:mods.bond}:null;
  const formH=0.78+R()*0.44, formF=0.78+R()*0.44, cap=kind==='boss'?60:14;
  const beats=[]; let crits=0, misses=miss0, swings=0, lead=0, minH=hero.hp/hero.maxHp;
  for(let turn=0;turn<cap&&hero.hp>0&&foe.hp>0;turn++){
    const heroTurn=turn%2===0, m=ACT_MULT[act];
    if(heroTurn){ let d=hAtk*formH*m*(0.55+R()*0.9); const c=R()<hero.crit; if(c){d*=1.8;crits++;} foe.hp-=d; beats.push(['h',+d.toFixed(1),c]);
      if(comp&&comp.hp>0&&R()<0.5){ const cd=comp.atk*m*(0.85+R()*0.3); foe.hp-=cd; beats.push(['c',+cd.toFixed(1)]); } }
    else { if(misses>0){misses--;beats.push(['miss']);continue;}
      let d=foe.atk*formF*m*(0.55+R()*0.9); const c=R()<foe.crit; if(c){d*=1.8;crits++;}
      if(comp&&comp.hp>0&&R()<0.2){ comp.hp-=d; beats.push(['ch',+d.toFixed(1)]); if(comp.hp<=0) beats.push(['cdie']); }
      else { hero.hp-=d; beats.push(['v',+d.toFixed(1),c]); }
      if(comp&&comp.save&&hero.hp>0&&hero.hp/hero.maxHp<0.22){ comp.save=false; hero.hp+=hero.maxHp*0.15; beats.push(['save']); } }
    const hp=hero.hp/hero.maxHp, vp=foe.hp/foe.maxHp; minH=Math.min(minH,hp);
    const l=hp-vp>0.08?1:vp-hp>0.08?-1:0; if(l&&lead&&l!==lead)swings++; if(l)lead=l;
  }
  const hp=Math.max(0,hero.hp/hero.maxHp), vp=Math.max(0,foe.hp/foe.maxHp);
  const win = kind==='boss' ? (foe.hp<=0 || (hero.hp>0 && hp>vp)) : foe.hp<=0;
  const res = win?'win':(kind!=='boss'&&hp>0.35?'draw':'lose');
  hero.hp=Math.max(kind==='boss'?0:1,hero.hp);
  return {kind,foe:foe.name,win,res,heroMax:hero.maxHp,foeMax:foe.maxHp,heroStart:+heroStart.toFixed(3),foeStart:+foeStart.toFixed(3),heroLeft:+hp.toFixed(2),foeLeft:+vp.toFixed(2),turns:beats.length,crits,swings,close:minH<0.25&&win,compDied:beats.some(b=>b[0]==='cdie'),beats};
}
module.exports={encounter,makeHero,HEROES,FOES,MINIONS};
