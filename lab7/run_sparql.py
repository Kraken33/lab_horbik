"""Виконує всі запити SPARQL з файлу (запити розділено рядком «#---»).
Використання:
    python run_sparql.py queries_<назва>.rq [--explicit]
--explicit виконати лише над явними трійками (без виведення) – для порівняння
Префікс свого простору імен задайте у файлі запитів (рядок PREFIX на початку
кожного запиту); стандартні префікси rdf, rdfs, owl, xsd додаються автоматично."""
import sys
from store import open_store, local


def split_queries(text):
    return [q.strip() for q in text.split("#---") if q.strip()]


def title_of(query, k):
    for line in query.splitlines():
        if line.startswith("#"):
            return line.lstrip("# ")
    return f"Запит {k}"


def body_of(query):
    """Текст запиту без рядків-коментарів (очікуваний результат тощо)."""
    return "\n".join(l for l in query.splitlines() if not l.lstrip().startswith("#"))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    text = open(args[0], encoding="utf-8").read()
    if "ЗАПОВНІТЬ" in text:
        sys.exit(f"У файлі {args[0]} залишилися заготовки «ЗАПОВНІТЬ»")
    store = open_store(infer="--explicit" not in sys.argv)
    for k, query in enumerate(split_queries(text), 1):
        try:
            rows = store.select(body_of(query))
        except Exception as e:
            print(f"\n--- {title_of(query, k)}\n    ПОМИЛКА: {e}")
            continue
        print(f"\n--- {title_of(query, k)} (рядків: {len(rows)})")
        for row in rows:
            print("   ", " | ".join(f"{v}={local(x)}" for v, x in row.items()))
