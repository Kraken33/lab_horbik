"""Лабораторна робота № 5 (Етапи 0 та 4): Створення перевіреної онтології cinema_v5.owl.

Виконав: Горбик Станіслав Олегович
Додає до cinema_v4.owl захисні аксіоми:
1. AllDisjoint основних верхніх класів (Content, Person, WatchSession, Genre, Theme, Mood, Country);
2. AllDifferent для діапазонів функціональних властивостей (фільми, режисери, користувачі).
Перевіряє отриману онтологію в HermiT, Pellet та Pellet+SWRL.
"""

from __future__ import annotations

import sys
from pathlib import Path

from owlready2 import AllDifferent, AllDisjoint, World

LAB5_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = LAB5_DIR.parent
if str(LAB5_DIR) not in sys.path:
    sys.path.insert(0, str(LAB5_DIR))

from reason_check import check

V4_PATH = PROJECT_ROOT / "ontology" / "cinema_v4.owl"
V5_PATH = PROJECT_ROOT / "ontology" / "cinema_v5.owl"
RULES_PATH = PROJECT_ROOT / "ontology" / "cinema_rules.swrl"


FILM_NAMES = [
    "Interstellar",
    "Inception",
    "The_Matrix",
    "Blade_Runner_2049",
    "Arrival",
    "The_Dark_Knight",
    "The_Godfather",
    "Pulp_Fiction",
    "Parasite",
    "Spirited_Away",
    "The_Truman_Show",
    "The_Green_Mile",
]

DIRECTOR_NAMES = [
    "Christopher_Nolan",
    "Lana_Wachowski",
    "Denis_Villeneuve",
    "Francis_Ford_Coppola",
    "Quentin_Tarantino",
    "Bong_Joon_Ho",
    "Hayao_Miyazaki",
    "Peter_Weir",
    "Frank_Darabont",
]

USER_NAMES = [
    "User_Olena",
    "User_Taras",
    "User_Maria",
    "User_Ivan",
]


def build_ontology_v5(v4_path: Path = V4_PATH, v5_path: Path = V5_PATH) -> None:
    """Додає захисні аксіоми Disjoint і AllDifferent та зберігає cinema_v5.owl."""
    world = World()
    onto = world.get_ontology(str(v4_path)).load()

    with onto:
        # Несумісність усіх основних верхніх класів предметної області
        AllDisjoint(
            [
                onto.Content,
                onto.Person,
                onto.WatchSession,
                onto.Genre,
                onto.Theme,
                onto.Mood,
                onto.Country,
            ]
        )
        # Різність індивідів (UNA) для діапазонів функціональних властивостей
        AllDifferent([onto[name] for name in FILM_NAMES])
        AllDifferent([onto[name] for name in DIRECTOR_NAMES])
        AllDifferent([onto[name] for name in USER_NAMES])

    v5_path.parent.mkdir(parents=True, exist_ok=True)
    onto.save(file=str(v5_path), format="rdfxml")


def main() -> None:
    build_ontology_v5()
    print(f"Онтологію збережено: {V5_PATH}")
    for reasoner, rules in [
        ("hermit", None),
        ("pellet", None),
        ("pellet", str(RULES_PATH)),
    ]:
        res = check(str(V5_PATH), rules, reasoner)
        assert res["consistent"], f"{reasoner} повідомив про неконсистентність!"
        assert not res["unsatisfiable"], f"Невиконувані класи: {res['unsatisfiable']}"
        label = reasoner + (" + SWRL" if rules else "")
        print(
            f"  [{label}] consistent=True, unsat=[], new_types={len(res['new_types'])}, time={res['time']:.2f}s"
        )


if __name__ == "__main__":
    main()
