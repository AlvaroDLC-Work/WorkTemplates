"""Evaluate files/folders/descriptions to suggest a workspace category."""

from __future__ import annotations

import json
import os
import re
import urllib.request
import urllib.error
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .validation import ValidationError


# Workspace destination categories (relative to workspace root)
CATEGORIES: list[dict[str, Any]] = [
    {"id": "proyecto-obra-civil", "label": "Proyecto Obra Civil", "path": "01_Proyectos/CIV_Obras_Civiles", "type": "project", "project_type": "obra-civil"},
    {"id": "proyecto-topografia", "label": "Proyecto Topografía", "path": "01_Proyectos/TOP_Topografia", "type": "project", "project_type": "topografia"},
    {"id": "proyecto-cad", "label": "Proyecto CAD", "path": "01_Proyectos/CAD_Dibujo_Tecnico", "type": "project", "project_type": "cad"},
    {"id": "proyecto-analisis-datos", "label": "Proyecto Análisis de Datos", "path": "01_Proyectos/DAT_Analisis_Datos", "type": "project", "project_type": "analisis-datos"},
    {"id": "proyecto-ciencia-datos", "label": "Proyecto Ciencia de Datos", "path": "01_Proyectos/DSC_Ciencia_Datos", "type": "project", "project_type": "ciencia-datos"},
    {"id": "proyecto-desarrollo", "label": "Proyecto Desarrollo", "path": "01_Proyectos/DEV_Desarrollo", "type": "project", "project_type": "desarrollo-web"},
    {"id": "proyecto-automatizacion", "label": "Proyecto Automatización/Python", "path": "01_Proyectos/AUT_Automatizacion", "type": "project", "project_type": "automatizacion"},
    {"id": "proyecto-investigacion", "label": "Proyecto Investigación", "path": "01_Proyectos/LAB_Investigacion", "type": "project", "project_type": "investigacion"},
    {"id": "proyecto-freelance", "label": "Proyecto Freelance", "path": "01_Proyectos/FRL_Freelance", "type": "project", "project_type": "freelance"},
    {"id": "area-herramientas-scripts", "label": "Área Herramientas/Scripts", "path": "02_Areas/02_Herramientas/Scripts", "type": "area"},
    {"id": "area-herramientas-linux", "label": "Área Herramientas/Linux", "path": "02_Areas/02_Herramientas/Linux", "type": "area"},
    {"id": "area-bibliotecas-python", "label": "Área Bibliotecas/Python", "path": "02_Areas/03_Bibliotecas/Python", "type": "area"},
    {"id": "area-bibliotecas-cad", "label": "Área Bibliotecas/CAD", "path": "02_Areas/03_Bibliotecas/CAD", "type": "area"},
    {"id": "area-formacion", "label": "Área Formación", "path": "02_Areas/01_Formacion", "type": "area"},
    {"id": "recurso-cad", "label": "Recurso CAD", "path": "03_Recursos/CAD", "type": "resource"},
    {"id": "recurso-python", "label": "Recurso Python", "path": "03_Recursos/Python", "type": "resource"},
    {"id": "recurso-gis", "label": "Recurso GIS", "path": "03_Recursos/GIS", "type": "resource"},
    {"id": "recurso-documentacion", "label": "Recurso Documentación", "path": "03_Recursos/Documentacion", "type": "resource"},
    {"id": "recurso-datos-publicos", "label": "Recurso Datos Públicos", "path": "03_Recursos/Datos_Publicos", "type": "resource"},
    {"id": "inbox", "label": "Inbox (sin clasificar)", "path": "00_Inbox", "type": "inbox"},
]

CATEGORY_BY_ID = {c["id"]: c for c in CATEGORIES}


# Heuristic rules: (category_id, weight, pattern)
EXT_RULES: list[tuple[str, int, set[str]]] = [
    ("proyecto-topografia", 3, {".dwg", ".dxf", ".shp", ".shx", ".dbf", ".prj", ".las", ".laz", ".kml", ".kmz", ".gpx", ".geojson"}),
    ("proyecto-cad", 3, {".dwg", ".dxf", ".dgn", ".step", ".stp", ".igs"}),
    ("proyecto-ciencia-datos", 3, {".ipynb", ".pkl", ".joblib", ".h5", ".parquet"}),
    ("proyecto-analisis-datos", 2, {".csv", ".xlsx", ".xls", ".tsv", ".ods", ".parquet"}),
    ("proyecto-desarrollo", 2, {".html", ".css", ".js", ".ts", ".tsx", ".jsx", ".vue", ".svelte"}),
    ("proyecto-automatizacion", 2, {".py", ".sh", ".bash", ".ps1"}),
    ("recurso-documentacion", 1, {".pdf", ".doc", ".docx", ".md", ".txt", ".pptx"}),
    ("recurso-gis", 2, {".shp", ".geojson", ".tif", ".tiff", ".gpkg"}),
]

NAME_RULES: list[tuple[str, int, re.Pattern[str]]] = [
    ("proyecto-topografia", 4, re.compile(r"topograf|levanta|gnss|estacion.?total|coordenad|utm|curva.?nivel|loteo|catastro|gps", re.I)),
    ("proyecto-obra-civil", 4, re.compile(r"obra|civil|concreto|hormigon|carretera|puente|estructura|metrados|presupuesto|supervision", re.I)),
    ("proyecto-cad", 3, re.compile(r"\bcad\b|plano|dibujo|autocad|blueprint|detalle.?construct", re.I)),
    ("proyecto-ciencia-datos", 4, re.compile(r"machine.?learning|modelo|predic|clasific|sklearn|pytorch|tensorflow|dataset|entren", re.I)),
    ("proyecto-analisis-datos", 3, re.compile(r"analisis|datos|dashboard|reporte|excel|csv|pandas|estadistic|kpi", re.I)),
    ("proyecto-desarrollo", 4, re.compile(r"web|frontend|backend|api|react|next|django|flask|node|app|sitio", re.I)),
    ("proyecto-automatizacion", 3, re.compile(r"automat|script|bot|scrap|etl|pipeline|cron", re.I)),
    ("proyecto-investigacion", 3, re.compile(r"investig|paper|tesis|laboratorio|experimento|hipotesis", re.I)),
    ("proyecto-freelance", 4, re.compile(r"freelance|upwork|fiverr|freelancer|workana|proposal|propuesta|cliente|invoice|contrato", re.I)),
    ("area-herramientas-scripts", 3, re.compile(r"herramient|util|tool|script.?util", re.I)),
    ("area-formacion", 3, re.compile(r"curso|tutorial|aprendiz|capacit|clase|ejercicio", re.I)),
    ("recurso-gis", 3, re.compile(r"\bgis\b|geogra|mapa|raster|vector|qgis", re.I)),
]

CONTENT_HINTS: list[tuple[str, int, re.Pattern[str]]] = [
    ("proyecto-desarrollo", 3, re.compile(r"<!doctype html|<html|import React|from 'react'|express\(|fastapi|next\.config", re.I)),
    ("proyecto-automatizacion", 2, re.compile(r"#!/usr/bin/env python|import argparse|if __name__ == .__main__.", re.I)),
    ("proyecto-ciencia-datos", 3, re.compile(r"sklearn|torch|tensorflow|keras|model\.fit|train_test_split", re.I)),
    ("proyecto-analisis-datos", 2, re.compile(r"pandas|read_csv|dataframe|matplotlib|seaborn|groupby", re.I)),
    ("proyecto-topografia", 2, re.compile(r"coordenad|norte|este|cota|utm|latitud|longitud|estacion", re.I)),
    ("proyecto-obra-civil", 2, re.compile(r"metrados|presupuesto|concreto|obra|resistencia|f'c", re.I)),
    ("proyecto-freelance", 2, re.compile(r"proposal|milestone|upwork|client|deliverable|invoice", re.I)),
]


def _read_text_sample(path: Path, max_bytes: int = 20000) -> str:
    try:
        if not path.is_file():
            return ""
        if path.stat().st_size > 2_000_000:
            return ""
        data = path.read_bytes()[:max_bytes]
        if b"\x00" in data:
            return ""
        return data.decode("utf-8", errors="ignore")
    except Exception:
        return ""


def collect_signals(target: Path, description: str = "") -> dict[str, Any]:
    target = target.expanduser().resolve()
    signals: dict[str, Any] = {
        "path": str(target),
        "name": target.name,
        "is_file": target.is_file(),
        "is_dir": target.is_dir(),
        "suffix": target.suffix.lower() if target.is_file() else "",
        "extensions": [],
        "sample_files": [],
        "text_sample": "",
        "description": description or "",
    }
    exts: set[str] = set()
    samples: list[str] = []
    text_parts: list[str] = []

    if target.is_file():
        exts.add(target.suffix.lower())
        samples.append(target.name)
        text_parts.append(_read_text_sample(target))
    elif target.is_dir():
        for p in sorted(target.rglob("*")):
            if len(samples) >= 60:
                break
            if p.is_file():
                rel = str(p.relative_to(target))
                samples.append(rel)
                exts.add(p.suffix.lower())
                # sample a few relevant text files
                if len(text_parts) < 6 and p.suffix.lower() in {".py", ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".js", ".ts", ".html", ".css", ".csv"}:
                    txt = _read_text_sample(p, max_bytes=8000)
                    if txt:
                        text_parts.append(f"FILE:{rel}\n{txt[:2000]}")
    else:
        raise ValidationError(f"La ruta no existe: {target}")

    signals["extensions"] = sorted(e for e in exts if e)
    signals["sample_files"] = samples[:40]
    signals["text_sample"] = "\n".join(text_parts)[:12000]
    return signals


def evaluate_heuristic(target: Path | None, description: str = "") -> dict[str, Any]:
    scores: dict[str, int] = {c["id"]: 0 for c in CATEGORIES}
    reasons: dict[str, list[str]] = {c["id"]: [] for c in CATEGORIES}
    signals: dict[str, Any] = {"description": description or ""}

    text_blob = (description or "")
    name_blob = ""
    exts: list[str] = []
    if target is not None:
        signals = collect_signals(target, description=description)
        text_blob = "\n".join([signals.get("name", ""), description or "", signals.get("text_sample", "")])
        name_blob = "\n".join([signals.get("name", ""), *signals.get("sample_files", [])])
        exts = signals.get("extensions", [])
    else:
        name_blob = description or ""
        text_blob = description or ""

    for cat_id, weight, extset in EXT_RULES:
        matched = [e for e in exts if e in extset]
        if matched:
            scores[cat_id] += weight * min(len(matched), 3)
            reasons[cat_id].append(f"extensiones: {', '.join(matched[:5])}")

    for cat_id, weight, pattern in NAME_RULES:
        if pattern.search(name_blob) or (description and pattern.search(description)):
            scores[cat_id] += weight
            reasons[cat_id].append(f"coincidencia nombre/descripcion: {pattern.pattern[:40]}")

    for cat_id, weight, pattern in CONTENT_HINTS:
        if text_blob and pattern.search(text_blob):
            scores[cat_id] += weight
            reasons[cat_id].append("coincidencia en contenido")

    # Small bias: generic python script -> automation
    if ".py" in exts and scores["proyecto-ciencia-datos"] == 0 and scores["proyecto-analisis-datos"] == 0:
        scores["proyecto-automatizacion"] += 2
        reasons["proyecto-automatizacion"].append("archivo(s) Python")

    ranked = sorted(CATEGORIES, key=lambda c: (-scores[c["id"]], c["id"]))
    suggestions = []
    for c in ranked:
        s = scores[c["id"]]
        if s <= 0 and c["id"] != "inbox":
            continue
        suggestions.append({
            "category_id": c["id"],
            "label": c["label"],
            "path": c["path"],
            "type": c["type"],
            "project_type": c.get("project_type"),
            "score": s,
            "reasons": reasons[c["id"]][:5],
        })
    if not suggestions:
        suggestions.append({
            "category_id": "inbox", "label": "Inbox (sin clasificar)", "path": "00_Inbox",
            "type": "inbox", "project_type": None, "score": 0, "reasons": ["sin señales claras"],
        })

    best = suggestions[0]
    confidence = "high" if best["score"] >= 6 else "medium" if best["score"] >= 3 else "low"
    return {
        "mode": "heuristic",
        "input": signals,
        "suggestion": best,
        "confidence": confidence,
        "alternatives": suggestions[1:5],
    }
