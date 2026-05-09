"""
Plugin Manager for extending DevSearch AI capabilities.
"""
from __future__ import annotations

import importlib
import json
import logging
import sys
from pathlib import Path
from typing import Protocol

log = logging.getLogger(__name__)


class DevSearchPlugin(Protocol):
    """Protocol that all DevSearch plugins must implement."""
    def setup(self, plugin_manager: PluginManager) -> None:
        """Called when the plugin is loaded."""
        ...


class PluginManager:
    """Manages the discovery, validation, and loading of plugins.
    
    Plugins must be explicitely whitelisted in the configuration file.
    """

    def __init__(self, plugin_dir: Path, enabled_plugins: list[str]) -> None:
        self.plugin_dir = plugin_dir
        self.enabled_plugins = set(enabled_plugins)
        self.loaded_plugins: dict[str, DevSearchPlugin] = {}

    def discover_and_load(self) -> None:
        """Discover and load all enabled plugins in the plugin directory."""
        if not self.plugin_dir.exists():
            log.debug("Plugin directory %s does not exist.", self.plugin_dir)
            return

        # Ensure plugin dir is in sys.path so we can import from it
        if str(self.plugin_dir) not in sys.path:
            sys.path.insert(0, str(self.plugin_dir))

        for plugin_path in self.plugin_dir.iterdir():
            if plugin_path.is_dir() and (plugin_path / "manifest.json").exists():
                plugin_name = plugin_path.name

                if plugin_name not in self.enabled_plugins:
                    log.debug("Plugin %s is present but not enabled in config.", plugin_name)
                    continue

                self._load_plugin(plugin_path)

    def _load_plugin(self, plugin_path: Path) -> None:
        """Load a single plugin after validating its manifest."""
        manifest_file = plugin_path / "manifest.json"

        try:
            with open(manifest_file, encoding="utf-8") as f:
                manifest = json.load(f)
        except Exception as e:
            log.error("Failed to read manifest for plugin at %s: %s", plugin_path, e)
            return

        # Basic manifest validation
        if "name" not in manifest or "entry_point" not in manifest:
            log.error("Invalid manifest for plugin at %s. Missing 'name' or 'entry_point'.", plugin_path)
            return

        plugin_name = manifest["name"]
        entry_point = manifest["entry_point"]

        try:
            # Import the module
            module = importlib.import_module(entry_point)

            # The module should have a `get_plugin()` function or a `Plugin` class
            if hasattr(module, "get_plugin"):
                plugin_instance = module.get_plugin()
            elif hasattr(module, "Plugin"):
                plugin_instance = module.Plugin()
            else:
                log.error("Plugin %s has no 'get_plugin()' or 'Plugin' class in entry point %s.", plugin_name, entry_point)
                return

            # Setup the plugin
            if hasattr(plugin_instance, "setup"):
                plugin_instance.setup(self)
                self.loaded_plugins[plugin_name] = plugin_instance
                log.info("Successfully loaded plugin: %s", plugin_name)
            else:
                log.error("Plugin %s instance does not implement the setup(plugin_manager) method.", plugin_name)

        except Exception as e:
            log.error("Failed to load plugin %s from %s: %s", plugin_name, entry_point, e)
