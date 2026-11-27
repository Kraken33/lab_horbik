"""Лабораторна робота № 3: Формалізація онтології cinema мовою OWL 2 DL.

Виконав: Горбик Станіслав Олегович
Завантажує ontology/cinema_v2.owl, додає обмеження кількості й кванторні обмеження,
означені класи (Equivalent To), аксіоми несумісності (Disjoint Classes), характеристики
властивостей (Functional, InverseOf, Transitive, Symmetric) та перевіряє результат
reasoner-ом HermiT через owlready2.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

import owlready2
from rdflib import BNode, Graph, Literal, Namespace, OWL, RDF, RDFS, XSD
from rdflib.collection import Collection


BASE_IRI = "http://www.hntu.edu.ua/ontologies/cinema.owl"
CINEMA = Namespace(f"{BASE_IRI}#")
PROJECT_ROOT = Path(__file__).resolve().parent.parent
V2_PATH = PROJECT_ROOT / "ontology" / "cinema_v2.owl"
V3_PATH = PROJECT_ROOT / "ontology" / "cinema_v3.owl"


def make_datatype_restriction(
    g: Graph,
    base_dt,
    facets: list[tuple[Any, Literal]],
) -> BNode:
    """Створює OWL 2 DataRange з обмеженнями на тип даних (owl:withRestrictions)."""
    dr_node = BNode()
    g.add((dr_node, RDF.type, RDFS.Datatype))
    g.add((dr_node, OWL.onDatatype, base_dt))

    facet_nodes = []
    for facet_prop, facet_val in facets:
        f_node = BNode()
        g.add((f_node, facet_prop, facet_val))
        facet_nodes.append(f_node)

    list_node = BNode()
    Collection(g, list_node, facet_nodes)
    g.add((dr_node, OWL.withRestrictions, list_node))
    return dr_node


def make_intersection(g: Graph, operands: list[Any]) -> BNode:
    """Створює анонімний клас owl:intersectionOf."""
    cls_node = BNode()
    g.add((cls_node, RDF.type, OWL.Class))
    list_node = BNode()
    Collection(g, list_node, operands)
    g.add((cls_node, OWL.intersectionOf, list_node))
    return cls_node


def add_restriction(
    g: Graph,
    prop_uri,
    *,
    some_values_from=None,
    all_values_from=None,
    qualified_cardinality: int | None = None,
    min_qualified_cardinality: int | None = None,
    on_class=None,
) -> BNode:
    """Створює анонімний клас owl:Restriction."""
    r = BNode()
    g.add((r, RDF.type, OWL.Restriction))
    g.add((r, OWL.onProperty, prop_uri))
    if some_values_from is not None:
        g.add((r, OWL.someValuesFrom, some_values_from))
    if all_values_from is not None:
        g.add((r, OWL.allValuesFrom, all_values_from))
    if qualified_cardinality is not None:
        g.add(
            (
                r,
                OWL.qualifiedCardinality,
                Literal(qualified_cardinality, datatype=XSD.nonNegativeInteger),
            )
        )
        g.add((r, OWL.onClass, on_class))
    if min_qualified_cardinality is not None:
        g.add(
            (
                r,
                OWL.minQualifiedCardinality,
                Literal(min_qualified_cardinality, datatype=XSD.nonNegativeInteger),
            )
        )
        g.add((r, OWL.onClass, on_class))
    return r


def build_ontology_v3(v2_path: Path = V2_PATH, v3_path: Path = V3_PATH) -> Graph:
    """Розширює cinema_v2.owl логічними аксіомами OWL 2 DL і зберігає cinema_v3.owl."""
    g = Graph()
    g.parse(str(v2_path), format="xml")
    g.bind("cinema", CINEMA)
    g.bind("owl", OWL)
    g.bind("rdf", RDF)
    g.bind("rdfs", RDFS)
    g.bind("xsd", XSD)

    # Оновлюємо метадані онтології до v3
    ont_uri = Namespace(BASE_IRI)[""]
    g.remove((ont_uri, RDFS.label, None))
    g.remove((ont_uri, RDFS.comment, None))
    g.add((ont_uri, RDFS.label, Literal("Онтологія стрімінгової платформи фільмів (v3)", lang="uk")))
    g.add(
        (
            ont_uri,
            RDFS.comment,
            Literal(
                "Формалізована OWL 2 DL онтологія для теми № 4: обмеження, означені та несумісні класи, характеристики властивостей (Лаб. 3).",
                lang="uk",
            ),
        )
    )

    # ------------------------------------------------------------------------
    # 1. Нові об'єктні властивості та характеристики властивостей (Етап 5)
    # ------------------------------------------------------------------------
    # directed <-> directedBy (InverseOf)
    g.add((CINEMA["directed"], RDF.type, OWL.ObjectProperty))
    g.add((CINEMA["directed"], RDFS.domain, CINEMA["Director"]))
    g.add((CINEMA["directed"], RDFS.range, CINEMA["VideoContent"]))
    g.add((CINEMA["directed"], OWL.inverseOf, CINEMA["directedBy"]))
    g.add((CINEMA["directed"], RDFS.label, Literal("зняв фільм", lang="uk")))
    g.add((CINEMA["directed"], RDFS.comment, Literal("Обернена властивість до directedBy", lang="uk")))

    # influencedBy (TransitiveProperty) — не використовується в cardinality-обмеженнях
    g.add((CINEMA["influencedBy"], RDF.type, OWL.ObjectProperty))
    g.add((CINEMA["influencedBy"], RDF.type, OWL.TransitiveProperty))
    g.add((CINEMA["influencedBy"], RDFS.domain, CINEMA["VideoContent"]))
    g.add((CINEMA["influencedBy"], RDFS.range, CINEMA["VideoContent"]))
    g.add((CINEMA["influencedBy"], RDFS.label, Literal("натхненний твором", lang="uk")))
    g.add(
        (
            CINEMA["influencedBy"],
            RDFS.comment,
            Literal("Транзитивний ідейно-стилістичний вплив ранішого твору на пізніший", lang="uk"),
        )
    )
    g.add((CINEMA["Blade_Runner_2049"], CINEMA["influencedBy"], CINEMA["Inception"]))
    g.add((CINEMA["Inception"], CINEMA["influencedBy"], CINEMA["The_Matrix"]))

    # collaboratedWith (SymmetricProperty)
    g.add((CINEMA["collaboratedWith"], RDF.type, OWL.ObjectProperty))
    g.add((CINEMA["collaboratedWith"], RDF.type, OWL.SymmetricProperty))
    g.add((CINEMA["collaboratedWith"], RDFS.domain, CINEMA["Creator"]))
    g.add((CINEMA["collaboratedWith"], RDFS.range, CINEMA["Creator"]))
    g.add((CINEMA["collaboratedWith"], RDFS.label, Literal("співпрацював із", lang="uk")))
    g.add(
        (
            CINEMA["collaboratedWith"],
            RDFS.comment,
            Literal("Симетричне відношення творчої співпраці між творцями", lang="uk"),
        )
    )
    g.add((CINEMA["Christopher_Nolan"], CINEMA["collaboratedWith"], CINEMA["Leonardo_DiCaprio"]))
    g.add((CINEMA["Christopher_Nolan"], CINEMA["collaboratedWith"], CINEMA["Matthew_McConaughey"]))
    g.add((CINEMA["Christopher_Nolan"], CINEMA["collaboratedWith"], CINEMA["Christian_Bale"]))

    # ------------------------------------------------------------------------
    # 2. Обмеження кількості та екзистенційні/універсальні обмеження (Етап 3)
    # ------------------------------------------------------------------------
    # VideoContent: directedBy exactly 1 Director
    g.add(
        (
            CINEMA["VideoContent"],
            RDFS.subClassOf,
            add_restriction(
                g,
                CINEMA["directedBy"],
                qualified_cardinality=1,
                on_class=CINEMA["Director"],
            ),
        )
    )
    # VideoContent: hasGenre min 1 Genre
    g.add(
        (
            CINEMA["VideoContent"],
            RDFS.subClassOf,
            add_restriction(
                g,
                CINEMA["hasGenre"],
                min_qualified_cardinality=1,
                on_class=CINEMA["Genre"],
            ),
        )
    )
    # VideoContent: releaseYear some xsd:integer[>= 1895]
    dt_year_ge_1895 = make_datatype_restriction(
        g, XSD.integer, [(XSD.minInclusive, Literal(1895, datatype=XSD.integer))]
    )
    g.add(
        (
            CINEMA["VideoContent"],
            RDFS.subClassOf,
            add_restriction(g, CINEMA["releaseYear"], some_values_from=dt_year_ge_1895),
        )
    )

    # FeatureFilm: durationMin some xsd:integer[>= 40]
    dt_dur_ge_40 = make_datatype_restriction(
        g, XSD.integer, [(XSD.minInclusive, Literal(40, datatype=XSD.integer))]
    )
    g.add(
        (
            CINEMA["FeatureFilm"],
            RDFS.subClassOf,
            add_restriction(g, CINEMA["durationMin"], some_values_from=dt_dur_ge_40),
        )
    )
    # FeatureFilm: producedIn some Country
    g.add(
        (
            CINEMA["FeatureFilm"],
            RDFS.subClassOf,
            add_restriction(g, CINEMA["producedIn"], some_values_from=CINEMA["Country"]),
        )
    )

    # User: userAge some xsd:integer[>= 0]
    dt_age_ge_0 = make_datatype_restriction(
        g, XSD.integer, [(XSD.minInclusive, Literal(0, datatype=XSD.integer))]
    )
    g.add(
        (
            CINEMA["User"],
            RDFS.subClassOf,
            add_restriction(g, CINEMA["userAge"], some_values_from=dt_age_ge_0),
        )
    )
    # MinorUser: userAge only xsd:integer[< 18]
    dt_age_lt_18 = make_datatype_restriction(
        g, XSD.integer, [(XSD.maxExclusive, Literal(18, datatype=XSD.integer))]
    )
    g.add(
        (
            CINEMA["MinorUser"],
            RDFS.subClassOf,
            add_restriction(g, CINEMA["userAge"], all_values_from=dt_age_lt_18),
        )
    )

    # ------------------------------------------------------------------------
    # 3. Означені класи (Equivalent To) та несумісні класи (Disjoint) (Етап 4)
    # ------------------------------------------------------------------------
    # TopRatedFilm ≡ FeatureFilm and (imdbRating some xsd:decimal[>= 8.5])
    dt_rating_ge_85 = make_datatype_restriction(
        g, XSD.decimal, [(XSD.minInclusive, Literal(Decimal("8.5"), datatype=XSD.decimal))]
    )
    r_top_rating = add_restriction(g, CINEMA["imdbRating"], some_values_from=dt_rating_ge_85)
    g.add(
        (
            CINEMA["TopRatedFilm"],
            OWL.equivalentClass,
            make_intersection(g, [CINEMA["FeatureFilm"], r_top_rating]),
        )
    )

    # ClassicFilm ≡ FeatureFilm and (releaseYear some xsd:integer[< 2000]) and (imdbRating some xsd:decimal[>= 8.0])
    dt_year_lt_2000 = make_datatype_restriction(
        g, XSD.integer, [(XSD.maxExclusive, Literal(2000, datatype=XSD.integer))]
    )
    dt_rating_ge_80 = make_datatype_restriction(
        g, XSD.decimal, [(XSD.minInclusive, Literal(Decimal("8.0"), datatype=XSD.decimal))]
    )
    r_classic_year = add_restriction(g, CINEMA["releaseYear"], some_values_from=dt_year_lt_2000)
    r_classic_rating = add_restriction(g, CINEMA["imdbRating"], some_values_from=dt_rating_ge_80)
    g.add(
        (
            CINEMA["ClassicFilm"],
            OWL.equivalentClass,
            make_intersection(g, [CINEMA["FeatureFilm"], r_classic_year, r_classic_rating]),
        )
    )

    # Взаємно несумісні класи (5 пар Disjoint Classes)
    disjoint_pairs = [
        ("Content", "Person"),
        ("FreeUser", "PremiumUser"),
        ("FeatureFilm", "AnimatedFilm"),
        ("FeatureFilm", "Series"),
        ("FeatureFilm", "Documentary"),
    ]
    for a, b in disjoint_pairs:
        g.add((CINEMA[a], OWL.disjointWith, CINEMA[b]))

    v3_path.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(destination=str(v3_path), format="pretty-xml", encoding="utf-8")
    return g


def verify_ontology_v3(v3_path: Path = V3_PATH) -> dict[str, Any]:
    """Запускає HermiT на cinema_v3.owl, перевіряє всі висновки та обчислює 5 DL Query."""
    world = owlready2.World()
    onto = world.get_ontology(str(v3_path)).load()

    with onto:
        owlready2.sync_reasoner(world, infer_property_values=True)

    inconsistent = [c.name for c in world.inconsistent_classes()]
    assert not inconsistent, f"Виявлено неконсистентні класи: {inconsistent}"

    top_rated = sorted(i.name for i in onto.TopRatedFilm.instances())
    classic = sorted(i.name for i in onto.ClassicFilm.instances())
    nolan_directed = sorted(i.name for i in onto.Christopher_Nolan.directed)
    br_influenced = sorted(i.name for i in onto.Blade_Runner_2049.influencedBy)
    leo_collab = sorted(i.name for i in onto.Leonardo_DiCaprio.collaboratedWith)

    expected_top = sorted(
        [
            "Interstellar",
            "Inception",
            "The_Matrix",
            "The_Dark_Knight",
            "The_Godfather",
            "Pulp_Fiction",
            "Parasite",
            "The_Green_Mile",
        ]
    )
    expected_classic = sorted(
        [
            "The_Godfather",
            "Pulp_Fiction",
            "The_Matrix",
            "The_Truman_Show",
            "The_Green_Mile",
        ]
    )
    assert top_rated == expected_top, f"TopRatedFilm: очікувано {expected_top}, отримано {top_rated}"
    assert classic == expected_classic, f"ClassicFilm: очікувано {expected_classic}, отримано {classic}"
    assert {"Interstellar", "Inception", "The_Dark_Knight"}.issubset(set(nolan_directed))
    assert "The_Matrix" in br_influenced, f"Транзитивність influencedBy не спрацювала: {br_influenced}"
    assert "Christopher_Nolan" in leo_collab, f"Симетричність collaboratedWith не спрацювала: {leo_collab}"

    # 5 запитів DL Query (Manchester Syntax) — перевірка еквівалентних множин після виведення HermiT
    q1 = sorted(
        i.name
        for i in onto.FeatureFilm.instances()
        if onto.Genre_SciFi in i.hasGenre
    )
    q2 = top_rated
    q3 = classic
    q4 = sorted(
        d.name
        for d in onto.Director.instances()
        if any(onto.TopRatedFilm in f.is_a for f in d.directed)
    )
    q5 = sorted(
        v.name
        for v in onto.VideoContent.instances()
        if onto.The_Matrix in v.influencedBy
    )

    dl_queries = [
        {
            "id": "Q1",
            "manchester": "FeatureFilm and (hasGenre value Genre_SciFi)",
            "purpose": "Перевірка поєднання класу FeatureFilm та об'єктної властивості hasGenre",
            "results": q1,
        },
        {
            "id": "Q2",
            "manchester": "TopRatedFilm",
            "purpose": "Перевірка означеного класу Equivalent To: FeatureFilm and (imdbRating some xsd:decimal[>= 8.5]) (без AnimatedFilm)",
            "results": q2,
        },
        {
            "id": "Q3",
            "manchester": "ClassicFilm",
            "purpose": "Перевірка автокласифікації за роком (< 2000) і рейтингом (>= 8.0): має додати The_Matrix, The_Truman_Show, The_Green_Mile",
            "results": q3,
        },
        {
            "id": "Q4",
            "manchester": "Director and (directed some TopRatedFilm)",
            "purpose": "Перевірка оберненої властивості directed (inverseOf directedBy) у поєднанні з TopRatedFilm",
            "results": q4,
        },
        {
            "id": "Q5",
            "manchester": "VideoContent and (influencedBy value The_Matrix)",
            "purpose": "Перевірка транзитивності influencedBy (Blade_Runner_2049 → Inception → The_Matrix)",
            "results": q5,
        },
    ]

    rdf_g = Graph()
    rdf_g.parse(str(v3_path), format="xml")

    return {
        "triples": len(rdf_g),
        "inconsistent_classes": inconsistent,
        "top_rated": top_rated,
        "classic": classic,
        "nolan_directed": nolan_directed,
        "br_influenced": br_influenced,
        "leo_collab": leo_collab,
        "dl_queries": dl_queries,
    }


def main() -> None:
    build_ontology_v3()
    res = verify_ontology_v3()
    print(f"Онтологію збережено: {V3_PATH} ({res['triples']} трійок)")
    print(f"Неконсистентні класи: {res['inconsistent_classes']}")
    print(f"TopRatedFilm ({len(res['top_rated'])}): {res['top_rated']}")
    print(f"ClassicFilm ({len(res['classic'])}): {res['classic']}")
    print(f"Christopher_Nolan.directed: {res['nolan_directed']}")
    print(f"Blade_Runner_2049.influencedBy: {res['br_influenced']}")
    print(f"Leonardo_DiCaprio.collaboratedWith: {res['leo_collab']}")
    print("\nРезультати DL Query:")
    for q in res["dl_queries"]:
        print(f"  [{q['id']}] {q['manchester']} -> {q['results']}")


if __name__ == "__main__":
    main()
