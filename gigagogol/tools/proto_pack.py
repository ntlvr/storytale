"""Урезанный пакет для прототипа: только СТЕРЖНИ (книга из одной черты героя, лучшая форма по оценкам PV).

ЗАЧЕМ. Прототип (proto/index.html) крутит настоящий engine.py прямо в браузере (Pyodide). Полный пакет там собирал бы книгу
секунд десять: пять тысяч событий, из которых стержню нужна пятая часть. Здесь остаётся ровно то, что может попасть в книгу стержня.
ВХОД: packs/fantasy/*.txt. ВЫХОД: write(папка) -> файлы того же формата, их читает engine.Pack. Зовёт proto/build.py.
Правила отбора общие, списков «этот да, этот нет» нет:
  мечта     — с полем «сцепка»;   герой — у кого есть такая мечта;   событие — просит или даёт факт «стержень»-пути, см. keep_event();
  беда      — без «кроме: стержень» и с целью врага;   враг — со «слугами»;   помощник — с полем «идёт»;   отказы и мелкие вещи не нужны; облики нужны концу «превращение».
"""
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / 'packs' / 'fantasy'
DROP = {'разряд', 'оговорка', 'отказ', 'проще', 'исход'}   # категорий нет ни в одной карточке стержня

# вопрос -> какие вопросы могут идти за ним третьими. Врага после беды спрашиваем, только если их там не меньше трёх (Shelf.next_question())
NEXT = {'мечта': 'беда враг помощник сцена конец вещь поворот', 'беда': 'мечта помощник сцена враг конец вещь поворот', 'враг': 'мечта помощник сцена беда конец вещь поворот',
        'помощник': 'мечта беда враг сцена', 'сцена': 'мечта помощник враг беда', 'конец': 'мечта беда враг помощник',
        'вещь': 'мечта беда враг помощник сцена', 'поворот': 'мечта беда враг помощник'}


def sections(path):
    """Файл пакета -> [(категория, id, текст секции целиком)]; комментарии между секциями не нужны."""
    out = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('['):
            cat, ident = line.strip('[] ').split()
            out.append([cat, ident, line + '\n'])
        elif line.strip() and not line.startswith('#'):
            out[-1][2] += line + '\n'
    return out


def keep(cat, ident, text):
    """Нужна ли секция книге стержня."""
    has = lambda key: re.search(rf'(?m)^{re.escape(key)}:', text)
    if cat in DROP:
        return False
    if cat == 'мечта':
        return bool(has('сцепка'))
    if cat == 'беда':
        return bool(has('цель_врага')) and not re.search(r'(?m)^кроме:.*стержень', text)
    if cat == 'враг':
        return bool(has('слуги'))
    if cat == 'вещь':                                    # мелочь без главного свойства ход изменить не может
        return bool(has('главное'))
    if cat == 'помощник':
        return bool(has('идёт'))
    if cat == 'событие':                                 # свои события стержня названы по-своему; из общих нужны только судьбы врага
        return ident.startswith(('стержень_', 'путь_', 'награда_', 'цена_', 'вещь_найдена', 'вещь_путь_', 'вещь_сразу_', 'место_обход', 'место_прошли', 'враг_участь', 'враг_без_войска', 'безмолвный', 'мороз_')) \
            and 'раскис' not in ident and 'плен' not in ident.replace('путь_ход_плен', '')
    return True


def write(folder):
    """Пишет урезанный пакет в folder. -> сколько секций каждой категории осталось."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    pack = (SRC / 'pack.txt').read_text(encoding='utf-8')
    names = re.search(r'(?m)^файлы: (.*)$', pack)[1].split()
    rows = [s for n in names if n.endswith('.txt') for s in sections(SRC / n) if keep(*s)]
    owners = {o for c, _, t in rows if c == 'мечта' for o in re.search(r'(?m)^чья: (.*)$', t)[1].split()}
    rows = [s for s in rows if s[0] != 'герой' or s[1] in owners]
    count = {}
    for c, _, _ in rows:
        count[c] = count.get(c, 0) + 1
    conf = [s for s in sections(SRC / 'pack.txt') if s[0] != 'вопрос' and not (s[0] == 'буква' and re.search(r'(?m)^категория: (.*)$', s[2]) and re.search(r'(?m)^категория: (.*)$', s[2])[1] in DROP)]
    text = ''.join(s[2] for s in conf)
    text = re.sub(r'(?m)^файлы: .*$', 'файлы: data.txt', text)
    text = text.replace('общие_поля: вещь id оговорка, вещь главное приём, вещь категория разряд', 'общие_поля: вещь главное приём')
    text = re.sub(r'(?m)^(типы_json|доля|предметы): .*\n', '', text)
    # вопросы прототипа: первый всегда герой, второй и третий разные по типу (PV). Сами вопросы — из pack.txt, здесь только порядок
    for cat, after in NEXT.items():
        q = next(t for c, i, t in sections(SRC / 'pack.txt') if (c, i) == ('вопрос', cat))
        text += re.sub(r'(?m)^дальше: .*$', f'дальше: {after}', q)
    (folder / 'pack.txt').write_text(text, encoding='utf-8')
    (folder / 'data.txt').write_text(''.join(s[2] for s in rows), encoding='utf-8')
    shutil.copy(SRC / 'sounds.txt', folder / 'sounds.txt')
    return count


if __name__ == '__main__':
    print(write(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / 'dist' / 'proto-pack'))
