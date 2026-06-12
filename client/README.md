# Client

## Run

1. Install dependencies with `npm install`
2. Start the API with `uvicorn app.api:app --reload`
3. Start the client with `npm run dev`

If your API is not running on `http://127.0.0.1:8000`, copy `.env.example` to `.env` and set `VITE_API_BASE_URL`.
