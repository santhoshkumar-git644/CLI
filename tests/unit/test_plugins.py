import json

from core.plugins.plugin_manager import PluginManager


def test_plugin_discovery_and_loading(tmp_path):
    plugin_dir = tmp_path / "plugins"
    plugin_dir.mkdir()

    # Create a valid plugin
    my_plugin_dir = plugin_dir / "my_plugin"
    my_plugin_dir.mkdir()

    manifest = {
        "name": "my_plugin",
        "version": "1.0.0",
        "entry_point": "my_plugin.main"
    }
    (my_plugin_dir / "manifest.json").write_text(json.dumps(manifest))

    main_py = """
class MyPlugin:
    def setup(self, manager):
        self.setup_called = True

def get_plugin():
    return MyPlugin()
"""
    (my_plugin_dir / "main.py").write_text(main_py)
    (my_plugin_dir / "__init__.py").write_text("")

    # Enable the plugin
    manager = PluginManager(plugin_dir, ["my_plugin"])
    manager.discover_and_load()

    assert "my_plugin" in manager.loaded_plugins
    plugin = manager.loaded_plugins["my_plugin"]
    assert hasattr(plugin, "setup_called")
    assert plugin.setup_called is True

def test_plugin_not_enabled(tmp_path):
    plugin_dir = tmp_path / "plugins"
    plugin_dir.mkdir()

    my_plugin_dir = plugin_dir / "my_plugin"
    my_plugin_dir.mkdir()

    manifest = {
        "name": "my_plugin",
        "entry_point": "my_plugin.main"
    }
    (my_plugin_dir / "manifest.json").write_text(json.dumps(manifest))

    # NOT in enabled list
    manager = PluginManager(plugin_dir, [])
    manager.discover_and_load()

    assert "my_plugin" not in manager.loaded_plugins
