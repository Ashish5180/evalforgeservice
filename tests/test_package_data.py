from pathlib import Path

from evalforgeservice.config import Settings
from evalforgeservice.taskstore import tasks_dir_for


def test_default_tasks_dir_contains_task_files():
    directory = tasks_dir_for(Settings(tasks_dir=""))
    assert directory.is_dir()
    assert sorted(path.name for path in directory.glob("tasks_*.json"))


def test_pyproject_forces_task_data_into_package():
    root = Path(__file__).resolve().parent.parent
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    names = sorted(path.name for path in (root / "data").glob("tasks_*.json"))
    assert names
    for name in names:
        assert text.count(f"data/{name}") >= 2
        assert f"evalforgeservice/data/{name}" in text
