# URL Shortener - Quick Run

## Backend (FastAPI)

```bash
cd /Users/guchaill/Coding/interview
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.api:app --reload
```

API docs: http://127.0.0.1:8000/docs

## Frontend (Vite + React)

Open a new terminal:

```bash
cd /Users/guchaill/Coding/interview/client
npm install
npm run dev
```

Frontend URL: shown by Vite (usually http://127.0.0.1:5173)

## Tests

```bash
cd /Users/guchaill/Coding/interview
source .venv/bin/activate
pytest -q
```
