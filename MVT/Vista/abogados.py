import logging

from Modelo.conexion import consultar_todos, consultar_uno, ejecutar


def areas_validas():
    """Áreas válidas: son los nombres de la tabla servicios (casos las compara contra ellos)."""
    filas = consultar_todos("SELECT nombre FROM servicios WHERE activo = 1 ORDER BY nombre")
    return [f["nombre"] for f in filas]


def crear_ficha(form, areas):
    """Crea la ficha de un usuario que ya tiene rol abogado. Devuelve (error, exito)."""
    try:
        usuario_id = int(form.get("usuario_id", 0))
    except ValueError:
        usuario_id = 0
    nombre = form.get("nombre", "").strip()
    area = form.get("especialidad", "")
    tarjeta = form.get("tarjeta_profesional", "").strip()

    if usuario_id <= 0 or not nombre or not area:
        return "Elige el usuario, escribe el nombre y elige el área.", ""
    if len(nombre) > 120 or len(tarjeta) > 50:
        return "El nombre o la tarjeta profesional es demasiado largo.", ""
    if area not in areas:
        return "Elige un área válida.", ""

    # Debe ser un usuario con rol abogado
    usuario = consultar_uno("SELECT correo FROM usuarios WHERE id = %s AND rol = 'abogado'", (usuario_id,))
    # Y no tener ya una ficha
    ya_tiene = consultar_uno("SELECT id FROM abogados WHERE usuario_id = %s", (usuario_id,))

    if not usuario:
        return "Ese usuario no tiene el rol de abogado.", ""
    if ya_tiene:
        return "Ese usuario ya tiene una ficha de abogado.", ""

    try:
        ejecutar(
            """INSERT INTO abogados (usuario_id, nombre, especialidad, tarjeta_profesional, correo, activo)
               VALUES (%s, %s, %s, %s, %s, 1)""",
            (usuario_id, nombre, area, tarjeta or None, usuario["correo"]),
        )
    except Exception:
        logging.exception("No se pudo crear la ficha")
        return "No se pudo crear la ficha (revisa que la tarjeta profesional no esté repetida).", ""
    return "", f"Ficha creada. Ya se le pueden asignar casos de {area}."


def actualizar_ficha(form, areas):
    """Cambia el área o activa/desactiva una ficha existente. Devuelve (error, exito)."""
    try:
        abogado_id = int(form.get("abogado_id", 0))
    except ValueError:
        abogado_id = 0
    area = form.get("especialidad", "")
    activo = 1 if form.get("activo") else 0

    if abogado_id <= 0 or area not in areas:
        return "Datos no válidos.", ""
    try:
        ejecutar(
            "UPDATE abogados SET especialidad = %s, activo = %s WHERE id = %s",
            (area, activo, abogado_id),
        )
    except Exception:
        logging.exception("No se pudo actualizar el abogado")
        return "No se pudo actualizar. Intenta de nuevo.", ""
    return "", "Abogado actualizado."


def listar_sin_ficha():
    """Usuarios con rol abogado que todavía no tienen ficha."""
    return consultar_todos(
        """SELECT u.id, u.usuario, u.correo
           FROM usuarios u
           LEFT JOIN abogados a ON a.usuario_id = u.id
           WHERE u.rol = 'abogado' AND a.id IS NULL
           ORDER BY u.usuario"""
    )


def listar_abogados():
    """Fichas existentes."""
    return consultar_todos(
        """SELECT a.id, a.nombre, a.especialidad, a.tarjeta_profesional, a.activo, u.usuario, u.correo
           FROM abogados a
           LEFT JOIN usuarios u ON u.id = a.usuario_id
           ORDER BY a.nombre"""
    )
