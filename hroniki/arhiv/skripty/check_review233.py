"""Run the desk inside a disposable profile. Never touch PV's saved votes."""
from pathlib import Path
import check_review14 as browser
browser.src=(Path(__file__).parent/'checks233/index.html').read_text('utf8')
if __name__=='__main__':
    browser.chrome(browser.test("""
    ok(N===15&&snapshot().reviewed===0,'empty');
    for(let i=0;i<N;i++){
        selectors[i].click();
        ok(current===i && $('story').textContent===stories[i].text,'jump');
        ok(document.documentElement.scrollWidth<=innerWidth+1,'width');
        ok(Object.keys(stories[i]).sort().join(',')==='key,text','blind');
        $(i%2?'read':'pass').click();
    }
    ok(snapshot().reviewed===15,'answers');
    $('prev').click();$('pass').click();
    $('note').value='проверка';$('note').dispatchEvent(new Event('input'));
    const copy=JSON.parse(JSON.stringify(snapshot()));
    ok(copy.stories[current].vote==='pass','edit');
    restore(copy);
    let failed=false;
    try{restore({...copy,round:'22'})}catch{failed=true}
    ok(failed,'cross-version');
    """))
    browser.chrome(browser.test("""
    ok(snapshot().reviewed===15 && current===13 && $('note').value==='проверка','reload');
    $('next').click();ok(current===14 && $('next').disabled,'last');
    for(let i=0;i<N;i++){selectors[i].click();ok(document.documentElement.scrollWidth<=innerWidth+1,'overflow')}
    """),size='390,844')
