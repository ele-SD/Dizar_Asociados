from flask import Blueprint, jsonify, request

chatbot_bp = Blueprint("chatbot", __name__)

# Datos del despacho que el asistente puede decir.
# CUIDAOOO: son los mismos que aparecen en contacto.html. Si los cambias allá, cámbialos aquí también.
DESPACHO = {
    "horario": "lunes a viernes, de 8:00 a.m. a 5:00 p.m.",
    "ciudad": "Montelíbano, Córdoba, Colombia",
    "telefono": "+57 300 000 0000",
    "correo": "contacto@dizarasociados.com",
}

# Botones del menú principal: (id, texto del botón)
MENU = [
    ("servicios", "Nuestros servicios"),
    ("horario", "Horario y ubicación"),
    ("cita", "Agendar una cita"),
    ("nosotros", "Sobre el despacho"),
    ("contacto", "Datos de contacto"),
]


def _boton(id_, etiqueta):
    return {"id": id_, "etiqueta": etiqueta}


def _menu(excluir=()):
    return [_boton(i, t) for i, t in MENU if i not in excluir]


def _respuesta(texto, opciones, enlace=None):
    return {"respuesta": texto, "opciones": opciones, "enlace": enlace}


def armar_respuesta(opcion):
    """Devuelve la respuesta del asistente para la opción que eligió la persona."""

    if opcion == "inicio":
        return _respuesta(
            "Hola, soy el asistente virtual de Dizar Asociados. "
            "Puedo contarte sobre nuestros servicios, horarios y cómo agendar una cita. "
            "¿Qué te gustaría saber?",
            _menu(),
        )

    if opcion == "menu":
        return _respuesta("¿En qué más puedo ayudarte?", _menu())

    if opcion == "servicios":
        return _respuesta(
            "Trabajamos tres áreas del derecho:\n\n"
            "• Derecho Civil: asesoría y representación en procesos civiles.\n"
            "• Derecho de Familia: acompañamiento cercano y confidencial en asuntos familiares.\n"
            "• Derecho Laboral: representación en negociaciones y litigios laborales, "
            "para trabajadores y empleadores.",
            [_boton("cita", "Agendar una cita"), _boton("menu", "Volver al menú")],
        )

    if opcion == "horario":
        return _respuesta(
            f"Atendemos de {DESPACHO['horario']}.\n\n"
            f"Nuestra sede está en {DESPACHO['ciudad']}.",
            [_boton("cita", "Agendar una cita"), _boton("menu", "Volver al menú")],
        )

    if opcion == "cita":
        return _respuesta(
            "Puedes pedir tu cita desde el formulario de contacto: eliges el área de interés, "
            f"la fecha y hora que prefieras ({DESPACHO['horario']}) y nos cuentas brevemente tu caso. "
            "Un abogado te contactará para confirmarla.",
            [_boton("servicios", "Ver servicios"), _boton("menu", "Volver al menú")],
            {"texto": "Ir al formulario", "url": "/contacto"},
        )

    if opcion == "nosotros":
        return _respuesta(
            "Dizar Asociados es una firma de abogados con sede en Montelíbano, Córdoba. "
            "Combinamos rigor jurídico con un trato cercano a cada cliente, "
            "y nos guían la ética, el compromiso y la excelencia.",
            [_boton("servicios", "Ver servicios"), _boton("menu", "Volver al menú")],
            {"texto": "Conocer el despacho", "url": "/nosotros"},
        )

    if opcion == "contacto":
        return _respuesta(
            "Puedes comunicarte con nosotros por:\n\n"
            f"Teléfono: {DESPACHO['telefono']}\n"
            f"Correo: {DESPACHO['correo']}\n\n"
            "O, si prefieres, deja tu mensaje en el formulario y te contactamos.",
            [_boton("horario", "Horario y ubicación"), _boton("menu", "Volver al menú")],
            {"texto": "Ir al formulario", "url": "/contacto"},
        )

    # Cualquier otra cosa: se vuelve al menú
    return _respuesta("No entendí esa opción. Elige una de estas:", _menu())


@chatbot_bp.route("/chatbot/responder", methods=["POST"])
def responder():
    # Solo se acepta JSON: un formulario de otra página no puede enviarlo
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({"error": "Solicitud no válida."}), 400

    opcion = str(datos.get("opcion", "inicio"))[:40]
    return jsonify(armar_respuesta(opcion))