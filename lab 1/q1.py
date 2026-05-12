from pydoc import text
import re


class SQLtoRelAlg:
    def translate(self, sql: str) -> str:
        sql = sql.strip().rstrip(";")
        sql = self._normalize(sql)
        return self._parse_query(sql)

    def _normalize(self, sql: str) -> str:
        sql = re.sub(r"\s+", " ", sql)
        return sql.upper()

    def _split_where(self, text: str):
        depth = 0
        for i in range(len(text)):
            ch = text[i]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1

            # match WHERE only at depth 0 (not inside subqueries)
            if depth == 0 and text[i : i + 7] == " WHERE ":
                return text[:i].strip(), text[i + 7 :].strip()
        return text.strip(), None

    def _parse_query(self, sql: str) -> str:
        # Handle set operations first
        for op in ["UNION", "INTERSECT", "EXCEPT"]:
            if f" {op} " in sql:
                left, right = sql.split(f" {op} ", 1)
                return f"({self._parse_query(left)}) {op} ({self._parse_query(right)})"

        select_match = re.match(r"SELECT (.+?) FROM (.+)", sql)
        if not select_match:
            raise ValueError("Invalid SQL query")

        select_part = select_match.group(1)
        rest = select_match.group(2)

        from_part, where_part = self._split_where(rest)
        # Handle nested subquery in FROM
        from_part = from_part.strip()
        if from_part.startswith("("):
            subq, alias = self._extract_subquery(from_part)
            relation = f"({self._parse_query(subq)})"
        else:
            relation = self._parse_from(from_part)

        # Apply WHERE (selection)
        if where_part:
            relation = f"σ[{where_part}]({relation})"

        # Apply SELECT (projection)
        if select_part.strip() != "*":
            relation = f"π[{select_part}]({relation})"

        return relation

    def _parse_from(self, from_part: str) -> str:
        # Handle JOIN
        join_match = re.search(r"(.+?) JOIN (.+?) ON (.+)", from_part)
        if join_match:
            left = join_match.group(1).strip()
            right = join_match.group(2).strip()
            cond = join_match.group(3).strip()
            return f"({left} ⋈[{cond}] {right})"
        return from_part

    def _extract_subquery(self, text: str):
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


# ----------------------
# Example usage & tests
# ----------------------
if __name__ == "__main__":
    translator = SQLtoRelAlg()

    queries = [
    "SELECT name FROM students WHERE age > 20;",
    "SELECT * FROM orders JOIN customers ON orders.cid = customers.id;",
    "SELECT name FROM (SELECT * FROM students WHERE age > 18) s WHERE name LIKE 'A%';",
    "SELECT name FROM students UNION SELECT name FROM alumni;",
    "SELECT name FROM (SELECT * FROM (SELECT * FROM students WHERE age > 18) t1 WHERE grade = 'A') t2 WHERE name LIKE 'A%';"
]


    for q in queries:
        print("SQL:", q)
        print("RA :", translator.translate(q))
        print()
