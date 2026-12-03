"""Entradas do pipeline local e do job agendado."""

import argparse
from datetime import date
import logging

from tcg.collect import collect
from tcg.storage import Lake


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["coletar", "reconstruir", "executar", "importar-arquivo"])
    parser.add_argument("--dados", default="dados", help="diretório local das camadas derivadas")
    parser.add_argument("--publicar", action="store_true", help="publica somente objetos inéditos")
    parser.add_argument("--inicio", type=date.fromisoformat, help="primeiro dia do arquivo (AAAA-MM-DD)")
    parser.add_argument("--fim", type=date.fromisoformat, help="último dia do arquivo (AAAA-MM-DD)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.command == "importar-arquivo":
        from tcg.archive import DEFAULT_END, DEFAULT_START, import_archive

        if args.publicar:
            parser.error("O arquivo histórico é importado localmente.")
        import_archive(args.dados, args.inicio or DEFAULT_START, args.fim or DEFAULT_END)
        return
    if args.inicio or args.fim:
        parser.error("Use --inicio e --fim com importar-arquivo.")
    lake = Lake.from_env()
    if args.command in {"coletar", "executar"}:
        collect(lake)
    if args.command in {"reconstruir", "executar"}:
        from tcg.pipeline import rebuild

        rebuild(lake, args.dados, publish=args.publicar)


if __name__ == "__main__":
    main()
