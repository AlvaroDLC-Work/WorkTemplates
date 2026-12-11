"""Project operations."""

from __future__ import annotations

import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from ..config import DEFAULT_CONFIG
from ..templates.loader import TemplateDef, TemplateFile, render_text
from ..templates.registry import TemplateRegistry
from ..utils.logging import get_logger
from .filesystem import FileSystem, OperationResult
from .naming import TYPE_DIRS, TYPE_LABELS, build_project_dirname, normalize_type, slugify_name
from .validation import ValidationError, ensure_within_root


PROJECT_TYPE_TO_TEMPLATE = {
    "CIV": "obra-civil",
    "TOP": "topografia",
    "CAD": "cad",
    "DAT": "analisis-datos",
    "DSC": "ciencia-datos",
    "DEV": "desarrollo-web",
    "AUT": "automatizacion",
    "LAB": "investigacion",
    "FRL": "freelance-general",
}

FREELANCE_PLATFORM_TO_TEMPLATE = {
    "upwork": "freelance-upwork",
    "fiverr": "freelance-fiverr",
    "freelancer": "freelance-freelancer",
    "workana": "freelance-workana",
    "general": "freelance-general",
}


def _now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _build_context(
    *,
    project_id: str,
    project_name: str,
    project_type: str,
    status: str,
    description: str,
    client: str,
    tags: list[str],
) -> dict[str, Any]:
    return {
        "project_id": project_id,
        "project_name": project_name,
        "project_type": project_type,
        "created_at": _now_iso(),
        "status": status,
        "description": description,
        "client": client,
        "tags": tags,
        "project_slug": slugify_name(project_name).lower(),
    }


def _should_include_file(tfile: TemplateFile, config: dict[str, Any]) -> bool:
    if tfile.condition:
        return bool(config.get(tfile.condition, DEFAULT_CONFIG.get(tfile.condition, True)))
    return True


def _render_template_def(tpl: TemplateDef, context: dict[str, Any], config: dict[str, Any]) -> tuple[list[str], list[TemplateFile]]:
    dirs = [render_text(d, context) for d in tpl.dirs]
    files: list[TemplateFile] = []
    for f in tpl.files:
        if not _should_include_file(f, config):
            continue
        files.append(
            TemplateFile(
                path=render_text(f.path, context),
                content=render_text(f.content, context),
                optional=f.optional,
                condition=f.condition,
            )
        )
    # dedupe dirs preserving order
    seen = set()
    deduped_dirs = []
    for d in dirs:
        if d not in seen:
            seen.add(d)
            deduped_dirs.append(d)
    # dedupe files by path, last wins
    file_map: dict[str, TemplateFile] = {}
    for f in files:
        file_map[f.path] = f
    return deduped_dirs, list(file_map.values())


def apply_template_to_dir(
    fs: FileSystem,
    target_dir: Path,
    tpl: TemplateDef,
    context: dict[str, Any],
    config: dict[str, Any],
) -> OperationResult:
    dirs, files = _render_template_def(tpl, context, config)
    fs.ensure_dir(target_dir)
    for d in dirs:
        fs.ensure_dir(target_dir / d)
    for f in files:
        fs.write_file(target_dir / f.path, f.content)
    return fs.result


def create_project(
    *,
    workspace_root: Path,
    project_type: str,
    name: str,
    config: dict[str, Any],
    registry: TemplateRegistry,
    description: str = "",
    client: str = "",
    tags: list[str] | None = None,
    status: str | None = None,
    dry_run: bool = False,
    force: bool = False,
    template_id: str | None = None,
    extra_dirs: list[str] | None = None,
) -> dict[str, Any]:
    log = get_logger()
    code = normalize_type(project_type)
    code, pid, dirname = build_project_dirname(workspace_root, code, name)
    type_dir = workspace_root / TYPE_DIRS[code]
    target_dir = type_dir / dirname
    ensure_within_root(workspace_root, target_dir)

    tpl_id = template_id or PROJECT_TYPE_TO_TEMPLATE.get(code)
    if not tpl_id:
        raise ValidationError(f"No hay plantilla configurada para el tipo '{code}'.")
    tpl = registry.resolve(tpl_id)

    ctx = _build_context(
        project_id=pid,
        project_name=name,
        project_type=TYPE_LABELS.get(code, project_type),
        status=status or str(config.get("default_project_status", "active")),
        description=description,
        client=client,
        tags=tags or [],
    )

    fs = FileSystem(workspace_root, dry_run=dry_run, force=force)
    # Ensure type dir exists
    fs.ensure_dir(type_dir)
    apply_template_to_dir(fs, target_dir, tpl, ctx, config)
    for d in extra_dirs or []:
        fs.ensure_dir(target_dir / d)

    log.info("Proyecto: %s -> %s", pid, target_dir)
    return {
        "project_id": pid,
        "project_name": name,
        "project_type": TYPE_LABELS.get(code, project_type),
        "code": code,
        "path": str(target_dir),
        "template": tpl.id,
        "result": fs.result,
    }


def create_freelance_project(
    *,
    workspace_root: Path,
    platform: str,
    name: str,
    config: dict[str, Any],
    registry: TemplateRegistry,
    description: str = "",
    client: str = "",
    tags: list[str] | None = None,
    status: str | None = None,
    dry_run: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    platform_key = platform.strip().lower()
    tpl_id = FREELANCE_PLATFORM_TO_TEMPLATE.get(platform_key)
    if not tpl_id:
        allowed = ", ".join(sorted(FREELANCE_PLATFORM_TO_TEMPLATE))
        raise ValidationError(f"Plataforma freelance desconocida: '{platform}'. Opciones: {allowed}")
    return create_project(
        workspace_root=workspace_root,
        project_type="freelance",
        name=name,
        config=config,
        registry=registry,
        description=description,
        client=client,
        tags=tags,
        status=status,
        dry_run=dry_run,
        force=force,
        template_id=tpl_id,
    )


def find_project_dir(workspace_root: Path, project_id: str) -> Path | None:
    pid = project_id.strip()
    roots = [workspace_root / "01_Proyectos", workspace_root / "05_Archivo"]
    for root in roots:
        if not root.exists():
            continue
        for p in root.iterdir():
            if p.is_dir() and p.name.startswith(pid):
                return p
            # also search one level deeper (type dirs)
            if p.is_dir():
                for child in p.iterdir():
                    if child.is_dir() and child.name.startswith(pid):
                        return child
    # deeper fallback
    for root in roots:
        if not root.exists():
            continue
        for p in root.rglob(f"{pid}*"):
            if p.is_dir() and p.name.startswith(pid):
                return p
    return None


def read_project_metadata(project_dir: Path) -> dict[str, Any]:
    meta_path = project_dir / "PROJECT.yaml"
    if not meta_path.exists():
        return {}
    try:
        data = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def list_projects(workspace_root: Path) -> list[dict[str, Any]]:
    projects: list[dict[str, Any]] = []
    projects_root = workspace_root / "01_Proyectos"
    if not projects_root.exists():
        return projects
    for type_dir in sorted(projects_root.iterdir()):
        if not type_dir.is_dir():
            continue
        for proj in sorted(type_dir.iterdir()):
            if not proj.is_dir():
                continue
            meta = read_project_metadata(proj)
            projects.append(
                {
                    "project_id": meta.get("project_id") or proj.name.split("_", 1)[0],
                    "project_name": meta.get("project_name") or proj.name,
                    "project_type": meta.get("project_type", type_dir.name),
                    "status": meta.get("status", "unknown"),
                    "path": str(proj),
                }
            )
    return projects


def project_info(workspace_root: Path, project_id: str) -> dict[str, Any]:
    proj_dir = find_project_dir(workspace_root, project_id)
    if not proj_dir:
        raise ValidationError(f"Proyecto no encontrado: {project_id}")
    meta = read_project_metadata(proj_dir)
    meta.setdefault("project_id", project_id)
    meta.setdefault("path", str(proj_dir))
    meta.setdefault("name", proj_dir.name)
    return meta


def archive_project(
    *,
    workspace_root: Path,
    project_id: str,
    dry_run: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    proj_dir = find_project_dir(workspace_root, project_id)
    if not proj_dir:
        raise ValidationError(f"Proyecto no encontrado: {project_id}")
    archive_root = workspace_root / "05_Archivo"
    ensure_within_root(workspace_root, archive_root)
    # Preserve type subdir if present
    try:
        rel = proj_dir.relative_to(workspace_root / "01_Proyectos")
        type_subdir = rel.parts[0] if len(rel.parts) > 1 else ""
    except Exception:
        type_subdir = ""
    dest_dir = archive_root / type_subdir / proj_dir.name if type_subdir else archive_root / proj_dir.name
    ensure_within_root(workspace_root, dest_dir)
    if dest_dir.exists():
        raise ValidationError(f"El destino de archivo ya existe: {dest_dir}")
    if not archive_root.exists():
        if not dry_run:
            archive_root.mkdir(parents=True, exist_ok=True)
    if dry_run:
        return {"project_id": project_id, "from": str(proj_dir), "to": str(dest_dir), "dry_run": True}
    dest_dir.parent.mkdir(parents=True, exist_ok=True)
    if proj_dir.resolve() == dest_dir.resolve():
        raise ValidationError(f"El proyecto ya está archivado: {proj_dir}")
    shutil.move(str(proj_dir), str(dest_dir))
    return {"project_id": project_id, "from": str(proj_dir), "to": str(dest_dir), "dry_run": False}


def open_project(workspace_root: Path, project_id: str) -> Path:
    proj_dir = find_project_dir(workspace_root, project_id)
    if not proj_dir:
        raise ValidationError(f"Proyecto no encontrado: {project_id}")
    path = proj_dir
    # Best-effort open; don't fail hard if no opener.
    for cmd in (["xdg-open", str(path)], ["termux-open", str(path)]):
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return path
        except Exception:
            continue
    return path
