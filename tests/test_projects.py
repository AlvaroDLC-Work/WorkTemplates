from __future__ import annotations

import json
from pathlib import Path

from workspace_manager.cli import main


def setup_ws(tmp_path):
    ws = tmp_path / "Workspace"
    cfg = tmp_path / "config.yaml"
    assert main(["config", "init", "--config", str(cfg)]) == 0
    assert main(["init", "--root", str(ws), "--config", str(cfg)]) == 0
    return ws, cfg


def parse_json(capsys):
    out = capsys.readouterr().out.strip()
    # find last json object/array in output
    for i in range(len(out)):
        if out[i] in '{[':
            try:
                return json.loads(out[i:])
            except Exception:
                pass
    raise AssertionError(f"No JSON in output: {out!r}")


def test_create_project_by_type(tmp_path, capsys):
    ws, cfg = setup_ws(tmp_path)
    capsys.readouterr()
    assert main(["create", "project", "topografia", "Levantamiento Terreno", "--root", str(ws), "--config", str(cfg)]) == 0
    data = parse_json(capsys)
    assert data["project_id"].startswith("TOP-2026-")
    p = Path(data["path"])
    assert p.exists()
    assert (p / "PROJECT.yaml").exists()
    assert (p / "README.md").exists()
    assert (p / "02_Datos" / "01_Raw").is_dir()
    assert (p / "04_Entregables" / "Coordenadas").is_dir()


def test_create_all_project_types(tmp_path, capsys):
    ws, cfg = setup_ws(tmp_path)
    types = [
        ("obra-civil", "CIV"),
        ("topografia", "TOP"),
        ("cad", "CAD"),
        ("analisis-datos", "DAT"),
        ("ciencia-datos", "DSC"),
        ("desarrollo-web", "DEV"),
        ("python", "AUT"),
        ("automatizacion", "AUT"),
    ]
    for ptype, code in types:
        capsys.readouterr()
        rc = main(["create", "project", ptype, f"Proyecto {ptype}", "--root", str(ws), "--config", str(cfg)])
        assert rc == 0
        data = parse_json(capsys)
        assert data["code"] == code
        assert Path(data["path"]).exists()


def test_create_freelance_projects(tmp_path, capsys):
    ws, cfg = setup_ws(tmp_path)
    for platform in ["upwork", "fiverr", "freelancer", "workana", "general"]:
        capsys.readouterr()
        rc = main(["create", "freelance", platform, f"Job {platform}", "--root", str(ws), "--config", str(cfg)])
        assert rc == 0
        data = parse_json(capsys)
        assert data["project_id"].startswith("FRL-2026-")
        assert Path(data["path"]).exists()


def test_id_generation_increments(tmp_path, capsys):
    ws, cfg = setup_ws(tmp_path)
    capsys.readouterr()
    main(["create", "project", "cad", "Plano Uno", "--root", str(ws), "--config", str(cfg)])
    d1 = parse_json(capsys)
    main(["create", "project", "cad", "Plano Dos", "--root", str(ws), "--config", str(cfg)])
    d2 = parse_json(capsys)
    assert d1["project_id"].endswith("-001")
    assert d2["project_id"].endswith("-002")


def test_no_overwrite(tmp_path, capsys):
    ws, cfg = setup_ws(tmp_path)
    main(["create", "project", "cad", "Plano Uno", "--root", str(ws), "--config", str(cfg)])
    capsys.readouterr()
    # create same folder manually then try to create a file with same name
    target = ws / "00_Inbox" / "test.txt"
    target.write_text("original", encoding="utf-8")
    # re-init should not overwrite
    main(["init", "--root", str(ws), "--config", str(cfg)])
    capsys.readouterr()
    assert target.read_text(encoding="utf-8") == "original"


def test_project_archive(tmp_path, capsys):
    ws, cfg = setup_ws(tmp_path)
    capsys.readouterr()
    main(["create", "project", "cad", "Plano Uno", "--root", str(ws), "--config", str(cfg)])
    data = parse_json(capsys)
    pid = data["project_id"]
    src = Path(data["path"])
    rc = main(["project", "archive", pid, "--root", str(ws), "--config", str(cfg), "--yes"])
    assert rc == 0
    assert not src.exists()
    archived = list((ws / "05_Archivo").rglob(f"{pid}*"))
    assert len(archived) == 1


def test_paths_with_spaces(tmp_path, capsys):
    ws = tmp_path / "My Workspace"
    cfg = tmp_path / "config.yaml"
    main(["config", "init", "--config", str(cfg)])
    main(["init", "--root", str(ws), "--config", str(cfg)])
    capsys.readouterr()
    rc = main(["create", "project", "analisis-datos", "Datos Obra 2026", "--root", str(ws), "--config", str(cfg)])
    assert rc == 0
    data = parse_json(capsys)
    assert Path(data["path"]).exists()


def test_project_list_and_info(tmp_path, capsys):
    ws, cfg = setup_ws(tmp_path)
    main(["create", "project", "dev", "Web App", "--root", str(ws), "--config", str(cfg)])
    capsys.readouterr()
    assert main(["project", "list", "--root", str(ws), "--config", str(cfg)]) == 0
    lst = parse_json(capsys)
    assert len(lst) == 1
    pid = lst[0]["project_id"]
    assert main(["project", "info", pid, "--root", str(ws), "--config", str(cfg)]) == 0
    info = parse_json(capsys)
    assert info["project_id"] == pid
