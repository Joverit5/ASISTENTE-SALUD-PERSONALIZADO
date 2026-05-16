import json
import os
from datetime import datetime
from typing import Any, Dict, Optional

import redis
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://health:health@db:5432/health",
)
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

app = FastAPI(title="Ingest Service", version="0.1.0")


class MetricIn(BaseModel):
    user_id: int
    ts: Optional[datetime] = None
    hr: int = Field(ge=30, le=220)
    hrv: float = Field(ge=0, le=200)
    steps: int = Field(ge=0)
    temp: float = Field(ge=30, le=45)
    accel_x: float
    accel_y: float
    accel_z: float
    gyro_x: float
    gyro_y: float
    gyro_z: float


@app.get("/v1/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/metrics")
def ingest_metric(metric: MetricIn) -> Dict[str, Any]:
    ts = metric.ts or datetime.utcnow()
    query = text(
        """
        INSERT INTO wearable_metrics (user_id, ts, hr, hrv, steps, temp, accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z)
        VALUES (:user_id, :ts, :hr, :hrv, :steps, :temp, :accel_x, :accel_y, :accel_z, :gyro_x, :gyro_y, :gyro_z)
        RETURNING id
        """
    )
    params = {
        "user_id": metric.user_id,
        "ts": ts,
        "hr": metric.hr,
        "hrv": metric.hrv,
        "steps": metric.steps,
        "temp": metric.temp,
        "accel_x": metric.accel_x,
        "accel_y": metric.accel_y,
        "accel_z": metric.accel_z,
        "gyro_x": metric.gyro_x,
        "gyro_y": metric.gyro_y,
        "gyro_z": metric.gyro_z,
    }
    try:
        # ensure user exists before inserting metrics to avoid FK errors
        with engine.begin() as conn:
            user_row = conn.execute(text("SELECT id FROM users WHERE id = :user_id"), {"user_id": metric.user_id}).first()
            if not user_row:
                raise HTTPException(status_code=404, detail=f"User {metric.user_id} not found")

        with engine.begin() as conn:
            row = conn.execute(query, params).mappings().first()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    payload = {
        "id": row["id"],
        "user_id": metric.user_id,
        "ts": ts.isoformat(),
        "hr": metric.hr,
        "hrv": metric.hrv,
        "steps": metric.steps,
        "temp": metric.temp,
        "accel_x": metric.accel_x,
        "accel_y": metric.accel_y,
        "accel_z": metric.accel_z,
        "gyro_x": metric.gyro_x,
        "gyro_y": metric.gyro_y,
        "gyro_z": metric.gyro_z,
    }
    redis_client.publish("metrics", json.dumps(payload))
    return {"status": "ok", "metric_id": row["id"]}
