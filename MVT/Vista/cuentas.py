
import logging
import re
import hashlib
import hmac

import bcrypt
import pymysql

from flask import current_app, url_for
from itsdangerous import URLSafeTimedSerializer, BadData
from Modelo.conexion import consultar_uno, ejecutar, conectar
from Vista.correo import enviar_correo


EMAIL_RE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


# PROTEGER CONTRASEÑA
def hashear_contrasena(contrasena):
    return bcrypt.hashpw(
        contrasena.encode("utf-8")[:72],
        bcrypt.gensalt(rounds=10)
    ).decode("utf-8")


# CREAR CUENTA
def crear_cuenta(form):
    usuario = form.get("usuario", "").strip()
    correo = form.get("correo", "").strip()
    contrasena = form.get("contrasena", "")
    confirmar = form.get("confirmar_contrasena", "")
    tipo_documento = form.get("tipo_documento", "")
    numero_documento = form.get("numero_documento", "").strip()

    if not (usuario and correo and contrasena and confirmar
            and tipo_documento and numero_documento):
        return False, "Por favor completa todos los campos."

    if len(usuario) > 50:
        return False, "El nombre de usuario es demasiado largo."

    if len(correo) > 120 or not EMAIL_RE.fullmatch(correo):
        return False, "El correo ingresado no es válido."

    if tipo_documento not in ("CC", "CE"):
        return False, "Selecciona un tipo de documento válido."

    if not re.fullmatch(r"[0-9]{5,15}", numero_documento):
        return False, "El número de documento solo debe contener dígitos (5 a 15)."

    if len(contrasena) < 6:
        return False, "La contraseña debe tener al menos 6 caracteres."

    if len(contrasena.encode("utf-8")) > 72:
        return False, "La contraseña es demasiado larga."

    if contrasena != confirmar:
        return False, "Las contraseñas no coinciden."

    try:
        existente = consultar_uno(
            "SELECT id FROM usuarios "
            "WHERE correo = %s OR numero_documento = %s OR usuario = %s",
            (correo, numero_documento, usuario)
        )

        if existente:
            return False, "Ya existe una cuenta con ese correo, usuario o número de documento."

        ejecutar(
            "INSERT INTO usuarios "
            "(usuario, correo, contrasena_hash, tipo_documento, numero_documento) "
            "VALUES (%s, %s, %s, %s, %s)",
            (
                usuario,
                correo,
                hashear_contrasena(contrasena),
                tipo_documento,
                numero_documento
            )
        )

    except pymysql.err.IntegrityError:
        return False, "Ya existe una cuenta con ese correo, usuario o número de documento."

    except Exception:
        logging.exception("Error al crear la cuenta")
        return False, "Ocurrió un error al crear la cuenta. Intenta de nuevo."

    return True, ""


# GENERAR TOKEN DE RECUPERACIÓN
def generar_token(usuario):
    serializador = URLSafeTimedSerializer(
        current_app.secret_key
    )

    huella = hashlib.sha256(
        usuario["contrasena_hash"].encode("utf-8")
    ).hexdigest()

    return serializador.dumps(
        {
            "id": usuario["id"],
            "huella": huella
        },
        salt="recuperar-contrasena"
    )


# VALIDAR TOKEN
def validar_token(token):
    serializador = URLSafeTimedSerializer(
        current_app.secret_key
    )

    try:
        return serializador.loads(
            token,
            salt="recuperar-contrasena",
            max_age=900
        )

    except BadData:
        return None


# SOLICITAR RECUPERACIÓN DE CONTRASEÑA

def solicitar_recuperacion(correo):
    correo = correo.strip()

    if not correo:
        return "", "Por favor ingresa tu correo electrónico."

    if len(correo) > 120 or not EMAIL_RE.fullmatch(correo):
        return "", "El correo ingresado no es válido."

    try:
        usuario = consultar_uno(
            "SELECT id, usuario, correo, contrasena_hash "
            "FROM usuarios WHERE correo = %s",
            (correo,)
        )

        if usuario:
            token = generar_token(usuario)

            enlace = url_for(
                "restablecer",
                token=token,
                _external=True
            )

            asunto = "Recuperación de contraseña - Dizar Asociados"

            contenido = (
                f"Hola {usuario['usuario']},\n\n"
                "Para cambiar tu contraseña, abre el siguiente enlace:\n\n"
                f"{enlace}\n\n"
                "Este enlace vence en 15 minutos.\n\n"
                "Si no solicitaste este cambio, ignora este correo.\n\n"
                "Atentamente,\n"
                "Dizar Asociados"
            )

            enviar_correo(
                usuario["correo"],
                asunto,
                contenido
            )

    except Exception:
        logging.exception("Error de recuperación")
        return "", "El servicio de recuperación no está disponible."

    return (
        "Si el correo está registrado, recibirás instrucciones "
        "para restablecer tu contraseña.",
        ""
    )


# RESTABLECER CONTRASEÑA
def restablecer_contrasena(token, contrasena, confirmar):
    datos = validar_token(token)

    if not datos:
        return False, "El enlace es inválido o ha expirado."

    if len(contrasena) < 6:
        return False, "La contraseña debe tener al menos 6 caracteres."

    if len(contrasena.encode("utf-8")) > 72:
        return False, "La contraseña es demasiado larga."

    if contrasena != confirmar:
        return False, "Las contraseñas no coinciden."

    conexion = None

    try:
        conexion = conectar()
        conexion.begin()

        with conexion.cursor() as cursor:
            cursor.execute(
                "SELECT contrasena_hash FROM usuarios "
                "WHERE id = %s FOR UPDATE",
                (datos["id"],)
            )

            usuario = cursor.fetchone()

            if not usuario:
                conexion.rollback()
                return False, "Enlace inválido."

            huella = hashlib.sha256(
                usuario["contrasena_hash"].encode("utf-8")
            ).hexdigest()

            if not hmac.compare_digest(huella, datos["huella"]):
                conexion.rollback()
                return False, "Este enlace ya no es válido."
            if bcrypt.checkpw(
                contrasena.encode("utf-8"),
                usuario["contrasena_hash"].encode("utf-8")
            ):
                conexion.rollback()
                return False, "La nueva contraseña no puede ser igual a la actual."

            cursor.execute(
                "UPDATE usuarios SET contrasena_hash = %s "
                "WHERE id = %s",
                (
                    hashear_contrasena(contrasena),
                    datos["id"]
                )
            )

        conexion.commit()
        return True, ""

    except Exception:
        if conexion is not None:
            conexion.rollback()

        logging.exception("Error al cambiar contraseña")
        return False, "No se pudo cambiar la contraseña."

    finally:
        if conexion is not None:
            conexion.close()
