import io
import os
import sqlite3
import uuid
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify, current_app, send_file, g
from flask_login import login_required
from werkzeug.utils import secure_filename
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from app.services.inventory_service import InventoryService
from app.utils.decorators import roles_required

inv_bp = Blueprint('inv', __name__)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif'}


def _db_path():
    return os.path.join(current_app.instance_path, 'calzados.db')


def _conectar():
    conn = sqlite3.connect(_db_path(), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _guardar_imagen(file_storage, prefijo):
    if not file_storage or not file_storage.filename:
        return None
    nombre_limpio = secure_filename(file_storage.filename)
    ext = nombre_limpio.rsplit('.', 1)[1].lower() if '.' in nombre_limpio else ''
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Formato de imagen no válido. Usa PNG, JPG, JPEG, WEBP o GIF.")

    nombre_archivo = f"{prefijo}_{uuid.uuid4().hex[:8]}_{nombre_limpio}"
    folder_upload = os.path.join(current_app.root_path, 'static', 'uploads')
    os.makedirs(folder_upload, exist_ok=True)
    file_storage.save(os.path.join(folder_upload, nombre_archivo))
    return nombre_archivo


def _obtener_moneda():
    try:
        if hasattr(g, 'config_global') and g.config_global:
            return g.config_global.get('moneda', 'Bs.')
    except Exception:
        pass
    return 'Bs.'


def _obtener_kpis_dashboard(cursor):
    total_ventas = 0.0
    total_transacciones = 0
    total_stock = 0

    try:
        row_ventas = cursor.execute("""
            SELECT
                COALESCE(SUM(total), 0.0) AS total_ventas,
                COUNT(*) AS total_transacciones
            FROM ventas
        """).fetchone()
        if row_ventas:
            total_ventas = float(row_ventas['total_ventas'] or 0.0)
            total_transacciones = int(row_ventas['total_transacciones'] or 0)
    except sqlite3.OperationalError:
        pass

    try:
        row_stock = cursor.execute("""
            SELECT COALESCE(SUM(stock), 0) AS total_stock
            FROM productos
        """).fetchone()
        if row_stock:
            total_stock = int(row_stock['total_stock'] or 0)
    except sqlite3.OperationalError:
        pass

    return {
        "total_ventas": total_ventas,
        "total_transacciones": total_transacciones,
        "total_stock": total_stock,
    }


def _generar_pdf_inventario(productos, titulo_reporte, subtitulo_extra, moneda, color_encabezado='#1c1917'):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    styles = getSampleStyleSheet()
    titulo_style = ParagraphStyle(
        'TituloInv',
        parent=styles['Heading1'],
        fontSize=15,
        textColor=colors.HexColor('#1c1917'),
        spaceAfter=3,
    )
    sub_style = ParagraphStyle(
        'SubInv',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#57534e'),
        spaceAfter=10,
    )

    total_unidades = sum(int(p.get('stock') or 0) for p in productos)
    valor_inventario = sum((int(p.get('stock') or 0)) * (float(p.get('precio') or 0.0)) for p in productos)

    elementos = [
        Paragraph(f"Calzados Elegancia — {titulo_reporte}", titulo_style),
        Paragraph(
            f"{subtitulo_extra}  |  Emitido: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}  |  "
            f"Modelos: {len(productos)}  |  Unidades: {total_unidades}  |  Valor Stock: {moneda} {valor_inventario:,.2f}",
            sub_style,
        ),
    ]

    filas = [["ID", "Modelo", "Marca", "Categoría", "Talla / Color", "Stock", f"Precio ({moneda})"]]
    if productos:
        for p in productos:
            filas.append([
                f"#{p.get('id', '')}",
                str(p.get('modelo') or ''),
                str(p.get('marca') or ''),
                str(p.get('categoria') or ''),
                f"T.{p.get('talla') or ''} / {p.get('color') or ''}",
                str(p.get('stock') or 0),
                f"{float(p.get('precio') or 0.0):,.2f}",
            ])
    else:
        filas.append(["-", "Sin artículos en este reporte", "-", "-", "-", "0", "0.00"])

    tabla = Table(filas, colWidths=[14 * mm, 52 * mm, 28 * mm, 22 * mm, 36 * mm, 16 * mm, 20 * mm])
    tabla.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor(color_encabezado)),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#fef3c7') if color_encabezado == '#1c1917' else colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8.5),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fafaf9')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d6d3d1')),
        ('ALIGN', (5, 1), (5, -1), 'CENTER'),
        ('ALIGN', (6, 1), (6, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    elementos.append(tabla)

    doc.build(elementos)
    buffer.seek(0)
    return buffer


@inv_bp.route('/')
@login_required
def dashboard():
    conn = _conectar()
    try:
        cursor = conn.cursor()
        kpis = _obtener_kpis_dashboard(cursor)

        promociones = []
        try:
            cursor.execute("SELECT * FROM promociones WHERE activo = 1 ORDER BY id DESC")
            promociones = [dict(row) for row in cursor.fetchall()]
        except sqlite3.OperationalError:
            promociones = []
    finally:
        conn.close()

    alertas = InventoryService.verificar_alertas_stock_minimo()
    return render_template(
        'dashboard.html',
        promociones=promociones,
        alertas=alertas,
        total_ventas=kpis["total_ventas"],
        total_transacciones=kpis["total_transacciones"],
        total_stock=kpis["total_stock"],
    )


@inv_bp.route('/api/reportes/dashboard-pdf')
@login_required
@roles_required('Administrador', 'Almacen', 'Vendedor')
def exportar_dashboard_pdf():
    conn = _conectar()
    try:
        cursor = conn.cursor()
        kpis = _obtener_kpis_dashboard(cursor)

        try:
            ultimas_ventas = [
                dict(r) for r in cursor.execute("""
                    SELECT id, fecha, total, metodo_pago, cajero
                    FROM ventas
                    ORDER BY id DESC
                    LIMIT 15
                """).fetchall()
            ]
        except sqlite3.OperationalError:
            ultimas_ventas = []

        try:
            resumen_categorias = [
                dict(r) for r in cursor.execute("""
                    SELECT
                        COALESCE(categoria, 'Sin categoría') AS categoria,
                        COUNT(*) AS modelos,
                        COALESCE(SUM(stock), 0) AS unidades
                    FROM productos
                    GROUP BY COALESCE(categoria, 'Sin categoría')
                    ORDER BY unidades DESC
                """).fetchall()
            ]
        except sqlite3.OperationalError:
            resumen_categorias = []
    finally:
        conn.close()

    moneda = _obtener_moneda()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()
    titulo_style = ParagraphStyle(
        'TituloElegancia',
        parent=styles['Heading1'],
        fontSize=16,
        textColor=colors.HexColor('#1c1917'),
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        'SubElegancia',
        parent=styles['Normal'],
        fontSize=9.5,
        textColor=colors.HexColor('#57534e'),
        spaceAfter=12,
    )
    sec_style = ParagraphStyle(
        'SecElegancia',
        parent=styles['Heading2'],
        fontSize=11.5,
        textColor=colors.HexColor('#92400e'),
        spaceBefore=10,
        spaceAfter=6,
    )

    elementos = [
        Paragraph("Calzados Elegancia — Reporte Ejecutivo de Panel Principal", titulo_style),
        Paragraph(f"Fecha de emisión: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}", sub_style),
    ]

    kpi_table = Table(
        [
            ["Ingresos Totales", "Transacciones POS", "Inventario Disponible"],
            [
                f"{moneda} {kpis['total_ventas']:,.2f}",
                f"{kpis['total_transacciones']} Notas",
                f"{kpis['total_stock']} Unids.",
            ],
        ],
        colWidths=[60 * mm, 60 * mm, 60 * mm],
    )
    kpi_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1c1917')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#fef3c7')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9.5),
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#fafaf9')),
        ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 1), (-1, 1), 12),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.75, colors.HexColor('#d6d3d1')),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    elementos.extend([kpi_table, Spacer(1, 6 * mm)])

    elementos.append(Paragraph("Resumen de Stock por Categoría", sec_style))
    cat_rows = [["Categoría", "Modelos", "Unidades en Stock"]]
    if resumen_categorias:
        for c in resumen_categorias:
            cat_rows.append([str(c['categoria']), str(c['modelos']), str(c['unidades'])])
    else:
        cat_rows.append(["Sin productos registrados", "0", "0"])

    cat_table = Table(cat_rows, colWidths=[90 * mm, 45 * mm, 45 * mm])
    cat_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#92400e')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fafaf9')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d6d3d1')),
        ('ALIGN', (1, 1), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elementos.extend([cat_table, Spacer(1, 6 * mm)])

    elementos.append(Paragraph("Últimas Ventas Registradas", sec_style))
    ventas_rows = [["Nº", "Fecha", "Vendedor/Cajero", "Método", f"Total ({moneda})"]]
    if ultimas_ventas:
        for v in ultimas_ventas:
            ventas_rows.append([
                f"#{v['id']}",
                str(v['fecha'] or ''),
                str(v['cajero'] or ''),
                str(v['metodo_pago'] or ''),
                f"{float(v['total'] or 0.0):,.2f}",
            ])
    else:
        ventas_rows.append(["-", "Sin ventas registradas", "-", "-", "0.00"])

    ventas_table = Table(ventas_rows, colWidths=[18 * mm, 44 * mm, 46 * mm, 36 * mm, 36 * mm])
    ventas_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1c1917')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#fef3c7')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8.5),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fafaf9')]),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#d6d3d1')),
        ('ALIGN', (-1, 1), (-1, -1), 'RIGHT'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    elementos.append(ventas_table)

    doc.build(elementos)
    buffer.seek(0)
    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f"reporte_dashboard_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
    )


@inv_bp.route('/api/inventario/pdf')
@login_required
@roles_required('Administrador', 'Almacen', 'Vendedor')
def exportar_inventario_pdf():
    productos = [dict(p) for p in (InventoryService.obtener_todos_los_productos() or [])]
    buffer = _generar_pdf_inventario(
        productos,
        titulo_reporte="Catálogo General de Inventario",
        subtitulo_extra="Todos los calzados registrados",
        moneda=_obtener_moneda(),
        color_encabezado='#1c1917',
    )
    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f"catalogo_inventario_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
    )


@inv_bp.route('/api/inventario/critico/pdf')
@login_required
@roles_required('Administrador', 'Almacen', 'Vendedor')
def exportar_stock_critico_pdf():
    todos = [dict(p) for p in (InventoryService.obtener_todos_los_productos() or [])]
    criticos = [
        p for p in todos
        if int(p.get('stock') or 0) <= int(p.get('stock_minimo') if p.get('stock_minimo') is not None else 3)
    ]
    buffer = _generar_pdf_inventario(
        criticos,
        titulo_reporte="Reporte de Inventario Crítico / Stock Bajo",
        subtitulo_extra="Artículos agotados o en stock mínimo",
        moneda=_obtener_moneda(),
        color_encabezado='#991b1b',
    )
    return send_file(
        buffer,
        mimetype='application/pdf',
        as_attachment=True,
        download_name=f"inventario_critico_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
    )


@inv_bp.route('/api/publicidad/crear', methods=['POST'])
@login_required
@roles_required('Administrador')
def crear_publicidad():
    conn = None
    try:
        titulo = (request.form.get('titulo') or '').strip()
        descripcion = (request.form.get('descripcion') or '').strip()
        if not titulo:
            return jsonify({"error": "El título de la campaña es obligatorio."}), 400

        imagen = _guardar_imagen(request.files.get('imagen'), "promo")
        conn = _conectar()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO promociones (titulo, descripcion, imagen, activo) VALUES (?, ?, ?, 1)",
            (titulo, descripcion, imagen),
        )
        conn.commit()
        return jsonify({"mensaje": "Publicidad guardada con éxito"}), 201
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        if conn:
            conn.close()


@inv_bp.route('/api/publicidad/editar/<int:id>', methods=['POST'])
@login_required
@roles_required('Administrador')
def editar_publicidad(id):
    conn = None
    try:
        titulo = (request.form.get('titulo') or '').strip()
        descripcion = (request.form.get('descripcion') or '').strip()
        if not titulo:
            return jsonify({"error": "El título de la campaña es obligatorio."}), 400

        imagen = _guardar_imagen(request.files.get('imagen'), f"promo_{id}")
        conn = _conectar()
        cursor = conn.cursor()
        actual = cursor.execute("SELECT imagen FROM promociones WHERE id = ?", (id,)).fetchone()
        if not actual:
            return jsonify({"error": "Publicidad no encontrada"}), 404

        if imagen:
            cursor.execute(
                "UPDATE promociones SET titulo = ?, descripcion = ?, imagen = ? WHERE id = ?",
                (titulo, descripcion, imagen, id),
            )
        else:
            cursor.execute(
                "UPDATE promociones SET titulo = ?, descripcion = ? WHERE id = ?",
                (titulo, descripcion, id),
            )
        conn.commit()
        return jsonify({"mensaje": "Publicidad actualizada"}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        if conn:
            conn.close()


@inv_bp.route('/api/publicidad/eliminar/<int:id>', methods=['POST'])
@login_required
@roles_required('Administrador')
def eliminar_publicidad(id):
    conn = None
    try:
        conn = _conectar()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM promociones WHERE id = ?", (id,))
        conn.commit()
        return jsonify({"mensaje": "Publicidad eliminada"}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        if conn:
            conn.close()


@inv_bp.route('/inventario')
@login_required
@roles_required('Administrador', 'Almacen', 'Vendedor')
def vista_inventario():
    productos = InventoryService.obtener_todos_los_productos()
    alertas = InventoryService.verificar_alertas_stock_minimo()
    return render_template('inventory.html', productos=productos, alertas=alertas)


@inv_bp.route('/api/productos/crear', methods=['POST'])
@login_required
@roles_required('Administrador', 'Almacen')
def crear_producto():
    try:
        nombre_archivo = _guardar_imagen(request.files.get('imagen'), "prod") or 'default_shoe.png'

        codigo_barras = (request.form.get('codigo_barras') or '').strip()
        if not codigo_barras:
            codigo_barras = f"CB-{uuid.uuid4().hex[:10].upper()}"

        proveedor = (request.form.get('proveedor') or '').strip() or 'General'

        data = {
            'codigo_barras': codigo_barras,
            'modelo': request.form.get('modelo'),
            'categoria': request.form.get('categoria'),
            'marca': request.form.get('marca'),
            'proveedor': proveedor,
            'talla': request.form.get('talla'),
            'color': request.form.get('color'),
            'stock': int(request.form.get('stock', 0)),
            'stock_minimo': 3,
            'precio': float(request.form.get('precio', 0.0)),
            'imagen': nombre_archivo
        }
        InventoryService.registrar_producto(data)
        return jsonify({"mensaje": "Producto registrado con éxito", "imagen": nombre_archivo}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@inv_bp.route('/api/productos/editar/<int:id>', methods=['POST'])
@login_required
@roles_required('Administrador')
def editar_producto(id):
    conn = None
    try:
        nombre_archivo = _guardar_imagen(request.files.get('imagen'), f"prod_{id}")

        conn = _conectar()
        cursor = conn.cursor()

        actual = cursor.execute(
            "SELECT codigo_barras, proveedor, imagen FROM productos WHERE id = ?",
            (id,)
        ).fetchone()
        if not actual:
            return jsonify({"error": "Producto no encontrado"}), 404

        codigo_barras = (request.form.get('codigo_barras') or '').strip() or actual['codigo_barras']
        proveedor = (request.form.get('proveedor') or '').strip() or actual['proveedor'] or 'General'

        if nombre_archivo:
            cursor.execute("""
                UPDATE productos 
                SET codigo_barras = ?, modelo = ?, categoria = ?, marca = ?, proveedor = ?,
                    talla = ?, color = ?, stock = ?, precio = ?, imagen = ?
                WHERE id = ?
            """, (
                codigo_barras,
                request.form.get('modelo'),
                request.form.get('categoria'),
                request.form.get('marca'),
                proveedor,
                request.form.get('talla'),
                request.form.get('color'),
                int(request.form.get('stock', 0)),
                float(request.form.get('precio', 0.0)),
                nombre_archivo,
                id
            ))
        else:
            cursor.execute("""
                UPDATE productos 
                SET codigo_barras = ?, modelo = ?, categoria = ?, marca = ?, proveedor = ?,
                    talla = ?, color = ?, stock = ?, precio = ?
                WHERE id = ?
            """, (
                codigo_barras,
                request.form.get('modelo'),
                request.form.get('categoria'),
                request.form.get('marca'),
                proveedor,
                request.form.get('talla'),
                request.form.get('color'),
                int(request.form.get('stock', 0)),
                float(request.form.get('precio', 0.0)),
                id
            ))

        conn.commit()
        return jsonify({
            "mensaje": "Producto actualizado correctamente",
            "imagen": nombre_archivo or actual['imagen']
        }), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        if conn:
            conn.close()


@inv_bp.route('/api/productos/eliminar/<int:id>', methods=['DELETE'])
@login_required
@roles_required('Administrador')
def eliminar_producto(id):
    conn = None
    try:
        conn = _conectar()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM productos WHERE id = ?", (id,))
        conn.commit()
        return jsonify({"mensaje": "Producto eliminado correctamente"}), 200
    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": str(e)}), 400
    finally:
        if conn:
            conn.close()