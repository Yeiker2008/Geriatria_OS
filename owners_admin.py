"""
owners_admin_v2.py — Gestión de cuentas adicionales de Propietario / Administrador
con contraseña temporal AUTO-GENERADA y cambio obligatorio en el primer ingreso.

Mejoras v2:
- Al crear un nuevo administrador ya NO tienes que inventar una clave ni pelearte con
  "contraseña demasiado débil": el sistema genera una clave temporal segura automática.
- Guarda `Cambiar_Clave = "SI"` en `owners_equipo` (`OS_Control` / CSV local).
- Al primer ingreso de ese administrador, `pantalla_cambio_clave_owner()` le pide
  definir su propia contraseña antes de entrar al panel — y enseguida se le dispara
  el tutorial interactivo (`tutorial_v3.py`).
- En "Ver y gestionar accesos" también puedes generar una nueva clave temporal en 1 clic.
"""

from __future__ import annotations

from datetime import datetime
import re
import secrets
import string
from typing import Any, Dict

import streamlit as st

import nucleo as N


TABLA_OWNERS = "owners_equipo"
COLUMNAS_OWNERS = [
    "Usuario",
    "Password_Hash",
    "Nombre",
    "Rol",
    "Activo",
    "Cambiar_Clave",
    "Creado_Por",
    "Creado_En",
]


def registrar_esquema() -> None:
    """Registra la tabla `owners_equipo` en ESQUEMA_CONTROL si aún no existe."""
    try:
        if hasattr(N, "ESQUEMA_CONTROL") and TABLA_OWNERS not in N.ESQUEMA_CONTROL:
            N.ESQUEMA_CONTROL[TABLA_OWNERS] = list(COLUMNAS_OWNERS)
    except Exception:
        pass


registrar_esquema()


def _limpiar_usuario(u: str) -> str:
    return re.sub(r"[^a-z0-9._-]+", "", (u or "").strip().lower())


def _leer_equipo(fresco: bool = False):
    registrar_esquema()
    try:
        return N.leer(TABLA_OWNERS, fresco=fresco)
    except Exception:
        return []


def _iter_filas(datos):
    if datos is None:
        return []
    if hasattr(datos, "to_dict"):
        return datos.to_dict(orient="records")
    if isinstance(datos, list):
        return datos
    return []


def generar_clave_temporal(longitud: int = 12) -> str:
    """Genera una clave temporal segura (mayúscula, minúscula, dígitos y símbolo)."""
    mayus = string.ascii_uppercase
    minus = string.ascii_lowercase
    dig = string.digits
    simb = "!@#$%&*"
    base = [
        secrets.choice(mayus),
        secrets.choice(minus),
        secrets.choice(dig),
        secrets.choice(simb),
    ]
    alfabeto = mayus + minus + dig
    base += [secrets.choice(alfabeto) for _ in range(max(8, longitud) - 4)]
    secrets.SystemRandom().shuffle(base)
    return "Gos-" + "".join(base)


def _validar_clave_segura(pw: str) -> tuple[bool, str]:
    pw = pw or ""
    if hasattr(N, "validar_clave"):
        try:
            res = N.validar_clave(pw)
            if isinstance(res, tuple):
                return bool(res[0]), str(res[1])
            if res:
                return True, ""
            return False, "Usa mínimo 8 caracteres mezclando mayúsculas, minúsculas y números."
        except Exception:
            pass
    if len(pw) < 8 or not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        return False, "Usa mínimo 8 caracteres mezclando letras y números."
    return True, ""


def _buscar_fila_owner(usuario: str, fresco: bool = False) -> Dict[str, Any] | None:
    u = _limpiar_usuario(usuario)
    if not u:
        return None
    for fila in _iter_filas(_leer_equipo(fresco=fresco)):
        if _limpiar_usuario(str(fila.get("Usuario", ""))) == u:
            return fila
    return None


def verificar_owner_ampliado(cfg: Dict[str, Any], usuario: str, password: str) -> bool:
    """
    1) Primero valida contra los Secrets originales (`N.verificar_owner`).
    2) Si no coincide, valida contra `owners_equipo` en `OS_Control`.
    """
    if N.verificar_owner(cfg, usuario, password):
        return True

    fila = _buscar_fila_owner(usuario, fresco=False)
    if not fila:
        return False
    if str(fila.get("Activo", "SI")).strip().upper() not in ("SI", "SÍ", "TRUE", "1", "ACTIVO"):
        return False
    pw_hash = str(fila.get("Password_Hash", ""))
    return bool(pw_hash and N.verificar_pw(password, pw_hash))


def requiere_cambio_clave_owner(usuario: str) -> bool:
    """Retorna True si el administrador creado desde el panel aún debe cambiar su clave temporal."""
    fila = _buscar_fila_owner(usuario, fresco=False)
    if not fila:
        return False
    return str(fila.get("Cambiar_Clave", "NO")).strip().upper() in ("SI", "SÍ", "TRUE", "1")


def pantalla_cambio_clave_owner(usuario: str) -> bool:
    """
    Muestra una pantalla obligatoria de cambio de clave si el admin entró con clave temporal.
    Retorna True si bloqueó la vista (para hacer `st.stop()` en app.py), False si puede continuar.
    """
    if not requiere_cambio_clave_owner(usuario):
        return False

    st.markdown("## 🔑 Crea tu contraseña personal")
    st.info(
        f"Hola **{usuario}**, ingresaste con una contraseña temporal. "
        "Por seguridad, elige tu propia contraseña para entrar al Panel de Propietarios."
    )
    with st.form("form_cambio_clave_owner_primera"):
        nueva = st.text_input("Nueva contraseña", type="password", placeholder="Mínimo 8 caracteres, letras y números")
        repetir = st.text_input("Repite la nueva contraseña", type="password", placeholder="Escríbela igual")
        ok = st.form_submit_button("✅ Guardar y entrar", type="primary")

    if ok:
        if nueva != repetir:
            st.error("Las dos contraseñas no coinciden.")
        else:
            val, msg = _validar_clave_segura(nueva)
            if not val:
                st.error(msg)
            else:
                try:
                    N.actualizar(
                        TABLA_OWNERS,
                        "Usuario",
                        _limpiar_usuario(usuario),
                        {"Password_Hash": N.hash_pw(nueva), "Cambiar_Clave": "NO"},
                    )
                    try:
                        N.log_control(usuario, "CAMBIO_CLAVE_OWNER", "Cambio obligatorio completado")
                    except Exception:
                        pass
                    st.success("¡Contraseña actualizada! Entrando al panel…")
                    st.rerun()
                except Exception as err:
                    st.error(f"No se pudo guardar tu nueva contraseña: {err}")
    return True


def panel_equipo_owner(usuario_actual: str = "owner") -> None:
    """Interfaz visual dentro de Sistema (Owner) para crear y gestionar admins."""
    registrar_esquema()

    st.markdown("### 👥 Equipo Administrador (Panel de Propietarios)")
    st.caption(
        "Crea accesos adicionales con **contraseña temporal generada automáticamente**. "
        "Al entrar por primera vez, cada administrador crea su propia clave y ve todo el tutorial interactivo."
    )

    # Si recién se creó un usuario, mostrar sus credenciales de forma clara para copiar
    ultimo = st.session_state.get("_oa_ultimo_creado")
    if ultimo:
        with st.container(border=True):
            st.success(f"✅ Acceso listo para **{ultimo['nombre']}**")
            st.markdown("Envíale estos datos para su **primer ingreso** (la app le pedirá cambiar la clave):")
            st.code(
                f"Código: OWNER\nUsuario: {ultimo['usuario']}\nClave temporal: {ultimo['clave']}",
                language="text",
            )
            if st.button("Listo, ya los copié", key="oa_cerrar_cred"):
                st.session_state.pop("_oa_ultimo_creado", None)
                st.rerun()

    tab_crear, tab_lista = st.tabs(["➕ Crear nuevo administrador", "📋 Ver y gestionar accesos"])

    with tab_crear:
        with st.form("form_crear_owner_equipo", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                nuevo_nombre = st.text_input("Nombre completo", placeholder="Ej. Laura Gómez")
                nuevo_usuario = st.text_input(
                    "Usuario de acceso (sin espacios)",
                    placeholder="Ej. laura.admin",
                    help="Se usará junto con el código OWNER en la pantalla de inicio de sesión.",
                )
            with c2:
                nuevo_rol = st.selectbox(
                    "Cargo / Rol interno",
                    ["Administrador / Propietario", "Socio", "Soporte e Implementación"],
                )
                st.info("🔐 La contraseña temporal se **genera automáticamente** y se muestra lista para copiar.")

            enviar = st.form_submit_button("✅ Crear acceso con clave temporal", type="primary")

        if enviar:
            u = _limpiar_usuario(nuevo_usuario)
            nombre = (nuevo_nombre or "").strip()
            if not nombre:
                st.error("Escribe el nombre completo de la persona.")
            elif len(u) < 3:
                st.error("El usuario debe tener al menos 3 caracteres válidos (letras, números, punto o guion).")
            else:
                existentes = {
                    _limpiar_usuario(str(f.get("Usuario", "")))
                    for f in _iter_filas(_leer_equipo(fresco=True))
                }
                if u in existentes:
                    st.warning(f"El usuario **{u}** ya existe en el equipo administrador.")
                else:
                    clave_temp = generar_clave_temporal()
                    fila = {
                        "Usuario": u,
                        "Password_Hash": N.hash_pw(clave_temp),
                        "Nombre": nombre,
                        "Rol": nuevo_rol,
                        "Activo": "SI",
                        "Cambiar_Clave": "SI",
                        "Creado_Por": usuario_actual,
                        "Creado_En": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    }
                    try:
                        N.agregar(TABLA_OWNERS, fila)
                        try:
                            N.log_control(usuario_actual, "CREAR_OWNER_EQUIPO", f"Nuevo admin: {u} ({nuevo_rol})")
                        except Exception:
                            pass
                        st.session_state["_oa_ultimo_creado"] = {
                            "nombre": nombre,
                            "usuario": u,
                            "clave": clave_temp,
                        }
                        st.rerun()
                    except Exception as err:
                        st.error(f"No se pudo guardar el nuevo administrador: {err}")

    with tab_lista:
        filas = _iter_filas(_leer_equipo(fresco=True))
        if not filas:
            st.info(
                "Aún no has creado administradores adicionales desde aquí. "
                "Tu cuenta principal de Secrets sigue activa siempre."
            )
            return

        for i, fila in enumerate(filas):
            u = str(fila.get("Usuario", ""))
            nombre = str(fila.get("Nombre", u))
            rol = str(fila.get("Rol", "Administrador"))
            activo = str(fila.get("Activo", "SI")).strip().upper() in ("SI", "SÍ", "TRUE", "1", "ACTIVO")
            pend_clave = str(fila.get("Cambiar_Clave", "NO")).strip().upper() in ("SI", "SÍ", "TRUE", "1")
            creado_en = str(fila.get("Creado_En", ""))

            with st.container(border=True):
                col_info, col_acc = st.columns([3, 2])
                with col_info:
                    badge = "🟢 Activo" if activo else "🔴 Suspendido"
                    et_clave = " · ⏳ Clave temporal pendiente" if pend_clave else ""
                    st.markdown(f"**{nombre}** (`{u}`) · {badge}{et_clave}")
                    st.caption(f"{rol} · Creado: {creado_en or 'N/A'}")
                with col_acc:
                    etiqueta_est = "Suspender" if activo else "Reactivar"
                    if st.button(etiqueta_est, key=f"oa_toggle_{i}_{u}"):
                        try:
                            N.actualizar(
                                TABLA_OWNERS,
                                "Usuario",
                                u,
                                {"Activo": "NO" if activo else "SI"},
                            )
                            st.rerun()
                        except Exception as err:
                            st.error(f"Error al actualizar: {err}")

                    if st.button("🔑 Nueva clave temporal", key=f"oa_rst_{i}_{u}"):
                        nueva_temp = generar_clave_temporal()
                        try:
                            N.actualizar(
                                TABLA_OWNERS,
                                "Usuario",
                                u,
                                {"Password_Hash": N.hash_pw(nueva_temp), "Cambiar_Clave": "SI"},
                            )
                            st.session_state["_oa_ultimo_creado"] = {
                                "nombre": nombre,
                                "usuario": u,
                                "clave": nueva_temp,
                            }
                            st.rerun()
                        except Exception as err:
                            st.error(f"Error al generar clave temporal: {err}")