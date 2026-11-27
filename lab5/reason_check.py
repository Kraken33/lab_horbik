"""Перевірка онтології reasoner-ами HermiT і Pellet (з правилами SWRL) і замір часу (Додаток А, без змін).
Використання:
    python reason_check.py <онтологія.owl> [<правила.swrl>] [кількість_прогонів]"""
import re
import sys
import time
from owlready2 import *


def protege_to_owlready(rule):
    return re.sub(r"\s*\^\s*", ", ", rule).replace("swrlb:", "")


def load(owl_file, rules_file=None):
    world = World()  # окремий «світ» для кожного запуску
    onto = world.get_ontology(owl_file).load()
    if rules_file:
        with onto:
            for line in open(rules_file, encoding="utf-8"):
                line = line.strip()
                if line and not line.startswith("#"):
                    Imp().set_as_rule(protege_to_owlready(line))
    return world, onto


def typed(onto):
    """Множина пар (індивід, клас) з поточними типами індивідів."""
    return {
        (i.name, c.name)
        for i in onto.individuals()
        for c in i.is_a
        if hasattr(c, "name")
    }


def check(owl_file, rules_file=None, reasoner="hermit"):
    world, onto = load(owl_file, rules_file)
    asserted = typed(onto)
    t0 = time.perf_counter()
    try:
        if reasoner == "pellet":
            sync_reasoner_pellet(
                world,
                infer_property_values=True,
                infer_data_property_values=True,
                debug=0,
            )
        else:
            sync_reasoner(world, infer_property_values=True, debug=0)
    except OwlReadyInconsistentOntologyError:
        return {
            "reasoner": reasoner,
            "consistent": False,
            "time": time.perf_counter() - t0,
        }
    dt = time.perf_counter() - t0
    unsat = [c.name for c in world.inconsistent_classes() if c.name != "Nothing"]
    types = typed(onto)
    return {
        "reasoner": reasoner,
        "consistent": True,
        "time": dt,
        "unsatisfiable": unsat,
        "new_types": sorted(types - asserted),
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    owl_file = sys.argv[1]
    rules_file = sys.argv[2] if len(sys.argv) > 2 else None
    runs = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    variants = [("hermit", None), ("pellet", None)]
    if rules_file:
        variants.append(("pellet", rules_file))  # HermiT правил з swrlb: не виконує
    for reasoner, rules in variants:
        results = [check(owl_file, rules, reasoner) for _ in range(runs)]
        r = results[-1]
        avg = sum(x["time"] for x in results) / runs
        label = reasoner + (" + правила SWRL" if rules else "")
        print(f"\n=== {label}: середній час {avg:.2f} с за {runs} прогони ===")
        if not r["consistent"]:
            print(" НЕКОНСИСТЕНТНА")
            continue
        print(" невиконувані класи:", r["unsatisfiable"] or "немає")
        print(" нові (виведені) типи індивідів:", r["new_types"])
