# =============================================================================
# db.py — Sistema de Notas POJAREZ
# Capa de acceso a datos: creación de tablas, CRUD completo, consultas.
# CAMBIOS v2:
#   - Tabla usuarios: username=email, campo salt, password=SHA256(salt+pass)
#   - Nueva tabla administradores (id, nombre, apellido, email, documento)
#   - Tabla docentes: agrega campo documento
#   - Tabla materias: agrega fecha_parcial1/2/3, fecha_2t
#   - Tabla notas: agrega campo nota_2t
#   - Tabla logs_encadenados: agrega nota_2t_anterior y nota_2t_nueva
# =============================================================================

import sqlite3
import hashlib
import os
from datetime import datetime
from typing import List, Optional

from models import (
    Usuario, Administrador, Estudiante, Docente, Materia,
    DocenteMateria, EstudianteMateria, Nota, LogEncadenado
)

DB_PATH = "pojarez.db"


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------

def _conectar() -> sqlite3.Connection:
    """Abre y retorna una conexión SQLite con soporte de claves foráneas."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def generar_salt() -> str:
    """Genera un salt aleatorio de 16 bytes en hexadecimal."""
    return os.urandom(16).hex()


def hash_password(salt: str, password: str) -> str:
    """Calcula SHA-256(salt + password) y retorna el hexdigest."""
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()


def sha256(texto: str) -> str:
    """SHA-256 simple (usado solo para logs encadenados)."""
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Inicialización de la base de datos
# ---------------------------------------------------------------------------

def inicializar_db() -> None:
    """
    Crea todas las tablas si no existen e inserta los datos de prueba
    solo si la tabla usuarios está vacía.
    """
    conn = _conectar()
    cur = conn.cursor()

    # --- Tabla administradores ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS administradores (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre     TEXT    NOT NULL,
            apellido   TEXT    NOT NULL,
            email      TEXT    NOT NULL UNIQUE,
            documento  TEXT    NOT NULL UNIQUE
        )
    """)

    # --- Tabla usuarios (username = email) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    NOT NULL UNIQUE,
            password_hash TEXT    NOT NULL,
            salt          TEXT    NOT NULL,
            rol           TEXT    NOT NULL CHECK(rol IN ('administrador','docente','estudiante')),
            persona_id    INTEGER
        )
    """)

    # --- Tabla estudiantes ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS estudiantes (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre     TEXT    NOT NULL,
            apellido   TEXT    NOT NULL,
            documento  TEXT    NOT NULL UNIQUE,
            email      TEXT    NOT NULL UNIQUE
        )
    """)

    # --- Tabla docentes (ahora incluye documento) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS docentes (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre     TEXT NOT NULL,
            apellido   TEXT NOT NULL,
            email      TEXT NOT NULL UNIQUE,
            documento  TEXT NOT NULL UNIQUE
        )
    """)

    # --- Tabla materias (con fechas de evaluación) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS materias (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre          TEXT    NOT NULL,
            codigo          TEXT    NOT NULL UNIQUE,
            descripcion     TEXT,
            fecha_parcial1  TEXT,
            fecha_parcial2  TEXT,
            fecha_parcial3  TEXT,
            fecha_2t        TEXT
        )
    """)

    # --- Tabla docente_materia (N:M) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS docente_materia (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            docente_id INTEGER NOT NULL REFERENCES docentes(id)  ON DELETE CASCADE,
            materia_id INTEGER NOT NULL REFERENCES materias(id)  ON DELETE CASCADE,
            UNIQUE(docente_id, materia_id)
        )
    """)

    # --- Tabla estudiante_materia (N:M) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS estudiante_materia (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id INTEGER NOT NULL REFERENCES estudiantes(id) ON DELETE CASCADE,
            materia_id    INTEGER NOT NULL REFERENCES materias(id)    ON DELETE CASCADE,
            UNIQUE(estudiante_id, materia_id)
        )
    """)

    # --- Tabla notas (con nota_2t) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notas (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            estudiante_id INTEGER NOT NULL REFERENCES estudiantes(id),
            materia_id    INTEGER NOT NULL REFERENCES materias(id),
            parcial1      REAL    NOT NULL CHECK(parcial1 BETWEEN 0 AND 100),
            parcial2      REAL    NOT NULL CHECK(parcial2 BETWEEN 0 AND 100),
            parcial3      REAL    NOT NULL CHECK(parcial3 BETWEEN 0 AND 100),
            nota_2t       REAL    CHECK(nota_2t IS NULL OR nota_2t BETWEEN 0 AND 100),
            fecha_registro TEXT   NOT NULL,
            observacion   TEXT    DEFAULT '',
            activo        INTEGER NOT NULL DEFAULT 1
        )
    """)

    # --- Tabla logs_encadenados (con nota_2t anterior/nueva) ---
    cur.execute("""
        CREATE TABLE IF NOT EXISTS logs_encadenados (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp           TEXT    NOT NULL,
            accion              TEXT    NOT NULL CHECK(accion IN ('CREAR','MODIFICAR','ELIMINAR')),
            id_nota             INTEGER NOT NULL,
            estudiante_info     TEXT    NOT NULL,
            materia_info        TEXT    NOT NULL,
            parcial1_anterior   REAL,
            parcial2_anterior   REAL,
            parcial3_anterior   REAL,
            parcial1_nuevo      REAL,
            parcial2_nuevo      REAL,
            parcial3_nuevo      REAL,
            nota_2t_anterior    REAL,
            nota_2t_nueva       REAL,
            usuario             TEXT    NOT NULL,
            hash_anterior       TEXT    NOT NULL,
            hash_actual         TEXT    NOT NULL
        )
    """)

    conn.commit()

    # --- Datos de prueba (solo si la tabla está vacía) ---
    cur.execute("SELECT COUNT(*) FROM usuarios")
    if cur.fetchone()[0] == 0:
        _insertar_datos_prueba(cur)
        conn.commit()

    conn.close()


def _insertar_datos_prueba(cur: sqlite3.Cursor) -> None:
    """Inserta el administrador por defecto y usuarios de prueba."""

    # 1. Administrador por defecto
    cur.execute(
        "INSERT INTO administradores (nombre, apellido, email, documento) VALUES (?,?,?,?)",
        ("Admin", "POJAREZ", "admin@pojarez.edu", "12345678")
    )
    admin_id = cur.lastrowid
    salt = generar_salt()
    cur.execute(
        "INSERT INTO usuarios (username, password_hash, salt, rol, persona_id) VALUES (?,?,?,?,?)",
        ("admin@pojarez.edu", hash_password(salt, "12345678"), salt, "administrador", admin_id)
    )

    # 2. Docente de prueba
    cur.execute(
        "INSERT INTO docentes (nombre, apellido, email, documento) VALUES (?,?,?,?)",
        ("Juan", "Pérez", "docente1@pojarez.edu", "11111111")
    )
    docente_id = cur.lastrowid
    salt = generar_salt()
    cur.execute(
        "INSERT INTO usuarios (username, password_hash, salt, rol, persona_id) VALUES (?,?,?,?,?)",
        ("docente1@pojarez.edu", hash_password(salt, "11111111"), salt, "docente", docente_id)
    )

    # 3. Estudiante de prueba
    cur.execute(
        "INSERT INTO estudiantes (nombre, apellido, documento, email) VALUES (?,?,?,?)",
        ("María", "García", "22222222", "estudiante1@pojarez.edu")
    )
    est_id = cur.lastrowid
    salt = generar_salt()
    cur.execute(
        "INSERT INTO usuarios (username, password_hash, salt, rol, persona_id) VALUES (?,?,?,?,?)",
        ("estudiante1@pojarez.edu", hash_password(salt, "22222222"), salt, "estudiante", est_id)
    )

    # 4. Materia de prueba
    cur.execute(
        """INSERT INTO materias (nombre, codigo, descripcion,
           fecha_parcial1, fecha_parcial2, fecha_parcial3, fecha_2t)
           VALUES (?,?,?,?,?,?,?)""",
        ("Matemáticas", "MAT101", "Álgebra y cálculo básico",
         "2025-04-10", "2025-06-10", "2025-08-10", "2025-09-15")
    )
    mat_id = cur.lastrowid
    cur.execute(
        "INSERT INTO docente_materia (docente_id, materia_id) VALUES (?,?)",
        (docente_id, mat_id)
    )
    cur.execute(
        "INSERT INTO estudiante_materia (estudiante_id, materia_id) VALUES (?,?)",
        (est_id, mat_id)
    )


# ===========================================================================
# CRUD — Usuarios
# ===========================================================================

def obtener_usuario_por_username(username: str) -> Optional[Usuario]:
    """Busca un usuario por email. Retorna None si no existe."""
    with _conectar() as conn:
        row = conn.execute(
            "SELECT * FROM usuarios WHERE username = ?", (username.strip(),)
        ).fetchone()
    if row:
        return Usuario(row["id"], row["username"], row["password_hash"],
                       row["rol"], row["salt"], row["persona_id"])
    return None


def crear_usuario(username: str, password: str,
                  rol: str, persona_id: Optional[int] = None) -> int:
    """
    Inserta un nuevo usuario con salt aleatorio.
    Recibe la contraseña en texto plano y la almacena hasheada.
    """
    salt = generar_salt()
    phash = hash_password(salt, password)
    with _conectar() as conn:
        cur = conn.execute(
            "INSERT INTO usuarios (username, password_hash, salt, rol, persona_id) VALUES (?,?,?,?,?)",
            (username, phash, salt, rol, persona_id)
        )
        return cur.lastrowid


def actualizar_password(usuario_id: int, nueva_password: str) -> None:
    """Genera un nuevo salt y actualiza el hash de contraseña del usuario."""
    salt  = generar_salt()
    phash = hash_password(salt, nueva_password)
    with _conectar() as conn:
        conn.execute(
            "UPDATE usuarios SET password_hash=?, salt=? WHERE id=?",
            (phash, salt, usuario_id)
        )


def eliminar_usuario_por_persona(persona_id: int, rol: str) -> None:
    """Elimina el usuario vinculado a una persona."""
    with _conectar() as conn:
        conn.execute(
            "DELETE FROM usuarios WHERE persona_id=? AND rol=?",
            (persona_id, rol)
        )


# ===========================================================================
# CRUD — Administradores
# ===========================================================================

def listar_administradores() -> List[Administrador]:
    """Retorna todos los administradores ordenados por apellido."""
    with _conectar() as conn:
        rows = conn.execute(
            "SELECT * FROM administradores ORDER BY apellido, nombre"
        ).fetchall()
    return [Administrador(r["id"], r["nombre"], r["apellido"],
                          r["email"], r["documento"]) for r in rows]


def obtener_administrador(adm_id: int) -> Optional[Administrador]:
    """Obtiene un administrador por su ID."""
    with _conectar() as conn:
        row = conn.execute(
            "SELECT * FROM administradores WHERE id=?", (adm_id,)
        ).fetchone()
    if row:
        return Administrador(row["id"], row["nombre"], row["apellido"],
                             row["email"], row["documento"])
    return None


def crear_administrador(nombre: str, apellido: str,
                        email: str, documento: str) -> int:
    """Inserta un administrador y retorna su ID."""
    with _conectar() as conn:
        cur = conn.execute(
            "INSERT INTO administradores (nombre, apellido, email, documento) VALUES (?,?,?,?)",
            (nombre, apellido, email, documento)
        )
        return cur.lastrowid


def actualizar_administrador(adm_id: int, nombre: str, apellido: str,
                              email: str, documento: str) -> None:
    """Actualiza los datos de un administrador."""
    with _conectar() as conn:
        conn.execute(
            "UPDATE administradores SET nombre=?, apellido=?, email=?, documento=? WHERE id=?",
            (nombre, apellido, email, documento, adm_id)
        )


def eliminar_administrador(adm_id: int) -> bool:
    """
    Elimina un administrador si no es el último.
    Retorna False si es el único administrador.
    """
    with _conectar() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM administradores"
        ).fetchone()[0]
        if count <= 1:
            return False
        conn.execute("DELETE FROM administradores WHERE id=?", (adm_id,))
    return True


def contar_administradores() -> int:
    """Retorna el total de administradores registrados."""
    with _conectar() as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM administradores"
        ).fetchone()[0]


# ===========================================================================
# CRUD — Estudiantes
# ===========================================================================

def listar_estudiantes() -> List[Estudiante]:
    with _conectar() as conn:
        rows = conn.execute(
            "SELECT * FROM estudiantes ORDER BY apellido, nombre"
        ).fetchall()
    return [Estudiante(r["id"], r["nombre"], r["apellido"],
                       r["documento"], r["email"]) for r in rows]


def buscar_estudiantes(termino: str) -> List[Estudiante]:
    q = f"%{termino}%"
    with _conectar() as conn:
        rows = conn.execute(
            """SELECT * FROM estudiantes
               WHERE nombre LIKE ? OR apellido LIKE ? OR documento LIKE ?
               ORDER BY apellido""",
            (q, q, q)
        ).fetchall()
    return [Estudiante(r["id"], r["nombre"], r["apellido"],
                       r["documento"], r["email"]) for r in rows]


def obtener_estudiante(est_id: int) -> Optional[Estudiante]:
    with _conectar() as conn:
        row = conn.execute(
            "SELECT * FROM estudiantes WHERE id=?", (est_id,)
        ).fetchone()
    if row:
        return Estudiante(row["id"], row["nombre"], row["apellido"],
                          row["documento"], row["email"])
    return None


def crear_estudiante(nombre: str, apellido: str,
                     documento: str, email: str) -> int:
    with _conectar() as conn:
        cur = conn.execute(
            "INSERT INTO estudiantes (nombre, apellido, documento, email) VALUES (?,?,?,?)",
            (nombre, apellido, documento, email)
        )
        return cur.lastrowid


def actualizar_estudiante(est_id: int, nombre: str, apellido: str,
                          documento: str, email: str) -> None:
    with _conectar() as conn:
        conn.execute(
            "UPDATE estudiantes SET nombre=?, apellido=?, documento=?, email=? WHERE id=?",
            (nombre, apellido, documento, email, est_id)
        )


def eliminar_estudiante(est_id: int) -> bool:
    """Elimina un estudiante si no tiene notas activas."""
    with _conectar() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM notas WHERE estudiante_id=? AND activo=1",
            (est_id,)
        ).fetchone()[0]
        if count > 0:
            return False
        conn.execute("DELETE FROM estudiantes WHERE id=?", (est_id,))
    return True


def tiene_notas_estudiante(est_id: int) -> bool:
    with _conectar() as conn:
        c = conn.execute(
            "SELECT COUNT(*) FROM notas WHERE estudiante_id=? AND activo=1",
            (est_id,)
        ).fetchone()[0]
    return c > 0


# ===========================================================================
# CRUD — Docentes
# ===========================================================================

def listar_docentes() -> List[Docente]:
    with _conectar() as conn:
        rows = conn.execute(
            "SELECT * FROM docentes ORDER BY apellido, nombre"
        ).fetchall()
    return [Docente(r["id"], r["nombre"], r["apellido"],
                    r["email"], r["documento"]) for r in rows]


def buscar_docentes(termino: str) -> List[Docente]:
    q = f"%{termino}%"
    with _conectar() as conn:
        rows = conn.execute(
            "SELECT * FROM docentes WHERE nombre LIKE ? OR apellido LIKE ? ORDER BY apellido",
            (q, q)
        ).fetchall()
    return [Docente(r["id"], r["nombre"], r["apellido"],
                    r["email"], r["documento"]) for r in rows]


def obtener_docente(doc_id: int) -> Optional[Docente]:
    with _conectar() as conn:
        row = conn.execute(
            "SELECT * FROM docentes WHERE id=?", (doc_id,)
        ).fetchone()
    if row:
        return Docente(row["id"], row["nombre"], row["apellido"],
                       row["email"], row["documento"])
    return None


def crear_docente(nombre: str, apellido: str,
                  email: str, documento: str) -> int:
    with _conectar() as conn:
        cur = conn.execute(
            "INSERT INTO docentes (nombre, apellido, email, documento) VALUES (?,?,?,?)",
            (nombre, apellido, email, documento)
        )
        return cur.lastrowid


def actualizar_docente(doc_id: int, nombre: str, apellido: str,
                       email: str, documento: str) -> None:
    with _conectar() as conn:
        conn.execute(
            "UPDATE docentes SET nombre=?, apellido=?, email=?, documento=? WHERE id=?",
            (nombre, apellido, email, documento, doc_id)
        )


def eliminar_docente(doc_id: int) -> None:
    with _conectar() as conn:
        conn.execute("DELETE FROM docentes WHERE id=?", (doc_id,))


# ===========================================================================
# CRUD — Materias
# ===========================================================================

def listar_materias() -> List[Materia]:
    with _conectar() as conn:
        rows = conn.execute(
            "SELECT * FROM materias ORDER BY nombre"
        ).fetchall()
    return [Materia(r["id"], r["nombre"], r["codigo"], r["descripcion"],
                    r["fecha_parcial1"], r["fecha_parcial2"],
                    r["fecha_parcial3"], r["fecha_2t"]) for r in rows]


def buscar_materias(termino: str) -> List[Materia]:
    q = f"%{termino}%"
    with _conectar() as conn:
        rows = conn.execute(
            "SELECT * FROM materias WHERE nombre LIKE ? OR codigo LIKE ? ORDER BY nombre",
            (q, q)
        ).fetchall()
    return [Materia(r["id"], r["nombre"], r["codigo"], r["descripcion"],
                    r["fecha_parcial1"], r["fecha_parcial2"],
                    r["fecha_parcial3"], r["fecha_2t"]) for r in rows]


def obtener_materia(mat_id: int) -> Optional[Materia]:
    with _conectar() as conn:
        row = conn.execute(
            "SELECT * FROM materias WHERE id=?", (mat_id,)
        ).fetchone()
    if row:
        return Materia(row["id"], row["nombre"], row["codigo"], row["descripcion"],
                       row["fecha_parcial1"], row["fecha_parcial2"],
                       row["fecha_parcial3"], row["fecha_2t"])
    return None


def crear_materia(nombre: str, codigo: str, descripcion: str,
                  fp1=None, fp2=None, fp3=None, f2t=None) -> int:
    with _conectar() as conn:
        cur = conn.execute(
            """INSERT INTO materias
               (nombre, codigo, descripcion, fecha_parcial1, fecha_parcial2,
                fecha_parcial3, fecha_2t)
               VALUES (?,?,?,?,?,?,?)""",
            (nombre, codigo, descripcion, fp1, fp2, fp3, f2t)
        )
        return cur.lastrowid


def actualizar_materia(mat_id: int, nombre: str, codigo: str, descripcion: str,
                       fp1=None, fp2=None, fp3=None, f2t=None) -> None:
    with _conectar() as conn:
        conn.execute(
            """UPDATE materias SET nombre=?, codigo=?, descripcion=?,
               fecha_parcial1=?, fecha_parcial2=?, fecha_parcial3=?, fecha_2t=?
               WHERE id=?""",
            (nombre, codigo, descripcion, fp1, fp2, fp3, f2t, mat_id)
        )


def eliminar_materia(mat_id: int) -> bool:
    """Elimina una materia si no tiene notas activas."""
    with _conectar() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM notas WHERE materia_id=? AND activo=1",
            (mat_id,)
        ).fetchone()[0]
        if count > 0:
            return False
        conn.execute("DELETE FROM materias WHERE id=?", (mat_id,))
    return True


# ===========================================================================
# Asignaciones y relaciones
# ===========================================================================

def asignar_docente_materia(docente_id: int, materia_id: int) -> bool:
    try:
        with _conectar() as conn:
            conn.execute(
                "INSERT INTO docente_materia (docente_id, materia_id) VALUES (?,?)",
                (docente_id, materia_id)
            )
        return True
    except sqlite3.IntegrityError:
        return False


def desasignar_docente_materia(docente_id: int, materia_id: int) -> None:
    with _conectar() as conn:
        conn.execute(
            "DELETE FROM docente_materia WHERE docente_id=? AND materia_id=?",
            (docente_id, materia_id)
        )


def materias_de_docente(docente_id: int) -> List[Materia]:
    with _conectar() as conn:
        rows = conn.execute(
            """SELECT m.* FROM materias m
               JOIN docente_materia dm ON m.id = dm.materia_id
               WHERE dm.docente_id = ? ORDER BY m.nombre""",
            (docente_id,)
        ).fetchall()
    return [Materia(r["id"], r["nombre"], r["codigo"], r["descripcion"],
                    r["fecha_parcial1"], r["fecha_parcial2"],
                    r["fecha_parcial3"], r["fecha_2t"]) for r in rows]


def listar_asignaciones() -> List[dict]:
    with _conectar() as conn:
        rows = conn.execute(
            """SELECT dm.id,
                      d.nombre || ' ' || d.apellido AS docente,
                      m.nombre AS materia, m.codigo,
                      dm.docente_id, dm.materia_id
               FROM docente_materia dm
               JOIN docentes d ON d.id = dm.docente_id
               JOIN materias m ON m.id = dm.materia_id
               ORDER BY docente, materia"""
        ).fetchall()
    return [dict(r) for r in rows]


def inscribir_estudiante_materia(estudiante_id: int, materia_id: int) -> bool:
    try:
        with _conectar() as conn:
            conn.execute(
                "INSERT INTO estudiante_materia (estudiante_id, materia_id) VALUES (?,?)",
                (estudiante_id, materia_id)
            )
        return True
    except sqlite3.IntegrityError:
        return False


def desinscribir_estudiante_materia(estudiante_id: int, materia_id: int) -> None:
    with _conectar() as conn:
        conn.execute(
            "DELETE FROM estudiante_materia WHERE estudiante_id=? AND materia_id=?",
            (estudiante_id, materia_id)
        )


def listar_inscripciones() -> List[dict]:
    with _conectar() as conn:
        rows = conn.execute(
            """SELECT em.id,
                      e.nombre || ' ' || e.apellido AS estudiante,
                      m.nombre AS materia, m.codigo,
                      em.estudiante_id, em.materia_id
               FROM estudiante_materia em
               JOIN estudiantes e ON e.id = em.estudiante_id
               JOIN materias    m ON m.id = em.materia_id
               ORDER BY estudiante, materia"""
        ).fetchall()
    return [dict(r) for r in rows]


def estudiantes_de_materia(materia_id: int) -> List[Estudiante]:
    with _conectar() as conn:
        rows = conn.execute(
            """SELECT e.* FROM estudiantes e
               JOIN estudiante_materia em ON e.id = em.estudiante_id
               WHERE em.materia_id = ? ORDER BY e.apellido""",
            (materia_id,)
        ).fetchall()
    return [Estudiante(r["id"], r["nombre"], r["apellido"],
                       r["documento"], r["email"]) for r in rows]


def nota_pertenece_a_docente(nota_id: int, docente_id: int) -> bool:
    with _conectar() as conn:
        c = conn.execute(
            """SELECT COUNT(*) FROM notas n
               JOIN docente_materia dm ON dm.materia_id = n.materia_id
               WHERE n.id=? AND dm.docente_id=? AND n.activo=1""",
            (nota_id, docente_id)
        ).fetchone()[0]
    return c > 0


# ===========================================================================
# CRUD — Notas
# ===========================================================================

def listar_notas_admin() -> List[dict]:
    with _conectar() as conn:
        rows = conn.execute(
            """SELECT n.*,
                      e.nombre || ' ' || e.apellido AS estudiante_nombre,
                      e.documento,
                      m.nombre AS materia_nombre, m.codigo
               FROM notas n
               JOIN estudiantes e ON e.id = n.estudiante_id
               JOIN materias    m ON m.id = n.materia_id
               WHERE n.activo = 1
               ORDER BY e.apellido, m.nombre"""
        ).fetchall()
    return [dict(r) for r in rows]


def listar_notas_docente(docente_id: int) -> List[dict]:
    with _conectar() as conn:
        rows = conn.execute(
            """SELECT n.*,
                      e.nombre || ' ' || e.apellido AS estudiante_nombre,
                      e.documento,
                      m.nombre AS materia_nombre, m.codigo
               FROM notas n
               JOIN estudiantes e  ON e.id = n.estudiante_id
               JOIN materias    m  ON m.id = n.materia_id
               JOIN docente_materia dm ON dm.materia_id = n.materia_id
               WHERE n.activo = 1 AND dm.docente_id = ?
               ORDER BY e.apellido, m.nombre""",
            (docente_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def listar_notas_estudiante(estudiante_id: int) -> List[dict]:
    with _conectar() as conn:
        rows = conn.execute(
            """SELECT n.*,
                      m.nombre AS materia_nombre, m.codigo
               FROM notas n
               JOIN materias m ON m.id = n.materia_id
               WHERE n.activo = 1 AND n.estudiante_id = ?
               ORDER BY m.nombre""",
            (estudiante_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def obtener_nota(nota_id: int) -> Optional[dict]:
    with _conectar() as conn:
        row = conn.execute(
            """SELECT n.*,
                      e.nombre || ' ' || e.apellido AS estudiante_nombre,
                      e.documento,
                      m.nombre AS materia_nombre, m.codigo
               FROM notas n
               JOIN estudiantes e ON e.id = n.estudiante_id
               JOIN materias    m ON m.id = n.materia_id
               WHERE n.id = ? AND n.activo = 1""",
            (nota_id,)
        ).fetchone()
    return dict(row) if row else None


def crear_nota(estudiante_id: int, materia_id: int,
               p1: float, p2: float, p3: float,
               observacion: str = "") -> int:
    """Inserta una nueva nota (nota_2t = NULL por defecto)."""
    fecha = datetime.now().isoformat(sep=" ", timespec="seconds")
    with _conectar() as conn:
        cur = conn.execute(
            """INSERT INTO notas
               (estudiante_id, materia_id, parcial1, parcial2, parcial3,
                nota_2t, fecha_registro, observacion, activo)
               VALUES (?,?,?,?,?,NULL,?,?,1)""",
            (estudiante_id, materia_id, p1, p2, p3, fecha, observacion)
        )
        return cur.lastrowid


def actualizar_nota(nota_id: int, p1: float, p2: float, p3: float,
                    observacion: str = "", nota_2t=None) -> None:
    """
    Actualiza parciales, observación y nota_2t de una nota existente.
    Si nota_2t se provee, los parciales se mantienen pero son ignorados
    para el cálculo final (la nota final = nota_2t).
    """
    with _conectar() as conn:
        conn.execute(
            """UPDATE notas SET parcial1=?, parcial2=?, parcial3=?,
               observacion=?, nota_2t=?
               WHERE id=? AND activo=1""",
            (p1, p2, p3, observacion, nota_2t, nota_id)
        )


def eliminar_nota_soft(nota_id: int) -> None:
    """Marca una nota como inactiva (soft-delete)."""
    with _conectar() as conn:
        conn.execute(
            "UPDATE notas SET activo=0 WHERE id=?", (nota_id,)
        )


# ===========================================================================
# CRUD — Logs encadenados
# ===========================================================================

def insertar_log(log: LogEncadenado) -> None:
    """Inserta un registro de log en la tabla logs_encadenados."""
    with _conectar() as conn:
        conn.execute(
            """INSERT INTO logs_encadenados
               (timestamp, accion, id_nota, estudiante_info, materia_info,
                parcial1_anterior, parcial2_anterior, parcial3_anterior,
                parcial1_nuevo,    parcial2_nuevo,    parcial3_nuevo,
                nota_2t_anterior,  nota_2t_nueva,
                usuario, hash_anterior, hash_actual)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (log.timestamp, log.accion, log.id_nota,
             log.estudiante_info, log.materia_info,
             log.parcial1_anterior, log.parcial2_anterior, log.parcial3_anterior,
             log.parcial1_nuevo,    log.parcial2_nuevo,    log.parcial3_nuevo,
             log.nota_2t_anterior,  log.nota_2t_nueva,
             log.usuario, log.hash_anterior, log.hash_actual)
        )


def obtener_ultimo_hash() -> str:
    """Retorna el hash_actual del último log. Si no hay logs, retorna 64 ceros."""
    with _conectar() as conn:
        row = conn.execute(
            "SELECT hash_actual FROM logs_encadenados ORDER BY id DESC LIMIT 1"
        ).fetchone()
    return row["hash_actual"] if row else "0" * 64


def listar_logs() -> List[dict]:
    """Retorna todos los logs ordenados por ID."""
    with _conectar() as conn:
        rows = conn.execute(
            "SELECT * FROM logs_encadenados ORDER BY id"
        ).fetchall()
    return [dict(r) for r in rows]
