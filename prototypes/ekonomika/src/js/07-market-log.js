// ===================== РЫНОК =====================
function wave(g,y){const a=GEN[g].wave;const t=cl((y-1930)/10,0,5);const i=Math.min(4,Math.floor(t));const f=t-i;const base=a[i]*(1-f)+a[i+1]*f;return base+6*Math.sin(y*0.9+g.length)}
const demand=g=>cl(Math.round(wave(g,1930+S.w/52)-S.sat[g]),0,100);

// ===================== ЛОГ, ПОЧТА =====================
function log(t,imp){S.log.unshift({w:S.w,t,imp:!!imp});if(S.log.length>400)S.log.length=400}
function mail(m){m.id=++S.uid;m.w=S.w;S.mail.push(m);const inf=S.mail.filter(x=>x.kind==='info');if(inf.length>6)S.mail=S.mail.filter(x=>x!==inf[0]);if(S.autoPause&&m.act)setSpeed(0)}

