import os
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required
from werkzeug.utils import secure_filename
from app.services.inventory_service import InventoryService
from app.utils.decorators import roles_required
import sqlite3

inv_bp = Blueprint('inv', __name__)

@inv_bp.route('/')
@login_required
def dashboard():
    from app.models.database import get_db
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM promociones WHERE activo = 1")
    promociones = [dict(row) for row in cursor.fetchall()]
    conn.close()

    alertas = InventoryService.verificar_alertas_stock_minimo()
    return render_template('dashboard.html', promociones=promociones, alertas=alertas)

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
        # Procesar subida de imagen local
        nombre_archivo = None
        if 'imagen' in request.files:
            file = request.files['imagen']
            if file and file.filename != '':
                nombre_archivo = secure_filename(f"prod_{file.filename}")
                folder_upload = os.path.join(current_app.root_path, 'static', 'uploads')
                os.makedirs(folder_upload, exist_ok=True)
                file.save(os.path.join(folder_upload, nombre_archivo))

        data = {
            'codigo_barras': request.form.get('codigo_barras'),
            'modelo': request.form.get('modelo'),
            'categoria': request.form.get('categoria'),
            'marca': request.form.get('marca'),
            'proveedor': request.form.get('proveedor'),
            'talla': request.form.get('talla'),
            'color': request.form.get('color'),
            'stock': int(request.form.get('stock', 0)),
            'stock_minimo': 3,
            'precio': float(request.form.get('precio', 0.0)),
            'imagen': nombre_archivo
        }
        InventoryService.registrar_producto(data)
        return jsonify({"mensaje": "Producto registrado con éxito"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@inv_bp.route('/api/productos/editar/<int:id>', methods=['POST'])
@login_required
@roles_required('Administrador')
def editar_producto(id):
    try:
        # Procesar nueva imagen en edición si se adjuntó
        nombre_archivo = None
        if 'imagen' in request.files:
            file = request.files['imagen']
            if file and file.filename != '':
                nombre_archivo = secure_filename(f"prod_{id}_{file.filename}")
                folder_upload = os.path.join(current_app.root_path, 'static', 'uploads')
                os.makedirs(folder_upload, exist_ok=True)
                file.save(os.path.join(folder_upload, nombre_archivo))

        conn = sqlite3.connect('instance/calzados.db', timeout=10.0)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        if nombre_archivo:
            # Si subió una nueva imagen, actualizamos también el campo imagen
            cursor.execute("""
                UPDATE productos 
                SET codigo_barras = ?, modelo = ?, categoria = ?, marca = ?, proveedor = ?, talla = ?, color = ?, stock = ?, precio = ?, imagen = ?
                WHERE id = ?
            """, (
                request.form.get('codigo_barras'),
                request.form.get('modelo'),
                request.form.get('categoria'),
                request.form.get('marca'),
                request.form.get('proveedor'),
                request.form.get('talla'),
                request.form.get('color'),
                int(request.form.get('stock', 0)),
                float(request.form.get('precio', 0.0)),
                nombre_archivo,
                id
            ))
        else:
            # Si no subió imagen nueva, mantenemos la anterior en la base de datos
            cursor.execute("""
                UPDATE productos 
                SET codigo_barras = ?, modelo = ?, categoria = ?, marca = ?, proveedor = ?, talla = ?, color = ?, stock = ?, precio = ?
                WHERE id = ?
            """, (
                request.form.get('codigo_barras'),
                request.form.get('modelo'),
                request.form.get('categoria'),
                request.form.get('marca'),
                request.form.get('proveedor'),
                request.form.get('talla'),
                request.form.get('color'),
                int(request.form.get('stock', 0)),
                float(request.form.get('precio', 0.0)),
                id
            ))

        conn.commit()
        conn.close()
        return jsonify({"mensaje": "Producto actualizado correctamente"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@inv_bp.route('/api/productos/eliminar/<int:id>', methods=['DELETE'])
@login_required
@roles_required('Administrador')
def eliminar_producto(id):
    try:
        conn = sqlite3.connect('instance/calzados.db', timeout=10.0)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM productos WHERE id = ?", (id,))
        conn.commit()
        conn.close()
        return jsonify({"mensaje": "Producto eliminado correctamente"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400