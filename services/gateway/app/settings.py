import os
from dataclasses import dataclass


@dataclass
class Settings:
    user_url: str = os.getenv("USER_URL", "http://user-service:8002")
    ingest_url: str = os.getenv("INGEST_URL", "http://ingest-service:8001")
    analysis_url: str = os.getenv("ANALYSIS_URL", "http://analysis-api:8003")
    reco_url: str = os.getenv("RECO_URL", "http://recommendation-service:8004")
    notify_url: str = os.getenv("NOTIFY_URL", "http://notification-service:8005")
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:8080")
