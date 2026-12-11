# Guía de plantillas

Las plantillas base del sistema se encuentran en `workspace_manager/templates/schemas/` como archivos YAML. El código Python no contiene toda la estructura embebida; las plantillas se cargan desde estos archivos.

## Tipos

- `workspace`: estructura principal del Workspace.
- `base`: base común para proyectos.
- `project`: plantillas por disciplina.
- `freelance`: plantillas para plataformas freelance.

## Plantillas incluidas

### Proyectos
- `obra-civil` (CIV)
- `topografia` (TOP)
- `cad` (CAD)
- `analisis-datos` (DAT)
- `ciencia-datos` (DSC)
- `desarrollo-web` (DEV)
- `automatizacion` (AUT)
- `investigacion` (LAB)

### Freelance
- `freelance-upwork`
- `freelance-fiverr`
- `freelance-freelancer`
- `freelance-workana`
- `freelance-general`

## Esquema YAML

```yaml
id: mi-plantilla
name: Mi Plantilla
kind: project
code: XXX
extends: base-project
description: Descripción
dirs:
  - ruta/dir
files:
  - path: README.md
    optional: true
    condition: create_readme
    content: |
      # {project_name}
```

## Variables de contexto

Disponibles en `content`:

- `{project_id}`
- `{project_name}`
- `{project_type}`
- `{created_at}`
- `{status}`
- `{description}`
- `{client}`
- `{project_slug}`

## Plantillas personalizadas

Crear esqueleto:

```bash
workspace create template mi-plantilla
```

Por defecto se crea en `~/.config/workspace-manager/templates/mi-plantilla.yaml`. Luego puedes editarla y validarla:

```bash
workspace template validate
workspace template show mi-plantilla
```
