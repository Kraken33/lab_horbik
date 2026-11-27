"""Екстракція графа знань з ontology/cinema_v8.owl та генерація розріджених зрізів.

Курсовий проєкт (Напрям Б — Knowledge Graph Embeddings), ПО «cinema».
Виконав: Горбик Станіслав Олегович
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import networkx as nx
from rdflib import Graph, Namespace, OWL, RDF, RDFS, URIRef


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OWL = PROJECT_ROOT / "ontology" / "cinema_v8.owl"
CINEMA_NS = "http://www.hntu.edu.ua/ontologies/cinema.owl#"
CINEMA = Namespace(CINEMA_NS)

# 5 прямих рекомендаційних ознак (як у Лабораторній роботі № 8)
REC_RELATIONS = (
    "directedBy",
    "hasGenre",
    "hasTheme",
    "hasNarrativeStyle",
    "hasSetting",
)

# Додатковий мульти-хоп контекст графа знань (зберігається при деградації прямих ознак)
CONTEXT_RELATIONS = (
    "hasMood",
    "producedIn",
    "starsActor",
    "influencedBy",
    "collaboratedWith",
    "sessionUser",
    "sessionContent",
    "watchedContent",
    "prefersGenre",
)

FILM_CLASSES = {"FeatureFilm", "ClassicFilm", "AnimatedFilm"}
USER_CLASSES = {"User", "FreeUser", "PremiumUser", "MinorUser"}


def local_name(uri: URIRef | str) -> str:
    s = str(uri)
    if "#" in s:
        return s.split("#")[-1]
    return s.rstrip("/").split("/")[-1]


@dataclass
class KGView:
    """Зріз графа знань із трійками (для PyKEEN), NetworkX-графом (для Node2Vec) та ознаками."""

    triples: list[tuple[str, str, str]]
    nx_graph: nx.Graph
    item_features: dict[str, set[tuple[str, str]]]
    kept_rec_edges: int
    dropped_rec_edges: int


class CinemaKGDataset:
    """Завантажує cinema_v8.owl та формує базовий граф знань і розріджені експериментальні зрізи."""

    def __init__(self, owl_path: Path = DEFAULT_OWL):
        self.owl_path = Path(owl_path)
        self.g = Graph()
        self.g.parse(str(self.owl_path))

        self.labels: dict[str, str] = {}
        for s, _, o in self.g.triples((None, RDFS.label, None)):
            if str(s).startswith(CINEMA_NS):
                self.labels[local_name(s)] = str(o)

        self.named_inds: set[str] = {
            local_name(s)
            for s in self.g.subjects(RDF.type, OWL.NamedIndividual)
            if str(s).startswith(CINEMA_NS)
        }

        self.ind_classes: dict[str, set[str]] = {}
        for s, _, o in self.g.triples((None, RDF.type, None)):
            if str(s).startswith(CINEMA_NS) and str(o).startswith(CINEMA_NS):
                sname = local_name(s)
                oname = local_name(o)
                if sname in self.named_inds:
                    self.ind_classes.setdefault(sname, set()).add(oname)

        self.films: list[str] = sorted(
            ind for ind, clss in self.ind_classes.items() if clss & FILM_CLASSES
        )
        self.users: list[str] = sorted(
            ind for ind, clss in self.ind_classes.items() if clss & USER_CLASSES
        )

        # Прямі рекомендаційні трійки для фільмів і допоміжні контекстні трійки
        self.rec_triples: list[tuple[str, str, str]] = []
        self.context_triples: list[tuple[str, str, str]] = []
        self.type_triples: list[tuple[str, str, str]] = []

        film_set = set(self.films)
        for s, p, o in self.g:
            if not (str(s).startswith(CINEMA_NS) and str(p).startswith(CINEMA_NS) and str(o).startswith(CINEMA_NS)):
                continue
            sn, pn, on = local_name(s), local_name(p), local_name(o)
            if sn in film_set and pn in REC_RELATIONS:
                self.rec_triples.append((sn, pn, on))
            elif pn in CONTEXT_RELATIONS or pn in REC_RELATIONS:
                self.context_triples.append((sn, pn, on))

        for ind, clss in sorted(self.ind_classes.items()):
            for c in sorted(clss):
                self.type_triples.append((ind, "rdf_type", c))

        self.rec_triples.sort()
        self.context_triples.sort()

        # Історія переглядів користувачів через сеанси WatchSession (як user_items у Лаб. 8)
        sess_user: dict[str, str] = {}
        sess_film: dict[str, str] = {}
        for sn, pn, on in self.context_triples:
            if pn == "sessionUser":
                sess_user[sn] = on
            elif pn == "sessionContent":
                sess_film[sn] = on

        self.user_seen: dict[str, list[str]] = {u: [] for u in self.users}
        for s_id, u_id in sess_user.items():
            f_id = sess_film.get(s_id)
            if u_id in self.user_seen and f_id in film_set and f_id not in self.user_seen[u_id]:
                self.user_seen[u_id].append(f_id)
        for u in self.user_seen:
            self.user_seen[u].sort()

    def build_features(self, rec_edges: Iterable[tuple[str, str, str]]) -> dict[str, set[tuple[str, str]]]:
        """Формує словник ознак {(prop_label, val_label)} ідентично до lab8/recommend.py."""
        feats: dict[str, set[tuple[str, str]]] = {f: set() for f in self.films}
        for s, p, o in rec_edges:
            if s in feats:
                plabel = self.labels.get(p, p)
                vlabel = self.labels.get(o, o)
                feats[s].add((plabel, vlabel))
        return feats

    def make_view(self, drop_rate: float = 0.0, seed: int = 42) -> KGView:
        """Створює зріз графа знань із заданою часткою видалених прямих ознак drop_rate."""
        if drop_rate <= 0.0:
            kept_rec = list(self.rec_triples)
            dropped = 0
        else:
            rng = random.Random(seed)
            by_film: dict[str, list[tuple[str, str, str]]] = {f: [] for f in self.films}
            for t in self.rec_triples:
                by_film[t[0]].append(t)

            kept_rec = []
            dropped = 0
            for f in self.films:
                edges = list(by_film[f])
                rng.shuffle(edges)
                n_drop = min(len(edges) - 1, int(round(len(edges) * drop_rate)))
                kept_rec.extend(edges[n_drop:])
                dropped += n_drop
            kept_rec.sort()

        all_triples = kept_rec + self.context_triples + self.type_triples

        # Побудова неорієнтованого графа NetworkX для Node2Vec
        g_nx = nx.Graph()
        for f in self.films:
            g_nx.add_node(f)
        for s, p, o in kept_rec + self.context_triples:
            g_nx.add_edge(s, o, relation=p, weight=1.0)
        # Типи класів додаємо зі зменшеною вагою (0.5), щоб домінували змістовні зв'язки
        for s, p, o in self.type_triples:
            g_nx.add_edge(s, f"cls:{o}", relation=p, weight=0.5)

        feats = self.build_features(kept_rec)
        return KGView(
            triples=all_triples,
            nx_graph=g_nx,
            item_features=feats,
            kept_rec_edges=len(kept_rec),
            dropped_rec_edges=dropped,
        )


if __name__ == "__main__":
    ds = CinemaKGDataset()
    v0 = ds.make_view(0.0, 42)
    v5 = ds.make_view(0.5, 42)
    print(f"Films ({len(ds.films)}): {ds.films}")
    print(f"Dense view: triples={len(v0.triples)}, nx_nodes={v0.nx_graph.number_of_nodes()}, "
          f"nx_edges={v0.nx_graph.number_of_edges()}, rec_kept={v0.kept_rec_edges}")
    print(f"Sparse 50% view: triples={len(v5.triples)}, rec_kept={v5.kept_rec_edges}, "
          f"rec_dropped={v5.dropped_rec_edges}")
