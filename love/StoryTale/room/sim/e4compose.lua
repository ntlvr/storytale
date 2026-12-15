-- E4 · COMPOSER v0. Из прожитого мира — N последовательных сюжетных карточек и синопсис по актам.
--
-- Зачем: симуляция — только источник материала; продукт игры — карточки, которые складываются
-- в синопсис (решение PV 2026-12-15). Карточка — НЕ событие: это сжатая причинная цепочка
-- (несколько событий одного действующего лица подряд, связанных причинами).
--
-- Связи:
--   вход  — мир W после sim/e4sim.lua M.run: события W.events с причинами e.cause (E4.3, e4act M.ev),
--           завязка — события вида 'contra' (e4sim M.seedContra), итоги целей — g.status (E4.2);
--   выход — book = {cards={...}, acts={{...},{...},{...}}, synopsis={абзац1,абзац2,абзац3}, metrics={...}};
--   зовёт — tools/e4/compose.lua (стенд: 20 книг, TXT и JSON), позже — экран книги в LÖVE (зона Codex).
--
-- Алгоритм (без поиска по мирам, один прогон = одна книга):
--   1) ВЕС события по виду (KW): коронация/ритуал 10 … разговор 1. Вес — «насколько это сюжет».
--   2) КУЛЬМИНАЦИИ: тяжёлые события (вес ≥ 6) с героем или злодеем и итоги их главных целей.
--   3) ИСТОРИЯ = кульминации + все их предки по причинам (до завязки). Если мало — добираем
--      побочные тяжёлые события с предками (побочные линии), пока карточек не станет ≥ MIN.
--   4) СЖАТИЕ: событие садится в карточку своей причины, если у них один исполнитель, между ними
--      ≤ GAP тактов и карточка ещё не «тяжёлая» (две кульминации в одну карточку не кладём).
--   5) ЭКОНОМИЯ: пока карточек > MAX — удаляем самую лёгкую карточку, от которой ничего не зависит
--      (лист причинного графа карточек); затем при нужде склеиваем соседние карточки одного лица.
--   6) ТЕКСТ: ключевое событие карточки (самое тяжёлое) + одно предшествующее как контекст;
--      заголовок — по виду ключевого события; связки синопсиса — по причинной связи с прошлой карточкой.

local U=require 'sim.e4util'
local M={}

M.MIN,M.MAX,M.GAP=12,20,8

-- Вес вида события: 10 — меняет судьбу мира, 1 — фон. Подобраны вручную по журналам 20 миров.
local KW={crown=10,rite=10,death=9,poison=8,sellout=8,broken=6,arrest=7,decree=6,forge=6,burn=6,
 denounce=6,show=6,clock=6,extort=5,press=5,threaten=5,steal=5,rob=5,attack=5,fight=5,hire=5,
 confess=6,switch=6,unmask=5,plan=4,promise=4,shelter=4,take=4,bribe=4,buy=3,sell=3,swap=3,give=3,
 find=3,suspect=3,stale=2,caught=2,wound=3,notice=2,pick=3,gift=3,pay=3,refuse=2,loyal=4,
 chat=1,ask=1,listen=1,inquire=1,drop=2,heal=1,release=3,read=4,deduce=4,goal=7,contra=2,
 raid=6,slay=10,slayfail=5,scry=5} -- блок 5: набег чудовища, победа над ним, неудачная схватка, гадание мага

-- Заголовок карточки по виду ключевого события (часть заголовков — с именем лица).
local TITLE={crown='Корона',rite='Ночь Пепла',death='Смерть',poison='Кубок',sellout='Цена верности',
 broken='Невыплаченный долг',arrest='Темница',decree='Приказ',forge='Подлог',burn='Пепел улики',
 denounce='Донос',show='Улика',clock='Срок',extort='Шантаж',press='Давление',threaten='Угроза',
 steal='Кража',rob='Грабёж',attack='Нападение',fight='Схватка',hire='Наёмник',confess='Признание',
 switch='Перекупщик',unmask='Разоблачение лжи',plan='Решение',promise='Обещание',shelter='Укрытие',
 take='Добыча',bribe='Взятка',buy='Сделка',sell='Сделка',swap='Обмен',give='Передача',find='Находка',
 suspect='Подозрение',stale='Ложный след',caught='Пойман',wound='Рана',pick='Срезанный кошель',
 loyal='Верность',goal='Итог',contra='Завязка',read='Прочитанное письмо',deduce='Догадка',
 drop='Тайник',ask='Расспросы',listen='Слухи',chat='Слух',inquire='Расспросы',heal='Передышка',notice='Пропажа',release='На свободе',gift='Подарок',pay='Расчёт',refuse='Отказ',
 raid='Набег',slay='Победа над чудовищем',slayfail='Схватка в логове',scry='Зеркало воды'}

-- Тип карточки (метка для игрока) по меткам событий карточки: самый «острый» тег.
local TYPEORD={'предательство','обман','интрига','конфликт','финал','сделка','расследование','завязка'}

-- Вес события: по виду; ложь и предательство добавляют; рутина и взятки страже — фон.
local function weight(e)
 if e.routine then return 0 end
 local w=KW[e.kind] or 1
 if e.kind=='bribe' and e.text:find('стражник',1,true) then w=1 end
 for _,t in ipairs(e.tags) do
  -- 'дом': набег чудовища на дом героя (e4sim M.raid) — беда самого героя, важнее набега на чужое жильё
  if t=='предательство' then w=w+3 elseif t=='дом' then w=w+2 elseif t=='обман' then w=w+1 elseif t=='финал' and e.kind=='goal' then w=w+1 end
 end
 return w
end
M.weight=weight

local function has(e,a) return a and (e.who==a.id or e.whom==a.id) end

-- Все предки события по причинам (включая само событие). Выход: множество {id=true}.
local function ancestors(W,id,set)
 set=set or {}
 local st={id}
 while #st>0 do
  local x=table.remove(st)
  if not set[x] then set[x]=true for _,c in ipairs(W.events[x].cause or {}) do st[#st+1]=c end end
 end
 return set
end

--------------------------------------------------------------------------------
-- Собрать книгу. Вход: мир после симуляции, опции {min,max,gap}. Выход: book (см. шапку).
--------------------------------------------------------------------------------
function M.compose(W,o)
 o=o or {}
 local MIN,MAX,GAP=o.min or M.MIN,o.max or M.MAX,o.gap or M.GAP
 local H,V=W.byRole.hero,W.byRole.villain
 local E=W.events
 local v1=not o.v0 -- E4.7: Composer v1 по умолчанию; o.v0=true — старая сборка (для сравнения)
 local wt={} for _,e in ipairs(E) do wt[e.id]=weight(e) end
 if v1 then
  -- E4.7 · Вес v1 — «насколько это про центральный конфликт», а не «насколько громко»:
  -- вид события срезан до 6 (коронация не перевешивает поступок героя), ложь и предательство
  -- сами по себе не добавляют; +3 — событие героя, +2 — злодея, +2 — о предмете цели героя
  -- (Эликсир) или из строки связи судеб. Разброс: фон 0–2, побочная линия 3–6, центр 7–13.
  local hg for _,g in ipairs(H.goals) do if g.main then hg=g end end
  local stem=hg and hg.item and W.items[hg.item] and W.items[hg.item].nom:match('^(%S+)')
  for _,e in ipairs(E) do if not e.routine then
   local w=math.min(KW[e.kind] or 1,6)
   if e.kind=='bribe' and e.text:find('стражник',1,true) then w=1 end
   if has(e,H) then w=w+3 end
   if has(e,V) then w=w+2 end
   if stem and e.kind~='contra' and e.text:find(stem,1,true) then w=w+2 end
   if W.linkEv and e.cause then for _,c in ipairs(e.cause) do if c==W.linkEv then w=w+2 end end end
   wt[e.id]=w
  end end
 end

 -- 1б) КОНЕЦ КНИГИ: развязка главной пары — позднейшее из «главная цель героя закрыта»,
 -- «главная цель злодея закрыта», «герой/злодей погиб или в темнице»; после неё берём только
 -- тяжёлые события самой пары в течение TAIL тактов (месть, расплата). Нет развязки — до конца прогона.
 local function mainGoal(a) for _,g in ipairs(a.goals) do if g.main then return g end end end
 local function closeT(a)
  local g=mainGoal(a) local t=g and g.status and g.doneAt
  for _,e in ipairs(E) do if (e.kind=='death' and e.who==a.id) or (e.kind=='arrest' and e.whom==a.id) then t=math.min(t or 999,e.t) end end
  return t
 end
 local th,tv=closeT(H),closeT(V)
 local tEnd=(th and tv) and math.max(th,tv) or nil
 local TAIL=o.tail or 15
 local function inBook(e) return not tEnd or e.t<=tEnd or (e.t<=tEnd+TAIL and wt[e.id]>=6 and (has(e,H) or has(e,V))) end
 for _,e in ipairs(E) do if not inBook(e) then wt[e.id]=0 end end
 -- «цель достигнута» оставляем только для главных целей пары, остальное — шум итогов
 for _,e in ipairs(E) do if e.kind=='goal' and not ((has(e,H) or has(e,V)) and e.tags[1]=='финал') then wt[e.id]=math.min(wt[e.id],1) end end

 -- 2) кульминации главной пары
 local climax={}
 for _,e in ipairs(E) do
  if wt[e.id]>=(v1 and 8 or 6) and (has(e,H) or has(e,V)) and e.kind~='contra' then climax[#climax+1]=e.id end
 end
 -- 3) история = кульминации + предки
 local S={}
 for _,id in ipairs(climax) do ancestors(W,id,S) end
 -- побочные линии по убыванию веса, пока материала мало (≈ 2 события на карточку)
 local side={}
 for _,e in ipairs(E) do if wt[e.id]>=5 and not S[e.id] and e.kind~='contra' then side[#side+1]=e end end
 -- побочные: сначала те, что задевают уже взятых в историю лиц, потом по весу
 local cast={} for id in pairs(S) do local e=E[id] if e.who then cast[e.who]=true end if e.whom then cast[e.whom]=true end end
 local function near(e) return (e.who and cast[e.who]) or (e.whom and cast[e.whom]) end
 table.sort(side,function(a,b) local na,nb=near(a) and 1 or 0,near(b) and 1 or 0 if na~=nb then return na>nb end
  if wt[a.id]~=wt[b.id] then return wt[a.id]>wt[b.id] end return a.id<b.id end)
 local function count(set) local n=0 for id in pairs(set) do if wt[id]>0 then n=n+1 end end return n end
 local k=1
 -- v1: побочные добираются только если задевают уже взятых в историю лиц (не «чужие» линии ради счёта):
 -- короткая цельная книга лучше длинной с вставными новеллами (ревью Codex к Composer v0).
 while count(S)<MIN*2 and side[k] and (not v1 or near(side[k])) do if wt[side[k].id]>0 then ancestors(W,side[k].id,S) end k=k+1 end

 -- выбрасываем рутину и нулевой вес (переходы), оставляя причинные связи «насквозь»
 local ids={}
 for id in pairs(S) do if wt[id]>0 then ids[#ids+1]=id end end
 table.sort(ids)
 local inS={} for _,id in ipairs(ids) do inS[id]=true end
 -- причины события внутри истории: прямые, а через выброшенные (рутина) — их ближайшие причины
 local function causesIn(id,seen)
  seen=seen or {}
  local out={}
  for _,c in ipairs(E[id].cause or {}) do
   if not seen[c] then seen[c]=true
    if inS[c] then out[#out+1]=c else for _,x in ipairs(causesIn(c,seen)) do out[#out+1]=x end end
   end
  end
  return out
 end

 -- 4) сжатие в карточки
 local cards,cardOf={},{}
 local setup -- все события завязки — в одну карточку «Завязка» (первая)
 for _,id in ipairs(ids) do
  local e=E[id]
  local into
  if e.kind=='contra' then
   setup=setup or {ev={},w=0,heavy=0} into=setup
   if not setup.added then setup.added=true table.insert(cards,1,setup) end
  else
   for _,c in ipairs(causesIn(id)) do
    local cc=cardOf[c]
    if cc and cc~=setup and E[c].who and E[c].who==e.who and e.t-E[c].t<=GAP and #cc.ev<6 and not (wt[id]>=8 and cc.heavy>0) then into=cc break end
   end
   if not into then into={ev={},w=0,heavy=0} cards[#cards+1]=into end
  end
  into.ev[#into.ev+1]=id cardOf[id]=into
  into.w=math.max(into.w,wt[id])
  if wt[id]>=8 then into.heavy=into.heavy+1 end
 end

 -- связи карточек
 local function link()
  for _,c in ipairs(cards) do c.from={} end
  for _,c in ipairs(cards) do
   local seen={}
   for _,id in ipairs(c.ev) do for _,x in ipairs(causesIn(id)) do
    local cc=cardOf[x] if cc and cc~=c and not seen[cc] then seen[cc]=true c.from[#c.from+1]=cc end
   end end
  end
 end
 link()

 -- 4б) лёгкие карточки (вес ≤ 2: спрятал вещь, спросил, услышал) не стоят отдельной карточки —
 -- вкладываем их в первую карточку, которая от них зависит (станут её контекстом).
 local changed=true
 while changed do
  changed=false
  for i,c in ipairs(cards) do
   if c~=setup and c.w<=2 then
    local dep
    for _,d in ipairs(cards) do for _,f in ipairs(d.from) do if f==c and not dep then dep=d end end end
    if dep then
     for _,id in ipairs(c.ev) do table.insert(dep.ev,1,id) cardOf[id]=dep end
     table.sort(dep.ev)
     table.remove(cards,i) link() changed=true break
    end
   end
  end
 end

 -- 5) экономия: убрать лёгкие листья (от них никто не зависит), пока карточек больше MAX
 local function dependents(c) local n=0 for _,d in ipairs(cards) do for _,f in ipairs(d.from) do if f==c then n=n+1 end end end return n end
 while #cards>MAX do
  local worst,wi
  for i,c in ipairs(cards) do
   if c~=setup and i<#cards and dependents(c)==0 and (not worst or c.w<worst.w) then worst,wi=c,i end
  end
  if not worst then break end
  table.remove(cards,wi)
  for _,id in ipairs(worst.ev) do cardOf[id]=nil inS[id]=nil end
  link()
 end
 -- всё ещё много: склеить соседние карточки одного лица
 local i=2
 while #cards>MAX and i<=#cards do
  local a,b=cards[i-1],cards[i]
  if a~=setup and E[a.ev[1]].who==E[b.ev[1]].who then
   for _,id in ipairs(b.ev) do a.ev[#a.ev+1]=id cardOf[id]=a end
   a.w=math.max(a.w,b.w) table.remove(cards,i) link()
  else i=i+1 end
 end

 -- порядок карточек: по такту ключевого события (завязка первая)
 for _,c in ipairs(cards) do
  local key=c.ev[1]
  for _,id in ipairs(c.ev) do if wt[id]>wt[key] then key=id end end
  c.key=key c.t=E[key].t
  if c==setup then c.t=-1 end
 end
 table.sort(cards,function(a,b) if a.t~=b.t then return a.t<b.t end return a.key<b.key end)
 for n,c in ipairs(cards) do c.n=n end

 -- 6) текст карточек
 local out={}
 for n,c in ipairs(cards) do
  local key=E[c.key]
  local text
  if c==setup then
   -- завязка: замысел злодея и цель героя — первыми, остальное по порядку (не больше 3 строк)
   local lines={}
   for _,id in ipairs(c.ev) do if has(E[id],V) or has(E[id],H) then lines[#lines+1]=E[id].text end end
   for _,id in ipairs(c.ev) do if #lines<3 and not (has(E[id],V) or has(E[id],H)) then lines[#lines+1]=E[id].text end end
   text=table.concat(lines,' ')
  else
   local ctx
   for _,id in ipairs(c.ev) do if id<c.key and wt[id]>=2 then ctx=id end end
   text=(ctx and (E[ctx].text..' ') or '')..key.text
   local nt=key.note
   if nt and (nt:find('^ложь') or nt:find('^яд') or nt:find('^на деле') or nt:find('подложное')) then text=text..' ('..nt..')' end
  end
  local tags={} for _,id in ipairs(c.ev) do for _,t in ipairs(E[id].tags) do tags[t]=true end end
  local ty='событие' for _,t in ipairs(TYPEORD) do if tags[t] then ty=t break end end
  local who=key.who and W.agents[key.who]
  if key.kind=='goal' and who then
   -- Итог главной цели: своими руками или «сбылось» чужими (ревью Codex 3.3: желание ≠ заслуга).
   local own=false
   for _,cid in ipairs(key.cause or {}) do local ce=E[cid] if ce and ce.kind~='contra' and ce.who==who.id then own=true end end
   local gt=key.text:match('— (.*)%.$') or ''
   if key.text:find('достигнута',1,true) then
    text=own and (who.name..' '..U.g(who,'добился','добилась')..' своего («'..gt..'»).') or ('Желание '..U.decl(who.name,who.sex,'g')..' («'..gt..'») сбылось, но не '..U.g(who,'его','её')..' руками.')
   elseif key.text:find('провалена',1,true) then text=who.name..' '..U.g(who,'проиграл','проиграла')..': «'..gt..'» уже не выйдет.'
   else text='Для '..U.decl(who.name,who.sex,'g')..' всё потеряло смысл: '..gt..'.' end
  end
  local title=TITLE[key.kind] or key.kind
  if key.kind=='death' and key.who then title='Смерть: '..W.agents[key.who].name
  elseif key.kind=='goal' then title=(key.text:find('достигнута',1,true) and 'Победа' or 'Поражение')..(who and (': '..who.name) or '') end
  local from={} for _,f in ipairs(c.from) do from[#from+1]=f.n end table.sort(from)
  local evs={} for _,id in ipairs(c.ev) do evs[#evs+1]=id end table.sort(evs)
  out[n]={n=n,title=title,type=ty,text=text,eventIds=evs,causeCards=from,weight=c.w,t=math.max(0,c.t),kind=key.kind,key=c.key,
   who=key.who,whom=key.whom}
 end

 -- акты: v0 — первая четверть, середина, последняя четверть карточек.
 local N=#out
 local a1=math.max(1,math.floor(N*.25+.5)) local a2=math.max(a1+1,math.floor(N*.75+.5))
 if v1 and N>=4 then
  -- v1 (E4.7): акты по поворотам центрального конфликта.
  -- Конец акта 1 — линии героя и злодея впервые сошлись: карточка, где есть оба, или карточка
  -- одного из них, выросшая (по причинам) из поступка другого.
  -- Акт 3 — кульминация и развязка: начинается за две карточки до ПОСЛЕДНЕЙ развязки главной пары
  -- (закрылась главная цель героя или злодея, в т.ч. новая — месть; один из них погиб или схвачен).
  -- Первая развязка часто рано (сестра умерла в середине книги), а дальше идёт новая линия — месть.
  -- Нет поворота — остаётся деление по счёту.
  local function touch(c)
   local hh,vv=false,false
   for _,id in ipairs(c.eventIds) do local e=E[id] if has(e,H) then hh=true end if has(e,V) then vv=true end end
   if hh and vv then return true end
   if not (hh or vv) then return false end
   local anc={} for _,id in ipairs(c.eventIds) do ancestors(W,id,anc) end
   for id in pairs(anc) do local e=E[id] if e.kind~='contra' and ((hh and e.who==V.id) or (vv and e.who==H.id)) then return true end end
   return false
  end
  local function closes(c)
   local e=E[c.eventIds[#c.eventIds]]
   for _,id in ipairs(c.eventIds) do local x=E[id]
    if (x.kind=='goal' and x.tags[1]=='финал' and (x.who==H.id or x.who==V.id)) or
       ((x.kind=='death' or x.kind=='arrest') and ((x.who==H.id or x.who==V.id) and x.kind=='death' or (x.whom==H.id or x.whom==V.id) and x.kind=='arrest')) then return true end
   end
   return false
  end
  local t1,t2
  for _,c in ipairs(out) do if c.n>1 then
   if not t1 and touch(c) then t1=c.n end
   if closes(c) then t2=c.n end
  end end
  if t1 then a1=math.max(2,math.min(t1,N-2)) end
  if t2 then a2=math.max(a1+1,math.min(t2-3,N-1)) end
 end
 for _,c in ipairs(out) do c.act=(c.n<=a1) and 1 or (c.n<=a2 and 2 or 3) end

 -- синопсис: абзац на акт, связки по причинам
 local CAUSE={'Поэтому','Из-за этого','В ответ','Тогда'}
 local NOCAUSE={'Тем временем','А','Между тем','В это же время'}
 local syn={'','',''}
 local ci,ni=0,0
 for _,c in ipairs(out) do
  local prev=out[c.n-1]
  local linked=false
  if prev and prev.kind~='contra' then for _,f in ipairs(c.causeCards) do if f==prev.n then linked=true end end end
  local s=c.text
  if prev and prev.act==c.act then
   local w
   if linked then ci=ci+1 w=CAUSE[(ci-1)%#CAUSE+1] else ni=ni+1 w=NOCAUSE[(ni-1)%#NOCAUSE+1] end
   -- после связки первое слово с маленькой буквы, если это не имя («А стража схватила…», но «А Ласло…»)
   local first=s:match('^(%S+)')
   local isName=false for _,a in ipairs(W.agents) do if first and first:find(a.name,1,true)==1 then isName=true end end
   if not isName and first then
    local b=first:byte(1)
    if b==0xD0 or b==0xD1 then local lo={['А']='а',['Б']='б',['В']='в',['Г']='г',['Д']='д',['Е']='е',['Ж']='ж',['З']='з',['И']='и',['К']='к',['Л']='л',['М']='м',['Н']='н',['О']='о',['П']='п',['Р']='р',['С']='с',['Т']='т',['У']='у',['Ф']='ф',['Х']='х',['Ц']='ц',['Ч']='ч',['Ш']='ш',['Э']='э',['Ю']='ю',['Я']='я'}
     local ch=s:sub(1,2) if lo[ch] then s=lo[ch]..s:sub(3) end end
   end
   s=w..' '..s
  end
  syn[c.act]=syn[c.act]..(syn[c.act]~='' and ' ' or '')..s
 end

 local book={seed=W.seed,premise=W.premise and W.premise.answers,cards=out,synopsis=syn,
  hero=H.name,villain=V.name,storyEvents=#ids}
 book.metrics=M.metrics(W,book)
 return book
end

--------------------------------------------------------------------------------
-- Метрики книги (8 свойств PV, автоматические приближения; литературу глазами они не заменяют).
-- Вход: мир, книга. Выход: таблица долей 0..1 (кроме n). Те же формулы считает tools/e4/compare.py
-- для книг E3 (по карточкам и связям), чтобы сравнение было на равных.
--------------------------------------------------------------------------------
function M.metrics(W,book)
 local C=book.cards local N=#C
 local m={n=N}
 local linked,nonleaf,surpr,prog=0,0,0,0
 local dep={}
 for _,c in ipairs(C) do for _,f in ipairs(c.causeCards) do dep[f]=true end end
 for _,c in ipairs(C) do
  if c.n>1 and #c.causeCards>0 then linked=linked+1 end
  if dep[c.n] or c.n==N then nonleaf=nonleaf+1 end
  if c.type=='предательство' or c.type=='обман' then surpr=surpr+1 end
  if (KW[c.kind] or 1)>=4 then prog=prog+1 end
 end
 m.causal=N>1 and linked/(N-1) or 0          -- причинность: доля карточек (кроме первой) с причиной в книге
 m.economy=N>0 and nonleaf/N or 0            -- экономность: доля карточек, от которых что-то зависит
 m.surprise=N>0 and surpr/N or 0             -- неожиданность: доля карточек с обманом/предательством
 m.progress=N>0 and prog/N or 0              -- прогрессия: доля карточек, меняющих положение (вес вида ≥ 4)
 -- эскалация: средний вес карточек третьего акта против первого (1 — растёт, 0 — падает)
 local s1,n1,s3,n3=0,0,0,0
 for _,c in ipairs(C) do if c.kind~='contra' then if c.act==1 then s1=s1+c.weight n1=n1+1 elseif c.act==3 then s3=s3+c.weight n3=n3+1 end end end
 m.escalation=(n1>0 and n3>0 and s3/n3>s1/n1) and 1 or 0
 -- связность: доля лиц первой половины книги, которые возвращаются во второй
 local first,second={}, {}
 for _,c in ipairs(C) do
  local set=c.n<=N/2 and first or second
  for _,id in ipairs(c.eventIds) do local e=W.events[id] if e.who then set[e.who]=true end if e.whom then set[e.whom]=true end end
 end
 local a,b=0,0 for x in pairs(first) do a=a+1 if second[x] then b=b+1 end end
 m.coherence=a>0 and b/a or 0
 -- завершённость: главные цели героя и злодея закрыты (успех/провал/потеря смысла) или лицо выбыло
 local done=0
 for _,r in ipairs({'hero','villain'}) do
  local x=W.byRole[r] local g for _,y in ipairs(x.goals) do if y.main then g=y end end
  if (g and g.status) or not x.alive or x.jailed then done=done+1 end
 end
 m.closure=done/2
 -- E4.5 · метрики связи героя с историей (ревью Codex, PV 2026-12-15). Считаются по карточкам,
 -- кроме первой (завязки). Влияние ≠ успех: герой может проиграть, но изменить ход событий.
 local H=W.byRole.hero
 local hg for _,y in ipairs(H.goals) do if y.main then hg=y end end
 local hit=hg and hg.item and W.items[hg.item]
 local stem=hit and hit.nom:match('^(%S+)')
 local own={}  -- события, совершённые героем (не завязка)
 for _,e in ipairs(W.events) do if e.who==H.id and e.kind~='contra' then own[e.id]=true end end
 local part,agency,rel,spine,cnt=0,0,0,0,0
 for _,c in ipairs(C) do if c.n>1 then
  cnt=cnt+1
  local mine,anc,involve,item={}, {},false,false
  for _,id in ipairs(c.eventIds) do mine[id]=true local e=W.events[id]
   if has(e,H) then involve=true end
   if stem and e.text:find(stem,1,true) then item=true end
   ancestors(W,id,anc) end
  -- участие: герой — действующее лицо или адресат хотя бы одного события карточки
  if involve then part=part+1 end
  -- влияние: среди причин карточки (не её собственных событий) есть поступок героя
  local ag=false for id in pairs(anc) do if own[id] and not mine[id] then ag=true break end end
  if ag then agency=agency+1 end
  -- вес замысла: карточка о герое, о предмете его цели или растёт из строки связи судеб (W.linkEv)
  if involve or item or (W.linkEv and anc[W.linkEv]) then rel=rel+1 end
  -- сквозная причинность: причина карточки — другая карточка, а не только завязка (№1)
  local sp=false for _,f in ipairs(c.causeCards) do if f~=1 then sp=true end end
  if sp then spine=spine+1 end
 end end
 m.hero=cnt>0 and part/cnt or 0
 m.agency=cnt>0 and agency/cnt or 0
 m.relevance=cnt>0 and rel/cnt or 0
 m.spine=cnt>0 and spine/cnt or 0
 -- E4.6 окупаемость (Payoff): доля строк завязки (карточка №1), чьё «ружьё стреляет» — лица этой
 -- строки действуют в последующих карточках (строка часов — её событие есть в книге). Только
 -- «предок по причинам» не годится: все цели растут из завязки, и метрика была бы всегда 1.
 local setupIds=C[1] and C[1].kind=='contra' and C[1].eventIds or {}
 local acting,kinds={}, {}
 for _,c in ipairs(C) do if c.n>1 then for _,id in ipairs(c.eventIds) do local e=W.events[id]
  if e.who then acting[e.who]=true end if e.whom then acting[e.whom]=true end
  for _,x in ipairs(e.cause or {}) do kinds[x]=true end end end end
 local paid=0
 for _,id in ipairs(setupIds) do local e=W.events[id]
  if (e.who and acting[e.who] and (not e.whom or acting[e.whom])) or (not e.who and kinds[id]) then paid=paid+1 end end
 m.payoff=#setupIds>0 and paid/#setupIds or 0
 -- E4.6 сжатость (Compression): история укладывается в 10–16 карточек и почти без тупиков.
 m.compression=((N>=10 and N<=16) and 1 or (N>=8 and N<=18) and .6 or .3)*(.5+.5*m.economy)
 return m
end

-- Структурная подпись книги: последовательность видов ключевых событий, имена стёрты (для сравнения
-- уникальности: одинаковый граф с другой вещью — та же история, PV 2026-12-15).
function M.signature(book)
 local s={} for _,c in ipairs(book.cards) do s[#s+1]=c.kind end return s
end

return M
