# -*- coding: utf-8 -*-
"""directorio_hogares.py · Directorio Oficial de Hogares Geriátricos by Geriatría OS.

Arquitectura dual:
- App independiente en Streamlit Cloud: https://geriatriaos-directorio.streamlit.app
- Reutilizable mediante render_directorio_publico() desde vistas_publicas.py y app.py.
"""
from html import escape
import json
import secrets as _sec
import pandas as pd
import requests
import streamlit as st

if __name__ == "__main__":
    st.set_page_config(
        page_title="Directorio Oficial de Hogares · by Geriatría OS",
        page_icon="🏥",
        layout="wide",
    )

import chatbot as CB
import marketplace_pro as MP
import notificaciones as NT
import nucleo as N
import nucleo_extra as X
import seguridad as SEG
import ui as U

CORREO_OWNER = "geriatriaos0@gmail.com"
URL_APP = "https://geriatriaos.streamlit.app"
URL_MARKET = "https://geriatriaos-market.streamlit.app"
URL_FAMILIA = "https://geriatriaos-familias.streamlit.app"
URL_DIR = "https://geriatriaos-directorio.streamlit.app"

SERVICIOS_ESPECIALIZADOS = [
    "Enfermería 24h",
    "Médico Geriatra",
    "Fisioterapia",
    "Alzheimer y Demencias",
    "Cuidados Paliativos",
    "Post-operatorio",
    "Nutrición Clínica",
    "Terapia Ocupacional",
    "Centro Día",
    "Ambulancia / Traslado",
]


def _inyectar_tema_ultra():
    css = """
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    html, body, .stApp {
        background: radial-gradient(circle at top left, #E0F2FE 0%, #F8FAFC 45%, #ECFDF5 100%) !important;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
        color: #0F172A !important;
    }
    header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"], footer {
        display: none !important;
    }
    div[data-testid="InputInstructions"] { display: none !important; }
    .block-container { padding-top: 1rem !important; padding-bottom: 4.5rem !important; max-width: 1180px !important; }

    .dh-eco-bar { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 14px; }
    .dh-eco-btn {
        background: rgba(255,255,255,0.88); backdrop-filter: blur(10px);
        border: 1px solid #CBD5E1; border-radius: 16px; padding: 10px 14px;
        text-align: center; text-decoration: none !important; color: #0F172A !important;
        font-weight: 700; font-size: 0.84rem;
        box-shadow: 0 3px 0 #CBD5E1, 0 8px 18px rgba(15,23,42,0.05);
        transition: all 0.18s ease;
    }
    .dh-eco-btn:hover { transform: translateY(-2px); border-color: #0EA5E9; color: #0284C7 !important; }
    .dh-eco-sub { display: block; font-size: 0.7rem; font-weight: 500; color: #64748B; margin-top: 2px; }

    .dh-hero {
        background: linear-gradient(135deg, #0F172A 0%, #0369A1 55%, #0D9488 100%);
        color: #FFFFFF; padding: 28px 30px; border-radius: 24px; margin-bottom: 18px;
        box-shadow: 0 18px 40px rgba(3, 105, 161, 0.24);
    }
    .dh-hero h1 { color: #FFFFFF !important; margin: 4px 0 8px; font-size: 2rem; font-weight: 800; letter-spacing: -0.02em; }
    .dh-hero p { color: rgba(255,255,255,0.92); margin: 0 0 16px; font-size: 0.96rem; }
    .dh-kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
    .dh-kpi { background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.22); border-radius: 16px; padding: 12px 14px; }
    .dh-kpi-v { font-size: 1.55rem; font-weight: 800; color: #FFFFFF; line-height: 1.1; }
    .dh-kpi-l { font-size: 0.75rem; color: rgba(255,255,255,0.86); font-weight: 600; margin-top: 3px; }

    .dh-card {
        background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 20px; overflow: hidden;
        box-shadow: 0 8px 22px rgba(15,23,42,0.06); margin-bottom: 10px;
        transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
    }
    .dh-card:hover { transform: translateY(-4px); box-shadow: 0 18px 34px rgba(2,132,199,0.14); border-color: #38BDF8; }
    .dh-img { position: relative; height: 185px; background: linear-gradient(135deg, #F1F5F9, #E0F2FE); display: flex; align-items: center; justify-content: center; overflow: hidden; }
    .dh-img img { width: 100%; height: 100%; object-fit: cover; }
    .dh-b-loc { position: absolute; top: 10px; left: 10px; background: rgba(15,23,42,0.84); color: #FFF; padding: 4px 10px; border-radius: 999px; font-size: 0.71rem; font-weight: 700; }
    .dh-b-ver { position: absolute; top: 10px; right: 10px; background: #EFF6FF; color: #1D4ED8; padding: 4px 10px; border-radius: 999px; font-size: 0.71rem; font-weight: 800; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
    .dh-b-dest { position: absolute; bottom: 10px; left: 10px; background: #FEF3C7; color: #B45309; padding: 3px 9px; border-radius: 999px; font-size: 0.7rem; font-weight: 800; }
    .dh-body { padding: 14px 16px; }
    .dh-title { font-weight: 800; font-size: 1.04rem; color: #0F172A; margin-bottom: 4px; line-height: 1.25; }
    .dh-sub { font-size: 0.8rem; color: #64748B; margin-bottom: 8px; }
    .dh-price { font-size: 1.15rem; font-weight: 800; color: #0D9488; margin-bottom: 8px; }
    .dh-tags { display: flex; flex-wrap: wrap; gap: 5px; }
    .dh-tag { background: #F1F5F9; color: #334155; font-size: 0.7rem; font-weight: 700; padding: 3px 9px; border-radius: 999px; }

    .stButton > button { border-radius: 14px !important; font-weight: 700 !important; transition: all 0.16s ease !important; }
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #0284C7 0%, #0D9488 100%) !important;
        color: #FFFFFF !important; border: none !important;
        box-shadow: 0 4px 0 #0F766E !important;
    }
    @media (max-width: 768px) {
        .dh-eco-bar, .dh-kpis { grid-template-columns: 1fr !important; }
        .dh-hero h1 { font-size: 1.45rem !important; }
    }
    """
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


@st.cache_data(ttl=180, show_spinner=False)
def _leer_cache(tabla):
    df = N.leer(tabla)
    return df.copy() if df is not None else pd.DataFrame()


def _limpiar_cache_dir():
    _leer_cache.clear()


def _cargar_hogares_enriquecidos():
    df_dir = _leer_cache("directorio_hogares")
    df_cli = _leer_cache("clientes")
    cli_activos = set()
    if not df_cli.empty and "Codigo" in df_cli.columns:
        cli_activos = {
            str(r.get("Nombre", "")).strip().lower()
            for r in df_cli.to_dict("records")
            if str(r.get("Estado", "")).strip() == "Activo"
        }

    activos = df_dir[df_dir["Activo"].str.upper() != "NO"].copy() if not df_dir.empty else pd.DataFrame()
    if activos.empty:
        return []

    try:
        ranking_pts = {x["Nombre"]: min(25, N._num(x["Puntaje"]) / 4) for x in N.ranking_puntualidad() if x.get("Elegible")}
    except Exception:
        ranking_pts = {}

    hogares = []
    for r in activos.to_dict("records"):
        nom_l = str(r.get("Nombre", "")).strip().lower()
        es_verif = (str(r.get("Verificado", "")).upper() == "SI") or (nom_l in cli_activos) or bool(str(r.get("Soporte_URL", "")).strip())
        r["_verificado"] = es_verif
        r["_bono_puntualidad"] = ranking_pts.get(r.get("Nombre", ""), 0.0)
        hogares.append(r)
    return hogares


def _recomendar_con_ia(caso_texto, hogares):
    """Usa Gemini (timeout=12s) con fallback determinístico usando X.recomendar_hogares."""
    if not hogares:
        return [], "No hay hogares activos en el directorio todavía."

    catalogo_compacto = [
        {
            "Codigo": h.get("Codigo", ""),
            "Nombre": h.get("Nombre", ""),
            "Ciudad": h.get("Ciudad", ""),
            "Barrio": h.get("Barrio", ""),
            "Tarifa_Desde": h.get("Tarifa_Desde", ""),
            "Cupos": h.get("Cupos", ""),
            "Servicios": h.get("Servicios", ""),
            "Condiciones": h.get("Condiciones", ""),
            "Verificado": h.get("_verificado", False),
        }
        for h in hogares[:35]
    ]

    key = CB._secreto("gemini_api_key")
    if key:
        prompt = (
            "Eres asesor experto de familias buscando hogar geriátrico en Geriatría OS. "
            f"Caso de la familia: {caso_texto[:500]}\n"
            f"Catálogo real (JSON): {json.dumps(catalogo_compacto, ensure_ascii=False)}\n"
            "Elige el TOP 3 de códigos que mejor se ajusten al caso y responde SOLO JSON válido con formato: "
            '[{"codigo":"...", "motivo":"explicacion breve en 1-2 frases"}]'
        )
        try:
            url = CB._url_gemini("models/gemini-2.5-flash:generateContent")
            r = requests.post(
                url,
                headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.3}},
                timeout=12,
            )
            if r.status_code == 200:
                txt = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                txt = txt.replace("```json", "").replace("```", "").strip()
                picks = json.loads(txt)
                by_cod = {str(h.get("Codigo", "")): h for h in hogares}
                out = []
                for pk in picks[:3]:
                    cod = str(pk.get("codigo", ""))
                    if cod in by_cod:
                        out.append((by_cod[cod], str(pk.get("motivo", ""))))
                if out:
                    return out, "Recomendación generada con IA Gemini sobre el catálogo verificado."
        except Exception:
            pass

    # Fallback local inteligente
    q = caso_texto.lower()
    servs_req = [s for s in SERVICIOS_ESPECIALIZADOS if any(w in q for w in s.lower().split() if len(w) > 3)]
    top_local = X.recomendar_hogares("", None, tuple(servs_req), top=3)
    by_cod = {str(h.get("Codigo", "")): h for h in hogares}
    out = []
    for h_r in top_local:
        cod = str(h_r.get("Codigo", ""))
        h_full = by_cod.get(cod, h_r)
        out.append((h_full, f"Coincide en servicios clave ({h_full.get('Servicios') or 'atención integral'}) y disponibilidad en {h_full.get('Ciudad', 'su ciudad')}."))
    return out, "Recomendación inteligente calculada por afinidad clínica y disponibilidad."


def _auditar_soporte_hogar_ia(bytes_img, mime, nombre_hogar, nit):
    prompt = (
        f"Audita este documento de respaldo legal (Cámara de Comercio o Habilitación en Salud) para el hogar '{nombre_hogar}' (NIT: {nit}). "
        "Responde en máximo 20 palabras si el documento es legible y corresponde a un soporte legal/institucional válido."
    )
    try:
        key = CB._secreto("gemini_api_key")
        if not key:
            return "Soporte recibido para revisión administrativa."
        import base64
        b64 = base64.b64encode(bytes_img).decode("ascii")
        r = requests.post(
            CB._url_gemini("models/gemini-2.5-flash:generateContent"),
            headers={"x-goog-api-key": key, "Content-Type": "application/json"},
            json={"contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": mime, "data": b64}}]}]},
            timeout=12,
        )
        if r.status_code == 200:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        pass
    return "Soporte recibido para revisión administrativa."


def _imagen_hogar_bytes(url):
    u = str(url or "").strip()
    if not u:
        return None, ""
    if "drive.google.com" in u or "id=" in u or "/d/" in u:
        raw = MP.obtener_bytes_drive(u)
        if raw:
            return raw, ""
    if u.startswith("http://") or u.startswith("https://"):
        return None, u
    return None, ""


def _subir_foto_segura(archivo_up, prefijo, subcarpeta="Directorio"):
    b_img, mime = MP.optimizar_imagen(archivo_up, max_px=1000)
    try:
        if N.hay_credenciales(U.cfg()):
            return MP.subir_archivo_drive(b_img, f"{prefijo}_{archivo_up.name}.jpg", mime, subcarpeta=subcarpeta), b_img, mime
    except Exception:
        pass
    return "", b_img, mime


def _html_confirmacion_lead(solicitante, hogar_nom, fecha_pref, tipo_estadia, wa_hogar):
    return (
        f"<div style='max-width:540px;margin:auto;font-family:Arial,sans-serif;border:1px solid #E2E8F0;border-radius:16px;overflow:hidden;background:#FFF'>"
        f"<div style='background:linear-gradient(135deg,#0F172A,#0284C7,#0D9488);padding:22px;color:#FFF;text-align:center'>"
        f"<h2 style='margin:0'>🏥 Solicitud de Visita Confirmada</h2>"
        f"<p style='margin:4px 0 0;opacity:.9;font-size:13px'>Directorio Oficial · Geriatría OS</p></div>"
        f"<div style='padding:22px;color:#1E293B;line-height:1.6'>"
        f"<p>Hola <b>{SEG.limpiar_texto_html(solicitante)}</b>,</p>"
        f"<p>Registramos tu solicitud para <b>{SEG.limpiar_texto_html(hogar_nom)}</b>:</p>"
        f"<ul><li><b>Modalidad:</b> {SEG.limpiar_texto_html(tipo_estadia)}</li>"
        f"<li><b>Fecha preferida:</b> {SEG.limpiar_texto_html(fecha_pref)}</li></ul>"
        f"<p>El director del hogar y nuestro equipo de acompañamiento ya recibieron tus datos para confirmar la visita.</p>"
        f"<p style='font-size:12px;color:#64748B'>WhatsApp del hogar: {SEG.limpiar_texto_html(wa_hogar or 'Coordinado por asesor')}</p>"
        f"</div></div>"
    )


@st.dialog("Ficha del Hogar Geriátrico · Geriatría OS", width="large")
def _modal_ficha_hogar(h_it, df_res):
    cod = str(h_it.get("Codigo", ""))
    nom = str(h_it.get("Nombre", "Hogar Geriátrico"))
    ciu = str(h_it.get("Ciudad", ""))
    bar = str(h_it.get("Barrio", ""))
    dir_txt = str(h_it.get("Direccion", "")).strip()
    cup = int(N._num(h_it.get("Cupos", 0)))
    tar_d = N._num(h_it.get("Tarifa_Desde", 0))
    tar_h = N._num(h_it.get("Tarifa_Hasta", 0))
    tar_str = f"{N.cop(tar_d)} – {N.cop(tar_h)} / mes" if tar_h > tar_d else (f"Desde {N.cop(tar_d)} / mes" if tar_d > 0 else "Consultar tarifa")

    c1, c2 = st.columns([1.1, 1])
    with c1:
        raw_img, ext_url = _imagen_hogar_bytes(h_it.get("Foto_URL", ""))
        if raw_img:
            st.image(raw_img, use_container_width=True)
        elif ext_url:
            st.image(ext_url, use_container_width=True)
        else:
            st.markdown("<div class='dh-img' style='border-radius:16px;font-size:3.8rem'>🏡</div>", unsafe_allow_html=True)
        st.caption(f"📍 **{ciu}**{f' · {bar}' if bar else ''}{f' · {dir_txt}' if dir_txt else ''}")
        st.caption(f"🔗 Enlace directo para compartir: `{URL_DIR}/?hogar={cod}`")

    with c2:
        st.markdown(f"### {nom}")
        badges = []
        if h_it.get("_verificado"):
            badges.append("🔵 **Hogar Verificado**")
        if str(h_it.get("Destacado", "")).upper() == "SI":
            badges.append("⭐ **Destacado**")
        if badges:
            st.markdown(" · ".join(badges))
        st.markdown(f"#### :teal[{tar_str}]")
        st.write(f"**Cupos disponibles hoy:** {'🟢 ' + str(cup) + ' cupos' if cup > 0 else '🟡 Consultar disponibilidad'}")
        if h_it.get("Descripcion"):
            st.write(h_it["Descripcion"])

        wa_num = str(h_it.get("WhatsApp") or h_it.get("Telefono") or "").strip()
        if wa_num:
            wa_url = NT.wa_link(
                wa_num,
                f"Hola {nom}, vi su ficha en el Directorio Oficial de Geriatría OS y me gustaría recibir información sobre cupos, tarifas y agendar una visita para mi familiar.",
            )
            st.link_button("📲 WhatsApp Directo con el Hogar", wa_url, type="primary", use_container_width=True)

    st.divider()
    tab_s, tab_v, tab_r = st.tabs(["🩺 Servicios y Condiciones", "📅 Agendar Visita / Cotización", "⭐ Reseñas de Familias"])

    with tab_s:
        sa, sb = st.columns(2)
        with sa:
            st.markdown("**Servicios incluidos**")
            for s_i in [x.strip() for x in str(h_it.get("Servicios", "")).split(",") if x.strip()]:
                st.write(f"✅ {s_i}")
            if h_it.get("Certificaciones"):
                st.info(f"🏅 {h_it['Certificaciones']}")
        with sb:
            st.markdown("**Condiciones médicas aceptadas**")
            conds = [x.strip() for x in str(h_it.get("Condiciones", "")).split(",") if x.strip()]
            if conds:
                for c_i in conds:
                    st.write(f"🩺 {c_i}")
            else:
                st.write("Adulto mayor autónomo, asistencia parcial y cuidados crónicos.")
            st.caption(f"📋 **Requisitos de ingreso:** {h_it.get('Requisitos') or 'Cédula, resumen de historia clínica, fórmulas médicas y carné de EPS.'}")

    with tab_v:
        with st.form(f"lead_{cod}", clear_on_submit=True):
            la, lb = st.columns(2)
            l_nom = la.text_input("Nombre del familiar *")
            l_par = lb.text_input("Parentesco *", placeholder="Hija, Nieto, Acudiente...")
            lc, ld = st.columns(2)
            l_wa = lc.text_input("WhatsApp *", placeholder="311 000 0000")
            l_mail = ld.text_input("Correo electrónico *", placeholder="familia@correo.com")
            le, lf = st.columns(2)
            l_est = le.selectbox("Tipo de estadía", ["Permanente", "Temporal / Post-operatorio", "Centro Día"])
            l_fec = lf.date_input("Fecha preferida de visita")
            l_cond = st.text_area("Edad y condición clínica del adulto mayor *", height=80)
            if st.form_submit_button("📅 CONFIRMAR SOLICITUD DE VISITA", type="primary", use_container_width=True):
                if not (l_nom.strip() and NT.solo_digitos(l_wa) and MP.correo_valido(l_mail) and l_cond.strip()):
                    st.error("Completa nombre, WhatsApp, correo válido y condición del adulto mayor.")
                else:
                    try:
                        SEG.verificar_limite_intentos(f"lead_{cod}", max_intentos=6, bloqueo_seg=180)
                        fila_lead = SEG.sanitizar_registro({
                            "ID": N.nueva_id("LD"),
                            "Codigo_Hogar": cod,
                            "Nombre_Hogar": nom,
                            "Solicitante": l_nom.strip(),
                            "Parentesco": l_par.strip() or "Familiar",
                            "WhatsApp": NT.solo_digitos(l_wa),
                            "Correo": l_mail.strip().lower(),
                            "Ciudad": ciu,
                            "Presupuesto": tar_str,
                            "Tipo_Estadia": l_est,
                            "Condicion_Adulto": l_cond.strip()[:350],
                            "Fecha_Preferida": l_fec.isoformat(),
                            "Notas": "Agendado desde Directorio Oficial",
                            "Estado": "Nuevo",
                            "Fecha_Hora": N.fmt_fh(),
                        })
                        N.agregar("leads_directorio", fila_lead)
                        SEG.registrar_fallo(f"lead_{cod}", max_intentos=6, bloqueo_seg=180)
                        cfg = U.cfg()
                        html_fam = _html_confirmacion_lead(l_nom, nom, l_fec.isoformat(), l_est, wa_num)
                        NT.enviar_correo(cfg, l_mail.strip().lower(), f"Visita solicitada · {nom}", f"Tu visita en {nom} para el {l_fec.isoformat()} quedó registrada.", html=html_fam)
                        mail_hogar = str(h_it.get("Correo", "")).strip()
                        cuerpo_h = f"Nuevo prospecto en {nom}:\nFamiliar: {l_nom} ({l_par})\nWhatsApp: {l_wa}\nCorreo: {l_mail}\nEstadía: {l_est}\nFecha: {l_fec.isoformat()}\nCaso: {l_cond}"
                        if mail_hogar and "@" in mail_hogar:
                            NT.enviar_correo(cfg, mail_hogar, f"Nuevo prospecto · {l_nom} ({l_est})", cuerpo_h)
                        NT.enviar_correo(cfg, CORREO_OWNER, f"[Directorio Lead] {nom} · {l_nom}", cuerpo_h)
                        _limpiar_cache_dir()
                        st.success("✅ ¡Visita agendada! Enviamos confirmación a tu correo y notificamos al hogar.")
                    except PermissionError as pe:
                        st.error(str(pe))

    with tab_r:
        sub_r = df_res[df_res["Codigo_Hogar"].astype(str) == cod] if (not df_res.empty and "Codigo_Hogar" in df_res.columns) else pd.DataFrame()
        if sub_r.empty:
            st.info("Aún no hay reseñas para este hogar.")
        else:
            for rv in sub_r.iloc[::-1].head(8).to_dict("records"):
                est = "⭐" * max(1, min(5, int(N._num(rv.get("Calificacion", 5)))))
                st.markdown(
                    f"<div style='background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:10px 12px;margin-bottom:8px'>"
                    f"<b>{SEG.limpiar_texto_html(rv.get('Autor', 'Familiar'))}</b> ({SEG.limpiar_texto_html(rv.get('Parentesco', 'Familiar'))}) · {est}"
                    f"<br>{SEG.limpiar_texto_html(rv.get('Comentario', ''))}</div>",
                    unsafe_allow_html=True,
                )
        with st.form(f"rev_{cod}", clear_on_submit=True):
            ra, rb, rc = st.columns([1.3, 1, 1])
            r_aut = ra.text_input("Tu nombre")
            r_par = rb.text_input("Parentesco")
            r_cal = rc.select_slider("Calificación", options=[1, 2, 3, 4, 5], value=5)
            r_com = st.text_area("Comparte tu experiencia", height=70)
            if st.form_submit_button("Publicar reseña", use_container_width=True):
                if not (r_aut.strip() and r_com.strip()):
                    st.error("Escribe tu nombre y comentario.")
                else:
                    N.agregar("resenas_hogares", SEG.sanitizar_registro({
                        "ID": N.nueva_id("RV"), "Codigo_Hogar": cod, "Autor": r_aut.strip()[:60],
                        "Parentesco": r_par.strip()[:40] or "Familiar", "Calificacion": r_cal,
                        "Comentario": r_com.strip()[:400], "Fecha_Hora": N.fmt_fh(),
                    }))
                    _limpiar_cache_dir()
                    st.success("✅ ¡Reseña publicada!")
                    st.rerun()


def _otp_6_cajas(prefijo):
    st.markdown("<style>div[data-testid='stTextInput'] input[maxlength='1']{text-align:center!important;font-size:1.3rem!important;font-weight:900!important;border:2px solid #0284C7!important;border-radius:12px!important}</style>", unsafe_allow_html=True)
    cols = st.columns(6)
    return "".join(c.text_input(f"D{i+1}", max_chars=1, label_visibility="collapsed", key=f"{prefijo}_d{i}") for i, c in enumerate(cols))


def _render_registro_hogar():
    st.markdown("#### 🏥 Registrar mi Hogar Geriátrico en el Directorio Oficial")
    otp = st.session_state.get("dh_reg_otp")
    if otp and not SEG.otp_vigente(otp):
        st.session_state.pop("dh_reg_otp", None)
        otp = None
        st.warning("⏰ El código OTP expiró (10 minutos). Solicita uno nuevo.")
    verif_ok = bool(otp and otp.get("ok"))

    if not otp:
        mail_in = st.text_input("Paso 1 · Correo oficial del hogar geriátrico", placeholder="direccion@tuhogar.com", key="dh_reg_mail")
        if st.button("📧 Enviar código OTP de 6 dígitos", type="primary", use_container_width=True):
            if not MP.correo_valido(mail_in):
                st.error("Ingresa un correo electrónico válido.")
            else:
                cod = "".join(_sec.choice("0123456789") for _ in range(6))
                m_limpio = mail_in.strip().lower()
                if NT.enviar_correo(U.cfg(), m_limpio, "Código de verificación · Directorio Geriatría OS", f"Tu código OTP es: {cod}", html=NT.html_codigo_otp("Director", cod, "registrar tu hogar geriátrico")):
                    st.session_state["dh_reg_otp"] = SEG.crear_otp_payload(cod, ttl_seg=SEG.OTP_TTL_SEG, mail=m_limpio, ok=False)
                    st.rerun()
                else:
                    st.error("No se pudo enviar el correo en este momento.")
        return

    if not verif_ok:
        st.info(f"📨 Enviamos un código de 6 dígitos a **{otp['mail']}** (válido por 10 minutos)")
        cod_in = _otp_6_cajas("dh_rotp")
        c1, c2 = st.columns(2)
        if c1.button("✅ Verificar código", type="primary", use_container_width=True):
            try:
                SEG.verificar_limite_intentos(f"otp_reg_{otp['mail']}", max_intentos=5, bloqueo_seg=300)
                ok_o, est_o = SEG.verificar_otp_payload(otp, cod_in, max_intentos=5)
                if ok_o:
                    SEG.limpiar_intentos(f"otp_reg_{otp['mail']}")
                    SEG.marcar_otp_validado(otp)
                    st.rerun()
                elif est_o in ("EXPIRADO", "BLOQUEADO"):
                    SEG.registrar_fallo(f"otp_reg_{otp['mail']}", max_intentos=5, bloqueo_seg=300)
                    st.session_state.pop("dh_reg_otp", None)
                    st.error("⏰ El código expiró o superó los intentos permitidos. Solicita uno nuevo.")
                else:
                    SEG.registrar_fallo(f"otp_reg_{otp['mail']}", max_intentos=5, bloqueo_seg=300)
                    st.error("❌ Código incorrecto.")
            except PermissionError as pe:
                st.error(str(pe))
        if c2.button("Cambiar correo", use_container_width=True):
            st.session_state.pop("dh_reg_otp", None)
            st.rerun()
        return

    st.success(f"✅ Correo verificado: **{otp['mail']}**")
    g1, g2, g3 = st.columns(3)
    p_sel = g1.selectbox("País *", MP.paises_catalogo(), key="dh_r_pais")
    regs = MP.regiones_mundo(p_sel)
    dep_sel = g2.selectbox("Departamento / Estado *", list(regs.keys()), key="dh_r_dep")
    ciu_sel = g3.selectbox("Ciudad / Municipio *", regs[dep_sel], key="dh_r_ciu")

    with st.form("dh_form_registro", clear_on_submit=True):
        a, b = st.columns(2)
        nom = a.text_input("Nombre del hogar geriátrico *")
        nit = b.text_input("NIT / Registro legal *")
        c, d = st.columns(2)
        director = c.text_input("Nombre del Director / Representante *")
        wa = d.text_input("WhatsApp / Teléfono de admisiones *", placeholder="311 000 0000")
        e, f = st.columns(2)
        barrio = e.text_input("Barrio / Zona *")
        direccion = f.text_input("Dirección física *")
        g, h_col, i_col = st.columns(3)
        mod = g.selectbox("Modalidad principal", ["Residencia permanente", "Centro Día", "Vivienda asistida", "Post-operatorio"])
        tarifa = h_col.number_input("Tarifa mensual desde (COP) *", min_value=100000.0, step=100000.0, value=1800000.0)
        cupos = i_col.number_input("Cupos disponibles hoy *", min_value=0, step=1, value=3)
        servs = st.multiselect("Servicios especializados *", SERVICIOS_ESPECIALIZADOS, default=["Enfermería 24h", "Nutrición Clínica"])
        desc = st.text_area("Descripción del hogar y propuesta de valor *", height=90)
        u1, u2 = st.columns(2)
        foto_up = u1.file_uploader("📸 Foto de instalaciones / fachada *", type=["png", "jpg", "jpeg", "webp"])
        sop_up = u2.file_uploader("📄 Soporte legal (Cámara de Comercio / Habilitación) *", type=["png", "jpg", "jpeg", "webp"])
        firma = st.text_input("Firma digital de aceptación (Ley 1581 de 2012) *", placeholder="Nombre completo del director")
        acepto = st.checkbox("Autorizo la publicación de estos datos en el Directorio Oficial de Geriatría OS.")
        if st.form_submit_button("🏥 PUBLICAR HOGAR EN EL DIRECTORIO", type="primary", use_container_width=True):
            if not (nom.strip() and nit.strip() and director.strip() and NT.solo_digitos(wa) and barrio.strip() and desc.strip() and foto_up and sop_up and acepto and len(firma.strip()) >= 4):
                st.error("Completa todos los campos obligatorios, sube ambas imágenes y firma la autorización.")
            else:
                try:
                    with st.spinner("Validando imágenes, auditando soporte legal y publicando..."):
                        cod_hg = N.nueva_id("HG")
                        url_f, _, _ = _subir_foto_segura(foto_up, f"HG_{cod_hg}")
                        url_s, b_sop, mm_sop = _subir_foto_segura(sop_up, f"SOP_{cod_hg}", subcarpeta="Soportes_Hogares")
                        nota_ia = _auditar_soporte_hogar_ia(b_sop, mm_sop, nom.strip(), nit.strip())
                        firma_sha = MP.generar_firma_tyc(firma, nit, otp["mail"])
                        fila = SEG.sanitizar_registro({
                            "Codigo": cod_hg,
                            "Nombre": nom.strip(),
                            "NIT": nit.strip(),
                            "Director": director.strip(),
                            "Correo": otp["mail"],
                            "Pais": p_sel,
                            "Departamento": dep_sel,
                            "Ciudad": ciu_sel,
                            "Barrio": barrio.strip(),
                            "Direccion": direccion.strip(),
                            "Modalidad": mod,
                            "Tarifa_Desde": tarifa,
                            "Tarifa_Hasta": 0,
                            "Servicios": ", ".join(servs),
                            "Condiciones": "Adulto mayor autónomo, asistencia parcial y crónicos",
                            "Descripcion": desc.strip(),
                            "Certificaciones": nota_ia,
                            "Requisitos": "",
                            "Cupos": int(cupos),
                            "Destacado": "NO",
                            "Verificado": "SI",
                            "Puntaje_Interno": 75,
                            "Telefono": NT.solo_digitos(wa),
                            "WhatsApp": NT.solo_digitos(wa),
                            "Foto_URL": url_f,
                            "Soporte_URL": url_s,
                            "Firma_TyC": firma_sha,
                            "Activo": "SI",
                            "Creado": N.fmt_fh(),
                        })
                        N.agregar("directorio_hogares", fila)
                        NT.enviar_correo(U.cfg(), CORREO_OWNER, f"[Nuevo Hogar Directorio] {nom.strip()} ({ciu_sel})", f"Código: {cod_hg}\nDirector: {director}\nCorreo: {otp['mail']}\nAuditoría IA: {nota_ia}")
                        _limpiar_cache_dir()
                        st.session_state.pop("dh_reg_otp", None)
                        st.success(f"🎉 ¡Hogar **{nom.strip()}** publicado con código **{cod_hg}**!")
                except Exception as ex:
                    st.error(str(ex))


def _render_portal_director():
    st.markdown("#### 🔑 Portal de Autogestión para Directores")
    dir_auth = st.session_state.get("dh_dir_auth")
    if not dir_auth:
        otp = st.session_state.get("dh_dir_otp")
        if otp and not SEG.otp_vigente(otp):
            st.session_state.pop("dh_dir_otp", None)
            otp = None
            st.warning("⏰ El código de acceso expiró (10 minutos). Solicita uno nuevo.")
        if not otp:
            mail_d = st.text_input("Correo registrado de tu hogar", placeholder="direccion@tuhogar.com", key="dh_d_mail")
            if st.button("📧 Enviar código de acceso OTP", type="primary", use_container_width=True):
                df = _leer_cache("directorio_hogares")
                m_q = mail_d.strip().lower()
                hit = df[df["Correo"].astype(str).str.lower() == m_q] if (not df.empty and "Correo" in df.columns) else pd.DataFrame()
                if hit.empty:
                    st.error("No encontramos ningún hogar registrado con ese correo.")
                else:
                    cod = "".join(_sec.choice("0123456789") for _ in range(6))
                    row = hit.iloc[0].to_dict()
                    if NT.enviar_correo(U.cfg(), m_q, f"Acceso Director · {row['Nombre']}", f"Tu código OTP es: {cod}", html=NT.html_codigo_otp(row.get("Director", "Director"), cod, "administrar tu hogar en el Directorio")):
                        st.session_state["dh_dir_otp"] = SEG.crear_otp_payload(cod, ttl_seg=SEG.OTP_TTL_SEG, mail=m_q, hogar=row)
                        st.rerun()
        else:
            st.info(f"📨 Código enviado a **{otp['mail']}** (válido por 10 minutos)")
            c_in = _otp_6_cajas("dh_dotp")
            if st.button("✅ Ingresar a mi panel", type="primary", use_container_width=True):
                try:
                    SEG.verificar_limite_intentos(f"otp_dir_{otp['mail']}", max_intentos=5, bloqueo_seg=300)
                    ok_o, est_o = SEG.verificar_otp_payload(otp, c_in, max_intentos=5)
                    if ok_o:
                        SEG.limpiar_intentos(f"otp_dir_{otp['mail']}")
                        st.session_state["dh_dir_auth"] = otp["hogar"]
                        st.session_state.pop("dh_dir_otp", None)
                        st.rerun()
                    elif est_o in ("EXPIRADO", "BLOQUEADO"):
                        SEG.registrar_fallo(f"otp_dir_{otp['mail']}", max_intentos=5, bloqueo_seg=300)
                        st.session_state.pop("dh_dir_otp", None)
                        st.error("⏰ El código expiró o superó los intentos permitidos. Solicita uno nuevo.")
                    else:
                        SEG.registrar_fallo(f"otp_dir_{otp['mail']}", max_intentos=5, bloqueo_seg=300)
                        st.error("❌ Código incorrecto.")
                except PermissionError as pe:
                    st.error(str(pe))
        return

    cod_h = dir_auth["Codigo"]
    c1, c2 = st.columns([4, 1])
    c1.success(f"🏥 Sesión activa: **{dir_auth['Nombre']}** (`{cod_h}`)")
    if c2.button("🚪 Salir", use_container_width=True):
        st.session_state.pop("dh_dir_auth", None)
        st.rerun()

    with st.form("dh_dir_upd"):
        a, b = st.columns(2)
        n_cup = a.number_input("Cupos disponibles hoy", min_value=0, step=1, value=int(N._num(dir_auth.get("Cupos", 0))))
        n_tar = b.number_input("Tarifa mensual desde (COP)", min_value=0.0, step=100000.0, value=float(N._num(dir_auth.get("Tarifa_Desde", 0))))
        n_desc = st.text_area("Descripción", value=str(dir_auth.get("Descripcion", "")))
        n_foto = st.file_uploader("Actualizar foto de instalaciones (opcional)", type=["png", "jpg", "jpeg", "webp"])
        if st.form_submit_button("💾 GUARDAR ACTUALIZACIÓN", type="primary", use_container_width=True):
            cambios = SEG.sanitizar_registro({"Cupos": int(n_cup), "Tarifa_Desde": n_tar, "Descripcion": n_desc.strip()})
            if n_foto:
                u_f, _, _ = _subir_foto_segura(n_foto, f"HG_{cod_h}")
                if u_f:
                    cambios["Foto_URL"] = u_f
            N.actualizar("directorio_hogares", "Codigo", cod_h, cambios)
            _limpiar_cache_dir()
            st.session_state["dh_dir_auth"].update(cambios)
            st.success("✅ Datos actualizados en vivo.")

    st.markdown("##### 📩 Familias interesadas / Visitas agendadas")
    leads = _leer_cache("leads_directorio")
    mis_leads = leads[leads["Codigo_Hogar"].astype(str) == str(cod_h)] if (not leads.empty and "Codigo_Hogar" in leads.columns) else pd.DataFrame()
    if mis_leads.empty:
        st.info("Aún no tienes solicitudes de visita registradas.")
    else:
        U.tabla(mis_leads.iloc[::-1])


def render_directorio_publico():
    _inyectar_tema_ultra()
    N.conectar(U.cfg())

    # Enlaces a las otras 3 apps del ecosistema
    st.markdown(
        f"<div class='dh-eco-bar'>"
        f"<a class='dh-eco-btn' href='{URL_APP}' target='_blank'>🏥 Software Clínico (Geriatría OS)<span class='dh-eco-sub'>Gestión integral para sedes</span></a>"
        f"<a class='dh-eco-btn' href='{URL_MARKET}' target='_blank'>🛍️ VitalMarket<span class='dh-eco-sub'>Insumos y servicios en custodia</span></a>"
        f"<a class='dh-eco-btn' href='{URL_FAMILIA}' target='_blank'>🏡 Vínculo Familiar<span class='dh-eco-sub'>Portal diario para acudientes</span></a>"
        f"</div>",
        unsafe_allow_html=True,
    )

    hogares = _cargar_hogares_enriquecidos()
    ciudades_disp = sorted({str(h.get("Ciudad", "")).strip() for h in hogares if str(h.get("Ciudad", "")).strip()})
    cupos_tot = sum(max(0, int(N._num(h.get("Cupos", 0)))) for h in hogares)

    st.markdown(
        f"<div class='dh-hero'>"
        f"<div style='font-size:.78rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;opacity:.9'>🏥 Directorio Oficial · Geriatría OS</div>"
        f"<h1>Encuentra el Hogar Geriátrico Ideal para tu Ser Querido</h1>"
        f"<p>Compara hogares verificados, filtra por cuidados médicos reales, simula con IA y agenda tu visita sin costo.</p>"
        f"<div class='dh-kpis'>"
        f"<div class='dh-kpi'><div class='dh-kpi-v'>{len(hogares)}</div><div class='dh-kpi-l'>Hogares activos</div></div>"
        f"<div class='dh-kpi'><div class='dh-kpi-v'>{len(ciudades_disp)}</div><div class='dh-kpi-l'>Ciudades cubiertas</div></div>"
        f"<div class='dh-kpi'><div class='dh-kpi-v'>{cupos_tot}</div><div class='dh-kpi-l'>Cupos disponibles hoy</div></div>"
        f"</div></div>",
        unsafe_allow_html=True,
    )

    # Deep linking por URL
    qp_ciudad = str(st.query_params.get("ciudad", "")).strip()
    qp_hogar = str(st.query_params.get("hogar", "")).strip()
    qp_sec = str(st.query_params.get("sec", "")).strip().lower()

    df_res = _leer_cache("resenas_hogares")
    if qp_hogar:
        match_h = next((h for h in hogares if str(h.get("Codigo", "")).upper() == qp_hogar.upper()), None)
        if match_h:
            _modal_ficha_hogar(match_h, df_res)

    secs = ["🔍 Explorar Hogares", "🤖 Asesor IA", "⚖️ Comparar", "🏥 Registrar mi Hogar", "🔑 Soy Director"]
    def_idx = 3 if qp_sec == "registrar" else (4 if qp_sec == "gestionar" else 0)
    sec_sel = st.segmented_control("Sección", secs, default=secs[def_idx], label_visibility="collapsed", key="dh_nav_sec") or secs[def_idx]

    if sec_sel == "🔍 Explorar Hogares":
        with st.container(border=True):
            r1a, r1b, r1c, r1d = st.columns([1.4, 1, 1, 1])
            q_txt = r1a.text_input("🔎 Buscar por nombre, barrio o especialidad", placeholder="Ej: Usaquén, Alzheimer...", key="dh_q")
            paises = ["Todos"] + MP.paises_catalogo()
            q_pais = r1b.selectbox("🌎 País", paises, key="dh_pais")
            if q_pais != "Todos":
                regs = MP.regiones_mundo(q_pais)
                q_dep = r1c.selectbox("🗺️ Departamento / Estado", ["Todos"] + list(regs.keys()), key="dh_dep")
                c_opts = ["Todas"] + (regs[q_dep] if q_dep != "Todos" else sorted({c for cs in regs.values() for c in cs}))
            else:
                q_dep = r1c.selectbox("🗺️ Departamento / Estado", ["Todos"], key="dh_dep")
                c_opts = ["Todas"] + ciudades_disp
            idx_c = c_opts.index(qp_ciudad) if qp_ciudad in c_opts else 0
            q_ciu = r1d.selectbox("📍 Ciudad", c_opts, index=idx_c, key="dh_ciu")

            r2a, r2b, r2c, r2d = st.columns([1.2, 1.5, 0.9, 1])
            q_pres = r2a.number_input("💰 Presupuesto máx. (COP, 0 = sin límite)", min_value=0.0, step=100000.0, key="dh_pres")
            q_serv = r2b.multiselect("🩺 Servicios especializados", SERVICIOS_ESPECIALIZADOS, key="dh_serv")
            q_cup = r2c.checkbox("Solo con cupos", value=False, key="dh_cup")
            q_ord = r2d.selectbox("Ordenar por", ["Destacados y Verificados primero", "Menor tarifa mensual", "Mayor disponibilidad de cupos"], key="dh_ord")

        filtrados = list(hogares)
        if q_txt.strip():
            qt = q_txt.strip().lower()
            filtrados = [h for h in filtrados if qt in f"{h.get('Nombre', '')} {h.get('Barrio', '')} {h.get('Servicios', '')} {h.get('Condiciones', '')} {h.get('Descripcion', '')}".lower()]
        if q_pais != "Todos":
            filtrados = [h for h in filtrados if str(h.get("Pais", "Colombia")).strip().lower() == q_pais.lower()]
        if q_ciu != "Todas":
            filtrados = [h for h in filtrados if str(h.get("Ciudad", "")).strip().lower() == q_ciu.lower()]
        if q_pres > 0:
            filtrados = [h for h in filtrados if N._num(h.get("Tarifa_Desde", 0)) <= q_pres]
        if q_serv:
            filtrados = [h for h in filtrados if all(s.lower() in str(h.get("Servicios", "")).lower() for s in q_serv)]
        if q_cup:
            filtrados = [h for h in filtrados if int(N._num(h.get("Cupos", 0))) > 0]

        if q_ord == "Menor tarifa mensual":
            filtrados.sort(key=lambda h: N._num(h.get("Tarifa_Desde", 0)) or 9e12)
        elif q_ord == "Mayor disponibilidad de cupos":
            filtrados.sort(key=lambda h: int(N._num(h.get("Cupos", 0))), reverse=True)
        else:
            filtrados.sort(key=lambda h: (1 if str(h.get("Destacado", "")).upper() == "SI" else 0, 1 if h.get("_verificado") else 0, N._num(h.get("Puntaje_Interno", 0)) + h.get("_bono_puntualidad", 0)), reverse=True)

        st.markdown(f"**Mostrando {len(filtrados)} hogar{'es' if len(filtrados) != 1 else ''}**")
        if not filtrados:
            st.info("No encontramos hogares con esos filtros. Prueba ampliando la ciudad o el presupuesto, o usa el **🤖 Asesor IA**.")
        else:
            cols = st.columns(3)
            for idx, h_it in enumerate(filtrados):
                with cols[idx % 3]:
                    raw_img, ext_url = _imagen_hogar_bytes(h_it.get("Foto_URL", ""))
                    if raw_img:
                        import base64
                        img_src = "data:image/jpeg;base64," + base64.b64encode(raw_img).decode("ascii")
                        img_html = f"<img src='{img_src}' alt='Hogar'/>"
                    elif ext_url:
                        img_html = f"<img src='{SEG.limpiar_texto_html(ext_url)}' alt='Hogar'/>"
                    else:
                        img_html = "<span style='font-size:3.2rem'>🏡</span>"

                    b_ver = "<span class='dh-b-ver'>🔵 Verificado</span>" if h_it.get("_verificado") else ""
                    b_des = "<span class='dh-b-dest'>⭐ Destacado</span>" if str(h_it.get("Destacado", "")).upper() == "SI" else ""
                    cup = int(N._num(h_it.get("Cupos", 0)))
                    tar_d = N._num(h_it.get("Tarifa_Desde", 0))
                    tar_txt = f"Desde {N.cop(tar_d)}/mes" if tar_d > 0 else "Consultar tarifa"
                    tags = "".join(f"<span class='dh-tag'>{SEG.limpiar_texto_html(s.strip())}</span>" for s in str(h_it.get("Servicios", "")).split(",")[:3] if s.strip())
                    st.markdown(
                        f"<div class='dh-card'>"
                        f"<div class='dh-img'>{img_html}<span class='dh-b-loc'>📍 {SEG.limpiar_texto_html(h_it.get('Ciudad', ''))}</span>{b_ver}{b_des}</div>"
                        f"<div class='dh-body'>"
                        f"<div class='dh-title'>{SEG.limpiar_texto_html(h_it.get('Nombre', ''))}</div>"
                        f"<div class='dh-sub'>{SEG.limpiar_texto_html(h_it.get('Barrio', '') or 'Sede verificada')} · {'🟢 ' + str(cup) + ' cupos' if cup > 0 else '🟡 Consultar cupos'}</div>"
                        f"<div class='dh-price'>{SEG.limpiar_texto_html(tar_txt)}</div>"
                        f"<div class='dh-tags'>{tags}</div>"
                        f"</div></div>",
                        unsafe_allow_html=True,
                    )
                    if st.button("Ver ficha completa y agendar visita", key=f"dh_f_{h_it['Codigo']}_{idx}", type="primary", use_container_width=True):
                        _modal_ficha_hogar(h_it, df_res)

    elif sec_sel == "🤖 Asesor IA":
        st.markdown("#### 🤖 Encuentra el hogar ideal con IA")
        st.caption("Describe el caso de tu familiar (edad, diagnósticos, movilidad, ciudad y presupuesto) y nuestra IA seleccionará el Top 3 más compatible.")
        caso_in = st.text_area("Cuéntanos sobre tu familiar", placeholder="Ej: Mi mamá tiene 82 años, Alzheimer moderado, necesita enfermería 24h en Bogotá, presupuesto hasta $3.500.000/mes.", height=100, key="dh_ia_txt")
        if st.button("✨ Analizar catálogo y recomendar Top 3", type="primary", use_container_width=True):
            if len(caso_in.strip()) < 10:
                st.warning("Describe un poco más el caso para darte una mejor recomendación.")
            else:
                with st.spinner("Analizando hogares verificados..."):
                    top3, nota_m = _recomendar_con_ia(caso_in.strip(), hogares)
                st.caption(nota_m)
                for pos, (h_rec, motivo) in enumerate(top3, 1):
                    with st.container(border=True):
                        c1, c2 = st.columns([3, 1])
                        c1.markdown(f"**#{pos} · {h_rec['Nombre']}** ({h_rec.get('Ciudad', '')} · {h_rec.get('Barrio', '')}) — Desde **{N.cop(N._num(h_rec.get('Tarifa_Desde', 0)))}/mes**")
                        c1.write(motivo)
                        if c2.button("Abrir ficha", key=f"ia_f_{h_rec['Codigo']}", type="primary", use_container_width=True):
                            _modal_ficha_hogar(h_rec, df_res)

    elif sec_sel == "⚖️ Comparar":
        st.markdown("#### ⚖️ Comparador Lado a Lado (hasta 3 hogares)")
        if not hogares:
            st.info("No hay hogares disponibles para comparar.")
        else:
            opts = {h["Codigo"]: f"{h['Nombre']} ({h.get('Ciudad', '')})" for h in hogares}
            sels = st.multiselect("Selecciona 2 o 3 hogares", list(opts.keys()), max_selections=3, format_func=lambda c: opts[c], key="dh_cmp_sel")
            if len(sels) < 2:
                st.info("Elige al menos 2 hogares para compararlos lado a lado.")
            else:
                by_c = {h["Codigo"]: h for h in hogares}
                filas_cmp = []
                for c_id in sels:
                    hc = by_c[c_id]
                    filas_cmp.append({
                        "Hogar": hc.get("Nombre", ""),
                        "Ciudad / Barrio": f"{hc.get('Ciudad', '')} · {hc.get('Barrio', '')}",
                        "Tarifa desde": N.cop(N._num(hc.get("Tarifa_Desde", 0))),
                        "Cupos": int(N._num(hc.get("Cupos", 0))),
                        "Verificado": "✅ Sí" if hc.get("_verificado") else "En revisión",
                        "Servicios": hc.get("Servicios", ""),
                        "WhatsApp": hc.get("WhatsApp") or hc.get("Telefono") or "—",
                    })
                st.dataframe(pd.DataFrame(filas_cmp), use_container_width=True, hide_index=True)

    elif sec_sel == "🏥 Registrar mi Hogar":
        _render_registro_hogar()

    else:
        _render_portal_director()

    try:
        CB.widget_flotante("Directorio Oficial de Hogares Geriátricos")
    except Exception:
        pass


if __name__ == "__main__":
    try:
        render_directorio_publico()
    except Exception as _ex:
        if type(_ex).__name__ in ("RerunException", "StopException"):
            raise
        import traceback
        import uuid
        _cod_d = f"ERR-DIR-{uuid.uuid4().hex[:6].upper()}"
        print(f"[{_cod_d}] {traceback.format_exc()}")
        st.warning(f"⚠️ Tuvimos un inconveniente temporal en el Directorio Oficial. Código: **{_cod_d}**")
