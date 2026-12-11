from __future__ import annotations

import json
from pathlib import Path

import pytest

from workspace_manager.cli import main
from workspace_manager.core.validation import ValidationError, validate_name


def setup_ws(tmp_path):
    ws = tmp_path / "Workspace"
    cfg = tmp_path / "config.yaml"
    main(["config", "init", "--config", str(cfg)])
    main(["init", "--root", str(ws), "--config", str(cfg)])
    return ws, cfg


def parse_json(capsys):
    out = capsys.readouterr().out.strip()
    for i in range(len(out)):
        if out[i] in '{[':
            try:
                return json.loads(out[i:])
            except Exception:
                pass
    raise AssertionError(f"No JSON in output: {out!r}")


def test_template_list_show_validate(capsys):
    assert main(["template", "list"]) == 0
    lst = parse_json(capsys)
    ids = {t["id"] for t in lst}
    assert "topografia" in ids
    assert "freelance-upwork" in ids

    assert main(["template", "show", "topografia"]) == 0
    shown = parse_json(capsys)
    assert shown["id"] == "topografia"

    assert main(["template", "validate"]) == 0
    val = parse_json(capsys)
    assert val["valid"] is True


def test_config_show_get_set(tmp_path, capsys):
    cfg = tmp_path / "config.yaml"
    assert main(["config", "init", "--config", str(cfg)]) == 0
    capsys.readouterr()
    assert main(["config", "show", "--config", str(cfg)]) == 0
    shown = parse_json(capsys)
    assert "workspace_root" in shown

    assert main(["config", "get", "default_language", "--config", str(cfg)]) == 0
    got = parse_json(capsys)
    assert got["default_language"] == "es"

    assert main(["config", "set", "default_language", "en", "--config", str(cfg)]) == 0
    capsys.readouterr()
    assert main(["config", "get", "default_language", "--config", str(cfg)]) == 0
    got = parse_json(capsys)
    assert got["default_language"] == "en"


def test_name_validation():
    validate_name("Proyecto OK")
    with pytest.raises(ValidationError):
        validate_name("../evil")
    with pytest.raises(ValidationError):
        validate_name("/abs")
    with pytest.raises(ValidationError):
        validate_name("a/b")
    with pytest.raises(ValidationError):
        validate_name("..")


def test_create_area_resource_template(tmp_path, capsys):
    ws, cfg = setup_ws(tmp_path)
    capsys.readouterr()
    assert main(["create", "area", "MiArea", "--root", str(ws), "--config", str(cfg)]) == 0
    assert (ws / "02_Areas" / "MiArea").is_dir()
    assert main(["create", "resource", "MiRecurso", "--root", str(ws), "--config", str(cfg)]) == 0
    assert (ws / "03_Recursos" / "MiRecurso").is_dir()
    assert main(["create", "template", "mi-template", "--root", str(ws), "--config", str(cfg)]) == 0


def test_dry_run_project_creation(tmp_path, capsys):
    ws, cfg = setup_ws(tmp_path)
    capsys.readouterr()
    rc = main(["create", "project", "cad", "Plano Test", "--root", str(ws), "--config", str(cfg), "--dry-run"])
    assert rc == 0
    # No project dir should be created
    projs = list((ws / "01_Proyectos" / "CAD_Dibujo_Tecnico").iterdir())
    assert projs == []


def test_no_overwrite_project_file(tmp_path, capsys):
    ws, cfg = setup_ws(tmp_path)
    capsys.readouterr()
    main(["create", "project", "cad", "Plano Uno", "--root", str(ws), "--config", str(cfg)])
    data = parse_json(capsys)
    readme = Path(data["path"]) / "README.md"
    readme.write_text("CUSTOM", encoding="utf-8")
    # Re-init workspace should not touch it
    main(["init", "--root", str(ws), "--config", str(cfg)])
    assert readme.read_text(encoding="utf-8") == "CUSTOM"


def test_path_traversal_rejected(tmp_path, capsys):
    ws, cfg = setup_ws(tmp_path)
    capsys.readouterr()
    rc = main(["create", "folder", "../escape", "--root", str(ws), "--config", str(cfg)])
    assert rc != 0
