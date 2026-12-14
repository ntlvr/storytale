local g=love.graphics
local R,L=require('writer').box,require('writer').stroke
local life=require 'world.life'
local sin,floor=math.sin,math.floor
local ink,wood,edge,brass=0x13131e,0x56312e,0x8c5140,0xe5a158
local books={0x704036,0x835746,0x465169,0x875057,0x41574f,0x936839}
local M={}
function M.bed(t,h,awake)
 local rich=h.style=='damask'
 R(ink,2,-108,557,55)
 for _,x in ipairs({0,536}) do
  local height=x==0 and 293 or 176
  R(ink,x,-height,20,height)
  R(0x464051,x+11,-height,5,height-10)
  R(0x6e4839,x-3,-height,26,10) R(brass,x,-height-8,19,8)
  R(ink,x-3,-12,26,12)
 end
 R(0x714146,19,-101,517,19) R(0xb17150,20,-102,516,5)
 R(0x88716a,20,-140,516,36) R(0xd7ad87,20,-143,516,23)
 for i=1,5 do
  local x=19+i*21
  R(0xa8847d,x,-156,130,14)
 end
 R(0xcda78c,28,-177,165,24) R(0xecc599,43,-187,122,16)
 R(0xffdfaa,65,-187,73,6)
 local base=rich and 0x31685f or 0x7f3743
 local hi=rich and 0x609581 or 0xb15a54
 R(base,180,-158,356,80) R(base,199,-86,319,18)
 R(hi,185,-158,347,9)
 for i=0,8 do
  local x=201+i*38 local len=33+floor(20*sin(i*21))
  R(0x261c2e,x,-75-len,11,len+8)
  R(hi,x+11,-91-len,6,len+16)
 end
 R(0xd89a72,210,-157,9,86) R(0xe5aa7f,229,-157,5,86)
 R(0x412432,181,-155,14,70)
 for j=0,4 do R(hi,320+j*14,-127-j*4,30,4) end
 g.push() g.translate(294,-217) life.cat(t,awake) g.pop()
end
M['case']=function()
 R(ink,0,-116,199,116) R(0x5b3430,7,-110,186,102)
 R(0x704036,17,-104,166,83) R(0x40252b,18,-98,156,77)
 R(ink,65,-130,67,15) R(0x734334,67,-130,60,6)
 for _,x in ipairs({19,160}) do
  R(0x311f20,x,-106,17,101) R(0xa77045,x,-105,18,18) R(0x88603d,x,-23,17,15)
 end
 R(0xc5884a,86,-70,23,15)
end
function M.stack()
 for i=0,7 do
  local x=floor(10*sin(i*7)) local w=104-i*4 local y=-23*(i+1)
  R(ink,x,y,w,23) R(books[i%6+1],x+3,y+2,w-6,18)
  R(0xbe9668,x+(i%2==0 and 9 or 31),y+6,w-39,11)
  R(0xe5b77e,x+13,y+9,10,4)
 end
end
function M.shelf()
 R(ink,0,-510,248,510)
 R(wood,6,-505,235,476)
 R(0x241b26,19,-497,208,449)
 for i=0,4 do
  local y=-50-i*89
  for j=0,9 do
   local x=22+j*20 local k=i*11+j local height=49+floor(11*sin(k*13)+12)
   if i<4 or j<6 then
    R(books[1+(k*5+i)%6],x,y-height,17,height)
    R(0x292238,x,y-height,4,height)
    R(0xc39860,x+5,y-height+8,10,4)
    if j%3==1 then R(0xc39860,x+6,y-15,9,5) end
   end
  end
  R(edge,11,y,219,9) R(ink,16,y+9,211,6)
 end
 R(edge,-7,-514,260,12) R(0xb7754d,-7,-514,260,4)
end
function M.cabinet()
 R(ink,0,-263,282,262) R(wood,8,-257,265,233)
 R(edge,-8,-264,296,12)
 for i=0,2 do
  local y=-242+70*i
  R(0x2d1a24,15,y,248,64) R(0x764131,20,y+6,239,53)
  R(edge,21,y+6,232,6) R(0x4c2926,30,y+16,212,34)
  for _,x in ipairs({55,190}) do R(brass,x,y+26,26,10) end
 end
end
function M.stove(t)
 R(ink,-28,-835,57,615) R(0x3f3132,-20,-830,40,607)
 R(0x64443c,-17,-830,6,611)
 for i=0,3 do R(ink,-34,-344-i*139,68,14) end
 for _,x in ipairs({-80,58}) do R(ink,x,-48,23,48) end
 R(ink,-90,-256,180,221) R(0x4e3330,-78,-242,156,195)
 R(0x2f2328,-70,-237,140,183) R(0x805041,-94,-255,188,13)
 R(0x865442,-91,-62,182,13) R(ink,-57,-200,114,105)
 for i=0,18 do
  local x=-50+i*5 local h=35+floor(12*sin(t*6+i*.7)+15*sin(t*4+i*5))
  R(0xcb441a,x,-102-h,5,h) R(0xffae22,x,-102-h*.63,5,h*.63)
 end
 for x=-45,46,22 do R(ink,x,-205,7,117) end
 R(0x996238,-54,-216,108,7)
end
function M.frame()
 R(ink,-105,-70,210,141) R(edge,-99,-65,197,129)
 R(0xc1925c,-91,-57,181,112) R(0x6b7a8b,-85,-51,170,100)
 R(0xe8bc8e,-85,-10,170,55) R(0xffe2ab,27,-25,23,20)
 for x=-85,80,5 do
  local y=17+floor(9*sin(x*.07))
  R(0x505679,x,y,5,49-y)
  local v=32+floor(12*sin(x*.041)) R(0x2c354e,x,v,5,49-v)
 end
end
function M.board()
 R(ink,-99,-89,198,178) R(wood,-94,-83,186,166) R(0x7f5341,-84,-73,166,141)
 for i=1,3 do
  g.push() g.translate(i==1 and -41 or i==2 and 38 or -8,i==3 and 34 or -31)
  g.rotate(i*.14-.29)
  R(0x442628,-36,-18,74,50) R(0xe8c694,-36,-24,71,48)
  L(0xab7157,-35,-22,1,1,3) L(0xab7157,34,-23,1,1,3)
  R(0xa52c26,-6,-29,13,11) g.pop()
 end
end
function M.rug()
 for i,c in ipairs({0x231522,0x803742,0xa96d45,0x542332,0xae6951,0x672837}) do
  local w=490-i*9
  R(c,-w,-53+i*5,2*w,106-i*10)
 end
 for i=-10,10 do
  for k=-3,3 do R(0xaf7150,i*42-5*(3-math.abs(k)),k*4,(3-math.abs(k))*10+4,4) end
 end
end
function M.lamp(t,h,awake,s)
 local on=s.lamp2>.01
 R(wood,-51,-12,102,12) R(brass,-12,-115,24,106)
 for j=0,16 do local w=42+j*2 R(on and (j%3==0 and 0xd29249 or 0xffce72) or (j%3==0 and 0x593845 or 0x896060),-w,-186+j*5,2*w,5) end
 R(on and 0xfff5a9 or 0x422d3a,-74,-108,148,7)
end
function M.clock(t)
 for i=-12,12 do
  local w=floor(math.sqrt(156-i*i))*5
  R(wood,-w,i*5,2*w,5) R(0xcdb58b,-w+11,i*5,2*w-22,5)
 end
 for i=0,11 do
  local a=i*math.pi/6
  local k=i%3==0 and 6 or 3
  R(wood,floor(41*sin(a))-2,-floor(43*math.cos(a))-2,k,k)
 end
 L(ink,0,0,29,-17,5) L(ink,0,0,37*sin(t*.13),-37*math.cos(t*.13),4)
end
function M.pile()
 R(ink,0,-115,154,115) R(wood,6,-110,140,100)
 L(edge,11,-105,135,-15,11) L(edge,11,-15,135,-105,11)
 R(edge,0,-116,155,11)
end
return M
