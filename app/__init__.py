import os
import sqlite3
from flask import Flask
from flask_login import LoginManager
from app.config import Config
from app.models.database import init_db, get_user_by_id, get_db


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)

    # Inicializar Base de Datos y Tablas Corporativas
    init_db(app)

    # Configuración del Gestor de Autenticación Segura (Flask-Login)
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Por favor inicia sesión para acceder a este módulo.'
    login_manager.login_message_category = 'warning'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return get_user_by_id(user_id)

    # 📌 INYECTOR GLOBAL: Hace que la configuración esté disponible en TODO el sistema web
    @app.context_processor
    def injectar_configuracion():
        config_dict = {}
        try:
            db_path = os.path.join(app.instance_path, 'calzados.db')
            if os.path.exists(db_path):
                conn = sqlite3.connect(db_path, timeout=5.0)
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name='configuraciones'"
                )
                if cursor.fetchone():
                    cursor.execute("SELECT clave, valor FROM configuraciones")
                    config_dict = {row['clave']: row['valor'] for row in cursor.fetchall()}
                conn.close()
        except Exception:
            pass
        return dict(config_global=config_dict)

    # Registro de Blueprints (Módulos de la Arquitectura)
    from app.routes.auth_routes import auth_bp
    from app.routes.inv_routes import inv_bp
    from app.routes.sales_routes import sales_bp
    from app.routes.settings_routes import settings_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(inv_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(settings_bp)

    return app