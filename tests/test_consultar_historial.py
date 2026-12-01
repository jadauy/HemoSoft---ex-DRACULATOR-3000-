import os
import tempfile
import unittest
from datetime import date

from unittest.mock import Mock
from donantes.donacion import Donacion, Hemocomponente
from donantes.evaluacion_elegibilidad import EvaluacionElegibilidad   
from donantes.exceptions import RutInvalidoError, DonanteNoEncontradoError
from donantes.consultar_historial import obtener_historial_donante              
from donantes.repositorio import RepositorioDonantes
from donantes.repositorio_donaciones import RepositorioDonaciones
from donantes.repositorio_evaluaciones import RepositorioEvaluaciones

RUT = "12345678-5"
RUT_OTRO = "11111111-1"
RUT_CON_K = "12345670-K"
HOY = date(2026, 11, 20)


def _donante(rut, nombre="Ana Pérez"):
    return {"rut": rut, "nombre": nombre, "fecha_nacimiento": "01-01-1990", "sexo": "F",
            "peso": "60", "tipo_sangre": "O+", "telefono": "+56912345678"}


class TestHistorialDonante(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        carpeta = self._tmp.name
        self.repo_donantes = RepositorioDonantes(os.path.join(carpeta, "donantes.txt"))
        self.repo_donaciones = RepositorioDonaciones(
            os.path.join(carpeta, "donaciones.txt"), os.path.join(carpeta, "unidades.txt"))
        self.repo_evaluaciones = RepositorioEvaluaciones(os.path.join(carpeta, "evaluaciones.txt"))

        self.repo_donantes.guardar(_donante(RUT))
        self.repo_donantes.guardar(_donante(RUT_OTRO, "Luis Soto"))
        self.repo_donantes.guardar(_donante(RUT_CON_K, "María Rojas"))

    def tearDown(self):
        self._tmp.cleanup()

    
    def _historial(self, rut=RUT):
        return obtener_historial_donante(
            rut, self.repo_donantes, self.repo_donaciones, self.repo_evaluaciones, hoy=HOY)

    def _evaluacion(self, fecha, resultado="APTO", rut=RUT, motivos=""):
        self.repo_evaluaciones.guardar(EvaluacionElegibilidad(
            self.repo_evaluaciones.siguiente_id(), fecha, resultado, "", rut_donante=rut, motivos=motivos))

    def _donacion(self, fecha, rut=RUT, sede="CON", volumen=450):
        id_donacion = self.repo_donaciones.siguiente_id_donacion()
        self.repo_donaciones.guardar_donacion(Donacion(id_donacion, rut, fecha, sede, volumen))
        return id_donacion

    def _unidad(self, codigo, id_donacion, vencimiento):
        self.repo_donaciones.guardar_unidad(Hemocomponente(
            codigo, id_donacion, Hemocomponente.SANGRE_TOTAL, "01-01-2026", vencimiento))

    
    def test_acepta_distintos_formatos_de_rut(self):
        esperado = self._historial("12345678-5")
        for formato in ("12.345.678-5", "123456785", " 12 345 678 - 5 "):
            self.assertEqual(self._historial(formato), esperado)

    def test_acepta_k_minuscula_y_mayuscula(self):
        self.assertEqual(self._historial("12345670-k"), self._historial("12345670-K"))
        self.assertEqual(self._historial("12345670-K")["donante"]["nombre"], "María Rojas")

    def test_digito_verificador_incorrecto(self):
        with self.assertRaises(RutInvalidoError):
            self._historial("12345678-9")

    def test_formato_invalido(self):
        for malo in ("", "abc", "12-5", "1234567890123-5"):
            with self.subTest(rut=malo):
                with self.assertRaises(RutInvalidoError):
                    self._historial(malo)

    def test_rut_valido_pero_inexistente(self):
        with self.assertRaises(DonanteNoEncontradoError):
            self._historial("22222222-2")

    
    def test_datos_personales_con_rut_formateado(self):
        datos = self._historial()["donante"]
        self.assertEqual(datos["nombre"], "Ana Pérez")
        self.assertEqual(datos["rut"], "12.345.678-5")
        self.assertEqual(datos["grupoSanguineo"], "O+")
        self.assertEqual(datos["sexo"], "F")
        self.assertEqual(datos["telefono"], "+56912345678")

    
    def test_evaluaciones_de_mas_reciente_a_mas_antigua(self):
        
        self._evaluacion("05-01-2026", "DIFERIDO")
        self._evaluacion("20-12-2025", "APTO")
        self._evaluacion("10-03-2026", "NO APTO")
        fechas = [e["fecha"] for e in self._historial()["evaluaciones"]]
        self.assertEqual(fechas, ["10-03-2026", "05-01-2026", "20-12-2025"])

    def test_evaluacion_incluye_resultado_y_motivos_como_lista(self):
        self._evaluacion("05-01-2026", "DIFERIDO", motivos="Hemoglobina baja | Peso insuficiente")
        ev = self._historial()["evaluaciones"][0]
        self.assertEqual(ev["resultado"], "DIFERIDO")
        self.assertEqual(ev["motivos"], ["Hemoglobina baja", "Peso insuficiente"])

    def test_evaluacion_sin_motivos_da_lista_vacia(self):
        self._evaluacion("05-01-2026", "APTO", motivos="")
        self.assertEqual(self._historial()["evaluaciones"][0]["motivos"], [])


    def test_donaciones_de_mas_reciente_a_mas_antigua(self):
        self._donacion("05-01-2026")
        self._donacion("20-12-2025")
        self._donacion("10-03-2026")
        fechas = [d["fecha"] for d in self._historial()["donaciones"]]
        self.assertEqual(fechas, ["10-03-2026", "05-01-2026", "20-12-2025"])

    def test_donacion_incluye_sede_y_volumen(self):
        self._donacion("05-01-2026", sede="CHI", volumen=470)
        don = self._historial()["donaciones"][0]
        self.assertEqual(don["sede"], "CHI")
        self.assertEqual(don["volumen_ml"], 470)

    def test_unidades_vigentes_y_vencidas_segun_hoy(self):
        id_donacion = self._donacion("05-11-2026")
        self._unidad("U-VENCE-HOY", id_donacion, "20-11-2026")
        self._unidad("U-VENCIDA", id_donacion, "19-11-2026")
        self._unidad("U-VIGENTE", id_donacion, "01-01-2027")
        estados = {u["codigo"]: u["estado"] for u in self._historial()["donaciones"][0]["unidades"]}
        self.assertEqual(estados, {"U-VENCE-HOY": "Vigente", "U-VENCIDA": "Vencida", "U-VIGENTE": "Vigente"})

    def test_cada_donacion_trae_solo_sus_unidades(self):
        primera = self._donacion("01-10-2026")
        segunda = self._donacion("05-11-2026")
        self._unidad("U-1", primera, "01-01-2027")
        self._unidad("U-2", segunda, "01-01-2027")
        por_fecha = {d["fecha"]: [u["codigo"] for u in d["unidades"]]
                     for d in self._historial()["donaciones"]}
        self.assertEqual(por_fecha, {"01-10-2026": ["U-1"], "05-11-2026": ["U-2"]})



    def test_no_mezcla_datos_de_otros_donantes(self):
        self._evaluacion("05-01-2026", rut=RUT_OTRO)
        self._donacion("05-01-2026", rut=RUT_OTRO)
        historial = self._historial()
        self.assertEqual(historial["evaluaciones"], [])
        self.assertEqual(historial["donaciones"], [])

    def test_donante_sin_historial(self):
        historial = self._historial()
        self.assertEqual(historial["evaluaciones"], [])
        self.assertEqual(historial["donaciones"], [])
        self.assertEqual(historial["donante"]["nombre"], "Ana Pérez")

    def test_dv_incorrecto_del_enunciado(self):
        with self.assertRaises(RutInvalidoError):
            self._historial("11.111.111-0")

    def test_rut_invalido_se_rechaza_antes_de_consultar(self):
        repo = Mock(spec=RepositorioDonantes)
        for malo in ("11.111.111-0", "", "abc"):
            with self.subTest(rut=malo):
                with self.assertRaises(RutInvalidoError):
                    obtener_historial_donante(
                        malo, repo, self.repo_donaciones, self.repo_evaluaciones, hoy=HOY)
        repo.buscar_por_rut.assert_not_called()

    def test_unidad_que_vencio_ayer_esta_vencida(self):
        id_donacion = self._donacion("05-11-2026")
        self._unidad("U-AYER", id_donacion, "19-11-2026")   # HOY es 20-11-2026
        unidad = self._historial()["donaciones"][0]["unidades"][0]
        self.assertEqual(unidad["estado"], "Vencida")


if __name__ == "__main__":
    unittest.main()