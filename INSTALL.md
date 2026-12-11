# Instalación

## Requisitos

- Python 3.11 o superior
- pip
- Recomendado: pipx o venv

No uses `sudo` para instalar dependencias Python.

## Manjaro / Arch

```bash
sudo pacman -S python python-pip python-pipx  # instalación de paquetes del sistema
```

Luego instala la app sin sudo:

```bash
./scripts/install.sh
# o
pipx install .
```

## Linux Mint / Ubuntu / Debian

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv pipx  # paquetes del sistema
```

Luego:

```bash
./scripts/install.sh
# o
pipx install .
```

## Instalación con script local

Desde la raíz del proyecto:

```bash
./scripts/install.sh          # auto: pipx si existe, si no venv
./scripts/install.sh pipx     # fuerza pipx
./scripts/install.sh venv     # fuerza venv
```

El modo `venv` instala el comando en `~/.local/bin/workspace` (asegúrate de tenerlo en `PATH`).

## Instalación para desarrollo

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
pytest
```
