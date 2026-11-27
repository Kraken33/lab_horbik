"""Виконує всі запити з файлу .cypher (розділені «;») і друкує результати (Додаток А, без змін).
Використання: python run_queries.py queries_<назва>.cypher"""
import sys
from neo4j_conn import get_driver


def split_queries(text):
    lines = [l for l in text.splitlines() if not l.strip().startswith("//")]
    return [q.strip() for q in "\n".join(lines).split(";") if q.strip()]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    queries = split_queries(open(sys.argv[1], encoding="utf-8").read())
    with get_driver() as driver:
        for k, query in enumerate(queries, 1):
            records, _, keys = driver.execute_query(query)
            print(f"\n--- Запит {k}: {query.splitlines()[0]}")
            print("   ", " | ".join(keys))
            for rec in records:
                print("    ", " | ".join(str(rec[key]) for key in keys))
            if not records:
                print("     (порожній результат)")
