"""Determina el estado actual de un donante basado en sus evaluaciones y donaciones"""

from datetime import date
from donantes.requisitos_donacion import proxima_fecha_permitida
from donantes.validaciones import FORMATO_FECHA

def calcular_estado_actual(donante, evaluaciones, donaciones, fecha_hoy=None):
    evaluaciones_ordenadas = sorted(evaluaciones, key=lambda e: e.fechaEvaluacion, reverse=True)
    donaciones_ordenadas = sorted(donaciones, key=lambda d: d.fechaExtraccion, reverse=True)

    hoy = fecha_hoy if fecha_hoy is not None else date.today()

    # Se saca su última donación, se calcula la fecha proxima para donar dependiendo del sexo
    ultima_donacion = donaciones_ordenadas[0]
    proxima_fecha = proxima_fecha_permitida(donante["sexo"], ultima_donacion)

    for evaluacion in evaluaciones_ordenadas:
        # "fecha_fin_diferimento" representa la fecha final en la que se puede empezar a donar
        fecha_fin_diferimiento = evaluacion.fechaHabilitacion if evaluacion.resultado == "NO APTO" else None

        # Si tiene cualquier evaluación histórica con causa permanente, el donante no puede donar
        if evaluacion.resultado == "NO APTO" and evaluacion.causa == "PERMANENTE":
            return "No apto"

        # Si aún se está en el plazo de la fecha de diferimiento (por estado "DIFERIDO") o si aún no cumple el plazo mínimo desde su última donación efectiva
        elif fecha_fin_diferimiento > hoy or proxima_fecha > hoy:
            return "Puede donar desde" + fecha_fin_diferimiento.strftime(FORMATO_FECHA) or "Puede donar desde" + proxima_fecha.strftime(FORMATO_FECHA)
        
        # Si el donante solo tiene estados "DIFERIDO" y puede donar de nuevo, pero sin incluir que "fecha_fin_diferimiento" sea hoy
        elif fecha_fin_diferimiento < hoy:
            return "Debe evaluarse primero"

        # Si la fecha actual permite una donación
        elif evaluacion.resultado == "APTO" and fecha_fin_diferimiento == hoy:
            return "Puede donar hoy"
        