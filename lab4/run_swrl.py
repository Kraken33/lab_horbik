"""Завантажує онтологію, додає правила з .swrl-файлу, запускає Pellet,
зберігає результат (Додаток А, без змін)."""
import re
from owlready2 import *
from onto_bridge import onto_to_facts


def protege_to_owlready(rule):
    """Синтаксис Protégé ('^', 'swrlb:') -> синтаксис owlready2 (',', без префікса)."""
    return re.sub(r"\s*\^\s*", ", ", rule).replace("swrlb:", "")


def run(owl_file, rules_file, out_file):
    onto = get_ontology(owl_file).load()
    asserted = set(onto_to_facts(onto))  # знімок ДО виведення
    with onto:
        for line in open(rules_file, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#"):
                Imp().set_as_rule(protege_to_owlready(line))
    sync_reasoner_pellet(infer_property_values=True, infer_data_property_values=True)
    onto.save(file=out_file, format="rdfxml")
    facts = onto_to_facts(onto)  # знімок ПІСЛЯ виведення
    origin = {
        f: ("онтологія" if f in asserted else "виведено reasoner-ом (OWL/SWRL)")
        for f in facts
    }
    return onto, facts, origin


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        sys.exit("Використання: python run_swrl.py <назва>_v4.owl <назва>_rules.swrl")
    owl_file, rules_file = sys.argv[1], sys.argv[2]
    out_file = owl_file.replace(".owl", "_inferred.owl")
    onto, facts, origin = run(owl_file, rules_file, out_file)
    inferred = [f for f in facts if origin[f] != "онтологія"]
    print(f"Фактів усього: {len(facts)}, виведено reasoner-ом: {len(inferred)}")
    for f in inferred:
        print(" +", f)
    print("Онтологію з виведеними фактами збережено у", out_file)
