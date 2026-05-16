import json
import os
from datetime import datetime
from typing import Any, Dict

import httpx
from fastapi import FastAPI, HTTPException
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://health:health@db:5432/health",
)
USER_URL = os.getenv("USER_URL", "http://user-service:8002")
ANALYSIS_URL = os.getenv("ANALYSIS_URL", "http://analysis-api:8003")

# use a consistent variable name for the SQLAlchemy engine
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

app = FastAPI(title="Recommendation Service", version="0.1.0")


def build_recommendation(user: Dict[str, Any], analysis: Dict[str, Any]) -> Dict[str, Any]:
    activity = analysis.get("activity_pred", "rest")
    risk = float(analysis.get("risk_score", 0.0))

    message = "Maintain your current routine."
    diet = {"hydration_l": 2.0, "avoid": []}
    exercise = {"minutes": 20, "intensity": "light"}

    if activity == "run":
        message = "You are active. Focus on recovery and hydration."
        exercise["minutes"] = 10
        exercise["intensity"] = "stretch"
        diet["hydration_l"] = 2.5

    if activity == "rest" and risk < 0.4:
        message = "Light activity recommended to boost circulation."
        exercise["minutes"] = 25
        exercise["intensity"] = "light walk"

    if risk >= 0.7:
        message = "High risk detected. Reduce intensity and rest."
        exercise["minutes"] = 5
        exercise["intensity"] = "rest"
        diet["avoid"] = ["caffeine"]

    return {
        "user_id": user["id"],
        "ts": datetime.utcnow().isoformat(),
        "message": message,
        "diet": diet,
        "exercise": exercise,
    }


@app.get("/v1/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/v1/recommendations/{user_id}")
async def get_recommendations(user_id: int) -> Dict[str, Any]:
    async with httpx.AsyncClient(timeout=10) as client:
        user_resp = await client.get(f"{USER_URL}/v1/users/{user_id}")
        analysis_resp = await client.get(f"{ANALYSIS_URL}/v1/analysis/latest/{user_id}")

    if user_resp.status_code >= 400:
        raise HTTPException(status_code=user_resp.status_code, detail=user_resp.text)
    if analysis_resp.status_code >= 400:
        raise HTTPException(status_code=analysis_resp.status_code, detail=analysis_resp.text)

    user = user_resp.json()
    analysis = analysis_resp.json()
    recommendation = build_recommendation(user, analysis)

    query = text(
        """
        INSERT INTO recommendations (user_id, ts, message, diet, exercise)
        VALUES (:user_id, :ts, :message, CAST(:diet AS jsonb), CAST(:exercise AS jsonb))
        """
    )
    params = {
        "user_id": recommendation["user_id"],
        "ts": recommendation["ts"],
        "message": recommendation["message"],
        "diet": json.dumps(recommendation["diet"]),
        "exercise": json.dumps(recommendation["exercise"]),
    }
    with engine.begin() as conn:
        conn.execute(query, params)

    return recommendation
