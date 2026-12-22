#!/usr/bin/env python3
"""Exporta el BibTeX del banco con los títulos públicos de Ghost."""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from banco import cargar, seleccionar_publicables
from indice import ISSN_SERIADO, TITULO_SERIADO
from rutas import (
    blindar_salida,
    desde_raiz,
    escribir_texto,
    raiz_argumentos,
    raiz_desde_argumentos,
)
from verificar_numeracion import verificar as verificar_numeracion
from verificar_publicacion import descargar

AUTOR = "Torres Guerrero, Alcy Edmundo"
ESCAPES_TEX = str.maketrans({
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "&": r"\&", "%": r"\%",
    "#": r"\#", "$": r"\$", "_": r"\_", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
})


def nombres_bibtex(datos: object) -> list[str]:
    if datos is None or datos == []:
        raise ValueError("declara autores explícitos antes de generar la entrada BibTeX")
    if not isinstance(datos, list):
        raise TypeError("autores debe ser una lista")
    autores = []
    for autor in datos:
        if not isinstance(autor, dict):
            raise TypeError("cada autor debe declarar su nombre")
        nombre, apellido = autor.get("nombre"), autor.get("apellido")
        if nombre == "Alcy Edmundo Torres Guerrero" and apellido is None:
            autores.append(AUTOR)
        elif (
            isinstance(nombre, str) and nombre.strip()
            and isinstance(apellido, str) and apellido.strip()
        ):
            autores.append(f"{apellido.strip()}, {nombre.strip()}")
        else:
            raise ValueError("cada autor requiere nombre y apellido explícitos")
    return autores


def autores_bibtex(datos: object) -> str:
    return " and ".join(nombres_bibtex(datos))


class EncabezadoPublico(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.titulos: list[str] = []
        self.canonicas: list[str] = []
        self.partes: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        atributos = dict(attrs)
        if tag == "h1" and "hidden" not in atributos:
            self.partes = []
        elif tag == "br" and self.partes is not None:
            self.partes.append(" ")
        elif tag == "link" and "canonical" in (atributos.get("rel") or "").lower().split():
            self.canonicas.append(atributos.get("href") or "")

    def handle_data(self, data: str) -> None:
        if self.partes is not None:
            self.partes.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "h1" and self.partes is not None:
            titulo = re.sub(r"[ \t\r\n\f]+", " ", "".join(self.partes)).strip(" ")
            self.titulos.append(titulo)
            self.partes = None


def titulo_publico(url: str) -> str:
    try:
        html, final, tipo = descargar(url)
        if final != url or not tipo.lower().startswith("text/html"):
            raise ValueError("la respuesta no es el HTML de la URL del banco")
        pagina = EncabezadoPublico()
        pagina.feed(html.decode("utf-8"))
        pagina.close()
        if pagina.canonicas != [url]:
            raise ValueError("se esperaba una única URL canónica igual a la del banco")
        if len(pagina.titulos) != 1 or not pagina.titulos[0]:
            raise ValueError("se esperaba un único h1 no vacío en el artículo")
        return pagina.titulos[0]
    except (OSError, ValueError) as exc:
        raise ValueError(f"{url}: {exc}") from exc


def obtener_titulos(publicadas: list[dict[str, Any]]) -> dict[str, str]:
    urls = [ficha["url"] for ficha in publicadas]
    with ThreadPoolExecutor(max_workers=4) as pool:
        return dict(zip(urls, pool.map(titulo_publico, urls)))


def renderizar(
    entidades: list[dict[str, Any]], titulos_publicos: Mapping[str, str] | None,
    entidad_id: str | None = None,
) -> str:
    verificar_numeracion(entidades)
    publicadas = seleccionar_publicables(entidades, solo_publicados=True)
    if entidad_id is not None:
        publicadas = [ficha for ficha in publicadas if ficha["id"] == entidad_id]
        if len(publicadas) != 1:
            raise ValueError(f"no se encontró una ficha publicada única para {entidad_id}")
    publicadas.sort(key=lambda ficha: ficha["numero"])
    autorias = []
    for ficha in publicadas:
        try:
            autorias.append(autores_bibtex(ficha.get("autores")))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{ficha['id']}: {exc}") from exc
    if titulos_publicos is None:
        titulos_publicos = obtener_titulos(publicadas)
    entradas = []
    for ficha, autor in zip(publicadas, autorias):
        numero = ficha["numero"]
        fecha = datetime.fromisoformat(ficha["fecha_publicacion"].replace("Z", "+00:00"))
        anio = fecha.astimezone(timezone.utc).year
        # Las 56 fichas históricas de 2026 preceden al campo volumen.
        volumen = ficha.get("volumen", 1 if anio == 2026 else None)
        if type(volumen) is not int or volumen < 1:
            raise ValueError(f"{ficha['_archivo']}: falta un volumen válido del seriado")
        if entidad_id is not None and volumen != anio - 2025:
            raise ValueError(f"{ficha['_archivo']}: volumen incompatible con el año UTC {anio}")
        titulo = titulos_publicos.get(ficha["url"])
        if not titulo or not titulo.strip():
            raise ValueError(f"{ficha['_archivo']}: falta el h1 público de Ghost")
        if entidad_id is not None and titulo != ficha["titulo"]:
            raise ValueError(f"{ficha['_archivo']}: el título del banco no coincide con el h1 público")
        campos = {
            "author": autor.translate(ESCAPES_TEX),
            "title": titulo.translate(ESCAPES_TEX),
            "journal": TITULO_SERIADO,
            "year": str(anio),
            "volume": str(volumen),
            "pages": f"e{numero}",
            "issn": ISSN_SERIADO,
            "url": ficha["url"],
            **({"doi": ficha["doi_articulo"]} if ficha.get("doi_articulo") else {}),
        }
        lineas = [f"@article{{biosemiotica{anio}e{numero},"]
        lineas.append(",\n".join(f"  {campo:<7} = {{{valor}}}" for campo, valor in campos.items()))
        entradas.append("\n".join([*lineas, "}"]))
    return "\n\n".join(entradas) + "\n"


def main() -> int:
    blindar_salida()
    parser = argparse.ArgumentParser(description=__doc__)
    raiz_argumentos(parser)
    parser.add_argument("--salida", type=Path)
    parser.add_argument("--id", help="exporta solo esta ficha publicada")
    args = parser.parse_args()
    raiz = raiz_desde_argumentos(parser, args)
    if args.id and args.salida is None:
        parser.error("--id requiere --salida para evitar sobreescribir el BibTeX completo")
    destino = desde_raiz(raiz, args.salida or Path("build/biosemiotica.bib"))
    try:
        entidades = cargar(raiz)
        contenido = renderizar(entidades, None, args.id)
        destino.parent.mkdir(parents=True, exist_ok=True)
        escribir_texto(destino, contenido)
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(destino)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
