"""Лабораторна робота № 1: Класичні моделі представлення знань.

Виконав: Горбик Станіслав Олегович
Предметна область (Тема № 4): Рекомендаційна система контенту (стрімінг фільмів).
Реалізовано три класичні моделі представлення знань без зовнішніх залежностей:
1. Продукційна модель із багатокроковим прямим виведенням (forward chaining).
2. Фреймова модель на основі ієрархії класів Python зі слотами за умовчанням.
3. Семантична мережа на базі словника суміжності з алгоритмами обходу графа.
"""

from __future__ import annotations

from collections import deque
from copy import deepcopy
from typing import Any, Callable


# ============================================================================
# 1. ПРОДУКЦІЙНА МОДЕЛЬ (Етап 3)
# ============================================================================

INITIAL_FACTS: list[dict[str, Any]] = [
    # --- Декларативні факти про фільми (8 об'єктів) ---
    {
        "type": "film",
        "id": "interstellar",
        "title": "Інтерстеллар",
        "genre": "sci-fi",
        "release_year": 2014,
        "imdb_rating": 8.7,
        "age_limit": 12,
        "premium_only": False,
    },
    {
        "type": "film",
        "id": "inception",
        "title": "Початок",
        "genre": "sci-fi",
        "release_year": 2010,
        "imdb_rating": 8.8,
        "age_limit": 12,
        "premium_only": True,
    },
    {
        "type": "film",
        "id": "matrix",
        "title": "Матриця",
        "genre": "sci-fi",
        "release_year": 1999,
        "imdb_rating": 8.7,
        "age_limit": 16,
        "premium_only": False,
    },
    {
        "type": "film",
        "id": "blade_runner_2049",
        "title": "Той, хто біжить по лезу 2049",
        "genre": "sci-fi",
        "release_year": 2017,
        "imdb_rating": 8.0,
        "age_limit": 18,
        "premium_only": True,
    },
    {
        "type": "film",
        "id": "godfather",
        "title": "Хрещений батько",
        "genre": "crime",
        "release_year": 1972,
        "imdb_rating": 9.2,
        "age_limit": 18,
        "premium_only": False,
    },
    {
        "type": "film",
        "id": "parasite",
        "title": "Паразити",
        "genre": "thriller",
        "release_year": 2019,
        "imdb_rating": 8.5,
        "age_limit": 18,
        "premium_only": True,
    },
    {
        "type": "film",
        "id": "spirited_away",
        "title": "Віднесені привидами",
        "genre": "animation",
        "release_year": 2001,
        "imdb_rating": 8.6,
        "age_limit": 6,
        "premium_only": False,
    },
    {
        "type": "film",
        "id": "dark_knight",
        "title": "Темний лицар",
        "genre": "action",
        "release_year": 2008,
        "imdb_rating": 9.0,
        "age_limit": 13,
        "premium_only": False,
    },
    # --- Декларативні факти про користувачів (3 користувачі) ---
    {
        "type": "user",
        "id": "u_olena",
        "name": "Олена",
        "age": 26,
        "subscription": "premium",
        "favorite_genres": ["sci-fi", "drama"],
        "watched_count": 65,
    },
    {
        "type": "user",
        "id": "u_taras",
        "name": "Тарас",
        "age": 16,
        "subscription": "free",
        "favorite_genres": ["sci-fi", "animation"],
        "watched_count": 12,
    },
    {
        "type": "user",
        "id": "u_maria",
        "name": "Марія",
        "age": 30,
        "subscription": "free",
        "favorite_genres": ["thriller", "crime"],
        "watched_count": 20,
    },
    # --- Факти про вже переглянуті фільми (2 факти; разом 13 вихідних фактів) ---
    {"type": "watched", "user_id": "u_olena", "film_id": "interstellar"},
    {"type": "watched", "user_id": "u_taras", "film_id": "matrix"},
]


def rule_classic_film(facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """ЯКЩО фільм вийшов до 2000 року і має рейтинг IMDb >= 8.0, ТО це класичний хіт."""
    new_facts = []
    for f in facts:
        if f["type"] == "film" and f["release_year"] < 2000 and f["imdb_rating"] >= 8.0:
            new_facts.append(
                {
                    "type": "classification",
                    "film_id": f["id"],
                    "label": "classic_hit",
                    "rule": "rule_classic_film",
                }
            )
    return new_facts


def rule_top_rated(facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """ЯКЩО фільм має рейтинг IMDb >= 8.5, ТО це високорейтинговий контент."""
    new_facts = []
    for f in facts:
        if f["type"] == "film" and f["imdb_rating"] >= 8.5:
            new_facts.append(
                {
                    "type": "classification",
                    "film_id": f["id"],
                    "label": "top_rated",
                    "rule": "rule_top_rated",
                }
            )
    return new_facts


def rule_age_restricted(facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """ЯКЩО вік користувача < 18 і віковий ценз фільму >= 18, ТО доступ обмежено за віком."""
    users = [f for f in facts if f["type"] == "user" and f["age"] < 18]
    films = [f for f in facts if f["type"] == "film" and f["age_limit"] >= 18]
    new_facts = []
    for u in users:
        for film in films:
            new_facts.append(
                {
                    "type": "access_restriction",
                    "user_id": u["id"],
                    "film_id": film["id"],
                    "reason": "age_limit_18_plus",
                    "rule": "rule_age_restricted",
                }
            )
    return new_facts


def rule_premium_required(facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """ЯКЩО підписка free і фільм позначений premium_only, ТО потрібна преміум-підписка."""
    users = [f for f in facts if f["type"] == "user" and f["subscription"] == "free"]
    films = [f for f in facts if f["type"] == "film" and f["premium_only"]]
    new_facts = []
    for u in users:
        for film in films:
            new_facts.append(
                {
                    "type": "access_restriction",
                    "user_id": u["id"],
                    "film_id": film["id"],
                    "reason": "requires_premium",
                    "rule": "rule_premium_required",
                }
            )
    return new_facts


def rule_genre_candidate(facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """ЯКЩО фільм відповідає улюбленому жанру користувача і ще не переглянутий, ТО він кандидат."""
    users = [f for f in facts if f["type"] == "user"]
    films = [f for f in facts if f["type"] == "film"]
    watched = {(f["user_id"], f["film_id"]) for f in facts if f["type"] == "watched"}
    new_facts = []
    for u in users:
        for film in films:
            if (
                film["genre"] in u["favorite_genres"]
                and (u["id"], film["id"]) not in watched
            ):
                new_facts.append(
                    {
                        "type": "candidate_recommendation",
                        "user_id": u["id"],
                        "film_id": film["id"],
                        "matched_genre": film["genre"],
                        "rule": "rule_genre_candidate",
                    }
                )
    return new_facts


def rule_priority_recommendation(facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Крок 2 ланцюжка: ЯКЩО кандидат має класифікацію (top_rated/classic_hit) і немає обмежень доступу, ТО це пріоритетна рекомендація."""
    candidates = [f for f in facts if f["type"] == "candidate_recommendation"]
    classifications = [f for f in facts if f["type"] == "classification"]
    restricted_pairs = {
        (f["user_id"], f["film_id"])
        for f in facts
        if f["type"] == "access_restriction"
    }
    new_facts = []
    for cand in candidates:
        pair = (cand["user_id"], cand["film_id"])
        if pair in restricted_pairs:
            continue
        labels = sorted(
            {
                c["label"]
                for c in classifications
                if c["film_id"] == cand["film_id"]
            }
        )
        if labels:
            new_facts.append(
                {
                    "type": "priority_recommendation",
                    "user_id": cand["user_id"],
                    "film_id": cand["film_id"],
                    "basis": "+".join(labels),
                    "rule": "rule_priority_recommendation",
                }
            )
    return new_facts


def rule_blocked_recommendation(facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Крок 2 ланцюжка: ЯКЩО кандидат має обмеження доступу, ТО рекомендацію заблоковано із зазначенням причини."""
    candidates = [f for f in facts if f["type"] == "candidate_recommendation"]
    restrictions = [f for f in facts if f["type"] == "access_restriction"]
    new_facts = []
    for cand in candidates:
        reasons = sorted(
            {
                r["reason"]
                for r in restrictions
                if r["user_id"] == cand["user_id"] and r["film_id"] == cand["film_id"]
            }
        )
        if reasons:
            new_facts.append(
                {
                    "type": "blocked_recommendation",
                    "user_id": cand["user_id"],
                    "film_id": cand["film_id"],
                    "reasons": reasons,
                    "rule": "rule_blocked_recommendation",
                }
            )
    return new_facts


def rule_loyal_vip(facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """ЯКЩО користувач має premium і переглянув >= 50 фільмів, ТО статус vip_cinephile."""
    new_facts = []
    for f in facts:
        if (
            f["type"] == "user"
            and f["subscription"] == "premium"
            and f["watched_count"] >= 50
        ):
            new_facts.append(
                {
                    "type": "loyalty_status",
                    "user_id": f["id"],
                    "tier": "vip_cinephile",
                    "rule": "rule_loyal_vip",
                }
            )
    return new_facts


def rule_early_access(facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Крок 2 ланцюжка: ЯКЩО користувач має статус vip_cinephile, ТО надати ранній доступ до прем'єр."""
    new_facts = []
    for f in facts:
        if f["type"] == "loyalty_status" and f["tier"] == "vip_cinephile":
            new_facts.append(
                {
                    "type": "perk",
                    "user_id": f["user_id"],
                    "perk_name": "early_access_premieres",
                    "rule": "rule_early_access",
                }
            )
    return new_facts


PRODUCTION_RULES: list[Callable[[list[dict[str, Any]]], list[dict[str, Any]]]] = [
    rule_classic_film,
    rule_top_rated,
    rule_age_restricted,
    rule_premium_required,
    rule_genre_candidate,
    rule_priority_recommendation,
    rule_blocked_recommendation,
    rule_loyal_vip,
    rule_early_access,
]


def forward_chaining(
    initial_facts: list[dict[str, Any]],
    rules: list[Callable[[list[dict[str, Any]]], list[dict[str, Any]]]],
    max_iterations: int = 10,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Ітеративне пряме виведення (forward chaining) до досягнення фіксованої точки.

    Повертає:
        (усі_факти, журнал_ітерацій)
    """
    facts = deepcopy(initial_facts)
    trace: list[dict[str, Any]] = []

    for iteration in range(1, max_iterations + 1):
        new_facts: list[dict[str, Any]] = []
        for rule in rules:
            new_facts.extend(rule(facts))

        # Уникаємо дублікатів як відносно робочої пам'яті, так і в межах однієї ітерації
        added: list[dict[str, Any]] = []
        for candidate in new_facts:
            if candidate not in facts and candidate not in added:
                added.append(candidate)

        if not added:
            break

        facts.extend(added)
        trace.append({"iteration": iteration, "added": added})

    return facts, trace


# ============================================================================
# 2. ФРЕЙМОВА МОДЕЛЬ (Етап 4)
# ============================================================================


class Frame:
    """Базовий фрейм предметної області з довільними іменованими слотами."""

    def __init__(self, **slots: Any) -> None:
        for key, value in slots.items():
            setattr(self, key, value)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({vars(self)})"


class Content(Frame):
    """Батьківський фрейм для будь-якої одиниці контенту на платформі."""

    default_content_type = "general"
    default_age_limit = 0
    default_max_quality = "HD"
    default_premium_only = False

    def __init__(self, **slots: Any) -> None:
        slots.setdefault("content_type", self.default_content_type)
        slots.setdefault("age_limit", self.default_age_limit)
        slots.setdefault("max_quality", self.default_max_quality)
        slots.setdefault("premium_only", self.default_premium_only)
        super().__init__(**slots)


class VideoContent(Content):
    """Проміжний фрейм відеоконтенту: перевизначає content_type і додає мову."""

    default_content_type = "video"
    default_language = "en"

    def __init__(self, **slots: Any) -> None:
        slots.setdefault("language", self.default_language)
        super().__init__(**slots)


class FeatureFilm(VideoContent):
    """Дочірній фрейм повнометражного фільму: перевизначає тип і якість 4K за умовчанням."""

    default_content_type = "feature_film"
    default_max_quality = "4K"
    default_duration_min = 120

    def __init__(self, **slots: Any) -> None:
        slots.setdefault("duration_min", self.default_duration_min)
        super().__init__(**slots)


class AnimatedFilm(VideoContent):
    """Дочірній фрейм анімаційного фільму: перевизначає тип і віковий поріг 6+."""

    default_content_type = "animated_film"
    default_age_limit = 6

    def __init__(self, **slots: Any) -> None:
        super().__init__(**slots)


class User(Frame):
    """Батьківський фрейм користувача стрімінгового сервісу."""

    default_subscription = "free"
    default_max_streams = 1
    default_max_quality = "720p"
    default_can_download = False

    def __init__(self, **slots: Any) -> None:
        slots.setdefault("subscription", self.default_subscription)
        slots.setdefault("max_streams", self.default_max_streams)
        slots.setdefault("max_quality", self.default_max_quality)
        slots.setdefault("can_download", self.default_can_download)
        super().__init__(**slots)


class PremiumUser(User):
    """Дочірній фрейм преміум-користувача з перевизначеними лімітами доступу."""

    default_subscription = "premium"
    default_max_streams = 4
    default_max_quality = "4K"
    default_can_download = True

    def __init__(self, **slots: Any) -> None:
        super().__init__(**slots)


class MinorUser(User):
    """Дочірній фрейм неповнолітнього користувача з обмеженням допустимого цензу."""

    default_subscription = "family_child"
    default_max_allowed_age = 12

    def __init__(self, **slots: Any) -> None:
        slots.setdefault("max_allowed_age", self.default_max_allowed_age)
        super().__init__(**slots)


def build_sample_frames() -> dict[str, Frame]:
    """Створює демонстраційні екземпляри фреймів із наслідуванням і перевизначенням."""
    return {
        "base_content": Content(title="Трейлер платформи", content_id="promo_1"),
        "feature_film": FeatureFilm(
            title="Початок",
            content_id="inception",
            duration_min=148,
            premium_only=True,
        ),
        "animated_film": AnimatedFilm(
            title="Віднесені привидами",
            content_id="spirited_away",
            language="ja",
            duration_min=125,
        ),
        "free_user": User(name="Тарас", user_id="u_taras"),
        "premium_user": PremiumUser(name="Олена", user_id="u_olena"),
        "minor_user": MinorUser(name="Аліна", user_id="u_alina", max_allowed_age=16),
    }


# ============================================================================
# 3. СЕМАНТИЧНА МЕРЕЖА (Етап 5)
# ============================================================================


def build_semantic_network() -> dict[str, list[tuple[str, str]]]:
    """Будує семантичну мережу предметної області «Стрімінг фільмів» (16 понять, 5 типів відношень)."""
    graph: dict[str, list[tuple[str, str]]] = {}

    def add_relation(subject: str, relation: str, obj: str) -> None:
        graph.setdefault(subject, []).append((relation, obj))

    # Ієрархія класів і екземплярів (is-a)
    add_relation("Контент", "is-a", "Сутність")
    add_relation("Відеоконтент", "is-a", "Контент")
    add_relation("Повнометражний_фільм", "is-a", "Відеоконтент")
    add_relation("Анімаційний_фільм", "is-a", "Відеоконтент")
    add_relation("Фільм_Інтерстеллар", "is-a", "Повнометражний_фільм")
    add_relation("Фільм_Початок", "is-a", "Повнометражний_фільм")
    add_relation("Фільм_Віднесені_привидами", "is-a", "Анімаційний_фільм")

    add_relation("Особа", "is-a", "Сутність")
    add_relation("Режисер", "is-a", "Особа")
    add_relation("Крістофер_Нолан", "is-a", "Режисер")
    add_relation("Хаяо_Міядзакі", "is-a", "Режисер")

    # Композиція / належність (part-of)
    add_relation("Повнометражний_фільм", "part-of", "Каталог_стрімінгу")
    add_relation("Анімаційний_фільм", "part-of", "Каталог_стрімінгу")
    add_relation("Рекомендаційний_модуль", "part-of", "Стрімінгова_платформа")
    add_relation("Каталог_стрімінгу", "part-of", "Стрімінгова_платформа")

    # Властивості (has-property)
    add_relation("Контент", "has-property", "Назва")
    add_relation("Контент", "has-property", "Віковий_ценз")
    add_relation("Відеоконтент", "has-property", "Тривалість_хв")
    add_relation("Відеоконтент", "has-property", "Рейтинг_IMDb")
    add_relation("Повнометражний_фільм", "has-property", "Підтримка_4K")
    add_relation("Особа", "has-property", "Повне_ім'я")

    # Доменно-специфічні відношення (directed-by, has-genre)
    add_relation("Фільм_Інтерстеллар", "directed-by", "Крістофер_Нолан")
    add_relation("Фільм_Початок", "directed-by", "Крістофер_Нолан")
    add_relation("Фільм_Віднесені_привидами", "directed-by", "Хаяо_Міядзакі")

    add_relation("Фільм_Інтерстеллар", "has-genre", "Наукова_фантастика")
    add_relation("Фільм_Початок", "has-genre", "Наукова_фантастика")
    add_relation("Фільм_Віднесені_привидами", "has-genre", "Аніме")

    return graph


def find_by_relation(
    graph: dict[str, list[tuple[str, str]]],
    subject: str,
    relation: str,
) -> list[str]:
    """Повертає прямі цільові поняття для заданого суб'єкта та типу відношення."""
    return [obj for rel, obj in graph.get(subject, []) if rel == relation]


def get_ancestors(
    graph: dict[str, list[tuple[str, str]]],
    concept: str,
) -> list[str]:
    """Знаходить усіх предків поняття за транзитивним відношенням is-a (BFS із захистом від циклів)."""
    ancestors: list[str] = []
    visited: set[str] = {concept}
    queue: deque[str] = deque([concept])

    while queue:
        current = queue.popleft()
        for parent in find_by_relation(graph, current, "is-a"):
            if parent not in visited:
                visited.add(parent)
                ancestors.append(parent)
                queue.append(parent)

    return ancestors


def get_inherited_properties(
    graph: dict[str, list[tuple[str, str]]],
    concept: str,
) -> list[str]:
    """Збирає власні й успадковані через ланцюжок is-a властивості (has-property)."""
    chain = [concept] + get_ancestors(graph, concept)
    props: list[str] = []
    for node in chain:
        for prop in find_by_relation(graph, node, "has-property"):
            if prop not in props:
                props.append(prop)
    return props


def find_path(
    graph: dict[str, list[tuple[str, str]]],
    start: str,
    target: str,
) -> list[tuple[str, str, str]] | None:
    """Знаходить найкоротший орієнтований шлях між поняттями у вигляді списку трійок."""
    if start == target:
        return []
    visited: set[str] = {start}
    queue: deque[tuple[str, list[tuple[str, str, str]]]] = deque([(start, [])])

    while queue:
        current, path = queue.popleft()
        for rel, nxt in graph.get(current, []):
            if nxt in visited:
                continue
            new_path = path + [(current, rel, nxt)]
            if nxt == target:
                return new_path
            visited.add(nxt)
            queue.append((nxt, new_path))

    return None


# ============================================================================
# 4. ПЕРЕВІРКА COMPETENCY QUESTIONS (Етап 6)
# ============================================================================


def answer_competency_questions(
    derived_facts: list[dict[str, Any]],
    frames: dict[str, Frame],
    graph: dict[str, list[tuple[str, str]]],
) -> list[dict[str, str]]:
    """Дає відповіді на 5 competency questions, використовуючи три реалізовані моделі."""
    film_titles = {f["id"]: f["title"] for f in derived_facts if f["type"] == "film"}

    # CQ1 (Продукційна): Які фільми пріоритетно рекомендувати Олені (u_olena)?
    olena_priority = [
        f"{film_titles[f['film_id']]} ({f['basis']})"
        for f in derived_facts
        if f["type"] == "priority_recommendation" and f["user_id"] == "u_olena"
    ]

    # CQ2 (Продукційна): Чому фільми наукової фантастики блокуються для Тараса (u_taras)?
    taras_blocked = [
        f"{film_titles[f['film_id']]}: {', '.join(f['reasons'])}"
        for f in derived_facts
        if f["type"] == "blocked_recommendation" and f["user_id"] == "u_taras"
    ]

    # CQ3 (Продукційна, багатокрокова): Який бонус отримує преміум-користувач із >= 50 переглядами?
    olena_perks = [
        f"{f['user_id']} -> {f['perk_name']}"
        for f in derived_facts
        if f["type"] == "perk" and f["user_id"] == "u_olena"
    ]

    # CQ4 (Фреймова): Яка якість відео та ліміт потоків діють за умовчанням для PremiumUser проти User?
    free_u = frames["free_user"]
    prem_u = frames["premium_user"]
    cq4_ans = (
        f"User(max_quality={free_u.max_quality}, max_streams={free_u.max_streams}, "
        f"can_download={free_u.can_download}) vs "
        f"PremiumUser(max_quality={prem_u.max_quality}, max_streams={prem_u.max_streams}, "
        f"can_download={prem_u.can_download})"
    )

    # CQ5 (Семантична мережа): Які предки й успадковані властивості має «Фільм_Інтерстеллар»?
    ancestors = get_ancestors(graph, "Фільм_Інтерстеллар")
    props = get_inherited_properties(graph, "Фільм_Інтерстеллар")
    cq5_ans = f"Предки: {ancestors}; Властивості: {props}"

    return [
        {
            "id": "CQ1",
            "question": "Які непереглянуті фільми пріоритетно рекомендувати користувачці Олені (u_olena)?",
            "model": "Продукційна (forward chaining)",
            "answer": "; ".join(olena_priority),
        },
        {
            "id": "CQ2",
            "question": "Які потенційні рекомендації заблоковано для неповнолітнього free-користувача Тараса (u_taras) і з якої причини?",
            "model": "Продукційна (forward chaining)",
            "answer": "; ".join(taras_blocked),
        },
        {
            "id": "CQ3",
            "question": "Чи отримує Олена ранній доступ до прем'єр через статус лояльності?",
            "model": "Продукційна (ланцюжок із 2 правил)",
            "answer": "; ".join(olena_perks),
        },
        {
            "id": "CQ4",
            "question": "Як змінюються параметри доступу за умовчанням під час переходу від User до PremiumUser?",
            "model": "Фреймова (наслідування та перевизначення слотів)",
            "answer": cq4_ans,
        },
        {
            "id": "CQ5",
            "question": "До яких надкласів належить «Фільм_Інтерстеллар» і які властивості він успадковує?",
            "model": "Семантична мережа (транзитивний обхід is-a)",
            "answer": cq5_ans,
        },
    ]


def collect_report_data() -> dict[str, Any]:
    """Запускає всі три моделі та повертає структурований словник результатів."""
    derived_facts, trace = forward_chaining(INITIAL_FACTS, PRODUCTION_RULES)
    frames = build_sample_frames()
    graph = build_semantic_network()
    cqs = answer_competency_questions(derived_facts, frames, graph)
    return {
        "initial_facts": INITIAL_FACTS,
        "derived_facts": derived_facts,
        "trace": trace,
        "frames": frames,
        "graph": graph,
        "cqs": cqs,
    }


def main() -> None:
    data = collect_report_data()

    print("=== 1. ПРОДУКЦІЙНА МОДЕЛЬ (FORWARD CHAINING) ===")
    print(f"Вихідних фактів: {len(data['initial_facts'])}, правил: {len(PRODUCTION_RULES)}")
    for step in data["trace"]:
        print(f"\nІтерація {step['iteration']} (додано фактів: {len(step['added'])}):")
        for fact in step["added"]:
            print(f"  + {fact}")
    print(f"\nУсього фактів у робочій пам'яті після зупинки: {len(data['derived_facts'])}")

    print("\n=== 2. ФРЕЙМОВА МОДЕЛЬ ===")
    for key, frame in data["frames"].items():
        print(f"  {key}: {frame}")

    print("\n=== 3. СЕМАНТИЧНА МЕРЕЖА ===")
    graph = data["graph"]
    concepts = set(graph.keys()) | {obj for edges in graph.values() for _, obj in edges}
    relations = {rel for edges in graph.values() for rel, _ in edges}
    print(f"Усього понять: {len(concepts)}, типів відношень: {len(relations)} ({sorted(relations)})")
    print("  find_by_relation('Фільм_Початок', 'directed-by') ->", find_by_relation(graph, "Фільм_Початок", "directed-by"))
    print("  get_ancestors('Фільм_Інтерстеллар') ->", get_ancestors(graph, "Фільм_Інтерстеллар"))
    print("  get_inherited_properties('Фільм_Інтерстеллар') ->", get_inherited_properties(graph, "Фільм_Інтерстеллар"))
    print("  find_path('Фільм_Інтерстеллар', 'Стрімінгова_платформа') ->", find_path(graph, "Фільм_Інтерстеллар", "Стрімінгова_платформа"))

    print("\n=== 4. ВІДПОВІДІ НА COMPETENCY QUESTIONS ===")
    for item in data["cqs"]:
        print(f"  [{item['id']}] ({item['model']}) {item['question']}")
        print(f"      Відповідь: {item['answer']}")


if __name__ == "__main__":
    main()
