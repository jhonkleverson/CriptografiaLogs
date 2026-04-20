# =============================================================================
# log_chain.py — Sistema de Notas POJAREZ
# Núcleo de seguridad: logs encadenados SHA-256.
# CAMBIOS v2: incluye nota_2t_anterior y nota_2t_nueva en el hash y en el log.
# =============================================================================

import hashlib
from datetime import datetime
from typing import Tuple, List

import db
from models import LogEncadenado


def calcular_hash(
    timestamp, accion, id_nota,
    estudiante_info, materia_info,
    p1_ant, p2_ant, p3_ant,
    p1_nvo, p2_nvo, p3_nvo,
    nota_2t_ant, nota_2t_nvo,
    usuario, hash_anterior
) -> str:
    """
    SHA-256 de la concatenación de todos los campos del log separados por '|'.
    Incluye nota_2t_anterior y nota_2t_nueva para trazabilidad completa del 2T.
    """
    cadena = "|".join([
        str(timestamp), str(accion), str(id_nota),
        str(estudiante_info), str(materia_info),
        str(p1_ant), str(p2_ant), str(p3_ant),
        str(p1_nvo), str(p2_nvo), str(p3_nvo),
        str(nota_2t_ant), str(nota_2t_nvo),
        str(usuario), str(hash_anterior),
    ])
    return hashlib.sha256(cadena.encode("utf-8")).hexdigest()


def _info_estudiante(nota_dict: dict) -> str:
    return f"{nota_dict.get('estudiante_nombre', '')} - {nota_dict.get('documento', '')}"


def _info_materia(nota_dict: dict) -> str:
    return f"{nota_dict.get('materia_nombre', '')} - {nota_dict.get('codigo', '')}"


def registrar_log_crear(nota_id: int, usuario: str) -> None:
    """Log de creación: anteriores = None, nuevos = valores actuales."""
    nota = db.obtener_nota(nota_id)
    if nota is None:
        return
    timestamp     = datetime.now().isoformat(sep=" ", timespec="seconds")
    hash_anterior = db.obtener_ultimo_hash()
    hash_actual   = calcular_hash(
        timestamp, "CREAR", nota_id,
        _info_estudiante(nota), _info_materia(nota),
        None, None, None,
        nota["parcial1"], nota["parcial2"], nota["parcial3"],
        None, nota["nota_2t"],
        usuario, hash_anterior
    )
    db.insertar_log(LogEncadenado(
        id=None, timestamp=timestamp, accion="CREAR", id_nota=nota_id,
        estudiante_info=_info_estudiante(nota), materia_info=_info_materia(nota),
        parcial1_anterior=None, parcial2_anterior=None, parcial3_anterior=None,
        parcial1_nuevo=nota["parcial1"], parcial2_nuevo=nota["parcial2"],
        parcial3_nuevo=nota["parcial3"],
        nota_2t_anterior=None, nota_2t_nueva=nota["nota_2t"],
        usuario=usuario, hash_anterior=hash_anterior, hash_actual=hash_actual,
    ))


def registrar_log_modificar(
    nota_id: int,
    p1_ant: float, p2_ant: float, p3_ant: float,
    nota_2t_ant,
    usuario: str
) -> None:
    """
    Log de modificación.
    Recibe los valores ANTERIORES antes del UPDATE.
    Los nuevos se leen de la BD tras la actualización.
    """
    nota = db.obtener_nota(nota_id)
    if nota is None:
        return
    timestamp     = datetime.now().isoformat(sep=" ", timespec="seconds")
    hash_anterior = db.obtener_ultimo_hash()
    hash_actual   = calcular_hash(
        timestamp, "MODIFICAR", nota_id,
        _info_estudiante(nota), _info_materia(nota),
        p1_ant, p2_ant, p3_ant,
        nota["parcial1"], nota["parcial2"], nota["parcial3"],
        nota_2t_ant, nota["nota_2t"],
        usuario, hash_anterior
    )
    db.insertar_log(LogEncadenado(
        id=None, timestamp=timestamp, accion="MODIFICAR", id_nota=nota_id,
        estudiante_info=_info_estudiante(nota), materia_info=_info_materia(nota),
        parcial1_anterior=p1_ant, parcial2_anterior=p2_ant, parcial3_anterior=p3_ant,
        parcial1_nuevo=nota["parcial1"], parcial2_nuevo=nota["parcial2"],
        parcial3_nuevo=nota["parcial3"],
        nota_2t_anterior=nota_2t_ant, nota_2t_nueva=nota["nota_2t"],
        usuario=usuario, hash_anterior=hash_anterior, hash_actual=hash_actual,
    ))


def registrar_log_eliminar(
    nota_id: int,
    p1: float, p2: float, p3: float,
    nota_2t,
    estudiante_info: str, materia_info: str,
    usuario: str
) -> None:
    """Log de eliminación (soft-delete). Recibe todos los datos antes del delete."""
    timestamp     = datetime.now().isoformat(sep=" ", timespec="seconds")
    hash_anterior = db.obtener_ultimo_hash()
    hash_actual   = calcular_hash(
        timestamp, "ELIMINAR", nota_id,
        estudiante_info, materia_info,
        p1, p2, p3,
        None, None, None,
        nota_2t, None,
        usuario, hash_anterior
    )
    db.insertar_log(LogEncadenado(
        id=None, timestamp=timestamp, accion="ELIMINAR", id_nota=nota_id,
        estudiante_info=estudiante_info, materia_info=materia_info,
        parcial1_anterior=p1, parcial2_anterior=p2, parcial3_anterior=p3,
        parcial1_nuevo=None, parcial2_nuevo=None, parcial3_nuevo=None,
        nota_2t_anterior=nota_2t, nota_2t_nueva=None,
        usuario=usuario, hash_anterior=hash_anterior, hash_actual=hash_actual,
    ))


def verificar_integridad() -> Tuple[bool, List[dict]]:
    """
    Recorre todos los logs, recalcula cada hash y verifica encadenamiento.
    Retorna (True, []) si la cadena está íntegra, o (False, [errores]).
    """
    logs    = db.listar_logs()
    errores = []
    hash_prv = "0" * 64

    for log in logs:
        if log["hash_anterior"] != hash_prv:
            errores.append({
                "id": log["id"],
                "problema": "HASH_ANTERIOR_NO_COINCIDE",
                "esperado": hash_prv,
                "encontrado": log["hash_anterior"],
            })

        hash_esperado = calcular_hash(
            log["timestamp"], log["accion"], log["id_nota"],
            log["estudiante_info"], log["materia_info"],
            log["parcial1_anterior"], log["parcial2_anterior"], log["parcial3_anterior"],
            log["parcial1_nuevo"],    log["parcial2_nuevo"],    log["parcial3_nuevo"],
            log["nota_2t_anterior"],  log["nota_2t_nueva"],
            log["usuario"], log["hash_anterior"]
        )

        if hash_esperado != log["hash_actual"]:
            errores.append({
                "id": log["id"],
                "problema": "HASH_ACTUAL_ALTERADO",
                "esperado": hash_esperado,
                "encontrado": log["hash_actual"],
            })

        hash_prv = log["hash_actual"]

    return len(errores) == 0, errores
