"""Доповнює онтологію новими класами, властивостями, індивідами, зв'язками
і посиланнями на зовнішні набори даних (Linked Data) з таблиці CSV,
потім перевіряє консистентність результату reasoner-ом Pellet.
Використання:
    python add_triples.py <назва>_v7.owl triples_<назва>.csv <назва>_v8.owl
                            [<назва>_rules.swrl]
Формат CSV (роздільник «;», UTF-8, заголовок subject;predicate;object):
    X;a;Class                   новий клас X (підклас owl:Thing)
    X;subClassOf;Y              X – підклас Y
    p;a;ObjectProperty          нова об'єктна властивість
    p;a;DataProperty            нова властивість даних
    p;domain;X    p;range;Y     домен і діапазон (для даних: int, float, str)
    i;a;X                       індивід i класу X (створюється, якщо його немає)
    i;label;текст               назва (rdfs:label, мова uk); comment – опис
    i;p;j                       зв'язок об'єктною властивістю (j – індивід)
    i;p;значення                значення властивості даних
    i;skos:exactMatch;IRI       посилання на зовнішній ресурс (також owl:sameAs,
                                rdfs:seeAlso); IRI починається з http"""
import csv, os, re, sys
from rdflib import Graph, URIRef, Literal, Namespace, RDF, RDFS, OWL, XSD

SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
LINKS = {"skos:exactMatch": SKOS.exactMatch, "skos:closeMatch": SKOS.closeMatch,
         "owl:sameAs": OWL.sameAs, "rdfs:seeAlso": RDFS.seeAlso}
TYPES = {"int": XSD.integer, "float": XSD.decimal, "str": XSD.string}
LANG = "uk"


def namespace_of(g):
    onto = next(g.subjects(RDF.type, OWL.Ontology), None)
    if onto is None:
        sys.exit("У файлі немає owl:Ontology – неможливо визначити простір імен")
    base = str(onto)
    return Namespace(base if base.endswith(("#", "/")) else base + "#")


def typed(g, kind):
    return {s for s in g.subjects(RDF.type, kind)}


def literal(text):
    if re.fullmatch(r"-?\d+", text):
        return Literal(int(text))
    if re.fullmatch(r"-?\d+[.,]\d+", text):
        return Literal(text.replace(",", "."), datatype=XSD.decimal)
    return Literal(text)


def apply(g, rows):
    ns = namespace_of(g)
    rep = {"classes": 0, "properties": 0, "individuals": 0, "links": 0, "facts": 0}
    order = {"Class": 0, "ObjectProperty": 0, "DataProperty": 0}

    def rank(r):    # оголошення -> ієрархія і домени -> індивіди -> факти
        if r["predicate"] == "a" and r["object"] in order:
            return 0
        if r["predicate"] in ("subClassOf", "domain", "range"):
            return 1
        if r["predicate"] == "a":
            return 2
        return 3

    for r in sorted(rows, key=rank):
        s, p, o = r["subject"], r["predicate"], r["object"]
        S = ns[s]
        classes, oprops = typed(g, OWL.Class), typed(g, OWL.ObjectProperty)
        dprops, inds = typed(g, OWL.DatatypeProperty), typed(g, OWL.NamedIndividual)
        if p == "a" and o == "Class":
            g.add((S, RDF.type, OWL.Class)); rep["classes"] += 1
        elif p == "a" and o in ("ObjectProperty", "DataProperty"):
            kind = OWL.ObjectProperty if o == "ObjectProperty" else OWL.DatatypeProperty
            g.add((S, RDF.type, kind)); rep["properties"] += 1
        elif p == "subClassOf":
            g.add((S, RDFS.subClassOf, ns[o]))
        elif p in ("domain", "range"):
            if p == "range" and S in dprops:
                if o not in TYPES:
                    sys.exit(f"{s}: діапазон властивості даних – одне з {list(TYPES)}")
                g.add((S, RDFS.range, TYPES[o]))
            else:
                g.add((S, RDFS.domain if p == "domain" else RDFS.range, ns[o]))
        elif p == "a":
            if ns[o] not in classes:
                sys.exit(f"«{s};a;{o}»: класу {o} немає (оголосіть «{o};a;Class»)")
            if S not in inds:
                g.add((S, RDF.type, OWL.NamedIndividual)); rep["individuals"] += 1
            g.add((S, RDF.type, ns[o]))
        elif p in ("label", "comment"):
            prop = RDFS.label if p == "label" else RDFS.comment
            g.set((S, prop, Literal(o, lang=LANG)))
        elif p in LINKS:
            if not o.startswith(("http://", "https://")):
                sys.exit(f"Рядок «{s};{p}»: потрібен повний IRI, отримано {o!r}")
            if p.startswith("skos:"):
                g.add((LINKS[p], RDF.type, OWL.AnnotationProperty))
            g.add((S, LINKS[p], URIRef(o))); rep["links"] += 1
        else:
            P = ns[p]
            if P in oprops:
                if ns[o] not in inds:
                    sys.exit(f"«{s};{p};{o}»: індивіда {o} немає (додайте «{o};a;Клас»)")
                g.add((S, P, ns[o]))
            elif P in dprops:
                g.add((S, P, literal(o)))
            else:
                sys.exit(f"Властивості {p} немає: оголосіть «{p};a;ObjectProperty» "
                         f"або «{p};a;DataProperty»")
            rep["facts"] += 1
    return rep


def check(owl_file, rules_file=None):
    """Pellet з правилами SWRL: консистентність і невиконувані класи."""
    from owlready2 import (World, Imp, sync_reasoner_pellet,
                           OwlReadyInconsistentOntologyError)
    world = World()
    onto = world.get_ontology(owl_file).load()
    if rules_file:
        with onto:
            for line in open(rules_file, encoding="utf-8"):
                line = line.strip()
                if line and not line.startswith("#"):
                    rule = re.sub(r"\s*\^\s*", ", ", line).replace("swrlb:", "")
                    Imp().set_as_rule(rule)
    try:
        sync_reasoner_pellet(world, infer_property_values=True,
                             infer_data_property_values=True, debug=0)
    except OwlReadyInconsistentOntologyError:
        return False, []
    return True, [c.name for c in world.inconsistent_classes() if c.name != "Nothing"]


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    src, table, dst = sys.argv[1:4]
    rules = sys.argv[4] if len(sys.argv) > 4 else None
    text = open(table, encoding="utf-8-sig").read()
    if "ЗАПОВНІТЬ" in text:
        sys.exit(f"У файлі {table} залишилися заготовки «ЗАПОВНІТЬ»")
    rows = [{k.strip(): (v or "").strip() for k, v in r.items()}
            for r in csv.DictReader(text.splitlines(), delimiter=";")
            if not (r.get("subject") or "").startswith("#")]
    g = Graph()
    g.parse(src)
    before = len(g)
    rep = apply(g, rows)
    tmp = dst + ".check.owl"                   # спершу перевірка, потім запис
    g.serialize(destination=tmp, format="xml")
    print(f"Трійок: {before} -> {len(g)}; рядків таблиці: {len(rows)}")
    print("Нових класів: {classes}, властивостей: {properties}, "
          "індивідів: {individuals}, фактів: {facts}, "
          "зовнішніх посилань: {links}".format(**rep))
    ok, unsat = check(tmp, rules)
    if not ok:
        os.remove(tmp)
        sys.exit(f"ОНТОЛОГІЯ НЕКОНСИСТЕНТНА: {dst} не записано; перевірте нові факти")
    os.replace(tmp, dst)
    print("Консистентна; невиконувані класи:", unsat or "немає")
    print("Збережено:", dst)
