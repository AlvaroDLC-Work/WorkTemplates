"""Template loading and rendering."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from ..core.validation import ValidationError


@dataclass
class TemplateFile:
    path: str
    content: str = ""
    optional: bool = False
    condition: str | None = None  # config key that must be truthy


@dataclass
class TemplateDef:
    id: str
    name: str
    kind: str  # workspace, base, project, freelance
    description: str = ""
    code: str | None = None
    extends: str | None = None
    dirs: list[str] = field(default_factory=list)
    files: list[TemplateFile] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)
    source: Path | None = None


def _load_yaml(path: Path) -> dict[str, Any]:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception as exc:
        raise ValidationError(f"Plantilla YAML inválida '{path}': {exc}") from exc
    if not isinstance(data, dict):
        raise ValidationError(f"La plantilla '{path}' debe ser un mapeo YAML.")
    return data


def load_template_file(path: Path) -> TemplateDef:
    data = _load_yaml(path)
    tid = str(data.get("id") or path.stem)
    name = str(data.get("name") or tid)
    kind = str(data.get("kind") or "project")
    desc = str(data.get("description") or "")
    code = data.get("code")
    dirs = [str(d) for d in (data.get("dirs") or [])]
    files: list[TemplateFile] = []
    for f in data.get("files") or []:
        if not isinstance(f, dict) or "path" not in f:
            raise ValidationError(f"Entrada de archivo inválida en plantilla '{path}'.")
        files.append(
            TemplateFile(
                path=str(f["path"]),
                content=str(f.get("content", "")),
                optional=bool(f.get("optional", False)),
                condition=str(f["condition"]) if f.get("condition") else None,
            )
        )
    meta = data.get("meta") or {}
    if not isinstance(meta, dict):
        meta = {}
    extends = data.get("extends")
    return TemplateDef(
        id=tid, name=name, kind=kind, description=desc, code=str(code) if code else None,
        extends=str(extends) if extends else None,
        dirs=dirs, files=files, meta=meta, source=path,
    )


def load_templates_from_dir(directory: Path) -> dict[str, TemplateDef]:
    templates: dict[str, TemplateDef] = {}
    if not directory.exists():
        return templates
    for path in sorted(directory.glob("*.yaml")):
        tpl = load_template_file(path)
        templates[tpl.id] = tpl
    # also look in subdirs one level deep
    for path in sorted(directory.glob("*/*.yaml")):
        tpl = load_template_file(path)
        templates[tpl.id] = tpl
    return templates


def render_text(text: str, context: dict[str, Any]) -> str:
    # Simple {key} replacement; leave unknown keys intact.
    def repl(match: re.Match[str]) -> str:
        key = match.group(1)
        if key in context:
            return str(context[key])
        return match.group(0)

    import re as _re
    return _re.sub(r"\{([a-zA-Z0-9_\.]+)\}", repl, text)
