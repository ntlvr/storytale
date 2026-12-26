"""Render the exact reviewed sample. The draw belongs to the generator, never to the UI."""
import json
from pathlib import Path
import re

from review14 import prepare

ROOT=Path(__file__).resolve().parent


def library(edition=21):
    for n,item in enumerate(json.loads((ROOT/f'checks{edition}/evidence.json').read_bytes()),1):
        row=item['versions'][0]
        page,info=prepare(item['seed'],n,row,item['evidence'])
        numbers=iter(row['plot'])
        page=re.sub('<time>.*?</time>',lambda _:f'<time>Событие № {next(numbers)}</time>',page)
        yield dict(info,html=page)


def build(edition=21):
    selected=list(library(edition))
    assert len(selected)==len({b['key'] for b in selected})==20
    pages=[book.pop('html') for book in selected]
    data=json.dumps(selected,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    html=(ROOT/'review14.html').read_text('utf8')
    html=html.replace('Редакторская · Круг EDITION_ID','Вычитка').replace('EDITION_ID',str(edition))
    html=html.replace('<!--STORIES-->','\n'.join(pages)).replace('/*DATA*/',data)
    extra=(ROOT/'review_pv.html').read_text('utf8')
    return html.replace('</body>',extra+'</body>')


if __name__=='__main__':
    for dest in ('checks16','checks21'):
        (ROOT/dest/'index.html').write_text(build(),encoding='utf8')
