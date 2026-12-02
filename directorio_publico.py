# -*- coding: utf-8 -*-
"""directorio_publico.py · Directorio de Hogares Geriátricos by Geriatría OS.

Puede ejecutarse como app independiente en Streamlit Cloud (Main file path = directorio_publico.py)
o abrirse desde el botón '🏥 Directorio' de app.py (?vista=directorio).
"""
from html import escape
import pandas as pd
import streamlit as st

if __name__ == "__main__":
    st.set_page_config(page_title="Directorio de Hogares · Geriatría OS", page_icon="🏥", layout="wide")

import nucleo as N
import nucleo_extra as X
import notificaciones as NT
import seguridad as SEG
import ui as U


def _inyectar_tema_directorio():
    try:
        import shell
        shell.inyectar_tema()
    except Exception:
        pass
    css = """
    .dir-hero{background:linear-gradient(135deg,#0A1A33 0%,#14B4E0 58%,#12C48B 100%);color:#FFF;padding:28px 30px;border-radius:24px;margin-bottom:18px;box-shadow:0 16px 38px rgba(20,150,210,.22)}
    .dir-hero h1{color:#FFF!important;margin:4px 0 6px;font-size:2rem}
    .dir-hero p{color:rgba(255,255,255,.92);margin:0;font-size:.98rem}
    .dir-card{background:rgba(255,255,255,.92);border:1px solid rgba(20,180,224,.22);border-radius:20px;overflow:hidden;box-shadow:0 10px 26px rgba(10,26,51,.07);margin-bottom:10px;transition:transform .2s ease,box-shadow .2s ease}
    .dir-card:hover{transform:translateY(-4px);box-shadow:0 18px 34px rgba(20,150,210,.16)}
    .dir-img{height:175px;background:linear-gradient(135deg,#E9F2F8,#F5FBFD);display:flex;align-items:center;justify-content:center;position:relative;overflow:hidden}
    .dir-img img{width:100%;height:100%;object-fit:cover}
    .dir-badge-l{position:absolute;top:10px;left:10px;background:rgba(10,26,51,.82);color:#FFF;padding:4px 10px;border-radius:999px;font-size:.72rem;font-weight:700}
    .dir-badge-r{position:absolute;top:10px;right:10px;background:#ECFDF5;color:#047857;padding:4px 10px;border-radius:999px;font-size:.72rem;font-weight:800}
    .dir-body{padding:14px 16px}
    .dir-title{font-weight:800;font-size:1.05rem;color:#0A1A33;margin-bottom:4px;line-height:1.25}
    .dir-loc{font-size:.8rem;color:#4B5B77;margin-bottom:8px}
    .dir-price{font-size:1.12rem;font-weight:800;color:#0D9488;margin-bottom:8px}
    .dir-tags{display:flex;flex-wrap:wrap;gap:5px;margin-bottom:6px}
    .dir-tag{background:#E9F2F8;color:#0A1A33;font-size:.71rem;font-weight:700;padding:3px 9px;border-radius:999px}
    .dir-step{background:rgba(255,255,255,.85);border:1px solid rgba(10,26,51,.1);border-radius:16px;padding:14px 16px;height:100%}
    """
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def _rango_tarifa_txt(h):
    d = N._num(h.get("Tarifa_Desde", 0))
    ha = N._num(h.get("Tarifa_Hasta", 0))
    if ha > d:
        return f"{N.cop(d)} – {N.cop(ha)} / mes"
    if d > 0:
        return f"Desde {N.cop(d)} / mes"
    return "Tarifa según valoración"


def _calificacion_hogar(cod_hogar, df_res):
    if df_res.empty or "Codigo_Hogar" not in df_res.columns:
        return None, 0
    sub = df_res[df_res["Codigo_Hogar"].astype(str) == str(cod_hogar)]
    if sub.empty:
        return None, 0
    vals = [N._num(x) for x in sub["Calificacion"] if N._num(x) > 0]
    return (round(sum(vals) / len(vals), 1), len(vals)) if vals else (None, 0)


@st.dialog("Ficha del Hogar Geriátrico · Geriatría OS", width="large")
def _modal_hogar(h, df_res):
    cod = str(h.get("Codigo", ""))
    nom = str(h.get("Nombre", "Hogar Geriátrico"))
    ciu = str(h.get("Ciudad", ""))
    bar = str(h.get("Barrio", ""))
    mod = str(h.get("Modalidad", "") or "Residencia permanente")
    cup = int(N._num(h.get("Cupos", 0)))
    prom, cnt_r = _calificacion_hogar(cod, df_res)

    c1, c2 = st.columns([1.15, 1])
    with c1:
        foto = str(h.get("Foto_URL", "")).strip()
        if foto.startswith("http"):
            try:
                st.image(foto, use_container_width=True)
            except Exception:
                st.markdown("<div class='dir-img' style='border-radius:16px;font-size:3.5rem'>🏡</div>", unsafe_allow_html=True)
        else:
            st.markdown("<div class='dir-img' style='border-radius:16px;font-size:3.5rem'>🏡</div>", unsafe_allow_html=True)
        st.caption(f"📍 **{ciu}** {f'· {bar}' if bar else ''} · 🏷️ **{mod}**")
        if prom:
            st.success(f"⭐ **{prom}/5.0** ({cnt_r} opinión{'es' if cnt_r != 1 else ''} de familias)")

    with c2:
        st.markdown(f"### {nom}")
        if str(h.get("Destacado", "")).upper() == "SI":
            st.markdown("⭐ **Hogar Destacado y Verificado en Geriatría OS**")
        st.markdown(f"#### :teal[{_rango_tarifa_txt(h)}]")
        st.write(f"**Cupos disponibles:** {'🟢 ' + str(cup) + ' cupos' if cup > 0 else '🟡 Consultar disponibilidad'}")
        if h.get("Descripcion"):
            st.write(h["Descripcion"])
        wa_num = str(h.get("WhatsApp") or h.get("Telefono") or "").strip()
        if wa_num:
            wa_url = NT.wa_link(wa_num, f"Hola, vi {nom} en el Directorio de Geriatría OS y quiero agendar una visita o recibir información.")
            st.link_button("💬 Escribir directo por WhatsApp", wa_url, type="primary", use_container_width=True)

    st.divider()
    t_inf, t_vis, t_op = st.tabs(["🩺 Servicios y Admisiones", "📅 Agendar Visita Gratis", "⭐ Calificaciones y Opiniones"])

    with t_inf:
        ia, ib = st.columns(2)
        with ia:
            st.markdown("**Servicios incluidos**")
            servs = [x.strip() for x in str(h.get("Servicios", "")).split(",") if x.strip()]
            if servs:
                for s_item in servs:
                    st.write(f"✅ {s_item}")
            else:
                st.write("Enfermería 24h, alimentación balanceada y acompañamiento diario.")
            if h.get("Certificaciones"):
                st.markdown("**Certificaciones**")
                st.info(h["Certificaciones"])
        with ib:
            st.markdown("**Condiciones médicas que atienden**")
            conds = [x.strip() for x in str(h.get("Condiciones", "")).split(",") if x.strip()]
            if conds:
                for c_item in conds:
                    st.write(f"🩺 {c_item}")
            else:
                st.write("Adulto mayor autónomo, asistencia parcial y cuidados crónicos.")
            st.markdown("**Requisitos habituales de ingreso**")
            st.caption(h.get("Requisitos") or "Documento de identidad, resumen de historia clínica, fórmulas médicas vigentes y carné de EPS.")

    with t_vis:
        with st.form(f"vis_{cod}", clear_on_submit=True):
            va, vb = st.columns(2)
            sol_nom = va.text_input("Tu nombre completo *")
            sol_wa = vb.text_input("Tu WhatsApp *", placeholder="311 000 0000")
            vc, vd = st.columns(2)
            sol_mail = vc.text_input("Correo electrónico (opcional)")
            sol_fec = vd.date_input("Fecha preferida para visitar")
            sol_nota = st.text_area("Cuéntanos sobre tu familiar (edad, condición, urgencia)", height=80)
            if st.form_submit_button("📅 SOLICITAR VISITA SIN COSTO", type="primary", use_container_width=True):
                if not sol_nom.strip() or not NT.solo_digitos(sol_wa):
                    st.error("Ingresa tu nombre y número de WhatsApp.")
                else:
                    N.agregar("solicitudes_visita", {
                        "ID": N.nueva_id("VIS"),
                        "Codigo_Hogar": cod,
                        "Nombre_Hogar": nom,
                        "Solicitante": sol_nom.strip(),
                        "WhatsApp": NT.solo_digitos(sol_wa),
                        "Correo": sol_mail.strip().lower(),
                        "Ciudad": ciu,
                        "Presupuesto": _rango_tarifa_txt(h),
                        "Condicion_Adulto": sol_nota.strip()[:300],
                        "Fecha_Preferida": sol_fec.isoformat(),
                        "Notas": "Solicitud desde ficha de hogar",
                        "Estado": "Pendiente",
                        "Fecha_Hora": N.fmt_fh(),
                    })
                    N.log_control("DIRECTORIO", "SOLICITUD_VISITA", f"{cod} · {sol_nom.strip()}")
                    st.success("✅ ¡Visita solicitada! Un asesor y el hogar se pondrán en contacto contigo muy pronto.")

    with t_op:
        sub_r = df_res[df_res["Codigo_Hogar"].astype(str) == cod] if (not df_res.empty and "Codigo_Hogar" in df_res.columns) else pd.DataFrame()
        if sub_r.empty:
            st.info("Este hogar aún no tiene opiniones publicadas. ¡Sé el primero en calificarlo!")
        else:
            for rv in sub_r.iloc[::-1].head(8).to_dict("records"):
                stars = "⭐" * max(1, min(5, int(N._num(rv.get("Calificacion", 5)))))
                st.markdown(
                    f"<div class='dir-step' style='margin-bottom:8px'><b>{escape(str(rv.get('Autor', 'Familiar')))}</b> "
                    f"<span style='color:#4B5B77;font-size:.8rem'>({escape(str(rv.get('Parentesco', 'Familiar')))})</span> · {stars}"
                    f"<br>{escape(str(rv.get('Comentario', '')))}</div>",
                    unsafe_allow_html=True,
                )
        with st.form(f"res_{cod}", clear_on_submit=True):
            ra, rb, rc = st.columns([1.4, 1, 1])
            r_aut = ra.text_input("Tu nombre")
            r_par = rb.text_input("Parentesco", placeholder="Hija, Nieto...")
            r_cal = rc.select_slider("Calificación", options=[1, 2, 3, 4, 5], value=5)
            r_com = st.text_area("Tu experiencia o comentario tras visitar el hogar", height=70)
            if st.form_submit_button("Publicar calificación", use_container_width=True):
                if not r_aut.strip() or not r_com.strip():
                    st.error("Escribe tu nombre y comentario.")
                else:
                    N.agregar("resenas_hogares", {
                        "ID": N.nueva_id("RV"),
                        "Codigo_Hogar": cod,
                        "Autor": r_aut.strip()[:60],
                        "Parentesco": r_par.strip()[:40] or "Familiar",
                        "Calificacion": r_cal,
                        "Comentario": r_com.strip()[:400],
                        "Fecha_Hora": N.fmt_fh(),
                    })
                    st.success("✅ ¡Gracias por tu opinión!")
                    st.rerun()


def render_directorio_publico():
    _inyectar_tema_directorio()
    cfg = U.cfg()
    N.conectar(cfg)

    st.markdown(
        "<div class='dir-hero'>"
        "<div style='font-size:.82rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;opacity:.9'>🏡 Red Verificada · Geriatría OS</div>"
        "<h1>Encuentra el Hogar Geriátrico Ideal para tu Ser Querido</h1>"
        "<p>Compara hogares por ciudad, barrio, presupuesto y cuidados clínicos. Agenda visitas gratis y recibe asesoría sin compromiso.</p>"
        "</div>",
        unsafe_allow_html=True,
    )

    t_busq, t_sim, t_asesor, t_guia = st.tabs([
        "🔍 Explorar Hogares",
        "🧮 Simulador de Tarifas",
        "🤝 Buscamos por ti (Gratis)",
        "📘 Guía y Cómo Funciona",
    ])

    df = N.leer("directorio_hogares")
    df_act = df[df["Activo"].str.upper() != "NO"] if not df.empty else df
    df_res = N.leer("resenas_hogares")

    with t_busq:
        if df_act.empty:
            st.info("Pronto publicaremos hogares verificados en el directorio. Mientras tanto, usa la pestaña **🤝 Buscamos por ti** para recibir recomendaciones personalizadas.")
        else:
            with st.container(border=True):
                f1, f2, f3, f4 = st.columns(4)
                ciudades = ["Todas"] + sorted({str(x).strip() for x in df_act["Ciudad"].tolist() if str(x).strip()})
                ciudad_sel = f1.selectbox("📍 Ciudad", ciudades, key="dp_ciu")
                sub_ciu = df_act if ciudad_sel == "Todas" else df_act[df_act["Ciudad"].str.lower() == ciudad_sel.lower()]
                barrios = ["Todos"] + sorted({str(x).strip() for x in sub_ciu["Barrio"].tolist() if str(x).strip()})
                barrio_sel = f2.selectbox("🏘️ Zona / Barrio", barrios, key="dp_bar")
                modalidad_sel = f3.selectbox("🛏️ Modalidad", ["Todas", "Residencia permanente", "Centro Día", "Vivienda asistida", "Post-operatorio"], key="dp_mod")
                rango_sel = f4.selectbox("💰 Rango mensual", [
                    "Todos los precios",
                    "Menor a $1.500.000",
                    "$1.500.000 - $2.500.000",
                    "$2.500.000 - $4.500.000",
                    "Más de $4.500.000",
                ], key="dp_rng")

                f5, f6 = st.columns([2.5, 1])
                todos_serv = sorted({s.strip() for fila in df_act["Servicios"].tolist() for s in str(fila).split(",") if s.strip()})
                serv_sel = f5.multiselect("🩺 Servicios o cuidados que necesitas", todos_serv, key="dp_srv")
                solo_cupos = f6.checkbox("Solo con cupos disponibles", value=False, key="dp_cup")

            presup_max = None
            presup_min = 0.0
            if rango_sel == "Menor a $1.500.000":
                presup_max = 1_500_000
            elif rango_sel == "$1.500.000 - $2.500.000":
                presup_min, presup_max = 1_500_000, 2_500_000
            elif rango_sel == "$2.500.000 - $4.500.000":
                presup_min, presup_max = 2_500_000, 4_500_000
            elif rango_sel == "Más de $4.500.000":
                presup_min = 4_500_000

            lista = X.recomendar_hogares("" if ciudad_sel == "Todas" else ciudad_sel, presup_max, tuple(serv_sel), top=60)
            if barrio_sel != "Todos":
                lista = [h for h in lista if str(h.get("Barrio", "")).strip().lower() == barrio_sel.lower()]
            if modalidad_sel != "Todas":
                lista = [h for h in lista if modalidad_sel.lower() in str(h.get("Modalidad", "Residencia permanente")).lower()]
            if presup_min > 0:
                lista = [h for h in lista if N._num(h.get("Tarifa_Hasta") or h.get("Tarifa_Desde")) >= presup_min]
            if solo_cupos:
                lista = [h for h in lista if int(N._num(h.get("Cupos", 0))) > 0]

            st.markdown(f"**{len(lista)} hogar{'es' if len(lista) != 1 else ''} recomendado{'s' if len(lista) != 1 else ''}** ordenados por afinidad, calificación y cumplimiento.")
            if not lista:
                st.warning("No encontramos hogares exactos con esa combinación de filtros. Amplía el rango o pídenos ayuda en **🤝 Buscamos por ti**.")
            else:
                cols = st.columns(3)
                for idx, h_it in enumerate(lista):
                    with cols[idx % 3]:
                        foto = str(h_it.get("Foto_URL", "")).strip()
                        img_tag = f"<img src='{escape(foto)}' alt='Hogar'/>" if foto.startswith("http") else "<span style='font-size:3.2rem'>🏡</span>"
                        b_dest = "<span class='dir-badge-r'>⭐ Destacado</span>" if str(h_it.get("Destacado", "")).upper() == "SI" else ""
                        cup = int(N._num(h_it.get("Cupos", 0)))
                        prom, cnt_r = _calificacion_hogar(h_it.get("Codigo", ""), df_res)
                        rating_txt = f" · ⭐ {prom} ({cnt_r})" if prom else ""
                        tags = "".join(f"<span class='dir-tag'>{escape(s.strip())}</span>" for s in str(h_it.get("Servicios", "")).split(",")[:3] if s.strip())
                        st.markdown(
                            f"<div class='dir-card'>"
                            f"<div class='dir-img'>{img_tag}<span class='dir-badge-l'>📍 {escape(str(h_it.get('Ciudad', '')))}</span>{b_dest}</div>"
                            f"<div class='dir-body'>"
                            f"<div class='dir-title'>{escape(str(h_it.get('Nombre', '')))}</div>"
                            f"<div class='dir-loc'>{escape(str(h_it.get('Barrio', '') or 'Sede verificada'))} · {'🟢 ' + str(cup) + ' cupos' if cup > 0 else '🟡 Consultar cupos'}{rating_txt}</div>"
                            f"<div class='dir-price'>{escape(_rango_tarifa_txt(h_it))}</div>"
                            f"<div class='dir-tags'>{tags}</div>"
                            f"</div></div>",
                            unsafe_allow_html=True,
                        )
                        if st.button("🔍 Ver ficha y agendar visita", key=f"dp_ver_{h_it['Codigo']}_{idx}", type="primary", use_container_width=True):
                            _modal_hogar(h_it, df_res)

    with t_sim:
        st.markdown("#### 🧮 Simulador de Tarifa Mensual Estimada")
        st.caption("Estima cuánto cuesta un hogar geriátrico en Colombia según las necesidades de tu ser querido.")
        s1, s2, s3 = st.columns(3)
        sim_mod = s1.selectbox("Tipo de estadía", ["Habitación compartida", "Habitación privada", "Suite / Especial", "Centro Día (sin hospedaje)"])
        sim_dep = s2.selectbox("Nivel de cuidado requerido", ["Autónomo", "Asistencia parcial", "Dependencia total / Enfermería 24h", "Alzheimer / Demencia / Paliativos"])
        sim_ext = s3.multiselect("Servicios adicionales", ["Fisioterapia personalizada", "Dieta clínica especial", "Pañales e insumos incluidos", "Acompañamiento médico frecuente"])

        base = {"Habitación compartida": 1_850_000, "Habitación privada": 2_850_000, "Suite / Especial": 4_200_000, "Centro Día (sin hospedaje)": 950_000}[sim_mod]
        mult = {"Autónomo": 1.0, "Asistencia parcial": 1.18, "Dependencia total / Enfermería 24h": 1.38, "Alzheimer / Demencia / Paliativos": 1.45}[sim_dep]
        extra = 220_000 * len(sim_ext)
        est_min = round((base * mult + extra) * 0.9, -4)
        est_max = round((base * mult + extra) * 1.15, -4)
        st.success(f"💰 **Rango estimado mensual:** entre **{N.cop(est_min)}** y **{N.cop(est_max)} / mes**")
        if not df_act.empty:
            compat = X.recomendar_hogares("", est_max, (), top=3)
            if compat:
                st.markdown("**Hogares compatibles con este presupuesto:**")
                for h_c in compat:
                    st.write(f"🏡 **{h_c['Nombre']}** ({h_c['Ciudad']} · {h_c['Barrio']}) — {_rango_tarifa_txt(h_c)}")

    with t_asesor:
        st.markdown("#### 🤝 Buscamos por ti · Asesoría Personalizada Gratis")
        st.info("Cuéntanos qué necesita tu familiar y te conectaremos únicamente con los hogares verificados que se ajustan a su condición médica y tu presupuesto.")
        with st.form("dp_buscamos_form", clear_on_submit=True):
            a1, a2 = st.columns(2)
            as_nom = a1.text_input("Tu nombre completo *")
            as_wa = a2.text_input("Tu WhatsApp *", placeholder="311 000 0000")
            a3, a4 = st.columns(2)
            as_ciu = a3.text_input("Ciudad / Zona preferida *", value="Bogotá")
            as_pre = a4.selectbox("Presupuesto mensual aproximado", ["Menor a $1.500.000", "$1.500.000 - $2.500.000", "$2.500.000 - $4.500.000", "Más de $4.500.000"])
            as_con = st.text_area("Condición de salud, edad y necesidades del adulto mayor *", height=95)
            if st.form_submit_button("📩 RECIBIR RECOMENDACIONES GRATIS", type="primary", use_container_width=True):
                if not as_nom.strip() or not NT.solo_digitos(as_wa) or not as_con.strip():
                    st.error("Completa nombre, WhatsApp y necesidades del adulto mayor.")
                else:
                    N.agregar("solicitudes_visita", {
                        "ID": N.nueva_id("BUS"),
                        "Codigo_Hogar": "ASESORIA",
                        "Nombre_Hogar": "Buscamos por ti",
                        "Solicitante": as_nom.strip(),
                        "WhatsApp": NT.solo_digitos(as_wa),
                        "Correo": "",
                        "Ciudad": as_ciu.strip(),
                        "Presupuesto": as_pre,
                        "Condicion_Adulto": as_con.strip()[:400],
                        "Fecha_Preferida": N.hoy().isoformat(),
                        "Notas": "Asesoría personalizada gratuita",
                        "Estado": "Pendiente",
                        "Fecha_Hora": N.fmt_fh(),
                    })
                    N.log_control("DIRECTORIO", "BUSCAMOS_POR_TI", f"{as_ciu.strip()} · {as_nom.strip()}")
                    st.success("✅ ¡Solicitud recibida! Un asesor de Geriatría OS te contactará por WhatsApp con las mejores opciones.")

    with t_guia:
        st.markdown("#### 🧭 ¿Cómo funciona la búsqueda con Geriatría OS?")
        g1, g2, g3, g4 = st.columns(4)
        for col, num, tit, txt in [
            (g1, "1️⃣", "Elige preferencias", "Filtra por ciudad, barrio, modalidad y rango de tarifa."),
            (g2, "2️⃣", "Valida cuidados", "Revisa si atienden condiciones crónicas, terapias y requisitos."),
            (g3, "3️⃣", "Agenda tu visita", "Solicita una visita sin costo o escribe directo por WhatsApp."),
            (g4, "4️⃣", "Califica el hogar", "Comparte tu opinión después de visitar para ayudar a otras familias."),
        ]:
            col.markdown(f"<div class='dir-step'><div style='font-size:1.4rem'>{num}</div><b>{tit}</b><br><span style='font-size:.85rem;color:#4B5B77'>{txt}</span></div>", unsafe_allow_html=True)
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
        with st.expander("📋 ¿Qué condiciones mínimas debe cumplir un hogar geriátrico en Colombia?"):
            st.write("Acompañamiento de enfermería 24/7, registro diario de signos vitales y kárdex de medicamentos, plan nutricional avalado, concepto sanitario vigente de Secretaría de Salud y protocolo de urgencias médicas.")
        with st.expander("📄 ¿Qué documentos piden normalmente al momento del ingreso?"):
            st.write("Cédula del residente y del acudiente, resumen de historia clínica o epicrisis reciente, fórmulas médicas vigentes, carné de EPS y autorización de tratamiento de datos.")

    try:
        import chatbot as CB
        CB.widget_flotante("Directorio de Hogares Geriátricos")
    except Exception:
        pass


if __name__ == "__main__":
    try:
        render_directorio_publico()
    except Exception as _ex:
        if type(_ex).__name__ in ("RerunException", "StopException"):
            raise
        import uuid, traceback
        _cd = f"ERR-DIR-{uuid.uuid4().hex[:6].upper()}"
        print(f"[{_cd}] {traceback.format_exc()}")
        st.warning(f"⚠️ Tuvimos un inconveniente temporal en el Directorio. Código: **{_cd}**")
