# Changelog

## [0.1.0] - 2026-11-25

### Added
- CLI `workspace` con comandos `init`, `create`, `template`, `project`, `config`.
- Inicialización de estructura Workspace completa y selectiva.
- Plantillas base y especializadas para CIV, TOP, CAD, DAT, DSC, DEV, AUT, LAB.
- Plantillas freelance para Upwork, Fiverr, Freelancer, Workana y General.
- Generación automática de IDs por tipo y año.
- Configuración local en `~/.config/workspace-manager/config.yaml`.
- Modo `--dry-run`, validación de nombres, protección path traversal y no sobrescritura por defecto.
- Archivado de proyectos a `05_Archivo/`.
- Pruebas pytest y documentación inicial.
