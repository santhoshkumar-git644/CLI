"""
ConfigLoader — reads and writes TOML configuration files.

Produces human-readable error messages on validation failure;
never exposes raw Pydantic or TOML tracebacks to end users.
"""
from __future__ import annotations

import logging
import os
import secrets
import stat
import tomllib
from pathlib import Path

from pydantic import ValidationError

from core.config.schema import DevSearchConfig

log = logging.getLogger(__name__)


class ConfigLoader:
    """Loads and saves :class:`~core.config.schema.DevSearchConfig` from TOML files."""

    DEFAULT_CONFIG_PATH: Path = Path.home() / '.devsearch' / 'config.toml'

    @classmethod
    def load(cls, path: Path | None = None) -> DevSearchConfig:
        """Load configuration from *path* (or the default path if ``None``).

        If the file does not exist a default :class:`DevSearchConfig` is
        returned and no file is written (the user must run
        ``devsearch config init`` to create one).

        Args:
            path: Path to a TOML configuration file.

        Returns:
            Validated :class:`~core.config.schema.DevSearchConfig`.

        Raises:
            SystemExit: If the file exists but cannot be parsed or fails
                validation. The exit message contains human-readable details.
        """
        config_path = path or cls.DEFAULT_CONFIG_PATH

        if not config_path.exists():
            log.info('No config file at %s — using defaults.', config_path)
            config = DevSearchConfig()
            if not config.api_key:
                config.api_key = secrets.token_urlsafe(32)
            cls._ensure_dirs(config)
            cls.save(config, config_path)
            return config

        try:
            with open(config_path, 'rb') as fh:
                data = tomllib.load(fh)
        except OSError as exc:
            raise SystemExit(f'Cannot read config file {config_path}: {exc}') from exc
        except tomllib.TOMLDecodeError as exc:
            raise SystemExit(
                f'Config file {config_path} contains invalid TOML:\n  {exc}'
            ) from exc

        try:
            config = DevSearchConfig(**data)
        except ValidationError as exc:
            msg = cls._format_validation_error(exc)
            raise SystemExit(f'Config validation failed:\n{msg}') from exc

        cls._ensure_dirs(config)

        if not config.api_key:
            config.api_key = secrets.token_urlsafe(32)
            cls.save(config, config_path)

        log.debug('Config loaded from %s', config_path)
        return config

    @classmethod
    def save(cls, config: DevSearchConfig, path: Path | None = None) -> None:
        """Serialise *config* to a TOML file at *path*.

        Args:
            config: Config instance to save.
            path: Destination path; defaults to :attr:`DEFAULT_CONFIG_PATH`.
        """
        config_path = path or cls.DEFAULT_CONFIG_PATH
        config_path.parent.mkdir(parents=True, exist_ok=True)

        lines = [
            '# DevSearch AI Configuration',
            '# Edit this file to customise behaviour.',
            '',
        ]
        data = config.model_dump(mode='json')
        watch = data.pop('watch_mode', {})
        qa = data.pop('qa', {})

        for key, value in data.items():
            if value is None:
                lines.append(f'# {key} = (not set)')
            else:
                lines.append(f'{key} = {cls._toml_value(value)}')

        lines += ['', '[watch_mode]']
        for k, v in watch.items():
            lines.append(f'{k} = {cls._toml_value(v)}')

        lines += ['', '[qa]']
        for k, v in qa.items():
            lines.append(f'{k} = {cls._toml_value(v)}')

        config_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        try:
            os.chmod(config_path, stat.S_IRUSR | stat.S_IWUSR)
        except Exception as e:
            log.debug("Failed to set 600 permissions on config: %s", e)
        log.info('Config saved to %s', config_path)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @classmethod
    def _format_validation_error(cls, err: ValidationError) -> str:
        """Format a Pydantic :class:`~pydantic.ValidationError` as readable text."""
        lines = []
        for error in err.errors():
            loc = ' -> '.join(str(segment) for segment in error['loc'])
            lines.append(f'  \u2022 {loc}: {error["msg"]}')
        return '\n'.join(lines)

    @staticmethod
    def _toml_value(value: object) -> str:
        """Convert a Python value to its TOML representation."""
        if isinstance(value, bool):
            return 'true' if value else 'false'
        if isinstance(value, (int, float)):
            return str(value)
        if isinstance(value, str):
            escaped = value.replace('\\', '\\\\').replace('"', '\\"')
            return f'"{escaped}"'
        if isinstance(value, list):
            items = ', '.join(ConfigLoader._toml_value(i) for i in value)
            return f'[{items}]'
        return repr(value)

    @staticmethod
    def _ensure_dirs(config: DevSearchConfig) -> None:
        """Create the parent directory of the index database if needed."""
        config.effective_index_path.parent.mkdir(parents=True, exist_ok=True)
