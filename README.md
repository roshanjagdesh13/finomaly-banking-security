# Finomaly

Finomaly is a portfolio project for transaction monitoring and fraud investigation. The React frontend polls an authenticated FastAPI endpoint every 15 seconds. Metrics come from persisted records, and the UI shows empty and failed states instead of sample totals.

![Running Finomaly dashboard using synthetic demonstration records](docs/finomaly-dashboard.png)

Captured from a local dashboard run with synthetic records. The screenshot predates the reviewer update to the navigation and API status footer; it is not customer data, a hosted service, or evidence of model accuracy.

## Review locally

Install Python 3.12 and Node.js 24 (with npm). The local setup uses SQLite; you do not need PostgreSQL, Docker, Redis, a model download, or API keys. Start in the project folder, where this README lives.

**macOS / Linux (Bash)**

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/requirements/base.txt
cd backend
mkdir -p ../.finomaly-local
export DATABASE_URL='sqlite+aiosqlite:///../.finomaly-local/review.sqlite'
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
export DEBUG=false
export CORS_ORIGINS='["http://localhost:3000","http://127.0.0.1:3000"]'
# Optional demonstration rule. Use both variables, or omit both:
export REVIEW_AMOUNT_CURRENCY=USD
export REVIEW_AMOUNT_THRESHOLD=500.00
python scripts/init_db.py --username reviewer --email reviewer@example.com
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements/base.txt
New-Item -ItemType Directory -Path .finomaly-local -Force | Out-Null
$env:DATABASE_URL = "sqlite+aiosqlite:///../.finomaly-local/review.sqlite"
$env:SECRET_KEY = (& .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))")
$env:DEBUG = "false"
$env:CORS_ORIGINS = '["http://localhost:3000","http://127.0.0.1:3000"]'
# Optional demonstration rule. Use both variables, or omit both:
$env:REVIEW_AMOUNT_CURRENCY = "USD"
$env:REVIEW_AMOUNT_THRESHOLD = "500.00"
Set-Location backend
..\.venv\Scripts\python.exe scripts/init_db.py --username reviewer --email reviewer@example.com
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Choose your own admin password at the hidden prompt. Bootstrap doesn't create a demo account or replace an existing user. Keep the same database path and use a protected, stable signing secret if you need sessions to survive restarts. Do not commit either.

In another terminal, from the project folder:

```sh
npm ci --prefix frontend
export VITE_API_BASE_URL=http://127.0.0.1:8000
npm run dev --prefix frontend -- --host 127.0.0.1 --port 3000 --strictPort
```

On Windows, instead of the `export` line, run `$env:VITE_API_BASE_URL = "http://127.0.0.1:8000"`. If PowerShell blocks `npm.ps1`, use `npm.cmd` in those two commands.

Open [Finomaly](http://127.0.0.1:3000/login) and sign in with your newly created account. The [local API docs](http://127.0.0.1:8000/docs) list available requests. An empty dashboard is expected until the database has records. Set `VITE_FINOMALY_DEMO=true` before starting the frontend if you are entering synthetic demo records.

## Try the core flow

In the local API docs, sign in through `POST /api/v1/auth/login` using the local account. Copy the returned access token into **Authorize** without adding a second Bearer prefix. Submit a synthetic deposit with `POST /api/v1/transactions`, for example:

```json
{"transaction_id":"local-review-001","transaction_type":"deposit","amount":"500.00","currency":"USD"}
```

Pick a new transaction ID for each new test. With the optional USD 500 policy above, the example generates a recorded alert, and the dashboard updates on its next poll. The alert's numeric `id` can open an investigation through `POST /api/v1/investigations`; the resulting case can be closed with an outcome through the same API. View both records in the UI.

Amounts below the configured threshold in the same currency are assessed without generating an alert. Other currencies, or all records when the policy is off, remain **Not assessed**. This is a configurable triage rule, not proof of fraud or an ML prediction.

## Verification

- Backend: set a local test-only `SECRET_KEY`, run from `backend/`: `python -m unittest discover -s tests -v`. For pytest, install `requirements/test.txt`.
- Frontend: `npm run lint --prefix frontend`, `npm run build --prefix frontend`, and `node --test frontend/tests/transactionFilters.test.mjs`.
- [GitHub Actions](.github/workflows/) includes a PostgreSQL connectivity job. That is not a production deployment test.

See [review evidence and scope](docs/reviewer-verification.md) for the browser smoke test and the remaining release gates.

## Release limits

- This is a portfolio project, not a bank integration. Never put real customer information in the reviewer instance.
- This release evaluates the optional local amount rule during ingestion. Durable asynchronous scoring, real-time event streaming and validated ML accuracy are not included in this verification.
- The local bootstrap creates a fresh schema. Versioned production migrations, isolated PostgreSQL provisioning, secrets, backups, load tests, and operations verification are release gates. The existing Compose file is a development scaffold, not a reviewed production deployment.
- Load model artifacts only from a trusted directory. To evaluate a versioned artifact set, use `ML_MODEL_PATH` and `ML_ARTIFACT_VERSION` and test the new model before promotion.

### Versioned schema (fresh database only)

Initialize a newly provisioned isolated database using `alembic upgrade head` from `backend/`, after setting its `DATABASE_URL` and a local signing key. Verify it with `alembic check`; then bootstrap the administrative account using the instructions above. The initial migration is not a data migration for existing installations. Existing databases created by the earlier bootstrap must be backed up and reviewed for schema equality before any migration or stamp; never downgrade a populated database. The initial schema downgrade intentionally drops its tables and is tested only on fresh disposable databases. Production restore/rollback testing is still required.

The development Compose scaffold now requires explicit `POSTGRES_PASSWORD` and `SECRET_KEY` values and binds its development ports to loopback. It remains a development scaffold; no production stack or broker/model lifecycle is certified.

### ML release gate

The checked-in repository has no approved trained model artifacts or representative labeled dataset. The local threshold rule is explicitly separate from ML. Synthetic fixture generation requires `--confirm-synthetic`, `ENVIRONMENT=testing` and a dedicated non-production database; generated transaction references and metadata are marked synthetic, so the training/evaluation loader excludes them. Unknown fraud outcomes are excluded, not classified as legitimate. The training script requires confirmed outcomes of both classes and a chronological validation split; independent evaluation requires a saved training manifest and later labeled transactions, separate from data used in training/validation. Synthetic tests verify the software contract only. Never report synthetic scores as banking performance or make this system a production decision engine.
