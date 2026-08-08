#!/bin/bash
set -e
echo "SAFE-ALERT runner"
echo "1) Backend"
cd backend
if [ ! -f db.sqlite3 ]; then
  echo "Migrating & seeding..."
  ../venv/bin/python manage.py migrate
  ../venv/bin/python manage.py seed
fi
echo "Starting backend on :8000"
../venv/bin/python manage.py runserver 0.0.0.0:8000 &
BACKEND_PID=$!
echo "Backend PID $BACKEND_PID"
cd ../frontend
if [ ! -d node_modules ]; then npm install; fi
echo "Starting frontend on :5173"
npm run dev &
FRONT_PID=$!
wait $BACKEND_PID $FRONT_PID
