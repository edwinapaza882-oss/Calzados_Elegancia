import sqlite3

class InventoryService:

    @staticmethod
    def _obtener_stock_minimo_configurado():
        """Obtiene el stock mínimo global configurado en el panel de administración."""
        try:
            conn = sqlite3.connect('instance/calzados.db', timeout=5.0)
            cursor = conn.cursor()
            cursor.execute("SELECT valor FROM configuraciones WHERE clave = 'stock_alerta_default'")
            res = cursor.fetchone()
            conn.close()
            return int(res[0]) if res else 3
        except Exception:
            return 3

    @staticmethod
    def obtener_todos_los_productos():
        conn = sqlite3.connect('instance/calzados.db', timeout=10.0)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM productos")
        productos = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return productos

    @staticmethod
    def verificar_alertas_stock_minimo():
        """Compara el stock de los productos contra el límite configurado globalmente."""
        stock_limite = InventoryService._obtener_stock_minimo_configurado()
        conn = sqlite3.connect('instance/calzados.db', timeout=10.0)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM productos WHERE stock <= ?", (stock_limite,))
        alertas = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return alertas

    @staticmethod
    def registrar_producto(data):
        conn = sqlite3.connect('instance/calzados.db', timeout=10.0)
        cursor = conn.cursor()
        stock_limite = InventoryService._obtener_stock_minimo_configurado()
        
        cursor.execute("""
            INSERT INTO productos (codigo_barras, modelo, categoria, marca, proveedor, talla, color, stock, stock_minimo, precio)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get('codigo_barras'),
            data.get('modelo'),
            data.get('categoria'),
            data.get('marca'),
            data.get('proveedor'),
            data.get('talla'),
            data.get('color'),
            data.get('stock'),
            stock_limite, # Se asigna el stock mínimo configurado globalmente
            data.get('precio')
        ))
        conn.commit()
        conn.close()