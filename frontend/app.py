"""Streamlit frontend for X-Bar & R Control Chart visualization."""

from __future__ import annotations

import os

import matplotlib
import pandas as pd
import requests
import streamlit as st

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="SPC X-Bar & R Chart", layout="wide")
st.title("SPC X-Bar & R Control Chart")
st.caption(f"Connected backend: `{BACKEND_URL}`")

uploaded = st.file_uploader(
    "Upload subgroup CSV (columns: subgroup_id, s1, s2, s3, s4, s5)",
    type=["csv"],
)


def highlight_alarm(val: str) -> str:
    if val == "H":
        return "background-color: #d93025; color: white; font-weight: bold;"
    if val == "L":
        return "background-color: #1a73e8; color: white; font-weight: bold;"
    return ""


def plot_xbar_r(df: pd.DataFrame, limits: dict[str, float]):
    x_pos = range(len(df))
    labels = df["subgroup_id"].tolist()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)

    # --- Top Chart: X-Bar (Mean) ---
    ax1.plot(x_pos, df["mean"], color="#222222", linewidth=1.5, zorder=2)
    xbar_colors = [
        "#d93025" if a == "H" else "#1a73e8" if a == "L" else "#188038"
        for a in df["xbar_alarm"]
    ]
    ax1.scatter(x_pos, df["mean"], c=xbar_colors, s=65, zorder=3)
    ax1.axhline(limits["ucl_xbar"], color="#d93025", linestyle="-", linewidth=1.5)
    ax1.axhline(limits["x_double_bar"], color="#188038", linestyle="-", linewidth=1.5)
    ax1.axhline(limits["lcl_xbar"], color="#1a73e8", linestyle="-", linewidth=1.5)

    right_x = len(df) - 0.65
    ax1.text(
        right_x,
        limits["ucl_xbar"],
        f" UCL={limits['ucl_xbar']:.2f}",
        color="#d93025",
        va="bottom",
        fontsize=9,
    )
    ax1.text(
        right_x,
        limits["x_double_bar"],
        f" XBAR={limits['x_double_bar']:.2f}",
        color="#188038",
        va="bottom",
        fontsize=9,
    )
    ax1.text(
        right_x,
        limits["lcl_xbar"],
        f" LCL={limits['lcl_xbar']:.2f}",
        color="#1a73e8",
        va="top",
        fontsize=9,
    )
    ax1.set_ylabel("MEAN (X-Bar)")
    ax1.set_title("X-Bar Chart (Subgroup Mean)")
    ax1.grid(True, linestyle="--", alpha=0.4)

    # --- Bottom Chart: Range (R) ---
    ax2.plot(x_pos, df["range"], color="#222222", linewidth=1.5, zorder=2)
    r_colors = ["#d93025" if a == "H" else "#188038" for a in df["r_alarm"]]
    ax2.scatter(x_pos, df["range"], c=r_colors, s=65, zorder=3)
    ax2.axhline(limits["ucl_r"], color="#d93025", linestyle="-", linewidth=1.5)
    ax2.axhline(limits["r_bar"], color="#188038", linestyle="-", linewidth=1.5)
    ax2.axhline(limits["lcl_r"], color="#1a73e8", linestyle="-", linewidth=1.5)

    ax2.text(
        right_x,
        limits["ucl_r"],
        f" UCL={limits['ucl_r']:.2f}",
        color="#d93025",
        va="bottom",
        fontsize=9,
    )
    ax2.text(
        right_x,
        limits["r_bar"],
        f" RBAR={limits['r_bar']:.2f}",
        color="#188038",
        va="bottom",
        fontsize=9,
    )
    ax2.text(
        right_x,
        limits["lcl_r"],
        f" LCL={limits['lcl_r']:.2f}",
        color="#1a73e8",
        va="bottom",
        fontsize=9,
    )
    ax2.set_ylabel("RANGE (R)")
    ax2.set_xlabel("Subgroup ID")
    ax2.set_title("R Chart (Subgroup Range)")
    ax2.set_xticks(list(x_pos))
    ax2.set_xticklabels(labels)
    ax2.grid(True, linestyle="--", alpha=0.4)

    fig.tight_layout()
    return fig


if uploaded is not None:
    try:
        resp = requests.post(
            f"{BACKEND_URL}/predict",
            files={"file": (uploaded.name, uploaded.getvalue(), "text/csv")},
            timeout=10,
        )
    except requests.RequestException as exc:
        st.error(f"Could not connect to backend at {BACKEND_URL}: {exc}")
        st.stop()

    if resp.status_code != 200:
        detail = (
            resp.json().get("detail", resp.text)
            if resp.headers.get("content-type", "").startswith("application/json")
            else resp.text
        )
        st.error(f"Invalid input rejected (HTTP {resp.status_code}): {detail}")
        st.stop()

    payload = resp.json()
    limits = payload["limits"]
    df_res = pd.DataFrame(payload["subgroups"])

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("X-Double-Bar (CL)", f"{limits['x_double_bar']:.4f}")
    c2.metric(
        "UCL / LCL (X-Bar)", f"{limits['ucl_xbar']:.2f} / {limits['lcl_xbar']:.2f}"
    )
    c3.metric("R-Bar (CL)", f"{limits['r_bar']:.4f}")
    alarm_total = int(
        (df_res["xbar_alarm"] != "OK").sum() + (df_res["r_alarm"] != "OK").sum()
    )
    c4.metric("Total Alarms", alarm_total)

    st.subheader("Subgroup Summary Table")
    styled = df_res.style.format(
        {"mean": "{:.2f}", "range": "{:.2f}", "sum": "{:.2f}"}
    ).map(highlight_alarm, subset=["xbar_alarm", "r_alarm"])
    st.dataframe(styled, use_container_width=True)

    st.subheader("X-Bar & R Control Charts")
    fig = plot_xbar_r(df_res, limits)
    st.pyplot(fig)
