# Backend

Flask REST API with Celery for async article ingestion and NLP processing.

## Prerequisites

- Python 3.12+
- Docker & Docker Compose (for PostgreSQL and Redis)

## Setup

**1. Start PostgreSQL and Redis:**

```bash
docker compose up -d
```

**2. Create and activate a virtual environment:**

```bash
python -m venv env
source env/bin/activate      # Mac/Linux
env\Scripts\activate         # Windows
```

**3. Install dependencies:**

```bash
pip install -r requirements.txt
```

**4. Configure environment variables:**

```bash
cp .env.example .env
```

Edit `.env` with your values — see `.env.example` for all available variables.

**5. Run database migrations:**

```bash
flask db upgrade
```

## Running

Four processes need to be running simultaneously. From the `backend/` directory with the virtual environment activated:

```bash
# Terminal 1 — Flask API server
python run.py

# Terminal 2 — Celery worker (handles ingestion and NLP tasks)
celery -A celery_worker.celery_app worker --loglevel=info -Q ingestion,nlp

# Terminal 3 — Celery beat (triggers scheduled ingestion)
celery -A celery_worker.celery_app beat --loglevel=info
```

## Project structure

```
backend/
├── app/
│   ├── __init__.py        # Flask app factory
│   ├── models.py          # SQLAlchemy ORM models
│   ├── db.py              # Database instance
│   ├── db_access.py       # Database query layer
│   ├── user.py            # Auth logic (JWT, bcrypt)
│   └── tasks/
│       ├── ingest.py      # Article fetching and scraping (GNews + Firecrawl)
│       └── nlp.py         # NLP pipeline (sentiment, topics, entities, emotions)
├── auth_routes.py         # POST /auth/login, /auth/register
├── article_routes.py      # GET /articles, GET /articles/<id>, PUT /articles/<id>/bookmark
├── search_routes.py       # GET /search
├── outlet_routes.py       # GET /outlets, GET /outlets/stats
├── user_routes.py         # GET /user/bookmarks
├── filter_routes.py       # GET /filter/countries, /filter/providers
├── celery_worker.py       # Celery entry point
├── config.py              # Environment variable loading
└── run.py                 # Flask entry point
```

## Architecture

**Request flow:**
1. Frontend calls REST API routes
2. Routes query PostgreSQL via SQLAlchemy
3. Celery Beat triggers `ingest_data` on a schedule (default: hourly)
4. Ingestion fetches articles from GNews, scrapes content via Firecrawl, deduplicates, and stores them
5. NLP task processes each article — runs sentiment analysis, topic classification, entity recognition, and emotion detection — then computes a bias score

**NLP models used:**
- XLM-RoBERTa — multilingual sentiment analysis
- DeBERTa — zero-shot topic classification
- RoBERTa GoEmotions — emotion detection
- spaCy `en_core_web_sm` — named entity recognition

Model weights are downloaded on first run and cached in the `HF_HOME` directory (mounted as a Docker volume in deployment).

## Manually triggering ingestion

Useful for testing without waiting for the schedule:

```bash
celery -A celery_worker.celery_app call app.tasks.ingest.ingest_data
```

## Database migrations

```bash
flask db migrate -m "description"   # generate a new migration
flask db upgrade                    # apply migrations
flask db downgrade                  # roll back one migration
```
