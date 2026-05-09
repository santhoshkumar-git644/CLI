"""
FastAPI Routes for DevSearch.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel

from api.dependencies import AppContext, get_context
from core.config.loader import ConfigLoader

router = APIRouter()


class SearchRequest(BaseModel):
    query: str
    search_type: str = "exact"
    filters: dict[str, Any] = {}

class IndexPathRequest(BaseModel):
    path: str

class PluginToggleRequest(BaseModel):
    name: str

class ConfigUpdateRequest(BaseModel):
    updates: dict[str, Any]


@router.get("/stats", tags=["Index"])
def get_stats(ctx: AppContext = Depends(get_context)) -> Any:
    """Get indexing statistics."""
    return ctx.index_service.get_stats()


@router.post("/index", tags=["Index"])
def trigger_index(
    req: IndexPathRequest,
    background_tasks: BackgroundTasks,
    ctx: AppContext = Depends(get_context)
) -> dict:
    """Trigger an incremental index update for a specific path."""
    target_path = Path(req.path)

    # Path traversal check
    if ".." in target_path.parts:
        raise HTTPException(status_code=400, detail="Path traversal detected.")

    if not target_path.exists():
        raise HTTPException(status_code=404, detail="Path not found.")

    def _run_index():
        ctx.index_service.build_index(target_path)

    background_tasks.add_task(_run_index)
    return {"message": f"Indexing started in background for {target_path}"}


@router.post("/search", tags=["Search"])
def search(req: SearchRequest, ctx: AppContext = Depends(get_context)) -> Any:
    """Perform a search query."""
    results = ctx.search_service.execute_search(
        query=req.query,
        query_type=req.search_type,
        filters=None  # We need to map dict to SearchFilters if needed, passing None for now
    )
    return {"results": [res.to_dict() for res in results]}


@router.get("/analytics", tags=["Analytics"])
def get_analytics(ctx: AppContext = Depends(get_context)) -> Any:
    """Get repository analytics and health score."""
    report = ctx.analytics_reporter.generate_report()
    return report.to_dict()


@router.get("/config", tags=["Configuration"])
def get_config(ctx: AppContext = Depends(get_context)) -> Any:
    """Get current configuration."""
    return ctx.config.to_display_dict()


@router.patch("/config", tags=["Configuration"])
def update_config(req: ConfigUpdateRequest, ctx: AppContext = Depends(get_context)) -> Any:
    """Update configuration fields."""
    try:
        # We mutate the Pydantic object and save it
        for k, v in req.updates.items():
            if hasattr(ctx.config, k):
                setattr(ctx.config, k, v)
        ConfigLoader.save(ctx.config)
        return {"message": "Configuration updated successfully."}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/plugins", tags=["Plugins"])
def list_plugins(ctx: AppContext = Depends(get_context)) -> Any:
    """List enabled and discovered plugins."""
    # List all plugins in the directory
    discovered = []
    if ctx.config.plugin_directory.exists():
        for p in ctx.config.plugin_directory.iterdir():
            if p.is_dir() and (p / "manifest.json").exists():
                discovered.append({
                    "name": p.name,
                    "enabled": p.name in ctx.config.enabled_plugins,
                    "loaded": p.name in ctx.plugin_manager.loaded_plugins
                })
    return {"plugins": discovered}


@router.post("/plugins/{name}/enable", tags=["Plugins"])
def enable_plugin(name: str, ctx: AppContext = Depends(get_context)) -> Any:
    """Enable a plugin in the configuration."""
    if name not in ctx.config.enabled_plugins:
        ctx.config.enabled_plugins.append(name)
        ConfigLoader.save(ctx.config)
        return {"message": f"Plugin {name} enabled. Restart server to load."}
    return {"message": f"Plugin {name} is already enabled."}


@router.post("/plugins/{name}/disable", tags=["Plugins"])
def disable_plugin(name: str, ctx: AppContext = Depends(get_context)) -> Any:
    """Disable a plugin in the configuration."""
    if name in ctx.config.enabled_plugins:
        ctx.config.enabled_plugins.remove(name)
        ConfigLoader.save(ctx.config)
        return {"message": f"Plugin {name} disabled. Restart server to unload."}
    return {"message": f"Plugin {name} is not enabled."}
