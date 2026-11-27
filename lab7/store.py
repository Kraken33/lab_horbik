"""Доступ до RDF-даних для всіх програм роботи: SPARQL-ендпоінт GraphDB
або (запасний варіант) файл онтології, завантажений у пам'ять бібліотекою rdflib.
Джерело задають змінні середовища:
    SPARQL_ENDPOINT=http://localhost:7200/repositories/<id>   (GraphDB)
    LOCAL_OWL=<назва>_v7.owl                                   (rdflib + owlrl)
Перевірка: python store.py – друкує кількість трійок."""
import os

PREFIXES = """PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""


class Endpoint:
    """SPARQL-ендпоінт GraphDB; infer=False – лише явні (утверджені) трійки."""

    def __init__(self, url, infer=True):
        import requests
        self.url, self.http, self.infer = url, requests, infer

    def select(self, query, prefixes=""):
        resp = self.http.post(
            self.url,
            data={"query": PREFIXES + prefixes + query,
                  "infer": "true" if self.infer else "false"},
            headers={"Accept": "application/sparql-results+json"})
        if resp.status_code != 200:
            raise RuntimeError(f"GraphDB: {resp.status_code} {resp.text[:300]}")
        data = resp.json()
        if "boolean" in data:                         # відповідь на ASK
            return [{"ask": str(data["boolean"]).lower()}]
        return [{k: v["value"] for k, v in b.items()}
                for b in data["results"]["bindings"]]


class LocalStore:
    """Онтологія в пам'яті; infer=True – замикання за правилами OWL 2 RL (owlrl)."""

    def __init__(self, path, infer=True):
        from rdflib import Graph
        self.g = Graph()
        self.g.parse(path)
        if infer:
            import owlrl
            owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(self.g)

    def select(self, query, prefixes=""):
        res = self.g.query(PREFIXES + prefixes + query)
        if res.type == "ASK":
            return [{"ask": str(res.askAnswer).lower()}]
        return [{str(k): str(v) for k, v in row.asdict().items()} for row in res]


def open_store(infer=True):
    if os.environ.get("SPARQL_ENDPOINT"):
        return Endpoint(os.environ["SPARQL_ENDPOINT"], infer)
    if os.environ.get("LOCAL_OWL"):
        return LocalStore(os.environ["LOCAL_OWL"], infer)
    raise SystemExit("Задайте змінну SPARQL_ENDPOINT (GraphDB) або LOCAL_OWL (файл)")


def local(iri):
    """Локальне ім'я з IRI: ...#lisova_pisnia -> lisova_pisnia (літерали – без змін)"""
    if not iri.startswith(("http://", "https://", "urn:")):
        return iri
    return iri.split("#")[-1].split("/")[-1]


if __name__ == "__main__":
    q = "SELECT (COUNT(*) AS ?n) WHERE { ?s ?p ?o }"
    print("Явних трійок:      ", open_store(infer=False).select(q)[0]["n"])
    print("Разом із виведеними:", open_store(infer=True).select(q)[0]["n"])
