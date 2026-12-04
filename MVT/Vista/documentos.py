import html
import logging
import os
import re
import uuid

from Modelo.conexion import conectar, consultar_todos, consultar_uno
from Vista.notificaciones import notificar_documento

# Carpeta donde se guardan los archivos (fuera de "static", así nadie los abre sin permiso)
CARPETA_ALMACEN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "almacen")

TAMANO_MAXIMO = 10 * 1024 * 1024   # 10 MB

# Extensiones permitidas y cómo se muestran en el visor
#   pdf / imagen -> el navegador los muestra solo
#   docx / xlsx  -> se convierten a HTML en el servidor
#   txt          -> se muestra como texto
#   doc / xls    -> formatos viejos: solo descarga
EXTENSIONES = {
    "pdf": "pdf",
    "png": "imagen", "jpg": "imagen", "jpeg": "imagen", "webp": "imagen",
    "docx": "docx",
    "xlsx": "xlsx",
    "txt": "texto",
    "doc": "solo_descarga",
    "xls": "solo_descarga",
}

MIME = {
    "pdf": "application/pdf",
    "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "txt": "text/plain; charset=utf-8",
    "doc": "application/msword",
    "xls": "application/vnd.ms-excel",
}

# Primeros bytes que debe tener cada formato (evita que renombren un .exe a .pdf)
FIRMAS = {
    "pdf": (b"%PDF",),
    "png": (b"\x89PNG",),
    "jpg": (b"\xff\xd8\xff",), "jpeg": (b"\xff\xd8\xff",),
    "webp": (b"RIFF",),
    "docx": (b"PK\x03\x04",), "xlsx": (b"PK\x03\x04",),
    "doc": (b"\xd0\xcf\x11\xe0",), "xls": (b"\xd0\xcf\x11\xe0",),
}


def _aviso(tipo, mensaje):
    return {"tipo": tipo, "mensaje": mensaje}


def tamano_legible(bytes_):
    if bytes_ < 1024:
        return f"{bytes_} B"
    if bytes_ < 1024 * 1024:
        return f"{bytes_ / 1024:.0f} KB"
    return f"{bytes_ / (1024 * 1024):.1f} MB"


def modo_de_vista(extension):
    return EXTENSIONES.get(extension, "solo_descarga")


def ruta_del_archivo(doc):
    return os.path.join(CARPETA_ALMACEN, str(doc["caso_id"]), doc["nombre_guardado"])


# ---------- Subir un documento ----------

def subir_documento(archivo, descripcion, caso, usuario_id):
    """Guarda el archivo, lo registra y deja constancia en el historial. Devuelve un aviso."""
    if archivo is None or not archivo.filename:
        return _aviso("error", "Elige un archivo para subir.")

    nombre_original = os.path.basename(archivo.filename.replace("\\", "/")).strip()[:200]
    extension = nombre_original.rsplit(".", 1)[-1].lower() if "." in nombre_original else ""
    if extension not in EXTENSIONES:
        return _aviso("error", "Tipo de archivo no permitido. Usa PDF, Word, Excel, imagen o texto.")

    contenido = archivo.read(TAMANO_MAXIMO + 1)
    if len(contenido) > TAMANO_MAXIMO:
        return _aviso("error", "El archivo supera el máximo de 10 MB.")
    if not contenido:
        return _aviso("error", "El archivo está vacío.")
    firmas = FIRMAS.get(extension)
    if firmas and not contenido.startswith(firmas):
        return _aviso("error", "El contenido del archivo no corresponde a su extensión.")

    descripcion = (descripcion or "").strip()[:300]
    nombre_guardado = f"{uuid.uuid4().hex}.{extension}"
    carpeta = os.path.join(CARPETA_ALMACEN, str(caso["id"]))
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, nombre_guardado)
    with open(ruta, "wb") as f:
        f.write(contenido)

    nota = f"Subió el documento «{nombre_original}»"
    nota += f": {descripcion}" if descripcion else "."

    conexion = conectar()
    try:
        with conexion.cursor() as cursor:
            cursor.execute(
                "INSERT INTO caso_documentos "
                "(caso_id, usuario_id, nombre_original, nombre_guardado, extension, tamano, descripcion) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (caso["id"], usuario_id, nombre_original, nombre_guardado, extension,
                 len(contenido), descripcion or None),
            )
            cursor.execute(
                "INSERT INTO caso_seguimiento (caso_id, usuario_id, estado, nota) VALUES (%s, %s, %s, %s)",
                (caso["id"], usuario_id, caso["estado"], nota),
            )
        conexion.commit()
    except Exception:
        conexion.rollback()
        os.remove(ruta)   # no dejar archivos huérfanos
        logging.exception("No se pudo registrar el documento")
        return _aviso("error", "No se pudo guardar el documento. Intenta de nuevo.")
    finally:
        conexion.close()

    notificar_documento(caso, nombre_original)
    return _aviso("exito", "Documento subido. El cliente recibió una notificación.")


# ---------- Consultas ----------

def listar_documentos(caso_id):
    filas = consultar_todos(
        """SELECT d.id, d.nombre_original, d.extension, d.tamano, d.descripcion, d.creado_en,
                  u.usuario
           FROM caso_documentos d
           INNER JOIN usuarios u ON u.id = d.usuario_id
           WHERE d.caso_id = %s
           ORDER BY d.creado_en DESC, d.id DESC""",
        (caso_id,),
    )
    for f in filas:
        f["tamano_texto"] = tamano_legible(f["tamano"])
        f["fecha"] = str(f["creado_en"])[:16]
        f["modo"] = modo_de_vista(f["extension"])
        f["se_puede_ver"] = f["modo"] != "solo_descarga"
    return filas


def obtener_documento(doc_id):
    doc = consultar_uno(
        """SELECT d.id, d.caso_id, d.usuario_id, d.nombre_original, d.nombre_guardado, d.extension,
                  d.tamano, d.descripcion, d.creado_en, u.usuario
           FROM caso_documentos d
           INNER JOIN usuarios u ON u.id = d.usuario_id
           WHERE d.id = %s""",
        (doc_id,),
    )
    if doc:
        doc["modo"] = modo_de_vista(doc["extension"])
        doc["tamano_texto"] = tamano_legible(doc["tamano"])
        doc["fecha"] = str(doc["creado_en"])[:16]
    return doc


# ---------- Contenido para el visor ----------

def html_de_docx(ruta):
    """Word (.docx) -> HTML sencillo. Devuelve (html, error)."""
    try:
        import mammoth
        with open(ruta, "rb") as f:
            resultado = mammoth.convert_to_html(f).value
        # Un Word puede traer enlaces "javascript:": se neutralizan
        resultado = re.sub(r'href="\s*javascript:[^"]*"', 'href="#"', resultado, flags=re.IGNORECASE)
        return resultado, ""
    except Exception:
        logging.exception("No se pudo convertir el .docx")
        return "", "No se pudo mostrar este Word. Descárgalo para abrirlo."


def html_de_xlsx(ruta, max_filas=300, max_columnas=20):
    """Excel (.xlsx) -> tablas HTML (una por hoja). Devuelve (html, error)."""
    try:
        from openpyxl import load_workbook
        libro = load_workbook(ruta, read_only=True, data_only=True)
        partes = []
        for hoja in libro.worksheets:
            filas = []
            for fila in hoja.iter_rows(max_row=max_filas, max_col=max_columnas, values_only=True):
                if all(c is None for c in fila):
                    continue
                celdas = "".join(f"<td>{html.escape('' if c is None else str(c))}</td>" for c in fila)
                filas.append(f"<tr>{celdas}</tr>")
            partes.append(
                f"<h3>{html.escape(hoja.title)}</h3>"
                f"<div class=\"visor_tabla\"><table>{''.join(filas)}</table></div>"
            )
        libro.close()
        return "".join(partes) or "<p>La hoja está vacía.</p>", ""
    except Exception:
        logging.exception("No se pudo convertir el .xlsx")
        return "", "No se pudo mostrar este Excel. Descárgalo para abrirlo."


def texto_plano(ruta):
    with open(ruta, "rb") as f:
        crudo = f.read(200_000)
    for codificacion in ("utf-8-sig", "cp1252"):
        try:
            return crudo.decode(codificacion)
        except UnicodeDecodeError:
            continue
    return crudo.decode("latin-1")
