import os
import sqlite3
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, current_app
from flask_login import UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from app.models.database import get_db
from app.utils.decorators import roles_required

auth_bp = Blueprint('auth', __name__)

class Usuario(UserMixin):
    """Clase adaptador para Flask-Login basada en un diccionario de SQLite."""
    def __init__(self, id, nombre, email, rol, foto):
        self.id = str(id)
        self.nombre = nombre
        self.email = email
        self.rol = rol
        self.foto = foto

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        conn = get_db()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
        row = cursor.fetchone()
        conn.close()
        
        if row and row['password'] == password:
            foto_perfil = row['foto'] if 'foto' in row.keys() and row['foto'] else 'img/default-user.png'
            user = Usuario(row['id'], row['nombre'], row['email'], row['rol'], foto_perfil)
            login_user(user)
            
            # Marcar usuario como conectado (en_linea = 1)
            try:
                conn_db = sqlite3.connect('instance/calzados.db', timeout=10.0)
                cur = conn_db.cursor()
                cur.execute("UPDATE usuarios SET en_linea = 1 WHERE id = ?", (user.id,))
                conn_db.commit()
                conn_db.close()
            except Exception:
                pass
                
            return redirect(url_for('inv.dashboard'))
        else:
            flash('Correo o contraseña incorrectos.', 'error')
            
    return render_template('login.html')

@auth_bp.route('/usuarios')
@login_required
@roles_required('Administrador')
def vista_usuarios():
    conn = get_db()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    try:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN en_linea INTEGER DEFAULT 0")
        conn.commit()
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE usuarios ADD COLUMN foto TEXT DEFAULT 'img/default-user.png'")
        conn.commit()
    except sqlite3.OperationalError:
        pass
        
    cursor.execute("SELECT id, nombre, email, rol, en_linea, foto FROM usuarios")
    usuarios = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return render_template('usuarios.html', usuarios=usuarios)

@auth_bp.route('/api/usuarios/crear', methods=['POST'])
@login_required
@roles_required('Administrador')
def crear_usuario():
    conn = None
    try:
        nombre = request.form.get('nombre', '').strip()
        # Si no viene apellidos en el formulario, asignamos un valor por defecto vacío para evitar el error NOT NULL
        apellidos = request.form.get('apellidos', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        rol = request.form.get('rol', 'Vendedor')

        if not nombre or not email or not password:
            return jsonify({"error": "Todos los campos obligatorios deben estar llenos."}), 400

        foto_url = 'img/default-user.png'
        if 'foto' in request.files:
            file = request.files['foto']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
                os.makedirs(upload_folder, exist_ok=True)
                file.save(os.path.join(upload_folder, filename))
                foto_url = f'uploads/{filename}'

        conn = sqlite3.connect('instance/calzados.db', timeout=25.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        cursor = conn.cursor()

        # Verificar si el correo ya existe
        cursor.execute("SELECT id FROM usuarios WHERE LOWER(email) = ?", (email,))
        if cursor.fetchone():
            return jsonify({"error": f"El correo '{email}' ya se encuentra registrado."}), 400

        # Insertar el usuario incluyendo la columna apellidos
        cursor.execute("""
            INSERT INTO usuarios (nombre, apellidos, email, password, rol, en_linea, foto)
            VALUES (?, ?, ?, ?, ?, 0, ?)
        """, (nombre, apellidos, email, password, rol, foto_url))
        
        conn.commit()
        return jsonify({"mensaje": "Usuario registrado con éxito"}), 201

    except Exception as e:
        if conn:
            conn.rollback()
        return jsonify({"error": f"Error en la base de datos: {str(e)}"}), 500
    finally:
        if conn:
            conn.close()

@auth_bp.route('/api/usuarios/editar/<int:id>', methods=['POST'])
@login_required
@roles_required('Administrador')
def editar_usuario(id):
    try:
        nombre = request.form.get('nombre')
        email = request.form.get('email')
        rol = request.form.get('rol')
        password = request.form.get('password')

        conn = sqlite3.connect('instance/calzados.db', timeout=10.0)
        cursor = conn.cursor()

        if 'foto' in request.files:
            file = request.files['foto']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
                os.makedirs(upload_folder, exist_ok=True)
                file.save(os.path.join(upload_folder, filename))
                foto_url = f'uploads/{filename}'
                cursor.execute("UPDATE usuarios SET foto = ? WHERE id = ?", (foto_url, id))

        if password:
            cursor.execute("""
                UPDATE usuarios SET nombre = ?, email = ?, rol = ?, password = ? WHERE id = ?
            """, (nombre, email, rol, password, id))
        else:
            cursor.execute("""
                UPDATE usuarios SET nombre = ?, email = ?, rol = ? WHERE id = ?
            """, (nombre, email, rol, id))

        conn.commit()
        conn.close()
        return jsonify({"mensaje": "Usuario actualizado con éxito"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@auth_bp.route('/api/usuarios/eliminar/<int:id>', methods=['DELETE'])
@login_required
@roles_required('Administrador')
def eliminar_usuario(id):
    try:
        conn = sqlite3.connect('instance/calzados.db', timeout=10.0)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM usuarios WHERE id = ?", (id,))
        conn.commit()
        conn.close()
        return jsonify({"mensaje": "Usuario eliminado correctamente"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@auth_bp.route('/logout')
@login_required
def logout():
    try:
        conn = sqlite3.connect('instance/calzados.db', timeout=10.0)
        cursor = conn.cursor()
        cursor.execute("UPDATE usuarios SET en_linea = 0 WHERE id = ?", (current_user.id,))
        conn.commit()
        conn.close()
    except Exception:
        pass
    
    logout_user()
    return redirect(url_for('auth.login'))