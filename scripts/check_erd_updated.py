"""Require the ERD to change when application models or migrations change."""

import argparse
import subprocess
import sys
from collections.abc import Sequence
from pathlib import PurePosixPath

ERD_PATH = "docs/architecture/erd.md"
SCHEMA_DIRECTORIES = ("backend/app/models/", "backend/migrations/versions/")


def requires_erd_update(paths: Sequence[str]) -> bool:
    """Return whether schema files changed without the diagram appearing in the diff."""
    return any(path.startswith(SCHEMA_DIRECTORIES) for path in paths) and ERD_PATH not in paths


def changed_files(base: str, head: str) -> list[str]:
    """Read exact changed paths, including both sides of renames, from a merge-base diff."""
    result = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", "-z", f"{base}...{head}", "--"],
        check=True,
        capture_output=True,
    )
    return [
        path.decode("utf-8", errors="surrogateescape")
        for path in result.stdout.split(b"\0")
        if path
    ]


def erd_exists_at(head: str) -> bool:
    """Ensure a diagram listed in the diff was not deleted from the proposed revision."""
    result = subprocess.run(
        ["git", "cat-file", "-e", f"{head}:{PurePosixPath(ERD_PATH)}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return result.returncode == 0


def main(argv: Sequence[str] | None = None) -> int:
    """Check the requested revision range and return a nonzero exit on failure."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--base", default="origin/main", help="Base revision (default: origin/main)"
    )
    parser.add_argument("--head", default="HEAD", help="Head revision (default: HEAD)")
    args = parser.parse_args(argv)
    try:
        paths = changed_files(args.base, args.head)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"ERD check failed: unable to compare revisions: {exc}", file=sys.stderr)
        return 2
    schema_changed = any(path.startswith(SCHEMA_DIRECTORIES) for path in paths)
    if requires_erd_update(paths) or (schema_changed and not erd_exists_at(args.head)):
        print(
            f"ERD check failed: model or migration changes require an updated {ERD_PATH}.",
            file=sys.stderr,
        )
        return 1
    print("ERD check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())