"""Підключення до Neo4j (Додаток А, без змін). Параметри беруться зі змінних середовища:
NEO4J_URI (напр. neo4j://localhost:7687 або neo4j+s://xxxx.databases.neo4j.io),
NEO4J_USER (зазвичай neo4j), NEO4J_PASSWORD."""
import os
from neo4j import GraphDatabase


def get_driver():
    uri = os.environ.get("NEO4J_URI", "neo4j://localhost:7687")
    user = os.environ.get("NEO4J_USER", "neo4j")
    password = os.environ.get("NEO4J_PASSWORD")
    if not password:
        raise SystemExit("Задайте пароль у змінній середовища NEO4J_PASSWORD")
    driver = GraphDatabase.driver(uri, auth=(user, password))
    driver.verify_connectivity()  # помилка тут: неправильні URI чи пароль
    return driver


if __name__ == "__main__":
    with get_driver() as driver:
        records, _, _ = driver.execute_query("RETURN 'Підключення працює' AS msg")
        print(records[0]["msg"])
