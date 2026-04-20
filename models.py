# =============================================================================
# models.py — Sistema de Notas POJAREZ
# Define las estructuras de datos (modelos) usadas en todo el sistema.
# =============================================================================

from dataclasses import dataclass
from typing import Optional


# ---------------------------------------------------------------------------
# Usuario del sistema
# ---------------------------------------------------------------------------
@dataclass
class Usuario:
    """Representa un usuario autenticable con rol asignado."""
    id: Optional[int]
    username: str                         # email del usuario (único)
    password_hash: str                    # SHA-256(salt + password)
    rol: str                              # 'administrador' | 'docente' | 'estudiante'
    salt: str                             # salt aleatorio hex generado con os.urandom(16)
    persona_id: Optional[int] = None      # FK a administradores, docentes o estudiantes


# ---------------------------------------------------------------------------
# Administrador
# ---------------------------------------------------------------------------
@dataclass
class Administrador:
    """Administrador del sistema (personal del área de sistemas)."""
    id: Optional[int]
    nombre: str
    apellido: str
    email: str
    documento: str                        # Usado como contraseña inicial


# ---------------------------------------------------------------------------
# Personas
# ---------------------------------------------------------------------------
@dataclass
class Estudiante:
    """Estudiante inscrito en la institución."""
    id: Optional[int]
    nombre: str
    apellido: str
    documento: str                        # Nro. de documento único
    email: str


@dataclass
class Docente:
    """Docente que imparte materias."""
    id: Optional[int]
    nombre: str
    apellido: str
    email: str
    documento: str                        # Usado como contraseña inicial


# ---------------------------------------------------------------------------
# Materias
# ---------------------------------------------------------------------------
@dataclass
class Materia:
    """Materia académica con código único y fechas de evaluación opcionales."""
    id: Optional[int]
    nombre: str
    codigo: str                           # Código único, ej. "MAT101"
    descripcion: str
    fecha_parcial1: Optional[str] = None  # DATE ISO (YYYY-MM-DD), opcional
    fecha_parcial2: Optional[str] = None
    fecha_parcial3: Optional[str] = None
    fecha_2t: Optional[str] = None        # Fecha del segundo turno


# ---------------------------------------------------------------------------
# Relaciones
# ---------------------------------------------------------------------------
@dataclass
class DocenteMateria:
    """Asignación de un docente a una materia (N:M)."""
    id: Optional[int]
    docente_id: int
    materia_id: int


@dataclass
class EstudianteMateria:
    """Inscripción de un estudiante en una materia (N:M)."""
    id: Optional[int]
    estudiante_id: int
    materia_id: int


# ---------------------------------------------------------------------------
# Notas
# ---------------------------------------------------------------------------
@dataclass
class Nota:
    """
    Nota de un estudiante en una materia.
    - Tres parciales (0-100 obligatorios).
    - nota_2t: NULL hasta que el promedio < 51 y se habilita recuperación.
      Una vez ingresada, reemplaza completamente a los parciales como nota final.
    - activo=False implementa el soft-delete.
    """
    id: Optional[int]
    estudiante_id: int
    materia_id: int
    parcial1: float                       # 0 – 100
    parcial2: float
    parcial3: float
    fecha_registro: str                   # ISO-8601 automático
    observacion: str = ""
    activo: bool = True                   # False = eliminada lógicamente
    nota_2t: Optional[float] = None       # NULL = no aplica; >= 0 = tiene 2T


# ---------------------------------------------------------------------------
# Log encadenado
# ---------------------------------------------------------------------------
@dataclass
class LogEncadenado:
    """
    Registro inmutable de cada operación sobre una nota.
    hash_actual = SHA-256 de la concatenación de todos los campos + hash_anterior.
    Incluye nota_2t anterior y nuevo para trazabilidad completa.
    """
    id: Optional[int]
    timestamp: str
    accion: str                           # 'CREAR' | 'MODIFICAR' | 'ELIMINAR'
    id_nota: int
    estudiante_info: str                  # "Nombre Apellido - DOC"
    materia_info: str                     # "Nombre - CODIGO"
    parcial1_anterior: Optional[float]
    parcial2_anterior: Optional[float]
    parcial3_anterior: Optional[float]
    parcial1_nuevo: Optional[float]
    parcial2_nuevo: Optional[float]
    parcial3_nuevo: Optional[float]
    nota_2t_anterior: Optional[float]     # NUEVO: 2T antes de la operación
    nota_2t_nueva: Optional[float]        # NUEVO: 2T después de la operación
    usuario: str
    hash_anterior: str                    # 64 ceros en el primer log
    hash_actual: str                      # SHA-256 calculado
