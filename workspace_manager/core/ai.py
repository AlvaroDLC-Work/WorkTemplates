"""Optional AI classification helpers (NVIDIA API compatible)."""

from __future__ import annotations

import json
import os
import urllib.request
import urllib.error
from pathlib import Path
from typing import Any

from .validation import ValidationError


def load_dotenv(path: Path) -> dict[str, str]:
    """Load a simple .env file (KEY=VALUE). Does not override existing env vars."""
    loaded: dict[str, str] = {}
    if not path.exists() or not path.is_file():
        return loaded
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if not key:
            continue
        loaded[key] = value
        os.environ.setdefault(key, value)
    return loaded


def _default_env_candidates(config_path: Path | None = None) -> list[Path]:
    cands: list[Path] = []
    # explicit config dir .env
    if config_path is not None:
        cands.append(config_path.expanduser().resolve().parent / ".env")
    cands.append(Path.home() / ".config" / "workspace-manager" / ".env")
    cands.append(Path.cwd() / ".env")
    return cands


def ensure_api_env_loaded(config_path: Path | None = None, dotenv: str | None = None) -> Path | None:
    if dotenv:
        p = Path(dotenv).expanduser()
        load_dotenv(p)
        return p if p.exists() else p
    for p in _default_env_candidates(config_path):
        if p.exists():
            load_dotenv(p)
            return p
    # still attempt default location (no-op) so callers know expected path
    return None


import re


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    # direct JSON
    try:
        obj = json.loads(text)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    # fenced or embedded
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    raise ValidationError("La respuesta de IA no contenía JSON válido.")


def classify_with_nvidia(*, prompt_payload: dict[str, Any], model: str | None = None, timeout: int = 60) -> dict[str, Any]:
    api_key = os.environ.get("NVIDIA_API_KEY") or os.environ.get("NVIDIA_NIM_API_KEY")
    if not api_key:
        raise ValidationError(
            "Falta API key. Define NVIDIA_API_KEY en el entorno o en ~/.config/workspace-manager/.env"
        )
    base_url = os.environ.get("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1").rstrip("/")
    model_name = model or os.environ.get("NVIDIA_MODEL", "meta/llama-3.1-8b-instruct")
    url = f"{base_url}/chat/completions"

    system = (
        "Eres un clasificador de archivos/proyectos para un workspace en Linux. "
        "Responde SOLO JSON válido, sin markdown. "
        "Debes elegir la mejor categoria_id de la lista proporcionada."
    )
    user = (
        "Clasifica este elemento y devuelve JSON con llaves: "
        "category_id, confidence (high|medium|low), reason, suggested_name, notes. "
        "suggested_name debe ser un nombre corto de proyecto/carpeta si aplica, o null.\n\n"
        + json.dumps(prompt_payload, ensure_ascii=False)
    )

    body = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.1,
        "max_tokens": 400,
        "stream": False,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="ignore")[:500]
        raise ValidationError(f"Error API NVIDIA ({exc.code}): {detail}") from exc
    except Exception as exc:
        raise ValidationError(f"No se pudo consultar la API NVIDIA: {exc}") from exc

    try:
        data = json.loads(raw)
    except Exception as exc:
        raise ValidationError(f"Respuesta inválida de la API NVIDIA: {exc}") from exc

    try:
        content = data["choices"][0]["message"]["content"]
    except Exception as exc:
        raise ValidationError(f"Respuesta inesperada de la API NVIDIA: {data}") from exc

    parsed = _extract_json(content if isinstance(content, str) else json.dumps(content, ensure_ascii=False))
    parsed["_model"] = model_name
    return parsed
