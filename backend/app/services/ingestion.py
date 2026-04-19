import json
import os
import uuid
from pathlib import Path

import pandas as pd

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "/data/uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def save_upload(file_bytes: bytes, original_filename: str) -> Path:
    suffix = Path(original_filename).suffix.lower()
    unique_name = f"{uuid.uuid4().hex}{suffix}"
    dest = UPLOAD_DIR / unique_name
    dest.write_bytes(file_bytes)
    return dest


def load_dataframe(file_path: Path) -> pd.DataFrame:
    suffix = file_path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(file_path)
    elif suffix in (".xlsx", ".xls"):
        return pd.read_excel(file_path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")


def extract_schema(df: pd.DataFrame) -> list[dict]:
    schema = []
    for col in df.columns:
        sample = df[col].dropna().head(3).astype(str).tolist()
        schema.append(
            {
                "name": col,
                "dtype": str(df[col].dtype),
                "nullable": bool(df[col].isnull().any()),
                "sample_values": sample,
            }
        )
    return schema


def schema_to_text(filename: str, schema: list[dict]) -> str:
    """Convert schema to text block for RAG indexing."""
    lines = [f"Dataset: {filename}", "Columns:"]
    for col in schema:
        nullable_str = "nullable" if col["nullable"] else "not nullable"
        samples = ", ".join(col["sample_values"]) if col["sample_values"] else "no samples"
        lines.append(f"  - {col['name']} ({col['dtype']}, {nullable_str}) — sample: [{samples}]")
    return "\n".join(lines)
