"""Pruebas unitarias para filtro por sede (T4.4) y VistaInventario (T4.5)."""

from datetime import date, timedelta
import os
import tempfile
import tkinter as tk
import unittest

from donantes.alertas_stock import obtener_alertas_stock_bajo
from donantes.donacion import Donacion, Hemocomponente
from donantes.inventario import Inventario
from donantes.repositorio import RepositorioDonantes
from donantes.repositorio_donaciones import RepositorioDonaciones
from donantes.sedes import SEDES
from donantes.validaciones import FORMATO_FECHA, TIPOS_SANGRE
from interfaz.inventario import VistaInventario


class TestInventarioSedeYVista(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        ruta_donantes = os.path.join(self.tmp.name, "donantes.txt")
        ruta_donaciones = os.path.join(self.tmp.name, "donaciones.txt")
        ruta_unidades = os.path.join(self.tmp.name, "unidades.txt")

        self.repo_donantes = RepositorioDonantes(ruta_donantes)
        self.repo_donaciones = RepositorioDonaciones(ruta_donaciones, ruta_unidades)
        self.inventario = Inventario(
            repositorio=self.repo_donaciones,
            servicio_donantes=type("Svc", (), {"repositorio": self.repo_donantes})(),
        )

        self.hoy = date.today()
        self.sede_a = SEDES[0]  # CON - Sede Concepción
        self.sede_b = SEDES[1]  # TAL - Sede Talcahuano
        self.sede_vacia = SEDES[2]  # CHI - Sede Chillán

        # Donantes de prueba con distintos grupos sanguíneos
        self.repo_donantes.guardar({
            "rut": "11111111-1",
            "nombre": "Donante Uno",
            "fecha_nacimiento": "01-01-1990",
            "sexo": "M",
            "peso": "70.0",
            "tipo_sangre": "O+",
            "telefono": "912345678",
        })
        self.repo_donantes.guardar({
            "rut": "22222222-2",
            "nombre": "Donante Dos",
            "fecha_nacimiento": "01-01-1992",
            "sexo": "F",
            "peso": "60.0",
            "tipo_sangre": "A-",
            "telefono": "987654321",
        })

        self._id_donacion = 1
        self._correlativo = 1

    def tearDown(self):
        self.tmp.cleanup()

    def _registrar_unidad(self, rut, codigo_sede, dias_para_vencer):
        hoy_str = self.hoy.strftime(FORMATO_FECHA)
        vence_str = (self.hoy + timedelta(days=dias_para_vencer)).strftime(FORMATO_FECHA)
        id_don = self._id_donacion
        self._id_donacion += 1

        donacion = Donacion(id_don, rut, hoy_str, codigo_sede, 450)
        self.repo_donaciones.guardar_donacion(donacion)

        codigo = f"{codigo_sede}{self.hoy.strftime('%y%m%d')}{self._correlativo:04d}0"
        self._correlativo += 1
        unidad = Hemocomponente(codigo, id_don, Hemocomponente.SANGRE_TOTAL, hoy_str, vence_str)
        self.repo_donaciones.guardar_unidad(unidad)
        return unidad

    # ------------------------------------------------------------------
    # Casos de prueba de T4.4 (Filtro por sede)
    # ------------------------------------------------------------------
    def test_filtro_todas_suma_unidades_de_ambas_sedes(self):
        for _ in range(3):
            self._registrar_unidad("11111111-1", self.sede_a.codigo, dias_para_vencer=20)
        for _ in range(2):
            self._registrar_unidad("11111111-1", self.sede_b.codigo, dias_para_vencer=20)
        self._registrar_unidad("22222222-2", self.sede_b.codigo, dias_para_vencer=15)

        stock_todas = self.inventario.stock_por_grupo(hoy=self.hoy, sede=None)

        self.assertEqual(set(stock_todas.keys()), set(TIPOS_SANGRE))
        self.assertEqual(stock_todas["O+"], 5)
        self.assertEqual(stock_todas["A-"], 1)
        self.assertEqual(stock_todas["B+"], 0)

    def test_filtro_por_sede_especifica_excluye_otras_y_mantiene_ceros(self):
        self._registrar_unidad("11111111-1", self.sede_a.codigo, dias_para_vencer=20)
        self._registrar_unidad("22222222-2", self.sede_b.codigo, dias_para_vencer=20)

        stock_a = self.inventario.stock_por_grupo(hoy=self.hoy, sede=self.sede_a.nombre)

        self.assertEqual(len(stock_a), 8)
        self.assertEqual(stock_a["O+"], 1)
        self.assertEqual(stock_a["A-"], 0)  # Pertenece a Sede B, no debe contar
        for grupo in TIPOS_SANGRE:
            if grupo != "O+":
                self.assertEqual(stock_a[grupo], 0)

    def test_sede_sin_registros_devuelve_ocho_grupos_en_cero_y_alerta_roja(self):
        self._registrar_unidad("11111111-1", self.sede_a.codigo, dias_para_vencer=20)

        stock_vacia = self.inventario.stock_por_grupo(hoy=self.hoy, sede=self.sede_vacia.nombre)
        alertas = obtener_alertas_stock_bajo(stock_vacia)

        self.assertEqual(len(stock_vacia), 8)
        self.assertTrue(all(cantidad == 0 for cantidad in stock_vacia.values()))
        self.assertTrue(all(en_alerta is True for en_alerta in alertas.values()))

    # ------------------------------------------------------------------
    # Casos de prueba de T4.5 (Interfaz gráfica VistaInventario)
    # ------------------------------------------------------------------
    def _crear_vista(self):
        try:
            root = tk.Tk()
            root.withdraw()
        except tk.TclError as exc:
            self.skipTest(f"Entorno sin servidor gráfico disponible para Tkinter: {exc}")
        vista = VistaInventario(root, inventario=self.inventario)
        return root, vista

    def test_ui_renderizado_inicial_y_alertas_rojas(self):
        # 5 unidades O+ (sin alerta) y 4 unidades A- (en alerta roja < 5)
        for _ in range(5):
            self._registrar_unidad("11111111-1", self.sede_a.codigo, dias_para_vencer=25)
        for _ in range(4):
            self._registrar_unidad("22222222-2", self.sede_a.codigo, dias_para_vencer=25)

        # 2 por vencer (< 7 días) ordenadas de más próxima a más lejana
        u_lejana = self._registrar_unidad("11111111-1", self.sede_a.codigo, dias_para_vencer=5)
        u_proxima = self._registrar_unidad("11111111-1", self.sede_a.codigo, dias_para_vencer=2)

        # 1 vencida (no suma al stock)
        u_vencida = self._registrar_unidad("22222222-2", self.sede_a.codigo, dias_para_vencer=-1)

        root, vista = self._crear_vista()
        try:
            filas_stock = {
                vista.tabla_stock.item(item, "values")[0]: (
                    int(vista.tabla_stock.item(item, "values")[1]),
                    vista.tabla_stock.item(item, "tags"),
                )
                for item in vista.tabla_stock.get_children()
            }

            self.assertEqual(len(filas_stock), 8)
            # O+ tiene 5 + 2 por vencer = 7 (>= 5, sin etiqueta roja)
            self.assertEqual(filas_stock["O+"][0], 7)
            self.assertNotIn("stock_bajo", filas_stock["O+"][1])

            # A- tiene 4 vigentes (la vencida no suma) -> debe tener alerta roja
            self.assertEqual(filas_stock["A-"][0], 4)
            self.assertIn("stock_bajo", filas_stock["A-"][1])

            # Unidades por vencer ordenadas de más próxima a más lejana
            codigos_por_vencer = [
                vista.tabla_por_vencer.item(item, "values")[0]
                for item in vista.tabla_por_vencer.get_children()
            ]
            self.assertEqual(codigos_por_vencer, [u_proxima.codigo_barras, u_lejana.codigo_barras])

            # Unidades vencidas en tabla separada
            codigos_vencidas = [
                vista.tabla_vencidas.item(item, "values")[0]
                for item in vista.tabla_vencidas.get_children()
            ]
            self.assertEqual(codigos_vencidas, [u_vencida.codigo_barras])
        finally:
            root.destroy()

    def test_ui_boton_actualizar_y_cambio_de_sede(self):
        for _ in range(5):
            self._registrar_unidad("11111111-1", self.sede_a.codigo, dias_para_vencer=20)

        root, vista = self._crear_vista()
        try:
            # Inicialmente en "Todas": O+ = 5 (sin alerta)
            filas = {
                vista.tabla_stock.item(i, "values")[0]: vista.tabla_stock.item(i)
                for i in vista.tabla_stock.get_children()
            }
            self.assertEqual(int(filas["O+"]["values"][1]), 5)
            self.assertNotIn("stock_bajo", filas["O+"]["tags"])

            # Se registra una nueva unidad en disco y se presiona Actualizar
            self._registrar_unidad("11111111-1", self.sede_a.codigo, dias_para_vencer=20)
            vista.actualizar()

            filas_act = {
                vista.tabla_stock.item(i, "values")[0]: vista.tabla_stock.item(i)
                for i in vista.tabla_stock.get_children()
            }
            self.assertEqual(int(filas_act["O+"]["values"][1]), 6)

            # Cambiar selector de sede a Sede B (sin registros): O+ baja a 0 y se marca en rojo
            vista.selector_sede.set(self.sede_b.nombre)
            vista.actualizar()

            filas_b = {
                vista.tabla_stock.item(i, "values")[0]: vista.tabla_stock.item(i)
                for i in vista.tabla_stock.get_children()
            }
            self.assertEqual(int(filas_b["O+"]["values"][1]), 0)
            self.assertIn("stock_bajo", filas_b["O+"]["tags"])
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()