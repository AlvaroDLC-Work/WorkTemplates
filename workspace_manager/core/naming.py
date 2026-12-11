"""Project naming and ID generation."""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from .validation import ValidationError, validate_project_name


TYPE_CODES = {
    "obra-civil": "CIV",
    "civ": "CIV",
    "topografia": "TOP",
    "top": "TOP",
    "cad": "CAD",
    "analisis-datos": "DAT",
    "datos": "DAT",
    "dat": "DAT",
    "ciencia-datos": "DSC",
    "dsc": "DSC",
    "desarrollo-web": "DEV",
    "web": "DEV",
    "dev": "DEV",
    "python": "AUT",
    "automatizacion": "AUT",
    "aut": "AUT",
    "investigacion": "LAB",
    "laboratorio": "LAB",
    "lab": "LAB",
    "freelance": "FRL",
    "frl": "FRL",
}

TYPE_DIRS = {
    "CIV": "01_Proyectos/CIV_Obras_Civiles",
    "TOP": "01_Proyectos/TOP_Topografia",
    "CAD": "01_Proyectos/CAD_Dibujo_Tecnico",
    "DAT": "01_Proyectos/DAT_Analisis_Datos",
    "DSC": "01_Proyectos/DSC_Ciencia_Datos",
    "DEV": "01_Proyectos/DEV_Desarrollo",
    "AUT": "01_Proyectos/AUT_Automatizacion",
    "LAB": "01_Proyectos/LAB_Investigacion",
    "FRL": "01_Proyectos/FRL_Freelance",
}

TYPE_LABELS = {
    "CIV": "obra-civil",
    "TOP": "topografia",
    "CAD": "cad",
    "DAT": "analisis-datos",
    "DSC": "ciencia-datos",
    "DEV": "desarrollo-web",
    "AUT": "automatizacion",
    "LAB": "investigacion",
    "FRL": "freelance",
}


def normalize_type(project_type: str) -> str:
    key = project_type.strip().lower()
    if key not in TYPE_CODES:
        allowed = ", ".join(sorted({k for k in TYPE_CODES if len(k) > 2}))
        raise ValidationError(f"Tipo de proyecto desconocido: '{project_type}'. Tipos: {allowed}")
    return TYPE_CODES[key]


def slugify_name(name: str) -> str:
    name = validate_project_name(name)
    # Replace spaces and hyphens with underscore, keep alphanum, underscore, accented chars reasonable
    slug = name.strip()
    slug = re.sub(r"[\s\-]+", "_", slug)
    slug = re.sub(r"[^\w]", "_", slug, flags=re.UNICODE)
    slug = re.sub(r"_+", "_", slug).strip("_")
    if not slug:
        raise ValidationError("El nombre del proyecto produce un identificador vacío.")
    return slug


def project_id(code: str, year: int, seq: int) -> str:
    return f"{code}-{year}-{seq:03d}"


def _existing_ids(workspace_root: Path, code: str, year: int) -> set[int]:
    pattern = re.compile(rf"^{re.escape(code)}-{year}-(\d{{3,}})(?:_|$)")
    seqs: set[int] = set()
    search_roots = [workspace_root / "01_Proyectos", workspace_root / "05_Archivo"]
    for root in search_roots:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_dir():
                continue
            m = pattern.match(path.name)
            if m:
                try:
                    seqs.add(int(m.group(1)))
                except ValueError:
                    pass
    return seqs


def generate_project_id(workspace_root: Path, code: str, year: int | None = None) -> str:
    year = year or datetime.now().year
    existing = _existing_ids(workspace_root, code, year)
    seq = max(existing, default=0) + 1
    # ensure uniqueness in case of gaps/oddities
    while seq in existing:
        seq += 1
    return project_id(code, year, seq)


def build_project_dirname(workspace_root: Path, project_type: str, name: str, year: int | None = None) -> tuple[str, str, str]:
    code = normalize_type(project_type)
    pid = generate_project_id(workspace_root, code, year=year)
    slug = slugify_name(name)
    dirname = f"{pid}_{slug}"
    return code, pid, dirname
