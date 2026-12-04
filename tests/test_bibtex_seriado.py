"""Pruebas del BibTeX descargable del seriado."""
import sys
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from bibtex_seriado import renderizar, titulo_publico

URL = "https://www.biosemiotics.net/ficha-1/"
TITULOS = {URL: "Título publicado & POCUS",
           "https://www.biosemiotics.net/ficha-2/": "Segundo título publicado"}


def ficha(numero: int, **datos: Any) -> dict[str, Any]:
    return {
        "_archivo": f"signos/{numero}.qmd",
        "id": f"ficha-{numero}",
        "tipo": "signo",
        "estado": "publicado",
        "titulo": "Título del banco",
        "autores": [{"nombre": "Alcy Edmundo", "apellido": "Torres Guerrero"}],
        "numero": numero,
        "fecha_publicacion": "2026-01-01T00:02:00.000Z",
        "url": f"https://www.biosemiotics.net/ficha-{numero}/",
        **datos,
    }


class BibtexSeriadoTest(unittest.TestCase):
    def test_exporta_la_ficha_con_el_titulo_publico_en_utf8(self) -> None:
        entidades = [ficha(1), ficha(99, url="", estado="borrador")]
        texto = renderizar(entidades, TITULOS)
        self.assertEqual(texto, (
            "@article{biosemiotica2026e1,\n"
            "  author  = {Torres Guerrero, Alcy Edmundo},\n"
            "  title   = {Título publicado \\& POCUS},\n"
            "  journal = {biosemiotics — atlas de POCUS para el médico de primer contacto},\n"
            "  year    = {2026},\n"
            "  volume  = {1},\n"
            "  pages   = {e1},\n"
            "  issn    = {3144-7813},\n"
            "  url     = {https://www.biosemiotics.net/ficha-1/}\n"
            "}\n"
        ))

    def test_emite_la_designacion_guardada_y_ordena_por_numero(self) -> None:
        texto = renderizar([
            ficha(2, volumen=8, fecha_publicacion="2027-01-01T00:02:00Z"),
            ficha(1, autores=[{"nombre": "Alcy Edmundo Torres Guerrero"}]),
        ], TITULOS)
        self.assertLess(texto.index("biosemiotica2026e1"), texto.index("biosemiotica2027e2"))
        self.assertIn("volume  = {8}", texto)
        self.assertIn("pages   = {e2}", texto)

    def test_falla_si_falta_una_designacion_o_un_titulo_publico(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "huecos"):
            renderizar([ficha(2)], TITULOS)
        with self.assertRaisesRegex(ValueError, "volumen"):
            renderizar([ficha(1, fecha_publicacion="2027-01-01T00:02:00Z")], TITULOS)
        with self.assertRaisesRegex(ValueError, "h1 público"):
            renderizar([ficha(1)], {})

    def test_exporta_solo_la_ficha_solicitada_y_exige_titulo_conciliado(self) -> None:
        segunda_url = "https://www.biosemiotics.net/ficha-2/"
        entidades = [ficha(1), ficha(2, titulo=TITULOS[segunda_url])]
        texto = renderizar(entidades, {segunda_url: TITULOS[segunda_url]}, "ficha-2")
        self.assertTrue(texto.startswith("@article{biosemiotica2026e2,"))
        self.assertEqual(texto.count("@article"), 1)
        invalidas = [ficha(1), ficha(2, titulo=TITULOS[segunda_url], volumen=8)]
        with self.assertRaisesRegex(ValueError, "volumen incompatible"):
            renderizar(invalidas, TITULOS, "ficha-2")
        with self.assertRaisesRegex(ValueError, "no coincide con el h1"):
            renderizar(entidades, TITULOS, "ficha-1")
        with self.assertRaisesRegex(ValueError, "ficha publicada única"):
            renderizar(entidades, TITULOS, "ficha-99")

    def test_rechaza_la_atribucion_implicita_en_exportacion_individual_y_completa(self) -> None:
        segunda_url = "https://www.biosemiotics.net/ficha-2/"
        segunda = ficha(2, titulo=TITULOS[segunda_url])
        variantes: tuple[None, list[dict[str, str]]] = (None, [])
        for autores in variantes:
            with self.subTest(autores=autores):
                primera = ficha(1, autores=autores)
                if autores is None:
                    del primera["autores"]
                entidades = [primera, segunda]
                with patch("bibtex_seriado.obtener_titulos") as obtener_titulos:
                    for seleccion in (None, "ficha-1"):
                        with self.assertRaisesRegex(ValueError, "ficha-1: declara autores explícitos"):
                            renderizar(entidades, None, seleccion)
                    obtener_titulos.assert_not_called()
                self.assertIn("biosemiotica2026e2", renderizar(entidades, TITULOS, "ficha-2"))

    def test_lee_el_h1_y_comprueba_la_url_canonica(self) -> None:
        html = (
            f'<head><link rel="canonical" href="{URL}"><title>SEO</title></head>'
            '<h1 hidden>Oculto</h1><h1>Título <em>publicado</em> &amp; POCUS</h1>'
        ).encode()
        with patch("bibtex_seriado.descargar", return_value=(html, URL, "text/html")):
            self.assertEqual(titulo_publico(URL), TITULOS[URL])
        ambigua = html + b"<h1>Otro</h1>"
        respuesta_ambigua = patch("bibtex_seriado.descargar", return_value=(ambigua, URL, "text/html"))
        with respuesta_ambigua, self.assertRaisesRegex(ValueError, "único h1"):
            titulo_publico(URL)
        otra = html.replace(URL.encode(), b"https://www.biosemiotics.net/otra/")
        respuesta_ajena = patch("bibtex_seriado.descargar", return_value=(otra, URL, "text/html"))
        with respuesta_ajena, self.assertRaisesRegex(ValueError, "canónica"):
            titulo_publico(URL)


if __name__ == "__main__":
    unittest.main()
