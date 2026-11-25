"""Ponto de entrada do Sistema de Controle Bancário."""

from __future__ import annotations

import argparse

from banco_app.web import iniciar_servidor


def main() -> None:
    parser = argparse.ArgumentParser(description="Servidor Web do Sistema de Controle Bancário")
    parser.add_argument("--host", default="127.0.0.1", help="Endereço de escuta (padrão: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Porta HTTP (padrão: 8000)")
    parser.add_argument(
        "--db", default="data/banco.sqlite3", help="Caminho do arquivo SQLite"
    )
    args = parser.parse_args()

    servidor = iniciar_servidor(host=args.host, port=args.port, caminho_db=args.db)
    print(f"Sistema Bancário em execução: http://{args.host}:{args.port}")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando servidor...")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    main()
