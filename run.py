"""Inicia o English Study Center em http://127.0.0.1:<porta>/ (padrão 8000).

Uso:
    .\\.venv\\Scripts\\python.exe run.py            # só o servidor
    .\\.venv\\Scripts\\python.exe run.py --open     # e abre o navegador
    .\\.venv\\Scripts\\python.exe run.py --port 8001

A porta também pode vir da variável ESC_PORT. Sempre em loopback, sem debug e
sem reloader. Não instala nada, não gera áudio, não carrega o modelo de voz.
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import threading
import urllib.request
import webbrowser

from werkzeug.serving import make_server

from app import create_app

HOST = "127.0.0.1"


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, port)) == 0


def is_our_app(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/health", timeout=2) as resp:
            return json.loads(resp.read()).get("app") == "english-study-center"
    except Exception:  # noqa: BLE001
        return False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="English Study Center (servidor local)")
    ap.add_argument("--port", type=int, default=int(os.environ.get("ESC_PORT", "8000")))
    ap.add_argument("--open", action="store_true", help="abrir o navegador padrão")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    url = f"http://{HOST}:{args.port}/"

    if port_in_use(args.port):
        if is_our_app(args.port):
            print(f"O English Study Center já está rodando em {url}")
            if args.open:
                webbrowser.open(url)
            return 0
        print(f"A porta {args.port} está ocupada por outro programa. Use --port ou ESC_PORT.")
        return 1

    app = create_app()
    server = make_server(HOST, args.port, app, threaded=True)
    print(f"English Study Center em {url}", flush=True)
    print("Para encerrar: feche esta janela ou pressione Ctrl+C.", flush=True)
    if args.open:
        threading.Timer(0.3, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
