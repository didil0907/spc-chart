"""Unit tests for X-Bar & R calculations and input validation."""

from pathlib import Path

import pytest

from spc_chart.model import compute_xbar_r, load_subgroups

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "spc_sample.csv"


@pytest.fixture
def sample_subgroups():
    return load_subgroups(DATA_PATH)


def test_control_limits_and_alarms_are_pinned(sample_subgroups):
    result = compute_xbar_r(sample_subgroups)
    limits = result["limits"]

    # Derived decimals compared within declared 1e-9 tolerance
    assert limits["x_double_bar"] == pytest.approx(30.0, rel=1e-9, abs=1e-9)
    assert limits["r_bar"] == pytest.approx(3.2, rel=1e-9, abs=1e-9)
    assert limits["ucl_xbar"] == pytest.approx(31.8464, rel=1e-9, abs=1e-9)
    assert limits["lcl_xbar"] == pytest.approx(28.1536, rel=1e-9, abs=1e-9)
    assert limits["ucl_r"] == pytest.approx(6.7648, rel=1e-9, abs=1e-9)
    assert limits["lcl_r"] == pytest.approx(0.0, rel=1e-9, abs=1e-9)

    # Identifiers and alarms compared exactly
    alarms = {
        row["subgroup_id"]: (row["xbar_alarm"], row["r_alarm"])
        for row in result["subgroups"]
    }
    assert alarms["SG-01"] == ("OK", "OK")
    assert alarms["SG-05"] == ("H", "OK")
    assert alarms["SG-07"] == ("L", "OK")
    assert alarms["SG-09"] == ("OK", "H")


def test_negative_measurement_is_rejected(tmp_path):
    bad = tmp_path / "negative.csv"
    bad.write_text(
        "subgroup_id,s1,s2,s3,s4,s5\n" "SG-01,30,31,29,30,30\n" "SG-02,30,-5,29,30,30\n"
    )
    with pytest.raises(ValueError, match="negative or zero"):
        load_subgroups(bad)


def test_missing_value_is_rejected(tmp_path):
    bad = tmp_path / "missing.csv"
    bad.write_text(
        "subgroup_id,s1,s2,s3,s4,s5\n" "SG-01,30,31,29,30,30\n" "SG-02,30,,29,30,30\n"
    )
    with pytest.raises(ValueError, match="missing or non-numeric"):
        load_subgroups(bad)


def test_missing_column_is_rejected(tmp_path):
    bad = tmp_path / "bad_cols.csv"
    bad.write_text(
        "subgroup_id,s1,s2,s3,s4\n" "SG-01,30,31,29,30\n" "SG-02,30,31,29,30\n"
    )
    with pytest.raises(ValueError, match="missing required columns"):
        load_subgroups(bad)


def test_single_subgroup_is_rejected(tmp_path):
    bad = tmp_path / "too_short.csv"
    bad.write_text("subgroup_id,s1,s2,s3,s4,s5\n" "SG-01,30,31,29,30,30\n")
    with pytest.raises(ValueError, match="at least 2 subgroups"):
        load_subgroups(bad)
