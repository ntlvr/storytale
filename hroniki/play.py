"""Единый запуск пакетов без перезаписи исторических кругов."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
from engine.packages import catalog, create, manifest


def export(session, folder):
    folder.mkdir(exist_ok=True, parents=True)
    w = session.world
    stories = list(session.stories())
    def encode(value):
        return json.dumps(value, ensure_ascii=False)

    with (folder / "events.jsonl").open("w", encoding="utf8") as out:
        for event in w.log[1:]:
            out.write(encode(vars(event)) + "\n")
    info = dict(package=session.key, modules=list(w.systems), without=session.without, seed=w.seed, years=w.d.YEARS,
                people=len(w.p), events=len(w.log)-1, stories=len(stories))
    (folder / "books.json").write_text(encode(dict(info=info, stories=[asdict(b) for b in stories])), encoding="utf8")
    with (folder / "books.txt").open("w", encoding="utf8") as out:
        for index, book in enumerate(stories, 1):
            print(f"Хроника {index}", file=out)
            for number, (_, line) in enumerate(book.cards, 1):
                print(f"{number}. {line}", file=out)
            print(file=out)
    print(encode(info), folder)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", nargs="?", choices=catalog())
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--years", type=int)
    parser.add_argument("--modules", nargs="*", help="Явный набор модулей вместо стандартного")
    parser.add_argument("--without", nargs="+", default=[], help="Отключаемые сущности и правила пакета")
    args = parser.parse_args()
    if not args.package:
        for key in catalog():
            data = manifest(key)
            print(key, data["title"], "· доступны", list(data["modules"]), "· включены", data["default_modules"], "· можно отключить", data.get("optional_entities", []) + data.get("optional_rules", []))
        return
    try:
        session = create(args.package, args.seed, modules=args.modules, years=args.years, without=args.without)
    except ValueError as exc:
        parser.error(str(exc))
    w = session.run().world
    target = Path(__file__).parent / "worlds" / session.key
    suffix = "-no-" + "-".join(session.without) if session.without else ""
    export(session, target / f"{w.seed}-{w.d.YEARS}y-{'-'.join(w.systems) or 'base'}{suffix}")


if __name__ == "__main__":
    main()
