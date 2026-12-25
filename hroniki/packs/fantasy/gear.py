"""Экипировка жителей. Реликвии с собственной историей остаются в x.goods.
Уникальный меч занимает тот же слот, что и оружие из мастерской.
"""
from dataclasses import dataclass,replace
from bisect import bisect_right

SLOTS=('weapon','armor','accessory','tool')
SLOT_NAMES=('Оружие','Доспех','Аксессуар','Инструмент')
QUALITY=('мусорное','обычное','добротное','редкое','эпическое','легендарное','божественное')
# Границы на миллион, от самой редкой находки к самой частой.
LIMITS=(1,51,3051,43051,243051,843051)
POWER=(.4,1,1.6,2.5,4,10,16)
DAMAGE={'physical':'физический','magic':'магический'}
TOOLS=dict(zip(('food','timber','medicine','horses','forging','cloth','trade','song',
                'guard','magic','stone','scout','letters','mining','hunting'),
               ('серп','пила','ступка','скребница','молот','веретено','весы','лютня',
                'точило','гримуар','отвес','подзорная труба','перо','кирка','капкан')))
# Доля поглощения за единицу качества против физического и магического удара.
ARMOR={'латы':(.115,.015),'мантия':(.015,.115),'кольчуга':(.062,.062)}


@dataclass(frozen=True)
class Item:
    name: str
    quality: int
    damage: str = ''
    source: int = 0
    lot: int = 0

    @property
    def power(self):
        return POWER[self.quality]


def quality(ticket,slot):
    q=6-bisect_right(LIMITS,ticket)
    # Легендарное оружие появляется только через реальную ковку.
    return 4 if q==5 and slot=='weapon' else q


def resistance(armor,damage):
    if not armor:
        return 0
    return min(.8,ARMOR[armor.name][int(damage=='magic')]*armor.power)


def protection(target,kind):
    armor=target.equipment['armor']
    charm=target.equipment['accessory']
    resist=resistance(armor,kind)
    # Латы дополнительно останавливают слабый удар, печать гасит часть
    # магии. Кольчуга одинаково работает против обоих типов.
    block=0
    if armor and armor.name=='латы' and kind=='physical':
        block=.45*armor.power
    if armor and armor.name=='мантия' and kind=='magic':
        resist=min(.85,resist+.08)
    if charm and charm.name=='оберег':
        block+=.35*charm.power
    return resist,block


class Equipment:
    def new_item(self,x,slot):
        job=x.career.trade
        q=quality(self.armory.randrange(1000000),slot)
        if slot=='weapon':
            if job=='magic' or (x.skills[1]>x.skills[0] and job not in ('guard','hunting')):
                return Item('посох',q,'magic')
            return Item({'guard':'копьё','hunting':'лук'}.get(job,'топор'),q,'physical')
        if slot=='armor':
            return Item({'guard':'латы','magic':'мантия'}.get(job) or self.armory.choice(list(ARMOR)),q)
        if slot=='tool':
            return Item(TOOLS[job],q)
        return Item(self.armory.choice(('перстень','оберег')),q)

    def outfit(self,x):
        for slot in SLOTS:
            if x.equipment[slot] is None:
                x.equipment[slot]=self.new_item(x,slot)

    def commission(self,x,smith):
        # Ремесленник может поднять качество на одну ступень, до потолка своего навыка.
        limit=min(4,1+smith.career.rank//30)
        slots=[s for s in SLOTS if x.equipment[s] and x.equipment[s].quality<limit]
        if not slots:
            return None
        slot=min(slots,key=lambda s:x.equipment[s].quality)
        item=x.equipment[slot]
        return slot,replace(item,quality=item.quality+1)

    def equip_blade(self,x,lot,n):
        x.reserve_weapon=x.equipment['weapon']
        x.equipment['weapon']=Item('легендарный меч',5,'magic',n,lot.id)
        self.armed[x.id]=lot.id

    def remove_blade(self,x):
        self.armed.pop(x.id)
        x.equipment['weapon'],x.reserve_weapon=x.reserve_weapon,None

    def damage_type(self,x):
        weapon=x.equipment['weapon']
        if weapon:
            return weapon.damage
        return 'magic' if x.beast in ('frost','spirit','ember','guardian') or x.skills[1]>x.skills[0] else 'physical'

    def battle_skill(self,x):
        return int(self.damage_type(x)=='magic')

    def strength(self,x):
        n=super().strength(x)
        if not x.beast and x.career.trade in ('guard','magic','hunting'):
            n+=x.career.rank/35
        return n+self.attack_bonus(x,x.equipment['weapon'])

    @staticmethod
    def attack_bonus(x,weapon):
        jewel=x.equipment['accessory']
        return (weapon.power if weapon else 0)+(.65*jewel.power if jewel and jewel.name=='перстень' else 0)

    def strike(self,x,target,spare=False):
        weapon=x.reserve_weapon if spare else x.equipment['weapon']
        kind=weapon.damage if weapon else ('physical' if spare else self.damage_type(x))
        attack=self.strength(x)
        if spare:
            attack+=self.attack_bonus(x,weapon)-self.attack_bonus(x,x.equipment['weapon'])
        armor=target.equipment['armor']
        resist,block=protection(target,kind)
        net=max(.25,attack*(1-resist)-block)
        return dict(actor=x.id,target=target.id,damage=kind,attack=attack,lot=weapon.lot if weapon else 0,
                    weapon=weapon.name if weapon else 'без оружия',quality=weapon.quality if weapon else None,
                    armor=armor.name if armor else 'без доспеха',defense=armor.quality if armor else None,
                    resist=resist,block=block,net=net)

    def sides(self,left,right):
        totals=[]
        hits=[]
        for team,enemy in ((left,right),(right,left)):
            total=0
            for x in team:
                hit=self.strike(x,enemy[0])
                if x.id in self.armed:
                    hit['spare']=self.strike(x,enemy[0],True)['net']
                total+=hit['net']
                hits.append(hit)
            totals.append(total)
        return *totals,dict(hits=hits)

    def garrison(self,group):
        # Казна нанимает конечный гарнизон, золото само по себе не наносит урон.
        return min(8,(group.treasury/500)**.5)
