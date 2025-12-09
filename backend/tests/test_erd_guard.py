"""Unit tests for the ERD guard's changed-file policy."""

import importlib.util
import subprocess
import sys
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


def test_guard_against_real_git_history(tmp_path: Path) -> None:
    """Exercise the CLI against isolated commits, not the user's repository."""

    def git(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                "git", "-c", "user.name=ERD Test", "-c", "user.email=test@example.com",
                "-c", "commit.gpgsign=false", *args,
            ],
            cwd=tmp_path,
            check=True,
            capture_output=True,
            text=True,
        )

    def check(base: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--base", base],
            cwd=tmp_path,
            check=False,
            capture_output=True,
            text=True,
        )

    git("init", "-q")
    erd = tmp_path / "docs" / "architecture" / "erd.md"
    erd.parent.mkdir(parents=True)
    erd.write_text("initial diagram\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "base")
    base = git("rev-parse", "HEAD").stdout.strip()

    model = tmp_path / "backend" / "app" / "models" / "new model.py"
    model.parent.mkdir(parents=True)
    model.write_text("# new schema\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "model only")
    rejected = check(base)
    assert rejected.returncode == 1
    assert "docs/architecture/erd.md" in rejected.stderr

    erd.write_text("updated diagram\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "update diagram")
    assert check(base).returncode == 0

    erd.unlink()
    git("add", "-u")
    git("commit", "-qm", "delete diagram")
    assert check(base).returncode == 1
    assert check("missing-reference").returncode == 2