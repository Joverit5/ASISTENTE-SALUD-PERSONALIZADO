import json
import os
import threading
from datetime import datetime
from typing import Any, Dict

import httpx
import redis
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import create_engine, text

from app.emailer import send_email

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://health:health@db:5432/health",
)
USER_URL = os.getenv("USER_URL", "http://user-service:8002")
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

gine = create_engine(DATABASE_URL, pool_pre_ping=True)
redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

app = FastAPI(title="Notification Service", version="0.1.0")


class NotifyRequest(BaseModel):
    user_id: int
    message: str
    subject: str = "Health Alert"


def store_notification(user_id: int, status: str, message: str) -> None:
    query = text(
        """
        INSERT INTO notifications (user_id, ts, channel, status, message)
        VALUES (:user_id, :ts, :channel, :status, :message)
        """
    )
    params = {
        "user_id": user_id,
        "ts": datetime.utcnow(),
        "channel": "email",
        "status": status,
        "message": message,
    }
    with engine.begin() as conn:
        conn.execute(query, params)


def fetch_user_email(user_id: int) -> str:
    resp = httpx.get(f"{USER_URL}/v1/users/{user_id}", timeout=10)
    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=resp.text)
    return resp.json().get("email", "")


def handle_alert(user_id: int, message: str, subject: str) -> Dict[str, Any]:
    email = fetch_user_email(user_id)
    status = send_email(email, subject, message)
    store_notification(user_id, status, message)
    return {"status": status, "email": email}


def alert_listener() -> None:
    pubsub = redis_client.pubsub()
    pubsub.subscribe("alerts")
    for msg in pubsub.listen():
        if msg.get("type") != "message":
            continue
        payload = json.loads(msg.get("data") or "{}")
        user_id = int(payload.get("user_id", 0))
        if not user_id:
            continue
        message = payload.get("message", "Health alert")
        try:
            handle_alert(user_id, message, "Health Alert")
        except Exception:
            continue


@app.on_event("startup")
def on_startup() -> None:
    thread = threading.Thread(target=alert_listener, daemon=True)
    thread.start()


@app.get("/v1/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/notify")
def notify(request: NotifyRequest) -> Dict[str, Any]:
    result = handle_alert(request.user_id, request.message, request.subject)
    return {"status": result["status"], "email": result["email"]}
