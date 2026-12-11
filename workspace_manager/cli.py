"""CLI entry point for workspace-manager."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .commands.config_cmd import config_get, config_init, config_set, config_show
from .commands.create import create_area, create_folder, create_freelance_cmd, create_project_cmd, create_resource, create_template
from .commands.eval_cmd import eval_path
from .commands.init import run_init
from .commands.project import project_archive_cmd, project_info_cmd, project_list_cmd, project_open_cmd
from .commands.template import template_list, template_show, template_validate
from .core.validation import ValidationError
from .utils.logging import setup_logging
from .utils.prompts import confirm


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", help="Ruta raíz del workspace")
    parser.add_argument("--config", help="Ruta al archivo de configuración")
    parser.add_argument("--verbose", action="store_true", help="Salida detallada")
    parser.add_argument("--dry-run", action="store_true", help="Mostrar acciones sin aplicar cambios")
    parser.add_argument("--force", action="store_true", help="Actualizar elementos seguros sin eliminar datos")


def _cfg_path(args: argparse.Namespace) -> Path | None:
    return Path(args.config).expanduser() if getattr(args, "config", None) else None


def _print(data) -> None:
    if isinstance(data, (dict, list)):
        print(json.dumps(data, ensure_ascii=False, indent=2, default=str))
    else:
        print(data)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="workspace", description="Workspace Manager CLI")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = sub.add_parser("init", help="Inicializar workspace")
    _add_common(p_init)
    p_init.add_argument("--templates", action="store_true", help="Crear grupo 04_Plantillas")
    p_init.add_argument("--areas", action="store_true", help="Crear grupo 02_Areas")
    p_init.add_argument("--resources", action="store_true", help="Crear grupo 03_Recursos")
    p_init.add_argument("--admin", action="store_true", help="Crear grupo 06_Administracion")

    # create
    p_create = sub.add_parser("create", help="Crear elementos")
    create_sub = p_create.add_subparsers(dest="create_kind", required=True)

    p_cf = create_sub.add_parser("folder", help="Crear carpeta en el workspace")
    _add_common(p_cf)
    p_cf.add_argument("name")

    p_ca = create_sub.add_parser("area", help="Crear área en 02_Areas")
    _add_common(p_ca)
    p_ca.add_argument("name")

    p_cr = create_sub.add_parser("resource", help="Crear recurso en 03_Recursos")
    _add_common(p_cr)
    p_cr.add_argument("name")

    p_ct = create_sub.add_parser("template", help="Crear plantilla personalizada")
    _add_common(p_ct)
    p_ct.add_argument("name")

    p_cp = create_sub.add_parser("project", help="Crear proyecto")
    _add_common(p_cp)
    p_cp.add_argument("type", help="Tipo de proyecto")
    p_cp.add_argument("name", help="Nombre del proyecto")
    p_cp.add_argument("--description", default="")
    p_cp.add_argument("--client", default="")
    p_cp.add_argument("--status", default=None)
    p_cp.add_argument("--tags", default="")
    p_cp.add_argument("--template", dest="template_id", default=None)
    p_cp.add_argument("--frontend-backend", action="store_true", help="Agregar estructura frontend/backend en proyectos web")

    p_cfl = create_sub.add_parser("freelance", help="Crear proyecto freelance")
    _add_common(p_cfl)
    p_cfl.add_argument("platform", help="Plataforma: upwork, fiverr, freelancer, workana, general")
    p_cfl.add_argument("name", help="Nombre del proyecto")
    p_cfl.add_argument("--description", default="")
    p_cfl.add_argument("--client", default="")
    p_cfl.add_argument("--status", default=None)
    p_cfl.add_argument("--tags", default="")

    # template
    p_tpl = sub.add_parser("template", help="Consultar plantillas")
    tpl_sub = p_tpl.add_subparsers(dest="template_cmd", required=True)
    tpl_sub.add_parser("list", help="Listar plantillas")
    p_ts = tpl_sub.add_parser("show", help="Mostrar plantilla")
    p_ts.add_argument("name")
    tpl_sub.add_parser("validate", help="Validar plantillas")

    # project
    p_proj = sub.add_parser("project", help="Gestionar proyectos")
    proj_sub = p_proj.add_subparsers(dest="project_cmd", required=True)

    p_pl = proj_sub.add_parser("list", help="Listar proyectos")
    _add_common(p_pl)

    p_pi = proj_sub.add_parser("info", help="Información de proyecto")
    _add_common(p_pi)
    p_pi.add_argument("project_id")

    p_pa = proj_sub.add_parser("archive", help="Archivar proyecto")
    _add_common(p_pa)
    p_pa.add_argument("project_id")
    p_pa.add_argument("--yes", action="store_true", help="Confirmar archivado")

    p_po = proj_sub.add_parser("open", help="Abrir proyecto")
    _add_common(p_po)
    p_po.add_argument("project_id")

    # config
    p_cfg = sub.add_parser("config", help="Configuración")
    cfg_sub = p_cfg.add_subparsers(dest="config_cmd", required=True)
    p_ci = cfg_sub.add_parser("init", help="Inicializar configuración")
    p_ci.add_argument("--config", help="Ruta al archivo de configuración")
    p_ci.add_argument("--force", action="store_true")
    p_cs = cfg_sub.add_parser("show", help="Mostrar configuración")
    p_cs.add_argument("--config", help="Ruta al archivo de configuración")
    p_cg = cfg_sub.add_parser("get", help="Obtener valor")
    p_cg.add_argument("key")
    p_cg.add_argument("--config", help="Ruta al archivo de configuración")
    p_cset = cfg_sub.add_parser("set", help="Establecer valor")
    p_cset.add_argument("key")
    p_cset.add_argument("value")
    p_cset.add_argument("--config", help="Ruta al archivo de configuración")

    # eval
    p_eval = sub.add_parser("eval", help="Evaluar archivo/carpeta/texto y sugerir categoría")
    _add_common(p_eval)
    p_eval.add_argument("target", nargs="?", help="Ruta de archivo o carpeta a evaluar")
    p_eval.add_argument("--description", default="", help="Descripción del proyecto/contenido")
    p_eval.add_argument("--ai", action="store_true", help="Usar IA (NVIDIA API) para clasificar")
    p_eval.add_argument("--ai-only", action="store_true", help="Fallar si la IA no devuelve categoría válida")
    p_eval.add_argument("--model", help="Modelo NVIDIA (o env NVIDIA_MODEL)")
    p_eval.add_argument("--dotenv", help="Ruta a .env con NVIDIA_API_KEY")
    p_eval.add_argument("--apply", action="store_true", help="Copiar/mover el elemento a la categoría sugerida")
    p_eval.add_argument("--move", action="store_true", help="Mover en vez de copiar (usar con --apply)")
    p_eval.add_argument("--summary", action="store_true", help="Mostrar solo resumen legible")
    p_eval.add_argument("--no-log", action="store_true", help="No guardar resultado en log")

    return parser


def _tags(raw: str) -> list[str]:
    if not raw:
        return []
    return [t.strip() for t in raw.split(",") if t.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(verbose=getattr(args, "verbose", False))
    try:
        if args.command == "init":
            res = run_init(
                root=args.root,
                config_path=_cfg_path(args),
                templates=args.templates,
                areas=args.areas,
                resources=args.resources,
                admin=args.admin,
                dry_run=args.dry_run,
                force=args.force,
            )
            _print({"root": res["root"], "summary": res["result"].summary()})
            return 0

        if args.command == "create":
            if args.create_kind == "folder":
                res = create_folder(name=args.name, root=args.root, config_path=_cfg_path(args), dry_run=args.dry_run, force=args.force)
            elif args.create_kind == "area":
                res = create_area(name=args.name, root=args.root, config_path=_cfg_path(args), dry_run=args.dry_run, force=args.force)
            elif args.create_kind == "resource":
                res = create_resource(name=args.name, root=args.root, config_path=_cfg_path(args), dry_run=args.dry_run, force=args.force)
            elif args.create_kind == "template":
                res = create_template(name=args.name, root=args.root, config_path=_cfg_path(args), dry_run=args.dry_run, force=args.force)
            elif args.create_kind == "project":
                res = create_project_cmd(
                    project_type=args.type, name=args.name, root=args.root, config_path=_cfg_path(args),
                    description=args.description, client=args.client, status=args.status, tags=_tags(args.tags),
                    dry_run=args.dry_run, force=args.force, template_id=args.template_id,
                    frontend_backend=args.frontend_backend,
                )
                out = {k: v for k, v in res.items() if k != "result"}
                out["summary"] = res["result"].summary()
                _print(out)
                return 0
            elif args.create_kind == "freelance":
                res = create_freelance_cmd(
                    platform=args.platform, name=args.name, root=args.root, config_path=_cfg_path(args),
                    description=args.description, client=args.client, status=args.status, tags=_tags(args.tags),
                    dry_run=args.dry_run, force=args.force,
                )
                out = {k: v for k, v in res.items() if k != "result"}
                out["summary"] = res["result"].summary()
                _print(out)
                return 0
            else:
                parser.error("Subcomando create desconocido")
                return 2
            _print({"path": res.get("path"), "summary": res["result"].summary()})
            return 0

        if args.command == "template":
            if args.template_cmd == "list":
                _print(template_list())
            elif args.template_cmd == "show":
                _print(template_show(args.name))
            elif args.template_cmd == "validate":
                errors = template_validate()
                if errors:
                    _print({"valid": False, "errors": errors})
                    return 1
                _print({"valid": True, "errors": []})
            return 0

        if args.command == "project":
            if args.project_cmd == "list":
                _print(project_list_cmd(root=args.root, config_path=_cfg_path(args)))
            elif args.project_cmd == "info":
                _print(project_info_cmd(project_id=args.project_id, root=args.root, config_path=_cfg_path(args)))
            elif args.project_cmd == "archive":
                if not args.yes and not args.dry_run:
                    if not confirm(f"¿Archivar proyecto {args.project_id}?"):
                        print("Operación cancelada.")
                        return 1
                _print(project_archive_cmd(project_id=args.project_id, root=args.root, config_path=_cfg_path(args), dry_run=args.dry_run, force=args.force))
            elif args.project_cmd == "open":
                _print(project_open_cmd(project_id=args.project_id, root=args.root, config_path=_cfg_path(args)))
            return 0

        if args.command == "config":
            if args.config_cmd == "init":
                _print(config_init(config_path=_cfg_path(args), force=args.force))
            elif args.config_cmd == "show":
                _print(config_show(config_path=_cfg_path(args)))
            elif args.config_cmd == "get":
                _print({args.key: config_get(key=args.key, config_path=_cfg_path(args))})
            elif args.config_cmd == "set":
                _print(config_set(key=args.key, value=args.value, config_path=_cfg_path(args)))
            return 0

        if args.command == "eval":
            res = eval_path(
                target=args.target,
                description=args.description,
                root=args.root,
                config_path=_cfg_path(args),
                use_ai=args.ai,
                ai_only=args.ai_only,
                model=args.model,
                dotenv=args.dotenv,
                apply=args.apply,
                move=args.move,
                dry_run=args.dry_run,
                force=args.force,
                log_result=not args.no_log,
            )
            if args.summary:
                print(res.get("summary", ""))
            else:
                _print(res)
            return 0

        parser.print_help()
        return 2
    except ValidationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nOperación cancelada.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"Error inesperado: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
