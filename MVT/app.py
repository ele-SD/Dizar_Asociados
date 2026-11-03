import hmac
import secrets

from flask import Flask, abort, redirect, render_template, request, session, url_for

from Vista import abogados as abogados_datos
from Vista import casos as casos_datos
from Vista.auth import contexto_sesion, intentar_login, requerir_login, requerir_rol
from Vista.contacto import AREAS, fecha_minima, procesar_contacto

app = Flask(
    __name__,
    template_folder="Plantilla/templates",  # los .html
    static_folder="Plantilla/static",       # css, js e imágenes
)

# Clave para firmar la sesión (equivale a session_start() de PHP).
# Más adelante la pasaremos a una variable de entorno.
app.secret_key = "dizar-asociados-cambiar-esta-clave-en-produccion"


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
    if not session.get("csrf"):
        session["csrf"] = secrets.token_hex(32)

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
    token = session.get("csrf", "")
    if not token or not hmac.compare_digest(token.encode(), request.form.get("csrf", "").encode()):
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


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@requerir_login
def dashboard():
    return render_template("dashboard.html")


# ---------- Casos y abogados (solo personal / solo administrador) ----------

def token_csrf():
    """Token CSRF de la sesión (se crea la primera vez)."""
    if not session.get("csrf"):
        session["csrf"] = secrets.token_hex(32)
    return session["csrf"]


def csrf_valido():
    token = session.get("csrf", "")
    return bool(token) and hmac.compare_digest(token.encode(), request.form.get("csrf", "").encode())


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
        filtro=filtro, accion_url=accion_url, csrf=token_csrf(),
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
        error=error, exito=exito, csrf=token_csrf(), areas=areas,
        sin_ficha=abogados_datos.listar_sin_ficha(),
        abogados=abogados_datos.listar_abogados(),
    )


# ---------- Seguimiento del caso (barra de progreso) ----------

@app.route("/mis_casos")
@requerir_rol("cliente")
def mis_casos():
    return render_template(
        "mis_casos.html",
        casos=casos_datos.casos_del_cliente(session["usuario_id"]),
        estados=casos_datos.CASO_ESTADOS,
        flash=session.pop("flash_mis_casos", None),
    )


@app.route("/caso/<int:caso_id>", methods=["GET", "POST"])
@requerir_login
def caso(caso_id):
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
        session["flash_caso"] = casos_datos.cambiar_estado(request.form, caso_actual, mi_id)
        return redirect(url_for("caso", caso_id=caso_id))

    seguimiento = casos_datos.historial(caso_id)
    return render_template(
        "caso.html",
        caso=caso_actual, rol=rol, puede_cambiar=puede_cambiar, csrf=token_csrf(),
        flash=session.pop("flash_caso", None),
        estados=casos_datos.CASO_ESTADOS,
        pasos=casos_datos.pasos_de_progreso(caso_actual["estado"], seguimiento),
        seguimiento=seguimiento,
        etiquetas_rol={"admin": "Administrador", "abogado": "Abogado", "cliente": "Cliente"},
    )


# ---------- Páginas pendientes de migrar (muestran "Próximamente") ----------
# Cuando una página esté lista, se borra de esta lista y se crea su ruta real.
PAGINAS_PENDIENTES = {
    "opiniones": ("Opiniones", False),
    "registro": ("Crear cuenta", False),
    "recuperar": ("Recuperar contraseña", False),
    "notificaciones": ("Notificaciones", True),
    "nuevo_caso": ("Registrar caso", True),
    "consultas": ("Consultas", True),
    "usuarios": ("Usuarios", True),
    "ajustes": ("Ajustes", True),
}


def _crear_pagina_pendiente(nombre, titulo, privada):
    def vista(**kwargs):
        return render_template("en_construccion.html", titulo=titulo)
    vista.__name__ = nombre
    if privada:
        vista = requerir_login(vista)
    app.add_url_rule("/" + nombre, endpoint=nombre.split("/")[0], view_func=vista)


for _nombre, (_titulo, _privada) in PAGINAS_PENDIENTES.items():
    _crear_pagina_pendiente(_nombre, _titulo, _privada)


if __name__ == "__main__":
    app.run(debug=True)