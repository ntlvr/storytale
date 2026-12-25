"""Exercise a copy in a disposable local profile, never PV's answers."""
from pathlib import Path
import check_review14 as browser
browser.src=(Path(__file__).parent/'checks234/index.html').read_text('utf8')
if __name__=='__main__':
    browser.chrome(browser.test("""
    ok(N===20&&snapshot().reviewed===0,'empty');
    for(let i=0;i<N;i++){
        selectors[i].click();const p=pairs[i];
        ok(current===i&&$('lp').textContent===p.left&&$('rp').textContent===p.right,'jump');
        ok(document.documentElement.scrollWidth<=innerWidth+1,'width');
        ok(Object.keys(p).sort().join(',')==='key,left,mode,right','key leaked');
        ok($('votes').children.length===4,'choices');
        $('votes').children[i%4].click();
    }
    ok(snapshot().reviewed===20&&$('advance').disabled,'complete');
    $('prev').click();$('votes').children[1].click();
    $('note').value='Текст PV';$('note').dispatchEvent(new Event('input'));
    const file=download(), copy=JSON.parse(file.body);
    ok(file.name.endsWith('20-of-20.json')&&copy.pairs[18].vote==='right','export');
    restore(copy);
    let rejected=false;
    try{restore({...copy,version:'earlier'})}catch{rejected=true}
    ok(rejected&&snapshot().reviewed===20,'cross-version');
    """))
    browser.chrome(browser.test("""
    ok(snapshot().reviewed===20&&current===18&&$('note').value==='Текст PV','reload');
    $('next').click();ok(current===19&&$('next').disabled,'last');
    for(let i=0;i<N;i++){selectors[i].click();ok(document.documentElement.scrollWidth<=innerWidth+1,'overflow')}
    const d=snapshot(); d.pairs[5].vote=null;restore(d);$('advance').click();
    ok(current===5,'skip');$('votes').children[3].click();
    ok(snapshot().reviewed===20&&snapshot().pairs[5].vote==='neither','revisit')
    """),size='390,844')

