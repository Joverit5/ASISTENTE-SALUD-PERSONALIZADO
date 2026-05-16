# Personalized Health Assistant (Microservices)

A microservice-based demo for a personalized health assistant that ingests wearable-like data, runs analysis, generates recommendations, and sends notifications. The demo uses simulated data and is designed to run on a single VM (Oracle Free Tier).

## Services
- Gateway (BFF): routes requests and provides a streaming endpoint
- User Service: profile, conditions, medication list
- Ingest Service: receives wearable metrics and stores them
- Analysis Service: runs activity and risk inference (API + worker)
- Recommendation Service: rule-based recommendations
- Notification Service: email or console notifications
- Simulator: generates wearable-like data
- Frontend: lightweight web UI (React + Vite) served by Nginx

## Quick start
1. Copy environment file:
   - `copy .env.example .env`
2. Start services:
   - `docker compose -f infra/docker-compose.yml up --build`
3. Open the UI:
   - http://localhost:8080

## Demo flow
- A demo user is inserted on DB init (`demo@example.com`).
- The simulator publishes data every few seconds.
- The analysis worker computes activity and risk scores.
- The gateway streams updates to the UI.

## Email notifications
- Configure SMTP settings in `.env`.
- If SMTP is empty, notifications are logged to the console.

## Notes
- This is a teaching-focused demo with synthetic data.
- For accuracy goals, train the model on a public dataset and swap the model file in the analysis service.

## ML pipeline (EDA + training)
1. Install ML dependencies:
   - `pip install -r ml/requirements.txt`
2. Run preprocessing and EDA:
   - `python ml/preprocessing/preprocess_har_inertial.py`
3. Train and evaluate:
   - `python ml/training/train_har.py`
4. Results are stored in `ml/outputs`.

Notes:
- The pipeline uses UCI HAR inertial signals (body accelerometer + gyroscope).
