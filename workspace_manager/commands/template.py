"""Template commands."""

from __future__ import annotations

from ..templates.registry import TemplateRegistry


def template_list() -> list[dict]:
    reg = TemplateRegistry()
    return [
        {
            "id": t.id,
            "name": t.name,
            "kind": t.kind,
            "code": t.code,
            "description": t.description,
            "source": str(t.source) if t.source else None,
        }
        for t in reg.all()
    ]


def template_show(template_id: str) -> dict:
    reg = TemplateRegistry()
    t = reg.resolve(template_id)
    return {
        "id": t.id,
        "name": t.name,
        "kind": t.kind,
        "code": t.code,
        "extends": t.extends,
        "description": t.description,
        "dirs": t.dirs,
        "files": [{"path": f.path, "optional": f.optional, "condition": f.condition} for f in t.files],
        "source": str(t.source) if t.source else None,
    }


def template_validate() -> list[str]:
    reg = TemplateRegistry()
    return reg.validate()
