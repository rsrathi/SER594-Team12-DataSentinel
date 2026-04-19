import json
from pathlib import Path

import pandas as pd

def _infer_type(series: pd.Series) -> str:
    dtype = series.dtype

    if pd.api.types.is_bool_dtype(dtype):
        return "boolean"
    if pd.api.types.is_integer_dtype(dtype):
        return "integer"
    if pd.api.types.is_float_dtype(dtype):
        return "float"
    if pd.api.types.is_datetime64_any_dtype(dtype):
        return "datetime"

    if dtype == object:
        sample = series.dropna().head(50)
        if len(sample) > 0:
            try:
                pd.to_datetime(sample, infer_datetime_format=True)
                return "datetime"
            except Exception:
                pass
        return "string"

    return "string"


def read_file(file_path: str) -> pd.DataFrame:
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix in (".xls", ".xlsx", ".xlsm"):
        return pd.read_excel(file_path)
    return pd.read_csv(file_path)


def extract_schema(file_path: str) -> dict:
    df = read_file(file_path)
    row_count = len(df)
    columns = []

    for col_name in df.columns:
        series = df[col_name]
        null_count = int(series.isna().sum())
        nullable = "true" if null_count > 0 else "false"
        inferred_type = _infer_type(series)

        samples = (
            series.dropna()
            .drop_duplicates()
            .head(3)
            .astype(str)
            .tolist()
        )

        columns.append(
            {
                "name": col_name,
                "inferred_type": inferred_type,
                "nullable": nullable,
                "null_count": null_count,
                "sample_values": samples,
            }
        )

    return {"row_count": row_count, "columns": columns}
