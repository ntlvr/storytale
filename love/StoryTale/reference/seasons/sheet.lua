local g=love.graphics
local w=require 'writer'
local ui=require 'hud'
return function(only)
 g.clear(.065,.083,.135)
 local function panel(x,y,z)
  g.push() g.translate(x,y) g.scale(z)
 end
 ui.label('Ч Е Р Н И Л А     /     П Л А С Т И К А    П Е Р С О Н А Ж А',58,46,19,true)
 for i=0,2 do
  g.setColor(.12,.15,.216) g.rectangle('fill',56+520*i,87,496,730,8)
  g.setColor(.2,.25,.33) g.rectangle('fill',56+520*i,730,496,2)
 end
 panel(212,80,7) w.stand() g.pop()
 if not only then
  for i=1,2 do
   panel(640+520*(i-1),226,7)
   w.box(0x3f2a28,1,52,22,20) w.box(0x674232,2,54,20,16)
   w.stroke(0x9a5d38,4,68,20,54,2)
   if i==2 then w.box(0x70402c,22,37,46,3) w.box(0xffdfa2,32,35,20,2) end
   w.paint(1,1,false,i==1)
   if i==2 then w.box(0x4c2b25,24,40,3,32) end
   g.pop()
  end
 end
 for i,v in ipairs({'Стоя','Сидя','За работой'}) do ui.label(v,87+520*(i-1),756,27) end
 ui.label('01     /     Одна шкала для всех трёх поз',58,855,22,true)
end
