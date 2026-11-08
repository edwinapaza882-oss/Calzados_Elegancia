from app.models.database import get_db, User
from werkzeug.security import check_password_hash

class AuthService:
    @staticmethod
    def authenticate_user(email, password):
        """
        Busca un usuario por correo y verifica que la contraseña 
        coincida, pasándole todos los atributos requeridos por la clase User.
        """
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
        row = cursor.fetchone()
        conn.close()

        # Si el usuario existe y la contraseña es correcta, se instancia con todos los campos nuevos
        if row and check_password_hash(row['password'], password):
            return User(
                id=row['id'],
                nombre=row['nombre'],
                apellidos=row['apellidos'],
                email=row['email'],
                password_hash=row['password'],
                rol=row['rol'],
                sexo=row['sexo'],
                fecha_nacimiento=row['fecha_nacimiento'],
                foto=row['foto']
            )
        
        return None