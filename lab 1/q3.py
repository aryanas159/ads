import re

RA = {
    "SELECT": "π",
    "WHERE": "σ",
    "JOIN": "⨝",
    "AND": "∧",
    "OR": "∨",
    "NOT": "¬",
    "UNION": "∪",
    "INTERSECT": "∩",
    "DIFFERENCE": "−",
}


def tokenize(sql):
    return sql.strip().rstrip(";").lower()


def split_clause(sql, keyword):
    pattern = rf"\b{keyword}\b"
    parts = re.split(pattern, sql, maxsplit=1)
    if len(parts) == 2:
        return parts[0].strip(), parts[1].strip()
    return sql.strip(), None


def parse_sql(sql):
    sql = tokenize(sql)

    for op in ["union", "intersect", "difference"]:
        left, right = split_clause(sql, op)
        if right:
            return {
                "type": op,
                "left": parse_sql(left),
                "right": parse_sql(right),
            }

    select_part, rest = split_clause(sql, "from")
    if not select_part.startswith("select"):
        raise ValueError("Invalid SQL: missing SELECT")

    projection = select_part.replace("select", "").strip()

    from_part, where_part = split_clause(rest, "where")

    return {
        "type": "select",
        "projection": projection,
        "from": from_part.strip(),
        "where": where_part.strip() if where_part else None,
    }


def parse_from(from_clause):

    join_match = re.search(r"(.*)\bjoin\b(.*)\bon\b(.*)", from_clause)

    if join_match:
        left = join_match.group(1).strip()
        right = join_match.group(2).strip()
        condition = join_match.group(3).strip()

        return {
            "type": "join",
            "left": parse_from(left),
            "right": parse_from(right),
            "condition": condition,
        }

    return {"type": "table", "name": from_clause.strip()}


def normalize_condition(cond):
    cond = cond.replace(" and ", f" {RA['AND']} ")
    cond = cond.replace(" or ", f" {RA['OR']} ")
    cond = cond.replace(" not ", f"{RA['NOT']} ")
    return cond


def to_relational_algebra(ast):
    if ast["type"] in ["union", "intersect", "difference"]:
        left = to_relational_algebra(ast["left"])
        right = to_relational_algebra(ast["right"])
        return f"({left}) {RA[ast['type'].upper()]} ({right})"

    if ast["type"] == "select":
        from_tree = parse_from(ast["from"])
        relation = build_from_ra(from_tree)

        # WHERE
        if ast["where"]:
            cond = normalize_condition(ast["where"])
            relation = f"σ_{{{cond}}}({relation})"

        if ast["projection"] != "*":
            relation = f"π_{{{ast['projection']}}}({relation})"

        return relation


def build_from_ra(node):
    if node["type"] == "table":
        return node["name"]

    if node["type"] == "join":
        left = build_from_ra(node["left"])
        right = build_from_ra(node["right"])
        cond = node["condition"]

        return f"({left} {RA['JOIN']}_{{{cond}}} {right})"



def generate_equivalents(ra):
    results = []

    results.append(ra)
    proj_match = re.match(r"π_\{(.+?)\}\((.+)\)", ra)
    sel_match = re.match(r"σ_\{(.+?)\}\((.+)\)", ra)

    projection = None
    selection = None
    inner = ra

    if proj_match:
        projection = proj_match.group(1)
        inner = proj_match.group(2)

    if inner.startswith("σ_"):
        sel_match = re.match(r"σ_\{(.+?)\}\((.+)\)", inner)
        if sel_match:
            selection = sel_match.group(1)
            inner = sel_match.group(2)
    if selection and "⨝" in inner:
        parts = inner.strip("()").split("⨝")
        if len(parts) == 2:
            left = parts[0].strip()
            right = parts[1].strip()
            results.append(f"({f'σ_{{{selection}}}({left})'} ⨝ {right})")

    join_match = re.match(r"\((.+) ⨝_\{(.+)\} (.+)\)", inner)
    if join_match:
        left = join_match.group(1)
        cond = join_match.group(2)
        right = join_match.group(3)
        results.append(f"({right} ⨝_{{{cond}}} {left})")
    if selection and "∧" in selection:
        parts = selection.split("∧")
        if len(parts) >= 2:
            c1 = parts[0].strip()
            c2 = parts[1].strip()
            results.append(f"σ_{{{c1}}}(σ_{{{c2}}}({inner}))")
    if projection and selection:
        results.append(f"σ_{{{selection}}}(π_{{{projection}}}({inner}))")
    if projection and selection:
        results.append(f"σ_{{{selection}}}(π_{{{projection}}}({inner}))")

    results.append(f"{ra}") 
    results.append(f"({ra})") 

    unique = []
    for r in results:
        if r not in unique:
            unique.append(r)

    return unique[:5]


def convert(sql):
    ast = parse_sql(sql)
    ra = to_relational_algebra(ast)

    print("SQL:", sql)
    print("Relational Algebra:", ra)

    eqs = generate_equivalents(ra)
    print("Equivalent Expressions:")
    for i, e in enumerate(eqs, 1):
        print(f"{i}. {e}")

    print("-" * 60)


if __name__ == "__main__":
    queries = [
        "SELECT name FROM students WHERE age > 20;",
        "SELECT * FROM orders JOIN customers ON orders.cid = customers.id;",
        "SELECT name FROM students INTERSECT SELECT name FROM alumni;",
        "SELECT name FROM students WHERE age > 20 AND marks > 80;"
    ]

    for q in queries:
        convert(q)
