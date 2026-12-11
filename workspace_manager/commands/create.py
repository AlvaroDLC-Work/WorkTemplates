"""Create commands."""

from __future__ import annotations

from pathlib import Path

from ..config import get_workspace_root, load_config
from ..core.filesystem import FileSystem
from ..core.project import create_freelance_project, create_project
from ..core.validation import ValidationError, safe_join, validate_folder_name
from ..templates.registry import TemplateRegistry, user_templates_dir
from ..utils.logging import get_logger


def _ws_root(config_path: Path | None, root: str | None) -> tuple[dict, Path]:
    cfg = load_config(config_path)
    ws = Path(root).expanduser() if root else get_workspace_root(cfg)
    ws = ws.expanduser().resolve() if ws.exists() else ws.expanduser().absolute()
    return cfg, ws


def create_folder(*, name: str, root: str | None = None, config_path: Path | None = None, dry_run: bool = False, force: bool = False, base: str | None = None) -> dict:
    cfg, ws = _ws_root(config_path, root)
    validate_folder_name(name)
    base_dir = ws / base if base else ws
    target = safe_join(base_dir, name) if base else safe_join(ws, name)
    fs = FileSystem(ws, dry_run=dry_run, force=force)
    fs.ensure_dir(target)
    return {"path": str(target), "result": fs.result}


def create_area(*, name: str, root: str | None = None, config_path: Path | None = None, dry_run: bool = False, force: bool = False) -> dict:
    return create_folder(name=name, root=root, config_path=config_path, dry_run=dry_run, force=force, base="02_Areas")


def create_resource(*, name: str, root: str | None = None, config_path: Path | None = None, dry_run: bool = False, force: bool = False) -> dict:
    return create_folder(name=name, root=root, config_path=config_path, dry_run=dry_run, force=force, base="03_Recursos")


def create_template(*, name: str, root: str | None = None, config_path: Path | None = None, dry_run: bool = False, force: bool = False) -> dict:
    validate_folder_name(name)
    base = Path(config_path).expanduser().parent if config_path else user_templates_dir().parent
    tpl_dir = base / "templates"
    tpl_path = tpl_dir / f"{name}.yaml"
    content = f"""id: {name}
name: {name}
kind: project
description: Plantilla personalizada {name}.
extends: base-project
dirs: []
files: []
"""
    fs = FileSystem(base, dry_run=dry_run, force=force)
    if not dry_run:
        tpl_dir.mkdir(parents=True, exist_ok=True)
    fs.write_file(tpl_path, content)
    return {"path": str(tpl_path), "result": fs.result}


def create_project_cmd(
    *,
    project_type: str,
    name: str,
    root: str | None = None,
    config_path: Path | None = None,
    description: str = "",
    client: str = "",
    tags: list[str] | None = None,
    status: str | None = None,
    dry_run: bool = False,
    force: bool = False,
    template_id: str | None = None,
    frontend_backend: bool = False,
) -> dict:
    cfg, ws = _ws_root(config_path, root)
    registry = TemplateRegistry()
    extra_dirs = []
    if frontend_backend and project_type.lower() in {"desarrollo-web", "web", "dev"}:
        extra_dirs = ["03_Trabajo/frontend", "03_Trabajo/backend"]
    return create_project(
        workspace_root=ws,
        project_type=project_type,
        name=name,
        config=cfg,
        registry=registry,
        description=description,
        client=client,
        tags=tags,
        status=status,
        dry_run=dry_run,
        force=force,
        template_id=template_id,
        extra_dirs=extra_dirs,
    )


def create_freelance_cmd(
    *,
    platform: str,
    name: str,
    root: str | None = None,
    config_path: Path | None = None,
    description: str = "",
    client: str = "",
    tags: list[str] | None = None,
    status: str | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> dict:
    cfg, ws = _ws_root(config_path, root)
    registry = TemplateRegistry()
    return create_freelance_project(
        workspace_root=ws,
        platform=platform,
        name=name,
        config=cfg,
        registry=registry,
        description=description,
        client=client,
        tags=tags,
        status=status,
        dry_run=dry_run,
        force=force,
    )
