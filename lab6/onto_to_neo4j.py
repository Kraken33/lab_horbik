"""Перенесення онтології OWL разом із висновками reasoner-а в граф Neo4j (Додаток А).
Використання:
    python onto_to_neo4j.py <назва>_v5.owl [<назва>_rules.swrl] [--dry-run] [--clear]
--dry-run лише показати, що буде записано (без підключення до Neo4j)
--clear   перед записом видалити всі вузли з міткою Resource"""
import datetime
import json
import re
import sys
from owlready2 import DataPropertyClass, Imp, Thing, World, sync_reasoner_pellet

# ---------------- НАЛАШТУВАННЯ ВІДОБРАЖЕННЯ ----------------
# ЗМІНЕНО: обрано прямі дієслівні назви з пар обернених властивостей (directed/directedBy, hasSession/sessionUser)
PREFERRED = {"directedBy", "sessionUser"}
SKIP = set()  # об'єктні властивості, які не переносимо зовсім
BASE_LABEL = "Resource"  # технічна мітка всіх вузлів; ключ id унікальний


def load(owl_file, rules_file=None):
    """Онтологія в окремому «світі» + правила SWRL з файлу (як у лаб. роботі № 5)."""
    world = World()
    onto = world.get_ontology(owl_file).load()
    if rules_file:
        with onto:
            for line in open(rules_file, encoding="utf-8"):
                line = line.strip()
                if line and not line.startswith("#"):
                    rule = re.sub(r"\s*\^\s*", ", ", line).replace("swrlb:", "")
                    Imp().set_as_rule(rule)
    return world, onto


def rel_type(name):
    """borrowedBy -> BORROWED_BY (конвенція іменування типів відношень)."""
    out = "".join("_" + ch if ch.isupper() and i else ch for i, ch in enumerate(name))
    return out.upper()


def q(name):
    """Ім'я мітки чи типу у зворотних лапках."""
    if not name or "`" in name:
        raise ValueError(f"Недопустиме ім'я: {name!r}")
    return f"`{name}`"


def value(v):
    """Значення властивості даних OWL -> значення для Neo4j."""
    simple = (datetime.datetime, datetime.date, int, float, bool, str)
    return v if isinstance(v, simple) else str(v)


def class_names(classes):
    return {c.name for c in classes if hasattr(c, "name") and c.name != "Thing"}


def kept_properties(onto):
    """Об'єктні властивості для перенесення: з пари обернених – лише одна."""
    props = [p for p in onto.object_properties() if p.name not in SKIP]
    kept = []
    for p in sorted(props, key=lambda p: (p.name not in PREFERRED, p.name)):
        if p.inverse_property is None or p.inverse_property not in kept:
            kept.append(p)
    return kept


def extract(owl_file, rules_file=None):
    """Повертає (nodes, rels); виведені reasoner-ом факти позначено."""
    world, onto = load(owl_file, rules_file)
    inds = list(onto.individuals())
    kept = kept_properties(onto)
    asserted_labels = {i.name: class_names(i.INDIRECT_is_a) for i in inds}
    asserted_rels = {
        (i.name, p.name, v.name)
        for i in inds
        for p in kept
        for v in p[i]
        if isinstance(v, Thing)
    }
    sync_reasoner_pellet(
        world, infer_property_values=True, infer_data_property_values=True, debug=0
    )
    nodes, rels = [], []
    for i in inds:
        labels = class_names(i.INDIRECT_is_a)
        props = {}
        for p in i.get_properties():
            if isinstance(p, DataPropertyClass):
                vals = [value(v) for v in p[i]]
                props[p.python_name] = vals[0] if len(vals) == 1 else vals
        nodes.append(
            {
                "id": i.name,
                "iri": i.iri,
                "labels": sorted(labels),
                "inferred": sorted(labels - asserted_labels[i.name]),
                "props": props,
            }
        )
        for p in kept:
            for v in p[i]:
                if isinstance(v, Thing):
                    rels.append(
                        {
                            "src": i.name,
                            "type": rel_type(p.name),
                            "dst": v.name,
                            "inferred": (i.name, p.name, v.name) not in asserted_rels,
                        }
                    )
    return nodes, rels


def write(driver, nodes, rels, clear=False):
    run, base = driver.execute_query, q(BASE_LABEL)
    if clear:
        run(f"MATCH (n:{base}) DETACH DELETE n")
    run(
        f"CREATE CONSTRAINT resource_id IF NOT EXISTS "
        f"FOR (n:{base}) REQUIRE n.id IS UNIQUE"
    )
    groups = {}  # мітки не передаються параметром,
    for n in nodes:  # тому вузли групуємо за набором міток
        groups.setdefault(tuple(n["labels"]), []).append(n)
    for labels, rows in groups.items():
        set_labels = "n" + "".join(":" + q(l) for l in labels) + ", " if labels else ""
        run(
            f"UNWIND $rows AS row MERGE (n:{base} {{id: row.id}}) "
            f"SET {set_labels}n += row.props, n.iri = row.iri, "
            f"n.inferredLabels = row.inferred",
            rows=rows,
        )
    by_type = {}
    for r in rels:
        by_type.setdefault(r["type"], []).append(r)
    for rtype, rows in by_type.items():
        run(
            f"UNWIND $rows AS row "
            f"MATCH (a:{base} {{id: row.src}}), (b:{base} {{id: row.dst}}) "
            f"MERGE (a)-[r:{q(rtype)}]->(b) SET r.inferred = row.inferred",
            rows=rows,
        )


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    nodes, rels = extract(args[0], args[1] if len(args) > 1 else None)
    n_inf = sum(r["inferred"] for r in rels)
    print(f"Вузлів: {len(nodes)}, зв'язків: {len(rels)} (виведено: {n_inf})")
    if "--dry-run" in sys.argv:
        for n in nodes:
            props = json.dumps(n["props"], default=str, ensure_ascii=False)
            print(f" {n['id']} :{':'.join(n['labels'])} виведено: {n['inferred']}")
            print(f"      {props}")
        for r in rels:
            mark = " (виведено)" if r["inferred"] else ""
            print(f" ({r['src']})-[:{r['type']}]->({r['dst']}){mark}")
    else:
        from neo4j_conn import get_driver

        with get_driver() as driver:
            write(driver, nodes, rels, clear="--clear" in sys.argv)
        print("Записано в Neo4j")
