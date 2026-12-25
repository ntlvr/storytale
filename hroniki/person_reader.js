const volume=()=>library.find(x=>x.stage==stage.value && x.seed==seed.value);
let mode='bio',world=null,person=null,requestNo=0;
const stamp=d=>'Год '+(1+Math.floor(d/360))+' · месяц '+(1+Math.floor(d%360/30))+' · день '+(1+d%30);
const trail=[];
function rememberPerson(){
 if(person)trail.push([person.id,mode,window.scrollY,el('lookup').value,el('focusEvent').value]);
}
function personButton(id,label,inline=false){
 const b=make('button',label);
 if(inline)b.className='personLink';
 b.title='Открыть биографию · ID '+id;
 b.dataset.id=id;
 b.onclick=()=>{
   if(!el('lives').hidden)rememberPerson();
   openLife(+id,'bio');
 };
 return b;
}
function linkNames(host,s,r){
 const names=new Map(),forms=volume().forms;
 for(const id of r.cast)for(const word of forms[id]){
   names.set(word,names.has(word)?null:id);
 }
 host.replaceChildren();
 for(const word of s.split(/([А-ЯЁа-яё]+)/)){
   if(word)host.append(names.get(word)?personButton(names.get(word),word,true):word);
 }
}
function showCast(r){
 const host=el('cast');host.replaceChildren();
 for(const id of r.cast){
   host.append(personButton(id,volume().forms[id][0]+' · '+id));
 }
}
function readVolume(v){
 return new Promise((resolve,reject)=>{
   const script=document.createElement('script');
   script.src='round-'+v.stage+'/'+v.seed+'-life.js';
   script.onerror=()=>{script.remove();reject(Error('Рядом со страницей нужен файл '+script.src))};
   script.onload=async()=>{
     try{
       const encoded=window.lifeVolume;
       delete window.lifeVolume;
       const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));
       const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
       const data=await new Response(stream).json();
       if(data.sha256!==v.sha256||data.stage!==v.stage||data.seed!==v.seed)
         throw Error('Архив и хроники из разных миров. Пересоберите читалку.');
       resolve(data);
     }catch(err){reject(err)}finally{script.remove()}
   };
   document.head.append(script);
 });
}
async function openLife(id,kind='bio'){
 const serial=++requestNo,v=volume();
 if(el('lives').hidden||world?.stage!==v.stage||world?.seed!==v.seed)trail.length=0;
 el('shelf').hidden=true;el('lives').hidden=false;
 el('lifeBody').hidden=true;el('lookup').value='';el('lookup').disabled=true;
 el('people').replaceChildren();text('matches','');
 text('loading','Открываем летопись мира…');
 try{
   if(!world||world.stage!==v.stage||world.seed!==v.seed){
     const next=await readVolume(v);
     if(serial!==requestNo)return;
     world=next;
   }
   text('loading','');
   el('lookup').disabled=false;
   const selector=el('focusEvent');
   selector.replaceChildren(new Option('Все события в жизни',''));
   for(const [code,label] of Object.entries(world.focus||{}))selector.add(new Option(label,code));
   selector.hidden=selector.options.length===1;
   person=world.people[id]||world.people[v.stories[0].hero];
   mode=kind;
   listPeople();drawPerson();
   if(!id)el('lookup').focus();
 }catch(err){if(serial===requestNo)text('loading','Не удалось открыть архив. '+err.message)}
}
function listPeople(){
 const find=fold(el('lookup').value.trim()).replace(/^#|^id\s*/,'');
 const host=el('people');host.replaceChildren();
 const code=el('focusEvent').value;
 const matches=Object.values(world.people).filter(p=>(!find||String(p.id)===find||
      fold([p.name,p.role,p.folk,...(p.traits||[])].join(' ')).includes(find))&&
      (!code||p.all.some(n=>world.log[n][1].kind===code)));
 text('matches','Найдено '+matches.length+' из '+Object.keys(world.people).length);
 for(const p of matches){
   const b=make('button',p.name+' · '+p.role);
   b.dataset.id=p.id;
   b.append(make('small','ID '+p.id+' · '+p.folk+' · записей '+p.all.length));
   b.onclick=()=>{if(person!==p)rememberPerson();person=p;drawPerson()};
   host.append(b);
 }
 host.scrollTop=0;
 markPerson();
}
function markPerson(){
 const host=el('people');
 host.querySelector('.selected')?.classList.remove('selected');
 const b=host.querySelector('[data-id="'+person.id+'"]');
 if(!b)return;
 b.classList.add('selected');
 const y=b.getBoundingClientRect().top-host.getBoundingClientRect().top;
 if(y<0||y+b.offsetHeight>host.clientHeight)host.scrollTop+=y;
}
function drawPerson(){
 const p=person;
 el('backPerson').hidden=!trail.length;
 el('rawData').hidden=mode!=='all';
 el('lifeBody').hidden=false;
 text('lifeMeta','Круг '+world.stage+' · зерно '+world.seed+' · ID '+p.id);
 text('person',p.name+' · '+p.role);
 text('traits',(p.traits||[]).join(' · '));
 const born=p.born<0?'К началу летописи полных лет — '+Math.floor(-p.born/4):
           'В мире с '+(1+Math.floor(p.born/4))+'-го года';
 text('lifeInfo',p.folk+' · '+born+' · '+(p.death?'Смерть · '+stamp(world.log[p.death][1].day):'Доживает до конца летописи'));
 for(const k of ['bio','all']){
   text(k,(k==='bio'?'Биография':'Летопись')+' · '+p[k].length);
   el(k).setAttribute('aria-pressed',String(mode===k));
 }
 text('lifeHint',mode==='all'?'Все упоминания по ID, включая массовые события и записи после смерти. Откройте запись для подробностей.':
      'Важные события в порядке времени, включая участие в чужих историях.');
 const links=el('stories');links.replaceChildren();
 for(const row of volume().stories.filter(r=>r.hero===p.id)){
    const b=make('button','Цель · хроника № '+row.number);
    b.title=row.cards[0][1];
    b.onclick=()=>{returnToShelf();el('reset').click();i=row.number-1;show()};
    links.append(b);
 }
 const host=el('lifeCards');host.replaceChildren();
 for(const n of p[mode]){
   const [line,e]=world.log[n],li=make('li',''),box=make('div',line);
   if(e.kind===el('focusEvent').value)li.classList.add('hit');
   box.append(make('small',stamp(e.day)+' · '+world.places[e.loc]+' · № '+n+
       (p.death&&n>p.death?' · после смерти':'')));
   const actors=[...new Set([e.a,e.b,e.c,...e.affected])].filter(id=>id&&id!==p.id);
   const members=make('div','');members.className='members';
   for(const id of actors.slice(0,3)){
      const who=world.people[id];
      members.append(personButton(id,who.name+' · '+id));
   }
   if(actors.length)box.append(members);
   if(mode==='all'){
      const details=make('details','');
      details.append(make('summary','Запись журнала · '+e.kind));
      details.ontoggle=()=>{
         if(details.open&&!details.querySelector('pre')){
            for(const id of actors.slice(3))details.append(personButton(id,world.people[id].name+' · '+id));
            details.append(make('pre',JSON.stringify(e,null,2)));
         }
      };
      box.append(details);
   }
   li.append(box);host.append(li);
 }
 if(!p[mode].length)text('lifeHint','Для этого персонажа в журнале нет записей.');
 el('jump').hidden=!host.querySelector('.hit');
 markPerson();window.scrollTo(0,0);
 history.replaceState(null,'',location.href.split('#')[0]+'#'+[world.stage,world.seed,p.id,mode].join('/'));
}
function returnToShelf(){
 ++requestNo;el('lives').hidden=true;el('shelf').hidden=false;
 history.replaceState(null,'',location.href.split('#')[0]);show();window.scrollTo(0,0);
}
function readHash(){
 const [s,t,id,m]=location.hash.slice(1).split('/');
 if(!library.some(v=>v.stage==s&&v.seed==t))return;
 stage.value=s;seed.value=t;setup();openLife(+id,m==='all'?'all':'bio');
}
el('return').onclick=returnToShelf;
el('backPerson').onclick=()=>{
 if(!trail.length)return;
 const [id,kind,y,find,focus]=trail.pop();
 el('focusEvent').value=focus;
 person=world.people[id];mode=kind;el('lookup').value=find;listPeople();drawPerson();window.scrollTo(0,y);
};
el('directory').onclick=()=>openLife(0);
el('focusEvent').onchange=()=>{
 listPeople();
 const first=el('people').firstChild;
 if(first)person=world.people[first.dataset.id];
 drawPerson();
};
el('jump').onclick=()=>el('lifeCards').querySelector('.hit')?.scrollIntoView({block:'center'});
el('lookup').oninput=listPeople;
el('lookup').onkeydown=e=>{if(e.key==='Enter')el('people').firstChild?.click()};
for(const k of ['bio','all'])el(k).onclick=()=>{mode=k;drawPerson()};
function download(blob,ext){
 const url=URL.createObjectURL(blob);
 const a=make('a','');a.href=url;
 a.download=[person.name,person.id,world.stage,world.seed,mode].join('-')+'.'+ext;a.click();
 setTimeout(()=>URL.revokeObjectURL(url),1500);
}
el('rawData').onclick=()=>{
 const data={stage:world.stage,seed:world.seed,sha256:world.sha256,person,
   events:person.all.map(n=>world.log[n][1])};
 download(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),'json');
};
el('export').onclick=()=>{
 const p=person;
 const lines=['Круг '+world.stage+' · зерно '+world.seed+' · '+el('person').textContent+' · ID '+p.id,
     el('lifeInfo').textContent,el(mode).textContent,''];
 for(const n of p[mode]){
    const [line,e]=world.log[n];
    lines.push(stamp(e.day)+' · '+world.places[e.loc]+' · № '+n+'   '+line);
 }
 download(new Blob(['\uFEFF'+lines.join('\r\n')],{type:'text/plain;charset=utf-8'}),'txt');
};
