"""Exercise the offline validation report as a contributor would run it."""

import json
import os
import subprocess
import sys
from pathlib import Path

from conftest import FIXTURE_TASKS

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "validate_tasks.py"


def run_report(directory):
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        env={**os.environ, "EVALFORGE_TASKS_DIR": str(directory)},
        cwd=directory, capture_output=True, text=True, encoding="utf-8",
    )


def write_tasks(path, rows):
    path.write_text(json.dumps(rows), encoding="utf-8")


def test_counts_every_file_by_suite_and_language(tmp_path):
    first = FIXTURE_TASKS[0]
    second = FIXTURE_TASKS[1]
    write_tasks(tmp_path / "tasks_b.json", [dict(first, id="other"), second, dict(second, id="fourth")])
    write_tasks(tmp_path / "tasks_a.json", [first, dict(first, id="third", language="yo")])
    write_tasks(tmp_path / "unrelated.json", [first])

    report = run_report(tmp_path)

    assert report.returncode == 0, report.stderr
    assert [" ".join(line.split()) for line in report.stdout.splitlines() if line.strip()] == [
        "Category (suite) Tasks", "coding 2", "reasoning 3",
        "Language Tasks", "en 4", "yo 1",
        "5 tasks, 0 invalid, 0 file errors",
    ]


def test_reports_all_bad_ids_and_counts_each_invalid_row_once(tmp_path):
    first = FIXTURE_TASKS[0]
    write_tasks(tmp_path / "tasks_a.json", [
        first, dict(first, id="blank", prompt=" ", reference="", language="yo"),
    ])
    write_tasks(tmp_path / "tasks_b.json", [
        first, {"id": "incomplete"}, dict(first, id="bad-type", prompt=None),
    ])

    report = run_report(tmp_path)

    assert report.returncode == 1
    assert "5 tasks, 4 invalid" in report.stdout
    lines = [" ".join(line.split()) for line in report.stdout.splitlines()]
    assert "reasoning 4" in lines
    assert "en 3" in lines
    assert "yo 1" in lines
    assert lines.count("(unknown) 1") == 2
    assert "blank: empty prompt" in report.stderr
    assert "blank: empty reference" in report.stderr
    assert "REA-F1: duplicate task id" in report.stderr
    assert "incomplete: missing" in report.stderr
    assert "bad-type: " in report.stderr
    assert "Traceback" not in report.stderr


def test_bad_files_and_non_object_entries_do_not_hide_later_tasks(tmp_path):
    (tmp_path / "tasks_a.json").write_text("[", encoding="utf-8")
    write_tasks(tmp_path / "tasks_b.json", {})
    write_tasks(tmp_path / "tasks_c.json", [None, FIXTURE_TASKS[0]])

    report = run_report(tmp_path)

    assert report.returncode == 1
    assert "tasks_a.json" in report.stderr
    assert "tasks_b.json" in report.stderr
    assert "tasks_c.json" in report.stderr
    assert "2 tasks, 1 invalid, 2 file errors" in report.stdout
    assert "Traceback" not in report.stderr


def test_empty_directory_is_not_a_successful_check(tmp_path):
    report = run_report(tmp_path)

    assert report.returncode == 1
    assert "No tasks found" in report.stderr


def test_file_error_fails_even_when_all_loaded_tasks_are_valid(tmp_path):
    write_tasks(tmp_path / "tasks_good.json", [FIXTURE_TASKS[0]])
    (tmp_path / "tasks_bad.json").write_bytes(b"\xff")

    report = run_report(tmp_path)

    assert report.returncode == 1
    assert "1 task, 0 invalid, 1 file error" in report.stdout
    assert "tasks_bad.json" in report.stderr
