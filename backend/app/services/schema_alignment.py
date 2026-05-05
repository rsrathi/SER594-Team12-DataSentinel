"""
Compare a user-supplied expected schema to the schema inferred from an uploaded dataset.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class DtypeMismatchDetail:
    column_name: str
    expected_dtype: str
    uploaded_dtype: str
    expected_normalized: str
    uploaded_normalized: str


@dataclass
class NullableMismatchDetail:
    column_name: str
    expected_nullable: bool
    uploaded_nullable: bool


@dataclass
class SchemaCompareResult:
    aligned: bool
    duplicate_expected_names: list[str]
    missing_columns: list[str]
    extra_columns: list[str]
    dtype_mismatches: list[DtypeMismatchDetail] = field(default_factory=list)
    nullable_mismatches: list[NullableMismatchDetail] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)


_DT_TIME = re.compile(r"datetime")


def normalize_dtype(dtype: str | None) -> str | None:
    """Map pandas-ish dtype strings into broad families for semantic comparison."""
    if dtype is None:
        return None
    raw = dtype.strip().lower().replace(" ", "")
    if not raw:
        return None
    if "bool" in raw:
        return "boolean"
    if _DT_TIME.search(raw):
        return "datetime"
    if "int" in raw or raw in {"uint8", "uint16", "uint32", "uint64"}:
        return "integer"
    if any(x in raw for x in ("float", "double", "decimal")):
        return "float"
    if raw in {"object", "string", "str", "category", "varchar", "text"}:
        return "text"
    return raw


def _expected_names_in_order(columns: list) -> tuple[list[str], list[str]]:
    """Return (ordered names, duplicate names appearing more than once)."""
    names: list[str] = []
    seen: dict[str, int] = {}
    dupes: list[str] = []
    for spec in columns:
        name = spec.name.strip() if getattr(spec, "name", "") else ""
        if not name:
            continue
        names.append(name)
        seen[name] = seen.get(name, 0) + 1
        if seen[name] == 2:
            dupes.append(name)
    return names, dupes


def compare_expected_to_uploaded(
    expected_specs: list,
    uploaded_columns: list[dict],
) -> SchemaCompareResult:
    """
    *expected_specs* — objects with `.name`, optional `.dtype`, optional `.nullable`
    *uploaded_columns* — list of dicts from ingest (`name`, `dtype`, `nullable`, …)
    """
    messages: list[str] = []
    ordered_expected, dupes = _expected_names_in_order(expected_specs)
    if dupes:
        for d in sorted(set(dupes)):
            messages.append(
                f"Your expected schema lists the column `{d}` more than once — only one definition per column is allowed.",
            )

    expected_unique = list(dict.fromkeys(ordered_expected))
    uploaded_map = {col["name"]: col for col in uploaded_columns}

    uploaded_names = list(uploaded_map.keys())
    missing = [n for n in expected_unique if n not in uploaded_map]
    extras = sorted(
        [n for n in uploaded_names if n not in set(expected_unique)],
        key=str.lower,
    )

    for col in missing:
        messages.append(
            f"Missing column `{col}`: it is listed in your expected schema but no column with this exact name exists in the uploaded file.",
        )

    if extras:
        for col in extras:
            messages.append(
                f"Extra column `{col}`: the uploaded file contains this column but it is not listed in your expected schema.",
            )

    dtype_mismatches: list[DtypeMismatchDetail] = []
    nullable_mismatches: list[NullableMismatchDetail] = []
    expected_by_name = {spec.name.strip(): spec for spec in reversed(expected_specs)}

    _order_idx = {n: i for i, n in enumerate(ordered_expected)}
    intersect = sorted(set(uploaded_names) & set(expected_unique), key=lambda n: _order_idx.get(n, 999))

    for col_name in intersect:
        spec = expected_by_name.get(col_name)
        if not spec:
            continue
        uploaded_col = uploaded_map[col_name]
        uploaded_dtype = uploaded_col.get("dtype")
        uploaded_nullable = bool(uploaded_col.get("nullable"))

        if getattr(spec, "dtype", None) not in (None, ""):
            en = normalize_dtype(spec.dtype)
            un = normalize_dtype(str(uploaded_dtype) if uploaded_dtype is not None else None)
            if en and un:
                types_match = en == un
            else:
                types_match = str(spec.dtype).strip().lower() == str(uploaded_dtype or "").strip().lower()
            if not types_match:
                detail = DtypeMismatchDetail(
                    column_name=col_name,
                    expected_dtype=str(spec.dtype),
                    uploaded_dtype=str(uploaded_dtype),
                    expected_normalized=en or str(spec.dtype).strip().lower(),
                    uploaded_normalized=un or str(uploaded_dtype or "").strip().lower(),
                )
                dtype_mismatches.append(detail)
                messages.append(
                    f"Type mismatch on `{col_name}`: expected `{spec.dtype}` "
                    f"({detail.expected_normalized}); file has `{uploaded_dtype}` ({detail.uploaded_normalized}).",
                )

        if getattr(spec, "nullable", None) is not None:
            expected_nullable = bool(spec.nullable)
            if expected_nullable != uploaded_nullable:
                nullable_mismatches.append(
                    NullableMismatchDetail(
                        column_name=col_name,
                        expected_nullable=expected_nullable,
                        uploaded_nullable=uploaded_nullable,
                    )
                )
                exp_word = "allow NULL values" if expected_nullable else "not permit NULL values"
                got_word = "contains NULLs" if uploaded_nullable else "has no NULLs in the sampled data"
                messages.append(
                    f"Nullable mismatch on `{col_name}`: expected schema expects the column to {exp_word}; "
                    f"uploaded data {got_word} (nullability inferred from the file sample).",
                )

    aligned = (
        not dupes
        and not missing
        and not extras
        and not dtype_mismatches
        and not nullable_mismatches
    )

    if aligned:
        messages = [
            "The uploaded schema matches your expected schema: column names align, "
            "and dtypes/nullable constraints you specified agree with the file.",
        ]

    return SchemaCompareResult(
        aligned=aligned,
        duplicate_expected_names=sorted(set(dupes)),
        missing_columns=missing,
        extra_columns=extras,
        dtype_mismatches=dtype_mismatches,
        nullable_mismatches=nullable_mismatches,
        messages=messages,
    )
