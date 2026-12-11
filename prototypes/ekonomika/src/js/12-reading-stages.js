// ===================== ЧТЕНИЕ =====================
// v43 (PV): лавка — витрина из 6 книг, обновляется раз в сезон (13 недель); книги заметно дороже
const SHOP_N=6;
function refreshShop(){const pool=BOOKS.filter(b=>b.y<=year()&&!S.shelfB.includes(b.id)&&!(S.read&&S.read.id===b.id));S.shopB=pool.sort(()=>Math.random()-.5).slice(0,SHOP_N).map(b=>b.id);S.shopW=S.w}
const BK_SORT={pg:['страницы',b=>b.pg],price:['цена',b=>bkPrice(b)],k:['навык',b=>SK.indexOf(b.k)],g:['жанр',b=>b.g||'я'],y:['год',b=>b.y]};
const bkSorted=L=>{const s=BK_SORT[S.bkSort||'k'];return L.slice().sort((a,b)=>{const x=s[1](a),y=s[1](b);return x<y?-1:x>y?1:0})};
function refreshLib(){const pool=BOOKS.filter(b=>b.y<=year()&&!S.shelfB.includes(b.id)&&!(S.read&&S.read.id===b.id)&&!(S.loans||[]).some(x=>x.id===b.id));S.libB=pool.sort(()=>Math.random()-.5).slice(0,eqOn('r_read')?999:5).map(b=>b.id)}
// v47: книги из библиотеки — стопка S.loans (до LOAN_MAX вместе с текущей); прогресс библиотечной книги при смене не теряется до срока
const LOAN_MAX=3;
const loans=()=>S.loans||(S.loans=[]);
const loanN=()=>loans().length+(S.read&&S.read.lib?1:0);
function startRead(id,lib){const b=BOOKS.find(x=>x.id===id);const L=loans();const li=L.findIndex(x=>x.id===id);
 if(lib&&li<0&&S.read){if(loanN()>=LOAN_MAX&&!eqOn('r_read'))return;L.push({id,due:S.w+10,done:0});log(`Взял в библиотеке «${esc(b.t)}» (вернуть до ${dateStr(S.w+10)}). Лежит в стопке, начну после текущей.`);return}
 if(S.read){if(S.read.id===id)return;const cur=BOOKS.find(x=>x.id===S.read.id);log(`Отложил «${esc(cur.t)}» на ${Math.round(S.read.done)} ч из ${cur.h}.`);
  if(S.read.lib)L.unshift({id:cur.id,due:S.read.due,done:S.read.done});else S.readDone[cur.id+'_p']=S.read.done}
 if(li>=0){const ln=L.splice(L.findIndex(x=>x.id===id),1)[0];S.read={id,done:ln.done,lib:true,due:ln.due};log(`Начал читать: ${esc(b.a)}, «${esc(b.t)}» (из библиотеки, вернуть до ${dateStr(ln.due)}).`);return}
 if(lib&&loanN()>=LOAN_MAX&&!eqOn('r_read'))return;
 const done=!lib&&S.readDone[id+'_p']||0;delete S.readDone[id+'_p'];
 S.read={id,done,lib:!!lib,due:lib?S.w+10:0};log(`Начал читать: ${esc(b.a)}, «${esc(b.t)}»${lib?' (из библиотеки, вернуть через 10 недель)':''}.`)}
function nextLoan(){const L=loans();if(S.read||!L.length)return;startRead(L[0].id,true)}
function expireLoans(){if(S.job.on&&S.job.p==='lib')return;const L=loans();for(const x of L.filter(x=>S.w>x.due)){const b=BOOKS.find(y=>y.id===x.id);log(`Срок вышел: «${esc(b.t)}» вернул в библиотеку, так и не дочитав.`,1)}S.loans=L.filter(x=>S.w<=x.due)}
function readTick(H){expireLoans();if(!S.read)nextLoan();const R=S.read;if(!R)return;const b=BOOKS.find(x=>x.id===R.id);
 if(R.lib&&S.w>R.due&&!(S.job.on&&S.job.p==='lib')){log(`Срок вышел: «${esc(b.t)}» вернул в библиотеку недочитанной.`,1);S.read=null;nextLoan();return}
 R.done+=H*(1+pfx('readSpd')/100);if(R.done<b.h)return;
 const again=(S.readDone[b.id]||0)>0;if(again)pcInc('reread');const ns=perkOn('nostalgia');const k=(again?(ns?1.5:(S.cab||[]).includes('s_rack')?.75:.4):(ns?.7:1))*(1+pfx('readXP')/100);
 addXP(b.k,bkXP(b)*k);addXP(b.k2,bkXP(b)*.4*k);S.insp=Math.min(inspCap(),S.insp+(again?3:10));
 if(b.g)S.gxp[b.g]+=again?0:.5;
 let ex=[`${SKN[b.k]} +${Math.round(bkXP(b)*k*XPK)}`,`${SKN[b.k2]} +${Math.round(bkXP(b)*.4*k*XPK)}`];
 if(b.pg>=BIG&&!again){S.buffs[b.k]={v:20,until:S.w+26,src:b.t};ex.push(`полгода +20% к опыту навыка ${SKN[b.k]}`)}
 if(b.g&&!again)ex.push(`опыт жанра ${b.g} +0,5`);
 S.readDone[b.id]=(S.readDone[b.id]||0)+1;S.read=null;nextLoan();if(!again){treeReadDone(b);const bc=AC.cards.find(c=>c.src.book===b.id);if(bc)grantAC(bc.id,`прочитал «${b.t}»`);if(perkOn('klepto')){const L=AC.cards.filter(c=>!S.acards.includes(c.id));if(L.length)grantAC(pick(L).id,'стащил приём из «'+b.t+'»')}}
 let perk='';if((!again||ns)&&b.p&&!perkGet('bk_'+b.id)&&Math.random()*100<perkChance(b)){const p=bookPerk(b);offerPerk(p,`«${b.t}»`);perk=` <b>Выпал перк ${p.t} «${esc(p.n)}». Он ждёт в почте: принять или отказаться.</b>`}
 if(!again&&perkOn('worm')){addXP(b.k,bkXP(b)*.25);addXP(b.k2,bkXP(b)*.1)}
 checkStyle();
 log(`Дочитал «${esc(b.t)}» (${esc(b.a)})${again?', перечитывал':''}: ${ex.join(', ')}.${perk}`,1)}
// ===================== КАРЬЕРА =====================
const STAGES=['','Никто','Журнальный автор','Изданный автор','Профессионал','Имя'];
function stageMsg(){const t={2:'Три рассказа приняты. Ты журнальный автор: открыты колонки и престижные журналы.',3:'Первая книга вышла. Ты изданный автор: открыты другие базовые жанры, радиопьесы, текст за другого.',4:'Письмо полгода кормит лучше работы. Ты профессионал: все жанры, свой дом.',5:'Ты Имя: премия или тираж 100 тысяч. Открыты сценарии.'}[S.stage];log('<b>Ступень карьеры: '+STAGES[S.stage]+'.</b> '+t,1);mail({kind:'info',text:t,act:1})}

