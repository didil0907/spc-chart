"""Integration tests for the spc_chart command-line interface."""

import hashlib
from pathlib import Path

import pandas as pd
from click.testing import CliRunner

from spc_chart.scripts.spc_chart_script import spc_chart_cli

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "spc_sample.csv"


def test_cli_generates_deterministic_output(tmp_path):
    out1 = tmp_path / "run1.csv"
    out2 = tmp_path / "run2.csv"

    res1 = CliRunner().invoke(
        spc_chart_cli, ["--input", str(DATA_PATH), "--output", str(out1)]
    )
    res2 = CliRunner().invoke(
        spc_chart_cli, ["--input", str(DATA_PATH), "--output", str(out2)]
    )

    assert res1.exit_code == 0, res1.output
    assert res2.exit_code == 0, res2.output

    # Repeatability check: identical bytes across repeated runs
    hash1 = hashlib.sha256(out1.read_bytes()).hexdigest()
    hash2 = hashlib.sha256(out2.read_bytes()).hexdigest()
    assert hash1 == hash2

    df = pd.read_csv(out1)
    assert len(df) == 10
    assert df.loc[df["subgroup_id"] == "SG-05", "xbar_alarm"].iloc[0] == "H"


def test_cli_reports_malformed_input_clearly(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("subgroup_id,s1,s2\nSG-01,30,31\n", encoding="utf-8")

    result = CliRunner().invoke(
        spc_chart_cli,
        ["--input", str(bad), "--output", str(tmp_path / "out.csv")],
    )

    assert result.exit_code != 0
    assert "missing required columns" in result.output
