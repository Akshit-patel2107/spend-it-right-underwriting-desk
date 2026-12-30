"""
FastAPI Backend for Spend It Right — The Campaign Underwriting Desk.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.engine import UnderwritingEngine
from backend.llm_layer import parse_goal_intent
from backend.pdf_export import build_memo_pdf

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "backend" / "underwriting_memos.db"

app = FastAPI(title="Spend It Right — Campaign Underwriting Desk API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = UnderwritingEngine()


def _init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS memos (memo_id TEXT PRIMARY KEY, version TEXT, status TEXT, payload TEXT)"
    )
    conn.commit()
    conn.close()


_init_db()


def _save_memo(memo: dict[str, Any]) -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT OR REPLACE INTO memos (memo_id, version, status, payload) VALUES (?, ?, ?, ?)",
        (memo["memo_id"], memo["version"], memo["status"], json.dumps(memo)),
    )
    conn.commit()
    conn.close()


def _load_memo(memo_id: str) -> dict[str, Any] | None:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute("SELECT payload FROM memos WHERE memo_id = ?", (memo_id,))
    row = cur.fetchone()
    conn.close()
    return json.loads(row[0]) if row else None


class ParseGoalRequest(BaseModel):
    goal_text: str = Field(..., min_length=4)


class UnderwriteRequest(BaseModel):
    goal_text: str
    topics: list[str]
    budget_inr: int = Field(..., ge=50_000, le=50_000_000)
    allow_medical_claims: bool = False
    avoid_list: list[str] = Field(default_factory=list)
    exclude_verify: bool = False
    version: str = "v1.0"


class ChallengeRequest(BaseModel):
    memo: dict[str, Any]
    query: str = Field(..., min_length=2)


class ApproveRequest(BaseModel):
    memo: dict[str, Any]


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "model_version": engine.metadata["model_version"],
        "creators_loaded": len(engine.pricing_map),
        "posts_loaded": len(engine.posts_df),
    }


@app.post("/api/parse-goal")
def api_parse_goal(req: ParseGoalRequest) -> dict[str, Any]:
    return parse_goal_intent(req.goal_text)


@app.post("/api/underwrite")
def api_underwrite(req: UnderwriteRequest) -> dict[str, Any]:
    memo = engine.underwrite(
        goal_text=req.goal_text,
        topics=req.topics,
        budget_inr=req.budget_inr,
        allow_medical_claims=req.allow_medical_claims,
        avoid_list=req.avoid_list,
        exclude_verify=req.exclude_verify,
        version=req.version,
    )
    _save_memo(memo)
    return memo


@app.post("/api/challenge")
def api_challenge(req: ChallengeRequest) -> dict[str, Any]:
    res = engine.challenge(req.memo, req.query)
    if "revised_memo" in res:
        _save_memo(res["revised_memo"])
    return res


@app.post("/api/approve")
def api_approve(req: ApproveRequest) -> dict[str, Any]:
    memo = dict(req.memo)
    memo["status"] = "UNDERWRITTEN_PILOT_LOCKED"
    cur_v = str(memo.get("version", "v1.0"))
    try:
        minor = int(cur_v.split(".")[1]) + 1
        memo["version"] = f"v1.{minor}"
    except Exception:
        memo["version"] = "v1.1"
    _save_memo(memo)
    return memo


@app.get("/api/memo/{memo_id}/pdf")
def api_memo_pdf(memo_id: str) -> Response:
    memo = _load_memo(memo_id)
    if not memo:
        raise HTTPException(status_code=404, detail="Memo not found")
    pdf_bytes = build_memo_pdf(memo)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{memo["file_no"]}_{memo["version"]}.pdf"'},
    )


@app.get("/api/creators")
def api_creators(topics: str = "sunscreen,college,skincare") -> dict[str, Any]:
    topic_list = [t.strip() for t in topics.split(",") if t.strip()]
    scored = engine.score_all_creators(topic_list, "Campaign pool inspection")
    return {"creators": scored}


@app.get("/api/eval")
def api_eval() -> dict[str, Any]:
    eval_path = ROOT / "eval" / "outputs" / "eval_results.json"
    eval_data = json.loads(eval_path.read_text(encoding="utf-8")) if eval_path.exists() else {}
    return {
        "model_metadata": engine.metadata,
        "eval_results": eval_data,
        "data_card": {
            "total_posts": int(len(engine.posts_df)),
            "real_posts": int(engine.posts_df["is_real"].sum()),
            "sim_posts": int((~engine.posts_df["is_real"]).sum()),
            "creators": int(engine.posts_df["creator_id"].nunique()),
            "anonymization": "Strict C-001..C-060 IDs; zero creator names stored or rendered.",
        },
    }
