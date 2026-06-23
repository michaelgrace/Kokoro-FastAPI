"""
Marketer Tools API

Serves the admin-configurable tool catalog for the Marketer hub.
"""
from fastapi import APIRouter, HTTPException
from typing import List, Dict, Any
import json
import os
from pathlib import Path

router = APIRouter(prefix="/api/marketer", tags=["marketer"])

def get_marketer_config() -> Dict[str, Any]:
    """Load marketer.json configuration file."""
    # Prefer the mounted config folder (deploy/docker-compose.prod.yml mounts to /app/config).
    # Fall back to the baked-in copy under /app/api/config so production does not break if the
    # bind mount is missing/empty.
    override = os.getenv("MARKETER_CONFIG_PATH")

    candidates: List[Path] = []
    if override:
        candidates.append(Path(override))
    candidates.extend(
        [
            Path("/app/config/marketer.json"),
            Path(__file__).resolve().parents[1] / "config" / "marketer.json",
        ]
    )

    config_path: Path | None = None
    for p in candidates:
        if p.exists() and p.is_file():
            config_path = p
            break

    if config_path is None:
        attempted = ", ".join([str(p) for p in candidates])
        raise HTTPException(
            status_code=500,
            detail=f"Marketer configuration file not found. Tried: {attempted}",
        )
    
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"Invalid JSON in marketer.json: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading marketer.json: {str(e)}")

@router.get("/tools")
async def get_tools(tags: str = None, status: str = None, page: int = 1, per_page: int = 20, sort: str = "alpha_asc") -> Dict[str, Any]:
    """
    Get tools with optional filtering, sorting and pagination.

    Query params:
      - tags: comma-separated list of category tags to filter (tool matches if any category in tool intersects)
      - status: 'premium' | 'free' | 'coming-soon'
      - page: page number (1-based)
      - per_page: items per page (default 20)
      - sort: 'alpha_asc' | 'alpha_desc'

    Returns:
      {
        "tools": [...],
        "total": 123,
        "page": 1,
        "per_page": 20,
        "available_tags": ["media_tools", "free_tools", ...]
      }
    """
    config = get_marketer_config()
    tools = config.get("tools", [])

    # Normalize categories for older configs (category -> categories)
    for t in tools:
        if t.get("categories") is None and t.get("category") is not None:
            t["categories"] = [t.get("category")]

    # Build set of available tags
    available_tags = set()
    for t in tools:
        for c in t.get("categories", []) or []:
            available_tags.add(c)

    # Filtering by tags
    if tags:
        requested = set([s.strip() for s in tags.split(",") if s.strip()])
        tools = [t for t in tools if requested.intersection(set(t.get("categories", [])))]

    # Filter by status
    if status:
        tools = [t for t in tools if (t.get("status") == status)]

    # Sorting
    if sort == "alpha_asc":
        tools = sorted(tools, key=lambda x: x.get("name", "").lower())
    elif sort == "alpha_desc":
        tools = sorted(tools, key=lambda x: x.get("name", "").lower(), reverse=True)

    # Pagination
    total = len(tools)
    start = (page - 1) * per_page
    end = start + per_page
    paged = tools[start:end]

    return {
        "tools": paged,
        "total": total,
        "page": page,
        "per_page": per_page,
        "available_tags": sorted(list(available_tags))
    }

# Provide an alternative path that some proxies expect (no /api prefix)
alt_router = APIRouter()

@alt_router.get("/marketer/tools")
async def get_tools_alias(tags: str = None, status: str = None, page: int = 1, per_page: int = 20, sort: str = "alpha_asc") -> Dict[str, Any]:
    """Alias endpoint for proxies that strip /api. Supports same query params as /api/marketer/tools."""
    # Delegate to primary implementation
    return await get_tools(tags=tags, status=status, page=page, per_page=per_page, sort=sort)
