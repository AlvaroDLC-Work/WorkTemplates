"""Template registry."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..config import default_config_path
from ..core.validation import ValidationError
from .loader import TemplateDef, load_template_file, load_templates_from_dir


def builtin_templates_dir() -> Path:
    return Path(__file__).resolve().parent / "schemas"


def user_templates_dir() -> Path:
    return default_config_path().parent / "templates"


class TemplateRegistry:
    def __init__(self, extra_dirs: list[Path] | None = None):
        self.builtin_dir = builtin_templates_dir()
        self.user_dir = user_templates_dir()
        self.extra_dirs = extra_dirs or []
        self._templates: dict[str, TemplateDef] | None = None

    def load(self) -> dict[str, TemplateDef]:
        if self._templates is not None:
            return self._templates
        templates: dict[str, TemplateDef] = {}
        # Built-in first, then user overrides.
        for d in [self.builtin_dir, self.user_dir, *self.extra_dirs]:
            for tid, tpl in load_templates_from_dir(d).items():
                templates[tid] = tpl
        self._templates = templates
        return templates

    def reload(self) -> dict[str, TemplateDef]:
        self._templates = None
        return self.load()

    def all(self) -> list[TemplateDef]:
        return sorted(self.load().values(), key=lambda t: (t.kind, t.id))

    def get(self, template_id: str) -> TemplateDef:
        templates = self.load()
        if template_id in templates:
            return templates[template_id]
        lowered = template_id.strip().lower()
        for tid, tpl in templates.items():
            if tid.lower() == lowered or tpl.name.lower() == lowered:
                return tpl
        raise ValidationError(f"Plantilla no encontrada: '{template_id}'")

    def resolve(self, template_id: str, _stack: set[str] | None = None) -> TemplateDef:
        _stack = _stack or set()
        tpl = self.get(template_id)
        if tpl.id in _stack:
            raise ValidationError(f"Ciclo de herencia en plantillas: {tpl.id}")
        if not tpl.extends:
            return tpl
        _stack.add(tpl.id)
        parent = self.resolve(tpl.extends, _stack=_stack)
        # Merge: parent dirs + child dirs, parent files overridden by child path
        dirs = list(dict.fromkeys([*parent.dirs, *tpl.dirs]))
        files_by_path: dict[str, Any] = {f.path: f for f in parent.files}
        for f in tpl.files:
            files_by_path[f.path] = f
        merged = TemplateDef(
            id=tpl.id,
            name=tpl.name,
            kind=tpl.kind,
            description=tpl.description or parent.description,
            code=tpl.code or parent.code,
            extends=None,
            dirs=dirs,
            files=list(files_by_path.values()),
            meta={**parent.meta, **tpl.meta},
            source=tpl.source,
        )
        return merged

    def by_kind(self, kind: str) -> list[TemplateDef]:
        return [t for t in self.all() if t.kind == kind]

    def validate(self) -> list[str]:
        errors: list[str] = []
        templates = self.reload()
        for tid, tpl in templates.items():
            if not tpl.id:
                errors.append(f"Plantilla sin id: {tpl.source}")
            if not tpl.dirs and not tpl.files and tpl.kind != "meta" and not tpl.extends:
                errors.append(f"Plantilla vacía: {tid}")
            for d in tpl.dirs:
                if d.startswith("/") or ".." in Path(d).parts:
                    errors.append(f"Directorio inválido en {tid}: {d}")
            for f in tpl.files:
                if f.path.startswith("/") or ".." in Path(f.path).parts:
                    errors.append(f"Archivo inválido en {tid}: {f.path}")
        return errors
