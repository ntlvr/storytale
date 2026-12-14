-- One incremental run. Choices consume a copy of the saved frontier; no alternate runs.
local beats=require 'sim.e3beats'
local packs=require 'sim.e3pack'
local save=require 'sim.e3save'
local result=require 'sim.e3legacyresult'
local M={}
local cast={
 {heroes={{'Сэр Эдвин','рыцарь','force'},{'Томас Грей','кузнец','group'},{'Мара Сойер','лучница','solo'}},
  villains={{'Морвен','чародейка','Обрести бессмертие','Слеза Луны','Чистая душа','Обряд бессмертия','Бессмертие обрывается вместе с последней нотой заклинания.','Морвен завершает обряд и больше не боится смерти.'},
   {'Чёрный Ульрих','узурпатор','Захватить престол','Новая армия','Заложники','Столица','Горожане отбивают столицу и освобождают заложников.','Чёрный Ульрих занимает трон.'},
   {'Гроннак','вождь','Захватить долину','Союз кланов','Русло реки','Изгнание','Река возвращается в старое русло, и кланы отступают.','Без воды последние жители покидают долину.'}},
  goal='Сорвать замысел врага',needs={'Отыскать логово','Узнать слабость','Проникнуть в крепость'},
  gun={'Печать на воске','На обрывке письма остаётся оттиск чужой печати.','Поддельный приказ','Оттиск на подложном приказе убеждает стражу открыть внутренние ворота.'},
  rescue={'Ветер с перевала','Ветер приносит прямо к ногам путника лист с планом тайного хода.'}},
 {heroes={{'Инспектор Рид','сыщик','talk'},{'Элис Уорд','репортёр','cunning'},{'Джо Кросс','частный детектив','solo'}},
  villains={{'Эленор Блэк','наследница','Завладеть наследством','Новое завещание','Пропавший наследник','Решение суда','Суд получает улики подлога и возвращает состояние законному наследнику.','Суд передаёт всё состояние Эленор Блэк.'},
   {'Банкир Хольт','банкир','Подчинить мэрию','Свой кандидат','Купленные голоса','Подмена урн','Газеты публикуют улики, и результаты выборов аннулируют.','Ставленник Хольта получает ключи от мэрии.'},
   {'Профессор Кесслер','учёный','Испытать сыворотку на городе','Подопытные','Опыт','Водопровод','По собранным уликам полиция находит сыворотку и спасает город.','Сыворотка попадает в городской водопровод.'}},
  goal='Раскрыть преступление',needs={'Найти укрытие','Добыть улику','Попасть внутрь'},
  gun={'Негатив','В конверте обнаруживается недоэкспонированный негатив.','Лицо в отражении','На проявленном снимке в витрине отражается лицо сообщника.'},
  rescue={'Забытый ключ','Из кармана случайного прохожего выпадает ключ от чёрного входа.'}}
}
local hero,vill,director='герой','злодей','режиссёр'
local function random(v)
 v.rng=v.rng*48271%2147483647
 return v.rng/2147483647
end
local function pick(v,list) return list[1+math.floor(random(v)*#list)] end
local function add(v,kind,who,title,body)
 local id=#v.nodes+1
 assert(id<=60)
 local n={id=id,kind=kind,who=who,title=title,body=body or title,act=#v.path+1,tick=#v.lived,appears=#v.lived}
 v.nodes[id]=n
 return n
end
-- Intent and hypothetical links stay visible but cannot transmit causality.
local function edge(v,a,b,kind,label,active)
 assert(a and b and a~=b)
 v.edges[#v.edges+1]={from=a,to=b,kind=kind,label=label,active=active==true,tick=#v.lived}
end
local function root(v,who,person,goal,needs)
 local actor=add(v,'actor',who,person[1])
 actor.archetype=person[2]
 local g=add(v,'goal',who,goal)
 edge(v,actor.id,g.id,'need','хочет',true)
 local plan={actor=actor.id,goal=g.id,conditions={}}
 for i,title in ipairs(needs) do
  local c=add(v,'condition',who,title)
  plan.conditions[i]=c.id
  edge(v,g.id,c.id,'need','нужно для цели',false)
 end
 return plan
end
local function tier(v,skill)
 local p=v.args
 local index=({cre=3,plot=4,char=5,dia=8,sty=9})[skill]
 local base=p[index]*.046+p[6]*.006+math.min(1,p[10]*.05)+p[11]*.04+p[12]*.15
 return math.min(8,math.max(0,math.floor(base+random(v)*2.8)))
end
local function live(v,n,skill)
 n.tick=#v.lived+1
 if n.status~='offered' then n.appears=n.tick end
 n.status='lived' n.ok=true
 n.skill=n.skill or skill n.tier=n.tier or tier(v,skill)
 n.action=n.action or n.kind..n.tick
 v.lived[n.tick]=n.id
 return n
end
local function fulfill(v,n,condition)
 local c=v.nodes[condition]
 assert(not c.source)
 c.source=n.id
 edge(v,n.id,c.id,'give',c.title,true)
end
local function offer(v)
 local act=#v.path+1
 local person=cast[v.genre].heroes[v.h]
 local pool={}
 for _,a in ipairs(packs[v.genre].hero[act]) do
  local allowed=true
  for _,f in ipairs(a[4]) do if not v.facts[f] then allowed=false end end
  if allowed then
   local weight=random(v)
   for _,tag in ipairs(a[6]) do if tag==person[3] then weight=weight+v.args[5]/100 end end
   pool[#pool+1]={a=a,w=weight}
  end
 end
 table.sort(pool,function(a,b) if a.w==b.w then return a.a[1]<b.a[1] end return a.w>b.w end)
 local width=random(v)<math.min(1,.32+v.args[3]/80+v.args[4]/400) and 3 or 2
 assert(#pool>=width)
 v.options={}
 for i=1,width do
  local a=pool[i].a
  local text=v.hero..' '..a[3]..'.'
  local n=add(v,'action',hero,a[2],text)
  n.loud=false
  for _,tag in ipairs(a[6]) do
   if tag=='force' or tag=='group' then n.loud=true end
   if tag==person[3] then n.fit=true end
  end
  n.action=a[1] n.slot=i n.status='offered' n.need=a[4] n.give=a[5]
  n.skill=({talk='dia',group='char',cunning='cre',solo='sty'})[a[6][1]] or 'plot'
  n.tier=tier(v,n.skill)
  n.target=v.good.conditions[act]
  edge(v,n.id,n.target,'give',v.nodes[n.target].title,false)
  for _,f in ipairs(n.need) do edge(v,v.facts[f],n.id,'need',f,false) end
  v.options[i]={event=n.id,id=n.action,index=i-1,name=n.title,action=n.action,label=text,skill=n.skill,tier=n.tier}
 end
end
local function snapshot(v)
 result.project(v)
 -- Each checkpoint is also a replayable timeline for presentation.
 v.timeline={}
 for i=0,#v.lived do v.timeline[i+1]={tick=i,nodes={},edges={},resolved={},event=v.lived[i]} end
 for _,n in ipairs(v.nodes) do table.insert(v.timeline[n.appears+1].nodes,n.id) end
 for i,e in ipairs(v.edges) do
  table.insert(v.timeline[e.tick+1].edges,i)
  if e.resolved then table.insert(v.timeline[e.resolved+1].resolved,i) end
 end
 v.log='{"villain":"'..v.villain..'","seed":'..v.args[2]..',"choices":"'..table.concat(v.choices)..'"}'
 v.raw=save.encode(v)
 return v
end
function M.new(args)
 local g=args[1]
 local p=cast[g]
 local v={e3=true,modern=true,genre=g,args=args,rng=args[2]%2147483646+1,choices={},path={},picks={},
  nodes={},edges={},lived={},facts={},syn={},ending='-'}
 v.h=1+math.floor(random(v)*#p.heroes)
 v.z=1+math.floor(random(v)*#p.villains)
 local h,z=p.heroes[v.h],p.villains[v.z]
 v.hero=h[1] v.enemy=z[1] v.villain=packs[g].vill[v.z][1][1][1]:match('^%w+')
 v.intro=h[1]..' против '..z[1]..'.'
 v.title=z[4]..' — '..h[1]
 v.good=root(v,hero,h,p.goal,p.needs)
 v.bad=root(v,vill,z,z[3],{z[4],z[5],z[6]})
 offer(v)
 return snapshot(v)
end
local function scene(v,kind,who,pair,skill)
 return live(v,add(v,kind,who,pair[1],pair[2]),skill)
end
local function rival(v,act)
 local p=cast[v.genre]
 local z=p.villains[v.z]
 local move=pick(v,packs[v.genre].vill[v.z][act])
 local text=z[1]..' '..move[2]..'.'
 local n=scene(v,'action',vill,{z[3+act],text},'char')
 n.action=move[1] n.trace=move[3]
 if act==2 then n.turn=true end
 edge(v,act==1 and v.bad.goal or v.bad.conditions[act-1],n.id,'need','замысел',true)
 fulfill(v,n,v.bad.conditions[act])
 return n
end
local function play(v,o)
 local act=#v.path+1
 local p=cast[v.genre]
 local a=v.nodes[o.event]
 local plot,char=v.args[4]/100,v.args[5]/100
 local talent=(plot+char+v.args[3]/100)/3
 local extras=math.min(4,math.floor(4*math.max(0,talent-.1)/.9+random(v)))
 -- Weak writers can follow a digression even when the planned beat is short.
 if extras==0 and random(v)<.22*(1-char) then extras=1 end
 a.choice=act a.others={}
 for _,opt in ipairs(v.options) do
  if opt~=o then
   v.nodes[opt.event].status='alternative'
   a.others[#a.others+1]=opt.event
  end
 end
 live(v,a)
 for _,e in ipairs(v.edges) do
  if e.to==a.id or e.from==a.id then e.active=true e.resolved=a.tick end
 end
 v.nodes[a.target].source=a.id
 for _,f in ipairs(a.give) do v.facts[f]=a.target end
 edge(v,v.good.goal,a.id,'need','цель героя',true)
 if act>1 and random(v)<char then
  edge(v,v.bad.conditions[act-1],a.id,'trace','ответ на след',true)
 end
 local threat
 if a.fit then a.motive=cast[v.genre].heroes[v.h][2] end
 if act<3 then threat=rival(v,act) end
 local solution
 local beat=beats[v.genre][act]
 local exposed=a.loud or random(v)<.12*(1-char)
 if act==2 then
  threat.directed=true
  local twist=add(v,'turn',director,'План раскрыт','Противник узнаёт о преследовании и меняет охрану.')
  twist.tick=threat.tick
  edge(v,threat.id,twist.id,'trace','след противника',true)
  edge(v,twist.id,v.good.conditions[3],'block','усиленная охрана',true)
  threat.body=threat.body:gsub('%.$','')..', а охрану убежища удваивают.'
  threat.twist=twist.id
  v.block=twist.id
 end
 if act==1 and extras>0 and random(v)<plot then
  v.gun=scene(v,'setup',hero,p.gun,'plot').id
  edge(v,a.id,v.gun,'trace','находка',true)
  extras=extras-1
 end
 if act==3 and v.gun then
  solution=scene(v,'payoff',hero,{p.gun[3],p.gun[4]},'plot')
  edge(v,v.gun,solution.id,'need',p.gun[1],true)
  edge(v,a.id,solution.id,'need',a.title,true)
  extras=math.max(0,extras-1)
 end
 if extras>=2 and exposed then
  local obstacle=scene(v,'block',vill,beat.block,'char')
  edge(v,a.id,obstacle.id,'trace','заметили след',true)
  edge(v,obstacle.id,a.target,'block','преграда',true)
  local bypass=scene(v,'bypass',hero,beat.bypass,'cre')
  edge(v,obstacle.id,bypass.id,'bypass','обход',true)
  if solution then edge(v,solution.id,bypass.id,'need',solution.title,true) end
  solution=bypass
  extras=extras-2
 end
 if extras>0 then
  local side=random(v)>char
  local n=scene(v,side and 'aside' or 'lead',side and director or hero,side and beat.aside or beat.quiet,'dia')
  if side then
   edge(v,a.id,n.id,'trace','отступление',true)
  else
   edge(v,a.id,n.id,'trace','след',true)
   if solution then edge(v,solution.id,n.id,'need',solution.title,true) end
   solution=n
  end
  extras=extras-1
 end
 if extras>0 then
  local n=scene(v,'reaction',hero,beat.lead,'sty')
  edge(v,solution and solution.id or a.id,n.id,'trace','след',true)
  solution=n
  extras=extras-1
 end
 if extras>0 and threat then
  local n=scene(v,'discovery',hero,{'След противника',threat.trace},'char')
  edge(v,threat.id,n.id,'trace','след противника',true)
  v.nextTrace=n.id
  extras=extras-1
 end
 if extras>0 then
  local n=scene(v,'decision',hero,act==3 and {'Последний шаг',v.hero..' решает действовать до рассвета.'}
     or {'Смена плана',v.hero..' меняет маршрут, чтобы сбить преследователей со следа.'},'plot')
  edge(v,solution and solution.id or a.id,n.id,'need','решение',true)
  solution=n
 end
 if act<3 then
  v.nextLead=solution and solution.id or nil
 else
  local roll=random(v)
  local stuck=not solution and roll<(exposed and .76 or .32)*(1-talent)
  if stuck then
   solution=scene(v,'coincidence',director,p.rescue,'cre')
   solution.coin=true
  end
  local key=solution or a
  if solution and solution.coin then edge(v,a.id,key.id,'need','тупик',true) end
  edge(v,v.block,key.id,'bypass','обход препятствия',true)
  local die=random(v)
  local win=die<.46+.2*talent+(solution and .1 or 0)+(a.tier*.02)+(a.fit and .06 or 0)-(exposed and .08 or 0)
  local z=p.villains[v.z]
  local finish=scene(v,'final',win and hero or vill,{'Финал',win and z[7] or z[8]},'plot')
  finish.roll=die finish.win=win
  if not win then
   local move=pick(v,packs[v.genre].vill[v.z][3])
   finish.action=move[1]
   finish.body=z[1]..' '..move[2]..', и '..({{'Морвен завершает обряд.','трон переходит к Ульриху.','долина пустеет.'},{'наследство достаётся вдове.','город оказывается в руках Хольта.','сыворотка попадает в водопровод.'}})[v.genre][v.z]
   fulfill(v,finish,v.bad.conditions[3])
  end
  local plan=win and v.good or v.bad
  for _,id in ipairs(plan.conditions) do
   local c=v.nodes[id]
   assert(c.source)
   if c.source~=finish.id then edge(v,id,finish.id,'need',c.title,true) end
  end
  if key~=a or not win then edge(v,key.id,finish.id,win and 'need' or 'block',key.title,true) end
  v.nodes[plan.goal].closedBy=finish.id
  v.ending=win and 'победа' or 'поражение'
  v.final=finish.id
 end
 v.choices[act]=o.index v.args[12+act]=o.index
 v.picks[act]={name=a.title,skill=a.skill,tier=a.tier}
 v.path[act]={event=a.id,action=a.action,ok=a.ok,label=a.body,text=a.body}
 v.options={}
 if act<3 then offer(v) end
end
function M.choose(item,k)
 local v=save.read(item.raw)
 local o=assert(v.options[k])
 if v.nextTrace then edge(v,v.nextTrace,o.event,'trace','след противника',true) v.nextTrace=nil end
 if v.nextLead then edge(v,v.nextLead,o.event,'need',v.nodes[v.nextLead].title,true) end
 play(v,o)
 return snapshot(v)
end
function M.restore(raw)
 local v=save.read(raw)
 v.raw=raw
 return v
end
return M

