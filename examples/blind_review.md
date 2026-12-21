# Blind human review

Grade one existing answer without seeing model or judge metadata. Run the
commands from the repository root with Python 3.11+ and the virtual environment
from [CONTRIBUTING.md](../CONTRIBUTING.md).

## Try it locally

Start the **example fixture only** in one terminal:

```bash
.venv/bin/python examples/mock_review_server.py
```

In another terminal:

```bash
.venv/bin/python examples/blind_review.py --mock
```

```text
Blind Human Review

Prompt
What is the capital of India?

Response
New Delhi.

Reference
New Delhi is the capital of India.
Human score (0-4): 4
Feedback (optional): Accurate and complete.
Review submitted successfully.
```

Scores can be decimal from 0 through 4 inclusive. Press Enter to skip
feedback or enter up to 2,000 characters. Invalid input prompts a retry.
Ctrl-C or EOF during input cancels the review.

The fixture serves one synthetic item for run `demo` at `127.0.0.1:8765`.
Run the client again to see the empty queue. Use `--reviewer bob` to try
another reviewer (default `ada`), or restart the fixture to clear its
in-memory state. Stop it with Ctrl-C. Mock mode ignores the service URL
and key environment variables. It needs no key, database or external calls.

## Review a real run

Set `EVALFORGE_API_KEY` securely in your environment to a submitter key.
Set `EVALFORGE_API_URL` to a trusted HTTPS service for remote use
(default `http://127.0.0.1:8000`). Replace the sample ID with a finished
or interrupted run and use a nonblank reviewer identifier.

```bash
.venv/bin/python examples/blind_review.py --run-id example-run --reviewer ashish
```

Both the fixture and service use these paths. Only the service requires
the `X-Api-Key` header, supplied by `ServiceClient`.

- `GET /runs/{run_id}/review/next?reviewer={reviewer}` fetches one item.
- `POST /runs/{run_id}/reviews` records `reviewer`, `task_id`, `human_score` and `note`.

Reviewing existing results needs no provider key, makes no model or judge
calls and consumes no evaluation quota. A real submission persists a review.

## Security and limits

- Only string values for `prompt`, `response` and `reference` are displayed.
  The CLI rejects terminal control sequences and keeps the task ID internal.
  It checks the submission receipt without displaying it, ignores judge score
  and agreement, and uses fixed messages for service errors.
- Approved text can itself identify a model or contain confidential information.
  Check content before review. Real reviewer IDs and notes can appear in public
  review and calibration data. Keep sensitive information out of feedback.
- This example provides no production authentication or isolation boundary.
  Keep the fixture on loopback and never commit real keys.

## Offline tests

```bash
PYTHONPATH=. .venv/bin/python -m pytest tests/test_blind_review.py -v
```
