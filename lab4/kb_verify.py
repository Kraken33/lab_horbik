"""Перевірка бази правил на аномалії (лекція 4, п. 4.11; Додаток А, без змін)."""
from kb_engine import kind


def _key(t):  # (предикат, клас) для type, інакше (предикат, *)
    return (t[1], t[2] if t[1] == "type" else "*")


def verify(rules, facts):
    problems = []
    available = {_key(f) for f in facts} | {_key(r.conclusion) for r in rules}
    for r in rules:  # 1) недосяжні умови
        for c in r.conditions:
            if kind(c) == "pattern" and _key(c) not in available:
                problems.append(
                    f"НЕДОСЯЖНІСТЬ: {r.name} – умову {c} "
                    f"не задає жоден факт чи правило"
                )
    for a in rules:  # 2) дублікати й поглинання
        for b in rules:
            if (
                a is not b
                and a.conclusion == b.conclusion
                and set(a.conditions) <= set(b.conditions)
            ):
                what = (
                    "ДУБЛІКАТ"
                    if set(a.conditions) == set(b.conditions)
                    else "ПОГЛИНАННЯ"
                )
                problems.append(f"{what}: {a.name} поглинає {b.name}")
    # 3) цикли: ребро r -> s, якщо висновок r є позитивною умовою s
    graph = {
        r.name: {
            s.name
            for s in rules
            if any(
                kind(c) == "pattern" and _key(c) == _key(r.conclusion)
                for c in s.conditions
            )
        }
        for r in rules
    }

    def reach(start, node, seen):
        for nxt in graph[node]:
            if nxt == start:
                return True
            if nxt not in seen and reach(start, nxt, seen | {nxt}):
                return True
        return False

    problems += [
        f"ЦИКЛ: правило {n} досяжне саме з себе" for n in graph if reach(n, n, {n})
    ]
    return problems
