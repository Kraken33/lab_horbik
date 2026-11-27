"""Скрипт для автоматичного проведення експерименту масштабування та PROFILE (Лаб. 6, Етап 5).

Виконав: Горбик Станіслав Олегович
Проводить по 3 вимірювання db hits для 10 000 та 25 000 подій (дві моделі + індекс на title),
зберігає детальне дерево плану PROFILE і гарантовано очищує синтетичні вузли.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

LAB6_DIR = Path(__file__).resolve().parent
if str(LAB6_DIR) not in sys.path:
    sys.path.insert(0, str(LAB6_DIR))

import scale_graph
from neo4j_conn import get_driver


RESULTS_JSON = LAB6_DIR / "profile_results.json"
PLAN_TXT = LAB6_DIR / "profile_plan.txt"


def format_plan_tree(plan: dict, indent: int = 0) -> list[str]:
    op = plan.get("operatorType", "Unknown")
    hits = plan.get("dbHits", 0)
    rows = plan.get("rows", 0)
    lines = [f"{'  ' * indent}- {op} (dbHits={hits}, rows={rows})"]
    for child in plan.get("children", []):
        lines.extend(format_plan_tree(child, indent + 1))
    return lines


def max_hit_operator(plan: dict) -> tuple[str, int]:
    best_op = plan.get("operatorType", "Unknown")
    best_hits = plan.get("dbHits", 0)
    for child in plan.get("children", []):
        c_op, c_hits = max_hit_operator(child)
        if c_hits > best_hits:
            best_op, best_hits = c_op, c_hits
    return best_op, best_hits


def measure_for_volume(driver, n_events: int, save_plan: bool = False) -> dict:
    scale_graph.clear(driver)
    scale_graph.N_EVENTS = n_events
    scale_graph.generate(driver)

    m1_hits, m2_hits, idx_before, idx_after = [], [], [], []
    m1_top, m2_top = None, None
    lookup = f"MATCH (b:{scale_graph.ITEM} {{title: $t}}) RETURN b.id"

    for run_idx in range(3):
        r1 = driver.execute_query("PROFILE " + scale_graph.QUERIES["модель 1 (подія – вузол)"], id="syn_a1")
        r2 = driver.execute_query("PROFILE " + scale_graph.QUERIES["модель 2 (ярлик-відношення)"], id="syn_a1")
        m1_hits.append(scale_graph.db_hits(r1.summary.profile))
        m2_hits.append(scale_graph.db_hits(r2.summary.profile))
        m1_top = [(rec["rec"], rec["score"]) for rec in r1.records]
        m2_top = [(rec["rec"], rec["score"]) for rec in r2.records]
        assert [x[0] for x in m1_top[:3]] == [x[0] for x in m2_top[:3]], (
            f"Топ-3 рекомендацій моделей не збігаються: {m1_top[:3]} vs {m2_top[:3]}"
        )

        if save_plan and run_idx == 0:
            p1 = r1.summary.profile
            p2 = r2.summary.profile
            max1 = max_hit_operator(p1)
            max2 = max_hit_operator(p2)
            lines = [
                f"=== План PROFILE (N_EVENTS={n_events}) ===",
                f"Модель 1 (подія – вузол), усього dbHits = {scale_graph.db_hits(p1)}, найдорожчий оператор = {max1[0]} ({max1[1]} dbHits):",
                *format_plan_tree(p1),
                "",
                f"Модель 2 (ярлик-відношення), усього dbHits = {scale_graph.db_hits(p2)}, найдорожчий оператор = {max2[0]} ({max2[1]} dbHits):",
                *format_plan_tree(p2),
            ]
            PLAN_TXT.write_text("\n".join(lines), encoding="utf-8")

        driver.execute_query("DROP INDEX item_title IF EXISTS")
        rb = driver.execute_query("PROFILE " + lookup, t="Item 1500")
        idx_before.append(scale_graph.db_hits(rb.summary.profile))

        driver.execute_query(f"CREATE INDEX item_title IF NOT EXISTS FOR (b:{scale_graph.ITEM}) ON (b.title)")
        driver.execute_query("CALL db.awaitIndexes()")
        ra = driver.execute_query("PROFILE " + lookup, t="Item 1500")
        idx_after.append(scale_graph.db_hits(ra.summary.profile))

    return {
        "n_events": n_events,
        "n_nodes": scale_graph.N_ACTORS + scale_graph.N_ITEMS + n_events,
        "model1_runs": m1_hits,
        "model1_avg": round(sum(m1_hits) / len(m1_hits), 1),
        "model2_runs": m2_hits,
        "model2_avg": round(sum(m2_hits) / len(m2_hits), 1),
        "title_no_index_runs": idx_before,
        "title_no_index_avg": round(sum(idx_before) / len(idx_before), 1),
        "title_with_index_runs": idx_after,
        "title_with_index_avg": round(sum(idx_after) / len(idx_after), 1),
        "top_model1": m1_top,
        "top_model2": m2_top,
    }


def main() -> None:
    with get_driver() as driver:
        try:
            res_10k = measure_for_volume(driver, 10000, save_plan=True)
            res_25k = measure_for_volume(driver, 25000, save_plan=False)
        finally:
            scale_graph.clear(driver)

    payload = {"volumes": [res_10k, res_25k]}
    RESULTS_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Результати збережено в {RESULTS_JSON} та {PLAN_TXT}")
    for v in payload["volumes"]:
        print(
            f"N_EVENTS={v['n_events']}: M1={v['model1_avg']} dbHits | "
            f"M2={v['model2_avg']} dbHits | title={v['title_no_index_avg']} -> {v['title_with_index_avg']}"
        )


if __name__ == "__main__":
    main()
