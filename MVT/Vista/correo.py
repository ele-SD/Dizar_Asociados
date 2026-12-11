import os
import smtplib
from email.message import EmailMessage


def enviar_correo(destinatario, asunto, contenido):
    remitente = os.environ["GMAIL_USER"]
    clave = os.environ["GMAIL_APP_PASSWORD"]

    mensaje = EmailMessage()
    mensaje["From"] = remitente
    mensaje["To"] = destinatario
    mensaje["Subject"] = asunto
    mensaje.set_content(contenido)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as servidor:
        servidor.login(remitente, clave)
        servidor.send_message(mensaje)