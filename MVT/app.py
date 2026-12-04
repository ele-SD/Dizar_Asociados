import hmac
import secrets
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

from flask import Flask, abort, redirect, render_template, request, send_file, session, url_for

from Modelo.conexion import consultar_todos, consultar_uno, ejecutar
from Vista.ajustes import actualizar_perfil, cambiar_contrasena, obtener_datos
from Vista import abogados as abogados_datos
from Vista import casos as casos_datos
from Vista import documentos as documentos_datos
from Vista.reporte import generar_reporte
from Vista.auth import contexto_sesion, intentar_login, requerir_login, requerir_rol
from Vista.cuentas import (
    crear_cuenta,
    solicitar_recuperacion,
    validar_token,
    restablecer_contrasena
)
from Vista.contacto import AREAS, fecha_minima, procesar_contacto
from Vista.notificaciones import abrir_notificacion, listar_notificaciones, marcar_todas_leidas, notificar_nuevo_caso

load_dotenv(Path(__file__).resolve().parent / ".env")

app = Flask(
    __name__,
    template_folder="Plantilla/templates",
    static_folder="Plantilla/static",
)

app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(32)

app = Flask(
    __name__,
    template_folder="Plantilla/templates",  
    static_folder="Plantilla/static",       
)

app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(32)
# Tamaño máximo de una petición (un poco más que el máximo del archivo: 10 MB)
app.config["MAX_CONTENT_LENGTH"] = 12 * 1024 * 1024


@app.errorhandler(413)
def archivo_muy_grande(_error):
    return "El archivo es demasiado grande (máximo 10 MB). Vuelve atrás e intenta con uno más liviano.", 413


#Token CSRF (lo usan todos los formularios que modifican datos)

def asegurar_csrf():
    if not session.get("csrf"):
        session["csrf"] = secrets.token_hex(32)
    return session["csrf"]


def csrf_valido():
    token = session.get("csrf", "")
    enviado = request.form.get("csrf", "")
    return bool(token) and hmac.compare_digest(token.encode(), enviado.encode())


@app.context_processor
def datos_de_sesion():
    # Hace que el menú (base.html) sepa quién está conectado, en todas las páginas
    return contexto_sesion()


@app.route("/")
def inicio():
    return render_template("index.html")


@app.route("/nosotros")
def nosotros():
    return render_template("nosotros.html")


@app.route("/servicios")
def servicios():
    return render_template("servicios.html")


# ---------- Contacto ----------

@app.route("/contacto")
def contacto():
    # Token CSRF: protege el formulario contra envíos desde otras páginas
    asegurar_csrf()

    # Mensaje y datos que deja contacto_enviar (se muestran una sola vez)
    flash = session.pop("flash_contacto", None)
    viejos = session.pop("viejos_contacto", {})

    return render_template(
        "contacto.html",
        csrf=session["csrf"],
        flash=flash,
        viejos=viejos,
        areas=AREAS,
        fecha_minima=fecha_minima(),
    )


@app.route("/contacto/enviar", methods=["POST"])
def contacto_enviar():
    if not csrf_valido():
        abort(400, "Solicitud no válida.")

    # Honeypot anti-spam: un humano nunca llena este campo (está oculto)
    if request.form.get("sitio_web"):
        return redirect(url_for("contacto"))

    tipo, mensaje, viejos = procesar_contacto(request.form)
    session["flash_contacto"] = {"tipo": tipo, "mensaje": mensaje}
    session["viejos_contacto"] = viejos
    return redirect(url_for("contacto"))


# ---------- Login, logout y tablero ----------

@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    correo = request.form.get("correo", "")
    if request.method == "POST":
        usuario, error = intentar_login(correo, request.form.get("contrasena", ""))
        if usuario:
            session.clear()   # sesión nueva (equivale a session_regenerate_id)
            session["usuario_id"] = usuario["id"]
            session["usuario"] = usuario["usuario"]
            session["correo"] = usuario["correo"]
            session["rol"] = usuario["rol"]
            return redirect(url_for("dashboard"))
    return render_template("login.html", error=error, correo=correo)


@app.route("/registro", methods=["GET", "POST"])
def registro():
    error, creada = "", False
    if request.method == "POST":
        creada, error = crear_cuenta(request.form)
    return render_template("registro.html", error=error, exito=creada, datos=request.form)



@app.route("/recuperar", methods=["GET", "POST"])
def recuperar():
    error = ""
    exito = ""

    if request.method == "POST":
        correo = request.form.get("correo", "")
        exito, error = solicitar_recuperacion(correo)

    return render_template(
        "recuperar.html",
        error=error,
        exito=exito
    )


@app.route("/restablecer/<token>", methods=["GET", "POST"])
def restablecer(token):
    error = ""
    exito = ""

    if not validar_token(token):
        error = "El enlace es inválido o ha expirado."

    elif request.method == "POST":
        contrasena = request.form.get("contrasena", "")
        confirmar = request.form.get("confirmar_contrasena", "")

        actualizado, error = restablecer_contrasena(
            token, contrasena, confirmar
        )

        if actualizado:
            exito = "Tu contraseña se actualizó correctamente."

    return render_template(
        "restablecer.html",
        error=error,
        exito=exito
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@requerir_login
def dashboard():
    return render_template("dashboard.html")


# ---------- Ajustes de la cuenta ----------

@app.route("/ajustes", methods=["GET", "POST"])
@requerir_login
def ajustes():
    csrf = asegurar_csrf()
    usuario_id = session["usuario_id"]
    error, exito, abrir_pass = "", "", False

    if request.method == "POST":
        if not csrf_valido():
            abort(400, "Solicitud no válida.")

        accion = request.form.get("accion", "")
        if accion == "perfil":
            error, nuevo_usuario, nuevo_correo = actualizar_perfil(usuario_id, request.form)
            if not error:
                session["usuario"] = nuevo_usuario
                session["correo"] = nuevo_correo
                exito = "Datos actualizados."
        elif accion == "contrasena":
            error = cambiar_contrasena(usuario_id, request.form)
            if not error:
                exito = "Contraseña actualizada."
            abrir_pass = bool(error)   # si hubo error, el panel de contraseña queda abierto

    return render_template(
        "ajustes.html",
        csrf=csrf, error=error, exito=exito, abrir_pass=abrir_pass,
        datos=obtener_datos(usuario_id),
    )


# ---------- Notificaciones ----------

@app.route("/notificaciones", methods=["GET", "POST"])
@requerir_login
def notificaciones():
    csrf = asegurar_csrf()
    mi_id = session["usuario_id"]

    # Marcar todas como leídas (POST)
    if request.method == "POST":
        if not csrf_valido():
            abort(400, "Solicitud no válida.")
        if request.form.get("accion") == "marcar_todas":
            marcar_todas_leidas(mi_id)
        return redirect(url_for("notificaciones"))

    # Abrir una notificación: se marca como leída y se lleva a la página que corresponde
    if "ir" in request.args:
        try:
            notificacion_id = int(request.args["ir"])
        except ValueError:
            notificacion_id = 0
        destino = abrir_notificacion(mi_id, notificacion_id)
        return redirect(destino or url_for("notificaciones"))

    lista = listar_notificaciones(mi_id)
    sin_leer = sum(1 for n in lista if not n["leida"])
    return render_template("notificaciones.html", notificaciones=lista, sin_leer=sin_leer, csrf=csrf)


# ---------- Opiniones ----------

@app.route("/opiniones", methods=["GET", "POST"])
def opiniones():
    csrf = asegurar_csrf()

    if request.method == "POST":
        if not csrf_valido():
            abort(400, "Solicitud no válida.")

        # Honeypot anti-spam: un humano nunca llena este campo (está oculto)
        if request.form.get("sitio_web"):
            return redirect(url_for("opiniones"))

        if "usuario_id" not in session:
            return redirect(url_for("login"))

        viejos = {
            "area": request.form.get("area", "").strip(),
            "calificacion": request.form.get("calificacion", "").strip(),
            "comentario": request.form.get("comentario", "").strip()[:1000],
        }

        try:
            calificacion = int(viejos["calificacion"])
        except ValueError:
            calificacion = 0

        error = ""
        if viejos["area"] not in AREAS:
            error = "Selecciona el área sobre la que quieres opinar."
        elif not 1 <= calificacion <= 5:
            error = "Selecciona una calificación entre 1 y 5."
        elif len(viejos["comentario"]) < 1:
            error = "Escribe tu opinión antes de publicarla."
        else:
            try:
                ejecutar(
                    "INSERT INTO opiniones (usuario_id, area, calificacion, comentario) "
                    "VALUES (%s, %s, %s, %s)",
                    (session["usuario_id"], viejos["area"], calificacion, viejos["comentario"]),
                )
            except Exception:
                error = "No pudimos guardar tu opinión. Intenta de nuevo en unos minutos."

        if error:
            session["flash_opiniones"] = {"tipo": "error", "mensaje": error}
            session["viejos_opiniones"] = viejos
        else:
            session["flash_opiniones"] = {"tipo": "exito", "mensaje": "¡Gracias por compartir tu opinión!"}
        return redirect(url_for("opiniones"))

    # Mensaje y datos que deja el POST (se muestran una sola vez)
    flash = session.pop("flash_opiniones", None)
    viejos = session.pop("viejos_opiniones", {})

    try:
        lista = consultar_todos(
            "SELECT o.calificacion, o.comentario, o.creado_en, o.area, u.usuario, a.nombre AS abogado "
            "FROM opiniones o "
            "INNER JOIN usuarios u ON u.id = o.usuario_id "
            "LEFT JOIN abogados a ON a.id = o.abogado_id "
            "ORDER BY o.creado_en DESC LIMIT 50"
        )
    except Exception:
        lista = []
        flash = {"tipo": "error", "mensaje": "No pudimos cargar las opiniones. Intenta de nuevo en unos minutos."}

    return render_template(
        "opiniones.html",
        csrf=csrf, flash=flash, viejos=viejos, areas=AREAS, opiniones=lista,
    )



# ---------- Casos y abogados (solo personal / solo administrador) ----------

@app.route("/casos", methods=["GET", "POST"])
@requerir_rol("admin", "abogado")
def casos():
    es_admin = session.get("rol") == "admin"
    mi_id = session["usuario_id"]
    # Ficha de abogado ligada a esta cuenta (solo aplica a los abogados)
    mi_abogado_id = None if es_admin else casos_datos.abogado_id_de_usuario(mi_id)
    sin_ficha = not es_admin and mi_abogado_id is None

    # Filtro por estado (viene en la dirección: /casos?estado=cerrado)
    filtro = request.args.get("estado", "")
    if filtro not in casos_datos.CASO_ESTADOS:
        filtro = ""
    accion_url = url_for("casos", estado=filtro) if filtro else url_for("casos")

    # Acciones (POST): se procesan y se redirige para evitar reenvíos
    if request.method == "POST":
        if not csrf_valido():
            abort(400, "Solicitud no válida.")
        session["flash_casos"] = casos_datos.procesar_accion(request.form, es_admin, mi_id, mi_abogado_id)
        return redirect(accion_url)

    conteos, lista = {k: 0 for k in casos_datos.CASO_ESTADOS}, []
    if not sin_ficha:
        conteos, lista = casos_datos.cargar_listado(es_admin, mi_abogado_id, filtro)

    return render_template(
        "casos.html",
        es_admin=es_admin, sin_ficha=sin_ficha, mi_abogado_id=mi_abogado_id,
        filtro=filtro, accion_url=accion_url, csrf=asegurar_csrf(),
        flash=session.pop("flash_casos", None),
        estados=casos_datos.CASO_ESTADOS, conteos=conteos,
        total_general=sum(conteos.values()), casos=lista,
    )


@app.route("/abogados", methods=["GET", "POST"])
@requerir_rol("admin")
def abogados():
    error, exito = "", ""
    areas = abogados_datos.areas_validas()

    if request.method == "POST":
        if not csrf_valido():
            abort(400, "Solicitud no válida.")
        accion = request.form.get("accion", "")
        if accion == "crear":
            error, exito = abogados_datos.crear_ficha(request.form, areas)
        elif accion == "actualizar":
            error, exito = abogados_datos.actualizar_ficha(request.form, areas)

    return render_template(
        "abogados.html",
        error=error, exito=exito, csrf=asegurar_csrf(), areas=areas,
        sin_ficha=abogados_datos.listar_sin_ficha(),
        abogados=abogados_datos.listar_abogados(),
    )


# ---------- Seguimiento del caso (barra de progreso) ----------

@app.route("/nuevo_caso", methods=["GET", "POST"])
@requerir_rol("cliente")
def nuevo_caso():
    servicios = consultar_todos("SELECT MIN(id) AS id, nombre FROM servicios WHERE activo = 1 GROUP BY nombre ORDER BY nombre")
    flash = session.pop("flash_nuevo_caso", None)
    viejos = session.pop("viejos_nuevo_caso", {})

    if request.method == "POST":
        if not csrf_valido():
            abort(400, "Solicitud no válida.")

        tipo = request.form.get("tipo", "").strip()
        titulo = request.form.get("titulo", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        servicio_txt = request.form.get("servicio_id", "").strip()
        viejos = {"tipo": tipo, "titulo": titulo, "descripcion": descripcion, "servicio_id": servicio_txt}
        try:
            servicio_id = int(servicio_txt)
        except ValueError:
            servicio_id = 0

        servicio = consultar_uno("SELECT id FROM servicios WHERE id = %s AND activo = 1", (servicio_id,))
        error = ""
        if tipo not in casos_datos.CASO_TIPOS:
            error = "Selecciona un tipo de caso válido."
        elif not titulo or len(titulo) > 150:
            error = "Escribe un título de máximo 150 caracteres."
        elif len(descripcion) < 10:
            error = "Describe tu situación con al menos 10 caracteres."
        elif len(descripcion) > 10000:
            error = "La descripción es demasiado larga (máximo 10.000 caracteres)."
        elif not servicio:
            error = "Selecciona un área de servicio válida."

        if error:
            flash = {"tipo": "error", "mensaje": error}
        else:
            try:
                caso_id = ejecutar(
                    "INSERT INTO casos (cliente_id, servicio_id, tipo, titulo, descripcion) VALUES (%s, %s, %s, %s, %s)",
                    (session["usuario_id"], servicio_id, tipo, titulo, descripcion),
                )
                ejecutar(
                    "INSERT INTO caso_seguimiento (caso_id, usuario_id, estado, nota) VALUES (%s, %s, 'recibido', %s)",
                    (caso_id, session["usuario_id"], "Caso registrado por el cliente."),
                )
                notificar_nuevo_caso(caso_id, titulo)
                session["flash_mis_casos"] = {"tipo": "exito", "mensaje": "Tu caso fue registrado correctamente."}
                return redirect(url_for("mis_casos"))
            except Exception:
                flash = {"tipo": "error", "mensaje": "No se pudo registrar el caso. Intenta de nuevo."}

    return render_template("nuevo_caso.html", servicios=servicios, csrf=asegurar_csrf(), flash=flash, viejos=viejos)


@app.route("/consultas", methods=["GET", "POST"])
@requerir_rol("admin", "abogado")
def consultas():
    flash = None
    if request.method == "POST":
        if not csrf_valido():
            abort(400, "Solicitud no válida.")
        try:
            consulta_id = int(request.form.get("consulta_id", 0))
        except ValueError:
            consulta_id = 0
        estado = request.form.get("estado", "")
        estados_validos = ("pendiente", "contactado", "agendada", "cerrada")
        if estado not in estados_validos or not consultar_uno("SELECT id FROM consultas WHERE id = %s", (consulta_id,)):
            flash = {"tipo": "error", "mensaje": "No se pudo actualizar la consulta: revisa los datos."}
        else:
            ejecutar("UPDATE consultas SET estado = %s WHERE id = %s", (estado, consulta_id))
            flash = {"tipo": "exito", "mensaje": "Estado de la consulta actualizado."}

    lista = consultar_todos(
        "SELECT c.id, c.nombre, c.correo, c.telefono, c.mensaje, c.fecha_preferida, c.estado, c.creado_en, "
        "s.nombre AS servicio FROM consultas c LEFT JOIN servicios s ON s.id = c.servicio_id "
        "ORDER BY c.creado_en DESC, c.id DESC"
    )
    for consulta in lista:
        consulta["fecha"] = str(consulta["creado_en"])[:16]
        consulta["fecha_preferida"] = str(consulta["fecha_preferida"])[:16] if consulta["fecha_preferida"] else "No especificada"
    return render_template("consultas.html", consultas=lista, csrf=asegurar_csrf(), flash=flash)


@app.route("/mis_casos")
@requerir_rol("cliente")
def mis_casos():
    return render_template(
        "mis_casos.html",
        casos=casos_datos.casos_del_cliente(session["usuario_id"]),
        estados=casos_datos.CASO_ESTADOS,
        flash=session.pop("flash_mis_casos", None),
    )


@app.route("/caso", methods=["GET", "POST"])
@requerir_login
def caso():
    try:
        caso_id = int(request.args.get("id", 0))
    except ValueError:
        caso_id = 0
    rol = session.get("rol", "")
    mi_id = session["usuario_id"]

    caso_actual = casos_datos.obtener_caso(caso_id)
    if not caso_actual or not casos_datos.puede_ver_caso(caso_actual, rol, mi_id):
        abort(404, "No existe o no tienes permiso para verlo.")
    puede_cambiar = casos_datos.puede_cambiar_estado(caso_actual, rol, mi_id)

    # El abogado (o el admin) actualiza el avance; el cliente solo lo mira
    if request.method == "POST":
        if not puede_cambiar:
            abort(403, "Solo el abogado del caso puede cambiar el avance.")
        if not csrf_valido():
            abort(400, "Solicitud no válida.")
        if request.form.get("accion") == "documento":
            session["flash_caso"] = documentos_datos.subir_documento(
                request.files.get("archivo"), request.form.get("descripcion", ""), caso_actual, mi_id
            )
        else:
            session["flash_caso"] = casos_datos.cambiar_estado(request.form, caso_actual, mi_id)
        return redirect(url_for("caso", id=caso_id))

    seguimiento = casos_datos.historial(caso_id)
    return render_template(
        "caso.html",
        caso=caso_actual, rol=rol, puede_cambiar=puede_cambiar, csrf=asegurar_csrf(),
        flash=session.pop("flash_caso", None),
        estados=casos_datos.CASO_ESTADOS,
        pasos=casos_datos.pasos_de_progreso(caso_actual["estado"], seguimiento),
        seguimiento=seguimiento,
        documentos=documentos_datos.listar_documentos(caso_id),
        etiquetas_rol={"admin": "Administrador", "abogado": "Abogado", "cliente": "Cliente"},
    )


# ---- Documentos del caso: visor con membrete, archivo y descarga 

def _documento_permitido(doc_id):
    """Devuelve (documento, caso) si la persona puede ver ese caso; si no, 404."""
    doc = documentos_datos.obtener_documento(doc_id)
    caso_doc = casos_datos.obtener_caso(doc["caso_id"]) if doc else None
    if not doc or not caso_doc or not casos_datos.puede_ver_caso(
        caso_doc, session.get("rol", ""), session["usuario_id"]
    ):
        abort(404, "No existe o no tienes permiso para verlo.")
    return doc, caso_doc


@app.route("/documento/<int:doc_id>")
@requerir_login
def documento(doc_id):
    doc, caso_doc = _documento_permitido(doc_id)
    ruta = documentos_datos.ruta_del_archivo(doc)

    html_convertido, texto, error = "", "", ""
    if doc["modo"] == "docx":
        html_convertido, error = documentos_datos.html_de_docx(ruta)
    elif doc["modo"] == "xlsx":
        html_convertido, error = documentos_datos.html_de_xlsx(ruta)
    elif doc["modo"] == "texto":
        texto = documentos_datos.texto_plano(ruta)

    return render_template(
        "documento_vista.html",
        doc=doc, caso=caso_doc, html_convertido=html_convertido, texto=texto, error=error,
    )


@app.route("/documento/<int:doc_id>/archivo")
@requerir_login
def documento_archivo(doc_id):
    """Entrega el archivo: en línea (para el visor) o como descarga (?descargar=1)."""
    doc, _ = _documento_permitido(doc_id)
    respuesta = send_file(
        documentos_datos.ruta_del_archivo(doc),
        mimetype=documentos_datos.MIME.get(doc["extension"], "application/octet-stream"),
        as_attachment=request.args.get("descargar") == "1",
        download_name=doc["nombre_original"],
    )
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    return respuesta


# -- Reporte del caso en Excel 

@app.route("/caso/<int:caso_id>/reporte.xlsx")
@requerir_login
def caso_reporte(caso_id):
    caso_actual = casos_datos.obtener_caso(caso_id)
    if not caso_actual or not casos_datos.puede_ver_caso(
        caso_actual, session.get("rol", ""), session["usuario_id"]
    ):
        abort(404, "No existe o no tienes permiso para verlo.")
    archivo = generar_reporte(
        caso_actual,
        casos_datos.historial(caso_id),
        documentos_datos.listar_documentos(caso_id),
        casos_datos.CASO_ESTADOS,
        session.get("usuario", ""),
    )
    return send_file(
        archivo,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"reporte_caso_{caso_id}_{datetime.now():%Y%m%d}.xlsx",
    )


# ---Gestión de usuarios (solo administrador)

@app.route("/usuarios", methods=["GET", "POST"])
@requerir_rol("admin")
def usuarios():
    flash = None

    if request.method == "POST":
        if not csrf_valido():
            abort(400, "Solicitud no válida.")

        try:
            usuario_id = int(request.form.get("usuario_id", 0))
        except ValueError:
            usuario_id = 0

        accion = request.form.get("accion", "")
        usuario_objetivo = consultar_uno(
            "SELECT id, rol, activo FROM usuarios WHERE id = %s", (usuario_id,)
        )

        if not usuario_objetivo:
            flash = {"tipo": "error", "mensaje": "El usuario seleccionado no existe."}
        elif usuario_id == session["usuario_id"]:
            flash = {"tipo": "error", "mensaje": "No puedes modificar tu propia cuenta desde esta sección."}
        elif accion == "rol":
            rol = request.form.get("rol", "")
            if rol not in ("admin", "abogado", "cliente"):
                flash = {"tipo": "error", "mensaje": "Selecciona un rol válido."}
            else:
                ejecutar("UPDATE usuarios SET rol = %s WHERE id = %s", (rol, usuario_id))
                flash = {"tipo": "exito", "mensaje": "Rol del usuario actualizado."}
        elif accion == "estado":
            nuevo_estado = 0 if usuario_objetivo["activo"] else 1
            ejecutar("UPDATE usuarios SET activo = %s WHERE id = %s", (nuevo_estado, usuario_id))
            flash = {"tipo": "exito", "mensaje": "Estado del usuario actualizado."}
        else:
            flash = {"tipo": "error", "mensaje": "La acción solicitada no es válida."}

    lista = consultar_todos(
        "SELECT id, usuario, correo, tipo_documento, numero_documento, rol, activo, creado_en "
        "FROM usuarios ORDER BY creado_en DESC, id DESC"
    )
    return render_template("usuarios.html", usuarios=lista, csrf=asegurar_csrf(), flash=flash)


# ---------- Páginas pendientes de migrar (muestran "Próximamente") ----------
# Cuando una página esté lista, se borra de esta lista y se crea su ruta real.
PAGINAS_PENDIENTES = {}


def _crear_pagina_pendiente(nombre, titulo, privada):
    def vista():
        return render_template("en_construccion.html", titulo=titulo)
    vista.__name__ = nombre
    if privada:
        vista = requerir_login(vista)
    app.add_url_rule("/" + nombre, endpoint=nombre, view_func=vista)


for _nombre, (_titulo, _privada) in PAGINAS_PENDIENTES.items():
    _crear_pagina_pendiente(_nombre, _titulo, _privada)


if __name__ == "__main__":
    app.run(debug=True)

load_dotenv(Path(__file__).resolve().parent / ".env")