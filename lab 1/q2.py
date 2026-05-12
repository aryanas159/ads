sql_to_relational_algebra = {
    "SELECT": "π",
    "FROM": "R",
    "WHERE": "σ",
    "JOIN": "⨝",
    "AND": "∧",
    "OR": "∨",
    "NOT": "¬",
    "UNION": "∪",
    "INTERSECT": "∩",
    "DIFFERENCE": "−",
    "INNER JOIN": "⨝",
    "LEFT JOIN": "⟕",
    "RIGHT JOIN": "⨝",
    "FULL JOIN": "⟗",
    "CROSS JOIN": "×",
}

join_types = ["inner join", "left join", "right join", "full join", "cross join"]

def generate_equivalent_expressions(ra_expression):
    equivalents = []

    # 1. Original
    equivalents.append(ra_expression)

    if ra_expression.startswith("π_"):
        inner = ra_expression[ra_expression.find("(") + 1 : -1]
    else:
        inner = ra_expression

    if inner.startswith("σ_"):
        cond_start = inner.find("{") + 1
        cond_end = inner.find("}")
        condition = inner[cond_start:cond_end]

        relation = inner[cond_end + 2 : -1]  # inside σ(...)

        if "⨝" in relation:
            parts = relation.strip("()").split("⨝")
            if len(parts) == 2:
                left = parts[0].strip()
                right = parts[1].strip()

                pushed = f"({f'σ_{{{condition}}}({left})'} ⨝ {right})"
                equivalents.append(pushed)
    if "⨝" in ra_expression:
        parts = ra_expression.split("⨝")
        if len(parts) == 2:
            left = parts[0].strip("() ")
            right = parts[1].strip("() ")

            swapped = f"({right} ⨝ {left})"
            equivalents.append(swapped)

    return equivalents[:3]

def split_top_level(text, keyword):
    depth = 0
    for i in range(len(text)):
        if text[i] == "(":
            depth += 1
        elif text[i] == ")":
            depth -= 1
        if depth == 0 and text[i : i + len(keyword)] == keyword:
            return text[:i].strip(), text[i + len(keyword) :].strip()
    return text.strip(), None


def extract_subquery(text):
    depth = 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                subq = text[1:i]
                rest = text[i + 1 :].strip()
                alias = rest.split()[0] if rest else None
                return subq, alias
    raise ValueError("Unbalanced parentheses in subquery")


def join_statements_to_relational(from_statement):
    from_statement = from_statement.strip()

    if from_statement.startswith("("):
        subq, alias = extract_subquery(from_statement)
        inner = selection_operator(subq)
        return f"({inner})"

    lower = from_statement.lower()
    on_index = lower.find(" on ")
    if on_index == -1:
        return from_statement

    before_on = from_statement[:on_index].strip()
    after_on = from_statement[on_index + 4 :].strip()

    for join_type in join_types:
        join_index = before_on.lower().find(join_type)
        if join_index != -1:
            table1 = before_on[:join_index].strip()
            table2 = before_on[join_index + len(join_type) :].strip()
            op = sql_to_relational_algebra[join_type.upper()]
            return f"({table1} {op}_{{{after_on}}} {table2})"

    return from_statement


def normalize_condition(cond):
    for key, value in sql_to_relational_algebra.items():
        if key in ["AND", "OR", "NOT"]:
            cond = cond.replace(f" {key.lower()} ", f" {value} ")
    return cond.strip()


def selection_operator(sql_statement):
    # print(sql_statement)
    sql_statement = sql_statement.strip().rstrip(";").lower()

    if sql_statement.startswith("(") and sql_statement.endswith(")"):
        inner = sql_statement[1:-1].strip()
        return f"({selection_operator(inner)})"

    for key in ["union", "intersect", "difference"]:
        left, right = split_top_level(sql_statement, f" {key} ")
        if right:
            left_ra = selection_operator(left)
            right_ra = selection_operator(right)
            return f"({left_ra}) {sql_to_relational_algebra[key.upper()]} ({right_ra})"

    rest, where_part = split_top_level(sql_statement, " where ")
    head, from_part = split_top_level(rest, " from ")

    if not head.startswith("select"):
        raise ValueError("No SELECT clause found")
    if not from_part:
        raise ValueError("No FROM clause found")

    project_logic = head[len("select") :].strip()
    from_logic = from_part.strip()

    formatted_from = join_statements_to_relational(from_logic)

    if where_part:
        conditional_logic = normalize_condition(where_part)
        formatted_from = f"σ_{{{conditional_logic}}}({formatted_from})"

    if project_logic != "*":
        formatted_from = f"π_{{{project_logic}}}({formatted_from})"

    return formatted_from


def set_to_relational_algebra(sql_statement):
    sql_statement = sql_statement.strip().rstrip(";").lower()

    for key in ["union", "intersect", "difference"]:
        left, right = split_top_level(sql_statement, f" {key} ")
        if right:
            left_ra = selection_operator(left)
            right_ra = selection_operator(right)
            final_relational_algebra = (
                f"({left_ra}) {sql_to_relational_algebra[key.upper()]} ({right_ra})"
            )
            print("Final Relational Algebra Expression:", final_relational_algebra)
            return final_relational_algebra

    final_relational_algebra = selection_operator(sql_statement)
    print("Final:", final_relational_algebra)

    equivalents = generate_equivalent_expressions(final_relational_algebra)

    print("Equivalent Expressions:")
    for i, eq in enumerate(equivalents, 1):
        print(f"{i}. {eq}")

    return final_relational_algebra


if __name__ == "__main__":
    queries = [
        "SELECT name FROM students WHERE age > 20;",
        "SELECT * FROM orders JOIN customers ON orders.cid = customers.id;",
        "SELECT name FROM (SELECT * FROM students WHERE age > 18) s WHERE name LIKE 'A%';",
        "SELECT name FROM students INTERSECT SELECT name FROM alumni;",
        "SELECT name FROM students DIFFERENCE SELECT name FROM alumni;",
        "SELECT name FROM (SELECT * FROM (SELECT * FROM students WHERE age > 18) t1 WHERE grade = 'A') t2 WHERE name LIKE 'A%';",
    ]

    for q in queries:
        print("SQL:", q)
        set_to_relational_algebra(q)
        print()
