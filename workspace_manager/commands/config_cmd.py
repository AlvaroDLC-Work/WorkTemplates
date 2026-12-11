"""Configuration commands."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from ..config import DEFAULT_CONFIG, default_config_path, load_config, save_config, set_config_value
from ..core.validation import ValidationError


def config_init(*, config_path: Path | None = None, force: bool = False) -> dict:
    path = config_path or default_config_path()
    from copy import deepcopy
    if path.exists():
        if not force:
            raise ValidationError(f"La configuración ya existe: {path}. Usa --force para actualizar claves faltantes de forma segura.")
        cfg = load_config(path)
        # Safe update: add missing default keys only, do not overwrite existing values.
        for k, v in DEFAULT_CONFIG.items():
            cfg.setdefault(k, deepcopy(v))
        save_config(cfg, path)
        return {"path": str(path), "config": cfg, "updated": True}
    cfg = deepcopy(DEFAULT_CONFIG)
    save_config(cfg, path)
    return {"path": str(path), "config": cfg, "created": True}


def config_show(*, config_path: Path | None = None) -> dict:
    return load_config(config_path)


def config_get(*, key: str, config_path: Path | None = None) -> Any:
    cfg = load_config(config_path)
    if key not in cfg:
        raise ValidationError(f"Clave de configuración desconocida: '{key}'")
    return cfg[key]


def config_set(*, key: str, value: str, config_path: Path | None = None) -> dict:
    path = config_path or default_config_path()
    cfg = load_config(path)
    set_config_value(cfg, key, value)
    save_config(cfg, path)
    return {"path": str(path), "key": key, "value": cfg[key]}
