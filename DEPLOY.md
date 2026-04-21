# Deployment Guide

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) (v24+)
- [Docker Compose](https://docs.docker.com/compose/install/) (v2.20+)

## Services

| Service | URL | Description |
|---|---|---|
| Frontend | http://localhost:3000 | Main web application |
| Backend API | http://localhost:5000 | REST API |
| Flower | http://localhost:5555 | Background task monitor |

## Setup

### 1. Configure environment variables

You need two `.env` files.

**Top-level `.env`** (next to `docker-compose.deploy.yml`) — controls the database:

```
DB_USER=your_db_username
DB_PASSWORD=your_db_password
DB_NAME=articlesdb
DB_PORT=5432
```

**`backend/.env`** — controls the application. Copy the example and fill in your values:

```bash
cp backend/.env.example backend/.env
```

Then edit `backend/.env`:

| Variable | Description |
|---|---|
| `FIRECRAWL_API_KEY` | API key for Firecrawl (article ingestion) |
| `GNEWS_API_KEY` | API key for GNews (article ingestion) |
| `JWT_SECRET_KEY` | Secret key for authentication — use a long random string |
| `INGEST_SCHEDULE_SECONDS` | How often to fetch new articles in seconds (default: 3600, minimum recommended: 600) |
| `TARGET_NUM_ARTICLES` | Number of articles to fetch per run (default: 10, maximum recommended: 25) |

### 2. Start the application

```bash
docker compose -f docker-compose.deploy.yml up -d
```

On first run, Docker will build the images — this may take several minutes as it downloads the NLP model weights.

### 3. Verify everything is running

```bash
docker compose -f docker-compose.deploy.yml ps
```

All services should show a status of `running`. You can also open http://localhost:5555 to see background task activity.

## Stopping the application

```bash
docker compose -f docker-compose.deploy.yml down
```

This stops all containers but preserves the database and model cache. To also delete all stored data:

```bash
docker compose -f docker-compose.deploy.yml down -v
```

## Updating to a new version

```bash
docker compose -f docker-compose.deploy.yml down
docker compose -f docker-compose.deploy.yml up -d --build
```
