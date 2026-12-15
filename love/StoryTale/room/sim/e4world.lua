-- E4 · Строительство мира: этапы 1–4 и посев противоречий (до симуляции).
--
-- Зачем: по зерну мира и жанровому пакету построить стартовое состояние, в котором
-- драматургически «плодородно»: интересы пересекаются, у кого-то компромат, кто-то в долгу.
-- Это не сюжет, а расстановка фигур перед партией (совет «Редколлегии», 15.12.2026).
--
-- Этапы (план PV 15.12.2026 + противоречия от «Редколлегии»):
--   1. карта 7×7 из гексов, местность, 10 локаций универсальных типов с именами жанра, дороги;
--   2. наполнение: 10 предметов с историей (кто сделал, кто владел, где лежит, кто знает);
--   3. герой и злодей на своих стартовых локациях, с целями;
--   4. шесть побочных персонажей на своих локациях, с целями и чертами;
--   5. противоречия: проверка и досев (общий предмет, компромат, долг, тайна, разные ценности),
--      стартовые знания и слухи в таверне.
--
-- Связи:
--   sim/e4.lua       — зовёт M.build(seed, pack) и отдаёт мир в симуляцию;
--   sim/e4fantasy.lua — пакет жанра (имена, типы, предметы, роли);
--   sim/e4util.lua   — генератор U.rng, гексы, пути;
--   sim/e4mind.lua   — читает agent.goals, agent.bel, agent.rel, agent.t;
--   sim/e4sim.lua    — читает W.locs/W.items/W.agents, пишет в них по ходу тиков.
--
-- Вход M.build: seed (число) и pack (таблица пакета). Выход: мир W —
--   W.map.cells[id] = {id, terrain, name, cost, road, loc}
--   W.locs[i]   = {id, type, nom, inn, to, cell, guards, vault, hide, danger}
--   W.items[i]  = {id, key, kind, nom, acc, gen, value, holder, loc, vault, hidden, authentic,
--                  author, content, story={...}}
--   W.agents[i] = {id, role, name, sex, title, t={...}, str, hp, gold, cell, loc, home, alive,
--                  goals={...}, bel={...}, rel={...}, seen={}}
--   W.gossip[locId] = {факты-слухи}, W.contra = {строки противоречий}, W.byRole[role] = agent.

local U=require 'sim.e4util'
local M={}

local MAXHP=3 -- здоровье: 3 = цел, 2 = ранен, 1 = тяжело ранен, 0 = мёртв
M.MAXHP=MAXHP

--------------------------------------------------------------------------------
-- Этап 1а. Местность. Вес w из пакета → случайный тип на каждую клетку.
-- Края карты чуть чаще горы/вода (рамка мира): вес гор и воды ×1,6 на краю.
--------------------------------------------------------------------------------
local function terrain(r,pack,N)
 local cells={}
 for id=1,N*N do
  local c,row=U.cr(id,N)
  local edge=(c==0 or row==0 or c==N-1 or row==N-1)
  local sum=0
  for _,t in ipairs(pack.terrain) do sum=sum+t.w*((edge and not t.cost) and 1.6 or 1) end
  local x=r.f()*sum local pick=pack.terrain[1]
  for _,t in ipairs(pack.terrain) do
   x=x-t.w*((edge and not t.cost) and 1.6 or 1)
   if x<=0 then pick=t break end
  end
  cells[id]={id=id,terrain=pick.id,name=pick.name,cost=pick.cost}
 end
 return cells
end

--------------------------------------------------------------------------------
-- Этап 1б. Локации. Ставим по списку pack.layout (+1 из pack.extra) на проходимые клетки
-- (не болото) так, чтобы между любыми двумя было ≥2 шага. Власть — ближе к центру
-- (первые попытки только среди клеток на расстоянии ≤2 от центра 25).
-- Имена жанра берём без повторов внутри типа.
--------------------------------------------------------------------------------
local function placeLocs(r,pack,map,want)
 local types={} for _,t in ipairs(pack.layout) do types[#types+1]=t end
 -- дополнительные локации (их число — от Креативности): по кругу из pack.extra со случайного места
 local k0=r.int(1,#pack.extra)
 local i=0
 while #types<want do types[#types+1]=pack.extra[(k0+i-1)%#pack.extra+1] i=i+1 end
 local used,locs,taken={}, {}, {}
 local N=map.N
 local h=math.floor(N/2)
 local centre=U.id(h,h,N)
 for i,ty in ipairs(types) do
  local cand={}
  for id=1,N*N do
   local cell=map.cells[id]
   if cell.cost and cell.terrain~='swamp' and not taken[id] then
    local ok=true
    for _,l in ipairs(locs) do if U.hexdist(l.cell,id,N)<2 then ok=false break end end
    if ok and (ty~='power' or U.hexdist(id,centre,N)<=2) then cand[#cand+1]=id end
   end
  end
  if #cand==0 then -- тесно: снимаем требование «≥2 шага» (на случай редкой гористой карты)
   for id=1,N*N do if map.cells[id].cost and not taken[id] then cand[#cand+1]=id end end
  end
  local cell=r.pick(cand)
  local def=pack.loctypes[ty]
  -- вариант имени без повторов
  local vs={} for k,v in ipairs(def.variants) do if not used[ty..k] then vs[#vs+1]=k end end
  if #vs==0 then for k in ipairs(def.variants) do vs[#vs+1]=k end end -- имена кончились: повтор
  local k=r.pick(vs) used[ty..k]=true
  local v=def.variants[k]
  locs[i]={id=i,type=ty,label=def.label,nom=v.nom,inn=v.inn,to=v.to,cell=cell,
   guards=def.guards,vault=def.vault,hide=def.hide,danger=def.danger}
  taken[cell]=true map.cells[cell].loc=i
  -- клетка локации всегда проходима за 1 такт (поселение, тропа к логову)
  map.cells[cell].cost=1
 end
 return locs
end

--------------------------------------------------------------------------------
-- Этап 1в. Связность и дороги. Если локация недостижима из места власти — прорубаем
-- перевал: идём по клеткам «как по равнине» и непроходимые на пути превращаем в холмы.
-- Затем дороги (цена 1) от места власти к рынку, таверне и жилью: по ним ходят быстрее,
-- поэтому встречи на дорогах вероятнее (перехват, преследование — совет «Редколлегии»).
--------------------------------------------------------------------------------
local function connect(map,locs,pack)
 local power=locs[1].cell
 for _,l in ipairs(locs) do
  if not U.path(map,power,l.cell) then
   local free={cells={},N=map.N} for id,c in ipairs(map.cells) do free.cells[id]={cost=1} end
   local p=U.path(free,power,l.cell)
   for _,id in ipairs(p) do
    local c=map.cells[id]
    if not c.cost then c.terrain='hills' c.name='перевал' c.cost=2 end
   end
   map._pc=nil
  end
 end
 for _,l in ipairs(locs) do
  if l.type=='trade' or l.type=='info' or l.type=='home' then
   local p=U.path(map,power,l.cell)
   for _,id in ipairs(p or {}) do map.cells[id].road=true map.cells[id].cost=1 end
   map._pc=nil
  end
 end
end

-- Первая локация данного типа (или k-я).
local function locOf(W,ty,k)
 local n=0
 for _,l in ipairs(W.locs) do if l.type==ty then n=n+1 if n==(k or 1) then return l end end end
end
M.locOf=locOf

--------------------------------------------------------------------------------
-- Этапы 3–4. Персонажи. Черты = база роли ± 0,2. Дом — локация типа роли (у двух жильцов
-- одного типа — разные, если есть). id агента = порядок: 1 герой, 2 злодей, 3 правитель, 4–8 прочие.
--------------------------------------------------------------------------------
local function mkAgent(W,r,role,homeLoc)
 local def=W.pack.roles[role]
 local nm=r.pick(def.names)
 local a={id=#W.agents+1,role=role,title=def.title,name=nm[1],sex=nm[2],
  t={},str=def.str,hp=MAXHP,gold=def.gold,home=homeLoc.id,loc=homeLoc.id,cell=homeLoc.cell,
  alive=true,goals={},bel={},rel={},seen={},asked={},log={}}
 -- Порядок ключей важен: pairs по строкам в LuaJIT 2.1 зависит от случайной соли хэша процесса,
 -- а бросок r.near расходует общий генератор — поэтому обходим по отсортированным ключам.
 for _,k in ipairs(U.keys(def.t)) do a.t[k]=r.near(def.t[k],.2) end
 W.agents[a.id]=a W.byRole[role]=a
 return a
end

-- Знание: записать агенту убеждение. ev — номер события-источника (0 — предыстория),
-- src — от кого узнал (id агента или nil — видел сам / знал всегда).
function M.know(a,key,v,t,ev,src,hidden)
 a.bel[key]={v=v,t=t or 0,ev=ev or 0,src=src,hidden=hidden}
end
-- Знание «где вещь» по правде мира (с пометкой «спрятана»).
local function knowItem(a,it)
 M.know(a,'it:'..it.id,it.holder and 'a'..it.holder or 'l'..it.loc,0,0,nil,it.hidden)
end
M.knowItem=knowItem

--------------------------------------------------------------------------------
-- Главная функция. Вход: seed, pack. Выход: мир W (см. шапку).
--------------------------------------------------------------------------------
function M.build(seed,pack,opts)
 opts=opts or {}
 local r=U.rng(seed*7919+13)
 -- Креативность автора → размер карты, число локаций, мелкие ценности (pack.creativity).
 local cre=opts.creativity or 50
 local cfg=pack.creativity(cre)
 local W={seed=seed,pack=pack,map={},locs={},items={},agents={},byRole={},byKey={},
  gossip={},contra={},events={},tick=0,N=cfg.N,creativity=cre,clock={}}
 -- Персонажи автора → число побочных лиц и их глубина (тайны прошлого, дружбы/вражды).
 W.characters=opts.characters or 50
 W.chr=pack.characters(W.characters)

 -- Этап 1. Карта.
 W.map.N=cfg.N -- сторона карты: её читают U.path/U.nbr (см. e4util)
 W.map.cells=terrain(r,pack,cfg.N)
 W.locs=placeLocs(r,pack,W.map,cfg.locs)
 connect(W.map,W.locs,pack)

 -- Этапы 3–4. Персонажи: герой, злодей, правитель + 5 побочных из 7.
 local homes={} -- сколько уже живёт в локациях типа home, чтобы раздать разные дома
 local function homeFor(ty)
  homes[ty]=(homes[ty] or 0)+1
  return locOf(W,ty,homes[ty]) or locOf(W,ty,1)
 end
 -- Замысел игрока (opts.premise, sim/e4premise.lua): обязательные условия впечатываются здесь.
 local PR=opts.premise or {}
 W.premise=opts.premise
 local vg=r.pick(pack.villainGoals)
 if PR.villain then for _,x in ipairs(pack.villainGoals) do if x.id==PR.villain then vg=x end end end
 local hero=mkAgent(W,r,'hero',homeFor('home'))
 -- Злодей ритуала живёт в опасном месте (некромант), заговорщик — при дворе (советник).
 local villain=mkAgent(W,r,'villain',vg.id=='rite' and locOf(W,'danger',2) or locOf(W,'power'))
 villain.title=vg.id=='rite' and 'некромант' or 'советник'
 local ruler=mkAgent(W,r,'ruler',locOf(W,'power'))
 local pool=U.copy(pack.sides) r.shuffle(pool)
 local sides={}
 -- Ключевые роли для цели злодея берём обязательно: без них противоречие не возникнет
 -- (заговор — казначей с ключом; ритуал — настоятельница с Чашей).
 local must=vg.id=='usurp' and 'keeper' or 'priest'
 sides[#sides+1]=must
 -- Персонажи автора → сколько побочных лиц на карте (pack.characters): 3..7 из 7 ролей.
 -- роли, которых требует замысел, — тоже обязательно (число лиц тогда может превысить норму Персонажей)
 for _,ro in ipairs(PR.roles or {}) do local has=false for _,x in ipairs(sides) do if x==ro then has=true end end if not has then sides[#sides+1]=ro end end
 for _,ro in ipairs(pool) do local has=false for _,x in ipairs(sides) do if x==ro then has=true end end if #sides<W.chr.sides and not has then sides[#sides+1]=ro end end
 table.sort(sides)
 for _,ro in ipairs(sides) do mkAgent(W,r,ro,homeFor(pack.roles[ro].home)) end

 -- Этап 2. Предметы. Владелец — роль из start.role (если такая роль есть в мире),
 -- иначе предмет лежит в локации start.place (в сокровищнице/спрятан по флагам).
 for i,d in ipairs(pack.items) do
  local it={id=i,key=d.id,kind=d.kind,g=d.g,nom=d.nom,acc=d.acc,gen=d.gen,value=d.value,
   authentic=true,maker=d.maker,story={}}
  local owner=d.start.role and W.byRole[d.start.role]
  if owner then it.holder=owner.id
  else
   -- В опасных местах прячем в первой опасной локации (не в логове злодея — то вторая).
   local l=locOf(W,d.start.place,1)
   it.loc=l.id it.vault=d.start.vault and l.vault or nil it.hidden=d.start.hide and true or nil
  end
  W.items[i]=it W.byKey[d.id]=it
 end
 -- Мелкие ценности: половина спрятана в тайниках, половина в карманах побочных.
 local pool=U.copy(pack.trinkets) r.shuffle(pool)
 for k=1,cfg.trinkets do
  local d=pool[k]
  local it={id=#W.items+1,key=d.id,kind=d.kind,g=d.g,nom=d.nom,acc=d.acc,gen=d.gen,value=d.value,authentic=true,maker=d.maker,story={}}
  local sides={} for _,a in ipairs(W.agents) do if a.role~='hero' and a.role~='villain' then sides[#sides+1]=a end end
  if r.chance(.5) then it.holder=r.pick(sides).id
  else
   local hides={} for _,l in ipairs(W.locs) do if l.hide then hides[#hides+1]=l end end
   local l=r.pick(hides) it.loc=l.id it.hidden=true
  end
  W.items[it.id]=it W.byKey[d.id]=it
 end
 local I=W.byKey

 -- Цели героя и злодея.
 local dz2=locOf(W,'danger',1) -- место ритуала: первая опасная локация (не логово злодея)
 if vg.id=='usurp' then
  villain.goals={{kind='usurp',motive='usurp',item=I.crown.id,target=ruler.id,loc=locOf(W,'power').id,text=vg.text,secret=true}}
 else
  villain.goals={{kind='rite',motive='complete_ritual',items={I.scroll.id,I.relic.id},loc=dz2.id,text=vg.text,secret=true}}
 end
 local hg=r.pick(pack.heroGoals[vg.id])
 if PR.hero then for _,x in ipairs(pack.heroGoals[vg.id]) do if x.id==PR.hero then hg=x end end end
 if hg.id=='expose' then hero.goals={{kind='expose',motive='expose_plot',target=villain.id,text=hg.text}}
 elseif hg.id=='cure' then hero.goals={{kind='place',motive='save_sister',item=I.cure.id,loc=hero.home,text=hg.text}}
 elseif hg.id=='revenge' then hero.goals={{kind='remove',motive='revenge_father',target=villain.id,text=hg.text}}
 elseif hg.id=='slay' then hero.goals={{kind='slay',motive='protect_home',text=hg.text}}
 else hero.goals={{kind='remove',motive='stop_rite',target=villain.id,text=hg.text}} end

 -- Цели побочных (по роли).
 for _,a in ipairs(W.agents) do
  local tx=pack.sideText[a.role]
  if a.role=='ruler' then a.goals={{kind='rule',text=tx}}
  elseif a.role=='keeper' then a.goals={{kind='debt',motive='pay_debt',n=12,to=nil,text=tx}}
  elseif a.role=='merchant' or a.role=='thief' or a.role=='innkeeper' then a.goals={{kind='wealth',motive='greed',n=pack.wealth[a.role],text=tx}}
  elseif a.role=='mage' then a.goals={{kind='own',motive='study',item=I.scroll.id,text=tx,public=true}}
  elseif a.role=='priest' then a.goals={{kind='place',motive='guard_relic',item=I.relic.id,loc=a.home,text=tx,public=true,keep=true}}
  elseif a.role=='exile' then a.goals={{kind='expose',motive='clear_name',target=villain.id,text=tx}} end
 end

 -- Главная цель каждого (по ней итог в сводке; реактивные и заказы — второстепенные).
 for _,a in ipairs(W.agents) do if a.goals[1] then a.goals[1].main=true end end

 -- Отношения (−1..1): по умолчанию 0; особые связи ролей задаёт посев противоречий ниже.
 for _,a in ipairs(W.agents) do for _,b in ipairs(W.agents) do if a~=b then a.rel[b.id]=0 end end end
 -- Все знают, где кто живёт, и видят предметы у себя дома / в руках.
 for _,a in ipairs(W.agents) do
  for _,b in ipairs(W.agents) do M.know(a,'pos:'..b.id,b.home,0) end
  for _,it in ipairs(W.items) do
   if it.holder==a.id then M.know(a,'it:'..it.id,'a'..a.id,0)
   elseif it.loc==a.home and not it.hidden then M.know(a,'it:'..it.id,'l'..it.loc,0) end
  end
 end

 M.contradictions(W,r)
 -- E4.4: чем связаны судьбы героя и злодея в начальном состоянии (только описание, мир не меняет).
 W.links=require('sim.e4links').analyze(W)
 return W
end

--------------------------------------------------------------------------------
-- Этап 5. Противоречия. Не сюжет, а начальные условия, где интересы гарантированно
-- сталкиваются. Каждое противоречие — строка в W.contra (её показывает просмотрщик),
-- плюс правки отношений, знаний и целей. Вызывает: M.build.
--------------------------------------------------------------------------------
function M.contradictions(W,r)
 local A=W.byRole local I=W.byKey local hero,villain,ruler=A.hero,A.villain,A.ruler
 local function say(s) W.contra[#W.contra+1]=s end
 local function rel(a,b,v) if a and b then a.rel[b.id]=v end end
 local isUsurp=U.main(villain).kind=='usurp'

 -- (а) Тайный замысел злодея и доверие двора.
 if isUsurp then
  rel(ruler,villain,.6) rel(villain,ruler,-.5)
  say(villain.name..' — доверенный советник правителя ('..ruler.name..'), но тайно метит на трон.')
  -- злодей знает, где корона и у кого ключ (служит при дворе)
  M.know(villain,'it:'..I.crown.id,'l'..I.crown.loc,0)
  if I.key.holder then M.know(villain,'it:'..I.key.id,'a'..I.key.holder,0) end
  M.know(villain,'it:'..I.seal.id,I.seal.holder and 'a'..I.seal.holder or 'l'..I.seal.loc,0)
 else
  say(villain.name..' — некромант '..W.locs[villain.home].inn..', '..U.g(villain,'ему','ей')..' нужны Свиток Пепла и Чаша Рассвета.')
  knowItem(villain,I.relic)
  -- о Свитке он знает старое: «в руинах» — это может быть уже неправдой (устаревшее знание)
  local sv=I.scroll.holder and ('a'..I.scroll.holder) or ('l'..I.scroll.loc)
  local wrong=M.locOf(W,'danger',1).id
  if r.chance(.5) and sv~='l'..wrong then sv='l'..wrong say('Злодей уверен, что Свиток лежит '..W.locs[wrong].inn..' — это устаревшие сведения.') end
  M.know(villain,'it:'..I.scroll.id,sv,0,0,nil,true)
 end

 -- (б) Компромат: письмо злодея с замыслом. Содержание — его тайная цель.
 local letter=I.letter
 letter.author=villain.id letter.content={about=villain.id,goal=U.main(villain).kind}
 letter.story[#letter.story+1]='написано рукой '..U.decl(villain.name,villain.sex,'g')..' сообщнику; выдаёт замысел «'..U.main(villain).text..'»'
 local holder=letter.holder and W.agents[letter.holder]
 if not holder then
  -- опального рыцаря нет: письмо случайно попало к купцу/трактирщику/вору вместе с товаром,
  -- и тот не знает, что держит в руках (не читал)
  local cands={} for _,ro in ipairs({'merchant','innkeeper','thief','keeper'}) do if A[ro] then cands[#cands+1]=A[ro] end end
  holder=r.pick(cands) letter.holder=holder.id letter.loc=nil
  M.know(holder,'it:'..letter.id,'a'..holder.id,0)
  letter.story[#letter.story+1]='попало к '..U.decl(holder.name,holder.sex,'d')..' среди старых бумаг; '..U.g(holder,'он','она')..' его не читал'..U.g(holder,'','а')
  say(holder.name..' ('..holder.title..') держит письмо, выдающее злодея, и не знает об этом.')
 else
  letter.story[#letter.story+1]='перехвачено: '..holder.name..' хранит его как доказательство'
  M.know(holder,'goal:'..villain.id,U.main(villain).kind,0) M.know(holder,'proof:'..villain.id,true,0)
  rel(holder,villain,-.8) rel(ruler,holder,-.5)
  say(holder.name..' держит письмо, выдающее злодея, но правитель изгнал '..U.g(holder,'его','её')..' и не поверит на слово.')
 end

 -- (в) Долг и двойная верность.
 if A.keeper then
  local k=A.keeper
  local cred=isUsurp and villain or (A.merchant or villain)
  if W.premise and W.premise.creditor=='villain' then cred=villain end -- замысел: должен именно злодею
  k.goals[1].to=cred.id
  M.know(k,'debt:'..k.id,cred.id,0) M.know(cred,'debt:'..k.id,cred.id,0)
  rel(ruler,k,.5) rel(k,ruler,.5)
  -- верный казначей ключ не продаёт (отдаст только под давлением или украдут)
  if k.t.loyalty>=.6 then k.hold={[I.key.id]=true} end
  say(k.name..' ('..k.title..', ключ от сокровищницы) должен 12 монет: '..cred.name..' может этим давить.')
 end

 -- (г) Один предмет нужен нескольким. Считаем по целям; если общего нет — досеваем.
 local want={}
 local function addw(it,a) want[it]=want[it] or {} want[it][#want[it]+1]=a end
 for _,a in ipairs(W.agents) do for _,g in ipairs(a.goals) do
  if g.item then addw(g.item,a) end
  if g.items then for _,x in ipairs(g.items) do addw(x,a) end end
 end end
 local shared=0
 for _,it in ipairs(U.keys(want)) do local as=want[it] if #as>=2 then
  shared=shared+1
  local names={} for _,a in ipairs(as) do names[#names+1]=a.name end
  say(W.items[it].nom..' '..U.gi(W.items[it],'нужен','нужна','нужно')..' сразу нескольким: '..table.concat(names,', ')..'.')
 end end
 if shared==0 then
  -- Купец/вор/трактирщик получает «заказ»: найти главный предмет злодея для заезжего коллекционера.
  local it=isUsurp and I.crown or I.relic
  local who=A.merchant or A.thief or A.innkeeper
  if who then
   table.insert(who.goals,1,{kind='own',motive='commission',item=it.id,text='добыть '..it.acc..' для заезжего коллекционера (400 монет)',public=false})
   knowItem(who,it)
   say(who.name..' получил'..U.g(who,'','а')..' тайный заказ на '..it.acc..' — тот же предмет нужен злодею.')
  end
 end

 -- (д) Несовместимые ценности: маг (знание любой ценой) и настоятельница (святыни не трогать).
 if A.mage and A.priest then rel(A.mage,A.priest,-.3) rel(A.priest,A.mage,-.4)
  say(A.mage.name..' и '..A.priest.name..' давно в ссоре: маг считает святыни «просто артефактами».') end
 -- Связь судеб из замысла (E4.4, см. applyLink ниже): при trade и path (переворот) Эликсир у мага не лежит.
 local LK=(W.premise or {}).link
 if A.mage and LK~='trade' and LK~='path' then
  -- Маг меняет Эликсир только на Свиток: путь героя (если ему нужен эликсир) идёт через Свиток.
  say(A.mage.name..' отдаст Эликсир живой воды только в обмен на Свиток Пепла.')
  A.mage.hold=A.mage.hold or {} A.mage.hold[I.cure.id]=true
  A.mage.holdFor={[I.cure.id]=I.scroll.id}
  M.know(hero,'it:'..I.cure.id,'a'..A.mage.id,0)
 end
 M.applyLink(W,r,LK,say)

 -- (д2) Чудовище (блок 5): сила мира в опасном месте. Для ритуала логово — там, где спрятан Свиток
 -- (некроманту придётся идти к чудовищу). Выбор — по зерну через U.roll, чтобы не сдвигать поток
 -- случайностей мира (миры старых замыслов остаются теми же).
 do
  local md=W.pack.monsters and W.pack.monsters[1+math.floor(U.roll(W.seed,'monster')*#W.pack.monsters)]
  if md then
   local lair=locOf(W,'danger',1)
   local sc=I.scroll if not isUsurp and sc and sc.loc and W.locs[sc.loc].type=='danger' then lair=W.locs[sc.loc] end
   W.monster={name=md.name,sex=md.sex,title=md.title,gen=md.gen,ins=md.ins,Title=md.Title,lair=lair.id,alive=true,hp=2,homeRaids=0,raids=0}
   -- Первый набег — через 7–11 тактов после начала (P.clocks.raid), дальше каждые 9–13 (e4sim M.raid).
   local rc=(W.pack.clocks or {}).raid or {7,11}
   W.monster.next=rc[1]+math.floor(U.roll(W.seed,'raid0')*(rc[2]-rc[1]+1))
   say(md.Title..' '..md.name..' из логова '..lair.inn..' разоряет округу: то и дело нападает на жильё.')
  end
 end

 -- (е) Завязка героя: что он знает в начале.
 local hg=hero.goals[1]
 if hg.kind=='expose' then
  M.know(hero,'goal:'..villain.id,U.main(villain).kind,0,0,nil) -- подозревает, но без улик
  -- Блок 5 (PV: «рыбачка раскрывает заговор против короля — ни мотива, ни статуса»): герой —
  -- писарь замковой канцелярии (статус: доступ ко двору, e4prose экспозиция по W.heroStake) и
  -- случайно подслушал советника. Злодей знает, что его слышали: вражда −0,5, а бесчестный
  -- (честность < 0,35) хочет заставить свидетеля замолчать — как в правиле M.react 'goal' (e4act).
  -- Мотив героя теперь личный: разоблачить, пока не убрали его самого.
  W.heroStake='overheard'
  villain.rel[hero.id]=-.5
  if villain.t.honesty<.35 then
   table.insert(villain.goals,2,{kind='remove',motive='silence_witness',target=hero.id,text='заставить '..U.decl(hero.name,hero.sex,'a')..' замолчать'})
  end
  say(hero.name..', писар'..U.g(hero,'ь','ица')..' замковой канцелярии, подслушал'..U.g(hero,'','а')..' '..U.decl(villain.name,villain.sex,'a')..', но доказательств нет; '..villain.name..' знает, что '..U.g(villain,'его','её')..' слышали.')
 elseif hg.kind=='remove' and hg.motive=='revenge_father' then
  -- Месть: злодей погубил отца героя (факт мира до 1-го такта). Герой знает убийцу — может донести
  -- (правитель поверит, если доверяет) или драться: вражда −1 открывает бой насмерть (e4mind solveRemoved).
  hero.rel[villain.id]=-1
  M.know(hero,'killer:'..villain.id,hero.id,0)
  M.know(hero,'goal:'..villain.id,U.main(villain).kind,0)
  W.heroStake='father'
  say(villain.name..' погубил'..U.g(villain,'','а')..' отца '..U.decl(hero.name,hero.sex,'g')..', и '..hero.name..' поклял'..U.g(hero,'ся','ась')..' отомстить.')
 elseif hg.kind=='slay' then
  local sw=I.sword
  if isUsurp then
   -- Меч хранится в королевской сокровищнице — там же, где корона: путь героя пересекает заговор.
   local pw=locOf(W,'power') sw.holder=nil sw.loc=pw.id sw.vault=true sw.hidden=nil
   if I.key then knowItem(hero,I.key) end
  end
  knowItem(hero,sw)
  W.heroStake='home'
  W.swordAt=sw.vault and 'хранился в королевской сокровищнице' or ('был спрятан '..W.locs[sw.loc].inn) -- для экспозиции e4prose
  -- Связь судеб для защитника дома (вопрос замысла link, ревью Codex: «герой и злодей в разных книгах»):
  -- sword — общий ресурс: Меч нужен и злодею (коронации — e4mind goalStep usurp, e4act ACT.crown;
  --         ритуалу — в g.items, e4act ACT.rite). Кто первым добудет меч, тот лишит другого цели.
  -- woke  — виновник: чудовище разбудил советник; пока оно живо, стража замка в разъездах по деревням
  --         (у места власти guards=false: переворот легче), победа над чудовищем возвращает стражу (ACT.slay).
  local LK2=(W.premise or {}).link
  local vg2=U.main(villain)
  if LK2=='sword' then
   if isUsurp then vg2.sword=sw.id else vg2.items[#vg2.items+1]=sw.id end
   knowItem(villain,sw)
   W.link='sword'
   say('Меч Рассвета нужен и '..U.decl(villain.name,villain.sex,'d')..': '..(isUsurp and 'без него коронацию не признают' or 'им открывают врата мёртвых')..'.')
  elseif LK2=='woke' and isUsurp then
   local pw=locOf(W,'power') pw.guards=false W.guardsAway=pw.id
   W.monster.wokeBy=villain.id
   W.link='woke'
   hero.rel[villain.id]=-.6
   M.know(hero,'goal:'..villain.id,'usurp',0)
   say(villain.name..' разбудил'..U.g(villain,'','а')..' '..W.monster.gen..', чтобы стража ушла из замка защищать деревни.')
  end
  say('Ранить '..W.monster.gen..' '..W.monster.name..' можно только Мечом Рассвета; меч '..(sw.vault and 'хранится в королевской сокровищнице' or ('спрятан '..W.locs[sw.loc].inn))..'.')
 elseif hg.kind=='remove' then
  -- Блок 5: герой — сторож старого кладбища, где некромант разрывает могилы (личная связь и статус).
  W.heroStake='graves'
  -- знает, кто враг и где его логово, но в лоб не одолеть (сила равна) — нужен Меч или союз
  hero.rel[villain.id]=-.7
  M.know(hero,'goal:'..villain.id,U.main(villain).kind,0)
  -- Пока злодея не одолеть — стеречь Чашу там, где она хранится (убежище).
  local ref=locOf(W,'refuge')
  table.insert(hero.goals,1,{kind='guard',motive='protect',item=I.relic.id,loc=ref.id,until_=villain.id,react=true,text='стеречь Чашу Рассвета '..ref.inn})
  knowItem(hero,I.relic)
  say(hero.name..' знает, что '..villain.name..' затевает недоброе, но в одиночку '..U.g(villain,'его','её')..' не одолеть.')
 end

 -- (и) Глубина лиц (навык Персонажи, pack.characters → W.chr): тайны прошлого и личные связи.
 -- Тайна: у побочного X есть давний грех; знает о нём другой побочный Y. Y может этим давить
 -- (e4mind M.leverage → 'знает тайну прошлого'), X — бояться Y. Связи: пары побочных с
 -- отношением +0,6 (дружба: охотнее верят, дают в долг) или −0,6 (вражда: охотнее доносят).
 local side={} for _,a in ipairs(W.agents) do if a.role~='hero' and a.role~='villain' and a.role~='ruler' then side[#side+1]=a end end
 for k=1,W.chr.secrets do
  if #side<2 then break end
  local x=side[r.int(1,#side)] local y
  repeat y=side[r.int(1,#side)] until y~=x
  if not x.secret then
   x.secret=r.pick(W.pack.secrets)
   M.know(y,'secret:'..x.id,x.secret,0)
   rel(y,x,-.2)
   say(y.name..' знает тайну '..U.decl(x.name,x.sex,'g')..': '..x.secret..'.')
  end
 end
 -- Наперсник злодея (Персонажи ≥ 30): самый бесчестный из побочных знает замысел и дружит со
 -- злодеем. Тот, кто охотится на злодея, может его перекупить (e4sim sellout) — двойная верность.
 local PR=W.premise or {}
 if (W.chr.confidant or PR.confidant) and #side>0 then
  local c=side[1] for _,x in ipairs(side) do if x.t.honesty<c.t.honesty then c=x end end
  rel(c,villain,.6) rel(villain,c,.5) c.accomplice=villain.id
  M.know(c,'goal:'..villain.id,U.main(villain).kind,0)
  say(c.name..' ('..c.title..') — '..U.g(c,'наперсник','наперсница')..' '..U.decl(villain.name,villain.sex,'g')..' и знает '..U.g(villain,'его','её')..' замысел.')
 end
 -- Связи берутся между всеми, кроме правителя: герой и злодей тоже могут с кем-то дружить/враждовать.
 local tie={} for _,a in ipairs(W.agents) do if a.role~='ruler' then tie[#tie+1]=a end end
 for k=1,W.chr.ties do
  if #side<2 then break end
  local x=tie[r.int(1,#tie)] local y
  repeat y=tie[r.int(1,#tie)] until y~=x
  local v=r.chance(.5) and .6 or -.6
  if (x==hero and y==villain) or (x==villain and y==hero) then v=-.6 end
  rel(x,y,v) rel(y,x,v)
  say(x.name..' и '..y.name..(v>0 and ' — старые друзья.' or ' — давние враги.'))
 end
 -- Связи из замысла (поверх случайных): обязательны, их никто не перезапишет.
 for _,t in ipairs(PR.ties or {}) do
  local x,y=A[t[1]],A[t[2]]
  if x and y then rel(x,y,t[3]) rel(y,x,t[3])
   say(x.name..' и '..y.name..(t[3]>0 and ' — старые друзья.' or ' — давние враги.')) end
 end

 -- (з) Часы мира: сроки, после которых бездействие становится поражением (pack.clocks).
 local C=W.pack.clocks
 if isUsurp then W.clock.feast=r.int(C.feast[1],C.feast[2])
  say('Т.'..W.clock.feast..': праздник, где '..ruler.name..' назовёт наследника. После него переворот невозможен.')
 else W.clock.rite=r.int(C.rite[1],C.rite[2])
  say('Т.'..W.clock.rite..'–'..(W.clock.rite+W.pack.riteWindow)..': Ночь Пепла — только тогда возможен ритуал.') end
 if A.keeper then W.clock.debt=r.int(C.debt[1],C.debt[2]) say('Т.'..W.clock.debt..': срок долга казначея.') end
 if hero.goals[#hero.goals].kind=='place' and hero.goals[#hero.goals].item==I.cure.id then
  W.clock.sick=r.int(C.sick[1],C.sick[2]) say('Т.'..W.clock.sick..': без Эликсира сестра героя умрёт.') end

 -- (ж) Слухи в местах сведений: один правдивый (о замысле злодея, без доказательств),
 -- один ложный (на опального рыцаря или купца), один о спрятанном предмете (правда).
 for _,l in ipairs(W.locs) do if l.type=='info' then W.gossip[l.id]={} end end
 local inf=M.locOf(W,'info')
 local gp=W.gossip[inf.id]
 gp[#gp+1]={key='goal:'..villain.id,v=U.main(villain).kind,ev=0,truth=true,text='говорят, '..villain.name..' '..(isUsurp and 'метит на трон' or 'роется в старых могилах')}
 local scape=A.exile or A.merchant or A.thief
 if scape then
  gp[#gp+1]={key='goal:'..scape.id,v=U.main(villain).kind,ev=0,truth=false,text='говорят, '..scape.name..' '..(isUsurp and 'метит на трон' or 'балуется некромантией')}
  say('Ложный слух '..inf.inn..': будто злодей — '..scape.name..'.')
 end
 local hid
 for _,it in ipairs(W.items) do if it.hidden and not hid then hid=it end end
 if hid then gp[#gp+1]={key='it:'..hid.id,v='l'..hid.loc,ev=0,truth=true,text='говорят, '..hid.nom..' '..U.gi(hid,'спрятан','спрятана','спрятано')..' '..W.locs[hid.loc].inn} end

 -- История предметов: стартовая запись «где лежит».
 for _,it in ipairs(W.items) do
  it.story[#it.story+1]=U.gi(it,'создан','создана','создано')..': '..it.maker
  if it.holder then it.story[#it.story+1]='в начале у '..U.decl(W.agents[it.holder].name,W.agents[it.holder].sex,'g')
  else it.story[#it.story+1]='в начале '..W.locs[it.loc].inn..(it.vault and ', в сокровищнице' or '')..(it.hidden and ', спрятан' or '') end
 end
end

--------------------------------------------------------------------------------
-- E4.4 · Связь судеб героя и злодея (ответ замысла на вопрос «link», sim/e4fantasy.lua P.premise).
-- Меняет только НАЧАЛЬНОЕ состояние: кто держит Эликсир, что нужно злодею, что знает герой.
-- Что из этого выйдет, решает симуляция. Проверка: sim/e4links.lua M.analyze (e4premise M.check).
--   rival   — Эликсир нужен и злодею: переворот — подцель «добыть себе», ритуал — Эликсир в составе (сгорает).
--   trade   — Эликсир у злодея, отдаст только за свой ключевой предмет (Корону / Чашу): помочь врагу ради сестры.
--   path    — переворот: Эликсир в сокровищнице (её стережёт стража того, кто на троне);
--             ритуал: маг меняет Эликсир только на Чашу (блок мага в M.contradictions).
--   witness — злодей хочет сжечь Эликсир (сестра — свидетель); герой не знает; его успех откроет ему тайну.
-- Вход: мир, rng, вид связи (или nil), функция say (строка завязки). Вызывает: M.contradictions.
--------------------------------------------------------------------------------
function M.applyLink(W,r,LK,say)
 if not LK then return end
 local A=W.byRole local I=W.byKey local hero,villain=A.hero,A.villain
 local vg=U.main(villain) local cure=I.cure
 local isUsurp=vg.kind=='usurp'
 local hg for _,g in ipairs(hero.goals) do if g.main then hg=g end end
 local function sub(g) g.ev=nil table.insert(villain.goals,1,g) W.linkGoal=g end
 if LK=='rival' then
  if isUsurp then
   sub({kind='own',motive='save_self',item=cure.id,text='добыть Эликсир живой воды для себя: '..U.g(villain,'он','она')..' тайно болен'..U.g(villain,'','а')})
   say(villain.name..' тайно болен'..U.g(villain,'','а')..': '..U.g(villain,'ему','ей')..' самому нужен Эликсир живой воды, а он один на свете.')
  else
   vg.items[#vg.items+1]=cure.id
   say('Для ритуала '..U.decl(villain.name,villain.sex,'d')..' нужен и Эликсир живой воды — ритуал его выпьет, другого нет.')
  end
  knowItem(villain,cure)
 elseif LK=='trade' then
  local x=isUsurp and I.crown or I.relic
  cure.loc=nil cure.vault=nil cure.hidden=nil cure.holder=villain.id
  villain.hold=villain.hold or {} villain.hold[cure.id]=true
  villain.holdFor=villain.holdFor or {} villain.holdFor[cure.id]=x.id
  M.know(hero,'it:'..cure.id,'a'..villain.id,0) knowItem(hero,x)
  say(villain.name..' держит Эликсир живой воды и отдаст его только за '..x.acc..'.')
 elseif LK=='path' and isUsurp then
  local pw=M.locOf(W,'power')
  cure.holder=nil cure.loc=pw.id cure.vault=true cure.hidden=nil
  knowItem(hero,cure)
  -- Герой знает и то, что знает двор: ключ от сокровищницы — у казначея (иначе он месяцами ищет
  -- ключ наугад, E4.6: победа героя в этом варианте была 5%).
  local key=I.key
  if key then knowItem(hero,key) end
  say('Эликсир живой воды заперт в сокровищнице '..pw.inn..(key and key.holder and ' (ключ — у '..U.decl(W.agents[key.holder].name,W.agents[key.holder].sex,'g')..')' or '')..', а '..villain.name..' метит на трон.')
 elseif LK=='path' then
  -- Ритуал: Эликсир держит маг (нет мага — купец или любой побочный) и отдаст только за Чашу Рассвета.
  local x=A.mage or A.merchant
  if not x then for _,y in ipairs(W.agents) do if not x and y.role~='hero' and y.role~='villain' and y.role~='ruler' and y.role~='priest' then x=y end end end
  cure.loc=nil cure.vault=nil cure.hidden=nil cure.holder=x.id
  x.hold=x.hold or {} x.hold[cure.id]=true
  x.holdFor=x.holdFor or {} x.holdFor[cure.id]=I.relic.id
  M.know(hero,'it:'..cure.id,'a'..x.id,0) knowItem(hero,I.relic)
  say(x.name..' отдаст Эликсир живой воды только в обмен на Чашу Рассвета: без её воды эликсир мёртв, а Чаша нужна и '..U.decl(villain.name,villain.sex,'d')..'.')
 elseif LK=='witness' then
  sub({kind='own',motive='silence_witness',item=cure.id,burn=true,text='сжечь Эликсир живой воды: сестра '..U.decl(hero.name,hero.sex,'g')..' видела '..U.g(villain,'его','её')..' за тёмным делом'})
  knowItem(villain,cure)
  if hg then hg.reveals=villain.id end
  say('Сестра '..U.decl(hero.name,hero.sex,'g')..' видела '..U.decl(villain.name,villain.sex,'a')..' за тёмным делом: выздоровеет — заговорит. '..villain.name..' хочет, чтобы Эликсира живой воды не стало.')
 end
 W.link=LK W.linkText=W.contra[#W.contra] -- строка завязки о связи: e4sim M.seedContra даст ей событие
end

return M
