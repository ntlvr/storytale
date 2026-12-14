// Pet instances live outside the furniture inventory. Only residents supply effects.
const petLimits={h_attic:1,h_flat:2,h_house:3,h_flop:0,h_board:1,h_furn:1,h_study:2,h_loft:2,h_lake:3,h_mansion:4,h_villa:3,h_estate:4};
const petMax=()=>petLimits[HO().id]??0;
const petsOk=()=>petMax()>0;
const residents=()=> (S.pets||[]).filter(p=>p.home);
const activeItems=()=> (S.cab||[]).concat(residents().map(p=>p.type));
function petMove(){
 let free=petMax();
 for(const p of S.pets||[])if(p.home && free--<=0){
  stayWithZoya(p);
 }
}
function petInit(){
 S.pets=S.pets||[];
 S.nextPet=Math.max(0,S.nextPet||0,...S.pets.map(p=>p.id));
 function adopt(ids,home,since=S.w){
  return (ids||[]).filter(id=>{
   const c=cabDef(id);if(!c?.pet)return true;
   S.pets.push({id:++S.nextPet,type:id,name:c.n,home,awayWeek:home?undefined:since});
   return false;
  });
 }
 S.cab=adopt(S.cab,true);
 S.store=adopt(S.store,false);
 adopt(S.petAway?.ids,false,S.petAway?.w??S.w);
 delete S.petAway;
 for(const p of S.pets)if(!p.home)p.awayWeek??=S.w;
 petMove();petWeek(true);
}
function petCommand(action,key,name,replace){
 const p=S.pets.find(x=>x.id===+key);
 const kind=action==='buy'?cabDef(key):cabDef(p?.type);
 if(!kind?.pet)return false;
 const nick=Array.from((name||'').trim()).slice(0,24).join('');
 if(action==='rename'){if(!nick)return false;p.name=nick;return true}
 if(action==='away'){if(!p.home)return false;stayWithZoya(p);return true}
 if(action!=='buy'&&action!=='home')return false;
 if(action==='home'&&p.home)return false;
 const fee=action==='buy'?kind.p*em():0;
 if(!petMax()||(fee>0&&S.money<fee)||kind.y&&year()<kind.y)return false;
 const swap=residents().find(x=>x.id===+replace);
 if(residents().length>=petMax()&&!swap)return false;
 if(swap)stayWithZoya(swap);
 S.money-=fee;
 if(action==='home'){p.home=true;delete p.awayWeek}
 else S.pets.push({id:++S.nextPet,type:key,name:nick||kind.n,home:true});
 return true;
}
function petPanel(){
 const btn=(op,key,label,no=false)=>`<button class="mini" data-act="petop" data-op="${op}" data-v="${key}" ${no?'disabled':''}>${label}</button>`;
 const owned=S.pets.map(p=>`<tr><td><b>${esc(p.name)}</b> · ${esc(cabDef(p.type).n)}<br>${p.home?'Дома':'У тёти Зои · '+(petLeft(p)===0?'последняя неделя':petLeft(p)+' нед. до конца')}</td><td>${btn('rename',p.id,'Имя')} ${p.home?btn('away',p.id,'К тёте Зое'):btn('home',p.id,'Забрать домой',!petsOk())}</td></tr>`).join('');
 const buy=CAB.filter(c=>c.pet&&(!c.y||year()>=c.y)).map(c=>`<tr><td><b>${esc(c.n)}</b><br>${esc(c.d)} ${c.up?'Содержание '+kr(c.up*em())+' в неделю':''}</td><td>${btn('buy',c.id,kr(c.p*em()),!petsOk()||S.money<c.p*em())}</td></tr>`).join('');
 return `<section class="panel"><div id="pets"><h2>Питомцы · ${residents().length} / ${petMax()}</h2><p class="small mute">${!petsOk()?'Здесь нельзя поселить питомца. ':''}Тётя Зоя присмотрит бесплатно. Через два года питомец останется у неё навсегда. Бонусы и расходы действуют только дома.</p><table class="tbl small">${owned}</table><details data-k="petShop" ${S.petShop?'open':''}><summary>Выбрать питомца</summary><table class="tbl small">${buy}</table></details></div></section>`;
}
function petDialog(d){
 const state=S,op=d.op,key=d.v,p=S.pets.find(x=>x.id===+key);
 const kind=cabDef(p?.type||key);
 const dialog=document.createElement('dialog');
 dialog.style.cssText='width:min(440px,92vw);padding:26px;background:#171e2c;color:#f5dfba;border:1px solid #b78b57;border-radius:12px;box-shadow:0 0 0 100vmax #090c16ad';
 const full=(op==='home'||op==='buy')&&residents().length>=petMax();
 dialog.innerHTML=`<form><h2>${esc(p?.name||kind.n)}</h2>
 ${op==='buy'||op==='rename'?'<label>Имя <input maxlength="24" required></label>':''}
 ${full?'<p>Мест дома нет. Кто пока поживёт у тёти Зои?</p><select required><option value="">Выбери питомца</option>'+residents().map(x=>'<option value="'+x.id+'">'+esc(x.name)+' · '+esc(cabDef(x.type).n)+'</option>').join('')+'</select>':''}
 <p>${full||op==='away'?'Заберите питомца в течение 104 недель. Потом он останется у тёти Зои навсегда.':''}</p>
 <button type="submit">${op==='buy'?'Купить за '+kr(kind.p*em()):op==='away'?'Отдать тёте Зое':op==='home'?'Забрать домой':'Сохранить'}</button> <button type="button">Отмена</button></form>`;
 document.body.append(dialog);
 const field=dialog.querySelector('input');
 if(field)field.value=p?.name||kind.n;
 dialog.querySelector('[type=button]').onclick=()=>dialog.close();
 dialog.onclose=()=>dialog.remove();
 dialog.querySelector('form').onsubmit=e=>{
  e.preventDefault();
  if(S===state&&petCommand(op,key,field?.value,dialog.querySelector('select')?.value)){fixSched();save();render()}
  dialog.close();
 };
 dialog.showModal();
 if(field)field.select();
}

