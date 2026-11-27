"""Навчальний рушій виведення для лекції 4 (Додаток А, без змін).
Факт – трійка (суб'єкт, предикат, об'єкт). Змінні починаються з '?'.
Умова правила – шаблон-трійка, вбудований тест ('>', '?x', 100)
або заперечення ('NOT', шаблон) – «факту немає в робочій пам'яті»."""
import operator


BUILTINS = {
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
    "==": operator.eq,
    "!=": operator.ne,
}


def is_var(x):
    return isinstance(x, str) and x.startswith("?")


def value(x, b):
    while is_var(x) and x in b:  # слідуємо ланцюжку зв'язувань
        x = b[x]
    return x


def unify(a, c, b):
    """Уніфікація двох трійок з урахуванням підстановок b (None – не уніфікуються)."""
    b = dict(b)
    for x, y in zip(a, c):
        x, y = value(x, b), value(y, b)
        if x == y:
            continue
        if is_var(x):
            b[x] = y
        elif is_var(y):
            b[y] = x
        else:
            return None
    return b


def substitute(t, b):
    return tuple(value(x, b) for x in t)


def kind(cond):
    if cond[0] == "NOT":
        return "not"
    return "test" if cond[0] in BUILTINS else "pattern"


def check_test(cond, b):
    op, x, y = cond
    x, y = value(x, b), value(y, b)
    return not is_var(x) and not is_var(y) and BUILTINS[op](x, y)


def match_all(conditions, facts, b=None):
    """Усі підстановки, що задовольняють кон'юнкцію умов на фактах."""
    results = [b or {}]
    for cond in conditions:
        k = kind(cond)
        if k == "test":
            results = [r for r in results if check_test(cond, r)]
        elif k == "not":
            results = [
                r
                for r in results
                if not any(unify(cond[1], f, r) is not None for f in facts)
            ]
        else:
            results = [
                nb
                for r in results
                for f in facts
                if (nb := unify(cond, f, r)) is not None
            ]
    return results


class Rule:
    def __init__(self, name, conditions, conclusion, salience=0):
        self.name, self.conditions = name, conditions
        self.conclusion, self.salience = conclusion, salience

    @property
    def specificity(self):  # більше позитивних умов і тестів – конкретніше
        return sum(1 for c in self.conditions if kind(c) != "not")

    def __repr__(self):
        return self.name


# ---------------- ПРЯМИЙ ЛАНЦЮЖОК ----------------
STRATEGIES = {  # ключ сортування активації; менше значення – вищий пріоритет
    "salience": lambda a, age: -a["rule"].salience,
    "specificity": lambda a, age: -a["rule"].specificity,
    "recency": lambda a, age: -max(age[f] for f in a["premises"]),
    "order": lambda a, age: 0,
}


def forward_chaining(facts, rules, strategy="salience", max_cycles=100, verbose=False):
    facts = list(facts)
    age = {f: 0 for f in facts}  # номер циклу, на якому з'явився факт
    fired = set()  # рефракція: що вже спрацювало
    explanation = {}  # висновок -> (правило, посилки)
    for cycle in range(1, max_cycles + 1):
        # 1. ЗІСТАВЛЕННЯ (match): будуємо конфліктний набір
        conflict_set = []
        for order, rule in enumerate(rules):
            for b in match_all(rule.conditions, facts):
                premises = tuple(
                    substitute(c, b) for c in rule.conditions if kind(c) == "pattern"
                )
                new_fact = substitute(rule.conclusion, b)
                if (rule.name, premises) in fired or new_fact in facts:
                    continue
                conflict_set.append(
                    {
                        "rule": rule,
                        "order": order,
                        "premises": premises,
                        "new": new_fact,
                    }
                )
        if not conflict_set:
            break
        # 2. ВИБІР (select): стратегія, а за нічиєї – порядок у базі
        conflict_set.sort(key=lambda a: (STRATEGIES[strategy](a, age), a["order"]))
        chosen = conflict_set[0]
        if verbose:
            names = [f"{a['rule'].name}({a['new'][0]})" for a in conflict_set]
            print(
                f"Цикл {cycle}: конфліктний набір {names} -> {chosen['rule'].name}"
                f" додає {chosen['new']}"
            )
        # 3. ВИКОНАННЯ (act)
        fired.add((chosen["rule"].name, chosen["premises"]))
        facts.append(chosen["new"])
        age[chosen["new"]] = cycle
        explanation[chosen["new"]] = (chosen["rule"].name, chosen["premises"])
    return facts, explanation


def how(fact, explanation, depth=0, origin=None):
    """Пояснення HOW: як отримано висновок (рекурсивно до вихідних фактів).
    origin – необов'язковий словник «факт -> звідки він» для вихідних фактів."""
    pad = "    " * depth
    if fact not in explanation:
        src = (origin or {}).get(fact, "вихідний факт")
        print(f"{pad}{fact} [{src}]")
        return
    rule_name, premises = explanation[fact]
    print(f"{pad}{fact} [правило {rule_name}]")
    for p in premises:
        how(p, explanation, depth + 1, origin)


class _Missing(dict):
    def __missing__(self, key):  # невідоме поле -> "?"
        return "?"


def explain(fact, explanation, facts, templates):
    """Пояснення природною мовою. templates: {назва правила: шаблон}.
    У шаблоні можна вживати {назва_властивості} суб'єкта, напр. {activeLoans}."""
    reasons, stack = [], [fact]
    while stack:
        f = stack.pop()
        if f in explanation:
            rule, premises = explanation[f]
            props = _Missing({p: o for s, p, o in facts if s == f[0]})
            reasons.append(templates.get(rule, rule).format_map(props) + f" ({rule})")
            stack.extend(premises)
    return f"{fact[0]}: {fact[1]} = {fact[2]}, бо " + "; ".join(reasons)


# ---------------- ЗВОРОТНИЙ ЛАНЦЮЖОК ----------------
def rename(rule, n):
    """Перейменування змінних правила для кожного виклику (standardizing apart)."""
    r = lambda t: tuple(f"{x}_{n}" if is_var(x) else x for x in t)
    conds = [("NOT", r(c[1])) if kind(c) == "not" else r(c) for c in rule.conditions]
    return conds, r(rule.conclusion)


class BackwardChainer:
    def __init__(self, facts, rules, askable=(), answers=None):
        self.facts, self.rules = list(facts), rules
        self.askable = set(askable)  # предикати, які можна запитати в користувача
        self.answers = answers or {}  # заготовлені відповіді замість input()
        self.asked, self.counter = set(), 0

    def prove(self, goal, b=None, chain=()):
        """Генератор підстановок, за яких ціль доведено. chain – стек правил для WHY."""
        b = b or {}
        g = substitute(goal, b)
        for f in list(self.facts):  # (1) ціль серед фактів
            nb = unify(g, f, b)
            if nb is not None:
                yield nb
        for rule in self.rules:  # (2) ціль – висновок правила
            if rule.name in [c.name for c in chain]:
                continue  # захист від циклів
            self.counter += 1
            conds, head = rename(rule, self.counter)
            nb = unify(g, head, b)
            if nb is not None:
                yield from self.prove_all(conds, nb, chain + (rule,))
        if (
            g[1] in self.askable
            and (g[0], g[1]) not in self.asked
            and not is_var(g[0])
        ):  # (3) запит користувачу
            self.asked.add((g[0], g[1]))
            self.why(g, chain)
            ans = self.answers.get((g[0], g[1]))
            print(f"     > відповідь користувача: {ans}")
            if ans is not None:
                fact = (g[0], g[1], ans)
                self.facts.append(fact)
                nb = unify(g, fact, b)
                if nb is not None:
                    yield nb

    def prove_all(self, conds, b, chain):
        if not conds:
            yield b
            return
        first, rest = conds[0], conds[1:]
        k = kind(first)
        if k == "test":
            if check_test(first, b):
                yield from self.prove_all(rest, b, chain)
        elif k == "not":  # заперечення як невдача
            if next(self.prove(first[1], b, chain), None) is None:
                yield from self.prove_all(rest, b, chain)
        else:
            for nb in self.prove(first, b, chain):
                yield from self.prove_all(rest, nb, chain)

    @staticmethod
    def why(goal, chain):
        """Пояснення WHY: навіщо система питає саме це."""
        print(f" ? Потрібен факт {goal[0]} {goal[1]} = ...")
        for rule in reversed(chain):
            print(
                f"    WHY: це умова правила {rule.name}, яке веде до {rule.conclusion}"
            )
