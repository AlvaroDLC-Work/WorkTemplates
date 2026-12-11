"""Eval/classification command."""

from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import shutil

from ..config import get_workspace_root, load_config
from ..core.ai import classify_with_nvidia, ensure_api_env_loaded
from ..core.eval import CATEGORIES, CATEGORY_BY_ID, evaluate_heuristic
from ..core.filesystem import FileSystem
from ..core.validation import ValidationError, ensure_within_root


def _ws_root(config_path: Path | None, root: str | None) -> Path:
    cfg = load_config(config_path)
    ws = Path(root).expanduser() if root else get_workspace_root(cfg)
    return ws.expanduser().resolve() if ws.exists() else ws.expanduser().absolute()


def _unique_destination(dest_dir: Path, name: str) -> Path:
    candidate = dest_dir / name
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    suffix = candidate.suffix
    i = 2
    while True:
        c = dest_dir / f"{stem}_{i}{suffix}"
        if not c.exists():
            return c
        i += 1


def _log_dir(config_path: Path | None) -> Path:
    base = Path(config_path).expanduser().resolve().parent if config_path else (Path.home() / ".config" / "workspace-manager")
    return base / "logs"


def append_eval_log(result: dict, *, config_path: Path | None = None) -> str:
    log_dir = _log_dir(config_path)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "eval.jsonl"
    entry = {"timestamp": datetime.now().astimezone().isoformat(timespec="seconds"), **result}
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return str(log_path)


def format_eval_summary(result: dict) -> str:
    inp = result.get("input", {})
    sug = result.get("suggestion", {})
    lines: list[str] = []
    lines.append("Resumen de evaluación")
    lines.append("- Objetivo: " + (inp.get("target") or inp.get("description") or "(sin objetivo)"))
    if inp.get("description") and inp.get("target"):
        lines.append(f"- Descripción: {inp['description']}")
    lines.append(f"- Pertenece a: {sug.get('label', 'N/A')} ({sug.get('path', 'N/A')})")
    if result.get("suggested_destination"):
        lines.append(f"- Destino sugerido: {result['suggested_destination']}")
    lines.append(f"- Confianza: {result.get('confidence', 'N/A')}")
    reasons = sug.get("reasons") or []
    if reasons:
        lines.append("- Motivos: " + "; ".join(str(r) for r in reasons[:3]))
    alts = result.get("alternatives") or []
    if alts:
        alt_text = ", ".join(f"{a.get('label')} [{a.get('path')}]" for a in alts[:2])
        lines.append(f"- Alternativas: {alt_text}")
    applied = result.get("applied")
    if applied:
        state = "simulado" if applied.get("dry_run") else "aplicado"
        lines.append(f"- Acción ({state}): {applied.get('action')} -> {applied.get('to')}")
    else:
        lines.append("- Acción: solo sugerencia (no se movió/copió nada)")
    if result.get("log_file"):
        lines.append(f"- Log: {result['log_file']}")
    return "\n".join(lines)


def eval_path(
    *,
    target: str | None = None,
    description: str = "",
    root: str | None = None,
    config_path: Path | None = None,
    use_ai: bool = False,
    ai_only: bool = False,
    model: str | None = None,
    dotenv: str | None = None,
    apply: bool = False,
    move: bool = False,
    dry_run: bool = False,
    force: bool = False,
    log_result: bool = True,
) -> dict:
    if not target and not description.strip():
        raise ValidationError("Debes indicar una ruta o una descripción (--description).")

    target_path = Path(target).expanduser().resolve() if target else None
    if target_path is not None and not target_path.exists():
        raise ValidationError(f"La ruta no existe: {target_path}")

    # Heuristic baseline
    heuristic = evaluate_heuristic(target_path, description=description)
    result: dict = {
        "input": {
            "target": str(target_path) if target_path else None,
            "description": description or None,
        },
        "heuristic": heuristic,
        "ai": None,
        "suggestion": heuristic["suggestion"],
        "confidence": heuristic["confidence"],
        "alternatives": heuristic["alternatives"],
    }

    if use_ai:
        ensure_api_env_loaded(config_path=config_path, dotenv=dotenv)
        payload = {
            "target_name": target_path.name if target_path else None,
            "target_path": str(target_path) if target_path else None,
            "description": description or "",
            "signals": heuristic.get("input", {}),
            "categories": [
                {"id": c["id"], "label": c["label"], "path": c["path"], "type": c["type"]}
                for c in CATEGORIES
            ],
            "heuristic_suggestion": heuristic.get("suggestion"),
        }
        ai = classify_with_nvidia(prompt_payload=payload, model=model)
        result["ai"] = {k: v for k, v in ai.items() if k != "_raw"}
        cat_id = str(ai.get("category_id") or "").strip()
        if cat_id in CATEGORY_BY_ID:
            c = CATEGORY_BY_ID[cat_id]
            result["suggestion"] = {
                "category_id": c["id"],
                "label": c["label"],
                "path": c["path"],
                "type": c["type"],
                "project_type": c.get("project_type"),
                "score": None,
                "reasons": [ai.get("reason")] if ai.get("reason") else ["clasificación IA"],
            }
            result["confidence"] = ai.get("confidence") or result["confidence"]
            result["suggested_name"] = ai.get("suggested_name")
            result["notes"] = ai.get("notes")
        elif ai_only:
            raise ValidationError(f"La IA devolvió una categoría desconocida: {cat_id}")
        else:
            result["ai_warning"] = f"Categoría IA desconocida '{cat_id}', se mantiene sugerencia heurística."

    # Compute destination
    ws = _ws_root(config_path, root)
    suggestion = result["suggestion"]
    dest_base = ws / suggestion["path"]
    result["workspace_root"] = str(ws)
    result["suggested_destination_base"] = str(dest_base)

    if target_path is not None:
        result["suggested_destination"] = str(dest_base / target_path.name)

    # Apply action
    if apply:
        if target_path is None:
            raise ValidationError("--apply requiere una ruta de archivo/carpeta (no solo descripción).")
        if not ws.exists():
            raise ValidationError(f"El workspace no existe: {ws}. Ejecuta 'workspace init' primero.")
        ensure_within_root(ws, dest_base)
        if not dry_run:
            dest_base.mkdir(parents=True, exist_ok=True)
        dest = _unique_destination(dest_base, target_path.name)
        ensure_within_root(ws, dest)
        action = "move" if move else "copy"
        if dry_run:
            result["applied"] = {"action": action, "from": str(target_path), "to": str(dest), "dry_run": True}
        else:
            if move:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(target_path), str(dest))
            else:
                if target_path.is_dir():
                    shutil.copytree(target_path, dest)
                else:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(target_path, dest)
            result["applied"] = {"action": action, "from": str(target_path), "to": str(dest), "dry_run": False}

    if log_result:
        result["log_file"] = append_eval_log(result, config_path=config_path)
    result["summary"] = format_eval_summary(result)
    return result
