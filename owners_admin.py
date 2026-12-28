"""
owners_admin.py — Gestión de cuentas adicionales de Propietario / Administrador
desde el propio panel Owner (sin depender solo de Streamlit Secrets).

- Registra la hoja `owners_equipo` en `OS_Control` (funciona también en modo demo local CSV).
- Reutiliza PBKDF2-HMAC-SHA256 (`N.hash_pw` / `N.verificar_pw`) y `N.validar_clave`.
- Mantiene intacto el acceso maestro configurado en Streamlit Secrets (`N.verificar_owner`).
- Cada nuevo usuario tiene su propio `Usuario`, por lo que al entrar por primera vez
  recibe automáticamente todo el tutorial interactivo de `tutorial_v3.py`.
"""

from __future__ import annotations

from datetime import datetime
import re
from typing import Dict, Any

import streamlit as st

import nucleo as N


TABLA_OWNERS = "owners_equipo"
COLUMNAS_OWNERS = [
    "Usuario",
    "Password_Hash",
    "Nombre",
    "Rol",
    "Activo",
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
    """Soporta DataFrame de pandas o lista de dicts devuelta por N.leer()."""
    if datos is None:
        return []
    if hasattr(datos, "to_dict"):
        return datos.to_dict(orient="records")
    if isinstance(datos, list):
        return datos
    return []


def verificar_owner_ampliado(cfg: Dict[str, Any], usuario: str, password: str) -> bool:
    """
    1) Primero valida contra los Secrets originales (`N.verificar_owner`).
    2) Si no coincide, valida contra la tabla `owners_equipo` de `OS_Control`.
    """
    if N.verificar_owner(cfg, usuario, password):
        return True

    u = _limpiar_usuario(usuario)
    if not u or not password:
        return False

    try:
        filas = _iter_filas(_leer_equipo(fresco=False))
        for fila in filas:
            if _limpiar_usuario(str(fila.get("Usuario", ""))) != u:
                continue
            if str(fila.get("Activo", "SI")).strip().upper() not in ("SI", "SÍ", "TRUE", "1", "ACTIVO"):
                return False
            pw_hash = str(fila.get("Password_Hash", ""))
            if pw_hash and N.verificar_pw(password, pw_hash):
                return True
            return False
    except Exception:
        return False
    return False


def panel_equipo_owner(usuario_actual: str = "owner") -> None:
    """Interfaz visual en el Panel de Propietarios para crear y gestionar admins."""
    registrar_esquema()

    st.markdown("### 👥 Equipo Administrador (Panel de Propietarios)")
    st.caption(
        "Crea cuentas adicionales para que otras personas puedan administrar y crear geriátricos "
        "sin necesidad de editar Secrets en Streamlit. Al iniciar sesión por **primera vez**, "
        "cada persona verá automáticamente el tutorial interactivo completo."
    )

    tab_crear, tab_lista = st.tabs(["➕ Crear nuevo administrador", "📋 Ver y gestionar accesos"])

    with tab_crear:
        with st.form("form_crear_owner_equipo", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                nuevo_nombre = st.text_input("Nombre completo", placeholder="Ej. Laura Gómez")
                nuevo_usuario = st.text_input(
                    "Usuario de acceso (sin espacios)",
                    placeholder="Ej. laura.admin",
                    help="Se usará con el código OWNER en la pantalla de inicio de sesión.",
                )
            with c2:
                nuevo_rol = st.selectbox(
                    "Cargo / Rol interno",
                    ["Administrador / Propietario", "Socio", "Soporte e Implementación"],
                )
                nueva_clave = st.text_input(
                    "Contraseña temporal",
                    type="password",
                    placeholder="Mínimo 8 caracteres (letras y números)",
                )

            enviar = st.form_submit_button("✅ Crear acceso de administrador", type="primary")

        if enviar:
            u = _limpiar_usuario(nuevo_usuario)
            nombre = (nuevo_nombre or "").strip()
            if not nombre:
                st.error("Escribe el nombre completo de la persona.")
            elif len(u) < 3:
                st.error("El usuario debe tener al menos 3 caracteres válidos (letras, números, punto o guion).")
            else:
                ok_pw = True
                msg_pw = ""
                if hasattr(N, "validar_clave"):
                    res = N.validar_clave(nueva_clave)
                    if isinstance(res, tuple):
                        ok_pw, msg_pw = bool(res[0]), str(res[1])
                    else:
                        ok_pw = bool(res)
                elif len(nueva_clave or "") < 8:
                    ok_pw, msg_pw = False, "La contraseña debe tener al menos 8 caracteres."

                if not ok_pw:
                    st.error(msg_pw or "Contraseña demasiado débil. Usa al menos 8 caracteres con letras y números.")
                else:
                    existentes = {
                        _limpiar_usuario(str(f.get("Usuario", "")))
                        for f in _iter_filas(_leer_equipo(fresco=True))
                    }
                    if u in existentes:
                        st.warning(f"El usuario **{u}** ya existe en el equipo administrador.")
                    else:
                        fila = {
                            "Usuario": u,
                            "Password_Hash": N.hash_pw(nueva_clave),
                            "Nombre": nombre,
                            "Rol": nuevo_rol,
                            "Activo": "SI",
                            "Creado_Por": usuario_actual,
                            "Creado_En": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        }
                        try:
                            N.agregar(TABLA_OWNERS, fila)
                            try:
                                N.log_control(usuario_actual, "CREAR_OWNER_EQUIPO", f"Nuevo admin: {u} ({nuevo_rol})")
                            except Exception:
                                pass
                            st.success(
                                f"Acceso creado para **{nombre}**. "
                                f"Entrega estos datos: Código `OWNER` · Usuario `{u}` · La clave que asignaste. "
                                "En su primer ingreso verá automáticamente el tutorial interactivo."
                            )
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
            creado_en = str(fila.get("Creado_En", ""))

            with st.container(border=True):
                col_info, col_acc = st.columns([3, 2])
                with col_info:
                    badge = "🟢 Activo" if activo else "🔴 Suspendido"
                    st.markdown(f"**{nombre}** (`{u}`) · {badge}")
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
                            try:
                                N.log_control(usuario_actual, "CAMBIAR_ESTADO_OWNER", f"{u} -> {'NO' if activo else 'SI'}")
                            except Exception:
                                pass
                            st.rerun()
                        except Exception as err:
                            st.error(f"Error al actualizar: {err}")

                    with st.expander("🔑 Cambiar clave"):
                        npw = st.text_input(
                            "Nueva contraseña",
                            type="password",
                            key=f"oa_npw_{i}_{u}",
                        )
                        if st.button("Guardar nueva clave", key=f"oa_spw_{i}_{u}"):
                            if len(npw or "") < 8:
                                st.error("Usa mínimo 8 caracteres.")
                            else:
                                try:
                                    N.actualizar(
                                        TABLA_OWNERS,
                                        "Usuario",
                                        u,
                                        {"Password_Hash": N.hash_pw(npw)},
                                    )
                                    st.success(f"Contraseña actualizada para `{u}`.")
                                except Exception as err:
                                    st.error(f"Error al cambiar clave: {err}")