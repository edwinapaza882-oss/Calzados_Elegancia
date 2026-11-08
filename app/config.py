import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'clave-corporativa-ultrasegura-calzados-2026-xyz'
    SESSION_COOKIE_SECURE = False  # Cambiar a True si se despliega en HTTPS de producción
    SESSION_COOKIE_HTTPONLY = True
    PERMANENT_SESSION_LIFETIME = 3600  # Tiempo de expiración de sesión (1 hora)