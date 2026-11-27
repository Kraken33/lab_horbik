"""Перевірка повноти перенесення (Додаток А, без змін): кількість вузлів кожної мітки
і зв'язків кожного типу в онтології (з висновками reasoner-а) і в Neo4j має збігатися.
Використання: python check_graph.py <назва>_v5.owl [<назва>_rules.swrl]"""
from collections import Counter
import sys
from neo4j_conn import get_driver
from onto_to_neo4j import BASE_LABEL, extract, q


def expected(owl_file, rules_file=None):
    nodes, rels = extract(owl_file, rules_file)
    labels = Counter(l for n in nodes for l in n["labels"])
    labels[BASE_LABEL] = len(nodes)
    types = Counter(r["type"] for r in rels)
    return labels, types


def actual(driver, labels, types):
    run = driver.execute_query
    got_l = {
        l: run(f"MATCH (n:{q(l)}) RETURN count(n) AS c").records[0]["c"]
        for l in labels
    }
    got_t = {
        t: run(f"MATCH ()-[r:{q(t)}]->() RETURN count(r) AS c").records[0]["c"]
        for t in types
    }
    return got_l, got_t


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    labels, types = expected(*sys.argv[1:3])
    with get_driver() as driver:
        got_l, got_t = actual(driver, labels, types)
    errors = 0
    for kind, exp, got in [("мітка", labels, got_l), ("тип", types, got_t)]:
        for name in sorted(exp):
            ok = exp[name] == got[name]
            errors += not ok
            print(
                f"{kind:6} {name:22} онтологія: {exp[name]:4} Neo4j: {got[name]:4}      "
                f"{'OK' if ok else 'РОЗБІЖНІСТЬ'}"
            )
    print("Перенесення повне" if errors == 0 else f"Розбіжностей: {errors}")
    sys.exit(1 if errors else 0)
