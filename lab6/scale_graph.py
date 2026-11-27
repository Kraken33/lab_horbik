"""Синтетичні дані для експериментів із продуктивністю і двома моделями події (Додаток А).
Використання:
    python scale_graph.py generate   створити синтетичний граф (мітка Synthetic)
    python scale_graph.py profile    виміряти db hits запитів (PROFILE)
    python scale_graph.py clear      видалити синтетичні дані"""
import os
import random
import sys
from neo4j_conn import get_driver

# ------ НАЛАШТУВАННЯ: шаблон «учасник – подія – об'єкт» для ПО «cinema» ------
ACTOR, ITEM, EVENT = "User", "VideoContent", "WatchSession"
ACTOR_REL, ITEM_REL = "SESSION_USER", "SESSION_CONTENT"
SHORTCUT = "ACCESSED_CONTENT"
N_ACTORS, N_ITEMS = 1000, 2000
# ЗМІНЕНО: підтримка N_EVENTS зі змінної середовища для двох обсягів даних (10000 і 25000)
N_EVENTS = int(os.environ.get("N_EVENTS", "10000"))
BATCH = 2000


def batches(rows):
    for k in range(0, len(rows), BATCH):
        yield rows[k : k + BATCH]


def generate(driver):
    run = driver.execute_query
    random.seed(42)  # ті самі дані щоразу
    run(
        "CREATE CONSTRAINT resource_id IF NOT EXISTS "
        "FOR (n:Resource) REQUIRE n.id IS UNIQUE"
    )
    actors = [{"id": f"syn_a{i}"} for i in range(N_ACTORS)]
    items = [{"id": f"syn_i{i}", "title": f"Item {i}"} for i in range(N_ITEMS)]
    weights = [1 / (i + 1) for i in range(N_ITEMS)]  # популярні об'єкти частіші
    picks = random.choices(range(N_ITEMS), weights, k=N_EVENTS)
    events = [
        {
            "id": f"syn_e{k}",
            "a": f"syn_a{random.randrange(N_ACTORS)}",
            "i": f"syn_i{picks[k]}",
        }
        for k in range(N_EVENTS)
    ]
    for part in batches(actors):
        run(
            f"UNWIND $rows AS row MERGE (n:Resource {{id: row.id}}) "
            f"SET n:{ACTOR}:Synthetic",
            rows=part,
        )
    for part in batches(items):
        run(
            f"UNWIND $rows AS row MERGE (n:Resource {{id: row.id}}) "
            f"SET n:{ITEM}:Synthetic, n.title = row.title",
            rows=part,
        )
    for part in batches(events):
        run(
            f"UNWIND $rows AS row "
            f"MATCH (a:Resource {{id: row.a}}), (i:Resource {{id: row.i}}) "
            f"MERGE (e:Resource {{id: row.id}}) SET e:{EVENT}:Synthetic "
            f"MERGE (e)-[:{ACTOR_REL}]->(a) MERGE (e)-[:{ITEM_REL}]->(i) "
            f"MERGE (a)-[:{SHORTCUT}]->(i)",
            rows=part,
        )
    print(f"Створено вузлів: {N_ACTORS + N_ITEMS + N_EVENTS}")


def db_hits(plan):
    """Сума звернень до сховища по всьому дереву плану PROFILE."""
    return plan.get("dbHits", 0) + sum(db_hits(c) for c in plan.get("children", []))


TAIL = (
    "WHERE o <> me RETURN rec.id AS rec, count(DISTINCT o) AS score "
    "ORDER BY score DESC, rec LIMIT 5"
)
QUERIES = {  # рекомендація для одного учасника у двох моделях
    "модель 1 (подія – вузол)": (
        f"MATCH (me:{ACTOR} {{id: $id}})<-[:{ACTOR_REL}]-(:{EVENT})"
        f"-[:{ITEM_REL}]->(x), "
        f"(x)<-[:{ITEM_REL}]-(:{EVENT})-[:{ACTOR_REL}]->(o), "
        f"(o)<-[:{ACTOR_REL}]-(:{EVENT})-[:{ITEM_REL}]->(rec) " + TAIL
    ),
    "модель 2 (ярлик-відношення)": (
        f"MATCH (me:{ACTOR} {{id: $id}})-[:{SHORTCUT}]->(x)<-[:{SHORTCUT}]-(o), "
        f"(o)-[:{SHORTCUT}]->(rec) " + TAIL
    ),
}


def profile(driver):
    run = driver.execute_query
    for name, query in QUERIES.items():
        res = run("PROFILE " + query, id="syn_a1")
        top = [(r["rec"], r["score"]) for r in res.records][:3]
        print(f"{name:28} db hits: {db_hits(res.summary.profile):8} топ: {top}")
    lookup = f"MATCH (b:{ITEM} {{title: $t}}) RETURN b.id"  # неключова властивість
    run("DROP INDEX item_title IF EXISTS")
    before = db_hits(run("PROFILE " + lookup, t="Item 1500").summary.profile)
    run(f"CREATE INDEX item_title IF NOT EXISTS FOR (b:{ITEM}) ON (b.title)")
    run("CALL db.awaitIndexes()")
    after = db_hits(run("PROFILE " + lookup, t="Item 1500").summary.profile)
    print(f"пошук за title: без індексу {before} db hits, з індексом {after}")


def clear(driver):
    driver.execute_query("MATCH (n:Synthetic) DETACH DELETE n")
    driver.execute_query("DROP INDEX item_title IF EXISTS")
    print("Синтетичні дані видалено")


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    actions = {"generate": generate, "profile": profile, "clear": clear}
    if action not in actions:
        sys.exit(__doc__)
    with get_driver() as driver:
        actions[action](driver)
