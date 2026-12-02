"""Pruebas del BibTeX descargable del seriado."""
import sys
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from bibtex_seriado import renderizar


def ficha(numero: int, **datos: Any) -> dict[str, Any]:
    return {
        "_archivo": f"signos/{numero}.qmd",
        "id": f"ficha-{numero}",
        "tipo": "signo",
        "estado": "publicado",
        "titulo": "Título & POCUS",
        "numero": numero,
        "fecha_publicacion": "2026-01-01T00:02:00.000Z",
        "url": f"https://www.biosemiotics.net/ficha-{numero}/",
        **datos,
    }


class BibtexSeriadoTest(unittest.TestCase):
    def test_exporta_la_ficha_desde_el_banco_en_utf8(self) -> None:
        texto = renderizar([ficha(1), ficha(99, url="", estado="borrador")])
        self.assertEqual(texto, (
            "@article{biosemiotica2026e1,\n"
            "  author  = {Torres Guerrero, Alcy Edmundo},\n"
            "  title   = {Título \\& POCUS},\n"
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
        ])
        self.assertLess(texto.index("biosemiotica2026e1"), texto.index("biosemiotica2027e2"))
        self.assertIn("volume  = {8}", texto)
        self.assertIn("pages   = {e2}", texto)

    def test_falla_si_falta_una_designacion(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "huecos"):
            renderizar([ficha(2)])
        with self.assertRaisesRegex(ValueError, "volumen"):
            renderizar([ficha(1, fecha_publicacion="2027-01-01T00:02:00Z")])


if __name__ == "__main__":
    unittest.main()
