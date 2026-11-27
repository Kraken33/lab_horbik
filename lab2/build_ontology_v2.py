"""Лабораторна робота № 2: Побудова таксономії та онтології предметної області «cinema».

Виконав: Горбик Станіслав Олегович
Генерує валідний файл ontology/cinema_v2.owl у форматі RDF/XML, сумісний із Protégé 5.6.9,
та перевіряє його структуру через rdflib і owlready2.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from rdflib import Graph, Literal, Namespace, RDF, RDFS, OWL, XSD
import owlready2


BASE_IRI = "http://www.hntu.edu.ua/ontologies/cinema.owl"
CINEMA = Namespace(f"{BASE_IRI}#")
PROJECT_ROOT = Path(__file__).resolve().parent.parent
OWL_PATH = PROJECT_ROOT / "ontology" / "cinema_v2.owl"


# (ClassName, ParentNameOrNone, label_uk, comment_uk)
CLASSES: list[tuple[str, str | None, str, str]] = [
    ("Content", None, "Контент", "Будь-яка одиниця медіаконтенту на стрімінговій платформі"),
    ("VideoContent", "Content", "Відеоконтент", "Аудіовізуальний контент каталогу платформи"),
    ("FeatureFilm", "VideoContent", "Повнометражний фільм", "Ігровий повнометражний кінофільм"),
    ("ClassicFilm", "FeatureFilm", "Класичний фільм", "Визнаний класичний кінофільм минулих десятиліть"),
    ("TopRatedFilm", "FeatureFilm", "Високорейтинговий фільм", "Повнометражний фільм із найвищими оцінками глядачів"),
    ("AnimatedFilm", "VideoContent", "Анімаційний фільм", "Повнометражний мультфільм або аніме"),
    ("Series", "VideoContent", "Серіал", "Багатосерійний відеопроєкт"),
    ("Documentary", "VideoContent", "Документальний фільм", "Неігрове документальне кіно"),
    ("Person", None, "Особа", "Будь-яка фізична особа в системі (творець або користувач)"),
    ("Creator", "Person", "Творець контенту", "Учасник створення кінотвору"),
    ("Director", "Creator", "Режисер", "Постановник фільму або серіалу"),
    ("Actor", "Creator", "Актор", "Виконавець ролі у відеоконтенті"),
    ("User", "Person", "Користувач", "Зареєстрований глядач стрімінгового сервісу"),
    ("FreeUser", "User", "Безкоштовний користувач", "Користувач із базовим безкоштовним тарифом"),
    ("PremiumUser", "User", "Преміум-користувач", "Користувач із платною підпискою без обмежень каталогу"),
    ("MinorUser", "User", "Неповнолітній користувач", "Користувач віком до 18 років із віковим фільтром"),
    ("Genre", None, "Жанр", "Тематико-стилістична категорія контенту"),
    ("Theme", None, "Тема", "Ключова сюжетна або філософська ідея твору"),
    ("Mood", None, "Настрій", "Емоційна тональність перегляду"),
    ("Country", None, "Країна", "Країна виробництва контенту"),
]

# (prop_name, domain, range, is_functional, label_uk, comment_uk)
OBJECT_PROPERTIES: list[tuple[str, str, str, bool, str, str]] = [
    ("directedBy", "VideoContent", "Director", True, "знято режисером", "Вказує основного режисера відеоконтенту"),
    ("starsActor", "VideoContent", "Actor", False, "у ролях", "Зв'язує відеоконтент із ключовим актором"),
    ("hasGenre", "Content", "Genre", False, "має жанр", "Визначає жанрову належність контенту"),
    ("hasTheme", "Content", "Theme", False, "має тему", "Визначає провідні теми сюжету"),
    ("hasMood", "Content", "Mood", False, "має настрій", "Передає емоційний настрій контенту"),
    ("producedIn", "VideoContent", "Country", False, "вироблено в країні", "Фіксує країну виробництва відеоконтенту"),
    ("prefersGenre", "User", "Genre", False, "віддає перевагу жанру", "Описує улюблені жанри користувача"),
    ("watchedContent", "User", "VideoContent", False, "переглянув контент", "Фіксує історію переглядів користувача"),
]

# (prop_name, domain, xsd_type_name, label_uk, comment_uk)
DATA_PROPERTIES: list[tuple[str, str, str, str, str]] = [
    ("hasTitle", "Content", "string", "назва", "Офіційна назва контенту українською мовою"),
    ("releaseYear", "VideoContent", "integer", "рік випуску", "Рік прем'єри відеоконтенту"),
    ("durationMin", "VideoContent", "integer", "тривалість (хв)", "Тривалість відеоконтенту у хвилинах"),
    ("imdbRating", "VideoContent", "decimal", "рейтинг IMDb", "Оцінка контенту за шкалою IMDb"),
    ("ageLimit", "Content", "integer", "віковий ценз", "Мінімальний рекомендований вік глядача"),
    ("isPremiumOnly", "Content", "boolean", "лише для преміум", "Ознака платного преміум-доступу"),
    ("userAge", "User", "integer", "вік користувача", "Вік користувача у роках"),
    ("watchedCount", "User", "integer", "кількість переглядів", "Загальна кількість переглянутих творів"),
    ("fullName", "Person", "string", "повне ім'я", "Повне ім'я особи"),
]


FILMS: list[dict[str, Any]] = [
    {
        "id": "Interstellar",
        "class": "FeatureFilm",
        "title": "Інтерстеллар",
        "year": 2014,
        "duration": 169,
        "rating": "8.7",
        "age": 12,
        "premium": False,
        "director": "Christopher_Nolan",
        "actors": ["Matthew_McConaughey"],
        "genres": ["Genre_SciFi", "Genre_Drama"],
        "themes": ["Theme_SpaceTime"],
        "moods": ["Mood_Epic", "Mood_Philosophical"],
        "countries": ["Country_USA", "Country_UK"],
    },
    {
        "id": "Inception",
        "class": "FeatureFilm",
        "title": "Початок",
        "year": 2010,
        "duration": 148,
        "rating": "8.8",
        "age": 12,
        "premium": True,
        "director": "Christopher_Nolan",
        "actors": ["Leonardo_DiCaprio"],
        "genres": ["Genre_SciFi", "Genre_Action", "Genre_Thriller"],
        "themes": ["Theme_Dreams"],
        "moods": ["Mood_Tense", "Mood_Philosophical"],
        "countries": ["Country_USA", "Country_UK"],
    },
    {
        "id": "The_Matrix",
        "class": "FeatureFilm",
        "title": "Матриця",
        "year": 1999,
        "duration": 136,
        "rating": "8.7",
        "age": 16,
        "premium": False,
        "director": "Lana_Wachowski",
        "actors": ["Keanu_Reeves"],
        "genres": ["Genre_SciFi", "Genre_Action"],
        "themes": ["Theme_SimulatedReality"],
        "moods": ["Mood_Philosophical", "Mood_Tense"],
        "countries": ["Country_USA"],
    },
    {
        "id": "Blade_Runner_2049",
        "class": "FeatureFilm",
        "title": "Той, хто біжить по лезу 2049",
        "year": 2017,
        "duration": 164,
        "rating": "8.0",
        "age": 18,
        "premium": True,
        "director": "Denis_Villeneuve",
        "actors": [],
        "genres": ["Genre_SciFi", "Genre_Drama"],
        "themes": ["Theme_SimulatedReality"],
        "moods": ["Mood_Atmospheric", "Mood_Philosophical"],
        "countries": ["Country_USA", "Country_Canada"],
    },
    {
        "id": "Arrival",
        "class": "FeatureFilm",
        "title": "Прибуття",
        "year": 2016,
        "duration": 116,
        "rating": "7.9",
        "age": 12,
        "premium": False,
        "director": "Denis_Villeneuve",
        "actors": [],
        "genres": ["Genre_SciFi", "Genre_Drama"],
        "themes": ["Theme_SpaceTime"],
        "moods": ["Mood_Philosophical", "Mood_Atmospheric"],
        "countries": ["Country_USA", "Country_Canada"],
    },
    {
        "id": "The_Dark_Knight",
        "class": "FeatureFilm",
        "title": "Темний лицар",
        "year": 2008,
        "duration": 152,
        "rating": "9.0",
        "age": 13,
        "premium": False,
        "director": "Christopher_Nolan",
        "actors": ["Christian_Bale"],
        "genres": ["Genre_Action", "Genre_Crime", "Genre_Drama"],
        "themes": ["Theme_SocialInequality"],
        "moods": ["Mood_Tense", "Mood_Epic"],
        "countries": ["Country_USA", "Country_UK"],
    },
    {
        "id": "The_Godfather",
        "class": "ClassicFilm",
        "title": "Хрещений батько",
        "year": 1972,
        "duration": 175,
        "rating": "9.2",
        "age": 18,
        "premium": False,
        "director": "Francis_Ford_Coppola",
        "actors": ["Al_Pacino"],
        "genres": ["Genre_Crime", "Genre_Drama"],
        "themes": ["Theme_FamilyHonor"],
        "moods": ["Mood_Epic", "Mood_Tense"],
        "countries": ["Country_USA"],
    },
    {
        "id": "Pulp_Fiction",
        "class": "ClassicFilm",
        "title": "Кримінальне чтиво",
        "year": 1994,
        "duration": 154,
        "rating": "8.9",
        "age": 18,
        "premium": False,
        "director": "Quentin_Tarantino",
        "actors": [],
        "genres": ["Genre_Crime", "Genre_Drama"],
        "themes": ["Theme_FamilyHonor"],
        "moods": ["Mood_Tense"],
        "countries": ["Country_USA"],
    },
    {
        "id": "Parasite",
        "class": "FeatureFilm",
        "title": "Паразити",
        "year": 2019,
        "duration": 132,
        "rating": "8.5",
        "age": 18,
        "premium": True,
        "director": "Bong_Joon_Ho",
        "actors": [],
        "genres": ["Genre_Thriller", "Genre_Drama"],
        "themes": ["Theme_SocialInequality"],
        "moods": ["Mood_Tense", "Mood_Atmospheric"],
        "countries": ["Country_SouthKorea"],
    },
    {
        "id": "Spirited_Away",
        "class": "AnimatedFilm",
        "title": "Віднесені привидами",
        "year": 2001,
        "duration": 125,
        "rating": "8.6",
        "age": 6,
        "premium": False,
        "director": "Hayao_Miyazaki",
        "actors": [],
        "genres": ["Genre_Animation", "Genre_Drama"],
        "themes": ["Theme_ComingOfAge"],
        "moods": ["Mood_Atmospheric", "Mood_Philosophical"],
        "countries": ["Country_Japan"],
    },
    {
        "id": "The_Truman_Show",
        "class": "FeatureFilm",
        "title": "Шоу Трумена",
        "year": 1998,
        "duration": 103,
        "rating": "8.2",
        "age": 12,
        "premium": False,
        "director": "Peter_Weir",
        "actors": [],
        "genres": ["Genre_Drama", "Genre_SciFi"],
        "themes": ["Theme_SimulatedReality"],
        "moods": ["Mood_Philosophical"],
        "countries": ["Country_USA"],
    },
    {
        "id": "The_Green_Mile",
        "class": "FeatureFilm",
        "title": "Зелена миля",
        "year": 1999,
        "duration": 189,
        "rating": "8.6",
        "age": 16,
        "premium": True,
        "director": "Frank_Darabont",
        "actors": ["Tim_Robbins"],
        "genres": ["Genre_Drama", "Genre_Crime"],
        "themes": ["Theme_SocialInequality"],
        "moods": ["Mood_Atmospheric", "Mood_Philosophical"],
        "countries": ["Country_USA"],
    },
]

DIRECTORS: dict[str, str] = {
    "Christopher_Nolan": "Крістофер Нолан",
    "Lana_Wachowski": "Лана Вачовські",
    "Denis_Villeneuve": "Дені Вільньов",
    "Francis_Ford_Coppola": "Френсіс Форд Коппола",
    "Quentin_Tarantino": "Квентін Тарантіно",
    "Bong_Joon_Ho": "Пон Джун Хо",
    "Hayao_Miyazaki": "Хаяо Міядзакі",
    "Peter_Weir": "Пітер Вір",
    "Frank_Darabont": "Френк Дарабонт",
}

ACTORS: dict[str, str] = {
    "Matthew_McConaughey": "Меттью Макконагі",
    "Leonardo_DiCaprio": "Леонардо Ді Капріо",
    "Keanu_Reeves": "Кіану Рівз",
    "Christian_Bale": "Крістіан Бейл",
    "Al_Pacino": "Аль Пачіно",
    "Tim_Robbins": "Тім Роббінс",
}

GENRES: dict[str, str] = {
    "Genre_SciFi": "Наукова фантастика",
    "Genre_Crime": "Кримінал",
    "Genre_Thriller": "Трилер",
    "Genre_Animation": "Анімація",
    "Genre_Drama": "Драма",
    "Genre_Action": "Бойовик",
}

THEMES: dict[str, str] = {
    "Theme_SpaceTime": "Космос і час",
    "Theme_SimulatedReality": "Симульована реальність",
    "Theme_Dreams": "Свідомість і сни",
    "Theme_SocialInequality": "Соціальна нерівність",
    "Theme_FamilyHonor": "Сім'я і влада",
    "Theme_ComingOfAge": "Дорослішання",
}

MOODS: dict[str, str] = {
    "Mood_Philosophical": "Філософський",
    "Mood_Tense": "Напружений",
    "Mood_Epic": "Епічний",
    "Mood_Atmospheric": "Атмосферний",
}

COUNTRIES: dict[str, str] = {
    "Country_USA": "США",
    "Country_UK": "Велика Британія",
    "Country_SouthKorea": "Південна Корея",
    "Country_Japan": "Японія",
    "Country_Canada": "Канада",
}

USERS: list[dict[str, Any]] = [
    {
        "id": "User_Olena",
        "class": "PremiumUser",
        "name": "Олена Ковальчук",
        "age": 26,
        "watched_count": 65,
        "prefers": ["Genre_SciFi", "Genre_Drama"],
        "watched": ["Interstellar"],
    },
    {
        "id": "User_Taras",
        "class": "MinorUser",
        "name": "Тарас Мельник",
        "age": 16,
        "watched_count": 12,
        "prefers": ["Genre_SciFi", "Genre_Animation"],
        "watched": ["The_Matrix"],
    },
    {
        "id": "User_Maria",
        "class": "FreeUser",
        "name": "Марія Савченко",
        "age": 30,
        "watched_count": 20,
        "prefers": ["Genre_Thriller", "Genre_Crime"],
        "watched": ["The_Dark_Knight"],
    },
]


def build_ontology(output_path: Path = OWL_PATH) -> Graph:
    """Будує OWL-онтологію cinema_v2.owl і зберігає її у форматі RDF/XML."""
    g = Graph()
    g.bind("cinema", CINEMA)
    g.bind("owl", OWL)
    g.bind("rdf", RDF)
    g.bind("rdfs", RDFS)
    g.bind("xsd", XSD)

    ont_uri = Namespace(BASE_IRI)[""]
    g.add((ont_uri, RDF.type, OWL.Ontology))
    g.add((ont_uri, RDFS.label, Literal("Онтологія стрімінгової платформи фільмів (v2)", lang="uk")))
    g.add(
        (
            ont_uri,
            RDFS.comment,
            Literal(
                "Наскрізна навчальна онтологія для теми № 4: класи, властивості та індивіди (Лаб. 2).",
                lang="uk",
            ),
        )
    )

    # 1. Класи
    for cls_name, parent_name, label_uk, comment_uk in CLASSES:
        cls_uri = CINEMA[cls_name]
        g.add((cls_uri, RDF.type, OWL.Class))
        g.add((cls_uri, RDFS.label, Literal(label_uk, lang="uk")))
        g.add((cls_uri, RDFS.comment, Literal(comment_uk, lang="uk")))
        if parent_name:
            g.add((cls_uri, RDFS.subClassOf, CINEMA[parent_name]))

    # 2. Об'єктні властивості
    for prop_name, domain_name, range_name, is_func, label_uk, comment_uk in OBJECT_PROPERTIES:
        prop_uri = CINEMA[prop_name]
        g.add((prop_uri, RDF.type, OWL.ObjectProperty))
        if is_func:
            g.add((prop_uri, RDF.type, OWL.FunctionalProperty))
        g.add((prop_uri, RDFS.domain, CINEMA[domain_name]))
        g.add((prop_uri, RDFS.range, CINEMA[range_name]))
        g.add((prop_uri, RDFS.label, Literal(label_uk, lang="uk")))
        g.add((prop_uri, RDFS.comment, Literal(comment_uk, lang="uk")))

    # 3. Властивості даних
    for prop_name, domain_name, xsd_type, label_uk, comment_uk in DATA_PROPERTIES:
        prop_uri = CINEMA[prop_name]
        g.add((prop_uri, RDF.type, OWL.DatatypeProperty))
        g.add((prop_uri, RDFS.domain, CINEMA[domain_name]))
        g.add((prop_uri, RDFS.range, XSD[xsd_type]))
        g.add((prop_uri, RDFS.label, Literal(label_uk, lang="uk")))
        g.add((prop_uri, RDFS.comment, Literal(comment_uk, lang="uk")))

    # 4. Довідникові індивіди
    for ind_id, label in GENRES.items():
        ind = CINEMA[ind_id]
        g.add((ind, RDF.type, OWL.NamedIndividual))
        g.add((ind, RDF.type, CINEMA["Genre"]))
        g.add((ind, RDFS.label, Literal(label, lang="uk")))

    for ind_id, label in THEMES.items():
        ind = CINEMA[ind_id]
        g.add((ind, RDF.type, OWL.NamedIndividual))
        g.add((ind, RDF.type, CINEMA["Theme"]))
        g.add((ind, RDFS.label, Literal(label, lang="uk")))

    for ind_id, label in MOODS.items():
        ind = CINEMA[ind_id]
        g.add((ind, RDF.type, OWL.NamedIndividual))
        g.add((ind, RDF.type, CINEMA["Mood"]))
        g.add((ind, RDFS.label, Literal(label, lang="uk")))

    for ind_id, label in COUNTRIES.items():
        ind = CINEMA[ind_id]
        g.add((ind, RDF.type, OWL.NamedIndividual))
        g.add((ind, RDF.type, CINEMA["Country"]))
        g.add((ind, RDFS.label, Literal(label, lang="uk")))

    for ind_id, full_name in DIRECTORS.items():
        ind = CINEMA[ind_id]
        g.add((ind, RDF.type, OWL.NamedIndividual))
        g.add((ind, RDF.type, CINEMA["Director"]))
        g.add((ind, RDFS.label, Literal(full_name, lang="uk")))
        g.add((ind, CINEMA["fullName"], Literal(full_name, datatype=XSD.string)))

    for ind_id, full_name in ACTORS.items():
        ind = CINEMA[ind_id]
        g.add((ind, RDF.type, OWL.NamedIndividual))
        g.add((ind, RDF.type, CINEMA["Actor"]))
        g.add((ind, RDFS.label, Literal(full_name, lang="uk")))
        g.add((ind, CINEMA["fullName"], Literal(full_name, datatype=XSD.string)))

    # 5. Фільми
    for film in FILMS:
        ind = CINEMA[film["id"]]
        g.add((ind, RDF.type, OWL.NamedIndividual))
        g.add((ind, RDF.type, CINEMA[film["class"]]))
        g.add((ind, RDFS.label, Literal(film["title"], lang="uk")))
        g.add((ind, CINEMA["hasTitle"], Literal(film["title"], datatype=XSD.string)))
        g.add((ind, CINEMA["releaseYear"], Literal(film["year"], datatype=XSD.integer)))
        g.add((ind, CINEMA["durationMin"], Literal(film["duration"], datatype=XSD.integer)))
        g.add((ind, CINEMA["imdbRating"], Literal(Decimal(film["rating"]), datatype=XSD.decimal)))
        g.add((ind, CINEMA["ageLimit"], Literal(film["age"], datatype=XSD.integer)))
        g.add((ind, CINEMA["isPremiumOnly"], Literal(film["premium"], datatype=XSD.boolean)))
        g.add((ind, CINEMA["directedBy"], CINEMA[film["director"]]))
        for actor_id in film["actors"]:
            g.add((ind, CINEMA["starsActor"], CINEMA[actor_id]))
        for genre_id in film["genres"]:
            g.add((ind, CINEMA["hasGenre"], CINEMA[genre_id]))
        for theme_id in film["themes"]:
            g.add((ind, CINEMA["hasTheme"], CINEMA[theme_id]))
        for mood_id in film["moods"]:
            g.add((ind, CINEMA["hasMood"], CINEMA[mood_id]))
        for country_id in film["countries"]:
            g.add((ind, CINEMA["producedIn"], CINEMA[country_id]))

    # 6. Користувачі
    for user in USERS:
        ind = CINEMA[user["id"]]
        g.add((ind, RDF.type, OWL.NamedIndividual))
        g.add((ind, RDF.type, CINEMA[user["class"]]))
        g.add((ind, RDFS.label, Literal(user["name"], lang="uk")))
        g.add((ind, CINEMA["fullName"], Literal(user["name"], datatype=XSD.string)))
        g.add((ind, CINEMA["userAge"], Literal(user["age"], datatype=XSD.integer)))
        g.add((ind, CINEMA["watchedCount"], Literal(user["watched_count"], datatype=XSD.integer)))
        for genre_id in user["prefers"]:
            g.add((ind, CINEMA["prefersGenre"], CINEMA[genre_id]))
        for film_id in user["watched"]:
            g.add((ind, CINEMA["watchedContent"], CINEMA[film_id]))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(destination=str(output_path), format="pretty-xml", encoding="utf-8")
    return g


def compute_max_class_depth() -> int:
    parent_map = {name: parent for name, parent, _, _ in CLASSES}

    def depth(cls_name: str) -> int:
        d = 1
        cur = parent_map[cls_name]
        while cur is not None:
            d += 1
            cur = parent_map[cur]
        return d

    return max(depth(name) for name in parent_map)


def verify_ontology(owl_path: Path = OWL_PATH) -> dict[str, Any]:
    """Перевіряє структуру онтології через rdflib та owlready2 за критеріями Лаб. 2."""
    g = Graph()
    g.parse(str(owl_path), format="xml")

    rdf_classes = set(g.subjects(RDF.type, OWL.Class))
    rdf_obj_props = set(g.subjects(RDF.type, OWL.ObjectProperty))
    rdf_data_props = set(g.subjects(RDF.type, OWL.DatatypeProperty))
    rdf_inds = set(g.subjects(RDF.type, OWL.NamedIndividual))

    for p in rdf_obj_props | rdf_data_props:
        assert (p, RDFS.domain, None) in g, f"Властивість {p} без domain"
        assert (p, RDFS.range, None) in g, f"Властивість {p} без range"

    world = owlready2.World()
    onto = world.get_ontology(str(owl_path)).load()
    owl_classes = list(onto.classes())
    owl_obj_props = list(onto.object_properties())
    owl_data_props = list(onto.data_properties())
    owl_inds = list(onto.individuals())

    max_depth = compute_max_class_depth()

    assert len(owl_classes) >= 15, f"Очікується >= 15 класів, є {len(owl_classes)}"
    assert max_depth >= 3, f"Очікується глибина >= 3, є {max_depth}"
    assert len(owl_obj_props) >= 5, f"Очікується >= 5 об'єктних властивостей, є {len(owl_obj_props)}"
    assert len(owl_data_props) >= 3, f"Очікується >= 3 властивостей даних, є {len(owl_data_props)}"
    assert len(owl_inds) >= 10, f"Очікується >= 10 індивідів, є {len(owl_inds)}"

    return {
        "triples": len(g),
        "classes": len(owl_classes),
        "rdflib_classes": len(rdf_classes),
        "max_depth": max_depth,
        "object_properties": len(owl_obj_props),
        "data_properties": len(owl_data_props),
        "individuals": len(owl_inds),
        "films": len(FILMS),
        "users": len(USERS),
        "rdf_obj_props": len(rdf_obj_props),
        "rdf_data_props": len(rdf_data_props),
        "rdf_inds": len(rdf_inds),
    }


def main() -> None:
    build_ontology(OWL_PATH)
    stats = verify_ontology(OWL_PATH)
    print(f"Онтологію збережено: {OWL_PATH}")
    print(f"Трійок RDF: {stats['triples']}")
    print(f"Класів: {stats['classes']} (глибина таксономії: {stats['max_depth']} рівні)")
    print(f"Об'єктних властивостей: {stats['object_properties']}")
    print(f"Властивостей даних: {stats['data_properties']}")
    print(f"Індивідів: {stats['individuals']} (зокрема фільмів: {stats['films']}, користувачів: {stats['users']})")


if __name__ == "__main__":
    main()
