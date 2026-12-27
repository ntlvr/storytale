/* Локальная сборка без зависимостей. Запуск node build.js из любой папки.
 * Пакет загружается до экрана. Ключ --check сверяет текст с артефактом. */
const fs=require('node:fs'),path=require('node:path');
const read=f=>fs.readFileSync(path.join(__dirname,f),'utf8').replaceAll('\r\n','\n');
const code=['fantasy/pack','fantasy/details','fantasy/prose','core','book','ui']
  .map(file=>read('src/'+file+'.js')).join('\n');
const html=read('src/page.html').replace('/*STYLE*/',()=>read('src/style.css')).replace('/*CODE*/',()=>code);
if(process.argv.includes('--check'))require('node:assert/strict').equal(html,read('index.html'));
else fs.writeFileSync(path.join(__dirname,'index.html'),html);
