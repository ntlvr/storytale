-- Фигурки из цветного дерева. Все точки привязаны к ступням либо к центру
-- основания. Высота — рисунок, для неё нет третьей координаты в симуляции.
local g=love.graphics
local A=require 'paint'
local p,l,o,r=A.poly,A.line,A.oval,A.rect
local F={}
local ink,cream,brass=0x16162e,0xffedbd,0xf0b05e
local function base(n,w)
 w=w or 29
 o(0x1c1b22,5,6,w+4,12,.43) o(0x38202a,0,3,w,11)
 o(0xb07b42,0,1,w,10) o(0xefbe73,0,-2,w,10)
 o(n,0,-3,w-3,8)
end
-- У ели освещён левый край каждой ветки. Снег лежит отдельными
-- ступенчатыми пятнами. Силуэт и внутренние ступени рисуем по строкам.
function F.pine(s,hue)
 local mid=({0x234968,0x21536a,0x243a62})[(hue or 0)+1]
 g.push() g.scale(s*2)
 o(0x111c38,4,1,12,4,.67) r(0x1a1d38,-2,-11,4,13) r(0x684656,-1,-9,1,9)
 for j=1,4 do
  local top=-40+j*7
  local w=4+j*2
  for y=0,11 do
   local n=math.floor((y/11)^1.45*w)
   r(0x0f203f,-n,top+y,n*2+1,2)
   r(mid,-n,top+y,n+1,1)
   if y<10 then r(0x3a7191,-n,top+y,1,1) end
   if y%5~=0 and y>2 then r(0x28436b,math.floor(n*.6),top+y,2,1) end
  end
  for m=-1,1,2 do
   for i=0,4 do
    local x=math.floor(m*(i+1)*w/5)
    r(m==-1 and 0x9cd4e9 or 0x5982af,x,top+6+i,2,1)
    if i%2==0 then r(0x456d9b,x,top+7+i,1,1) end
   end
  end
 end
 r(0xe0f4ff,-1,-34,2,2)
 g.pop()
end
function F.peak(s)
 g.push() g.scale(s)
 o(0x16223f,7,0,48,10,.59)
 p(0x17294e,-48,0,-11,-86,12,-54,46,0,12,11)
 p(0x466897,-48,0,-11,-86,-4,-26,10,8)
 p(0x7eabd2,-48,0,-11,-86,-22,-33)
 p(0x314779,-11,-86,15,-56,44,-2,18,-12)
 p(0xd6ebff,-34,-29,-11,-86,8,-61,19,-34,2,-46,-5,-32,-12,-51)
 p(0x749ccd,-11,-86,9,-59,19,-34,-2,-48,-5,-32)
 p(0x233861,-25,-4,-17,-35,-13,1)
 p(0xa8cee8,-15,-5,-7,-20,2,0)
 p(0x6087ac,4,0,13,-15,28,5)
 l(0x91bbde,3,-40,-9,-26,-16,-23,-28)
 for i=1,9 do r(0x5374aa,4+i*2,-46+i*4,2+i*.6,2) end
 g.pop()
end
-- Домики с торцом слева, двускатной крышей и освещёнными окнами.
function F.house(roof,s)
 g.push() g.scale(s or 1)
 p(0x472f2a,-29,-4,-29,-33,-13,-55,30,-35,30,-5,1,4)
 p(0x805069,-26,-4,-26,-29,-12,-45,2,-26,2,2)
 p(0xc58b6c,-26,-8,-26,-29,-12,-45,2,-26,2,-2)
 p(0x563451,2,1,2,-26,28,-34,28,-6)
 r(0x63423a,11,-56,8,27) r(0xe0b17b,10,-58,10,5)
 p(0x57332d,-34,-29,-13,-58,15,-52,36,-31,2,-20,-12,-45)
 p(roof,-12,-55,15,-50,33,-32,3,-24)
 l(0xadd2fa,5,-32,-29,-13,-55,15,-50)
 for i=1,3 do l(0x783830,1,-11+i*4,-54+i*7,15+i*4,-49+i*6) end
 r(0x543132,-17,-20,10,18) o(0x543132,-12,-19,5,5)
 for _,x in ipairs{7,20} do r(0x4a2930,x,-22,6,10) r(0xffe580,x+1,-21,4,7) A.glow(x+2,-17,13,15,0xff9c32,.66) end
 l(0x72402b,2,-25,-26,-25,-4,2,2,2,-23)
 g.pop()
end
local function tower(x,y,s,n)
 g.push() g.translate(x,y) g.scale(s)
 p(ink,-14,0,-14,-44,0,-75,14,-44,14,0,0,5)
 r(0x525283,-12,-44,24,43) r(0xab90a2,-12,-44,10,42)
 r(0x323157,7,-44,5,43)
 for i=0,3 do r(0x54516a,-11,-37+i*10,6,2) end
 r(0x292b3c,-3,-33,6,12) r(0xffce67,-2,-31,4,9) A.glow(0,-26,14,17,0xff7f35,.7)
 p(0x43202e,-19,-40,0,-81,19,-40,0,-35)
 p(n,-16,-42,0,-77,1,-39)
 l(0xe69359,2,-16,-42,0,-78)
 g.pop()
end
local function flag(n,x,y)
 l(ink,4,x,y,x,y-62) l(0xf7d797,2,x-1,y,x-1,y-62)
 p(0x5b2630,x,y-61,x+34,y-54,x+23,y-47,x+29,y-40,x,y-45)
 p(n,x,y-61,x+31,y-54,x+19,y-48,x+25,y-42,x,y-46)
 o(0xffdf83,x,y-63,3,3)
end
function F.person(k,pose,gear)
 local enemy=k~='knight' and k~='ally'
 local red=enemy and 0xba3e2b or k=='ally' and 0x26786a or 0x1575cb
 local skin=k=='orc' and 0x96b554 or k=='bones' and 0xffedbc or 0xe8ab72
 base(red,20)
 g.push() g.translate(0,-4)
 if enemy then g.scale(-1,1) end
 g.rotate(pose or 0)
 l(ink,8,-7,0,-6,-20,6,-20,7,0)
 p(0x282536,-22,-4,-12,-35,9,-35,14,-8,-3,-3)
 p(red,-19,-6,-10,-34,9,-33,10,-10,-3,-6)
 r(0x58392d,-10,-17,21,4) r(brass,0,-17,4,4)
 if k=='knight' or k=='duke' then
  o(ink,0,-42,16,16) o(0x4a5a83,0,-43,14,14) o(0xe1e4e8,-4,-45,9,11)
  p(ink,-10,-46,16,-47,16,-38,2,-34,-10,-36)
  r(0xf9d478,2,-43,4,3) r(0xf9d478,11,-43,3,3)
  l(0xc2c8b8,3,8,-51,8,-32)
  if k=='duke' then
   p(brass,-15,-48,-18,-66,-7,-58,0,-73,8,-58,17,-68,14,-48)
  else
   p(0xb02c30,3,-54,-2,-66,-16,-67,-24,-55,-22,-46,-13,-57)
   l(0xff7150,3,-20,-57,-15,-64,-5,-64)
  end
 else
  o(ink,0,-41,16,15) o(skin,1,-41,14,13)
  if k~='bones' then
   p(k=='ally' and 0xb55528 or 0x473035,-16,-32,-16,-51,-7,-58,9,-56,17,-47,-5,-46,-9,-35)
  end
  r(ink,1,-43,3,5) r(ink,11,-43,3,5)
  if k=='orc' then p(cream,3,-33,2,-40,8,-33) end
 end
 if not gear or gear.sword then
 l(ink,6,11,-20,27,-50) l(0xf3ebd5,3,11,-20,27,-50)
 l(brass,4,10,-33,23,-26)
 else o(ink,13,-21,6,6) o(0xbac5da,13,-21,4,4) end
 if not gear or gear.shield then
 p(0x3c2930,-22,-29,-9,-33,2,-28,0,-13,-9,-5,-20,-12)
 p(0xffc273,-20,-28,-9,-31,0,-27,-2,-14,-9,-8,-18,-14)
 p(red,-18,-26,-9,-29,-2,-26,-4,-15,-9,-11,-16,-15)
 l(cream,3,-10,-26,-10,-14) l(cream,3,-15,-22,-5,-22)
 else l(ink,7,-12,-29,-13,-15) o(0xadbfde,-13,-15,4,5) end
 g.pop()
end
-- Один и тот же рисунок на полке и на поле. Масштаб не влияет на клики.
function F.draw(k,x,y,s,pose,gear)
 g.push() g.translate(x,y) g.scale(s or 1)
 if k=='knight' or k=='ally' or k=='duke' or k=='robber' or k=='bones' or k=='orc' then F.person(k,pose,gear)
 elseif k=='flag' then flag(0xd63d31,-8,0)
 elseif k=='erase' then
  p(0xe7705b,-28,-18,1,-46,22,-29,-7,-1)
  p(cream,-28,-18,-16,-30,5,-13,-7,-1)
  l(ink,2,-30,-1,25,-1)
 else
  base(k=='lair' and 0x5e2342 or 0x304565,31)
  if k=='home' or k=='inn' or k=='medic' or k=='plain' then
   F.house(k=='inn' and 0x4f7894 or k=='medic' and 0x46835a or 0xc35132,.95)
   if k=='medic' then r(cream,-12,-48,24,22,2) r(0xc0392c,-3,-46,6,18) r(0xc0392c,-9,-40,18,6)
   elseif k=='inn' then l(ink,3,20,-30,40,-30,40,-24) r(0xffcf73,28,-25,18,19,4) r(cream,29,-25,16,4)
   else flag(0x5485da,-22,-18) end
  elseif k=='lair' then
   g.push() g.translate(0,-91) g.scale(.67) flag(0xe4452b,0,0) g.pop()
   tower(-13,-15,.85,0x802634) tower(13,-15,.92,0x802634)
   tower(0,-10,1.18,0xaa3033) tower(-24,-4,.78,0xa23036) tower(24,-4,.78,0xa23036)
   r(0x51485a,-18,-34,36,32) r(0x9c8375,-16,-34,13,30)
   o(0x211d2e,1,-14,9,12) r(0x211d2e,-8,-14,18,14)
   for i=-2,2 do r(0xc7aa86,i*7-3,-39,5,9) end
   o(0xea5426,1,-12,7,10) r(0xf59739,-6,-12,14,10)
   for i=-4,5,4 do r(0x542137,i,-19,2,17) end
   A.glow(1,-9,30,24,0xff6721,.57)
  elseif k=='rescue' then
   tower(0,0,.93,0x745092)
   p(0xff9ab4,0,-30,20,-20,28,-30,35,-11,18,-15,0,-25)
   l(0xffdcaa,2,23,-45,23,-66) o(0xffca61,23,-40,3,3)
  elseif k=='revenge' then
   tower(0,0,.77,0xa74c2b)
   for i=0,3 do g.push() g.translate(0,-29) g.rotate(i*math.pi/2+.6)
    r(0x5b3c29,-2,-38,4,38) r(cream,0,-36,10,23) g.pop() end
   o(ink,0,-29,5,5)
  elseif k=='crypt' or k=='grave' then
   if k=='crypt' then r(0x554855,-25,-31,50,29) p(0xa19883,-31,-31,0,-49,30,-32) r(0x251e2c,-9,-25,18,22) end
   local u=k=='grave' and 0 or -18
   r(0x5d5660,u-6,-53,13,50) r(0x5d5660,u-19,-43,39,14)
   r(0xe4d6ad,u-5,-53,9,46) r(0xe4d6ad,u-18,-43,35,10)
  elseif k=='raid' then
   for _,i in ipairs{-1,1} do l(ink,8,-21*i,-53,21*i,-8) l(cream,4,-21*i,-53,21*i,-8)
    l(brass,5,3*i,-15,18*i,-29) end
   o(0x70272c,0,-28,14,14) o(cream,0,-29,10,9)
   r(ink,-6,-32,4,5) r(ink,2,-32,4,5) r(cream,-5,-24,10,7)
  elseif k=='fire' then F.house(0x964031,.78)
  elseif k=='tent' then
   p(0xeeb17a,-28,-3,-27,-28,0,-62,27,-28,28,-3)
   p(cream,-34,-27,0,-63,34,-27) p(0xb73d3f,-8,-27,0,-63,9,-27)
   p(0x50283a,-13,-2,0,-27,13,-2)
  end
  if k=='fire' or k=='revenge' then
   p(0xff5b2d,4,-9,0,-46,12,-34,19,-61,34,-27,27,-10)
   p(0xffdb54,9,-9,10,-31,18,-24,21,-44,28,-20,23,-9)
  end
 end
 g.pop()
end
-- Полка использует те же малоразмерные спрайты, что и поле.
local icons={}
function F.icon(k,x,y)
 if not icons[k] then
  local tile=g.newCanvas(46,46) tile:setFilter('nearest','nearest')
  g.push('all') g.setCanvas(tile) g.origin() g.setLineStyle('rough') g.clear(0,0,0,0)
  F.draw(k,23,38,k=='lair' and .22 or .43)
  g.pop() icons[k]=tile
 end
 g.push('all') A.c(0xffffff) g.setBlendMode('alpha','premultiplied')
 g.draw(icons[k],x-46,y-76,0,2) g.pop()
end
return F
