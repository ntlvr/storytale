// ===================== СОХРАНЕНИЕ =====================
function save(){try{localStorage.setItem('chernila-eco',JSON.stringify(S))}catch(e){}}
function load(){try{const s=localStorage.getItem('chernila-eco');if(s)return JSON.parse(s)}catch(e){}return null}

// ===================== СКОРОСТЬ =====================
let acc=0,last=performance.now(),lastR=0;
// Живая дата: тик = неделя, а дни внутри недели идут по реальному времени до следующего тика
const WD=['пн','вт','ср','чт','пт','сб','вс'];
const dayNow=()=>S?(S.d||0):0;
function fullDate(w=S.w,d=dayNow()){const y=1930+Math.floor(w/52);const dt=new Date(y,0,1+(w%52)*7+d);return `${WD[(dt.getDay()+6)%7]}, ${dt.getDate()} ${MON[dt.getMonth()]} ${y}`}
setInterval(()=>{const e=document.getElementById('dnow');if(!e||!S)return;const t=fullDate();if(e.textContent!==t)e.textContent=t},60);
function setSpeed(n){if(!S)return;S.spd=n;renderStats()}
setInterval(()=>{const now=performance.now();const dt=now-last;last=now;if(!S||S.ended||S.modal)return;if(S.spd>0){S.realMs+=dt;acc+=dt;const per=SPEED[S.spd]/7;let n=0;while(acc>=per&&n<140){acc-=per;dayTick();n++;if(S.spd===0||S.modal)break}if(n&&now-lastR>(S.spd>=4?600:S.spd===3?300:150)){lastR=now;render()}else if(n)renderStats()}else acc=0},50);

