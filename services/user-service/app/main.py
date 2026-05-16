import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://health:health@db:5432/health",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

app = FastAPI(title="User Service", version="0.1.0")


class UserCreate(BaseModel):
    name: str
    email: str
    age: int = Field(ge=0, le=120)
    sex: str
    conditions: List[str] = []
    meds: List[str] = []


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    age: int
    sex: str
    conditions: List[str]
    meds: List[str]
    created_at: datetime


@app.get("/v1/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/users")
def create_user(user: UserCreate) -> UserOut:
    query = text(
        """
        INSERT INTO users (name, email, age, sex, conditions, meds)
        VALUES (:name, :email, :age, :sex, CAST(:conditions AS jsonb), CAST(:meds AS jsonb))
        RETURNING id, name, email, age, sex, conditions, meds, created_at
        """
    )
    params = {
        "name": user.name,
        "email": user.email,
        "age": user.age,
        "sex": user.sex,
        "conditions": json.dumps(user.conditions),
        "meds": json.dumps(user.meds),
    }
    try:
        with engine.begin() as conn:
            row = conn.execute(query, params).mappings().first()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not row:
        raise HTTPException(status_code=400, detail="Failed to create user")
    return UserOut(**row)


@app.get("/v1/users")
def list_users(email: Optional[str] = None) -> List[UserOut]:
    if email:
        query = text(
            """
            SELECT id, name, email, age, sex, conditions, meds, created_at
            FROM users
            WHERE email = :email
            ORDER BY id
            """
        )
        params = {"email": email}
    else:
        query = text(
            """
            SELECT id, name, email, age, sex, conditions, meds, created_at
            FROM users
            ORDER BY id
            """
        )
        params = {}

    with engine.begin() as conn:
        rows = conn.execute(query, params).mappings().all()
    return [UserOut(**row) for row in rows]


@app.get("/v1/users/{user_id}")
def get_user(user_id: int) -> UserOut:
    query = text(
        """
        SELECT id, name, email, age, sex, conditions, meds, created_at
        FROM users
        WHERE id = :user_id
        """
    )
    with engine.begin() as conn:
        row = conn.execute(query, {"user_id": user_id}).mappings().first()
    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    return UserOut(**row)


@app.delete("/v1/users/{user_id}")
def delete_user(user_id: int) -> Dict[str, Any]:
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM notifications WHERE user_id = :user_id"), {"user_id": user_id})
        conn.execute(text("DELETE FROM recommendations WHERE user_id = :user_id"), {"user_id": user_id})
        conn.execute(text("DELETE FROM analysis_results WHERE user_id = :user_id"), {"user_id": user_id})
        conn.execute(text("DELETE FROM wearable_metrics WHERE user_id = :user_id"), {"user_id": user_id})
        row = conn.execute(
            text("DELETE FROM users WHERE id = :user_id RETURNING id"),
            {"user_id": user_id},
        ).mappings().first()

    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    return {"status": "deleted", "user_id": user_id}
