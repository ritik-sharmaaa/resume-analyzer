# ResumeAI

Resume analysis with Google Gemini. A static frontend (HTML, CSS, JS) and a Django backend with a database.

```
index.html, css/, js/   Frontend (deploy on Vercel)
backend/                Django API + database (deploy on Render or similar)
render.yaml             One-click Render setup for the backend and PostgreSQL
```

## Run it on your computer

You need Python 3.10 or newer (`python3 --version`).

**1. Start the backend** (Terminal window 1)

```
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then open .env and add GEMINI_API_KEY
python manage.py migrate
python manage.py createcachetable
python manage.py runserver
```

The API runs at http://localhost:8000. To see the database in a browser, run
`python manage.py createsuperuser` once and open http://localhost:8000/admin.

**2. Start the frontend** (Terminal window 2, from the project folder)

```
python3 -m http.server 5500
```

Open http://localhost:5500. While `EMAIL_HOST` is empty in `.env`, sign-in codes are
printed in Terminal window 1 instead of being emailed.

**Run the tests**

```
cd backend
source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py test
```

## Settings (backend/.env)

| Setting | What it is |
| --- | --- |
| `GEMINI_API_KEY` | Your Gemini key. Only ever goes on the server. |
| `EMAIL_HOST` and related | SMTP for sign-in codes. Gmail needs an App Password. |
| `GOOGLE_CLIENT_ID` | Turns on "Sign in with Google". |
| `APPLE_CLIENT_ID`, `APPLE_REDIRECT_URI` | Turns on "Sign in with Apple". |
| `DATABASE_URL` | PostgreSQL in production. Empty means local SQLite. |

The Google and Apple buttons only appear once their IDs are set.

## Deploy

1. **Backend:** on Render, choose New, then Blueprint, and pick this repo. Fill in the values it asks for:
   `ALLOWED_HOSTS` (for example `resumeai-api.onrender.com`), `CORS_ALLOWED_ORIGINS` (your site, for example `https://yourdomain.com`), `GEMINI_API_KEY`, and the email settings.
2. **Frontend:** set `apiBase` at the top of `js/app.js` to the backend address, then deploy on Vercel as before.
