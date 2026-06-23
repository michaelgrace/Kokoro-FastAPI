from __future__ import annotations

from pathlib import Path


def resolve_admin_config_path(filename: str) -> Path:
    """Resolve an admin JSON config file.

    Production source-of-truth is the bind-mounted `/app/config` directory.

    Resolution order:
      1) `/app/config/<filename>` (prod + preferred)
      2) `packages/composer/config/<filename>` (repo config dir; dev + prod bind mount source)
      3) `packages/composer/api/config/<filename>` (legacy fallback)

    Returns a Path (may not exist).
    """
    if not filename:
        raise ValueError("filename is required")

    preferred = Path("/app/config") / filename
    if preferred.exists():
        return preferred

    # utils/admin_config.py -> .../api/utils/admin_config.py
    # parents[2] -> .../composer
    repo_config = Path(__file__).resolve().parents[2] / "config" / filename
    if repo_config.exists():
        return repo_config

    # Legacy: keep compatibility with older images that baked JSON under api/config
    legacy = Path(__file__).resolve().parents[1] / "config" / filename
    if legacy.exists():
        return legacy

    return preferred
