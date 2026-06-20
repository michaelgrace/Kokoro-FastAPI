import argparse
import subprocess
import sys
from pathlib import Path


def _run_git(repo_root: Path, args: list[str]) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    )
    return completed.stdout.strip()


def _resolve_base_ref(repo_root: Path, explicit_base: str | None) -> str:
    if explicit_base:
        return explicit_base

    try:
        _run_git(repo_root, ["rev-parse", "--verify", "origin/main"])
        return "origin/main"
    except subprocess.CalledProcessError:
        return "HEAD~1"


def _changed_files(repo_root: Path, base_ref: str) -> list[str]:
    output = _run_git(repo_root, ["diff", "--name-only", f"{base_ref}...HEAD"])
    if not output:
        return []
    return [line.strip() for line in output.splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Archon third-party boundary governance.")
    parser.add_argument("--base-ref", default=None, help="Optional explicit git base ref for diff.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    base_ref = _resolve_base_ref(repo_root, args.base_ref)
    changed = _changed_files(repo_root, base_ref)

    archon_changes = [path for path in changed if path.startswith("third_party/archon/")]
    ledger_touched = "docs/THIRD_PARTY_REGISTRY.md" in changed

    if not archon_changes:
        print("ARCHON_BOUNDARY_VALID: no third_party/archon changes detected")
        return

    print("Detected changes under third_party/archon:")
    for path in archon_changes:
        print(f"- {path}")

    if not ledger_touched:
        print("ARCHON_BOUNDARY_INVALID: docs/THIRD_PARTY_REGISTRY.md must be updated when third_party/archon is changed")
        sys.exit(1)

    print("ARCHON_BOUNDARY_VALID")


if __name__ == "__main__":
    main()