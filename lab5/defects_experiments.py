"""Етапи 1–4 Лабораторної роботи № 5: мінімальність обґрунтувань і 3 типи дефектів.

Виконав: Горбик Станіслав Олегович
Відтворює в ізольованих World():
- Етап 1: експеримент мінімальності обґрунтування (User_Olena -> LoyalUser);
- Етап 2 (Дефект А): неконсистентність через ланцюжок TBox + ABox;
- Етап 3 (Дефект Б): некогерентний (невиконуваний) клас AnimeBlockbuster + дослід з індивідом;
- Етап 4 (Дефект В): сюрпризи C1, C2 (з поширенням хибного висновку), C3 до/після cinema_v5.owl.
Зберігає ontology/cinema_sandbox.owl зі станом класу AnimeBlockbuster для перегляду в Protégé.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from owlready2 import (
    AllDisjoint,
    ConstrainedDatatype,
    OwlReadyInconsistentOntologyError,
    Thing,
    World,
    locstr,
    sync_reasoner,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent
V4_PATH = PROJECT_ROOT / "ontology" / "cinema_v4.owl"
V5_PATH = PROJECT_ROOT / "ontology" / "cinema_v5.owl"
SANDBOX_PATH = PROJECT_ROOT / "ontology" / "cinema_sandbox.owl"


def sandbox(owl_path: Path = V4_PATH):
    world = World()
    onto = world.get_ontology(str(owl_path)).load()
    return world, onto


def run_hermit(world: World) -> dict[str, Any]:
    try:
        sync_reasoner(world, infer_property_values=True, debug=0)
        unsat = sorted(c.name for c in world.inconsistent_classes() if c.name != "Nothing")
        return {"consistent": True, "unsat": unsat}
    except OwlReadyInconsistentOntologyError:
        return {"consistent": False, "unsat": []}


def run_all_experiments() -> dict[str, Any]:
    results: dict[str, Any] = {}

    # 1. Етап 1: Перевірка мінімальності обґрунтування для User_Olena Type LoyalUser
    w1, o1 = sandbox(V5_PATH)
    r1_before = run_hermit(w1)
    assert r1_before["consistent"]
    olena_loyal_before = isinstance(o1.User_Olena, o1.LoyalUser)

    w1b, o1b = sandbox(V5_PATH)
    with o1b:
        o1b.User_Olena.watchedCount = []  # видаляємо одну посилку обґрунтування
    r1_after = run_hermit(w1b)
    olena_loyal_after = isinstance(o1b.User_Olena, o1b.LoyalUser)
    assert olena_loyal_before is True and olena_loyal_after is False
    results["minimality"] = {
        "before": olena_loyal_before,
        "after_removing_watchedCount": olena_loyal_after,
    }

    # 2. Етап 2 — Дефект А: неконсистентність через ланцюжок TBox + ABox
    w_a, o_a = sandbox(V4_PATH)
    with o_a:
        class FamilyFriendlyFilm(o_a.VideoContent):
            label = [locstr("Фільм для сімейного перегляду", "uk")]

        class AdultOnlyFilm(o_a.VideoContent):
            label = [locstr("Фільм виключно 18+", "uk")]

        o_a.TopRatedFilm.is_a.append(FamilyFriendlyFilm)
        AdultOnlyFilm.equivalent_to.append(
            o_a.VideoContent & o_a.ageLimit.some(ConstrainedDatatype(int, min_inclusive=18))
        )
        AllDisjoint([FamilyFriendlyFilm, AdultOnlyFilm])
    res_a_broken = run_hermit(w_a)
    assert not res_a_broken["consistent"], "Дефект А мав спричинити неконсистентність!"

    # Виправлення Дефекту А: видаляємо хибну аксіому TopRatedFilm SubClassOf FamilyFriendlyFilm
    w_a_fix, o_a_fix = sandbox(V4_PATH)
    with o_a_fix:
        class FamilyFriendlyFilm(o_a_fix.VideoContent):
            pass

        class AdultOnlyFilm(o_a_fix.VideoContent):
            pass

        AdultOnlyFilm.equivalent_to.append(
            o_a_fix.VideoContent & o_a_fix.ageLimit.some(ConstrainedDatatype(int, min_inclusive=18))
        )
        AllDisjoint([FamilyFriendlyFilm, AdultOnlyFilm])
    res_a_fixed = run_hermit(w_a_fix)
    assert res_a_fixed["consistent"] and not res_a_fixed["unsat"]
    results["defect_a"] = {"broken": res_a_broken, "fixed": res_a_fixed}

    # 3. Етап 3 — Дефект Б: некогерентність (невиконуваний клас AnimeBlockbuster)
    w_b, o_b = sandbox(V4_PATH)
    with o_b:
        class AnimeBlockbuster(o_b.AnimatedFilm, o_b.TopRatedFilm):
            label = [locstr("Аніме-блокбастер (дефект некогерентності)", "uk")]

    # Зберігаємо пісочницю з невиконуваним класом для демонстрації в Protégé
    o_b.save(file=str(SANDBOX_PATH), format="rdfxml")
    res_b_unsat = run_hermit(w_b)
    assert res_b_unsat["consistent"] and "AnimeBlockbuster" in res_b_unsat["unsat"]

    # Дослід із додаванням індивіда до невиконуваного класу ("відкладена неконсистентність")
    w_b2, o_b2 = sandbox(SANDBOX_PATH)
    with o_b2:
        o_b2.AnimeBlockbuster("Test_Anime_Hit")
    res_b_ind = run_hermit(w_b2)
    assert not res_b_ind["consistent"]
    results["defect_b"] = {"without_individual": res_b_unsat, "with_individual": res_b_ind}

    # 4. Етап 4 — Дефект В: сюрпризи C1, C2, C3 (v4 vs v5)
    # C1: domain виводить тип (User_Olena.sessionUser = User_Maria)
    c1_out = {}
    for ver, path in [("v4", V4_PATH), ("v5", V5_PATH)]:
        wc, oc = sandbox(path)
        oc.User_Olena.sessionUser = oc.User_Maria
        r = run_hermit(wc)
        if r["consistent"]:
            r["olena_is_WatchSession"] = isinstance(oc.User_Olena, oc.WatchSession)
        c1_out[ver] = r
    assert c1_out["v4"]["consistent"] and c1_out["v4"]["olena_is_WatchSession"]
    assert not c1_out["v5"]["consistent"]

    # C2: функціональна властивість склеює індивіди + поширення хибного висновку
    c2_out = {}
    for ver, path in [("v4", V4_PATH), ("v5", V5_PATH)]:
        wc, oc = sandbox(path)
        with oc:
            oc.Session_5.is_a.append(oc.sessionContent.value(oc.The_Godfather))
        r = run_hermit(wc)
        if r["consistent"]:
            r["parasite_is_ClassicFilm"] = isinstance(oc.Parasite, oc.ClassicFilm)
            r["ivan_is_ClassicViewer"] = isinstance(oc.User_Ivan, oc.ClassicViewer)
        c2_out[ver] = r
    assert c2_out["v4"]["consistent"]
    assert c2_out["v4"]["parasite_is_ClassicFilm"]
    assert c2_out["v4"]["ivan_is_ClassicViewer"]
    assert not c2_out["v5"]["consistent"]

    # C3: обмеження min 1 не виявляє відсутність значення в OWA
    wc3, oc3 = sandbox(V5_PATH)
    with oc3:
        oc3.FeatureFilm("Unfinished_Film")
    res_c3 = run_hermit(wc3)
    assert res_c3["consistent"] and not res_c3["unsat"]

    results["defect_v"] = {"C1": c1_out, "C2": c2_out, "C3": res_c3}
    return results


def main() -> None:
    res = run_all_experiments()
    print("=== ЕТАП 1: Мінімальність обґрунтування (User_Olena -> LoyalUser) ===")
    print(" ", res["minimality"])
    print("\n=== ЕТАП 2: Дефект А (ланцюжок TBox+ABox) ===")
    print("  З дефектом:", res["defect_a"]["broken"])
    print("  Після виправлення:", res["defect_a"]["fixed"])
    print("\n=== ЕТАП 3: Дефект Б (некогерентність AnimeBlockbuster) ===")
    print("  Без індивіда:", res["defect_b"]["without_individual"])
    print("  З індивідом Test_Anime_Hit:", res["defect_b"]["with_individual"])
    print(f"  Пісочницю збережено: {SANDBOX_PATH}")
    print("\n=== ЕТАП 4: Дефект В (сюрпризи OWA/UNA: v4 vs v5) ===")
    print("  C1 (domain):", json.dumps(res["defect_v"]["C1"], ensure_ascii=False))
    print("  C2 (Functional + поширення):", json.dumps(res["defect_v"]["C2"], ensure_ascii=False))
    print("  C3 (min 1 без значення):", json.dumps(res["defect_v"]["C3"], ensure_ascii=False))


if __name__ == "__main__":
    main()
