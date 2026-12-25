"""Exercise a copy in a disposable local profile, never PV's answers."""
from pathlib import Path
import check_review14 as browser
browser.src=(Path(__file__).parent/'checks236/index.html').read_text('utf8')
if __name__=='__main__':
    browser.chrome(browser.test("""
    ok(N>0&&snapshot().reviewed===0,'empty');
    for(let i=0;i<N;i++){
        selectors[i].click();const p=pairs[i];
        ok(current===i&&$('lp').children.length===p.left.cards.length&&$('rp').children.length===p.right.cards.length,'jump');
        ok(document.documentElement.scrollWidth<=innerWidth+1,'width');
        ok(Object.keys(p).sort().join(',')==='key,left,right','key leaked');
        ok($('votes').children.length===4,'choices');
        for(const [id,side] of [['lp','left'],['rp','right']]){
            const list=$(id);
            p[side].cards.forEach((c,j)=>{
                const card=list.children[j],ref=card.querySelector('.log');
                ok(card.querySelector('p').textContent===c.text,'text');
                ok(getComputedStyle(ref).display==='none','concealed');
                ok(ref.textContent.includes(String(c.id)),'source');
            });
        }
        $('refs').click();
        ok(getComputedStyle(document.querySelector('.log')).display==='block','shown');
        $('refs').click();
        $('votes').children[i%4].click();
    }
    ok(snapshot().reviewed===N&&$('advance').disabled,'complete');
    $('prev').click();$('votes').children[1].click();
    $('note').value='Текст PV';$('note').dispatchEvent(new Event('input'));
    $('seen_right').click();const file=download(), copy=JSON.parse(file.body);
    ok(file.name.endsWith(N+'-of-'+N+'.json')&&copy.pairs[N-2].rightSeen&&copy.pairs[N-2].vote==='right','export');
    restore(copy);
    let rejected=false;
    try{restore({...copy,round:'23.3-variety'})}catch{rejected=true}
    ok(rejected&&snapshot().reviewed===N,'cross-version');
    document.body.removeAttribute('class');
    """))
    browser.chrome(browser.test("""
    ok(snapshot().reviewed===N&&current===N-2&&$('seen_right').checked&&!$('seen_left').checked&&$('note').value==='Текст PV','reload');
    $('next').click();ok(current===N-1&&!$('seen_right').checked&&$('next').disabled,'last');
    for(let i=0;i<N;i++){selectors[i].click();ok(document.documentElement.scrollWidth<=innerWidth+1,'overflow')}
    const d=snapshot(); d.pairs[5].vote=null;restore(d);$('advance').click();
    ok(current===5,'skip');$('votes').children[3].click();
    ok(snapshot().reviewed===N&&snapshot().pairs[5].vote==='neither','revisit')
    """),size='390,844')

