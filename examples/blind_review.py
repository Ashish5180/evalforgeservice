"""Grade one answer without seeing evaluation metadata."""

import argparse
import logging
import os
import re
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evalforgeservice.client import ServiceClient

DISPLAY_FIELDS = ("prompt", "response", "reference")
# Allow line breaks and tabs, but no terminal commands or cursor controls.
UNSAFE_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\ud800-\udfff]")
MOCK_URL = "http://127.0.0.1:8765"


def read_grade() -> tuple[float, str]:
    while True:
        try:
            score = float(input("Human score (0-4): "))
            if 0 <= score <= 4:
                break
        except ValueError:
            pass
        print("Enter a number from 0 to 4.")

    while True:
        note = input("Feedback (optional): ")
        if len(note) <= 2000:
            return score, note
        print("Feedback must be at most 2000 characters.")


def status_error(response: httpx.Response) -> tuple[int, str]:
    if response.status_code in (401, 403):
        return 1, "Authentication failed. Check your service configuration."
    if response.request.method == "POST":
        return 1, "Unable to submit the review."
    if response.status_code == 404:
        try:
            body = response.json()
        except (ValueError, RecursionError):
            body = None
        if isinstance(body, dict):
            if body.get("detail") == "no ungraded results left for this reviewer":
                return 0, "No review item is available."
            if body.get("detail") == "run not found":
                return 1, "Run not found."
    return 1, "Unable to fetch the review item."


def review(client: ServiceClient, run_id: str, reviewer: str) -> int:
    item = client.next_review_item(run_id, reviewer)
    task_id = item.get("task_id") if isinstance(item, dict) else None
    if (
        not isinstance(task_id, str)
        or not task_id.strip()
        or item.get("run_id", run_id) != run_id
    ):
        print("Invalid review item received.")
        return 1

    content = {}
    for field in DISPLAY_FIELDS:
        value = item.get(field)
        text = value.replace("\r\n", "\n") if isinstance(value, str) else None
        if text is None or UNSAFE_CONTROL.search(text):
            print("Invalid review item received.")
            return 1
        content[field] = text

    print("Blind Human Review")
    for field, text in content.items():
        print(f"\n{field.title()}\n{text}")
    score, note = read_grade()
    reply = client.submit_review(run_id, reviewer, task_id, score, note)
    # Confirm the receipt belongs to this review. Never render the reply.
    if (
        not isinstance(reply, dict)
        or reply.get("run_id") != run_id
        or reply.get("task_id") != task_id
        or reply.get("reviewer") != reviewer
        or isinstance(reply.get("human_score"), bool)
        or reply.get("human_score") != score
    ):
        print("Unable to submit the review.")
        return 1
    print("Review submitted successfully.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        exit_on_error=False, allow_abbrev=False,
        description="Grade one answer. Start mock_review_server.py for --mock, "
        "or set EVALFORGE_API_KEY and optionally EVALFORGE_API_URL."
    )
    parser.add_argument(
        "--mock", action="store_true", help="Use the keyless local fixture"
    )
    parser.add_argument("--run-id", help="Existing run ID (mock default: demo)")
    parser.add_argument("--reviewer", help="Reviewer identifier (mock default: ada)")
    try:
        args, unknown = parser.parse_known_args(argv)
        if unknown:
            parser.error("Unknown arguments. See --help for usage.")
    except argparse.ArgumentError:
        parser.error("Invalid arguments. See --help for usage.")
    if args.mock:
        url, key = MOCK_URL, None
        if args.run_id is None:
            args.run_id = "demo"
        if args.reviewer is None:
            args.reviewer = "ada"
    else:
        url = os.environ.get("EVALFORGE_API_URL", "http://127.0.0.1:8000")
        key = os.environ.get("EVALFORGE_API_KEY", "").strip()
        if not key:
            parser.error("Set EVALFORGE_API_KEY for the review service.")
    if not (args.run_id or "").strip() or not (args.reviewer or "").strip():
        parser.error("Provide a non-empty --run-id and --reviewer.")

    # HTTPX logs request URLs at INFO and httpcore traces headers at DEBUG.
    names = ("httpx", "httpcore.connection", "httpcore.http11")
    loggers = [logging.getLogger(name) for name in names]
    levels = [logger.level for logger in loggers]
    try:
        for logger in loggers:
            logger.setLevel(logging.WARNING)
        with ServiceClient(url, key) as client:
            return review(client, args.run_id, args.reviewer)
    except httpx.HTTPStatusError as exc:
        code, message = status_error(exc.response)
        print(message)
        return code
    except httpx.RequestError:
        print("Unable to connect to the review service.")
    except (httpx.InvalidURL, ValueError, RecursionError):
        print("Invalid service configuration or response.")
    except (KeyboardInterrupt, EOFError):
        print("\nReview interrupted.")
    finally:
        for logger, level in zip(loggers, levels):
            logger.setLevel(level)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
