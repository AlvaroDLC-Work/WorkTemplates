"""Configuration management for workspace-manager."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml

from .core.validation import ValidationError


DEFAULT_CONFIG: dict[str, Any] = {
    "workspace_root": "~/Workspace",
    "project_templates": {},  # type -> template name overrides
    "default_project_status": "active",
    "naming_convention": "{code}-{year}-{seq}_{slug}",
    "default_language": "es",
    "create_readme": True,
    "create_gitignore": True,
    "create_project_metadata": True,
}


def default_config_path() -> Path:
    return Path.home() / ".config" / "workspace-manager" / "config.yaml"


def load_config(path: Path | None = None) -> dict[str, Any]:
    path = path or default_config_path()
    config = deepcopy(DEFAULT_CONFIG)
    if not path.exists():
        return config
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as exc:
        raise ValidationError(f"No se pudo leer la configuración '{path}': {exc}") from exc
    if not isinstance(data, dict):
        raise ValidationError(f"La configuración '{path}' debe ser un mapeo YAML.")
    config.update(data)
    return config


def save_config(config: dict[str, Any], path: Path | None = None) -> Path:
    path = path or default_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # Do not overwrite silently? config init should be explicit; save_config is used by commands.
    path.write_text(yaml.safe_dump(config, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return path


def ensure_config(path: Path | None = None) -> dict[str, Any]:
    path = path or default_config_path()
    if path.exists():
        return load_config(path)
    cfg = deepcopy(DEFAULT_CONFIG)
    save_config(cfg, path)
    return cfg


def get_workspace_root(config: dict[str, Any]) -> Path:
    root = config.get("workspace_root", DEFAULT_CONFIG["workspace_root"])
    return Path(str(root)).expanduser()


def set_config_value(config: dict[str, Any], key: str, value: Any) -> dict[str, Any]:
    if key not in DEFAULT_CONFIG:
        raise ValidationError(
            f"Clave de configuración desconocida: '{key}'. Claves válidas: {', '.join(DEFAULT_CONFIG)}"
        )
    expected = DEFAULT_CONFIG[key]
    if isinstance(expected, bool):
        if isinstance(value, str):
            v = value.strip().lower()
            if v in {"true", "1", "yes", "y", "si", "sí"}:
                value = True
            elif v in {"false", "0", "no", "n"}:
                value = False
            else:
                raise ValidationError(f"Valor booleano inválido para '{key}': {value}")
        else:
            value = bool(value)
    elif isinstance(expected, dict):
        if not isinstance(value, dict):
            raise ValidationError(f"'{key}' debe ser un mapeo.")
    else:
        value = str(value)
    config[key] = value
    return config
