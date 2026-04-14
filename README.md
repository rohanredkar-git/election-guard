# capstone-project-26t1-9900-w09c-almond

# Backend Setup & Running Guide

## Prerequisites

- Python 3.12+
- Docker & Docker Compose
- Redis (via Docker)
- PostgreSQL (via Docker)

---

## 1. Environment Setup

Create a `.env.dev` file in the `backend/` directory:

```env
DB_USER=username
DB_PASSWORD=password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=articlesdb
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
GNEWS_API_KEY=your_key_here
FIRECRAWL_API_KEY=your_key_here
JWT_KEY=my_super_secure_secret_key12345
```

---

## 2. Install Dependencies

```bash
cd backend
python -m venv env
source env/bin/activate      # Mac/Linux
env\Scripts\activate         # Windows
pip install -r requirements.txt
```

---

## 3. Start Database & Redis

Make sure to run from root directory

```bash
cd ..
docker-compose up -d
```

This starts:

- PostgreSQL on port `5432`
- Redis on port `6379`

---

## 4. Run the Backend

All commands should be run from the `backend/` directory with the virtual environment activated.

**Terminal 1 — Flask server:**

```bash
python run.py
```

**Terminal 2 — Celery worker:**

```bash
celery -A celery_worker.celery_app worker --loglevel=info -Q ingestion,nlp
```

**Terminal 3 — Celery beat (scheduled tasks):**

```bash
celery -A celery_worker.celery_app beat --loglevel=info
```

### Manually triggering the ingestion pipeline for testing purposes

```bash
cd backend
celery -A celery_worker.celery_app call app.tasks.ingest.ingest_data
```
