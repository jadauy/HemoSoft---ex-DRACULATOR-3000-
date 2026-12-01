import os
import tempfile
import unittest
from datetime import date, datetime

from donantes.exportar_historial import (SIN_REGISTROS, exportar_historial, formatear_historial, guardar_texto,
                                         ruta_por_defecto)

GENERADO = datetime(2026, 11, 29, 21, 0)


def historial_ejemplo(**cambios):
    """Mismo formato que devuelve obtener_historial_donante (T5.1)."""
    historial = {
        "donante": {"nombre": "Ana Pérez", "rut": "12.345.678-5", "grupoSanguineo": "O+", "sexo": "F",
                    "telefono": "+56912345678"},
        "evaluaciones": [
            {"fecha": "20-11-2026", "resultado": "APTO", "fechaHabilitacion": "20-11-2026", "motivos": []},
            {"fecha": date(2026, 10, 2), "resultado": "DIFERIDO", "fechaHabilitacion": date(2026, 11, 1),
             "motivos": ["Hemoglobina bajo el mínimo", "Tatuaje reciente"]},
        ],
        "donaciones": [
            {"fecha": "20-11-2026", "sede": "CON", "volumen_ml": 450,
             "unidades": [{"codigo": "CON26112000013", "tipo": "Sangre total", "estado": "Vigente"}]},
        ],
    }
    historial.update(cambios)
    return historial


class TestFormatearHistorial(unittest.TestCase):
    def test_incluye_datos_evaluaciones_y_donaciones(self):
        texto = formatear_historial(historial_ejemplo(), GENERADO)
        for esperado in ("Ana Pérez", "12.345.678-5", "Grupo sanguíneo: O+", "Generado el 29-11-2026 a las 21:00",
                         "Evaluaciones de elegibilidad (2)", "Donaciones (1)",
                         "20-11-2026  CON  450 ml", "unidad CON26112000013  Sangre total  [Vigente]"):
            self.assertIn(esperado, texto)

    def test_fechas_como_texto_o_como_date(self):
        texto = formatear_historial(historial_ejemplo(), GENERADO)
        self.assertIn("02-10-2026  DIFERIDO  (puede volver desde el 01-11-2026)", texto)
        self.assertNotIn("APTO  (puede volver", texto)  # un APTO no muestra fecha de habilitación

    def test_muestra_motivos_solo_si_no_es_apto(self):
        texto = formatear_historial(historial_ejemplo(), GENERADO)
        self.assertIn("    motivos: Hemoglobina bajo el mínimo; Tatuaje reciente", texto)
        self.assertEqual(texto.count("motivos:"), 1)

    def test_respeta_el_orden_recibido(self):
        texto = formatear_historial(historial_ejemplo(), GENERADO)
        self.assertLess(texto.index("20-11-2026  APTO"), texto.index("02-10-2026  DIFERIDO"))

    def test_sin_evaluaciones_ni_donaciones(self):
        texto = formatear_historial(historial_ejemplo(evaluaciones=[], donaciones=[]), GENERADO)
        self.assertEqual(texto.count(SIN_REGISTROS), 2)

    def test_estado_actual_es_opcional(self):
        self.assertNotIn("Estado actual", formatear_historial(historial_ejemplo(), GENERADO))
        texto = formatear_historial(historial_ejemplo(estado_actual="Puede donar hoy"), GENERADO)
        self.assertIn("Estado actual:   Puede donar hoy", texto)


class TestGuardarHistorial(unittest.TestCase):
    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.carpeta.cleanup()

    def test_nombre_del_archivo_con_rut_y_fecha(self):
        ruta = ruta_por_defecto("12.345.678-5", datetime(2026, 11, 25, 19, 30))
        self.assertTrue(ruta.endswith(os.path.join("historiales", "historial_12345678-5_20261125_193000.txt")))

    def test_guarda_texto_con_tildes_y_crea_la_carpeta(self):
        ruta = os.path.join(self.carpeta.name, "historiales", "h.txt")
        self.assertEqual(guardar_texto("Ana Pérez · Sede Concepción\n", ruta), ruta)
        with open(ruta, encoding="utf-8") as archivo:
            self.assertEqual(archivo.read(), "Ana Pérez · Sede Concepción\n")

    def test_exportar_guarda_el_historial_completo(self):
        ruta = os.path.join(self.carpeta.name, "historial.txt")
        self.assertEqual(exportar_historial(historial_ejemplo(), ruta, GENERADO), ruta)
        with open(ruta, encoding="utf-8") as archivo:
            self.assertEqual(archivo.read(), formatear_historial(historial_ejemplo(), GENERADO))


if __name__ == "__main__":
    unittest.main()
