# -*- coding: utf-8 -*-
from functools import wraps
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'clave_secreta_proyecto_eduprest'

db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'sistema_prestamos',
    'charset': 'utf8mb4',
    'use_unicode': True
}

CATEGORIAS_VALIDAS = ['proyector', 'cable', 'laptop', 'audio']
ESTADOS_RECURSO = ['disponible', 'prestado', 'en mantenimiento', 'extraviado']


def get_db_connection():
    conn = mysql.connector.connect(**db_config)
    cur = conn.cursor()
    cur.execute("SET NAMES utf8mb4")
    cur.close()
    return conn


def obtener_categorias(cursor):
    cursor.execute("SELECT DISTINCT categoria FROM Recurso WHERE categoria IS NOT NULL AND categoria != '' ORDER BY categoria ASC")
    en_bd = [r['categoria'].lower() for r in cursor.fetchall()]
    return list(dict.fromkeys(CATEGORIAS_VALIDAS + en_bd))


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


@app.context_processor
def inject_usuario():
    if 'usuario_id' in session:
        return {
            'usuario': {
                'idUsuario': session.get('usuario_id'),
                'nombreCompleto': session.get('usuario_nombre'),
                'rol': session.get('usuario_rol'),
                'estado': session.get('usuario_estado', 'activo')
            }
        }
    return {'usuario': None}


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
        try:
            cursor.execute("""
                SELECT * FROM Usuario
                WHERE correoInstitucional = %s OR matricula = %s
            """, (credencial, credencial))
            usuario = cursor.fetchone()
        finally:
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
            flash('Credenciales incorrectas o usuario no registrado.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/catalogo')
@login_required
def catalogo():
    verificar_vencimientos()
    categoria = request.args.get('categoria', '').strip().lower()
    solo_disponibles = request.args.get('solo_disponibles', '')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        categorias_disp = obtener_categorias(cursor)
        query = "SELECT * FROM Recurso WHERE 1=1"
        params = []

        if categoria in categorias_disp:
            query += " AND categoria = %s"
            params.append(categoria)
        if solo_disponibles:
            query += " AND estado = 'disponible'"

        query += " ORDER BY codigoInventario ASC"
        cursor.execute(query, tuple(params))
        recursos = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return render_template('catalogo.html', recursos=recursos, categoria=categoria, solo_disponibles=solo_disponibles, categorias=categorias_disp)


@app.route('/mis-prestamos')
@login_required
def mis_prestamos():
    verificar_vencimientos()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT p.idPrestamo, p.folio, p.fechaHoraSalida, p.fechaHoraLimite, p.estado,
                   r.codigoInventario, r.nombre AS recurso_nombre, r.marca, r.modelo
            FROM Prestamo p
            INNER JOIN Recurso r ON p.idRecurso = r.idRecurso
            WHERE p.idUsuario = %s AND p.estado IN ('activo', 'vencido')
            ORDER BY p.fechaHoraSalida DESC
        """, (session['usuario_id'],))
        filas = cursor.fetchall()
        prestamos = [
            {
                'idPrestamo': row['idPrestamo'],
                'folio': row['folio'],
                'fechaHoraSalida': row['fechaHoraSalida'],
                'fechaHoraLimite': row['fechaHoraLimite'],
                'estado': row['estado'],
                'codigoInventario': row['codigoInventario'],
                'recurso': row['recurso_nombre'],
                'marca': row['marca'],
                'modelo': row['modelo']
            }
            for row in filas
        ]
    finally:
        cursor.close()
        conn.close()
    return render_template('mis_prestamos.html', prestamos=prestamos)


@app.route('/avisos-sanciones')
@login_required
def avisos_sanciones():
    verificar_vencimientos()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT i.idIncidencia, i.tipo, i.descripcion, i.fechaRegistro, i.estadoSancion, p.folio
            FROM IncidenciaSancion i
            INNER JOIN Prestamo p ON i.idPrestamo = p.idPrestamo
            WHERE i.idUsuario = %s
            ORDER BY i.fechaRegistro DESC
        """, (session['usuario_id'],))
        incidencias = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()
    return render_template('avisos_sanciones.html', incidencias=incidencias)


@app.route('/admin/prestamos')
@admin_required
def admin_prestamos():
    verificar_vencimientos()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT p.idPrestamo, p.folio, p.fechaHoraSalida, p.fechaHoraLimite, p.estado,
                   u.nombreCompleto, u.matricula,
                   r.codigoInventario, r.nombre AS nombre_recurso, r.marca, r.modelo
            FROM Prestamo p
            INNER JOIN Usuario u ON p.idUsuario = u.idUsuario
            INNER JOIN Recurso r ON p.idRecurso = r.idRecurso
            WHERE p.estado IN ('activo', 'vencido')
            ORDER BY p.fechaHoraLimite ASC
        """)
        filas = cursor.fetchall()
        prestamos = [
            {
                'idPrestamo': row['idPrestamo'],
                'folio': row['folio'],
                'fechaHoraSalida': row['fechaHoraSalida'],
                'fechaHoraLimite': row['fechaHoraLimite'],
                'estado': row['estado'],
                'solicitante': {
                    'nombreCompleto': row['nombreCompleto'],
                    'matricula': row['matricula']
                },
                'recurso': {
                    'codigoInventario': row['codigoInventario'],
                    'nombre': row['nombre_recurso'],
                    'marca': row['marca'],
                    'modelo': row['modelo']
                }
            }
            for row in filas
        ]

        cursor.execute("""
            SELECT i.idIncidencia, i.tipo, i.descripcion, i.fechaRegistro, i.estadoSancion,
                   p.folio AS folio_prestamo,
                   u.nombreCompleto, u.matricula, u.estado AS estado_usuario
            FROM IncidenciaSancion i
            INNER JOIN Prestamo p ON i.idPrestamo = p.idPrestamo
            INNER JOIN Usuario u ON i.idUsuario = u.idUsuario
            WHERE i.estadoSancion = 'pendiente'
            ORDER BY i.fechaRegistro DESC
        """)
        filas_inc = cursor.fetchall()
        incidencias_pendientes = [
            {
                'idIncidencia': row['idIncidencia'],
                'folio_prestamo': row['folio_prestamo'],
                'tipo': row['tipo'],
                'descripcion': row['descripcion'],
                'fechaRegistro': row['fechaRegistro'],
                'estadoSancion': row['estadoSancion'],
                'solicitante': {
                    'nombreCompleto': row['nombreCompleto'],
                    'matricula': row['matricula'],
                    'estado': row['estado_usuario']
                }
            }
            for row in filas_inc
        ]

        cursor.execute("SELECT COUNT(*) AS total FROM Prestamo WHERE estado = 'activo'")
        activos = cursor.fetchone()['total']
        cursor.execute("SELECT COUNT(*) AS total FROM Prestamo WHERE estado = 'vencido'")
        vencidos = cursor.fetchone()['total']
        cursor.execute("SELECT COUNT(*) AS total FROM Recurso WHERE estado = 'disponible'")
        disponibles = cursor.fetchone()['total']

        kpis = {'activos': activos, 'vencidos': vencidos, 'disponibles': disponibles}
    finally:
        cursor.close()
        conn.close()

    return render_template('admin_prestamos.html', prestamos=prestamos, kpis=kpis, incidencias_pendientes=incidencias_pendientes)


@app.route('/admin/prestamos/nuevo', methods=['GET', 'POST'])
@admin_required
def admin_nuevo_prestamo():
    verificar_vencimientos()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    solicitante = None
    activos_count = 0
    motivo_bloqueo = ''
    credencial = (request.args.get('credencial') or request.form.get('credencial') or '').strip()
    fecha_limite_sugerida = (datetime.now() + timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M')

    try:
        if credencial:
            cursor.execute("""
                SELECT * FROM Usuario
                WHERE rol = 'solicitante' AND (matricula = %s OR correoInstitucional = %s)
            """, (credencial, credencial))
            solicitante = cursor.fetchone()
            if solicitante:
                cursor.execute("""
                    SELECT COUNT(*) AS total FROM Prestamo
                    WHERE idUsuario = %s AND estado IN ('activo', 'vencido')
                """, (solicitante['idUsuario'],))
                activos_count = cursor.fetchone()['total']
                if solicitante['estado'] != 'activo':
                    motivo_bloqueo = 'La cuenta del solicitante se encuentra suspendida por adeudo o incidencia pendiente.'
                elif activos_count >= 2:
                    motivo_bloqueo = 'El solicitante ya alcanzó el límite máximo de 2 préstamos simultáneos (2/2).'
            else:
                flash('No se encontró ningún solicitante con esa matrícula o correo.', 'warning')

        if request.method == 'POST' and (request.form.get('id_solicitante') or request.form.get('idUsuario')):
            id_usuario = request.form.get('id_solicitante') or request.form.get('idUsuario')
            id_recurso = request.form.get('id_recurso') or request.form.get('idRecurso')
            fecha_limite_str = request.form.get('fecha_limite') or request.form.get('fechaHoraLimite')

            try:
                fecha_limite = datetime.fromisoformat(fecha_limite_str)
                if fecha_limite <= datetime.now():
                    flash('La fecha y hora límite debe ser posterior a la hora actual.', 'danger')
                    return redirect(url_for('admin_nuevo_prestamo', credencial=credencial))

                cursor.execute("SELECT * FROM Usuario WHERE idUsuario = %s FOR UPDATE", (id_usuario,))
                usr = cursor.fetchone()
                cursor.execute("SELECT COUNT(*) AS total FROM Prestamo WHERE idUsuario = %s AND estado IN ('activo', 'vencido')", (id_usuario,))
                activos_usr = cursor.fetchone()['total']
                cursor.execute("SELECT * FROM Recurso WHERE idRecurso = %s FOR UPDATE", (id_recurso,))
                rec = cursor.fetchone()

                if not usr or usr['estado'] != 'activo' or activos_usr >= 2:
                    conn.rollback()
                    flash('El solicitante está suspendido o alcanzó el límite de 2 préstamos activos (2/2).', 'danger')
                    return redirect(url_for('admin_nuevo_prestamo', credencial=credencial))

                if not rec or rec['estado'] != 'disponible':
                    conn.rollback()
                    flash('El recurso seleccionado no se encuentra disponible.', 'danger')
                    return redirect(url_for('admin_nuevo_prestamo', credencial=credencial))

                cursor.execute("SELECT COALESCE(MAX(idPrestamo), 1000) + 1 AS sig FROM Prestamo")
                folio = f"P-{cursor.fetchone()['sig']}"

                cursor.execute("""
                    INSERT INTO Prestamo (folio, idUsuario, idAdministrador, idRecurso, fechaHoraLimite, estado)
                    VALUES (%s, %s, %s, %s, %s, 'activo')
                """, (folio, id_usuario, session['usuario_id'], id_recurso, fecha_limite))

                cursor.execute("UPDATE Recurso SET estado = 'prestado' WHERE idRecurso = %s", (id_recurso,))
                conn.commit()
                flash(f'Préstamo registrado exitosamente con folio {folio}.', 'success')
                return redirect(url_for('admin_prestamos'))
            except Exception as e:
                conn.rollback()
                flash(f'Error al registrar el préstamo: {e}', 'danger')

        cursor.execute("SELECT * FROM Recurso WHERE estado = 'disponible' ORDER BY codigoInventario ASC")
        recursos_disponibles = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return render_template(
        'admin_nuevo_prestamo.html',
        solicitante=solicitante,
        activos_count=activos_count,
        motivo_bloqueo=motivo_bloqueo,
        elegible=(motivo_bloqueo == ''),
        credencial=credencial,
        fecha_limite_sugerida=fecha_limite_sugerida,
        recursos_disponibles=recursos_disponibles
    )


@app.route('/admin/prestamos/devolver/<int:id_prestamo>', methods=['GET', 'POST'])
@admin_required
def admin_devolucion(id_prestamo):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    error = None
    observaciones = ''

    try:
        cursor.execute("""
            SELECT p.*,
                   u.nombreCompleto, u.matricula,
                   r.codigoInventario, r.nombre AS nombre_recurso, r.marca, r.modelo
            FROM Prestamo p
            INNER JOIN Usuario u ON p.idUsuario = u.idUsuario
            INNER JOIN Recurso r ON p.idRecurso = r.idRecurso
            WHERE p.idPrestamo = %s
        """, (id_prestamo,))
        row = cursor.fetchone()

        if not row:
            abort(404)

        if row['estado'] not in ('activo', 'vencido'):
            flash('Este préstamo ya fue devuelto o cerrado anteriormente.', 'warning')
            return redirect(url_for('admin_prestamos'))

        solicitante = {'nombreCompleto': row['nombreCompleto'], 'matricula': row['matricula']}
        recurso = {
            'codigoInventario': row['codigoInventario'],
            'nombre': row['nombre_recurso'],
            'marca': row['marca'],
            'modelo': row['modelo']
        }

        if request.method == 'POST':
            dictamen = request.form.get('dictamen')
            observaciones = (request.form.get('observaciones') or request.form.get('observacionesRecepcion') or '').strip()

            if dictamen in ('dano_fisico', 'daño físico', 'extravio', 'extravío') and not observaciones:
                error = 'Las observaciones de recepción son obligatorias en caso de daño físico o extravío.'
                return render_template('admin_devolucion.html', prestamo=row, solicitante=solicitante, recurso=recurso, error=error, observaciones=observaciones)

            try:
                cursor.execute("SELECT estado FROM Prestamo WHERE idPrestamo = %s FOR UPDATE", (id_prestamo,))
                actual = cursor.fetchone()
                if not actual or actual['estado'] not in ('activo', 'vencido'):
                    conn.rollback()
                    flash('El préstamo ya había sido procesado.', 'warning')
                    return redirect(url_for('admin_prestamos'))

                if dictamen == 'buen_estado':
                    cursor.execute("""
                        UPDATE Prestamo SET estado = 'devuelto', fechaHoraDevolucion = NOW(), observacionesRecepcion = %s
                        WHERE idPrestamo = %s
                    """, (observaciones or 'Sin novedades', id_prestamo))
                    cursor.execute("UPDATE Recurso SET estado = 'disponible' WHERE idRecurso = %s", (row['idRecurso'],))
                elif dictamen in ('dano_fisico', 'daño físico'):
                    cursor.execute("""
                        UPDATE Prestamo SET estado = 'devuelto', fechaHoraDevolucion = NOW(), observacionesRecepcion = %s
                        WHERE idPrestamo = %s
                    """, (observaciones, id_prestamo))
                    cursor.execute("UPDATE Recurso SET estado = 'en mantenimiento' WHERE idRecurso = %s", (row['idRecurso'],))
                    cursor.execute("""
                        INSERT INTO IncidenciaSancion (idPrestamo, idUsuario, tipo, descripcion, estadoSancion)
                        VALUES (%s, %s, 'daño físico', %s, 'pendiente')
                    """, (id_prestamo, row['idUsuario'], observaciones))
                    cursor.execute("UPDATE Usuario SET estado = 'suspendido' WHERE idUsuario = %s", (row['idUsuario'],))
                elif dictamen in ('extravio', 'extravío'):
                    cursor.execute("""
                        UPDATE Prestamo SET estado = 'cerrado por extravío', fechaHoraDevolucion = NOW(), observacionesRecepcion = %s
                        WHERE idPrestamo = %s
                    """, (observaciones, id_prestamo))
                    cursor.execute("UPDATE Recurso SET estado = 'extraviado' WHERE idRecurso = %s", (row['idRecurso'],))
                    cursor.execute("""
                        INSERT INTO IncidenciaSancion (idPrestamo, idUsuario, tipo, descripcion, estadoSancion)
                        VALUES (%s, %s, 'extravío', %s, 'pendiente')
                    """, (id_prestamo, row['idUsuario'], observaciones))
                    cursor.execute("UPDATE Usuario SET estado = 'suspendido' WHERE idUsuario = %s", (row['idUsuario'],))

                cursor.execute("SELECT COUNT(*) AS v FROM Prestamo WHERE idUsuario = %s AND estado = 'vencido'", (row['idUsuario'],))
                otros_vencidos = cursor.fetchone()['v']
                cursor.execute("SELECT COUNT(*) AS s FROM IncidenciaSancion WHERE idUsuario = %s AND estadoSancion = 'pendiente'", (row['idUsuario'],))
                sanciones_pendientes = cursor.fetchone()['s']

                if otros_vencidos == 0 and sanciones_pendientes == 0:
                    cursor.execute("UPDATE Usuario SET estado = 'activo' WHERE idUsuario = %s", (row['idUsuario'],))

                conn.commit()
                flash('Devolución registrada. Estado de recurso y cuenta actualizados.', 'success')
                return redirect(url_for('admin_prestamos'))
            except Exception as e:
                conn.rollback()
                error = f'Error al procesar devolución: {e}'
    finally:
        cursor.close()
        conn.close()

    return render_template('admin_devolucion.html', prestamo=row, solicitante=solicitante, recurso=recurso, error=error, observaciones=observaciones)


@app.route('/admin/incidencias/resolver/<int:id_incidencia>', methods=['POST'])
@admin_required
def admin_resolver_incidencia(id_incidencia):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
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
        flash('Incidencia marcada como resuelta y cuenta reactivada si no tiene adeudos.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error: {e}', 'danger')
    finally:
        cursor.close()
        conn.close()
    return redirect(request.referrer or url_for('admin_prestamos'))


@app.route('/admin/catalogo', methods=['GET'])
@admin_required
def admin_catalogo():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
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
        categorias_disp = obtener_categorias(cursor)
    finally:
        cursor.close()
        conn.close()

    return render_template(
        'admin_catalogo.html',
        recursos=recursos,
        busqueda=busqueda,
        categorias=categorias_disp,
        estados_validos=ESTADOS_RECURSO
    )


@app.route('/admin/catalogo/guardar', methods=['POST'])
@admin_required
def admin_guardar_recurso():
    id_recurso = request.form.get('id_recurso', '').strip()
    codigo = request.form.get('codigoInventario', '').strip().upper()
    cat_sel = request.form.get('categoria', '').strip().lower()
    cat_nueva = request.form.get('nueva_categoria', '').strip().lower()
    categoria = cat_nueva if cat_sel == '__nueva__' else (cat_nueva or cat_sel)
    marca = request.form.get('marca', '').strip()
    modelo = request.form.get('modelo', '').strip()
    nombre = (request.form.get('nombre') or f"{categoria.capitalize()} {marca}").strip()
    descripcion = request.form.get('descripcion', '').strip()
    estado = request.form.get('estado', 'disponible').strip()

    if not categoria or len(categoria) > 60 or estado not in ESTADOS_RECURSO:
        flash('Categoría o estado no válido.', 'danger')
        return redirect(url_for('admin_catalogo'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        if not id_recurso:
            cursor.execute("SELECT idRecurso FROM Recurso WHERE codigoInventario = %s", (codigo,))
            if cursor.fetchone():
                flash('El código interno de inventario ya existe.', 'danger')
                return redirect(url_for('admin_catalogo'))

            cursor.execute("""
                INSERT INTO Recurso (codigoInventario, nombre, categoria, marca, modelo, descripcion, estado)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (codigo, nombre, categoria, marca, modelo, descripcion, estado))
            conn.commit()
            flash('Recurso agregado correctamente al catálogo.', 'success')
        else:
            cursor.execute("SELECT idRecurso FROM Recurso WHERE codigoInventario = %s AND idRecurso != %s", (codigo, id_recurso))
            if cursor.fetchone():
                flash('El código interno de inventario ya existe en otro recurso.', 'danger')
                return redirect(url_for('admin_catalogo'))

            cursor.execute("""
                UPDATE Recurso
                SET codigoInventario = %s, nombre = %s, categoria = %s, marca = %s, modelo = %s, descripcion = %s, estado = %s
                WHERE idRecurso = %s
            """, (codigo, nombre, categoria, marca, modelo, descripcion, estado, id_recurso))
            conn.commit()
            flash('Recurso actualizado correctamente.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error al guardar recurso: {e}', 'danger')
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('admin_catalogo'))


@app.route('/admin/catalogo/estado/<int:id_recurso>', methods=['POST'])
@admin_required
def admin_cambiar_estado_recurso(id_recurso):
    nuevo_estado = request.form.get('estado', '').strip()
    if nuevo_estado not in ESTADOS_RECURSO:
        flash('Estado no válido.', 'danger')
        return redirect(url_for('admin_catalogo'))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE Recurso SET estado = %s WHERE idRecurso = %s", (nuevo_estado, id_recurso))
        conn.commit()
        flash('Estado del recurso actualizado.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error al cambiar estado: {e}', 'danger')
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('admin_catalogo'))


@app.route('/admin/reportes')
@admin_required
def admin_reportes():
    verificar_vencimientos()
    fecha_inicio = request.args.get('fecha_inicio', '').strip()
    fecha_fin = request.args.get('fecha_fin', '').strip()
    tipo = (request.args.get('tipo') or request.args.get('tipo_reporte') or 'prestamos').strip()

    totales_vacios = {'total': 0, 'devueltos': 0, 'otros': 0, 'pendientes': 0, 'resueltas': 0}

    if fecha_inicio and fecha_fin and fecha_inicio > fecha_fin:
        return render_template(
            'admin_reportes.html',
            resultados=[],
            totales=totales_vacios,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            tipo=tipo,
            error='La fecha inicial no puede ser mayor que la fecha final.'
        )

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        q_prestamos = """
            SELECT p.folio, p.fechaHoraSalida, p.fechaHoraLimite, p.fechaHoraDevolucion, p.estado,
                   u.nombreCompleto, u.matricula,
                   r.codigoInventario, r.marca, r.modelo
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
        filas_p = cursor.fetchall()

        q_incidencias = """
            SELECT i.idIncidencia, i.tipo, i.descripcion, i.fechaRegistro, i.estadoSancion,
                   p.folio AS folio_prestamo,
                   u.nombreCompleto, u.matricula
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
        filas_i = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    devueltos = sum(1 for x in filas_p if x['estado'] == 'devuelto')
    otros = len(filas_p) - devueltos
    pendientes = sum(1 for x in filas_i if x['estadoSancion'] == 'pendiente')
    resueltas = sum(1 for x in filas_i if x['estadoSancion'] == 'resuelta')

    if tipo == 'incidencias':
        resultados = [
            {
                'idIncidencia': x['idIncidencia'],
                'folio_prestamo': x['folio_prestamo'],
                'tipo': x['tipo'],
                'descripcion': x['descripcion'],
                'fechaRegistro': x['fechaRegistro'],
                'estadoSancion': x['estadoSancion'],
                'solicitante': {'nombreCompleto': x['nombreCompleto'], 'matricula': x['matricula']}
            }
            for x in filas_i
        ]
        total_actual = len(resultados)
    else:
        resultados = [
            {
                'folio': x['folio'],
                'fechaHoraSalida': x['fechaHoraSalida'],
                'fechaHoraLimite': x['fechaHoraLimite'],
                'fechaHoraDevolucion': x['fechaHoraDevolucion'],
                'estado': x['estado'],
                'solicitante': {'nombreCompleto': x['nombreCompleto'], 'matricula': x['matricula']},
                'recurso': {'codigoInventario': x['codigoInventario'], 'marca': x['marca'], 'modelo': x['modelo']}
            }
            for x in filas_p
        ]
        total_actual = len(resultados)

    totales = {
        'total': total_actual,
        'devueltos': devueltos,
        'otros': otros,
        'pendientes': pendientes,
        'resueltas': resueltas
    }

    return render_template(
        'admin_reportes.html',
        resultados=resultados,
        totales=totales,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        tipo=tipo,
        error=None
    )


@app.route('/admin/usuarios', methods=['GET', 'POST'])
@admin_required
def admin_usuarios():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        if request.method == 'POST':
            nombre = request.form.get('nombreCompleto', '').strip()
            correo = request.form.get('correoInstitucional', '').strip().lower()
            matricula = request.form.get('matricula', '').strip().upper() or None
            telefono = request.form.get('telefono', '').strip() or None
            rol = request.form.get('rol', 'solicitante').strip()
            password = request.form.get('password', '').strip()

            if not nombre or not correo or not password or rol not in ('solicitante', 'administrador'):
                flash('Completa todos los campos obligatorios correctamente.', 'danger')
                return redirect(url_for('admin_usuarios'))

            if rol == 'solicitante' and not matricula:
                flash('La matrícula es obligatoria para cuentas de tipo solicitante.', 'danger')
                return redirect(url_for('admin_usuarios'))

            cursor.execute("SELECT idUsuario FROM Usuario WHERE correoInstitucional = %s", (correo,))
            if cursor.fetchone():
                flash('Ese correo institucional ya está registrado.', 'danger')
                return redirect(url_for('admin_usuarios'))

            if matricula:
                cursor.execute("SELECT idUsuario FROM Usuario WHERE matricula = %s", (matricula,))
                if cursor.fetchone():
                    flash('Esa matrícula ya se encuentra registrada.', 'danger')
                    return redirect(url_for('admin_usuarios'))

            pw_hash = generate_password_hash(password)
            cursor.execute("""
                INSERT INTO Usuario (nombreCompleto, correoInstitucional, passwordHash, telefono, matricula, rol, estado)
                VALUES (%s, %s, %s, %s, %s, %s, 'activo')
            """, (nombre, correo, pw_hash, telefono, matricula, rol))
            conn.commit()
            flash(f'Usuario {nombre} registrado exitosamente.', 'success')
            return redirect(url_for('admin_usuarios'))

        cursor.execute("SELECT idUsuario, nombreCompleto, correoInstitucional, matricula, rol, estado FROM Usuario ORDER BY idUsuario DESC")
        usuarios = cursor.fetchall()
    except Exception as e:
        conn.rollback()
        flash(f'Error al gestionar usuarios: {e}', 'danger')
        usuarios = []
    finally:
        cursor.close()
        conn.close()

    return render_template('admin_usuarios.html', usuarios=usuarios)


@app.route('/admin/usuarios/eliminar/<int:id_usuario>', methods=['POST'])
@admin_required
def admin_eliminar_usuario(id_usuario):
    if id_usuario == session.get('usuario_id'):
        flash('No puedes eliminar tu propia cuenta mientras tienes la sesión activa.', 'danger')
        return redirect(url_for('admin_usuarios'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT COUNT(*) AS total FROM Prestamo WHERE idUsuario = %s AND estado IN ('activo', 'vencido')", (id_usuario,))
        if cursor.fetchone()['total'] > 0:
            flash('No se puede eliminar la cuenta porque tiene préstamos activos o vencidos sin devolver.', 'warning')
            return redirect(url_for('admin_usuarios'))

        cursor.execute("DELETE FROM IncidenciaSancion WHERE idUsuario = %s", (id_usuario,))
        cursor.execute("DELETE FROM Prestamo WHERE idUsuario = %s", (id_usuario,))
        cursor.execute("DELETE FROM Usuario WHERE idUsuario = %s", (id_usuario,))
        conn.commit()
        flash('Cuenta eliminada correctamente del sistema.', 'success')
    except Exception as e:
        conn.rollback()
        flash(f'Error al eliminar la cuenta: {e}', 'danger')
    finally:
        cursor.close()
        conn.close()
    return redirect(url_for('admin_usuarios'))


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

