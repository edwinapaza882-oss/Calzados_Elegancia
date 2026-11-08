import sqlite3
import os
from flask import current_app
from flask_login import UserMixin
from werkzeug.security import generate_password_hash

class User(UserMixin):
    def __init__(self, id, nombre, apellidos, email, password_hash, rol, sexo, fecha_nacimiento, foto):
        self.id = id
        self.nombre = nombre
        self.apellidos = apellidos
        self.email = email
        self.password_hash = password_hash
        self.rol = rol
        self.sexo = sexo
        self.fecha_nacimiento = fecha_nacimiento
        self.foto = foto

def get_db():
    db_path = os.path.join(current_app.instance_path, 'calzados.db')
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(app):
    os.makedirs(app.instance_path, exist_ok=True)
    db_path = os.path.join(app.instance_path, 'calzados.db')
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Tabla Usuarios ampliada (CRUD Trabajadores)
    cursor.execute('''CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        apellidos TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        rol TEXT CHECK(rol IN ('Administrador', 'Almacen', 'Vendedor')) NOT NULL,
        sexo TEXT,
        fecha_nacimiento TEXT,
        foto TEXT
    )''')

    # Tabla Publicidad y Promociones de la Página Principal
    cursor.execute('''CREATE TABLE IF NOT EXISTS promociones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        titulo TEXT NOT NULL,
        descripcion TEXT,
        imagen TEXT,
        activo INTEGER DEFAULT 1
    )''')

    # Tabla Productos / Inventario
    cursor.execute('''CREATE TABLE IF NOT EXISTS productos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo_barras TEXT UNIQUE NOT NULL,
        modelo TEXT NOT NULL,
        categoria TEXT NOT NULL,
        marca TEXT NOT NULL,
        proveedor TEXT NOT NULL,
        talla TEXT NOT NULL,
        color TEXT NOT NULL,
        stock INTEGER NOT NULL DEFAULT 0,
        stock_minimo INTEGER NOT NULL DEFAULT 5,
        imagen TEXT,
        precio REAL NOT NULL
    )''')

    # Tablas Ventas y Detalle
    cursor.execute('''CREATE TABLE IF NOT EXISTS ventas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fecha TEXT NOT NULL,
        total REAL NOT NULL,
        metodo_pago TEXT NOT NULL,
        cajero TEXT NOT NULL
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS detalle_ventas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        venta_id INTEGER NOT NULL,
        producto_id INTEGER NOT NULL,
        cantidad INTEGER NOT NULL,
        precio_unitario REAL NOT NULL,
        FOREIGN KEY(venta_id) REFERENCES ventas(id),
        FOREIGN KEY(producto_id) REFERENCES productos(id)
    )''')

    # Usuario Admin inicial por defecto
    cursor.execute("SELECT * FROM usuarios WHERE email = ?", ('admin@elegancia.com',))
    if not cursor.fetchone():
        secure_pw = generate_password_hash('Elegancia2026*')
        cursor.execute('''
            INSERT INTO usuarios (nombre, apellidos, email, password, rol, sexo, fecha_nacimiento, foto) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('Edwin Omar', 'Apaza Ajnota', 'admin@elegancia.com', secure_pw, 'Administrador', 'Masculino', '1998-05-15', 'default.png'))

    conn.commit()
    conn.close()

def get_user_by_id(user_id):
    db_path = os.path.join(current_app.instance_path, 'calzados.db')
    if not os.path.exists(db_path):
        return None
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM usuarios WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return User(
            row['id'], 
            row['nombre'], 
            row['apellidos'], 
            row['email'], 
            row['password'], 
            row['rol'], 
            row['sexo'], 
            row['fecha_nacimiento'], 
            row['foto']
        )
    return None