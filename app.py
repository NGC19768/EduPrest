from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, abort
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "eduprest-dev-secret-key-cambiar-en-produccion"

# Categorias oficiales del ENUM Recurso.categoria (SRS Seccion 5.1)
CATEGORIAS_VALIDAS = ["proyector", "cable", "laptop", "audio"]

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

# Inventario de prueba alineado al diagrama de clases (Recurso)
RECURSOS_MOCK = [
    {"idRecurso": 1, "codigoInventario": "PRY-001", "categoria": "proyector", "marca": "Epson", "modelo": "EB-S41", "estado": "disponible"},
    {"idRecurso": 2, "codigoInventario": "PRY-002", "categoria": "proyector", "marca": "BenQ", "modelo": "MS550", "estado": "prestado"},
    {"idRecurso": 3, "codigoInventario": "LAP-001", "categoria": "laptop", "marca": "Dell", "modelo": "Latitude 3420", "estado": "disponible"},
    {"idRecurso": 4, "codigoInventario": "LAP-002", "categoria": "laptop", "marca": "HP", "modelo": "ProBook 450 G8", "estado": "en mantenimiento"},
    {"idRecurso": 5, "codigoInventario": "CBL-001", "categoria": "cable", "marca": "Steren", "modelo": "HDMI 3m 4K", "estado": "disponible"},
    {"idRecurso": 6, "codigoInventario": "CBL-002", "categoria": "cable", "marca": "UGREEN", "modelo": "Adaptador USB-C a HDMI", "estado": "extraviado"},
    {"idRecurso": 7, "codigoInventario": "AUD-001", "categoria": "audio", "marca": "Logitech", "modelo": "Z207 Bocinas", "estado": "disponible"},
    {"idRecurso": 8, "codigoInventario": "AUD-002", "categoria": "audio", "marca": "Shure", "modelo": "Micrófono SM58", "estado": "prestado"},
]


def login_requerido(rol_permitido=None):
    def decorador(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if "usuario_id" not in session:
                return redirect(url_for("login"))
            if rol_permitido and session.get("usuario_rol") != rol_permitido:
                # RNF-01: intento de acceso a ruta de otro rol devuelve HTTP 403
                abort(403)
            return func(*args, **kwargs)
        return wrapper
    return decorador


@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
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


# CU-02 / RF-02: Consulta de catalogo de recursos (solo lectura)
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


# Rutas base para evitar 404 en la navegacion durante el Avance 1
@app.route("/mis-prestamos")
@login_requerido(rol_permitido="solicitante")
def mis_prestamos():
    return render_template("placeholder_solicitante.html", active_page="prestamos", titulo="Mis Préstamos Activos (UI-03)")


@app.route("/avisos-sanciones")
@login_requerido(rol_permitido="solicitante")
def avisos_sanciones():
    return render_template("placeholder_solicitante.html", active_page="avisos", titulo="Avisos y Sanciones (UI-04)")


@app.route("/admin/prestamos")
@login_requerido(rol_permitido="administrador")
def admin_prestamos():
    return render_template("placeholder_admin.html", active_page="admin_prestamos", titulo="Panel de Gestión de Préstamos (UI-05)")


@app.route("/admin/catalogo")
@login_requerido(rol_permitido="administrador")
def admin_catalogo():
    return render_template("placeholder_admin.html", active_page="admin_catalogo", titulo="Gestión de Catálogo de Recursos (UI-08)")


@app.route("/admin/reportes")
@login_requerido(rol_permitido="administrador")
def admin_reportes():
    return render_template("placeholder_admin.html", active_page="admin_reportes", titulo="Reportes de Uso y Morosidad (UI-09)")


if __name__ == "__main__":
    app.run(debug=True)
