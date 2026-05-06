from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd


def _is_null(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def analyze_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Analyze result rows and return lightweight anomaly signals."""
    if not rows:
        return {
            "anomaly_count": 0,
            "flagged_columns": [],
            "anomaly_summary": "No rows returned; anomaly detection skipped.",
            "anomaly_details": [],
        }

    df = pd.DataFrame(rows)
    total_rows = len(df)
    details: list[dict[str, Any]] = []
    flagged_columns: set[str] = set()

    # Rule 1: duplicate rows in query output.
    serialized = [tuple(row.get(col) for col in df.columns) for row in rows]
    counts = Counter(serialized)
    dupe_rows = [(list(key), freq) for key, freq in counts.items() if freq > 1]
    duplicate_count = sum(freq - 1 for _, freq in dupe_rows)
    if duplicate_count > 0:
        sample = dupe_rows[0]
        sample_preview = dict(zip(df.columns, sample[0]))
        details.append(
            {
                "type": "duplicate_rows",
                "column": None,
                "message": (
                    f"Detected {duplicate_count} duplicate row(s). "
                    f"Example duplicate: {sample_preview}"
                ),
                "affected_rows": duplicate_count,
                "example_values": [sample_preview],
            }
        )

    # Rule 2: high null ratio in a column.
    for column in df.columns:
        null_count = int(df[column].apply(_is_null).sum())
        null_ratio = null_count / total_rows
        if null_count > 0 and null_ratio >= 0.30:
            non_null_samples = [
                v for v in df[column].tolist() if not _is_null(v)
            ][:3]
            flagged_columns.add(str(column))
            details.append(
                {
                    "type": "high_null_ratio",
                    "column": str(column),
                    "message": (
                        f"Column '{column}': {null_count}/{total_rows} null-like values "
                        f"({null_ratio:.0%}). Non-null sample: {non_null_samples}"
                    ),
                    "affected_rows": null_count,
                    "example_values": non_null_samples,
                }
            )

    # Rule 3: numeric outliers using IQR fences.
    for column in df.columns:
        series = pd.to_numeric(df[column], errors="coerce").dropna()
        if len(series) < 4:
            continue
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        outlier_mask = (series < lower) | (series > upper)
        outlier_values = series[outlier_mask].tolist()
        outlier_count = len(outlier_values)
        if outlier_count > 0:
            flagged_columns.add(str(column))
            sample_vals = [round(v, 4) for v in outlier_values[:5]]
            details.append(
                {
                    "type": "numeric_outlier",
                    "column": str(column),
                    "message": (
                        f"Column '{column}': {outlier_count} outlier value(s) outside "
                        f"IQR fences [{round(lower, 2)}, {round(upper, 2)}]. "
                        f"Outlier values: {sample_vals}"
                    ),
                    "affected_rows": outlier_count,
                    "example_values": sample_vals,
                }
            )

    if not details:
        summary = "No anomalies detected in query results."
    else:
        summary = f"Detected {len(details)} anomaly signal(s) across query results."

    return {
        "anomaly_count": len(details),
        "flagged_columns": sorted(flagged_columns),
        "anomaly_summary": summary,
        "anomaly_details": details,
    }