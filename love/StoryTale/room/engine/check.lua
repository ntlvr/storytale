return function(C,s,h,focus,selectRoom,save,reload)
 local S=require 'sim.session'
 local O=require 'overlay'
 O.verifySizes()
 require('engine.checkideas')()
 local function click(x,y,button)
  local z=math.min(love.graphics.getWidth()/1672,love.graphics.getHeight()/941)
  love.mousepressed(love.graphics.getWidth()/2+(x-836)*z,love.graphics.getHeight()/2+(y-470.5)*z,button or 1,false,1)
 end
 assert(S.paused and S.c.money==120)
 for i,id in ipairs({'menu','mail','budget','journal','author'}) do
  click(836,470,2) assert(S.panel=='wheel')
  local a=2*math.pi*(i-1)/5-math.pi/2
  click(836+103*math.cos(a),470+103*math.sin(a)) assert(S.panel==id)
  love.keypressed('escape') assert(not S.panel)
 end
 love.keypressed('escape') assert(S.panel=='menu') love.keypressed('escape')
 for i,home in ipairs(require 'world.homes') do
  selectRoom(i)
  for _,o in ipairs(home.objects) do
   if o[1]=='board' then
    C.wheel(3,o[2]-C.left) C.update(3,0)
    O.draw(s.date,0,0,home,s,1,true)
    click((o[2]-C.left)*C.zoom,(o[3]-C.top)*C.zoom)
    assert(S.panel=='mail') S.action('close')
   end
  end
 end
 selectRoom(1)
 O.draw(s.date,0,0,h,s,1)
 click(836,890) assert(S.panel=='author') S.action('close')
 print('Radial menu, ink bar, Escape and zoomed mail boards OK')
 for i=2,4 do
  O.draw(s.date,391,38)
  click(389,38) assert(not S.paused and S.c.speed==i)
 end
 click(338,38) assert(S.c.speed==1)
 click(287,38) assert(S.paused)
 click(1570,40) assert(S.panel=='budget')
 S.slide=1 O.draw(s.date,0,0)
 click(451,323) click(125,431)
 assert(S.c.job==3 and S.c.food==1)
 click(1090,400) assert(S.panel==nil)
 love.keypressed('space') S.update(3)
 assert(S.c.day==7 and S.c.money>120)
 click(1570,40) S.update(3) assert(S.c.day==7)
 S.action('close') love.keypressed('n') assert(S.paused and S.c.day==14)
 S.action('face3') S.action('lang') S.save()
 local expected=S.sim.encode(S.c)
 S.load(false) assert(S.face==3 and S.paused and S.sim.encode(S.c)==expected)
 love.filesystem.write('career-07.dat','truncated')
 S.load(false) assert(S.message=='restored' and S.sim.encode(S.c)==expected)
 S.action('reset') assert(S.c.day==14)
 assert(S.draft and S.c.crown==5)
 love.keypressed('escape') assert(not S.draft and S.sim.encode(S.c)==expected)
 S.action('reset')
 S.update(3) love.keypressed('n') assert(S.c.day==14 and not S.save())
 O.draw(s.date,0,0)
 assert(O.hit(66,351)~='talent1' and O.hit(580,887)~='begin')
 local pen=require 'penname'
 assert(pen.initial('Егор Бланский')=='Е.Бланский')
 assert(pen.initial('Якон Торский')=='Я.Торский')
 assert(pen.initial('Монолог')=='')
 click(838,215)
 assert(S.draft.typed==0 and S.draft.name~='')
 S.update(.22)
 assert(#pen.display(S.draft)>0 and pen.display(S.draft)~=S.draft.name)
 S.update(3)
 assert(pen.display(S.draft)==S.draft.name)
 S.draft.name=''
 click(500,226)
 love.textinput('Иван | Ж') love.keypressed('backspace') love.textinput('Я')
 O.draw(s.date,354,351)
 assert(S.draft.crown==1 and O.hit(354,351)=='talent2')
 O.draw(s.date,180,540,nil,nil,.01)
 O.draw(s.date,550,546,nil,nil,.04)
 assert(S.draft.shown==1)
 click(354,351)
 O.draw(s.date,782,700,nil,nil,.06)
 O.draw(s.date,782,700,nil,nil,.2)
 assert(S.draft.genre==1 and S.draft.shown==8)
 click(782,700)
 O.draw(s.date,0,0) click(585,807)
 assert(S.draft.confirm and S.c.day==14)
 love.keypressed('return') love.keypressed('escape')
 assert(S.draft and not S.draft.confirm and S.c.day==14)
 love.keypressed('return')
 O.draw(s.date,0,0)
 click(1000,560)
 assert(not S.draft and S.c.day==0)
 S.load(false)
 assert(S.c.name=='Иван | Я' and S.c.crown==2 and S.c.skills[2]==20 and S.c.skills[5]==10)
 assert(S.c.lang==2 and S.c.genre=='dystopia' and S.paused)
 assert(S.sim.encode(S.sim.decode(love.filesystem.read('career-07.dat.bak')))==expected)
 love.filesystem.remove('career-07.dat') love.filesystem.remove('career-07.dat.bak')
 S.load(false) assert(S.draft.first)
 love.keypressed('escape') love.textinput(string.rep('ё',45))
 assert(require('utf8').len(S.draft.name)==40)
 love.keypressed('return') S.load(false) assert(S.c.name==string.rep('ё',40))
 S.action('speed4') S.update(2) assert(S.paused and S.c.day==56)
 print('HUD, budget, pause, week, low balance, backup and reset OK')
 local function drawBook() O.draw(s.date,0,0,h,s,1) end
 drawBook() click(111,890)
 assert(S.panel=='ideas')
 S.c.insp=75
 S.book.genre=1
 drawBook() love.wheelmoved(0,1) drawBook()
 assert(S.book.genre==8)
 S.action('generate') assert(S.c.insp==75 and S.book.screen=='list')
 love.keypressed('right') assert(S.book.genre==1)
 S.update(.6) drawBook() click(1080,377) S.update(.6) drawBook()
 assert(S.book.genre==2)
 click(1150,790)
 assert(S.book.mode=='choose' and S.c.insp==45 and #S.c.ideas==1)
 for act=1,3 do
  S.update(1) drawBook()
  local n=#S.c.ideas[1].options
  click(836-(n-1)*232.5,440)
  assert(S.book.mode=='grow')
  S.update(.65) drawBook() assert(S.book.depart)
  S.update(.15) drawBook()
  assert(#S.c.ideas[1].cards>=2*act)
  -- Exercise timed growth and skip with variable act sizes.
  assert(S.book.mode=='grow' and not S.book.hold)
  S.update(.35) drawBook()
  assert(S.book.board.count==#S.c.ideas[1].cards)
  assert(S.book.duration/S.book.rate<=8/3)
  if act==2 then S.update(20) else click(1460,870) end
 end
 S.update(2) drawBook() assert(S.book.mode=='end')
 click(1430,865) drawBook() assert(S.book.read==1)
 love.keypressed('escape') drawBook()
 love.keypressed('escape') drawBook() assert(S.book.records)
 click(940,322) drawBook() assert(S.book.mode=='end' and S.c.insp==45)
 love.keypressed('f9') assert(not S.panel)
 -- Keep persistence and simulation tests independent of the removed screens.
 local ideas=require 'sim.ideas'
 local story=ideas.new(S.c,2,973)
 for j=1,3 do story=ideas.choose(story,1) end
 S.c.ideas={story}
 assert(S.save()) S.load(false) assert(S.c.ideas[1].raw==story.raw)
 require('engine.checkwriting')(S,story.raw)
 C.pan(-1e6) C.update(3,0) assert(C.left==0)
 C.wheel(7,836) C.update(3,0)
 assert(math.abs(C.world(836,0)-836)<1)
 C.pan(1e6) C.update(3,0) assert(math.abs(C.world(1672,0)-h.width)<1)
 focus(true) assert(C.zoom==1 and C.left==s.x+215-836)
 local lamp=s.fixture
 love.keypressed('r') assert(lamp~=s.fixture) love.keypressed('r')
 s.x=s.x-28
 love.keypressed('tab') assert(C.width~=h.width)
 save()
 love.keypressed('escape') S.slide=1
 assert(S.panel=='menu')
 O.draw(s.date,0,0,h,s,1)
 click(401,363) assert(s.sound==0 and love.filesystem.read('audio-enabled.txt')=='0')
 love.keypressed('m') assert(s.sound==1)
 love.keypressed('m') assert(s.sound==0)
 local txt=assert(love.filesystem.read('scene.txt'))
 assert(txt:match('home 2') and txt:match('layout 1 ') and txt:match('layout 2 '))
 local restored,id=reload()
 assert(id==2 and restored.sound==0)
 selectRoom(1) assert(restored.x==h.work-28)
 print('camera, zoom, fixture, room switch and layout reload OK')
 local q=require 'sim.quality'
 local n=0
 for line in io.lines('parity.txt') do
  local t={}
  for v in line:gmatch('%S+') do t[#t+1]=assert(tonumber(v)) end
  assert(#t==46)
  local cards={}
  for i=19,33,7 do cards[#cards+1]={tier=t[i],dil=t[i+1],pts={unpack(t,i+2,i+6)}} end
  local m=q.evaluate(cards,{unpack(t,14,18)},{pure=t[1]==1,dirty=t[2]==1,drafts=t[3]==1,
   lit=t[4],read=t[5],mul=t[6],roll1=t[7],roll2=t[8]})
  local result={m.lit,m.read,m.match,m.seam,q.launch(m.read,unpack(t,9,13))}
  for i,v in ipairs(result) do
   local expected=t[i+39]
   assert(math.abs(v-expected)<=math.max(1e-7,math.abs(expected)*1e-10),('row %d field %d: %.12g expected %.12g'):format(n+1,i,v,expected))
  end
  n=n+1
 end
 assert(n==256) print(n..' cases x 7 metrics OK')
end
