-- Небольшой словарь 2D-примитивов. Цвета в RGB как в overlay StoryTale.
-- Шрифты рисуются в двойном разрешении, геометрия интерфейса 1672×941.
local g=love.graphics
local A={}
local fonts={}
local names={book='cambria.ttc',serif='georgia.ttf',italic='georgiai.ttf',bold='georgiab.ttf',
 ui='cambria.ttc',heavy='cambria.ttc',red='segoepr.ttf'}
function A.font(size,face)
 local key=(face or 'book')..size
 if not fonts[key] then
  local file=io.open('C:/Windows/Fonts/'..names[face or 'book'],'rb')
  if file then
   local data=love.filesystem.newFileData(file:read('*a'),'face.ttf') file:close()
   fonts[key]=g.newFont(data,size,'normal',2)
  else fonts[key]=g.newFont(size) end
  fonts[key]:setFilter('linear','linear')
 end
 return fonts[key]
end
function A.c(n,a)
 g.setColor(math.floor(n/65536)/255,math.floor(n/256)%256/255,n%256/255,a or 1)
end
function A.rect(n,x,y,w,h,r,a)
 A.c(n,a) g.rectangle('fill',x,y,w,h,r or 0)
end
function A.oval(n,x,y,w,h,a)
 A.c(n,a) g.ellipse('fill',x,y,w,h,32)
end
function A.poly(n,...)
 A.c(n) g.polygon('fill',...)
end
function A.line(n,w,...)
 A.c(n) g.setLineWidth(w) g.line(...)
end
function A.txt(t,x,y,size,n,align,face,alpha)
 local f=A.font(size,face) g.setFont(f) A.c(n or 0xffedce,alpha)
 g.print(tostring(t),math.floor(x-f:getWidth(tostring(t))*(align or 0)),math.floor(y-f:getHeight()/2))
end
function A.wrap(t,x,y,w,size,n,face,align)
 local f=A.font(size,face) g.setFont(f) A.c(n or 0xffedce)
 g.printf(t,x,y,w,align or 'left')
 local _,rows=f:getWrap(t,w) return #rows*f:getHeight()
end
function A.glow(x,y,w,h,n,a)
 for i=1,28 do A.oval(n,x,y,w*i/28,h*i/28,a*(29-i)/406) end
end
-- Ступенчатые уголки и латунный двойной кант из overlay StoryTale.
function A.plate(x,y,w,h,hot,lit)
 local bg=lit and 0x492634 or hot and 0x302431 or 0x101528
 local trim=(hot or lit) and 0xffdd91 or 0xd6ac71
 local rect=A.rect
 rect(0x060812,x+4,y+7,w-8,h-3,0,.68)
 rect(bg,x,y+10,w,h-20) rect(bg,x+10,y,w-20,10) rect(bg,x+10,y+h-10,w-20,10)
 rect(hot and 0x48303a or 0x1c2136,x+7,y+5,w-14,math.min(18,math.floor(h*.37)),0,.52)
 rect(0x080d1a,x+8,y+h-8,w-16,4,0,.58)
 for _,i in ipairs({0,1}) do
  rect(trim,x+10,y+i*(h-2),w-20,2)
  rect(trim,x+i*(w-2),y+10,2,h-20)
  rect(0x554132,x+14,y+3+i*(h-7),w-28,1)
  for _,j in ipairs({0,1}) do
   g.push() g.translate(x+i*w,y+j*h) g.scale(1-i*2,1-j*2)
   rect(bg,4,4,9,9)
   rect(trim,10,0,2,7) rect(trim,7,6,5,2)
   rect(trim,6,7,2,5) rect(trim,0,10,7,2)
   rect(0xffdb94,4,4,3,3) rect(0x9c7446,11,11,2,2)
   g.pop()
  end
 end
end
return A
