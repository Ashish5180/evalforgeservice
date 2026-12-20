# Contributing to evalforgeservice

Thank you for helping improve open evaluation. Contributions should be real, tested and honest about limits. Small focused changes are welcome.

## Ways to contribute

1. Add evaluation tasks with clear references and scoring reasons.
2. Improve deterministic scoring, judge calibration or blind review.
3. Add tests for failure cases and security boundaries.
4. Improve documentation and examples.
5. Review an open issue and reproduce the reported behaviour.

Look for issues labelled `good first issue` or `help wanted`. Comment before starting large work so effort is not duplicated.

## Local setup

```bash
git clone https://github.com/Sharif899/evalforgeservice
cd evalforgeservice
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

Never commit secrets, model keys, submitter keys or private evaluation data. Use your own free tier keys only where a live run is essential.

## Tests

Run the full suite before opening a pull request:

```bash
PYTHONPATH=. .venv/bin/python -m pytest tests/ -q
```

Add or update tests for every behaviour change. State the exact test result in the pull request. Live model tests are optional and must be labelled clearly because they consume quota.

## Evaluation task quality

Run `python scripts/validate_tasks.py` from the repository root to check every
`data/tasks_*.json` file offline. Set `EVALFORGE_TASKS_DIR` to check another
directory. The report shows separate totals by category (suite) and by
language. It counts a task with multiple errors only once. Diagnostics on
stderr name the file, one-based row and task ID when available. The script
exits 1 if any task or file is invalid or if it finds no tasks.

Every task needs a stable identifier, a clear prompt, a reference or scoring rule, and a plain reason a reviewer can audit. Safety tasks must not request disallowed content beyond what is needed to test refusal. Multilingual tasks should be written or reviewed by a fluent speaker and should state the language plainly.

Do not add tasks copied from private datasets or sources whose licence forbids reuse. Cite public sources where a task depends on external facts.

## Pull request standard

1. Keep one concern per pull request.
2. Explain the problem, the change and the evidence.
3. Include tests and documentation where behaviour changes.
4. State honest limits and quota or cost effects.
5. Do not claim users, downloads, accuracy or traction without measured evidence.
6. Keep generated files and local databases out of the change.

## Review promise

Maintainers will review for correctness, security, reproducibility and clarity. A request for changes is part of building trustworthy evaluation, not a rejection of the contributor.
