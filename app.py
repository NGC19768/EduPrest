from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, abort, flash
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "eduprest-dev-secret-key-cambiar-en-produccion"

# Catalogos oficiales del SRS (Seccion 5.1)
CATEGORIAS_VALIDAS = ["proyector", "cable", "laptop", "audio"]
ESTADOS_RECURSO_VALIDOS = ["disponible", "prestado", "en mantenimiento", "extraviado"]

# Datos de prueba simulando MySQL (RN-01: contraseñas almacenadas con hash seguro)
USUARIOS_MOCK = [
    {
        "idUsuario": 1,
        "nombreCompleto": "Jesus Julian Ramos Guzman",
        "correoInstitucional": "zs23002526@estudiantes.uv.mx",
        "matricula": "S23002526",
        "passwordHash": generate_password_hash("solicitante123"),
        "rol": "solicitante",
        "estado": "activo",
    },
    {
        "idUsuario": 2,
        "nombreCompleto": "Alvaro de Jesus Hernandez Ramirez",
        "correoInstitucional": "zs23002540@estudiantes.uv.mx",
        "matricula": "S23002540",
        "passwordHash": generate_password_hash("mora123"),
        "rol": "solicitante",
        "estado": "suspendido",
    },
    {
        "idUsuario": 3,
        "nombreCompleto": "Evelyn Damian Garcia",
        "correoInstitucional": "admin@eduprest.edu.mx",
        "matricula": None,
        "passwordHash": generate_password_hash("admin123"),
        "rol": "administrador",
        "estado": "activo",
    },
]

RECURSOS_MOCK = [
    {
        "idRecurso": 1,
        "codigoInventario": "PRY-001",
        "categoria": "proyector",
        "marca": "Epson",
        "modelo": "EB-S41",
        "descripcion": "3300 lúmenes, resolución SVGA. Incluye control remoto, cable de corriente y maletín.",
        "estado": "disponible",
    },
    {
        "idRecurso": 2,
        "codigoInventario": "PRY-002",
        "categoria": "proyector",
        "marca": "BenQ",
        "modelo": "MS550",
        "descripcion": "3600 lúmenes, entrada HDMI/VGA. Incluye cable de poder y funda protectora.",
        "estado": "prestado",
    },
    {
        "idRecurso": 3,
        "codigoInventario": "LAP-001",
        "categoria": "laptop",
        "marca": "Dell",
        "modelo": "Latitude 3420",
        "descripcion": "Intel Core i5, 16 GB RAM, 512 GB SSD, pantalla 14 pulgadas. Incluye cargador original.",
        "estado": "disponible",
    },
    {
        "idRecurso": 4,
        "codigoInventario": "LAP-002",
        "categoria": "laptop",
        "marca": "HP",
        "modelo": "ProBook 450 G8",
        "descripcion": "Intel Core i5, 8 GB RAM, 256 GB SSD, pantalla 15.6 pulgadas. Incluye cargador y mouse óptico.",
        "estado": "en mantenimiento",
    },
    {
        "idRecurso": 5,
        "codigoInventario": "CBL-001",
        "categoria": "cable",
        "marca": "Steren",
        "modelo": "HDMI 3m 4K",
        "descripcion": "Cable HDMI macho-macho de 3 metros con conectores chapados en oro, soporte 4K.",
        "estado": "disponible",
    },
    {
        "idRecurso": 6,
        "codigoInventario": "CBL-002",
        "categoria": "cable",
        "marca": "UGREEN",
        "modelo": "Adaptador USB-C a HDMI",
        "descripcion": "Adaptador multipuerto USB-C a HDMI 4K con puerto USB 3.0 adicional.",
        "estado": "extraviado",
    },
    {
        "idRecurso": 7,
        "codigoInventario": "AUD-001",
        "categoria": "audio",
        "marca": "Logitech",
        "modelo": "Z207 Bocinas",
        "descripcion": "Par de bocinas estéreo Bluetooth y entrada auxiliar 3.5 mm. Incluye eliminador de corriente.",
        "estado": "disponible",
    },
    {
        "idRecurso": 8,
        "codigoInventario": "AUD-002",
        "categoria": "audio",
        "marca": "Shure",
        "modelo": "Micrófono SM58",
        "descripcion": "Micrófono vocal dinámico cardioide. Incluye cable XLR de 5 m y clip para pedestal.",
        "estado": "prestado",
    },
]

_ahora = datetime.now().replace(second=0, microsecond=0)

PRESTAMOS_MOCK = [
    {
        "idPrestamo": 1,
        "folio": "EDP-2026-0001",
        "idSolicitante": 1,
        "idAdministrador": 3,
        "idRecurso": 2,
        "fechaHoraSalida": _ahora - timedelta(hours=1),
        "fechaHoraLimite": _ahora + timedelta(hours=4),
        "fechaHoraDevolucion": None,
        "estado": "activo",
        "observacionesRecepcion": "",
    },
    {
        "idPrestamo": 2,
        "folio": "EDP-2026-0002",
        "idSolicitante": 2,
        "idAdministrador": 3,
        "idRecurso": 8,
        "fechaHoraSalida": _ahora - timedelta(days=1, hours=2),
        "fechaHoraLimite": _ahora - timedelta(hours=3),
        "fechaHoraDevolucion": None,
        "estado": "activo",
        "observacionesRecepcion": "",
    },
    {
        "idPrestamo": 3,
        "folio": "EDP-2026-0000",
        "idSolicitante": 1,
        "idAdministrador": 3,
        "idRecurso": 3,
        "fechaHoraSalida": _ahora - timedelta(days=3, hours=4),
        "fechaHoraLimite": _ahora - timedelta(days=3),
        "fechaHoraDevolucion": _ahora - timedelta(days=3, minutes=15),
        "estado": "devuelto",
        "observacionesRecepcion": "Entregada en buen estado con cargador.",
    },
]

INCIDENCIAS_MOCK = [
    {
        "idIncidencia": 1,
        "idPrestamo": 3,
        "idUsuario": 1,
        "tipo": "mora",
        "descripcion": "Retraso menor resuelto en periodo anterior.",
        "fechaRegistro": _ahora - timedelta(days=10),
        "estadoSancion": "resuelta",
    }
]


# Helpers de busqueda y reglas de negocio
def obtener_usuario(id_usuario):
    return next((u for u in USUARIOS_MOCK if u["idUsuario"] == id_usuario), None)


def obtener_recurso(id_recurso):
    return next((r for r in RECURSOS_MOCK if r["idRecurso"] == id_recurso), None)


def obtener_prestamo(id_prestamo):
    return next((p for p in PRESTAMOS_MOCK if p["idPrestamo"] == id_prestamo), None)


def enriquecer_prestamo(p):
    return {
        **p,
        "solicitante": obtener_usuario(p["idSolicitante"]),
        "recurso": obtener_recurso(p["idRecurso"]),
    }


def enriquecer_incidencia(inc):
    p = obtener_prestamo(inc["idPrestamo"])
    return {
        **inc,
        "solicitante": obtener_usuario(inc["idUsuario"]),
        "folio_prestamo": p["folio"] if p else "N/A",
    }


# RF-08 / RN-02: Evaluacion automatica de vencimientos frente a la hora del servidor
def verificar_vencimientos():
    ahora = datetime.now()
    for p in PRESTAMOS_MOCK:
        if p["estado"] == "activo" and p["fechaHoraLimite"] < ahora:
            p["estado"] = "vencido"
            usuario = obtener_usuario(p["idSolicitante"])
            if usuario:
                usuario["estado"] = "suspendido"
            ya_existe_mora = any(
                inc["idPrestamo"] == p["idPrestamo"] and inc["tipo"] == "mora" and inc["estadoSancion"] == "pendiente"
                for inc in INCIDENCIAS_MOCK
            )
            if not ya_existe_mora:
                nuevo_id = max((i["idIncidencia"] for i in INCIDENCIAS_MOCK), default=0) + 1
                INCIDENCIAS_MOCK.append({
                    "idIncidencia": nuevo_id,
                    "idPrestamo": p["idPrestamo"],
                    "idUsuario": p["idSolicitante"],
                    "tipo": "mora",
                    "descripcion": f"Entrega vencida para el folio {p['folio']} (límite superado).",
                    "fechaRegistro": ahora,
                    "estadoSancion": "pendiente",
                })


# RN-02 / CU-10: Reactivar cuenta solo con 0 prestamos vencidos y 0 sanciones pendientes
def evaluar_reactivacion_usuario(id_usuario):
    usuario = obtener_usuario(id_usuario)
    if not usuario:
        return
    tiene_vencidos = any(
        p["idSolicitante"] == id_usuario and p["estado"] == "vencido"
        for p in PRESTAMOS_MOCK
    )
    tiene_pendientes = any(
        inc["idUsuario"] == id_usuario and inc["estadoSancion"] == "pendiente"
        for inc in INCIDENCIAS_MOCK
    )
    if not tiene_vencidos and not tiene_pendientes:
        usuario["estado"] = "activo"


def sincronizar_sesion():
    if "usuario_id" in session:
        u = obtener_usuario(session["usuario_id"])
        if u:
            session["usuario_estado"] = u["estado"]


def login_requerido(rol_permitido=None):
    def decorador(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if "usuario_id" not in session:
                return redirect(url_for("login"))
            if rol_permitido and session.get("usuario_rol") != rol_permitido:
                abort(403)
            verificar_vencimientos()
            sincronizar_sesion()
            return func(*args, **kwargs)
        return wrapper
    return decorador


# -------------------- RUTAS DE AUTENTICACION (UI-01) --------------------
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    verificar_vencimientos()
    if "usuario_id" in session:
        if session.get("usuario_rol") == "administrador":
            return redirect(url_for("admin_prestamos"))
        return redirect(url_for("catalogo"))

    error = None
    credencial = ""

    if request.method == "POST":
        credencial = request.form.get("credencial", "").strip()
        password = request.form.get("password", "")

        if not credencial or not password:
            error = "Credenciales incorrectas o usuario no registrado"
        else:
            usuario_encontrado = next(
                (
                    u for u in USUARIOS_MOCK
                    if u["correoInstitucional"].lower() == credencial.lower()
                    or (u["matricula"] and u["matricula"].lower() == credencial.lower())
                ),
                None,
            )

            if usuario_encontrado and check_password_hash(usuario_encontrado["passwordHash"], password):
                session["usuario_id"] = usuario_encontrado["idUsuario"]
                session["usuario_nombre"] = usuario_encontrado["nombreCompleto"]
                session["usuario_rol"] = usuario_encontrado["rol"]
                session["usuario_estado"] = usuario_encontrado["estado"]

                if usuario_encontrado["rol"] == "administrador":
                    return redirect(url_for("admin_prestamos"))
                return redirect(url_for("catalogo"))
            else:
                error = "Credenciales incorrectas o usuario no registrado"

    return render_template("login.html", error=error, credencial=credencial)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# -------------------- RUTAS DEL SOLICITANTE (UI-02, UI-03, UI-04) --------------------
@app.route("/catalogo", methods=["GET"])
@login_requerido(rol_permitido="solicitante")
def catalogo():
    filtro_categoria = request.args.get("categoria", "").strip().lower()
    filtro_solo_disponibles = request.args.get("solo_disponibles") == "1"

    resultados = RECURSOS_MOCK
    if filtro_categoria in CATEGORIAS_VALIDAS:
        resultados = [r for r in resultados if r["categoria"] == filtro_categoria]
    else:
        filtro_categoria = ""

    if filtro_solo_disponibles:
        resultados = [r for r in resultados if r["estado"] == "disponible"]

    return render_template(
        "catalogo.html",
        active_page="catalogo",
        recursos=resultados,
        categorias=CATEGORIAS_VALIDAS,
        filtro_categoria=filtro_categoria,
        filtro_solo_disponibles=filtro_solo_disponibles,
    )


@app.route("/mis-prestamos", methods=["GET"])
@login_requerido(rol_permitido="solicitante")
def mis_prestamos():
    uid = session["usuario_id"]
    prestamos_usuario = [
        enriquecer_prestamo(p)
        for p in PRESTAMOS_MOCK
        if p["idSolicitante"] == uid and p["estado"] in ("activo", "vencido")
    ]
    return render_template(
        "mis_prestamos.html",
        active_page="prestamos",
        prestamos=prestamos_usuario,
    )


@app.route("/avisos-sanciones", methods=["GET"])
@login_requerido(rol_permitido="solicitante")
def avisos_sanciones():
    uid = session["usuario_id"]
    usuario = obtener_usuario(uid)
    incidencias = [
        enriquecer_incidencia(i)
        for i in INCIDENCIAS_MOCK
        if i["idUsuario"] == uid
    ]
    incidencias.sort(key=lambda x: x["fechaRegistro"], reverse=True)
    pendientes_count = sum(1 for i in incidencias if i["estadoSancion"] == "pendiente")
    prestamos_vencidos = [
        enriquecer_prestamo(p)
        for p in PRESTAMOS_MOCK
        if p["idSolicitante"] == uid and p["estado"] == "vencido"
    ]
    return render_template(
        "avisos_sanciones.html",
        active_page="avisos",
        usuario=usuario,
        incidencias=incidencias,
        pendientes_count=pendientes_count,
        prestamos_vencidos=prestamos_vencidos,
    )


# -------------------- RUTAS DEL ADMINISTRADOR (UI-05 a UI-09) --------------------
@app.route("/admin/prestamos", methods=["GET"])
@login_requerido(rol_permitido="administrador")
def admin_prestamos():
    en_curso = [
        enriquecer_prestamo(p)
        for p in PRESTAMOS_MOCK
        if p["estado"] in ("activo", "vencido")
    ]
    en_curso.sort(key=lambda x: (0 if x["estado"] == "vencido" else 1, x["fechaHoraLimite"]))

    kpis = {
        "activos": sum(1 for p in PRESTAMOS_MOCK if p["estado"] == "activo"),
        "vencidos": sum(1 for p in PRESTAMOS_MOCK if p["estado"] == "vencido"),
        "disponibles": sum(1 for r in RECURSOS_MOCK if r["estado"] == "disponible"),
    }

    incidencias_pendientes = [
        enriquecer_incidencia(i)
        for i in INCIDENCIAS_MOCK
        if i["estadoSancion"] == "pendiente"
    ]

    return render_template(
        "admin_prestamos.html",
        active_page="admin_prestamos",
        prestamos=en_curso,
        kpis=kpis,
        incidencias_pendientes=incidencias_pendientes,
    )


@app.route("/admin/incidencias/<int:id_incidencia>/resolver", methods=["POST"])
@login_requerido(rol_permitido="administrador")
def admin_resolver_incidencia(id_incidencia):
    inc = next((i for i in INCIDENCIAS_MOCK if i["idIncidencia"] == id_incidencia), None)
    if not inc:
        abort(404)
    inc["estadoSancion"] = "resuelta"
    evaluar_reactivacion_usuario(inc["idUsuario"])
    usuario = obtener_usuario(inc["idUsuario"])
    if usuario and usuario["estado"] == "activo":
        flash(f"Incidencia resuelta. La cuenta de {usuario['nombreCompleto']} fue reactivada a Activo.", "success")
    else:
        flash("Incidencia resuelta. La cuenta permanece suspendida porque aún tiene otros adeudos o vencimientos pendientes.", "warning")
    return redirect(url_for("admin_prestamos"))


@app.route("/admin/prestamos/nuevo", methods=["GET", "POST"])
@login_requerido(rol_permitido="administrador")
def admin_nuevo_prestamo():
    credencial = ""
    solicitante = None
    activos_count = 0
    elegible = False
    motivo_bloqueo = ""
    error = None
    exito_folio = None

    recursos_disponibles = [r for r in RECURSOS_MOCK if r["estado"] == "disponible"]
    fecha_limite_sugerida = (datetime.now() + timedelta(hours=4)).strftime("%Y-%m-%dT%H:%M")

    if request.method == "POST":
        accion = request.form.get("accion", "")
        credencial = request.form.get("credencial", "").strip()

        solicitante = next(
            (
                u for u in USUARIOS_MOCK
                if u["rol"] == "solicitante"
                and (
                    u["correoInstitucional"].lower() == credencial.lower()
                    or (u["matricula"] and u["matricula"].lower() == credencial.lower())
                )
            ),
            None,
        )

        if not solicitante:
            error = "No se encontró ningún solicitante registrado con esa matrícula o correo."
        else:
            activos_count = sum(
                1 for p in PRESTAMOS_MOCK
                if p["idSolicitante"] == solicitante["idUsuario"] and p["estado"] in ("activo", "vencido")
            )
            tiene_pendientes = any(
                inc["idUsuario"] == solicitante["idUsuario"] and inc["estadoSancion"] == "pendiente"
                for inc in INCIDENCIAS_MOCK
            )

            if solicitante["estado"] == "suspendido" or tiene_pendientes:
                elegible = False
                motivo_bloqueo = "Préstamo bloqueado: el solicitante tiene la cuenta suspendida o incidencias pendientes (RN-02)."
            elif activos_count >= 2:
                elegible = False
                motivo_bloqueo = "Préstamo bloqueado: el solicitante alcanzó el límite máximo de 2 préstamos activos simultáneos (RN-04)."
            else:
                elegible = True

            if accion == "registrar" and elegible:
                id_recurso_str = request.form.get("id_recurso", "")
                fecha_limite_str = request.form.get("fecha_limite", "")
                fecha_limite_sugerida = fecha_limite_str

                recurso = obtener_recurso(int(id_recurso_str)) if id_recurso_str.isdigit() else None
                try:
                    fecha_limite_dt = datetime.strptime(fecha_limite_str, "%Y-%m-%dT%H:%M")
                except ValueError:
                    fecha_limite_dt = None

                if not recurso or recurso["estado"] != "disponible":
                    error = "El recurso seleccionado no está disponible para préstamo (RN-03)."
                elif not fecha_limite_dt or fecha_limite_dt <= datetime.now():
                    error = "La fecha y hora límite debe ser mayor a la hora actual."
                else:
                    nuevo_id = max((p["idPrestamo"] for p in PRESTAMOS_MOCK), default=0) + 1
                    folio = f"EDP-{datetime.now().year}-{nuevo_id:04d}"
                    PRESTAMOS_MOCK.append({
                        "idPrestamo": nuevo_id,
                        "folio": folio,
                        "idSolicitante": solicitante["idUsuario"],
                        "idAdministrador": session["usuario_id"],
                        "idRecurso": recurso["idRecurso"],
                        "fechaHoraSalida": datetime.now(),
                        "fechaHoraLimite": fecha_limite_dt,
                        "fechaHoraDevolucion": None,
                        "estado": "activo",
                        "observacionesRecepcion": "",
                    })
                    recurso["estado"] = "prestado"
                    exito_folio = folio
                    solicitante = None
                    credencial = ""
                    recursos_disponibles = [r for r in RECURSOS_MOCK if r["estado"] == "disponible"]

    return render_template(
        "admin_nuevo_prestamo.html",
        active_page="admin_prestamos",
        credencial=credencial,
        solicitante=solicitante,
        activos_count=activos_count,
        elegible=elegible,
        motivo_bloqueo=motivo_bloqueo,
        recursos_disponibles=recursos_disponibles,
        fecha_limite_sugerida=fecha_limite_sugerida,
        error=error,
        exito_folio=exito_folio,
    )


@app.route("/admin/prestamos/<int:id_prestamo>/devolucion", methods=["GET", "POST"])
@login_requerido(rol_permitido="administrador")
def admin_devolucion(id_prestamo):
    prestamo = obtener_prestamo(id_prestamo)
    if not prestamo or prestamo["estado"] not in ("activo", "vencido"):
        abort(404)

    solicitante = obtener_usuario(prestamo["idSolicitante"])
    recurso = obtener_recurso(prestamo["idRecurso"])
    error = None
    dictamen_sel = "buen_estado"
    observaciones = ""

    if request.method == "POST":
        dictamen_sel = request.form.get("dictamen", "buen_estado")
        observaciones = request.form.get("observaciones", "").strip()

        if dictamen_sel in ("dano_fisico", "extravio") and not observaciones:
            error = "El campo de observaciones es obligatorio cuando se reporta daño físico o extravío."
        else:
            ahora = datetime.now()
            prestamo["fechaHoraDevolucion"] = ahora
            prestamo["observacionesRecepcion"] = observaciones

            if dictamen_sel == "buen_estado":
                prestamo["estado"] = "devuelto"
                recurso["estado"] = "disponible"
                evaluar_reactivacion_usuario(solicitante["idUsuario"])
            elif dictamen_sel == "dano_fisico":
                prestamo["estado"] = "devuelto"
                recurso["estado"] = "en mantenimiento"
                solicitante["estado"] = "suspendido"
                nuevo_id = max((i["idIncidencia"] for i in INCIDENCIAS_MOCK), default=0) + 1
                INCIDENCIAS_MOCK.append({
                    "idIncidencia": nuevo_id,
                    "idPrestamo": prestamo["idPrestamo"],
                    "idUsuario": solicitante["idUsuario"],
                    "tipo": "daño físico",
                    "descripcion": observaciones,
                    "fechaRegistro": ahora,
                    "estadoSancion": "pendiente",
                })
            elif dictamen_sel == "extravio":
                prestamo["estado"] = "cerrado por extravío"
                recurso["estado"] = "extraviado"
                solicitante["estado"] = "suspendido"
                nuevo_id = max((i["idIncidencia"] for i in INCIDENCIAS_MOCK), default=0) + 1
                INCIDENCIAS_MOCK.append({
                    "idIncidencia": nuevo_id,
                    "idPrestamo": prestamo["idPrestamo"],
                    "idUsuario": solicitante["idUsuario"],
                    "tipo": "extravío",
                    "descripcion": observaciones,
                    "fechaRegistro": ahora,
                    "estadoSancion": "pendiente",
                })

            flash("Devolución registrada. Estado de recurso y cuenta actualizados.", "success")
            return redirect(url_for("admin_prestamos"))

    return render_template(
        "admin_devolucion.html",
        active_page="admin_prestamos",
        prestamo=prestamo,
        solicitante=solicitante,
        recurso=recurso,
        error=error,
        dictamen_sel=dictamen_sel,
        observaciones=observaciones,
    )


@app.route("/admin/catalogo", methods=["GET"])
@login_requerido(rol_permitido="administrador")
def admin_catalogo():
    busqueda = request.args.get("q", "").strip().lower()
    recursos = RECURSOS_MOCK
    if busqueda:
        recursos = [
            r for r in RECURSOS_MOCK
            if busqueda in r["codigoInventario"].lower()
            or busqueda in r["categoria"].lower()
            or busqueda in r["marca"].lower()
            or busqueda in r["modelo"].lower()
            or busqueda in r["descripcion"].lower()
        ]
    return render_template(
        "admin_catalogo.html",
        active_page="admin_catalogo",
        recursos=recursos,
        categorias=CATEGORIAS_VALIDAS,
        estados_validos=ESTADOS_RECURSO_VALIDOS,
        busqueda=request.args.get("q", "").strip(),
    )


@app.route("/admin/catalogo/guardar", methods=["POST"])
@login_requerido(rol_permitido="administrador")
def admin_guardar_recurso():
    id_str = request.form.get("id_recurso", "").strip()
    codigo = request.form.get("codigoInventario", "").strip().upper()
    categoria = request.form.get("categoria", "").strip().lower()
    marca = request.form.get("marca", "").strip()
    modelo = request.form.get("modelo", "").strip()
    descripcion = request.form.get("descripcion", "").strip()
    estado = request.form.get("estado", "disponible").strip().lower()

    if not all([codigo, categoria in CATEGORIAS_VALIDAS, marca, modelo, descripcion, estado in ESTADOS_RECURSO_VALIDOS]):
        flash("Verifica que todos los campos del recurso estén completos y sean válidos.", "danger")
        return redirect(url_for("admin_catalogo"))

    id_actual = int(id_str) if id_str.isdigit() else None
    duplicado = any(
        r["codigoInventario"].upper() == codigo and r["idRecurso"] != id_actual
        for r in RECURSOS_MOCK
    )
    if duplicado:
        flash("El código interno de inventario ya existe", "danger")
        return redirect(url_for("admin_catalogo"))

    if id_actual:
        recurso = obtener_recurso(id_actual)
        if recurso:
            recurso.update({
                "codigoInventario": codigo,
                "categoria": categoria,
                "marca": marca,
                "modelo": modelo,
                "descripcion": descripcion,
                "estado": estado,
            })
            flash(f"Recurso {codigo} actualizado correctamente.", "success")
    else:
        nuevo_id = max((r["idRecurso"] for r in RECURSOS_MOCK), default=0) + 1
        RECURSOS_MOCK.append({
            "idRecurso": nuevo_id,
            "codigoInventario": codigo,
            "categoria": categoria,
            "marca": marca,
            "modelo": modelo,
            "descripcion": descripcion,
            "estado": estado,
        })
        flash(f"Recurso {codigo} agregado al catálogo correctamente.", "success")

    return redirect(url_for("admin_catalogo"))


@app.route("/admin/catalogo/<int:id_recurso>/estado", methods=["POST"])
@login_requerido(rol_permitido="administrador")
def admin_cambiar_estado_recurso(id_recurso):
    recurso = obtener_recurso(id_recurso)
    nuevo_estado = request.form.get("estado", "").strip().lower()
    if recurso and nuevo_estado in ESTADOS_RECURSO_VALIDOS and recurso["estado"] != "prestado":
        recurso["estado"] = nuevo_estado
        flash(f"Estado de {recurso['codigoInventario']} actualizado a {nuevo_estado}.", "success")
    return redirect(url_for("admin_catalogo"))


@app.route("/admin/reportes", methods=["GET"])
@login_requerido(rol_permitido="administrador")
def admin_reportes():
    fecha_inicio = request.args.get("fecha_inicio", "").strip()
    fecha_fin = request.args.get("fecha_fin", "").strip()
    tipo = request.args.get("tipo", "uso").strip().lower()

    consultado = bool(fecha_inicio or fecha_fin)
    error = None
    resultados = []
    totales = {"total": 0, "devueltos": 0, "otros": 0, "pendientes": 0, "resueltas": 0}

    if consultado:
        try:
            f_ini = datetime.strptime(fecha_inicio, "%Y-%m-%d").date()
            f_fin = datetime.strptime(fecha_fin, "%Y-%m-%d").date()
            if f_ini > f_fin:
                error = "La fecha inicial no puede ser mayor que la fecha final"
            else:
                if tipo == "uso":
                    resultados = [
                        enriquecer_prestamo(p)
                        for p in PRESTAMOS_MOCK
                        if f_ini <= p["fechaHoraSalida"].date() <= f_fin
                    ]
                    totales["total"] = len(resultados)
                    totales["devueltos"] = sum(1 for r in resultados if r["estado"] == "devuelto")
                    totales["otros"] = totales["total"] - totales["devueltos"]
                else:
                    resultados = [
                        enriquecer_incidencia(i)
                        for i in INCIDENCIAS_MOCK
                        if f_ini <= i["fechaRegistro"].date() <= f_fin
                    ]
                    totales["total"] = len(resultados)
                    totales["pendientes"] = sum(1 for i in resultados if i["estadoSancion"] == "pendiente")
                    totales["resueltas"] = sum(1 for i in resultados if i["estadoSancion"] == "resuelta")
        except ValueError:
            error = "Formato de fecha inválido."

    return render_template(
        "admin_reportes.html",
        active_page="admin_reportes",
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        tipo=tipo,
        consultado=consultado,
        error=error,
        resultados=resultados,
        totales=totales,
    )


if __name__ == "__main__":
    app.run(debug=True)
