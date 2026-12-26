"""Читабельная выписка из сырых свидетельств witness28. Одна строка на
сделку. Не приписывает неудачу цене, взысканной уже после развязки."""
from pathlib import Path
from centuries import CONTROL,FRESH
from packs.fantasy.troubles_data import LOSSES
from evidence import read

DESIRE=dict(revolt='свергнуть правителя',avenge='отомстить',save='спасти',hunt='выследить врага')
OUTCOME=dict(quit='отступил',done='добился',cancelled='отменено',gone='цель исчезла',dead='погиб',
             free='освобождение',lost='неудача',changed='сменил цель',open='не решено',unknown='неизвестно',victim='стал жертвой')
PRICE=dict(voice='труднее вести людей',hand='труднее сражаться',leg='труднее добраться',
           sight='труднее найти противника',memory='забыт тот, ради кого начал')
ACT=dict(buy='покупка',forget='забыл',silent='промолчал',delay='отложил',discard='оставил инструмент',
         helper='нанял помощника',wood='протез',unread='не смог прочесть',miss_work='пропустил работу',route='сменил путь',new_trade='сменил дело',rest='отдых')


def ledger(stage):
    lines=['# Сделки по порядку журнала','',
           'Номера людей действуют внутри одного мира. В скобках указаны номера событий. '
           'Последствие для дела — свойство утраты. Фактические действия перечислены отдельно. '
           'Исход желания может предшествовать плате. Все отказы с условиями есть в JSON.','']
    for seed in [*CONTROL,*FRESH[stage]]:
        lines+= [f'## Мир {seed}','','Человек и сделка | Желание | Цена | Исход желания | Действия после платы',
                  '---|---|---|---|---']
        for t in read(stage,seed)['details']['deals']:
            if not t['accepted']:
                continue
            k=t['price']
            who=f"{t['who']} (№{t['id']})"
            why=DESIRE[t['wish']]+f" · цель {t['target']}"+(f", ради {t['ward']}" if t['ward'] else '')
            paid=f"№{t['loss']}" if t['loss'] else 'умер до уплаты' if t['death'] else 'срок за пределами века'
            price=f"{LOSSES[k].price} ({paid})"+(f', {PRICE[k]}' if t['loss'] else '')
            end=OUTCOME.get(t['status'],t['status'])+(' (№%s)'%t['outcome'] if t['outcome'] else '')
            actions=', '.join(('оценил риск' if kind=='risk' else ACT.get(key,key))+f' (№{n})'
                             for n,kind,key in t['actions']) or 'нет прямой записи'
            lines.append(' | '.join([who,why,price,end,actions]))
        lines.append('')
    Path(f'checks{stage}/deals.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    ledger(28)
