"""Read-only smoke check on a temporary browser profile."""
import check_review14 as browser
from pathlib import Path

browser.src=(Path(__file__).parent/'checks23'/'index.html').read_text('utf8')
if __name__=='__main__':
    browser.chrome(browser.test("""
    ok(snapshot().round===23.2 && N===5,'issue');
    for(let i=0;i<N;i++){
        selectors[i].click();
        ok(current===i && !pages[i].hidden,'turn');
        ok(document.documentElement.scrollWidth<=innerWidth+1,'width');
        ok(pages[i].querySelectorAll('li').length===stories[i].cards.length,'cards');
        for(const a of pages[i].querySelectorAll('a')){
            a.click();
            ok(!$('profile').hidden,'name');
            closePerson();
        }
    }
    $('ids').click();
    ok(getComputedStyle(pages[current].querySelector('time')).display!=='none','references');
    change(7);
    $('note').value='проверка';$('note').dispatchEvent(new Event('input'));
    const copy=snapshot();ok(copy.reviewed===1&&copy.stories[4].comment==='проверка','review');
    restore(copy);
    let rejected=false;
    try{restore({...copy,round:22})}catch{rejected=true}
    ok(rejected,'cross-version');document.body.removeAttribute('class');
    """))
    browser.chrome(browser.test("""
    ok(snapshot().reviewed===1,'persistence');
    for(let i=0;i<N;i++){selectors[i].click();ok(document.documentElement.scrollWidth<=innerWidth+1,'width')}
    """),size='390,844')
