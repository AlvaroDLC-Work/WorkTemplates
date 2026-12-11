from __future__ import annotations

import json
from pathlib import Path

from workspace_manager.cli import main


def run(args, cwd=None):
    # capture stdout via capsys in tests; here return exit code
    return main(args)


def test_init_creates_structure(tmp_path, capsys):
    ws = tmp_path / "Workspace"
    cfg = tmp_path / "config.yaml"
    assert main(["config", "init", "--config", str(cfg)]) == 0
    capsys.readouterr()
    assert main(["init", "--root", str(ws), "--config", str(cfg)]) == 0
    out = capsys.readouterr().out
    assert "Directorios creados" in out
    assert (ws / "00_Inbox").is_dir()
    assert (ws / "01_Proyectos" / "TOP_Topografia").is_dir()
    assert (ws / "04_Plantillas" / "Proyecto_Freelance" / "Upwork").is_dir()
    assert (ws / "06_Administracion" / "Finanzas").is_dir()
    assert (ws / "99_Temporal").is_dir()


def test_init_dry_run_does_not_create(tmp_path, capsys):
    ws = tmp_path / "Workspace"
    cfg = tmp_path / "config.yaml"
    main(["config", "init", "--config", str(cfg)])
    capsys.readouterr()
    assert main(["init", "--root", str(ws), "--config", str(cfg), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "[dry-run]" in out or "Directorios creados" in out
    # root may or may not exist depending on implementation; but internal dirs should not be created
    assert not (ws / "00_Inbox").exists()


def test_init_partial_continue(tmp_path, capsys):
    ws = tmp_path / "Workspace"
    cfg = tmp_path / "config.yaml"
    main(["config", "init", "--config", str(cfg)])
    main(["init", "--root", str(ws), "--config", str(cfg)])
    capsys.readouterr()
    # run again - should not fail
    assert main(["init", "--root", str(ws), "--config", str(cfg)]) == 0
    out = capsys.readouterr().out
    assert "Existentes omitidos" in out


def test_create_individual_folder(tmp_path, capsys):
    ws = tmp_path / "Workspace"
    cfg = tmp_path / "config.yaml"
    main(["config", "init", "--config", str(cfg)])
    main(["init", "--root", str(ws), "--config", str(cfg)])
    capsys.readouterr()
    assert main(["create", "folder", "MiCarpeta", "--root", str(ws), "--config", str(cfg)]) == 0
    assert (ws / "MiCarpeta").is_dir()
