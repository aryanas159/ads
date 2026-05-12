import re

class SQLtoRelAlg:
    def translate(self, sql: str):
        sql = sql.strip().rstrip(";")
        sql = self._normalize(sql)
        return self._parse_query(sql)

    def _normalize(self, sql: str) -> str:
        sql = re.sub(r"\s+", " ", sql)
        return sql.upper()

    def _split_where(self, text: str):
        if " WHERE " in text:
            parts = text.split(" WHERE ", 1)
            return parts[0].strip(), parts[1].strip()
        return text.strip(), None

    def _split_conditions(self, cond):
        return [c.strip() for c in cond.split("AND")]

    def _parse_query(self, sql: str):
        # -------- SET OPS --------
        for op in ["UNION", "INTERSECT", "EXCEPT"]:
            if f" {op} " in sql:
                left, right = sql.split(f" {op} ", 1)
                return [f"({self._parse_query(left)[0]}) {op} ({self._parse_query(right)[0]})"]

        m = re.match(r"SELECT (.+?) FROM (.+)", sql)
        if not m:
            raise ValueError("Invalid SQL")

        select_part = m.group(1).strip()
        rest = m.group(2)

        from_part, where_part = self._split_where(rest)
        relation, left, right, join_cond = self._parse_from(from_part)

        expressions = []

        if not where_part:
            if select_part == "*":
                return [relation]
            return [f"π[{select_part}]({relation})"]

        conditions = self._split_conditions(where_part)

        left_conds, right_conds, common_conds = [], [], []

        for c in conditions:
            if left and left in c:
                left_conds.append(c)
            elif right and right in c:
                right_conds.append(c)
            else:
                common_conds.append(c)

        expr1 = relation
        for c in conditions:
            expr1 = f"σ[{c}]({expr1})"

        if select_part != "*":
            expr1 = f"π[{select_part}]({expr1})"

        expressions.append(expr1)

        expr2 = relation
        for c in reversed(conditions):
            expr2 = f"σ[{c}]({expr2})"

        if select_part != "*":
            expr2 = f"π[{select_part}]({expr2})"

        expressions.append(expr2)

        if left and right:
            left_rel = left
            right_rel = right

            for c in left_conds:
                left_rel = f"σ[{c}]({left_rel})"

            for c in right_conds:
                right_rel = f"σ[{c}]({right_rel})"

            new_join = f"({left_rel} ⋈[{join_cond}] {right_rel})"

            expr3 = new_join
            for c in common_conds:
                expr3 = f"σ[{c}]({expr3})"

            if select_part != "*":
                expr3 = f"π[{select_part}]({expr3})"

            expressions.append(expr3)

        if left and right:
            left_attr, right_attr = join_cond.split("=")
            swapped_cond = f"{right_attr.strip()} = {left_attr.strip()}"

            swapped_join = f"({right} ⋈[{swapped_cond}] {left})"

            expr4 = swapped_join
            for c in conditions:
                expr4 = f"σ[{c}]({expr4})"

            if select_part != "*":
                expr4 = f"π[{select_part}]({expr4})"

            expressions.append(expr4)

        if left and right and select_part != "*":
            # Extract join attributes
            left_attr, right_attr = join_cond.split("=")

            left_needed = set([select_part, left_attr.strip().split(".")[-1]])
            right_needed = set([right_attr.strip().split(".")[-1]])

            proj_left = f"π[{','.join(left_needed)}]({left})"
            proj_right = f"π[{','.join(right_needed)}]({right})"

            new_join = f"({proj_left} ⋈[{join_cond}] {proj_right})"

            expr5 = new_join
            for c in conditions:
                expr5 = f"σ[{c}]({expr5})"

            expr5 = f"π[{select_part}]({expr5})"

            expressions.append(expr5)

        expressions = list(dict.fromkeys(expressions))

        return expressions

    def _parse_from(self, from_part: str):
        join_pattern = re.compile(
            r"(.+?)\s+(INNER|LEFT|RIGHT|FULL)?\s*(OUTER)?\s*JOIN\s+(.+?)\s+ON\s+(.+)",
            re.I,
        )

        m = join_pattern.match(from_part)

        if m:
            left = m.group(1).strip()
            join_type = (m.group(2) or "INNER").upper()
            right = m.group(4).strip()
            cond = m.group(5).strip()

            join_symbol = {
                "INNER": "⋈",
                "LEFT": "⟕",
                "RIGHT": "⟖",
                "FULL": "⟗",
            }[join_type]

            relation = f"({left} {join_symbol}[{cond}] {right})"
            return relation, left, right, cond

        return from_part, None, None, None


if __name__ == "__main__":
    translator = SQLtoRelAlg()

    queries = [
        "select name from student where age > 20",
        "select name from emp join dept on emp.did = dept.id where dept.loc = 'NY'",
        "select * from emp inner join dept on emp.did = dept.id",
        "select id from a union select id from b",
        "select name from students where age > 20 and marks > 80",
    ]

    for q in queries:
        print("SQL:", q)
        results = translator.translate(q)

        for i, r in enumerate(results, 1):
            print(f"RA {i}:", r)

        print()
