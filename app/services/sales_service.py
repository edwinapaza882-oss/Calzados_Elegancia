from app.models.database import get_db
from datetime import datetime

class SalesService:
    @staticmethod
    def registrar_venta(items, metodo_pago, nombre_cajero):
        if not items:
            raise ValueError("No hay productos en el carrito.")

        total = sum(float(item['cantidad']) * float(item['precio']) for item in items)
        fecha_actual = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        conn = get_db()
        cursor = conn.cursor()
        try:
            cursor.execute("BEGIN TRANSACTION")
            cursor.execute('INSERT INTO ventas (fecha, total, metodo_pago, cajero) VALUES (?, ?, ?, ?)', 
                           (fecha_actual, total, metodo_pago, nombre_cajero))
            venta_id = cursor.lastrowid

            for item in items:
                cursor.execute('INSERT INTO detalle_ventas (venta_id, producto_id, cantidad, precio_unitario) VALUES (?, ?, ?, ?)',
                               (venta_id, item['producto_id'], item['cantidad'], item['precio']))
                cursor.execute('UPDATE productos SET stock = stock - ? WHERE id = ? AND stock >= ?',
                               (item['cantidad'], item['producto_id'], item['cantidad']))
                if cursor.rowcount == 0:
                    raise ValueError(f"Stock insuficiente para producto ID {item['producto_id']}")

            conn.commit()
            return {"venta_id": venta_id, "total": total}
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    @staticmethod
    def obtener_historial_ventas():
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM ventas ORDER BY fecha DESC")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @staticmethod
    def obtener_ranking_comisiones():
        """Calcula el total vendido por cada cajero y su comisión (ej. 5%)."""
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT cajero, COUNT(id) as total_ventas, SUM(total) as monto_total
            FROM ventas
            GROUP BY cajero
            ORDER BY monto_total DESC
        ''')
        rows = cursor.fetchall()
        conn.close()
        
        ranking = []
        for r in rows:
            monto = r['monto_total'] or 0
            comision = monto * 0.05  # Comisión del 5% por ventas
            ranking.append({
                "cajero": r['cajero'],
                "total_ventas": r['total_ventas'],
                "monto_total": monto,
                "comision": comision
            })
        return ranking