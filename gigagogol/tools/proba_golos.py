"""Проба голоса: первые N книг подряд с одной новой полки пакета packs/proba_golos, без отбора, и средняя длина карточки.
Запуск: python3 tools/proba_golos.py [зерно полки] [сколько книг]. Зовут руками; книги собирает engine.Shelf, как в прототипе."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import engine  # noqa: E402

if __name__ == '__main__':
    seed, count = (int(a) for a in sys.argv[1:] + ['20261223', '5'][len(sys.argv) - 1:])
    shelf, sizes = engine.Shelf(engine.Pack(HERE / 'packs' / 'proba_golos'), seed, plot=100, style=100), []
    for n in range(1, count + 1):
        cards, lines = shelf.write([])          # игрок ничего не выбрал: всё решают полка и жребий
        ids = engine.ids_of(shelf.pack, cards)
        print(f'{n}. ' + ' '.join(ids.values()))
        print('\n'.join(f'{i}. {line}' for i, line in enumerate(lines, 1)), '\n')
        sizes += [len(line.split()) for line in lines]
    print('слов на карточку: в среднем', round(sum(sizes) / len(sizes), 1), 'самая длинная', max(sizes))
