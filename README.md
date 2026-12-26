# C-Budgets — Secure AI Budgeting App (UK/EU GDPR)

High-security, UK/EU GDPR-compliant personal budgeting application built with **Flutter** and a dedicated **FastAPI + PostgreSQL 16** backend.

> **Zero Direct Database Exposure:** Flutter communicates exclusively with the FastAPI backend over HTTPS (TLS 1.3). All database queries, Open Banking secrets, webhook signatures, pre-signed object storage permissions, and AI calls live strictly server-side.

## Repository Layout

- [`/backend`](./backend) — Python 3.11 FastAPI API, SQLAlchemy 2.0 async ORM (`DECIMAL(14,2)` exact math), Alembic migrations, envelope encryption (`AES-256-GCM`), PII-masked structured logging, TrueLayer UK/EU Open Banking integration (+ sandbox simulator), S3/R2 pre-signed upload flow, Azure Document Intelligence OCR adapter (+ deterministic local parser), `±3d` auto-reconciliation, SQL window recurring charge detector, PII-redacted citation-backed AI coach, GDPR export/erasure, and Redis background worker.
- [`/mobile`](./mobile) — Hardened Flutter (Dart) MVVM + Repository client with `dio` + conditional TLS certificate pinning, `flutter_secure_storage`, `local_auth` biometric lock, background/inactivity privacy blur, Android `FLAG_SECURE`, integer minor-unit (`Money`) arithmetic, and obfuscated release build script.
- [`docker-compose.yml`](./docker-compose.yml) — Local UK/EU-equivalent stack: PostgreSQL 16 (`localhost:5433`), Redis (`6379`), LocalStack S3 `eu-west-2` (`4566`), FastAPI API (`8000`), async worker, and Flutter Web (`8080`).

## Quick Start

### 1. Local Docker Stack (Recommended)
```bash
cp .env.example .env
docker compose up --build -d
```
- **API Docs (OpenAPI):** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/healthz
- **LocalStack S3 Endpoint:** http://localhost:4566 (`eu-west-2`, bucket auto-created as `cbudgets-private-uk`)
- **Flutter Web (after `cd mobile && flutter build web`):** http://localhost:8080

### 2. Backend Local Development & Tests (`uv`)
```bash
cd backend
uv sync --all-extras
uv run pytest -v
uv run uvicorn app.main:app --reload --port 8000
```

### 3. Flutter Mobile Development & Tests
```bash
cd mobile
flutter pub get
flutter analyze
flutter test
flutter run --dart-define=API_BASE_URL=http://localhost:8000
```

### 4. Hardened Release Builds (Obfuscated)
```bash
cd mobile
./scripts/build_release_hardened.sh
```

## Core `/v1` API Contract

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/v1/banking/link-token` | Generate TrueLayer Open Banking link token |
| `POST` | `/v1/banking/callback` | Exchange auth code, envelope-encrypt tokens, trigger initial sync |
| `POST` | `/v1/uploads/presign` | Validate MIME/size and return ~5 min S3/R2 pre-signed `PUT` URL |
| `POST` | `/v1/uploads/{id}/process` | Run/enqueue OCR line-item extraction & reconciliation |
| `GET` | `/v1/transactions` | Paginated transactions with category, bucket, and date filters |
| `PATCH` | `/v1/transactions/{id}` | Update category/bucket & optionally save self-learning rule |
| `GET` | `/v1/insights/saving-tips` | Deterministic alerts, recurring price hikes, safe-to-save & cited AI tips |
| `GET` | `/v1/users/me/export` | GDPR Art. 20 portability export (`json` / `csv`) |
| `DELETE` | `/v1/users/me` | GDPR Art. 17 cascade erasure (revoke tokens, purge S3 files, delete DB rows) |
