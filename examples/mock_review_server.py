"""Loopback example fixture only. One synthetic result per reviewer."""

import sys
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Query

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evalforgeservice.schemas import (
    ReviewNextResponse,
    ReviewSubmitRequest,
    ReviewSubmitResponse,
)

app = FastAPI(title="Blind review example fixture only")
reviewed: set[str] = set()
item = ReviewNextResponse(
    run_id="demo", task_id="sample-task", suite="factuality", language="en",
    prompt="What is the capital of India?", response="New Delhi.",
    reference="New Delhi is the capital of India.", remaining=0,
)


@app.get("/runs/{run_id}/review/next")
def next_item(run_id: str, reviewer: str = Query(min_length=1)) -> ReviewNextResponse:
    if run_id != item.run_id:
        raise HTTPException(404, "run not found")
    if reviewer in reviewed:
        raise HTTPException(404, "no ungraded results left for this reviewer")
    return item


@app.post("/runs/{run_id}/reviews")
def submit(run_id: str, payload: ReviewSubmitRequest) -> ReviewSubmitResponse:
    if run_id != item.run_id:
        raise HTTPException(404, "run not found")
    if payload.task_id != item.task_id:
        raise HTTPException(404, "task result not found in this run")
    reviewed.add(payload.reviewer)
    judge_score = 3.5
    return ReviewSubmitResponse(
        run_id=run_id, task_id=item.task_id, reviewer=payload.reviewer,
        human_score=payload.human_score, judge_score=judge_score,
        agrees_with_judge=abs(payload.human_score - judge_score) <= 1,
    )


if __name__ == "__main__":
    print("Example fixture only at http://127.0.0.1:8765", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=8765, access_log=False)
