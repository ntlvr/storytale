"""Publish a self-contained blind review without ranks, journal or search labels."""
from hashlib import sha256
from html import escape
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
from packs.fantasy.russian import form


def relative(person, other, people, unions, fact):
    a,b=people[str(person)],people[str(other)]
    f=a['female']
    if other in a['parents']:
        return 'дочь' if f else 'сын'
    if person in b['parents']:
        return 'мать' if f else 'отец'
    if set(a['parents']) & set(b['parents']):
        return 'сестра' if f else 'брат'
    start=unions.get(frozenset((person,other)))
    if start is not None and start<=fact:
        if a['death'] and a['death']<fact:
            return 'покойная жена' if f else 'покойный муж'
        if b['death'] and b['death']<fact:
            return 'вдова' if f else 'вдовец'
        return 'жена' if f else 'муж'
    return ''


def prepare(seed,pos,row,evidence):
    people=evidence['people']
    unions={frozenset((a,b)):start for a,b,start in evidence['marriages']}
    cards=row['cards']
    cast=list(dict.fromkeys(i for c in cards for _,_,i in c['mentions']))
    hero=row.get('hero')
    if hero:
        cast.remove(hero)
        cast.insert(0,hero)
    meta={}
    for i in cast:
        p=people[str(i)]
        meta[i]=dict(name=p['name'],gen=form(p['name'],'g'),trade=p['role'],family=[])
    lines=[]
    for n,c in enumerate(cards):
        event=evidence['facts'][str(c['id'])]
        pieces=[]
        cursor=0
        for start,end,i in c['mentions']:
            assert cursor<=start<end<=len(c['text']) and i in row['people']
            pieces.append(escape(c['text'][cursor:start]))
            word=escape(c['text'][start:end])
            pieces.append(f'<a class="person c{cast.index(i)}" data-person="{i}" href="#p{i}" aria-haspopup="dialog">{word}</a>')
            cursor=end
        pieces.append(escape(c['text'][cursor:]))
        marker=' class="ending"' if hero and c['id']==row['closing'][0] else ''
        if n==0 and row.get('opening_card'):
            marker=' class="opening"'
        lines.append(f'<li{marker} data-n="{n}" value="{n+1}"><span class="line">{"".join(pieces)}</span>'
                     f'<time>{c["year"]} г.</time></li>')
        for i in cast:
            family={k:rel for k in cast if k!=i and
                    (rel:=relative(k,i,people,unions,c['id']))}
            meta[i]['family'].append(family)
        # Only roles directly observed in this story. Other activities of the
        # same person in other stories remain private to those stories.
        if event['kind'] in ('bind_body','dead_rise') and event['a'] in meta:
            person=event['a']
            meta[person]['magic']=[n,'некромантка' if people[str(person)]['female'] else 'некромант']
    identity=json.dumps([seed,[(c['id'],c['text']) for c in cards]],ensure_ascii=False)
    if hero:
        identity+=row['intro']+str(hero)
    key=sha256(identity.encode()).hexdigest()[:24]
    public=dict(seed=seed,position=pos,key=key,events=[c['id'] for c in cards],cast=cast,people=meta)
    lead=''
    if hero:
        public['hero']=hero
    if hero and not row.get('opening_card'):
        name=escape(meta[hero]['name'])
        link=f'<a class="person c0" data-person="{hero}" data-n="0" href="#p{hero}" aria-haspopup="dialog">{name}</a>'
        lead='<div class="lead">'+escape(row['intro']).replace(name,link,1)+'</div>'
    return '<article>'+lead+'<ol>'+''.join(lines)+'</ol></article>',public


def publish_review(root, selected, edition=14, *, page_name='index.html'):
    proofs={}
    pages=[]
    stories=[]
    for seed,pos,row in selected:
        if seed not in proofs:
            proofs[seed]=json.loads((root/f'{seed}-evidence.json').read_bytes())
        page,info=prepare(seed,pos,row,proofs[seed])
        pages.append(page)
        stories.append(info)
    data=json.dumps(stories,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    html=Path(__file__).with_name('review14.html').read_text(encoding='utf8')
    html=html.replace('EDITION_ID',str(edition))
    html=html.replace('<!--STORIES-->','\n'.join(pages)).replace('/*DATA*/',data)
    (root/page_name).write_text(html,encoding='utf8')
    with ZipFile(root/'PV.zip','w',compression=ZIP_DEFLATED) as out:
        out.write(root/page_name,'index.html')
        out.write(root/'stories.txt','stories.txt')


if __name__=='__main__':
    from round14 import OUT,SEEDS,publish
    publish(OUT,[(seed,json.loads((OUT/f'{seed}.json').read_bytes())['stories']) for seed in SEEDS])
