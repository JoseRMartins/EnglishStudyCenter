"""Proteções do servidor local: Host/Origin de loopback, JSON obrigatório, cabeçalhos.

Não há CORS: nenhuma resposta inclui Access-Control-Allow-*.
"""

from __future__ import annotations

from flask import Flask, abort, request

LOOPBACK_HOSTNAMES = frozenset({"127.0.0.1", "localhost", "[::1]"})
MUTATING = frozenset({"POST", "PUT", "PATCH", "DELETE"})

CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; "
    "media-src 'self'; connect-src 'self'; font-src 'self'; object-src 'none'; "
    "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)
# Mídia servida isolada: um SVG aberto direto não executa script.
MEDIA_CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; media-src 'self'; sandbox"


def hostname_of(host: str) -> str:
    host = host.strip().lower()
    if host.startswith("["):
        end = host.find("]")
        return host[: end + 1] if end > 0 else host
    return host.rsplit(":", 1)[0] if ":" in host else host


def init_app(app: Flask) -> None:
    @app.before_request
    def _guard():
        # Host fora de loopback = DNS rebinding ou acesso pela rede: recusar.
        if hostname_of(request.host) not in LOOPBACK_HOSTNAMES:
            abort(400, description="Host não permitido")
        if request.method in MUTATING:
            origin = request.headers.get("Origin")
            if origin is not None and origin != f"{request.scheme}://{request.host}":
                abort(403, description="Origin não permitido")
            site = request.headers.get("Sec-Fetch-Site")
            if site is not None and site not in ("same-origin", "none"):
                abort(403, description="Requisição de outro site")
            if not request.is_json:
                abort(415, description="Envie JSON (Content-Type: application/json)")

    @app.after_request
    def _headers(resp):
        resp.headers.setdefault("Content-Security-Policy", CSP)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
        if request.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-store"
        return resp
