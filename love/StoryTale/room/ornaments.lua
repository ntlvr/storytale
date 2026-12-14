-- Miniature objects, painted once on a 44 px grid.
local g=love.graphics
local function tint(n)
 g.setColor(math.floor(n/65536)/255,math.floor(n/256)%256/255,n%256/255)
end
local function r(n,x,y,w,h) tint(n) g.rectangle('fill',x,y,w,h) end
local function p(n,...) tint(n) g.polygon('fill',...) end
local function e(n,x,y,w,h) tint(n) g.ellipse('fill',x,y,w,h,24) end
local ink,brown,brass,cream,light=0x21161d,0x724430,0xd39a51,0xf1d39b,0xffedbc
local function tilt(rad)
 g.translate(22,22) g.rotate(rad) g.translate(-22,-22)
end
local function book(green)
 tilt(green and .24 or .12)
 local cover=green and 0x384d48 or 0x72372b
 local trim=green and 0x708071 or 0xac5b39
 r(ink,7,4,30,38) r(0x4e3026,8,6,28,34)
 r(0xb48256,10,34,25,5) r(cream,11,34,24,3) r(0x78553b,11,36,22,1)
 r(ink,7,2,30,34) r(cover,8,3,28,31)
 r(trim,8,3,28,1) r(trim,8,4,2,29) r(ink,12,4,1,30)
 r(0x402422,10,5,1,28)
 for _,y in ipairs({6,10,28,31}) do r(brass,8,y,4,1) end
 for i=0,8 do
  r(trim,15+2*i,6,1,1) r(trim,15+2*i,31,1,1)
  r(trim,15,7+3*i,1,1) r(trim,33,7+3*i,1,1)
 end
 if green then
  r(brass,19,12,11,9) r(0x98673c,20,13,9,7)
  r(cream,21,15,7,1) r(brass,22,17,5,1)
  r(0x8d2a23,15,35,4,8) r(0xd45635,16,35,1,7)
 else
  r(ink,5,16,34,7) r(0x94472c,6,17,32,4) r(trim,6,17,30,1)
  r(ink,20,14,10,10) r(brass,21,15,8,8) r(light,21,15,8,1)
  r(0x512824,23,17,5,4) r(cream,26,19,4,1)
  for x=9,17,4 do r(ink,x,19,1,1) end
 end
end
local function mail()
 tilt(-.07)
 r(ink,1,8,42,29) r(0xc68e55,2,9,40,26)
 p(0xe6bd80,2,10,21,23,2,34) p(0xe6b880,41,10,23,23,41,34)
 p(brown,2,35,22,18,42,35) p(cream,2,35,22,20,42,35)
 p(brown,2,10,22,28,42,10) p(0xf5d399,2,9,22,25,42,9)
 r(light,2,9,39,1)
 e(0x582021,22,23,6,6) e(0xb53a25,22,22,5,5)
 e(0xe66435,22,22,4,4) e(0x8b2620,22,22,3,3) r(cream,20,19,2,1) r(brass,21,22,2,1)
end
local function news()
 tilt(-.15)
 r(ink,3,6,38,34) r(0xab784e,4,6,36,33)
 r(0x624230,6,4,34,33) r(0xe5c394,7,5,32,31)
 r(brown,9,7,28,1) r(brown,9,14,28,1)
 for x=9,35,3 do r(0x553829,x,9,2,(x%2)+3) end
 for i=0,2 do
  local x=9+i*10
  for j=0,8 do r(j%4==0 and brown or 0xa47b54,x,16+j*2,8-j%3,1) end
 end
 r(0x6f4a33,9,16,8,9) p(0xad865e,9,24,13,18,17,24)
 r(cream,7,5,32,1) r(0xf6dca9,7,6,1,29)
end
local function photo()
 tilt(.12)
 r(ink,6,1,32,42) r(0xd9b381,7,2,30,39) r(light,7,2,30,1)
 r(0x563830,9,5,26,32) r(0x947255,10,6,24,30)
 e(0x4c352d,21,34,11,5)
 p(0xe9c99b,17,26,23,27,28,35,12,35)
 r(0xb17a56,18,20,6,9)
 p(0xe6b87c,17,12,28,13,28,19,31,22,28,22,27,26,22,26,16,19)
 e(0x322425,20,14,9,7) e(0x372828,16,18,5,6)
 p(0x392622,20,14,29,12,27,15,23,15,21,23,18,22)
 e(0xca9368,20,20,2,2) r(ink,26,18,2,1)
 r(0x694334,15,10,6,1) r(0x694334,13,12,3,1)
 p(0x342527,10,36,11,31,17,26,24,36)
 p(0x523831,27,36,26,28,33,32,34,36)
 r(light,10,38,24,1)
end
local function coins()
 for _,v in ipairs({{21,12,4},{11,27,2},{31,29,2}}) do
  local x,y,n=unpack(v)
  for i=n,1,-1 do
   local a=y+i*4-4
   e(ink,x,a+3,11,6) e(0x98522d,x,a+2,10,5)
   for j=-6,6,4 do r(brass,x+j,a+3,2,3) end
   e(0xffd57d,x,a,10,4) e(0xc8883c,x,a,7,3) e(0xedb454,x,a,6,2)
   r(light,x-7,a-2,6,1)
  end
 end
end
local function feather()
 p(0xa77d52,4,42,15,22,28,8,41,2,37,17,25,30,13,32)
 p(light,9,35,16,19,27,8,41,2,31,15)
 p(cream,13,31,40,4,35,17,25,26)
 p(0x151524,12,23,20,19,13,20)
 p(0x151524,24,23,36,17,34,21)
 p(0x151524,20,27,29,25,27,29)
 p(0x996d43,4,42,35,9,9,40)
 p(light,3,42,6,36,31,13)
end
local cache={}
local painters={function() book(false) end,mail,function() book(true) end,news,photo,coins,feather}
return function(i,x,y,size)
 if not cache[i] then
  g.push('all') g.origin() g.setScissor()
  local canvas=g.newCanvas(44,44) canvas:setFilter('nearest','nearest')
  g.setCanvas(canvas) g.clear()
  painters[i]()
  g.pop() cache[i]=canvas
 end
 g.setColor(1,1,1) g.draw(cache[i],x,y,0,size/44)
end
