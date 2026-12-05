// ===================== УТИЛИТЫ =====================
const $=id=>document.getElementById(id);
const rnd=(a,b)=>a+Math.random()*(b-a);
const ri=(a,b)=>Math.floor(rnd(a,b+1));
const pick=a=>a[Math.floor(Math.random()*a.length)];
const cl=(x,a,b)=>Math.max(a,Math.min(b,x));
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const kr=x=>(Math.round(x*10)/10).toLocaleString('ru-RU')+' кр';
const MON=['янв','фев','мар','апр','май','июн','июл','авг','сен','окт','ноя','дек'];
let S=null;
const year=()=>1930+Math.floor(S.w/52);
const age=()=>20+S.w/52;
const em=()=>Math.pow(1.02,S.w/52);
const dateStr=(w=S.w)=>{const y=1930+Math.floor(w/52),k=w%52;return MON[Math.min(11,Math.floor(k/4.34))]+' '+y};
function rarIdx(sc,lit,read){
 if(lit!=null&&lit>=95&&read>=90)return 8;
 if(lit!=null&&sc>=86&&Math.min(lit,read)>=82)return 7;
 let r=0;for(let i=1;i<=6;i++)if(sc>=RAR[i][1])r=i;return r}
const rtag=(r,txt)=>`<span class="rt r${r}">${esc(txt||RAR[r][0])}</span>`;
function wpick(w){let t=0;for(const k in w)t+=w[k];let x=Math.random()*t;for(const k in w){x-=w[k];if(x<=0)return k}return Object.keys(w)[0]}
function gauss(){return (Math.random()+Math.random()+Math.random()-1.5)*1.4}

