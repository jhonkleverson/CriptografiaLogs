# =============================================================================
# main.py — Sistema de Notas POJAREZ
# Punto de entrada: inicializa la base de datos y lanza la ventana de login.
# Ejecutar con:  python main.py
# =============================================================================

import sys

# Verificar versión de Python
if sys.version_info < (3, 10):
    print("ERROR: Se requiere Python 3.10 o superior.")
    sys.exit(1)

import db
from gui import VentanaLogin


def main() -> None:
    """Función principal: prepara la BD y abre la interfaz."""
    # Crear tablas e insertar datos de prueba si es la primera ejecución
    db.inicializar_db()

    # Iniciar la ventana de login
    app = VentanaLogin()
    app.mainloop()


if __name__ == "__main__":
    main()
