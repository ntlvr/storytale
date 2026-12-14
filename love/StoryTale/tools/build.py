from pathlib import Path
root=Path(__file__).resolve().parents[1]
s=(root/'reference/economy.html').read_text(encoding='utf8')
def swap(a,b):
 global s
 assert s.count(a)==1,(a,s.count(a))
 s=s.replace(a,b)
def block(a,b,c):
 global s
 i=s.index(a); j=s.index(b,i)
 s=s[:i]+c+s[j:]
swap('const petsOk=()=>HO().r>=4;', (root/'game/zoya.js').read_text(encoding='utf8')+'\n'+(root/'game/pets.js').read_text(encoding='utf8'))
swap('traceWeek();S.w++;','traceWeek();S.w++;petWeek();')
swap('S={v:1,name,w:0','S={v:1,pets:[],nextPet:0,name,w:0')
swap('cont(){S=load();S.spd=0;', 'cont(){S=load();S.spd=0;petInit();')
swap('S.house=3;S.food=0;', 'S.house=3;petMove();S.food=0;')
block(' // питомцы\n if(!petsOk()', ' // крупная мебель',' petMove();\n')
swap('const cabFits=c=>!cabReqTxt(c)', 'const cabFits=c=>!c.pet&&!cabReqTxt(c)')
swap('const shop=CAB.filter(c=>!c.lot', 'const shop=CAB.filter(c=>!c.pet&&!c.lot')
swap('мест под мебель ${slotsUsed()}/${slotsMax()}','мест под мебель ${slotsUsed()}/${slotsMax()} · питомцы ${residents().length}/${petMax()}')
swap('Мебель, полки, питомцы','Мебель и полки')
swap('function cabPanel(){const row=', 'function cabPanel(){return petPanel()+furniturePanel()}\nfunction furniturePanel(){const row=')
swap(' cab(d){cabBuy(d.v)}',' petop(d){petDialog(d)},cab(d){cabBuy(d.v)}')
swap('for(const id of S.cab)','for(const id of activeItems())')
for suffix in ['add(CAB.find(c=>c.id===id));','add(CAB.find(c=>c.id===id),null,\'мебель\');','{const c=cabDef(id);if(c&&c.wk)c.wk()}']:
 swap('for(const id of S.cab||[])'+suffix,'for(const id of activeItems())'+suffix)
swap('const cabUp=()=>(S.cab||[])','const cabUp=()=>activeItems()')
swap("(S.cab||[]).includes('p_parrot')","activeItems().includes('p_parrot')")
swap("cabOn('p_turtle')||(S.store||[]).includes('p_turtle')","S.pets.some(p=>p.type==='p_turtle')")
swap('Черепаха Гомер пережила хозяина.', 'Черепаха по-прежнему с тобой.')
swap('Её зовут Гомер. Переживёт автора.', 'Тихая спутница на всю карьеру.')
swap('if(!S||S.ended||S.modal)return;if(S.spd>0)',"if(!S||S.ended||S.modal||document.querySelector('dialog[open]'))return;if(S.spd>0)")
s=s.replace("'chernila-eco'","'storytale-pets-v1'")
(root/'StoryTale.html').write_text(s,encoding='utf8')
