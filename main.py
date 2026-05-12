"""
Tiny SQL SELECT -> Relational Algebra (RA) converter.

Supported (subset) grammar:
  SELECT <cols> FROM <table [AS alias]>, ... [WHERE <pred> [AND <pred>] ...]

Output form:
  π_{...}( σ_{...}( R1 × R2 × ... ) )

Notes:
  - This is a teaching/demo utility, not a full SQL parser.
  - It intentionally ignores JOIN, GROUP BY, ORDER BY, subqueries, etc.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence, Tuple


class SqlToRaError(ValueError):
    pass


@dataclass(frozen=True)
class RASymbols:
    proj: str
    sel: str
    ren: str
    and_op: str
    times: str


GREEK_SYMBOLS = RASymbols(
    proj="π",
    sel="σ",
    ren="ρ",
    and_op=" ∧ ",
    times=" × ",
)

ASCII_SYMBOLS = RASymbols(
    proj="pi",
    sel="sigma",
    ren="rho",
    and_op=" AND ",
    times=" X ",
)


@dataclass(frozen=True)
class FromItem:
    table: str
    alias: Optional[str] = None

    def to_ra(self, symbols: RASymbols) -> str:
        if self.alias and self.alias != self.table:
            # ρ_alias(Relation)  (rename)
            return f"{symbols.ren}_{self.alias}({self.table})"
        return self.table


def _strip_trailing_semicolon(sql: str) -> str:
    sql = sql.strip()
    return sql[:-1].strip() if sql.endswith(";") else sql


def _split_top_level(text: str, sep: str) -> List[str]:
    """
    Split `text` on `sep`, ignoring separators inside:
      - single/double quotes
      - parentheses nesting
    """
    parts: List[str] = []
    buf: List[str] = []
    depth = 0
    in_single = False
    in_double = False

    i = 0
    while i < len(text):
        ch = text[i]

        if ch == "'" and not in_double:
            in_single = not in_single
            buf.append(ch)
            i += 1
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            buf.append(ch)
            i += 1
            continue

        if not in_single and not in_double:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)

            if ch == sep and depth == 0:
                part = "".join(buf).strip()
                if part:
                    parts.append(part)
                buf.clear()
                i += 1
                continue

        buf.append(ch)
        i += 1

    last = "".join(buf).strip()
    if last:
        parts.append(last)
    return parts


def _split_and_top_level(where: str) -> List[str]:
    """
    Split WHERE clause on AND (case-insensitive) at top level.
    Very small helper; does not implement full boolean precedence.
    """
    tokens: List[str] = []
    buf: List[str] = []
    depth = 0
    in_single = False
    in_double = False

    i = 0
    while i < len(where):
        ch = where[i]

        if ch == "'" and not in_double:
            in_single = not in_single
            buf.append(ch)
            i += 1
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            buf.append(ch)
            i += 1
            continue

        if not in_single and not in_double:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth = max(0, depth - 1)

            if depth == 0 and where[i : i + 3].lower() == "and":
                before = where[i - 1] if i > 0 else " "
                after = where[i + 3] if i + 3 < len(where) else " "
                # crude word-boundary check
                if before.isspace() and after.isspace():
                    part = "".join(buf).strip()
                    if part:
                        tokens.append(part)
                    buf.clear()
                    i += 3
                    continue

        buf.append(ch)
        i += 1

    last = "".join(buf).strip()
    if last:
        tokens.append(last)
    return tokens


def _parse_from_item(item: str) -> FromItem:
    """
    Parse:
      - T
      - T a
      - T AS a
    """
    toks = item.split()
    if len(toks) == 1:
        return FromItem(table=toks[0], alias=None)
    if len(toks) == 2:
        return FromItem(table=toks[0], alias=toks[1])
    if len(toks) == 3 and toks[1].lower() == "as":
        return FromItem(table=toks[0], alias=toks[2])
    raise SqlToRaError(f"Unsupported FROM item: {item!r}")


def _wrap_if_needed(expr: str) -> str:
    return f"({expr})" if " × " in expr or " X " in expr else expr


def sql_select_to_ra(sql: str, *, symbols: RASymbols = GREEK_SYMBOLS) -> str:
    """
    Convert a *single* SQL SELECT statement (subset) into RA notation.
    """
    sql = _strip_trailing_semicolon(sql)

    # Keep this regex strict and readable; we only support a very small subset.
    match = re.match(
        r"(?is)^\s*select\s+(?P<select>.+?)\s+from\s+(?P<from>.+?)(?:\s+where\s+(?P<where>.+))?\s*$",
        sql,
    )
    if not match:
        raise SqlToRaError(
            "Only supports: SELECT <cols> FROM <tables> [WHERE <pred> AND <pred> ...]"
        )

    select_part = match.group("select").strip()
    from_part = match.group("from").strip()
    where_part = (match.group("where") or "").strip()

    cols = _split_top_level(select_part, ",")
    if not cols:
        raise SqlToRaError("SELECT list is empty.")

    from_items_raw = _split_top_level(from_part, ",")
    if not from_items_raw:
        raise SqlToRaError("FROM clause is empty.")

    from_items = [_parse_from_item(item) for item in from_items_raw]
    relations = [it.to_ra(symbols) for it in from_items]
    base = symbols.times.join(relations)
    base = _wrap_if_needed(base)

    if where_part:
        predicates = _split_and_top_level(where_part)
        if not predicates:
            raise SqlToRaError("WHERE clause is present but no predicates were found.")
        condition = symbols.and_op.join(predicates)
        base = f"{symbols.sel}_{{{condition}}}({base})"

    projection = ", ".join(cols)
    return f"{symbols.proj}_{{{projection}}}({base})"


def _choose_symbols(*, force_ascii: bool) -> RASymbols:
    if force_ascii:
        return ASCII_SYMBOLS
    encoding = sys.stdout.encoding or "utf-8"
    sample = f"{GREEK_SYMBOLS.proj}{GREEK_SYMBOLS.sel}{GREEK_SYMBOLS.ren}{GREEK_SYMBOLS.and_op}{GREEK_SYMBOLS.times}"
    try:
        sample.encode(encoding)
        return GREEK_SYMBOLS
    except Exception:
        return ASCII_SYMBOLS


def _read_sql_from_argv_or_stdin(argv: Sequence[str]) -> str:
    if len(argv) >= 2:
        return " ".join(argv[1:]).strip()
    return sys.stdin.read().strip()


def main(argv: Sequence[str]) -> int:
    argv = list(argv)
    force_ascii = False
    if "--ascii" in argv:
        force_ascii = True
        argv = [a for a in argv if a != "--ascii"]

    sql = _read_sql_from_argv_or_stdin(argv)
    if not sql:
        print("Usage: python main.py [--ascii] \"SELECT ... FROM ... [WHERE ...]\"")
        print("  (or pipe SQL on stdin)")
        return 2

    try:
        symbols = _choose_symbols(force_ascii=force_ascii)
        print(sql_select_to_ra(sql, symbols=symbols))
        return 0
    except SqlToRaError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
