"""
Unit tests for Configuration.
"""
from core.config.loader import ConfigLoader
from core.config.schema import DevSearchConfig


def test_default_config():
    config = DevSearchConfig()
    assert config.max_results == 100
    assert config.max_file_size_mb == 5.0
    assert ".git" in config.ignored_folders

def test_config_loader(tmp_path):
    config_file = tmp_path / "config.toml"
    config_file.write_text('max_results = 50\ncli_theme = "dark"\n')

    config = ConfigLoader.load(config_file)
    assert config.max_results == 50
    assert config.cli_theme == "dark"
    # Default values should still apply for missing fields
    assert config.max_file_size_mb == 5.0
