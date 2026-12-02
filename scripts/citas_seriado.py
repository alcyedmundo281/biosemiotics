#!/usr/bin/env python3
"""Genera y verifica metadatos de cita para las fichas publicadas del seriado."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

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

AUTOR_PREDETERMINADO = "Torres Guerrero, Alcy Edmundo"
INICIO = "<!-- citation:start -->"
FIN = "<!-- citation:end -->"
Etiquetas = list[tuple[str, str]]


def fecha_iso(valor: str) -> datetime:
    fecha = datetime.fromisoformat(valor.replace("Z", "+00:00"))
    if fecha.utcoffset() is None:
        raise ValueError("la fecha debe incluir zona horaria")
    return fecha


def lista_texto(valor: object, campo: str) -> tuple[str, ...]:
    if not isinstance(valor, list) or any(
        not isinstance(item, str) or not item.strip() for item in valor
    ):
        raise ValueError(f"{campo} debe ser una lista de textos no vacíos")
    return tuple(valor)


def formatear_autores(valor: object) -> tuple[str, ...]:
    if not isinstance(valor, list):
        raise TypeError("autores debe ser una lista")
    autores = []
    for autor in valor:
        if not isinstance(autor, dict):
            raise TypeError("cada autor debe declarar su nombre")
        nombre, apellido = autor.get("nombre"), autor.get("apellido")
        if (
            isinstance(nombre, str) and nombre.strip()
            and isinstance(apellido, str) and apellido.strip()
        ):
            autores.append(f"{apellido.strip()}, {nombre.strip()}")
        elif nombre == "Alcy Edmundo Torres Guerrero" and apellido is None:
            autores.append(AUTOR_PREDETERMINADO)
        else:
            raise ValueError("cada autor requiere nombre y apellido explícitos")
    return tuple(autores)


@dataclass(frozen=True)
class Ficha:
    archivo: str
    numero: int
    volumen: int
    fecha: datetime
    ghost_id: str
    titulo: str
    abstract: str
    url: str
    autores: tuple[str, ...]
    tags: tuple[str, ...]
    autor_predeterminado: bool
    volumen_ausente: bool


def cargar_fichas(raiz: Path) -> list[Ficha]:
    entidades = cargar(raiz)
    verificar_numeracion(entidades)
    fichas = []
    for datos in seleccionar_publicables(entidades, solo_publicados=True):
        try:
            fecha = fecha_iso(datos["fecha_publicacion"])
            volumen_ausente = "volumen" not in datos
            # Volumen aprobado para las fichas históricas de este lote de 2026.
            volumen = datos.get("volumen", 1 if fecha.year == 2026 else None)
            if type(volumen) is not int or volumen < 1:
                raise ValueError("volumen debe ser un entero positivo registrado")
            if not datos.get("ghost_id"):
                raise ValueError("falta ghost_id")
            if not isinstance(datos.get("abstract"), str) or not datos["abstract"].strip():
                raise ValueError("falta abstract")
            autores = formatear_autores(datos.get("autores", []))
            fichas.append(Ficha(
                datos["_archivo"], datos["numero"], volumen, fecha, datos["ghost_id"],
                datos["titulo"], datos["abstract"], datos["url"],
                autores or (AUTOR_PREDETERMINADO,), lista_texto(datos.get("tags", []), "tags"),
                not autores, volumen_ausente,
            ))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{datos['_archivo']}: {exc}") from exc
    for campo in ("ghost_id", "url"):
        if len({getattr(ficha, campo) for ficha in fichas}) != len(fichas):
            raise ValueError(f"{campo} duplicado entre fichas publicadas")
    return sorted(fichas, key=lambda ficha: ficha.numero)


class HTMLArticulo(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.titulos: list[str] = []
        self.canonicas: list[str] = []
        self.fechas: list[str] = []
        self.citas: Etiquetas = []
        self._en_head = False
        self._h1: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        atributos = dict(attrs)
        if tag == "head":
            self._en_head = True
        elif tag == "h1":
            self._h1 = [] if "hidden" not in atributos else None
        elif tag == "br" and self._h1 is not None:
            self._h1.append(" ")
        elif self._en_head and tag == "link":
            if "canonical" in (atributos.get("rel") or "").lower().split():
                self.canonicas.append(atributos.get("href") or "")
        elif self._en_head and tag == "meta":
            contenido = atributos.get("content") or ""
            if atributos.get("property") == "article:published_time":
                self.fechas.append(contenido)
            nombre = atributos.get("name") or ""
            if nombre.lower().startswith("citation_"):
                self.citas.append((nombre, contenido))

    def handle_data(self, data: str) -> None:
        if self._h1 is not None:
            self._h1.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "head":
            self._en_head = False
        elif tag == "h1" and self._h1 is not None:
            self.titulos.append(" ".join("".join(self._h1).split()))
            self._h1 = None

    @staticmethod
    def unico(valores: list[str], campo: str) -> str:
        if len(valores) != 1 or not valores[0]:
            raise ValueError(f"se esperaba un solo {campo} no vacío; encontrados {len(valores)}")
        return valores[0]

    @property
    def titulo(self) -> str:
        return self.unico(self.titulos, "h1 visible")

    @property
    def canonica(self) -> str:
        return self.unico(self.canonicas, "link canónico")

    @property
    def fecha(self) -> str:
        return self.unico(self.fechas, "article:published_time")


def leer_articulo(url: str) -> HTMLArticulo:
    req = Request(
        url, headers={"Cache-Control": "no-cache", "User-Agent": "biosemiotics-citation-audit/1"},
    )
    with urlopen(req, timeout=20) as respuesta:
        html = respuesta.read().decode("utf-8")
    articulo = HTMLArticulo()
    articulo.feed(html)
    articulo.close()
    return articulo


def etiquetas(ficha: Ficha, pagina: HTMLArticulo) -> Etiquetas:
    fecha = ficha.fecha.strftime("%Y/%m/%d")
    valores = [
        ("citation_title", pagina.titulo),
        *(("citation_author", autor) for autor in ficha.autores),
        ("citation_publication_date", fecha),
        ("citation_date", fecha),
        ("citation_journal_title", TITULO_SERIADO),
        ("citation_journal_abbrev", "biosemiotics Atlas POCUS"),
        ("citation_issn", ISSN_SERIADO),
        ("citation_eIssn", ISSN_SERIADO),
        ("citation_volume", str(ficha.volumen)),
        ("citation_firstpage", f"e{ficha.numero}"),
        ("citation_language", "es"),
        ("citation_abstract", ficha.abstract),
    ]
    if ficha.tags:
        valores.append(("citation_keywords", ", ".join(ficha.tags)))
    valores.extend((
        ("citation_abstract_html_url", pagina.canonica),
        ("citation_fulltext_html_url", pagina.canonica),
    ))
    return valores


def bloque(valores: Etiquetas) -> str:
    return "\n".join((
        INICIO,
        *(f'<meta name="{escape(nombre)}" content="{escape(valor)}">' for nombre, valor in valores),
        FIN,
    ))


def comprobar_fecha(ficha: Ficha, pagina: HTMLArticulo) -> str | None:
    fecha = fecha_iso(pagina.fecha)
    if fecha != ficha.fecha or fecha.date() != ficha.fecha.date():
        return f"banco {ficha.fecha.isoformat()} / Ghost {pagina.fecha}"
    return None


def comprobar_etiquetas(esperadas: Etiquetas, observadas: Etiquetas) -> list[str]:
    faltantes = Counter(esperadas) - Counter(observadas)
    adicionales = Counter(observadas) - Counter(esperadas)
    return sorted({nombre for nombre, _ in faltantes.keys() | adicionales.keys()})


def inspeccionar(ficha: Ficha) -> tuple[Ficha, HTMLArticulo | None, str | None]:
    try:
        pagina = leer_articulo(ficha.url)
        # Validar las tres piezas de evidencia también en modo seco.
        etiquetas(ficha, pagina)
        comprobar_fecha(ficha, pagina)
        return ficha, pagina, None
    except (OSError, ValueError) as exc:
        return ficha, None, str(exc)


def informe(raiz: Path, fichas: list[Ficha], args: argparse.Namespace) -> int:
    if args.modo == "verificar":
        print("| N.º | Título | Fecha | OK/ERROR |")
        print("| ---: | --- | --- | --- |")
    diferencias, fechas, canonicas, errores = [], [], [], []
    bloques = []
    con_etiquetas = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for ficha, pagina, fallo in pool.map(inspeccionar, fichas):
            numero = ficha.numero
            if pagina is None:
                errores.append(f"- {numero} {ficha.archivo} — {fallo}")
                if args.modo == "verificar":
                    print(f"| {numero} | {ficha.titulo} | {ficha.fecha:%Y/%m/%d} | ERROR |")
                continue
            if ficha.titulo != pagina.titulo:
                diferencias.append(f"| {numero} | {ficha.titulo} | {pagina.titulo} |")
            if pagina.canonica != ficha.url:
                canonicas.append(f"- {numero} — banco {ficha.url} / Ghost {pagina.canonica}")
            diferencia_fecha = comprobar_fecha(ficha, pagina)
            if diferencia_fecha:
                fechas.append(f"- {numero} — {diferencia_fecha}")
            valores = etiquetas(ficha, pagina)
            con_etiquetas += bool(pagina.citas)
            if args.modo == "verificar":
                distintos = comprobar_etiquetas(valores, pagina.citas)
                estado = "ERROR" if distintos or diferencia_fecha else "OK"
                titulo = pagina.titulo.replace("|", r"\|")
                print(f"| {numero} | {titulo} | {ficha.fecha:%Y/%m/%d} | {estado} |")
                if distintos:
                    errores.append(f"- {numero} — {', '.join(distintos)}")
            else:
                html = bloque(valores)
                bloques.append(f"## N.º {numero}\n\n{html}\n")
                if numero in (args.muestras or []):
                    print(f"### N.º {numero}\n\n```html\n{html}\n```\n")
    if args.modo == "seco":
        print(f"\nBloques generados: {len(bloques)}/{len(fichas)}.")
        print(f"Páginas con citation_* en el head: {con_etiquetas}/{len(bloques)}.")
        if args.bloques:
            escribir_texto(desde_raiz(raiz, args.bloques), "\n".join(bloques))
        for campo, fichas_sin_campo in (
            ("autores", [f for f in fichas if f.autor_predeterminado]),
            ("volumen", [f for f in fichas if f.volumen_ausente]),
        ):
            print(f"\n### Fichas sin {campo} ({len(fichas_sin_campo)})\n")
            for ficha in fichas_sin_campo:
                print(f"- {ficha.numero} \x60{Path(ficha.archivo).as_posix()}\x60")
        print(f"\n### Títulos distintos entre banco y Ghost ({len(diferencias)})\n")
        if diferencias:
            print("| N.º | Banco | h1 de Ghost |\n| ---: | --- | --- |")
            print("\n".join(diferencias))
    for nombre, filas in (
        ("Fechas distintas", fechas), ("URLs canónicas distintas", canonicas),
        ("Errores de verificación", errores),
    ):
        print(f"\n### {nombre} ({len(filas)})\n")
        if filas:
            print("\n".join(filas))
    return int(bool(errores or fechas or canonicas))


def main() -> int:
    blindar_salida()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modo", choices=("seco", "verificar"))
    raiz_argumentos(parser)
    parser.add_argument("--numero", type=int, action="append", help="filtra por número")
    parser.add_argument("--muestras", type=int, nargs="+", help="imprime bloques en modo seco")
    parser.add_argument("--bloques", type=Path, help="guarda todos los bloques en modo seco")
    args = parser.parse_args()
    raiz = raiz_desde_argumentos(parser, args)
    try:
        fichas = cargar_fichas(raiz)
        if args.numero:
            fichas = [ficha for ficha in fichas if ficha.numero in args.numero]
            if set(args.numero) != {ficha.numero for ficha in fichas}:
                raise ValueError("algún número solicitado no está publicado")
        return informe(raiz, fichas, args)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
