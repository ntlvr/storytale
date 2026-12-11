// v60 (PV): окно «Автор» — все текущие модификаторы в одном месте (перки, жильё, мебель, вещи, прислуга, транспорт, привычки, образование)
const MODN={sal:['Зарплата','%'],xp:['Опыт всех навыков','%'],xp_cre:['Опыт Креативности','%'],xp_plot:['Опыт Сюжета','%'],xp_char:['Опыт Персонажей','%'],xp_dia:['Опыт Диалогов','%'],xp_sty:['Опыт Стиля','%'],xp_crown:['Опыт коронного навыка','%'],
 wrH:['Часы письма','ч/нед'],freeH:['Свободные часы','ч/нед'],readSpd:['Скорость чтения','%'],readXP:['Опыт от книг','%'],ordSpd:['Скорость заказов','%'],ordPay:['Оплата заказов','%'],storyPay:['Оплата рассказов','%'],storyAcc:['Принятие рассказов','%'],
 acc:['Шанс, что издатель примет книгу','%'],adv:['Аванс','%'],roy:['Роялти','%'],fameK:['Прирост известности','%'],inspW:['Вдохновение','/нед'],inspDecay:['Таяние вдохновения','%'],inspCap:['Предел вдохновения',''],restIns:['Вдохновение от свободного времени','%'],cost:['Расходы','кр/нед'],luck:['Удача',''],
 spd:['Скорость письма','%'],cap:['Лимит карточек','%'],tierCh:['Шанс поднять тир карточки','%'],inspEff:['Сила эффектов вдохновения','%'],inspReg:['Восстановление вдохновения','% предела/нед'],dilPos:['Плюсы усердия','%'],dilNeg:['Минусы усердия слабее','%'],dilMax:['Предел усердия','+'],rwUp:['Шанс удачно переписать','%'],rwTime:['Время переписки','%'],acPow:['Сила карточек автора','%'],comboPow:['Сила комбо','%'],promo:['Скорость к повышению','%'],ordXP:['Опыт от заказов','%'],storySc:['Качество рассказов','%'],uniCh:['Шанс поступить','%'],anXP:['Опыт разбора книг','%'],eduB:['Бонусы учёбы','%'],poorNeg:['Штрафы бедной еды и жилья слабее','%'],walk:['Прогулки: вдохновение и траты','%'],dandy:['Бонусы одежды','%'],ashK:['Пепел за сожжение','%'],ashPow:['Сила пепла','%'],fanGain:['Прирост фанатов','%'],relFame:['Известность от рецензий','%'],critT:['Критики','']};
// все источники с fx/on: [{n, src, def}]
function modSrcs(){const L=[];const add=(def,n,src)=>{if(def)L.push({def,n:n||def.n,src})};
 for(const p of S.perks||[])if(p.on)add(perkDef(p.id),p.n,'перк '+(p.t||''));
 add(HOUSE[S.house],HOUSE[S.house].n,'жильё');for(const id of S.cab||[])add(CAB.find(c=>c.id===id),null,'мебель');
 for(const sl in S.eq||{}){const it=ITEMS.find(i=>i.id===S.eq[sl]);add(it,null,sl.toLowerCase())}
 for(const id of S.staff||[])add(STAFF.find(x=>x.id===id),null,'прислуга');if(S.veh)add(VEH.find(x=>x.id===S.veh),null,'транспорт');
 for(const id of S.late||[]){const d=typeof lateDef==='function'?lateDef(id):null;if(d)add(d,null,'своё дело')}
 for(const id in S.tree||{}){const r=S.tree[id],n=TNM[id],f=TFX[id];if(!r||!n||!f)continue;const fx={};for(const k in f){const x=f[k];fx[k]=()=>typeof x==='function'?x(r,S.book&&S.book.g):x*r}add({n:n.n,fx},n.n,'умение')}
 return L}
const fxVal=f=>{try{return typeof f==='function'?f():f}catch(e){return 0}};
const sgn=(v,u)=>{const r=Math.round(v*10)/10;return (r>0?'+':'')+String(r).replace('.',',')+(u?(u==='%'?'%':' '+u):'')};
function authorModal(){const L=modSrcs();const rows={};const spec=[];
 for(const s of L){const fx=s.def.fx||{};for(const k in fx){const v=fxVal(fx[k]);if(!v)continue;(rows[k]=rows[k]||[]).push([s.n,s.src,v])}
  if(s.src.startsWith('перк')||(s.def.on&&Object.keys(s.def.on).length))spec.push(`<b>${esc(s.n)}</b> <span class="mute">(${s.src})</span>: ${esc(s.def.d||'')}`)}
 const e=eqEff(),c=cabEff(),hb=habEff();
 if(hb.wr)(rows.wrH=rows.wrH||[]).push(['привычки','привычки',hb.wr]);
 const fh=e.hr+hb.free;if(fh)(rows.freeH=rows.freeH||[]).push(['вещи и привычки','',fh]);
 const iw=e.in+c.in+hb.in+(HOUSE[S.house].ins||0)+(FOOD[staffOn('n_cook')?2:S.food].ins||0);
 const keys=Object.keys(rows).sort((a,b)=>Object.keys(MODN).indexOf(a)-Object.keys(MODN).indexOf(b));
 const tbl=keys.map(k=>{const [n,u]=MODN[k]||[k,''];const t=rows[k].reduce((a,r)=>a+r[2],0);return `<tr><td>${n}</td><td><b>${sgn(t,u)}</b></td><td class="small">${rows[k].map(r=>`${esc(r[0])} ${sgn(r[2],u)}`).join(' · ')}</td></tr>`}).join('');
 const skRow=k=>{const sp=e.sp+(e.sps[k]||0)+perkSp(k);const xp=pfx('xp')+pfx('xp_'+k)+(k===S.crown?pfx('xp_crown'):0);
  const cm=S.crown?(k===S.crown?CROWN:OTHER):1;const bf=S.buffs&&S.buffs[k]&&S.buffs[k].until>S.w?S.buffs[k]:null;
  const mul=burnMul()*Math.max(0,1+xp/100)*cm*eduMul(k)*(bf?1+bf.v/100:1);
  return `<tr><td>${SKN[k]}${k===S.crown?' 👑':''}</td><td>${skI(k)}</td><td>${sgn(sp,'%')}</td><td><b>×${mul.toFixed(2).replace('.',',')}</b></td><td class="small">${[k===S.crown?'корона ×'+String(CROWN).replace('.',','):S.crown?'не корона ×'+String(OTHER).replace('.',','):'',xp?'перки/вещи '+sgn(xp,'%'):'',eduMul(k)>1?'учёба ×'+eduMul(k).toFixed(2).replace('.',','):'',bf?'книга «'+esc(bf.src)+'» +'+bf.v+'% до '+dateStr(bf.until):'',burnMul()<1?'хандра ×'+burnMul():''].filter(Boolean).join(' · ')||'—'}</td></tr>`};
 const tierB=inspTier()+e.ch+ashTier();
 return `<div class="modal"><div class="panel"><h2>Автор: все модификаторы</h2>
 <p class="small">Вдохновение <b>${inspShow()}</b> (предел ${inspShow(inspCap())}): скорость письма ×${inspMult().toFixed(2).replace('.',',')}, качество ×${inspQ().toFixed(2).replace('.',',')}${inspTier()?', шанс тира +'+Math.round(inspTier())+'%':''}. Вещи, жильё, еда и привычки: ${sgn(iw)} вдохн. в день.
 Пепел сожжённых рукописей: +${ashTier()}% к шансу тира. Всего бонус к шансу тира карточек: <b>+${Math.round(tierB)}%</b> (плюс навык выше 6: +5% за уровень).
 Известность ${Math.round(S.fame)} (продажи на старте ×${(1+S.fame/40).toFixed(2).replace('.',',')}), фанатов ${Math.round(S.fan||0).toLocaleString('ru')}. Слоты перков ${perkUsed()}/${perkSlots()} (${headSt()[1]}).${burnSt()?' <b class="red">'+['','Хандра','Выгорание'][burnSt()]+': опыт ×'+burnMul()+'</b>':''}</p>
 <h3>Навыки</h3><table class="tbl"><tr><th>Навык</th><th>Ур.</th><th>Скорость карточек</th><th>Опыт</th><th>Откуда</th></tr>${SK.map(skRow).join('')}</table>
 <h3>Модификаторы</h3>${tbl?`<table class="tbl"><tr><th>Что</th><th>Итого</th><th>Откуда</th></tr>${tbl}</table>`:'<p class="small mute">Пока ничего: ни перков, ни вещей с эффектами.</p>'}
 ${spec.length?`<h3>Перки и особые эффекты</h3><p class="small">${spec.join('<br>')}</p>`:''}
 <div class="row"><button class="mini" data-act="mclose">Закрыть</button></div></div></div>`}
