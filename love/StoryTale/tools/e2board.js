// Record evidence from the finished run only. Never draw a chronological edge.
function evidence(r,book,items,line,clean,sentence,summary,available){
 const L=r.log, chain=new Set(r.chain), ids=new Map(), used=new Set()
 const labels={PHYS:'физическая улика',OBJ:'предмет',WIT:'показания',DOC:'документ',TIME:'время',MOT:'мотив'}
 const fact=f=>labels[f.split(':')[1]]||f.replace(/_/g,' ').replace(/:/g,' · ')
 const card=e=>book.cards.findIndex(c=>c.event===e.i)+1
 function node(id,parents,route,status,k,title,body){
  if(k){used.add(k);ids.set(k,id)}
  line('N',id,parents.join(','),route?1:0,status,k,clean(title),clean(body))
 }
 const plain=s=>clean(s).replace(/\{[^}]*\}/g,'…')
 for(const e of L){
  const final=!r.partial&&e.i===L.length-1
  let k=card(e)
  if(!k&&e.id==='hook')k=book.cards.findIndex(c=>c.txt===items.find(i=>i.kind==='hook')?.text)+1
  const c=book.cards[k-1],parents=new Set((e.src||[]).filter(i=>i<e.i))
  if(e.who==='бой'||e.id==='vwin')for(const p of L)if(p.i<e.i&&p.give?.some(g=>r.goalFacts.includes(g)))parents.add(p.i)
  const status=final?'end':e.drop?.length?'lost':e.ok===false?'fail':c?.choice?'pick':'event'
  const title=final?r.end:c?.name||({suspects:'Подозреваемые',comp:'Спутник',click:'Разгадка',counter:'Ответный ход',notice:'След'})[e.id]||e.who
  let body=c?.txt||plain(sentence(e))||plain(e.text)||title
  const missed=e.drop?.length?e.drop:e.ok===false?(e.expected||[]).filter(f=>!L.slice(0,e.i).some(p=>p.give?.includes(f))):[]
  for(const f of missed){
   const later=L.find(p=>p.i>e.i&&p.give?.includes(f))
   body+=' '+(e.drop?.length?'Потеряно':'Не получено')+' — '+fact(f)+(later?' (получено позже, № '+(later.i+1)+').':'.')
  }
  node(e.i,[...parents],chain.has(e.i),status,k,title,body)
 }
 let id=L.length
 for(const f of r.forks){
  const e=L.find(x=>x.t===f.t&&x.who==='герой'&&x.id===f.opts[f.chosen].id)
  for(const i of available(f.act)){
   if(i===f.chosen)continue
   const o=f.opts[i],later=L.find(p=>p.i>e.i&&p.id===o.id&&p.who==='герой')
   node(id++,[e.i],false,'alt',0,'Другой ход',summary(o,f)+(later?' · попытка позже, № '+(later.i+1):''))
  }
 }
 for(const z of r.locks){
  const later=L.find(p=>p.t>=z.t&&p.give?.includes(z.fact))
  node(id++,[z.cause],false,later?'reopen':'lock',0,later?'Преграда снята':'Недоступно',plain(z.text)+' · не хватало факта «'+fact(z.fact)+'»'+(later?' до № '+(later.i+1):''))
 }
 book.cards.forEach((c,i)=>{if(!used.has(i+1))node(id++,[],false,'extra',i+1,c.name,c.txt||c.name)})
 for(let a=0;a<3;a++)for(const v of items.filter(x=>x.act===a)){
  const k=book.cards.findIndex(c=>v.e?c.event===v.e.i:c.txt===v.text)+1
  line('T',a,ids.get(k)??v.e?.i??-1,clean(v.text))
 }
}
