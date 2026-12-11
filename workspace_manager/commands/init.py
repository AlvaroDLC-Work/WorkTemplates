"""Workspace initialization command."""

from __future__ import annotations

from pathlib import Path

from ..config import DEFAULT_CONFIG, ensure_config, get_workspace_root, load_config
from ..core.filesystem import FileSystem
from ..core.validation import ensure_within_root
from ..templates.registry import TemplateRegistry
from ..utils.logging import get_logger


CORE_DIRS = [
    "00_Inbox",
    "01_Proyectos",
    "05_Archivo",
    "99_Temporal",
]

GROUP_DIRS = {
    "templates": ["04_Plantillas"],
    "areas": ["02_Areas"],
    "resources": ["03_Recursos"],
    "admin": ["06_Administracion"],
}


def run_init(
    *,
    root: str | None = None,
    config_path: Path | None = None,
    templates: bool = False,
    areas: bool = False,
    resources: bool = False,
    admin: bool = False,
    dry_run: bool = False,
    force: bool = False,
) -> dict:
    log = get_logger()
    cfg = load_config(config_path)
    ws_root = Path(root).expanduser() if root else get_workspace_root(cfg)
    ws_root = ws_root.expanduser().resolve() if ws_root.exists() else ws_root.expanduser().absolute()
    # Ensure root is a sane path; we create it if needed.
    ws_root.mkdir(parents=True, exist_ok=True) if not dry_run else None

    registry = TemplateRegistry()
    tpl = registry.resolve("workspace")

    selected_groups = {k for k, v in {"templates": templates, "areas": areas, "resources": resources, "admin": admin}.items() if v}
    select_all = len(selected_groups) == 0

    # Filter dirs based on flags
    allowed_prefixes = set(CORE_DIRS)
    for g, prefixes in GROUP_DIRS.items():
        if select_all or g in selected_groups:
            allowed_prefixes.update(prefixes)
    # Always include 01_Proyectos subdirs? They are part of main structure; if select_all, yes.
    # For selective init, include only selected top-level groups plus core. Project subdirs belong to core projects.
    dirs = []
    for d in tpl.dirs:
        top = d.split("/", 1)[0]
        if select_all:
            dirs.append(d)
        else:
            # include if top-level is in allowed prefixes or is a core dir
            if any(d == p or d.startswith(p + "/") for p in allowed_prefixes):
                dirs.append(d)
            elif top == "01_Proyectos":
                dirs.append(d)  # keep project categories

    files = []
    for f in tpl.files:
        top = f.path.split("/", 1)[0]
        if select_all or any(f.path == p or f.path.startswith(p + "/") for p in allowed_prefixes) or top == "01_Proyectos":
            files.append(f)

    fs = FileSystem(ws_root, dry_run=dry_run, force=force)
    log.info("Inicializando workspace en: %s", ws_root)
    for d in dirs:
        fs.ensure_dir(ws_root / d)
    for f in files:
        fs.write_file(ws_root / f.path, f.content)

    # Ensure config exists
    if not dry_run:
        ensure_config(config_path)
    return {"root": str(ws_root), "result": fs.result}
