"""missing_audit: find and explain missing-value problems in a pandas DataFrame.

Detects:
  - real missing values (None, float NaN, pd.NA, NaT) and which kinds coexist in a column
  - disguised missing values (empty strings, "N/A", "null", sentinels like -999)
  - risks that follow from the column's dtype (e.g. NaN in an int-like column
    forces float conversion; None vs NaN mixes in object columns)

Also provides safe_mean, which forces an explicit choice about missing values.
"""
from __future__ import annotations

import math
from typing import Literal

import pandas as pd

DISGUISED_STRINGS = {"", " ", "na", "n/a", "nan", "null", "none", "nil", "missing", "-", "?"}
SENTINEL_NUMBERS = {-1, -9, -99, -999, -9999, 9999, 99999}


def _kinds_present(series: pd.Series) -> set[str]:
    """Which *kinds* of real missing value appear in this column."""
    kinds = set()
    for v in series:
        if v is None:
            kinds.add("None")
        elif v is pd.NA:
            kinds.add("pd.NA")
        elif v is pd.NaT:
            kinds.add("NaT")
        elif isinstance(v, float) and math.isnan(v):
            kinds.add("NaN")
    return kinds


def _disguised(series: pd.Series) -> dict:
    """Values that look like data but probably mean 'missing'."""
    found: dict = {}
    if series.dtype == object or pd.api.types.is_string_dtype(series):
        s = series.dropna()
        s = s[s.map(lambda v: isinstance(v, str))]
        hits = s[s.str.strip().str.lower().isin(DISGUISED_STRINGS)]
        if len(hits):
            found.update({k: int(c) for k, c in hits.value_counts().items()})
    elif pd.api.types.is_numeric_dtype(series):
        s = series.dropna()
        hits = s[s.isin(SENTINEL_NUMBERS)]
        # only flag if it is suspicious: sentinel appears but is far from the rest
        if len(hits) and len(s) > len(hits):
            rest = s[~s.isin(SENTINEL_NUMBERS)]
            for val, c in hits.value_counts().items():
                if val < rest.min() or val > rest.max():
                    found[val] = int(c)
    return found


def audit(df: pd.DataFrame) -> pd.DataFrame:
    """Return one row per column describing its missing-value situation."""
    rows = []
    n = len(df)
    for col in df.columns:
        s = df[col]
        n_missing = int(s.isna().sum())
        kinds = _kinds_present(s) if n_missing else set()
        disguised = _disguised(s)
        notes = []

        if len(kinds) > 1:
            notes.append(f"mixed missing kinds {sorted(kinds)}: they compare and propagate differently")
        if "NaN" in kinds and pd.api.types.is_float_dtype(s):
            notes.append("NaN != NaN, so `== np.nan` filters match nothing; use .isna()")
        if disguised:
            notes.append("disguised missing values are NOT counted as missing and will skew stats")
        if n_missing and pd.api.types.is_float_dtype(s) and (s.dropna() % 1 == 0).all():
            notes.append("looks like integers stored as float because of NaN; consider Int64 (nullable)")
        if n_missing == n:
            notes.append("column is entirely missing")

        rows.append(
            {
                "column": col,
                "dtype": str(s.dtype),
                "missing": n_missing,
                "pct_missing": round(100 * n_missing / n, 1) if n else 0.0,
                "kinds": ", ".join(sorted(kinds)) or "-",
                "disguised": disguised or "-",
                "notes": "; ".join(notes) or "-",
            }
        )
    return pd.DataFrame(rows)


def safe_mean(
    values,
    missing: Literal["propagate", "skip", "raise"],
) -> float:
    """Mean with a mandatory, explicit policy for missing values.

    propagate: return NaN if anything is missing (SQL/R-like behavior)
    skip:      ignore missing values (pandas default)
    raise:     fail loudly if anything is missing
    """
    s = pd.Series(values, dtype="float64")
    if s.isna().any():
        if missing == "raise":
            raise ValueError(f"{int(s.isna().sum())} missing value(s) in input")
        if missing == "propagate":
            return float("nan")
    elif missing not in ("propagate", "skip", "raise"):
        raise ValueError(f"unknown policy: {missing!r}")
    return float(s.mean(skipna=True))


if __name__ == "__main__":
    import numpy as np

    demo = pd.DataFrame(
        {
            "age": [25, np.nan, 31, -999, 40],
            "city": ["Lagos", "N/A", None, "Abuja", ""],
            "score": [1.0, None, np.nan, 3.0, 4.0],
            "joined": pd.to_datetime(["2024-01-01", None, "2024-03-01", None, "2024-05-01"]),
        }
    )
    with pd.option_context("display.max_colwidth", 90, "display.width", 200):
        print(audit(demo).to_string(index=False))
    print()
    print("skip     :", safe_mean([1, None, 3], missing="skip"))
    print("propagate:", safe_mean([1, None, 3], missing="propagate"))
    try:
        safe_mean([1, None, 3], missing="raise")
    except ValueError as e:
        print("raise    :", e)
