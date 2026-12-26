"""Open only disposable copies, never the author's localStorage."""
from pathlib import Path
import check_review14 as browser

def run():
    for path,count,pair in [('checks17',14,True),('checks17/new',10,False),('checks19',20,False)]:
        browser.src=(Path(__file__).parent/path/'index.html').read_text('utf8')
        for size in ('1360,880','390,844'):
            browser.chrome(browser.test("""
ok(rows.length===COUNT && pair===PAIR,'edition');
for(let j=0;j<rows.length;j++){
 $('list').children[j].click();
 ok(i===j,'navigation');
 ok($('spread').children.length===(pair?2:1),'versions');
 ok(document.documentElement.scrollWidth<=innerWidth+1,'overflow '+innerWidth);
 for(const l of $('spread').querySelectorAll('a')){
   l.click();ok($('names').textContent.includes(l.textContent.slice(0,2)),'profile');
 }
}
view(0);
$('refs').click();ok(getComputedStyle(document.querySelector('time')).display!=='none','ids');$('refs').click();document.body.removeAttribute('class');
if(pair&&answers[0].choice!==2)choices[1].click();
$('number').value='0';$('number').oninput();
$('note').value='Проба';$('note').oninput();$('next').click();$('prev').click();
ok($('number').value==='0' && $('note').value==='Проба','zero');
if(pair)ok(answers[0].choice===2,'choice');
$('number').value='6.5';$('number').oninput();
let saved=JSON.parse(localStorage[store]);load(saved);
ok(answers[0].points===6.5,'decimal');
let blob;URL.createObjectURL=b=>{blob=b;return '#'};HTMLAnchorElement.prototype.click=()=>{};
$('download').click();ok(blob.size>100,'export');
let failed=false;try{load({...saved,key:'bad'})}catch{failed=true}ok(failed,'foreign');
""".replace('COUNT',str(count)).replace('PAIR',str(pair).lower())),size=size)

if __name__=='__main__':
    run()

