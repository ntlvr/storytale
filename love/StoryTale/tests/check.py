from pathlib import Path
from playwright.sync_api import sync_playwright
import json
base=Path(__file__).resolve().parents[1]
f=base/'checks/probe.html'
expose="""window.qa={state:()=>S,petCommand,petWeek,petMove,petInit,cabEff,cabUp,pfx,slotsUsed,moveHouse,save,load,run:()=>Object.fromEntries(Object.keys(E2G).map(g=>[g,Array.from({length:20},()=>{const e=e2Run(g);return [e.r.end,JSON.stringify(e.syn).length]})])),catalog:()=>({genres:Object.keys(GEN),jobs:Object.keys(PROF),publishers:PUBS.length,houses:HOUSE.map(h=>h.id),items:ITEMS.length,room:CAB.length,cards:AC.cards.length,nodes:TREE.nodes.length,branches:TREE.branches.length,effects:Object.keys(TFX).length,e2:E2G})};"""
s=(base/'StoryTale.html').read_text(encoding='utf8')
f.write_text(s.replace('const fire=el=>',expose+'const fire=el=>'),encoding='utf8')
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(channel='chrome',headless=True)
  p=b.new_page(viewport={'width':1440,'height':900})
  p.set_default_timeout(2600)
  errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.goto(f.as_uri())
  def click(sel):p.locator(sel).first.click()
  click('[data-ui=new]')
  click('.genres label')
  click('[data-act=start]')
  p.evaluate('setSpeed(0)')
  click('[data-act=tab][data-v=shop]')
  click('.index button:has-text("Питомцы")')
  click('#pets summary')
  def pet(op,v):
   click(f'#pets [data-op="{op}"][data-v="{v}"]')
  def submit():click('dialog [type=submit]')
  pet('buy','cat')
  p.fill('dialog input','Барсик')
  submit()
  pet('buy','p_parrot')
  assert p.locator('dialog select').count()==1
  click('dialog [type=button]')
  assert p.evaluate('qa.state().pets.length===1 && qa.state().money===115')
  pet('buy','p_parrot')
  p.fill('dialog input','Кеша')
  p.select_option('dialog select','1')
  submit()
  print(p.evaluate('()=>[qa.state().pets,qa.state().cab,qa.state().money,qa.slotsUsed(),qa.pfx("xp_dia")]'),errors)
  assert p.evaluate('qa.state().money===75 && qa.slotsUsed()===1 && qa.pfx("xp_dia")===20')
  pet('away','2');submit()
  pet('home','1');submit()
  assert p.evaluate('qa.pfx("xp_dia")===0 && qa.cabEff().in===3 && qa.state().money===75')
  p.locator('#pets').first.screenshot(path=str(base/'checks/pets.png'))
  p.reload()
  click('[data-act=cont]')
  assert p.evaluate("qa.state().pets[0].name==='Барсик' && qa.state().pets[0].home && qa.state().pets[1].awayWeek===0")
  assert p.evaluate("""()=>{const s=qa.state();qa.moveHouse(3);s.w+=104;qa.moveHouse(1);
   if(!s.pets.every(p=>!p.home))return false;
   qa.petCommand('home',1);qa.petCommand('home',2);qa.moveHouse(0);
   if(!s.pets[0].home||s.pets[1].home)return false;
   s.store=['p_turtle'];s.petAway={ids:['p_dog'],w:s.w};qa.petInit();qa.petInit();
   return s.pets.length===4&&s.store.length===0&&!s.petAway&&qa.petCommand('rename',1,'Феликс')&&s.pets[0].name==='Феликс'
  }""")
  assert p.evaluate("""()=>{const s=qa.state();const start=s.w;
   s.w=start+26;qa.petWeek();qa.petCommand('away',1);qa.save();
   s.w=start+78;qa.petWeek();s.w=start+100;qa.petWeek();
   if(![26,4].every(n=>s.log.some(x=>x.t.includes('Кеша')&&x.t.includes('осталось '+n+' нед.'))))return false;
   s.w=start+104;qa.petWeek();
   if(!s.log.some(x=>x.t.includes('Кеша')&&x.t.includes('Последняя неделя')))return false;
   if(!qa.petCommand('home',2))return false;
   s.w++;qa.petWeek();if(s.pets.length!==2||!s.pets[1].home)return false;
   s.w=start+130;qa.petWeek();if(!s.pets.some(p=>p.id===1))return false;
   s.w++;qa.petWeek();return s.pets.length===1&&s.mail.some(m=>m.text?.includes('кис-кис'))
  }""")
  data=p.evaluate('qa.catalog()')
  runs=p.evaluate('qa.run()')
  for genre,rows in runs.items():
   assert all(size>10 for _,size in rows)
   print(genre,len(rows))
  assert not errors,errors
  print(data)
  (base/'checks/catalog.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
  b.close()
finally:f.unlink(missing_ok=True)




