CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  age INT NOT NULL,
  sex TEXT NOT NULL,
  conditions JSONB DEFAULT '[]'::jsonb,
  meds JSONB DEFAULT '[]'::jsonb,
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS wearable_metrics (
  id SERIAL PRIMARY KEY,
  user_id INT REFERENCES users(id),
  ts TIMESTAMP NOT NULL,
  hr INT,
  hrv FLOAT,
  steps INT,
  temp FLOAT,
  accel_x FLOAT,
  accel_y FLOAT,
  accel_z FLOAT,
  gyro_x FLOAT,
  gyro_y FLOAT,
  gyro_z FLOAT
);

CREATE TABLE IF NOT EXISTS analysis_results (
  id SERIAL PRIMARY KEY,
  user_id INT REFERENCES users(id),
  ts TIMESTAMP NOT NULL,
  activity_pred TEXT,
  risk_score FLOAT,
  flags JSONB DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS recommendations (
  id SERIAL PRIMARY KEY,
  user_id INT REFERENCES users(id),
  ts TIMESTAMP NOT NULL,
  message TEXT,
  diet JSONB DEFAULT '{}'::jsonb,
  exercise JSONB DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS notifications (
  id SERIAL PRIMARY KEY,
  user_id INT REFERENCES users(id),
  ts TIMESTAMP NOT NULL,
  channel TEXT,
  status TEXT,
  message TEXT
);

INSERT INTO users (name, email, age, sex, conditions, meds)
VALUES (
  'Demo User',
  'demo@example.com',
  30,
  'F',
  '["asthma"]',
  '["albuterol"]'
)
ON CONFLICT (email) DO NOTHING;
