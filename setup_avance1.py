from pathlib import Path

FILES = {
    "requirements.txt": """Flask>=3.0.0
Werkzeug>=3.0.0
""",

    "static/css/styles.css": """:root {
    --eduprest-navy: #102341;
    --eduprest-navy-hover: #1b365d;
    --eduprest-bg: #eef2f6;
}

body {
    background-color: var(--eduprest-bg);
    min-height: 100vh;
    overflow-x: hidden;
}

.bg-eduprest {
    background-color: var(--eduprest-navy) !important;
}

.btn-eduprest {
    background-color: var(--eduprest-navy);
    border-color: var(--eduprest-navy);
    color: #ffffff;
}

.btn-eduprest:hover {
    background-color: var(--eduprest-navy-hover);
    border-color: var(--eduprest-navy-hover);
    color: #ffffff;
}

.navbar-eduprest .nav-link {
    color: rgba(255, 255, 255, 0.85);
    border-radius: 0.375rem;
    padding: 0.45rem 0.85rem;
}

.navbar-eduprest .nav-link:hover,
.navbar-eduprest .nav-link.active {
    color: #ffffff;
    background-color: rgba(255, 255, 255, 0.14);
}

.sidebar-admin {
    width: 240px;
    min-height: 100vh;
    background-color: var(--eduprest-navy);
}

.sidebar-admin .nav-link {
    color: rgba(255, 255, 255, 0.85);
    border-radius: 0.375rem;
    padding: 0.6rem 0.9rem;
}

.sidebar-admin .nav-link:hover,
.sidebar-admin .nav-link.active {
    color: #ffffff;
    background-color: rgba(255, 255, 255, 0.14);
}

.login-card {
    max-width: 420px;
    width: 100%;
    border: none;
    border-radius: 0.75rem;
}
""",

    "templates/base_solicitante.html": """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}EduPrest{% endblock %}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
    <link href="{{ url_for('static', filename='css/styles.css') }}" rel="stylesheet">
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-eduprest navbar-eduprest shadow-sm">
        <div class="container">
            <a class="navbar-brand fw-bold fs-4" href="{{ url_for('catalogo') }}">EduPrest</a>
            <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navSolicitante"
                    aria-controls="navSolicitante" aria-expanded="false" aria-label="Mostrar menú">
                <span class="navbar-toggler-icon"></span>
            </button>
            <div class="collapse navbar-collapse" id="navSolicitante">
                <ul class="navbar-nav ms-auto align-items-lg-center gap-lg-1 mt-2 mt-lg-0">
                    <li class="nav-item">
                        <a class="nav-link {% if active_page == 'catalogo' %}active{% endif %}"
                           href="{{ url_for('catalogo') }}">Catálogo</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link {% if active_page == 'prestamos' %}active{% endif %}"
                           href="{{ url_for('mis_prestamos') }}">Mis Préstamos</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link {% if active_page == 'avisos' %}active{% endif %}"
                           href="{{ url_for('avisos_sanciones') }}">Avisos y Sanciones</a>
                    </li>
                    <li class="nav-item ms-lg-2">
                        <a class="nav-link text-warning-emphasis text-white-50"
                           href="{{ url_for('logout') }}">Cerrar sesión</a>
                    </li>
                </ul>
            </div>
        </div>
    </nav>

    <main class="container py-4">
        {% if session.get('usuario_estado') == 'suspendido' %}
        <div class="alert alert-danger border-start border-danger border-4 shadow-sm mb-4" role="alert">
            <div class="d-flex flex-column flex-sm-row justify-content-between align-items-sm-center gap-2">
                <div>
                    <span class="badge text-bg-danger mb-1">Estado de cuenta: Suspendido</span>
                    <p class="mb-0 fw-medium">Tu cuenta se encuentra suspendida por adeudo o incidencia pendiente</p>
                </div>
                <a href="{{ url_for('avisos_sanciones') }}" class="btn btn-sm btn-outline-danger text-nowrap">
                    Ver detalle
                </a>
            </div>
        </div>
        {% endif %}

        {% block content %}{% endblock %}
    </main>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
    {% block scripts %}{% endblock %}
</body>
</html>
""",

    "templates/base_admin.html": """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}EduPrest - Administración{% endblock %}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
    <link href="{{ url_for('static', filename='css/styles.css') }}" rel="stylesheet">
</head>
<body>
    <!-- Barra superior solo para móvil/tablet (RNF-05) -->
    <nav class="navbar navbar-dark bg-eduprest d-lg-none px-3">
        <a class="navbar-brand fw-bold" href="{{ url_for('admin_prestamos') }}">EduPrest</a>
        <button class="btn btn-outline-light btn-sm" type="button" data-bs-toggle="offcanvas"
                data-bs-target="#sidebarMobile" aria-controls="sidebarMobile">
            <i class="bi bi-list fs-5"></i>
        </button>
    </nav>

    <div class="d-flex">
        <!-- Sidebar fijo en escritorio -->
        <aside class="sidebar-admin d-none d-lg-flex flex-column p-3 text-white flex-shrink-0">
            <a href="{{ url_for('admin_prestamos') }}" class="text-white text-decoration-none fw-bold fs-4 mb-4 px-2">
                EduPrest
            </a>
            <ul class="nav nav-pills flex-column gap-1 mb-auto">
                <li class="nav-item">
                    <a href="{{ url_for('admin_prestamos') }}"
                       class="nav-link {% if active_page == 'admin_prestamos' %}active{% endif %}">
                        Préstamos
                    </a>
                </li>
                <li class="nav-item">
                    <a href="{{ url_for('admin_catalogo') }}"
                       class="nav-link {% if active_page == 'admin_catalogo' %}active{% endif %}">
                        Catálogo
                    </a>
                </li>
                <li class="nav-item">
                    <a href="{{ url_for('admin_reportes') }}"
                       class="nav-link {% if active_page == 'admin_reportes' %}active{% endif %}">
                        Reportes
                    </a>
                </li>
            </ul>
            <hr class="border-secondary">
            <a href="{{ url_for('logout') }}" class="nav-link text-white-50 px-2">Cerrar sesión</a>
        </aside>

        <!-- Sidebar Offcanvas para móvil -->
        <div class="offcanvas offcanvas-start bg-eduprest text-white d-lg-none" tabindex="-1" id="sidebarMobile">
            <div class="offcanvas-header">
                <h5 class="offcanvas-title fw-bold">EduPrest</h5>
                <button type="button" class="btn-close btn-close-white" data-bs-dismiss="offcanvas" aria-label="Cerrar"></button>
            </div>
            <div class="offcanvas-body d-flex flex-column">
                <ul class="nav nav-pills flex-column gap-1 mb-auto">
                    <li class="nav-item">
                        <a href="{{ url_for('admin_prestamos') }}" class="nav-link text-white">Préstamos</a>
                    </li>
                    <li class="nav-item">
                        <a href="{{ url_for('admin_catalogo') }}" class="nav-link text-white">Catálogo</a>
                    </li>
                    <li class="nav-item">
                        <a href="{{ url_for('admin_reportes') }}" class="nav-link text-white">Reportes</a>
                    </li>
                </ul>
                <hr class="border-secondary">
                <a href="{{ url_for('logout') }}" class="nav-link text-white-50">Cerrar sesión</a>
            </div>
        </div>

        <!-- Contenido principal -->
        <main class="flex-grow-1 p-3 p-md-4 min-w-0">
            {% block content %}{% endblock %}
        </main>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
    {% block scripts %}{% endblock %}
</body>
</html>
""",

    "templates/login.html": """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>EduPrest - Inicio de Sesión</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
    <link href="{{ url_for('static', filename='css/styles.css') }}" rel="stylesheet">
</head>
<body class="d-flex align-items-center justify-content-center p-3">
    <div class="card login-card shadow-sm p-4 p-sm-5 bg-white">
        <div class="text-center mb-4">
            <h1 class="fw-bold mb-1" style="color: var(--eduprest-navy);">EduPrest</h1>
            <p class="text-secondary mb-0">Inicio de Sesión</p>
        </div>

        {% if error %}
        <div class="alert alert-danger py-2 small" role="alert">
            <i class="bi bi-exclamation-circle-fill me-1"></i> {{ error }}
        </div>
        {% endif %}

        <form method="POST" action="{{ url_for('login') }}" novalidate>
            <div class="mb-3">
                <label for="credencial" class="visually-hidden">Matrícula o correo institucional</label>
                <input type="text"
                       class="form-control"
                       id="credencial"
                       name="credencial"
                       placeholder="Matrícula o correo institucional"
                       value="{{ credencial or '' }}"
                       required
                       autofocus>
            </div>

            <div class="mb-4">
                <label for="password" class="visually-hidden">Contraseña</label>
                <div class="input-group">
                    <input type="password"
                           class="form-control"
                           id="password"
                           name="password"
                           placeholder="Contraseña"
                           required>
                    <button class="btn btn-outline-secondary" type="button" id="togglePassword"
                            aria-label="Mostrar u ocultar contraseña">
                        <i class="bi bi-eye" id="toggleIcon"></i>
                    </button>
                </div>
            </div>

            <button type="submit" class="btn btn-eduprest w-100 py-2 fw-medium">
                Iniciar sesión
            </button>
        </form>
    </div>

    <script>
        const toggleBtn = document.getElementById('togglePassword');
        const passwordInput = document.getElementById('password');
        const toggleIcon = document.getElementById('toggleIcon');

        toggleBtn.addEventListener('click', () => {
            const isPassword = passwordInput.type === 'password';
            passwordInput.type = isPassword ? 'text' : 'password';
            toggleIcon.className = isPassword ? 'bi bi-eye-slash' : 'bi bi-eye';
        });
    </script>
</body>
</html>
""",

    "templates/catalogo.html": """{% extends "base_solicitante.html" %}

{% block title %}EduPrest - Catálogo de Recursos{% endblock %}

{% block content %}
<div class="d-flex flex-column flex-sm-row justify-content-between align-items-sm-center mb-4 gap-2">
    <div>
        <h2 class="h3 fw-semibold mb-0">Catálogo de Recursos</h2>
        <small class="text-secondary">Sesión activa: {{ session.get('usuario_nombre') }}</small>
    </div>
    <span class="badge text-bg-light border text-secondary align-self-start align-self-sm-center">
        {{ recursos|length }} recurso(s) mostrado(s)
    </span>
</div>

<!-- Barra de filtros (CU-02 / RF-02) -->
<div class="card border-0 shadow-sm mb-4">
    <div class="card-body">
        <form method="GET" action="{{ url_for('catalogo') }}" class="row g-3 align-items-center">
            <div class="col-12 col-md-5">
                <label for="categoria" class="visually-hidden">Categoría</label>
                <select name="categoria" id="categoria" class="form-select">
                    <option value="">Todas las categorías</option>
                    {% for cat in categorias %}
                    <option value="{{ cat }}" {% if filtro_categoria == cat %}selected{% endif %}>
                        {{ cat|capitalize }}
                    </option>
                    {% endfor %}
                </select>
            </div>

            <div class="col-12 col-md-4">
                <div class="form-check">
                    <input class="form-check-input"
                           type="checkbox"
                           value="1"
                           id="solo_disponibles"
                           name="solo_disponibles"
                           {% if filtro_solo_disponibles %}checked{% endif %}>
                    <label class="form-check-label" for="solo_disponibles">
                        Solo disponibles
                    </label>
                </div>
            </div>

            <div class="col-12 col-md-3 d-flex gap-2 justify-content-md-end">
                <button type="submit" class="btn btn-eduprest flex-grow-1 flex-md-grow-0 px-4">
                    Filtrar
                </button>
                {% if filtro_categoria or filtro_solo_disponibles %}
                <a href="{{ url_for('catalogo') }}" class="btn btn-outline-secondary">
                    Limpiar
                </a>
                {% endif %}
            </div>
        </form>
    </div>
</div>

<!-- Tabla de recursos -->
<div class="card border-0 shadow-sm">
    <div class="card-body p-0">
        {% if recursos %}
        <div class="table-responsive">
            <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                    <tr>
                        <th class="ps-3">Código</th>
                        <th>Categoría</th>
                        <th>Marca / Modelo</th>
                        <th class="pe-3">Estado</th>
                    </tr>
                </thead>
                <tbody>
                    {% for item in recursos %}
                    <tr>
                        <td class="ps-3 fw-medium text-nowrap">{{ item.codigoInventario }}</td>
                        <td>{{ item.categoria|capitalize }}</td>
                        <td>{{ item.marca }} {{ item.modelo }}</td>
                        <td class="pe-3 text-nowrap">
                            {% if item.estado == 'disponible' %}
                                <span class="badge rounded-pill text-bg-success">Disponible</span>
                            {% elif item.estado == 'prestado' %}
                                <span class="badge rounded-pill text-bg-warning text-dark">Prestado</span>
                            {% elif item.estado == 'en mantenimiento' %}
                                <span class="badge rounded-pill text-bg-secondary">En mantenimiento</span>
                            {% elif item.estado == 'extraviado' %}
                                <span class="badge rounded-pill text-bg-danger">Extraviado</span>
                            {% endif %}
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
        {% else %}
        <div class="text-center py-5 px-3">
            <i class="bi bi-search fs-2 text-secondary d-block mb-2"></i>
            <p class="text-secondary mb-0">No se encontraron recursos con los filtros seleccionados</p>
        </div>
        {% endif %}
    </div>
</div>
{% endblock %}
""",

    "templates/placeholder_solicitante.html": """{% extends "base_solicitante.html" %}
{% block title %}EduPrest - {{ titulo }}{% endblock %}
{% block content %}
<div class="card border-0 shadow-sm p-4">
    <h2 class="h4 mb-2">{{ titulo }}</h2>
    <p class="text-secondary mb-0">Vista en construcción (siguiente incremento del Sprint).</p>
</div>
{% endblock %}
""",

    "templates/placeholder_admin.html": """{% extends "base_admin.html" %}
{% block title %}EduPrest - {{ titulo }}{% endblock %}
{% block content %}
<div class="card border-0 shadow-sm p-4">
    <h2 class="h4 mb-2">{{ titulo }}</h2>
    <p class="text-secondary mb-0">Vista administrativa en construcción (siguiente incremento del Sprint).</p>
</div>
{% endblock %}
""",

    "app.py": """from functools import wraps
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
""",

    "docs/matriz_pruebas_eduprest.md": """# Matriz de Casos de Prueba y Trazabilidad - EduPrest

**Responsable QA:** Jesús Julián Ramos Guzmán (Programador 2)  
**Referencia:** SRS EduPrest v1.0 (Secciones 4, 6, 7, 8 y 9)

## 1. Casos de Prueba Funcionales (RF-01 a RF-09)

| ID | Requisito / RN | CU / Vista | Escenario de prueba | Pasos resumidos | Resultado esperado | Estado |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| CP-01 | RF-01, RN-01 | CU-01 / UI-01 | Login válido (Solicitante y Admin) | Ingresar matrícula/correo y contraseña válidos y pulsar "Iniciar sesión". | Crea sesión y redirige a UI-02 (Solicitante) o UI-05 (Administrador). | Listo para probar |
| CP-02 | RF-01, RN-01 | CU-01 / UI-01 | Login inválido | Ingresar contraseña incorrecta o usuario inexistente. | Muestra alerta roja: "Credenciales incorrectas o usuario no registrado" sin iniciar sesión. | Listo para probar |
| CP-03 | RF-02, RN-03 | CU-02 / UI-02 | Filtro de catálogo por categoría y disponibilidad | Seleccionar categoría (`proyector`, `cable`, `laptop` o `audio`) y marcar "Solo disponibles". | Muestra únicamente recursos coincidentes con código, categoría, marca/modelo y estado. | Listo para probar |
| CP-04 | RF-02 | CU-02 / UI-02 | Catálogo sin coincidencias | Aplicar una combinación de filtros sin resultados en BD. | Despliega: "No se encontraron recursos con los filtros seleccionados". | Listo para probar |
| CP-05 | RF-03, RN-02, RN-04 | CU-03 / UI-03 | Consulta de préstamos propios | Iniciar sesión como solicitante y abrir "Mis Préstamos". | Muestra solo préstamos del `idUsuario` autenticado; préstamos vencidos resaltados en rojo. | Pendiente |
| CP-06 | RF-04, RN-02 | CU-04 / UI-04 | Consulta de cuenta suspendida e incidencias | Iniciar sesión con usuario `suspendido` y abrir "Avisos y Sanciones". | Muestra banner rojo de suspensión y tabla de `IncidenciaSancion` (pendiente/resuelta). | Pendiente |
| CP-07 | RF-05, RN-03 | CU-05 / UI-08 | Alta/edición de recurso y código duplicado | Registrar recurso nuevo y luego intentar duplicar `codigoInventario`. | Guarda el nuevo recurso; rechaza el duplicado con "El código interno de inventario ya existe". | Pendiente |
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
""",
}

def main():
    base_dir = Path.cwd()
    for rel_path, content in FILES.items():
        file_path = base_dir / rel_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        print(f"[OK] Creado: {rel_path}")
    print("\nEstructura generada correctamente.")

if __name__ == "__main__":
    main()