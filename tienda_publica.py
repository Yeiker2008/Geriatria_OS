# -*- coding: utf-8 -*-
# tienda_publica.py - VitalMarket by Geriatria OS (Cuenta unificada, Bancos por region y UI estilo Mi Claro/GitHub).
from html import escape
import pandas as pd
import streamlit as st

import marketplace_pro as MP
import nucleo as N
import nucleo_extra as X
import ui as U


def _inyectar_tema_vitalmarket():
    LT, GT = chr(60), chr(62)
    css = """

    html, body, .stApp { background: radial-gradient(circle at top left, #FFF1F2 0%, #F8FAFC 45%, #F1F5F9 100%) !important; font-family: 'Inter', sans-serif !important; color: #0F172A !important; }
    header[data-testid="stHeader"] { background: transparent !important; }
    div[data-testid="InputInstructions"] { display: none !important; }
    .block-container { padding-top: 1rem !important; max-width: 1140px !important; }
    .vm-brand { font-family: 'Plus Jakarta Sans', sans-serif !important; font-size: 1.55rem; font-weight: 800; background: linear-gradient(135deg, #E11D48 0%, #F97316 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; letter-spacing: -0.03em; line-height: 1.2; }

    /* Botones tipo moneda / pildora 3D con efecto tactil al seleccionar */
    div[data-testid="stSegmentedControl"] { background: rgba(255,255,255,0.75) !important; backdrop-filter: blur(10px) !important; padding: 6px !important; border-radius: 999px !important; border: 1px solid #E2E8F0 !important; box-shadow: inset 0 2px 4px rgba(15,23,42,0.04) !important; }
    div[data-testid="stSegmentedControl"] button { border-radius: 999px !important; font-weight: 700 !important; font-size: 0.83rem !important; border: none !important; padding: 7px 16px !important; color: #475569 !important; transition: all 0.22s cubic-bezier(0.34, 1.56, 0.64, 1) !important; }
    div[data-testid="stSegmentedControl"] button:hover { transform: translateY(-2px) !important; color: #0F172A !important; }
    div[data-testid="stSegmentedControl"] button[aria-selected="true"] {
        background: linear-gradient(145deg, #FFFFFF 0%, #F8FAFC 100%) !important;
        color: #E11D48 !important;
        transform: translateY(-2px) scale(1.03) !important;
        box-shadow: 0 6px 14px rgba(225, 29, 72, 0.18), 0 2px 0 #CBD5E1 !important;
    }

    .stButton > button { border-radius: 999px !important; font-weight: 700 !important; font-size: 0.84rem !important; border: 1px solid #E2E8F0 !important; background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%) !important; color: #0F172A !important; box-shadow: 0 3px 0 #CBD5E1, 0 6px 12px rgba(15,23,42,0.05) !important; transition: all 0.18s cubic-bezier(0.34, 1.56, 0.64, 1) !important; }
    .stButton > button:hover { transform: translateY(-2px) !important; box-shadow: 0 5px 0 #CBD5E1, 0 10px 18px rgba(15,23,42,0.08) !important; }
    .stButton > button:active { transform: translateY(2px) !important; box-shadow: 0 1px 0 #CBD5E1 !important; }
    .stButton > button[kind="primary"] { background: linear-gradient(145deg, #FF385C 0%, #E11D48 100%) !important; color: #FFFFFF !important; border: none !important; box-shadow: 0 4px 0 #9F1239, 0 8px 18px rgba(225, 29, 72, 0.28) !important; }
    .stButton > button[kind="primary"]:hover { transform: translateY(-2px) !important; box-shadow: 0 6px 0 #9F1239, 0 12px 24px rgba(225, 29, 72, 0.36) !important; }

    /* Tarjeta estilo Google Sign-In con animacion de entrada */
    @keyframes vmFadeUp { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: translateY(0); } }
    .vm-auth-head { text-align: center; padding: 14px 10px 6px; animation: vmFadeUp 0.35s ease; }
    .vm-auth-badge { display: inline-flex; align-items: center; justify-content: center; width: 48px; height: 48px; border-radius: 16px; background: linear-gradient(135deg, #FF385C 0%, #F97316 100%); color: #FFF; font-size: 1.5rem; font-weight: 800; box-shadow: 0 8px 20px rgba(225, 29, 72, 0.25); margin-bottom: 8px; }
    .vm-auth-title { font-family: 'Plus Jakarta Sans', sans-serif !important; font-size: 1.35rem; font-weight: 800; color: #0F172A; }
    .vm-auth-sub { font-size: 0.84rem; color: #64748B; margin-top: 2px; }

    .vm-card { background: #FFFFFF; border-radius: 20px; overflow: hidden; border: 1px solid #E2E8F0; box-shadow: 0 6px 18px rgba(15, 23, 42, 0.05); transition: all 0.22s ease; cursor: pointer; }
    .vm-card:hover { transform: translateY(-4px); box-shadow: 0 16px 30px rgba(15, 23, 42, 0.1); border-color: #FDA4AF; }
    .vm-img { width: 100%; height: 185px; background: #F1F5F9; overflow: hidden; display: flex; align-items: center; justify-content: center; }
    .vm-img img { width: 100%; height: 100%; object-fit: cover; }
    .vm-body { padding: 12px 14px 14px; }
    .vm-loc { font-size: 0.73rem; color: #64748B; font-weight: 500; }
    .vm-verif { background: #ECFDF5; color: #059669; font-size: 0.68rem; font-weight: 700; padding: 2px 8px; border-radius: 999px; }
    .vm-title { font-family: 'Plus Jakarta Sans', sans-serif !important; font-size: 0.98rem; font-weight: 700; color: #0F172A; margin: 5px 0 3px; }
    .vm-price { font-family: 'Plus Jakarta Sans', sans-serif !important; font-size: 1.12rem; font-weight: 800; color: #E11D48; }
    .vm-cta { margin-top: 8px; font-size: 0.78rem; font-weight: 700; color: #E11D48; display: flex; align-items: center; justify-content: space-between; }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.vm-card) { position: relative !important; border: none !important; padding: 0 !important; background: transparent !important; box-shadow: none !important; }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.vm-card) div[data-testid="stButton"] { position: absolute !important; inset: 0 !important; z-index: 20 !important; margin: 0 !important; }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.vm-card) div[data-testid="stButton"] > button { width: 100% !important; height: 100% !important; opacity: 0 !important; border: none !important; background: transparent !important; cursor: pointer !important; }
    
    div[data-baseweb="button-group"] { background: #E2E8F0 !important; padding: 5px !important; border-radius: 999px !important; gap: 6px !important; box-shadow: inset 0 2px 5px rgba(15,23,42,0.08) !important; }
    div[data-baseweb="button-group"] button { border-radius: 999px !important; font-weight: 700 !important; font-size: 0.83rem !important; border: none !important; background: transparent !important; color: #475569 !important; padding: 7px 16px !important; transition: all 0.2s cubic-bezier(0.34, 1.56, 0.64, 1) !important; }
    div[data-baseweb="button-group"] button[aria-checked="true"], div[data-baseweb="button-group"] button[aria-selected="true"] {
        background: linear-gradient(180deg, #FFFFFF 0%, #F8FAFC 100%) !important;
        color: #E11D48 !important;
        transform: translateY(-2px) scale(1.04) !important;
        box-shadow: 0 4px 0 #CBD5E1, 0 8px 16px rgba(225, 29, 72, 0.2) !important;
    }
    .vm-card { background: #FFFFFF; border-radius: 22px; overflow: hidden; border: 1px solid #E2E8F0; box-shadow: 0 8px 24px rgba(15, 23, 42, 0.06); transition: all 0.25s cubic-bezier(0.34, 1.56, 0.64, 1); cursor: pointer; }
    .vm-card:hover { transform: translateY(-6px); box-shadow: 0 20px 36px rgba(15, 23, 42, 0.12); border-color: #FDA4AF; }
    .vm-img { position: relative; width: 100%; height: 205px; background: linear-gradient(135deg, #F8FAFC 0%, #F1F5F9 100%); overflow: hidden; display: flex; align-items: center; justify-content: center; }
    .vm-img img { width: 100%; height: 100%; object-fit: cover; transition: transform 0.35s ease; }
    .vm-card:hover .vm-img img { transform: scale(1.05); }
    .vm-badge-top { position: absolute; top: 10px; left: 10px; background: rgba(255,255,255,0.92); backdrop-filter: blur(6px); padding: 4px 10px; border-radius: 999px; font-size: 0.7rem; font-weight: 700; color: #0F172A; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
    .vm-badge-verif { position: absolute; top: 10px; right: 10px; background: #ECFDF5; color: #059669; padding: 4px 9px; border-radius: 999px; font-size: 0.68rem; font-weight: 800; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }
    .vm-body { padding: 14px 16px 16px; }
    .vm-title { font-family: 'Plus Jakarta Sans', sans-serif !important; font-size: 1.04rem; font-weight: 800; color: #0F172A; margin: 0 0 6px; line-height: 1.25; }
    .vm-price-row { display: flex; align-items: center; justify-content: space-between; margin-top: 8px; padding-top: 10px; border-top: 1px solid #F1F5F9; }
    .vm-price { font-family: 'Plus Jakarta Sans', sans-serif !important; font-size: 1.18rem; font-weight: 800; color: #E11D48; }
    .vm-pill-buy { background: linear-gradient(135deg, #FF385C 0%, #E11D48 100%); color: #FFFFFF; font-size: 0.76rem; font-weight: 700; padding: 6px 12px; border-radius: 999px; box-shadow: 0 3px 0 #9F1239; }

    
    .vm-bar-scroll { display: flex; flex-direction: row; flex-wrap: nowrap; overflow-x: auto; gap: 8px; padding: 4px 2px 10px; scrollbar-width: none; -webkit-overflow-scrolling: touch; }
    .vm-bar-scroll::-webkit-scrollbar { display: none; }
    .vm-coin { display: inline-flex; align-items: center; gap: 6px; padding: 8px 15px; border-radius: 999px; font-weight: 700; font-size: 0.82rem; white-space: nowrap; text-decoration: none !important; color: #334155 !important; background: linear-gradient(180deg, #FFFFFF 0%, #F1F5F9 100%); border: 1px solid #CBD5E1; box-shadow: 0 3px 0 #CBD5E1, 0 5px 10px rgba(15,23,42,0.06); transition: all 0.18s cubic-bezier(0.34, 1.56, 0.64, 1); }
    .vm-coin:hover { transform: translateY(-2px); color: #0F172A !important; }
    .vm-coin.act { background: linear-gradient(145deg, #FF385C 0%, #E11D48 100%) !important; color: #FFFFFF !important; border-color: #BE123C !important; box-shadow: 0 4px 0 #9F1239, 0 8px 18px rgba(225, 29, 72, 0.3) !important; transform: translateY(-2px); }
    .vm-cat-pill { display: inline-flex; align-items: center; gap: 5px; padding: 6px 13px; border-radius: 999px; font-weight: 600; font-size: 0.79rem; white-space: nowrap; text-decoration: none !important; color: #475569 !important; background: #FFFFFF; border: 1px solid #E2E8F0; box-shadow: 0 2px 0 #E2E8F0; transition: all 0.16s ease; }
    .vm-cat-pill.act { background: #0F172A !important; color: #FFFFFF !important; border-color: #0F172A !important; box-shadow: 0 3px 0 #334155 !important; }

    .vm-cmt { background: #F1F5F9; border-radius: 12px; padding: 8px 12px; margin-bottom: 6px; font-size: 0.85rem; }
    .vm-user-pill { display: inline-flex; align-items: center; gap: 7px; background: #FFFFFF; border: 1px solid #E2E8F0; padding: 5px 12px 5px 6px; border-radius: 999px; font-weight: 700; font-size: 0.8rem; box-shadow: 0 3px 10px rgba(15,23,42,0.06); }
    .vm-avatar { width: 24px; height: 24px; border-radius: 50%; object-fit: cover; background: #E11D48; color: #FFF; display: inline-flex; align-items: center; justify-content: center; font-size: 0.72rem; font-weight: 800; }
    @media (max-width: 768px) { .block-container { padding: 0.7rem 0.65rem 4rem !important; } .vm-img { height: 165px !important; } }
    """
    st.markdown(f"{LT}style{GT}{css}{LT}/style{GT}", unsafe_allow_html=True)


@st.dialog("Publicación · VitalMarket", width="large")
def _modal_producto(p, es_verif):
    LT, GT = chr(60), chr(62)
    pid = p["ID"]
    usr = st.session_state.get("vendedor_auth")
    c_img, c_info = st.columns([1.15, 1])
    with c_img:
        raw_img = MP.obtener_bytes_drive(p.get("Foto_URL", ""))
        if raw_img:
            st.image(raw_img, use_container_width=True)
        else:
            st.markdown(f"{LT}div style='height:230px;background:#F4F4F5;border-radius:18px;display:flex;align-items:center;justify-content:center;font-size:4rem;'{GT}🩺{LT}/div{GT}", unsafe_allow_html=True)
        ubic = f"{p.get('Ciudad', '')}, {p.get('Pais', 'Colombia')}".strip(", ")
        st.caption(f"📍 **Ubicación:** {ubic} · **Tienda:** {p.get('Vendedor', '')} ({'✅ Verificado' if es_verif else '⭐ Nuevo'})")

    with c_info:
        st.markdown(f"### {p['Nombre']}")
        precio = MP.formatear_precio_pais(N._num(p.get("Precio", 0)), p.get("Pais", "Colombia"))
        envio = N._num(p.get("Costo_Envio", 0)) if str(p.get("Cobra_Envio", "")).upper() == "SI" else 0
        st.markdown(f"## :red[{precio}]")
        mod_txt = f" · 🕒 **Disponibilidad:** {p.get('Modalidad')}" if p.get("Modalidad") else ""
        st.caption(f"Stock: **{int(N._num(p.get('Stock', 1)))} uds** · " + (f"Envío: {MP.formatear_precio_pais(envio, p.get('Pais', 'Colombia'))}" if envio else "Envío incluido / coordinado") + mod_txt)
        st.write(p.get("Descripcion", "Producto certificado con compra protegida."))

        if not usr:
            st.info("🔐 Para comprar con protección en custodia, inicia sesión o crea tu cuenta gratis.")
            if st.button("👤 Iniciar sesión / Crear cuenta para comprar", type="primary", use_container_width=True, key=f"go_auth_{pid}"):
                st.session_state["vm_modo"] = "cuenta"
                st.rerun()
        else:
            st.markdown(f"##### 🛡️ Comprar como **{usr.get('Titular', usr.get('Nombre_Tienda', ''))}**")
            g_b1, g_b2, g_b3 = st.columns(3)
            pais_c = g_b1.selectbox("País de entrega", MP.paises_catalogo(), index=MP.paises_catalogo().index(usr.get("Pais", "Colombia")) if usr.get("Pais") in MP.GEOGRAFIA_MONEDA else 0, key=f"bp_{pid}")
            regs_b = MP.regiones_mundo(pais_c)
            dep_c = g_b2.selectbox("Estado / Departamento", list(regs_b.keys()), key=f"bd_{pid}")
            mun_c = g_b3.selectbox("Ciudad / Municipio", regs_b[dep_c], key=f"bm_{pid}")
            ciu_c = f"{mun_c} ({dep_c})"
            with st.form(f"modal_buy_{pid}", clear_on_submit=True):
                cant = st.number_input("Cantidad", min_value=1, max_value=max(1, int(N._num(p.get("Stock", 1)))), step=1)
                _eh_m = st.session_state.get("vm_entrega_hogar") or {}
                _def_dir = f"{_eh_m.get('dir', '')} · Hogar {_eh_m.get('hogar', '')} (Residente: {_eh_m.get('res', '')})".strip(" ·") if _eh_m else ""
                dire_c = st.text_input("Dirección exacta de entrega", value=_def_dir)
                cod_ref_c = st.text_input("Código de referido / descuento (opcional)", placeholder="Ej: REF-XXXXXX")
                if st.form_submit_button("GENERAR ORDEN PROTEGIDA", type="primary", use_container_width=True):
                    if not (ciu_c.strip() and dire_c.strip()):
                        st.error("Completa ciudad y dirección de entrega.")
                    else:
                        _ok_ord = False
                        try:
                            nom_c = f"{usr.get('Titular', '')} ({usr.get('Correo', '')})"
                            oid, tot, _, _ = MP.crear_orden_custodia(pid, nom_c, usr.get("WhatsApp", ""), pais_c, ciu_c, dire_c, cant, codigo_ref=cod_ref_c)
                            st.session_state["orden_creada_mk"] = {"id": oid, "total": tot, "producto": p["Nombre"], "pais": p.get("Pais", "Colombia")}
                            _ok_ord = True
                        except Exception as ex:
                            st.error(str(ex))
                        if _ok_ord:
                            st.rerun()

    st.divider()
    st.markdown("##### 💬 Preguntas y comentarios")
    with st.form(f"modal_cmt_{pid}", clear_on_submit=True):
        ca, cb = st.columns([1, 2.5])
        c_aut = ca.text_input("Tu nombre", value=usr.get("Titular", "") if usr else "")
        c_txt = cb.text_input("Haz una pregunta sobre esta publicación...")
        if st.form_submit_button("Comentar") and c_aut.strip() and c_txt.strip():
            try:
                MP.agregar_comentario_producto(pid, c_aut, c_txt)
                st.success("✅ Comentario publicado.")
            except Exception as ex:
                st.error(str(ex))
    for cm in MP.obtener_comentarios_producto(pid)[:8]:
        st.markdown(f"{LT}div class='vm-cmt'{GT}{LT}b{GT}{escape(cm['Autor'])}{LT}/b{GT} · {LT}span style='font-size:0.72rem;color:#71717A;'{GT}{escape(cm['Fecha_Hora'])}{LT}/span{GT}{LT}br{GT}{escape(cm['Comentario'])}{LT}/div{GT}", unsafe_allow_html=True)


def _pintar_card_vm(item, verif, prefijo):
    LT, GT = chr(60), chr(62)
    uri = MP.obtener_data_uri_drive(item.get("Foto_URL", ""))
    img_h = f"{LT}img src='{uri}'{GT}" if uri.startswith("data:") else f"{LT}span style='font-size:3.2rem;'{GT}🩺{LT}/span{GT}"
    badge_v = f"{LT}span class='vm-badge-verif'{GT}✅ Verificado{LT}/span{GT}" if verif else ""
    pais_i = item.get("Pais", "Colombia")
    ubi = escape(f"{item.get('Ciudad', '')}, {pais_i}".strip(", "))
    precio = MP.formatear_precio_pais(N._num(item["Precio"]), pais_i)
    st.markdown(
        f"{LT}div class='vm-card' style='margin-bottom:8px;'{GT}"
        f"{LT}div class='vm-img'{GT}{img_h}{LT}span class='vm-badge-top'{GT}📍 {ubi}{LT}/span{GT}{badge_v}{LT}/div{GT}"
        f"{LT}div class='vm-body'{GT}"
        f"{LT}div class='vm-title'{GT}{escape(item['Nombre'])}{LT}/div{GT}"
        f"{LT}div style='font-size:0.78rem;color:#64748B;margin-bottom:6px;'{GT}🏪 {escape(item.get('Vendedor', 'VitalMarket'))}{LT}/div{GT}"
        f"{LT}div class='vm-price'{GT}{precio}{LT}/div{GT}"
        f"{LT}/div{GT}{LT}/div{GT}",
        unsafe_allow_html=True,
    )
    if st.button("🛍️ Ver y comprar", key=f"{prefijo}_{item['ID']}", type="primary", use_container_width=True):
        _modal_producto(item, verif)


def _render_vista_comprador():
    if "orden_creada_mk" in st.session_state:
        oc = st.session_state["orden_creada_mk"]
        tot_fmt = MP.formatear_precio_pais(oc["total"], oc.get("pais", "Colombia"))
        st.success(f"✅ Orden **{oc['id']}** creada por **{tot_fmt}**. Ve a **📦 Mis Compras** para subir tu comprobante.")
        if st.button("Ir a 📦 Mis Compras", type="primary"):
            st.session_state.pop("orden_creada_mk")
            st.session_state["vm_sec_act"] = "compras"
            st.query_params["sec"] = "compras"
            st.rerun()

    b1, b2 = st.columns([3.2, 1])
    q_busq = b1.text_input("Buscar", value=st.session_state.get("vm_q_val", ""), placeholder="🔍 Buscar en VitalMarket (pañales, silla, Ensure...)", label_visibility="collapsed", key="vm_q_in")
    st.session_state["vm_q_val"] = q_busq
    LT, GT = chr(60), chr(62)
    mundo = st.query_params.get("mundo", "productos")
    es_serv = (mundo == "servicios")
    m1, m2 = st.columns(2)
    if m1.button("🛒 Productos & Insumos", key="vm_m_prod", type="secondary" if es_serv else "primary", use_container_width=True):
        st.query_params["mundo"] = "productos"; st.query_params["cat"] = "Todas"; st.rerun()
    if m2.button("👩‍⚕️ Talento & Servicios", key="vm_m_serv", type="primary" if es_serv else "secondary", use_container_width=True):
        st.query_params["mundo"] = "servicios"; st.query_params["cat"] = "Todas"; st.rerun()
    cats_list = [("Todas", "✨ Todos"), ("Enfermería por Turno", "🩺 Enfermería"), ("Fisioterapia", "🤸 Fisioterapia"), ("Médico Geriatra", "👨‍⚕️ Médico"), ("Cuidador/a", "🤝 Cuidador/a"), ("Mantenimiento & Aseo", "🧹 Aseo/Mant.")] if es_serv else [("Todas", "✨ Para ti"), ("Pañales", "🩲 Pañales"), ("Movilidad", "🦽 Movilidad"), ("Salud", "🩺 Salud"), ("Aseo", "🧴 Aseo"), ("Alimentación", "🥗 Nutrición")]
    q_cat = st.query_params.get("cat", "Todas")
    if q_cat not in dict(cats_list):
        q_cat = "Todas"
    q_cat = st.session_state.setdefault("vm_cat_act", q_cat)
    if q_cat not in dict(cats_list):
        q_cat = "Todas"; st.session_state["vm_cat_act"] = "Todas"
    ccols = st.columns(len(cats_list))
    for cc, (k, lbl) in zip(ccols, cats_list):
        if cc.button(lbl, key=f"vm_c_{mundo}_{k}", type="primary" if q_cat == k else "secondary", use_container_width=True):
            st.session_state["vm_cat_act"] = k; st.rerun()

    with b2.popover("🎛️ Filtros", use_container_width=True):
        q_pais = st.selectbox("🌎 País", ["Todos"] + MP.paises_catalogo(), key="vm_pais")
        q_ubi = st.text_input("📍 Ciudad / Municipio", placeholder="Ej: Bogotá...", key="vm_ubi")

    pr = MP.leer_tabla_cache("productos")
    pr = pr[(pr["Activo"].str.upper() != "NO") & (pr["Stock"].map(N._num) > 0)] if not pr.empty else pr
    vdf = MP.leer_tabla_cache("vendedores")
    vends_verif = set(vdf[vdf["Nivel_Verificacion"] == "Verificado"]["ID"].tolist()) if not vdf.empty and "Nivel_Verificacion" in vdf.columns else set()
    if pr.empty:
        st.info("Aún no hay productos publicados en VitalMarket.")
        return

    if "Tipo" not in pr.columns:
        pr["Tipo"] = "Producto"
    df_f = pr[pr["Tipo"].fillna("Producto").eq("Servicio" if es_serv else "Producto")].copy()
    if q_cat != "Todas":
        df_f = df_f[df_f["Categoria"] == q_cat]
    if q_busq.strip():
        b = q_busq.strip()
        df_f = df_f[df_f["Nombre"].str.contains(b, case=False, na=False) | df_f.get("Descripcion", df_f["Nombre"]).str.contains(b, case=False, na=False)]
    if q_pais != "Todos":
        df_f = df_f[df_f.get("Pais", pd.Series("Colombia", index=df_f.index)).str.lower() == q_pais.lower()]
    if q_ubi.strip():
        u = q_ubi.strip()
        df_f = df_f[df_f.get("Ciudad", df_f["Nombre"]).str.contains(u, case=False, na=False)]

    if df_f.empty:
        st.info("No hay publicaciones que coincidan con tu búsqueda.")
        return

    cols = st.columns(3)
    for idx, item in enumerate(df_f.to_dict("records")):
        with cols[idx % 3]:
            _pintar_card_vm(item, item.get("ID_Vendedor") in vends_verif, "tk")


def _render_mis_ordenes():
    import re as _re
    import seguridad as _SEG
    LT, GT = chr(60), chr(62)
    usr = st.session_state.get("vendedor_auth")
    st.markdown("#### 📦 Mis Compras y Seguimiento en Vivo")
    od = MP.leer_tabla_cache("ordenes")
    mis_od = od.iloc[0:0]
    mail_u = (usr.get("Correo", "") if usr else "").strip().lower()
    if usr and mail_u and not od.empty:
        mis_od = od[od["Comprador"].str.lower().str.contains(_re.escape(mail_u), regex=True, na=False)]
    if not mis_od.empty:
        st.caption(f"Tienes **{len(mis_od)}** compra(s) protegida(s) en tu cuenta:")
        etq_od = {r["ID"]: f"🛍️ Orden {r['ID']} · {r['Vendedor']} ({r['Estado_Pago']})" for r in mis_od.to_dict("records")}
        sel_o = st.selectbox("Elige el pedido que quieres revisar", list(etq_od.keys()), format_func=lambda x: etq_od.get(x, x))
    else:
        sel_o = st.text_input("Escribe el código de tu pedido (ej: OR-2026...)", key="vm_ord_q").strip().upper()

    if not sel_o:
        if not usr:
            st.info("👆 Inicia sesión arriba a la derecha para ver todos tus pedidos automáticamente.")
        return
    f = od[od["ID"].str.upper() == sel_o.upper()] if not od.empty else od
    if f.empty:
        st.error("No encontramos ningún pedido con ese código.")
        return

    o = next(iter(f.to_dict("records")))
    comp_str = str(o.get("Comprador", ""))
    es_dueno = bool(mail_u and _re.search(rf"(?:^|[\s(]){_re.escape(mail_u)}(?:$|[\s)])", comp_str.lower()))
    verificados = st.session_state.setdefault("_vm_ord_verif", set())
    if not es_dueno and o["ID"] not in verificados:
        st.info("🔒 Por protección de datos personales, confirma el **teléfono WhatsApp** o **correo** registrado en esta compra para consultar el pedido y descargar su factura.")
        with st.form(f"verif_ord_{o['ID']}"):
            dato_ver = st.text_input("Teléfono WhatsApp (mín. 7 dígitos) o correo del comprador")
            if st.form_submit_button("🔓 Validar y ver pedido", type="primary", use_container_width=True):
                try:
                    _SEG.verificar_limite_intentos(f"ord_chk_{o['ID']}", max_intentos=5, bloqueo_seg=300)
                except PermissionError as pe:
                    st.error(str(pe))
                    return
                val_in = dato_ver.strip().lower()
                dig_in = "".join(c for c in val_in if c.isdigit())
                m_wa = _re.search(r"WA:(\d+)", comp_str)
                wa_ord = m_wa.group(1) if m_wa else ""
                ok_mail = bool("@" in val_in and _re.search(rf"(?:^|[\s(]){_re.escape(val_in)}(?:$|[\s)])", comp_str.lower()))
                ok_tel = bool(len(dig_in) >= 7 and wa_ord and (dig_in == wa_ord or wa_ord.endswith(dig_in) or dig_in.endswith(wa_ord[-10:])))
                if ok_mail or ok_tel:
                    _SEG.limpiar_intentos(f"ord_chk_{o['ID']}")
                    verificados.add(o["ID"])
                    st.rerun()
                else:
                    _SEG.registrar_fallo(f"ord_chk_{o['ID']}", max_intentos=5, bloqueo_seg=300)
                    st.error("❌ El correo o teléfono no coincide con el titular de esta orden.")
        return
    tot_f = MP.formatear_precio_pais(N._num(o["Total"]), usr.get("Pais", "Colombia") if usr else "Colombia")
    ep, ee = str(o.get("Estado_Pago", "")), str(o.get("Estado_Envio", ""))

    # Barra visual de 4 pasos super clara
    paso = 1 if "Pendiente" in ep else (2 if "En verificacion" in ep or "custodia" in ep.lower() else 3)
    if "Despachado" in ee:
        paso = 3
    if "Entregado" in ee:
        paso = 4
    pasos_txt = ["1️⃣ Pedido creado", "2️⃣ Pago en custodia", "3️⃣ En camino", "4️⃣ Entregado"]
    pcols = st.columns(4)
    for ip, pt in enumerate(pasos_txt, start=1):
        bg = "#ECFDF5" if ip <= paso else "#F4F4F5"
        fg = "#059669" if ip <= paso else "#71717A"
        pcols[ip - 1].markdown(f"{LT}div style='background:{bg};color:{fg};border-radius:12px;padding:10px 6px;text-align:center;font-weight:800;font-size:0.78rem;'{GT}{pt}{LT}/div{GT}", unsafe_allow_html=True)

    with st.container(border=True):
        m1, m2, m3 = st.columns(3)
        m1.metric("💰 Total del pedido", tot_f)
        m2.metric("💳 Estado del pago", ep)
        m3.metric("🚚 Estado del envío", ee)
        st.caption(f"🏪 **Tienda:** {o['Vendedor']} · **Código:** `{o['ID']}` · **Fecha:** {o.get('Fecha_Hora', '')}")
        pr_k = MP.leer_tabla_cache("productos")
        p_nom_f = next(iter(pr_k[pr_k["ID"] == o.get("ID_Producto", "")]["Nombre"].tolist()), "Artículo VitalMarket") if not pr_k.empty else "Artículo VitalMarket"
        pdf_c = MP.generar_factura_cliente_pdf(o, p_nom_f, usr.get("Pais", "Colombia") if usr else "Colombia")
        st.download_button("📄 Descargar Factura Oficial de Compra (PDF)", data=pdf_c, file_name=f"Factura_Compra_{o['ID']}.pdf", mime="application/pdf", type="primary", key=f"pdf_comp_{o['ID']}")

    if o.get("Guia"):
        transp = str(o.get("Transportadora", "")).strip()
        url_tr = MP.TRANSPORTADORAS_RASTREO.get(transp, "")
        st.success(f"🚚 **¡Tu paquete ya va en camino!** Transportadora: **{transp}** · Número de guía: **`{o['Guia']}`**")
        if url_tr:
            st.link_button(f"🔎 Rastrear guía {o['Guia']} en {transp}", url_tr, type="primary", use_container_width=True)

    if ep == "Pendiente comprobante":
        pais_p = usr.get("Pais", "Colombia") if usr else "Colombia"
        bancos = MP.bancos_de_pais(pais_p)
        rec = MP.cuentas_recaudo()
        st.markdown(f"##### 🏦 Paso 1: Elige por cuál banco o billetera de **{pais_p}** vas a pagar")
        bcols = st.columns(len(bancos))
        b_sel = st.session_state.setdefault("vm_banco_pay", next(iter(bancos))["nombre"])
        for idx_b, b_it in enumerate(bancos):
            if bcols[idx_b].button(f"{b_it['icon']} {b_it['nombre']}", type="primary" if b_sel == b_it["nombre"] else "secondary", use_container_width=True, key=f"bpay_{idx_b}"):
                st.session_state["vm_banco_pay"] = b_it["nombre"]
                st.rerun()
        dato_dest = rec["colombia_nequi"] if b_sel in ("Nequi", "Daviplata") else (rec["colombia_banco"] if pais_p == "Colombia" else rec["internacional"])
        st.info(f"📲 Transfiere **{tot_f}** vía **{b_sel}** a nuestra cuenta oficial de custodia: **`{dato_dest}`**")

        with st.form("form_comp_detallado"):
            st.markdown("##### 🧾 Paso 2: Registra los datos de tu pago para verificarlo rápido")
            pa, pb = st.columns(2)
            tit_pago = pa.text_input("Nombre completo de quien hizo el pago", value=usr.get("Titular", "") if usr else "")
            cta_orig = pb.text_input("Número de celular o cuenta desde donde pagaste", placeholder="Ej: 311 377 5432")
            comp = st.file_uploader("Sube la foto o captura del comprobante de transferencia", type=["png", "jpg", "jpeg", "webp"])
            if st.form_submit_button("📤 ENVIAR COMPROBANTE A CUSTODIA", type="primary", use_container_width=True):
                if not (tit_pago.strip() and cta_orig.strip() and comp):
                    st.error("Completa el nombre del pagador, la cuenta de origen y adjunta la imagen del comprobante.")
                else:
                    import seguridad as _SEG
                    h_comp = _SEG.huella_archivo_sha256(comp)
                    od_chk = MP.leer_tabla_cache("ordenes")
                    dup_comp = (not od_chk.empty and "Comprobante_Hash" in od_chk.columns and
                                ((od_chk["Comprobante_Hash"] == h_comp) & (od_chk["ID"] != o["ID"])).any())
                    if dup_comp:
                        st.error("⛔ Este comprobante ya fue utilizado en otra orden. Adjunta un comprobante único.")
                        st.stop()
                    with st.spinner("Guardando comprobante seguro en la nube..."):
                        b_img, mime = MP.optimizar_imagen(comp)
                        url_c = MP.subir_archivo_drive(b_img, f"COMP_{o['ID']}.jpg", mime, subcarpeta="Comprobantes")
                        info_pago = f"En verificacion | {b_sel} | Titular:{tit_pago.strip()} | Cta:{cta_orig.strip()}"
                        MP.actualizar_orden_campo(o["ID"], {"Estado_Pago": info_pago, "Comprobante_URL": url_c, "Comprobante_Hash": h_comp})
                    MP.limpiar_cache_mk()
                    st.success("✅ ¡Comprobante recibido! En breve confirmamos tu pago.")
                    st.rerun()

    if "Despachado" in ee:
        st.markdown("##### ⭐ ¿Ya recibiste tu pedido en buen estado?")
        est = st.select_slider("Califica tu experiencia", options=["⭐ 1", "⭐⭐ 2", "⭐⭐⭐ 3", "⭐⭐⭐⭐ 4", "⭐⭐⭐⭐⭐ 5"], value="⭐⭐⭐⭐⭐ 5", key=f"star_{o['ID']}")
        if st.button("✅ Confirmar que recibí mi paquete", type="primary", use_container_width=True):
            MP.actualizar_orden_campo(o["ID"], {"Estado_Envio": f"Entregado ({est})"})
            MP.limpiar_cache_mk()
            st.success("🎉 ¡Entrega confirmada! Muchas gracias por tu compra en VitalMarket.")
            st.rerun()


def _input_otp_6_cuadros(prefijo):
    st.markdown("<style>@keyframes otpPop{0%{transform:scale(.85);opacity:.4}100%{transform:scale(1);opacity:1}} div[data-testid='stTextInput'] input[maxlength='1']{text-align:center!important;font-size:1.35rem!important;font-weight:900!important;border:2px solid #10B981!important;border-radius:12px!important;box-shadow:0 4px 0 #A7F3D0!important;animation:otpPop .25s ease!important}</style>", unsafe_allow_html=True)
    cols = st.columns(6)
    val = "".join(c.text_input(f"D{i+1}", max_chars=1, label_visibility="collapsed", key=f"{prefijo}_d{i}") for i, c in enumerate(cols))
    import streamlit.components.v1 as _cmp
    _cmp.html("<script>const ins=[...window.parent.document.querySelectorAll('input[maxlength=\"1\"]')];ins.forEach((el,i)=>{el.oninput=()=>{if(el.value&&ins[i+1])ins[i+1].focus();};el.onkeydown=(e)=>{if(e.key==='Backspace'&&!el.value&&ins[i-1])ins[i-1].focus();};});</script>", height=0)
    return val

def _render_acceso_cuenta():
    LT, GT = chr(60), chr(62)
    _, col_c, _ = st.columns([0.55, 1.5, 0.55])
    if st.session_state.get("vendedor_auth"):
        va = st.session_state["vendedor_auth"]
        st.success(f"✅ Sesión activa como **{va.get('Titular') or va.get('Nombre_Tienda')}** ({va.get('Correo', '')})")
        if st.button("🏪 Ir a Mi Tienda / Perfil", type="primary"):
            st.session_state["vm_sec_act"] = "tienda"; st.rerun()
        return
    with col_c:
        with st.container(border=True):
            st.markdown(
                f"{LT}div class='vm-auth-head'{GT}"
                f"{LT}div class='vm-auth-badge'{GT}V{LT}/div{GT}"
                f"{LT}div class='vm-auth-title'{GT}Accede a VitalMarket{LT}/div{GT}"
                f"{LT}div class='vm-auth-sub'{GT}Usa tu cuenta única para comprar o gestionar tu tienda{LT}/div{GT}"
                f"{LT}/div{GT}",
                unsafe_allow_html=True,
            )
            m_v = st.segmented_control("Modo", ["🔑 Iniciar sesión", "🆕 Crear cuenta", "🔐 Recuperar"], default="🔑 Iniciar sesión", label_visibility="collapsed", key="vm_auth_seg") or "🔑 Iniciar sesión"

            if m_v == "🔑 Iniciar sesión":
                with st.form("vm_v_login"):
                    c_mail = st.text_input("Correo electrónico", placeholder="tu@correo.com")
                    c_pwd = st.text_input("Contraseña", type="password", placeholder="••••••••")
                    if st.form_submit_button("Continuar →", type="primary", use_container_width=True):
                        v_ok = MP.autenticar_vendedor(c_mail, c_pwd)
                        if v_ok:
                            st.session_state["vendedor_auth"] = v_ok
                            st.query_params["sec"] = "parati"
                            st.rerun()
                        else:
                            st.error("Correo o contraseña incorrectos.")

            elif m_v == "🆕 Crear cuenta":
                import seguridad as _SEG
                otp_reg = st.session_state.get("reg_otp_ok")
                if otp_reg and not _SEG.otp_vigente(otp_reg):
                    st.session_state.pop("reg_otp_ok", None)
                    otp_reg = None
                    st.warning("⏰ Tu código OTP expiró (vigencia de 10 minutos). Solicita uno nuevo.")
                verif_ok = bool(otp_reg and otp_reg.get("validado"))
                paso_act = 3 if verif_ok else (2 if otp_reg else 1)
                st.caption(f"**Progreso:** {'🟢' if paso_act>=1 else '⚪'} 1. Correo  →  {'🟢' if paso_act>=2 else '⚪'} 2. Código OTP  →  {'🟢' if paso_act>=3 else '⚪'} 3. Perfil y Firma")

                if not otp_reg:
                    mail_pre = st.text_input("Paso 1 · Tu correo electrónico real", placeholder="ejemplo@gmail.com", key="reg_mail_pre")
                    if st.button("📧 Enviar código de verificación", type="primary", use_container_width=True, key="btn_otp_reg"):
                        if not MP.correo_valido(mail_pre):
                            st.error("❌ Escribe un correo válido y sin espacios.")
                        else:
                            import notificaciones as NT, secrets as _s
                            cod_r = "".join(_s.choice("0123456789") for _ in range(6))
                            if NT.enviar_correo(U.cfg(), mail_pre.strip().lower(), "Código de verificación · VitalMarket", f"Tu código de 6 dígitos es: {cod_r}", html=NT.html_codigo_otp("", cod_r, "verificar tu correo y crear tu cuenta")):
                                st.session_state["reg_otp_ok"] = _SEG.crear_otp_payload(cod_r, ttl_seg=_SEG.OTP_TTL_SEG, mail=mail_pre.strip().lower())
                                st.rerun()
                            else:
                                st.error("❌ No se pudo enviar el correo.")
                    return

                if not verif_ok:
                    st.info(f"📨 Enviamos un código de 6 dígitos a **{otp_reg['mail']}** (válido por 10 minutos)")
                    c_in1, c_in2 = st.columns([1.6, 1])
                    with c_in1:
                        cod_ing = _input_otp_6_cuadros("otp_reg")
                    if c_in2.button("✅ Verificar", type="primary", use_container_width=True, key="btn_val_otp2"):
                        ok_o, est_o = _SEG.verificar_otp_payload(otp_reg, cod_ing, max_intentos=5)
                        if ok_o:
                            _SEG.marcar_otp_validado(otp_reg)
                            st.rerun()
                        elif est_o == "EXPIRADO":
                            st.session_state.pop("reg_otp_ok", None)
                            st.error("⏰ El código expiró. Solicita un nuevo código.")
                        elif est_o == "BLOQUEADO":
                            st.session_state.pop("reg_otp_ok", None)
                            st.error("🔒 Demasiados intentos fallidos. Solicita un nuevo código.")
                        else:
                            st.error("❌ Código incorrecto.")
                    if st.button("Cambiar correo", key="btn_chg_mail"):
                        st.session_state.pop("reg_otp_ok", None)
                        st.rerun()
                    return
                st.success(f"✅ Correo verificado: **{otp_reg['mail']}**")
                p_sel = st.selectbox("País (moneda, mayoría de edad y bancos)", MP.paises_catalogo(), key="reg_pais_sel")
                info_p = MP.GEOGRAFIA_MONEDA.get(p_sel, {"edad_minima": 18, "moneda": "USD", "simbolo": "$", "decimales": 2, "sep_miles": ","})
                bancos_p = MP.bancos_de_pais(p_sel)
                b_reg = st.session_state.setdefault("reg_banco_sel", next(iter(bancos_p))["nombre"])
                bcols = st.columns(len(bancos_p))
                for ib, bit in enumerate(bancos_p):
                    if bcols[ib].button(f"{bit['icon']} {bit['nombre']}", type="primary" if b_reg == bit["nombre"] else "secondary", use_container_width=True, key=f"reg_b_{ib}"):
                        st.session_state["reg_banco_sel"] = bit["nombre"]
                        st.rerun()
                b_info = next((x for x in bancos_p if x["nombre"] == st.session_state["reg_banco_sel"]), next(iter(bancos_p)))
                g1, g2 = st.columns(2)
                dep_sel = g1.selectbox("Departamento / Estado", list(MP.regiones_mundo(p_sel).keys()), key="reg_dep_dyn")
                mun_sel = g2.selectbox("Ciudad / Municipio", MP.regiones_mundo(p_sel)[dep_sel], key="reg_mun_dyn")
                act_reg = st.radio("¿Qué vas a hacer en VitalMarket?", ["🛒 Comprar", "🏪 Vender Productos", "👩‍⚕️ Prestador de Servicios"], horizontal=True, key="reg_act_dyn")
                with st.form("vm_v_reg", clear_on_submit=True):
                    from datetime import date as _dt
                    foto_perfil = st.file_uploader("📸 Foto de perfil (rostro real obligatorio)", type=["png", "jpg", "jpeg", "webp"])
                    esp_reg, reg_pro_num, doc_pro_up = "", "", None
                    if "Servicios" in act_reg:
                        st.info("🩺 **Verificación Profesional Obligatoria:** Para ofrecer servicios de salud o cuidado debes adjuntar tu Diploma, Acta de Grado, Tarjeta Profesional o Certificado de Idoneidad (auditado por IA).")
                        _sp1, _sp2 = st.columns(2)
                        esp_reg = _sp1.selectbox("Especialidad / Área de servicio *", ["Enfermería", "Fisioterapia", "Medicina General / Geriatría", "Cuidador/a Adulto Mayor", "Terapia Respiratoria", "Psicología", "Podología", "Mantenimiento & Aseo Clínico", "Otro"])
                        reg_pro_num = _sp2.text_input("N° Tarjeta Profesional / Registro / Acta (opcional)")
                        doc_pro_up = st.file_uploader("🎓 Diploma, Tarjeta Profesional o Certificado de Estudios *", type=["png", "jpg", "jpeg", "webp"], key="reg_doc_pro")
                    a, b = st.columns(2)
                    tit = a.text_input("Nombre completo")
                    n_t = b.text_input("Nombre de tienda (opcional)")
                    st.caption("Fecha de nacimiento")
                    _fn1, _fn2, _fn3 = st.columns([1, 1.3, 1.2])
                    _dia_n = _fn1.selectbox("Día", list(range(1, 32)), index=0, key="reg_fn_dia")
                    _meses_n = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
                    _mes_n = _fn2.selectbox("Mes", list(range(1, 13)), format_func=lambda m: _meses_n[m-1], index=0, key="reg_fn_mes")
                    _anio_n = _fn3.selectbox("Año", list(range(_dt.today().year - 14, 1924, -1)), index=12, key="reg_fn_anio")
                    import calendar as _cal
                    f_nac = _dt(_anio_n, _mes_n, min(_dia_n, _cal.monthrange(_anio_n, _mes_n)[1]))
                    st.caption(f"📍 Ubicación: **{mun_sel}, {dep_sel} ({p_sel})**")
                    INDICATIVOS = {"Colombia": "🇨🇴 +57", "México": "🇲🇽 +52", "Estados Unidos": "🇺🇸 +1", "España": "🇪🇸 +34", "Ecuador": "🇪🇨 +593", "Perú": "🇵🇪 +51", "Chile": "🇨🇱 +56"}
                    lista_ind = list(INDICATIVOS.values())
                    def_ind = INDICATIVOS.get(p_sel, "🇨🇴 +57")
                    e, f_ind, f_num = st.columns([1.2, 0.9, 1.1])
                    doc = e.text_input("Cédula / NIT / ID")
                    ind_sel = f_ind.selectbox("Indicativo", lista_ind, index=lista_ind.index(def_ind) if def_ind in lista_ind else 0)
                    num_wa = f_num.text_input("WhatsApp", placeholder="311 377 5432")
                    wa = f"{ind_sel.split('+')[-1]}{''.join(ch for ch in num_wa if ch.isdigit())}"
                    cta_num = st.text_input(f"Cuenta {b_info['nombre']} ({b_info['placeholder']})")
                    p1, p2 = st.columns(2)
                    pwd1 = p1.text_input("Contraseña (mín. 6)", type="password")
                    pwd2 = p2.text_input("Repite contraseña", type="password")
                    with st.expander("📜 Leer Términos, Condiciones y Exención de Responsabilidad"):
                        st.markdown(MP.TYC_VITALMARKET)
                    firma_txt = st.text_input("Firma digital (escribe tu nombre completo)")
                    acepto_tyc = st.checkbox("Acepto los TyC, tratamiento de datos y exención de responsabilidad")
                    if st.form_submit_button("Firmar y finalizar registro →", type="primary", use_container_width=True):
                        es_mayor, edad_u, min_e = MP.validar_mayoria_edad(f_nac, p_sel)
                        if not es_mayor:
                            st.error(f"⛔ En **{p_sel}** debes tener al menos **{min_e} años** (tienes {edad_u}).")
                        elif not acepto_tyc or len(firma_txt.strip()) < 4:
                            st.error("❌ Debes aceptar los TyC y escribir tu firma digital.")
                        elif len(pwd1) < 6 or pwd1 != pwd2:
                            st.error("Las contraseñas deben coincidir (mín. 6 caracteres).")
                        elif not (tit.strip() and doc.strip() and cta_num.strip()):
                            st.error("Completa nombre, documento y cuenta.")
                        elif not foto_perfil:
                            st.error("📸 Debes subir una foto real de tu rostro para crear tu cuenta.")
                        elif "Servicios" in act_reg and not doc_pro_up:
                            st.error("⛔ Para registrarte como Prestador de Servicios debes adjuntar tu Diploma, Tarjeta Profesional o Certificado de Estudios.")
                        else:
                            try:
                                bi, mm = MP.optimizar_imagen(foto_perfil, max_px=400)
                                ok_rostro, msg_r = MP.validar_rostro_ia(bi, mm)
                                if not ok_rostro:
                                    raise ValueError(msg_r)
                                av_url = MP.subir_archivo_drive(bi, f"AVATAR_{doc.strip()}.jpg", mm, subcarpeta="Avatares")
                                cta_full = f"{b_info['nombre']}: {cta_num.strip()} | {MP.generar_firma_tyc(firma_txt, doc, otp_reg['mail'])}"
                                doc_pro_url, nota_pro_ia = "", ""
                                if "Servicios" in act_reg:
                                    bd_p, mmd_p = MP.optimizar_imagen(doc_pro_up, max_px=1100)
                                    ok_doc, nota_pro_ia = MP.verificar_documento_profesional_ia(bd_p, mmd_p, esp_reg, tit)
                                    if not ok_doc:
                                        raise ValueError(f"Documento profesional rechazado por IA: {nota_pro_ia}")
                                    doc_pro_url = MP.subir_archivo_drive(bd_p, f"DOCPRO_{doc.strip()}.jpg", mmd_p, subcarpeta="Verificaciones")
                                vid, _ = MP.registrar_vendedor(n_t.strip() or tit.strip(), tit, doc, p_sel, f"{mun_sel} ({dep_sel})", otp_reg["mail"], wa, cta_full, pwd1, av_url)
                                if "Servicios" in act_reg:
                                    MP._asegurar_columnas_hoja("vendedores", ["Soporte_Verif_URL", "Especialidad", "Nota_Auditoria"])
                                    N.actualizar("vendedores", "ID", vid, {"Soporte_Verif_URL": doc_pro_url, "Especialidad": f"{esp_reg} {reg_pro_num}".strip(), "Nota_Auditoria": nota_pro_ia})
                                    MP.limpiar_cache_mk()
                                st.session_state["vm_pub_tipo"] = "Servicio" if "Servicios" in act_reg else "Producto"
                                st.session_state.pop("reg_otp_ok", None)
                                st.success(f"🎉 ¡Cuenta creada ({vid})! Ya puedes iniciar sesión.")
                            except Exception as ex:
                                st.error(str(ex))
            else:
                r_c1, r_c2 = st.columns([2.4, 1])
                ident = r_c1.text_input("Correo, tienda o documento", placeholder="ejemplo@gmail.com", key="rec_id")
                r_c2.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
                buscar_btn = r_c2.button("🔍 Buscar", type="primary", use_container_width=True, key="btn_rec_bus")
                cta_enc = MP.buscar_cuenta_vendedor(ident) if ident.strip() else None
                if (buscar_btn or ident.strip()) and not cta_enc:
                    st.warning("⚠️ No encontramos ninguna cuenta activa con ese correo, tienda o documento.")
                if cta_enc:
                    wa_cta = "".join(c for c in str(cta_enc.get("WhatsApp", "")) if c.isdigit())
                    ult4 = wa_cta[-4:] if len(wa_cta) >= 4 else ""
                    st.info(f"Cuenta: **{cta_enc['Nombre_Tienda']}** ({MP.enmascarar_correo(cta_enc['Correo'])} · Tel: ••••{ult4})")
                    ya_puso_mail = ident.strip().lower() == cta_enc["Correo"].strip().lower()
                    if ya_puso_mail:
                        dato_c = st.text_input("Confirma tu Cédula/NIT o los últimos 4 dígitos de tu teléfono", key="rec_doc_c")
                        val_ok = (dato_c.strip().lower() == str(cta_enc.get("Documento", "")).strip().lower()) or (ult4 and dato_c.strip() == ult4)
                        msg_err = "La cédula o los últimos 4 dígitos del teléfono no coinciden."
                    else:
                        dato_c = st.text_input("Confirma tu correo completo o tu Cédula/NIT", key="rec_mail_c")
                        val_ok = (dato_c.strip().lower() == cta_enc["Correo"].strip().lower()) or (dato_c.strip().lower() == str(cta_enc.get("Documento", "")).strip().lower())
                        msg_err = "El correo o documento no coincide."
                    if st.button("📧 Enviar código OTP al correo", type="primary", use_container_width=True):
                        if val_ok:
                            ok, _ = MP.enviar_codigo_recuperacion(cta_enc)
                            if ok:
                                st.success("📨 ¡Código enviado! Revisa tu bandeja.")
                        else:
                            st.error(f"❌ {msg_err}")
                import seguridad as _SEG
                otp_d = st.session_state.get("mk_otp_data")
                if otp_d and not _SEG.otp_vigente(otp_d):
                    st.session_state.pop("mk_otp_data", None)
                    otp_d = None
                    st.warning("⏰ El código OTP expiró (10 minutos). Solicita uno nuevo.")
                if otp_d:
                    with st.form("form_otp_reset"):
                        st.caption("Ingresa el código de 6 dígitos enviado a tu correo (válido por 10 min):")
                        c_in = _input_otp_6_cuadros("otp_rst")
                        np1 = st.text_input("Nueva contraseña", type="password")
                        np2 = st.text_input("Repite contraseña", type="password")
                        if st.form_submit_button("Restablecer contraseña", type="primary", use_container_width=True):
                            ok_o, est_o = _SEG.verificar_otp_payload(otp_d, c_in, max_intentos=5)
                            if est_o == "EXPIRADO":
                                st.session_state.pop("mk_otp_data", None)
                                st.error("⏰ El código expiró. Solicita un código nuevo.")
                            elif est_o == "BLOQUEADO":
                                st.session_state.pop("mk_otp_data", None)
                                st.error("🔒 Demasiados intentos fallidos. Solicita un código nuevo.")
                            elif ok_o and len(np1) >= 6 and np1 == np2:
                                try:
                                    MP.restablecer_password_vendedor(otp_d["id_vendedor"], np1)
                                    st.session_state.pop("mk_otp_data", None)
                                    st.success("✅ ¡Contraseña actualizada!")
                                except ValueError as ex:
                                    st.error(str(ex))
                            else:
                                st.error("Verifica el código o las contraseñas.")


def _render_estudio_vendedor():
    vend = st.session_state.get("vendedor_auth")
    if not vend:
        _render_acceso_cuenta()
        return
    b_azul = MP.BADGE_AZUL_SVG if vend.get("Nivel_Verificacion") == "Verificado" else ""
    st.markdown(f"<h4>🏪 Mi Tienda: <b>{escape(vend['Nombre_Tienda'])}</b>{b_azul} · 📍 {escape(vend.get('Ciudad', ''))}</h4>", unsafe_allow_html=True)
    st_v1, st_v2, st_v3, st_v4, st_v5, st_v6 = st.tabs(["➕ Publicar", "🖼️ Publicaciones", "📦 Ventas", "💳 Facturas", "🔵 Insignia Azul", "⚙️ Cuenta"])
    with st_v6:
        st.markdown("##### ⚙️ Privacidad y Eliminación de Cuenta")
        paso_del = st.session_state.get("vm_del_step", 0)
        if paso_del == 0:
            st.info("😢 **¿Estás pensando en irte?** Si eliminas tu cuenta perderás tu historial de compras protegidas, tu reputación y tus publicaciones activas.")
            c_p1, c_p2 = st.columns(2)
            if c_p1.button("⏸️ Pausar mi tienda temporalmente", type="primary", use_container_width=True):
                N.actualizar("vendedores", "ID", vend["ID"], {"Activo": "NO"}); MP.limpiar_cache_mk()
                st.success("✅ Tu tienda quedó en pausa. Nadie verá tus productos hasta que regreses.")
            if c_p2.button("Continuar con eliminación definitiva →", use_container_width=True):
                st.session_state["vm_del_step"] = 1; st.rerun()
        elif paso_del == 1:
            st.warning("⚠️ **Filtro de seguridad:** Cuéntanos por qué te vas para ayudarnos a mejorar:")
            mot = st.selectbox("Motivo principal", ["Ya no vendo insumos ni servicios", "Preocupación por privacidad de datos", "Prefiero otra plataforma", "Otro motivo"])
            od_c = MP.leer_tabla_cache("ordenes")
            act_o = od_c[(od_c.get("ID_Vendedor", pd.Series("", index=od_c.index)).astype(str) == str(vend["ID"])) & (~od_c.get("Estado_Pago", pd.Series("", index=od_c.index)).astype(str).str.contains("Liquidado|Cancelado", case=False, na=False))] if not od_c.empty else od_c
            if not act_o.empty:
                st.error("⛔ Tienes órdenes en custodia sin liquidar. Debes finalizarlas antes de borrar tu cuenta.")
            elif st.button("Entiendo lo que perderé, ir al paso final →", type="primary"):
                st.session_state["vm_del_step"] = 2; st.rerun()
            if st.button("← Cancelar y conservar mi cuenta"):
                st.session_state["vm_del_step"] = 0; st.rerun()
        else:
            st.error("🚨 **Paso final irreversible:** Se borrarán definitivamente tu cuenta, tus publicaciones y **todas tus fotos y documentos en Google Drive**.")
            pwd_del = st.text_input("Confirma tu contraseña actual", type="password", key="vm_del_pwd")
            txt_del = st.text_input("Escribe exactamente: ELIMINAR MI CUENTA", key="vm_del_txt")
            if st.button("🗑️ ELIMINAR MI CUENTA Y ARCHIVOS PARA SIEMPRE", type="primary"):
                if txt_del.strip() == "ELIMINAR MI CUENTA" and bool(MP.autenticar_vendedor(vend.get("Correo", ""), pwd_del)):
                    MP.eliminar_cuenta_completa(vend)
                    st.session_state.pop("vendedor_auth", None); st.session_state.pop("vm_del_step", None)
                    st.success("✅ Tu cuenta y todos tus archivos en Drive fueron eliminados."); st.rerun()
                else:
                    st.error("❌ Contraseña incorrecta o frase de confirmación inválida.")
    with st_v5:
        if vend.get("Nivel_Verificacion") == "Verificado":
            st.success("🔵 ¡Tu cuenta ya tiene la Insignia Azul Verificada activa!")
        else:
            ok_el, reqs = MP.evaluar_elegibilidad_verificacion(vend)
            for lbl_r, ok_r in reqs:
                st.write(f"{'✅' if ok_r else '⏳'} {lbl_r}")
            if not ok_el:
                st.info("Completa los requisitos anteriores para habilitar la solicitud de Insignia Azul.")
            else:
                sop_v = st.file_uploader("Sube tu Cédula y Diploma/Tarjeta (si prestas servicios de salud)", type=["png", "jpg", "jpeg", "webp"], key="vm_sop_v")
                esp_v = st.text_input("Especialidad o actividad principal", placeholder="Ej: Enfermería Jefe / Insumos Geriátricos")
                if st.button("🔵 Solicitar Insignia Azul Verificada", type="primary") and sop_v:
                    bs, mms = MP.optimizar_imagen(sop_v, max_px=900)
                    us = MP.subir_archivo_drive(bs, f"SOP_{vend['ID']}.jpg", mms, subcarpeta="Verificaciones")
                    nota_aud = MP.auditar_soporte_interno(bs, mms, vend.get("Titular", ""), vend.get("Documento", ""))
                    MP._asegurar_columnas_hoja("vendedores", ["Soporte_Verif_URL", "Especialidad", "Nota_Auditoria"])
                    N.actualizar("vendedores", "ID", vend["ID"], {"Soporte_Verif_URL": us, "Especialidad": esp_v, "Nota_Auditoria": nota_aud, "Nivel_Verificacion": "En revisión"})
                    MP.limpiar_cache_mk()
                    st.success("✅ Solicitud enviada. Revisaremos tu soporte a la brevedad.")
    with st_v1:
        p_fotos = st.file_uploader("1. Selecciona fotos (vista previa compacta)", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True, key="vm_fotos_prev")
        if p_fotos:
            pcols = st.columns(min(4, len(p_fotos)))
            for idx_f, f_up in enumerate(p_fotos[:4]):
                pcols[idx_f].image(f_up, width=150)
        mon_v = MP.GEOGRAFIA_MONEDA.get(vend.get("Pais", "Colombia"), MP.GEOGRAFIA_MONEDA["Colombia"])["moneda"]
        pub_tipo = st.radio("¿Qué vas a publicar?", ["Producto", "Servicio"], horizontal=True, key="vm_pub_tipo")
        pub_mod = ""
        if pub_tipo == "Servicio":
            _m1, _m2, _m3 = st.columns([1.1, 1.3, 1.1])
            _mod_base = _m1.selectbox("Modalidad del servicio", ["Turno 12h", "Turno 24h", "Por hora", "Por sesión", "Visita domiciliaria"])
            _dias_srv = _m2.multiselect("Días disponibles", ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"], default=["Lun", "Mar", "Mié", "Jue", "Vie"])
            _hora_srv = _m3.text_input("Horario disponible", value="7:00 a. m. - 7:00 p. m.")
            pub_mod = f"{_mod_base} · {','.join(_dias_srv) or 'Flexible'} ({_hora_srv.strip()})"
        with st.form("vm_form_pub", clear_on_submit=True):
            a, b = st.columns(2)
            p_nom = a.text_input("Título de la publicación")
            p_cat = b.selectbox("Categoría", ["Enfermería por Turno", "Fisioterapia", "Médico Geriatra", "Cuidador/a", "Mantenimiento & Aseo"] if pub_tipo == "Servicio" else ["Pañales", "Movilidad", "Salud", "Aseo", "Alimentación", "Otro"])
            p_desc = st.text_area("Descripción detallada (sin teléfonos ni correos)", height=85)
            c, d = st.columns(2)
            p_pre = c.number_input(f"Precio ({mon_v})", min_value=1.0, step=100.0)
            p_stk = d.number_input("Stock disponible", min_value=1, step=1, value=10)
            e, f_e = st.columns(2)
            doc_srv_up, esp_srv_up = None, ""
            if pub_tipo == "Servicio" and not str(vend.get("Soporte_Verif_URL", "")).strip():
                st.warning("🎓 Para publicar un **Servicio**, adjunta primero tu Diploma, Tarjeta Profesional o Certificado de Estudios (verificación única con IA):")
                esp_srv_up = st.text_input("Título / Especialidad profesional *", value=p_cat, key="srv_esp_once")
                doc_srv_up = st.file_uploader("Diploma o Tarjeta Profesional *", type=["png", "jpg", "jpeg", "webp"], key="srv_doc_once")
            p_env = e.checkbox("Cobrar envío adicional")
            p_cenv = f_e.number_input(f"Costo envío ({mon_v})", min_value=0.0, step=100.0)
            if st.form_submit_button("PUBLICAR EN VITALMARKET", type="primary"):
                if not (p_nom.strip() and p_desc.strip() and p_fotos):
                    st.error("Título, descripción y al menos 1 foto son obligatorios.")
                elif pub_tipo == "Servicio" and not str(vend.get("Soporte_Verif_URL", "")).strip() and not doc_srv_up:
                    st.error("⛔ Adjunta tu Diploma o Tarjeta Profesional para publicar servicios.")
                else:
                    try:
                        if pub_tipo == "Servicio" and not str(vend.get("Soporte_Verif_URL", "")).strip():
                            with st.spinner("Auditando certificado profesional con IA..."):
                                bds, mmds = MP.optimizar_imagen(doc_srv_up, max_px=1100)
                                ok_s, nota_s = MP.verificar_documento_profesional_ia(bds, mmds, esp_srv_up or p_cat, vend.get("Titular", ""))
                                if not ok_s:
                                    raise ValueError(f"Certificado rechazado por IA: {nota_s}")
                                u_s_doc = MP.subir_archivo_drive(bds, f"DOCPRO_{vend['ID']}.jpg", mmds, subcarpeta="Verificaciones")
                                MP._asegurar_columnas_hoja("vendedores", ["Soporte_Verif_URL", "Especialidad", "Nota_Auditoria"])
                                N.actualizar("vendedores", "ID", vend["ID"], {"Soporte_Verif_URL": u_s_doc, "Especialidad": esp_srv_up or p_cat, "Nota_Auditoria": nota_s})
                                vend["Soporte_Verif_URL"] = u_s_doc
                                MP.limpiar_cache_mk()
                        with st.spinner("Subiendo fotos a Drive..."):
                            primera = next(iter(p_fotos))
                            b_img, mime = MP.optimizar_imagen(primera)
                            f_url = MP.subir_archivo_drive(b_img, f"PROD_{vend['ID']}_{primera.name}", mime, subcarpeta="Productos")
                        pid = MP.publicar_producto_vendedor(vend, p_nom, p_cat, p_desc, p_pre, p_stk, f_url, p_env, p_cenv, tipo=pub_tipo, modalidad=pub_mod)
                        st.success(f"🎉 ¡Publicación activa en VitalMarket ({pid})!")
                    except Exception as ex:
                        st.error(str(ex))
    with st_v2:
        pr = MP.leer_tabla_cache("productos")
        mios = pr[(pr["Activo"].str.upper() != "NO") & ((pr.get("ID_Vendedor", "") == vend["ID"]) | (pr.get("Vendedor", "") == vend["Nombre_Tienda"]))] if not pr.empty else pr.iloc[0:0]
        if mios.empty:
            st.info("No tienes publicaciones activas.")
        else:
            mcols = st.columns(3)
            for idx_m, item in enumerate(mios.to_dict("records")):
                with mcols[idx_m % 3]:
                    raw_i = MP.obtener_bytes_drive(item.get("Foto_URL", ""))
                    if raw_i:
                        st.image(raw_i, use_container_width=True)
                    st.markdown(f"**{item['Nombre']}** · {MP.formatear_precio_pais(N._num(item['Precio']), item.get('Pais', 'Colombia'))}")
                    if st.button("🗑️ Eliminar publicación", key=f"del_p_{item['ID']}", use_container_width=True):
                        if MP.eliminar_producto_vendedor(item["ID"], vend):
                            st.success("Publicación eliminada.")
                            st.rerun()
    with st_v3:
        od = MP.leer_tabla_cache("ordenes")
        mis_od = od[(od.get("ID_Vendedor", "") == vend["ID"]) | (od.get("Vendedor", "") == vend["Nombre_Tienda"])] if not od.empty else od.iloc[0:0]
        if mis_od.empty:
            st.info("Todavía no tienes ventas registradas.")
        else:
            df_ve = MP.enriquecer_fechas_df(mis_od.iloc[::-1])
            fc1, fc2, fc3, fc4 = st.columns(4)
            va = fc1.selectbox("📅 Año", ["Todos"] + sorted(df_ve["_Anio"].unique().tolist(), reverse=True), key="v_fa2")
            d1 = df_ve if va == "Todos" else df_ve[df_ve["_Anio"] == va]
            vm = fc2.selectbox("🗓️ Mes", ["Todos"] + sorted(d1["_Mes"].unique().tolist(), reverse=True), key="v_fm2")
            d2 = d1 if vm == "Todos" else d1[d1["_Mes"] == vm]
            vs = fc3.selectbox("📆 Semana", ["Todas"] + sorted(d2["_Semana"].unique().tolist(), reverse=True), key="v_fs2")
            d3 = d2 if vs == "Todas" else d2[d2["_Semana"] == vs]
            vd_f = fc4.selectbox("🕒 Día", ["Todos"] + sorted(d3["_Dia"].unique().tolist(), reverse=True), key="v_fd2")
            df_p = d3 if vd_f == "Todos" else d3[d3["_Dia"] == vd_f]

            ep_s = df_p["Estado_Pago"].astype(str)
            ee_s = df_p["Estado_Envio"].astype(str)
            v_esp = df_p[ep_s.str.contains("Pendiente", case=False, na=False)]
            v_env = df_p[(~ep_s.str.contains("Pendiente", case=False, na=False)) & (~ee_s.str.contains("Despachado|Entregado", case=False, na=False)) & (~ep_s.str.contains("Liquidado", case=False, na=False))]
            v_cam = df_p[ee_s.str.contains("Despachado", case=False, na=False)]
            v_fin = df_p[ee_s.str.contains("Entregado", case=False, na=False) | ep_s.str.contains("Liquidado", case=False, na=False)]

            sec_v = st.radio(
                "Estado del pedido",
                [
                    f"🔵 Por enviar ({len(v_env)})",
                    f"🚚 En camino ({len(v_cam)})",
                    f"🟡 Esperando pago ({len(v_esp)})",
                    f"🟢 Completados ({len(v_fin)})",
                ],
                horizontal=True,
                key="v_sec_rad",
            )
            df_show = v_env if sec_v.startswith("🔵") else (v_cam if sec_v.startswith("🚚") else (v_esp if sec_v.startswith("🟡") else v_fin))

            if df_show.empty:
                st.info("No hay pedidos en esta sección para el período elegido.")
            else:
                for r_o in df_show.to_dict("records"):
                    ep_raw = str(r_o.get("Estado_Pago", ""))
                    ee_raw = str(r_o.get("Estado_Envio", ""))
                    ganancia = MP.formatear_precio_pais(N._num(r_o.get("Neto_Vendedor", 0)), vend.get("Pais", "Colombia"))
                    with st.container(border=True):
                        c1, c2 = st.columns([2.2, 1])
                        c1.markdown(f"**Pedido `{r_o['ID']}`** · `{ep_raw}` · `{ee_raw}`")
                        c2.markdown(f"<div style='text-align:right;font-weight:800;color:#059669;'>Tu ganancia: {escape(ganancia)}</div>", unsafe_allow_html=True)
                        st.caption(f"👤 **Enviar a:** {r_o.get('Comprador', '')} · 🕒 {r_o.get('Fecha_Hora', '')}")
                        if r_o.get("Guia"):
                            st.caption(f"🚚 **Guía:** {r_o.get('Transportadora', '')} · `{r_o.get('Guia', '')}`")
                        elif "custodia" in ep_raw.lower() or "verificacion" in ep_raw.lower():
                            with st.expander("🚚 Registrar guía de envío"):
                                with st.form(f"desp_{r_o['ID']}"):
                                    tr = st.selectbox("Empresa transportadora", list(MP.TRANSPORTADORAS_RASTREO.keys()))
                                    gu = st.text_input("Número de guía")
                                    if st.form_submit_button("Guardar guía y avisar al cliente", type="primary") and gu.strip():
                                        MP.actualizar_orden_campo(r_o["ID"], {"Transportadora": tr, "Guia": gu.strip(), "Estado_Envio": "Despachado"})
                                        MP.limpiar_cache_mk()
                                        st.success("✅ Guía guardada.")
                                        st.rerun()

    with st_v4:
        st.markdown("##### 💳 Pagos Transferidos a tu Cuenta y Facturas de Liquidación")
        od_v = MP.leer_tabla_cache("ordenes")
        mis_v = od_v[(od_v.get("ID_Vendedor", "") == vend["ID"]) | (od_v.get("Vendedor", "") == vend["Nombre_Tienda"])] if not od_v.empty else od_v.iloc[0:0]
        liq_v = mis_v[mis_v["Estado_Pago"].astype(str).str.contains("Liquidado", case=False, na=False)] if not mis_v.empty else mis_v
        if liq_v.empty:
            st.info("Aún no tienes transferencias liquidadas. Cuando VitalMarket te transfiera tu ganancia, aquí verás tu factura y el comprobante.")
        else:
            tot_ganado = sum(N._num(x) for x in liq_v["Neto_Vendedor"])
            st.success(f"🎉 Tienes **{len(liq_v)}** pago(s) transferido(s) a tu cuenta por un total neto de **{MP.formatear_precio_pais(tot_ganado, vend.get('Pais', 'Colombia'))}**.")
            for o_l in liq_v.iloc[::-1].to_dict("records"):
                fac = MP.resumen_factura_liquidacion(o_l, vend.get("Pais", "Colombia"))
                with st.container(border=True):
                    st.markdown(f"**🧾 FACTURA DE PAGO · PEDIDO `{fac['orden']}`** · 🟢 **Transferido a tu cuenta**")
                    f1, f2, f3, f4 = st.columns(4)
                    f1.metric("Subtotal venta", fac["subtotal"])
                    f2.metric("Envío", fac["envio"])
                    f3.metric("Comisión VitalMarket", f"- {fac['comision']}")
                    f4.metric("💵 Neto pagado a ti", fac["neto_pagado"])
                    pdf_v4 = MP.generar_factura_liquidacion_vendedor_pdf(o_l, vend, vend.get("Pais", "Colombia"))
                    st.download_button("📄 Descargar Factura de Liquidación (PDF)", data=pdf_v4, file_name=f"Liquidacion_{fac['orden']}.pdf", mime="application/pdf", type="primary", key=f"pdf_v4_{fac['orden']}")
                    raw_liq = MP.buscar_comprobante_orden(f"LIQ_{fac['orden']}", o_l.get("Comprobante_URL", ""))
                    if raw_liq:
                        st.markdown("**📸 Comprobante oficial de transferencia emitido por Geriatría OS:**")
                        st.image(raw_liq, width=320)




def _render_banner_inferior_vitalmarket():
    try:
        import nucleo_extra as _X
        ads = _X.obtener_banners_ads_internos('vitalmarket')
    except Exception:
        return
    st.markdown('---')
    st.caption('Espacios destacados · VitalMarket & Geriatría OS')
    cols = st.columns(len(ads))
    for col, ad in zip(cols, ads):
        with col:
            st.info(f"""**{ad['titulo']}**

{ad['descripcion']}

*{ad['etiqueta']} · {ad['cta']}*""")


def render_marketplace_publico():
    _inyectar_tema_vitalmarket()
    LT, GT = chr(60), chr(62)
    usr = st.session_state.get("vendedor_auth")

    sec_q = st.query_params.get("sec", "parati")
    if sec_q not in ("parati", "compras", "tienda", "cuenta"):
        sec_q = "parati"
    if st.query_params.get("q") and not st.session_state.get("vm_q_val"):
        st.session_state["vm_q_val"] = st.query_params["q"]
    if st.query_params.get("hogar"):
        st.session_state["vm_entrega_hogar"] = {
            "hogar": st.query_params.get("hogar", ""),
            "ciudad": st.query_params.get("ciudad", ""),
            "dir": st.query_params.get("dir", ""),
            "res": st.query_params.get("res", ""),
        }
    _eh = st.session_state.get("vm_entrega_hogar")
    if _eh:
        st.info(f"🏥 **Reposición para {_eh['hogar']}** · Residente: **{_eh['res']}** · Entrega directa: `{_eh['dir'] or _eh['ciudad']}`")
    if st.session_state.get("vm_modo") == "cuenta" and not usr:
        sec_q = "cuenta"
        st.session_state["vm_sec_act"] = "cuenta"
        st.session_state.pop("vm_modo", None)

    tabs_top = [("parati", "✨ Para ti"), ("compras", "📦 Mis Compras"), ("tienda", "🏪 Mi Tienda"), ("soporte", "📞 Soporte")]
    if not usr:
        tabs_top.append(("cuenta", "👤 Entrar"))

    if "vm_sec_act" not in st.session_state:
        st.session_state["vm_sec_act"] = sec_q
    sec_q = st.session_state["vm_sec_act"]

    if usr:
        av_uri = MP.obtener_data_uri_drive(usr.get("Doc_Verif_URL", ""))
        ini = escape((usr.get("Titular") or usr.get("Nombre_Tienda") or "U")[:1].upper())
        av_h = f"{LT}img src='{av_uri}' class='vm-avatar'{GT}" if av_uri.startswith("data:") else f"{LT}span class='vm-avatar'{GT}{ini}{LT}/span{GT}"
        c_l, c_r = st.columns([3, 1])
        c_l.markdown(f"{LT}div class='vm-brand'{GT}VitalMarket{LT}/div{GT}", unsafe_allow_html=True)
        if c_r.button(f"Salir ({(usr.get('Titular') or usr.get('Nombre_Tienda'))[:9]})", key="vm_out_1l", use_container_width=True):
            st.session_state.pop("vendedor_auth", None)
            st.query_params["sec"] = "parati"
            st.rerun()
    else:
        st.markdown(f"{LT}div class='vm-brand' style='margin-bottom:4px;'{GT}VitalMarket{LT}/div{GT}", unsafe_allow_html=True)

    t_cols = st.columns(len(tabs_top))
    for t_c, (k, lbl) in zip(t_cols, tabs_top):
        if t_c.button(lbl, key=f"vm_top_{k}", type="primary" if sec_q == k else "secondary", use_container_width=True):
            st.session_state["vm_sec_act"] = k
            st.rerun()

    mapa_sec = {"parati": "✨ Para ti", "compras": "📦 Mis Compras", "tienda": "🏪 Mi Tienda", "soporte": "📞 Soporte", "cuenta": "👤 Mi Cuenta"}
    nav_sel = mapa_sec.get(sec_q, "✨ Para ti")

    if nav_sel == "✨ Para ti":
        _render_vista_comprador()
    elif nav_sel == "📦 Mis Compras":
        _render_mis_ordenes()
    elif nav_sel == "👤 Mi Cuenta":
        _render_acceso_cuenta()
    elif nav_sel == "📞 Soporte":
        st.markdown("#### 📞 Soporte, Dudas y PQRS · VitalMarket by Geriatría OS")
        st.info("¿Tienes dudas sobre una compra en custodia, un envío o tu tienda? Contáctanos o habla con nuestro **Asistente IA flotante** abajo a la derecha.")
        s1, s2 = st.columns(2)
        s1.markdown("**📲 WhatsApp Soporte:** [311 377 5432](https://wa.me/573113775432)")
        s2.markdown("**📧 Correo oficial:** `geriatriaos0@gmail.com`")
        with st.form("vm_pqrs_form", clear_on_submit=True):
            pq_nom = st.text_input("Tu nombre y correo")
            pq_ord = st.text_input("Código de orden (opcional)")
            pq_msg = st.text_area("Describe tu duda, queja o reclamo", height=100)
            if st.form_submit_button("ENVIAR SOLICITUD DE SOPORTE", type="primary") and pq_nom.strip() and pq_msg.strip():
                import notificaciones as NT
                N.log_control("SOPORTE_VM", "PQRS_VITALMARKET", f"{pq_nom} | Orden:{pq_ord} | {pq_msg[:220]}")
                cuerpo_pq = chr(10).join([f"De: {pq_nom}", f"Orden: {pq_ord}", pq_msg])
                NT.enviar_correo(U.cfg(), "geriatriaos0@gmail.com", f"PQRS VitalMarket · {pq_ord or 'General'}", cuerpo_pq)
                st.success("✅ Tu solicitud quedó radicada. Nuestro equipo te responderá a la brevedad.")
    else:
        _render_estudio_vendedor()

    try:
        import chatbot as CB
        CB.widget_flotante("VitalMarket (Marketplace de insumos y bienestar. Responde solo dudas de compras, custodia, envíos, PQRS y soporte de VitalMarket)")
    except Exception:
        pass


if __name__ == "__main__":
    st.set_page_config(page_title="VitalMarket · by Geriatría OS", page_icon="🛍️", layout="wide")
    cfg = U.cfg()
    N.conectar(cfg)
    try:
        render_marketplace_publico()
    except Exception as _ex:
        if type(_ex).__name__ in ("RerunException", "StopException"):
            raise
        import uuid, traceback
        _cod = f"ERR-VM-{uuid.uuid4().hex[:6].upper()}"
        print(f"[{_cod}] {traceback.format_exc()}")
        st.warning(f"⚠️ Tuvimos un inconveniente temporal (sincronizando con la nube, intenta en unos segundos). Si persiste, compártenos el código **{_cod}** en Soporte.")
