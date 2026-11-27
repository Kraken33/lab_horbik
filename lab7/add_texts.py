"""Додає до онтології текстові анотації та атрибути з таблиці CSV і перевіряє
консистентність результату reasoner-ом Pellet.
Використання:
    python add_texts.py <назва>_v5.owl texts_<назва>.csv <назва>_v7.owl
                        [<назва>_rules.swrl]
Формат CSV (роздільник «;», кодування UTF-8, перший рядок – заголовок):
    id;class;label;comment;<властивість>;<властивість>...
id      – ім'я індивіда; якщо його немає в онтології, він буде створений у класі class
class   – клас нового індивіда (для наявних можна залишити порожнім)
label   – назва людською мовою (rdfs:label), comment – опис (rdfs:comment)
решта   – властивості даних (нові створюються автоматично) або об'єктні властивості
          (тоді значення – id іншого індивіда); порожня клітинка – значення немає"""
import csv, re, sys
from owlready2 import (World, DataProperty, FunctionalProperty, ObjectPropertyClass,
                       DataPropertyClass, Imp, locstr, sync_reasoner_pellet,
                       OwlReadyInconsistentOntologyError)

LANG = "uk"                         # мовний тег назв і описів


def convert(text):
    """Рядок з CSV -> int, float або str."""
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+[.,]\d+", text):
        return float(text.replace(",", "."))
    return text


def common_class(classes):
    """Найзагальніший клас, якому підпорядковані всі інші (для домену), або None."""
    for c in classes:
        if all(c in d.ancestors() for d in classes):
            return c
    return None


def add_texts(onto, rows):
    report = {"created": [], "updated": 0, "new_props": []}
    attrs = [k for k in rows[0] if k not in ("id", "class", "label", "comment")]
    owners = {a: set() for a in attrs}           # класи індивідів, що мають значення
    with onto:
        for row in rows:
            ind = onto[row["id"]]
            if ind is None:
                cls = onto[row["class"]] if row["class"] else None
                if cls is None:
                    raise SystemExit(f"Рядок {row['id']}: немає індивіда і не вказано "
                                     f"наявний клас (class = {row['class']!r})")
                ind = cls(row["id"], namespace=onto)
                report["created"].append(row["id"])
            else:
                report["updated"] += 1
            if row["label"]:
                ind.label = [locstr(row["label"], LANG)]
            if row["comment"]:
                ind.comment = [locstr(row["comment"], LANG)]
            for a in attrs:
                if row[a]:
                    owners[a].add(next(c for c in ind.is_a if hasattr(c, "ancestors")))
        for a in attrs:
            filled = [r for r in rows if r[a]]
            if not filled:
                continue
            prop = onto[a]
            if prop is None:                     # нова властивість даних
                values = [convert(r[a]) for r in filled]
                if all(isinstance(v, int) for v in values):
                    kind = int
                elif all(isinstance(v, (int, float)) for v in values):
                    kind = float
                else:
                    kind = str
                prop = type(a, (DataProperty, FunctionalProperty), {"namespace": onto})
                prop.range = [kind]
                dom = common_class(owners[a])
                if dom is not None:
                    prop.domain = [dom]
                report["new_props"].append(f"{a} ({kind.__name__})")
            for r in filled:
                ind = onto[r["id"]]
                if isinstance(prop, ObjectPropertyClass):
                    target = onto[r[a]]
                    if target is None:
                        raise SystemExit(f"Рядок {r['id']}: немає індивіда {r[a]!r}")
                    value = target
                elif isinstance(prop, DataPropertyClass):
                    value = convert(r[a])
                else:
                    raise SystemExit(f"{a} – не властивість даних і не об'єктна")
                if FunctionalProperty in prop.is_a:
                    setattr(ind, prop.python_name, value)
                else:
                    getattr(ind, prop.python_name).append(value)
    return report


def load(owl_file, rules_file=None):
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


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    src, table, dst = sys.argv[1:4]
    rules = sys.argv[4] if len(sys.argv) > 4 else None
    world, onto = load(src)
    if "ЗАПОВНІТЬ" in open(table, encoding="utf-8-sig").read():
        sys.exit(f"У файлі {table} залишилися заготовки «ЗАПОВНІТЬ»")
    with open(table, encoding="utf-8-sig", newline="") as f:
        rows = [{k.strip(): (v or "").strip() for k, v in r.items()}
                for r in csv.DictReader(f, delimiter=";")]
    rep = add_texts(onto, rows)
    onto.save(file=dst, format="rdfxml")
    print(f"Оновлено індивідів: {rep['updated']}, створено: {len(rep['created'])} "
          f"{rep['created'] or ''}")
    print("Нові властивості даних:", ", ".join(rep["new_props"]) or "немає")
    print("Збережено:", dst)
    world2, onto2 = load(dst, rules)             # перевірка збереженого файлу
    try:
        sync_reasoner_pellet(world2, infer_property_values=True,
                             infer_data_property_values=True, debug=0)
    except OwlReadyInconsistentOntologyError:
        sys.exit("ОНТОЛОГІЯ НЕКОНСИСТЕНТНА: перевірте нові значення (див. Етап 1)")
    unsat = [c.name for c in world2.inconsistent_classes() if c.name != "Nothing"]
    print("Консистентна; невиконувані класи:", unsat or "немає")
    no_label = [i.name for i in onto2.individuals() if not i.label]
    print("Індивіди без rdfs:label:", no_label or "немає")
