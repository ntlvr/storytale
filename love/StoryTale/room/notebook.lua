local g=love.graphics
local S=require 'sim.session'
local ink,cream,gold,dim,teal,edge,rose=0x101729,0xffeaca,0xf2b964,0xa3aec8,0x7cd6d1,0x424a62,0xffa28a
local roman={'I','II','III'}
local atlas,quads

local function art(genre,x,y,size,height)
 if not atlas then
  atlas=g.newImage('chapters.png')
  local w,h=atlas:getDimensions()
  quads={}
  for i=1,2 do quads[i]=g.newQuad((i-1)*w/4+7,7,w/4-14,h/2-14,w,h) end
 end
 local q=quads[genre]
 local _,_,w,h=q:getViewport()
 g.setColor(1,1,1)
 g.draw(atlas,q,x,y,0,size/w,(height or size)/h)
end
return function(ui)
 local rect,text,area,button,plate,font=ui.rect,ui.text,ui.area,ui.button,ui.plate,ui.font
 local function pager(b,count,x)
  b.pages=math.max(1,count)
  b.page=math.min(b.page,b.pages)
  if b.pages==1 then return end
  if b.page>1 then button('prev','‹',x,783,57) end
  text(b.page..' / '..b.pages,x+118,805,23,dim,.5)
  if b.page<b.pages then button('next','›',x+180,783,57) end
 end
 local story=require('story_stage')(ui)
 local picker=require('genre_picker')(ui,art)
 local function list(b)
  local items=S.c.ideas or {}
  text('Сохранённые идеи',172,224,32,gold)
  text('Выбери запись, чтобы открыть историю.',172,295,22,dim)
  button('newIdea','К выбору жанра',172,383,484,true)
  rect(edge,708,202,2,627)
  text('Идеи',762,224,32,cream)
  text(tostring(#items),1498,224,29,dim,1)
  if #items==0 then
   text('Пока ни одной записи.',762,333,28,cream)
   text('Здесь останутся и наброски, и готовые истории.',762,381,23,dim)
  end
  pager(b,math.ceil(#items/5),1010)
  for j=1,5 do
   local i=(b.page-1)*5+j
   local v=items[i]
   if not v then break end
   local y=273+98*(j-1)
   local hot=area('record'..i,753,y,763,90)
   rect(hot and 0x343144 or 0x1a243a,753,y,763,90)
   art(v.genre,761,y+8,74)
   text(v.title or v.hero,856,y+29,ui.fit(v.title or v.hero,423,26),cream)
   text(ui.genres[v.genre]..'   ·   № '..(#items-i+1),856,y+62,20,dim)
   text(#v.path==3 and 'Синопсис готов' or 'Акт '..roman[#v.path+1],1494,y+44,23,#v.path==3 and teal or gold,1)
  end
 end
 return function(insp,cap,mx,my)
  local b=S.book
  area('block',0,0,1672,941)
  if b.screen=='story' then return story(b,S.c.ideas[b.index],mx,my) end
  if not b.records then
   rect(ink,-1500,70,5000,4200,.29)
   return picker(b,S.c,insp,cap)
  end
  rect(ink,-1500,-1500,5000,4200,.76)
  plate(120,70,1432,810)
  button('back','‹  К жанрам',170,110,190)
  text('Записная книжка',836,132,39,cream,.5)
  button('close','×',1452,110,46)
  rect(edge,170,176,1328,2)
  list(b)
 end
end
