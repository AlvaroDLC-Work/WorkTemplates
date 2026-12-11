# Uso

## Inicializar Workspace

```bash
workspace init
workspace init --root ~/Workspace
workspace init --templates --areas --resources --admin
workspace init --dry-run
```

Opciones:
- `--root PATH`: ruta raíz del workspace.
- `--templates`, `--areas`, `--resources`, `--admin`: crear grupos específicos.
- `--dry-run`: muestra acciones sin aplicar cambios.
- `--force`: actualiza elementos seguros sin eliminar datos.

## Crear elementos

```bash
workspace create folder NOMBRE
workspace create area NOMBRE
workspace create resource NOMBRE
workspace create template NOMBRE
```

## Crear proyectos

```bash
workspace create project topografia "Levantamiento Terreno"
workspace create project obra-civil "Supervision Carretera"
workspace create project cad "Plano Vivienda"
workspace create project analisis-datos "Datos Obra"
workspace create project ciencia-datos "Modelo Prediccion"
workspace create project desarrollo-web "Web App"
workspace create project python "Procesamiento CSV"
workspace create project automatizacion "Automatizacion Informes"
```

Opciones útiles:
- `--description "..."` 
- `--client "..."` 
- `--status active` 
- `--tags "tag1,tag2"` 
- `--dry-run` 
- `--force`
- `--frontend-backend` (para desarrollo-web)

## Crear proyectos freelance

```bash
workspace create freelance upwork "GIS Data Processing"
workspace create freelance fiverr "Python Data Cleaning"
workspace create freelance freelancer "Proyecto General"
workspace create freelance workana "Servicio Profesional"
workspace create freelance general "Consultoria"
```

## Plantillas

```bash
workspace template list
workspace template show topografia
workspace template show freelance-upwork
workspace template validate
```

## Gestión de proyectos

```bash
workspace project list
workspace project info PROJECT_ID
workspace project archive PROJECT_ID
workspace project open PROJECT_ID
```

`archive` mueve el proyecto a `05_Archivo/` sin alterar su contenido. Pide confirmación salvo que uses `--yes`.

## Evaluar y clasificar archivos/carpetas (nuevo)

Sugiere a qué categoría del Workspace debe ir un archivo/carpeta (o una descripción).

```bash
# Evaluación heurística (local, sin API)
workspace eval /ruta/al/proyecto
workspace eval /ruta/script.py --description "script para procesar CSV"

# Evaluación con IA (NVIDIA API)
workspace eval /ruta/al/proyecto --ai
workspace eval --description "levantamiento topográfico con GNSS y planos" --ai

# Resumen legible (recomendado)
workspace eval /ruta/al/proyecto --summary --root ~/Workspace

# Aplicar resultado (copiar al destino sugerido dentro del workspace)
workspace eval /ruta/al/proyecto --apply --root ~/Workspace

# Mover en vez de copiar (usar con cuidado)
workspace eval /ruta/al/proyecto --apply --move --root ~/Workspace
```

Notas:
- `--ai` usa `NVIDIA_API_KEY` (y opcional `NVIDIA_BASE_URL`, `NVIDIA_MODEL`).
- Puedes poner la key en `~/.config/workspace-manager/.env` o pasar `--dotenv /ruta/.env`.
- Por defecto no se mueve nada; solo sugiere. `--apply` copia; `--move` mueve.

## Configuración

```bash
workspace config init
workspace config show
workspace config get workspace_root
workspace config set workspace_root ~/Workspace
```
