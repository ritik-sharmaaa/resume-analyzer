# ResumeAI

Upload a resume (PDF or Word), get an estimated ATS score, a ranked list of changes, and the
keywords a job post expects that the resume is missing. A static frontend (HTML, CSS, JS) and a
Django backend with a database and an admin portal.

```
index.html, css/, js/   Frontend (deploy on Vercel)
backend/                Django API, database and admin portal (deploy on Render or similar)
render.yaml             One-click Render setup for the backend and PostgreSQL
```

## What it does

**For people checking their resume**

- Sign up with email and password (the email is confirmed with a 6-digit code before the account
  exists), or sign in with a one-time email code, Google, or Apple.
- Upload a PDF or .docx, optionally paste a job post, and get:
  - a score out of 100 split into keywords (30%), experience (25%), skills (25%) and formatting (20%)
  - changes to make, highest impact first, each with a concrete rewrite
  - what an ATS parser sees: contact details, headings, length, numbers, action verbs and more
  - job post keywords found and missing
- If Gemini is busy or not set up, the report still comes back, built from the rule-based checks
  only, and is marked "Basic". "Check again" re-runs a saved resume without uploading it again.
- History with search, a score trend on the overview, and download or print for any report.
- Profile: name, title, target role, experience level, phone, location and links; change email
  (confirmed by code), change or add a password, reset a forgotten password, disconnect Google or
  Apple, see recent sign-ins, and delete the account and everything in it.

**For you (admin portal at `/admin`)**

- Dashboard: accounts, active users, analyses, average score, unread messages, 14-day charts,
  score spread, how people sign in, newest accounts and reports, and a system status panel that
  shows whether Gemini, email, Google and Apple are set up.
- Users: filter by sign-in method, experience level and more. Each user page shows their reports
  and recent sign-ins. Actions: deactivate (also signs them out everywhere), reactivate, make
  staff, and CSV export.
- Reports and resumes: the full report, the rule-based checks and the extracted resume text.
- Contact messages from the site's contact form, with "mark handled" and reply by email.
- Site settings: turn new sign-ups off, set the daily analysis limit per account (staff have no
  limit), and show an announcement bar across the site.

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

**Admin portal:** create an admin account, then open http://localhost:8000/admin.

```
python manage.py createsuperuser
```

Or, if you already signed up on the site, promote that account (it asks for a password if the
account does not have one yet):

```
python manage.py make_admin you@example.com
```

Signed-in staff also get an "Admin portal" link in the account menu.

**Check that email works**

```
python manage.py check_email you@example.com
```

It tests each step (finding the server, connecting, the secure connection, logging in, sending)
and tells you exactly what to fix if one fails. While no email is set up, codes are printed in
the Terminal running the server instead of being emailed.

**Run the tests**

```
pip install -r requirements-dev.txt
python manage.py test
```

## Settings (backend/.env)

| Setting | What it is |
| --- | --- |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Your Gemini key and model. Only ever on the server. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | SMTP for codes. Port 465 uses SSL automatically, 587 uses STARTTLS. Gmail needs an App Password. |
| `BREVO_API_KEY` | Sends email over Brevo's HTTPS API instead, for hosts that block SMTP. |
| `GOOGLE_CLIENT_ID` | Turns on "Sign in with Google". |
| `APPLE_CLIENT_ID`, `APPLE_REDIRECT_URI` | Turn on "Sign in with Apple". |
| `DATABASE_URL` | PostgreSQL in production. Empty means local SQLite. |
| `FRONTEND_URL` | Where the admin's "View site" link points. |
| `THROTTLE_LOGIN`, `THROTTLE_ANALYZE`, `THROTTLE_OTP_REQUEST`, `THROTTLE_OTP_VERIFY` | Optional rate limits, for example `40/hour`. |

The Google and Apple buttons only appear once their IDs are set. While `DEBUG` is on, the sign-in
page shows a short note saying so.

### Getting a Google client ID

1. In [Google Cloud Console](https://console.cloud.google.com/), create a project (or pick one),
   then open APIs and Services, then OAuth consent screen, and fill in the app name and support email.
2. Go to Credentials, then Create credentials, then OAuth client ID, and choose **Web application**.
3. Under **Authorised JavaScript origins**, add every address the site runs on, for example
   `http://localhost:8000`, `https://yourdomain.com` and `https://www.yourdomain.com`.
   No redirect URI is needed.
4. Copy the client ID (it ends in `.apps.googleusercontent.com`) into `GOOGLE_CLIENT_ID`.

### Getting an Apple Services ID

This needs a paid Apple Developer account.

1. In Certificates, Identifiers and Profiles, create an **App ID** with "Sign in with Apple" turned on.
2. Create a **Services ID** (for example `com.yourdomain.web`), turn on "Sign in with Apple",
   and under Configure add your domain (`yourdomain.com`) and the Return URL (`https://yourdomain.com`).
   Apple does not accept `localhost`, so test Apple sign-in on the deployed site.
3. Put the Services ID in `APPLE_CLIENT_ID` and the Return URL in `APPLE_REDIRECT_URI`.

## Privacy note

Resumes are stored: the file itself is not kept, but its extracted text is saved so a report can
be re-run with "Check again" and so you can see it in the admin. The privacy page on the site says
this. Deleting a report removes its resume text when no other report uses it, and deleting the
account removes everything.

## Deploy

1. **Backend:** on Render, choose New, then Blueprint, and pick this repo. Fill in the values it asks for:
   `ALLOWED_HOSTS` (for example `api.yourdomain.com`), `CORS_ALLOWED_ORIGINS` (your site, for
   example `https://yourdomain.com`), `GEMINI_API_KEY`, and the email settings. Database
   migrations run automatically on every deploy as part of the build command.
2. **Frontend:** set `apiBase` at the top of `js/app.js` to the backend address, then deploy on Vercel as before.
3. Sign up on the live site, then make that account an admin. On Render, open the service's
   Shell tab (paid instances) and run `python manage.py make_admin you@example.com`. On the free
   plan, run the same command on your computer with `DATABASE_URL` in `backend/.env` set to the
   production database's External Database URL, then remove it again.
