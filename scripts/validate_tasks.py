"""Validate every tasks_*.json file and report counts by suite and language."""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evalforgeservice.engine.tasks import DATA_DIR, REQUIRED_KEYS, Task


def validate_row(item: dict, seen: set[str]) -> list[str]:
    task_id = item.get("id")
    if not isinstance(task_id, str) or not task_id.strip():
        return ["missing or invalid task id"]

    problems = [f"{task_id}: duplicate task id"] if task_id in seen else []
    seen.add(task_id)
    missing = REQUIRED_KEYS - item.keys()
    if missing:
        return problems + [f"{task_id}: missing {', '.join(sorted(missing))}"]

    # Task.validate calls strip() on both fields.
    for key in ("prompt", "reference"):
        if not isinstance(item[key], str):
            return problems + [f"{task_id}: {key} must be a string"]
    task = Task(**{key: item[key] for key in REQUIRED_KEYS})
    return problems + task.validate()


def label(value: object) -> str:
    return value if isinstance(value, str) and value.strip() else "(unknown)"


def main() -> int:
    suites = Counter()
    languages = Counter()
    invalid = 0
    seen = set()
    file_errors = 0
    for path in sorted(DATA_DIR.glob("tasks_*.json")):
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(rows, list):
                raise ValueError("expected a JSON list of tasks")
        except (OSError, ValueError) as exc:
            print(f"{path.name}: {exc}", file=sys.stderr)
            file_errors += 1
            continue

        for index, item in enumerate(rows, start=1):
            if isinstance(item, dict):
                problems = validate_row(item, seen)
            else:
                problems = ["expected a task object"]
                item = {}
            suites[label(item.get("suite"))] += 1
            languages[label(item.get("language"))] += 1
            if problems:
                invalid += 1
                for problem in problems:
                    print(f"{path.name} (row {index}): {problem}", file=sys.stderr)

    for title, counts in (("Category (suite)", suites), ("Language", languages)):
        print(f"{title:<18} {'Tasks':>6}")
        for name, count in sorted(counts.items()):
            print(f"{name:<18} {count:>6}")
        print()

    total = suites.total()
    task_label = "task" if total == 1 else "tasks"
    error_label = "file error" if file_errors == 1 else "file errors"
    print(f"{total} {task_label}, {invalid} invalid, {file_errors} {error_label}")
    if not total:
        print(f"No tasks found in {DATA_DIR}", file=sys.stderr)
    return 1 if not total or invalid or file_errors else 0


if __name__ == "__main__":
    sys.exit(main())
