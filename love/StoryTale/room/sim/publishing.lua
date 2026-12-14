local Q=require 'sim.quality'
local W=require 'sim.writing'
local P={}
-- Publisher and editor terms from economy3, in prototype order.
P.houses={
 {'Грошовый роман',1,2,'Детектив, хоррор','Сэл Мароне',1.1,4,3,1,.7,.3},
 {'Карманная лампа',1,0,'Хоррор, фантастика','Ида Крейн',1,6,4,1,.55,.25},
 {'Пёстрая обложка',1,1,'Фэнтези, любовный роман','Бетти Шоу',.9,6,4,1.5,.55,.25},
 {'Северный ветер',2,1,'Фэнтези, фантастика','Ларс Эклунд',1,11,8,1,.55,.25},
 {'Братья Ланге',2,2,'Драма, детектив','Отто и Феликс Ланге',1,10,8,1,.55,.25},
 {'Серебряная нить',2,0,'Любовный роман, драма','Агата Флёр',.7,12,8,1,.25,.35},
 {'Ворон и сын',3,0,'Драма, хоррор','Старый Ворон',.75,13,12,1,.4,.6},
 {'Белая колонна',3,1,'Фантастика, фэнтези','Отдел маркетинга',1.35,9,12,1.2,1,0}
}
local papers={'Вечерний курьер','Портсити таймс','Литературный вестник','Утренняя звезда','Голос провинции','Еженедельное обозрение'}
local waves={{40,30,25,55,75,70},{70,55,60,50,45,50}}
local function clamp(x) return math.min(100,math.max(0,x)) end
local function round(x) return math.floor(x+.5) end
local function week(c) return math.floor(c.day/7) end
local function random(c)
 c.seed=c.seed*48271%2147483647
 return c.seed/2147483647
end
function P.cost(c) return 1.02^(week(c)/52) end
function P.demand(c,g)
 local t=math.min(5,week(c)/520)
 local i=math.min(4,math.floor(t))
 local a=waves[g]
 return clamp(round(a[i+1]+(a[i+2]-a[i+1])*(t-i)+6*math.sin((1930+week(c)/52)*.9+6+g)-(c.market and c.market.sat[g] or 0)))
end
function P.rel(c,i) return c.market and c.market.rel[i] or 25 end
local function adjust(c,i,x) c.market.rel[i]=clamp(P.rel(c,i)+x) end
function P.chance(c,b,i)
 local p,q=P.houses[i],b.result
 local t=p[2]
 local fav=p[3]==b.genre
 local req=t==1 and fav and 1 or t+1
 if q.rank<req or t==2 and (not c.market or c.market.fans<200) and c.fame<20 or t==3 and q.lit<65 and c.fame<60 then return .02 end
 return math.min(.95,math.max(.08,.55+.15*(q.rank-req)+c.fame/300+(fav and .1 or 0)+(P.rel(c,i)-25)/250))
end
local function prepare(c,b)
 c.market=c.market or {fans=0,sat={0,0},rel={},pending=0,spent=0,last=-999}
 b.pub=b.pub or {requests={},reviews={},paid=0,royalties=0,total=0}
 return b.pub
end
local function pay(c,x)
 c.money=c.money+x
 if x<0 then
  c.spent=c.spent-x c.market.spent=c.market.spent-x
 else
  c.earned=c.earned+x c.market.pending=c.market.pending+x
 end
end
function P.inbox(c)
 local count,index=0,nil
 for j,b in ipairs(c.shelf or {}) do
  if b.pub then for _,v in pairs(b.pub.requests) do
   if v.adv then count=count+1 index=index or j end
  end end
 end
 return count,index
end
function P.pending(b)
 local n=0
 if b.pub then for _,v in pairs(b.pub.requests) do if v.due then n=n+1 end end end
 return n
end
function P.submit(c,b,i)
 if not P.houses[i] or b.pub and (b.pub.house or b.pub.requests[i]) or P.pending(b)>=3 or c.money<P.cost(c) then return false end
 local p=prepare(c,b)
 pay(c,-P.cost(c))
 p.requests[i]={due=week(c)+2+math.floor(random(c)*7)}
 return true
end
local function launch(c,b,ad)
 return Q.launch(b.result.read,P.demand(c,b.genre),c.market.fans,ad,1+c.fame/40,1930+math.floor(week(c)/52))
end
local function offer(c,b,i)
 local h=P.houses[i]
 local t=h[2]
 local ad=({5000,7000,9000})[t]
 local _,_,total=launch(c,b,ad)
 local adv=round((t==1 and .7 or .6)*total*.35*P.cost(c)*({.06,.10,.13})[t]*(1+c.fame/200)*(1+(P.rel(c,i)-25)/250)*(.85+.30*random(c))/5)*5
 local luck=i==2 and random(c)<.1 and 1.3 or 1
 return {adv=math.max(20,round(adv*h[6]*luck/5)*5),roy=h[7],ad=ad*h[9],tries=0}
end
function P.deal(c,b,i,action)
 local p=b.pub
 if p and p.house then return false end
 if action=='self' then
  if c.money<200*P.cost(c) then return false end
  p=prepare(c,b)
  pay(c,-200*P.cost(c))
  p.cost=200*P.cost(c)
  p.house=0 p.adv=0 p.roy=25 p.ad=250+c.fame*8 p.release=week(c)+3 p.requests={}
  return true
 end
 local o=p and p.requests[i]
 if not o or not o.adv then return false end
 if action=='reject' then
  adjust(c,i,-5) p.requests[i]={reason=8}
 elseif action=='haggle' then
  if o.tries>=(i==1 and 2 or 1) then return false end
  local h=P.houses[i]
  local x=random(c)
  local win,stay=h[10],h[11]
  if o.tries==1 then win=.45 stay=.25 end
  o.tries=o.tries+1
  if x<win then
   o.adv=round(o.adv*1.2/5)*5 o.roy=o.roy+1 adjust(c,i,-2) o.change=1
  elseif x>=win+stay then
   adjust(c,i,-10) p.requests[i]={reason=9}
  else o.change=0 end
 elseif action=='sign' then
  p.house=i p.adv=o.adv p.roy=o.roy p.ad=o.ad p.requests={}
  p.release=week(c)+P.houses[i][8]
  p.second=week(c)+4+(i==4 and 8 or 0)
  p.paid=i==1 and p.adv or p.adv/3
  pay(c,p.paid) adjust(c,i,8)
 else return false end
 return true
end
P.reasons={'Всё это мы уже читали','Сюжет буксует','Герой картонный','Диалоги деревянные','Написано серо','Жанр не наш','Рукопись сырая','Вы отказались','Оферта отозвана'}
P.requirements={'Банальная','Обычная','Необычная','Редкая'}
local function hint(c,b,i)
 if P.houses[i][3]~=b.genre and random(c)<.4 then return 6 end
 if b.result.rank<2 and random(c)<.5 then return 7 end
 local worst,value=1,math.huge
 for j,key in ipairs(W.keys) do
  local sum=0
  for _,k in ipairs(b.cards) do sum=sum+k.pts[key] end
  local x=sum/require('sim.finish').weights[b.genre][j]
  if x<value then worst=j value=x end
 end
 return worst
end
local function release(c,b,p)
 local start,dec=launch(c,b,p.ad)
 p.start=start*(.85+.3*random(c))
 p.dec=b.result.rank>=6 and random(c)<.5 and .97 or dec
 p.price=.35*P.cost(c) p.wk=0 p.earned=0 p.bump=0 p.fanK=1
 for _,v in ipairs(c.shelf) do
  local old=v.pub
  if old and old.start and old~=p then
   local bump=p.start/4*.05*(b.genre==v.genre and 1 or .5)*(.4+v.result.read/100)
   old.bump=old.bump+bump
   if bump>=15 then old.done=nil end
  end
 end
 local m=c.market
 m.last=week(c) m.sat[b.genre]=m.sat[b.genre]+3+random(c)*5
 p.reviewDue=m.last+2+math.floor(random(c)*2)
 for _,combo in ipairs(W.effects(b).combos) do
  p.start=p.start*(combo.e.sales or 1)
  p.fanK=p.fanK*(combo.e.fans or 1)
  c.fame=c.fame+(combo.e.fame or 0)
 end
 if p.house==7 then c.fame=c.fame+2 end
end
local function review(c,b,p)
 local t=p.house==0 and 1 or P.houses[p.house][2]
 local fame=0
 for j=1,2+t do
  local score=round(clamp(b.result.lit+random(c)*24-12))
  local card=1+math.floor(random(c)*#b.cards)
  p.reviews[j]={score=score,card=card,paper=1+math.floor(random(c)*#papers)}
  fame=fame+math.max(0,score-60)/25*(t==3 and 1.5 or 1)-(score<40 and t==3 and 1 or 0)
 end
 c.fame=clamp(c.fame+fame)
end
function P.quote(b,j)
 local v=b.pub.reviews[j]
 local name='«'..b.cards[v.card].name..'»'
 local txt=v.score>=80 and name..' — лучшая сцена года.' or v.score>=60 and 'Крепко сделано. '..name..' запоминается.' or v.score>=40 and name..' хочется переписать.' or 'Автору стоит вернуться на почту. '..name..' — пытка.'
 if j==2 then
  txt=v.score>=80 and 'Ради сцены '..name..' я прочту книгу ещё раз.' or v.score>=60 and 'После сцены '..name..' отложить книгу трудно.' or v.score>=40 and 'В сцене '..name..' автор теряет темп.' or 'Сцену '..name..' редактор явно пропустил.'
 elseif j==3 then
  txt=v.score>=80 and 'Такую прозу хочется читать вслух.' or v.score>=60 and 'Добротная история. Ждём следующую книгу.' or v.score>=40 and 'Замысел интереснее исполнения.' or 'Закладка осталась на третьей странице.'
 elseif j==4 then
  txt=v.score>=60 and 'У автора есть свой голос.' or 'За поворотами сюжета потерялись герои.'
 elseif j==5 then
  txt=v.score>=60 and 'Стоит места на вашей полке.' or 'Обложка обещала больше.'
 end
 if j==1 and b.result.seam>=3 then txt='Начало и конец будто писали разные люди.' end
 return papers[v.paper],v.score,txt
end
local function sales(c,b,p)
 if p.done then return 0 end
 local q,r=b.result.read/100,b.result.rank
 p.wk=p.wk+1
 local x=p.wk<=4 and p.start/4 or p.last*p.dec
 p.last=x
 if not p.floor then
  p.floor=q<.4 and r<5 and 0 or p.start/4*(.01+.06*math.max(0,(q-.4)/.6)^1.5+(r>=6 and .03 or 0))
 else p.floor=p.floor*((r>=6 or q>=.85) and .9995 or .996) end
 local readers=3e6+180000*math.floor(week(c)/52)
 local sold=round((math.max(x,p.floor)+p.bump)*math.max(0,1-p.total/readers))
 p.bump=p.bump*.8 if p.bump<1 then p.bump=0 end
 p.sold=0 p.income=0
 if p.wk>4 and sold<15 then
  p.done=1
  if p.house>0 then adjust(c,p.house,p.earned>=p.adv and 10 or -6) end
  return 0
 end
 p.sold=sold p.total=p.total+sold
 p.earned=p.earned+sold*p.price*p.roy/100
 p.income=math.max(0,p.earned-p.adv-p.royalties)
 p.royalties=p.royalties+p.income
 pay(c,p.income)
 local m=c.market
 m.fans=m.fans+math.max(0,1-m.fans/readers)^2*sold*(.04+.08*q)*p.fanK
 if p.total>=100000 and not p.big then p.big=1 c.fame=c.fame+10 end
 if week(c)>=p.reviewDue and #p.reviews==0 then review(c,b,p) end
 return sold
end
function P.tick(c)
 local m=c.market
 if not m then return 0,0 end
 local w=week(c)
 if w%13==0 then for i,v in pairs(m.rel) do m.rel[i]=v+(v<25 and 1 or v>25 and -1 or 0) end end
 for g=1,2 do m.sat[g]=m.sat[g]*.9 end
 if w-m.last>156 then m.fans=m.fans*.995 end
 for _,b in ipairs(c.shelf) do
  local p=b.pub
  if p and not p.house then
   for i=1,8 do
    local o=p.requests[i]
    if o and o.due and w>=o.due then
     if random(c)<P.chance(c,b,i) then p.requests[i]=offer(c,b,i)
     else p.requests[i]={reason=hint(c,b,i)} end
    end
   end
  elseif p and not p.start then
   if w>=p.release then
    pay(c,p.adv-p.paid) p.paid=p.adv release(c,b,p)
   elseif p.paid<p.adv and w>=p.second then
    pay(c,p.adv/3) p.paid=p.paid+p.adv/3 p.second=p.release
   end
  end
 end
 local n=0
 for _,b in ipairs(c.shelf) do if b.pub and b.pub.start then n=n+sales(c,b,b.pub) end end
 c.fame=clamp(c.fame+n/40000)
 local earned,spent=m.pending,m.spent
 m.pending=0 m.spent=0
 return earned,spent
end
return P
