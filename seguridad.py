# -*- coding: utf-8 -*-
"""seguridad.py · Escudo integral de 10 capas para Geriatría OS, VitalMarket y Vínculo Familiar."""
import hashlib
import hmac
from html import escape
import re
import secrets as _sec
import time
import streamlit as st

CLAVES_PROHIBIDAS = {
    "123456", "1234567", "12345678", "123456789", "1234567890",
    "password", "qwerty", "qwerty123", "admin", "admin123", "111111",
    "000000", "colombia", "geriatria", "vitalmarket", "familia", "abc12345"
}

def _store_intentos():
    if "_sec_rate" not in st.session_state:
        st.session_state["_sec_rate"] = {}
    return st.session_state["_sec_rate"]

def verificar_limite_intentos(cubo, max_intentos=5, bloqueo_seg=300):
    st_r = _store_intentos()
    info = st_r.get(cubo)
    if not info:
        return
    ahora = time.time()
    if info.get("bloqueado_hasta", 0) > ahora:
        rest = int(info["bloqueado_hasta"] - ahora)
        raise PermissionError(f"Demasiados intentos fallidos. Intenta de nuevo en {rest} segundos.")
    if info.get("bloqueado_hasta", 0) and info["bloqueado_hasta"] <= ahora:
        st_r.pop(cubo, None)

def registrar_fallo(cubo, max_intentos=5, bloqueo_seg=300):
    st_r = _store_intentos()
    info = st_r.setdefault(cubo, {"n": 0, "bloqueado_hasta": 0})
    info["n"] += 1
    if info["n"] >= max_intentos:
        info["bloqueado_hasta"] = time.time() + bloqueo_seg

def limpiar_intentos(cubo):
    _store_intentos().pop(cubo, None)

def validar_clave_segura(clave, min_len=6):
    c = str(clave or "").strip()
    if len(c) < min_len:
        raise ValueError(f"La contraseña debe tener al menos {min_len} caracteres.")
    if c.lower() in CLAVES_PROHIBIDAS or len(set(c.lower())) < 3:
        raise ValueError("Contraseña demasiado débil o común. Usa una combinación más segura.")
    return True

def sanitizar_celda_sheet(valor):
    if not isinstance(valor, str):
        return valor
    v = valor.replace("\x00", "").strip()
    if v and v[0] in ("=", "+", "-", "@", "\t", "\r"):
        if not re.match(r"^[\+\-]\d", v):
            v = "'" + v
    return v

def sanitizar_registro(fila_dict):
    return {k: sanitizar_celda_sheet(v) for k, v in fila_dict.items()}

def limpiar_texto_html(texto):
    return escape(str(texto or ""))

def huella_archivo_sha256(bytes_data):
    raw = bytes_data.getvalue() if hasattr(bytes_data, "getvalue") else bytes(bytes_data)
    return hashlib.sha256(raw).hexdigest()

def filtrar_salida_ia(texto):
    t = str(texto or "")
    patrones_sensibles = [r"AIza[0-9A-Za-z\-_]{20,}", r"gsk_[0-9A-Za-z]{20,}", r"BEGIN PRIVATE KEY", r"secrets\.toml"]
    for pat in patrones_sensibles:
        if re.search(pat, t):
            return "🛡️ Respuesta bloqueada por políticas de seguridad y protección de credenciales."
    return t


OTP_TTL_SEG = 600  # 10 minutos de vigencia real para códigos OTP


def crear_otp_payload(codigo, ttl_seg=OTP_TTL_SEG, **extra):
    """Genera un payload OTP con sal, hash SHA-256 y expiración real (TTL)."""
    sal = _sec.token_hex(16)
    cod_limpio = str(codigo or "").strip()
    cod_hash = hashlib.sha256(f"{sal}:{cod_limpio}".encode("utf-8")).hexdigest()
    payload = {
        "sal": sal,
        "cod_hash": cod_hash,
        "expira_en": time.time() + int(ttl_seg),
        "intentos": 0,
        "validado": False,
    }
    payload.update(extra)
    return payload


def otp_vigente(payload):
    """True si el payload OTP existe y no ha superado su fecha de expiración."""
    return bool(payload) and time.time() <= float(payload.get("expira_en", 0))


def verificar_otp_payload(payload, codigo_ingresado, max_intentos=5):
    """Valida un código OTP contra su hash y TTL. Devuelve (ok, estado) donde estado es '', 'EXPIRADO', 'BLOQUEADO' o 'INCORRECTO'."""
    if not payload:
        return False, "EXPIRADO"
    if not otp_vigente(payload):
        return False, "EXPIRADO"
    payload["intentos"] = int(payload.get("intentos", 0)) + 1
    if payload["intentos"] > max_intentos:
        return False, "BLOQUEADO"
    sal = str(payload.get("sal", ""))
    esperado = str(payload.get("cod_hash", ""))
    ingresado_hash = hashlib.sha256(f"{sal}:{str(codigo_ingresado or '').strip()}".encode("utf-8")).hexdigest()
    if hmac.compare_digest(ingresado_hash, esperado):
        return True, ""
    return False, "INCORRECTO"


def marcar_otp_validado(payload, extension_seg=1800):
    """Marca un OTP como validado y extiende la ventana para completar el formulario asociado."""
    payload["validado"] = True
    payload["ok"] = True
    payload["expira_en"] = time.time() + int(extension_seg)
    return payload
