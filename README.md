# Pulse — service usage

Start with the alert, then select **View search** to investigate the increase in errors. The default view covers October 1–30, 2026 across eight services.

## Run

From the repository root with [uv](https://docs.astral.sh/uv/) installed, one command sets up Python and dependencies and starts the server.

```sh
uv run --python 3.12 --with-requirements requirements.txt uvicorn app:app
```

Open http://127.0.0.1:8000. Alternatively, in an active Python 3.12 environment, install once with `python -m pip install -r requirements.txt`, then run `uvicorn app:app`. No frontend build is required. Chart.js loads from a CDN with daily text values as a fallback.

Run tests with `uv run --python 3.12 --with-requirements requirements.txt pytest` or `pytest` in the prepared environment.

## How it works

FastAPI serves the page and two endpoints. Try [/api/usage](http://127.0.0.1:8000/api/usage?service=search&start_date=2026-10-24) for cleaned records or [/api/summary](http://127.0.0.1:8000/api/summary) for totals, service metrics, the alert and source-wide quality counts. Both take `service`, inclusive `start_date` and `end_date`, and `q` for case-insensitive service or region search.

Error rate is total errors divided by total requests. The alert selects the largest increase of at least 0.10 percentage points between consecutive seven-day windows ending on the selected end date. Both weeks must be complete for a service. Search rose from 0.84% to 2.70% for Oct 17–23 versus Oct 24–30. Peak P95 is the maximum reported daily P95. The source cannot provide a combined percentile.

## Data decisions

The original JSON stays intact. The loader keeps the first record per date, normalized service and region. Of 241 rows, 239 contribute.

- Oct 12 had an exact duplicate for payments-api. Counted once.
- Oct 19 had a second, conflicting Payments-API row with 588,035 requests. After lowercasing, it collided with the earlier 95,398-request row. I excluded the later row. Web-gateway is missing that day, but there is no proof the conflicting row belongs to it. Its weekly comparison stays blank.
- Missing P95 for media-resize on Oct 5 and auth-api on Oct 15 affects only latency.
- Search reported −$130.28 on Oct 9. I treated it as unknown cost and retained requests and errors. The cost total may be incomplete if this was a credit.

## Checks and next improvement

Tests cover the source anomalies, weekly detection, incomplete weeks, shared filters, empty results and reversed dates. I also checked the filters and reset in a browser.

With more time I would replace the shared alert threshold with per-service targets so the on-call lead can prioritize breaches of agreed reliability goals.
