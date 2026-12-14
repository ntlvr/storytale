-- Синопсис постфактум (№49): читает только готовую историю, в симуляцию не вмешивается.
-- Вход: v после e3result.project. Выход: v.syn[1..3] (абзац на акт), v.fragments
-- (предложение, ids — сцены-источники, facts — использованные версии фактов), c.syn у карточек.
-- Вариации привязаны к зерну и id узла. Стиль (args[9]) влияет только на подачу: ≥ 35 —
-- связки по причинным рёбрам («Узнав об этом, …»), ≥ 65 — соседние сцены в одно предложение.
-- Местоимения вместо повторённого имени, строчная после тире, сцены потерь, без повторов —
-- при любом Стиле (этап 7 плана PV, «текст»). Падежи и род — sim/e3words.lua.
-- Вызывается из sim/e3result.lua. Замороженная версия для E3.0 — sim/e3v0text.lua.
local M={}
local W=require 'sim.e3words'   -- падежи, местоимения, строчная после тире
local function variant(v,n,items)
 local seed=((v.args[2]+n.id*7919)*48271)%2147483647
 return items[1+math.floor((seed*69621%2147483647)/2147483647*#items)]
end
local function eligible(v,n)
 if not n.card or n.status~='lived' then return false end
 for _,id in ipairs(n.reads) do
  local f=v.history[id]
  if not f or f.tick>=n.tick or v.nodes[f.source].status=='alternative' then return false end
 end
 return true
end
local function selectScenes(v,act)
 local candidates={}
 for _,id in ipairs(v.lived) do
  local n=v.nodes[id]
  -- В синопсис идут только карточки рукописи (отбор e3result.pick); остальные прожитые
  -- сцены есть в графе, но пересказываются через свои карточки-следствия.
  if n.act==act and n.card then
   assert(eligible(v,n),'E3 missing narrative cause')
   local required=n.choice or n.turn or n.kind=='final'
   -- n.fate — сцена судьбы (sim/e3fates.lua): без неё кода финала («друг, продавший героя…»)
  -- повисает в синопсисе, поэтому она почти обязательна.
  local rank=required and 100 or n.fate and 97 or v.lossNodes[n.id] and 96 or n.kind=='payoff' and 95 or n.paid and 90 or n.mistaken and 85
      or n.coin and 80 or n.conflict and n.route and 75 or n.route and 50 or 0
   candidates[#candidates+1]={n=n,rank=rank}
  end
 end
 table.sort(candidates,function(a,b)
  if a.rank==b.rank then return a.n.tick<b.n.tick end
  return a.rank>b.rank
 end)
 local used={}
 for i,x in ipairs(candidates) do
  if i<=2 or (x.rank>0 and i<=4) then used[#used+1]=x.n end
 end
 -- Don't mention a workaround in isolation. Keep its obstacle or
 -- omit the optional workaround if the paragraph is already full.
 local included={}
 for _,n in ipairs(used) do included[n.id]=true end
 for i=#used,1,-1 do
  local n=used[i]
  if n.kind=='bypass' and n.reads[1] then
   local cause=v.nodes[v.history[n.reads[1]].source]
   if not included[cause.id] and cause.act==act and cause.card then
    -- Сцена потери (рана, гибель спутника) не выпадает: ради неё абзац может стать длиннее.
    if #used<4 or v.lossNodes[n.id] then used[#used+1]=cause else table.remove(used,i) end
   end
  end
 end
 table.sort(used,function(a,b) return a.tick<b.tick end)
 -- Весть о шаге противника сразу после самого шага повторяет его другими словами
 -- («Гроннак убивает вождей. С гор доносят, что Гроннак убил…») — такая весть не нужна.
 for i=#used,2,-1 do
  local n=used[i]
  if n.kind=='reaction' and used[i-1].turn then table.remove(used,i) end
 end
 return used
end
-- Подлежащее сцены: 'hero' или 'enemy', если текст начинается с имени (только тогда к нему
-- можно безопасно приставить связку или заменить имя местоимением), иначе nil.
local function subject(v,n)
 if n.body:sub(1,#v.hero)==v.hero then return 'hero' end
 if v.enemy and n.body:sub(1,#v.enemy)==v.enemy then return 'enemy' end
end
local function names(v) return {v.hero,v.enemy} end

-- Причинная связь двух соседних сцен синопсиса: ребро b ← a (b читает факт a). Возвращает
-- ребро или nil. Связки берутся из типа и подписи ребра, а не придумываются (№49).
local function link(v,a,b)
 for _,e in ipairs(v.edges) do
  if e.from==a.id and e.to==b.id and e.active~=false and e.layer~='intent' then return e end
 end
end
-- Связка по ребру: подпись → оборот в начале предложения (деепричастие или наречие).
local BY_LABEL={['заметил след']={'Заметив след, ','Почуяв погоню, '},
 ['реакция на след']={'Узнав об этом, ','Услышав об этом, '},
 ['после неудачи']={'Не сдаваясь, ','После неудачи '},
 ['знает о погоне']={'Узнав о погоне, '}}

-- Соединить две сцены в одно предложение. Только грамматически надёжные случаи:
--   Стиль ≥ 35: поступок и преграда, которую он вызвал («…, но на развилке…»), преграда и её
--               обход («… — по мху…»); после запятой и тире — строчная (кроме имён);
--   Стиль ≥ 65: ещё и два поступка одного подлежащего («… и …»).
local function combine(v,a,b)
 if not b or b.turn or b.kind=='final' or b.mistaken then return end
 -- Не больше одного «но» в предложении и не после рояля (там уже своя оговорка).
 if b.kind=='block' and link(v,a,b) and not a.coin and not a.body:find(', но ',1,true) then
  return a.body:gsub('%.$','')..', но '..W.lowerFirst(b.body,names(v))
 end
 if v.args[9]<65 then
  if b.kind=='bypass' and a.kind=='block' then
   return a.body:gsub('%.$','')..' — '..W.lowerFirst(b.body,names(v))
  end
  return
 end
 local prefix=v.hero..' '
 if a.who==b.who and a.body:sub(1,#prefix)==prefix and b.body:sub(1,#prefix)==prefix then
  return a.body:gsub('%.$','')..variant(v,b,{' и ', ', а затем '})..b.body:sub(#prefix+1)
 end
 if b.kind=='bypass' and a.kind=='block' then
  return a.body:gsub('%.$','')..' — '..W.lowerFirst(b.body,names(v))
 end
end

-- Начало предложения cur после prev (оба — первые сцены фрагментов). Вход: тексты и узлы.
-- Правила (Стиль автора влияет только на подачу, не на события):
--   то же подлежащее, что в прошлом предложении, → местоимение (он/она) вместо имени;
--   есть причинное ребро prev→cur с известной подписью → связка («Узнав об этом, …»);
--   смена героя на противника без связи → «Тем временем …» (Стиль ≥ 35).
-- Связки — только при Стиле ≥ 35; местоимения — всегда (это грамматика, а не стиль).
local function opening(v,prev,cur,body,prevSubj)
 local subj=subject(v,cur)
 if not subj then return body end
 local name=subj=='hero' and v.hero or v.enemy
 local f=W.forms(name,subj=='hero' and v.heroG or v.enemyG)
 local rest=body:sub(#name+1)
 local same=prevSubj==subj
 local styled=v.args[9]>=35
 local e=prev and link(v,prev,cur)
 local lead=styled and e and BY_LABEL[e.label] and variant(v,cur,BY_LABEL[e.label])
 if not lead and styled and prevSubj=='hero' and subj=='enemy' then
  lead=variant(v,cur,{'Тем временем ','А ',''})
 end
 if lead and lead~='' then return lead..(same and f.he or name)..rest end
 if same then return f.He..rest end
 return body
end

function M.render(v)
 v.fragments={} v.syn={}
 -- Сцены потерь (источники фактов v.cost) почти обязательны: без них финал «пиррова
 -- победа» или «трагедия» не объясняет цену (решение PV: цена названа в синопсисе).
 v.lossNodes={}
 for _,id in ipairs(v.cost or {}) do v.lossNodes[v.history[id].source]=true end
 local seen={}
 for act=1,3 do
  local seq=selectScenes(v,act)
  local paragraph={}
  local prev,prevSubj
  local j=1
  while j<=#seq do
   local n=seq[j]
   local fragment={act=act,id=n.id,ids={},facts={},body=n.body}
   local function attach(x)
    fragment.ids[#fragment.ids+1]=x.id
    for _,id in ipairs(x.reads) do fragment.facts[#fragment.facts+1]=id end
    x.sentence=#v.fragments+1
   end
   attach(n)
   -- До двух присоединений: поступок + преграда + обход (каждое — по ребру между ними).
   for _=1,2 do
    if v.args[9]<35 then break end
    local last=v.nodes[fragment.ids[#fragment.ids]]
    local joined=combine(v,{body=fragment.body,who=last.who,kind=last.kind,id=last.id,coin=last.coin},seq[j+1])
    if not joined then break end
    j=j+1 attach(seq[j]) fragment.body=joined
   end
   fragment.body=opening(v,prev,n,fragment.body,prevSubj)
   -- Повтор слово в слово (одинаковые вести или концовки) в синопсис не идёт.
   if not seen[fragment.body] then
    seen[fragment.body]=true
    v.fragments[#v.fragments+1]=fragment
    for _,id in ipairs(fragment.ids) do v.cards[v.nodes[id].card].syn=fragment.body end
    paragraph[#paragraph+1]=fragment.body
   else
    for _,id in ipairs(fragment.ids) do v.nodes[id].sentence=nil end
   end
   prevSubj=subject(v,n) prev=v.nodes[fragment.ids[#fragment.ids]]
   j=j+1
  end
  v.syn[act]=table.concat(paragraph,' ')
 end
 v.lossNodes=nil
end
return M
