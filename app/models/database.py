import os
import sqlite3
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
    os.makedirs(current_app.instance_path, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(app):
    os.makedirs(app.instance_path, exist_ok=True)
    db_path = os.path.join(app.instance_path, 'calzados.db')
    conn = sqlite3.connect(db_path, timeout=15.0)
    cursor = conn.cursor()

    cursor.execute('''CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        apellidos TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        rol TEXT CHECK(rol IN ('Administrador', 'Almacen', 'Vendedor')) NOT NULL,
        sexo TEXT,
        fecha_nacimiento TEXT,
        foto TEXT,
        en_linea INTEGER DEFAULT 0
    )''')

    cursor.execute('''CREATE TABLE IF NOT EXISTS promociones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        titulo TEXT NOT NULL,
        descripcion TEXT,
        imagen TEXT,
        activo INTEGER DEFAULT 1
    )''')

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

    cursor.execute("SELECT id FROM usuarios WHERE email = ?", ('admin@elegancia.com',))
    if not cursor.fetchone():
        clave_inicial = generate_password_hash('admin123')
        cursor.execute('''
            INSERT INTO usuarios (nombre, apellidos, email, password, rol, sexo, fecha_nacimiento, foto, en_linea)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
        ''', ('Edwin Omar', 'Apaza Ajnota', 'admin@elegancia.com', clave_inicial, 'Administrador', 'Masculino', '1996-11-20', 'img/default-user.png'))

    conn.commit()
    conn.close()


def get_user_by_id(user_id):
    db_path = os.path.join(current_app.instance_path, 'calzados.db')
    if not os.path.exists(db_path):
        return None
    conn = sqlite3.connect(db_path, timeout=15.0)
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