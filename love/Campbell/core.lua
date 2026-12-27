-- Машина состояний одного путешествия. Не знает ни экрана, ни времени кадра.
-- new(паспорт, пакет) -> сессия. apply принимает одну правку автора.
-- step переводит на ОДНО наблюдаемое событие: мысль, шаг, такт, приход.
-- Для точного повтора достаточно паспорта и списка успешных правок с номерами шагов.
local R=require 'rng'
local Book=require 'book'
local World=require 'landscape.world'
local Slots=require 'landscape.slots'
local Placement=require 'placement'
local M={}
local function copy(a)
 local b={} for k,v in pairs(a) do b[k]=type(v)=='table' and copy(v) or v end return b
end
local function index(a,n) for i,v in ipairs(a) do if v==n then return i end end end
M.copy=copy
function M.new(input,p,board)
 assert(input.genre==p.id and input.seed>=0 and input.seed<=4294967295 and input.seed%1==0)
 assert(index(input.heroes,p.hero),'hero locked')
 for _,s in ipairs(p.skills) do local n=input.skills[s[1]] assert(n and n>=1 and n<=100 and n%1==0) end
 -- Когда экран уже приготовил макет, повторно его не строим.
 board=board or World.make(input.seed)
 assert(board.seed==input.seed)
 local home,boss=board.home.id,board.lair.id
 local s={input=copy(input),p=p,board=board,home=home,boss=boss,
  names=p.names(board),consumed={},named={},
  places={[home]='home',[boss]='lair'},flags={},used=0,
  -- Сюжет управляет только числом меток. Пороги 10, 30, 50, 70, 90.
  limit=math.floor((input.skills.plot+10)/20), spent=0, hp=p.max,shield=true,sword=true,
  state='build',visited={},trail={},log={},actions={},turn=0,tick=0,friend='absent',ending='plain',
  chapters={},curve={},counts={},tension=0,history={},rng=R.random(input.seed,4)}
 Placement.link(s)
 return s
end
-- Журнал хранит факты после действия. cause ссылается на номер, а не текст.
-- На обратном пути номера мест повторяются, id событий всегда уникальны.
local function emit(s,action,data)
 local e=data or {}
 e.action=action e.id=#s.log+1 e.step=s.turn e.node=e.node or s.at e.tick=s.tick
 e.actor=e.actor or s.p.hero e.damage=e.damage or 0 e.hp=s.hp e.enemyHp=s.foeHp
 e.wound=s.wound e.friend=s.friend e.helper=e.actor=='friend' and 'friend' or nil e.cause=e.cause or (#s.log>0 and #s.log or nil)
 s.log[e.id]=e
 return e.id
end
local function chapter(s)
 s.chapters=Book.chapters(s.p,s.input,s.log)
end
function M.ready(s)
 return s.state=='build' and s.call~=nil
end
local function route(s,a,b)
 return Slots.path(s.graph,a,b,s.boss)
end
-- Зов, затем флажки строго по порядку, затем логово. По пути к князю
-- Эдвин замечает события за три шага. Учитываем весь крюк, включая
-- выход из тупика. Польза цели задана характером в пакете жанра.
-- Пока автор ничего не меняет, сумма длин пути через выбранное место
-- убывает с каждым шагом. Сменить цель можно лишь на более выгодную.
local function intention(s)
 local why=not s.called and 'call' or #s.flags>0 and 'flag' or 'boss'
 local goal=why=='call' and s.call or s.flags[1] or s.boss
 local way=assert(route(s,s.at,goal),'Нет пути к цели')
 local plan={aim=goal,reason=why,score=#way-1,path=way,spot=s.places[goal],location=s.names[goal]}
 if why=='boss' then
  local nat=s.p.nature
  for _,n in ipairs(s.board.slots) do
   local v=n.id
   local k=s.places[v]
   if k and not s.consumed[v] and v~=s.at then
    local spot=s.p.places[k]
    local reason=spot.urgent and 'urgent' or spot.friend and 'friend' or
      spot.rest and s.hp<=nat.caution and 'rest' or spot.enemy and 'fight'
    if reason then
     local side=route(s,s.at,v)
     if side and #side<=4 then
      local rest=route(s,v,s.boss)
      local score=#side+#rest-2-nat[reason]
      if score<plan.score then
       plan={aim=v,reason=reason,score=score,path=side,spot=k}
      end
     end
    end
   end
  end
 end
 plan.next=assert(plan.path[2],'Цель уже пройдена')
 return plan
end
local function leave(s)
 local d=s.plan
 s.to=d.next
 if s.state=='think' then
  emit(s,'decision',{target=s.to,aim=d.aim,reason=d.reason,spot=d.spot,goalName=d.location})
 end
 s.state='walk'
end
local function think(s,important)
 s.to=nil
 s.plan=intention(s)
 -- На перегоне сразу начинаем шаг. Время на вмешательство выделяется
 -- у настоящей развилки, у встреченного места и при исполнении метки.
 if important or #s.graph[s.at]>=3 or s.board.cells[s.at].site then
  s.state='think'
 else s.state='ready' leave(s) end
end
function M.apply(s,a,preview)
 local op,n,k=a.op,a.node,a.kind
 if op=='start' then
  if not M.ready(s) then return false,'anchors' end
  if preview then return true end
  s.at=s.home s.trail={s.at} s.visited[s.at]=true s.named[s.at]=true
  s.quest=s.places[s.call] s.curve={{value=0,kind='origin',node=s.home,source=1}}
  emit(s,'start',{kind=s.quest,target=s.boss,home=s.home,call=s.call,location=s.names[s.at]})
  chapter(s) think(s,true)
 elseif op=='ending' then
  if s.state~='return' or not index(s.p.endings,k) then return false,'locked' end
  if preview then return true end
  s.ending=k
 else
  local ok,reason=Placement.change(s,a,preview)
  if not ok or preview then return ok,reason end
  if s.state~='build' then
   emit(s,'edit',{actor='author',node=n,kind=k,op=op})
   -- На перегоне выбранное ребро заканчиваем. Изменение затрагивает
   -- оставшийся путь сразу, даже если персонаж уже вышел на мост.
   if s.state=='think' then think(s,true)
   elseif s.state=='walk' then
    local target=not s.called and s.call or s.flags[1] or s.boss
    s.plan.path=route(s,s.to,target)
   end
  end
 end
 local record=copy(a) record.step=s.turn s.actions[#s.actions+1]=record
 return true
end

-- Обновляем напряжение после места. Остаток здоровья создаёт фон, который
-- не исчезает от смены декораций. Повтор места даёт 1, 1/2, 1/3... всплеска.
local function pulse(s,kind,base,loss)
 local count=(s.counts[kind] or 0)+1 s.counts[kind]=count
 local risk=1-s.hp/s.p.max
 local shock=base/math.max(1,count)
 local old=s.tension
 if base<0 then old=math.max(0,old+shock) shock=0 end
 local value=math.min(100,math.max(0,old*.45+36*risk+shock+(loss and 52 or 0)+(s.wound and 4 or 0)))
 s.tension=math.floor(value+.5)
 s.curve[#s.curve+1]={value=s.tension,kind=kind,node=s.at,repeatNo=count,source=#s.log}
end
local function finish(s,won)
 emit(s,'finish',{won=won,ending=won and s.ending or 'fallen',quest=s.quest,
  met=s.met,pass=s.pass,fallen=s.fallen,paid=s.paid,bond=s.bond,homeScene=s.p.homeScene(s),cause=won and s.victory or s.lastBlow})
 chapter(s)
 s.state='done'
 local grade=Book.rate(s.p,s)
 s.result={chapters=s.chapters,score=grade.total,breakdown=grade,log=s.log,
   hero={id=s.p.hero,fate=won and 'home' or 'dead',hp=s.hp},companions=s.met and {{id='friend',fate=s.friend=='with' and 'home' or s.friend,foundBrother=s.bond~=nil}} or {},
   quest=s.quest,curve=s.curve,actions=s.actions,input=s.input}
end
-- Законченная схватка: за один вызов только один противник. Гибель не
-- обрывает рукопись, у неё есть свой эпилог и та же функция оценки.
local function resolve(s)
 local f=s.fight
 local won=s.hp>0
 local result=not won and 'dead' or f.loss and 'saved' or f.minimum<=s.p.max*.23 and 'close'
   or (f.start-f.minimum<=s.p.max*.22 and 'easy' or 'normal')
 if won and not f.boss and s.p.nature.spare and f.mode~='rise' then
  emit(s,'spare',{target=f.enemy,method='disarm'})
  if s.friend=='with' and f.mode=='rush' and not s.bond and s.input.skills.cast>=40 then
   s.bond=emit(s,'bond',{actor='friend',cause=s.met,reunited=true})
  end
 end
 local e=emit(s,'endFight',{result=result,enemy=f.enemy,kind=f.kind,first=f.first,loss=f.loss,
   min=f.minimum,boss=f.boss,tool=f.last,cause=s.lastBlow})
 s.fight=nil s.foeHp=nil s.tick=0
 pulse(s,f.kind,math.min(50,12+(f.start-f.minimum)*.58),f.loss)
 chapter(s)
 if not won then finish(s,false)
 elseif f.boss then
  s.victory=e s.state='return'
  -- Путь домой пешком, но без повторного захода во все боковые тупики.
  s.back=assert(route(s,s.boss,s.home)) s.reverse=2 s.to=s.back[2]
  emit(s,'back',{target=s.home})
 else think(s,true) end
end
-- Такт автобоя. Из 0.1 сохранены чередование двух умений, суперудар,
-- перенос здоровья и старой раны. Нет бесплатной победы на 20-м такте:
-- каждый удар снимает хотя бы единицу, воскрешение допустимо лишь раз.
local function battle(s)
 local f=s.fight
 s.tick=s.tick+1
 local t=s.tick
 local move=t%9==0 and 'dawn' or t%4==0 and 'lunge' or t%3==0 and s.shield and 'bash' or 'slash'
 if not s.sword and move~='bash' then move='fist' end
 local damage=4+s.rng(5)+(move=='dawn' and 10 or move=='lunge' and 3 or move=='fist' and -2 or 0)
 if t==2 and f.old then
  damage=damage-3 emit(s,'ache',{cause=f.old})
 end
 if s.friend=='with' and t%4==0 then
  damage=damage+3 emit(s,'cover',{actor='friend',target=f.enemy,amount=3,cause=s.met})
 end
 damage=math.min(s.foeHp,math.max(1,damage))
 s.foeHp=s.foeHp-damage f.last=move
 s.lastBlow=emit(s,'strike',{target=f.enemy,damage=damage,tool=move,after=s.foeHp})
 if s.foeHp==0 then
  if f.mode=='rise' and not f.rose then
   f.rose=true s.foeHp=15 emit(s,'rise',{actor=f.enemy,heal=15})
  else return resolve(s) end
 end
 local harm=f.hit+s.rng(5)-3
 if f.mode=='rush' and t<=2 then harm=harm+2 end
 if f.mode=='heavy' then harm=harm+(t%3==0 and 6 or -2) end
 if f.mode=='storm' and t%4==0 then harm=harm+4 end
 if move=='bash' or (move=='dawn' and s.shield) then harm=harm-s.p.nature.guard end
 if s.friend=='with' and t%3==1 then
  local guard=s.bond and s.input.skills.cast>=40 and 5 or 3
  harm=harm-guard emit(s,'cover',{actor='friend',target=s.p.hero,amount=guard,cause=s.met})
 end
 if harm>=s.hp and s.friend=='with' then
  s.friend='dead' harm=0 s.hp=s.hp+12
  f.loss=emit(s,'death',{actor='friend',target=s.p.hero,cause=s.met,heal=12})
  s.fallen=f.loss
 end
 harm=math.max(0,math.min(harm,s.hp))
 s.hp=s.hp-harm f.minimum=math.min(f.minimum,s.hp)
 s.lastBlow=emit(s,'strike',{actor=f.enemy,target=s.p.hero,damage=harm,tool='attack',after=s.hp})
 if s.hp==0 then return resolve(s) end
 if not s.wound and harm>=5 and s.hp<65 then s.wound=emit(s,'hurt',{kind='side'}) end
end

local function visit(s,n)
 if s.names[n] and not s.named[n] then
  s.named[n]=true
  emit(s,'town',{location=s.names[n],site=s.board.cells[n].site.kind})
  chapter(s)
 end
end
local function arrive(s)
 local n=s.at
 local k=s.places[n]
 local first=not s.visited[n]
 s.visited[n]=true
 emit(s,'arrive',{kind=k,location=s.names[n],first=first})
 visit(s,n)
 local flag=s.called and s.flags[1]==n
 if flag then
  table.remove(s.flags,1) s.spent=s.spent+1
  emit(s,'mark',{number=s.spent})
 end
 -- Через будущую метку можно пройти по пути за предыдущей. Действие
 -- у неё ждёт своей очереди. Повторный проход никогда не повторяет бой.
 if s.consumed[n] or index(s.flags,n) or not k or n==s.home then
  return think(s,flag)
 end
 s.consumed[n]=true
 local x=s.p.places[k]
 if x.role=='call' then
  s.called=emit(s,'call',{kind=k,target=s.boss})
  pulse(s,k,s.p.calls[k].line[2])
 elseif x.friend then
  s.friend='with' s.met=emit(s,'join',{actor='friend',deep=s.input.skills.cast>=40})
  pulse(s,k,-8)
 elseif x.rest then
  local price,amount
  if x.barter then
   if s.hp<78 then
    if s.shield and not s.pass then price='shield' s.shield=false
    elseif s.sword then price='sword' s.sword=false end
   end
   amount=price and math.min(26,78-s.hp) or 0
  else amount=math.min(12,s.p.max-s.hp) end
  s.hp=s.hp+amount
  emit(s,x.barter and 'heal' or 'rest',{heal=amount,price=price,kind=k,shared=not x.barter})
  pulse(s,k,-amount)
 elseif x.enemy then
  local e=s.p.enemies[x.enemy]
  local boss=x.role=='boss'
  if x.talk and s.shield and not s.pass and s.rng(100)<=math.floor(.65*s.input.skills.talk) then
   -- Эдвин обещает не пользоваться щитом в последнем бою. Слово
   -- действует и после лечения: заплатить обещанным щитом больше нельзя.
   s.pass=emit(s,'deal',{target=x.enemy,kind=k,quote=s.input.skills.talk>=45})
   if s.friend=='with' and not s.bond and s.input.skills.cast>=40 then s.bond=emit(s,'bond',{actor='friend',cause=s.met,reunited=true}) end
   pulse(s,k,12)
  else
   if boss and s.pass then s.paid=emit(s,'paid',{cause=s.pass}) s.shield=false end
   s.foeHp=e.hp+s.rng(11)-6
   local first=emit(s,'enter',{actor=x.enemy,target=s.p.hero,max=s.foeHp,kind=k,boss=boss})
   s.fight={first=first,enemy=x.enemy,kind=k,hp=s.foeHp,mode=e.mode,hit=e.hit+s.rng(3)-2,
     boss=boss,start=s.hp,minimum=s.hp,old=s.wound}
   s.state='battle'
   return
  end
 end
 chapter(s) think(s,true)
end

function M.step(s)
 if s.state=='build' or s.state=='done' then return false end
 s.turn=s.turn+1
 if s.state=='think' then
  leave(s)
 elseif s.state=='walk' then
  s.at=s.to s.trail[#s.trail+1]=s.at
  -- На ответвлении без оставшейся метки сохраняем только выход
  -- из-под ног. Освободившаяся часть исчезает сразу после шага.
  if s.board.cells[s.at].parent or s.board.cells[s.trail[#s.trail-1]].parent then
   Placement.link(s)
  end
  arrive(s)
 elseif s.state=='battle' then battle(s)
 elseif s.state=='return' then
  s.at=s.to
  emit(s,'walk',{node=s.at,target=s.home,location=s.names[s.at]})
  visit(s,s.at)
  s.reverse=s.reverse+1 s.to=s.back[s.reverse]
  if s.at==s.home then finish(s,true) end
 end
 return true
end
-- Повтор без окна. Моменты правок измерены шагами, а не миллисекундами.
function M.replay(input,p,actions)
 local s=M.new(input,p)
 for _,a in ipairs(actions) do
  while s.turn<a.step do assert(M.step(s)) end
  assert(M.apply(s,a))
 end
 while M.step(s) do end
 return assert(s.result)
end
return M
