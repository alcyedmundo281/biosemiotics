#!/usr/bin/env python3
"""Genera fragmentos de Scholar y verifica el HTML público del seriado."""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

from banco import cargar, seleccionar_publicables
from bibtex_seriado import AUTOR, EncabezadoPublico, nombres_bibtex
from indice import ISSN_SERIADO, TITULO_SERIADO
from rutas import blindar_salida, resolver_raiz
from verificar_publicacion import DOMINIO_PUBLICO, descargar

ATLAS = urljoin(DOMINIO_PUBLICO, "atlas/")
SITEMAP = urljoin(DOMINIO_PUBLICO, "sitemap-pages.xml")
INICIO = "citation:start"
FIN = "citation:end"


def fecha_utc(valor: str) -> date:
    fecha = datetime.fromisoformat(valor.replace("Z", "+00:00"))
    if fecha.utcoffset() is None:
        raise ValueError("la fecha de publicación requiere una zona horaria")
    return fecha.astimezone(timezone.utc).date()


@dataclass(frozen=True)
class Ficha:
    id: str
    numero: int
    titulo: str
    url: str
    dia: date
    autores: list[str]
    autor_por_defecto: bool
    doi_articulo: str = ""

    @classmethod
    def del_banco(cls, datos: dict[str, Any]) -> Ficha:
        autores = datos.get("autores")
        autor_por_defecto = autores is None or autores == []
        nombres = [AUTOR] if autor_por_defecto else nombres_bibtex(autores)
        dia = fecha_utc(datos["fecha_publicacion"])
        ficha = cls(datos["id"], datos["numero"], datos["titulo"], datos["url"],
                    dia, nombres, autor_por_defecto, datos.get("doi_articulo", ""))
        partes = urlsplit(ficha.url)
        if (not ficha.url.startswith(DOMINIO_PUBLICO) or not partes.path.strip("/")
                or partes.query or partes.fragment):
            raise ValueError(f"{ficha.id}: se requiere una URL canónica del sitio")
        volumen = datos.get("volumen", ficha.volumen)
        if ficha.volumen < 1 or type(volumen) is not int or volumen != ficha.volumen:
            raise ValueError(f"{ficha.id}: volumen esperado {ficha.volumen}, recibido {volumen}")
        return ficha

    @property
    def volumen(self) -> int:
        return self.dia.year - 2025

    def etiquetas(self) -> dict[str, list[str]]:
        return {
            "citation_title": [self.titulo],
            "citation_author": self.autores,
            "citation_publication_date": [self.dia.strftime("%Y/%m/%d")],
            "citation_journal_title": [TITULO_SERIADO],
            "citation_issn": [ISSN_SERIADO],
            "citation_volume": [str(self.volumen)],
            "citation_language": ["es"],
            **({"citation_doi": [self.doi_articulo]} if self.doi_articulo else {}),
        }

    def bloque(self) -> str:
        if self.autor_por_defecto:
            raise ValueError(f"{self.id}: declara autores explícitos antes de generar el bloque citation_*")
        metas = [
            f'<meta name="{nombre}" content="{escape(valor, quote=True)}">'
            for nombre, valores in self.etiquetas().items()
            for valor in valores
        ]
        return "\n".join([f"<!-- {INICIO} -->", *metas, f"<!-- {FIN} -->"])

    def linea_atlas(self) -> str:
        return f'<li><a href="{escape(self.url, quote=True)}">{escape(self.titulo)}</a></li>'


class Pagina(EncabezadoPublico):
    def __init__(self, html: str) -> None:
        super().__init__()
        self.en_head = False
        self.en_bloque = False
        self.marcadores: list[str] = []
        self.citas: dict[str, list[str]] = {}
        self.citas_fuera = 0
        self.publicaciones: list[str] = []
        self.en_seccion = False
        self.en_lista = False
        self.listas = 0
        self.enlace: str | None = None
        self.texto_enlace: list[str] = []
        self.enlaces: list[tuple[str, str]] = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        super().handle_starttag(tag, attrs)
        valores = dict(attrs)
        if tag == "head":
            self.en_head = True
        elif tag == "meta":
            nombre = (valores.get("name") or "").lower()
            propiedad = (valores.get("property") or "").lower()
            contenido = valores.get("content") or ""
            if propiedad == "article:published_time" and self.en_head:
                self.publicaciones.append(contenido)
            if nombre.startswith("citation_") or propiedad.startswith("citation_"):
                clave = nombre if nombre.startswith("citation_") else propiedad
                self.citas.setdefault(clave, []).append(contenido)
                if not (nombre == clave and self.en_head and self.en_bloque):
                    self.citas_fuera += 1
        elif tag == "section" and valores.get("id") == "fichas-del-seriado":
            self.en_seccion = True
        elif tag == "ol" and self.en_seccion:
            self.en_lista = True
            self.listas += 1
        elif tag == "a" and self.en_lista and "href" in valores:
            self.enlace = valores["href"] or ""
            self.texto_enlace = []

    def handle_comment(self, data: str) -> None:
        marca = data.strip()
        if self.en_head and marca in (INICIO, FIN):
            self.marcadores.append(marca)
            self.en_bloque = marca == INICIO

    def handle_data(self, data: str) -> None:
        super().handle_data(data)
        if self.enlace is not None:
            self.texto_enlace.append(data)

    def handle_endtag(self, tag: str) -> None:
        super().handle_endtag(tag)
        if tag == "head":
            self.en_head = False
        elif tag == "section":
            self.en_seccion = False
        elif tag == "ol":
            self.en_lista = False
        elif tag == "a" and self.enlace is not None:
            self.enlaces.append((urljoin(ATLAS, self.enlace), "".join(self.texto_enlace)))
            self.enlace = None


def leer_pagina(url: str) -> Pagina:
    cuerpo, final, tipo = descargar(url)
    if final != url or not tipo.lower().startswith("text/html"):
        raise ValueError("la respuesta no es el HTML de la URL solicitada")
    return Pagina(cuerpo.decode("utf-8"))


def verificar_cabecera(ficha: Ficha, pagina: Pagina) -> list[str]:
    errores = []
    if pagina.canonicas != [ficha.url]:
        errores.append("se requiere una URL canónica igual a la del banco")
    if pagina.titulos != [ficha.titulo]:
        errores.append(f"titulo del banco {ficha.titulo!r} ≠ h1 público {pagina.titulos!r}")
    try:
        if len(pagina.publicaciones) != 1 or fecha_utc(pagina.publicaciones[0]) != ficha.dia:
            raise ValueError
    except ValueError:
        errores.append(f"article:published_time no coincide con el día UTC del banco ({ficha.dia})")
    return errores


def verificar_articulo(ficha: Ficha, pagina: Pagina) -> list[str]:
    errores = verificar_cabecera(ficha, pagina)
    if pagina.marcadores != [INICIO, FIN] or pagina.citas_fuera:
        errores.append("se requiere un solo bloque citation:start/end dentro de <head>")
    esperadas = ficha.etiquetas()
    for nombre, valores in esperadas.items():
        actual = pagina.citas.get(nombre)
        if actual != valores:
            errores.append(f"{nombre}: esperado {valores!r}, encontrado {actual!r}")
    extras = sorted(pagina.citas.keys() - esperadas.keys())
    if extras:
        errores.append(f"etiquetas fuera de los siete campos de esta fase: {', '.join(extras)}")
    return errores


def verificar_atlas(fichas: list[Ficha], atlas: Pagina) -> list[str]:
    errores = []
    if atlas.listas != 1:
        errores.append("Atlas: se requiere un <ol> en #fichas-del-seriado")
    por_url: dict[str, list[str]] = {}
    for url, titulo in atlas.enlaces:
        por_url.setdefault(url, []).append(titulo)
    for ficha in fichas:
        titulos = por_url.get(ficha.url, [])
        if titulos != [ficha.titulo]:
            errores.append(f"Atlas: {ficha.id}: se esperaba un enlace con texto {ficha.titulo!r},"
                           f" encontrado {titulos!r}")
    esperados = [ficha.url for ficha in fichas]
    observados = [url for url, _ in atlas.enlaces]
    if observados != esperados:
        errores.append("Atlas: la lista completa debe coincidir con el banco en orden de número")
    return errores


def paginas_estaticas() -> list[str]:
    cuerpo, final, _ = descargar(SITEMAP)
    if final != SITEMAP:
        raise ValueError("el sitemap de páginas redirige a otra URL")
    entradas = ElementTree.fromstring(cuerpo).findall("./{*}url/{*}loc")
    urls = {entrada.text.strip() for entrada in entradas if entrada.text}
    if not urls or any(not url.startswith(DOMINIO_PUBLICO) for url in urls):
        raise ValueError("el sitemap de páginas debe listar URLs del dominio público")
    return sorted(urls | {DOMINIO_PUBLICO, ATLAS})


def rastrear(fichas: list[Ficha], seleccionadas: list[Ficha]) -> tuple[list[str], int]:
    errores = []
    estaticas = paginas_estaticas()
    for url in estaticas:
        try:
            pagina = leer_pagina(url)
            if pagina.citas:
                errores.append(f"{url}: una página estática contiene etiquetas citation_*")
            if url == ATLAS:
                errores.extend(verificar_atlas(fichas, pagina))
        except (OSError, ValueError) as exc:
            errores.append(f"{url}: {exc}")

    def revisar(ficha: Ficha) -> list[str]:
        try:
            return [f"{ficha.id}: {error}" for error in verificar_articulo(ficha, leer_pagina(ficha.url))]
        except (OSError, ValueError) as exc:
            return [f"{ficha.id} ({ficha.url}): {exc}"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        for resultado in pool.map(revisar, seleccionadas):
            errores.extend(resultado)
    return errores, len(estaticas)


def main() -> int:
    blindar_salida()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, help="raíz del banco")
    comandos = parser.add_subparsers(dest="accion", required=True)
    generador = comandos.add_parser("generar", help="imprime el bloque y la línea HTML de una ficha")
    generador.add_argument("--id", required=True)
    generador.add_argument("--cotejar-publico", action="store_true",
                           help="comprueba h1, URL canónica y día UTC antes de imprimir")
    verificador = comandos.add_parser("verificar", help="rastreo manual de solo lectura")
    verificador.add_argument("--id", help="limita los artículos; Atlas y páginas estáticas se revisan completos")
    args = parser.parse_args()
    try:
        entidades = cargar(resolver_raiz(args.raiz))
        publicadas = seleccionar_publicables(entidades, solo_publicados=True)
        fichas = sorted((Ficha.del_banco(e) for e in publicadas), key=lambda ficha: ficha.numero)
        seleccionadas = [ficha for ficha in fichas if args.id is None or ficha.id == args.id]
        if not seleccionadas or (args.id and len(seleccionadas) != 1):
            raise ValueError(f"no se encontró una ficha publicada única para {args.id or 'el banco'}")
        if args.accion == "generar":
            ficha = seleccionadas[0]
            bloque = ficha.bloque()
            if args.cotejar_publico:
                errores = verificar_cabecera(ficha, leer_pagina(ficha.url))
                if errores:
                    raise ValueError("\n".join(errores))
            print(bloque, "", ficha.linea_atlas(), sep="\n")
        else:
            for ficha in seleccionadas:
                if ficha.autor_por_defecto:
                    print(f"AVISO: {ficha.id} sin autores explícitos; se coteja con {ficha.autores[0]}.",
                          file=sys.stderr)
            errores, cantidad = rastrear(fichas, seleccionadas)
            if errores:
                raise ValueError("\n".join(errores))
            print(f"OK: {len(seleccionadas)} fichas, lista de Atlas y {cantidad} páginas estáticas.")
    except (OSError, TypeError, ValueError, RuntimeError, ElementTree.ParseError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
