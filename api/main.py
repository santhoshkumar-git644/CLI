"""
DevSearch FastAPI Application.
"""
from __future__ import annotations

import logging

from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security.api_key import APIKeyHeader
from starlette.status import HTTP_401_UNAUTHORIZED, HTTP_403_FORBIDDEN

from core.config.loader import ConfigLoader

log = logging.getLogger(__name__)

# The dependency injected header
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def get_api_key(api_key_header: str = Security(api_key_header)) -> str:
    """Validate the API key from the request header against the config."""
    config = ConfigLoader.load()
    if not config.api_key:
        raise HTTPException(
            status_code=HTTP_403_FORBIDDEN,
            detail="API Key is not configured on the server."
        )

    if api_key_header == config.api_key:
        return api_key_header

    raise HTTPException(
        status_code=HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing API Key"
    )

def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="DevSearch AI API",
        description="REST API for DevSearch indexing, search, and analytics.",
        version="1.0.0"
    )

    # Health check is unprotected
    @app.get("/health", tags=["System"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    from api.qa_routes import router as qa_router
    from api.routes import router as main_router

    # Include all other routes, protected by API Key
    app.include_router(
        main_router,
        dependencies=[Depends(get_api_key)]
    )
    app.include_router(
        qa_router,
        dependencies=[Depends(get_api_key)]
    )

    return app

app = create_app()
