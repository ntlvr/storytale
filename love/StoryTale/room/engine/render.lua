local g=love.graphics
local C=require 'engine.camera'
local shell,city,props=require 'world.shell',require 'world.city',require 'world.objects'
local flora,life,desk,writer=require 'world.foliage',require 'world.life',require 'world.desk',require 'writer'
local R=writer.box
local scene,shader
local sin,floor=math.sin,math.floor
local function init(h)
 if scene then
  scene.wall:release() scene.bg:release() scene.actors:release()
 end
 scene={home=h,wall=shell(h),bg=g.newCanvas(h.width,941),actors=g.newCanvas(h.width,941)}
 shader=shader or g.newShader('engine/light.glsl')
end
local function shadow(x,y,r)
 g.setColor(.024,.019,.063,.56) g.ellipse('fill',x,y,r,13)
end
return function(h,s,t,awake,art,phase,empty,debugging)
 if not scene or scene.home~=h then init(h) end
 local center=C.left+836/C.zoom
 local sun=math.max(0,math.min(1,(phase-.53)*6,(.96-phase)*6))
 local dusk=math.max(s.dusk,math.max(0,1-math.min(phase,1-phase)*5)*.92)
 local moon={-500,0}
 local wins,lights,colors={},{},{}
 local function add(x,y,r,power,color,flicker,shadowed)
  if power<=0 then return end
  lights[#lights+1]={x,y,r,power*(1+flicker*(sin(t*9+x)+.65*sin(t*14)))}
  colors[#colors+1]={color[1],color[2],color[3],shadowed and 1 or 0}
 end
 g.push('all') g.origin() g.setCanvas(scene.bg) g.clear()
 for _,v in ipairs(h.windows) do
  local mx,my=city(t,phase,math.max(sun,dusk),s.date.weights,v,center,s.weather)
  if not v.side then moon={mx,my} end
  wins[#wins+1]={v.x+v.w/2,v.y+v.h/2,v.w,v.h}
 end
 g.setCanvas(scene.actors) g.clear()
 if not empty then

  for _,obj in ipairs(h.objects) do
   local id,x,y=unpack(obj)
   if y>=800 and id~='rug' then shadow(x+(id=='bed' and 266 or id=='shelf' and 124 or id=='case' and 100 or 30),y,id=='bed' and 300 or 121) end
   g.push() g.translate(x,y) props[id](t,h,awake or s.secret~=nil,s) g.pop()
   if id=='stove' then add(x,y-138,226,s.fire,{1,.31,.06},.082,true)
   elseif id=='lamp' then add(x,y-136,320,s.lamp2,{1,.58,.22},.017,true) end
  end
  for _,v in ipairs(h.windows) do
   if v.blinds then
    g.push() g.translate(v.x-40,v.y-86) g.scale(3)
    flora.vine(1,0,65,t,1) flora.vine(-10,0,93,t,-1)
    flora.vine(v.w/3+24,0,55,t,1) g.pop()
   end
  end
  life.plant(s.plant,t)
  shadow(s.x+250,828,296)
  g.push() g.translate(s.x,396) g.scale(6)
  for _,part in ipairs({'seat','table','paper','books','lamp'}) do
   if part~='lamp' or s.fixture==1 then desk(part,s.desk==1,s.lamp>.01,t) end
  end
  writer.paint(t,s.coat+1,s.age==1)
  R(0x361e23,24,40,3,32) R(0x71402a,25,42,1,28)
  g.pop()
  if s.fixture==1 then
   add(s.x+399,526,360,s.lamp,{1,.5,.13},.036,true)
   for i=1,36 do
    g.setColor(1,.87,.59,s.lamp*(.24+.23*sin(i+t*1.5)))
    g.rectangle('fill',floor(s.x+215+i*8+19*sin(t*.6+i)),floor(604-(i*31+t*9)%265),3,3)
   end
  end
  art.scene()
 end
 g.pop()
 shader:send('actors',scene.actors) shader:send('outside',scene.bg)
 shader:send('size',{h.width,941}) shader:send('moon',moon)
 shader:send('windows',unpack(wins)) shader:send('panes',#wins)
 shader:send('count',#lights)
 if #lights>0 then shader:send('lights',unpack(lights)) shader:send('colors',unpack(colors)) end
 shader:send('season',s.date.weights)
 shader:send('ambient',s.ambient) shader:send('dawn',sun) shader:send('dusk',dusk)
 shader:send('view',{center,C.top+470/C.zoom,C.zoom})
 g.push('all')
 local a,b=g.transformPoint(0,0) local x,y=g.transformPoint(1672,941)
 g.setScissor(a,b,x-a,y-b)
 g.scale(C.zoom) g.translate(-C.left,-C.top)
 g.setColor(1,1,1) g.setShader(shader) g.draw(scene.wall) g.setShader()
 if not empty then
  if s.secret then require('post')(t,s.secret,h.windows[#h.windows]) end
  for _,u in ipairs(h.front) do
   local fx=u+.21*(u-center)
   if math.abs(fx-center)<1050 then flora.foreground(t,fx) end
  end
 end
 if debugging then
  g.setLineWidth(2) g.setColor(.33,1,.76)
  for _,v in ipairs(h.windows) do g.rectangle('line',v.x,v.y,v.w,v.h) end
  for _,p in ipairs(h.objects) do g.circle('line',p[2],p[3],8) end
  g.line(0,805,h.width,805)
  g.setColor(1,.6,.2) g.rectangle('line',s.x,396,552,432)
  for _,p in ipairs(lights) do g.circle('line',p[1],p[2],p[3]) end
 end
 g.pop()
end
