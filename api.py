"""FastAPI backend serving Sarkari Saathi retrieval, eligibility, eval, and TypeScript UI."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from core import REPORTS_DIR, filter_eligible_schemes, load_records, rank_records

app = FastAPI(title="Sarkari Saathi · Sahayak-HI API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

RECORDS, HAS_ADAPTED, EVAL_SUMMARY = load_records()


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "total_schemes": len(RECORDS),
        "hindi_coverage": sum(1 for r in RECORDS if r["hi_completion_after"]),
        "has_adapted": HAS_ADAPTED,
    }


@app.get("/api/schemes")
def list_schemes() -> list[dict]:
    return RECORDS


@app.get("/api/search")
def search_schemes(
    q: str = Query(..., min_length=1),
    state: str = "All",
    category: str = "All",
    top_k: int = 6,
) -> dict:
    matches = rank_records(RECORDS, q, state, category, top_k=top_k)
    return {
        "query": q,
        "count": len(matches),
        "results": [{"score": round(score, 2), **rec} for score, rec in matches],
    }


@app.get("/api/eligibility")
def eligibility(
    state: str = "All",
    profile: str = "सभी (All Citizens)",
    bpl_only: bool = False,
    disability_only: bool = False,
    women_only: bool = False,
) -> dict:
    matched = filter_eligible_schemes(
        RECORDS,
        user_state=state,
        profile=profile,
        bpl_only=bpl_only,
        disability_only=disability_only,
        women_only=women_only,
    )
    return {"count": len(matched), "results": matched}


@app.get("/api/eval")
def evaluation() -> dict:
    track_b = json.loads((REPORTS_DIR / "eval" / "track_b_evaluation.json").read_text(encoding="utf-8"))
    downstream = json.loads((REPORTS_DIR / "eval" / "downstream_eval.json").read_text(encoding="utf-8"))
    return {"track_a": EVAL_SUMMARY, "track_b": track_b, "downstream": downstream}


DIST_DIR = Path(__file__).resolve().parent / "web" / "dist"
if DIST_DIR.exists():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")
    figures_dir = DIST_DIR / "figures"
    if figures_dir.exists():
        app.mount("/figures", StaticFiles(directory=str(figures_dir)), name="figures")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str) -> FileResponse:
        target = DIST_DIR / full_path
        if full_path and target.is_file():
            return FileResponse(target)
        return FileResponse(DIST_DIR / "index.html")
