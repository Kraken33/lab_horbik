"""Міст «OWL-онтологія -> факти-трійки для рушія виведення» (Додаток А, без змін)."""
import datetime
from owlready2 import Thing


def literal(v):
    if isinstance(v, Thing):
        return v.name
    if isinstance(v, (datetime.date, datetime.datetime)):
        return v.isoformat()
    return v


def onto_to_facts(onto):
    facts = set()
    for ind in onto.individuals():
        for cls in ind.INDIRECT_is_a:  # явні, виведені й успадковані класи
            if hasattr(cls, "name") and cls.name != "Thing":
                facts.add((ind.name, "type", cls.name))
        for prop in ind.get_properties():
            for v in prop[ind]:
                facts.add((ind.name, prop.python_name, literal(v)))
    return sorted(facts, key=str)
