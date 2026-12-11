"""Project management commands."""

from __future__ import annotations

from pathlib import Path

from ..config import get_workspace_root, load_config
from ..core.project import archive_project, find_project_dir, list_projects, open_project, project_info


def _ws_root(config_path: Path | None, root: str | None) -> Path:
    cfg = load_config(config_path)
    ws = Path(root).expanduser() if root else get_workspace_root(cfg)
    return ws.expanduser().resolve() if ws.exists() else ws.expanduser().absolute()


def project_list_cmd(*, root: str | None = None, config_path: Path | None = None) -> list[dict]:
    return list_projects(_ws_root(config_path, root))


def project_info_cmd(*, project_id: str, root: str | None = None, config_path: Path | None = None) -> dict:
    return project_info(_ws_root(config_path, root), project_id)


def project_archive_cmd(*, project_id: str, root: str | None = None, config_path: Path | None = None, dry_run: bool = False, force: bool = False) -> dict:
    return archive_project(workspace_root=_ws_root(config_path, root), project_id=project_id, dry_run=dry_run, force=force)


def project_open_cmd(*, project_id: str, root: str | None = None, config_path: Path | None = None) -> dict:
    ws = _ws_root(config_path, root)
    path = open_project(ws, project_id)
    return {"project_id": project_id, "path": str(path)}
