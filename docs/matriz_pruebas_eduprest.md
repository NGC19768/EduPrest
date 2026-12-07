# Matriz de Casos de Prueba y Trazabilidad - EduPrest

**Responsable QA:** Jesús Julián Ramos Guzmán (Programador 2)  
**Referencia:** SRS EduPrest v1.0 ampliado (Secciones 4, 5, 6, 7, 8, 9 y 11)

## 1. Casos de Prueba Funcionales (RF-01 a RF-09)

| ID | Requisito / RN | CU / Vista | Escenario de prueba | Pasos resumidos | Resultado esperado | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| CP-01 | RF-01, RN-01 | CU-01 / UI-01 | Login válido (Solicitante y Admin) | Ingresar matrícula/correo y contraseña válidos y pulsar "Iniciar sesión". | Crea sesión y redirige a UI-02 (Solicitante) o UI-05 (Administrador). | Listo para probar |
| CP-02 | RF-01, RN-01 | CU-01 / UI-01 | Login inválido | Ingresar contraseña incorrecta o usuario inexistente. | Muestra alerta roja: "Credenciales incorrectas o usuario no registrado" sin iniciar sesión. | Listo para probar |
| CP-03 | RF-02, RN-03 | CU-02 / UI-02 | Filtro de catálogo por categoría y disponibilidad | Seleccionar categoría (`proyector`, `cable`, `laptop` o `audio`) y marcar "Solo disponibles". | Muestra únicamente recursos coincidentes con código, categoría, marca/modelo, descripción y estado. | Listo para probar |
| CP-04 | RF-02 | CU-02 / UI-02 | Catálogo sin coincidencias | Aplicar una combinación de filtros sin resultados en BD. | Despliega: "No se encontraron recursos con los filtros seleccionados". | Listo para probar |
| CP-05 | RF-03, RN-02, RN-04 | CU-03 / UI-03 | Consulta de préstamos propios | Iniciar sesión como solicitante y abrir "Mis Préstamos". | Muestra solo préstamos del `idUsuario` autenticado; préstamos vencidos resaltados en rojo. | Pendiente |
| CP-06 | RF-04, RN-02 | CU-04 / UI-04 | Consulta de cuenta suspendida e incidencias | Iniciar sesión con usuario `suspendido` y abrir "Avisos y Sanciones". | Muestra banner rojo de suspensión y tabla de `IncidenciaSancion` (pendiente/resuelta). | Pendiente |
| CP-07 | RF-05, RN-03 | CU-05 / UI-08 | Alta/edición de recurso (con descripción) y código duplicado | Registrar recurso nuevo incluyendo `descripcion` y luego intentar duplicar `codigoInventario`. | Guarda el nuevo recurso con su descripción; rechaza el duplicado con "El código interno de inventario ya existe". | Pendiente |
| CP-08 | RF-06, RN-02, RN-03, RN-04 | CU-06 / UI-06 | Registro de préstamo válido y bloqueos | Registrar salida a solicitante elegible; luego probar con usuario suspendido o con 2/2 activos. | Crea folio y cambia recurso a `prestado`; bloquea y deshabilita botón si no es elegible. | Pendiente |
| CP-09 | RF-07, RN-02, RN-03 | CU-07, CU-09 / UI-07 | Devolución (buen estado, daño físico y extravío) | Registrar los 3 dictámenes; probar daño/extravío sin `observacionesRecepcion`. | Exige observaciones en daño/extravío y actualiza `Prestamo`, `Recurso` e `IncidenciaSancion`. | Pendiente |
| CP-10 | RF-08, RN-02 | CU-10 / UI-04, UI-05 | Bloqueo automático por mora y reactivación | Vencer `fechaHoraLimite`; luego devolver y resolver última sanción pendiente. | Cambia a `vencido` y `suspendido`; reactiva a `activo` solo con 0 vencidos y 0 pendientes. | Pendiente |
| CP-11 | RF-09, RN-02 | CU-08 / UI-09 | Reportes por rango de fechas y validación | Generar reporte con rango válido; luego probar `fechaInicial > fechaFinal`. | Muestra registros del periodo y totales; en rango inválido muestra error sin consultar. | Pendiente |

## 2. Casos de Prueba No Funcionales (RNF-01 a RNF-05)

| ID | Requisito | Criterio medible | Método de verificación | Estado |
| :--- | :--- | :--- | :--- | :--- |
| CP-NF01 | RNF-01 (Seguridad) | 100 % contraseñas con hash seguro y HTTP 403/redirección si solicitante accede a `/admin/*`. | Inspección de BD y acceso directo a `/admin/prestamos` como solicitante. | Listo para probar |
| CP-NF02 | RNF-02 (Rendimiento) | 95 % de consultas de catálogo y ventanilla <= 2.0 s. | Medición en DevTools (pestaña Network). | Listo para probar |
| CP-NF03 | RNF-03 (Integridad) | `ROLLBACK` completo ante fallo intermedio en préstamo/devolución. | Prueba controlada de fallo en transacción SQL. | Pendiente |
| CP-NF04 | RNF-04 (Exactitud temporal) | Detección de mora con precisión <= 1 minuto respecto al reloj del servidor. | Registro de prueba con `fechaHoraLimite` vencida. | Pendiente |
| CP-NF05 | RNF-05 (Responsividad) | 0 desbordamiento horizontal de `360x800px` a `1920x1080px` en Chrome, Edge y Firefox. | Inspección en DevTools modo responsivo en los 3 navegadores. | Listo para probar |
