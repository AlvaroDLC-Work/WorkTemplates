"""Safe filesystem operations."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from ..utils.logging import get_logger
from .validation import ValidationError, ensure_within_root


@dataclass
class OperationResult:
    created_dirs: list[Path] = field(default_factory=list)
    created_files: list[Path] = field(default_factory=list)
    skipped_existing: list[Path] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def summary(self) -> str:
        return (
            f"Directorios creados: {len(self.created_dirs)}, "
            f"Archivos creados: {len(self.created_files)}, "
            f"Existentes omitidos: {len(self.skipped_existing)}"
        )


class FileSystem:
    def __init__(self, root: Path, dry_run: bool = False, force: bool = False):
        self.root = root.expanduser().resolve()
        self.dry_run = dry_run
        self.force = force
        self.result = OperationResult()
        self.log = get_logger()

    def _check(self, path: Path) -> Path:
        return ensure_within_root(self.root, path)

    def ensure_dir(self, path: Path) -> bool:
        path = self._check(path)
        if path.exists():
            if path.is_dir():
                self.result.skipped_existing.append(path)
                self.log.debug("Existe directorio: %s", path)
                return False
            raise ValidationError(f"Existe un archivo donde se esperaba directorio: {path}")
        if self.dry_run:
            self.log.info("[dry-run] Crear directorio: %s", path)
        else:
            path.mkdir(parents=True, exist_ok=False)
            self.log.info("Crear directorio: %s", path)
        self.result.created_dirs.append(path)
        return True

    def ensure_dirs(self, paths: Iterable[Path]) -> None:
        for p in paths:
            self.ensure_dir(p)

    def write_file(self, path: Path, content: str, overwrite: bool = False) -> bool:
        path = self._check(path)
        if path.exists():
            if overwrite and self.force:
                # force is allowed only for safe updates; caller must opt-in explicitly.
                if self.dry_run:
                    self.log.info("[dry-run] Actualizar archivo: %s", path)
                else:
                    path.write_text(content, encoding="utf-8")
                    self.log.info("Actualizar archivo: %s", path)
                self.result.notes.append(f"Actualizado: {path}")
                return True
            self.result.skipped_existing.append(path)
            self.log.debug("Existe archivo, omitido: %s", path)
            return False
        if self.dry_run:
            self.log.info("[dry-run] Crear archivo: %s", path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            self.log.info("Crear archivo: %s", path)
        self.result.created_files.append(path)
        return True

    def copy_template_file(self, src: Path, dst: Path) -> bool:
        content = src.read_text(encoding="utf-8")
        return self.write_file(dst, content, overwrite=False)

    def make_executable(self, path: Path) -> None:
        path = self._check(path)
        if self.dry_run or not path.exists():
            return
        mode = path.stat().st_mode
        path.chmod(mode | 0o111)
