"""Pruebas de los metadatos bibliográficos del HTML público."""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from citas_seriado import (
    AUTOR_PREDETERMINADO,
    Ficha,
    HTMLArticulo,
    bloque,
    cargar_fichas,
    comprobar_etiquetas,
    comprobar_fecha,
    etiquetas,
    fecha_iso,
    formatear_autores,
)

URL = "https://www.biosemiotics.net/ejemplo/"


def parsear(html: str) -> HTMLArticulo:
    pagina = HTMLArticulo()
    pagina.feed(html)
    pagina.close()
    return pagina


def pagina_publica(fecha: str = "2026-12-01T01:00:00.000Z") -> HTMLArticulo:
    return parsear(
        '<head>'
        f'<link rel="canonical" href="{URL}">'
        f'<meta property="article:published_time" content="{fecha}">'
        '</head><body><h1 hidden>Otro</h1>'
        '<h1> Clínica <em>POCUS</em> &amp; &quot;eco&quot; </h1></body>'
    )


class CitasSeriadoTest(unittest.TestCase):
    def setUp(self) -> None:
        self.ficha = Ficha(
            "signos/ejemplo.qmd", 62, 1, fecha_iso("2026-12-01T01:00:00+00:00"),
            "0" * 24, "Título del banco", 'Texto con < y " &', URL,
            (AUTOR_PREDETERMINADO, "Pérez López, María"), ("ecografía", "POCUS"),
            False, False,
        )

    def test_emite_los_campos_y_escapa_todos_los_valores(self) -> None:
        valores = etiquetas(self.ficha, pagina_publica())
        self.assertEqual(valores, [
            ("citation_title", 'Clínica POCUS & "eco"'),
            ("citation_author", AUTOR_PREDETERMINADO),
            ("citation_author", "Pérez López, María"),
            ("citation_publication_date", "2026/12/01"),
            ("citation_date", "2026/12/01"),
            ("citation_journal_title",
             "biosemiotics — atlas de POCUS para el médico de primer contacto"),
            ("citation_journal_abbrev", "biosemiotics Atlas POCUS"),
            ("citation_issn", "3144-7813"),
            ("citation_eIssn", "3144-7813"),
            ("citation_volume", "1"),
            ("citation_firstpage", "e62"),
            ("citation_language", "es"),
            ("citation_abstract", 'Texto con < y " &'),
            ("citation_keywords", "ecografía, POCUS"),
            ("citation_abstract_html_url", URL),
            ("citation_fulltext_html_url", URL),
        ])
        html = bloque(valores)
        self.assertIn('content="Clínica POCUS &amp; &quot;eco&quot;"', html)
        self.assertIn('content="Texto con &lt; y &quot; &amp;"', html)
        self.assertEqual(parsear(f"<head>{html}</head>").citas, valores)

    def test_verifica_fecha_y_detecta_etiquetas_duplicadas_o_inesperadas(self) -> None:
        pagina = pagina_publica()
        self.assertIsNone(comprobar_fecha(self.ficha, pagina))
        self.assertIsNotNone(comprobar_fecha(self.ficha, pagina_publica("2026-12-01T01:00:01Z")))
        self.assertIsNotNone(
            comprobar_fecha(self.ficha, pagina_publica("2026-11-30T20:00:00-05:00"))
        )
        valores = etiquetas(self.ficha, pagina)
        extras = [valores[0], ("citation_doi", "duplicado")]
        self.assertEqual(
            comprobar_etiquetas(valores, valores + extras), ["citation_doi", "citation_title"],
        )

    def test_respeta_volumen_guardado_y_detecta_autor_historico(self) -> None:
        with TemporaryDirectory() as directorio:
            raiz = Path(directorio)
            signos = raiz / "signos"
            signos.mkdir()
            plantilla = (
                "---\nid: ejemplo{numero}\ntipo: signo\nestado: publicado\n"
                "numero: {numero}\nfecha_publicacion: '2026-12-01T01:00:00Z'\n"
                "ghost_id: '{ghost_id}'\ntitulo: Ejemplo\n"
                "url: https://www.biosemiotics.net/ejemplo{numero}/\n"
                "abstract: Ejemplo de abstract\n{extra}---\n"
            )
            (signos / "a.qmd").write_text(
                plantilla.format(numero=1, ghost_id="1" * 24, extra=""), encoding="utf-8",
            )
            (signos / "b.qmd").write_text(
                plantilla.format(
                    numero=2, ghost_id="2" * 24,
                    extra="volumen: 8\nautores:\n  - nombre: Alcy Edmundo Torres Guerrero\n",
                ),
                encoding="utf-8",
            )
            antigua, registrada = cargar_fichas(raiz)
        self.assertEqual((antigua.numero, antigua.volumen), (1, 1))
        self.assertTrue(antigua.volumen_ausente and antigua.autor_predeterminado)
        self.assertEqual((registrada.numero, registrada.volumen), (2, 8))
        self.assertEqual(antigua.autores, registrada.autores)
        self.assertFalse(registrada.volumen_ausente or registrada.autor_predeterminado)
        self.assertNotIn("citation_keywords", dict(etiquetas(antigua, pagina_publica())))

    def test_formatea_autores_sin_adivinar_apellidos(self) -> None:
        self.assertEqual(
            formatear_autores([{"nombre": "María", "apellido": "Pérez López"}]),
            ("Pérez López, María",),
        )
        with self.assertRaisesRegex(ValueError, "apellido"):
            formatear_autores([{"nombre": "María Pérez López"}])


if __name__ == "__main__":
    unittest.main()
