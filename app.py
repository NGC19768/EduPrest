from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'clave_secreta_proyecto_eduprest'

db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'sistema_prestamos'
}

CATEGORIAS_VALIDAS = ['proyector', 'cable', 'laptop', 'audio']
ESTADOS_RECURSO = ['disponible', 'prestado', 'en mantenimiento', 'extraviado']

def get_db_connection():
    return mysql.connector.connect(**db_config)

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'usuario_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'usuario_id' not in session:
            return redirect(url_for('login'))
        if session.get('usuario_rol') != 'administrador':
            abort(403)
        return f(*args, **kwargs)
    return decorated

def verificar_vencimientos():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT idPrestamo, folio, idUsuario
            FROM Prestamo
            WHERE estado = 'activo' AND fechaHoraLimite < NOW()
        """)
        vencidos = cursor.fetchall()

        for p in vencidos:
            cursor.execute("UPDATE Prestamo SET estado = 'vencido' WHERE idPrestamo = %s", (p['idPrestamo'],))
            cursor.execute("UPDATE Usuario SET estado = 'suspendido' WHERE idUsuario = %s", (p['idUsuario'],))
            cursor.execute("""
                SELECT idIncidencia FROM IncidenciaSancion
                WHERE idPrestamo = %s AND tipo = 'mora' AND estadoSancion = 'pendiente'
            """, (p['idPrestamo'],))
            if not cursor.fetchone():
                cursor.execute("""
                    INSERT INTO IncidenciaSancion (idPrestamo, idUsuario, tipo, descripcion, estadoSancion)
                    VALUES (%s, %s, 'mora', %s, 'pendiente')
                """, (p['idPrestamo'], p['idUsuario'], f"Préstamo {p['folio']} superó la fecha y hora límite de entrega"))

        conn.commit()
        if 'usuario_id' in session:
            cursor.execute("SELECT estado FROM Usuario WHERE idUsuario = %s", (session['usuario_id'],))
            u = cursor.fetchone()
            if u:
                session['usuario_estado'] = u['estado']
    except Exception:
        conn.rollback()
    finally:
        cursor.close()
        conn.close()

@app.route('/')
def index():
    if 'usuario_id' in session:
        if session.get('usuario_rol') == 'administrador':
            return redirect(url_for('admin_prestamos'))
        return redirect(url_for('catalogo'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        credencial = (request.form.get('credencial') or request.form.get('correo') or '').strip()
        password = request.form.get('password', '')

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT * FROM Usuario
            WHERE correoInstitucional = %s OR matricula = %s
        """, (credencial, credencial))
        usuario = cursor.fetchone()
        cursor.close()
        conn.close()

        if usuario and check_password_hash(usuario['passwordHash'], password):
            session['usuario_id'] = usuario['idUsuario']
            session['usuario_nombre'] = usuario['nombreCompleto']
            session['usuario_rol'] = usuario['rol']
            session['usuario_estado'] = usuario['estado']

            verificar_vencimientos()

            if usuario['rol'] == 'administrador':
                return redirect(url_for('admin_prestamos'))
            return redirect(url_for('catalogo'))
        else:
            flash('Credenciales incorrectas o usuario no registrado.')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/catalogo')
@login_required
def catalogo():
    verificar_vencimientos()
    categoria = request.args.get('categoria', '').strip()
    solo_disponibles = request.args.get('solo_disponibles', '')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    query = "SELECT * FROM Recurso WHERE 1=1"
    params = []

    if categoria in CATEGORIAS_VALIDAS:
        query += " AND categoria = %s"
        params.append(categoria)
    if solo_disponibles:
        query += " AND estado = 'disponible'"

    query += " ORDER BY codigoInventario ASC"
    cursor.execute(query, tuple(params))
    recursos = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('catalogo.html', recursos=recursos, categoria=categoria, solo_disponibles=solo_disponibles)

@app.route('/mis-prestamos')
@login_required
def mis_prestamos():
    verificar_vencimientos()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT p.idPrestamo, p.folio, p.fechaHoraSalida, p.fechaHoraLimite, p.estado,
               r.codigoInventario, r.nombre AS recurso, r.marca, r.modelo
        FROM Prestamo p
        INNER JOIN Recurso r ON p.idRecurso = r.idRecurso
        WHERE p.idUsuario = %s AND p.estado IN ('activo', 'vencido')
        ORDER BY p.fechaHoraSalida DESC
    """, (session['usuario_id'],))
    prestamos = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('mis_prestamos.html', prestamos=prestamos)

@app.route('/avisos-sanciones')
@login_required
def avisos_sanciones():
    verificar_vencimientos()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT i.idIncidencia, i.tipo, i.descripcion, i.fechaRegistro, i.estadoSancion, p.folio
        FROM IncidenciaSancion i
        INNER JOIN Prestamo p ON i.idPrestamo = p.idPrestamo
        WHERE i.idUsuario = %s
        ORDER BY i.fechaRegistro DESC
    """, (session['usuario_id'],))
    incidencias = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('avisos_sanciones.html', incidencias=incidencias)

@app.route('/admin/prestamos')
@admin_required
def admin_prestamos():
    verificar_vencimientos()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT p.idPrestamo, p.folio, p.fechaHoraSalida, p.fechaHoraLimite, p.estado,
               u.nombreCompleto AS solicitante, u.matricula,
               r.codigoInventario, r.nombre AS recurso, r.marca, r.modelo
        FROM Prestamo p
        INNER JOIN Usuario u ON p.idUsuario = u.idUsuario
        INNER JOIN Recurso r ON p.idRecurso = r.idRecurso
        WHERE p.estado IN ('activo', 'vencido')
        ORDER BY p.fechaHoraLimite ASC
    """)
    prestamos = cursor.fetchall()

    cursor.execute("SELECT COUNT(*) AS total FROM Prestamo WHERE estado = 'activo'")
    activos = cursor.fetchone()['total']
    cursor.execute("SELECT COUNT(*) AS total FROM Prestamo WHERE estado = 'vencido'")
    vencidos = cursor.fetchone()['total']
    cursor.execute("SELECT COUNT(*) AS total FROM Recurso WHERE estado = 'disponible'")
    disponibles = cursor.fetchone()['total']

    cursor.close()
    conn.close()
    return render_template('admin_prestamos.html', prestamos=prestamos, activos=activos, vencidos=vencidos, disponibles=disponibles)

@app.route('/admin/prestamos/nuevo', methods=['GET', 'POST'])
@admin_required
def admin_nuevo_prestamo():
    verificar_vencimientos()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    solicitante = None
    prestamos_activos = 0
    credencial_buscada = request.args.get('credencial', '').strip() or request.form.get('credencial', '').strip()

    if credencial_buscada:
        cursor.execute("""
            SELECT * FROM Usuario
            WHERE rol = 'solicitante' AND (matricula = %s OR correoInstitucional = %s)
        """, (credencial_buscada, credencial_buscada))
        solicitante = cursor.fetchone()
        if solicitante:
            cursor.execute("""
                SELECT COUNT(*) AS total FROM Prestamo
                WHERE idUsuario = %s AND estado IN ('activo', 'vencido')
            """, (solicitante['idUsuario'],))
            prestamos_activos = cursor.fetchone()['total']
        else:
            flash('No se encontró ningún solicitante con esa matrícula o correo.')

    if request.method == 'POST' and request.form.get('accion') == 'confirmar':
        id_usuario = request.form.get('idUsuario')
        id_recurso = request.form.get('idRecurso')
        fecha_limite_str = request.form.get('fechaHoraLimite')

        try:
            fecha_limite = datetime.fromisoformat(fecha_limite_str)
            if fecha_limite <= datetime.now():
                flash('La fecha y hora límite debe ser posterior a la hora actual.')
                return redirect(url_for('admin_nuevo_prestamo', credencial=credencial_buscada))

            conn.start_transaction()
            cursor.execute("SELECT * FROM Usuario WHERE idUsuario = %s FOR UPDATE", (id_usuario,))
            usr = cursor.fetchone()
            cursor.execute("SELECT COUNT(*) AS total FROM Prestamo WHERE idUsuario = %s AND estado IN ('activo', 'vencido')", (id_usuario,))
            activos_usr = cursor.fetchone()['total']
            cursor.execute("SELECT * FROM Recurso WHERE idRecurso = %s FOR UPDATE", (id_recurso,))
            rec = cursor.fetchone()

            if not usr or usr['estado'] != 'activo' or activos_usr >= 2:
                conn.rollback()
                flash('El solicitante está suspendido o alcanzó el límite de 2 préstamos activos (2/2).')
                return redirect(url_for('admin_nuevo_prestamo', credencial=credencial_buscada))

            if not rec or rec['estado'] != 'disponible':
                conn.rollback()
                flash('El recurso seleccionado no se encuentra disponible.')
                return redirect(url_for('admin_nuevo_prestamo', credencial=credencial_buscada))

            cursor.execute("SELECT COALESCE(MAX(idPrestamo), 1000) + 1 AS sig FROM Prestamo")
            folio = f"P-{cursor.fetchone()['sig']}"

            cursor.execute("""
                INSERT INTO Prestamo (folio, idUsuario, idAdministrador, idRecurso, fechaHoraLimite, estado)
                VALUES (%s, %s, %s, %s, %s, 'activo')
            """, (folio, id_usuario, session['usuario_id'], id_recurso, fecha_limite))

            cursor.execute("UPDATE Recurso SET estado = 'prestado' WHERE idRecurso = %s", (id_recurso,))
            conn.commit()
            flash(f'Préstamo registrado exitosamente con folio {folio}.')
            return redirect(url_for('admin_prestamos'))
        except Exception as e:
            conn.rollback()
            flash(f'Error al registrar el préstamo: {e}')

    cursor.execute("SELECT * FROM Recurso WHERE estado = 'disponible' ORDER BY codigoInventario ASC")
    recursos_disponibles = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('admin_nuevo_prestamo.html', solicitante=solicitante, prestamos_activos=prestamos_activos, credencial_buscada=credencial_buscada, recursos_disponibles=recursos_disponibles)

@app.route('/admin/prestamos/devolver/<int:id_prestamo>', methods=['GET', 'POST'])
@admin_required
def admin_devolucion(id_prestamo):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT p.*, u.nombreCompleto AS solicitante, u.matricula, r.codigoInventario, r.nombre AS recurso
        FROM Prestamo p
        INNER JOIN Usuario u ON p.idUsuario = u.idUsuario
        INNER JOIN Recurso r ON p.idRecurso = r.idRecurso
        WHERE p.idPrestamo = %s
    """, (id_prestamo,))
    prestamo = cursor.fetchone()

    if not prestamo:
        cursor.close()
        conn.close()
        abort(404)

    if request.method == 'POST':
        dictamen = request.form.get('dictamen')
        observaciones = request.form.get('observacionesRecepcion', '').strip()

        if dictamen in ('daño físico', 'extravío') and not observaciones:
            flash('Las observaciones de recepción son obligatorias en caso de daño físico o extravío.')
            return render_template('admin_devolucion.html', prestamo=prestamo)

        try:
            conn.start_transaction()

            if dictamen == 'buen_estado':
                cursor.execute("""
                    UPDATE Prestamo SET estado = 'devuelto', fechaHoraDevolucion = NOW(), observacionesRecepcion = %s
                    WHERE idPrestamo = %s
                """, (observaciones or 'Sin novedades', id_prestamo))
                cursor.execute("UPDATE Recurso SET estado = 'disponible' WHERE idRecurso = %s", (prestamo['idRecurso'],))
            elif dictamen == 'daño físico':
                cursor.execute("""
                    UPDATE Prestamo SET estado = 'devuelto', fechaHoraDevolucion = NOW(), observacionesRecepcion = %s
                    WHERE idPrestamo = %s
                """, (observaciones, id_prestamo))
                cursor.execute("UPDATE Recurso SET estado = 'en mantenimiento' WHERE idRecurso = %s", (prestamo['idRecurso'],))
                cursor.execute("""
                    INSERT INTO IncidenciaSancion (idPrestamo, idUsuario, tipo, descripcion, estadoSancion)
                    VALUES (%s, %s, 'daño físico', %s, 'pendiente')
                """, (id_prestamo, prestamo['idUsuario'], observaciones))
                cursor.execute("UPDATE Usuario SET estado = 'suspendido' WHERE idUsuario = %s", (prestamo['idUsuario'],))
            elif dictamen == 'extravío':
                cursor.execute("""
                    UPDATE Prestamo SET estado = 'cerrado por extravío', fechaHoraDevolucion = NOW(), observacionesRecepcion = %s
                    WHERE idPrestamo = %s
                """, (observaciones, id_prestamo))
                cursor.execute("UPDATE Recurso SET estado = 'extraviado' WHERE idRecurso = %s", (prestamo['idRecurso'],))
                cursor.execute("""
                    INSERT INTO IncidenciaSancion (idPrestamo, idUsuario, tipo, descripcion, estadoSancion)
                    VALUES (%s, %s, 'extravío', %s, 'pendiente')
                """, (id_prestamo, prestamo['idUsuario'], observaciones))
                cursor.execute("UPDATE Usuario SET estado = 'suspendido' WHERE idUsuario = %s", (prestamo['idUsuario'],))

            cursor.execute("SELECT COUNT(*) AS v FROM Prestamo WHERE idUsuario = %s AND estado = 'vencido'", (prestamo['idUsuario'],))
            otros_vencidos = cursor.fetchone()['v']
            cursor.execute("SELECT COUNT(*) AS s FROM IncidenciaSancion WHERE idUsuario = %s AND estadoSancion = 'pendiente'", (prestamo['idUsuario'],))
            sanciones_pendientes = cursor.fetchone()['s']

            if otros_vencidos == 0 and sanciones_pendientes == 0:
                cursor.execute("UPDATE Usuario SET estado = 'activo' WHERE idUsuario = %s", (prestamo['idUsuario'],))

            conn.commit()
            flash('Devolución registrada. Estado de recurso y cuenta actualizados.')
            return redirect(url_for('admin_prestamos'))
        except Exception as e:
            conn.rollback()
            flash(f'Error al procesar devolución: {e}')

    cursor.close()
    conn.close()
    return render_template('admin_devolucion.html', prestamo=prestamo)

@app.route('/admin/incidencias/resolver/<int:id_incidencia>', methods=['POST'])
@admin_required
def resolver_incidencia(id_incidencia):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        cursor.execute("SELECT idUsuario FROM IncidenciaSancion WHERE idIncidencia = %s", (id_incidencia,))
        inc = cursor.fetchone()
        if inc:
            cursor.execute("UPDATE IncidenciaSancion SET estadoSancion = 'resuelta' WHERE idIncidencia = %s", (id_incidencia,))
            cursor.execute("SELECT COUNT(*) AS v FROM Prestamo WHERE idUsuario = %s AND estado = 'vencido'", (inc['idUsuario'],))
            vencidos = cursor.fetchone()['v']
            cursor.execute("SELECT COUNT(*) AS s FROM IncidenciaSancion WHERE idUsuario = %s AND estadoSancion = 'pendiente'", (inc['idUsuario'],))
            pendientes = cursor.fetchone()['s']
            if vencidos == 0 and pendientes == 0:
                cursor.execute("UPDATE Usuario SET estado = 'activo' WHERE idUsuario = %s", (inc['idUsuario'],))
        conn.commit()
        flash('Incidencia marcada como resuelta.')
    except Exception as e:
        conn.rollback()
        flash(f'Error: {e}')
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('admin_reportes'))

@app.route('/admin/catalogo', methods=['GET', 'POST'])
@admin_required
def admin_catalogo():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        accion = request.form.get('accion', 'crear')
        codigo = request.form.get('codigoInventario', '').strip().upper()
        nombre = request.form.get('nombre', '').strip()
        categoria = request.form.get('categoria', '').strip()
        marca = request.form.get('marca', '').strip()
        modelo = request.form.get('modelo', '').strip()
        descripcion = request.form.get('descripcion', '').strip()
        estado = request.form.get('estado', 'disponible').strip()

        if categoria not in CATEGORIAS_VALIDAS or estado not in ESTADOS_RECURSO:
            flash('Categoría o estado no válido.')
            return redirect(url_for('admin_catalogo'))

        if accion == 'crear':
            cursor.execute("SELECT idRecurso FROM Recurso WHERE codigoInventario = %s", (codigo,))
            if cursor.fetchone():
                flash('El código interno de inventario ya existe.')
                return redirect(url_for('admin_catalogo'))

            cursor.execute("""
                INSERT INTO Recurso (codigoInventario, nombre, categoria, marca, modelo, descripcion, estado)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (codigo, nombre, categoria, marca, modelo, descripcion, estado))
            conn.commit()
            flash('Recurso agregado correctamente al catálogo.')
        elif accion == 'editar':
            id_recurso = request.form.get('idRecurso')
            cursor.execute("SELECT idRecurso FROM Recurso WHERE codigoInventario = %s AND idRecurso != %s", (codigo, id_recurso))
            if cursor.fetchone():
                flash('El código interno de inventario ya existe en otro recurso.')
                return redirect(url_for('admin_catalogo'))

            cursor.execute("""
                UPDATE Recurso
                SET codigoInventario = %s, nombre = %s, categoria = %s, marca = %s, modelo = %s, descripcion = %s, estado = %s
                WHERE idRecurso = %s
            """, (codigo, nombre, categoria, marca, modelo, descripcion, estado, id_recurso))
            conn.commit()
            flash('Recurso actualizado correctamente.')

        return redirect(url_for('admin_catalogo'))

    busqueda = request.args.get('q', '').strip()
    query = "SELECT * FROM Recurso WHERE 1=1"
    params = []
    if busqueda:
        query += " AND (codigoInventario LIKE %s OR nombre LIKE %s OR marca LIKE %s OR modelo LIKE %s)"
        like = f"%{busqueda}%"
        params.extend([like, like, like, like])

    query += " ORDER BY codigoInventario ASC"
    cursor.execute(query, tuple(params))
    recursos = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin_catalogo.html', recursos=recursos, busqueda=busqueda)

@app.route('/admin/reportes')
@admin_required
def admin_reportes():
    verificar_vencimientos()
    fecha_inicio = request.args.get('fecha_inicio', '').strip()
    fecha_fin = request.args.get('fecha_fin', '').strip()
    tipo_reporte = request.args.get('tipo_reporte', 'uso').strip()

    if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
        flash('La fecha inicial no puede ser mayor que la fecha final.')
        return render_template('admin_reportes.html', prestamos=[], incidencias=[], fecha_inicio=fecha_inicio, fecha_fin=fecha_fin, tipo_reporte=tipo_reporte)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    q_prestamos = """
        SELECT p.folio, u.nombreCompleto AS solicitante, u.matricula, r.codigoInventario, r.nombre AS recurso,
               p.fechaHoraSalida, p.fechaHoraLimite, p.fechaHoraDevolucion, p.estado
        FROM Prestamo p
        INNER JOIN Usuario u ON p.idUsuario = u.idUsuario
        INNER JOIN Recurso r ON p.idRecurso = r.idRecurso
        WHERE 1=1
    """
    params_p = []
    if fecha_inicio:
        q_prestamos += " AND DATE(p.fechaHoraSalida) >= %s"
        params_p.append(fecha_inicio)
    if fecha_fin:
        q_prestamos += " AND DATE(p.fechaHoraSalida) <= %s"
        params_p.append(fecha_fin)
    q_prestamos += " ORDER BY p.fechaHoraSalida DESC"
    cursor.execute(q_prestamos, tuple(params_p))
    prestamos = cursor.fetchall()

    q_incidencias = """
        SELECT i.idIncidencia, p.folio, u.nombreCompleto AS solicitante, i.tipo, i.descripcion, i.fechaRegistro, i.estadoSancion
        FROM IncidenciaSancion i
        INNER JOIN Usuario u ON i.idUsuario = u.idUsuario
        INNER JOIN Prestamo p ON i.idPrestamo = p.idPrestamo
        WHERE 1=1
    """
    params_i = []
    if fecha_inicio:
        q_incidencias += " AND DATE(i.fechaRegistro) >= %s"
        params_i.append(fecha_inicio)
    if fecha_fin:
        q_incidencias += " AND DATE(i.fechaRegistro) <= %s"
        params_i.append(fecha_fin)
    q_incidencias += " ORDER BY i.fechaRegistro DESC"
    cursor.execute(q_incidencias, tuple(params_i))
    incidencias = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template('admin_reportes.html', prestamos=prestamos, incidencias=incidencias, fecha_inicio=fecha_inicio, fecha_fin=fecha_fin, tipo_reporte=tipo_reporte)

@app.route('/inicializar-datos')
def inicializar_datos():
    conn = get_db_connection()
    cursor = conn.cursor()
    pw_admin = generate_password_hash('Admin2026!')
    pw_sol = generate_password_hash('Solicitante2026!')
    try:
        cursor.execute("""
            INSERT INTO Usuario (nombreCompleto, correoInstitucional, passwordHash, telefono, rol, estado)
            VALUES ('Evelyn Damian Garcia', 'admin.inventario@uv.mx', %s, '2291000001', 'administrador', 'activo')
        """, (pw_admin,))
        id_admin = cursor.lastrowid

        cursor.execute("""
            INSERT INTO Usuario (nombreCompleto, correoInstitucional, passwordHash, telefono, matricula, rol, estado)
            VALUES ('Alvaro de Jesus Hernandez Ramirez', 'zs23002540@estudiantes.uv.mx', %s, '2291000002', 'S23002540', 'solicitante', 'suspendido')
        """, (pw_sol,))
        id_alvaro = cursor.lastrowid

        cursor.execute("""
            INSERT INTO Usuario (nombreCompleto, correoInstitucional, passwordHash, telefono, matricula, rol, estado)
            VALUES ('Jesus Julian Ramos Guzman', 'zs23002526@estudiantes.uv.mx', %s, '2291000003', 'S23002526', 'solicitante', 'activo')
        """, (pw_sol,))
        id_julian = cursor.lastrowid

        cursor.execute("""
            INSERT INTO Prestamo (folio, idUsuario, idAdministrador, idRecurso, fechaHoraSalida, fechaHoraLimite, estado)
            VALUES ('P-1002', %s, %s, 1, NOW(), DATE_ADD(NOW(), INTERVAL 2 DAY), 'activo')
        """, (id_julian, id_admin))

        cursor.execute("""
            INSERT INTO Prestamo (folio, idUsuario, idAdministrador, idRecurso, fechaHoraSalida, fechaHoraLimite, estado)
            VALUES ('P-1003', %s, %s, 2, DATE_SUB(NOW(), INTERVAL 3 DAY), DATE_SUB(NOW(), INTERVAL 1 DAY), 'vencido')
        """, (id_alvaro, id_admin))
        id_prestamo_vencido = cursor.lastrowid

        cursor.execute("""
            INSERT INTO IncidenciaSancion (idPrestamo, idUsuario, tipo, descripcion, estadoSancion)
            VALUES (%s, %s, 'mora', 'Préstamo P-1003 vencido sin devolución física', 'pendiente')
        """, (id_prestamo_vencido, id_alvaro))

        conn.commit()
        return (
            "Base de datos inicializada con el contrato del SRS.<br><br>"
            "<b>Administrador:</b> admin.inventario@uv.mx | <b>Contraseña:</b> Admin2026!<br>"
            "<b>Solicitante (Suspendido):</b> S23002540 o zs23002540@estudiantes.uv.mx | <b>Contraseña:</b> Solicitante2026!<br>"
            "<b>Solicitante (Activo):</b> S23002526 o zs23002526@estudiantes.uv.mx | <b>Contraseña:</b> Solicitante2026!"
        )
    except Exception as e:
        conn.rollback()
        return f"Aviso: {e}"
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    app.run(debug=True)
