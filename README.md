# Opportunity Map — Backend

FastAPI backend for a student opportunity catalog and explainable recommendations.
The API stores profiles and opportunities in PostgreSQL and calculates personalized
match scores, skill gaps, deadlines, and suggested next steps.

Frontend: [opportunity-map-frontend](https://github.com/kirill1792/opportunity-map-frontend).

## Local setup

Requirements: Python 3.13 (the project's development version), Git, Docker with
the Docker Compose plugin, and a free local port 5432 for PostgreSQL.
Run the commands below from the backend repository root.

```bash
git clone https://github.com/kirill1792/opportunity-map-backend.git
cd opportunity-map-backend

# Only create .env if it does not already exist.
cp .env.example .env
docker compose up -d postgres
docker compose exec postgres pg_isready -U opportunity_user -d opportunity_map

python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Wait until PostgreSQL reports that it is accepting connections before starting
the API. On Windows, activate the virtual environment with
`.venv\Scripts\Activate.ps1` in PowerShell instead.

The example configuration matches the local Docker Compose database
(`opportunity_map`). If you use an existing PostgreSQL server, configure
`DATABASE_URL` in `.env` with its address and credentials. Do not commit `.env`.

OpenAPI / Swagger UI: <http://127.0.0.1:8000/docs>.

Check the API:

```bash
curl http://127.0.0.1:8000/health
```

Expected response: `{"status":"ok"}`.

The application creates missing tables on startup. It does **not** migrate
existing tables to new schemas. For this version, no database migrations are
required on a fresh PostgreSQL instance.

## Try the MVP

1. Start the frontend using its [README](https://github.com/kirill1792/opportunity-map-frontend).
2. Open the frontend sign-in page and create a student profile, or use
   `POST /dev/auth/register-profile` in Swagger.
3. Add a sample opportunity with `POST /opportunities` in Swagger.
   Example requests are in [docs/opportunities.http](docs/opportunities.http).
   They are sample records; verify dates and source details before using them
   as current opportunities. Repeating the POST creates another record.
4. Sign in with your temporary user ID and open an opportunity to see its
   personalized match result and skill gaps.

A minimal demo opportunity (fictional):

```bash
curl -X POST http://127.0.0.1:8000/opportunities \
  -H 'Content-Type: application/json' \
  -d '{
    "title": "Demo: Data Science Workshop",
    "description": "Fictional opportunity for testing the recommendation engine.",
    "source_url": "https://example.com/",
    "type": "event",
    "field": "data_science",
    "format": "online",
    "level": "beginner",
    "required_skills": {"python": 2},
    "nice_to_have_skills": {"sql": 1},
    "tags": ["data_science"]
  }'
```

The example intentionally has no deadline and is not a real event.

## API overview

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health | Health check |
| POST | /dev/auth/register-profile | Create a test user and profile |
| POST | /dev/auth/login-by-id | Temporary login |
| GET, PUT | /profile/me | Read or edit the current profile |
| GET | /opportunities | Catalog, optionally with personalized scores |
| GET | /opportunities/{id} | Opportunity and optional personal match |
| POST | /opportunities | Create an opportunity |
| PATCH | /opportunities/{id} | Update an opportunity |
| DELETE | /opportunities/{id} | Deactivate an opportunity |

Personalized requests use the temporary `X-Dev-User-Id` header. The catalog
accepts `type`, `format`, `level`, `field`, `search`, `offset`, and `limit`
query parameters. The DELETE endpoint returns 204 without a response body.

**Local development only:** the current dev-ID login is not secure
authentication, and opportunity mutation endpoints are not access-controlled.
Do not expose this version publicly or store real sensitive user data.

## Tests

```bash
python -m unittest discover -s tests -v
```

These regression tests cover partial-update validation and recommendation
categories. They do not require a running database.

To stop the API, press Ctrl+C. To stop PostgreSQL while preserving its data:

```bash
docker compose down
```

Do not use `docker compose down -v` unless you intend to delete the database volume.
