import io
import os
import shutil
import sqlite3
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify, current_app, send_file, g
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, HRFlowable
from app.services.sales_service import SalesService
from app.services.inventory_service import InventoryService
from app.utils.decorators import roles_required

sales_bp = Blueprint('sales', __name__)


def _db_path():
    return os.path.join(current_app.instance_path, 'calzados.db')


def _conectar():
    conn = sqlite3.connect(_db_path(), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _asegurar_columnas_cliente(cursor):
    cols = [c[1] for c in cursor.execute("PRAGMA table_info(ventas)").fetchall()]
    if 'cliente_nombre' not in cols:
        cursor.execute("ALTER TABLE ventas ADD COLUMN cliente_nombre TEXT DEFAULT 'S/N'")
    if 'cliente_nit' not in cols:
        cursor.execute("ALTER TABLE ventas ADD COLUMN cliente_nit TEXT DEFAULT '0'")


def _asegurar_columnas_usuarios(cursor):
    tablas = [t[0] for t in cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    if 'usuarios' in tablas:
        cols = [c[1] for c in cursor.execute("PRAGMA table_info(usuarios)").fetchall()]
        if 'activo' not in cols:
            cursor.execute("ALTER TABLE usuarios ADD COLUMN activo INTEGER DEFAULT 1")


def _config_valor(clave, por_defecto):
    try:
        if hasattr(g, 'config_global') and g.config_global:
            val = g.config_global.get(clave)
            if val is not None and str(val).strip() != '':
                return str(val).strip()
    except Exception:
        pass
    return por_defecto


def _extraer_fecha_iso(fecha_raw):
    if not fecha_raw:
        return ''
    s = str(fecha_raw).strip()
    if len(s) >= 10 and s[4] in ('-', '/') and s[7] in ('-', '/'):
        partes = s[:10].replace('/', '-').split('-')
        if len(partes) == 3 and len(partes[0]) == 4:
            return f"{partes[0]}-{partes[1].zfill(2)}-{partes[2].zfill(2)}"
    return ''


def _validar_y_descontar_stock_atomico(cursor, items):
    if not items or not isinstance(items, list):
        raise ValueError("La orden no contiene artículos válidos.")

    for item in items:
        prod_id = item.get('producto_id')
        try:
            cant = int(item.get('cantidad') or 0)
        except (TypeError, ValueError):
            cant = 0

        if not prod_id or cant <= 0:
            raise ValueError("Cantidad o producto inválido en la orden.")

        prod = cursor.execute(
            "SELECT id, modelo, stock FROM productos WHERE id = ?",
            (prod_id,)
        ).fetchone()
        if not prod:
            raise ValueError(f"El producto #{prod_id} no existe en el inventario.")

        stock_actual = int(prod['stock'] or 0)
        if stock_actual < cant:
            raise ValueError(
                f"Stock insuficiente para '{prod['modelo']}' (disponible: {stock_actual}, solicitado: {cant})."
            )

        cursor.execute(
            "UPDATE productos SET stock = stock - ? WHERE id = ? AND stock >= ?",
            (cant, prod_id, cant)
        )
        if cursor.rowcount == 0:
            raise ValueError(f"No se pudo descontar stock de '{prod['modelo']}' por concurrencia.")


@sales_bp.route('/ventas')
@login_required
@roles_required('Administrador', 'Vendedor', 'Almacen')
def vista_ventas():
    """Muestra el POS cargando todos los productos disponibles del inventario."""
    productos = InventoryService.obtener_todos_los_productos()
    return render_template('sales.html', productos=productos)


@sales_bp.route('/historial')
@login_required
@roles_required('Administrador', 'Vendedor', 'Almacen')
def vista_historial():
    historial = SalesService.obtener_historial_ventas()
    ranking = SalesService.obtener_ranking_comisiones()
    return render_template('historial.html', ventas=historial, ranking=ranking)


@sales_bp.route('/api/ventas', methods=['POST'])
@login_required
@roles_required('Administrador', 'Vendedor', 'Almacen')
def procesar_venta():
    data = request.json or {}
    items = data.get('items', [])
    metodo_pago = (data.get('metodo_pago') or 'Efectivo').strip()
    cliente_nombre = (data.get('cliente_nombre') or 'S/N').strip() or 'S/N'
    cliente_nit = (data.get('cliente_nit') or '0').strip() or '0'

    try:
        conn_check = _conectar()
        try:
            _validar_y_descontar_stock_atomico(conn_check.cursor(), items)
        finally:
            conn_check.close()

        resultado = SalesService.registrar_venta(items, metodo_pago, current_user.nombre)
        venta_id = resultado["venta_id"]

        conn = _conectar()
        try:
            cursor = conn.cursor()
            _asegurar_columnas_cliente(cursor)
            cursor.execute(
                "UPDATE ventas SET cliente_nombre = ?, cliente_nit = ? WHERE id = ?",
                (cliente_nombre, cliente_nit, venta_id)
            )
            conn.commit()
        finally:
            conn.close()

        return jsonify({
            "mensaje": "Venta procesada con éxito",
            "venta_id": venta_id,
            "total": resultado["total"],
            "cliente_nombre": cliente_nombre,
            "cliente_nit": cliente_nit
        }), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@sales_bp.route('/api/usuarios/editar/<int:user_id>', methods=['POST'])
@login_required
@roles_required('Administrador')
def editar_usuario_seguro(user_id):
    nombre = (request.form.get('nombre') or '').strip()
    email = (request.form.get('email') or '').strip()
    rol = (request.form.get('rol') or '').strip()
    password = (request.form.get('password') or '').strip()

    if not nombre or not email or rol not in ('Administrador', 'Almacen', 'Vendedor'):
        return jsonify({"error": "Datos de usuario o rol inválidos."}), 400

    if int(current_user.id) == int(user_id) and rol != 'Administrador':
        return jsonify({"error": "No puede quitarse su propio rol de Administrador."}), 400

    conn = _conectar()
    try:
        cursor = conn.cursor()
        _asegurar_columnas_usuarios(cursor)
        existe = cursor.execute("SELECT id FROM usuarios WHERE id = ?", (user_id,)).fetchone()
        if not existe:
            return jsonify({"error": "Usuario no encontrado."}), 404

        duplicado = cursor.execute(
            "SELECT id FROM usuarios WHERE email = ? AND id != ?",
            (email, user_id)
        ).fetchone()
        if duplicado:
            return jsonify({"error": "El correo electrónico ya está en uso por otra cuenta."}), 400

        if password:
            pw_hash = generate_password_hash(password)
            cursor.execute(
                "UPDATE usuarios SET nombre = ?, email = ?, rol = ?, password = ? WHERE id = ?",
                (nombre, email, rol, pw_hash, user_id)
            )
        else:
            cursor.execute(
                "UPDATE usuarios SET nombre = ?, email = ?, rol = ? WHERE id = ?",
                (nombre, email, rol, user_id)
            )
        conn.commit()
        return jsonify({"mensaje": "Usuario actualizado correctamente."}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()


@sales_bp.route('/api/usuarios/estado/<int:user_id>', methods=['POST'])
@login_required
@roles_required('Administrador')
def cambiar_estado_usuario(user_id):
    data = request.get_json(silent=True) or {}
    nuevo_estado = 1 if int(data.get('activo', 1)) == 1 else 0

    if int(current_user.id) == int(user_id) and nuevo_estado == 0:
        return jsonify({"error": "No puede suspender su propia cuenta activa."}), 400

    conn = _conectar()
    try:
        cursor = conn.cursor()
        _asegurar_columnas_usuarios(cursor)
        existe = cursor.execute("SELECT id, nombre FROM usuarios WHERE id = ?", (user_id,)).fetchone()
        if not existe:
            return jsonify({"error": "Usuario no encontrado."}), 404

        cursor.execute("UPDATE usuarios SET activo = ? WHERE id = ?", (nuevo_estado, user_id))
        conn.commit()
        estado_txt = "activado" if nuevo_estado == 1 else "suspendido"
        return jsonify({"mensaje": f"Usuario {existe['nombre']} {estado_txt} correctamente."}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        conn.close()


@sales_bp.route('/api/respaldo/db')
@login_required
@roles_required('Administrador')
def descargar_respaldo_db():
    origen = _db_path()
    if not os.path.exists(origen):
        return jsonify({"error": "Base de datos no encontrada."}), 404

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    respaldo_dir = os.path.join(current_app.instance_path, 'backups')
    os.makedirs(respaldo_dir, exist_ok=True)
    destino_copia = os.path.join(respaldo_dir, f"calzados_backup_{timestamp}.db")

    src_conn = sqlite3.connect(origen, timeout=30.0)
    dst_conn = sqlite3.connect(destino_copia, timeout=30.0)
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()

    return send_file(
        destino_copia,
        mimetype='application/x-sqlite3',
        as_attachment=True,
        download_name=f"calzados_backup_{timestamp}.db",
    )


@sales_bp.route('/api/ventas/<int:venta_id>/pdf')
@login_required
@roles_required('Administrador', 'Vendedor', 'Almacen')
def exportar_comprobante_venta_pdf(venta_id):
    conn = _conectar()
    try:
        cursor = conn.cursor()
        _asegurar_columnas_cliente(cursor)
        venta = cursor.execute("SELECT * FROM ventas WHERE id = ?", (venta_id,)).fetchone()
        if not venta:
            return jsonify({"error": "Venta no encontrada"}), 404

        venta_dict = dict(venta)
        detalles = [
            dict(r) for r in cursor.execute("""
                SELECT
                    d.cantidad,
                    d.precio_unitario,
                    COALESCE(p.modelo, 'Calzado') AS modelo,
                    COALESCE(p.marca, '') AS marca,
                    COALESCE(p.talla, '') AS talla,
                    COALESCE(p.color, '') AS color
                FROM detalle_ventas d
                LEFT JOIN productos p ON p.id = d.producto_id
                WHERE d.venta_id = ?
                ORDER BY d.id ASC
            """, (venta_id,)).fetchall()
        ]
    finally:
        conn.close()

    moneda = _config_valor('moneda', 'Bs.')
    empresa = _config_valor('nombre_empresa', 'Calzados Elegancia')
    nit_empresa = _config_valor('nit_ruc', '1029384019')
    pie_pagina = _config_valor('pie_ticket', 'Gracias por su preferencia')

    q_cliente = (request.args.get('cliente') or '').strip()
    q_nit = (request.args.get('nit') or '').strip()

    db_cliente = (venta_dict.get('cliente_nombre') or '').strip()
    db_nit = (venta_dict.get('cliente_nit') or '').strip()

    cliente_nombre = db_cliente if db_cliente and db_cliente != 'S/N' else (q_cliente or 'S/N')
    cliente_nit = db_nit if db_nit and db_nit != '0' else (q_nit or '0')

    metodo_pago = venta_dict.get('metodo_pago') or 'Efectivo'
    atendido_por = venta_dict.get('cajero') or getattr(current_user, 'nombre', 'Cajero')
    fecha_str = venta_dict.get('fecha') or datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    total_val = float(venta_dict.get('total') or 0.0)
    codigo_venta = f"#{venta_id:06d}"

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
    )

    styles = getSampleStyleSheet()

    membrete_style = ParagraphStyle(
        'MembreteStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12.5,
        textColor=colors.HexColor('#1c1917'),
        leading=15,
    )
    titulo_centro_style = ParagraphStyle(
        'TituloCentroStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13.5,
        textColor=colors.HexColor('#78350f'),
        alignment=1,
        spaceBefore=4,
        spaceAfter=4,
    )
    meta_label = ParagraphStyle(
        'MetaLabel',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        textColor=colors.HexColor('#57534e'),
    )
    meta_val = ParagraphStyle(
        'MetaVal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        textColor=colors.HexColor('#1c1917'),
    )
    pie_style = ParagraphStyle(
        'PieStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=9.5,
        textColor=colors.HexColor('#44403c'),
        alignment=1,
        spaceBefore=8,
    )

    membrete_tabla = Table(
        [[Paragraph(f"{empresa}<br/><font size='8' color='#78716c'>NIT: {nit_empresa}</font>", membrete_style)]],
        colWidths=[180 * mm],
    )
    membrete_tabla.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#fafaf9')),
        ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor('#d6d3d1')),
        ('LINEBELOW', (0, 0), (-1, -1), 2, colors.HexColor('#b45309')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
    ]))

    elementos = [
        membrete_tabla,
        Paragraph("COMPROBANTE DE VENTA", titulo_centro_style),
        Spacer(1, 2 * mm),
    ]

    datos_venta = Table(
        [
            [
                Paragraph("Código:", meta_label),
                Paragraph(codigo_venta, meta_val),
                Paragraph("Fecha y Hora:", meta_label),
                Paragraph(str(fecha_str), meta_val),
            ],
            [
                Paragraph("Atendido por:", meta_label),
                Paragraph(str(atendido_por), meta_val),
                Paragraph("Método de Pago:", meta_label),
                Paragraph(str(metodo_pago), meta_val),
            ],
            [
                Paragraph("Cliente / Razón Social:", meta_label),
                Paragraph(str(cliente_nombre), meta_val),
                Paragraph("CI / NIT:", meta_label),
                Paragraph(str(cliente_nit), meta_val),
            ],
        ],
        colWidths=[34 * mm, 56 * mm, 30 * mm, 60 * mm],
    )
    datos_venta.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.white),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#e7e5e4')),
        ('INNERGRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#f5f5f4')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))

    elementos.extend([datos_venta, Spacer(1, 5 * mm)])

    filas = [["Calzado", "Talla / Color", "Cant.", f"P. Unit. ({moneda})", f"Subtotal ({moneda})"]]
    for d in detalles:
        cant = int(d.get('cantidad') or 0)
        p_unit = float(d.get('precio_unitario') or 0.0)
        sub = round(cant * p_unit, 2)
        desc = f"{d.get('modelo', '')} ({d.get('marca', '')})" if d.get('marca') else str(d.get('modelo', ''))
        tc = f"T.{d.get('talla', '')} / {d.get('color', '')}".strip(" /")
        filas.append([desc, tc, str(cant), f"{p_unit:,.2f}", f"{sub:,.2f}"])

    filas.append(["", "", "", "TOTAL:", f"{moneda} {total_val:,.2f}"])

    tabla = Table(filas, colWidths=[68 * mm, 36 * mm, 18 * mm, 28 * mm, 30 * mm])
    tabla.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1c1917')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#fef3c7')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8.5),
        ('FONTSIZE', (0, 1), (-1, -2), 8.5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#fafaf9')]),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#fef3c7')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, -1), (-1, -1), 9.5),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d6d3d1')),
        ('ALIGN', (2, 1), (2, -2), 'CENTER'),
        ('ALIGN', (3, 1), (-1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))

    elementos.extend([
        tabla,
        Spacer(1, 6 * mm),
        HRFlowable(width="100%", thickness=0.6, color=colors.HexColor('#d6d3d1')),
        Paragraph(pie_pagina, pie_style),
    ])

    doc.build(elementos)
    buffer.seek(0)
    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f"comprobante_venta_{venta_id}_{datetime.now().strftime('%Y%m%d')}.pdf",
    )


@sales_bp.route('/api/historial/pdf')
@login_required
@roles_required('Administrador', 'Vendedor', 'Almacen')
def exportar_reporte_historial_pdf():
    desde = (request.args.get('desde') or '').strip()
    hasta = (request.args.get('hasta') or '').strip()
    vendedor = (request.args.get('vendedor') or '').strip().lower()
    metodo = (request.args.get('metodo') or '').strip().lower()
    q = (request.args.get('q') or '').strip().lower()

    conn = _conectar()
    try:
        cursor = conn.cursor()
        _asegurar_columnas_cliente(cursor)
        rows = [dict(r) for r in cursor.execute("SELECT * FROM ventas ORDER BY fecha DESC, id DESC").fetchall()]
    finally:
        conn.close()

    filtradas = []
    for r in rows:
        f_iso = _extraer_fecha_iso(r.get('fecha'))
        if desde and (not f_iso or f_iso < desde):
            continue
        if hasta and (not f_iso or f_iso > hasta):
            continue

        cajero_r = (r.get('cajero') or '').strip().lower()
        if vendedor and vendedor != cajero_r and vendedor not in cajero_r:
            continue

        metodo_r = (r.get('metodo_pago') or '').strip().lower()
        if metodo and metodo not in metodo_r:
            continue

        razon_r = (r.get('cliente_nombre') or 'S/N').strip()
        doc_r = (r.get('cliente_nit') or '0').strip()
        if razon_r.lower() == 'consumidor final':
            razon_r = 'S/N'

        blob = f"{r.get('id', '')} {r.get('fecha', '')} {razon_r} {doc_r} {r.get('cajero', '')} {r.get('metodo_pago', '')}".lower()
        if q and q not in blob:
            continue

        r['_razon_social'] = razon_r or 'S/N'
        r['_ci_nit'] = doc_r or '0'
        filtradas.append(r)

    moneda = _config_valor('moneda', 'Bs.')
    empresa = _config_valor('nombre_empresa', 'Calzados Elegancia')
    nit_empresa = _config_valor('nit_ruc', '1029384019')
    pie_pagina = _config_valor('pie_ticket', 'Gracias por su preferencia')

    total_vendido = round(sum(float(x.get('total') or 0.0) for x in filtradas), 2)
    total_comision = round(total_vendido * 0.05, 2)
    cant_ventas = len(filtradas)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=14 * mm,
        leftMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()
    membrete_style = ParagraphStyle(
        'HistMembrete',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        textColor=colors.HexColor('#1c1917'),
        leading=16,
    )
    titulo_style = ParagraphStyle(
        'HistTitulo',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        textColor=colors.HexColor('#78350f'),
        alignment=2,
        leading=16,
    )
    sub_style = ParagraphStyle(
        'HistSub',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        textColor=colors.HexColor('#57534e'),
        spaceAfter=6,
    )
    pie_style = ParagraphStyle(
        'HistPie',
        parent=styles['Normal'],
        fontName='Helvetica-Oblique',
        fontSize=9,
        textColor=colors.HexColor('#44403c'),
        alignment=1,
        spaceBefore=8,
    )

    cabecera = Table(
        [[
            Paragraph(f"{empresa}<br/><font size='8' color='#78716c'>NIT: {nit_empresa}</font>", membrete_style),
            Paragraph(
                f"REPORTE DE VENTAS Y COMISIONES (5%)<br/><font size='8.5' color='#44403c'>Emitido: {datetime.now().strftime('%Y-%m-%d %H:%M')}</font>",
                titulo_style,
            ),
        ]],
        colWidths=[135 * mm, 134 * mm],
    )
    cabecera.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#fafaf9')),
        ('BOX', (0, 0), (-1, -1), 0.75, colors.HexColor('#d6d3d1')),
        ('LINEBELOW', (0, 0), (-1, -1), 2, colors.HexColor('#b45309')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
    ]))

    kpi_tabla = Table(
        [[
            Paragraph(f"<font size='8' color='#78716c'><b>TRANSACCIONES</b></font><br/><font size='12'><b>{cant_ventas}</b></font>", styles['Normal']),
            Paragraph(f"<font size='8' color='#78716c'><b>TOTAL VENDIDO</b></font><br/><font size='12' color='#047857'><b>{moneda} {total_vendido:,.2f}</b></font>", styles['Normal']),
            Paragraph(f"<font size='8' color='#78716c'><b>COMISIONES (5%)</b></font><br/><font size='12' color='#b45309'><b>{moneda} {total_comision:,.2f}</b></font>", styles['Normal']),
        ]],
        colWidths=[89 * mm, 90 * mm, 90 * mm],
    )
    kpi_tabla.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.white),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#d6d3d1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#e7e5e4')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('RIGHTPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))

    filtro_txt = (
        f"Filtros aplicados — Desde: {desde or 'Inicio'} | Hasta: {hasta or 'Actualidad'} | "
        f"Vendedor: {request.args.get('vendedor') or 'Todos'} | Método: {request.args.get('metodo') or 'Todos'} | "
        f"Búsqueda: {request.args.get('q') or 'Ninguna'}"
    )

    filas = [[
        "Nº Venta",
        "Fecha y Hora",
        "Razón Social / Cliente",
        "CI / NIT",
        "Vendedor",
        "Método de Pago",
        f"Total ({moneda})",
        f"Comisión 5% ({moneda})",
    ]]

    for x in filtradas:
        m = float(x.get('total') or 0.0)
        com = round(m * 0.05, 2)
        filas.append([
            f"#{x.get('id')}",
            str(x.get('fecha') or ''),
            str(x.get('_razon_social') or 'S/N'),
            str(x.get('_ci_nit') or '0'),
            str(x.get('cajero') or ''),
            str(x.get('metodo_pago') or ''),
            f"{m:,.2f}",
            f"{com:,.2f}",
        ])

    filas.append([
        "", "", "", "", "", "TOTALES:",
        f"{moneda} {total_vendido:,.2f}",
        f"{moneda} {total_comision:,.2f}",
    ])

    tabla = Table(filas, colWidths=[20 * mm, 36 * mm, 58 * mm, 28 * mm, 36 * mm, 33 * mm, 29 * mm, 29 * mm])
    tabla.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1c1917')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#fef3c7')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8),
        ('FONTSIZE', (0, 1), (-1, -2), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#fafaf9')]),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#fef3c7')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, -1), (-1, -1), 8.5),
        ('GRID', (0, 0), (-1, -1), 0.45, colors.HexColor('#d6d3d1')),
        ('ALIGN', (0, 1), (0, -2), 'CENTER'),
        ('ALIGN', (6, 1), (-1, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))

    elementos = [
        cabecera,
        Spacer(1, 4 * mm),
        Paragraph(filtro_txt, sub_style),
        kpi_tabla,
        Spacer(1, 5 * mm),
        tabla,
        Spacer(1, 6 * mm),
        HRFlowable(width="100%", thickness=0.6, color=colors.HexColor('#d6d3d1')),
        Paragraph(pie_pagina, pie_style),
    ]

    doc.build(elementos)
    buffer.seek(0)
    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f"reporte_ventas_comisiones_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
    )