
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
        depth = 0
        for i in range(len(text)):
            if text[i] == "(":
                depth += 1
            elif text[i] == ")":
                depth -= 1

            if depth == 0 and text[i:i + 7] == " WHERE ":
                return text[:i].strip(), text[i + 7:].strip()

        return text.strip(), None

    def _parse_query(self, sql: str):
        # Handle set operations
        for op in ["UNION", "INTERSECT", "EXCEPT"]:
            if f" {op} " in sql:
                left, right = sql.split(f" {op} ", 1)

                left_exprs = self._parse_query(left)
                right_exprs = self._parse_query(right)

                return [
                    f"({left_exprs[i]}) {op} ({right_exprs[i]})"
                    for i in range(min(len(left_exprs), len(right_exprs)))
                ]

        select_match = re.match(r"SELECT (.+?) FROM (.+)", sql)
        if not select_match:
            raise ValueError("Invalid SQL query")

        select_part = select_match.group(1).strip()
        rest = select_match.group(2)

        from_part, where_part = self._split_where(rest)

        relation = self._parse_from(from_part)

        expr1 = relation
        if where_part:
            expr1 = f"σ[{where_part}]({expr1})"
        if select_part != "*":
            expr1 = f"π[{select_part}]({expr1})"

        expr2 = relation
        if select_part != "*":
            expr2 = f"π[{select_part}]({expr2})"
        if where_part:
            expr2 = f"σ[{where_part}]({expr2})"

        expr3 = expr1
        if "⋈" in relation or "⟕" in relation or "⟖" in relation or "⟗" in relation:
            if where_part:
                # naive pushdown to right relation
                parts = relation.strip("()").split(" ", 2)
                if len(parts) >= 3:
                    left = parts[0]
                    join = parts[1]
                    right = parts[2]
                    expr3 = f"π[{select_part}]({left} {join} σ[{where_part}]({right}))"

        expr4 = expr1
        if select_part != "*":
            expr4 = f"π[{select_part}]({relation})"

        expr5 = expr1
        if where_part and select_part != "*":
            expr5 = f"{relation}"
            expr5 = f"σ[{where_part}]({expr5})"
            expr5 = f"π[{select_part}]({expr5})"

        # Remove duplicates
        exprs = list(dict.fromkeys([expr1, expr2, expr3, expr4, expr5]))

        return exprs

    def _parse_from(self, from_part: str) -> str:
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

            return f"({left} {join_symbol}[{cond}] {right})"

        return from_part


if __name__ == "__main__":
    translator = SQLtoRelAlg()

    queries = [
        "select name from student where age > 20",
        "select name from emp join dept on emp.did = dept.id where dept.loc = 'NY'",
        "select * from emp inner join dept on emp.did = dept.id",
        "select id from a union select id from b",
        "select name from students where age > 20 and marks >80",
    ]

    for q in queries:
        print("SQL:", q)
        results = translator.translate(q)

        for i, r in enumerate(results, 1):
            print(f"RA {i}:", r)

        print()

