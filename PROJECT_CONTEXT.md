# Project Context — workspace-manager (WorkTemplates)

> Quick reference for agents/humans. Read this first to avoid re-scanning the repo.

## What this is
- **Name:** `workspace-manager` (CLI command: `workspace`)
- **Version:** `0.1.0` (see `pyproject.toml`)
- **Purpose:** Python CLI to create/manage a professional workspace directory structure and project templates (Spanish-first UX/messages).
- **OS target:** Linux (Manjaro/Linux Mint friendly).
- **Python:** >= 3.11
- **Main dependency:** `PyYAML>=6.0` (dev: `pytest>=7.0`)

## Current folder status (checked 2026-12-09)
- Working dir: `/home/alvarodlc/Projects/workstation-setup/WorkTemplates`
- **Git:** NOT a git repository (`git status` fails). No `.git/` here.
- Notable generated/local artifacts present: `build/`, `workspace_manager.egg-info/`, `__pycache__/` dirs, `.pytest_cache/`. (These are ignored by `.gitignore` but some already exist in the folder.)

## Entry points / how to run
- Console script: `workspace = workspace_manager.cli:main` (`pyproject.toml`)
- Module: `python -m workspace_manager`
- Local install helper: `./scripts/install.sh [auto|pipx|venv]` (no sudo; uses pipx or venv + `~/.local/bin/workspace`)

## High-level architecture
```
workspace_manager/
  cli.py                # argparse CLI, dispatches to commands
  config.py             # load/save config (~/.config/workspace-manager/config.yaml)
  commands/
    init.py             # workspace init
    create.py           # create folder/area/resource/template/project/freelance
    project.py          # list/info/archive/open
    template.py         # list/show/validate
    config_cmd.py       # config init/show/get/set
  core/
    project.py          # project creation, metadata, archive, find/list
    naming.py           # type codes, slug/ID generation (CODE-YEAR-SEQ_slug)
    filesystem.py       # safe FS ops (dry-run/force, no-overwrite default)
    validation.py       # name/path validation, ValidationError
  templates/
    loader.py           # YAML template loading + {var} rendering
    registry.py         # built-in + user template resolution/extends/validate
    schemas/*.yaml      # built-in templates (data-driven, not hardcoded)
  utils/                # logging, prompts
tests/                  # pytest tests (cli-level)
```

## Key behaviors / conventions
- Default workspace root: `~/Workspace` (config key `workspace_root`, or `--root`).
- Config file: `~/.config/workspace-manager/config.yaml` (XDG-style under home).
- Project ID format: `{CODE}-{YEAR}-{SEQ}_{slug}` (e.g. `TOP-2026-001_Levantamiento_Terreno`). IDs are unique by scanning `01_Proyectos/` and `05_Archivo/`.
- No-overwrite by default; `--dry-run` supported; `--force` only for safe/explicit updates.
- Path/name validation blocks traversal/invalid chars (`core/validation.py`).
- Templates are YAML-driven with `extends` (e.g. project templates extend `base-project`). Context vars: `{project_id},{project_name},{project_type},{created_at},{status},{description},{client},{project_slug}`.
- User custom templates: `~/.config/workspace-manager/templates/*.yaml`.

## Built-in template IDs (schemas/)
- Workspace: `workspace`
- Base: `base-project`
- Project types: `obra-civil`(CIV), `topografia`(TOP), `cad`(CAD), `analisis-datos`(DAT), `ciencia-datos`(DSC), `desarrollo-web`(DEV), `automatizacion`(AUT), `investigacion`(LAB)
- Freelance: `freelance-upwork`, `freelance-fiverr`, `freelance-freelancer`, `freelance-workana`, `freelance-general` (code FRL)

## CLI surface (main commands)
- `workspace init [--templates --areas --resources --admin] [--dry-run] [--force] [--root] [--config]`
- `workspace create folder|area|resource|template <name>`
- `workspace create project <type> <name> [--description --client --status --tags --template --frontend-backend --dry-run]`
- `workspace create freelance <platform> <name> [...]`
- `workspace template list|show <name>|validate`
- `workspace project list|info <id>|archive <id> [--yes]|open <id>`
- `workspace config init|show|get <key>|set <key> <value>`
- `workspace eval [target] [--description TEXT] [--ai] [--model M] [--dotenv PATH] [--apply] [--move] [--dry-run] [--root]`

## Tests
- Located in `tests/` (`test_init_and_create.py`, `test_projects.py`, `test_templates_config_validation.py`).
- Run with: `python3 -m pytest -q` (pytest may not be installed in the current shell; install dev deps or use venv).

## Known notes / watch-outs
- No git repo initialized in this folder (decide if this should be a repo or part of a parent repo).
- `build/`, `workspace_manager.egg-info/`, and `__pycache__/` artifacts exist locally; safe to clean if needed.
- `config.py` default config includes `naming_convention` but naming is currently implemented in code (`core/naming.py`); keep in sync if making naming configurable.
- README/USAGE/TEMPLATE_GUIDE/CONFIGURATION/CHANGELOG exist and should be updated when behavior changes.

## Update this file when
- Adding/changing commands, templates, config keys, naming rules, or project structure.
- Bumping version or dependencies.
