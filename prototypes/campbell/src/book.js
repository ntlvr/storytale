/* Журнал → итоги → оценка и главы. Единственный вход помимо пакета —
 * законченный log из core.run. Нет доступа к живому герою и будущим броскам.
 * Номера всех источников оставляем у фраз, чтобы сверять книгу с журналом. */
const binding=(()=>{
  const E=typeof module==='undefined'?engine:require('./core');
  // Встреча ограничена парой enter/end. У мирной нет добивающего удара,
  // у бегства нет победителя. При воскрешении берём последний смертельный удар.
  function summarize(p,log){
    const battles=[];
    let start;
    for(const e of log){
      if(e.action==='enter')start=e;
      if(e.action!=='end')continue;
      const rows=log.slice(start.id-1,e.id);
      const all=a=>rows.filter(x=>x.action===a);
      const kill=all('strike').filter(x=>x.after===0).at(-1);
      const finisher=['peace','fled'].includes(e.result)?null:kill;
      const min=Math.min(...rows.map(x=>x.hp));
      battles.push({start,end:e,enemy:start.actor,boss:log[0].target===start.actor,
        result:e.result,min,finisher,helpers:rows.filter(x=>x.helper&&x!==e),
        wound:all('hurt')[0],loss:all('lost')[0],rows});
    }
    return battles;
  }
  // Напряжение сцены: максимум из близости к гибели и доли сил, отнятых
  // в текущей встрече. Одинаковые тяжёлые бои не дают премии за контраст.
  function rate(p,log,battles){
    const max=p.heroes[log[0].actor].hp;
    const curve=battles.map(b=>b.result==='peace'?0:
      Math.max(1-b.min/max,Math.min(1,1.25*(b.start.hp-b.min)/max)));
    const peak=Math.max(...curve);
    const swing=curve.slice(1).reduce((sum,v,i)=>sum+Math.abs(v-curve[i]),0)/Math.max(1,curve.length-1);
    const last=battles.at(-1);
    const final=last.boss?curve.at(-1):0;
    const repeated=battles.length-new Set(battles.map(x=>x.enemy)).size;
    const echo=log.some(e=>e.action==='return');
    const rescue=battles.some(b=>b.result==='saved');
    const pain=log.some(e=>e.type==='ache');
    const loss=battles.some(b=>b.loss&&log[b.loss.cause-1].action!=='use');
    // 32 за опасность, 20 за смену ритма, 26 за финал, до 17 за связи,
    // 5 за сам путь. Недописанный путь ограничивает максимум пропорционально
    // числу сцен. Победа сама по себе ничего не прибавляет.
    const links=Math.min(17,(echo?8:0)+(rescue?6:0)+(pain?4:0)+(loss?5:0)+
      (log.some(x=>x.type==='shortcut'||x.action==='rest'&&x.short)?3:0));
    const raw=5+32*peak+20*Math.min(1,swing*1.8)+26*final+links-7*repeated;
    const score=Math.round(E.clamp(raw,1,last.boss?100:Math.min(65,18*battles.length)));
    const facts={peak,swing,final,repeated,echo,rescue,pain,loss,links,boss:last.boss,win:log.at(-1).won};
    return {score,facts,reasons:p.review(facts)};
  }
  function make(p,log){
    if(log.at(-1).action!=='finish')throw Error('unfinished');
    const battles=summarize(p,log);
    const rng=E.random(log[0].seed,100);
    // У каждого итога свой мешок фраз без возврата. Максимум четыре встречи,
    // так что шести вариантов хватит даже при полностью одинаковом исходе.
    const bags={};
    const variant=outcome=>{
      const bag=bags[outcome]??=p.lines[outcome].map((_,i)=>i);
      return bag.splice(Math.floor(rng()*bag.length),1)[0];
    };
    const chapters=p.compose(log,battles,variant);
    return {title:p.heroes[log[0].actor].title,battles,chapters,...rate(p,log,battles)};
  }
  return {make,summarize,rate};
})();
if(typeof module!=='undefined') module.exports=binding;
