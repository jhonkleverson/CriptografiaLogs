import db
from gui import VentanaLogin

# Crear tablas e insertar datos de prueba si es la primera ejecución
def main() -> None:
    """Función principal: prepara la BD y abre la interfaz."""
    db.inicializar_db()

    # Iniciar la ventana de login
    app = VentanaLogin()
    app.mainloop()


if __name__ == "__main__":
    main()
