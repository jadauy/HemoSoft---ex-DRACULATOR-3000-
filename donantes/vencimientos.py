"""Determina las unidades por vencer y las que ya vencieron"""

# Una unidad de sangre debe tener su código, grupo sanguíneo (este debe ser sacado del donante), fecha de extracción y fecha de vencimiento

from datetime import date, timedelta

from donantes.validaciones import parsear_fecha
DIAS_VENCIMIENTO = 7

# Se saca una lista de elementos de variable "Hemocomponente", debe ser una lista para sacar cada unidad de sangre por separado
def calcular_vencimientos(unidades_sangre, hoy = None):
    fecha_hoy = hoy if hoy is not None else date.today()
    unidades_vencidas = []
    unidades_por_vencer = []

    for unidad in unidades_sangre:
        # Se saca la fecha de vencimiento de cada unidad de sangre
        fecha_vencimiento_str = unidad.fecha_vencimiento
        fecha_vencimiento = parsear_fecha(fecha_vencimiento_str)

        # Si la fecha de vencimiento es hoy, no se considera vencida
        if fecha_hoy > fecha_vencimiento:
            unidades_vencidas.append(unidad)

        # Si la fecha de vencimiento es hoy, se considera vencida, si la fecha de vencimiento es dentro de los próximos 7 días, se considera por vencer
        elif fecha_hoy <= fecha_vencimiento and fecha_vencimiento <= fecha_hoy + timedelta(days = DIAS_VENCIMIENTO):
            unidades_por_vencer.append(unidad)

    return unidades_vencidas, unidades_por_vencer

def ordenar_por_vencer(unidades_por_vencer):
    # Ordena las unidades por vencer según la fecha de vencimiento, de más próxima a más lejana
    return sorted(unidades_por_vencer,
                  key = lambda unidad: parsear_fecha(unidad.fecha_vencimiento))


class Vencimientos:
    """Wrapper orientado a objetos usado por la interfaz para filtrar vencimientos por sede."""

    def __init__(self, inventario=None):
        if inventario is None:
            from donantes.inventario import Inventario
            inventario = Inventario()
        self.inventario = inventario

    def _clasificar(self, hoy=None, sede=None):
        fecha_hoy = hoy if hoy is not None else date.today()
        limite = fecha_hoy + timedelta(days=DIAS_VENCIMIENTO)
        vencidas = []
        por_vencer = []

        for u_inv in self.inventario.unidades(sede=sede):
            vencimiento = u_inv.fecha_vencimiento  # date en UnidadInventario
            if fecha_hoy > vencimiento:
                vencidas.append(u_inv)
            elif fecha_hoy <= vencimiento <= limite:
                por_vencer.append(u_inv)

        por_vencer.sort(key=lambda u: u.fecha_vencimiento)
        return vencidas, por_vencer

    def unidades_por_vencer(self, hoy=None, sede=None):
        _, por_vencer = self._clasificar(hoy=hoy, sede=sede)
        return por_vencer

    def unidades_vencidas(self, hoy=None, sede=None):
        vencidas, _ = self._clasificar(hoy=hoy, sede=sede)
        return vencidas