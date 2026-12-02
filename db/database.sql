-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Servidor: 127.0.0.1
-- Tiempo de generación: 03-11-2026 a las 23:59:42
-- Versión del servidor: 10.4.32-MariaDB
-- Versión de PHP: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Base de datos: `despacho_abogados`
--

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `abogados`
--

CREATE TABLE `abogados` (
  `id` int(10) UNSIGNED NOT NULL,
  `usuario_id` int(10) UNSIGNED DEFAULT NULL,
  `nombre` varchar(120) NOT NULL,
  `especialidad` varchar(100) NOT NULL,
  `tarjeta_profesional` varchar(30) DEFAULT NULL,
  `correo` varchar(120) DEFAULT NULL,
  `foto` varchar(255) DEFAULT NULL,
  `biografia` text DEFAULT NULL,
  `activo` tinyint(1) NOT NULL DEFAULT 1,
  `creado_en` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `abogados`
--

INSERT INTO `abogados` (`id`, `usuario_id`, `nombre`, `especialidad`, `tarjeta_profesional`, `correo`, `foto`, `biografia`, `activo`, `creado_en`) VALUES
(1, 3, 'erick', 'Derecho de Familia', '123', 'erickxd@gmail.com', NULL, NULL, 1, '2026-10-23 19:18:25'),
(2, 5, 'holasoyabogado', 'Derecho Civil', '456', 'holasoyabogado@gmail.com', NULL, NULL, 1, '2026-10-23 19:18:34');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `casos`
--

CREATE TABLE `casos` (
  `id` int(10) UNSIGNED NOT NULL,
  `cliente_id` int(10) UNSIGNED NOT NULL,
  `abogado_id` int(10) UNSIGNED DEFAULT NULL,
  `servicio_id` int(10) UNSIGNED DEFAULT NULL,
  `tipo` enum('asesoria','demanda') NOT NULL,
  `titulo` varchar(150) NOT NULL,
  `descripcion` text NOT NULL,
  `estado` enum('recibido','asignado','en_proceso','cerrado') NOT NULL DEFAULT 'recibido',
  `creado_en` timestamp NOT NULL DEFAULT current_timestamp(),
  `actualizado_en` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `casos`
--

INSERT INTO `casos` (`id`, `cliente_id`, `abogado_id`, `servicio_id`, `tipo`, `titulo`, `descripcion`, `estado`, `creado_en`, `actualizado_en`) VALUES
(1, 4, NULL, 1, 'asesoria', 'holaquetal', 'no se. un perro paso y me pego', 'recibido', '2026-10-23 18:41:28', '2026-10-23 18:45:35'),
(2, 4, 2, 1, 'asesoria', 'hola, me robaron el corazón', 'hola, efectivamente me robaron el corazón', 'cerrado', '2026-10-23 18:59:54', '2026-10-23 19:21:31'),
(3, 4, 2, 1, 'asesoria', 'hola, de prueba.', 'un mensaje de prueba prueba prueba prueba prueba', 'en_proceso', '2026-10-25 21:17:15', '2026-10-25 21:28:46'),
(4, 4, 2, 1, 'asesoria', 'segunda prueba', 'segunda pruebasegunda pruebasegunda pruebasegunda prueba', 'asignado', '2026-10-25 21:26:29', '2026-10-25 21:27:23');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `caso_documentos`
--

CREATE TABLE `caso_documentos` (
  `id` int(10) UNSIGNED NOT NULL,
  `caso_id` int(10) UNSIGNED NOT NULL,
  `usuario_id` int(10) UNSIGNED NOT NULL,
  `nombre_original` varchar(255) NOT NULL,
  `nombre_guardado` varchar(100) NOT NULL,
  `extension` varchar(10) NOT NULL DEFAULT '',
  `tamano` int(10) UNSIGNED NOT NULL,
  `descripcion` varchar(500) DEFAULT NULL,
  `creado_en` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `caso_documentos`
--

INSERT INTO `caso_documentos` (`id`, `caso_id`, `usuario_id`, `nombre_original`, `nombre_guardado`, `extension`, `tamano`, `descripcion`, `creado_en`) VALUES
(3, 3, 5, 'Proyecto abogacia DIZAR ASOCIADOS.docx', 'e18cba7c4edbaa8bd2592adc192bfb0a.docx', 'docx', 1117485, NULL, '2026-10-28 17:14:27'),
(4, 3, 5, 'CARTA - SENA.pdf', 'd745b18cc6514b34a66466c7b656741e.pdf', 'pdf', 25791, NULL, '2026-11-03 21:49:51');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `caso_mensajes`
--

CREATE TABLE `caso_mensajes` (
  `id` int(11) NOT NULL,
  `caso_id` int(11) NOT NULL,
  `usuario_id` int(11) NOT NULL,
  `mensajes` text NOT NULL,
  `creado_en` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `caso_seguimiento`
--

CREATE TABLE `caso_seguimiento` (
  `id` int(10) UNSIGNED NOT NULL,
  `caso_id` int(10) UNSIGNED NOT NULL,
  `usuario_id` int(10) UNSIGNED NOT NULL,
  `estado` enum('recibido','asignado','en_proceso','cerrado') NOT NULL,
  `nota` text DEFAULT NULL,
  `creado_en` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `caso_seguimiento`
--

INSERT INTO `caso_seguimiento` (`id`, `caso_id`, `usuario_id`, `estado`, `nota`, `creado_en`) VALUES
(1, 1, 4, 'recibido', 'Caso registrado por el cliente.', '2026-10-23 18:41:28'),
(2, 1, 1, 'en_proceso', '', '2026-10-23 18:42:57'),
(3, 1, 1, 'asignado', '', '2026-10-23 18:44:02'),
(4, 1, 1, 'recibido', '', '2026-10-23 18:45:35'),
(5, 2, 4, 'recibido', 'Caso registrado por el cliente.', '2026-10-23 18:59:54'),
(6, 2, 1, 'asignado', 'Caso asignado a erick.', '2026-10-23 19:19:01'),
(7, 2, 1, 'en_proceso', '', '2026-10-23 19:19:13'),
(8, 2, 1, 'asignado', '', '2026-10-23 19:19:16'),
(9, 2, 1, 'asignado', 'Caso asignado a holasoyabogado.', '2026-10-23 19:20:40'),
(10, 2, 1, 'asignado', 'hola', '2026-10-23 19:20:55'),
(11, 2, 1, 'cerrado', '', '2026-10-23 19:21:31'),
(12, 2, 1, 'cerrado', 'Caso asignado a holasoyabogado.', '2026-10-23 20:36:13'),
(13, 2, 1, 'cerrado', 'hola', '2026-10-23 20:42:38'),
(14, 2, 1, 'cerrado', 'Caso asignado a holasoyabogado.', '2026-10-25 21:07:16'),
(15, 3, 4, 'recibido', 'Caso registrado por el cliente.', '2026-10-25 21:17:15'),
(16, 4, 4, 'recibido', 'Caso registrado por el cliente.', '2026-10-25 21:26:29'),
(17, 4, 1, 'asignado', 'Caso asignado a holasoyabogado.', '2026-10-25 21:27:23'),
(18, 3, 1, 'asignado', 'Caso asignado a holasoyabogado.', '2026-10-25 21:27:27'),
(19, 3, 1, 'asignado', 'trabaja', '2026-10-25 21:27:36'),
(20, 3, 5, 'en_proceso', '', '2026-10-25 21:28:46'),
(21, 3, 5, 'en_proceso', 'Subió el documento «erick v2.pdf»: plabrapalablaplabrapalablaplabrapalablaplabrapalablaplabrapalablaplabrapalablaplabrapalabla', '2026-10-25 22:05:01'),
(22, 3, 5, 'en_proceso', 'Subió el documento «CARTA - SENA.pdf»: xd', '2026-10-26 17:09:08'),
(23, 3, 5, 'en_proceso', 'Subió el documento «Proyecto abogacia DIZAR ASOCIADOS.docx».', '2026-10-28 17:14:27'),
(24, 3, 5, 'en_proceso', 'Subió el documento «CARTA - SENA.pdf».', '2026-11-03 21:49:51');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `consultas`
--

CREATE TABLE `consultas` (
  `id` int(10) UNSIGNED NOT NULL,
  `nombre` varchar(120) NOT NULL,
  `correo` varchar(120) NOT NULL,
  `telefono` varchar(20) DEFAULT NULL,
  `servicio_id` int(10) UNSIGNED DEFAULT NULL,
  `mensaje` text NOT NULL,
  `fecha_preferida` datetime DEFAULT NULL,
  `estado` enum('pendiente','contactado','agendada','cerrada') NOT NULL DEFAULT 'pendiente',
  `creado_en` timestamp NOT NULL DEFAULT current_timestamp(),
  `abogado_id` int(10) UNSIGNED DEFAULT NULL,
  `fecha_cita` datetime DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `consultas`
--

INSERT INTO `consultas` (`id`, `nombre`, `correo`, `telefono`, `servicio_id`, `mensaje`, `fecha_preferida`, `estado`, `creado_en`, `abogado_id`, `fecha_cita`) VALUES
(1, 'Cristian Estrada Arango', 'cristianestradaarango@gmail.com', '320 7757164', 1, 'necesito help', NULL, 'contactado', '2026-10-16 20:44:26', NULL, NULL),
(2, 'hola', 'hola@gmail.com', '301203012300', 1, 'hola, prueba', '2026-10-29 15:19:00', 'pendiente', '2026-10-29 19:21:21', NULL, NULL);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `mensajes`
--

CREATE TABLE `mensajes` (
  `id` int(10) UNSIGNED NOT NULL,
  `caso_id` int(10) UNSIGNED NOT NULL,
  `autor_id` int(10) UNSIGNED NOT NULL,
  `contenido` text NOT NULL,
  `leido` tinyint(1) NOT NULL DEFAULT 0,
  `creado_en` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `mensajes`
--

INSERT INTO `mensajes` (`id`, `caso_id`, `autor_id`, `contenido`, `leido`, `creado_en`) VALUES
(1, 3, 1, 'dale', 1, '2026-10-25 21:21:43'),
(2, 3, 4, 'hey mano mucha vuelta', 1, '2026-10-25 22:06:25'),
(3, 3, 5, 'si creo', 1, '2026-10-25 22:07:38'),
(4, 3, 5, 'R', 1, '2026-10-26 17:09:52');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `notificaciones`
--

CREATE TABLE `notificaciones` (
  `id` int(10) UNSIGNED NOT NULL,
  `usuario_id` int(10) UNSIGNED NOT NULL,
  `mensaje` varchar(255) NOT NULL,
  `enlace` varchar(255) DEFAULT NULL,
  `leida` tinyint(1) NOT NULL DEFAULT 0,
  `creado_en` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `notificaciones`
--

INSERT INTO `notificaciones` (`id`, `usuario_id`, `mensaje`, `enlace`, `leida`, `creado_en`) VALUES
(1, 1, 'Nuevo caso registrado: «hola, de prueba.».', 'caso.php?id=3', 1, '2026-10-25 21:17:15'),
(2, 4, 'Tienes un mensaje nuevo en tu caso «hola, de prueba.».', 'caso.php?id=3', 1, '2026-10-25 21:21:43'),
(3, 1, 'Nuevo caso registrado: «segunda prueba».', 'caso.php?id=4', 1, '2026-10-25 21:26:29'),
(4, 4, 'Tu caso «segunda prueba» fue asignado a holasoyabogado.', 'caso.php?id=4', 1, '2026-10-25 21:27:23'),
(5, 5, 'Se te asignó el caso «segunda prueba».', 'caso.php?id=4', 1, '2026-10-25 21:27:23'),
(6, 4, 'Tu caso «hola, de prueba.» fue asignado a holasoyabogado.', 'caso.php?id=3', 1, '2026-10-25 21:27:27'),
(7, 5, 'Se te asignó el caso «hola, de prueba.».', 'caso.php?id=3', 1, '2026-10-25 21:27:27'),
(8, 4, 'Hay una nueva nota en tu caso «hola, de prueba.».', 'caso.php?id=3', 1, '2026-10-25 21:27:36'),
(9, 4, 'Tu caso «hola, de prueba.» ahora está en estado «En proceso».', 'caso.php?id=3', 1, '2026-10-25 21:28:46'),
(10, 4, 'Hay un documento nuevo en tu caso «hola, de prueba.»: erick v2.pdf.', 'caso.php?id=3', 1, '2026-10-25 22:05:01'),
(11, 5, 'hola escribió en el caso «hola, de prueba.».', 'caso.php?id=3', 1, '2026-10-25 22:06:25'),
(12, 4, 'Tienes un mensaje nuevo en tu caso «hola, de prueba.».', 'caso.php?id=3', 1, '2026-10-25 22:07:38'),
(13, 4, 'Hay un documento nuevo en tu caso «hola, de prueba.»: CARTA - SENA.pdf.', 'caso.php?id=3', 1, '2026-10-26 17:09:08'),
(14, 4, 'Tienes un mensaje nuevo en tu caso «hola, de prueba.».', 'caso.php?id=3', 1, '2026-10-26 17:09:52'),
(15, 4, 'Hay un documento nuevo en tu caso «hola, de prueba.»: Proyecto abogacia DIZAR ASOCIADOS.docx.', 'caso.php?id=3', 1, '2026-10-28 17:14:27'),
(16, 4, 'Hay un documento nuevo en tu caso «hola, de prueba.»: CARTA - SENA.pdf.', '/caso?id=3', 1, '2026-11-03 21:49:51');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `opiniones`
--

CREATE TABLE `opiniones` (
  `id` int(10) UNSIGNED NOT NULL,
  `usuario_id` int(10) UNSIGNED NOT NULL,
  `abogado_id` int(10) UNSIGNED DEFAULT NULL,
  `area` varchar(50) DEFAULT NULL,
  `calificacion` tinyint(3) UNSIGNED NOT NULL,
  `comentario` text NOT NULL,
  `creado_en` timestamp NOT NULL DEFAULT current_timestamp()
) ;

--
-- Volcado de datos para la tabla `opiniones`
--

INSERT INTO `opiniones` (`id`, `usuario_id`, `abogado_id`, `area`, `calificacion`, `comentario`, `creado_en`) VALUES
(1, 1, NULL, NULL, 5, 'asdasdasdasdasdasdasdasd', '2026-10-23 19:23:56'),
(2, 1, 1, NULL, 1, 'no me gusto como habla.', '2026-10-23 19:24:15');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `servicios`
--

CREATE TABLE `servicios` (
  `id` int(10) UNSIGNED NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `descripcion` text NOT NULL,
  `activo` tinyint(1) NOT NULL DEFAULT 1,
  `creado_en` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `servicios`
--

INSERT INTO `servicios` (`id`, `nombre`, `descripcion`, `activo`, `creado_en`) VALUES
(1, 'Derecho Civil', 'Contratos, responsabilidad civil, propiedad, sucesiones y procesos judiciales civiles.', 1, '2026-10-09 19:38:10'),
(2, 'Derecho de Familia', 'Divorcios, custodia, alimentos, filiación y liquidación de sociedad conyugal.', 1, '2026-10-09 19:38:10'),
(3, 'Derecho Laboral', 'Contratos de trabajo, despidos, liquidaciones, prestaciones sociales y litigios laborales.', 1, '2026-10-09 19:38:10'),
(4, 'Derecho Civil', 'Contratos, responsabilidad civil, propiedad, sucesiones y procesos judiciales civiles.', 1, '2026-10-29 18:25:50'),
(5, 'Derecho de Familia', 'Divorcios, custodia, alimentos, filiaci├│n y liquidaci├│n de sociedad conyugal.', 1, '2026-10-29 18:25:50'),
(6, 'Derecho Laboral', 'Contratos de trabajo, despidos, liquidaciones, prestaciones sociales y litigios laborales.', 1, '2026-10-29 18:25:50');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `usuarios`
--

CREATE TABLE `usuarios` (
  `id` int(10) UNSIGNED NOT NULL,
  `usuario` varchar(50) NOT NULL,
  `correo` varchar(120) NOT NULL,
  `contrasena_hash` varchar(255) NOT NULL,
  `tipo_documento` enum('CC','CE') NOT NULL COMMENT 'CC = Cédula de Ciudadanía, CE = Cédula de Extranjería',
  `numero_documento` varchar(20) NOT NULL,
  `rol` enum('admin','abogado','cliente') NOT NULL DEFAULT 'cliente',
  `activo` tinyint(1) NOT NULL DEFAULT 1,
  `intentos_fallidos` tinyint(3) UNSIGNED NOT NULL DEFAULT 0,
  `bloqueado_hasta` datetime DEFAULT NULL,
  `creado_en` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_spanish_ci;

--
-- Volcado de datos para la tabla `usuarios`
--

INSERT INTO `usuarios` (`id`, `usuario`, `correo`, `contrasena_hash`, `tipo_documento`, `numero_documento`, `rol`, `activo`, `intentos_fallidos`, `bloqueado_hasta`, `creado_en`) VALUES
(1, 'Cristian Estrada', 'cristianestradaarango@gmail.com', '$2y$10$DNprwJ370dX52vPniB.DjuSrnL.cbjE.6Gy4e8U1rUYkhSRjg/TBi', 'CC', '1063284563', 'admin', 1, 0, NULL, '2026-10-09 20:03:03'),
(2, 'Sebastian', 'sebastianbeleno-png@gmail.com', '$2y$10$aAWhgKLKEy4aTDIjhIQQZuhnZj8oBoaNMgTA1MJ.7VDpAwl2otlzu', 'CC', '107328549381', 'cliente', 1, 0, NULL, '2026-10-09 21:20:46'),
(3, 'erick', 'erickxd@gmail.com', '$2y$10$rjj8ICV1iMVnpBA21mgbs.Eievhvqksqpu0AEE4K1W.0kIyYM5eJa', 'CC', '124123125123', 'abogado', 1, 0, NULL, '2026-10-16 21:01:38'),
(4, 'hola', 'holaabogado@gmail.com', '$2y$10$JsOGPfHBe1PzuZmopVcOxeTmGzO6iaVMvwd1DpnajpLUx/Cx64PH.', 'CC', '1234567890', 'cliente', 1, 0, NULL, '2026-10-23 18:40:35'),
(5, 'holasoyabogado', 'holasoyabogado@gmail.com', '$2y$10$G2GRvmOFvg.tKDSi6hZa2ecCJjY4UhttLN63HCqClZ7C8n9.5Z7hS', 'CC', '12345678910', 'abogado', 1, 0, NULL, '2026-10-23 18:42:17');

--
-- Índices para tablas volcadas
--

--
-- Indices de la tabla `abogados`
--
ALTER TABLE `abogados`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `usuario_id` (`usuario_id`);

--
-- Indices de la tabla `casos`
--
ALTER TABLE `casos`
  ADD PRIMARY KEY (`id`),
  ADD KEY `fk_caso_cliente` (`cliente_id`),
  ADD KEY `fk_caso_abogado` (`abogado_id`),
  ADD KEY `fk_caso_servicio` (`servicio_id`);

--
-- Indices de la tabla `caso_documentos`
--
ALTER TABLE `caso_documentos`
  ADD PRIMARY KEY (`id`),
  ADD KEY `fk_doc_caso` (`caso_id`),
  ADD KEY `fk_doc_usuario` (`usuario_id`);

--
-- Indices de la tabla `caso_mensajes`
--
ALTER TABLE `caso_mensajes`
  ADD PRIMARY KEY (`id`),
  ADD KEY `caso_id` (`caso_id`);

--
-- Indices de la tabla `caso_seguimiento`
--
ALTER TABLE `caso_seguimiento`
  ADD PRIMARY KEY (`id`),
  ADD KEY `fk_seg_caso` (`caso_id`),
  ADD KEY `fk_seg_usuario` (`usuario_id`);

--
-- Indices de la tabla `consultas`
--
ALTER TABLE `consultas`
  ADD PRIMARY KEY (`id`),
  ADD KEY `fk_consulta_servicio` (`servicio_id`),
  ADD KEY `fk_consulta_abogado` (`abogado_id`);

--
-- Indices de la tabla `mensajes`
--
ALTER TABLE `mensajes`
  ADD PRIMARY KEY (`id`),
  ADD KEY `fk_msg_caso` (`caso_id`),
  ADD KEY `fk_msg_autor` (`autor_id`);

--
-- Indices de la tabla `notificaciones`
--
ALTER TABLE `notificaciones`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_notif_usuario` (`usuario_id`,`leida`);

--
-- Indices de la tabla `opiniones`
--
ALTER TABLE `opiniones`
  ADD PRIMARY KEY (`id`),
  ADD KEY `fk_opinion_usuario` (`usuario_id`),
  ADD KEY `fk_opinion_abogado` (`abogado_id`);

--
-- Indices de la tabla `servicios`
--
ALTER TABLE `servicios`
  ADD PRIMARY KEY (`id`);

--
-- Indices de la tabla `usuarios`
--
ALTER TABLE `usuarios`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `usuario` (`usuario`),
  ADD UNIQUE KEY `correo` (`correo`),
  ADD UNIQUE KEY `numero_documento` (`numero_documento`);

--
-- AUTO_INCREMENT de las tablas volcadas
--

--
-- AUTO_INCREMENT de la tabla `abogados`
--
ALTER TABLE `abogados`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `casos`
--
ALTER TABLE `casos`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=5;

--
-- AUTO_INCREMENT de la tabla `caso_documentos`
--
ALTER TABLE `caso_documentos`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=5;

--
-- AUTO_INCREMENT de la tabla `caso_mensajes`
--
ALTER TABLE `caso_mensajes`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `caso_seguimiento`
--
ALTER TABLE `caso_seguimiento`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=25;

--
-- AUTO_INCREMENT de la tabla `consultas`
--
ALTER TABLE `consultas`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `mensajes`
--
ALTER TABLE `mensajes`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=5;

--
-- AUTO_INCREMENT de la tabla `notificaciones`
--
ALTER TABLE `notificaciones`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=17;

--
-- AUTO_INCREMENT de la tabla `opiniones`
--
ALTER TABLE `opiniones`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `servicios`
--
ALTER TABLE `servicios`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=7;

--
-- AUTO_INCREMENT de la tabla `usuarios`
--
ALTER TABLE `usuarios`
  MODIFY `id` int(10) UNSIGNED NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=6;

--
-- Restricciones para tablas volcadas
--

--
-- Filtros para la tabla `abogados`
--
ALTER TABLE `abogados`
  ADD CONSTRAINT `fk_abogado_usuario` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE SET NULL ON UPDATE CASCADE;

--
-- Filtros para la tabla `casos`
--
ALTER TABLE `casos`
  ADD CONSTRAINT `fk_caso_abogado` FOREIGN KEY (`abogado_id`) REFERENCES `abogados` (`id`) ON DELETE SET NULL,
  ADD CONSTRAINT `fk_caso_cliente` FOREIGN KEY (`cliente_id`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_caso_servicio` FOREIGN KEY (`servicio_id`) REFERENCES `servicios` (`id`) ON DELETE SET NULL;

--
-- Filtros para la tabla `caso_documentos`
--
ALTER TABLE `caso_documentos`
  ADD CONSTRAINT `fk_doc_caso` FOREIGN KEY (`caso_id`) REFERENCES `casos` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_doc_usuario` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Filtros para la tabla `caso_seguimiento`
--
ALTER TABLE `caso_seguimiento`
  ADD CONSTRAINT `fk_seg_caso` FOREIGN KEY (`caso_id`) REFERENCES `casos` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_seg_usuario` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `consultas`
--
ALTER TABLE `consultas`
  ADD CONSTRAINT `fk_consulta_abogado` FOREIGN KEY (`abogado_id`) REFERENCES `abogados` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_consulta_servicio` FOREIGN KEY (`servicio_id`) REFERENCES `servicios` (`id`) ON DELETE SET NULL ON UPDATE CASCADE;

--
-- Filtros para la tabla `mensajes`
--
ALTER TABLE `mensajes`
  ADD CONSTRAINT `fk_msg_autor` FOREIGN KEY (`autor_id`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `fk_msg_caso` FOREIGN KEY (`caso_id`) REFERENCES `casos` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `notificaciones`
--
ALTER TABLE `notificaciones`
  ADD CONSTRAINT `fk_notif_usuario` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE ON UPDATE CASCADE;

--
-- Filtros para la tabla `opiniones`
--
ALTER TABLE `opiniones`
  ADD CONSTRAINT `fk_opinion_abogado` FOREIGN KEY (`abogado_id`) REFERENCES `abogados` (`id`) ON DELETE SET NULL ON UPDATE CASCADE,
  ADD CONSTRAINT `fk_opinion_usuario` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE ON UPDATE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
