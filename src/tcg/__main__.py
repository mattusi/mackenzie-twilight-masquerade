"""Entradas do pipeline local e do job agendado."""

import argparse
import logging

from tcg.collect import collect
from tcg.storage import Lake


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["coletar", "reconstruir", "executar"])
    parser.add_argument("--dados", default="dados", help="diretório local das camadas derivadas")
    parser.add_argument("--publicar", action="store_true", help="publica somente objetos inéditos")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    lake = Lake.from_env()
    if args.command in {"coletar", "executar"}:
        collect(lake)
    if args.command in {"reconstruir", "executar"}:
        from tcg.pipeline import rebuild

        rebuild(lake, args.dados, publish=args.publicar)


if __name__ == "__main__":
    main()
