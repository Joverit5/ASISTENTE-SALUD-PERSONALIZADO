import asyncio
import math
import os
import random
from datetime import datetime
from typing import Any, Dict, Optional

import httpx

INGEST_URL = os.getenv("INGEST_URL", "http://ingest-service:8001")
USER_URL = os.getenv("USER_URL", "http://user-service:8002")
SIMULATOR_USER_EMAIL = os.getenv("SIMULATOR_USER_EMAIL", "demo@example.com")
SIMULATOR_USER_NAME = os.getenv("SIMULATOR_USER_NAME", "Demo User")
SIMULATOR_CREATE_USER = os.getenv("SIMULATOR_CREATE_USER", "true").lower() == "true"
SIMULATOR_INTERVAL_SEC = float(os.getenv("SIMULATOR_INTERVAL_SEC", "2"))
SIMULATOR_RETRY_DELAY_SEC = float(os.getenv("SIMULATOR_RETRY_DELAY_SEC", "3"))
SIMULATOR_MAX_RETRIES = int(os.getenv("SIMULATOR_MAX_RETRIES", "0"))


def generate_metric(tick: int, user_id: int) -> Dict[str, Any]:
    base = math.sin(tick / 6.0)
    hr = max(55, min(170, int(75 + 35 * base + random.randint(-5, 5))))
    hrv = max(15.0, min(80.0, 45.0 + 10.0 * math.sin(tick / 9.0)))
    steps = max(0, int(30 + 40 * base + random.randint(-10, 10)))
    temp = max(35.0, min(38.0, 36.5 + 0.4 * math.sin(tick / 20.0)))
    accel_x = 0.1 + abs(base) + random.random() * 0.2
    accel_y = 0.1 + abs(base) + random.random() * 0.2
    accel_z = 0.2 + abs(base) + random.random() * 0.2
    gyro_x = 0.05 + abs(base) * 0.5 + random.random() * 0.1
    gyro_y = 0.05 + abs(base) * 0.5 + random.random() * 0.1
    gyro_z = 0.05 + abs(base) * 0.5 + random.random() * 0.1

    return {
        "user_id": user_id,
        "ts": datetime.utcnow().isoformat(),
        "hr": hr,
        "hrv": hrv,
        "steps": steps,
        "temp": temp,
        "accel_x": accel_x,
        "accel_y": accel_y,
        "accel_z": accel_z,
        "gyro_x": gyro_x,
        "gyro_y": gyro_y,
        "gyro_z": gyro_z,
    }


async def get_or_create_user(client: httpx.AsyncClient) -> int:
    attempt = 0
    while True:
        try:
            if SIMULATOR_USER_EMAIL:
                resp = await client.get(
                    f"{USER_URL}/v1/users",
                    params={"email": SIMULATOR_USER_EMAIL},
                )
                if resp.status_code == 200 and resp.json():
                    return int(resp.json()[0]["id"])

            if not SIMULATOR_CREATE_USER:
                raise RuntimeError("Simulator could not find user and create is disabled")

            payload = {
                "name": SIMULATOR_USER_NAME,
                "email": SIMULATOR_USER_EMAIL,
                "age": 30,
                "sex": "F",
                "conditions": ["asthma"],
                "meds": ["albuterol"],
            }
            resp = await client.post(f"{USER_URL}/v1/users", json=payload)
            if resp.status_code >= 400:
                raise RuntimeError(resp.text)
            return int(resp.json()["id"])
        except httpx.RequestError as exc:
            attempt += 1
            print(f"Simulator waiting for user-service: {exc}")
            if SIMULATOR_MAX_RETRIES and attempt >= SIMULATOR_MAX_RETRIES:
                raise
            await asyncio.sleep(SIMULATOR_RETRY_DELAY_SEC)


async def run() -> None:
    async with httpx.AsyncClient(timeout=10) as client:
        user_id = await get_or_create_user(client)
        tick = 0
        while True:
            metric = generate_metric(tick, user_id)
            try:
                resp = await client.post(f"{INGEST_URL}/v1/metrics", json=metric)
                if resp.status_code >= 400:
                    # possible user deleted or DB FK problem — re-resolve user id
                    print(f"Simulator received error from ingest: {resp.status_code} {resp.text}")
                    user_id = await get_or_create_user(client)
                    await asyncio.sleep(SIMULATOR_RETRY_DELAY_SEC)
                    continue
            except httpx.RequestError as exc:
                print(f"Simulator failed to send metric: {exc}")
                await asyncio.sleep(SIMULATOR_RETRY_DELAY_SEC)
                continue

            tick += 1
            await asyncio.sleep(SIMULATOR_INTERVAL_SEC)


if __name__ == "__main__":
    asyncio.run(run())
