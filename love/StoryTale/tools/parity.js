// Deterministic input fixtures. Source functions come directly from the local snapshot.
const fs=require('fs')
const src=fs.readFileSync('reference/economy.html','utf8')
const line=name=>src.split(/\r?\n/).find(s=>s.startsWith(name))
const evaluate=new Function('B','params','weights',[
'const [pure,dirty,drafts,lit,read,mul,a,b,d,fan,ad,fame,y]=params',
'const SK=["cre","plot","char","dia","sty"], GEN={sample:{w:weights}}, TN={pure,dirty}, tOn=x=>x, cl=(x,a,b)=>Math.min(b,Math.max(a,x)), perkOn=()=>drafts, bkOn=()=>false, runHook=()=>({lit,read,mul}), bookCombos=()=>[], rarIdx=()=>0, rnd=()=>noise.shift(), noise=[a,b], demand=()=>d, fameSales=()=>fame, year=()=>y, S={fan}',
line('const litClamp='),line('const readClamp='),line('const READ0='),
src.match(/function evalBook\(B,raw\)\{[\s\S]*?acRead:Math.round\(hx.read\)\}\}/)[0],
line('function projCopies('),
'const m=evalBook(B,false), p=projCopies(m,ad);return [m.lit,m.read,m.match,m.seam,p.start,p.dec,p.total]'
].join(';\n'))
let seed=618
const rand=n=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)%n)
const keys=['cre','plot','char','dia','sty']
const named=a=>Object.fromEntries(keys.map((k,i)=>[k,a[i]]))
const rows=[]
for(let i=0;i<256;i++){
 const p=[+(i%4===1),+(i%4===2),+(i%7===0),rand(15)-7,rand(13)-6,[.85,1,1.15][i%3],rand(7)-3,rand(7)-3,[0,29,30,50,69,70,100][i%7],i%5?rand(2000000):0,i%5?rand(500000):0,1+rand(20)/10,1930+rand(61)]
 const w=[.1,.15,.2,.25,.3];w.push(...w.splice(0,i%5))
 const cards=Array.from({length:3},()=>({tier:rand(6),dil:rand(101),done:true,pts:named(keys.map(()=>i?rand(6+i%40):0))}))
 const expected=evaluate({g:'sample',cards},p,named(w))
 rows.push([...p,...w,...cards.flatMap(c=>[c.tier,c.dil,...Object.values(c.pts)]),...expected].join(' '))
}
fs.mkdirSync('checks/v06',{recursive:true})
fs.writeFileSync('checks/v06/parity.txt',rows.join('\n'))
