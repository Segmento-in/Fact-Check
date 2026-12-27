# Fact-Check

Fact-Check pulls claims out of news articles or pasted text and checks them against web sources.

Live site: https://fact-checker-one-taupe.vercel.app

## What it does

- Check Page (`/`): Paste an article URL or write a short claim. The app pulls out the checkable claims, lets you pick one, searches the web for evidence, and groups each source under what agrees, agrees with only part, or disagrees. Every passage keeps a link back to the source along with its published and fetched dates.
- Live Feed (`/feed`): Pulls recent tech articles from Hacker News, Medium, Google News RSS, NewsData, and NewsAPI. Pick `Check this` on any article to open it on the Check Page.
- Report (`/report/[id]`): Opens a saved report when available, or points you back to start a new check.

## Tech stack

- `frontend/`: Next.js 16, React 19, TypeScript, Tailwind CSS v4, Vitest, and Playwright.
- `backend/`: Python 3.12, FastAPI, Pydantic, httpx, Trafilatura, and pytest.
- External services configured via `backend/.env`: Groq for claim extraction and verdict judgment, Tavily for evidence search, optional Appwrite TablesDB for saving extracted claims, and optional NewsAPI/NewsData keys for extra feeds.

## Repository layout

```text
.
├── frontend/               Next.js app, unit tests, and Playwright suites
├── backend/                FastAPI service, Dockerfile, and pytest suite
├── architecture/           Architecture diagrams and design notes
├── tickets/                Feature notes and task breakdowns
├── inspired-factcheck-app/ Reference papers and open-source comparisons
├── DEPLOYMENT.md           Environment variables, quotas, and hosting notes
└── .env.example
```

## Run locally

You need Node.js (with npm) and Python 3.12.

### 1. Start the backend

```sh
cd backend
python -m venv .venv
```

Activate the virtual environment:

- macOS/Linux: `source .venv/bin/activate`
- Windows PowerShell: `.venv\Scripts\Activate.ps1`

Install packages, copy the example config, and start the server:

```sh
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Check `http://localhost:8000/health` to confirm it returns `{"status":"ok"}`.

The Live Feed works with Hacker News, Medium, and Google News RSS right away. For claim extraction and evidence checks, add your own keys to `backend/.env` (see [DEPLOYMENT.md](DEPLOYMENT.md) for every flag and timeout).

### 2. Start the frontend

In a second terminal:

```sh
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

Open `http://localhost:3000`. By default, `NEXT_PUBLIC_API_BASE_URL` points to `http://localhost:8000`.

## Run tests

Frontend unit tests, linting, typecheck, and production build:

```sh
cd frontend
npm test
npm run lint
npx tsc --noEmit
npm run build
```

Frontend Playwright tests:

```sh
cd frontend
npm run test:e2e
```

Backend unit and API tests (install dev dependencies first if needed):

```sh
cd backend
pip install -r requirements-dev.txt
pytest
```

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for Vercel frontend setup, backend hosting commands (`uvicorn` and `backend/Dockerfile`), `PUBLIC_MODE` origin checks, daily request caps, and every environment variable.
