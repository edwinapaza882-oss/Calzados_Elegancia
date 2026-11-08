from app import create_app

app = create_app()

if __name__ == '__main__':
    print("=====================================================")
    print("👞 Sistema Web 'Calzados Elegancia'")
    print("🔒 Seguridad: Encriptación Werkzeug y RBAC Activos")
    print("🌐 URL de Acceso: http://127.0.0.1:5000")
    print("=====================================================")
    app.run(debug=True, port=5000)