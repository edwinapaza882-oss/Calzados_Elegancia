import sqlite3

class ProductRepository:
    
    @staticmethod
    def obtener_todos():
        conn = sqlite3.connect('instance/calzados.db', timeout=10.0)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM productos")
        productos = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return productos

    @staticmethod
    def obtener_alertas_stock_minimo():
        conn = sqlite3.connect('instance/calzados.db', timeout=10.0)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM productos WHERE stock <= stock_minimo")
        alertas = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return alertas

    @staticmethod
    def insertar_producto(data):
        """Método requerido por el servicio para registrar nuevos calzados."""
        conn = sqlite3.connect('instance/calzados.db', timeout=10.0)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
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
                data.get('stock_minimo', 3),
                data.get('precio')
            ))
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    # Alias por si tu código en otra parte llama a .crear()
    @staticmethod
    def crear(data):
        return ProductRepository.insertar_producto(data)