"""Exercise a copy of the desk in an isolated, disposable browser profile."""
from pathlib import Path
import check_review14 as browser
browser.src=(Path(__file__).parent/'checks241/index.html').read_text(encoding='utf8')
if __name__=='__main__':
    browser.chrome(browser.test("""
    ok(N===10,'count');
    for(let i=0;i<N;i++){
        $('nav').children[i].click();
        ok(current===i&&$('story').textContent===stories[i].text,'jump');
        ok(Object.keys(stories[i]).sort().join()==='key,text','leak');
        ok(document.documentElement.scrollWidth<=innerWidth+1,'width');
        $('votes').children[i%3].click();
    }
    ok(snapshot().reviewed===10&&$('next').disabled,'votes');
    $('nav').children[1].click();
    $('note').value='Тест';$('note').dispatchEvent(new Event('input'));
    $('other').value='1';$('other').dispatchEvent(new Event('change'));
    const file=download(),d=JSON.parse(file.body);
    ok(file.name.endsWith('10-of-10.json')&&d.answers[1].vote==='similar'&&d.answers[1].other===1&&d.answers[1].note==='Тест','file');
    """))
    browser.chrome(browser.test("""
    ok(current===1&&snapshot().reviewed===10&&$('other').value==='1'&&$('note').value==='Тест','reload');
    ok(document.documentElement.scrollWidth<=innerWidth+1,'phone');
    $('votes').children[0].click();
    ok(snapshot().answers[1].other===null&&$('similar').hidden,'correction');
    """),size='390,844')

