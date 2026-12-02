#!/usr/bin/env python3
"""Exporta las fichas publicadas del banco como artículos BibTeX en UTF-8."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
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

AUTOR = "Torres Guerrero, Alcy Edmundo"
ESCAPES_TEX = str.maketrans({
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "&": r"\&", "%": r"\%",
    "#": r"\#", "$": r"\$", "_": r"\_", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
})


def autores_bibtex(datos: object) -> str:
    if datos is None or datos == []:
        return AUTOR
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
    return " and ".join(autores)


def renderizar(entidades: list[dict[str, Any]]) -> str:
    verificar_numeracion(entidades)
    publicadas = seleccionar_publicables(entidades, solo_publicados=True)
    entradas = []
    for ficha in sorted(publicadas, key=lambda entidad: entidad["numero"]):
        numero = ficha["numero"]
        fecha = datetime.fromisoformat(ficha["fecha_publicacion"].replace("Z", "+00:00"))
        anio = fecha.astimezone(timezone.utc).year
        # Las 56 fichas históricas de 2026 preceden al campo volumen.
        volumen = ficha.get("volumen", 1 if anio == 2026 else None)
        if type(volumen) is not int or volumen < 1:
            raise ValueError(f"{ficha['_archivo']}: falta un volumen válido del seriado")
        campos = {
            "author": autores_bibtex(ficha.get("autores")).translate(ESCAPES_TEX),
            "title": ficha["titulo"].translate(ESCAPES_TEX),
            "journal": TITULO_SERIADO,
            "year": str(anio),
            "volume": str(volumen),
            "pages": f"e{numero}",
            "issn": ISSN_SERIADO,
            "url": ficha["url"],
        }
        lineas = [f"@article{{biosemiotica{anio}e{numero},"]
        lineas.append(",\n".join(f"  {campo:<7} = {{{valor}}}" for campo, valor in campos.items()))
        entradas.append("\n".join([*lineas, "}"]))
    return "\n\n".join(entradas) + "\n"


def main() -> int:
    blindar_salida()
    parser = argparse.ArgumentParser(description=__doc__)
    raiz_argumentos(parser)
    parser.add_argument("--salida", type=Path, default=Path("build/biosemiotica.bib"))
    args = parser.parse_args()
    raiz = raiz_desde_argumentos(parser, args)
    destino = desde_raiz(raiz, args.salida)
    try:
        contenido = renderizar(cargar(raiz))
        destino.parent.mkdir(parents=True, exist_ok=True)
        escribir_texto(destino, contenido)
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(destino)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
