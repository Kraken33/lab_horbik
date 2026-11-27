"""Лабораторна робота № 4 (Етапи 0–2): Підготовка cinema_v4.owl без правил swrlb:.

Виконав: Горбик Станіслав Олегович
Завантажує ontology/cinema_v3.owl, додає проміжний клас-подію WatchSession,
нові властивості (зокрема PropertyChain і InverseOf), означені класи,
4 правила SWRL без вбудованих предикатів та зберігає ontology/cinema_v4.owl.
Після збереження перевіряє файл reasoner-ом HermiT без помилок.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import owlready2
from owlready2 import (
    ConstrainedDatatype,
    DataProperty,
    FunctionalProperty,
    Imp,
    ObjectProperty,
    PropertyChain,
    Thing,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
V3_PATH = PROJECT_ROOT / "ontology" / "cinema_v3.owl"
V4_PATH = PROJECT_ROOT / "ontology" / "cinema_v4.owl"


def build_ontology_v4(v3_path: Path = V3_PATH, v4_path: Path = V4_PATH) -> None:
    """Розширює cinema_v3.owl елементами Етапів 0–2 і зберігає cinema_v4.owl."""
    world = owlready2.World()
    onto = world.get_ontology(str(v3_path)).load()

    with onto:
        # 1. Нові класи (Етап 0 та Етап 2)
        class WatchSession(Thing):
            label = [owlready2.locstr("Сеанс перегляду", "uk")]
            comment = [
                owlready2.locstr(
                    "Проміжний клас-подія, що пов'язує користувача та відеоконтент",
                    "uk",
                )
            ]

        class AgeViolationSession(WatchSession):
            label = [owlready2.locstr("Сеанс із порушенням вікового цензу", "uk")]

        class CompletedSession(WatchSession):
            label = [owlready2.locstr("Завершений перегляд", "uk")]

        class LoyalUser(onto.User):
            label = [owlready2.locstr("Лояльний користувач", "uk")]

        class ClassicViewer(onto.User):
            label = [owlready2.locstr("Поціновувач класики", "uk")]

        class PremiumContentRequester(onto.User):
            label = [owlready2.locstr("Запитувач преміум-контенту", "uk")]

        class AgePolicyViolator(onto.User):
            label = [owlready2.locstr("Порушник вікового обмеження", "uk")]

        class MatchedPreferenceUser(onto.User):
            label = [owlready2.locstr("Користувач зі збігом уподобань", "uk")]

        class PremiumFilm(onto.VideoContent):
            label = [owlready2.locstr("Преміум-фільм", "uk")]

        # 2. Нові об'єктні властивості (InverseOf + PropertyChain)
        class sessionUser(ObjectProperty, FunctionalProperty):
            domain = [WatchSession]
            range = [onto.User]
            label = [owlready2.locstr("користувач сеансу", "uk")]

        class hasSession(ObjectProperty):
            domain = [onto.User]
            range = [WatchSession]
            inverse_property = sessionUser
            label = [owlready2.locstr("має сеанс перегляду", "uk")]

        class sessionContent(ObjectProperty, FunctionalProperty):
            domain = [WatchSession]
            range = [onto.VideoContent]
            label = [owlready2.locstr("контент сеансу", "uk")]

        class accessedContent(ObjectProperty):
            domain = [onto.User]
            range = [onto.VideoContent]
            label = [owlready2.locstr("отримав доступ до контенту", "uk")]

        accessedContent.property_chain.append(PropertyChain([hasSession, sessionContent]))

        # 3. Нові властивості даних (для порівняння двох змінних і продукційних правил)
        class watchedMinutes(DataProperty, FunctionalProperty):
            domain = [WatchSession]
            range = [int]
            label = [owlready2.locstr("переглянуто хвилин", "uk")]

        class activeStreams(DataProperty, FunctionalProperty):
            domain = [onto.User]
            range = [int]
            label = [owlready2.locstr("активних потоків", "uk")]

        # 4. OWL-аксіоми в ролі правил (Етап 2)
        LoyalUser.equivalent_to.append(
            onto.User & onto.watchedCount.some(ConstrainedDatatype(int, min_inclusive=50))
        )
        PremiumFilm.equivalent_to.append(
            onto.VideoContent & onto.isPremiumOnly.value(True)
        )

        # 5. Оновлення наявних користувачів і додавання User_Ivan + 5 сеансів
        onto.User_Olena.activeStreams = 2
        onto.User_Taras.activeStreams = 1
        onto.User_Maria.activeStreams = 1

        user_ivan = onto.FreeUser("User_Ivan")
        user_ivan.label = [owlready2.locstr("Іван Бондаренко", "uk")]
        user_ivan.fullName = ["Іван Бондаренко"]
        user_ivan.userAge = [22]
        user_ivan.watchedCount = [30]
        user_ivan.activeStreams = 2
        user_ivan.prefersGenre = [onto.Genre_Thriller]

        sessions = [
            ("Session_1", onto.User_Olena, onto.Inception, 148),
            ("Session_2", onto.User_Taras, onto.Blade_Runner_2049, 10),
            ("Session_3", onto.User_Taras, onto.The_Matrix, 136),
            ("Session_4", onto.User_Maria, onto.The_Godfather, 175),
            ("Session_5", user_ivan, onto.Parasite, 40),
        ]
        for s_id, u_ind, f_ind, mins in sessions:
            sess = WatchSession(s_id)
            sess.sessionUser = u_ind
            sess.sessionContent = f_ind
            sess.watchedMinutes = mins

        # 6. Правила SWRL БЕЗ вбудованих предикатів (сумісні з HermiT)
        swrl_rules = [
            "WatchSession(?s), sessionUser(?s, ?u), sessionContent(?s, ?f), ClassicFilm(?f) -> ClassicViewer(?u)",
            "WatchSession(?s), sessionUser(?s, ?u), sessionContent(?s, ?f), PremiumFilm(?f) -> PremiumContentRequester(?u)",
            "watchedContent(?u, ?f), hasGenre(?f, ?g), prefersGenre(?u, ?g) -> MatchedPreferenceUser(?u)",
            "AgeViolationSession(?s), sessionUser(?s, ?u) -> AgePolicyViolator(?u)",
        ]
        for rule_txt in swrl_rules:
            Imp().set_as_rule(rule_txt)

    v4_path.parent.mkdir(parents=True, exist_ok=True)
    onto.save(file=str(v4_path), format="rdfxml")


def verify_hermit_v4(v4_path: Path = V4_PATH) -> dict[str, Any]:
    """Запускає HermiT на cinema_v4.owl і перевіряє виведення OWL та SWRL без swrlb:."""
    world = owlready2.World()
    onto = world.get_ontology(str(v4_path)).load()
    with onto:
        owlready2.sync_reasoner(world, infer_property_values=True)

    inconsistent = [c.name for c in world.inconsistent_classes()]
    assert not inconsistent, f"HermiT виявив неконсистентні класи: {inconsistent}"

    loyal = sorted(i.name for i in onto.LoyalUser.instances())
    premium_films = sorted(i.name for i in onto.PremiumFilm.instances())
    classic_viewers = sorted(i.name for i in onto.ClassicViewer.instances())
    prem_requesters = sorted(i.name for i in onto.PremiumContentRequester.instances())
    matched_pref = sorted(i.name for i in onto.MatchedPreferenceUser.instances())
    olena_accessed = sorted(i.name for i in onto.User_Olena.accessedContent)

    assert loyal == ["User_Olena"], f"LoyalUser: {loyal}"
    assert premium_films == ["Blade_Runner_2049", "Inception", "Parasite", "The_Green_Mile"]
    assert classic_viewers == ["User_Maria", "User_Taras"], f"ClassicViewer: {classic_viewers}"
    assert prem_requesters == ["User_Ivan", "User_Olena", "User_Taras"], f"PremiumContentRequester: {prem_requesters}"
    assert matched_pref == ["User_Maria", "User_Olena", "User_Taras"], f"MatchedPreferenceUser: {matched_pref}"
    assert "Inception" in olena_accessed, f"PropertyChain accessedContent не спрацював: {olena_accessed}"

    return {
        "inconsistent": inconsistent,
        "loyal": loyal,
        "premium_films": premium_films,
        "classic_viewers": classic_viewers,
        "prem_requesters": prem_requesters,
        "matched_pref": matched_pref,
        "olena_accessed": olena_accessed,
    }


def main() -> None:
    build_ontology_v4()
    res = verify_hermit_v4()
    print(f"Онтологію збережено: {V4_PATH}")
    print(f"HermiT неконсистентні класи: {res['inconsistent']}")
    print(f"LoyalUser: {res['loyal']}")
    print(f"PremiumFilm: {res['premium_films']}")
    print(f"ClassicViewer: {res['classic_viewers']}")
    print(f"PremiumContentRequester: {res['prem_requesters']}")
    print(f"MatchedPreferenceUser: {res['matched_pref']}")
    print(f"User_Olena.accessedContent: {res['olena_accessed']}")


if __name__ == "__main__":
    main()
