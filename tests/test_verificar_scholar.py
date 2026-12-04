"""Pruebas sin red del flujo de indexación del seriado."""

from __future__ import annotations

import io
import sys
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from bibtex_seriado import renderizar
from verificar_publicacion import DOMINIO_PUBLICO
from verificar_scholar import (
    ATLAS,
    SITEMAP,
    Ficha,
    Pagina,
    rastrear,
    verificar_articulo,
    verificar_atlas,
    verificar_cabecera,
)
from verificar_scholar import (
    main as scholar_main,
)


def datos(numero: int = 1, **cambios: Any) -> dict[str, Any]:
    return {
        "_archivo": f"signos/prueba-{numero}.qmd",
        "id": f"prueba-{numero}",
        "numero": numero,
        "tipo": "signo",
        "estado": "publicado",
        "url": f"{DOMINIO_PUBLICO}prueba-{numero}/",
        "titulo": 'Doppler & POCUS "en práctica"',
        "autores": [{"nombre": "Alcy Edmundo", "apellido": "Torres Guerrero"}],
        "fecha_publicacion": "2026-12-31T21:45:00-05:00",
        "volumen": 2,
        **cambios,
    }


def articulo(ficha: Ficha, bloque: str, h1: str = 'Doppler &amp; POCUS "en práctica"') -> str:
    return (
        f'<head><link rel="canonical" href="{ficha.url}">'
        '<meta property="article:published_time" content="2027-01-01T02:45:00Z">'
        f"{bloque}</head><body><h1>{h1}</h1></body>"
    )


def atlas(*lineas: str) -> str:
    return '<section id="fichas-del-seriado"><ol>' + "\n".join(lineas) + "</ol></section>"


class ScholarTest(unittest.TestCase):
    def test_fragmentos_escapan_html_y_usan_dia_y_volumen_utc(self) -> None:
        ficha = Ficha.del_banco(datos())
        bloque = ficha.bloque()
        self.assertIn('content="Doppler &amp; POCUS &quot;en práctica&quot;"', bloque)
        self.assertIn('name="citation_publication_date" content="2027/01/01"', bloque)
        self.assertIn('name="citation_volume" content="2"', bloque)
        self.assertIn("biosemiotics \u2014 atlas de POCUS", bloque)
        self.assertTrue(bloque.startswith("<!-- citation:start -->\n"))
        self.assertTrue(bloque.endswith("\n<!-- citation:end -->"))
        self.assertEqual(bloque.count('<meta name="citation_'), 7)
        self.assertNotIn("citation_firstpage", bloque)
        self.assertFalse(ficha.autor_por_defecto)
        self.assertEqual(verificar_articulo(ficha, Pagina(articulo(ficha, bloque))), [])
        self.assertEqual(verificar_atlas([ficha], Pagina(atlas(ficha.linea_atlas()))), [])

    def test_repite_autores_en_orden_y_reusa_sus_nombres_en_bibtex(self) -> None:
        entrada = datos(autores=[
            {"nombre": "Luz", "apellido": "De la Cruz"},
            {"nombre": "Alcy Edmundo Torres Guerrero", "orcid": "0000-0002-9742-375X"},
        ])
        ficha = Ficha.del_banco(entrada)
        self.assertEqual(ficha.autores, ["De la Cruz, Luz", "Torres Guerrero, Alcy Edmundo"])
        self.assertFalse(ficha.autor_por_defecto)
        self.assertEqual(ficha.bloque().count('<meta name="citation_'), 8)
        self.assertIn("author  = {De la Cruz, Luz and Torres Guerrero, Alcy Edmundo}",
                      renderizar([entrada], {ficha.url: ficha.titulo}, ficha.id))

    def test_rechaza_autor_incompleto_fecha_sin_zona_y_volumen_incorrecto(self) -> None:
        for campos, mensaje in (
            ({"autores": [{"nombre": "Luz"}]}, "apellido"),
            ({"fecha_publicacion": "2027-01-01T00:30:00"}, "zona"),
            ({"volumen": 1}, "volumen esperado 2"),
        ):
            with self.subTest(campos=campos), self.assertRaisesRegex(ValueError, mensaje):
                Ficha.del_banco(datos(**campos))

    def test_distingue_la_cabecera_del_bloque_todavia_pendiente(self) -> None:
        ficha = Ficha.del_banco(datos())
        html = articulo(ficha, "")
        self.assertFalse(verificar_cabecera(ficha, Pagina(html)))
        self.assertTrue(any("citation_title" in e for e in verificar_articulo(ficha, Pagina(html))))

    def test_falla_con_titulo_publico_o_de_cita_distinto_y_titulos_duplicados(self) -> None:
        ficha = Ficha.del_banco(datos())
        for html, mensaje in (
            (articulo(ficha, ficha.bloque(), "Otro h1"), "titulo del banco"),
            (articulo(ficha, ficha.bloque().replace("Doppler", "Otro")), "citation_title"),
            (articulo(ficha, ficha.bloque() + ficha.bloque()), "citation_title"),
            (articulo(ficha, ficha.bloque()).replace("2027-01-01", "2027-01-02"),
             "article:published_time"),
            (articulo(ficha, ficha.bloque()).replace("<!-- citation:start -->", ""),
             "citation:start/end"),
        ):
            with self.subTest(mensaje=mensaje):
                self.assertTrue(any(mensaje in e for e in verificar_articulo(ficha, Pagina(html))))

    def test_generar_rechaza_autoria_implicita_sin_consultar_el_sitio(self) -> None:
        args = ["verificar_scholar.py", "generar", "--id", "prueba-1", "--cotejar-publico"]
        variantes: tuple[None, list[dict[str, str]]] = (None, [])
        for autores in variantes:
            with self.subTest(autores=autores):
                entrada = datos(autores=autores)
                if autores is None:
                    del entrada["autores"]
                salida, avisos = io.StringIO(), io.StringIO()
                with ExitStack() as contexto:
                    contexto.enter_context(patch.object(sys, "argv", args))
                    contexto.enter_context(patch("verificar_scholar.cargar", return_value=[entrada]))
                    descargar = contexto.enter_context(patch("verificar_scholar.descargar"))
                    contexto.enter_context(redirect_stdout(salida))
                    contexto.enter_context(redirect_stderr(avisos))
                    self.assertEqual(scholar_main(), 1)
                descargar.assert_not_called()
                self.assertEqual(salida.getvalue(), "")
                self.assertIn("prueba-1: declara autores explícitos", avisos.getvalue())

    def test_atlas_exige_enlaces_del_ol_correcto_unicos_y_ordenados(self) -> None:
        primera = Ficha.del_banco(datos(1))
        segunda = Ficha.del_banco(datos(2, titulo="Otra ficha"))
        linea1, linea2 = primera.linea_atlas(), segunda.linea_atlas()
        fichas = [primera, segunda]
        self.assertFalse(verificar_atlas(fichas, Pagina(atlas(linea1, linea2))))
        for html in (
            atlas(linea2, linea1),
            atlas(linea1, linea1, linea2),
            atlas(linea1) + linea2,
            atlas(linea1, linea2.replace("Otra ficha", "Texto distinto")),
        ):
            with self.subTest(html=html):
                self.assertTrue(verificar_atlas(fichas, Pagina(html)))

    def test_audita_portada_atlas_y_estaticas_del_sitemap(self) -> None:
        ficha = Ficha.del_banco(datos())
        estatica = DOMINIO_PUBLICO + "estatica/"
        sitemap = ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                   f'<url><loc>{estatica}</loc></url></urlset>')
        paginas = {
            SITEMAP: sitemap,
            DOMINIO_PUBLICO: "<h1>Portada</h1>",
            ATLAS: atlas(ficha.linea_atlas()),
            estatica: '<meta name="citation_title" content="No corresponde">',
            ficha.url: articulo(ficha, ficha.bloque()),
        }

        def descargar(url: str) -> tuple[bytes, str, str]:
            return paginas[url].encode("utf-8"), url, "text/html"

        with patch("verificar_scholar.descargar", side_effect=descargar):
            errores, numero = rastrear([ficha], [ficha])
            self.assertEqual(numero, 3)
            self.assertEqual(len(errores), 1)
            self.assertIn(estatica, errores[0])
            paginas[estatica] = "<h1>Página estática</h1>"
            self.assertEqual(rastrear([ficha], [ficha]), ([], 3))
            historica = datos()
            del historica["autores"]
            args = ["verificar_scholar.py", "verificar"]
            salida, avisos = io.StringIO(), io.StringIO()
            banco = patch("verificar_scholar.cargar", return_value=[historica])
            with patch.object(sys, "argv", args), banco, redirect_stdout(salida), redirect_stderr(avisos):
                self.assertEqual(scholar_main(), 0)
            self.assertIn("OK: 1 fichas", salida.getvalue())
            self.assertIn("AVISO: prueba-1 sin autores explícitos", avisos.getvalue())
            paginas[DOMINIO_PUBLICO] = '<meta name="citation_volume" content="2">'
            self.assertIn(DOMINIO_PUBLICO, rastrear([ficha], [ficha])[0][0])


if __name__ == "__main__":
    unittest.main()
