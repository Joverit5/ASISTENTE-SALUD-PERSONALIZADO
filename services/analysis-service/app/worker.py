import json
import os
from collections import defaultdict, deque
from datetime import datetime
from typing import Any, Deque, Dict, Tuple

import numpy as np
import redis
from sqlalchemy import create_engine, text

from app.model import ActivityModel, compute_risk

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://health:health@db:5432/health",
)
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

model = ActivityModel()
model.load()

buffers: Dict[int, Deque[Tuple[float, float, float, float, float, float]]] = defaultdict(
    lambda: deque(maxlen=model.window_size)
)


def compute_activity(user_id: int, payload: Dict[str, Any]) -> Tuple[str, bool]:
    accel_x = float(payload.get("accel_x", 0.0))
    accel_y = float(payload.get("accel_y", 0.0))
    accel_z = float(payload.get("accel_z", 0.0))
    gyro_x = float(payload.get("gyro_x", 0.0))
    gyro_y = float(payload.get("gyro_y", 0.0))
    gyro_z = float(payload.get("gyro_z", 0.0))

    buffers[user_id].append((accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z))
    window_ready = len(buffers[user_id]) >= model.window_size

    if not window_ready:
        return "collecting", False

    window = np.array(buffers[user_id], dtype=float)
    activity = model.predict_from_window(window)
    return activity, True


def save_result(payload: Dict[str, Any], activity: str, risk_score: float, flags: Dict[str, Any]) -> int:
    query = text(
        """
        INSERT INTO analysis_results (user_id, ts, activity_pred, risk_score, flags)
        VALUES (:user_id, :ts, :activity_pred, :risk_score, CAST(:flags AS jsonb))
        RETURNING id
        """
    )
    params = {
        "user_id": payload.get("user_id"),
        "ts": datetime.fromisoformat(payload.get("ts")) if payload.get("ts") else datetime.utcnow(),
        "activity_pred": activity,
        "risk_score": risk_score,
        "flags": json.dumps(flags),
    }
    with engine.begin() as conn:
        row = conn.execute(query, params).mappings().first()
    return int(row["id"]) if row else 0


def publish_alert(payload: Dict[str, Any], risk_score: float) -> None:
    if risk_score < 0.75:
        return
    message = {
        "user_id": payload.get("user_id"),
        "risk_score": risk_score,
        "message": "High risk detected. Consider rest and hydration.",
    }
    redis_client.publish("alerts", json.dumps(message))


def main() -> None:
    pubsub = redis_client.pubsub()
    pubsub.subscribe("metrics")

    for msg in pubsub.listen():
        if msg.get("type") != "message":
            continue
        payload = json.loads(msg.get("data") or "{}")
        user_id = int(payload.get("user_id", 0))
        if not user_id:
            continue
        activity, window_ready = compute_activity(user_id, payload)
        risk_score = compute_risk(payload.get("hr", 0.0), payload.get("hrv", 0.0))
        flags = {
            "high_hr": payload.get("hr", 0) >= 140,
            "low_hrv": payload.get("hrv", 0) <= 30,
            "window_ready": window_ready,
        }
        save_result(payload, activity, risk_score, flags)
        publish_alert(payload, risk_score)


if __name__ == "__main__":
    main()
