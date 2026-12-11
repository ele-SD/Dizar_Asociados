(function () {
    'use strict';

    var boton = document.getElementById('chatbotBoton');
    var panel = document.getElementById('chatbotPanel');
    var lista = document.getElementById('chatbotMensajes');
    var btnCerrar = document.getElementById('chatbotCerrar');
    var btnReiniciar = document.getElementById('chatbotReiniciar');
    if (!boton || !panel || !lista) { return; }

    var URL_RESPUESTA = boton.getAttribute('data-url');
    var CLAVE = 'dizar_chatbot';              // la conversación se recuerda mientras dure la pestaña
    var estado = { abierto: false, mensajes: [] };
    var ocupado = false;                      // true mientras se espera una respuesta
    var version = 0;                          // cambia al reiniciar, para descartar respuestas viejas

    var ERROR_RESPUESTA = {
        respuesta: 'No pude responder en este momento. Puedes intentarlo de nuevo o escribirnos desde el formulario de contacto.',
        opciones: [{ id: 'menu', etiqueta: 'Intentar de nuevo' }],
        enlace: { texto: 'Ir al formulario', url: '/contacto' }
    };


    function guardar() {
        try { sessionStorage.setItem(CLAVE, JSON.stringify(estado)); } catch (e) { /* sin almacenamiento: no pasa nada */ }
    }

    function cargar() {
        try {
            var guardado = sessionStorage.getItem(CLAVE);
            if (!guardado) { return; }
            var datos = JSON.parse(guardado);
            if (datos && Array.isArray(datos.mensajes)) {
                estado = { abierto: !!datos.abierto, mensajes: datos.mensajes.slice(-40) };
            }
        } catch (e) { /* si está dañado, se empieza de cero */ }
    }


    function crear(etiqueta, clase, texto) {
        var nodo = document.createElement(etiqueta);
        if (clase) { nodo.className = clase; }
        if (texto) { nodo.textContent = texto; }   // textContent: nunca se interpreta como HTML
        return nodo;
    }

    function bajar() {
        lista.scrollTop = lista.scrollHeight;
    }

    function quitarOpciones() {
        var previas = lista.querySelectorAll('.chatbot_opciones');
        for (var i = 0; i < previas.length; i++) { previas[i].remove(); }
    }

    function pintarMensaje(m) {
        var esUsuario = m.rol === 'usuario';
        var burbuja = crear('div', 'chatbot_msg chatbot_msg--' + (esUsuario ? 'usuario' : 'bot'));
        burbuja.appendChild(crear('span', 'chatbot_texto', m.texto));

        if (!esUsuario && m.enlace && m.enlace.url) {
            var enlace = crear('a', 'chatbot_enlace', m.enlace.texto);
            enlace.href = m.enlace.url;
            enlace.addEventListener('click', function (ev) {
                // Si el enlace lleva a la página donde ya estás, se cierra el chat y se va al primer campo
                if (new URL(enlace.href, location.href).pathname === location.pathname) {
                    ev.preventDefault();
                    ocultar(false);
                    var campo = document.getElementById('nombre');
                    if (campo) {
                        campo.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        campo.focus({ preventScroll: true });
                    }
                }
            });
            burbuja.appendChild(enlace);
        }
        lista.appendChild(burbuja);
    }

    function pintarOpciones(opciones) {
        quitarOpciones();
        if (!opciones || !opciones.length) { return; }
        var contenedor = crear('div', 'chatbot_opciones');
        opciones.forEach(function (o) {
            var b = crear('button', 'chatbot_opcion', o.etiqueta);
            b.type = 'button';
            b.addEventListener('click', function () { elegir(o); });
            contenedor.appendChild(b);
        });
        lista.appendChild(contenedor);
    }

    function agregar(m) {
        estado.mensajes.push(m);
        guardar();
        pintarMensaje(m);
        if (m.rol !== 'usuario') { pintarOpciones(m.opciones); }
        bajar();
    }

    function mostrarEscribiendo() {
        var nodo = crear('div', 'chatbot_escribiendo');
        nodo.setAttribute('aria-label', 'El asistente está escribiendo');
        for (var i = 0; i < 3; i++) { nodo.appendChild(document.createElement('span')); }
        lista.appendChild(nodo);
        bajar();
        return nodo;
    }

    /* ---------- Hablar con el servidor ---------- */

    function pedir(id) {
        ocupado = true;
        var miVersion = version;
        var escribiendo = mostrarEscribiendo();
        var inicio = Date.now();

        fetch(URL_RESPUESTA, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            credentials: 'same-origin',
            body: JSON.stringify({ opcion: id })
        })
            .then(function (r) {
                if (!r.ok) { throw new Error('HTTP ' + r.status); }
                return r.json();
            })
            .catch(function () { return ERROR_RESPUESTA; })
            .then(function (datos) {
                // Un mínimo de espera para que se sienta natural
                var espera = Math.max(0, 550 - (Date.now() - inicio));
                setTimeout(function () {
                    if (miVersion !== version) { return; }     // se reinició mientras tanto
                    escribiendo.remove();
                    agregar({ rol: 'bot', texto: datos.respuesta, opciones: datos.opciones, enlace: datos.enlace });
                    ocupado = false;
                }, espera);
            });
    }

    function elegir(opcion) {
        if (ocupado) { return; }
        quitarOpciones();
        agregar({ rol: 'usuario', texto: opcion.etiqueta });
        pedir(opcion.id);
    }

    /* ---------- Abrir, cerrar y reiniciar ---------- */

    function mostrar(enfocar) {
        panel.hidden = false;
        boton.setAttribute('aria-expanded', 'true');
        boton.setAttribute('aria-label', 'Cerrar el asistente virtual');
        estado.abierto = true;
        guardar();
        if (enfocar) {
            panel.tabIndex = -1;
            panel.focus({ preventScroll: true });
        }
        if (!estado.mensajes.length && !ocupado) { pedir('inicio'); } else { bajar(); }
    }

    function ocultar(devolverFoco) {
        panel.hidden = true;
        boton.setAttribute('aria-expanded', 'false');
        boton.setAttribute('aria-label', 'Abrir el asistente virtual');
        estado.abierto = false;
        guardar();
        if (devolverFoco) { boton.focus(); }
    }

    function reiniciar() {
        version++;
        ocupado = false;
        estado.mensajes = [];
        lista.innerHTML = '';
        guardar();
        pedir('inicio');
    }

    boton.addEventListener('click', function () {
        if (panel.hidden) { mostrar(true); } else { ocultar(false); }
    });
    btnCerrar.addEventListener('click', function () { ocultar(true); });
    btnReiniciar.addEventListener('click', reiniciar);
    // Clic fuera del chat: se cierra (composedPath sirve aunque el botón pulsado ya se haya quitado)
    document.addEventListener('click', function (ev) {
        if (panel.hidden) { return; }
        var ruta = ev.composedPath ? ev.composedPath() : [];
        if (ruta.indexOf(panel) === -1 && ruta.indexOf(boton) === -1) { ocultar(false); }
    });
    document.addEventListener('keydown', function (ev) {
        if (ev.key === 'Escape' && !panel.hidden) { ocultar(true); }
    });

    /* ---------- Al cargar la página: recuperar lo que había ---------- */

    cargar();
    estado.mensajes.forEach(pintarMensaje);
    var ultimo = estado.mensajes[estado.mensajes.length - 1];
    if (ultimo && ultimo.rol !== 'usuario') { pintarOpciones(ultimo.opciones); }
    if (estado.abierto) { mostrar(false); }

    // Se abre solo la primera vez que se entra (una vez por pestaña)
    try {
        if (!sessionStorage.getItem(CLAVE + '_auto')) {
            sessionStorage.setItem(CLAVE + '_auto', '1');
            setTimeout(function () { if (panel.hidden) { mostrar(false); } }, 800);
        }
    } catch (e) { /* sin almacenamiento: no se abre solo */ }
})();