"""Unit tests for the ERD guard's changed-file policy."""

import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_erd_updated.py"
spec = importlib.util.spec_from_file_location("check_erd_updated", SCRIPT)
assert spec is not None and spec.loader is not None
guard: ModuleType = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


@pytest.mark.parametrize(
    ("paths", "expected"),
    [
        ([], False),
        (["README.md"], False),
        (["backend/app/models/user.py"], True),
        (["backend/migrations/versions/0002.py"], True),
        (["backend/app/models/nested/example.py"], True),
        (["backend/app/models.py"], False),
        (["backend/app/models_extra/user.py"], False),
        (["backend/app/models/user.py", "docs/architecture/erd.md"], False),
        (["backend/migrations/versions/0002.py", "docs/architecture/erd.md"], False),
        (["docs/architecture/erd.md"], False),
    ],
)
def test_changed_paths_policy(paths: list[str], expected: bool) -> None:
    assert guard.requires_erd_update(paths) is expected