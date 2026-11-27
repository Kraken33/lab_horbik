"""Linked Data: посилання вашої онтології на Wikidata і отримання звідти фактів.
Використання:
    python linked_data.py search_<назва>.json links
    python linked_data.py search_<назва>.json fetch <властивість Wikidata>
                          [--csv <файл> <ім'я>]
Приклади властивостей Wikidata: P569 – дата народження, P19 – місце народження,
P136 – жанр, P50 – автор. Дати перетворюються на рік, ресурси – на українську назву.
--csv дописує рядки «id;ім'я;значення» у файл для add_triples.py (Етап 2)."""
import re, sys
from search import load_config
from store import open_store, local

WDQS = "https://query.wikidata.org/sparql"
AGENT = "KNTU-knowledge-engineering-lab/1.0 (student project)"
LINKS = ("http://www.w3.org/2004/02/skos/core#exactMatch",
         "http://www.w3.org/2002/07/owl#sameAs")


def links(cfg):
    """Пари (локальний id, IRI Wikidata) з онтології."""
    store, out = open_store(infer=False), []
    for p in LINKS:
        for r in store.select(f"SELECT ?s ?o WHERE {{ ?s <{p}> ?o }}", cfg["prefix"]):
            if "wikidata.org/entity/Q" in r["o"]:
                out.append((local(r["s"]), r["o"]))
    return sorted(set(out))


def build_query(iris, prop):
    if not re.fullmatch(r"P\d+", prop):
        sys.exit(f"Властивість Wikidata має вигляд P<число>, отримано {prop!r}")
    values = " ".join(f"<{i}>" for i in iris)
    return f"""PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
SELECT ?item ?label ?value ?valueLabel WHERE {{
  VALUES ?item {{ {values} }}
  OPTIONAL {{ ?item rdfs:label ?label . FILTER(LANG(?label) = "uk") }}
  OPTIONAL {{ ?item wdt:{prop} ?value .
             OPTIONAL {{ ?value rdfs:label ?valueLabel .
                        FILTER(LANG(?valueLabel) = "uk") }} }}
}}"""


def run_wdqs(query):
    import requests
    resp = requests.post(WDQS, data={"query": query}, timeout=60,
                         headers={"Accept": "application/sparql-results+json",
                                  "User-Agent": AGENT})
    resp.raise_for_status()
    return [{k: v["value"] for k, v in b.items()}
            for b in resp.json()["results"]["bindings"]]


def readable(row):
    """Дата -> рік; ресурс -> українська назва (або Q-ідентифікатор)."""
    v = row.get("value")
    if v is None:
        return None
    m = re.match(r"^(-?\d{4})-\d\d-\d\dT", v)
    if m:
        return str(int(m.group(1)))
    if v.startswith("http://www.wikidata.org/entity/"):
        return row.get("valueLabel") or local(v)
    return v


def main(argv):
    if len(argv) < 3 or argv[2] not in ("links", "fetch") or \
            (argv[2] == "fetch" and len(argv) < 4):
        sys.exit(__doc__)
    cfg = load_config(argv[1])
    pairs = links(cfg)
    if not pairs:
        sys.exit("В онтології немає посилань skos:exactMatch чи owl:sameAs на Wikidata")
    if argv[2] == "links":
        for sid, iri in pairs:
            print(f"{sid:15} -> {iri}")
        print(f"Разом посилань: {len(pairs)}")
        return
    prop = argv[3]
    rows = run_wdqs(build_query([i for _, i in pairs], prop))
    by_iri = {}
    for r in rows:
        by_iri.setdefault(r["item"], {"label": r.get("label", "–"), "values": set()})
        if readable(r) is not None:
            by_iri[r["item"]]["values"].add(readable(r))
    out = []
    print(f"{'id':15} {'назва у Wikidata':32} {prop}")
    for sid, iri in pairs:
        info = by_iri.get(iri, {"label": "– (немає у відповіді)", "values": set()})
        vals = sorted(info["values"])
        print(f"{sid:15} {info['label'][:32]:32} {', '.join(vals) or '–'}")
        out += [(sid, v) for v in vals]
    if "--csv" in argv:
        i = argv.index("--csv")
        path, name = argv[i + 1], argv[i + 2]
        with open(path, "a", encoding="utf-8") as f:
            for sid, v in out:
                f.write(f"{sid};{name};{v}\n")
        print(f"Дописано рядків у {path}: {len(out)}")


if __name__ == "__main__":
    main(sys.argv)
