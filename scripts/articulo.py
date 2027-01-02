"""PDF académico por ficha publicada. No modifica el libro ni el índice."""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import banco
import bibliografia as bib
import qmd
from indice import ISSN_SERIADO, TITULO_SERIADO
from rutas import blindar_salida
from validacion import exigir_editorial
from verificar_scholar import Ficha

RAIZ = Path(__file__).resolve().parents[1]
PILOTO = ("signo-derrame-pleural", "signo-lineas-b", "signo-eyeball-ef",
          "signo-fevi-simpson", "aprendizaje-pocus-cardiaco")


def tex(valor):
    especiales = {c: "\\" + c for c in "#$%&_{}"}
    especiales.update({"\\": r"\textbackslash{}", "^": r"\textasciicircum{}",
                       "~": r"\textasciitilde{}"})
    return "".join(especiales.get(c, c) for c in str(valor))


def autores(entidad, ficha):
    if ficha.autor_por_defecto:
        raise ValueError("Se requiere autoría explícita")
    nombres, citas, enlaces = [], [], []
    for autor, dato in zip(ficha.autores, entidad["autores"]):
        apellido, nombre = autor.split(", ", 1)
        completo = nombre + " " + apellido
        nombres.append(completo)
        citas.append(apellido + " " + "".join(n[0] for n in nombre.split()))
        oid = dato.get("orcid")
        if not oid and "Dr. " + completo == qmd.AUTOR:
            oid = qmd.ORCID
        if oid:
            enlaces.append(r"\href{https://orcid.org/%s}{ORCID %s}" % (tex(oid), tex(oid)))
    return ", ".join(nombres), ", ".join(citas), r"\quad ".join(enlaces)


def preparar(entidad, bibliografia, ruta):
    f = Ficha.del_banco(entidad)
    nombre, firma, orcid = autores(entidad, f)
    if entidad.get("licencia") != "CC-BY-4.0":
        raise ValueError("Verifica la licencia de texto antes de usar esta plantilla")
    revision = entidad.get("fecha_revision")
    nota = r"\quad · \quad Revisión editorial " + qmd.fecha_larga(str(revision)) if revision else ""
    figuras = qmd.figuras_validadas([entidad], RAIZ)
    if len(figuras) != 1:
        raise ValueError("Esta plantilla requiere exactamente una imagen acreditada")
    _, medio, origen = figuras[0]
    imagen = "figura" + origen.suffix
    shutil.copyfile(origen, ruta / imagen)
    pie = (tex(medio["descripcion"].rstrip(".")) + ". " + tex(medio["credito"])
           + r", vía \href{%s}{%s}. \href{%s}{%s}." % (
               tex(medio["fuente_url"]), tex(medio["fuente"]),
               tex(medio["licencia_url"]), tex(medio["licencia_img"])))
    cuerpo, orden = bib.resolver_citas(bib.quitar_bibliografia_manual(entidad["cuerpo"]),
                                      entidad["refs"], bibliografia)
    (ruta / "cuerpo.md").write_text(cuerpo, encoding="utf8")
    subprocess.run(["quarto", "pandoc", "cuerpo.md", "--from=markdown-raw_tex-raw_html",
                    "--to=latex", "--shift-heading-level-by=-1", "-o", "cuerpo.tex"],
                   check=True, cwd=ruta)
    referencias = []
    for i, clave in enumerate(orden, 1):
        ref = bibliografia[clave]
        texto = bib.referencia_ghost(i, ref).rsplit("DOI: ", 1)[0].strip()
        revista = ref["journal"].rstrip(".")
        texto = texto.replace(f"*{revista}.*", f"{revista}.")
        doi, pmid = tex(ref["doi"]), tex(ref["pmid"])
        referencias.append(
            r"\begin{minipage}{\linewidth}\raggedright " + tex(texto)
            + r" \href{https://doi.org/%s}{DOI: %s}. " % (doi, doi)
            + r"\href{https://pubmed.ncbi.nlm.nih.gov/%s/}{PMID: %s}.\end{minipage}\par" % (pmid, pmid))
    folio = f"e{f.numero}"
    anio = f.dia.year
    claves = ", ".join(entidad.get("mesh") or entidad.get("tags") or [])
    etiqueta = "MeSH" if entidad.get("mesh") else "Etiquetas"
    if not claves:
        etiqueta, claves = "Área", entidad.get("sistema", "")
    cita = f"{firma}. {f.titulo.rstrip('.')}"
    if not cita.endswith(("?", "!")):
        cita += "."
    cita += f" {TITULO_SERIADO}. {anio};{f.volumen}:{folio}."
    doi_articulo = entidad.get("doi_articulo")
    if doi_articulo:
        if not re.fullmatch(r"10\.5281/zenodo\.[0-9]+", doi_articulo):
            raise ValueError("DOI de Zenodo inválido")
        cita += " DOI " + doi_articulo
    filiaciones = []
    for persona, autor in zip(f.autores, entidad["autores"]):
        afiliacion = autor.get("afiliacion")
        if afiliacion:
            texto = afiliacion if len(f.autores) == 1 else f"{persona} · {afiliacion}"
            filiaciones.append(r"{\sffamily\small " + tex(texto) + r"\par}")
    campos = dict(afiliaciones="\n".join(filiaciones), titulo=tex(f.titulo), autor=tex(nombre), orcid=orcid, revision=nota, anio=anio,
                  vol=f.volumen, folio=folio, fecha=qmd.fecha_larga(f.dia.isoformat()),
                  revista=tex(TITULO_SERIADO), issn=ISSN_SERIADO, url=tex(f.url),
                  tipo=tex(entidad["tipo"].upper() + "  ·  " + entidad["nivel"].upper()),
                  resumen=tex(" ".join(entidad["abstract"].split())), claves=tex(claves),
                  terminos=tex(etiqueta + " · " + claves) if claves else "",
                  cita=tex(cita), imagen=imagen, pie=pie, referencias="\n".join(referencias))
    plantilla = (RAIZ / "assets/articulo.tex").read_text(encoding="utf8")
    fuente = re.sub(r"@@(\w+)@@", lambda m: str(campos[m[1]]), plantilla)
    (ruta / "articulo.tex").write_text(fuente, encoding="utf8")
    return orden


def generar(entidad, bibliografia, destino):
    with tempfile.TemporaryDirectory(dir=destino) as tmp:
        ruta = Path(tmp)
        orden = preparar(entidad, bibliografia, ruta)
        proceso = subprocess.run(["lualatex", "-no-shell-escape", "-halt-on-error",
                                  "-interaction=nonstopmode", "articulo.tex"],
                                 cwd=ruta, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        salida = proceso.stdout.decode("utf8", errors="replace")
        if proceso.returncode or "Missing character:" in salida:
            raise RuntimeError(salida[-1800:])
        pdf = ruta / "articulo.pdf"
        texto = subprocess.check_output(["pdftotext", "-enc", "UTF-8", str(pdf), "-"]).decode()
        if "Overfull" in salida:
            raise RuntimeError("Desbordamiento de texto en " + entidad["id"])
        if "Referencias bibliográficas" not in " ".join(texto.split()):
            raise RuntimeError("No se recuperó el texto de la bibliografía")
        if pdf.stat().st_size >= 5_000_000 or any(
                str(bibliografia[c]["pmid"]) not in texto for c in orden):
            raise RuntimeError("Revisar límite de tamaño o referencias en el PDF")
        nombre = "e{}-{}.pdf".format(entidad["numero"], entidad["id"])
        pdf.replace(destino / nombre)
        print(nombre, len(orden), "referencias", (destino / nombre).stat().st_size, "bytes")


def main():
    blindar_salida()
    parser = argparse.ArgumentParser(description=__doc__)
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--piloto", action="store_true")
    grupo.add_argument("--id", action="append")
    args = parser.parse_args()
    banco_publicado = banco.seleccionar_publicables(banco.cargar(RAIZ), solo_publicados=True)
    ids = PILOTO if args.piloto else args.id
    if any(not re.fullmatch(r"[\w-]+", i) for i in ids):
        parser.error("Identificador no válido")
    seleccion = [e for e in banco_publicado if e["id"] in ids]
    if len(seleccion) != len(set(ids)):
        parser.error("Cada ID debe corresponder a una ficha publicada")
    exigir_editorial(seleccion, RAIZ / "refs.bib")
    destino = RAIZ / "build/articulos"
    if destino.resolve() != destino:
        raise RuntimeError("No se admiten destinos redirigidos")
    destino.mkdir(parents=True, exist_ok=True)
    bibliografia = bib.cargar_bibliografia(RAIZ / "refs.bib")
    for entidad in seleccion:
        generar(entidad, bibliografia, destino)


if __name__ == "__main__":
    main()
