
import os
import ssl
import smtplib
from email.message import EmailMessage


def enviar_correo(destinatario, asunto, contenido):
    remitente = os.getenv("GMAIL_USER")
    clave = os.getenv("GMAIL_APP_PASSWORD")

    if not remitente or not clave:
        raise RuntimeError(
            "El servicio de correo no está configurado."
        )

    mensaje = EmailMessage()
    mensaje["From"] = remitente
    mensaje["To"] = destinatario
    mensaje["Subject"] = asunto
    mensaje.set_content(contenido)

    contexto = ssl.create_default_context()

    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as servidor:
        servidor.ehlo()
        servidor.starttls(context=contexto)
        servidor.ehlo()
        servidor.login(remitente, clave)
        servidor.send_message(mensaje)

    print("Correo enviado correctamente.")
