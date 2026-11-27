"""Семантичний пошук над онтологією: вербалізація, пошук за ключовими словами
(TF-IDF, фрагменти слів, BM25), векторний пошук, гібрид (фільтр SPARQL + RRF),
оцінювання якості на еталонному наборі.
Використання:
    python search.py search_<назва>.json build [--vectors]
    python search.py search_<назва>.json find "текст запиту"
                     [--method M] [--filter F] [--k 5]
    python search.py search_<назва>.json eval gold_<назва>.csv [--k 5]
M – words | chars | bm25 | vector | hybrid (типово hybrid); F – назва фільтра з
розділу "filters" файлу налаштувань. Дані бере з GraphDB або файлу (див. store.py)."""
import json, math, re, sys
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from store import open_store, local

RRF_K = 60                                   # стала злиття рейтингів (лекція 7, п. 7.8)


# ---------- налаштування ----------
def load_config(path):
    cfg = json.load(open(path, encoding="utf-8"))
    if "ЗАПОВНІТЬ" in json.dumps(cfg, ensure_ascii=False):
        sys.exit(f"У файлі {path} залишилися заготовки «ЗАПОВНІТЬ»")
    cfg.setdefault("fields", []); cfg.setdefault("class_names", {})
    cfg.setdefault("filters", {}); cfg.setdefault("stop_words", [])
    cfg.setdefault("model", "paraphrase-multilingual-MiniLM-L12-v2")
    cfg["prefix"] = f"PREFIX ns: <{cfg['namespace']}>\n"
    return cfg


def files(cfg):
    return f"index_{cfg['name']}.json", f"vectors_{cfg['name']}.npy"


# ---------- вербалізація (лекція 7, п. 7.7) ----------
def verbalize(cfg, store):
    scope = f"?s rdf:type/rdfs:subClassOf* ns:{cfg['doc_class']} ."
    sel = lambda q: store.select(q, cfg["prefix"])
    docs = {}
    for r in sel(f"""SELECT DISTINCT ?s ?label ?comment WHERE {{ {scope}
                     ?s rdfs:label ?label .
                     OPTIONAL {{ ?s rdfs:comment ?comment }} }}"""):
        docs.setdefault(r["s"], {"label": r["label"], "comment": r.get("comment", "")})
    types = {}
    for r in sel(f"SELECT DISTINCT ?s ?c WHERE {{ {scope} ?s rdf:type ?c }}"):
        name = cfg["class_names"].get(local(r["c"]))
        if name:
            types.setdefault(r["s"], set()).add(name)
    values = {}
    for f in cfg["fields"]:
        for r in sel(f"""SELECT DISTINCT ?s ?v ?vl WHERE {{ {scope} ?s ns:{f} ?v .
                         OPTIONAL {{ ?v rdfs:label ?vl }} }}"""):
            values.setdefault((r["s"], f), set()).add(r.get("vl") or local(r["v"]))
    out = []
    for iri in sorted(docs, key=local):
        d = docs[iri]
        parts = [d["label"]] + sorted(types.get(iri, []))
        parts += [", ".join(sorted(values[(iri, f)])) for f in cfg["fields"]
                  if (iri, f) in values]
        if d["comment"]:
            parts.append(d["comment"])
        out.append({"id": local(iri), "iri": iri, "label": d["label"],
                    "text": ". ".join(parts)})
    return out


def build(cfg, with_vectors=False):
    docs = verbalize(cfg, open_store())
    if not docs:
        sys.exit(f"Не знайдено жодного індивіда класу {cfg['doc_class']} з rdfs:label")
    idx_file, vec_file = files(cfg)
    json.dump(docs, open(idx_file, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Документів: {len(docs)} -> {idx_file}")
    if with_vectors:
        vecs = encoder(cfg).encode([d["text"] for d in docs], normalize_embeddings=True)
        np.save(vec_file, vecs)
        print(f"Вектори {vecs.shape} -> {vec_file}")
    return docs


def encoder(cfg):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(cfg["model"])


# ---------- пошукові методи: кожен повертає [(індекс документа, оцінка)] ----------
def tokens(text, stop=()):
    return [w for w in re.findall(r"\w+", text.lower()) if w not in stop]


class Searcher:
    def __init__(self, cfg):
        idx_file, vec_file = files(cfg)
        self.cfg = cfg
        self.docs = json.load(open(idx_file, encoding="utf-8"))
        self.texts = [d["text"] for d in self.docs]
        try:
            self.vectors = np.load(vec_file)
        except FileNotFoundError:
            self.vectors = None
        self.stop = set(w.lower() for w in cfg["stop_words"])
        clean = lambda t: " ".join(tokens(t, self.stop))       # без стоп-слів
        self.tfidf = {"words": TfidfVectorizer(preprocessor=clean),
                      "chars": TfidfVectorizer(preprocessor=clean, analyzer="char_wb",
                                               ngram_range=(3, 5))}
        self.matrix = {m: v.fit_transform(self.texts) for m, v in self.tfidf.items()}
        self.doc_tokens = [tokens(t, self.stop) for t in self.texts]
        self.df = {}
        for toks in self.doc_tokens:
            for w in set(toks):
                self.df[w] = self.df.get(w, 0) + 1
        self.avgdl = sum(map(len, self.doc_tokens)) / len(self.docs)
        self.model = None
        self.store = None

    def tfidf_rank(self, method, query):
        q = self.tfidf[method].transform([query])
        # рядки TF-IDF нормовані, тому скалярний добуток = косинусна подібність
        return (self.matrix[method] @ q.T).toarray().ravel()

    def bm25(self, query, k1=1.2, b=0.75):
        n_docs, scores = len(self.docs), np.zeros(len(self.docs))
        for w in set(tokens(query, self.stop)):
            n = self.df.get(w, 0)
            if not n:
                continue
            idf = math.log((n_docs - n + 0.5) / (n + 0.5) + 1)
            for i, toks in enumerate(self.doc_tokens):
                f = toks.count(w)
                norm = 1 - b + b * len(toks) / self.avgdl
                scores[i] += idf * f * (k1 + 1) / (f + k1 * norm)
        return scores

    def vector(self, query):
        if self.vectors is None:
            raise SystemExit("Немає файлу векторів: виконайте build --vectors")
        if self.model is None:
            self.model = encoder(self.cfg)
        q = self.model.encode([query], normalize_embeddings=True)[0]
        return self.vectors @ q

    def scores(self, method, query):
        if method in ("words", "chars"):
            return self.tfidf_rank(method, query)
        if method == "bm25":
            return self.bm25(query)
        if method == "vector":
            return self.vector(query)
        raise SystemExit(f"Невідомий метод {method}")

    def hybrid_parts(self):
        return ("bm25", "vector") if self.vectors is not None else ("bm25", "chars")

    def rank(self, method, query, allowed=None):
        """Відсортований список (індекс, оцінка); allowed – множина допустимих id."""
        if method == "hybrid":
            fused = {}
            for part in self.hybrid_parts():
                for pos, (i, _) in enumerate(self.rank(part, query, allowed), 1):
                    fused[i] = fused.get(i, 0) + 1 / (RRF_K + pos)
            return sorted(fused.items(), key=lambda x: (-x[1], x[0]))
        s = self.scores(method, query)
        res = [(i, float(s[i])) for i in range(len(self.docs)) if s[i] > 1e-9
               and (allowed is None or self.docs[i]["id"] in allowed)]
        return sorted(res, key=lambda x: (-x[1], x[0]))

    def allowed(self, name):
        """Фільтр SPARQL: id допустимих об'єктів (спершу фільтр, потім ранжування)."""
        if name not in self.cfg["filters"]:
            raise SystemExit(f"Фільтра {name!r} немає в налаштуваннях")
        q = (f"SELECT DISTINCT ?s WHERE {{ ?s rdf:type/rdfs:subClassOf* "
             f"ns:{self.cfg['doc_class']} . {self.cfg['filters'][name]} }}")
        if self.store is None:
            self.store = open_store()
        return {local(r["s"]) for r in self.store.select(q, self.cfg["prefix"])}

    def explain(self, i, query):
        """Які слова запиту є в тексті документа (для пояснення результату)."""
        common = sorted(set(tokens(query, self.stop)) & set(self.doc_tokens[i]))
        return "спільні слова: " + (", ".join(common) if common else "немає")


# ---------- метрики (лекція 7, п. 7.9) ----------
def metrics(ranked_ids, relevant, k):
    top = ranked_ids[:k]
    hits = [1 if d in relevant else 0 for d in top]
    rr = next((1 / (p + 1) for p, d in enumerate(ranked_ids) if d in relevant), 0.0)
    dcg = sum(h / math.log2(p + 2) for p, h in enumerate(hits))
    idcg = sum(1 / math.log2(p + 2) for p in range(min(len(relevant), k)))
    return {"P": sum(hits) / k, "R": sum(hits) / len(relevant), "RR": rr,
            "nDCG": dcg / idcg if idcg else 0.0}


def read_gold(path):
    if "ЗАПОВНІТЬ" in open(path, encoding="utf-8-sig").read():
        sys.exit(f"У файлі {path} залишилися заготовки «ЗАПОВНІТЬ»")
    gold = []
    for line in open(path, encoding="utf-8-sig"):
        if not line.strip() or line.startswith("#"):
            continue
        cols = line.rstrip("\n").split(";")
        flt = cols[2].strip() if len(cols) > 2 and cols[2].strip() else None
        gold.append((cols[0].strip(), {x.strip() for x in cols[1].split(",")}, flt))
    return gold


def evaluate(srch, gold_path, k):
    gold = read_gold(gold_path)
    methods = ["words", "chars", "bm25"]
    if srch.vectors is not None:
        methods.append("vector")
    methods.append("hybrid")
    parts = ", ".join(srch.hybrid_parts())
    print(f"hybrid = RRF({parts}) + фільтр SPARQL, якщо заданий; k = {k}\n")
    total = {m: {"P": 0, "R": 0, "RR": 0, "nDCG": 0} for m in methods}
    for query, relevant, flt in gold:
        unknown = relevant - {d["id"] for d in srch.docs}
        if unknown:
            sys.exit(f"В еталоні запиту «{query}» невідомі id: {unknown}")
        allowed = srch.allowed(flt) if flt else None
        print(f"«{query}»" + (f" [фільтр {flt}]" if flt else "") +
              f" еталон: {', '.join(sorted(relevant))}")
        for m in methods:
            ranked = [srch.docs[i]["id"] for i, _ in
                      srch.rank(m, query, allowed if m == "hybrid" else None)]
            r = metrics(ranked, relevant, k)
            for key in r:
                total[m][key] += r[key]
            print(f"   {m:7} P@{k}={r['P']:.2f} R@{k}={r['R']:.2f} RR={r['RR']:.2f} "
                  f"nDCG={r['nDCG']:.2f} {', '.join(ranked[:k]) or '–'}")
    print(f"\nСереднє за {len(gold)} запитами:")
    print(f"    {'метод':7} {'P@'+str(k):>6} {'R@'+str(k):>6} {'MRR':>6} {'nDCG':>6}")
    for m in methods:
        t = {key: v / len(gold) for key, v in total[m].items()}
        print(f"    {m:7} {t['P']:6.2f} {t['R']:6.2f} {t['RR']:6.2f} {t['nDCG']:6.2f}")


def option(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[2] not in ("build", "find", "eval"):
        sys.exit(__doc__)
    cfg = load_config(sys.argv[1])
    k = int(option("--k", 5))
    if sys.argv[2] == "build":
        for d in build(cfg, "--vectors" in sys.argv)[:3]:
            print(f" {d['id']}: {d['text']}")
    elif sys.argv[2] == "find":
        if len(sys.argv) < 4:
            sys.exit(__doc__)
        query = sys.argv[3]
        method, flt = option("--method", "hybrid"), option("--filter", None)
        srch = Searcher(cfg)
        allowed = srch.allowed(flt) if flt else None
        if allowed is not None:
            print(f"Фільтр {flt}: допустимо {len(allowed)} об'єктів")
        for pos, (i, score) in enumerate(srch.rank(method, query, allowed)[:k], 1):
            d = srch.docs[i]
            print(f"{pos}. {d['label']} ({d['id']}) {method}={score:.4f} "
                  f"{srch.explain(i, query)}")
    else:
        if len(sys.argv) < 4:
            sys.exit(__doc__)
        evaluate(Searcher(cfg), sys.argv[3], k)
