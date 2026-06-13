# HOS Trip Planner

FMCSA-compliant trucking dispatch and Hours of Service planning application.

## Stack

- **Backend:** Django 5 + Django REST Framework
- **Frontend:** React + Vite + Tailwind CSS + React-Leaflet
- **Maps:** OpenStreetMap tiles, OSRM routing, Nominatim geocoding

## Quick Start

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

API: `http://127.0.0.1:8000/api/trips/plan/`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

App: `http://localhost:5173` (proxies `/api` to Django)

### Tests

```bash
cd backend
source .venv/bin/activate
python manage.py test trips.tests.test_hos_engine
```

## Features

- Trip input: current/pickup/dropoff locations, cycle hours, start date/time
- HOS engine: 11-hr drive, deferred 14-hr window, 8-hr break rule, 70/8 cycle, fuel every 1,000 mi
- Interactive route map with stop markers
- DOT-style 24-hour paper log sheets with stepped duty lines

## API

**POST** `/api/trips/plan/`

```json
{
  "current_location": "Chicago, IL",
  "pickup_location": "Indianapolis, IN",
  "dropoff_location": "Detroit, MI",
  "current_cycle_used_hours": 0,
  "trip_start_at": "2026-06-12T11:00:00Z",
  "save": false
}
```

**GET** `/api/trips/{uuid}/` — retrieve a saved plan

## Production

| Component | Host | URL |
|-----------|------|-----|
| **Frontend** | [Vercel](https://vercel.com) | https://frontend-xi-snowy-77.vercel.app |
| **Backend API** | [Render](https://render.com) | https://truck-dispatch-logger-api.onrender.com |

The frontend reads `VITE_API_URL` at build time and calls the Render backend for trip planning.

**Render cold starts:** The backend runs on Render's free tier, which spins down after inactivity. The first request after a idle period can take **30–60 seconds** to respond while the service wakes up. Subsequent requests are fast until it sleeps again.

