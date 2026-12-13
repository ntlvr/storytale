// =====================================================================================
// СИМУЛЯТОР БАЛАНСА · game.js — «игра без экрана»
// -------------------------------------------------------------------------------------
// Зачем: прогонять прототип экономики (dist/ekonomika.html) сотни раз без браузера.
//   Playwright (как в tools/sim/eko_bot.js) тратит ~1 мин на забег; здесь — 5–25 с.
// Как: берём из собранного HTML последний <script>{ … }</script> (вся игра — один блок,
//   см. prototypes/ekonomika/src/parts.txt) и выполняем его в песочнице node:vm с заглушками
//   DOM. Отрисовку выключаем: render() сразу выходит, если стоит флаг __NORENDER.
// Доступ к игре: в конец блока игры вставляется строка
//     globalThis.__ev = s => eval(s);
//   Это «прямой eval»: он выполняется ВНУТРИ блока и видит все const/let/функции игры
//   (S, A, PUBS, dayTick…), которые снаружи блока не видны. Через __ev работает бот (bot.js).
// С чем связано:
//   ← prototypes/ekonomika/build.py собирает dist/ekonomika.html (сначала собрать!)
//   → sim.js вызывает load() на каждый забег; bot.js выполняется через ev().
// Для LÖVE: этот файл — чистая «обвязка» под JS-прототип, переносить его не нужно.
//   Переносится идея: игра = чистая логика (тики + действия A.*), экран — отдельно.
// =====================================================================================
const fs=require('fs'),vm=require('vm');

// Кэш скомпилированного скрипта: один и тот же HTML не парсим заново на каждый забег.
let SRC=null;

// source(file) → vm.Script. Вход: путь к собранному HTML. Выход: скрипт игры с двумя правками:
//   1) render(){ → render(){if(globalThis.__NORENDER)return;  — без DOM рисовать нечего;
//   2) перед последней «}» блока — __ev (см. шапку).
function source(file){
 if(SRC&&SRC.file===file)return SRC.code;
 const html=fs.readFileSync(file,'utf8');
 const a=html.lastIndexOf('<script>'),b=html.lastIndexOf('</script>');
 let code=html.slice(a+8,b);
 if(!/function render\(\)\{/.test(code))throw new Error('не нашёл function render(){ — поменялся ui/04-books-skills-modal.js?');
 code=code.replace('function render(){','function render(){if(globalThis.__NORENDER)return;');
 const end=code.lastIndexOf('}'); // закрывающая скобка блока { … } из src/html/02-end.html
 code=code.slice(0,end)+'\nglobalThis.__ev=s=>eval(s);\n'+code.slice(end);
 SRC={file,code:new vm.Script(code,{filename:'ekonomika.js'})};return SRC.code}

// lcg(seed) → функция-генератор 0..1. Тот же линейный конгруэнтный генератор, что в eko_bot.js:
// одинаковый seed + одинаковая сборка = одинаковый забег (можно сравнивать версии баланса).
function lcg(seed){let s=seed>>>0||1;return()=>{s=(s*1103515245+12345)%2147483648;return s/2147483648}}

// load(file, seed) → {ctx, ev}. Новая песочница на каждый забег (никакого общего состояния между забегами).
//   ev(строка) выполняет код внутри игры и возвращает результат.
function load(file,seed){
 // localStorage в памяти: игра пишет туда сохранение (мы save() всё равно глушим ниже)
 const store={};
 // «пустой элемент»: всё, что игра может спросить у DOM при загрузке, отвечает безвредно
 const el=()=>({value:'',checked:false,style:{},classList:{add(){},remove(){},toggle(){}},addEventListener(){},appendChild(){},setAttribute(){},querySelector:()=>null,querySelectorAll:()=>[]});
 const document={addEventListener(){},querySelector:()=>null,querySelectorAll:()=>[],getElementById:()=>el(),createElement:()=>el(),body:el(),head:el(),documentElement:el()};
 // свой Math со своим random: seed не протекает между песочницами
 const M=Object.create(Math);M.random=lcg(seed);
 const ctx={console,document,addEventListener(){},removeEventListener(){},innerWidth:1280,innerHeight:900,
  navigator:{clipboard:{writeText:async()=>{}}},
  localStorage:{getItem:k=>store[k]??null,setItem:(k,v)=>{store[k]=String(v)},removeItem:k=>{delete store[k]},clear(){}},
  setTimeout:()=>0,clearTimeout(){},setInterval:()=>0,clearInterval(){},requestAnimationFrame:()=>0,performance:{now:()=>0},
  Math:M,JSON,Date,structuredClone,__NORENDER:true};
 ctx.window=ctx;ctx.globalThis=ctx;
 vm.createContext(ctx);source(file).runInContext(ctx);
 const ev=ctx.__ev;
 // save() (js/14-save-speed.js) сериализует весь S каждые 8 недель — в симуляции это лишние 30% времени
 ev('save=function(){}');
 return {ctx,ev}}

module.exports={load,lcg};
