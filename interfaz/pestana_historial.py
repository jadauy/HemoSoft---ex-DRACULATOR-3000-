"""Pestaña Historial: consulta del historial de un donante por RUT (H5)."""

import os
from datetime import datetime
from tkinter import Frame, Label, LabelFrame, filedialog, messagebox, ttk

from donantes.estado_donante import calcular_estado_actual
from donantes.exceptions import DonanteNoEncontradoError, RutInvalidoError
from donantes.exportar_historial import exportar_historial, ruta_por_defecto
from donantes.historial import obtener_historial_donante
from donantes.repositorio import RepositorioDonantes
from donantes.repositorio_donaciones import RepositorioDonaciones
from donantes.repositorio_evaluaciones import RepositorioEvaluaciones
from donantes.rut import normalizar_rut
from donantes.sedes import buscar_sede
from interfaz.comun import (FUENTE, FUENTE_CHICA, NARANJO, ROJO, TITULO_VENTANA, VERDE, boton,
                            crear_entrada, titulo)

GRIS = "#666666"
SIN_REGISTROS = "Sin registros"
SIN_DONANTE = "Sin donante cargado"
CAMPOS_DONANTE = (("Nombre", "nombre"), ("RUT", "rut"), ("Grupo sanguíneo", "grupoSanguineo"),
                  ("Sexo", "sexo"), ("Teléfono", "telefono"))


# ---------------------------------------------------------------- datos
def construir_historial(rut_ingresado, repo_donantes=None, repo_donaciones=None, repo_evaluaciones=None):
    """Historial de T5.1 más el estado actual de T5.2 (lo que espera exportar_historial)."""
    repo_donantes = repo_donantes or RepositorioDonantes()
    repo_donaciones = repo_donaciones or RepositorioDonaciones()
    repo_evaluaciones = repo_evaluaciones or RepositorioEvaluaciones()

    historial = obtener_historial_donante(rut_ingresado, repo_donantes, repo_donaciones, repo_evaluaciones)

    rut = normalizar_rut(rut_ingresado)
    historial["estado_actual"] = calcular_estado_actual(
        repo_donantes.buscar_por_rut(rut),
        repo_evaluaciones.por_rut(rut),
        repo_donaciones.donaciones_por_rut(rut))
    return historial


def color_estado(estado):
    if not estado:
        return GRIS
    if estado == "Puede donar hoy":
        return VERDE
    if estado == "No apto":
        return ROJO
    return NARANJO      # "Debe evaluarse primero" / "Puede donar desde: ..."


def filas_evaluaciones(historial):
    return [{"fecha": e["fecha"], "resultado": e["resultado"],
             "motivos": "; ".join(e["motivos"]) or "—",
             "fechaHabilitacion": e["fechaHabilitacion"] or "—"}
            for e in historial["evaluaciones"]]


def filas_donaciones(historial):
    """Una fila por unidad extraída (una donación puede fraccionarse en varias)."""
    filas = []
    for d in historial["donaciones"]:
        sede = buscar_sede(d["sede"])
        for u in d["unidades"] or [{"codigo": "—", "estado": "—"}]:
            filas.append({"fecha": d["fecha"], "sede": sede.nombre if sede else d["sede"],
                          "volumen_ml": d["volumen_ml"], "codigo": u["codigo"], "estado": u["estado"]})
    return filas


# ---------------------------------------------------------------- vista
class TablaHistorial(Frame):
    """Tabla con scroll que muestra «Sin registros» cuando no hay filas."""

    def __init__(self, padre, columnas, alto=4):
        """columnas: lista de (clave, título, ancho)."""
        super().__init__(padre)
        self.claves = [c[0] for c in columnas]
        self.arbol = ttk.Treeview(self, columns=self.claves, show="headings", height=alto)
        for clave, texto, ancho in columnas:
            self.arbol.heading(clave, text=texto)
            self.arbol.column(clave, width=ancho, anchor="w")
        self.scroll = ttk.Scrollbar(self, orient="vertical", command=self.arbol.yview)
        self.arbol.configure(yscrollcommand=self.scroll.set)
        self.vacio = Label(self, text=SIN_REGISTROS, font=FUENTE, fg=GRIS, pady=12)

    def cargar(self, filas):
        self.limpiar()
        if not filas:
            self.vacio.pack(fill="x")
            return
        self.arbol.pack(side="left", fill="both", expand=True)
        self.scroll.pack(side="right", fill="y")
        for fila in filas:
            self.arbol.insert("", "end", values=[fila[c] for c in self.claves])

    def limpiar(self):
        self.arbol.delete(*self.arbol.get_children())
        for pieza in (self.arbol, self.scroll, self.vacio):
            pieza.pack_forget()


class PestanaHistorial(Frame):
    def __init__(self, padre, consultar=None):
        super().__init__(padre)
        self.consultar = consultar or construir_historial
        self.historial = None

        titulo(self, "Historial del donante")

        # Barra de búsqueda
        marco_busqueda = LabelFrame(self, text="Búsqueda", font=FUENTE, padx=5, pady=5)
        marco_busqueda.pack(padx=10, fill="x")
        self.entrada_rut = crear_entrada(marco_busqueda, 0, "RUT del donante")
        self.entrada_rut.bind("<Return>", lambda _evento: self.buscar())
        boton(marco_busqueda, "Buscar", self.buscar).grid(row=0, column=2, padx=10)
        self.mensaje = Label(self, text="", font=FUENTE, fg=ROJO, wraplength=540, justify="left")
        self.mensaje.pack(padx=10)

        # Resumen del donante + estado actual
        marco_donante = LabelFrame(self, text="Datos del donante", font=FUENTE, padx=5, pady=5)
        marco_donante.pack(padx=10, fill="x")
        self.valores = {}
        for fila, (texto, clave) in enumerate(CAMPOS_DONANTE):
            Label(marco_donante, text=texto + ":", font=FUENTE).grid(row=fila, column=0, sticky="e", padx=(10, 4))
            self.valores[clave] = Label(marco_donante, text="—", font=FUENTE)
            self.valores[clave].grid(row=fila, column=1, sticky="w")
        marco_donante.columnconfigure(1, weight=1)
        self.estado = Label(marco_donante, text=SIN_DONANTE, font=(FUENTE[0], FUENTE[1], "bold"),
                            bg=GRIS, fg="white", width=22, wraplength=170, pady=10)
        self.estado.grid(row=0, column=2, rowspan=len(CAMPOS_DONANTE), padx=10)

        # Tablas
        marco_evaluaciones = LabelFrame(self, text="Evaluaciones de elegibilidad", font=FUENTE, padx=5, pady=5)
        marco_evaluaciones.pack(padx=10, fill="x")
        self.tabla_evaluaciones = TablaHistorial(marco_evaluaciones, [
            ("fecha", "Fecha", 85), ("resultado", "Resultado", 75),
            ("motivos", "Motivos", 230), ("fechaHabilitacion", "Puede donar desde", 120)])
        self.tabla_evaluaciones.pack(fill="x")

        marco_donaciones = LabelFrame(self, text="Donaciones", font=FUENTE, padx=5, pady=5)
        marco_donaciones.pack(padx=10, fill="x")
        self.tabla_donaciones = TablaHistorial(marco_donaciones, [
            ("fecha", "Fecha", 85), ("sede", "Sede", 140), ("volumen_ml", "Volumen (ml)", 80),
            ("codigo", "Código de unidad", 150), ("estado", "Estado", 65)])
        self.tabla_donaciones.pack(fill="x")

        # Exportar
        self.boton_exportar = boton(self, "Exportar (.txt)", self.exportar)
        self.boton_exportar.config(width=16)
        self.boton_exportar.pack(pady=10)
        self.limpiar()

    def limpiar(self):
        self.historial = None
        for etiqueta in self.valores.values():
            etiqueta.config(text="—")
        self.estado.config(text=SIN_DONANTE, bg=GRIS)
        self.tabla_evaluaciones.limpiar()
        self.tabla_donaciones.limpiar()
        self.boton_exportar.config(state="disabled")

    def mostrar(self, historial):
        self.historial = historial
        for clave, etiqueta in self.valores.items():
            etiqueta.config(text=historial["donante"][clave])
        estado = historial.get("estado_actual")
        self.estado.config(text=estado or "Estado no determinado", bg=color_estado(estado))
        self.tabla_evaluaciones.cargar(filas_evaluaciones(historial))
        self.tabla_donaciones.cargar(filas_donaciones(historial))
        self.boton_exportar.config(state="normal")

    def buscar(self):
        try:
            historial = self.consultar(self.entrada_rut.get().strip())
        except (RutInvalidoError, DonanteNoEncontradoError) as e:
            self.limpiar()
            self.mensaje.config(text=str(e), fg=ROJO)
            return None
        self.mensaje.config(text="")
        self.mostrar(historial)
        return historial

    def exportar(self):
        if self.historial is None:
            return None
        generado = datetime.now()
        sugerido = os.path.basename(ruta_por_defecto(self.historial["donante"]["rut"], generado))
        ruta = filedialog.asksaveasfilename(parent=self, title="Exportar historial", initialfile=sugerido,
                                            defaultextension=".txt", filetypes=[("Texto", "*.txt")])
        if not ruta:                      # el usuario canceló
            return None
        try:
            exportar_historial(self.historial, ruta, generado)
        except OSError as e:
            messagebox.showerror(TITULO_VENTANA, f"No se pudo guardar el archivo:\n{e}")
            return None
        messagebox.showinfo(TITULO_VENTANA, f"Historial exportado correctamente en:\n{ruta}")
        return ruta