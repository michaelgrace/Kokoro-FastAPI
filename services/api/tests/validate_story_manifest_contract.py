import json
from pathlib import Path

from jsonschema import validate


def main() -> None:
    here = Path(__file__).resolve()
    candidates = [
        here.parents[3],
        Path("/repo"),
        Path.cwd(),
    ]

    repo_root = None
    for candidate in candidates:
        if (candidate / "packages" / "story-manifest").exists():
            repo_root = candidate
            break

    if repo_root is None:
        raise RuntimeError("Could not locate repository root containing packages/story-manifest")

    schema_path = repo_root / "packages" / "story-manifest" / "schema" / "story-manifest-v0.schema.json"
    example_path = repo_root / "packages" / "story-manifest" / "examples" / "talking-head-minimal.json"

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    manifest = json.loads(example_path.read_text(encoding="utf-8"))

    validate(instance=manifest, schema=schema)
    print("STORY_MANIFEST_CONTRACT_VALID")


if __name__ == "__main__":
    main()
