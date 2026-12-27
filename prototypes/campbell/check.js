/* Проверки и воспроизводимый отчёт без браузера. node check.js проверяет
 * записи и готовые файлы, --write обновляет только книги и таблицы.
 * Зёрна последовательные. Для изоляции одного навыка оставляем четыре
 * остальных, героя и ответы неизменными. Никаких зависимостей из npm. */
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const p=require('./src/fantasy/prose'),E=require('./src/core'),B=require('./src/book');
const all=n=>Object.fromEntries(Object.keys(p.skills).map(k=>[k,n]));
const eligible=n=>Object.keys(p.heroes).filter(x=>p.heroes[x].unlock<=n);
const get=(r,action)=>r.log.filter(x=>x.action===action);
const count=(map,k)=>map[k]=(map[k]||0)+1;
const top=(map,n)=>Object.entries(map).sort((a,b)=>b[1]-a[1]).slice(0,n).map(([k,v])=>k+' ('+v+')').join(', ');
const pct=(x,n)=>(100*x/n).toFixed(1)+'%';
const samples=1000;
const coverage={};
assert.deepEqual([Object.keys(p.heroes).length,...p.foes.map(a=>a.length),Object.keys(p.bosses).length,
 Object.keys(p.friends).length,Object.keys(p.gear).length,p.events.length],[4,6,6,4,4,6,15,12]);
for(const k in p.results)assert.ok(new Set(p.lines[k]).size>=6);
assert.throws(()=>E.run(p,{seed:1,hero:'lord',skills:all(1)}));
// Отдельно от конструктора проверяем, откуда разрешено получить каждую
// роль фразы. Проза не должна подменять исход, спутника, цель или находку.
const kinds={challenge:'choose',encounter:'enter',opening:'strike',goal:'start',boss:'start',lead:'start',road:'choose',join:'join',pass:'pass',
  result:'end',brief:'end',wound:'hurt',ache:'effect',save:'help',help:'help',lost:'lost',
  use:'use',deal:'deal',return:'return',find:'find',event:'event',rest:'rest',shortcut:'effect',finish:'finish'};
function verify(r,v){
  const {log,route}=r, first=log[0], hero=p.heroes[first.actor], last=log.at(-1);
  assert.ok(!r.pending&&route.length>=8&&route.length<=10&&route.at(-1)==='boss');
  assert.equal(last.action,'finish');
  assert.equal(last.won,last.hp>0);
  assert.equal(r.won,last.won);
  assert.ok(!r.won||v.battles.at(-1).enemy===hero.boss);
  assert.ok(last.node===route.length||last.hp===0);
  assert.ok([2,3].includes(get(r,'choose').length));
  const party=new Set(), introduced=new Set(), variants=new Set();
  let item=null, found=null, wound=null;
  for(const [i,e] of log.entries()){
    assert.equal(e.id,i+1);
    assert.ok(i===0?e.cause===null:e.cause>0&&e.cause<e.id);
    assert.ok(e.hp>=0&&e.hp<=hero.hp&&e.enemyHp>=0&&e.tick<=20);
    const cause=log[e.cause-1];
    if(e.action==='join'){assert.equal(cause.value,0);party.add(e.actor)}
    if(e.action==='help'){
      assert.ok(party.has(e.actor)&&e.actor===cause.actor&&cause.action==='join');
      if(e.special==='save')assert.equal(log[i-1].hp,0);
    }
    if(e.action==='return')assert.ok(cause.action==='deal'&&cause.ok&&cause.target===e.actor&&cause.node<e.node);
    if(e.action==='find')item=e.tool;
    if(e.action==='use'||e.action==='lost'){
      assert.ok(item&&e.tool===item);
      if(e.action==='lost')item=null;
      else assert.equal(cause.action,'find');
    }
    if(e.action==='hurt')wound=e.id;
    if(e.type==='ache')assert.ok(e.cause===wound&&cause.node<e.node);
    if(e.action==='strike'){
      const prev=log[i-1];
      assert.equal(e.after,(e.target===first.actor?prev.hp:prev.enemyHp)-e.damage);
    }
  }
  for(const b of v.battles){
    count(coverage,b.result);
    const rows=log.filter(x=>x.node===b.start.node);
    assert.equal(b.min,Math.min(...rows.map(e=>e.hp)));
    const end=b.end;
    if(b.result==='peace')assert.ok(rows.some(e=>e.action==='deal'&&e.ok)&&!rows.some(e=>e.action==='strike'));
    else if(b.result==='fled')assert.ok(end.hp&&end.enemyHp&&!b.boss);
    else{
      assert.equal(b.finisher.after,0);
      assert.equal(b.finisher.target,b.result==='dead'?first.actor:b.enemy);
      assert.equal(b.result==='dead',!end.hp);
      if(b.result==='saved')assert.ok(rows.some(e=>e.special==='save'));
      if(b.result==='close')assert.ok(b.min<=hero.hp*.22);
    }
  }
  const chapters=v.chapters;
  assert.ok(chapters.length>=6&&chapters.length<=10);
  assert.ok(v.score>=1&&v.score<=100&&[2,3].includes(v.reasons.length));
  assert.ok(chapters[0].lines.some(l=>l.text.includes(hero.goal)));
  assert.ok(chapters[0].lines.some(l=>l.text.includes(p.bosses[hero.boss][0])));
  assert.equal(chapters.at(-1).lines.at(-1).text,r.won?hero.win:hero.fail);
  const mentions=new Set();
  for(const c of chapters){
    assert.ok(log[c.source-1]&&c.lines.length>=1&&c.lines.length<=3);
    assert.doesNotMatch(c.title,/undefined|\d|[{}]/);
    for(const l of c.lines){
      const [e,prev]=l.refs.map(ref=>log[ref-1]);
      assert.ok(l.refs.length&&l.refs.every(id=>log[id-1]));
      assert.equal(e.action,kinds[l.kind]);
      assert.doesNotMatch(l.text,/\d|undefined|NaN|[{}]|\bHP\b/);
      assert.ok(!mentions.has(l.text),l.text);mentions.add(l.text);
      if(l.kind==='challenge')assert.ok(e.value===1&&prev.actor===first.actor&&prev.action==='strike');
      if(l.kind==='join'||l.kind==='pass')assert.ok(l.text.includes(p.friends[e.actor][0]));
      if(l.kind==='join')introduced.add(e.actor);
      if(l.kind==='help'&&l.text.includes('«'))assert.ok(e.quote&&l.text.includes(p.friends[e.actor][4].replace(/\.$/,'')));
      if(l.kind==='deal'&&l.text.includes('«'))assert.ok(e.quote&&l.text.includes(hero.quote.replace(/\.$/,'')));
      if(l.kind==='find'){found=e.tool;assert.equal(l.text,p.finds[e.tool])}
      if(l.kind==='use'||l.kind==='lost')assert.ok(e.tool===found&&l.text.includes(p.gear[found][0]));
      if(l.kind==='help'||l.kind==='save'){
        assert.ok(introduced.has(e.actor)&&l.text.includes(p.friends[e.actor][0]));
        assert.equal(prev.id,e.cause);
      }
      if(l.kind==='return')assert.ok(prev.id===e.cause&&prev.ok&&l.text.toLowerCase().includes(p.enemies[e.actor][0]));
      if(l.kind==='ache')assert.ok(e.type==='ache'&&prev.action==='hurt'&&prev.id===e.cause);
      if(l.kind==='shortcut')assert.ok(prev.type==='fork'&&prev.value===0);
      if(l.kind==='event')assert.equal(l.text,p.events[e.index][2].replaceAll('{h}',hero.name));
      if(l.kind==='brief')assert.equal(e.result,'easy');
      if(l.kind==='result'){
        assert.equal(p.results[e.result],c.topic);
        const k=e.result+l.variant;
        assert.ok(!variants.has(k));variants.add(k);
        const b=v.battles.find(x=>x.end.id===e.id);
        if(b.finisher)assert.equal(prev.id,b.finisher.id);
        // Любой названный приём обязан быть добивающим, враг в заголовке
        // и строке — участником именно этой встречи. Отдельно ловим вставку
        // постороннего говорящего или подмену реплики.
        const visible=(c.title+' '+l.text).toLowerCase();
        for(const [id,forms] of Object.entries(p.enemies)){
          if(forms.slice(0,3).some(form=>visible.includes(form.toLowerCase())))assert.equal(id,b.enemy);
        }
        for(const [i,move] of hero.moves.entries()){
          if(l.text.includes(move[1])&&!hero.moves.some(m=>m[1].length>move[1].length&&m[1].includes(move[1])&&l.text.includes(m[1]))){
            assert.ok(b.finisher?.actor===first.actor&&b.finisher.tool===i);
          }
        }
        if(e.result==='saved')assert.ok(l.refs.some(id=>log[id-1].special==='save'));
        if(e.result==='dead')assert.equal(e.hp,0);
      }
    }
  }
}
// Прогон ровно 1000 паспортов на строку. Полный повтор + последовательные
// ответы как в ui.simulate. Каждое решение определяется отдельным битом.
function batch(n){
  const roster=eligible(n), enemies={},topics={},titles={};
  let win=0,sum=0,close=0,near=0,physical=0,ticks=0,regular=0,early=0;
  for(let seed=1;seed<=samples;seed++){
    const i=seed-1,hero=roster[i%roster.length], answers=[(i>>2)&1,(i>>3)&1,(i>>4)&1];
    const input={seed,hero,skills:all(n)},r=E.run(p,input,answers),v=B.make(p,r.log);
    try{
      verify(r,v);
      const repeat=E.run(p,input,answers);
      assert.deepEqual(repeat,r);
      assert.deepEqual(B.make(p,repeat.log),v);
      for(let j=0;j<get(r,'choose').length;j++){
        const prefix=E.run(p,input,answers.slice(0,j));
        assert.ok(prefix.pending);
        assert.deepEqual(prefix.log,r.log.slice(0,prefix.log.length));
      }
    }catch(err){console.error({seed,hero,n,answers});throw err}
    sum+=v.score;win+=Number(r.won);
    if(!v.battles.at(-1).boss)early++;
    if(v.battles.some(b=>b.result==='close'))near++;
    for(const b of v.battles){
      if(!b.boss)count(enemies,p.enemies[b.enemy][0]);
      if(b.result==='peace')continue;
      physical++;ticks+=b.end.tick;
      if(b.end.tick>=10&&b.end.tick<=20)regular++;
      if(b.result==='close')close++;
    }
    for(const c of v.chapters){
      count(topics,c.topic);count(titles,c.title.split('в которой ')[1]);
    }
  }
  return '| '+[n,pct(win,samples),(sum/samples).toFixed(2),pct(near,samples),pct(close,physical),
    (ticks/physical).toFixed(1),pct(regular,physical),early].join(' | ')+' |\n'+
    '\n**Навыки '+n+'**\n\n- Враги — '+top(enemies,5)+'.\n- Типы глав — '+top(topics,7)+'.\n- Заголовки без номера — '+top(titles,5)+'.\n';
}
// Контрпример для валидатора. Посторонняя вещь, спутник до знакомства
// и подмена финала должны быть отвергнуты, даже если запись существует.
{
  const input={seed:1,hero:'knight',skills:all(50)},r=E.run(p,input,[0,0,0]);
  const v=B.make(p,r.log);
  const bad=(edit)=>{
    const copy=structuredClone(v);
    edit(copy.chapters.flatMap(c=>c.lines));
    assert.throws(()=>verify(r,copy),assert.AssertionError);
  };
  bad(lines=>lines.find(l=>l.kind==='find').text='Нашёлся чужой меч.');
  bad(lines=>lines.find(l=>l.kind==='join').refs=[1]);
  bad(lines=>lines.at(-1).text=p.heroes.knight.fail);
  bad(lines=>lines.find(l=>l.kind==='result').text='Герой ударил забытого Звонаря.');
  const other=E.run(p,{...input,skills:{...input.skills,style:1}},[0,0,0]);
  assert.deepEqual(other.log.slice(1),r.log.slice(1));
  assert.notDeepEqual(B.make(p,other.log).chapters,v.chapters);
}
// Дополнительная нагрузка на короткие книги. Сильный отряд, противники
// с подкреплением, почти бесполезные переговоры. Статистику не смешиваем.
if(process.argv.includes('--stress')){
  let early=0;
  for(let seed=1;seed<=50000;seed++){
    const hero=['knight','lord','mage','wyrm'][seed%4];
    const r=E.run(p,{seed,hero,skills:{creative:100,cast:100,talk:1,style:1,plot:50}},[0,0,0]);
    assert.equal(r.log.at(-1).action,'finish');
    if(r.log.at(-1).node<7){verify(r,B.make(p,r.log));early++}
  }
  console.log('Проверены ранние финалы',early);
}
for(const k in coverage)delete coverage[k];
const batches=[10,50,90].map(batch);
for(const k in p.results)assert.ok(coverage[k]>0,k);
// Фиксированный рыцарь, башня, согласие и попытка переговоров. Измеряем
// частоту видимых последствий, а не наличие настройки в интерфейсе.
function probe(key,n){
  let rare=0,items=0,length=0,echo=0,friends=0,deep=0,peace=0,quotes=0,rough=0,vivid=0;
  for(let seed=1;seed<=samples;seed++){
    const r=E.run(p,{seed,hero:'knight',skills:{...all(50),[key]:n}},[0,0,0]);
    const v=B.make(p,r.log),lines=v.chapters.flatMap(c=>c.lines);
    rare+=v.battles.filter(b=>!b.boss&&!b.enemy.startsWith('f0')).length;
    items+=get(r,'find').filter(e=>!e.tool.startsWith('i0')).length;
    length+=r.route.length;echo+=get(r,'return').length;
    friends+=get(r,'join').length;deep+=get(r,'join').filter(e=>e.deep).length;
    peace+=v.battles.filter(b=>b.result==='peace').length;
    quotes+=lines.filter(l=>['deal','help'].includes(l.kind)&&l.text.includes('«')).length;
    rough+=Number(lines[0].text.includes('НУ КАРОЧ'));vivid+=Number(lines.some(l=>l.kind==='lead'));
  }
  return {creative:[eligible(n).length,rare,items],plot:[length/samples,echo],cast:[friends,deep],talk:[peace,quotes],style:[rough,vivid]}[key];
}
const units=['открыто героев / необычных и странных врагов / таких же вещей','точек / возвращений после мира',
  'спутников / с личной целью','мирных исходов / реплик в книге','начал «НУ КАРОЧ» / авторских вступлений'];
const probes=Object.keys(p.skills).map((k,i)=>{
  const a=probe(k,10),b=probe(k,90);
  assert.notDeepEqual(a,b);
  return '| '+[p.skills[k],units[i],a.join(' / '),b.join(' / ')].join(' | ')+' |';
});
const report=['# Проверка «Кэмпбелла» 0.1','',
 'По 1000 забегов на уровень, зёрна 1–1000. Все пять навыков равны числу в первой колонке. Герои по очереди из доступных, выбор дороги, спутника и переговоров меняется каждые 4, 8 и 16 забегов. Это смесь героев и решений, для сравнения отдельных навыков см. ниже.','',
 '| Навыки | Победы | Оценка | «Еле выжил» в книге | «Еле выжил» в боях | Тактов | Бои 10–20 тактов | Смертей до босса |',
 '|---|---|---|---|---|---|---|---|',...batches.map(x=>x.split('\n')[0]),'',
 '«Еле выжил» в книге означает хотя бы одну такую победу, в боях — долю среди всех физических схваток. Спасение спутником считается отдельно. Мирные встречи входят в частоту врагов, боссы исключены. В скобках число появлений.',
 ...batches.map(x=>x.slice(x.indexOf('\n'))),'## Меняем один навык','',
 'Для каждой ячейки те же 1000 зёрен. Остальные навыки по 50. Эдвин идёт через башню, берёт спутника и предлагает мир. В ячейках указаны суммы, кроме числа доступных героев и длины маршрута.','',
 '| Навык | Что считали | 10 | 90 |','|---|---|---|---|',...probes,''].join('\n');
function samplesText(){
  const rows=['# Три книги подряд','','Все навыки по 50. Эдвин выбирает башню, берёт спутника и пробует договориться. Текст из book.make без редактирования.',''];
  for(const seed of [1,2,3]){
    const r=E.run(p,{seed,hero:'knight',skills:all(50)},[0,0,0]),v=B.make(p,r.log);
    verify(r,v);
    rows.push('## Зерно '+seed+' · «'+v.title+'»','',v.score+' / 100. '+v.reasons.join(' '),'');
    for(const c of v.chapters)rows.push('### '+c.title,'',c.lines.map(l=>l.text).join(' '),'');
  }
  return rows.join('\n');
}
for(const [file,text] of [['stats.md',report],['books.md',samplesText()]]){
  const target=path.join(__dirname,file);
  if(process.argv.includes('--write'))fs.writeFileSync(target,text);
  else assert.equal(fs.readFileSync(target,'utf8').replaceAll('\r\n','\n'),text);
}
console.log('Проверено 3000 забегов с повтором и 10 000 прогонов по навыкам.',coverage);
