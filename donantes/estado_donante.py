"""Determina el estado actual de un donante basado en sus evaluaciones y donaciones"""

from datetime import date
from donantes.requisitos_donacion import proxima_fecha_permitida
from donantes.validaciones import FORMATO_FECHA, parsear_fecha

def calcular_estado_actual(donante, evaluaciones, donaciones, fecha_hoy=None):
    # Evaluaciones y donaciones se sacan de "donaciones_por_rut" y "por_rut", estas ya vienen ordenadas de la más antigua a la más nueva
    hoy = fecha_hoy if fecha_hoy is not None else date.today()

    # Se saca su última donación, se calcula la fecha proxima para donar dependiendo del sexo
    if donaciones != []:
        ultima_donacion = donaciones[-1]
        proxima_fecha = proxima_fecha_permitida(donante["sexo"], ultima_donacion)
    else:
        ultima_donacion = None
        proxima_fecha = None

    for evaluacion in evaluaciones:
        fecha_fin_diferimiento_str = evaluacion.fechaHabilitacion

        # Se permite parsear la fecha del fin del diferimiento en caso que no esté vacia
        if (fecha_fin_diferimiento_str != ""):
            fecha_fin_diferimiento = parsear_fecha(fecha_fin_diferimiento_str)
        else:
            fecha_fin_diferimiento = None

        # Si tiene cualquier evaluación histórica con causa permanente, el donante no puede donar
        if (fecha_fin_diferimiento == None):
            if evaluacion.resultado == "NO APTO" and evaluacion.causa_permanente == 1:
                return "No apto"
        else:
            if evaluacion.resultado == "APTO":
                # Pasaron todos los días desde la última donación, y en la última evaluación se indica que se puede donar hoy
                if fecha_fin_diferimiento == hoy:
                    return "Puede donar hoy"

                # Se pasó un día o más desde su última evaluación "APTO", se debe evaluar primero
                elif fecha_fin_diferimiento < hoy and proxima_fecha < hoy:
                    return "Debe evaluarse primero"

                # En caso que no se cumpla el plazo desde la última donación
                elif hoy < proxima_fecha:
                    return "Puede donar desde: " + proxima_fecha.strftime(FORMATO_FECHA)

            # Si existe un diferimiento existente, "fecha_fin_diferimiento" siempre será mayor a hoy
            elif evaluacion.resultado == "DIFERIDO":
                return "Puede donar desde: " + fecha_fin_diferimiento.strftime(FORMATO_FECHA)
        