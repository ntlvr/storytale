local g=love.graphics
local floor,sin=math.floor,math.sin
local function rect(c,x,y,w,h,a)
 g.setColor(floor(c/65536)/255,floor(c/256)%256/255,c%256/255,a or 1)
 g.rectangle("fill",floor(x),floor(y),w,h)
end
local mask,sky
local function make()
 sky=g.newCanvas(228,108) sky:setFilter('nearest','nearest')
 mask=g.newShader[[
 vec4 effect(vec4 c, Image tex,vec2 uv,vec2 coord){
  vec2 p=uv*vec2(684.,324.)+vec2(490.,137.);
  if(abs(p.x-669.)<8. || abs(p.x-836.)<8. || abs(p.x-1006.)<8. || abs(p.y-227.)<7.) discard;
  return Texel(tex,uv);
 }]]
end
return function(t,dusk)
 if not sky then make() end
 g.push('all') g.setCanvas(sky)
 for i=0,107 do
  local v=floor(i/6)/18
  g.setColor(.09+.34*v,.21+.32*v,.52+.22*v)
  g.rectangle('fill',0,i,228,1)
 end
 for i=0,64 do rect(0xc6defc,i*87%227,i*107%61,1,1,.41+.25*sin(i+t)) end
 for i=-1,3 do
  local x=(i*85+t*1.6)%340-85
  for j=1,74 do
   local h=floor(2+sin(j*.09)^2*8+sin(j*.24)*2+sin(j*1.9))
   rect(0x92b0f9,x+j,34+i*5-h,1,h,.24)
  end
 end
 for y=-8,8 do
  local w=floor(math.sqrt(67-y*y))
  rect(0xfff3d0,147-w,16+y,2*w+1,1)
 end
 for layer=1,3 do
  local w=layer*7+5
  for i=0,math.ceil(228/w) do
   local x=i*w-4
   local y=floor(45+layer*14+10*sin(i*3.78+layer*7)+6*sin(i*23))
   local c=({0x455994,0x293f76,0x172853})[layer]
   rect(c,x,y,w,110-y) rect(c,x+3,y-3,w-8,4)
   rect(c,x+4,y-7,2,6)
   if layer==3 then
    for j=0,w-1 do rect(c,x+j,y-7+math.abs(floor(j-w/2)*.54),1,9) end
    rect(c,x+16,y-13,4,13) rect(c,x+15,y-13,6,2)
   end
   for j=2,w-3,4 do for k=y+3,105,6 do
    local warm=sin(j*7+k*29+i*3+layer*77)>.75
    rect(warm and 0xffbb66 or 0x879ada,x+j,k,2,layer==1 and 1 or 3,warm and .85 or .23)
   end end
  end
 end
 for x=0,227 do
  rect(0x151d39,x,49-(x-100)^2*.0012,1,1)
  rect(0x151d39,x,53-(x-100)^2*.0013,1,1)
  if x%39<6 then rect(0xa5dcff,x,0,1,108,.04) end
 end
 for j=0,104 do
  rect(0xb8dfff,99-j,j,12,1,.095)
  rect(0xb8dfff,115-j,j,4,1,.08)
 end
 g.pop()
 g.setShader(mask) g.setColor(1,1,1) g.draw(sky,490,137,0,3) g.setShader()
end
