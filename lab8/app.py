"""Прототип інтелектуальної системи: пошук і рекомендації з поясненнями в консолі.
Використання:
    python app.py search_<назва>.json
Команди в програмі:
    s <текст>             пошук (гібрид лабораторної № 7)
    s <текст> | <фільтр> пошук з точною умовою з розділу "filters"
    r <id>                схожі об'єкти; u <id> – рекомендації користувачу
    i <id>                картка об'єкта з ознаками; f – список фільтрів
    h – довідка; q – вихід"""
import re, sys
from search import load_config
from recommend import Recommender
from store import local, open_store

K = 5


def show_search(rec, text):
    query, _, flt = (part.strip() for part in text.partition("|"))
    allowed = rec.search.allowed(flt) if flt else None
    res = rec.search.rank("hybrid", query, allowed)[:K]
    if not res:
        print(" нічого не знайдено")
    for pos, (i, score) in enumerate(res, 1):
        d = rec.search.docs[i]
        print(f" {pos}. {d['label']} ({d['id']}) {rec.search.explain(i, query)}"
              + (f"; умова «{flt}» виконується" if flt else ""))


def show_similar(rec, item):
    for pos, (x, s) in enumerate(rec.similar(item, "hybrid")[:K], 1):
        print(f" {pos}. {rec.label[x]} ({x}) спільне: "
              f"{rec.explain(rec.features[item], x)}")


def show_user(rec, user):
    found = explicit(rec).select(f"ASK {{ ns:{user} ?p ?o }}", rec.cfg["prefix"])
    if found[0]["ask"] != "true":
        print(" немає такого користувача")
        return
    seen, profile, res = rec.for_user(user)
    if not seen:
        print(" історії немає – спробуйте пошук (холодний старт)")
        return
    print(f" уже має: {', '.join(rec.label[x] for x in seen)}")
    for pos, (x, s) in enumerate(res[:K], 1):
        print(f" {pos}. {rec.label[x]} ({x}) бо: {rec.explain(profile, x)}")


_explicit = {}


def explicit(rec):
    """Сховище без виведення: картка показує лише записані факти."""
    if "store" not in _explicit:
        _explicit["store"] = open_store(infer=False)
    return _explicit["store"]


def show_card(rec, item):
    """Усі факти про будь-який індивід, разом із зовнішніми посиланнями."""
    rows = explicit(rec).select(f"""SELECT ?p ?pl ?o ?ol WHERE {{ ns:{item} ?p ?o .
        OPTIONAL {{ ?p rdfs:label ?pl }} OPTIONAL {{ ?o rdfs:label ?ol }}
        FILTER(?p != rdf:type || !STRSTARTS(STR(?o), STR(owl:))) }}""",
        rec.cfg["prefix"])
    if not rows:
        print(" немає такого об'єкта")
        return
    lines = {(r.get("pl") or local(r["p"]), r.get("ol") or local(r["o"])
              if r["o"].startswith(rec.cfg["namespace"]) else r.get("ol") or r["o"])
             for r in rows}
    for p, v in sorted(lines):
        print(f"     {p}: {v}")


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    rec = Recommender(load_config(argv[1]))
    print(f"Об'єктів: {len(rec.ids)}. Команда h – довідка, q – вихід.")
    actions = {"s": show_search, "r": show_similar, "u": show_user, "i": show_card}
    while True:
        try:
            line = input("> ").strip()
        except EOFError:
            break
        if not sys.stdin.isatty():                 # протокол сеансу з файлу команд
            print(line)
        cmd, _, arg = line.partition(" ")
        if cmd == "q":
            break
        if cmd == "h" or not cmd:
            print(__doc__.split("Команди в програмі:")[1])
        elif cmd == "f":
            for name, cond in rec.cfg["filters"].items():
                print(f" {name}: {cond}")
        elif cmd in actions and arg.strip():
            if cmd != "s" and not re.fullmatch(r"\w+", arg.strip()):
                print(" ідентифікатор складається лише з літер, цифр і «_»")
                continue
            try:
                actions[cmd](rec, arg.strip())
            except SystemExit as e:               # повідомлення про помилку, не вихід
                print(f" {e}")
            except Exception as e:                # непередбачена помилка запиту
                print(f" помилка: {e}")
        else:
            print(" невідома команда; h – довідка")


if __name__ == "__main__":
    main(sys.argv)
