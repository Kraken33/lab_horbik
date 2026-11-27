"""Масштабування ABox і порівняння часу HermiT і Pellet (Додаток А, без змін).
Використання: python scale_benchmark.py <онтологія.owl> [<правила.swrl>]"""
import sys
import time
from owlready2 import *
from reason_check import check


def scaled_copy(owl_file, k, out_file):
    """Зберігає онтологію, де кожен індивід має k копій (зі зв'язками між копіями)."""
    world = World()
    onto = world.get_ontology(owl_file).load()
    originals = list(onto.individuals())
    with onto:
        for c in range(1, k):
            clone = {}
            for ind in originals:  # 1) копії з тими самими класами
                new = ind.is_a[0](f"{ind.name}_c{c}")
                new.is_a = list(ind.is_a)
                clone[ind] = new
            for ind in originals:  # 2) копії властивостей
                for prop in ind.get_properties():
                    if isinstance(prop, AnnotationPropertyClass):
                        continue
                    values = [clone.get(v, v) for v in prop[ind]]
                    if FunctionalProperty in prop.is_a:
                        setattr(clone[ind], prop.python_name, values[0])
                    else:
                        setattr(clone[ind], prop.python_name, values)
    onto.save(file=out_file, format="rdfxml")
    return len(list(onto.individuals()))


# ЗМІНЕНО: cinema_v5.owl має 57 індивідів (проти 11 у прикладі методички),
# тому діапазон k = [1, 5, 10, 20] дає 57–1140 індивідів (зіставно з 11–1100 у прикладі).
SIZES = [1, 5, 10, 20]  # у скільки разів збільшити ABox


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    owl_file = sys.argv[1]
    rules_file = sys.argv[2] if len(sys.argv) > 2 else None
    print(
        f"{'k':>4} {'індивідів':>10} {'HermiT, с':>10} {'Pellet, с':>10}"
        f" {'Pellet+SWRL, с':>15}",
        flush=True,  # ЗМІНЕНО: flush=True для виводу прогресу
    )
    for k in SIZES:
        out = f"scaled_{k}.owl"
        n = scaled_copy(owl_file, k, out)
        row = []
        variants = [("hermit", None), ("pellet", None), ("pellet", rules_file)]
        for reasoner, rules in variants:
            times = [check(out, rules, reasoner)["time"] for _ in range(3)]
            row.append(sum(times) / len(times))
        print(
            f"{k:>4} {n:>10} {row[0]:>10.2f} {row[1]:>10.2f} {row[2]:>15.2f}",
            flush=True,  # ЗМІНЕНО: flush=True для виводу прогресу
        )
