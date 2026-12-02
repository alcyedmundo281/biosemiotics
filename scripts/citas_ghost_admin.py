#!/usr/bin/env python3
"""Actualiza el bloque de cita de un solo artículo con la Admin API de Ghost."""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import sys
import time
from typing import Any
from urllib.request import HTTPRedirectHandler, Request, build_opener

from citas_seriado import (
    FIN,
    INICIO,
    Ficha,
    HTMLArticulo,
    bloque,
    cargar_fichas,
    comprobar_etiquetas,
    comprobar_fecha,
    etiquetas,
    fecha_iso,
    leer_articulo,
)
from rutas import blindar_salida, raiz_argumentos, raiz_desde_argumentos

API = "https://biosemiotics.ghost.io/ghost/api/admin/posts/"
CAMPOS = "id,status,url,published_at,updated_at,codeinjection_head"


def combinar_head(previamente: str, generado: str) -> str:
    inicios, finales = previamente.count(INICIO), previamente.count(FIN)
    if inicios == finales == 0:
        separador = "\n" if previamente and not previamente.endswith("\n") else ""
        return previamente + separador + generado
    if inicios != 1 or finales != 1 or previamente.index(FIN) < previamente.index(INICIO):
        raise ValueError("marcadores de cita incompletos, duplicados o desordenados en Ghost")
    inicio = previamente.index(INICIO)
    fin = previamente.index(FIN) + len(FIN)
    return previamente[:inicio] + generado + previamente[fin:]


def token_ghost(clave: str, ahora: int) -> str:
    identificador, separador, secreto = clave.partition(":")
    if not separador or not identificador or not secreto:
        raise ValueError("formato inválido de GHOST_ADMIN_API_KEY")

    def codificar(datos: bytes) -> str:
        return base64.urlsafe_b64encode(datos).decode("ascii").rstrip("=")

    cabecera = {"alg": "HS256", "typ": "JWT", "kid": identificador}
    cuerpo = {"iat": ahora, "exp": ahora + 300, "aud": "/admin/"}
    mensaje = ".".join(codificar(json.dumps(d).encode("utf-8")) for d in (cabecera, cuerpo))
    try:
        llave = bytes.fromhex(secreto)
    except ValueError:
        raise ValueError("secreto hexadecimal inválido en GHOST_ADMIN_API_KEY") from None
    firma = hmac.new(llave, mensaje.encode("ascii"), hashlib.sha256).digest()
    return f"{mensaje}.{codificar(firma)}"


class SinRedireccion(HTTPRedirectHandler):
    def redirect_request(
        self, _req: Request, _fp: Any, _code: int, _msg: str, _headers: Any, _newurl: str,
    ) -> None:
        return None


class GhostAdmin:
    def __init__(self, clave: str) -> None:
        self.clave = clave
        self.transporte = build_opener(SinRedireccion())

    def post(self, ghost_id: str, cambios: dict[str, str] | None = None) -> dict[str, Any]:
        datos = None
        if cambios is not None:
            datos = json.dumps({"posts": [cambios]}, ensure_ascii=False).encode("utf-8")
        req = Request(
            f"{API}{ghost_id}/?fields={CAMPOS}",
            data=datos,
            headers={
                "Authorization": f"Ghost {token_ghost(self.clave, int(time.time()))}",
                "Accept-Version": "v5.0",
                "Content-Type": "application/json",
            },
            method="GET" if cambios is None else "PUT",
        )
        with self.transporte.open(req, timeout=20) as respuesta:
            resultado = json.load(respuesta)
        posts = resultado.get("posts") if isinstance(resultado, dict) else None
        if not isinstance(posts, list) or len(posts) != 1 or not isinstance(posts[0], dict):
            raise ValueError("respuesta de Admin API sin un único post")
        post: dict[str, Any] = posts[0]
        if post.get("id") != ghost_id:
            raise ValueError("el id devuelto por Ghost difiere del solicitado")
        return post


def validar_post(ficha: Ficha, post: dict[str, Any]) -> None:
    if post.get("status") != "published" or post.get("url") != ficha.url:
        raise ValueError("el estado o la URL del post de Admin API difieren del banco")
    publicada = post.get("published_at")
    if not isinstance(publicada, str) or fecha_iso(publicada) != ficha.fecha:
        raise ValueError("published_at de Admin API difiere de fecha_publicacion del banco")
    if "codeinjection_head" not in post:
        raise ValueError("Admin API no devolvió codeinjection_head")


def aplicar(ficha: Ficha, admin: GhostAdmin, pagina: HTMLArticulo) -> bool:
    if pagina.canonica != ficha.url or comprobar_fecha(ficha, pagina):
        raise ValueError("la URL canónica o la fecha pública difieren del banco")
    esperadas = etiquetas(ficha, pagina)
    anterior = admin.post(ficha.ghost_id)
    validar_post(ficha, anterior)
    previo = anterior["codeinjection_head"]
    version = anterior.get("updated_at")
    if (previo is not None and not isinstance(previo, str)) or not isinstance(version, str):
        raise ValueError("respuesta de Ghost con codeinjection_head o updated_at inválido")
    nuevo = combinar_head(previo or "", bloque(esperadas))

    prueba = HTMLArticulo()
    prueba.feed(f"<head>{nuevo}</head>")
    prueba.close()
    if comprobar_etiquetas(esperadas, prueba.citas):
        raise ValueError("la inyección previa ya tiene etiquetas de cita fuera del bloque")
    if previo == nuevo:
        return False

    actualizado = admin.post(ficha.ghost_id, {"updated_at": version, "codeinjection_head": nuevo})
    validar_post(ficha, actualizado)
    if actualizado["codeinjection_head"] != nuevo:
        raise ValueError("Ghost devolvió un codeinjection_head distinto del enviado")
    return True


def main() -> int:
    blindar_salida()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--numero", type=int, required=True, help="número de un artículo publicado")
    raiz_argumentos(parser)
    args = parser.parse_args()
    raiz = raiz_desde_argumentos(parser, args)
    try:
        clave = os.environ.get("GHOST_ADMIN_API_KEY")
        if not clave:
            raise ValueError("falta GHOST_ADMIN_API_KEY en el entorno")
        ficha = next((f for f in cargar_fichas(raiz) if f.numero == args.numero), None)
        if ficha is None:
            raise ValueError("el número solicitado no está publicado")
        cambio = aplicar(ficha, GhostAdmin(clave), leer_articulo(ficha.url))
        print(f"N.º {ficha.numero}: {'actualizado en Ghost' if cambio else 'bloque ya vigente'}")
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
