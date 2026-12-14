local ui=require 'hud'
local R=require('writer').box
local pal={0x14172b,0x26325a,0x455993,0x7195bc,0xaccfe3,0xffe7be,0xf7ae52,0xbd613d,0x753d43,0x43273a,0x164147,0x356c65,0x73916b,0xc2cb85,0x895078}
local data,slot,brush={},1,7
local A={}
local blank=string.rep('0',576)
for i=1,6 do data[i]={x=1164+8*i,y=300+i*35,p=blank} end
local a=data[1]
a.x=545 a.y=522
for y=0,23 do for x=0,23 do
 local c
 if y>=6 and y<21 and x>=3 and x<=20 then
  c=(x==3 or x==20 or y==6 or y==20) and '1' or '9'
  if x>=5 and x<=18 and y>=8 and y<=18 then c='7' end
  if x>=6 and x<=17 and y>=9 and y<=17 then c='3' end
  if y>=10 and y<=12 and x>=13 and x<=15 then c='6' end
  if y>=16-math.floor(2*math.sin(x*.68)) and y<=17 and x>=6 and x<=17 then c='b' end
 end
 if y<6 and math.abs(x-12)==y then c='1' end
 if c then local n=y*24+x a.p=a.p:sub(1,n)..c..a.p:sub(n+2) end
end end
function A.load()
 local raw=love.filesystem.read('props.txt') or ''
 for i,x,y,p in raw:gmatch('([1-6]) (%d+) (%d+) (%x+)') do
  if #p==576 and tonumber(x)<=1600 and tonumber(y)<=869 then data[tonumber(i)]={x=tonumber(x),y=tonumber(y),p=p} end
 end
end
function A.save()
 local txt=''
 for i,item in ipairs(data) do txt=txt..i..' '..item.x..' '..item.y..' '..item.p..'\n' end
 return love.filesystem.write('props.txt',txt)
end
local function stamp(item,x,y,z,grid)
 for n=0,575 do
  local v=tonumber(item.p:sub(n+1,n+1),16)
  local i,j=n%24,math.floor(n/24)
  if grid or v>0 then R(pal[v] or ((i+j)%2==0 and 0x23283b or 0x2c3144),x+i*z,y+j*z,z,z) end
 end
end
function A.scene()
 for _,item in ipairs(data) do if item.p~=blank then stamp(item,item.x,item.y,3) end end
end
function A.draw()
 ui.panel(28,113,442,703)
 ui.label('Пиксели',55,131,31) ui.label('F3   ×',393,140,19,true)
 for i=1,6 do
  local x=57+(i-1)*65
  ui.panel(x,192,58,57,i==slot) stamp(data[i],x+5,196,2)
 end
 stamp(data[slot],57,268,16,true)
 for i,c in ipairs(pal) do
  local x=57+(i-1)*26
  if i==brush then R(0xfff4d7,x-2,672,26,34) end R(c,x,674,22,30)
 end
 ui.label('ЛКМ рисует   ·   ПКМ стирает',57,718,20)
 ui.label('Клик в комнате ставит предмет',57,746,20)
 ui.label('Ctrl+S   сохранить сцену',57,775,19,true)
end
function A.input(x,y,b,press)
 local item=data[slot]
 if x>=57 and x<441 and y>=268 and y<652 then
  local n=math.floor((y-268)/16)*24+math.floor((x-57)/16)
  item.p=item.p:sub(1,n)..string.format('%x',b==2 and 0 or brush)..item.p:sub(n+2)
  return 'paint'
 elseif press and y>=192 and y<249 and x>=57 and x<447 then slot=math.floor((x-57)/65)+1
 elseif press and y>=670 and y<709 and x>=57 and x<447 then brush=math.floor((x-57)/26)+1
 elseif x>470 and b==1 then
  item.x=math.min(1600,math.floor(x-36)) item.y=math.max(0,math.min(869,math.floor(y-36)))
  return 'move'
 end
end
return A
