const {run}=require('./core.js');const {synopsis}=require('./synopsis.js');
const H={knight:{force:1.3,group:1.2,sacrifice:1.1,cunning:0.8},shepherd:{group:1.3,talk:1.2,force:1.1},archer:{cunning:1.4,solo:1.2,force:0.9}};
const out=['# Новый движок: 12 синопсисов Фэнтези (злодей Морвен)\n','Стиль пока один, ровный. Перенос голоса по навыку Стиль — следующим шагом.\n'];
let i=0;for(const fmt of ['story','novella','novel'])for(const sk of [3,6,9])for(const hero of (fmt==='novella'?['knight','archer']:['shepherd'])){i++;
 const r=run({villain:'wizard',hero,heroW:H[hero],villW:{cunning:1.4,talk:1.1},ph:2,pv:2,seed:500+i*37,format:fmt,skill:{plot:sk,cre:sk,chars:sk}});
 const F={story:'Рассказ',novella:'Повесть',novel:'Роман'}[fmt];
 out.push(`## ${i}. ${F}, навык ${sk}: «${require('./fantasy-cast.json').D[r.desire].name}» · ${r.end} · тактов ${r.log.slice(-1)[0].t} · связность ${(r.density*100|0)}%\n\n`+synopsis(r)+'\n');}
require('fs').writeFileSync('sinopsisy-v0.md',out.join('\n'));console.log(out.join('\n'));
