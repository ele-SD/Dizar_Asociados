from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

# Colores de la página
AZUL = "0A012B"
DORADO = "C9A15A"
BLANCO = "FFFFFF"
GRIS_FILA = "F3EFE6"      
GRIS_TEXTO = "444444"

FUENTE = "Calibri"
LINEA = Side(style="thin", color="B9A06A")        # dorado apagado: separa cada celda
LINEA_ENC = Side(style="thin", color=DORADO)       # líneas del encabezado
BORDE = Border(left=LINEA, right=LINEA, top=LINEA, bottom=LINEA)
BORDE_ENC = Border(left=LINEA_ENC, right=LINEA_ENC, top=LINEA_ENC, bottom=LINEA_ENC)

# Margen: la columna A y la fila 1 quedan vacías para que el contenido no pegue con el borde
COL0 = 2             
FILA_TITULO = 2      
ANCHO_MARGEN = 3
ALTO_MARGEN = 14

ETIQUETAS_ROL = {"admin": "Administrador", "abogado": "Abogado", "cliente": "Cliente"}


def origen_de(nota):
    """Clasifica cada línea del historial: (origen, acción)."""
    nota = (nota or "").strip()
    if nota.startswith("Caso registrado"):
        return "Automático", "Registro del caso"
    if nota.startswith("Caso asignado"):
        return "Automático", "Asignación de abogado"
    if nota.startswith("Subió el documento"):
        return "Automático", "Documento subido"
    if not nota:
        return "Automático", "Cambio de estado"
    return "Manual", "Nota del abogado"


def dias_por_etapa(seguimiento, estado_actual, ahora=None):
    """Días que el caso pasó en cada estado (se cuenta hasta la siguiente línea del historial)."""
    ahora = ahora or datetime.now()
    dias = {}
    for i, h in enumerate(seguimiento):
        inicio = h["creado_en"]
        if i + 1 < len(seguimiento):
            fin = seguimiento[i + 1]["creado_en"]
        else:
            fin = inicio if estado_actual == "cerrado" else ahora
        segundos = max((fin - inicio).total_seconds(), 0)
        dias[h["estado"]] = dias.get(h["estado"], 0) + segundos / 86400
    return dias


def _margenes(hoja):
    hoja.column_dimensions["A"].width = ANCHO_MARGEN
    hoja.row_dimensions[1].height = ALTO_MARGEN


def _titulo(hoja, texto, columnas):
    _margenes(hoja)
    ultima = COL0 + columnas - 1
    hoja.merge_cells(start_row=FILA_TITULO, start_column=COL0, end_row=FILA_TITULO, end_column=ultima)
    c = hoja.cell(row=FILA_TITULO, column=COL0, value=texto)
    c.font = Font(name=FUENTE, size=16, bold=True, color=DORADO)
    c.alignment = Alignment(horizontal="center", vertical="center")
    for col in range(COL0, ultima + 1):
        celda = hoja.cell(row=FILA_TITULO, column=col)
        celda.fill = PatternFill("solid", fgColor=AZUL)
        celda.border = Border(bottom=Side(style="thick", color=DORADO))
    hoja.row_dimensions[FILA_TITULO].height = 36


def _encabezados(hoja, fila, titulos):
    for i, t in enumerate(titulos):
        c = hoja.cell(row=fila, column=COL0 + i, value=t)
        c.font = Font(name=FUENTE, bold=True, color=BLANCO)
        c.fill = PatternFill("solid", fgColor=AZUL)
        c.border = BORDE_ENC
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    hoja.row_dimensions[fila].height = 26


def _fila(hoja, fila, valores, par):
    for i, v in enumerate(valores):
        c = hoja.cell(row=fila, column=COL0 + i, value=v)
        c.font = Font(name=FUENTE, color=GRIS_TEXTO)
        c.alignment = Alignment(vertical="center", horizontal="left", wrap_text=True, indent=1)
        c.border = BORDE
        if par:
            c.fill = PatternFill("solid", fgColor=GRIS_FILA)


def _anchos(hoja, anchos):
    for i, ancho in enumerate(anchos):
        hoja.column_dimensions[get_column_letter(COL0 + i)].width = ancho


def _pie(hoja, fila, columnas, generado_por):
    hoja.merge_cells(start_row=fila, start_column=COL0, end_row=fila, end_column=COL0 + columnas - 1)
    c = hoja.cell(
        row=fila, column=COL0,
        value=f"Dizar Asociados · Generado el {datetime.now():%Y-%m-%d %H:%M} por {generado_por}",
    )
    c.font = Font(name=FUENTE, size=9, italic=True, color="888888")


def generar_reporte(caso, seguimiento, documentos, estados, generado_por):
    """Arma el Excel del caso y lo devuelve en memoria (BytesIO)."""
    libro = Workbook()

    # Hoja 1: Resumen (horizontal: encabezados arriba, valores debajo) 
    r = libro.active
    r.title = "Resumen"
    r.sheet_view.showGridLines = False

    manuales = sum(1 for h in seguimiento if origen_de(h["nota"])[0] == "Manual")
    columnas = [
        ("Número de caso", caso["id"], 11),
        ("Tipo", caso["tipo_texto"], 12),
        ("Área", caso["servicio"] or "Sin área", 16),
        ("Cliente", caso["cliente"], 18),
        ("Abogado", caso["abogado"] or "Por asignar", 18),
        ("Estado actual", caso["estado_texto"], 14),
        ("Registrado", str(caso["creado_en"])[:16], 17),
        ("Última actualización", str(caso["actualizado_en"])[:16], 17),
        ("Días desde el registro", (datetime.now() - caso["creado_en"]).days, 12),
        ("Movimientos en el historial", len(seguimiento), 14),
        ("Notas del abogado", manuales, 11),
        ("Documentos subidos", len(documentos), 12),
    ]
    total = len(columnas)
    ultima = COL0 + total - 1

    _titulo(r, f"Reporte del caso · {caso['titulo']}", total)
    _encabezados(r, 3, [c[0] for c in columnas])
    r.row_dimensions[3].height = 38
    _fila(r, 4, [c[1] for c in columnas], par=False)
    for i, (_, _, ancho) in enumerate(columnas):
        col = COL0 + i
        r.column_dimensions[get_column_letter(col)].width = ancho
        celda = r.cell(row=4, column=col)
        celda.alignment = Alignment(vertical="center", horizontal="center", wrap_text=True)
        celda.font = Font(name=FUENTE, size=11, bold=True, color=AZUL)
    r.row_dimensions[4].height = 34

    # La descripción es larga: va aparte, ocupando todo el ancho
    r.merge_cells(start_row=6, start_column=COL0, end_row=6, end_column=ultima)
    _encabezados(r, 6, ["Descripción"])
    r.cell(row=6, column=COL0).alignment = Alignment(horizontal="left", vertical="center", indent=1)
    for col in range(COL0 + 1, ultima + 1):
        r.cell(row=6, column=col).fill = PatternFill("solid", fgColor=AZUL)
    r.merge_cells(start_row=7, start_column=COL0, end_row=7, end_column=ultima)
    desc = r.cell(row=7, column=COL0, value=caso["descripcion"])
    desc.font = Font(name=FUENTE, color=GRIS_TEXTO)
    desc.alignment = Alignment(vertical="top", wrap_text=True, indent=1)
    for col in range(COL0, ultima + 1):          # recuadro completo alrededor de la descripción
        r.cell(row=7, column=col).border = BORDE
        r.cell(row=7, column=col).fill = PatternFill("solid", fgColor=GRIS_FILA)
    r.row_dimensions[7].height = 52
    _pie(r, 9, total, generado_por)

    # ---------- Hoja 2: Cronología ----------
    c = libro.create_sheet("Cronología")
    c.sheet_view.showGridLines = False
    _titulo(c, "Cronología del procedimiento", 7)
    _encabezados(c, 3, ["#", "Fecha y hora", "Estado", "Origen", "Acción", "Responsable", "Detalle"])
    for n, h in enumerate(seguimiento, start=1):
        origen, accion = origen_de(h["nota"])
        _fila(c, 3 + n, [
            n, h["fecha"], h["estado_texto"], origen, accion,
            f"{h['usuario']} ({ETIQUETAS_ROL.get(h['rol'], h['rol'])})",
            (h["nota"] or "").strip(),
        ], par=n % 2 == 0)
    _anchos(c, [5, 17, 14, 12, 24, 30, 70])
    c.freeze_panes = "A4"
    if seguimiento:
        c.auto_filter.ref = f"{get_column_letter(COL0)}3:{get_column_letter(COL0 + 6)}{3 + len(seguimiento)}"
    _pie(c, len(seguimiento) + 5, 7, generado_por)

    # ---------- Hoja 3: Documentos ----------
    d = libro.create_sheet("Documentos")
    d.sheet_view.showGridLines = False
    _titulo(d, "Documentos del caso", 6)
    _encabezados(d, 3, ["#", "Nombre", "Tipo", "Tamaño", "Subido por", "Fecha"])
    for n, doc in enumerate(documentos, start=1):
        _fila(d, 3 + n, [
            n, doc["nombre_original"], doc["extension"].upper(), doc["tamano_texto"],
            doc["usuario"], doc["fecha"],
        ], par=n % 2 == 0)
    if not documentos:
        _fila(d, 4, ["", "Este caso todavía no tiene documentos.", "", "", "", ""], par=False)
    _anchos(d, [5, 48, 8, 11, 22, 17])
    d.freeze_panes = "A4"
    _pie(d, max(len(documentos), 1) + 5, 6, generado_por)

    # ---------- Hoja 4: Tiempos por etapa (con gráfica) ----------
    t = libro.create_sheet("Tiempos por etapa")
    t.sheet_view.showGridLines = False
    _titulo(t, "Tiempo del caso en cada etapa", 2)
    _encabezados(t, 3, ["Etapa", "Días"])
    dias = dias_por_etapa(seguimiento, caso["estado"])
    for n, (clave, texto) in enumerate(estados.items(), start=1):
        _fila(t, 3 + n, [texto, round(dias.get(clave, 0), 1)], par=n % 2 == 0)
    _anchos(t, [22, 12])

    grafica = BarChart()
    grafica.type = "col"
    grafica.title = "Días por etapa"
    grafica.legend = None
    grafica.height, grafica.width = 7.5, 14
    grafica.add_data(Reference(t, min_col=COL0 + 1, min_row=3, max_row=3 + len(estados)), titles_from_data=True)
    grafica.set_categories(Reference(t, min_col=COL0, min_row=4, max_row=3 + len(estados)))
    grafica.series[0].graphicalProperties.solidFill = DORADO
    grafica.series[0].graphicalProperties.line.solidFill = AZUL
    t.add_chart(grafica, f"{get_column_letter(COL0 + 3)}3")
    _pie(t, len(estados) + 5, 2, generado_por)

    # Todas las hojas: horizontal y ajustadas al ancho de la página (se imprimen completas)
    for hoja in libro.worksheets:
        hoja.page_setup.orientation = "landscape"
        hoja.page_setup.fitToWidth = 1
        hoja.page_setup.fitToHeight = 0
        hoja.sheet_properties.pageSetUpPr.fitToPage = True
        hoja.print_options.horizontalCentered = True

    salida = BytesIO()
    libro.save(salida)
    salida.seek(0)
    return salida