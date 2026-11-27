"""Регресійні тести онтології cinema_v5.owl (Лабораторна робота № 5, Етап 6).

Виконав: Горбик Станіслав Олегович
Містить 10 тестів усіх чотирьох видів (структурний, позитивний, негативний, мутаційний)
та перевірку падіння тестів на навмисно зіпсованій копії онтології.
"""

from __future__ import annotations

import sys
from pathlib import Path

from owlready2 import OwlReadyInconsistentOntologyError, sync_reasoner, sync_reasoner_pellet

LAB5_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = LAB5_DIR.parent
if str(LAB5_DIR) not in sys.path:
    sys.path.insert(0, str(LAB5_DIR))

from reason_check import load


V5_OWL = str(PROJECT_ROOT / "ontology" / "cinema_v5.owl")
RULES_SWRL = str(PROJECT_ROOT / "ontology" / "cinema_rules.swrl")


def run_suite(owl_path: str = V5_OWL, rules_path: str = RULES_SWRL) -> None:
    world, onto = load(owl_path, rules_path)

    # Тест 1 (Структурний): онтологія + правила SWRL консистентні в Pellet
    try:
        sync_reasoner_pellet(
            world,
            infer_property_values=True,
            infer_data_property_values=True,
            debug=0,
        )
    except OwlReadyInconsistentOntologyError as exc:
        raise AssertionError("Тест 1: Онтологія неконсистентна") from exc

    # Тест 2 (Структурний): усі іменовані класи виконувані (когерентність)
    unsat = [c.name for c in world.inconsistent_classes() if c.name != "Nothing"]
    assert not unsat, f"Тест 2: Виявлено невиконувані класи: {unsat}"

    # Тест 3 (Позитивний, виведений reasoner-ом)
    # КП (CQ8): «Чи є фільм The_Matrix (1999, IMDb 8.7) автоматично ClassicFilm та TopRatedFilm?»
    assert isinstance(onto.The_Matrix, onto.ClassicFilm), (
        "Тест 3: The_Matrix має бути виведений як ClassicFilm"
    )
    assert isinstance(onto.The_Matrix, onto.TopRatedFilm), (
        "Тест 3: The_Matrix має бути виведений як TopRatedFilm"
    )

    # Тест 4 (Негативний)
    # КП (CQ8): «Чи потрапляє анімація Spirited_Away або фільм Arrival (7.9) до TopRatedFilm?»
    assert not isinstance(onto.Spirited_Away, onto.TopRatedFilm), (
        "Тест 4: AnimatedFilm (Spirited_Away) не повинен потрапляти в TopRatedFilm"
    )
    assert not isinstance(onto.Arrival, onto.TopRatedFilm), (
        "Тест 4: Arrival (IMDb 7.9) не повинен потрапляти в TopRatedFilm"
    )

    # Тест 5 (Позитивний, виведений правилом SWRL+swrlb → SWRL)
    # КП (CQ10): «Чи виводиться порушення вікового цензу для User_Taras (Session_2: Blade_Runner_2049)?»
    assert isinstance(onto.Session_2, onto.AgeViolationSession), (
        "Тест 5: Session_2 (16 < 18) має класифікуватися як AgeViolationSession"
    )
    assert isinstance(onto.User_Taras, onto.AgePolicyViolator), (
        "Тест 5: User_Taras має бути виведений як AgePolicyViolator"
    )

    # Тест 6 (Негативний)
    # КП (CQ10): «Чи не має хибних спрацьовувань віковий фільтр для дорослої User_Maria?»
    assert not isinstance(onto.User_Maria, onto.AgePolicyViolator), (
        "Тест 6: User_Maria не порушувала віковий ценз"
    )

    # Тест 7 (Позитивний + значення властивості з PropertyChain)
    # КП (CQ5): «Чи є User_Olena лояльною користувачкою та до якого контенту вона мала доступ?»
    assert isinstance(onto.User_Olena, onto.LoyalUser), (
        "Тест 7: User_Olena (65 переглядів) має бути LoyalUser"
    )
    accessed = [x.name for x in onto.User_Olena.accessedContent]
    assert "Inception" in accessed, (
        f"Тест 7: PropertyChain accessedContent має містити Inception, отримано {accessed}"
    )

    # Тест 8 (Структурний + перевірка заповненості C3 у закритому світі)
    assert any(onto.PremiumUser in d.entities for d in onto.FreeUser.disjoints()), (
        "Тест 8: FreeUser і PremiumUser мають бути несумісними"
    )
    assert any(onto.WatchSession in d.entities for d in onto.Person.disjoints()), (
        "Тест 8: Person і WatchSession мають бути несумісними"
    )
    missing_genre = [v.name for v in onto.VideoContent.instances() if not v.hasGenre]
    assert not missing_genre, f"Тест 8 (C3): Відео без жанру: {missing_genre}"

    # Тест 9 (Мутаційний — Сюрприз C1: domain виводить тип)
    world2, onto2 = load(owl_path)
    onto2.User_Olena.sessionUser = onto2.User_Maria
    try:
        sync_reasoner(world2, debug=0)
        raise AssertionError("Тест 9: Помилку типу (User_Olena як WatchSession) не виявлено")
    except OwlReadyInconsistentOntologyError:
        pass

    # Тест 10 (Мутаційний — Сюрприз C2: два значення функціональної властивості)
    world3, onto3 = load(owl_path)
    with onto3:
        onto3.Session_5.is_a.append(onto3.sessionContent.value(onto3.The_Godfather))
    try:
        sync_reasoner(world3, debug=0)
        raise AssertionError("Тест 10: Друге значення sessionContent не виявлено")
    except OwlReadyInconsistentOntologyError:
        pass


def check_broken_ontology_failure() -> str:
    """Тимчасово псує копію онтології в /tmp і фіксує падіння тесту."""
    broken_path = "/tmp/cinema_v5_broken_test.owl"
    w, o = load(V5_OWL)
    with o:
        o.The_Matrix.releaseYear = [2005]  # ламаємо умову ClassicFilm (< 2000)
    o.save(file=broken_path, format="rdfxml")
    try:
        run_suite(broken_path, RULES_SWRL)
        return "НЕОЧІКУВАНО: тест не впав!"
    except AssertionError as err:
        return f"Очікуване падіння на зіпсованій онтології: {err}"


if __name__ == "__main__":
    run_suite()
    print("Усі 10 регресійних тестів онтології cinema_v5.owl пройдено")
    print(check_broken_ontology_failure())
