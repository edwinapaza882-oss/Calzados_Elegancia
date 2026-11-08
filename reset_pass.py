import sqlite3

conn = sqlite3.connect('instance/calzados.db')
cursor = conn.cursor()
cursor.execute("UPDATE usuarios SET password='admin123' WHERE email='admin@elegancia.com'")
conn.commit()
conn.close()
print("¡Contraseña restablecida a admin123 con éxito!")