import os
import sqlite3
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required
from werkzeug.utils import secure_filename
from app.models.database import get_db
from app.utils.decorators import roles_required

settings_bp = Blueprint('settings', __name__)

def inicializar_tabla_configuracion():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS configuraciones (
            clave TEXT PRIMARY KEY,
            valor TEXT
        )
    """)
    
    # Valores por defecto incluyendo parámetros de fondo visual, imagen y logotipo corporativo
    defaults = {
        'nombre_empresa': 'Calzados Elegancia',
        'nit_ruc': '1029384019',
        'moneda': 'Bs.',
        'stock_alerta_default': '3',
        'tema_color': 'amber',
        'color_fondo_pos': '#f8fafc',
        'tipo_fondo': 'color',
        'imagen_fondo_url': '',
        'logo_url': '',  # Almacena el logotipo corporativo
        'permitir_descuentos': '1',
        'modo_mantenimiento': '0',
        'pie_ticket': '¡Gracias por su preferencia! - Calzados Elegancia'
    }

    for clave, valor in defaults.items():
        cursor.execute("INSERT OR IGNORE INTO configuraciones (clave, valor) VALUES (?, ?)", (clave, valor))
    
    conn.commit()
    conn.close()

@settings_bp.route('/configuracion')
@login_required
@roles_required('Administrador')
def vista_configuracion():
    inicializar_tabla_configuracion()
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT clave, valor FROM configuraciones")
    filas = cursor.fetchall()
    conn.close()

    config = {row['clave']: row['valor'] for row in filas}
    return render_template('settings.html', config=config)

@settings_bp.route('/api/configuracion/guardar', methods=['POST'])
@login_required
@roles_required('Administrador')
def guardar_configuracion():
    try:
        inicializar_tabla_configuracion()
        datos = request.form.to_dict()
        
        # Checkboxes que no se envían si están desmarcados
        datos['permitir_descuentos'] = '1' if 'permitir_descuentos' in request.form else '0'
        datos['modo_mantenimiento'] = '1' if 'modo_mantenimiento' in request.form else '0'

        # Procesar la subida de imagen de fondo personalizada si se adjuntó archivo
        if 'imagen_fondo' in request.files:
            file = request.files['imagen_fondo']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
                os.makedirs(upload_folder, exist_ok=True)
                file_path = os.path.join(upload_folder, filename)
                file.save(file_path)
                datos['imagen_fondo_url'] = f'uploads/{filename}'
                # Si se sube una imagen nueva, establecemos el tipo de fondo como imagen automáticamente
                datos['tipo_fondo'] = 'imagen'

        # Procesar la subida del logotipo corporativo si se adjuntó archivo
        if 'logo_archivo' in request.files:
            file_logo = request.files['logo_archivo']
            if file_logo and file_logo.filename != '':
                logo_filename = secure_filename(file_logo.filename)
                upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
                os.makedirs(upload_folder, exist_ok=True)
                logo_path = os.path.join(upload_folder, logo_filename)
                file_logo.save(logo_path)
                datos['logo_url'] = f'uploads/{logo_filename}'

        conn = get_db()
        cursor = conn.cursor()

        for clave, valor in datos.items():
            if clave in ['imagen_fondo', 'logo_archivo']:
                continue  # Omitir objetos binarios de los archivos en el diccionario de la BD
            cursor.execute("""
                INSERT INTO configuraciones (clave, valor) VALUES (?, ?)
                ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor
            """, (clave, valor))

        conn.commit()
        conn.close()
        return jsonify({"mensaje": "Configuraciones del sistema guardadas con éxito"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

# ==========================================
# RUTA PARA CREAR NUEVA PUBLICIDAD
# ==========================================
@settings_bp.route('/api/publicidad/crear', methods=['POST'])
@login_required
@roles_required('Administrador')
def crear_publicidad():
    try:
        titulo = request.form.get('titulo')
        descripcion = request.form.get('descripcion', '')
        
        nombre_imagen = ''
        if 'imagen' in request.files:
            file = request.files['imagen']
            if file and file.filename != '':
                nombre_imagen = secure_filename(file.filename)
                upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
                os.makedirs(upload_folder, exist_ok=True)
                file.save(os.path.join(upload_folder, nombre_imagen))

        conn = get_db()
        cursor = conn.cursor()
        
        # Garantizar existencia de la tabla promociones
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS promociones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT,
                descripcion TEXT,
                imagen TEXT
            )
        """)
        
        cursor.execute("""
            INSERT INTO promociones (titulo, descripcion, imagen) 
            VALUES (?, ?, ?)
        """, (titulo, descripcion, nombre_imagen))
        
        conn.commit()
        conn.close()
        
        return jsonify({"mensaje": "Publicidad guardada con éxito"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 400

# ==========================================
# RUTA PARA EDITAR PUBLICIDAD EXISTENTE
# ==========================================
@settings_bp.route('/api/publicidad/editar/<int:id_pub>', methods=['POST'])
@login_required
@roles_required('Administrador')
def editar_publicidad(id_pub):
    try:
        titulo = request.form.get('titulo')
        descripcion = request.form.get('descripcion', '')
        
        conn = get_db()
        cursor = conn.cursor()
        
        # Verificar si se subió una nueva imagen al editar
        if 'imagen' in request.files:
            file = request.files['imagen']
            if file and file.filename != '':
                nombre_imagen = secure_filename(file.filename)
                upload_folder = os.path.join(current_app.root_path, 'static', 'uploads')
                os.makedirs(upload_folder, exist_ok=True)
                file.save(os.path.join(upload_folder, nombre_imagen))
                
                cursor.execute("""
                    UPDATE promociones 
                    SET titulo = ?, descripcion = ?, imagen = ? 
                    WHERE id = ?
                """, (titulo, descripcion, nombre_imagen, id_pub))
            else:
                cursor.execute("""
                    UPDATE promociones 
                    SET titulo = ?, descripcion = ? 
                    WHERE id = ?
                """, (titulo, descripcion, id_pub))
        else:
            cursor.execute("""
                UPDATE promociones 
                SET titulo = ?, descripcion = ? 
                WHERE id = ?
            """, (titulo, descripcion, id_pub))
            
        conn.commit()
        conn.close()
        return jsonify({"mensaje": "Publicidad actualizada con éxito"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400

# ==========================================
# RUTA PARA ELIMINAR PUBLICIDAD
# ==========================================
@settings_bp.route('/api/publicidad/eliminar/<int:id_pub>', methods=['POST'])
@login_required
@roles_required('Administrador')
def eliminar_publicidad(id_pub):
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM promociones WHERE id = ?", (id_pub,))
        conn.commit()
        conn.close()
        return jsonify({"mensaje": "Publicidad eliminada con éxito"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 400