import json
import os
import sys
from pathlib import Path


def _find_repo_root() -> Path:
    here = Path(__file__).resolve()
    candidates = [
        here.parents[3],
        Path("/repo"),
        Path.cwd(),
    ]

    for candidate in candidates:
        if (candidate / "services" / "api" / "adapters").exists():
            return candidate

    raise RuntimeError("Could not locate repository root containing services/api/adapters")


def main() -> None:
    repo_root = _find_repo_root()
    api_root = repo_root / "services" / "api"
    sys.path.insert(0, str(api_root))

    from adapters.openmontage_adapter import OpenMontageAdapterError, produce_talking_head_metadata

    manifest_path = repo_root / "packages" / "story-manifest" / "examples" / "talking-head-minimal.json"
    expected_path = repo_root / "services" / "api" / "tests" / "fixtures" / "openmontage_talking_head_expected.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_obj = json.loads(expected_path.read_text(encoding="utf-8"))

    a = produce_talking_head_metadata(manifest)
    b = produce_talking_head_metadata(manifest)

    assert a["artifact_id"] == b["artifact_id"]
    assert a["checksum"] == b["checksum"]
    assert a["provider"] in expected_obj["provider_allowed"]

    for key, value in expected_obj["expected"].items():
        assert a[key] == value

    bad_manifest = dict(manifest)
    bad_manifest.pop("title", None)

    try:
        produce_talking_head_metadata(bad_manifest)
    except OpenMontageAdapterError as exc:
        assert exc.code == "invalid_manifest"
    else:
        raise AssertionError("Expected OpenMontageAdapterError for missing title")

    try:
        produce_talking_head_metadata("not-an-object")
    except OpenMontageAdapterError as exc:
        assert exc.code == "invalid_manifest"
    else:
        raise AssertionError("Expected OpenMontageAdapterError for non-object manifest")

    empty_media_manifest = dict(manifest)
    empty_media_manifest["source_media"] = []

    try:
        produce_talking_head_metadata(empty_media_manifest)
    except OpenMontageAdapterError as exc:
        assert exc.code == "invalid_manifest"
    else:
        raise AssertionError("Expected OpenMontageAdapterError for empty source_media")

    previous_mode = os.environ.get("OPENMONTAGE_PROVIDER_MODE")
    try:
        os.environ["OPENMONTAGE_PROVIDER_MODE"] = "mock"
        forced_mock = produce_talking_head_metadata(manifest)
        assert forced_mock["provider"] == "mock_openmontage"

        os.environ["OPENMONTAGE_PROVIDER_MODE"] = "invalid"
        try:
            produce_talking_head_metadata(manifest)
        except OpenMontageAdapterError as exc:
            assert exc.code == "invalid_provider_mode"
        else:
            raise AssertionError("Expected OpenMontageAdapterError for invalid provider mode")
    finally:
        if previous_mode is None:
            os.environ.pop("OPENMONTAGE_PROVIDER_MODE", None)
        else:
            os.environ["OPENMONTAGE_PROVIDER_MODE"] = previous_mode

    print("OPENMONTAGE_ADAPTER_CONTRACT_VALID")


if __name__ == "__main__":
    main()
