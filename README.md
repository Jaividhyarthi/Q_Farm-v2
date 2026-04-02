# Q-Farm: AI + Quantum Smart Crop Advisory System

Precision agriculture platform with **IBM Qiskit QAOA**, computer vision soil analysis, and daily crop journey tracking.

## Flow
1. Farmer uploads soil photo + enables GPS
2. OpenCV classifies soil type & estimates NPK/pH
3. Open-Meteo fetches live weather from GPS coordinates
4. RandomForest recommends top 3 crops (94.8% accuracy)
5. **Qiskit QAOA** optimizes irrigation schedule (6-variable QUBO)
6. Monte Carlo optimizes fertilizer mix within budget
7. Farmer starts a journey → daily photo uploads → stage-aware advisories until harvest

## Tech Stack
| Layer | Technology |
|-------|-----------|
| Frontend | Flask + Jinja2, TerraForm Pro theme |
| Auth | Firebase REST API (email/password) |
| AI/ML | scikit-learn RandomForest (960 samples, 12 crops) |
| Computer Vision | OpenCV HSV color classification + texture analysis |
| Quantum | **IBM Qiskit QAOA** (StatevectorSampler, COBYLA) |
| Weather | Open-Meteo API (free, no key) |
| Database | SQLite (journey tracking) |
| Deploy | Railway + Gunicorn |

## Setup
```bash
pip install -r requirements.txt
# Set env vars: FIREBASE_API_KEY, FIREBASE_AUTH_DOMAIN, FIREBASE_PROJECT_ID, SECRET_KEY
python app.py
```

## Quantum Details
- **Irrigation**: 6 binary variables, QAOA p=1, COBYLA 40 iter, ~30s solve
- **Crop Allocation**: QUBO exact enumeration (2^N states)
- **Fertilizer**: Classical Monte Carlo (continuous variables — QAOA not applicable, labeled honestly)

## Deploy to Railway
1. Push to GitHub
2. Connect in Railway dashboard
3. Add env vars: FIREBASE_API_KEY, FIREBASE_AUTH_DOMAIN, FIREBASE_PROJECT_ID, SECRET_KEY
4. Auto-deploys via Procfile
