"""Рекомендації на основі графа знань: схожі об'єкти (item) і персональні
рекомендації користувачу (user) з поясненнями; оцінювання на еталоні (eval).
Налаштування – розділ "recommend" у файлі search_<назва>.json (лабораторна № 7).
Використання:
    python recommend.py search_<назва>.json features
    python recommend.py search_<назва>.json item <id> [--method M] [--filter F] [--k 5]
    python recommend.py search_<назва>.json user <id> [--filter F] [--k 5]
    python recommend.py search_<назва>.json eval gold_rec_<назва>.csv [--k 3]
M – jaccard | idf | text | vector | hybrid (типово idf)"""
import json, math, sys
from search import load_config, Searcher, metrics, option, RRF_K
from store import open_store, local


def rec_config(cfg):
    rc = cfg.get("recommend")
    if not rc or not rc.get("features"):
        sys.exit("У налаштуваннях немає розділу \"recommend\" зі списком \"features\"")
    return rc


class Recommender:
    def __init__(self, cfg):
        self.cfg, self.rc = cfg, rec_config(cfg)
        self.store = open_store()
        self.search = Searcher(cfg)                       # індекс лабораторної № 7
        self.ids = [d["id"] for d in self.search.docs]
        self.label = {d["id"]: d["label"] for d in self.search.docs}
        self.features = self.load_features()
        n = len(self.ids)
        df = {}
        for fs in self.features.values():
            for f in fs:
                df[f] = df.get(f, 0) + 1
        # вага ознаки ln(N / df): рідкісна ознака важить більше
        self.idf = {f: math.log(n / c) for f, c in df.items()}

    def select(self, query):
        return self.store.select(query, self.cfg["prefix"])

    def load_features(self):
        """Ознака об'єкта – пара (властивість, значення) з графа знань."""
        scope = f"?s rdf:type/rdfs:subClassOf* ns:{self.cfg['doc_class']} ."
        feats = {i: set() for i in self.ids}
        for p in self.rc["features"]:
            plabel = next((r["l"] for r in self.select(
                f"SELECT ?l WHERE {{ ns:{p} rdfs:label ?l }}")), p)
            for r in self.select(f"""SELECT DISTINCT ?s ?v ?vl WHERE {{ {scope}
                                  ?s ns:{p} ?v . OPTIONAL {{ ?v rdfs:label ?vl }} }}"""):
                sid = local(r["s"])
                if sid in feats:
                    feats[sid].add((plabel, r.get("vl") or local(r["v"])))
        return feats

    # ---------- міри подібності ----------
    def jaccard(self, a, b):
        return len(a & b) / len(a | b) if a | b else 0.0

    def weighted(self, a, b):
        w = lambda fs: sum(self.idf.get(f, 0.0) for f in fs)
        return w(a & b) / w(a | b) if w(a | b) else 0.0

    def item_scores(self, item, method):
        if item not in self.features:
            sys.exit(f"Об'єкта {item!r} немає серед об'єктів пошуку")
        i = self.ids.index(item)
        if method in ("jaccard", "idf"):
            sim = self.jaccard if method == "jaccard" else self.weighted
            target = self.features[item]
            return [sim(target, self.features[x]) for x in self.ids]
        if method == "text":
            m = self.search.matrix["chars"]
            return (m @ m[i].T).toarray().ravel().tolist()
        if method == "vector":
            if self.search.vectors is None:
                sys.exit("Немає файлу векторів (лабораторна № 7, build --vectors)")
            v = self.search.vectors
            return (v @ v[i]).tolist()
        sys.exit(f"Невідомий метод {method}")

    def hybrid_parts(self):
        return ("idf", "vector") if self.search.vectors is not None else ("idf", "text")

    def similar(self, item, method="idf", allowed=None, exclude=()):
        """Відсортований список (id, оцінка) без самого об'єкта."""
        if method == "hybrid":
            fused = {}
            for part in self.hybrid_parts():
                ranked = self.similar(item, part, allowed, exclude)
                for pos, (x, _) in enumerate(ranked, 1):
                    fused[x] = fused.get(x, 0) + 1 / (RRF_K + pos)
            return sorted(fused.items(), key=lambda t: (-t[1], t[0]))
        scores = self.item_scores(item, method)
        res = [(x, s) for x, s in zip(self.ids, scores) if x != item and s > 1e-9
               and x not in exclude and (allowed is None or x in allowed)]
        return sorted(res, key=lambda t: (-t[1], t[0]))

    def explain(self, a_feats, item):
        common = sorted(a_feats & self.features[item])
        return "; ".join(f"{p}: {v}" for p, v in common) or "спільних ознак немає"

    # ---------- персональні рекомендації ----------
    def user_items(self, user):
        path = self.rc.get("user_items")
        if not path:
            sys.exit("У розділі \"recommend\" не задано \"user_items\" "
                     "(шлях користувач → об'єкт)")
        rows = self.select(f"SELECT DISTINCT ?x WHERE {{ ns:{user} {path} ?x }}")
        return sorted(local(r["x"]) for r in rows if local(r["x"]) in self.features)

    def for_user(self, user, allowed=None):
        seen = self.user_items(user)
        if not seen:
            return seen, set(), []
        profile = set().union(*(self.features[x] for x in seen))
        res = [(x, self.weighted(profile, self.features[x])) for x in self.ids
               if x not in seen and (allowed is None or x in allowed)]
        res = [r for r in res if r[1] > 1e-9]
        return seen, profile, sorted(res, key=lambda t: (-t[1], t[0]))


# ---------- оцінювання ----------
def read_gold(path):
    if "ЗАПОВНІТЬ" in open(path, encoding="utf-8-sig").read():
        sys.exit(f"У файлі {path} залишилися заготовки «ЗАПОВНІТЬ»")
    gold = []
    for line in open(path, encoding="utf-8-sig"):
        if line.strip() and not line.startswith("#"):
            item, rel = line.rstrip("\n").split(";")[:2]
            rel = {x.strip() for x in rel.split(",") if x.strip()}
            gold.append((item.strip(), rel))
    return gold


def evaluate(rec, gold_path, k):
    gold = read_gold(gold_path)
    methods = ["jaccard", "idf", "text"]
    if rec.search.vectors is not None:
        methods.append("vector")
    methods.append("hybrid")
    print(f"hybrid = RRF({', '.join(rec.hybrid_parts())}); k = {k}\n")
    total = {m: {"P": 0, "R": 0, "RR": 0, "nDCG": 0} for m in methods}
    shown = {m: set() for m in methods}
    for item, relevant in gold:
        unknown = ({item} | relevant) - set(rec.ids)
        if unknown:
            sys.exit(f"В еталоні невідомі id: {unknown}")
        print(f"{item} еталон: {', '.join(sorted(relevant))}")
        for m in methods:
            ranked = [x for x, _ in rec.similar(item, m)]
            r = metrics(ranked, relevant, k)
            shown[m].update(ranked[:k])
            for key in r:
                total[m][key] += r[key]
            print(f"   {m:7} P@{k}={r['P']:.2f} R@{k}={r['R']:.2f} RR={r['RR']:.2f} "
                  f"nDCG={r['nDCG']:.2f} {', '.join(ranked[:k]) or '–'}")
    print(f"\nСереднє за {len(gold)} об'єктами; покриття – частка каталогу у видачах:")
    print(f"    {'метод':7} {'P@'+str(k):>6} {'R@'+str(k):>6} {'MRR':>6} {'nDCG':>6} "
          f"{'покриття':>9}")
    for m in methods:
        t = {key: v / len(gold) for key, v in total[m].items()}
        cov = len(shown[m]) / len(rec.ids)
        print(f"    {m:7} {t['P']:6.2f} {t['R']:6.2f} {t['RR']:6.2f} {t['nDCG']:6.2f} "
              f"{cov:9.2f}")


if __name__ == "__main__":
    modes = ("features", "item", "user", "eval")
    if len(sys.argv) < 3 or sys.argv[2] not in modes or \
            (sys.argv[2] != "features" and len(sys.argv) < 4):
        sys.exit(__doc__)
    cfg = load_config(sys.argv[1])
    rec, mode, k = Recommender(cfg), sys.argv[2], int(option("--k", 5))
    flt = option("--filter", None)
    allowed = rec.search.allowed(flt) if flt else None
    if mode == "features":
        for x in rec.ids:
            fs = ", ".join(f"{p}: {v}" for p, v in sorted(rec.features[x]))
            print(f"{x:15} {fs or '– немає ознак'}")
    elif mode == "item":
        item, method = sys.argv[3], option("--method", "idf")
        print(f"Схожі на «{rec.label.get(item, item)}» ({method}"
              + (f", фільтр {flt}" if flt else "") + "):")
        for pos, (x, s) in enumerate(rec.similar(item, method, allowed)[:k], 1):
            print(f"{pos}. {rec.label[x]} ({x}) {s:.3f} "
                  f"спільне: {rec.explain(rec.features[item], x)}")
    elif mode == "user":
        seen, profile, res = rec.for_user(sys.argv[3], allowed)
        if not seen:
            sys.exit(f"Для {sys.argv[3]} немає жодного об'єкта: рекомендувати "
                     f"немає з чого («холодний старт»)")
        print(f"Користувач {sys.argv[3]}; уже має: {', '.join(seen)}")
        for pos, (x, s) in enumerate(res[:k], 1):
            print(f"{pos}. {rec.label[x]} ({x}) {s:.3f} "
                  f"спільне: {rec.explain(profile, x)}")
    else:
        evaluate(rec, sys.argv[3], int(option("--k", 3)))
