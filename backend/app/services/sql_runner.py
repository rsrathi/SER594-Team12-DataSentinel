from pathlib import Path
import sqlite3

import pandas as pd

from app.services.schema_extractor import read_file


def execute_sql(file_path: str, sql: str) -> list[dict]:
    """Run SQL against the uploaded dataset. Table name in SQL must be 'df'."""
    df = read_file(Path(file_path))
    conn = sqlite3.connect(":memory:")
    try:
        df.to_sql("df", conn, index=False, if_exists="replace")
        result = pd.read_sql_query(sql, conn)
        return result.head(100).to_dict(orient="records")
    finally:
        conn.close()
