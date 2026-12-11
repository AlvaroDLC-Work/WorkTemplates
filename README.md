# Workspace Manager

`workspace-manager` es una aplicación CLI en Python para crear y administrar una estructura profesional, modular y replicable de directorios y plantillas de proyectos.

## Características

- Inicializa un Workspace estándar en `~/Workspace/` (configurable).
- Crea carpetas, áreas, recursos y plantillas personalizadas.
- Genera proyectos por tipo: obra civil, topografía, CAD, análisis de datos, ciencia de datos, desarrollo web, Python/automatización e investigación.
- Genera proyectos freelance para Upwork, Fiverr, Freelancer, Workana y General.
- Crea IDs automáticos por tipo y año (`TOP-2026-001`).
- No sobrescribe archivos existentes por defecto.
- Incluye modo `--dry-run`, validación de nombres, protección contra path traversal y configuración local.
- Evalúa archivos/carpetas/texto y sugiere categoría de destino (`workspace eval`), con opción de clasificación por IA (NVIDIA API) usando `.env` local.

## Requisitos

- Python 3.11+
- Linux (probado para flujos compatibles con Manjaro y Linux Mint)
- Dependencia: PyYAML

## Instalación rápida

```bash
./scripts/install.sh
```

O con pipx:

```bash
pipx install .
```

Ver [INSTALL.md](INSTALL.md) para detalles.

## Uso rápido

```bash
workspace init
workspace create project topografia "Levantamiento Terreno"
workspace create freelance upwork "GIS Data Processing"
workspace template list
workspace project list
```

Ver [USAGE.md](USAGE.md) para la referencia completa.

## Estructura principal

```text
Workspace/
├── 00_Inbox/
├── 01_Proyectos/
├── 02_Areas/
├── 03_Recursos/
├── 04_Plantillas/
├── 05_Archivo/
├── 06_Administracion/
└── 99_Temporal/
```

## Documentación

- [INSTALL.md](INSTALL.md)
- [USAGE.md](USAGE.md)
- [TEMPLATE_GUIDE.md](TEMPLATE_GUIDE.md)
- [CONFIGURATION.md](CONFIGURATION.md)
- [CHANGELOG.md](CHANGELOG.md)
