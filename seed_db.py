import os
import sqlite3
import sys

DB_PATH = os.path.join('instance', 'calzados.db')

# Tupla: (codigo_barras, modelo, categoria, marca, proveedor, talla, color, stock, stock_minimo, precio)
productos_masivos = [
    # ==========================================
    # CABALLERO / VARÓN — FORMALES Y ELEGANTES (24 artículos)
    # ==========================================
    ('775001201', 'Zapato Oxford Cap-Toe Piel', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '40', 'Negro Charol', 14, 4, 260.00),
    ('775001202', 'Zapato Oxford Cap-Toe Piel', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '41', 'Negro Charol', 12, 4, 260.00),
    ('775001203', 'Zapato Oxford Cap-Toe Piel', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '42', 'Marrón Cognac', 9, 4, 260.00),
    ('775001204', 'Zapato Derby Ejecutivo Liso', 'Varón', 'Florsheim', 'Importadora Ejecutiva', '40', 'Negro Mate', 10, 4, 275.00),
    ('775001205', 'Zapato Derby Ejecutivo Liso', 'Varón', 'Florsheim', 'Importadora Ejecutiva', '41', 'Tabaco', 8, 4, 275.00),
    ('775001206', 'Zapato Derby Ejecutivo Liso', 'Varón', 'Florsheim', 'Importadora Ejecutiva', '42', 'Caoba', 7, 4, 275.00),
    ('775001207', 'Zapato Brogue Wingtip Picado', 'Varón', 'Rockport', 'Importadora Ejecutiva', '41', 'Miel Envejecido', 6, 3, 295.00),
    ('775001208', 'Zapato Brogue Wingtip Picado', 'Varón', 'Rockport', 'Importadora Ejecutiva', '42', 'Negro / Suela Cuero', 8, 3, 295.00),
    ('775001209', 'Zapato Monk Strap Doble Hebilla', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '41', 'Burdeos / Vino', 7, 3, 285.00),
    ('775001210', 'Zapato Monk Strap Doble Hebilla', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '42', 'Negro', 9, 3, 285.00),
    ('775001211', 'Zapato Ceremonia Charol Gala', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '41', 'Negro Espejo', 6, 3, 320.00),
    ('775001212', 'Zapato Ceremonia Charol Gala', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '42', 'Negro Espejo', 5, 3, 320.00),
    ('775001213', 'Mocasín Penny Loafer Cuero', 'Varón', 'Hush Puppies', 'Calzados del Sur', '40', 'Café Oscuro', 12, 4, 215.00),
    ('775001214', 'Mocasín Penny Loafer Cuero', 'Varón', 'Hush Puppies', 'Calzados del Sur', '41', 'Azul Marino Elegante', 10, 4, 215.00),
    ('775001215', 'Mocasín Penny Loafer Cuero', 'Varón', 'Hush Puppies', 'Calzados del Sur', '42', 'Negro', 8, 4, 215.00),
    ('775001216', 'Mocasín Borlas Tassel Formal', 'Varón', 'Florsheim', 'Importadora Ejecutiva', '41', 'Cognac', 7, 3, 245.00),
    ('775001217', 'Mocasín Italiano Puntera Fina', 'Varón', 'Ferragamo Style', 'Importadora Moda & Estilo', '41', 'Negro', 8, 3, 265.00),
    ('775001218', 'Mocasín Italiano Puntera Fina', 'Varón', 'Ferragamo Style', 'Importadora Moda & Estilo', '42', 'Camel Elegante', 6, 3, 265.00),
    ('775001219', 'Botín Chelsea Vestir Gamuza', 'Varón', 'Clarks', 'Importadora Montaña', '41', 'Chocolate', 10, 3, 270.00),
    ('775001220', 'Botín Chelsea Vestir Gamuza', 'Varón', 'Clarks', 'Importadora Montaña', '42', 'Negro', 11, 3, 270.00),
    ('775001221', 'Botín Chukka Formal Cuero', 'Varón', 'Clarks', 'Importadora Montaña', '41', 'Tabaco', 8, 3, 255.00),
    ('775001222', 'Botín Chukka Formal Cuero', 'Varón', 'Clarks', 'Importadora Montaña', '43', 'Marrón Oscuro', 6, 3, 255.00),
    ('775001223', 'Zapato Oficina Costura Francesa', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '40', 'Negro', 9, 4, 235.00),
    ('775001224', 'Zapato Oficina Costura Francesa', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '42', 'Avellana', 7, 4, 235.00),

    # ==========================================
    # DAMA — FORMALES Y ELEGANTES (24 artículos)
    # ==========================================
    ('775002201', 'Stiletto Clásico Taco 8.5cm', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '36', 'Negro Charol', 12, 3, 230.00),
    ('775002202', 'Stiletto Clásico Taco 8.5cm', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '37', 'Negro Charol', 14, 3, 230.00),
    ('775002203', 'Stiletto Clásico Taco 8.5cm', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '38', 'Rojo Pasión', 9, 3, 230.00),
    ('775002204', 'Zapato Salón Punta Fina Nude', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '36', 'Nude Mate', 11, 3, 220.00),
    ('775002205', 'Zapato Salón Punta Fina Nude', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '37', 'Nude Mate', 13, 3, 220.00),
    ('775002206', 'Zapato Salón Taco Medio 6cm', 'Dama', 'Vizzano', 'Importadora Moda & Estilo', '36', 'Negro Gamuza', 12, 4, 185.00),
    ('775002207', 'Zapato Salón Taco Medio 6cm', 'Dama', 'Vizzano', 'Importadora Moda & Estilo', '37', 'Beige Elegante', 14, 4, 185.00),
    ('775002208', 'Zapato Taco Cuadrado Oficina', 'Dama', 'Vizzano', 'Importadora Moda & Estilo', '36', 'Azul Marino', 10, 4, 180.00),
    ('775002209', 'Zapato Taco Cuadrado Oficina', 'Dama', 'Vizzano', 'Importadora Moda & Estilo', '38', 'Negro', 11, 4, 180.00),
    ('775002210', 'Sandalia Gala Taco Aguja', 'Dama', 'Steve Madden Style', 'Importadora Moda & Estilo', '36', 'Dorado Champagne', 7, 3, 250.00),
    ('775002211', 'Sandalia Gala Taco Aguja', 'Dama', 'Steve Madden Style', 'Importadora Moda & Estilo', '37', 'Plateado Brillo', 8, 3, 250.00),
    ('775002212', 'Sandalia Tira Elegante Fiesta', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '37', 'Negro / Brillo', 9, 3, 240.00),
    ('775002213', 'Sandalia Tira Elegante Fiesta', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '38', 'Bronce Metálico', 7, 3, 240.00),
    ('775002214', 'Mocasín Ejecutivo Hebilla Dorada', 'Dama', 'Arezzo', 'Importadora Moda & Estilo', '36', 'Negro', 12, 4, 205.00),
    ('775002215', 'Mocasín Ejecutivo Hebilla Dorada', 'Dama', 'Arezzo', 'Importadora Moda & Estilo', '37', 'Crema', 10, 4, 205.00),
    ('775002216', 'Mocasín Clásico Suela Cuero', 'Dama', 'Piccadilly', 'Importadora Moda & Estilo', '36', 'Café Chocolate', 11, 4, 175.00),
    ('775002217', 'Mocasín Clásico Suela Cuero', 'Dama', 'Piccadilly', 'Importadora Moda & Estilo', '38', 'Negro', 9, 4, 175.00),
    ('775002218', 'Bailarina Elegante Puntera Charol', 'Dama', 'Moleca', 'Importadora Moda & Estilo', '35', 'Negro / Nude', 14, 4, 145.00),
    ('775002219', 'Bailarina Elegante Puntera Charol', 'Dama', 'Moleca', 'Importadora Moda & Estilo', '37', 'Burdeos', 12, 4, 145.00),
    ('775002220', 'Botín Vestir Taco Bloque', 'Dama', 'Vizzano', 'Importadora Moda & Estilo', '36', 'Negro', 10, 3, 225.00),
    ('775002221', 'Botín Vestir Taco Bloque', 'Dama', 'Vizzano', 'Importadora Moda & Estilo', '37', 'Caramelo Oscuro', 9, 3, 225.00),
    ('775002222', 'Botín Chelsea Elegante Dama', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '37', 'Negro', 8, 3, 235.00),
    ('775002223', 'Bota Alta Vestir Piel Suave', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '36', 'Negro', 6, 3, 310.00),
    ('775002224', 'Bota Alta Vestir Piel Suave', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '37', 'Café Oscuro', 7, 3, 310.00),

    # ==========================================
    # NIÑOS — FORMALES Y ESCOLARES ELEGANTES (20 artículos)
    # ==========================================
    ('775003201', 'Zapato Escolar Clásico Piel', 'Niños', 'Bata Kids', 'Calzados del Sur', '29', 'Negro', 18, 5, 130.00),
    ('775003202', 'Zapato Escolar Clásico Piel', 'Niños', 'Bata Kids', 'Calzados del Sur', '31', 'Negro', 22, 5, 130.00),
    ('775003203', 'Zapato Escolar Clásico Piel', 'Niños', 'Bata Kids', 'Calzados del Sur', '33', 'Negro', 20, 5, 135.00),
    ('775003204', 'Zapato Escolar Clásico Piel', 'Niños', 'Bata Kids', 'Calzados del Sur', '35', 'Negro', 16, 5, 140.00),
    ('775003205', 'Zapato Vestir Infantil Hebilla', 'Niños', 'Calzados Elegancia', 'Calzados del Sur', '28', 'Negro Charol', 12, 4, 145.00),
    ('775003206', 'Zapato Vestir Infantil Hebilla', 'Niños', 'Calzados Elegancia', 'Calzados del Sur', '30', 'Negro Charol', 14, 4, 145.00),
    ('775003207', 'Zapato Vestir Infantil Hebilla', 'Niños', 'Calzados Elegancia', 'Calzados del Sur', '32', 'Marrón', 10, 4, 150.00),
    ('775003208', 'Mocasín Escolar Infantil Suave', 'Niños', 'Bubblegummers', 'Juguetes & Calzados Kid', '29', 'Negro', 14, 4, 125.00),
    ('775003209', 'Mocasín Escolar Infantil Suave', 'Niños', 'Bubblegummers', 'Juguetes & Calzados Kid', '31', 'Azul Marino', 12, 4, 125.00),
    ('775003210', 'Mocasín Escolar Infantil Suave', 'Niños', 'Bubblegummers', 'Juguetes & Calzados Kid', '33', 'Negro', 11, 4, 125.00),
    ('775003211', 'Zapato Gala Niño Ceremonia', 'Niños', 'Calzados Elegancia', 'Calzados del Sur', '30', 'Negro Espejo', 9, 3, 165.00),
    ('775003212', 'Zapato Gala Niño Ceremonia', 'Niños', 'Calzados Elegancia', 'Calzados del Sur', '32', 'Negro Espejo', 8, 3, 165.00),
    ('775003213', 'Zapato Gala Niño Ceremonia', 'Niños', 'Calzados Elegancia', 'Calzados del Sur', '34', 'Negro Espejo', 7, 3, 165.00),
    ('775003214', 'Merceditas Charol Correa Niña', 'Niños', 'Calzados Elegancia', 'Calzados del Sur', '26', 'Negro Charol', 15, 4, 135.00),
    ('775003215', 'Merceditas Charol Correa Niña', 'Niños', 'Calzados Elegancia', 'Calzados del Sur', '28', 'Blanco Perla', 13, 4, 135.00),
    ('775003216', 'Merceditas Charol Correa Niña', 'Niños', 'Calzados Elegancia', 'Calzados del Sur', '30', 'Rojo Charol', 11, 4, 135.00),
    ('775003217', 'Zapato Ceremonia Niña Taco Bajo', 'Niños', 'Bubblegummers', 'Juguetes & Calzados Kid', '29', 'Plateado Suave', 10, 3, 155.00),
    ('775003218', 'Zapato Ceremonia Niña Taco Bajo', 'Niños', 'Bubblegummers', 'Juguetes & Calzados Kid', '31', 'Dorado Suave', 9, 3, 155.00),
    ('775003219', 'Botín Escolar Formal Infantil', 'Niños', 'Bata Kids', 'Calzados del Sur', '30', 'Negro', 12, 4, 150.00),
    ('775003220', 'Botín Escolar Formal Infantil', 'Niños', 'Bata Kids', 'Calzados del Sur', '32', 'Café', 10, 4, 150.00),
]


def _asegurar_columna_imagen(cursor):
    columnas = [col[1] for col in cursor.execute("PRAGMA table_info(productos)").fetchall()]
    if 'imagen' not in columnas:
        cursor.execute("ALTER TABLE productos ADD COLUMN imagen TEXT DEFAULT 'default_shoe.png'")


def poblar_productos(reemplazar_todo=False):
    if not os.path.exists(DB_PATH):
        print(f"❌ No existe la base de datos en '{DB_PATH}'. Ejecuta 'python run.py' primero.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    _asegurar_columna_imagen(cursor)

    eliminados = 0
    if reemplazar_todo:
        try:
            cursor.execute("DELETE FROM detalle_ventas")
        except sqlite3.OperationalError:
            pass
        cursor.execute("DELETE FROM productos")
        eliminados = cursor.rowcount

    insertados = 0
    ignorados = 0

    for prod in productos_masivos:
        codigo_barras, modelo, categoria, marca, proveedor, talla, color, stock, stock_minimo, precio = prod
        try:
            cursor.execute('''
                INSERT INTO productos (
                    codigo_barras, modelo, categoria, marca, proveedor,
                    talla, color, stock, stock_minimo, imagen, precio
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                codigo_barras,
                modelo,
                categoria,
                marca,
                proveedor,
                talla,
                color,
                stock,
                stock_minimo,
                'default_shoe.png',
                precio,
            ))
            insertados += 1
        except sqlite3.IntegrityError:
            ignorados += 1

    conn.commit()
    conn.close()

    print("==================================================")
    print("👞 Carga masiva de calzados elegantes y formales finalizada.")
    if reemplazar_todo:
        print(f"🗑️ Artículos anteriores eliminados: {eliminados}")
    print(f"✅ Artículos formales/elegantes agregados: {insertados}")
    print(f"ℹ️ Artículos existentes omitidos: {ignorados}")
    print("==================================================")


if __name__ == '__main__':
    limpiar = '--limpiar' in sys.argv or '-c' in sys.argv
    poblar_productos(reemplazar_todo=limpiar)