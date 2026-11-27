"""Багатопрогонна серія експериментів (Експ. 1–4) для курсового проєкту (Напрям Б — KGE).

Виконав: Горбик Станіслав Олегович
Експеримент 1: Щільний граф (drop_rate=0.0, 5 seeds, k=3 і k=5, усі 10+ методів + таймінги).
Експеримент 2: Стрес-тест розрідженості (drop_rate in [0.0, 0.3, 0.5, 0.7] x 5 seeds).
Експеримент 3: Чутливість гіперпараметрів Node2Vec: (p, q) та розмірність d in {16, 32, 64}.
Експеримент 4: Якісний розбір проблемних фільмів, персональні рекомендації, 2D PCA координати.
"""

from __future__ import annotations

import json
import logging
import math
import time
from pathlib import Path

logging.getLogger("pykeen").setLevel(logging.ERROR)
logging.getLogger("torch_max_mem").setLevel(logging.ERROR)

import numpy as np
from sklearn.decomposition import PCA

from kg_dataset import CinemaKGDataset, PROJECT_ROOT
from kge_recommender import KGERecommender, Node2VecEmbedder


OUT_DIR = Path(__file__).resolve().parent
GOLD_PATH = PROJECT_ROOT / "lab8" / "gold_rec_cinema.csv"
SEEDS = [42, 101, 202, 303, 404]


def read_gold(path: Path = GOLD_PATH) -> list[tuple[str, set[str]]]:
    gold = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip() and not line.startswith("#"):
            item, rel = line.rstrip("\n").split(";")[:2]
            gold.append((item.strip(), {x.strip() for x in rel.split(",") if x.strip()}))
    return gold


def metrics_for(ranked_ids: list[str], relevant: set[str], k: int) -> dict[str, float]:
    top = ranked_ids[:k]
    hits = [1 if d in relevant else 0 for d in top]
    rr = next((1.0 / (p + 1) for p, d in enumerate(ranked_ids) if d in relevant), 0.0)
    dcg = sum(h / math.log2(p + 2) for p, h in enumerate(hits))
    idcg = sum(1.0 / math.log2(p + 2) for p in range(min(len(relevant), k)))
    return {
        "P": sum(hits) / k,
        "R": sum(hits) / len(relevant),
        "RR": rr,
        "nDCG": dcg / idcg if idcg else 0.0,
    }


def eval_recommender(
    rec: KGERecommender,
    gold: list[tuple[str, set[str]]],
    methods: list[str],
    k: int = 3,
) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    for m in methods:
        vals = {"P": [], "R": [], "RR": [], "nDCG": []}
        shown = set()
        t0 = time.perf_counter()
        for item, rel in gold:
            ranked = [x for x, _ in rec.similar(item, m)]
            shown.update(ranked[:k])
            r = metrics_for(ranked, rel, k)
            for key in vals:
                vals[key].append(r[key])
        query_ms = (time.perf_counter() - t0) * 1000.0 / len(gold)
        out[m] = {
            "P": float(np.mean(vals["P"])),
            "R": float(np.mean(vals["R"])),
            "MRR": float(np.mean(vals["RR"])),
            "nDCG": float(np.mean(vals["nDCG"])),
            "cov": len(shown) / len(rec.films),
            "query_ms": query_ms,
        }
    return out


def aggregate_runs(runs: list[dict[str, dict[str, float]]], methods: list[str]) -> dict[str, dict[str, dict[str, float]]]:
    agg: dict[str, dict[str, dict[str, float]]] = {}
    for m in methods:
        agg[m] = {}
        for metric in ("P", "R", "MRR", "nDCG", "cov", "query_ms"):
            arr = [run[m][metric] for run in runs]
            agg[m][metric] = {"mean": float(np.mean(arr)), "std": float(np.std(arr, ddof=0))}
    return agg


def main() -> None:
    ds = CinemaKGDataset()
    gold = read_gold()
    log_lines: list[str] = []

    def log(msg: str) -> None:
        print(msg, flush=True)
        log_lines.append(msg)

    # Перевірка точного відтворення baseline Лаб. 8 на щільному графі (drop_rate=0.0)
    dense_view = ds.make_view(0.0, seed=42)
    base_rec = KGERecommender(ds, dense_view, seed=42, train_models=())
    base_chk = eval_recommender(base_rec, gold, ["jaccard", "idf", "text", "vector", "hybrid_lab8"], k=3)
    log("=== VERIFY LAB 8 BASELINE REPRODUCTION (drop=0.0, k=3) ===")
    for m, d in base_chk.items():
        log(f"  {m:12s} P@3={d['P']:.2f} R@3={d['R']:.2f} MRR={d['MRR']:.2f} nDCG={d['nDCG']:.2f} cov={d['cov']:.2f}")

    # Експеримент 1 і Експеримент 2: drop_rate in {0.0, 0.3, 0.5, 0.7} x 5 seeds
    all_methods = [
        "jaccard",
        "idf",
        "text",
        "vector",
        "hybrid_lab8",
        "node2vec",
        "transe",
        "distmult",
        "rotate",
        "hybrid_kge_n2v",
        "hybrid_kge_transe",
        "hybrid_kge_distmult",
    ]
    drop_rates = [0.0, 0.3, 0.5, 0.7]
    sparsity_results_k3 = {}
    sparsity_results_k5 = {}
    train_times_dense = {"node2vec": [], "transe": [], "distmult": [], "rotate": []}
    dense_rec_seed42 = None

    for dr in drop_rates:
        runs_k3, runs_k5 = [], []
        kept_counts, dropped_counts = [], []
        for s in SEEDS:
            view = ds.make_view(dr, seed=s)
            kept_counts.append(view.kept_rec_edges)
            dropped_counts.append(view.dropped_rec_edges)
            rec = KGERecommender(
                ds,
                view,
                seed=s,
                n2v_params={"dim": 32, "walk_length": 10, "num_walks": 16, "window": 3, "p": 1.0, "q": 0.5, "epochs": 60},
                pykeen_dim=32,
                pykeen_epochs=100,
            )
            if dr == 0.0:
                for mk in train_times_dense:
                    train_times_dense[mk].append(rec.train_time_s[mk])
                if s == 42:
                    dense_rec_seed42 = rec
            runs_k3.append(eval_recommender(rec, gold, all_methods, k=3))
            runs_k5.append(eval_recommender(rec, gold, all_methods, k=5))
        sparsity_results_k3[str(dr)] = {
            "kept_rec_edges_mean": float(np.mean(kept_counts)),
            "dropped_rec_edges_mean": float(np.mean(dropped_counts)),
            "metrics": aggregate_runs(runs_k3, all_methods),
        }
        sparsity_results_k5[str(dr)] = aggregate_runs(runs_k5, all_methods)

        log(f"\n=== SPARSITY drop_rate={dr:.1f} (kept={np.mean(kept_counts):.1f}, dropped={np.mean(dropped_counts):.1f}, k=3) ===")
        for m in all_methods:
            d = sparsity_results_k3[str(dr)]["metrics"][m]
            log(
                f"  {m:19s} P@3={d['P']['mean']:.3f}±{d['P']['std']:.2f} "
                f"R@3={d['R']['mean']:.3f}±{d['R']['std']:.2f} "
                f"MRR={d['MRR']['mean']:.3f}±{d['MRR']['std']:.2f} "
                f"nDCG={d['nDCG']['mean']:.3f}±{d['nDCG']['std']:.2f}"
            )

    log("\n=== EXPERIMENT 1 TRAINING TIMES (dense, 5 seeds) ===")
    train_times_agg = {
        m: {"mean": float(np.mean(v)), "std": float(np.std(v))}
        for m, v in train_times_dense.items()
    }
    for m, t in train_times_agg.items():
        log(f"  {m:12s}: {t['mean']:.3f} ± {t['std']:.3f} s")

    # Експеримент 3: Чутливість Node2Vec (p, q) та dim d in {16, 32, 64}
    n2v_configs = [
        ("DFS (p=1.0, q=0.5)", {"p": 1.0, "q": 0.5, "dim": 32}),
        ("Balanced (p=1.0, q=1.0)", {"p": 1.0, "q": 1.0, "dim": 32}),
        ("BFS (p=0.5, q=2.0)", {"p": 0.5, "q": 2.0, "dim": 32}),
        ("dim=16 (p=1.0, q=0.5)", {"p": 1.0, "q": 0.5, "dim": 16}),
        ("dim=64 (p=1.0, q=0.5)", {"p": 1.0, "q": 0.5, "dim": 64}),
    ]
    n2v_sensitivity = {}
    log("\n=== EXPERIMENT 3: NODE2VEC SENSITIVITY ===")
    for label, params in n2v_configs:
        n2v_sensitivity[label] = {}
        for dr in (0.0, 0.5):
            runs = []
            for s in SEEDS:
                view = ds.make_view(dr, seed=s)
                rec = KGERecommender(
                    ds,
                    view,
                    seed=s,
                    n2v_params={**params, "walk_length": 10, "num_walks": 16, "window": 3, "epochs": 60},
                    train_models=("node2vec",),
                )
                runs.append(eval_recommender(rec, gold, ["node2vec", "hybrid_kge_n2v"], k=3))
            agg = aggregate_runs(runs, ["node2vec", "hybrid_kge_n2v"])
            n2v_sensitivity[label][str(dr)] = agg
            d_n = agg["node2vec"]
            log(f"  {label:25s} drop={dr:.1f} -> node2vec nDCG={d_n['nDCG']['mean']:.3f}±{d_n['nDCG']['std']:.2f} MRR={d_n['MRR']['mean']:.3f}")

    # Експеримент 4: Якісні кейси на проблемних фільмах + персональні рекомендації + PCA
    assert dense_rec_seed42 is not None
    qualitative = {"items": {}, "users": {}, "sparse_case": {}}
    log("\n=== EXPERIMENT 4: QUALITATIVE CASES (dense seed=42) ===")
    for target in ("Parasite", "The_Green_Mile", "The_Dark_Knight"):
        qualitative["items"][target] = {}
        log(f"  Item: {target}")
        for m in ("idf", "vector", "node2vec", "transe", "distmult", "hybrid_kge_n2v"):
            top3 = [(x, round(sc, 4), dense_rec_seed42.explain_kge(target, x)) for x, sc in dense_rec_seed42.similar(target, m)[:3]]
            qualitative["items"][target][m] = top3
            log(f"    {m:16s}: {[(x, sc) for x, sc, _ in top3]}")

    for uid in ("User_Olena", "User_Taras", "User_Maria", "User_Dmytro"):
        seen_idf, rec_idf = dense_rec_seed42.for_user(uid, method="idf", k=3)
        seen_n2v, rec_n2v = dense_rec_seed42.for_user(uid, method="node2vec", k=3)
        qualitative["users"][uid] = {
            "seen": seen_idf,
            "idf": [(x, round(sc, 4), exp) for x, sc, exp in rec_idf],
            "node2vec": [(x, round(sc, 4), exp) for x, sc, exp in rec_n2v],
        }
        log(f"  User {uid} (seen={seen_idf}): node2vec={[(x, round(sc, 3)) for x, sc, _ in rec_n2v]}")

    # Розріджений кейс drop=0.7 (seed=42) для одного проблемного фільму
    sparse7_view = ds.make_view(0.7, seed=42)
    sparse7_rec = KGERecommender(ds, sparse7_view, seed=42, train_models=("node2vec", "transe", "distmult"))
    for target in ("Interstellar", "The_Godfather", "Parasite"):
        qualitative["sparse_case"][target] = {
            "kept_features": sorted(f"{p}:{v}" for p, v in sparse7_view.item_features[target]),
            "jaccard": [(x, round(sc, 3)) for x, sc in sparse7_rec.similar(target, "jaccard")[:3]],
            "idf": [(x, round(sc, 3)) for x, sc in sparse7_rec.similar(target, "idf")[:3]],
            "node2vec": [(x, round(sc, 3)) for x, sc in sparse7_rec.similar(target, "node2vec")[:3]],
            "distmult": [(x, round(sc, 3)) for x, sc in sparse7_rec.similar(target, "distmult")[:3]],
        }
        log(f"  Sparse70 {target} feats={len(sparse7_view.item_features[target])}: "
            f"idf={qualitative['sparse_case'][target]['idf']}, "
            f"n2v={qualitative['sparse_case'][target]['node2vec']}, "
            f"distmult={qualitative['sparse_case'][target]['distmult']}")

    # PCA 2D координати для Node2Vec та DistMult (щільний граф seed=42)
    pca_data = {}
    for model_key in ("node2vec", "distmult"):
        mat = np.stack([dense_rec_seed42.embeddings[model_key][f] for f in ds.films])
        coords = PCA(n_components=2, random_state=42).fit_transform(mat)
        pca_data[model_key] = {
            f: [float(coords[i, 0]), float(coords[i, 1])]
            for i, f in enumerate(ds.films)
        }

    results = {
        "seeds": SEEDS,
        "dataset_summary": {
            "films": len(ds.films),
            "users": len(ds.users),
            "dense_triples": len(dense_view.triples),
            "dense_nx_nodes": dense_view.nx_graph.number_of_nodes(),
            "dense_nx_edges": dense_view.nx_graph.number_of_edges(),
            "dense_rec_edges": dense_view.kept_rec_edges,
        },
        "baseline_verify": base_chk,
        "train_times_dense": train_times_agg,
        "sparsity_k3": sparsity_results_k3,
        "sparsity_k5": sparsity_results_k5,
        "n2v_sensitivity": n2v_sensitivity,
        "qualitative": qualitative,
        "pca_2d": pca_data,
    }

    (OUT_DIR / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (OUT_DIR / "experiment_log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    log("\nSaved course_project/results.json and course_project/experiment_log.txt")


if __name__ == "__main__":
    main()
