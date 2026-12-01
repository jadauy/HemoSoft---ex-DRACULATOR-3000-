"""Determina el estado actual de un donante basado en sus evaluaciones y donaciones"""

from datetime import date
from donantes.requisitos_donacion import proxima_fecha_permitida
from donantes.validaciones import FORMATO_FECHA, parsear_fecha

def calcular_estado_actual(donante, evaluaciones, donaciones, fecha_hoy=None):
    # Evaluaciones y donaciones se sacan de "donaciones_por_rut" y "por_rut", estas ya vienen ordenadas de la más antigua a la más nueva
    hoy = fecha_hoy if fecha_hoy is not None else date.today()

    # Ahora se revisa globalmente antes de revisar cada evaluación, en caso de que exista una causa permanente
    for evaluacion in evaluaciones:
        if evaluacion.resultado == "NO APTO" and evaluacion.causa_permanente == 1:
            return "No apto"

    # Se saca su última donación, se calcula la fecha proxima para donar dependiendo del sexo
    if donaciones != []:
        ultima_donacion = donaciones[-1]
        proxima_fecha = proxima_fecha_permitida(donante["sexo"], ultima_donacion)
    else:
        ultima_donacion = None
        proxima_fecha = None

    # Se arregló el error de no existir evaluaciones, se debe evaluar primero
    if not evaluaciones:
        return "Debe evaluarse primero"

    # En vez de revisar evaluación por evaluación (de la más antigua a la más nueva), se saca solamente la evaluación más reciente
    evaluacion_ultima = evaluaciones[-1]
    fecha_fin_diferimiento_str = evaluacion_ultima.fechaHabilitacion
    fecha_fin_diferimiento = (
        parsear_fecha(fecha_fin_diferimiento_str)
        if fecha_fin_diferimiento_str != ""
        else None
    )

    # Si existe un diferimiento existente, "fecha_fin_diferimiento" siempre será mayor a hoy
    if evaluacion_ultima.resultado == "DIFERIDO":
        # Caso raro en donde la fecha de diferimiento sea menor a hoy
        if fecha_fin_diferimiento is not None and fecha_fin_diferimiento <= hoy:
            return "Debe evaluarse primero"
        return "Puede donar desde: " + fecha_fin_diferimiento.strftime(FORMATO_FECHA)

    if evaluacion_ultima.resultado == "APTO":
        # Pasaron todos los días desde la última donación, y en la última evaluación se indica que se puede donar hoy
        if fecha_fin_diferimiento == hoy:
            return "Puede donar hoy"

        # Se pasó un día o más desde su última evaluación "APTO", se debe evaluar primero
        if fecha_fin_diferimiento < hoy:
            if proxima_fecha is None or proxima_fecha < hoy:
                return "Debe evaluarse primero"
            
            # En caso que no se cumpla el plazo desde la última donación
            else:
                return "Puede donar desde: " + proxima_fecha.strftime(FORMATO_FECHA)

        # En caso de evaluación APTO con fecha futura
        if proxima_fecha is None or hoy < proxima_fecha:
            if proxima_fecha is not None:
                return "Puede donar desde: " + proxima_fecha.strftime(FORMATO_FECHA)

    # Si ningún caso calza, se debe evaluar primero
    return "Debe evaluarse primero"