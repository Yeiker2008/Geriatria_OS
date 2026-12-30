"""
modulos_socio.py · Geriatria OS (Mejoras solicitadas por socios)
Incluye:
1. Resumen semanal diferenciado: Version Hogar (interna) vs. Version Familia (externa)
2. Consentimientos descargables y firmables (No reanimacion / DNR e Inmovilizacion terapeutica)
   prellenados con datos del residente + subida del PDF firmado a Drive (Acuerdos & Contratos)
3. Configuracion de correo de salida propio por hogar (Gmail + App Password o Reply-To)
4. Aviso de faltante en cambio de turno por WhatsApp (enlace wa.me prellenado, $0 API)
5. Biblioteca del Hogar: subida directa de Protocolos (PDF) y Actividades mensuales
"""

from __future__ import annotations

import datetime as dt
import io
import urllib.parse
from typing import Optional

import streamlit as st

import nucleo as N
import ui as U

KW = {"use_container_width": True}


def _generar_pdf_bytes(titulo: str, parrafos: list[str]) -> tuple[bytes, str, str]:
    """Genera PDF con reportlab si esta disponible; si no, fallback a TXT limpio."""
    try:
        from reportlab.lib.pagesizes import LETTER
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=LETTER,
            leftMargin=2.2 * cm,
            rightMargin=2.2 * cm,
            topMargin=2.2 * cm,
            bottomMargin=2.2 * cm,
            title=titulo,
        )
        styles = getSampleStyleSheet()
        st_t = ParagraphStyle("Tit", parent=styles["Heading1"], fontSize=15, spaceAfter=14)
        st_p = ParagraphStyle("Par", parent=styles["Normal"], fontSize=10.5, leading=15, spaceAfter=9)
        story = [Paragraph(titulo, st_t), Spacer(1, 0.2 * cm)]
        for p in parrafos:
            story.append(Paragraph(p.replace("\n", "<br/>"), st_p))
        doc.build(story)
        return buf.getvalue(), "application/pdf", ".pdf"
    except Exception:
        txt = titulo + "\n\n" + "\n\n".join(parrafos)
        return txt.encode("utf-8"), "text/plain", ".txt"


def render_resumen_semanal_diferenciado():
    """#1: Separa claramente el resumen semanal interno (Hogar) del resumen externo (Familia)."""
    st.markdown("#### 1. Resumen semanal diferenciado (Hogar vs. Familia)")
    ced = U.selector_residente("rsd", solo_activos=False)
    if not ced:
        return
    r = U.ficha(ced) or {}
    nom = r.get("Nombre", ced)
    hoy = dt.date.today().isoformat()

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### 🏥 Versión Hogar (Interna)")
        st.caption("Incluye alertas clínicas, incidencias de turno, faltantes, stock y pendientes operativos.")
        alertas = st.text_area("Alertas clínicas / incidencias del turno", key=f"rsd_al_{ced}")
        faltantes = st.text_area("Faltantes / stock / pendientes", key=f"rsd_fa_{ced}")
        parrafos_h = [
            f"<b>Residente:</b> {nom} (Doc. {ced})",
            f"<b>Fecha de corte:</b> {hoy}",
            f"<b>Alertas clínicas e incidencias internas:</b><br/>{alertas or 'Sin incidencias críticas registradas.'}",
            f"<b>Faltantes / stock / pendientes de turno:</b><br/>{faltantes or 'Sin pendientes registrados.'}",
            "<i>Uso estrictamente interno del equipo clínico y administrativo del hogar.</i>",
        ]
        data_h, mime_h, ext_h = _generar_pdf_bytes(f"Resumen Semanal Interno (Hogar) · {nom}", parrafos_h)
        st.download_button(
            f"⬇ Descargar Versión Hogar ({ext_h.upper().strip('.')})",
            data=data_h,
            file_name=f"resumen_hogar_{ced}_{hoy}{ext_h}",
            mime=mime_h,
            **KW,
        )

    with c2:
        st.markdown("##### 👨‍👩‍👧 Versión Familia (Externa)")
        st.caption("Lenguaje cálido y claro. No expone notas técnicas internas ni problemas operativos del turno.")
        bienestar = st.text_area("Estado general, ánimo y alimentación", key=f"rsd_bi_{ced}")
        actividades = st.text_area("Actividades, visitas y recados para la familia", key=f"rsd_ac_{ced}")
        parrafos_f = [
            f"<b>Residente:</b> {nom}",
            f"<b>Fecha:</b> {hoy}",
            f"<b>Bienestar general de la semana:</b><br/>{bienestar or 'Estable, tranquilo/a y acompañado/a por el equipo.'}",
            f"<b>Actividades y recados:</b><br/>{actividades or 'Participó en las rutinas y actividades programadas del hogar.'}",
            "<i>Con cariño, el equipo de cuidado. Cualquier inquietud estamos atentos por nuestros canales oficiales.</i>",
        ]
        data_f, mime_f, ext_f = _generar_pdf_bytes(f"Resumen Semanal para la Familia · {nom}", parrafos_f)
        st.download_button(
            f"⬇ Descargar Versión Familia ({ext_f.upper().strip('.')})",
            data=data_f,
            file_name=f"resumen_familia_{ced}_{hoy}{ext_f}",
            mime=mime_f,
            **KW,
        )


def render_consentimientos_especiales():
    """#2: Formatos descargables prellenados (No reanimacion e Inmovilizacion terapeutica) + subida firmada."""
    st.markdown("#### 2. Consentimientos especiales descargables y firmables")
    st.warning(
        "Aviso importante: estos documentos son **modelos base referenciales**. Cada hogar debe validarlos "
        "con su dirección médica y asesor jurídico antes de utilizarlos."
    )
    ced = U.selector_residente("cons", solo_activos=False)
    if not ced:
        return
    r = U.ficha(ced) or {}
    nom = r.get("Nombre", ced)
    hoy = dt.date.today().isoformat()

    c1, c2 = st.columns(2)
    acudiente = c1.text_input("Nombre del acudiente / familiar responsable", key=f"cons_ac_{ced}")
    acudiente_doc = c2.text_input("Cédula del acudiente", key=f"cons_ad_{ced}")

    t_dnr, t_inm = st.tabs(["📄 Solicitud de No Reanimación (DNR)", "📄 Autorización de Inmovilización Especial"])

    with t_dnr:
        obs_dnr = st.text_area("Observaciones / voluntades específicas", key=f"cons_od_{ced}")
        p_dnr = [
            f"<b>Fecha:</b> {hoy}",
            f"<b>Residente:</b> {nom} — Doc. {ced}",
            f"<b>Familiar / acudiente responsable:</b> {acudiente or '_______________________'} — C.C. {acudiente_doc or '______________'}",
            "Por medio del presente documento dejo constancia de mi solicitud / voluntad informada respecto a la "
            "<b>no reanimación cardiopulmonar (DNR)</b> en caso de paro cardiorrespiratorio, priorizando medidas de confort, "
            "dignidad y acompañamiento paliativo conforme a las directrices médicas aplicables y a la normativa vigente.",
            f"<b>Observaciones adicionales:</b><br/>{obs_dnr or 'Ninguna.'}",
            "Firma familiar / acudiente: ______________________________<br/>"
            "Firma dirección médica / testigo: __________________________",
            "<i>Modelo base referencial — validar con dirección médica y asesoría jurídica del hogar.</i>",
        ]
        b_dnr, m_dnr, e_dnr = _generar_pdf_bytes(f"Solicitud de No Reanimación · {nom}", p_dnr)
        st.download_button(
            f"⬇ Descargar formato No Reanimación ({e_dnr.upper().strip('.')})",
            data=b_dnr,
            file_name=f"consentimiento_no_reanimacion_{ced}_{hoy}{e_dnr}",
            mime=m_dnr,
            **KW,
        )

    with t_inm:
        motivo_inm = st.text_area("Criterio clínico / protocolo que justifica la medida", key=f"cons_oi_{ced}")
        p_inm = [
            f"<b>Fecha:</b> {hoy}",
            f"<b>Residente:</b> {nom} — Doc. {ced}",
            f"<b>Familiar / acudiente responsable:</b> {acudiente or '_______________________'} — C.C. {acudiente_doc or '______________'}",
            "Autorizo de manera excepcional, temporal, justificada y bajo supervisión del protocolo de seguridad del hogar "
            "la aplicación de medidas de <b>inmovilización / sujeción terapéutica</b> únicamente cuando exista riesgo inminente "
            "de caída, autolesión o retiro de dispositivos médicos, con revisión periódica de bienestar e integridad física.",
            f"<b>Criterio / protocolo:</b><br/>{motivo_inm or 'Según protocolo institucional de prevención de caídas y seguridad.'}",
            "Firma familiar / acudiente: ______________________________<br/>"
            "Firma dirección médica / responsable: ______________________",
            "<i>Modelo base referencial — validar con dirección médica y asesoría jurídica del hogar.</i>",
        ]
        b_inm, m_inm, e_inm = _generar_pdf_bytes(f"Autorización de Inmovilización Especial · {nom}", p_inm)
        st.download_button(
            f"⬇ Descargar formato Inmovilización ({e_inm.upper().strip('.')})",
            data=b_inm,
            file_name=f"consentimiento_inmovilizacion_{ced}_{hoy}{e_inm}",
            mime=m_inm,
            **KW,
        )

    st.markdown("##### Subir documento ya firmado (Drive: Acuerdos & Contratos)")
    arch_firm = st.file_uploader("PDF o foto del documento firmado", type=["pdf", "jpg", "jpeg", "png"], key=f"cons_up_{ced}")
    if arch_firm is not None and st.button("💾 Guardar consentimiento firmado en Drive", key=f"cons_save_{ced}"):
        try:
            N.guardar_archivo(
                U.cfg(), ced, nom, "Acuerdos & Contratos",
                f"consentimiento_{hoy}_{arch_firm.name}",
                arch_firm.getvalue(),
                arch_firm.type or "application/pdf",
                U.firma(),
            )
            st.success(f"✅ Guardado en la carpeta del residente: {arch_firm.name}")
        except Exception as e:
            st.error(f"No se pudo guardar en Drive: {e}")


def render_config_correo_hogar():
    """#5: Configuracion de correo de salida propio por hogar."""
    st.markdown("#### 5. Correo de salida propio del hogar")
    st.caption(
        "Por defecto los correos salen de la cuenta central de Geriatría OS. "
        "Aquí cada hogar puede configurar su **nombre visible**, correo **`Reply-To`** (para recibir respuestas) "
        "y, si desea, su propio **Gmail + Contraseña de aplicación**."
    )
    with st.form("form_cfg_correo_hogar"):
        nom_rem = st.text_input("Nombre visible del remitente", value=st.session_state.get("hg_correo_nombre", ""), placeholder="Ej: Hogar Geriátrico San Rafael")
        reply_to = st.text_input("Correo del hogar (Reply-To / respuestas)", value=st.session_state.get("hg_correo_reply", ""), placeholder="contacto@tuhogar.com")
        c1, c2 = st.columns(2)
        smtp_u = c1.text_input("Gmail propio del hogar (opcional)", value=st.session_state.get("hg_smtp_user", ""))
        smtp_p = c2.text_input("Contraseña de aplicación (16 letras, opcional)", type="password", value=st.session_state.get("hg_smtp_pass", ""))
        if st.form_submit_button("💾 Guardar configuración de correo", type="primary"):
            st.session_state["hg_correo_nombre"] = nom_rem.strip()
            st.session_state["hg_correo_reply"] = reply_to.strip()
            st.session_state["hg_smtp_user"] = smtp_u.strip()
            st.session_state["hg_smtp_pass"] = smtp_p.strip()
            st.success("✅ Configuración guardada para los envíos de esta sesión.")
            st.info(
                "Nota: para que el SMTP propio persista entre reinicios de Streamlit Cloud, también puedes "
                "cargar estas variables en los secretos del hogar (`smtp_usuario` / `smtp_clave`)."
            )


def render_aviso_whatsapp_turno():
    """#8: Boton 1-clic de WhatsApp (wa.me) para avisar faltantes en cambio de turno ($0 API)."""
    st.markdown("#### 8. Aviso rápido de faltante en cambio de turno (WhatsApp)")
    st.caption("Genera un enlace directo de WhatsApp con el mensaje listo para enviar al jefe de enfermería o coordinación (sin costos de API).")
    c1, c2 = st.columns(2)
    tel = c1.text_input("Celular destino (ej. 3113775432)", placeholder="3001234567", key="wa_t_tel")
    turno = c2.selectbox("Turno", ["Mañana", "Tarde", "Noche"], key="wa_t_tur")
    res_nom = st.text_input("Residente / área", placeholder="Ej: Don José Pérez (Hab. 204)", key="wa_t_res")
    detalle = st.text_area("¿Qué faltó o novedad importante?", placeholder="Ej: Faltaron 2 pañales talla L y no quedó registrada la entrega de gafas.", key="wa_t_det")

    dig = "".join(ch for ch in tel if ch.isdigit())
    if len(dig) == 10 and dig.startswith("3"):
        dig = "57" + dig

    texto = (
        f"⚠️ *Novedad / Faltante en cambio de turno ({turno})*\n"
        f"• Residente / área: {res_nom or 'General'}\n"
        f"• Detalle: {detalle or 'Revisar registro de turno.'}\n"
        f"• Fecha: {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}"
    )
    if dig and detalle.strip():
        url_wa = f"https://wa.me/{dig}?text={urllib.parse.quote(texto)}"
        st.link_button("📲 Abrir WhatsApp y enviar aviso", url_wa, type="primary")
        st.code(texto, language="text")
    else:
        st.info("Ingresa el número celular y qué faltó para activar el botón de WhatsApp.")


def render_biblioteca_hogar():
    """#9: Subida de protocolos (PDF) y cronograma de actividades mensuales sin tocar codigo."""
    st.markdown("#### 9. Biblioteca del Hogar (Protocolos y Actividades mensuales)")
    st.caption("Cada hogar puede subir sus propios protocolos (PDF) y cronogramas mensuales (PDF, imagen o Excel) sin depender de programación.")
    c1, c2 = st.columns(2)
    tipo_doc = c1.selectbox("Tipo de archivo", ["Protocolo clínico / operativo", "Cronograma de actividades mensuales", "Formato / anexo interno"])
    titulo = c2.text_input("Título o mes", placeholder="Ej: Protocolo de sujeción terapéutica / Actividades Enero 2027")
    arch = st.file_uploader("Selecciona el archivo", type=["pdf", "jpg", "jpeg", "png", "xlsx", "csv"], key="bib_up")
    if arch is not None and st.button("💾 Subir a la Biblioteca del Hogar", type="primary", key="bib_save"):
        try:
            N.guardar_archivo(
                U.cfg(), "BIBLIOTECA", "Protocolos_y_Actividades", "Anexos",
                f"{tipo_doc[:10]}_{titulo.strip() or dt.date.today().isoformat()}_{arch.name}",
                arch.getvalue(),
                arch.type or "application/octet-stream",
                U.firma(),
            )
            st.success(f"✅ Subido a Drive correctamente: {arch.name}")
        except Exception as e:
            st.error(f"No se pudo subir a Drive: {e}")


def pagina_centro_hogar():
    """Pantalla unificada para acceder a las 5 nuevas herramientas solicitadas por los socios."""
    U.banner("Operación", "Centro de Mejoras del Hogar", "Resumen diferenciado, consentimientos, correo propio, WhatsApp de turno y biblioteca.")
    t1, t2, t3, t4, t5 = st.tabs([
        "📊 Resumen semanal",
        "📄 Consentimientos",
        "📧 Correo del hogar",
        "📲 WhatsApp turno",
        "📚 Biblioteca",
    ])
    with t1:
        render_resumen_semanal_diferenciado()
    with t2:
        render_consentimientos_especiales()
    with t3:
        render_config_correo_hogar()
    with t4:
        render_aviso_whatsapp_turno()
    with t5:
        render_biblioteca_hogar()
