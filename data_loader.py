import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path


def clean(records):
    rows, seen = [], {}
    quality = Counter(input_rows=len(records))
    for original in records:
        row = original.copy()
        name = row["service"].strip().lower()
        quality["normalized_names"] += name != row["service"]
        row["service"] = name
        date.fromisoformat(row["date"])
        key = row["date"], name, row["region"]
        if key in seen:
            quality["duplicates" if seen[key] == row else "conflicts"] += 1
            continue
        seen[key] = row.copy()
        if row.get("p95_ms") is None:
            quality["missing_latency"] += 1
            row["p95_ms"] = None
        if row["cost_usd"] < 0:
            quality["negative_cost"] += 1
            row["cost_usd"] = None
        rows.append(row)
    quality["included"] = len(rows)
    return rows, dict(quality)


ROWS, QUALITY = clean(
    json.loads(Path(__file__).with_name("service-usage.json").read_text())
)


def metrics(rows):
    requests = sum(r["requests"] for r in rows)
    errors = sum(r["errors"] for r in rows)
    costs = [r["cost_usd"] for r in rows if r["cost_usd"] is not None]
    return {
        "requests": requests,
        "errors": errors,
        "error_rate": 100 * errors / requests if requests else None,
        "cost_usd": round(sum(costs), 2) if costs else None,
    }


def compare(rows, end):
    weeks = [[], []]
    for row in rows:
        age = (end - date.fromisoformat(row["date"])).days
        if 0 <= age < 14:
            weeks[age // 7].append(row)
    if any(len({r["date"] for r in week}) < 7 for week in weeks):
        return None
    current, prior = (metrics(w)["error_rate"] for w in weeks)
    if current is None or prior is None:
        return None
    return {"current": current, "prior": prior, "change": current - prior}


def summary(rows, end):
    groups = defaultdict(list)
    for row in rows:
        groups[row["service"]].append(row)
    services = []
    for name, group in groups.items():
        samples = [r["p95_ms"] for r in group if r["p95_ms"] is not None]
        services.append(
            dict(
                service=name,
                region=", ".join(sorted({r["region"] for r in group})),
                **metrics(group),
                peak_p95=max(samples, default=None),
                week=compare(group, end),
            )
        )
    comparisons = [s for s in services if s["week"]]
    worst = max(comparisons, key=lambda s: s["week"]["change"], default=None)
    return dict(
        **metrics(rows),
        services=services,
        data_quality=QUALITY,
        alert=worst if worst and worst["week"]["change"] >= 0.1 else None,
    )
