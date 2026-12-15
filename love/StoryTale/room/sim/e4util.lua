-- E4 · Утилиты симуляции мира: случайность, гексы, пути, склонения.
--
-- Зачем: общий фундамент для всех модулей E4 (мир живёт сам, автор потом вырезает историю).
-- Здесь нет ни жанра, ни правил мира — только математика и текстовые мелочи.
--
-- Связи (кто зовёт → что отдаёт):
--   sim/e4world.lua  — U.rng (генерация мира от зерна мира), U.hex* и U.path (карта, дороги);
--   sim/e4mind.lua   — U.path/U.dist (сколько тактов идти), U.roll (ключевые броски);
--   sim/e4act.lua    — U.roll (успех кражи, драки…), U.decl/U.g (текст журнала);
--   sim/e4sim.lua    — U.roll, U.hash (отпечаток прогона для проверки детерминизма).
--
-- Детерминизм. Генератор мира — последовательный (U.rng): мир целиком определяется зерном мира.
-- В симуляции все броски КЛЮЧЕВЫЕ (U.roll): число = хэш(зерно прогона, такт, кто, что).
-- Так вмешательство автора на такте 30 не сдвигает чужие броски на такте 31 — меняется только
-- то, что действительно зависит от вмешательства. Идея взята из E3 (sim/e3core.lua M.rnd).

local U={}

--------------------------------------------------------------------------------
-- Последовательный генератор Парка–Миллера (минимальный стандарт, множитель 16807,
-- модуль 2^31−1). Вход: зерно (любое число). Выход: объект r с методами:
--   r.f()        — число [0,1);   r.int(a,b) — целое a..b включительно;
--   r.pick(t)    — случайный элемент массива;   r.chance(p) — true с вероятностью p;
--   r.shuffle(t) — перемешать массив на месте (Фишер–Йетс), вернуть его же.
-- Произведение s*16807 < 2^53, поэтому в double (Lua 5.1/LuaJIT) счёт точный.
-- Вызывают: sim/e4world.lua (вся генерация мира).
--------------------------------------------------------------------------------
function U.rng(seed)
 local s=math.floor(math.abs(seed))%2147483646+1
 local r={}
 function r.f() s=(s*16807)%2147483647 return (s-1)/2147483646 end
 function r.int(a,b) return a+math.floor(r.f()*(b-a+1)) end
 function r.pick(t) return t[r.int(1,#t)] end
 function r.chance(p) return r.f()<p end
 function r.shuffle(t) for i=#t,2,-1 do local j=r.int(1,i) t[i],t[j]=t[j],t[i] end return t end
 -- «Около» v: v ± d, обрезано в [0,1]. Нужен для черт характера (база роли ± разброс).
 function r.near(v,d) local x=v+(r.f()*2-1)*d if x<0 then x=0 elseif x>1 then x=1 end return x end
 return r
end

--------------------------------------------------------------------------------
-- Ключевой бросок. Вход: зерно и части ключа (строки/числа). Выход: [0,1).
-- Одинаковый ключ → одинаковое число в любой ветке симуляции.
-- Хэш: полиномиальный по модулю 2^31−1, затем два шага Парка–Миллера для перемешивания
-- (иначе соседние ключи «т12|кража» и «т13|кража» дают близкие числа).
-- Вызывают: sim/e4act.lua, sim/e4sim.lua, sim/e4mind.lua.
--------------------------------------------------------------------------------
function U.roll(seed,...)
 local s=table.concat({...},'|')
 local h=(math.floor(seed)%2147483647)+7
 for i=1,#s do h=(h*31+s:byte(i))%2147483647 end
 h=(h*16807)%2147483647 h=(h*16807)%2147483647
 return h/2147483647
end

-- Короткий хэш строки (для отпечатка прогона в проверке детерминизма, tools/e4/run.lua).
function U.hash(s)
 local h=5381
 for i=1,#s do h=(h*33+s:byte(i))%4294967296 end
 return string.format('%08x',h)
end

--------------------------------------------------------------------------------
-- Гекс-карта N×N, раскладка «odd-r»: нечётные ряды (0-базные) сдвинуты вправо на полклетки.
-- Клетка — номер id=(r*N+c)+1, где c,r с нуля. Так id совпадает с индексом массива map.cells.
--------------------------------------------------------------------------------
-- Сторона карты N передаётся ЯВНО (map.N / W.N), глобального размера нет: в одном процессе могут
-- жить миры разных размеров (поиск по нескольким мирам), и геометрия одного не должна течь в другой.
function U.cr(id,N) local i=id-1 return i%N,math.floor(i/N) end
function U.id(c,r,N) if c<0 or r<0 or c>=N or r>=N then return nil end return r*N+c+1 end

-- Соседи клетки (до 6). Смещения разные для чётных и нечётных рядов (odd-r).
local EVEN={{1,0},{0,-1},{-1,-1},{-1,0},{-1,1},{0,1}}
local ODD ={{1,0},{1,-1},{0,-1},{-1,0},{0,1},{1,1}}
function U.nbr(id,N)
 local c,r=U.cr(id,N) local d=(r%2==0) and EVEN or ODD local out={}
 for _,o in ipairs(d) do local n=U.id(c+o[1],r+o[2],N) if n then out[#out+1]=n end end
 return out
end

-- Расстояние в шагах (через кубические координаты x+y+z=0). Без учёта местности.
function U.hexdist(a,b,N)
 local ac,ar=U.cr(a,N) local bc,br=U.cr(b,N)
 local ax=ac-(ar-ar%2)/2 local bx=bc-(br-br%2)/2
 local dx,dz=ax-bx,ar-br local dy=-dx-dz
 return math.max(math.abs(dx),math.abs(dy),math.abs(dz))
end

--------------------------------------------------------------------------------
-- Путь по карте (Дейкстра, 49 клеток — быстро). Вход: map (map.cells[id].cost: такты на
-- вход в клетку, nil = непроходима), from, to. Выход: массив клеток пути БЕЗ стартовой
-- и суммарная цена в тактах; nil, если пути нет.
-- Вызывают: sim/e4world.lua (дороги, связность), sim/e4mind.lua (цена «дойти»),
-- sim/e4act.lua (шаг движения). Кэш в map._pc: карта не меняется во время прогона.
--------------------------------------------------------------------------------
function U.path(map,from,to)
 if from==to then return {},0 end
 map._pc=map._pc or {}
 local key=from*100+to
 local hit=map._pc[key] if hit then return hit[1],hit[2] end
 local dist,prev,done={},{},{}
 dist[from]=0
 while true do
  local best,bd=nil,1e9
  -- при равной дистанции берём меньший id: результат не зависит от порядка обхода таблицы
  for id,d in pairs(dist) do if not done[id] and (d<bd or (d==bd and best and id<best)) then best,bd=id,d end end
  if not best or best==to then break end
  done[best]=true
  for _,n in ipairs(U.nbr(best,map.N)) do
   local c=map.cells[n].cost
   if c and not done[n] then
    local nd=bd+c
    -- При равной цене выбираем меньший id: путь не зависит от порядка pairs.
    if not dist[n] or nd<dist[n] or (nd==dist[n] and best<prev[n]) then dist[n]=nd prev[n]=best end
   end
  end
 end
 if not dist[to] then map._pc[key]={nil,nil} return nil end
 local p={} local x=to
 while x~=from do table.insert(p,1,x) x=prev[x] end
 map._pc[key]={p,dist[to]}
 return p,dist[to]
end

-- Сколько тактов идти между клетками (или 999, если нельзя).
function U.dist(map,a,b) local _,d=U.path(map,a,b) return d or 999 end

--------------------------------------------------------------------------------
-- Склонение имён персонажей для журнала. Вход: имя, пол ('m'/'f'), падеж:
-- 'g' родительный (кого), 'd' дательный (кому), 'a' винительный (кого), 'i' творительный (кем),
-- 'p' предложный (о ком).
-- Правила упрощённые, но верные для имён пакета (sim/e4fantasy.lua подбирает такие имена):
--   на -а/-я склоняются по 1-му склонению (Лира → Лиры, Лире, Лиру, Лирой; Барнаба тоже);
--   мужские на согласный — по 2-му (Эдвин → Эдвина, Эдвину, Эдвина, Эдвином), -й/-ь мягко;
--   на -о/-и/-у и женские на согласный — не склоняются (Ласло, Ингрид).
-- Вызывают: sim/e4act.lua, sim/e4sim.lua (тексты событий).
--------------------------------------------------------------------------------
local HUSH={['г']=1,['к']=1,['х']=1,['ж']=1,['ш']=1,['ч']=1,['щ']=1}
local function tail(s) -- последняя буква UTF-8 (кириллица — 2 байта) и основа
 local n=#s local i=n
 while i>1 and s:byte(i)>=128 and s:byte(i)<192 do i=i-1 end
 return s:sub(i),s:sub(1,i-1)
end
function U.decl(name,sex,case)
 local last,stem=tail(name)
 local prev=tail(stem)
 if last=='а' or last=='я' then
  local soft=(last=='я')
  if case=='g' then return stem..((soft or HUSH[prev]) and 'и' or 'ы') end
  if case=='d' or case=='p' then return stem..((soft and prev=='и') and 'и' or 'е') end
  if case=='a' then return stem..(soft and 'ю' or 'у') end
  if case=='i' then return stem..(soft and 'ей' or ((prev=='ж' or prev=='ш' or prev=='ч' or prev=='щ' or prev=='ц') and 'ей' or 'ой')) end
  return name
 end
 if sex=='f' or last=='о' or last=='и' or last=='у' or last=='е' or last=='ю' then return name end
 if last=='й' or last=='ь' then
  local e={g='я',d='ю',a='я',i='ем',p='е'} return stem..e[case]
 end
 local e={g='а',d='у',a='а',p='е',i=(HUSH[last] and last~='г' and last~='к' and last~='х') and 'ем' or 'ом'}
 return name..e[case]
end

-- Род глагола: U.g(agent,'пришёл','пришла').
function U.g(a,m,f) return a.sex=='f' and f or m end

-- Род предмета (поле g из пакета: 'm'/'f'/'n'): U.gi(it,'спрятан','спрятана','спрятано').
function U.gi(it,m,f,n) if it.g=='f' then return f elseif it.g=='n' then return n or m end return m end

-- Обрезать число в [lo,hi].
function U.clamp(x,lo,hi) if x<lo then return lo elseif x>hi then return hi end return x end

-- Копия массива/таблицы (неглубокая).
-- Список из аргументов без nil (в Lua {nil, x} обрывает ipairs на первом nil).
-- Главная цель агента: первая с флагом main (e4world ставит его исходной цели), иначе первая в списке.
-- Нужна потому, что E4.4 кладёт злодею перед главной целью подцель (Эликсир), а «тайный замысел»
-- (слухи, улики, донос) — всегда о главной. Вход: агент. Выход: цель или nil.
function U.main(a) for _,g in ipairs(a.goals) do if g.main then return g end end return a.goals[1] end
function U.list(...) local t={} for i=1,select('#',...) do local v=select(i,...) if v then t[#t+1]=v end end return t end
function U.copy(t) local o={} for k,v in pairs(t) do o[k]=v end return o end

-- Отсортированные ключи (для детерминированного обхода pairs).
function U.keys(t) local o={} for k in pairs(t) do o[#o+1]=k end table.sort(o,function(a,b) return tostring(a)<tostring(b) end) return o end

return U
