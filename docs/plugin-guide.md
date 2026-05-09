# DevSearch AI Plugin Guide

DevSearch AI supports a powerful plugin system that allows you to extend the core capabilities of the tool without modifying the source code. You can register new CLI commands, AI providers, search filters, and document parsers.

## Security Model (Important!)

> [!WARNING]
> **Enabling a plugin means trusting its code fully.** 
> 
> The DevSearch AI plugin system requires an explicit opt-in via your configuration file (`enabled_plugins` array). A plugin must also contain a valid `manifest.json`.
>
> This design **prevents accidental or unknown plugin loading** (e.g., if a malicious folder is dropped into your plugins directory). However, **it does not sandbox what an enabled plugin can do**.
>
> When you enable a plugin, it is loaded into the same Python process as DevSearch AI using `importlib.import_module`. It runs with the full privileges of your user account and is not restricted by syscall sandboxing or subprocess isolation. Only enable plugins that you have audited or trust entirely.

## Creating a Plugin

Plugins should be placed in `~/.devsearch/plugins/<plugin_name>/`. 

### 1. The Manifest (`manifest.json`)
Every plugin must have a `manifest.json` file at its root:
```json
{
    "name": "my_custom_plugin",
    "version": "1.0.0",
    "description": "Adds a custom search filter.",
    "entry_point": "my_custom_plugin.main"
}
```

### 2. The Entry Point
The python module specified in `entry_point` must expose either a `Plugin` class or a `get_plugin()` function returning an instance that implements the `setup(plugin_manager)` method.

```python
# ~/.devsearch/plugins/my_custom_plugin/main.py

class MyCustomPlugin:
    def setup(self, plugin_manager):
        print("MyCustomPlugin loaded successfully!")
        # Register new capabilities here

def get_plugin():
    return MyCustomPlugin()
```

### 3. Enabling the Plugin
Edit your `~/.devsearch/config.toml` (or use the CLI/API) to enable the plugin:
```toml
enabled_plugins = ["my_custom_plugin"]
```
