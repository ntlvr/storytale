// =====================================================================================
// СИМУЛЯТОР БАЛАНСА · run.js — пачка забегов по всем стилям, параллельно
// -------------------------------------------------------------------------------------
// node tools/sim/balance/run.js [dist/ekonomika.html] [забегов на стиль=30] [стили через запятую] [папка=dist/balance]
// Пишет <папка>/runs.jsonl — по строке JSON на забег (итог из sim.js). Дальше: report.js.
// Потоки: worker_threads по числу ядер; каждый поток берёт следующую пару (стиль, seed) из очереди.
// Seed = 1000×номер стиля + i — забеги воспроизводимы: тот же seed на той же сборке даёт тот же итог.
// =====================================================================================
const path=require('path'),fs=require('fs'),os=require('os');
const {Worker,isMainThread,parentPort,workerData}=require('worker_threads');
if(isMainThread){
 const file=path.resolve(process.argv[2]||'dist/ekonomika.html');const N=+(process.argv[3]||30);
 const STY=require('./styles.json');const styles=(process.argv[4]||Object.keys(STY).filter(k=>k!=='_').join(',')).split(',');
 const out=path.resolve(process.argv[5]||'dist/balance');fs.mkdirSync(out,{recursive:true});
 const q=[];styles.forEach((s,si)=>{for(let i=0;i<N;i++)q.push({style:s,seed:1000*(si+1)+i})});
 const total=q.length;const fd=fs.openSync(path.join(out,'runs.jsonl'),'w');let done=0;const t0=Date.now();
 const nW=Math.min(os.cpus().length,q.length);let alive=nW;
 for(let k=0;k<nW;k++){const w=new Worker(__filename,{workerData:{file}});
  const next=()=>{const j=q.shift();if(j)w.postMessage(j);else{w.terminate();if(--alive===0){fs.closeSync(fd);console.log(`готово: ${total} забегов за ${Math.round((Date.now()-t0)/1000)} с → ${out}/runs.jsonl`)}}};
  w.on('message',r=>{fs.writeSync(fd,JSON.stringify(r)+'\n');done++;if(done%10===0||done===total)console.log(`${done}/${total} · ${Math.round((Date.now()-t0)/1000)} с`);next()});
  w.on('error',e=>{console.error('поток упал:',e);next()});next()}
}else{
 const {run}=require('./sim.js');
 parentPort.on('message',j=>{let r;try{r=run(workerData.file,j.style,j.seed)}catch(e){r={style:j.style,seed:j.seed,fatal:String(e&&e.stack||e)}}parentPort.postMessage(r)})}
