# Finomaly reviewer verification

**Scope:** Source candidate from GitHub main at `db8546a`, tested locally with Python 3.12, Node.js 24, SQLite and Chromium. No bank/customer data.

| Check | Result |
| --- | --- |
| Backend unittest suite | Includes amount-policy boundaries, real persistence, dashboard summaries and explicit admin bootstrap |
| Frontend | Lint, production bundle build and four existing filter utility tests passed |
| Fresh SQLite + Chromium | Created one local admin, signed in, verified anonymous requests were denied, and saw the dashboard update without a reload after real API ingestion |
| Analyst records | Verified a below-threshold transaction, a matching alert, an unassessed foreign-currency transaction, idempotent replay, and an API-created investigation closed as a false positive |
| Narrow viewport | Mobile workspace navigation remained usable in Chromium |

The smoke uses synthetic requests against a disposable, initially empty database. Alerts and investigations are created by the running API, not seeded in advance. The UI has no example data fallback. The amount rule is optional and not an ML prediction.

To repeat the browser smoke, install the README's backend and frontend dependencies plus the Python Playwright package and its Chromium browser, then run:

```sh
python -m pip install playwright
python -m playwright install chromium
python backend/scripts/reviewer_smoke.py
```

With an existing Playwright-compatible Chromium binary, set `FINOMALY_CHROMIUM` to its absolute path. The smoke uses loopback ports 8931 and 8932, generates one disposable password and signing key, and stops the local services when it exits.

## Open release gates

- Add reviewed schema migrations and verify first deployment, rollback and backup/restore on PostgreSQL. Local schema creation is for review only.
- Validate production scoring with approved data, monitored durable jobs, and agreed model quality requirements. The verified amount rule is synchronous and scoped to the configured currency.
- Verify least-privilege roles, operational monitoring, dependency maintenance, and load before running against any real financial data. The review UI reads persisted records; it does not imply the full analyst action workflow is production-approved.
