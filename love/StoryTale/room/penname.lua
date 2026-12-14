local utf8=require 'utf8'
local M={}
local given={'Арсений','Константин','Григорий','Фёдор','Яков','Михаил','Семён','Эдуард','Аркадий','Илья','Тихон','Виктор'}
local family={'Полевой','Листопадов','Грановский','Северин','Ветров','Чернильников','Рощин','Туманов','Перов','Белов','Лисицын','Озёрский'}
local odd={'Егор Бланский','Якон Торский','Ян Декс','Яков Беда','Пётр Опечаткин',
 'Лев Толще','Даниил Урак','Виктор Рунов','Пётр Роза',
 'Яков Кобы','Аркадий Безгонораров','Семён Недописанный','Павел Равка','Олег Печатка',
 'Анатолий Ферист','Иван Полустраничный','Роман Втрёхтомов','Антон Им','Григорий Ений','Павел Исатель','Борис Редов','Артур Хинеев'}
local mottos={'Ни одной публикации. Пока.','Первый читатель — сосед за стеной.',
 'На чернила хватит. На ужин — посмотрим.','В планах — роман. На бумаге — дата.',
 'Пишет по ночам. Днём подбирает слова.'}
local rng=love.math.newRandomGenerator(os.time())
local function pick(pool) return pool[rng:random(#pool)] end
function M.roll(d)
 local name
 repeat
  if rng:random(3)==1 then name=pick(odd)
  else name=pick(given)..' '..pick(family) end
 until name~=d.name
 d.name=name d.typed=0 d.elapsed=0 d.motto=pick(mottos)
end
function M.initial(name)
 local first,last=name:match('^%s*(%S+)%s+(.+)$')
 if not first then return '' end
 return first:sub(1,utf8.offset(first,2)-1)..'.'..last
end
function M.display(d)
 if not d.typed then return d.name end
 return d.name:sub(1,utf8.offset(d.name,d.typed+1)-1)
end
local click
local function strike(volume)
 if not click then
  local pcm=love.sound.newSoundData(882,22050,16,1)
  local noise=love.math.newRandomGenerator(1930)
  for i=0,881 do
   local t=i/22050
   local a=math.exp(-220*t)+.43*math.exp(-230*math.abs(t-.014))
   pcm:setSample(i,a*((noise:random()-.5)*.72+.23*math.sin(4700*t)))
  end
  click=love.audio.newSource(pcm,'static')
 end
 click:stop() click:setVolume(.26*volume) click:play()
end
function M.update(d,dt,volume)
 if not d.typed then return end
 d.elapsed=d.elapsed+dt
 local count=math.floor(d.elapsed/.047)
 if count<=d.typed then return end
 if volume and volume>0 and love.audio then strike(volume) end
 d.typed=count
 if count>=utf8.len(d.name) then d.typed=nil end
end
function M.motto(d) return d.motto or mottos[1] end
return M
