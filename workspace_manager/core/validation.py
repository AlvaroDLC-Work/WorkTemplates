"""Validation helpers for paths and names."""

from __future__ import annotations

import re
from pathlib import Path


INVALID_CHARS = re.compile(r'[<>:"|?*\x00-\x1f]')
RESERVED_NAMES = {".", "..", ""}


class ValidationError(ValueError):
    """Raised when user input or configuration is invalid."""


def validate_name(name: str, label: str = "nombre") -> str:
    if not isinstance(name, str):
        raise ValidationError(f"El {label} debe ser texto.")
    name = name.strip()
    if name in RESERVED_NAMES:
        raise ValidationError(f"El {label} no puede estar vacío.")
    if "/" in name or "\\" in name:
        raise ValidationError(f"El {label} no puede contener separadores de ruta.")
    if ".." in name.split():
        raise ValidationError(f"El {label} no puede contener '..'.")
    if name in {".", ".."} or ".." in Path(name).parts:
        raise ValidationError(f"El {label} no puede contener traversal de rutas.")
    if INVALID_CHARS.search(name):
        raise ValidationError(f"El {label} contiene caracteres inválidos.")
    if name.startswith("/") or name.startswith("~"):
        raise ValidationError(f"El {label} no debe ser una ruta absoluta.")
    # disallow hidden traversal tricks
    if any(part == ".." for part in Path(name).parts):
        raise ValidationError(f"El {label} no puede contener '..'.")
    if len(name) > 200:
        raise ValidationError(f"El {label} es demasiado largo.")
    return name


def validate_project_name(name: str) -> str:
    return validate_name(name, "nombre de proyecto")


def validate_folder_name(name: str) -> str:
    return validate_name(name, "nombre de carpeta")


def ensure_within_root(root: Path, target: Path) -> Path:
    root_resolved = root.expanduser().resolve()
    # Resolve target carefully; it may not exist yet.
    try:
        target_resolved = target.expanduser().resolve()
    except Exception as exc:
        raise ValidationError(f"Ruta inválida: {target}") from exc
    try:
        target_resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise ValidationError(
            f"La ruta '{target}' está fuera del workspace configurado '{root_resolved}'."
        ) from exc
    return target_resolved


def safe_join(root: Path, *parts: str) -> Path:
    for part in parts:
        validate_name(part, "segmento de ruta")
    target = root.joinpath(*parts)
    ensure_within_root(root, target)
    return target
