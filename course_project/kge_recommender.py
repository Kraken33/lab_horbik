"""Промисловий модуль рекомендацій на базі Knowledge Graph Embeddings (Node2Vec, TransE, DistMult, RotatE).

Курсовий проєкт (Напрям Б — Knowledge Graph Embeddings), ПО «cinema».
Виконав: Горбик Станіслав Олегович
"""

from __future__ import annotations

import json
import math
import random
import time
from pathlib import Path

import networkx as nx
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from pykeen.pipeline import pipeline
from pykeen.triples import TriplesFactory
from sklearn.feature_extraction.text import TfidfVectorizer

from kg_dataset import CinemaKGDataset, KGView, PROJECT_ROOT


RRF_K = 60
LAB8_DIR = PROJECT_ROOT / "lab8"


def set_all_seeds(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


class Node2VecEmbedder:
    """Реалізація Node2Vec (Grover & Leskovec, 2016) зі зміщеними блуканнями 2-го порядку і Skip-Gram NS."""

    def __init__(
        self,
        dim: int = 32,
        walk_length: int = 12,
        num_walks: int = 25,
        window: int = 3,
        p: float = 1.0,
        q: float = 0.5,
        epochs: int = 80,
        num_neg: int = 5,
        lr: float = 0.03,
        seed: int = 42,
    ):
        self.dim = dim
        self.walk_length = walk_length
        self.num_walks = num_walks
        self.window = window
        self.p = p
        self.q = q
        self.epochs = epochs
        self.num_neg = num_neg
        self.lr = lr
        self.seed = seed

    def _generate_walks(self, g: nx.Graph, rng: random.Random) -> list[list[str]]:
        nodes = sorted(g.nodes())
        walks: list[list[str]] = []
        for _ in range(self.num_walks):
            shuffled = list(nodes)
            rng.shuffle(shuffled)
            for start in shuffled:
                walk = [start]
                for _ in range(self.walk_length - 1):
                    cur = walk[-1]
                    nbrs = list(g.neighbors(cur))
                    if not nbrs:
                        break
                    if len(walk) == 1:
                        weights = [g[cur][n].get("weight", 1.0) for n in nbrs]
                        walk.append(rng.choices(nbrs, weights=weights, k=1)[0])
                    else:
                        prev = walk[-2]
                        weights = []
                        for n in nbrs:
                            base_w = g[cur][n].get("weight", 1.0)
                            if n == prev:
                                weights.append(base_w / self.p)
                            elif g.has_edge(prev, n):
                                weights.append(base_w)
                            else:
                                weights.append(base_w / self.q)
                        walk.append(rng.choices(nbrs, weights=weights, k=1)[0])
                if len(walk) > 1:
                    walks.append(walk)
        return walks

    def fit(self, g: nx.Graph, target_entities: list[str]) -> dict[str, np.ndarray]:
        set_all_seeds(self.seed)
        rng = random.Random(self.seed)
        nodes = sorted(g.nodes())
        node2idx = {n: i for i, n in enumerate(nodes)}
        n_nodes = len(nodes)

        walks = self._generate_walks(g, rng)
        pairs: list[tuple[int, int]] = []
        for walk in walks:
            idxs = [node2idx[u] for u in walk]
            for pos, center in enumerate(idxs):
                left = max(0, pos - self.window)
                right = min(len(idxs), pos + self.window + 1)
                for j in range(left, right):
                    if j != pos:
                        pairs.append((center, idxs[j]))

        centers_t = torch.tensor([c for c, _ in pairs], dtype=torch.long)
        contexts_t = torch.tensor([o for _, o in pairs], dtype=torch.long)

        in_emb = nn.Embedding(n_nodes, self.dim)
        out_emb = nn.Embedding(n_nodes, self.dim)
        nn.init.uniform_(in_emb.weight, -0.5 / self.dim, 0.5 / self.dim)
        nn.init.zeros_(out_emb.weight)

        opt = torch.optim.Adam(list(in_emb.parameters()) + list(out_emb.parameters()), lr=self.lr)
        for _ in range(self.epochs):
            opt.zero_grad()
            u_vec = in_emb(centers_t)                              # (B, D)
            v_vec = out_emb(contexts_t)                            # (B, D)
            pos_score = (u_vec * v_vec).sum(dim=-1)
            neg_idx = torch.randint(0, n_nodes, (len(pairs), self.num_neg))
            neg_vec = out_emb(neg_idx)                             # (B, K, D)
            neg_score = torch.bmm(neg_vec, u_vec.unsqueeze(-1)).squeeze(-1)
            loss = -(F.logsigmoid(pos_score).mean() + F.logsigmoid(-neg_score).mean())
            loss.backward()
            opt.step()

        with torch.no_grad():
            mat = F.normalize(in_emb.weight, p=2, dim=-1).cpu().numpy()
        return {e: mat[node2idx[e]] for e in target_entities if e in node2idx}


def train_pykeen_embeddings(
    triples: list[tuple[str, str, str]],
    target_entities: list[str],
    model_name: str = "TransE",
    dim: int = 32,
    epochs: int = 100,
    seed: int = 42,
) -> dict[str, np.ndarray]:
    """Навчає KGE-модель у PyKEEN (TransE / DistMult / RotatE) та повертає L2-нормовані вектори."""
    set_all_seeds(seed)
    arr = np.array(triples, dtype=str)
    tf = TriplesFactory.from_labeled_triples(arr, create_inverse_triples=True)

    res = pipeline(
        training=tf,
        testing=tf,
        model=model_name,
        model_kwargs={"embedding_dim": dim},
        training_kwargs={"num_epochs": epochs, "batch_size": 512, "use_tqdm": False},
        evaluation_kwargs={"use_tqdm": False, "batch_size": 512},
        random_seed=seed,
        device="cpu",
    )

    ent_map = tf.entity_to_id
    rep = res.model.entity_representations[0]
    out: dict[str, np.ndarray] = {}
    with torch.no_grad():
        idxs = [ent_map[e] for e in target_entities if e in ent_map]
        names = [e for e in target_entities if e in ent_map]
        raw = rep(torch.tensor(idxs, dtype=torch.long)).detach()
        if torch.is_complex(raw):
            raw = torch.cat([raw.real, raw.imag], dim=-1)
        elif raw.ndim == 3:
            raw = raw.reshape(raw.shape[0], -1)
        normed = F.normalize(raw.float(), p=2, dim=-1).cpu().numpy()
        for name, vec in zip(names, normed):
            out[name] = vec
    return out


class KGERecommender:
    """Уніфікований рекомендатор: поєднує baseline Лаб. 8 із моделями Node2Vec і PyKEEN."""

    def __init__(
        self,
        dataset: CinemaKGDataset,
        view: KGView,
        seed: int = 42,
        n2v_params: dict | None = None,
        pykeen_dim: int = 32,
        pykeen_epochs: int = 250,
        train_models: tuple[str, ...] = ("node2vec", "transe", "distmult", "rotate"),
    ):
        self.ds = dataset
        self.view = view
        self.films = dataset.films
        self.film_idx = {f: i for i, f in enumerate(self.films)}
        self.seed = seed

        # IDF ваги на поточному зрізі графа (ідентично lab8/recommend.py)
        n = len(self.films)
        df: dict[tuple[str, str], int] = {}
        for fs in view.item_features.values():
            for feat in fs:
                df[feat] = df.get(feat, 0) + 1
        self.idf = {feat: math.log(n / c) for feat, c in df.items()}

        # Векторні та текстові ознаки з Лаб. 7–8 (не залежать від розрідженості ребер графа)
        idx_docs = json.loads((LAB8_DIR / "index_cinema.json").read_text(encoding="utf-8"))
        doc_by_id = {d["id"]: i for i, d in enumerate(idx_docs)}
        sbert_raw = np.load(LAB8_DIR / "vectors_cinema.npy")
        self.sbert_vecs = {f: sbert_raw[doc_by_id[f]] for f in self.films}

        texts = [next(d["text"] for d in idx_docs if d["id"] == f) for f in self.films]
        tfidf = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
        mat = tfidf.fit_transform(texts)
        self.text_sim = (mat @ mat.T).toarray()

        # Навчання KGE-моделей із заміром часу
        self.embeddings: dict[str, dict[str, np.ndarray]] = {}
        self.train_time_s: dict[str, float] = {}

        if "node2vec" in train_models:
            t0 = time.perf_counter()
            kw = dict(n2v_params or {})
            kw["seed"] = seed
            self.embeddings["node2vec"] = Node2VecEmbedder(**kw).fit(view.nx_graph, self.films)
            self.train_time_s["node2vec"] = time.perf_counter() - t0

        pykeen_map = {"transe": "TransE", "distmult": "DistMult", "rotate": "RotatE"}
        for key in ("transe", "distmult", "rotate"):
            if key in train_models:
                t0 = time.perf_counter()
                self.embeddings[key] = train_pykeen_embeddings(
                    view.triples,
                    self.films,
                    model_name=pykeen_map[key],
                    dim=pykeen_dim,
                    epochs=pykeen_epochs,
                    seed=seed,
                )
                self.train_time_s[key] = time.perf_counter() - t0

    def _jaccard(self, a: set, b: set) -> float:
        return len(a & b) / len(a | b) if (a | b) else 0.0

    def _weighted_jaccard(self, a: set, b: set) -> float:
        w = lambda fs: sum(self.idf.get(x, 0.0) for x in fs)
        union_w = w(a | b)
        return w(a & b) / union_w if union_w else 0.0

    def similar(self, item: str, method: str) -> list[tuple[str, float]]:
        """Повертає відсортований список [(film_id, score)] без самого item."""
        if method in ("hybrid_lab8", "hybrid_kge_n2v", "hybrid_kge_transe", "hybrid_kge_distmult"):
            parts_map = {
                "hybrid_lab8": ("idf", "vector"),
                "hybrid_kge_n2v": ("idf", "node2vec"),
                "hybrid_kge_transe": ("idf", "transe"),
                "hybrid_kge_distmult": ("idf", "distmult"),
            }
            fused: dict[str, float] = {}
            for part in parts_map[method]:
                for pos, (x, _) in enumerate(self.similar(item, part), 1):
                    fused[x] = fused.get(x, 0.0) + 1.0 / (RRF_K + pos)
            return sorted(fused.items(), key=lambda t: (-t[1], t[0]))

        res: list[tuple[str, float]] = []
        if method in ("jaccard", "idf"):
            sim_fn = self._jaccard if method == "jaccard" else self._weighted_jaccard
            target = self.view.item_features[item]
            for x in self.films:
                if x != item:
                    s = sim_fn(target, self.view.item_features[x])
                    if s > 1e-9:
                        res.append((x, s))
        elif method == "text":
            i = self.film_idx[item]
            for j, x in enumerate(self.films):
                if x != item and self.text_sim[i, j] > 1e-9:
                    res.append((x, float(self.text_sim[i, j])))
        elif method == "vector":
            v0 = self.sbert_vecs[item]
            for x in self.films:
                if x != item:
                    s = float(v0 @ self.sbert_vecs[x])
                    if s > 1e-9:
                        res.append((x, s))
        elif method in self.embeddings:
            emb = self.embeddings[method]
            v0 = emb[item]
            for x in self.films:
                if x != item:
                    s = float(v0 @ emb[x])
                    res.append((x, s))
        else:
            raise ValueError(f"Невідомий метод: {method}")

        return sorted(res, key=lambda t: (-t[1], t[0]))

    def explain_kge(self, src: str, dst: str) -> str:
        """Інтерпретоване пояснення схожості: спільні прямі ознаки або найкоротший шлях у графі."""
        common = sorted(self.view.item_features[src] & self.view.item_features[dst])
        if common:
            return "спільні ознаки: " + "; ".join(f"{p}: {v}" for p, v in common)
        try:
            path = nx.shortest_path(self.view.nx_graph, src, dst)
            return "шлях у графі: " + " -> ".join(path)
        except nx.NetworkXNoPath:
            return "латентна схожість у просторі KGE"

    def for_user(self, user_id: str, method: str = "node2vec", k: int = 5) -> tuple[list[str], list[tuple[str, float, str]]]:
        """Персональні рекомендації користувачу за центроїдом KGE-векторів його переглядів."""
        seen = self.ds.user_seen.get(user_id, [])
        if not seen:
            return [], []
        if method in self.embeddings:
            emb = self.embeddings[method]
            centroid = np.mean([emb[f] for f in seen], axis=0)
            norm = np.linalg.norm(centroid)
            if norm > 0:
                centroid = centroid / norm
            cands = [
                (f, float(centroid @ emb[f]), self.explain_kge(seen[0], f))
                for f in self.films
                if f not in seen
            ]
            cands.sort(key=lambda t: (-t[1], t[0]))
            return seen, cands[:k]
        # Fallback for idf
        profile = set().union(*(self.view.item_features[f] for f in seen))
        cands = []
        for f in self.films:
            if f not in seen:
                s = self._weighted_jaccard(profile, self.view.item_features[f])
                if s > 1e-9:
                    common = sorted(profile & self.view.item_features[f])
                    exp = "; ".join(f"{p}: {v}" for p, v in common)
                    cands.append((f, s, exp))
        cands.sort(key=lambda t: (-t[1], t[0]))
        return seen, cands[:k]
