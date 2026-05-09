"""
Configuration — loads, validates, and provides app-wide settings.

Public interface:
    DevSearchConfig  — Pydantic config model
    WatchModeConfig  — watch-mode sub-model
    ConfigLoader     — load/save config from TOML files
"""
from core.config.loader import ConfigLoader
from core.config.schema import DevSearchConfig, WatchModeConfig

__all__ = ["ConfigLoader", "DevSearchConfig", "WatchModeConfig"]
