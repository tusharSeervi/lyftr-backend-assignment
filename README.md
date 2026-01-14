# Lyftr AI Backend Assignment

A production-style FastAPI service for ingesting WhatsApp-like messages.

## Quick Start

```bash
export WEBHOOK_SECRET="your-secret-key"
make up
```

API available at http://localhost:8000

## Endpoints

- POST /webhook - Ingest messages (HMAC-SHA256 signature required)
- GET /messages - Paginated listing with filters (from, since, q)
- GET /stats - Message analytics
- GET /health/live - Liveness probe
- GET /health/ready - Readiness probe
- GET /metrics - Prometheus metrics

## Design Decisions

### HMAC Verification
Uses HMAC-SHA256 with constant-time comparison to prevent timing attacks.

### Pagination
Default limit 50, max 100. Ordering: ts ASC, message_id ASC.

### Stats
Counts messages per sender, ordered by count descending.

## Setup Used
VSCode + Claude AI assistance
