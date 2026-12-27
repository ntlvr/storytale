-- Свёртка из 0.1 на Lua. Книга получает только паспорт, пакет и журнал.
-- Новое событие добавляет главу или дописывает последнюю. Источники каждой
-- главы — id в журнале, поэтому результат можно восстановить без экрана.
local R=require 'rng'
local M={}
local function roman(n)
 local s=''
 for _,pair in ipairs{{10,'X'},{9,'IX'},{5,'V'},{4,'IV'},{1,'I'}} do
  while n>=pair[1] do n=n-pair[1] s=s..pair[2] end
 end
 return s
end
function M.chapters(p,input,log)
 local chapters,seen={},{}
 local function add(title,body,ids,minor)
  local last=chapters[#chapters]
  if minor and last and last.short then
   last.text=last.text..' '..body
   for _,id in ipairs(ids) do last.refs[#last.refs+1]=id end
   last.short=false
  else
   chapters[#chapters+1]={title='Глава '..roman(#chapters+1)..', в которой '..title,
     text=body,refs=ids,short=minor or false}
  end
 end
 for _,e in ipairs(log) do
  local events={[e.action]=e}
  local ids={e.id}
  if e.action=='endFight' then
   -- Собираем только факты этой схватки. Состояние после неё не читаем.
   for i=e.first,e.id-1 do
    local row=log[i]
    if row.action~='strike' and row.action~='edit' then
     events[row.action]=row ids[#ids+1]=i
    end
   end
   ids[#ids+1]=e.cause
  end
  local title,body,minor=p.prose(e,events,seen,input,R.random(input.seed,200+e.node))
  if title then
   -- Если встреча произошла в том же поселении, название остаётся
   -- в её главе. Не пишем отдельную главу про одну только вывеску.
   local last=chapters[#chapters]
   local previous=last and log[last.refs[1]]
   if previous and previous.action=='town' and #last.refs==1 and previous.node==e.node
      and e.action~='town' and e.action~='finish' then
    table.remove(chapters)
    body=last.text..' '..body
    table.insert(ids,1,previous.id)
   end
   add(title,body,ids,minor and e.action~='town' and e.action~='endFight')
  end
  seen[e.action]=e
 end
 return chapters
end
-- Интерполяция обеих линий на одном интервале 0..1. Одинаковая форма
-- с дополнительными узлами сама по себе дороже не становится.
function M.sample(a,t)
 if #a==0 then return 0 end
 local x=math.max(0,math.min(1,t))*(#a-1)+1
 local i=math.floor(x)
 local function y(k) return type(a[k])=='table' and a[k].value or a[k] end
 return y(i)+(y(math.min(i+1,#a))-y(i))*(x-i)
end
function M.rate(p,s)
 local line=p.calls[s.quest].line
 local missed,echo,repeatCount=0,0,0
 -- Последняя точка целевой линии — возвращение. Бой сравниваем с пиком.
 for i=0,32 do
  missed=missed+math.abs(M.sample(s.curve,i/32)-M.sample(line,i/32*(#line-2)/(#line-1)))
 end
 local rhythm=math.max(0,math.floor(45-missed/33*.87+.5))
 local finale=false
 local actions={}
 for _,e in ipairs(s.log) do
  if e.action=='endFight' and e.boss then finale=true end
  if e.action=='paid' or e.action=='ache' or e.action=='bond' or e.action=='death' then actions[e.action]=true end
 end
 for _ in pairs(actions) do echo=echo+5 end
 for _,v in ipairs(s.curve) do if (v.repeatNo or 1)>1 then repeatCount=repeatCount+1 end end
 local price=math.floor(25*(1-s.hp/p.max)+(s.fallen and 10 or 0)+(s.wound and 4 or 0))
 local peaks=0
 for _,v in ipairs(s.curve) do if v.value>=45 and v.node~=s.boss and v.node~=s.call then peaks=peaks+1 end end
 -- Нет испытаний до развязки или не дошли до неё: одна эффектная смерть
 -- не должна вытянуть весь рассказ. Концовка праздника требует цены.
 local cut=(peaks==0 and 17 or 0)+(not finale and 26 or 0)
 local flat=p.falseJoy(s.ending) and s.hp>p.max*.55 and not s.fallen
 local result={rhythm=rhythm,price=math.min(35,price),echo=math.min(20,echo),
  repeats=repeatCount*5,shortcut=cut,ending=flat and 8 or 0}
 result.total=math.max(1,result.rhythm+result.price+result.echo-result.repeats-result.shortcut-result.ending)
 return result
end
return M
