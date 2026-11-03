# ResumeAI

Resume analysis with Google Gemini. A static frontend (HTML, CSS, JS) and a Django backend with a database.

```
index.html, css/, js/   Frontend (deploy on Vercel)
backend/                Django API + database (deploy on Render or similar)
render.yaml             One-click Render setup for the backend and PostgreSQL
```

## Run it on your computer

You need Python 3.10 or newer (`python3 --version`).

```
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # first time only; then fill in .env
python manage.py migrate
python manage.py createcachetable
python manage.py runserver
```

Open **http://localhost:8000**. In development the Django server also serves the website, so
this one command is all you need. After changing `.env`, stop the server (Ctrl+C) and start it again.

**Check that email works**

```
python manage.py check_email you@example.com
```

It tests each step (finding the server, connecting, the secure connection, logging in, sending)
and tells you exactly what to fix if one fails. While `EMAIL_HOST` is empty, sign-in codes are
printed in the Terminal running the server instead of being emailed.

**Admin portal:** run `python manage.py createsuperuser` once, then open http://localhost:8000/admin.

**Run the tests**

```
pip install -r requirements-dev.txt
python manage.py test
```

## Settings (backend/.env)

| Setting | What it is |
| --- | --- |
| `GEMINI_API_KEY` | Your Gemini key. Only ever goes on the server. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | SMTP for sign-in codes. Port 465 uses SSL automatically, 587 uses STARTTLS. Gmail needs an App Password. |
| `GOOGLE_CLIENT_ID` | Turns on "Sign in with Google". |
| `APPLE_CLIENT_ID`, `APPLE_REDIRECT_URI` | Turns on "Sign in with Apple". |
| `DATABASE_URL` | PostgreSQL in production. Empty means local SQLite. |

The Google and Apple buttons only appear once their IDs are set.

## Deploy

1. **Backend:** on Render, choose New, then Blueprint, and pick this repo. Fill in the values it asks for:
   `ALLOWED_HOSTS` (for example `resumeai-api.onrender.com`), `CORS_ALLOWED_ORIGINS` (your site, for example `https://yourdomain.com`), `GEMINI_API_KEY`, and the email settings.
2. **Frontend:** set `apiBase` at the top of `js/app.js` to the backend address, then deploy on Vercel as before.
