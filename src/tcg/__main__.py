"""Entradas do pipeline local e do job agendado."""

import argparse
from datetime import date
import logging

from tcg.backup import DEFAULT_BACKUP, backup_raw
from tcg.collect import collect, reconcile_cdi
from tcg.storage import Lake


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["coletar", "reconstruir", "executar", "importar-arquivo", "backup"])
    parser.add_argument("--dados", default="dados", help="diretório local das camadas derivadas")
    parser.add_argument("--publicar", action="store_true", help="publica as camadas e atualiza as tabelas derivadas canônicas")
    parser.add_argument("--inicio", type=date.fromisoformat, help="primeiro dia do arquivo (AAAA-MM-DD)")
    parser.add_argument("--fim", type=date.fromisoformat, help="último dia do arquivo (AAAA-MM-DD)")
    parser.add_argument("--dia", type=date.fromisoformat, help="repete a leitura de um bruto completo (AAAA-MM-DD)")
    parser.add_argument("--reconciliar-cdi", action="store_true", help="atualiza somente o CDI antes do rebuild")
    parser.add_argument("--destino", help="pasta externa para o backup do bruto")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.dia is not None and args.command != "coletar":
        parser.error("Use --dia somente com coletar.")
    if args.reconciliar_cdi and (args.command != "reconstruir" or not args.publicar):
        parser.error("Use --reconciliar-cdi com reconstruir --publicar.")
    if args.destino and args.command != "backup":
        parser.error("Use --destino somente com backup.")
    if args.command == "importar-arquivo":
        from tcg.archive import DEFAULT_END, DEFAULT_START, import_archive

        if args.publicar:
            parser.error("O arquivo histórico é importado localmente.")
        import_archive(args.dados, args.inicio or DEFAULT_START, args.fim or DEFAULT_END)
        return
    if args.inicio or args.fim:
        parser.error("Use --inicio e --fim com importar-arquivo.")
    lake = Lake.from_env()
    if args.command == "backup":
        backup_raw(lake, args.destino or DEFAULT_BACKUP)
    if args.command in {"coletar", "executar"}:
        collect(lake, day=args.dia, replay=args.dia is not None)
    if args.command in {"reconstruir", "executar"}:
        from tcg.pipeline import rebuild

        if args.reconciliar_cdi:
            reconcile_cdi(lake)
        rebuild(lake, args.dados, publish=args.publicar)


if __name__ == "__main__":
    main()
