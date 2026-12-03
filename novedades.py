# -*- coding: utf-8 -*-
"""
GERIATRÍA OS · Novedades operativas y notificaciones por correo (por rol/área)
- Destinatarios administrables desde la interfaz (tabla 'destinatarios').
- Enrutamiento: correos activos del área de la novedad + SIEMPRE el rol Administrador.
- SMTP con st.secrets["smtp"]; si falla o no está configurado, la novedad igual se guarda.
- Bitácora (novedades + envios_correo) con hora de Colombia (UTC-5) vía nucleo.fmt_fh().
"""
from datetime import timedelta
import re
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from html import escape

import pandas as pd
import streamlit as st

import nucleo as n
from shell import vacio
from ui import KW

AREA_ADMIN = "Administrador"
AREAS_CORREO = ["Administrador", "Cocina", "Enfermería", "Mantenimiento", "Dirección", "Acudientes"]

# Categoría que ve quien reporta  ->  rol que recibe el aviso
CATEGORIAS = {
    "Cocina / Alimentos e Insumos": "Cocina",
    "Enfermería / Salud": "Enfermería",
    "Infraestructura / Mantenimiento": "Mantenimiento",
    "Administrativo": "Dirección",
}

ENVIADO = "Enviado"
PENDIENTE = "Pendiente configuración SMTP"
ERROR = "Error"

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ══════════════════════════════════════════════════════════════
# Utilidades
# ══════════════════════════════════════════════════════════════
def _flash(msg, nivel="success"):
    st.session_state["nov_flash"] = (nivel, msg)


def _mostrar_flash():
    f = st.session_state.pop("nov_flash", None)
    if f:
        getattr(st, f[0], st.info)(f[1])


def _leer(nombre):
    """Lee una tabla sin romper la app si Google Sheets no responde."""
    try:
        return n.leer(nombre)
    except Exception:
        st.warning("No se pudo leer la información en este momento. Intente de nuevo en unos segundos.")
        return pd.DataFrame(columns=n.ESQUEMA[nombre])


def _activo(v):
    return str(v).strip().upper() != "NO"


# ══════════════════════════════════════════════════════════════
# SMTP (credenciales solo en st.secrets, nunca en el código)
# ══════════════════════════════════════════════════════════════
def _cfg_smtp():
    try:
        s = st.secrets.get("smtp", None)
        s = dict(s) if s else None
    except Exception:
        s = None
    if not s:
        return None
    user = str(s.get("user", "")).strip()
    pw = str(s.get("password", "")).replace(" ", "")
    if not user or not pw:
        return None
    try:
        port = int(s.get("port", 587))
    except Exception:
        port = 587
    return {
        "host": str(s.get("host", "smtp.gmail.com")).strip(),
        "port": port,
        "user": user,
        "password": pw,
        "from_email": str(s.get("from_email") or user).strip(),
        "from_name": str(s.get("from_name", "Geriatría OS")).strip(),
    }


def smtp_configurado():
    return _cfg_smtp() is not None


def _motivo(e):
    if isinstance(e, smtplib.SMTPAuthenticationError):
        return "El servidor rechazó el usuario o la contraseña de aplicación"
    if isinstance(e, smtplib.SMTPRecipientsRefused):
        return "Correo de destino rechazado"
    if isinstance(e, (OSError, smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError)):
        return "No se pudo conectar con el servidor de correo"
    return f"Fallo de envío ({type(e).__name__})"


def _cuerpo(titulo, filas, copia=False):
    nota = "Recibes este aviso en copia como Administrador." if copia else ""
    texto = (
        titulo
        + "\n\n"
        + "\n".join(f"{k}: {v}" for k, v in filas)
        + (f"\n\n{nota}" if nota else "")
        + "\n\n— Mensaje automático de Geriatría OS."
    )
    tr = "".join(
        f"<tr><td style='padding:4px 12px 4px 0;color:#475569;vertical-align:top'><b>{escape(k)}</b></td>"
        f"<td style='padding:4px 0;color:#0B1F3A'>{escape(str(v)).replace(chr(10), '<br>')}</td></tr>"
        for k, v in filas
    )
    html = (
        f"<div style='font-family:Arial,sans-serif;max-width:560px'>"
        f"<h3 style='color:#0B1F3A'>{escape(titulo)}</h3><table>{tr}</table>"
        + (f"<p style='color:#475569'><i>{escape(nota)}</i></p>" if nota else "")
        + "<p style='color:#94A3B8;font-size:12px'>Mensaje automático de Geriatría OS.</p></div>"
    )
    return texto, html


def _enviar(destinos, asunto, titulo, filas):
    """Envía un correo individual por destinatario (nadie ve los correos de los demás).
    Devuelve (estado, enviados, fallidos[(correo, motivo)], detalle). Nunca lanza excepciones."""
    cfg = _cfg_smtp()
    if cfg is None:
        return PENDIENTE, [], [], "Falta configurar el correo remitente (SMTP) en Secrets."
    if not destinos:
        return ERROR, [], [], "No hay destinatarios activos para este aviso."
    asunto = str(asunto).replace("\n", " ").replace("\r", " ")[:200]
    ok, fallos = [], []
    smtp_sec = {}
    try:
        smtp_sec = dict(st.secrets).get("smtp", {})
    except Exception:
        pass
    g_cid = str(smtp_sec.get("gmail_client_id", "")).strip()
    g_csec = str(smtp_sec.get("gmail_client_secret", "")).strip()
    g_rtok = str(smtp_sec.get("gmail_refresh_token", "")).strip()

    if g_cid and g_csec and g_rtok:
        import base64, urllib.request, urllib.error, json
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request as GRequest
        try:
            creds = Credentials(
                token=None,
                refresh_token=g_rtok,
                token_uri="https://oauth2.googleapis.com/token",
                client_id=g_cid,
                client_secret=g_csec,
                scopes=["https://www.googleapis.com/auth/gmail.send"],
            )
            creds.refresh(GRequest())
        except Exception as e:
            motivo = f"Error OAuth2 Gmail: {e}"
            return ERROR, [], [(d["correo"], motivo) for d in destinos], motivo

        for d in destinos:
            try:
                texto, html = _cuerpo(titulo, filas, copia=d.get("copia", False))
                m = EmailMessage()
                m["Subject"] = asunto
                m["From"] = formataddr((cfg["from_name"], cfg["from_email"]))
                m["To"] = d["correo"]
                m.set_content(texto)
                m.add_alternative(html, subtype="html")
                raw = base64.urlsafe_b64encode(m.as_bytes()).decode("ascii")
                req = urllib.request.Request(
                    "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
                    data=json.dumps({"raw": raw}).encode("utf-8"),
                    headers={"Authorization": f"Bearer {creds.token}", "Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=20) as resp:
                    if 200 <= resp.status < 300:
                        ok.append(d["correo"])
                    else:
                        fallos.append((d["correo"], f"HTTP {resp.status}"))
            except urllib.error.HTTPError as he:
                fallos.append((d["correo"], f"Gmail API {he.code}: {he.read().decode('utf-8', 'ignore')[:120]}"))
            except Exception as e:
                fallos.append((d["correo"], _motivo(e)))
        if fallos:
            return ERROR, ok, fallos, "; ".join(f"{c}: {m}" for c, m in fallos)
        return ENVIADO, ok, [], f"{len(ok)} correo(s) enviado(s)."
    try:
        ctx = ssl.create_default_context()
        if cfg["port"] == 465:
            srv = smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=20, context=ctx)
        else:
            srv = smtplib.SMTP(cfg["host"], cfg["port"], timeout=20)
            srv.ehlo()
            srv.starttls(context=ctx)
            srv.ehlo()
        try:
            srv.login(cfg["user"], cfg["password"])
            for d in destinos:
                try:
                    texto, html = _cuerpo(titulo, filas, copia=d.get("copia", False))
                    m = EmailMessage()
                    m["Subject"] = asunto
                    m["From"] = formataddr((cfg["from_name"], cfg["from_email"]))
                    m["To"] = d["correo"]
                    m.set_content(texto)
                    m.add_alternative(html, subtype="html")
                    srv.send_message(m)
                    ok.append(d["correo"])
                except Exception as e:
                    fallos.append((d["correo"], _motivo(e)))
        finally:
            try:
                srv.quit()
            except Exception:
                pass
    except Exception as e:
        motivo = _motivo(e)
        return ERROR, [], [(d["correo"], motivo) for d in destinos], motivo
    if fallos:
        return ERROR, ok, fallos, "; ".join(f"{c}: {m}" for c, m in fallos)
    return ENVIADO, ok, [], f"{len(ok)} correo(s) enviado(s)."


def _registrar_envio(id_nov, tipo, area, correos, estado, detalle, autor):
    """Bitácora de envíos. Nunca debe romper la app."""
    try:
        n.agregar("envios_correo", {
            "ID": n.nueva_id("ENV"),
            "Fecha_Hora": n.fmt_fh(),
            "ID_Novedad": id_nov,
            "Tipo": tipo,
            "Area": area,
            "Destinatarios": "; ".join(correos),
            "Estado": estado,
            "Detalle": str(detalle)[:300],
            "Autor": autor,
        })
    except Exception:
        pass


def _resultado(estado, detalle, fallos=()):
    if estado == ENVIADO:
        st.success(f"✅ {detalle}")
    elif estado == PENDIENTE:
        st.warning(
            "El correo aún no está configurado (SMTP), así que no se envió ninguna notificación. "
            "Pida al administrador del sistema completar la configuración."
        )
    else:
        st.warning(f"No se pudieron enviar todos los correos. {detalle}")


# ══════════════════════════════════════════════════════════════
# Enrutamiento por rol
# ══════════════════════════════════════════════════════════════
def calcular_destinatarios(area, extras=()):
    """Correos activos del área (+ roles extra opcionales) y SIEMPRE el rol Administrador en copia."""
    df = _leer("destinatarios")
    if df.empty or "Activo" not in df.columns:
        return []
    act = df[df["Activo"].map(_activo).astype(bool)]
    vistos, out = set(), []

    def tomar(rol_, copia):
        for _, r in act[act["Area"] == rol_].iterrows():
            c = str(r["Correo"]).strip().lower()
            if c and c not in vistos:
                vistos.add(c)
                out.append({"correo": c, "nombre": r["Nombre"], "area": rol_, "copia": copia})

    tomar(area, False)
    for e in extras:
        tomar(e, False)
    tomar(AREA_ADMIN, True)
    return out


def _pills(items):
    chips = "".join(
        f"<span class='gh-pill ok' style='margin:0 .35rem .35rem 0' title='{escape(d['area'])}'>"
        f"{escape(d['correo'])} · {escape(d['area'])}</span>"
        for d in items
    )
    st.markdown(f"<div style='display:flex;flex-wrap:wrap'>{chips}</div>", unsafe_allow_html=True)


def _preview(dest, area):
    st.markdown("**Recibirán esta alerta**")
    if not dest:
        st.warning(
            "No hay correos activos para este rol ni para Administrador. La novedad se guardará "
            "igual, pero no se enviará ningún correo."
        )
        return
    para = [d for d in dest if not d["copia"]]
    cop = [d for d in dest if d["copia"]]
    if para:
        st.caption("Para")
        _pills(para)
    else:
        st.warning(f"No hay correos activos para {area}. Solo se notificará al Administrador.")
    if cop:
        st.caption("Con copia al Administrador")
        _pills(cop)
    else:
        st.warning("No hay ningún correo activo con rol Administrador.")
    if not smtp_configurado():
        st.info(
            "El envío de correos aún no está configurado: la novedad se guardará y quedará "
            "como «Pendiente configuración SMTP»."
        )


# ══════════════════════════════════════════════════════════════
# Pantalla: Novedades operativas (todos los roles)
# ══════════════════════════════════════════════════════════════
def render_novedades(usuario="", alias="", rol="", sede=""):
    usuario = usuario or st.session_state.get("usuario", "")
    alias = alias or st.session_state.get("alias", usuario)
    rol = rol or st.session_state.get("rol", "")
    if not sede:
        cli = st.session_state.get("_cli") or {}
        sede = cli.get("Nombre", "")

    st.markdown("### 📣 Novedades operativas")
    st.caption(
        "Registre incidencias del turno. Se notifica solo al área correspondiente y al Administrador. "
        "Hora oficial de Colombia (UTC-5)."
    )
    _mostrar_flash()

    es_admin = rol == n.R_ADMIN
    nombres = ["Nueva novedad", "Historial"] + (["Bitácora de correos"] if es_admin else [])
    tabs = st.tabs(nombres)

    # ── Nueva novedad ──
    with tabs[0]:
        cat = st.selectbox("Categoría / área afectada", list(CATEGORIAS), key="nov_cat")
        area = CATEGORIAS[cat]
        extras = st.multiselect(
            "Notificar también a (opcional)",
            [a for a in AREAS_CORREO if a not in (area, AREA_ADMIN)],
            key="nov_extras",
        )
        dest = calcular_destinatarios(area, extras)
        _preview(dest, area)

        with st.form("nov_form", clear_on_submit=True):
            prioridad = st.radio("Prioridad", ["Normal", "Urgente"], horizontal=True)
            titulo = st.text_input("Título breve", max_chars=120, placeholder="Ej.: Se dañó la carne del almuerzo")
            detalle = st.text_area(
                "¿Qué ocurrió?",
                height=140,
                placeholder="Describa lo sucedido, cantidades, hora y qué se hizo.",
            )
            enviar = st.form_submit_button("📣 Registrar y notificar", type="primary", **KW)

        if enviar:
            titulo, detalle = titulo.strip(), detalle.strip()
            if len(titulo) < 3 or len(detalle) < 5:
                st.error("Escriba un título y una descripción de lo ocurrido.")
            else:
                id_nov, fecha = n.nueva_id("NOV"), n.fmt_fh()
                autor = f"{alias} ({usuario})"
                urgente = prioridad == "Urgente"
                asunto = f"[Geriatría OS] {'URGENTE · ' if urgente else ''}{cat}: {titulo}"
                filas = [
                    ("Área", cat),
                    ("Prioridad", prioridad),
                    ("Reportó", f"{alias} · {rol}"),
                    ("Fecha (Colombia, UTC-5)", fecha),
                    ("Detalle", detalle),
                ]
                if sede:
                    filas.insert(0, ("Sede", sede))
                with st.spinner("Registrando y notificando…"):
                    try:
                        estado, ok, fallos, det = _enviar(dest, asunto, f"Nueva novedad: {titulo}", filas)
                    except Exception:
                        estado, ok, fallos, det = ERROR, [], [], "Fallo inesperado al enviar."
                    notificados = "; ".join(d["correo"] for d in dest)
                    try:
                        n.agregar("novedades", {
                            "ID": id_nov,
                            "Fecha_Hora": fecha,
                            "Categoria": cat,
                            "Area": area,
                            "Prioridad": prioridad,
                            "Titulo": titulo,
                            "Detalle": detalle,
                            "Reportado_Por": autor,
                            "Rol": rol,
                            "Notificados": notificados,
                            "Estado_Envio": estado,
                        })
                        guardada = True
                    except Exception:
                        guardada = False
                if not guardada:
                    st.error("No se pudo guardar la novedad en este momento. Copie el texto e intente de nuevo.")
                else:
                    _registrar_envio(id_nov, "Novedad", area, [d["correo"] for d in dest], estado, det, autor)
                    n.log(usuario, "NOVEDAD", f"{id_nov} · {area} · {estado}")
                    st.success(f"Novedad {id_nov} registrada.")
                    _resultado(estado, det, fallos)

    # ── Historial ──
    with tabs[1]:
        df = _leer("novedades")
        if not es_admin:
            df = df[df["Reportado_Por"].str.contains(f"({usuario})", regex=False)]
        if df.empty:
            vacio("Sin novedades", "Cuando se registre una novedad aparecerá aquí.")
        else:
            c1, c2 = st.columns(2)
            f_area = c1.selectbox("Área", ["Todas"] + sorted(df["Area"].unique()), key="nov_f_area")
            f_est = c2.selectbox("Estado del envío", ["Todos", ENVIADO, PENDIENTE, ERROR], key="nov_f_est")
            if f_area != "Todas":
                df = df[df["Area"] == f_area]
            if f_est != "Todos":
                df = df[df["Estado_Envio"] == f_est]
            df = df.sort_values("Fecha_Hora", ascending=False)
            st.dataframe(
                df[["Fecha_Hora", "Area", "Prioridad", "Titulo", "Detalle", "Reportado_Por",
                    "Notificados", "Estado_Envio"]],
                hide_index=True,
                **KW,
            )

    # ── Bitácora de correos (solo Administrador) ──
    if es_admin:
        with tabs[2]:
            env = _leer("envios_correo")
            if env.empty:
                vacio("Sin envíos", "Aquí quedará el registro de cada correo enviado.")
            else:
                st.dataframe(
                    env.sort_values("Fecha_Hora", ascending=False)[
                        ["Fecha_Hora", "Tipo", "ID_Novedad", "Area", "Destinatarios", "Estado", "Detalle", "Autor"]
                    ],
                    hide_index=True,
                    **KW,
                )


# ══════════════════════════════════════════════════════════════
# Pantalla: Correos de notificación (Administración)
# ══════════════════════════════════════════════════════════════
def _existe(df, correo, area, excepto_id=None):
    f = df[(df["Correo"].str.lower() == correo) & (df["Area"] == area)]
    if excepto_id:
        f = f[f["ID"] != excepto_id]
    return not f.empty


def _fila_destinatario(r, df, usuario):
    rid, act = r["ID"], _activo(r["Activo"])
    with st.expander(f"{'🟢' if act else '⚪'} {r['Correo']} · {r['Area']}"):
        if r["Nombre"]:
            st.caption(r["Nombre"])
        with st.form(f"nov_edit_{rid}"):
            c = st.text_input("Correo electrónico", value=r["Correo"])
            a = st.selectbox(
                "Rol o área",
                AREAS_CORREO,
                index=AREAS_CORREO.index(r["Area"]) if r["Area"] in AREAS_CORREO else 0,
            )
            nm = st.text_input("Nombre o referencia (opcional)", value=r["Nombre"])
            guardar = st.form_submit_button("💾 Guardar cambios", **KW)
        if guardar:
            c = c.strip().lower()
            if not EMAIL_RE.match(c):
                st.error("Escriba un correo válido.")
            elif _existe(df, c, a, excepto_id=rid):
                st.warning("Ese correo ya está registrado en ese rol.")
            else:
                _ok_ed = False
                try:
                    n.actualizar("destinatarios", "ID", rid, {"Correo": c, "Area": a, "Nombre": nm.strip()})
                    n.log(usuario, "DESTINATARIO_EDITA", f"{c} · {a}")
                    _flash("Cambios guardados.")
                    _ok_ed = True
                except Exception:
                    st.error("No se pudo guardar el cambio. Intente de nuevo.")
                if _ok_ed:
                    st.rerun()
        c1, c2 = st.columns(2)
        if c1.button("⏸ Desactivar" if act else "▶ Activar", key=f"nov_tog_{rid}", **KW):
            _ok_tg = False
            try:
                n.actualizar("destinatarios", "ID", rid, {"Activo": "NO" if act else "SI"})
                n.log(usuario, "DESTINATARIO_ESTADO", f"{r['Correo']} → {'NO' if act else 'SI'}")
                _ok_tg = True
            except Exception:
                st.error("No se pudo cambiar el estado. Intente de nuevo.")
            if _ok_tg:
                st.rerun()
        conf = st.checkbox("Confirmo que quiero eliminar este correo", key=f"nov_conf_{rid}")
        if c2.button("🗑 Eliminar", key=f"nov_del_{rid}", disabled=not conf, **KW):
            _ok_dl = False
            try:
                n.eliminar("destinatarios", "ID", rid)
                n.log(usuario, "DESTINATARIO_ELIMINA", f"{r['Correo']} · {r['Area']}")
                _flash("Correo eliminado.")
                _ok_dl = True
            except Exception:
                st.error("No se pudo eliminar. Intente de nuevo.")
            if _ok_dl:
                st.rerun()


def panel_destinatarios(usuario="", rol=""):
    usuario = usuario or st.session_state.get("usuario", "")
    rol = rol or st.session_state.get("rol", "")

    st.markdown("### ✉️ Correos de notificación")
    if rol != n.R_ADMIN:
        st.warning("Solo el Administrador puede gestionar los correos de notificación.")
        return
    st.caption(
        "Asocie cada correo a un rol o área. Las novedades solo se envían al área afectada y "
        "siempre con copia al Administrador."
    )
    _mostrar_flash()

    cfg = _cfg_smtp()
    if cfg:
        st.markdown(
            f"<span class='gh-pill ok'>Correo configurado · remitente {escape(cfg['from_email'])}</span>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown("<span class='gh-pill crit'>Correo sin configurar (SMTP)</span>", unsafe_allow_html=True)
        st.caption(
            "Las novedades se guardan igual; los avisos quedarán «Pendiente configuración SMTP» "
            "hasta que se configure el remitente en Secrets."
        )

    df = _leer("destinatarios")
    df_trab = df[df["Area"] != "Acudientes"] if not df.empty else df
    df_fam = df[df["Area"] == "Acudientes"] if not df.empty else df
    areas_trab = [a for a in AREAS_CORREO if a != "Acudientes"]

    t1, t2, t3 = st.tabs([
        f"👩‍⚕️ Equipo y Trabajadores ({len(df_trab)})",
        f"👨‍👩‍👧 Familias y Acudientes ({len(df_fam)})",
        "📨 Reporte semanal y prueba",
    ])

    with t1:
        with st.expander("➕ Agregar correo de trabajador / área", expanded=df_trab.empty):
            with st.form("nov_form_nuevo", clear_on_submit=True):
                correo = st.text_input("Correo electrónico", placeholder="trabajador@dominio.com")
                area = st.selectbox("Rol o área", areas_trab)
                nombre = st.text_input("Nombre o cargo (opcional)")
                activo = st.checkbox("Activo", value=True)
                ok = st.form_submit_button("➕ Agregar trabajador", type="primary", **KW)
            if ok:
                c = correo.strip().lower()
                if not EMAIL_RE.match(c):
                    st.error("Escriba un correo válido.")
                elif _existe(df, c, area):
                    st.warning("Ese correo ya está registrado en ese rol.")
                else:
                    _ok_ag = False
                    try:
                        n.agregar("destinatarios", {
                            "ID": n.nueva_id("DST"), "Correo": c, "Area": area,
                            "Nombre": nombre.strip(), "Activo": "SI" if activo else "NO",
                            "Creado": n.fmt_fh(), "Autor": usuario,
                        })
                        n.log(usuario, "DESTINATARIO_AGREGA", f"{c} · {area}")
                        _flash("Correo de trabajador agregado.")
                        _ok_ag = True
                    except Exception:
                        st.error("No se pudo guardar el correo. Intente de nuevo.")
                    if _ok_ag:
                        st.rerun()

        if df_trab.empty:
            vacio("Aún no hay correos de equipo", "Agregue al menos uno con rol Administrador para recibir las copias.")
        else:
            filtro = st.selectbox("Filtrar área", ["Todas las áreas"] + areas_trab, key="nov_filtro_trab")
            vista = df_trab if filtro == "Todas las áreas" else df_trab[df_trab["Area"] == filtro]
            if vista.empty:
                vacio("Sin correos en esta área", "Agregue uno desde «Agregar correo».")
            for _, r in vista.sort_values(["Area", "Correo"]).iterrows():
                _fila_destinatario(r, df, usuario)

    with t2:
        st.info("💡 Los correos de familiares se enlazan automáticamente al registrar o editar el correo del acudiente en la ficha de cada residente.")
        if st.button("🔄 Sincronizar correos desde fichas de residentes", key="btn_sync_fam"):
            res_all = _leer("residentes")
            cnt_s = 0
            for _, rr in res_all.iterrows():
                if str(rr.get("Acudiente_Correo", "")).strip():
                    n.sincronizar_acudiente(rr["Cedula"], rr["Nombre"], rr.get("Acudiente_Nombre", ""), rr["Acudiente_Correo"], usuario)
                    cnt_s += 1
            _flash(f"Sincronización completada ({cnt_s} residente(s) con correo vinculado).")
            st.rerun()

        if df_fam.empty:
            vacio("Sin correos de familias vinculados", "Registre el correo del acudiente al ingresar o editar un residente.")
        else:
            for _, r in df_fam.sort_values(["Nombre", "Correo"]).iterrows():
                _fila_destinatario(r, df, usuario)

    with t3:
        st.markdown("##### 📄 Enviar Resumen Semanal Clínico (PDF) a Familia")
        res_act = _leer("residentes")
        if not res_act.empty:
            res_act = res_act[res_act["Estado"] != "Egresado"]
        con_mail = res_act[res_act["Acudiente_Correo"].astype(str).str.contains("@", na=False)] if (not res_act.empty and "Acudiente_Correo" in res_act.columns) else pd.DataFrame()
        if con_mail.empty:
            st.caption("Cuando registre el correo del acudiente en la ficha de un residente, podrá enviarle su informe semanal en PDF desde aquí con 1 clic.")
        else:
            mapa_fam = {r["Cedula"]: r for r in con_mail.to_dict("records")}
            sel_r = st.selectbox(
                "Seleccione el residente",
                list(mapa_fam.keys()),
                format_func=lambda cc_: f"{mapa_fam[cc_]['Nombre']} → {mapa_fam[cc_]['Acudiente_Correo']}",
                key="sel_rep_fam",
            )
            if st.button("📧 Enviar Resumen Semanal PDF a la familia", type="primary", key="btn_env_rep_fam", **KW):
                import base64, urllib.request, json
                from google.oauth2.credentials import Credentials
                from google.auth.transport.requests import Request as GRequest
                import documentos as D
                fila_r = mapa_fam[sel_r]
                mail_fam = str(fila_r["Acudiente_Correo"]).strip().lower()
                nom_res = str(fila_r["Nombre"]).strip()
                with st.spinner(f"Generando y enviando reporte semanal de {nom_res}…"):
                    try:
                        cli_info = st.session_state.get("_cli") or {"Nombre": "Geriatría OS"}
                        hasta = n.hoy()
                        desde = hasta - timedelta(days=6)
                        rango = lambda s_, col: s_[(s_[col].str[:10] >= desde.isoformat()) & (s_[col].str[:10] <= hasta.isoformat())] if (not s_.empty and col in s_.columns) else s_
                        vit = rango(n.leer("signos_vitales"), "Fecha_Hora")
                        vit = vit[vit["Cedula"] == sel_r] if not vit.empty else vit
                        kar = n.leer("kardex_meds")
                        kar = kar[(kar["Cedula"] == sel_r) & (kar["Estado"] == "Activo")] if not kar.empty else kar
                        ad = rango(n.leer("admin_meds"), "Fecha_Hora")
                        ad = ad[ad["Cedula"] == sel_r] if not ad.empty else ad
                        es = n.leer("escalas")
                        es = es[es["Cedula"] == sel_r] if not es.empty else es
                        sa = rango(n.leer("salidas"), "F_Salida")
                        sa = sa[sa["Cedula"] == sel_r] if not sa.empty else sa
                        pdf_rep = D.pdf_semanal(
                            cli_info.get("Nombre", "Geriatría OS"),
                            fila_r,
                            vit,
                            kar,
                            ad,
                            es,
                            sa,
                            None,
                            desde,
                            hasta,
                            usuario or "Administración",
                            n.calcular_edad(fila_r.get("Fecha_Nacimiento", "")),
                        )
                        cfg_s = _cfg_smtp()
                        smtp_s = dict(st.secrets).get("smtp", {})
                        p_dot = chr(46)
                        creds = Credentials(
                            token=None,
                            refresh_token=str(smtp_s["gmail_refresh_token"]).strip(),
                            token_uri=f"https://oauth2{p_dot}googleapis{p_dot}com/token",
                            client_id=str(smtp_s["gmail_client_id"]).strip(),
                            client_secret=str(smtp_s["gmail_client_secret"]).strip(),
                            scopes=[f"https://www{p_dot}googleapis{p_dot}com/auth/gmail{p_dot}send"],
                        )
                        creds.refresh(GRequest())
                        m = EmailMessage()
                        m["Subject"] = f"[Geriatría OS] Resumen Semanal de Bienestar · {nom_res}"
                        m["From"] = formataddr((cfg_s["from_name"], cfg_s["from_email"]))
                        m["To"] = mail_fam
                        m.set_content(f"Cordial saludo.\n\nAdjuntamos el resumen semanal clínico y de bienestar de {nom_res}.\n\n— {cli_info.get('Nombre', 'Geriatría OS')}")
                        m.add_attachment(pdf_rep, maintype="application", subtype="pdf", filename=f"Resumen_Semanal_{nom_res.replace(' ', '_')}.pdf")
                        raw = base64.urlsafe_b64encode(m.as_bytes()).decode("ascii")
                        req = urllib.request.Request(
                            f"https://gmail{p_dot}googleapis{p_dot}com/gmail/v1/users/me/messages/send",
                            data=json.dumps({"raw": raw}).encode("utf-8"),
                            headers={"Authorization": f"Bearer {creds.token}", "Content-Type": "application/json"},
                            method="POST",
                        )
                        with urllib.request.urlopen(req, timeout=20) as resp:
                            if 200 <= resp.status < 300:
                                n.log(usuario, "ENVIA_REPORTE_FAMILIA", f"{sel_r} -> {mail_fam}")
                                st.success(f"✅ Resumen semanal PDF enviado correctamente a {mail_fam}")
                    except Exception as e:
                        st.error(f"No se pudo enviar el reporte PDF: {e}")

        st.divider()
        st.markdown("##### 🧪 Correo de prueba general")
        act = df[df["Activo"].map(_activo)] if not df.empty else pd.DataFrame()
        if act.empty:
            st.info("Agregue al menos un correo activo para poder probar el envío.")
        else:
            sel = st.selectbox("Enviar prueba a", ["Todos los correos activos"] + list(act["Correo"]), key="nov_prueba_sel")
            if st.button("📨 Enviar correo de prueba", key="nov_btn_prueba", **KW):
                filas_dest = act if sel == "Todos los correos activos" else act[act["Correo"] == sel]
                destinos = [{"correo": str(r["Correo"]).strip().lower(), "area": r["Area"], "copia": False} for _, r in filas_dest.iterrows()]
                filas = [("Fecha (Colombia, UTC-5)", n.fmt_fh()), ("Enviada por", usuario), ("Mensaje", "Si recibe este correo, las notificaciones de Geriatría OS funcionan.")]
                with st.spinner("Enviando prueba…"):
                    try:
                        estado, ok_, fallos, det = _enviar(destinos, "[Geriatría OS] Correo de prueba", "Correo de prueba", filas)
                    except Exception:
                        estado, ok_, fallos, det = ERROR, [], [], "Fallo inesperado al enviar."
                _registrar_envio("", "Prueba", "—", [d["correo"] for d in destinos], estado, det, usuario)
                _resultado(estado, det, fallos)
