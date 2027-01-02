"""Contrato del piloto sin requerir una instalación TeX en la CI."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import articulo


class ArticuloTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bib = articulo.bib.cargar_bibliografia(ROOT / "refs.bib")
        cls.fichas = {e["id"]: e for e in articulo.banco.seleccionar_publicables(
            articulo.banco.cargar(ROOT), solo_publicados=True)}

    def test_fuentes_del_piloto(self):
        self.assertEqual({self.fichas[i]["numero"] for i in articulo.PILOTO}, {2, 3, 17, 45, 65})
        for i in articulo.PILOTO:
            with self.subTest(id=i), tempfile.TemporaryDirectory() as tmp:
                e = self.fichas[i]
                with patch("articulo.subprocess.run"):
                    orden = articulo.preparar(e, self.bib, Path(tmp))
                fuente = (Path(tmp) / "articulo.tex").read_text(encoding="utf8")
                self.assertNotIn("@@", fuente)
                if e["numero"] == 65:
                    self.assertIn("DOI 10.5281/zenodo.25469095", fuente)
                self.assertIn(articulo.tex(" ".join(e["abstract"].split())), fuente)
                self.assertIn(articulo.tex(e["url"]), fuente)
                self.assertIn("e" + str(e["numero"]), fuente)
                self.assertIn("commons.wikimedia.org", fuente)
                self.assertIn(articulo.qmd.ORCID, fuente)
                self.assertTrue(set(e["refs"]).issubset(orden))
                for c in orden:
                    self.assertIn("PMID: " + self.bib[c]["pmid"], fuente)

    def test_sin_autor_no_firma_por_defecto(self):
        e = dict(self.fichas[articulo.PILOTO[0]], autores=[])
        with self.assertRaisesRegex(ValueError, "autoría"):
            articulo.autores(e, articulo.Ficha.del_banco(e))

    def test_id_inexistente_no_compila(self):
        with patch.object(sys, "argv", ["articulo.py", "--id", "fuera-del-banco"]), \
                patch("articulo.generar") as generar, patch("sys.stderr"):
            with self.assertRaises(SystemExit):
                articulo.main()
            generar.assert_not_called()

    def test_filiacion_de_la_ficha_en_pdf(self):
        base = self.fichas[articulo.PILOTO[0]]
        autor = dict(base["autores"][0], afiliacion="Powersemiotics & A")
        with tempfile.TemporaryDirectory() as tmp, patch("articulo.subprocess.run"):
            articulo.preparar(dict(base, autores=[autor]), self.bib, Path(tmp))
            fuente = (Path(tmp) / "articulo.tex").read_text(encoding="utf8")
            self.assertIn(r"Powersemiotics \& A", fuente)

    def test_escapa_latex(self):
        self.assertEqual(articulo.tex("A&B_1 50%"), r"A\&B\_1 50\%")
