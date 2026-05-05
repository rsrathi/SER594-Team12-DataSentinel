from collections.abc import Iterable
from pathlib import Path
import re

import duckdb

from app.services.ingestion import load_dataframe


_BACKTICK_IDENTIFIER_RE = re.compile(r"`([^`]+)`")


def quote_identifier(identifier: str) -> str:
    """Quote a DuckDB identifier such as a CSV column name."""
    return f'"{identifier.replace(chr(34), chr(34) * 2)}"'


def quote_literal(value: str) -> str:
    """Quote a SQL string literal."""
    return f"'{value.replace(chr(39), chr(39) * 2)}'"


_TABLE_REF_RE = re.compile(
    r'(?i)\b(FROM|JOIN)\s+(["\[]?[\w.]+["\]]?)',
)


def _force_table_name_to_df(sql: str) -> str:
    """Replace every FROM/JOIN table reference that is not 'df' with 'df'."""
    def _replace(match: re.Match) -> str:
        keyword = match.group(1)
        table = match.group(2).strip('"[]')
        if table.upper() == "DF":
            return match.group(0)
        return f"{keyword} df"

    return _TABLE_REF_RE.sub(_replace, sql)


def normalize_sql_for_duckdb(sql: str, columns: Iterable[str] | None = None) -> str:
    """Convert common LLM SQL dialect choices into DuckDB-compatible SQL."""
    normalized = _BACKTICK_IDENTIFIER_RE.sub(lambda match: quote_identifier(match.group(1)), sql)
    normalized = _force_table_name_to_df(normalized)

    if columns is None:
        return normalized

    for column in sorted(columns, key=len, reverse=True):
        if column.isidentifier():
            continue
        pattern = re.compile(rf"(?<![\"'`\w]){re.escape(column)}(?![\"'`\w])")
        normalized = pattern.sub(quote_identifier(column), normalized)

    return normalized


def execute_sql(file_path: str, sql: str) -> list[dict]:
    """Run SQL against the uploaded dataset. Table name in SQL must be 'df'."""
    df = load_dataframe(Path(file_path))  # noqa: F841 - referenced by DuckDB via local scope
    sql = normalize_sql_for_duckdb(sql, df.columns)
    conn = duckdb.connect()
    result = conn.execute(sql).fetchdf()
    conn.close()
    return result.head(100).to_dict(orient="records")
