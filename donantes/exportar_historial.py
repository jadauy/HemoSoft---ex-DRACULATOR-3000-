"""Exportar el historial de un donante a un archivo .txt (H5 · T5.3).

Recibe el diccionario que devuelve obtener_historial_donante (T5.1):

    {
        "donante": {"nombre", "rut", "grupoSanguineo", "sexo", "telefono"},
        "evaluaciones": [{"fecha", "resultado", "fechaHabilitacion", "motivos": [...]}, ...],
        "donaciones": [{"fecha", "sede", "volumen_ml", "unidades": [{"codigo", "tipo", "estado"}, ...]}, ...],
        "estado_actual": "Puede donar hoy",   # opcional (T5.2)
    }

Las listas ya vienen ordenadas de la más reciente a la más antigua.
"""

import os
from datetime import datetime

from .archivo_txt import ruta_datos
from .validaciones import FORMATO_FECHA

SIN_REGISTROS = "Sin registros."
ANCHO = 60


def _fecha(valor):
    """Las fechas pueden venir como date o como texto DD-MM-AAAA."""
    return valor.strftime(FORMATO_FECHA) if hasattr(valor, "strftime") else str(valor)


def _titulo(texto):
    return ["", texto, "-" * len(texto)]


def formatear_historial(historial, generado=None):
    """Devuelve el historial como texto legible."""
    generado = generado or datetime.now()
    donante = historial["donante"]
    lineas = [
        "=" * ANCHO,
        "HISTORIAL DEL DONANTE · HemoSoft",
        f"Generado el {generado.strftime(FORMATO_FECHA)} a las {generado.strftime('%H:%M')}",
        "=" * ANCHO,
        *_titulo("Datos del donante"),
        f"Nombre:          {donante['nombre']}",
        f"RUT:             {donante['rut']}",
        f"Grupo sanguíneo: {donante['grupoSanguineo']}",
        f"Sexo:            {donante['sexo']}",
        f"Teléfono:        {donante['telefono']}",
    ]
    if historial.get("estado_actual"):
        lineas.append(f"Estado actual:   {historial['estado_actual']}")

    evaluaciones = historial.get("evaluaciones") or []
    lineas += _titulo(f"Evaluaciones de elegibilidad ({len(evaluaciones)})")
    if not evaluaciones:
        lineas.append(SIN_REGISTROS)
    for e in evaluaciones:
        linea = f"{_fecha(e['fecha'])}  {e['resultado']}"
        if e.get("fechaHabilitacion") and e["resultado"] == "DIFERIDO":
            linea += f"  (puede volver desde el {_fecha(e['fechaHabilitacion'])})"
        lineas.append(linea)
        if e["resultado"] != "APTO" and e.get("motivos"):
            lineas.append(f"    motivos: {'; '.join(e['motivos'])}")

    donaciones = historial.get("donaciones") or []
    lineas += _titulo(f"Donaciones ({len(donaciones)})")
    if not donaciones:
        lineas.append(SIN_REGISTROS)
    for d in donaciones:
        lineas.append(f"{_fecha(d['fecha'])}  {d['sede']}  {d['volumen_ml']} ml")
        for u in d.get("unidades") or []:
            tipo = f"  {u['tipo']}" if u.get("tipo") else ""
            lineas.append(f"    unidad {u['codigo']}{tipo}  [{u['estado']}]")

    return "\n".join(lineas) + "\n"


def ruta_por_defecto(rut, generado=None):
    """datos/historiales/historial_<rut>_<AAAAMMDD_HHMMSS>.txt"""
    generado = generado or datetime.now()
    nombre = f"historial_{rut.replace('.', '')}_{generado.strftime('%Y%m%d_%H%M%S')}.txt"
    return ruta_datos(os.path.join("historiales", nombre))


def guardar_texto(texto, ruta):
    """Guarda el texto en UTF-8, creando la carpeta si no existe, y devuelve la ruta."""
    carpeta = os.path.dirname(ruta)
    if carpeta:
        os.makedirs(carpeta, exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as archivo:
        archivo.write(texto)
    return ruta


def exportar_historial(historial, ruta=None, generado=None):
    """Arma el texto del historial, lo guarda y devuelve la ruta del archivo creado."""
    generado = generado or datetime.now()
    ruta = ruta or ruta_por_defecto(historial["donante"]["rut"], generado)
    return guardar_texto(formatear_historial(historial, generado), ruta)
