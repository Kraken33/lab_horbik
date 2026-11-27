"""kb_cinema.py – гібридна база знань предметної області «cinema» (Лаб. 4).

Виконав: Горбик Станіслав Олегович
Поєднує OWL-онтологію cinema_v4.owl, правила SWRL (Pellet) та продукційний
механізм виведення Python (прямий і зворотний ланцюжки, стратегії, WHY/HOW).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

LAB4_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = LAB4_DIR.parent
if str(LAB4_DIR) not in sys.path:
    sys.path.insert(0, str(LAB4_DIR))

from kb_engine import BackwardChainer, Rule, explain, forward_chaining, how
from run_swrl import run


NAME = "cinema"
ONTOLOGY_DIR = PROJECT_ROOT / "ontology"
V4_OWL = Path(os.environ.get("CINEMA_OWL", str(ONTOLOGY_DIR / f"{NAME}_v4.owl")))
RULES_SWRL = ONTOLOGY_DIR / f"{NAME}_rules.swrl"
INFERRED_OWL = ONTOLOGY_DIR / f"{NAME}_v4_inferred.owl"


# ---------- 1. Онтологія + SWRL (Pellet) -> факти ----------
onto, facts, origin = run(str(V4_OWL), str(RULES_SWRL), str(INFERRED_OWL))


# ---------- 2. Продукційні правила (закритий світ) ----------
rules = [
    Rule(
        "P1_БлокВіковий",
        [("?u", "type", "AgePolicyViolator")],
        ("?u", "streamAccess", "Blocked"),
        salience=10,
    ),
    Rule(
        "P2_ЛімітПотоківFree",
        [
            ("?u", "type", "FreeUser"),
            ("?u", "activeStreams", "?n"),
            (">=", "?n", 2),
        ],
        ("?u", "type", "StreamLimitReached"),
        salience=0,
    ),
    Rule(
        "P3_БлокЛімітПотоків",
        [("?u", "type", "StreamLimitReached")],
        ("?u", "streamAccess", "Blocked"),
        salience=10,
    ),
    Rule(
        "P4_ЛімітПотоківPremium",
        [
            ("?u", "type", "PremiumUser"),
            ("?u", "activeStreams", "?n"),
            (">=", "?n", 5),
        ],
        ("?u", "type", "StreamLimitReached"),
        salience=0,
    ),
    Rule(
        "P5_ПопередженняЦенз",
        [("?u", "type", "AgePolicyViolator")],
        ("?u", "parentalAlert", "AgeWarning"),
        salience=0,
    ),
    Rule(
        "P6_РежимБатьківськогоКонтролю",
        [
            ("?u", "parentalAlert", "AgeWarning"),
            ("?u", "type", "ClassicViewer"),
        ],
        ("?u", "catalogMode", "FamilySafeOnly"),
        salience=5,
    ),
    Rule(
        "P7_БонусЛояльності",
        [
            ("?u", "type", "LoyalUser"),
            ("?u", "type", "MatchedPreferenceUser"),
        ],
        ("?u", "vipPerk", "EarlyPremieres"),
        salience=5,
    ),
    Rule(
        "P8_ДоступЗаЗамовч",
        [
            ("?u", "type", "User"),
            ("NOT", ("?u", "type", "AgePolicyViolator")),
            ("NOT", ("?u", "type", "StreamLimitReached")),
        ],
        ("?u", "streamAccess", "Allowed"),
        salience=-10,
    ),
]

DEFAULT_RULE = rules[-1]
DECISION = "streamAccess"


# ---------- 3. Пояснення для користувача ----------
TEMPLATES = {
    "P1_БлокВіковий": "виявлено спробу перегляду контенту 18+ неповнолітнім користувачем (вік {userAge} років)",
    "P2_ЛімітПотоківFree": "для тарифу Free досягнуто ліміт одночасних потоків ({activeStreams} із 2)",
    "P3_БлокЛімітПотоків": "перевищено дозволену кількість активних потоків",
    "P4_ЛімітПотоківPremium": "для тарифу Premium досягнуто ліміт одночасних потоків ({activeStreams} із 5)",
    "P5_ПопередженняЦенз": "зафіксовано порушення вікової політики перегляду",
    "P6_РежимБатьківськогоКонтролю": "поєднано вікове попередження та інтерес до класичного каталогу",
    "P7_БонусЛояльності": "лояльний користувач ({watchedCount} переглядів) зі збігом жанрових уподобань",
    "P8_ДоступЗаЗамовч": "обмежень доступу не виявлено",
}


def decisions(result):
    return sorted((f[0], f[2]) for f in result if f[1] == DECISION)


def main() -> None:
    print(
        "Фактів:",
        len(facts),
        "| з них виведено reasoner-ом:",
        sum(1 for f in facts if origin[f] != "онтологія"),
    )

    print("\n=== Експеримент: правило за замовчуванням записане першим ===")
    reordered = [DEFAULT_RULE] + [r for r in rules if r is not DEFAULT_RULE]
    for s in ["order", "salience"]:
        res_exp, _ = forward_chaining(facts, reordered, strategy=s)
        print(f"[{s:8}]", decisions(res_exp))

    print("\n=== Трасування прямого ланцюжка (strategy='salience') ===")
    res, expl = forward_chaining(facts, rules, strategy="salience", verbose=True)

    goal_taras = ("User_Taras", "catalogMode", "FamilySafeOnly")
    goal_ivan = ("User_Ivan", "streamAccess", "Blocked")

    print("\n=== HOW (глибина >= 2) ===")
    how(goal_taras, expl, origin=origin)
    print()
    how(goal_ivan, expl, origin=origin)

    print("\n=== Пояснення для користувача ===")
    print(explain(goal_taras, expl, res, TEMPLATES))
    print(explain(goal_ivan, expl, res, TEMPLATES))

    print("\n=== Контрфактичний експеримент ===")
    old_f = ("User_Ivan", "activeStreams", 2)
    new_f = ("User_Ivan", "activeStreams", 1)
    cf_res, _ = forward_chaining(
        [f for f in facts if f != old_f] + [new_f],
        rules,
        strategy="salience",
    )
    print(
        "було:",
        [d for d in decisions(res) if d[0] == "User_Ivan"],
        "стало:",
        [d for d in decisions(cf_res) if d[0] == "User_Ivan"],
    )

    print("\n=== Зворотний ланцюжок для нового об'єкта ===")
    bc1 = BackwardChainer(
        facts=[("User_Andrii", "type", "User"), ("User_Andrii", "type", "FreeUser")],
        rules=rules,
        askable={"activeStreams", "watchedCount"},
        answers={("User_Andrii", "activeStreams"): 2, ("User_Andrii", "watchedCount"): 10},
    )
    bc_goal_1 = ("User_Andrii", DECISION, "Blocked")
    print(bc_goal_1, "доведено?", next(bc1.prove(bc_goal_1), None) is not None)

    bc2 = BackwardChainer(
        facts=facts,
        rules=rules,
        askable={"activeStreams", "watchedCount"},
    )
    bc_goal_2 = ("User_Maria", "catalogMode", "FamilySafeOnly")
    print(bc_goal_2, "доведено?", next(bc2.prove(bc_goal_2), None) is not None)


if __name__ == "__main__":
    main()
