const {story}=require('./e2build'), assert=require('assert')
const fs=require('fs')
const packaged=new Function(fs.readFileSync('room/e2.txt','utf8')+';return story')()
let recovered=0,locked=0,count=0, invalid=0, max=0
for(let g=1;g<=2;g++)for(let seed=1;seed<=50;seed++){
 let args=[g,seed*137,10,seed%2?10:20,seed%2?20:10,seed%100,99,10,20,0,0,0]
 let offers=[],previousCards=[],prev=[], start=''
 for(let a=0;a<=3;a++){
  const raw=story(...args)
  if(seed<=5)assert(raw===packaged(...args),'Transpiled engine drift')
  const lines=raw.split('\n').map(x=>x.split('\t'))
  const h=lines[0], path=lines.filter(x=>x[0]==='P'),opts=lines.filter(x=>x[0]==='O')
  const trace=JSON.parse(lines.find(x=>x[0]==='L')[1])
  for(const [,i,id,slot] of lines.filter(x=>x[0]==='J')){
   if(+slot>0)assert.strictEqual(offers[Math.floor((+i-1)/5)][+slot-1],id)
  }
  const alternatives=new Set()
  const revealed=lines.filter(x=>x[0]==='K')
  for(const [,key,action,skill] of lines.filter(x=>x[0]==='A')){
   const card=revealed[Number(key)-1]
   const event=trace.events[Number(card[7])]
   assert(event && event.id!==action)
   assert(!alternatives.has(key+'|'+action))
   alternatives.add(key+'|'+action)
   if(skill==='-')assert(event.otherMoves.some(o=>o.id===action))
   else assert(+card[6]>0 && offers[+card[6]-1].includes(action))
  }
  assert.deepStrictEqual(revealed.slice(0,previousCards.length),previousCards)
  assert(revealed.length>=a*5 && revealed.length<=(a===3?20:a*5))
  previousCards=revealed
  if(!a)assert.strictEqual(opts.length,3)
  if(!a){args[1]=Number(h[2]);start=h[9]}
  assert.strictEqual(start,h[9])
  assert.deepStrictEqual(path.slice(0,a-1),prev)
  prev=path
  for(let row of lines.slice(0,-1)){
   if (row.join('').includes('{') || row.join('').includes('undefined')){if(!invalid)console.log(row.join(' ').slice(0,180));invalid++}
   if(row[0]==='P')max=Math.max(max,row[6].length)
  }
  if(a===3){
   const cards=lines.filter(x=>x[0]==='K')
   const log=JSON.parse(lines.find(x=>x[0]==='L')[1])
   const nodes=lines.filter(x=>x[0]==='N')
   const fragments=lines.filter(x=>x[0]==='T')
   const events=log.events
   assert(nodes.length>=events.length)
   for(const e of events){
    const n=nodes[e.i]
    assert.strictEqual(+n[1],e.i)
    assert.strictEqual(n[3]==='1',log.chain.includes(e.i))
    const parents=n[2]?n[2].split(',').map(Number):[]
    for(const id of e.src||[])if(id<e.i)assert(parents.includes(id))
    assert(parents.every(id=>id<e.i))
   }
   for(const n of nodes){
    if(n[4]==='reopen'||n[4]==='lock'){
     const cause=events[+n[2]]
     assert(cause.drop?.length||cause.ok===false)
     if(n[4]==='reopen'){
      recovered++
      const later=events[Number(n[7].match(/до № (\d+)/)[1])-1]
      assert(later.i>cause.i&&later.give.some(g=>[...(cause.drop||[]),...(cause.expected||[])].includes(g)))
     }else locked++
    }
   }
   for(const x of lines.filter(x=>x[0]==='S'))assert.strictEqual(x[2],fragments.filter(y=>y[1]===x[1]).map(y=>y[3]).join(' '))
   for(let j=1;j<=cards.length;j++)assert.strictEqual(nodes.filter(n=>+n[5]===j).length,1)
   assert(cards.length>=14&&cards.length<=20)
   for(let i=1;i<=3;i++){
    const pick=cards.filter(x=>x[6]===String(i))
    assert(pick.length===1&&pick[0][7]===path[i-1][3])
   }
   assert.strictEqual(lines.filter(x=>x[0]==='S').length,3);count++;break}
  assert(opts.length>=2)
  offers.push(opts.map(o=>o[5]))
  args.push(+opts[(seed+a)%opts.length][1])
 }
}
assert.strictEqual(invalid,0)
assert(locked&&recovered)
console.log({locked,recovered})
console.log(count,'E2 stories OK, longest scene',max)