#!/bin/bash
# Double-click this file to start ResumeAI on this Mac.
cd "$(dirname "$0")/backend" || exit 1
pause() { echo; read -r -p "Press Enter to close this window." _; }

echo "== ResumeAI =="
if lsof -ti tcp:8000 >/dev/null 2>&1; then
  echo "ResumeAI (or another program) is already running on port 8000."
  echo "Opening http://localhost:8000"
  open "http://localhost:8000"
  pause; exit 0
fi

if [ ! -x .venv/bin/python ]; then
  echo "Setting up Python for the first time..."
  python3 -m venv .venv || { echo "Python 3 is not installed. Install it from python.org"; pause; exit 1; }
fi
source .venv/bin/activate

echo "Installing or updating packages..."
python -m pip install -q --upgrade pip >/dev/null 2>&1
pip install -q -r requirements.txt || { echo "Package install failed. Check your internet connection."; pause; exit 1; }

echo "Preparing the database..."
python manage.py migrate --noinput || { pause; exit 1; }
python manage.py createcachetable

echo
read -r -p "Type an email address to send a test email to (or just press Enter to skip): " TEST_TO
if [ -n "$TEST_TO" ]; then
  python manage.py check_email "$TEST_TO"
  echo
fi

echo "Starting the server. The website opens in your browser in a moment."
echo "Keep this window open while you use the site. Close it (or press Ctrl+C) to stop."
echo
( sleep 3; open "http://localhost:8000" ) &
python manage.py runserver 8000
pause
