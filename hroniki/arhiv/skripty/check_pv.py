"""Exercise only disposable copies of the PV reader."""
from pathlib import Path
import check_review14 as browser
from review_pv import build,library

import sys
edition=22 if '--22' in sys.argv else 21
browser.src=Path('checks22/index.html' if edition==22 else 'checks16/index.html').read_text('utf8')
assert browser.src==build(edition)
assert sum(book['html'] in browser.src for book in library(edition))==20
probe=r"""
ok(N===20 && pages.length===20 && new Set(stories.map(s=>s.key)).size===20,'20 books');
ok(!document.querySelector('#choice,#shelf,[data-set]'),'no categories');
for(let i=0;i<N;i++){
 selectors[i].click();
 const page=pages[i],s=stories[i];
 ok(current===i && !page.hidden && pages.filter(p=>!p.hidden).length===1,'one book');
 ok(page.querySelector('li.opening:first-child') && page.querySelector('li.ending:last-child'),'whole');
 ok(s.events.length>=8 && s.events.length<=12,'length');
 ok(page.querySelectorAll('li').length===s.events.length,'all cards');
 ok(document.documentElement.scrollWidth<=innerWidth+1,'overflow '+i);
 for(const a of page.querySelectorAll('a')){
  a.click();ok(!$('profile').hidden && $('fullname').textContent===s.people[a.dataset.person].name,'profile');
  $('close').click();
 }
}
go(0);
$('ids').click();ok(getComputedStyle(pages[0].querySelector('time')).display!=='none','numbers');
$('ids').click();document.body.removeAttribute('class');
$('marks').children[8].click();ok(value().points===9,'score');
$('number').value='7,5';$('number').oninput();
$('note').value='Проверка';$('note').oninput();
$('advance').click();ok(current===1 && $('amount').textContent==='1 / 20','progress');
$('number').value='0';$('number').oninput();
const copy=snapshot();
ok(copy.reviewed===2 && copy.stories[0].points===7.5 && copy.stories[0].comment==='Проверка','export');
window.confirm=()=>true;
$('clear').click();restore(copy);ok(rated(1)&&value().points===0,'restore');
$('pending').click();ok(current===2,'pending');
"""
for size in ('1360,880','390,844'):
    browser.chrome(browser.test(probe),size=size)
    browser.chrome(browser.test("""
ok(current===2 && value(0).points===7.5 && value(0).comment==='Проверка','reopen');
ok(value(1).points===0 && !rated(2),'separate');
localStorage.clear();
"""),size=size)
print('PV OK')
