local g=love.graphics
local C=require 'engine.camera'
local writer,desk,props=require 'writer',require 'world.desk',require 'world.objects'
local mask,edge
return function(k,x,y,s,t)
 if not mask then
  mask=g.newCanvas(600,540)
  mask:setFilter('nearest','nearest')
  edge=g.newShader([[
   extern bool person;
   float sampleAt(Image m, vec2 uv, vec2 d){
    return Texel(m,uv+d/vec2(600.,540.)).a;
   }
   vec4 effect(vec4 c,Image m,vec2 uv,vec2 pixel){
    vec2 pos=uv*vec2(600.,540.);
    if(person && pos.x>=160. && pos.x<178. && pos.y>=304. && pos.y<496.) return vec4(0.);
    if(Texel(m,uv).a>.5) return vec4(0.);
    float a=0.;
    for(int i=-1;i<=1;i++){
     for(int j=-1;j<=1;j++){
      vec2 d=vec2(float(i),float(j));
      a=max(a,sampleAt(m,uv,d*3.));
      a=max(a,.20*sampleAt(m,uv,d*6.));
     }
    }
    return vec4(1.,.80,.42,.88*a);
   }
  ]])
 end
 local ox,oy=x-16,y-16
 if k==1 or k==3 then ox,oy=s.x-16,332 end
 g.push('all') g.origin() g.setScissor() g.setCanvas(mask) g.clear()
 if k==1 or k==3 then
  g.translate(16,64) g.scale(6)
  if k==1 then writer.paint(t,s.coat+1,s.age==1)
  else desk('table',s.desk==1,s.lamp>.01,t) writer.box(0x361e23,24,40,3,32) end
 elseif k==5 then g.translate(115,105) props.board()
 elseif k==2 then g.translate(16,145) props.case() end
 g.pop()
 edge:send('person',k==1)
 g.push('all') g.setColor(1,1,1) g.setShader(edge)
 g.draw(mask,(ox-C.left)*C.zoom,(oy-C.top)*C.zoom,0,C.zoom,C.zoom)
 g.pop()
end
