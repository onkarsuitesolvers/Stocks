"""FastAPI dependencies.

Small, reusable dependency callables injected into route handlers. Phase 0 ships
the settings accessor (reading the settings the app was actually built with, not
the process-global singleton, so tests and multi-app setups stay isolated).
Later phases add ``get_db_session``, ``get_current_user``, and pagination
dependencies here.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request

from swingscan.config import Settings


def get_settings_dep(request: Request) -> Settings:
    """Return the settings the current app instance was constructed with."""
    settings: Settings = request.app.state.settings
    return settings


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]

__all__ = ["SettingsDep", "get_settings_dep"]
