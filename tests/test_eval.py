from __future__ import annotations

import json

from workspace_manager.cli import main


def _parse_json(capsys):
    out = capsys.readouterr().out.strip()
    for i in range(len(out)):
        if out[i] in '{[':
            try:
                return json.loads(out[i:])
            except Exception:
                pass
    raise AssertionError(f"No JSON: {out!r}")


def test_eval_description_only(tmp_path, capsys):
    cfg = tmp_path / "config.yaml"
    main(["config", "init", "--config", str(cfg)])
    capsys.readouterr()
    rc = main(["eval", "--description", "levantamiento topografico con GNSS y coordenadas", "--config", str(cfg)])
    assert rc == 0
    data = _parse_json(capsys)
    assert data["suggestion"]["category_id"] == "proyecto-topografia"


def test_eval_file_path(tmp_path, capsys):
    cfg = tmp_path / "config.yaml"
    ws = tmp_path / "Workspace"
    main(["config", "init", "--config", str(cfg)])
    main(["init", "--root", str(ws), "--config", str(cfg)])
    f = tmp_path / "analisis.py"
    f.write_text("import pandas as pd\n# analisis de datos\n", encoding="utf-8")
    capsys.readouterr()
    rc = main(["eval", str(f), "--config", str(cfg), "--root", str(ws)])
    assert rc == 0
    data = _parse_json(capsys)
    assert data["suggestion"]["type"] in {"project", "area", "resource", "inbox"}
    assert "suggested_destination" in data


def test_eval_apply_copy(tmp_path, capsys):
    cfg = tmp_path / "config.yaml"
    ws = tmp_path / "Workspace"
    main(["config", "init", "--config", str(cfg)])
    main(["init", "--root", str(ws), "--config", str(cfg)])
    src = tmp_path / "miproyecto"
    src.mkdir()
    (src / "plano.dwg").write_text("cad", encoding="utf-8")
    capsys.readouterr()
    rc = main(["eval", str(src), "--description", "plano cad obra", "--apply", "--root", str(ws), "--config", str(cfg)])
    assert rc == 0
    data = _parse_json(capsys)
    assert "applied" in data
    dest = data["applied"]["to"]
    from pathlib import Path
    assert Path(dest).exists()
    assert src.exists()  # copy by default
