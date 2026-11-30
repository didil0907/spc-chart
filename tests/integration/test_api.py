"""Integration tests for the FastAPI endpoints."""

from pathlib import Path

from fastapi.testclient import TestClient

from spc_chart.api import app

client = TestClient(app)
DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "spc_sample.csv"


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_predict_valid_csv():
    with DATA_PATH.open("rb") as fh:
        response = client.post(
            "/predict",
            files={"file": ("spc_sample.csv", fh, "text/csv")},
        )
    assert response.status_code == 200
    body = response.json()
    assert len(body["subgroups"]) == 10
    assert body["subgroups"][4]["xbar_alarm"] == "H"


def test_predict_rejects_invalid_csv():
    bad_csv = (
        b"subgroup_id,s1,s2,s3,s4,s5\nSG-01,30,30,30,30,30\nSG-02,30,-1,30,30,30\n"
    )
    response = client.post(
        "/predict",
        files={"file": ("bad.csv", bad_csv, "text/csv")},
    )
    assert response.status_code == 422
    assert "negative or zero" in response.json()["detail"]
