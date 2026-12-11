// ===================== КАРТОЧКИ АВТОРА =====================
const AC=/*AC*/@@AC@@/*/AC*/;
const ACM={};AC.cards.forEach(c=>ACM[c.id]=c);const CBM={};AC.combos.forEach(c=>CBM[c.id]=c);
// Общий реестр хуков: перки и прочие слои цепляются сюда же
const HOOKS={onBookStart:[],onCardMod:[],onCardDone:[],onBookEval:[],onRelease:[]};
function hook(name,fn){HOOKS[name].push(fn)}
function runHook(name,ctx){for(const fn of HOOKS[name])fn(ctx);return ctx}
const actOf=(i,n)=>Math.min(3,Math.floor(i*3/n)+1);
function acFit(id,slot,g){const c=ACM[id];const a=c.act===0?1:c.act===slot+1?1.3:.6;const gm=!c.genres.length||c.genres.includes(g)||tOn(TN.hand)?1:.5;return a*gm*acPowK()}
function bookAC(B){return (B&&B.ac&&!tOn(TN.plain)?B.ac:[null,null,null]).map((id,i)=>id&&ACM[id]?{c:ACM[id],m:acFit(id,i,B.g),slot:i}:null)}
function acTags(B){const t=new Set();bookAC(B).forEach(x=>x&&x.c.tags.forEach(y=>t.add(y)));return t}
function bookCombos(B){const t=acTags(B);return AC.combos.filter(c=>(!c.g||c.g===B.g)&&c.tags.every(x=>t.has(x))).sort((a,b)=>b.tags.length-a.tags.length||(a.g?-1:1)).slice(0,2)}
function slotLocked(B,slot){return B.cards.some((c,i)=>c.done&&actOf(i,B.cards.length)===slot+1)}
function grantAC(id,why){if(!ACM[id]||S.acards.includes(id))return;S.acards.push(id);const c=ACM[id];log(`Новая карточка автора: <b>«${esc(c.n)}»</b> (${why}).`,1);mail({kind:'info',text:`Новая карточка автора «${c.n}»: ${why}. Смотри вкладку «Карточки автора».`})}
function checkSkillAC(){for(const c of AC.cards)if(c.src.skill&&skI(c.src.skill)>=c.src.lv)grantAC(c.id,`${SKN[c.src.skill]} ${c.src.lv}`)}
const acEffTxt=e=>{const o=[];if(e.pts)for(const k in e.pts)o.push(`${SKN[k]}: +${e.pts[k]}% очков`);if(e.spd)o.push(`скорость +${e.spd}%`);if(e.tier)o.push(`шанс тира +${e.tier}%`);if(e.lit)o.push(`критики +${e.lit}`);if(e.read)o.push(`читатели +${e.read}`);if(e.fans)o.push(`фанаты ×${String(e.fans).replace('.',',')}`);if(e.sales)o.push(`продажи ×${String(e.sales).replace('.',',')}`);if(e.fame)o.push(`известность +${e.fame}`);return o.join(', ')};
// эффекты карточек автора на карточках книги (через хук)
hook('onCardMod',x=>{const B=S.book;if(!B)return;const i=B.cards.indexOf(x.card);if(i<0)return;const a=bookAC(B)[actOf(i,B.cards.length)-1];if(!a)return;const e=a.c.e;
 if(e.spd)x.spd+=e.spd*a.m;if(e.tier)x.tier+=e.tier*a.m;if(e.pts)for(const k in e.pts)x.pts[k]=(x.pts[k]||0)+e.pts[k]*a.m});
hook('onBookEval',x=>{for(const a of bookAC(x.B))if(a){x.lit+=(a.c.e.lit||0)*a.m;x.read+=(a.c.e.read||0)*a.m}
 for(const c of bookCombos(x.B)){x.lit+=c.e.lit||0;x.read+=c.e.read||0}});
hook('onRelease',x=>{for(const id of x.ms.combos||[]){const c=CBM[id];if(!c)continue;if(c.e.sales)x.ms.sale.start*=c.e.sales;if(c.e.fame){S.fame+=c.e.fame}}});
function acMod(card){return runHook('onCardMod',{card,spd:0,tier:0,pts:{},cap:0,pm:0})}
