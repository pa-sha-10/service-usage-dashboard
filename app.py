from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse

from data_loader import ROWS, summary

app = FastAPI(title="Service usage")
LAST = date.fromisoformat(max(r["date"] for r in ROWS))


def selection(
    service: str = "",
    start_date: date | None = None,
    end_date: date | None = None,
    q: str = "",
):
    start, end = start_date or date.min, end_date or LAST
    if start > end:
        raise HTTPException(422, "Start date must be on or before end date")
    rows = [
        r
        for r in ROWS
        if start <= date.fromisoformat(r["date"]) <= end
        and (not service or r["service"] == service.lower())
        and q.strip().lower() in (r["service"] + " " + r["region"])
    ]
    return rows, end


Selection = Annotated[tuple[list[dict], date], Depends(selection)]


@app.get("/api/usage")
def usage(selected: Selection):
    return selected[0]


@app.get("/api/summary")
def overview(selected: Selection):
    return summary(*selected)


@app.get("/")
def index():
    return FileResponse(Path(__file__).parent / "static/index.html")
