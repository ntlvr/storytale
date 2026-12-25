"""Дымовой тест локальной читалки. Запускается отдельно при наличии Chrome."""
import subprocess
import tempfile
from pathlib import Path
from cycles import FATES


PROBE="""<script>
(async()=>{
try {
 function check(condition,label){if(!condition) throw Error(label)}
 check(el('list').children.length===get(13).length,'load');
 scope.value='wonder';scope.onchange();
 check(rows.length && rows.every(r=>r.wonder) && el('cards').children.length>=3,'wonder');
 el('reset').click();
 stage.value=7;stage.onchange();
 el('compact').click();check(el('cards').children.length===rows[i].short.cards.length,'previous');
 el('compact').click();check(el('cards').children.length===rows[i].cards.length,'full');
 lengths.value='medium';lengths.onchange();
 check(rows.length && rows.every(r=>r.cards.length>=10 && r.cards.length<=12),'length');
 el('reset').click();
 el('compare').click();check(!el('side').hidden && el('old').children.length>0,'compare');
 el('next').click();check(el('title').textContent==='Хроника 2','next');
 el('prev').click();check(el('title').textContent==='Хроника 1','prev');
 for(const stageN of [4,5,6,7,8,9,10,11,12,13])for(const seedN of [1,314159]){
   stage.value=stageN;seed.value=seedN;stage.onchange();
   scope.value='first';scope.onchange();check(rows.length===10,'first');
   q.value='невозможный_запрос';q.oninput();check(rows.length===0,'search');
   el('reset').click();check(rows.length===get(stageN).length,'reset');
   tag.selectedIndex=1;tag.onchange();check(rows.length && rows.every(r=>r.tags.includes(tag.value)),'tags');
   el('reset').click();
 }
 scope.value='cross';scope.onchange();check(rows.length>0 && rows.every(r=>r.cross),'cross');
 facts.click();check(el('cards').querySelector('small'),'refs');
 el('reset').click();stage.value=7;seed.value=1;setup();i=4;show();
 check(el('cards').querySelector('[data-id="184"]'),'personLink');
 await openLife(184);
 check(person?.name==='Русора'&&el('lifeCards').children.length===person.bio.length,'bio '+el('loading').textContent);
 check(el('stories').children.length===2,'arcs');
 el('lookup').value='Русора';listPeople();check(el('people').children.length===5,'names');
 el('lookup').value='184';listPeople();check(el('people').children.length===1,'id');
 el('all').click();check(el('lifeCards').children.length===196,'all');
 let blob,extension;
 download=(b,x)=>{blob=b;extension=x};
 el('rawData').click();
 check(extension==='json' && JSON.parse(await blob.text()).events.length===196,'json');
 el('export').click();
 check(extension==='txt' && (await blob.text()).includes('№ 28161'),'txt');
 el('lifeCards').querySelector('.members button').click();
 check(person.id!==184 && !el('backPerson').hidden,'linked');
 el('backPerson').click();check(person.id===184 && mode==='all','back');
 el('return').click();check(el('title').textContent==='Хроника 5','return');
 stage.value=8;seed.value=1;setup();await openLife(75,'all');
 check(world.stage===8&&person.id===75&&el('lifeCards').textContent.includes('дьявол'),'devil');
 stage.value=9;setup();await openLife(0);
 check(!el('loading').textContent,'loading '+el('loading').textContent);
 el('focusEvent').value='alias';el('focusEvent').onchange();
 check(world.stage===9 && !el('jump').hidden && el('lifeCards').querySelector('.hit'),'aliases');
 stage.value=10;setup();scope.value='epic';scope.onchange();
 check(rows.length && rows.every(r=>r.feat && r.dream==='epic'),'epics');
 await openLife(rows[0].hero);
 check(world.stage===10 && person.traits.length && world.focus.epic_win,'hero');
 stage.value=11;setup();await openLife(0);
 el('focusEvent').value='magic_shift';el('focusEvent').onchange();
 check(world.stage===11 && !el('jump').hidden && el('lifeCards').querySelector('.hit'),'shift');
 stage.value=12;setup();scope.value='memory';scope.onchange();
 check(rows.length && rows.every(r=>r.memory),'memory');
 q.value='могилу';q.oninput();check(rows.length>0,'memory search');
 el('reset').click();await openLife(0);
 el('focusEvent').value='ask_rest';el('focusEvent').onchange();
 check(world.stage===12 && !el('jump').hidden && el('lifeCards').querySelector('.hit'),'burial');
 document.body.textContent='READER_OK';
} catch(err) { document.body.textContent='READER_ERROR '+err.message }
})();
</script>"""


def verify():
    html=(FATES/'index.html').read_text(encoding='utf8')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        p=Path(tmp)/'sample.html'
        html=html.replace('<head>',f'<head><base href="{FATES.as_uri()}/">')
        p.write_text(html.replace('</body>',PROBE+'</body>'),encoding='utf8')
        run=subprocess.run([r'C:\Program Files\Google\Chrome\Application\chrome.exe',
            '--headless','--disable-gpu','--disable-background-networking','--no-first-run',
            '--no-default-browser-check',f'--user-data-dir={tmp}/profile','--virtual-time-budget=10000','--dump-dom',p.as_uri()],
            capture_output=True,timeout=45)
        assert run.stdout.partition(b'<body>')[2].partition(b'</body>')[0].strip()==b'READER_OK',(run.stdout[-180:],run.stderr[-400:])
        print('Reader OK')


if __name__=='__main__':
    verify()
