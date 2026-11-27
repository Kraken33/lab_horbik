"""test_kb_cinema.py – еталонні тести та перевірка бази знань cinema на аномалії.

Виконав: Горбик Станіслав Олегович
"""

from __future__ import annotations

import sys
from pathlib import Path

LAB4_DIR = Path(__file__).resolve().parent
if str(LAB4_DIR) not in sys.path:
    sys.path.insert(0, str(LAB4_DIR))

from kb_cinema import decisions, facts, rules
from kb_engine import Rule, forward_chaining
from kb_verify import verify


res, _ = forward_chaining(facts, rules, strategy="salience")
d = dict(decisions(res))

# 1) Конкретні рішення для конкретних об'єктів (4 перевірки)
assert d["User_Olena"] == "Allowed", "Преміум-користувачка з 2 потоками має отримати доступ"
assert d["User_Maria"] == "Allowed", "Free-користувачка з 1 потоком без порушень має отримати доступ"
assert d["User_Taras"] == "Blocked", "Неповнолітній порушник вікового цензу має бути заблокований"
assert d["User_Ivan"] == "Blocked", "Free-користувач із 2 активними потоками досягнув ліміту"

# 2) Компетентнісні питання з Лаб. 2 (3 перевірки)
# КП (CQ8): «Які фільми автоматично класифіковано як ClassicFilm і TopRatedFilm?»
assert ("The_Matrix", "type", "ClassicFilm") in res
assert ("The_Matrix", "type", "TopRatedFilm") in res
# КП (CQ10): «Кому активується режим батьківського контролю та кому надається VIP-бонус?»
assert ("User_Taras", "catalogMode", "FamilySafeOnly") in res
assert ("User_Olena", "vipPerk", "EarlyPremieres") in res

# 3) Несуперечливість: кожен користувач має рівно одне рішення streamAccess
for who in {s for s, _ in decisions(res)}:
    assert len([x for x in decisions(res) if x[0] == who]) == 1, who
print("Еталонні тести пройдено (8 assert-перевірок)")

# 4) Перевірка на аномалії: для робочої бази – порожній список
clean_problems = verify(rules, facts)
assert clean_problems == [], clean_problems
print("Аномалій не знайдено")

# 5) Навмисно зіпсована копія бази: недосяжність, поглинання, цикл (3 види аномалій)
bad = rules + [
    Rule("X_VIP_Недосяжне", [("?u", "type", "CorporateVIP")], ("?u", "streamAccess", "Allowed")),
    Rule(
        "X_ПорушникНеповнолітній",
        [("?u", "type", "AgePolicyViolator"), ("?u", "type", "MinorUser")],
        ("?u", "streamAccess", "Blocked"),
    ),
    Rule("X_ЦиклА", [("?u", "flagA", "yes")], ("?u", "flagB", "yes")),
    Rule("X_ЦиклБ", [("?u", "flagB", "yes")], ("?u", "flagA", "yes")),
]
print("Перевірка навмисно зіпсованої бази:")
bad_problems = verify(bad, facts)
for p in bad_problems:
    print(" ", p)
assert any("НЕДОСЯЖНІСТЬ" in p for p in bad_problems)
assert any("ПОГЛИНАННЯ" in p for p in bad_problems)
assert any("ЦИКЛ" in p for p in bad_problems)
