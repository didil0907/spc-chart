"""FastAPI HTTP interface for spc_chart."""

from __future__ import annotations

import io
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile

from spc_chart.model import compute_xbar_r, load_subgroups

app = FastAPI(title="SPC X-Bar & R Control Chart API")


@app.get("/health")
def health() -> dict[str, str]:
    """Health check endpoint used by Docker Compose."""
    return {"status": "ok"}


@app.post("/predict")
async def predict(file: UploadFile = File(...)) -> dict[str, Any]:
    """Accept a CSV upload and return X-Bar & R limits, points, and alarms."""
    raw_bytes = await file.read()
    buffer = io.BytesIO(raw_bytes)
    try:
        df = load_subgroups(buffer, source_name=file.filename or "upload.csv")
        return compute_xbar_r(df)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
