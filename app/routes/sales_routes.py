from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from app.services.sales_service import SalesService
from app.services.inventory_service import InventoryService
from app.utils.decorators import roles_required

sales_bp = Blueprint('sales', __name__)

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
    data = request.json
    items = data.get('items', [])
    metodo_pago = data.get('metodo_pago', 'Efectivo')
    
    try:
        resultado = SalesService.registrar_venta(items, metodo_pago, current_user.nombre)
        return jsonify({
            "mensaje": "Venta procesada con éxito",
            "venta_id": resultado["venta_id"],
            "total": resultado["total"]
        }), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400