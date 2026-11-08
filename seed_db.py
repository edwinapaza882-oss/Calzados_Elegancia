import sqlite3
import os

DB_PATH = os.path.join('instance', 'calzados.db')

productos_masivos = [
    # --- CALZADOS DE VARÓN ---
    ('775001001', 'Zapatilla Runner Pro 3.0', 'Varón', 'Nike', 'Deportes Global S.A.', '41', 'Negro/Rojo', 15, 5, 89.99),
    ('775001002', 'Zapatilla Runner Pro 3.0', 'Varón', 'Nike', 'Deportes Global S.A.', '42', 'Negro/Rojo', 8, 5, 89.99),
    ('775001003', 'Zapatilla Runner Pro 3.0', 'Varón', 'Nike', 'Deportes Global S.A.', '43', 'Azul Marino', 3, 5, 89.99),
    ('775001004', 'Zapato Formal Oxford Classic', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '40', 'Marrón Cuero', 12, 4, 120.00),
    ('775001005', 'Zapato Formal Oxford Classic', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '41', 'Negro Brillante', 0, 4, 120.00), # Agotado
    ('775001006', 'Mocasín Casual Loft', 'Varón', 'Hush Puppies', 'Calzados del Sur', '39', 'Café', 2, 4, 75.50), # Stock Crítico
    ('775001007', 'Botín Trekking Explorer', 'Varón', 'Caterpillar', 'Importadora Montaña', '42', 'Beige', 6, 3, 110.00),
    ('775001008', 'Botín Trekking Explorer', 'Varón', 'Caterpillar', 'Importadora Montaña', '43', 'Negro', 14, 3, 110.00),
    ('775001009', 'Zapatilla Urbana Street Flex', 'Varón', 'Adidas', 'Deportes Global S.A.', '40', 'Blanco/Gris', 20, 5, 65.00),
    ('775001010', 'Sandalia Playera Comfort', 'Varón', 'Rider', 'Distribuidora Sol', '41', 'Azul/Negro', 18, 6, 25.00),
    ('775001011', 'Zapato de Vestir Brogue', 'Varón', 'Calzados Elegancia', 'Calzados del Sur', '42', 'Suela Marrón', 5, 5, 135.00),
    ('775001012', 'Zapatilla Basquet Overtime', 'Varón', 'Puma', 'Deportes Global S.A.', '44', 'Negro/Amarillo', 1, 4, 98.00), # Stock Crítico

    # --- CALZADOS DE DAMA ---
    ('775002001', 'Stiletto Elegance Night', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '36', 'Rojo Pasión', 7, 3, 95.00),
    ('775002002', 'Stiletto Elegance Night', 'Dama', 'Calzados Elegancia', 'Calzados del Sur', '37', 'Negro Mate', 2, 3, 95.00), # Stock Crítico
    ('775002003', 'Zapatilla Air Fashion', 'Dama', 'Puma', 'Deportes Global S.A.', '37', 'Rosado Pastel', 14, 5, 78.00),
    ('775002004', 'Zapatilla Air Fashion', 'Dama', 'Puma', 'Deportes Global S.A.', '38', 'Blanco/Dorado', 0, 5, 78.00), # Agotado
    ('775002005', 'Botín Ankle Boots Glam', 'Dama', 'Vizzano', 'Importadora Moda & Estilo', '36', 'Marrón Suave', 9, 3, 85.00),
    ('775002006', 'Botín Ankle Boots Glam', 'Dama', 'Vizzano', 'Importadora Moda & Estilo', '38', 'Negro', 11, 3, 85.00),
    ('775002007', 'Sandalia Plataforma Summer', 'Dama', 'Arezzo', 'Importadora Moda & Estilo', '37', 'Nude', 15, 4, 55.00),
    ('775002008', 'Bailarina Casual Soft', 'Dama', 'Moleca', 'Importadora Moda & Estilo', '35', 'Azul Marino', 22, 5, 35.00),
    ('775002009', 'Bailarina Casual Soft', 'Dama', 'Moleca', 'Importadora Moda & Estilo', '36', 'Beige', 1, 5, 35.00), # Stock Crítico
    ('775002010', 'Zapatilla Platform Chunky', 'Dama', 'Fila', 'Deportes Global S.A.', '37', 'Blanco Multi', 10, 4, 82.50),
    ('775002011', 'Sandalia Tacón Medio Grace', 'Dama', 'Vizzano', 'Importadora Moda & Estilo', '37', 'Plata Metalizado', 6, 3, 68.00),

    # --- CALZADOS DE NIÑOS ---
    ('775003001', 'Zapatilla Infantil Dino Lights', 'Niños', 'Footy', 'Juguetes & Calzados Kid', '28', 'Verde Dino', 12, 4, 45.00),
    ('775003002', 'Zapatilla Infantil Dino Lights', 'Niños', 'Footy', 'Juguetes & Calzados Kid', '30', 'Azul/Verde', 3, 4, 45.00), # Stock Crítico
    ('775003003', 'Zapato Escolar Colegial Rigid', 'Niños', 'Bata Kids', 'Calzados del Sur', '32', 'Negro', 25, 8, 40.00),
    ('775003004', 'Zapato Escolar Colegial Rigid', 'Niños', 'Bata Kids', 'Calzados del Sur', '34', 'Negro', 18, 8, 40.00),
    ('775003005', 'Sandalia Infantil Princess Glow', 'Niños', 'Bubblegummers', 'Juguetes & Calzados Kid', '26', 'Rosado/Brillos', 8, 3, 32.00),
    ('775003006', 'Sandalia Infantil Princess Glow', 'Niños', 'Bubblegummers', 'Juguetes & Calzados Kid', '29', 'Lila', 15, 3, 32.00),
    ('775003007', 'Zapatilla Sport Junior Run', 'Niños', 'Adidas Kids', 'Deportes Global S.A.', '31', 'Rojo/Blanco', 10, 4, 52.00),
    ('775003008', 'Zapatilla Sport Junior Run', 'Niños', 'Adidas Kids', 'Deportes Global S.A.', '33', 'Azul Francia', 2, 4, 52.00), # Stock Crítico
    ('775003009', 'Bota de Lluvia Kid Splash', 'Niños', 'Pampero', 'Distribuidora Sol', '28', 'Amarillo', 16, 5, 28.00),
    ('775003010', 'Pantufla Peluche Animalito', 'Niños', 'Warm Kids', 'Distribuidora Sol', '30', 'Gris Osito', 20, 5, 18.50)
]

def poblar_productos():
    if not os.path.exists(DB_PATH):
        print(f"❌ No existe la base de datos en '{DB_PATH}'. Ejecuta 'python run.py' primero.")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    insertados = 0
    ignorados = 0

    for prod in productos_masivos:
        try:
            cursor.execute('''
                INSERT INTO productos (codigo_barras, modelo, categoria, marca, proveedor, talla, color, stock, stock_minimo, precio)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', prod)
            insertados += 1
        except sqlite3.IntegrityError:
            ignorados += 1

    conn.commit()
    conn.close()

    print("==================================================")
    print(f"📦 Carga masiva finalizada.")
    print(f"✅ Artículos agregados: {insertados}")
    print(f"ℹ️ Artículos existentes omitidos: {ignorados}")
    print("==================================================")

if __name__ == '__main__':
    poblar_productos()