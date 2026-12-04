import logging

from Modelo.conexion import conectar, consultar_todos, consultar_uno
from Vista.notificaciones import notificar_asignacion, notificar_estado

# Datos compartidos por las pantallas de casos (equivale a casos_util.php)
CASO_ESTADOS = {
    "recibido": "Recibido",
    "asignado": "Asignado",
    "en_proceso": "En proceso",
    "cerrado": "Cerrado",
}

CASO_TIPOS = {
    "asesoria": "Asesoría",
    "demanda": "Demanda",
}


def abogado_id_de_usuario(usuario_id):
    """Id de la ficha de abogado ligada a una cuenta, o None si no tiene."""
    fila = consultar_uno(
        "SELECT id FROM abogados WHERE usuario_id = %s AND activo = 1", (usuario_id,)
    )
    return fila["id"] if fila else None


def _registrar_seguimiento(cursor, caso_id, usuario_id, estado, nota):
    """Guarda un cambio de estado o una nota en el historial del caso."""
    cursor.execute(
        "INSERT INTO caso_seguimiento (caso_id, usuario_id, estado, nota) VALUES (%s, %s, %s, %s)",
        (caso_id, usuario_id, estado, nota),
    )


def _aviso(tipo, mensaje):
    return {"tipo": tipo, "mensaje": mensaje}


# ---------- Acciones (POST): asignar abogado y cambiar estado ----------

def procesar_accion(form, es_admin, mi_id, mi_abogado_id):
    """Devuelve un aviso {tipo, mensaje} para mostrar después de redirigir."""
    accion = form.get("accion", "")
    try:
        caso_id = int(form.get("caso_id", 0))
    except ValueError:
        caso_id = 0

    caso = consultar_uno(
        """SELECT c.id, c.cliente_id, c.titulo, c.abogado_id, c.estado, s.nombre AS servicio
           FROM casos c LEFT JOIN servicios s ON s.id = c.servicio_id
           WHERE c.id = %s""",
        (caso_id,),
    )

    # El abogado solo puede tocar los casos que tiene asignados
    puede_editar = caso and (es_admin or (mi_abogado_id is not None and caso["abogado_id"] == mi_abogado_id))
    if not puede_editar:
        return _aviso("error", "No tienes permiso sobre ese caso.")

    if accion == "asignar" and es_admin:
        return _asignar(form, caso, mi_id)
    if accion == "estado":
        return _cambiar_estado(form, caso, mi_id)
    return _aviso("error", "Datos no válidos.")


def _asignar(form, caso, mi_id):
    try:
        abogado_id = int(form.get("abogado_id", 0))
    except ValueError:
        abogado_id = 0

    abogado = consultar_uno(
        "SELECT id, nombre, especialidad FROM abogados WHERE id = %s AND activo = 1", (abogado_id,)
    )
    if not abogado:
        return _aviso("error", "Elige un abogado de la lista.")
    if caso["servicio"] is not None and abogado["especialidad"] != caso["servicio"]:
        return _aviso("error", "Ese abogado no atiende el área de este caso.")

    # Si el caso apenas se había recibido, pasa a "asignado"
    nuevo_estado = "asignado" if caso["estado"] == "recibido" else caso["estado"]

    conexion = conectar()
    try:
        with conexion.cursor() as cursor:
            cursor.execute(
                "UPDATE casos SET abogado_id = %s, estado = %s WHERE id = %s",
                (abogado_id, nuevo_estado, caso["id"]),
            )
            _registrar_seguimiento(
                cursor, caso["id"], mi_id, nuevo_estado, f"Caso asignado a {abogado['nombre']}."
            )
        conexion.commit()
    except Exception:
        conexion.rollback()
        logging.exception("No se pudo asignar el caso")
        return _aviso("error", "No se pudo asignar el caso. Intenta de nuevo.")
    finally:
        conexion.close()

    # Avisar al cliente y al abogado
    notificar_asignacion(caso["id"], caso["cliente_id"], caso["titulo"], abogado_id, abogado["nombre"])
    return _aviso("exito", f"Caso asignado a {abogado['nombre']}.")


def _cambiar_estado(form, caso, mi_id):
    nuevo_estado = form.get("estado", "")
    nota = form.get("nota", "").strip()

    if nuevo_estado not in CASO_ESTADOS:
        return _aviso("error", "Estado no válido.")
    if len(nota) > 500:
        return _aviso("error", "La nota es demasiado larga (máximo 500 caracteres).")
    if nuevo_estado != "recibido" and caso["abogado_id"] is None:
        return _aviso("error", "Primero asigna un abogado a este caso.")
    if nuevo_estado == caso["estado"] and nota == "":
        return _aviso("error", "No hay nada que guardar: cambia el estado o escribe una nota.")

    conexion = conectar()
    try:
        with conexion.cursor() as cursor:
            cursor.execute("UPDATE casos SET estado = %s WHERE id = %s", (nuevo_estado, caso["id"]))
            _registrar_seguimiento(cursor, caso["id"], mi_id, nuevo_estado, nota)
        conexion.commit()
    except Exception:
        conexion.rollback()
        logging.exception("No se pudo actualizar el caso")
        return _aviso("error", "No se pudo actualizar el caso. Intenta de nuevo.")
    finally:
        conexion.close()

    # Avisar al cliente del cambio de estado o de la nueva nota
    notificar_estado(
        caso["id"], caso["cliente_id"], caso["titulo"],
        CASO_ESTADOS[nuevo_estado], nuevo_estado != caso["estado"],
    )
    return _aviso("exito", "Caso actualizado.")


# ---------- Datos para mostrar la pantalla (GET) ----------

def cargar_listado(es_admin, mi_abogado_id, filtro):
    """Contadores por estado, lista de casos y abogados activos (para asignar)."""
    conteos = {clave: 0 for clave in CASO_ESTADOS}

    if es_admin:
        filas = consultar_todos("SELECT estado, COUNT(*) AS total FROM casos GROUP BY estado")
    else:
        filas = consultar_todos(
            "SELECT estado, COUNT(*) AS total FROM casos WHERE abogado_id = %s GROUP BY estado",
            (mi_abogado_id,),
        )
    for fila in filas:
        conteos[fila["estado"]] = int(fila["total"])

    sql = """SELECT c.id, c.titulo, c.tipo, c.estado, c.abogado_id, c.creado_en,
                    s.nombre AS servicio, a.nombre AS abogado, u.usuario AS cliente
             FROM casos c
             LEFT JOIN servicios s ON s.id = c.servicio_id
             LEFT JOIN abogados a ON a.id = c.abogado_id
             INNER JOIN usuarios u ON u.id = c.cliente_id"""
    condiciones, params = [], []
    if not es_admin:
        condiciones.append("c.abogado_id = %s")
        params.append(mi_abogado_id)
    if filtro:
        condiciones.append("c.estado = %s")
        params.append(filtro)
    if condiciones:
        sql += " WHERE " + " AND ".join(condiciones)
    sql += " ORDER BY c.actualizado_en DESC, c.id DESC"
    casos = consultar_todos(sql, tuple(params))

    # Fecha corta (AAAA-MM-DD) y abogados candidatos de cada caso (solo los de su área)
    abogados_activos = []
    if es_admin:
        abogados_activos = consultar_todos(
            "SELECT id, nombre, especialidad FROM abogados WHERE activo = 1 ORDER BY nombre"
        )
    for caso in casos:
        caso["fecha"] = str(caso["creado_en"])[:10]
        caso["tipo_texto"] = CASO_TIPOS.get(caso["tipo"], caso["tipo"])
        caso["candidatos"] = [
            a for a in abogados_activos
            if caso["servicio"] is None or a["especialidad"] == caso["servicio"]
        ]

    return conteos, casos


# ---------- Detalle del caso y barra de progreso ----------

# Texto corto que se muestra debajo de cada paso de la barra
PASOS_DESCRIPCION = {
    "recibido": "Recibimos tu caso",
    "asignado": "Ya tiene abogado",
    "en_proceso": "Tu abogado está trabajando en él",
    "cerrado": "El caso finalizó",
}


def obtener_caso(caso_id):
    """Un caso con los nombres de cliente, abogado y área (o None si no existe)."""
    caso = consultar_uno(
        """SELECT c.id, c.cliente_id, c.abogado_id, c.tipo, c.titulo, c.descripcion, c.estado,
                  c.creado_en, c.actualizado_en,
                  s.nombre AS servicio, a.nombre AS abogado, u.usuario AS cliente
           FROM casos c
           LEFT JOIN servicios s ON s.id = c.servicio_id
           LEFT JOIN abogados a ON a.id = c.abogado_id
           INNER JOIN usuarios u ON u.id = c.cliente_id
           WHERE c.id = %s""",
        (caso_id,),
    )
    if caso:
        caso["tipo_texto"] = CASO_TIPOS.get(caso["tipo"], caso["tipo"])
        caso["estado_texto"] = CASO_ESTADOS.get(caso["estado"], caso["estado"])
    return caso


def puede_ver_caso(caso, rol, usuario_id):
    """El cliente ve sus casos, el abogado los que tiene asignados y el admin todos."""
    if rol == "admin":
        return True
    if rol == "cliente":
        return caso["cliente_id"] == usuario_id
    if rol == "abogado":
        mi_abogado_id = abogado_id_de_usuario(usuario_id)
        return mi_abogado_id is not None and caso["abogado_id"] == mi_abogado_id
    return False


def puede_cambiar_estado(caso, rol, usuario_id):
    """Solo el admin o el abogado asignado cambian el avance (el cliente solo lo mira)."""
    return rol in ("admin", "abogado") and puede_ver_caso(caso, rol, usuario_id)


def historial(caso_id):
    """Cambios de estado y notas del caso, del más antiguo al más reciente."""
    filas = consultar_todos(
        """SELECT s.estado, s.nota, s.creado_en, u.usuario, u.rol
           FROM caso_seguimiento s
           INNER JOIN usuarios u ON u.id = s.usuario_id
           WHERE s.caso_id = %s
           ORDER BY s.creado_en ASC, s.id ASC""",
        (caso_id,),
    )
    for f in filas:
        f["estado_texto"] = CASO_ESTADOS.get(f["estado"], f["estado"])
        f["fecha"] = str(f["creado_en"])[:16]
    return filas


def pasos_de_progreso(estado, historial_caso=()):
    """
    Lista de pasos para dibujar la barra. Cada paso trae:
    clave, texto, descripcion, situacion ('hecho', 'actual' o 'pendiente') y la fecha en que se llegó a él.
    """
    claves = list(CASO_ESTADOS)
    actual = claves.index(estado) if estado in claves else 0

    # Fecha en que el caso llegó por primera vez a cada estado
    fechas = {}
    for h in historial_caso:
        fechas.setdefault(h["estado"], h["fecha"][:10])

    pasos = []
    for i, clave in enumerate(claves):
        if i < actual or (clave == "cerrado" and estado == "cerrado"):
            situacion = "hecho"
        elif i == actual:
            situacion = "actual"
        else:
            situacion = "pendiente"
        pasos.append({
            "clave": clave,
            "texto": CASO_ESTADOS[clave],
            "descripcion": PASOS_DESCRIPCION[clave],
            "situacion": situacion,
            "fecha": fechas.get(clave, "") if situacion != "pendiente" else "",
        })
    return pasos


def cambiar_estado(form, caso, usuario_id):
    """Cambio de avance hecho desde el detalle del caso. Devuelve el aviso {tipo, mensaje}."""
    return _cambiar_estado(form, caso, usuario_id)


def casos_del_cliente(cliente_id):
    """Casos de un cliente, con el estado para mostrar su barra de progreso."""
    casos = consultar_todos(
        """SELECT c.id, c.titulo, c.tipo, c.estado, c.creado_en, c.actualizado_en,
                  s.nombre AS servicio, a.nombre AS abogado
           FROM casos c
           LEFT JOIN servicios s ON s.id = c.servicio_id
           LEFT JOIN abogados a ON a.id = c.abogado_id
           WHERE c.cliente_id = %s
           ORDER BY c.actualizado_en DESC, c.id DESC""",
        (cliente_id,),
    )
    for c in casos:
        c["tipo_texto"] = CASO_TIPOS.get(c["tipo"], c["tipo"])
        c["pasos"] = pasos_de_progreso(c["estado"])
        c["actualizado"] = str(c["actualizado_en"])[:16]
    return casos
