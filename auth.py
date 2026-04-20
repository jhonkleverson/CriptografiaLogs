# =============================================================================
# auth.py — Sistema de Notas POJAREZ
# Autenticación con salt + SHA-256, control de acceso por rol.
# CAMBIOS v2: login usa SHA256(salt+password), nuevo helper obtener_usuario_id()
# =============================================================================

from typing import Optional
import db
from models import Usuario

_usuario_activo: Optional[Usuario] = None


def usuario_activo() -> Optional[Usuario]:
    """Retorna el usuario actualmente autenticado, o None."""
    return _usuario_activo


def esta_autenticado() -> bool:
    return _usuario_activo is not None


def login(username: str, password: str) -> Optional[Usuario]:
    """
    Autentica al usuario verificando SHA-256(salt + password).
    Retorna el objeto Usuario si es correcto, None si falla.
    """
    global _usuario_activo
    if not username.strip() or not password.strip():
        return None
    usuario = db.obtener_usuario_por_username(username.strip())
    if usuario is None:
        return None
    # Verificar con el salt almacenado
    hash_calculado = db.hash_password(usuario.salt, password)
    if hash_calculado != usuario.password_hash:
        return None
    _usuario_activo = usuario
    return usuario


def logout() -> None:
    """Cierra la sesión actual."""
    global _usuario_activo
    _usuario_activo = None


# ---------------------------------------------------------------------------
# Helpers de rol
# ---------------------------------------------------------------------------

def es_administrador() -> bool:
    return _usuario_activo is not None and _usuario_activo.rol == "administrador"


def es_docente() -> bool:
    return _usuario_activo is not None and _usuario_activo.rol == "docente"


def es_estudiante() -> bool:
    return _usuario_activo is not None and _usuario_activo.rol == "estudiante"


def obtener_rol() -> str:
    if _usuario_activo is None:
        raise RuntimeError("No hay sesión activa.")
    return _usuario_activo.rol


def obtener_persona_id() -> Optional[int]:
    if _usuario_activo is None:
        return None
    return _usuario_activo.persona_id


def obtener_usuario_id() -> Optional[int]:
    """Retorna el ID del usuario activo (tabla usuarios)."""
    if _usuario_activo is None:
        return None
    return _usuario_activo.id


# ---------------------------------------------------------------------------
# Permisos
# ---------------------------------------------------------------------------

def puede_gestionar_usuarios() -> bool:
    return es_administrador()


def puede_ver_logs() -> bool:
    return es_administrador()


def puede_modificar_notas(nota_id: Optional[int] = None,
                           materia_id: Optional[int] = None) -> bool:
    if es_administrador():
        return True
    if es_docente():
        persona_id = obtener_persona_id()
        if persona_id is None:
            return False
        if nota_id is not None:
            return db.nota_pertenece_a_docente(nota_id, persona_id)
        if materia_id is not None:
            materias = db.materias_de_docente(persona_id)
            return any(m.id == materia_id for m in materias)
        return False
    return False


def puede_eliminar_notas() -> bool:
    return es_administrador()


def verificar_password_actual(password: str) -> bool:
    """Verifica si la contraseña ingresada coincide con la del usuario activo."""
    if _usuario_activo is None:
        return False
    hash_calculado = db.hash_password(_usuario_activo.salt, password)
    return hash_calculado == _usuario_activo.password_hash
