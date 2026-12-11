# Configuración

Archivo por defecto:

```text
~/.config/workspace-manager/config.yaml
```

## Claves

```yaml
workspace_root: "~/Workspace"
project_templates: {}
default_project_status: "active"
naming_convention: "{code}-{year}-{seq}_{slug}"
default_language: "es"
create_readme: true
create_gitignore: true
create_project_metadata: true
```

## Comandos

```bash
workspace config init
workspace config init --force   # agrega claves faltantes sin borrar valores existentes
workspace config show
workspace config get workspace_root
workspace config set workspace_root ~/Workspace
workspace config set create_readme false
```

## Credenciales IA (NVIDIA) para `workspace eval --ai`

No guardes API keys en `config.yaml`. Usa variables de entorno o un archivo `.env` local.

Ubicación recomendada (fuera del repo):
```text
~/.config/workspace-manager/.env
```

Ejemplo (`.env.example` incluido en el proyecto):
```bash
NVIDIA_API_KEY=tu_api_key
# NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
# NVIDIA_MODEL=meta/llama-3.1-8b-instruct
```

También puedes pasar un archivo explícito:
```bash
workspace eval /ruta/al/proyecto --ai --dotenv ~/.config/workspace-manager/.env
```

## Notas

- `workspace_root` puede cambiarse por configuración o por `--root` en comandos.
- La configuración no debe contener credenciales, tokens ni contraseñas.
- `--config PATH` permite usar un archivo de configuración alternativo.
- `.env` y archivos de secretos están ignorados por git (ver `.gitignore`).
