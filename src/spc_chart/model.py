"""Core X-Bar & R Statistical Process Control (SPC) calculations."""

from __future__ import annotations

from pathlib import Path
from typing import IO, Any

import pandas as pd

SAMPLE_COLUMNS = ["s1", "s2", "s3", "s4", "s5"]
REQUIRED_COLUMNS = ["subgroup_id", *SAMPLE_COLUMNS]

# Standard SPC control chart constants for subgroup size n = 5
A2_N5 = 0.577
D3_N5 = 0.0
D4_N5 = 2.114


def load_subgroups(
    source: str | Path | IO[bytes] | IO[str],
    source_name: str | None = None,
) -> pd.DataFrame:
    """Load and validate subgroup measurement CSV data."""
    label = source_name or str(source)
    try:
        df = pd.read_csv(source)
    except Exception as exc:
        raise ValueError(f"{label}: failed to parse CSV ({exc})") from exc

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(
            f"{label}: missing required columns: {', '.join(missing_cols)}"
        )

    if len(df) < 2:
        raise ValueError(
            f"{label}: at least 2 subgroups are required to compute control limits"
        )

    if (
        df["subgroup_id"].isna().any()
        or (df["subgroup_id"].astype(str).str.strip() == "").any()
    ):
        raise ValueError(f"{label}: subgroup_id contains missing or empty values")

    numeric = df[SAMPLE_COLUMNS].apply(pd.to_numeric, errors="coerce")
    if numeric.isna().any().any():
        raise ValueError(
            f"{label}: measurements contain missing or non-numeric values "
            "(missing does not mean zero)"
        )

    if (numeric <= 0).any().any():
        raise ValueError(f"{label}: measurements contain negative or zero values")

    cleaned = pd.DataFrame({"subgroup_id": df["subgroup_id"].astype(str).str.strip()})
    for col in SAMPLE_COLUMNS:
        cleaned[col] = numeric[col].astype(float)
    return cleaned


def _build_subgroup_records(
    df: pd.DataFrame,
    means: pd.Series,
    ranges: pd.Series,
    sums: pd.Series,
    limits: dict[str, float],
) -> list[dict[str, Any]]:
    """Build per-subgroup summary records with X-Bar and R alarm flags."""
    records: list[dict[str, Any]] = []
    for idx, subgroup_id in enumerate(df["subgroup_id"]):
        mean_val = float(means.iloc[idx])
        range_val = float(ranges.iloc[idx])

        if mean_val > limits["ucl_xbar"]:
            xbar_alarm = "H"
        elif mean_val < limits["lcl_xbar"]:
            xbar_alarm = "L"
        else:
            xbar_alarm = "OK"

        records.append(
            {
                "subgroup_id": str(subgroup_id),
                "mean": mean_val,
                "range": range_val,
                "sum": float(sums.iloc[idx]),
                "xbar_alarm": xbar_alarm,
                "r_alarm": "H" if range_val > limits["ucl_r"] else "OK",
            }
        )
    return records


def compute_xbar_r(df: pd.DataFrame) -> dict[str, Any]:
    """Compute X-Bar and R statistics, control limits, and alarm flags."""
    values = df[SAMPLE_COLUMNS]
    means = values.mean(axis=1)
    ranges = values.max(axis=1) - values.min(axis=1)
    sums = values.sum(axis=1)

    x_double_bar = float(means.mean())
    r_bar = float(ranges.mean())
    limits = {
        "x_double_bar": x_double_bar,
        "r_bar": r_bar,
        "ucl_xbar": x_double_bar + A2_N5 * r_bar,
        "lcl_xbar": x_double_bar - A2_N5 * r_bar,
        "ucl_r": D4_N5 * r_bar,
        "lcl_r": D3_N5 * r_bar,
    }

    return {
        "limits": limits,
        "subgroups": _build_subgroup_records(df, means, ranges, sums, limits),
    }


def result_to_dataframe(result: dict[str, Any]) -> pd.DataFrame:
    """Flatten X-Bar & R results into a deterministic DataFrame for CSV export."""
    limits = result["limits"]
    rows = [
        {
            "subgroup_id": item["subgroup_id"],
            "mean": item["mean"],
            "range": item["range"],
            "sum": item["sum"],
            "xbar_alarm": item["xbar_alarm"],
            "r_alarm": item["r_alarm"],
            "ucl_xbar": limits["ucl_xbar"],
            "x_double_bar": limits["x_double_bar"],
            "lcl_xbar": limits["lcl_xbar"],
            "ucl_r": limits["ucl_r"],
            "r_bar": limits["r_bar"],
            "lcl_r": limits["lcl_r"],
        }
        for item in result["subgroups"]
    ]
    return pd.DataFrame(rows)
