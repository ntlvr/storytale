-- Отдельная миниатюра на латунной подставке. Поворот относительно
-- ног, чтобы смена направления не вызывала скачка. Светлый кант строим
-- при кэшировании силуэта, поэтому граница повторяет и перо, и оружие.
local B=require 'study.brush'
local g=love.graphics
local box,oval,line=B.box,B.oval,B.line
local ink,edge,brass=0x111528,0xf7e4aa,0xd88a3a
local blue,navy,steel=0x315ea6,0x192749,0x586282
local face=0xc7d6de
local K={}
local function boot(x,y)
 box(ink,x-6,y-26,12,26) box(ink,x-6,y-6,17,6)
 box(0x412d39,x-4,y-11,8,9) box(0x865245,x-3,y-10,2,8)
 box(0x3a3042,x-5,y-4,14,3) box(0xa67758,x-2,y-5,8,2)
 box(steel,x-4,y-19,9,10) box(face,x-4,y-17,3,7)
 box(0x65708a,x-6,y-20,12,6) box(0xdadecd,x-6,y-20,6,2)
end
local function blade()
 line(ink,16,-26,32,-58,5) line(0x616589,18,-30,33,-60,3)
 line(0xf6df9f,17,-31,32,-60,2) line(0xc4e1ec,19,-33,33,-60)
 line(ink,13,-37,25,-30,4) line(brass,13,-38,26,-31,2)
 box(edge,13,-39,3,2)
 oval(ink,16,-30,6,5) oval(steel,16,-31,5,4)
 for i=0,2 do box(face,14+i*2,-34+i,1,4) end
end
local function paint()
 -- Плащ, с разворотом к дальнему плечу.
 for j=0,36 do
  local a=-10-math.floor(.31*j+6*math.sin(j*.11))
  box(ink,a-3,-46+j,23,1)
  box(navy,a-1,-46+j,21,1)
  box(blue,a,-46+j,7,1)
  box(0x5781ae,a,-46+j,2,1)
  box(0x263b7b,a+11,-46+j,4,1)
 end
 boot(8,0) boot(-8,1)
 box(ink,-10,-47,22,26) box(steel,-8,-46,19,22)
 box(blue,-6,-44,14,27) box(navy,4,-45,4,27)
 box(0x252032,-8,-29,21,5) box(0x844533,-5,-28,16,2)
 box(brass,1,-29,5,5) box(edge,2,-29,3,2)
 oval(ink,10,-42,8,8) oval(steel,10,-43,7,6)
 box(face,8,-48,6,3) box(0x9698b3,14,-45,3,4)
 blade()
 -- Стальной шлем. Забрало и прорези видны сбоку, отсвет лампы
 -- на левой грани, холодное отражение на стороне реки.
 oval(ink,0,-58,14,15) oval(steel,0,-58,12,13)
 oval(0x919eb4,-3,-60,9,11) oval(face,-5,-62,6,8)
 box(0xfff3cc,-8,-66,3,7)
 box(ink,-3,-61,19,10) box(0x292741,-1,-58,15,4)
 box(edge,6,-58,3,2) box(0xffcd71,13,-58,2,2)
 box(0x32324c,-14,-64,30,4) box(0x999eac,-13,-64,26,2)
 box(0xffeabe,-12,-64,12,2)
 box(ink,0,-54,15,8) box(steel,1,-54,14,6)
 for i=2,14,4 do box(0xa8aabb,i,-54,2,6) end
 box(0xe2e5dc,12,-54,2,5)
 oval(ink,-6,-55,4,5) oval(brass,-6,-55,3,3) box(edge,-7,-57,2,2)
 -- Плюмаж и шарф.
 box(ink,-6,-75,7,7) box(brass,-5,-74,5,5)
 for i=0,24 do
  local h=math.floor(-74-7*math.sin(i*.17)+.023*i*i)
  local w=math.floor(2+3*math.sin(i*.13))
  box(0x522032,-2-i,h-w,1,2*w+2)
  box(0xb63236,-2-i,h-w,1,w+3)
  box(0xff8040,-2-i,h-w,1,2)
 end
 line(0x722333,-12,-49,7,-45,5)
 line(0xdd4335,-11,-50,7,-46,3)
 line(0xff9841,-8,-50,1,-48)
 oval(ink,-10,-41,9,8) oval(steel,-10,-42,8,7)
 box(face,-15,-47,10,3)
 -- Каплевидный щит с чеканным крестом.
 for j=0,28 do
  local r=math.floor(11*math.min(1,(30-j)/13))
  local x=-12+math.floor(j*.10)
  box(ink,x-r-1,j-41,2*r+3,1)
  if j>0 and j<28 then box(brass,x-r,j-41,2*r+1,1) end
  if r>2 and j>1 then
   box(navy,x-r+2,j-41,2*r-3,1)
   box(blue,x-r+2,j-41,r-1,1)
   box(0x6589b6,x-r+2,j-41,1,1)
   box(edge,x-r,j-41,1,1)
  end
 end
 line(0x14336c,-18,-24,-9,-35,2)
 box(0x0f2955,-9,-38,1,23)
 for _,d in ipairs{{-21,-38},{-3,-38},{-10,-16},{-19,-24},{-3,-24}} do
  box(0xfbd995,d[1],d[2],1,1)
 end
 box(edge,-13,-36,4,16) box(edge,-17,-32,13,4)
 box(0xfff4c2,-13,-36,2,13)
end
function K.new()
 local sprite=g.newCanvas(80,96) sprite:setFilter('nearest','nearest')
 g.push('all') g.origin() g.setCanvas(sprite) g.clear()
 g.translate(36,89) paint() g.pop()
 local image=g.newCanvas(80,96) image:setFilter('nearest','nearest')
 local rim=g.newShader([[
  vec4 effect(vec4 c,Image img,vec2 uv,vec2 p){
   vec4 body=Texel(img,uv);
   float m=0.;
   for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)
    m=max(m,Texel(img,uv+vec2(float(x)/80.,float(y)/96.)).a);
   return body+vec4(1.,.93,.69,1.)*(1.-body.a)*m;
  }
 ]])
 g.push('all') g.origin() g.setCanvas(image) g.clear()
 g.setColor(1,1,1) g.setShader(rim) g.draw(sprite) g.pop()
 return image
end
function K.draw(image,x,y,facing)
 B.contact(x,y+3,30)
 oval(ink,x,y,27,10)
 oval(0x794131,x,y-1,26,9)
 for i=-23,23,4 do box(0xb37441,i+x,y-1,2,5) end
 oval(brass,x,y-4,27,9) oval(edge,x-2,y-5,24,8)
 oval(0x553238,x,y-5,23,7) oval(0x333449,x+1,y-5,20,6)
 g.setColor(1,1,1)
 g.draw(image,x,y-6,0,facing<0 and -1 or 1,1,36,89)
end
return K
