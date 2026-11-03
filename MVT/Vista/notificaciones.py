import logging

from Modelo.conexion import consultar_todos, consultar_uno, ejecutar


def contar_notificaciones(usuario_id):
    """Cantidad de notificaciones sin leer (el número rojo de la campana)."""
    try:
        fila = consultar_uno(
            "SELECT COUNT(*) AS total FROM notificaciones WHERE usuario_id = %s AND leida = 0",
            (usuario_id,),
        )
        return int(fila["total"]) if fila else 0
    except Exception:
        return 0   # si algo falla, el menú simplemente no muestra el número


# ---------- Crear notificaciones (equivale a notificaciones_util.php) ----------

def crear_notificacion(usuario_id, mensaje, enlace=""):
    """Guarda un aviso para un usuario. Si falla, no rompe la acción principal."""
    try:
        ejecutar(
            "INSERT INTO notificaciones (usuario_id, mensaje, enlace) VALUES (%s, %s, %s)",
            (usuario_id, mensaje[:255], enlace or None),
        )
    except Exception:
        logging.exception("No se pudo crear la notificación")


def notificar_admins(mensaje, enlace=""):
    """Avisa a todos los administradores activos."""
    try:
        for admin in consultar_todos("SELECT id FROM usuarios WHERE rol = 'admin' AND activo = 1"):
            crear_notificacion(admin["id"], mensaje, enlace)
    except Exception:
        logging.exception("No se pudo avisar a los administradores")


def usuario_id_de_abogado(abogado_id):
    """Cuenta de usuario ligada a una ficha de abogado (o None si no tiene)."""
    try:
        fila = consultar_uno("SELECT usuario_id FROM abogados WHERE id = %s", (abogado_id,))
        return fila["usuario_id"] if fila and fila["usuario_id"] is not None else None
    except Exception:
        return None


# ---------- Avisos concretos del módulo de casos ----------

def notificar_asignacion(caso_id, cliente_id, titulo, abogado_id, abogado_nombre):
    """Se asignó un abogado: se avisa al cliente y al abogado."""
    enlace = f"/caso/{caso_id}"
    crear_notificacion(cliente_id, f"Tu caso «{titulo}» fue asignado a {abogado_nombre}.", enlace)

    usuario_abogado = usuario_id_de_abogado(abogado_id)
    if usuario_abogado is not None:
        crear_notificacion(usuario_abogado, f"Se te asignó el caso «{titulo}».", enlace)


def notificar_estado(caso_id, cliente_id, titulo, estado_texto, cambio_estado):
    """Cambió el estado o se agregó una nota: se avisa al cliente."""
    enlace = f"/caso/{caso_id}"
    if cambio_estado:
        crear_notificacion(cliente_id, f"Tu caso «{titulo}» ahora está en estado «{estado_texto}».", enlace)
    else:
        crear_notificacion(cliente_id, f"Hay una nueva nota en tu caso «{titulo}».", enlace)
