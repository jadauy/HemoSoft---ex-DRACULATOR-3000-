from datetime import date
import os
import tempfile
import unittest

from donantes.EvaluacionElegibilidad import APTO, DIFERIDO, NO_APTO, EvaluacionElegibilidad
from donantes.donacion import Donacion
from donantes.estado_donante import calcular_estado_actual
from donantes.repositorio import RepositorioDonantes
from donantes.repositorio_donaciones import RepositorioDonaciones
from donantes.repositorio_evaluaciones import RepositorioEvaluaciones
from donantes.servicio import ServicioDonantes

DATOS_DONANTE = {
    "rut": "12.345.678-5", "nombre": "Pedro Pérez", "fecha_nacimiento": "30-11-2000", "sexo": "M",
    "peso": "60", "tipo_sangre": "A+", "telefono": "+56 9 1234 5678",
}

class TestEstadoDonante(unittest.TestCase):
    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        ruta = os.path.join(self.carpeta.name, "donantes.txt")
        
        # Fecha de hoy
        self.hoy = date(2026, 11, 20)
        self.repo_evaluaciones = RepositorioEvaluaciones(os.path.join(self.carpeta.name, "evaluaciones.txt"))
        self.repo_donaciones = RepositorioDonaciones(os.path.join(self.carpeta.name, "donaciones.txt"), os.path.join(self.carpeta.name, "unidades.txt"))
        self.servicio = ServicioDonantes(RepositorioDonantes(ruta))

        # Donante hombre que se crea a partir de los datos
        self.donante_hombre = self.servicio.registrar(DATOS_DONANTE)

    def tearDown(self):
        self.carpeta.cleanup()

    # Donante con estado "NO APTO" de causa permanente
    def test_estado_causa_permanente(self):
        self.repo_evaluaciones.guardar(EvaluacionElegibilidad(1, "20-11-2024", NO_APTO, "", "12.345.678-5", causa_permanente = "1"))
        evaluaciones = self.repo_evaluaciones.por_rut("12.345.678-5")
        donaciones = []
        resultado = calcular_estado_actual(self.donante_hombre, evaluaciones, donaciones, self.hoy)
        self.assertEqual(resultado, "No apto")

    # Donación hecha hace 40 días, devuelve 90 días posteriores a esa donación
    def test_estado_plazo_pendiente(self):
        self.repo_evaluaciones.guardar(EvaluacionElegibilidad(1, "11-10-2026", APTO, "11-10-2026", "12.345.678-5"))
        self.repo_donaciones.guardar_donacion(Donacion(1, "12.345.678-5", "11-10-2026", "CON", 450))
        evaluaciones = self.repo_evaluaciones.por_rut("12.345.678-5")
        donaciones = self.repo_donaciones.donaciones_por_rut("12.345.678-5")
        resultado = calcular_estado_actual(self.donante_hombre, evaluaciones, donaciones, self.hoy)
        self.assertEqual(resultado, "Puede donar desde: 11-01-2027")

    # Donante con diferimiento activo por tatuaje
    def test_estado_diferimiento_temporal_activo(self):
        self.repo_evaluaciones.guardar(EvaluacionElegibilidad(1, "20-11-2026", DIFERIDO, "15-12-2026", "12.345.678-5", motivos = "Causa temporal declarada en el cuestionario."))
        evaluaciones = self.repo_evaluaciones.por_rut("12.345.678-5")
        donaciones = []
        resultado = calcular_estado_actual(self.donante_hombre, evaluaciones, donaciones, self.hoy)
        self.assertEqual(resultado, "Puede donar desde: 15-12-2026")

    # Donante que donó hace meses, y que tiene un estado "APTO" desde ayer
    def test_estado_sin_evaluacion_dia(self):
        self.repo_evaluaciones.guardar(EvaluacionElegibilidad(1, "01-02-2026", APTO, "01-02-2026", "12.345.678-5"))
        self.repo_donaciones.guardar_donacion(Donacion(1, "12.345.678-5", "01-02-2026", "CON", 450))
        self.repo_evaluaciones.guardar(EvaluacionElegibilidad(1, "29-11-2026", APTO, "29-11-2026", "12.345.678-5"))
        evaluaciones = self.repo_evaluaciones.por_rut("12.345.678-5")
        donaciones = self.repo_donaciones.donaciones_por_rut("12.345.678-5")
        resultado = calcular_estado_actual(self.donante_hombre, evaluaciones, donaciones, self.hoy)
        self.assertEqual(resultado, "Debe evaluarse primero")

    # Donante con un estado "APTO" activo de hoy
    def test_estado_habilitado_hoy(self):
        self.repo_evaluaciones.guardar(EvaluacionElegibilidad(1, "20-11-2026", APTO, "20-11-2026", "12.345.678-5"))
        evaluaciones = self.repo_evaluaciones.por_rut("12.345.678-5")
        donaciones = []
        resultado = calcular_estado_actual(self.donante_hombre, evaluaciones, donaciones, self.hoy)
        self.assertEqual(resultado, "Puede donar hoy")