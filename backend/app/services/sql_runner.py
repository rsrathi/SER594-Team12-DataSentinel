from pathlib import Path

import duckdb

from app.services.ingestion import load_dataframe


def execute_sql(file_path: str, sql: str) -> list[dict]:
    """Run SQL against the uploaded dataset. Table name in SQL must be 'df'."""
    df = load_dataframe(Path(file_path))  # noqa: F841 — referenced by DuckDB via local scope
    conn = duckdb.connect()
    result = conn.execute(sql).fetchdf()
    conn.close()
    return result.head(100).to_dict(orient="records")
