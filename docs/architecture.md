# Architecture overview

This project uses a microservice architecture designed for a single VM (Oracle Free Tier) while keeping clear boundaries for future scaling.

## Services
- Gateway (BFF): single entry point for the UI, streaming updates via SSE
- User Service: profiles, conditions, medication lists
- Ingest Service: receives wearable-like metrics and stores them
- Analysis Service: activity inference and risk scoring (API + worker)
- Recommendation Service: rule-based recommendations with auditability
- Notification Service: email alerts, optional worker that listens to alerts
- Simulator: synthetic wearable data generator
- Frontend: React + Vite SPA served by Nginx

## Data flow
1. Simulator sends metrics to Ingest Service.
2. Ingest Service stores metrics and publishes to Redis.
3. Analysis Worker consumes metrics, runs inference, stores results.
4. Alerts are published to Redis when risk is high.
5. Notification Service listens and sends email alerts.
6. Gateway provides a streaming endpoint to the UI.
7. Recommendation Service generates diet/exercise guidance on demand.

## Why this design
- Clear separation of responsibilities.
- Each service can be documented and tested independently.
- Works on a single VM with Docker Compose.
- Ready to scale to managed services later.
