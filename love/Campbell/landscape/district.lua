-- Поставить миниатюры на землю можно только после расчёта высот.
-- Сеть путей уже определена в network.lua и от камеры не зависит.
-- Убираем стволы на пятне застройки и несколько передних крон, которые
-- закрыли бы вход. Дома, как и лес, рисуем в отдельный кэш один раз.
local B=require 'study.brush'
local Town=require 'landscape.town'
local Craft=require 'landscape.craft'
local Farm=require 'landscape.farms'
local T=require 'landscape.tracks'
local W=require('landscape.world').width
local M={}
local abs,r=math.abs,B.round
local parts={capital=Town,village=Town,inn=Town,mine=Craft,fish=Craft,farm=Farm}
-- Полуширина застройки, глубина двора, высота, смещение порога.
local size={capital={113,48,149,38},village={82,32,79,24},inn={45,18,67,12},
 mine={59,24,77,12},fish={58,22,67,0},farm={80,38,50}}
local function prepare(v,z)
 local n=v.cell
 local h=z.data[n.y*W+n.x].z
 local offset={capital=24,village=14,inn=8,mine=8}
 v.x,v.y=n.x,n.y-r(h)-(offset[v.kind] or 0)
 -- Ставим причал на сушу. Граница пляжа гуляет внутри гекса, поэтому
 -- отступ от прибоя измеряем по настоящей маске берега.
 if v.sea then
  local dx=(v.sea.x-n.x)/80
  local dy=(v.sea.y-n.y)/80
  for j=0,28,2 do
   local x,y=r(n.x-j*dx),r(n.y-j*dy)
   local p=z.data[y*W+x]
   if p.flow>=24 then v.x=x v.y=y-r(p.z) break end
  end
 end
end
local function cuts(v,t)
 local w,d,h=unpack(size[v.kind])
 local dx,dy=abs(t.x-v.x),t.y-v.y
 if dx>w+11 then return false end
 local top=(t.id or 0)>90 and 10 or 66*(t.sy or .68)
 if v.kind=='farm' then h=v.mill and 83 or 43 end
 return dy>-d and dy<d+top*.83 or dx<w*.63 and dy>-h and dy<=top
end
local function clear(list,places)
 for i=#list,1,-1 do
  for _,v in ipairs(places) do
   if cuts(v,list[i]) then table.remove(list,i) break end
  end
 end
end
function M.prepare(b,z,list)
 if not b.places then return end
 T.prepare(b,z,list)
 b.paintOrder={}
 for i,v in ipairs(b.places) do prepare(v,z) b.paintOrder[i]=v end
 table.sort(b.paintOrder,function(a,c) return a.y<c.y or a.y==c.y and a.x<c.x end)
 clear(list,b.places)
end

function M.ground(b,z,list)
 T.draw(b)
 clear(list.bare,b.places)
 for _,v in ipairs(b.paintOrder) do
  if v.kind=='farm' then Farm.draw(v,z)
  else
   local w,d,h,step=unpack(size[v.kind])
   -- Пыльная площадка перед воротами и накатанный съезд к тракту.
   if step>0 then
    B.oval(0x73432a,v.x,v.y+3,w*.9,d,.24)
    B.oval(0xd09754,v.x,v.y+5,w*.83,d*.91,.45)
    B.line(0x956039,v.x,v.y,v.x,v.y+step+6,13)
    B.line(0xe0ad68,v.x,v.y,v.x,v.y+step+6,10)
    B.oval(0xd8a560,v.x,v.y+step+6,7,4)
    -- Вокруг арки выкладываем небольшую площадь из брусчатки.
    -- Камень остаётся виден, когда к городу подъезжают сбоку.
    if v.kind=='capital' then
     local x,y=v.x,v.y+step+5
     B.oval(0x7b5745,x,y,24,10,.9)
     for j=-2,3 do
      local span=4-math.abs(j)
      for k=-span,span do
       local u=x+6*k+3*(j%2)-1
       B.box(B.mix(0xaa7d58,0xf5ce91,((17*j+3*k+v.variant)%11)/11),u-3,y+j*3-1,5,2)
      end
     end
    end
   end
  end
 end
end
function M.draw(b,z)
 T.bridges(b,z)
 for _,v in ipairs(b.paintOrder) do
  if v.kind~='farm' then parts[v.kind].draw(v,z) end
 end
end
function M.animate(b,time,paper)
 for _,v in ipairs(b.paintOrder) do parts[v.kind].animate(v,time,paper) end
end
return M
