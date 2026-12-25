"""Browser smoke test. A disposable copy and profile keep real PV notes untouched."""
import sys,tempfile,subprocess
from pathlib import Path
tmp=tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
d=Path(tmp.name)
page=d/'test.html'
number=16 if '--16' in sys.argv else 15 if '--15' in sys.argv else 14
reader='archive.html' if number==16 else 'index.html'
src=(Path(__file__).parent/f'checks{number}'/reader).read_text(encoding='utf8')
def chrome(probe='',name='',size='1360,880'):
 page.write_text(src.replace('</body>','<script>'+probe+'</script></body>'),encoding='utf8')
 shot=[f'--screenshot={Path(name).resolve()}'] if name else ['--dump-dom']
 proc=subprocess.run([r'C:\Program Files\Google\Chrome\Application\chrome.exe','--headless','--disable-gpu','--disable-background-networking','--no-first-run','--no-default-browser-check',f'--user-data-dir={d}/profile','--virtual-time-budget=1500','--hide-scrollbars','--force-device-scale-factor=1','--window-size='+size,*shot,page.as_uri()],capture_output=True,timeout=15)
 if name:
  print(proc.returncode,proc.stderr[-140:])
 else:
  print('Browser probe',proc.returncode)
  assert b'<body>PV_OK' in proc.stdout,(proc.stdout[-420:],proc.stderr[-200:])

def test(src):
 return "setTimeout(()=>{try{const ok=(test,t)=>{if(!test)throw Error(t)};"+src+";document.body.textContent='PV_OK'}catch(e){document.body.textContent='ERROR '+e.message+' '+e.stack}},180)"
if __name__=='__main__':
    chrome(test(r"""
ok(snapshot().round===16?N>=7:N===30,'pages');
for(let i=0;i<N;i++){
 selectors[i].click();
 ok(current===i && !pages[i].hidden,'jump '+i);
 ok(document.documentElement.scrollWidth<=innerWidth+1,'overflow '+innerWidth);
 if(stories[i].hero){
  ok($('title').textContent.includes(stories[i].people[stories[i].hero].name),'title');
  if(snapshot().round===16){
   ok(!pages[i].querySelector('.lead') && pages[i].querySelector('li.opening:first-child')
      && pages[i].querySelector('li.ending:last-child'),'bookends');
  }else{
   ok(+pages[i].querySelector('.lead a').dataset.person===stories[i].hero,'intro');
   ok(snapshot().round===15,'round');
  }
  let failed=false;try{restore({...snapshot(),round:14})}catch{failed=true}
  ok(failed,'foreign scores');
 }
 for(const link of pages[i].querySelectorAll('a')){
  link.click();
  ok(!$('profile').hidden && $('fullname').textContent===stories[i].people[link.dataset.person].name,'identity '+i);
  ok([...$('profile').querySelectorAll('button.ref')].every(b=>Number(b.querySelector('b').textContent)<=Number(link.dataset.n??link.closest('li').dataset.n)+1),'spoiler');
  $('close').click();
 }
}
if(snapshot().round===14){
go(0);$('cast').children[1].click();
ok($('profile').textContent.includes('дочь Ганса'),'kin');
$('profile').querySelector('.kin a').click();
ok($('fullname').textContent==='Варуна' && $('profile').textContent.includes('отец Варуны'),'kin link');
$('close').click();
}
go(0);$('marks').children[8].click();ok(value().points===9,'click');
$('number').value='7,5';$('number').oninput();ok(value().points===7.5,'decimal');
$('note').value="тест\nкомментарий";$('note').oninput();$('advance').click();
$('note').value='без балла';$('note').oninput();$('next').click();
ok(current===2 && $('amount').textContent==='1 / '+N,'progress');
$('number').value='11';$('number').oninput();$('next').click();
ok(current===2 && !rated(2),'bad input');
$('clear').click();
$('number').value='0';$('number').oninput();ok(rated(2),'zero');
const copy=snapshot();
ok(copy.reviewed===2,'count');
let prev;URL.createObjectURL=b=>{prev=b;return 'blob:test'};HTMLAnchorElement.prototype.click=()=>{};download();
ok(prev && prev.size>0,'export');
$('clear').click();restore(copy);ok(rated(2)&&value().points===0,'import');
const bad=structuredClone(copy);bad.stories[1].points=14;bad.stories[0].comment='X';
let failed=false;try{restore(bad)}catch{failed=true}
ok(failed&&value(0).comment===copy.stories[0].comment,'atomic');
go(6);"""))
    chrome(test(r"""
ok(current===6,'current after reopen '+current);
ok(value(0).points===7.5 && value(0).comment==="тест\nкомментарий",'saved');
ok(value(1).comment==='без балла'&&!rated(1),'notes only');
go(0);$('pending').click();ok(current===1,'pending');
$('note').focus();$('note').dispatchEvent(new KeyboardEvent('keydown',{key:'1',bubbles:true}));ok(!rated(1),'typing');
document.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',ctrlKey:true,bubbles:true}));ok(current===2,'advance keyboard');
go(N-1);$('advance').click();ok(current===1,'last');
"""),size='520,820')
    print('Review OK')
