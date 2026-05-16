import os
from typing import Any, Dict

from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://health:health@db:5432/health",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

app = FastAPI(title="Analysis Service", version="0.1.0")


@app.get("/v1/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/analysis/latest/{user_id}")
def get_latest(user_id: int) -> Dict[str, Any]:
    query = text(
        """
        SELECT id, user_id, ts, activity_pred, risk_score, flags
        FROM analysis_results
        WHERE user_id = :user_id
        ORDER BY ts DESC
        LIMIT 1
        """
    )
    with engine.begin() as conn:
        row = conn.execute(query, {"user_id": user_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="No analysis found")
    return dict(row)
