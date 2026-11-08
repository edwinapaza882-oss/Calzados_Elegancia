from functools import wraps
from flask import abort
from flask_login import current_user

def roles_required(*allowed_roles):
    """Decorador avanzado para restringir rutas según los roles del sistema."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated or current_user.rol not in allowed_roles:
                abort(403) # Acceso denegado corporativo
            return f(*args, **kwargs)
        return decorated_function
    return decorator