// Extract the E2 engine from the archived economy prototype.
const fs=require('fs'),src=fs.readFileSync('reference/economy3.html','utf8')
const block=(a,b)=>src.slice(src.indexOf(a),src.indexOf(b,src.indexOf(a)))
const raw=block('const E2=(function','const E2G=')+
 block('function e2wp(','const genIdeaOld=')
 .replace('e2Run(g){const gk=E2G[g],','e2Run(gk,R,choices,S){const ')
 .replace('const R=Math.random,pk','const pk')
 .replace("format:'novel'","format:'book'").replace('choices:[]','choices')
 .replace('e2Run(gk,R,choices,S)','e2Run(gk,R,choices,S,fast)')
 .replace('return {r,X,hero,vil','if(fast)return r;return {r,X,hero,vil')
 .replace('sk(k)*iq',"S[k]/10*iq")+
 '\nconst cl=(n,a,b)=>Math.max(a,Math.min(b,n));\n'+
 block('const GEN={','const GL=')+block('const RAR=[',';')+';\n'+
 block('const ROLE={1:', 'const PROF=')+block('const E2KIND=', 'function e2short')+
 block('function rarIdx(', 'const rtag=')+
 'function baseIdea(S, g, random){\n'+
 'const SK=["cre","plot","char","dia","sty"], sk=k=>S[k]/10,skI=k=>Math.floor(sk(k)),avgSk=()=>SK.reduce((a,k)=>a+sk(k),0)/5;\n'+
 'const pick=a=>a[Math.floor(random()*a.length)],rnd=(a,b)=>a+random()*(b-a),ri=(a,b)=>Math.floor(rnd(a,b+1)),noteBonus=()=>Math.min(8,S.note/8);\n'+
 block('function wpick(w)','function gauss()').replace(/Math.random/g,'random')+
 block('function gauss()', '\n').replace(/Math.random/g,'random')+
 block('function genIdea(g)', '// ===================== КНИГА В РАБОТЕ')
 .replace(/Math.random/g,'random').replace('G.beats.slice().sort(()=>random()-.5)','shuffle(G.beats,random)')+
 'const I=genIdea(g);return {I,finalizeIdea,gauss,wpick}}\n'
// Freeze word variants across choices: log length changes when the future changes.
const engine=raw
 .replace('const lost={};','const lost={}, locks=[];')
 .replace('if(!cand.length) return null;',`for(const a of heroActs){
   if(doneOk.has(a.id)||!a.give.some(g=>u.has(g)&&!has(g)))continue;
   const missing=a.need.filter(g=>!has(g));
   if(missing.length!==1)continue;
   const fact=missing[0], cause=Math.max(lost[fact]??-1,failedFor[fact]??-1);
   if(cause>=0&&!locks.some(z=>z.id===a.id&&z.cause===cause))locks.push({id:a.id,t,fact,cause,text:a.log||a.ok});
  }
  if(!cand.length) return null;`)
 .replace('return {genre:o.genre','return {locks,genre:o.genre')
 .replace('firstHero=false;',"e.otherMoves=cand.filter(function(z){return z.id!==a.id && wf(z)>0;}).slice(0,2).map(function(z){return {id:z.id,text:z.log||z.ok||''};}); firstHero=false;")
 .replace('ok,need:a.need,src:', 'ok,expected:a.give,need:a.need,src:')
 .replace('function synopsisItems(r){','function synopsisItems(r){_k=0;')
 .replace('(r.log.length||0)','(r.wordSeed||0)')
 .replace('if(fast)return r;', 'if(fast)return r;r.wordSeed=S.seed;')
const adapter=fs.readFileSync('tools/e2board.js','utf8')+'\n'+fs.readFileSync('tools/e2adapter.js','utf8')
if(require.main!==module){module.exports=new Function(engine+adapter+'\nreturn {e2Run,E2,story};')()}
else{
 let ts
 ts=require(process.env.TYPESCRIPT||'typescript')
 const code=engine
 .replace('s.split(/(?<=[.!?…])\\s+/)',"s.replace(/([.!?…])\\s+/g,'$1\\x01').split('\\x01')")+adapter
 const out=ts.transpileModule(code,{compilerOptions:{target:ts.ScriptTarget.ES5,downlevelIteration:true,removeComments:true}})
 fs.writeFileSync('room/e2.txt',fs.readFileSync('tools/e2poly.js','utf8')+out.outputText)
}