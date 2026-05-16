import asyncio
import json
from typing import Any, Dict, Optional

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from app.settings import Settings

settings = Settings()
app = FastAPI(title="Gateway Service", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def proxy_request(method: str, url: str, json_body: Dict[str, Any] | None = None, params: Dict[str, Any] | None = None) -> Any:
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.request(method, url, json=json_body, params=params)
    if response.status_code >= 400:
        raise HTTPException(status_code=response.status_code, detail=response.text)
    return response.json()


@app.get("/v1/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/v1/users")
async def create_user(payload: Dict[str, Any]) -> Any:
    return await proxy_request("POST", f"{settings.user_url}/v1/users", json_body=payload)


@app.get("/v1/users")
async def list_users(email: Optional[str] = None) -> Any:
    params = {"email": email} if email else None
    return await proxy_request("GET", f"{settings.user_url}/v1/users", params=params)


@app.get("/v1/users/{user_id}")
async def get_user(user_id: int) -> Any:
    return await proxy_request("GET", f"{settings.user_url}/v1/users/{user_id}")


@app.delete("/v1/users/{user_id}")
async def delete_user(user_id: int) -> Any:
    return await proxy_request("DELETE", f"{settings.user_url}/v1/users/{user_id}")


@app.post("/v1/metrics")
async def ingest_metrics(payload: Dict[str, Any]) -> Any:
    return await proxy_request("POST", f"{settings.ingest_url}/v1/metrics", json_body=payload)


@app.get("/v1/analysis/latest/{user_id}")
async def get_latest_analysis(user_id: int) -> Any:
    return await proxy_request("GET", f"{settings.analysis_url}/v1/analysis/latest/{user_id}")


@app.get("/v1/recommendations/{user_id}")
async def get_recommendations(user_id: int) -> Any:
    return await proxy_request("GET", f"{settings.reco_url}/v1/recommendations/{user_id}")


@app.post("/v1/notify")
async def notify(payload: Dict[str, Any]) -> Any:
    return await proxy_request("POST", f"{settings.notify_url}/v1/notify", json_body=payload)


@app.get("/v1/stream/{user_id}")
async def stream_updates(user_id: int) -> StreamingResponse:
    async def event_stream():
        last_id = None
        while True:
            try:
                data = await proxy_request("GET", f"{settings.analysis_url}/v1/analysis/latest/{user_id}")
                current_id = data.get("id")
                if current_id and current_id != last_id:
                    last_id = current_id
                    yield f"data: {json.dumps(data)}\n\n"
            except Exception:
                pass
            await asyncio.sleep(1)

    return StreamingResponse(event_stream(), media_type="text/event-stream")
