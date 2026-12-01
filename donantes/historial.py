from .exceptions import RutInvalidoError
from .exceptions import DonanteNoEncontradoError
from datetime import date

from .exceptions import RutInvalidoError, DonanteNoEncontradoError
from .rut import validar_rut, normalizar_rut  
from .repositorio import RepositorioDonantes
from .repositorio_donaciones import RepositorioDonaciones
from .repositorio_evaluaciones import RepositorioEvaluaciones
from .validaciones import parsear_fecha


def _formatear_rut(rut_normalizado):
    """'12345678-5' -> '12.345.678-5'."""
    cuerpo, dv = rut_normalizado.split("-")
    return f"{int(cuerpo):,}".replace(",", ".") + f"-{dv}"


def _separar_motivos(texto):
    """'Hb baja | Peso insuficiente' -> ['Hb baja', 'Peso insuficiente']."""
    return [m.strip() for m in texto.split("|") if m.strip()]


def obtener_historial_donante(rut_ingresado, repo_donantes=None, repo_donaciones=None,
                              repo_evaluaciones=None, hoy=None):
    
    """Obtener el historial de evaluaciones y donaciones de un donante por su RUT."""
    repo_donantes = repo_donantes or RepositorioDonantes()
    repo_donaciones = repo_donaciones or RepositorioDonaciones()
    repo_evaluaciones = repo_evaluaciones or RepositorioEvaluaciones()
    hoy = hoy or date.today()

    error = validar_rut(rut_ingresado)
    if error:
        raise RutInvalidoError(error)
    rut = normalizar_rut(rut_ingresado)

    donante = repo_donantes.buscar_por_rut(rut)
    if donante is None:
        raise DonanteNoEncontradoError(f"No existe un donante con RUT {_formatear_rut(rut)}")

    evaluaciones = reversed(repo_evaluaciones.por_rut(rut))
    donaciones = reversed(repo_donaciones.donaciones_por_rut(rut))

    return {
        "donante": {
            "nombre": donante["nombre"],
            "rut": _formatear_rut(rut),
            "grupoSanguineo": donante["tipo_sangre"],
            "sexo": donante["sexo"],
            "telefono": donante["telefono"],
        },
        "evaluaciones": [
            {
                "fecha": e.fechaEvaluacion,
                "resultado": e.resultado,                  
                "fechaHabilitacion": e.fechaHabilitacion, 
                "motivos": _separar_motivos(e.motivos),
            }
            for e in evaluaciones
        ],
        "donaciones": [
            {
                "fecha": d.fecha,
                "sede": d.codigo_sede,
                "volumen_ml": d.volumen_ml,
                "unidades": [
                    {
                        "codigo": u.codigo_barras,
                        "tipo": u.tipo,
                        "estado": "Vigente" if parsear_fecha(u.fecha_vencimiento) >= hoy else "Vencida",
                    }
                    for u in repo_donaciones.unidades_de_donacion(d.idDonacion)
                ],
            }
            for d in donaciones
        ],
    }



