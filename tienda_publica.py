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
    @import url('https://googleapis.com');
    html, body, .stApp { background-color: #FAF8F5 !important; font-family: 'Plus Jakarta Sans', sans-serif !important; color: #18181B !important; }
    header[data-testid="stHeader"] { background: transparent !important; }
    div[data-testid="InputInstructions"] { display: none !important; }
    .stButton > button { border-radius: 999px !important; font-weight: 700 !important; transition: all 0.2s ease !important; border: 1px solid #E4E4E7 !important; }
    .stButton > button[kind="primary"] { background: linear-gradient(135deg, #FF385C 0%, #E11D48 100%) !important; color: #FFFFFF !important; border: none !important; box-shadow: 0 6px 18px rgba(225, 29, 72, 0.26) !important; }
    .stButton > button[kind="primary"]:hover { transform: translateY(-2px) !important; box-shadow: 0 10px 24px rgba(225, 29, 72, 0.36) !important; }
    .vm-brand { font-family: 'Outfit', sans-serif !important; font-size: 1.75rem; font-weight: 800; background: linear-gradient(135deg, #FF385C 0%, #F97316 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; letter-spacing: -0.03em; line-height: 1.1; }
    .vm-sub { font-size: 0.7rem; font-weight: 700; color: #71717A; letter-spacing: 0.05em; }
    .vm-hero { background: linear-gradient(125deg, #18181B 0%, #27272A 48%, #BE123C 100%); color: #FFFFFF; padding: 26px 28px; border-radius: 26px; margin-bottom: 18px; box-shadow: 0 14px 36px rgba(24, 24, 27, 0.14); }
    .vm-card { background: #FFFFFF; border-radius: 22px; overflow: hidden; border: 1px solid #F4F4F5; box-shadow: 0 6px 20px rgba(24, 24, 27, 0.05); transition: transform 0.22s ease, box-shadow 0.22s ease; }
    .vm-card:hover { transform: translateY(-5px); box-shadow: 0 16px 32px rgba(255, 56, 92, 0.14); }
    .vm-img { width: 100%; height: 215px; background: #F4F4F5; overflow: hidden; display: flex; align-items: center; justify-content: center; }
    .vm-img img { width: 100%; height: 100%; object-fit: cover; }
    .vm-body { padding: 14px 16px; }
    .vm-loc { font-size: 0.75rem; color: #71717A; font-weight: 600; }
    .vm-verif { background: #ECFDF5; color: #059669; font-size: 0.7rem; font-weight: 700; padding: 3px 10px; border-radius: 999px; }
    .vm-title { font-family: 'Outfit', sans-serif !important; font-size: 1.05rem; font-weight: 700; color: #18181B; margin: 5px 0 4px; }
    .vm-price { font-family: 'Outfit', sans-serif !important; font-size: 1.25rem; font-weight: 800; color: #E11D48; }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.vm-card) { position: relative !important; border: none !important; padding: 0 !important; background: transparent !important; border-radius: 22px !important; }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.vm-card) div[data-testid="stButton"] { position: absolute !important; inset: 0 !important; z-index: 20 !important; margin: 0 !important; }
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.vm-card) div[data-testid="stButton"] > button { width: 100% !important; height: 100% !important; opacity: 0 !important; cursor: pointer !important; }
    
    @media (max-width: 768px) {
        .block-container { padding: 0.9rem 0.85rem 4.5rem !important; }
        .vm-hero { padding: 18px 16px !important; border-radius: 20px !important; }
        .vm-img { height: 185px !important; }
        .stButton > button { padding: 0.55rem 0.9rem !important; font-size: 0.86rem !important; min-height: 44px !important; }
    }

    
    div[data-testid="stMetricValue"] { font-size: 1.15rem !important; font-weight: 800 !important; }
    div[data-testid="stMetricLabel"] { font-size: 0.76rem !important; }
    .vm-hero { padding: 18px 22px !important; border-radius: 20px !important; margin-bottom: 12px !important; }
    .vm-img { height: 175px !important; }
    .vm-body { padding: 11px 13px !important; }
    .vm-title { font-size: 0.96rem !important; }
    .vm-price { font-size: 1.08rem !important; }

    .vm-cmt { background: #F4F4F5; border-radius: 14px; padding: 10px 12px; margin-bottom: 8px; }
    .vm-user-pill { display: inline-flex; align-items: center; gap: 8px; background: #FFFFFF; border: 1px solid #E4E4E7; padding: 5px 12px 5px 6px; border-radius: 999px; font-weight: 700; font-size: 0.82rem; box-shadow: 0 2px 8px rgba(0,0,0,0.04); }
    .vm-avatar { width: 28px; height: 28px; border-radius: 50%; object-fit: cover; background: #FF385C; color: #FFF; display: inline-flex; align-items: center; justify-content: center; font-size: 0.78rem; font-weight: 800; }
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
        st.caption(f"Stock: **{int(N._num(p.get('Stock', 1)))} uds** · " + (f"Envío: {MP.formatear_precio_pais(envio, p.get('Pais', 'Colombia'))}" if envio else "Envío incluido / coordinado"))
        st.write(p.get("Descripcion", "Producto certificado con compra protegida."))

        if not usr:
            st.info("🔐 Para comprar con protección en custodia, inicia sesión o crea tu cuenta gratis.")
            if st.button("👤 Iniciar sesión / Crear cuenta para comprar", type="primary", use_container_width=True, key=f"go_auth_{pid}"):
                st.session_state["vm_modo"] = "cuenta"
                st.rerun()
        else:
            with st.form(f"modal_buy_{pid}", clear_on_submit=True):
                st.markdown(f"##### 🛡️ Comprar como **{usr.get('Titular', usr.get('Nombre_Tienda', ''))}**")
                cant = st.number_input("Cantidad", min_value=1, max_value=max(1, int(N._num(p.get("Stock", 1)))), step=1)
                a, b = st.columns(2)
                pais_c = a.selectbox("País de entrega", list(MP.GEOGRAFIA_MONEDA.keys()), index=list(MP.GEOGRAFIA_MONEDA.keys()).index(usr.get("Pais", "Colombia")) if usr.get("Pais") in MP.GEOGRAFIA_MONEDA else 0)
                ciu_c = b.text_input("Ciudad / Municipio", value=usr.get("Ciudad", ""))
                dire_c = st.text_input("Dirección exacta de entrega")
                if st.form_submit_button("GENERAR ORDEN PROTEGIDA", type="primary", use_container_width=True):
                    if not (ciu_c.strip() and dire_c.strip()):
                        st.error("Completa ciudad y dirección de entrega.")
                    else:
                        try:
                            nom_c = f"{usr.get('Titular', '')} ({usr.get('Correo', '')})"
                            oid, tot, _, _ = MP.crear_orden_custodia(pid, nom_c, usr.get("WhatsApp", ""), pais_c, ciu_c, dire_c, cant)
                            st.session_state["orden_creada_mk"] = {"id": oid, "total": tot, "producto": p["Nombre"], "pais": p.get("Pais", "Colombia")}
                            st.rerun()
                        except Exception as ex:
                            st.error(str(ex))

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


def _pintar_card_vm(p, es_verif, pref):
    LT, GT = chr(60), chr(62)
    pid = p["ID"]
    foto_uri = MP.obtener_data_uri_drive(p.get("Foto_URL", ""))
    img_h = f"{LT}img src='{foto_uri}'{GT}" if foto_uri.startswith("data:") else f"{LT}span style='font-size:3rem;'{GT}🩺{LT}/span{GT}"
    badge = f"{LT}span class='vm-verif'{GT}✅ Verificado{LT}/span{GT}" if es_verif else f"{LT}span class='vm-loc'{GT}⭐ Nuevo{LT}/span{GT}"
    ubic = f"{p.get('Ciudad', '')}, {p.get('Pais', 'Colombia')}".strip(", ")
    precio = MP.formatear_precio_pais(N._num(p.get("Precio", 0)), p.get("Pais", "Colombia"))
    with st.container(border=True):
        st.markdown(
            f"{LT}div class='vm-card'{GT}{LT}div class='vm-img'{GT}{img_h}{LT}/div{GT}"
            f"{LT}div class='vm-body'{GT}"
            f"{LT}div style='display:flex;justify-content:space-between;align-items:center;'{GT}{LT}span class='vm-loc'{GT}📍 {escape(ubic)}{LT}/span{GT}{badge}{LT}/div{GT}"
            f"{LT}div class='vm-title'{GT}{escape(p['Nombre'])}{LT}/div{GT}"
            f"{LT}div class='vm-price'{GT}{precio}{LT}/div{GT}{LT}/div{GT}{LT}/div{GT}",
            unsafe_allow_html=True,
        )
        if st.button(" ", key=f"card_btn_{pref}_{pid}", use_container_width=True):
            _modal_producto(p, es_verif)


def _render_vista_comprador():
    LT, GT = chr(60), chr(62)
    if "orden_creada_mk" in st.session_state:
        oc = st.session_state["orden_creada_mk"]
        tot_fmt = MP.formatear_precio_pais(oc["total"], oc.get("pais", "Colombia"))
        st.success(f"✅ Orden **{oc['id']}** generada por **{tot_fmt}** ({oc['producto']}). Ve a **📦 Mis Compras** para elegir tu banco y subir el comprobante.")
        if st.button("Ir a pagar mi orden en 📦 Mis Compras", type="primary"):
            st.session_state.pop("orden_creada_mk")
            st.session_state["vm_modo"] = "ordenes"
            st.rerun()

    st.markdown(
        f"{LT}div class='vm-hero'{GT}"
        f"{LT}div style='font-size:0.74rem;font-weight:800;letter-spacing:0.08em;opacity:0.9;margin-bottom:6px;'{GT}VITALMARKET · POWERED BY GERIATRÍA OS{LT}/div{GT}"
        f"{LT}div style='font-size:1.6rem;font-weight:800;line-height:1.18;'{GT}Todo para el cuidado, movilidad y bienestar en un solo lugar{LT}/div{GT}"
        f"{LT}div style='font-size:0.88rem;opacity:0.88;margin-top:6px;'{GT}Explora libremente · Compra protegida en custodia hasta recibir tu pedido.{LT}/div{GT}"
        f"{LT}/div{GT}",
        unsafe_allow_html=True,
    )

    LT, GT = chr(60), chr(62)
    st.markdown(
        f"{LT}div style='display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:14px;'{GT}"
        f"{LT}div style='background:#FFFFFF;border:1px solid #F4F4F5;border-radius:14px;padding:9px 10px;text-align:center;font-size:0.76rem;font-weight:700;color:#18181B;'{GT}🛡️ Pago en Custodia{LT}/div{GT}"
        f"{LT}div style='background:#FFFFFF;border:1px solid #F4F4F5;border-radius:14px;padding:9px 10px;text-align:center;font-size:0.76rem;font-weight:700;color:#059669;'{GT}✅ Tiendas Verificadas{LT}/div{GT}"
        f"{LT}div style='background:#FFFFFF;border:1px solid #F4F4F5;border-radius:14px;padding:9px 10px;text-align:center;font-size:0.76rem;font-weight:700;color:#2563EB;'{GT}🚚 Envío con Guía{LT}/div{GT}"
        f"{LT}div style='background:#FFFFFF;border:1px solid #F4F4F5;border-radius:14px;padding:9px 10px;text-align:center;font-size:0.76rem;font-weight:700;color:#E11D48;'{GT}💬 Asistente IA 24/7{LT}/div{GT}"
        f"{LT}/div{GT}",
        unsafe_allow_html=True,
    )
    cats_bar = [("✨ Todo", "Todas"), ("🩲 Pañales", "Pañales"), ("🦽 Movilidad", "Movilidad"), ("🩺 Salud", "Salud"), ("🧴 Aseo", "Aseo"), ("🥗 Nutrición", "Alimentación")]
    cat_act = st.session_state.setdefault("vm_cat_pill", "Todas")
    ccols = st.columns(len(cats_bar))
    for ic, (lbl_c, val_c) in enumerate(cats_bar):
        if ccols[ic].button(lbl_c, type="primary" if cat_act == val_c else "secondary", use_container_width=True, key=f"cpill_{ic}"):
            st.session_state["vm_cat_pill"] = val_c
            st.rerun()

    c1, c2, c3, c4 = st.columns([2.1, 1.1, 1.1, 1.1])
    q_busq = c1.text_input("🔍 Buscar en VitalMarket", value=st.session_state.get("vm_q_val", ""), placeholder="Ej: Pañales, silla de ruedas, Ensure...", key="vm_q_in")
    st.session_state["vm_q_val"] = q_busq
    q_pais = c2.selectbox("🌎 País", ["Todos"] + list(MP.GEOGRAFIA_MONEDA.keys()), key="vm_pais")
    q_ubi = c3.text_input("📍 Municipio / Ciudad", placeholder="Ej: Bogotá, Medellín...", key="vm_ubi")
    lista_c = ["Todas", "Pañales", "Movilidad", "Salud", "Aseo", "Alimentación", "Otro"]
    q_cat = c4.selectbox("🏷️ Categoría", lista_c, index=lista_c.index(st.session_state.get("vm_cat_pill", "Todas")) if st.session_state.get("vm_cat_pill", "Todas") in lista_c else 0, key="vm_cat")

    sugs = MP.sugerencias_busqueda(q_busq)
    if sugs:
        scols = st.columns(len(sugs))
        for i, sg in enumerate(sugs):
            if scols[i].button(f"🔎 {sg}", key=f"vm_sg_{i}", use_container_width=True):
                st.session_state["vm_q_val"] = sg
                st.rerun()

    pr = MP.leer_tabla_cache("productos")
    pr = pr[(pr["Activo"].str.upper() != "NO") & (pr["Stock"].map(N._num) > 0)] if not pr.empty else pr
    vdf = MP.leer_tabla_cache("vendedores")
    vends_verif = set(vdf[vdf["Nivel_Verificacion"] == "Verificado"]["ID"].tolist()) if not vdf.empty and "Nivel_Verificacion" in vdf.columns else set()
    if pr.empty:
        st.info("Aún no hay productos publicados en VitalMarket.")
        return
    df_f = pr.copy()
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
    if not q_busq.strip() and not q_ubi.strip() and q_cat == "Todas" and q_pais == "Todos":
        st.markdown("#### ✨ Para ti · Recomendados y Verificados")
        pt_cols = st.columns(3)
        for idx, item in enumerate(df_f.head(3).to_dict("records")):
            with pt_cols[idx % 3]:
                _pintar_card_vm(item, item.get("ID_Vendedor") in vends_verif, "pt")
        st.markdown("#### 🛍️ Explorar publicaciones")
    cols = st.columns(3)
    for idx, item in enumerate(df_f.to_dict("records")):
        with cols[idx % 3]:
            _pintar_card_vm(item, item.get("ID_Vendedor") in vends_verif, "all")


def _render_mis_ordenes():
    from datetime import date as _d
    LT, GT = chr(60), chr(62)
    usr = st.session_state.get("vendedor_auth")
    st.markdown("#### 📦 Mis Compras y Seguimiento en Vivo")
    od = MP.leer_tabla_cache("ordenes")
    mis_od = od.iloc[0:0]
    if usr and not od.empty:
        mail_u = usr.get("Correo", "").strip().lower()
        mis_od = od[od["Comprador"].str.lower().str.contains(mail_u, na=False)]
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
        pr_k = MP.leer_tabla_cache("productos")
        p_nom_f = next(iter(pr_k[pr_k["ID"] == o.get("ID_Producto", "")]["Nombre"].tolist()), "Artículo VitalMarket") if not pr_k.empty else "Artículo VitalMarket"
        pdf_bytes = MP.generar_factura_cliente_pdf(o, p_nom_f, usr.get("Pais", "Colombia") if usr else "Colombia")
        st.download_button("📄 Descargar Factura Oficial en PDF", data=pdf_bytes, file_name=f"Factura_{o['ID']}.pdf", mime="application/pdf", key=f"pdf_{o['ID']}")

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
                    with st.spinner("Guardando comprobante seguro en la nube..."):
                        b_img, mime = MP.optimizar_imagen(comp)
                        url_c = MP.subir_archivo_drive(b_img, f"COMP_{o['ID']}.jpg", mime, subcarpeta="Comprobantes")
                        info_pago = f"En verificacion | {b_sel} | Titular:{tit_pago.strip()} | Cta:{cta_orig.strip()}"
                        MP.actualizar_orden_campo(o["ID"], {"Estado_Pago": info_pago, "Comprobante_URL": url_c})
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


def _render_acceso_cuenta():
    st.markdown("#### 👤 Tu cuenta en VitalMarket (Comprador y Vendedor)")
    m_v = st.radio("Acceso", ["🔑 Iniciar sesión", "🆕 Crear cuenta", "🔐 Recuperar contraseña"], horizontal=True, label_visibility="collapsed")
    if m_v == "🔑 Iniciar sesión":
        with st.form("vm_v_login"):
            c_mail = st.text_input("Correo electrónico")
            c_pwd = st.text_input("Contraseña", type="password")
            if st.form_submit_button("INICIAR SESIÓN", type="primary"):
                v_ok = MP.autenticar_vendedor(c_mail, c_pwd)
                if v_ok:
                    st.session_state["vendedor_auth"] = v_ok
                    st.session_state["vm_modo"] = "comprar"
                    st.rerun()
                else:
                    st.error("Correo o contraseña incorrectos.")
    elif m_v == "🆕 Crear cuenta":
        st.markdown("##### Paso 1: Verifica tu correo real")
        c_v1, c_v2 = st.columns([2.2, 1])
        mail_pre = c_v1.text_input("Correo electrónico real (sin espacios)", key="reg_mail_pre")
        if c_v2.button("📧 Enviar código", type="primary", use_container_width=True, key="btn_otp_reg"):
            if not MP.correo_valido(mail_pre):
                st.error("❌ El correo está mal escrito o tiene espacios.")
            else:
                import notificaciones as NT, secrets as _s
                cod_r = "".join(_s.choice("0123456789") for _ in range(6))
                ok_m = NT.enviar_correo(U.cfg(), mail_pre.strip().lower(), "Verifica tu correo · VitalMarket", f"Tu código de verificación es: {cod_r}")
                if ok_m:
                    st.session_state["reg_otp_ok"] = {"mail": mail_pre.strip().lower(), "cod": cod_r}
                    st.success("📨 ¡Código enviado a tu correo!")
                else:
                    st.error("❌ No se pudo enviar el correo.")
        otp_reg = st.session_state.get("reg_otp_ok")
        if not otp_reg:
            st.info("👆 Primero verifica tu correo arriba para completar tu perfil.")
            return
        p_sel = st.selectbox("País (configura automáticamente tu moneda y bancos disponibles)", list(MP.GEOGRAFIA_MONEDA.keys()), key="reg_pais_sel")
        info_p = MP.GEOGRAFIA_MONEDA[p_sel]
        bancos_p = MP.bancos_de_pais(p_sel)
        b_reg = st.session_state.setdefault("reg_banco_sel", next(iter(bancos_p))["nombre"])
        st.markdown(f"**Selecciona tu banco o billetera principal en {p_sel}** *(Moneda: {info_p['moneda']})*:")
        bcols = st.columns(len(bancos_p))
        for ib, bit in enumerate(bancos_p):
            if bcols[ib].button(f"{bit['icon']} {bit['nombre']}", type="primary" if b_reg == bit["nombre"] else "secondary", use_container_width=True, key=f"reg_b_{ib}"):
                st.session_state["reg_banco_sel"] = bit["nombre"]
                st.rerun()
        b_info = next((x for x in bancos_p if x["nombre"] == st.session_state["reg_banco_sel"]), bancos_p)
        with st.form("vm_v_reg", clear_on_submit=True):
            cod_ing = st.text_input(f"Código de 6 dígitos enviado a {otp_reg['mail']}")
            foto_perfil = st.file_uploader("Foto de perfil o logo de tienda (opcional)", type=["png", "jpg", "jpeg", "webp"])
            a, b = st.columns(2)
            tit = a.text_input("Tu nombre completo")
            n_t = b.text_input("Nombre de tu tienda (opcional, si vas a vender)")
            c, d = st.columns(2)
            dep_sel = c.selectbox("Departamento / Estado", list(info_p["regiones"].keys()))
            mun_sel = d.selectbox("Ciudad / Municipio", info_p["regiones"][dep_sel])
            INDICATIVOS = {
                "Colombia": "🇨🇴 +57", "México": "🇲🇽 +52", "Estados Unidos": "🇺🇸 +1",
                "España": "🇪🇸 +34", "Ecuador": "🇪🇨 +593", "Perú": "🇵🇪 +51", "Chile": "🇨🇱 +56",
            }
            lista_ind = list(INDICATIVOS.values())
            def_ind = INDICATIVOS.get(p_sel, "🇨🇴 +57")
            e, f_ind, f_num = st.columns([1.2, 0.85, 1.15])
            from datetime import date as _dt
            f_nac = st.date_input("Fecha de nacimiento (validación de mayoría de edad)", value=_dt(1995, 1, 1), min_value=_dt(1920, 1, 1), max_value=_dt.today())
            doc = e.text_input("Cédula, NIT o ID")
            ind_sel = f_ind.selectbox("Indicativo", lista_ind, index=lista_ind.index(def_ind) if def_ind in lista_ind else 0)
            num_wa = f_num.text_input("Número WhatsApp", placeholder="311 377 5432")
            wa = f"{ind_sel.split('+')[-1]}{''.join(c for c in num_wa if c.isdigit())}"
            cta_num = st.text_input(f"Cuenta {b_info['nombre']} ({b_info['placeholder']})")
            p1, p2 = st.columns(2)
            pwd1 = p1.text_input("Crea contraseña (mínimo 6 caracteres)", type="password")
            pwd2 = p2.text_input("Confirma tu contraseña", type="password")
            st.markdown("##### 📜 Términos, Condiciones y Exención de Responsabilidad")
            st.markdown(MP.TYC_VITALMARKET)
            f_col1, f_col2 = st.columns([1.4, 1])
            firma_txt = f_col1.text_input("Firma digital (escribe tu nombre completo tal como aparece en tu documento)")
            acepto_tyc = f_col2.checkbox("He leído y acepto los TyC, la política de datos y la exención de responsabilidad")
            if st.form_submit_button("FIRMAR Y CREAR MI CUENTA", type="primary"):
                es_mayor, edad_u, min_e = MP.validar_mayoria_edad(f_nac, p_sel)
                if not es_mayor:
                    st.error(f"⛔ Lo sentimos: en **{p_sel}** debes tener al menos **{min_e} años** para registrarte (tienes {edad_u} años).")
                elif cod_ing.strip() != otp_reg["cod"]:
                    st.error("❌ Código de verificación incorrecto.")
                elif not acepto_tyc or len(firma_txt.strip()) < 4:
                    st.error("❌ Debes leer, aceptar los Términos y escribir tu firma digital completa.")
                elif len(pwd1) < 6 or pwd1 != pwd2:
                    st.error("Las contraseñas deben coincidir (mínimo 6 caracteres).")
                elif not (tit.strip() and doc.strip() and cta_num.strip()):
                    st.error("Completa nombre, documento y número de cuenta.")
                else:
                    try:
                        av_url = ""
                        if foto_perfil:
                            bi, mm = MP.optimizar_imagen(foto_perfil, max_px=400)
                            av_url = MP.subir_archivo_drive(bi, f"AVATAR_{doc.strip()}.jpg", mm, subcarpeta="Avatares")
                        vid, niv = MP.registrar_vendedor(n_t.strip() or tit.strip(), tit, doc, p_sel, f"{mun_sel} ({dep_sel})", otp_reg["mail"], wa, f"{b_info['nombre']}: {cta_num.strip()} | {MP.generar_firma_tyc(firma_txt, doc, otp_reg['mail'])}", pwd1, av_url)
                        st.session_state.pop("reg_otp_ok", None)
                        st.success(f"🎉 ¡Cuenta creada ({vid})! Ya puedes iniciar sesión.")
                    except Exception as ex:
                        st.error(str(ex))
    else:
        st.markdown("##### 🔐 Recuperación segura de cuenta")
        ident = st.text_input("Paso 1: Digita tu correo, nombre de tienda o documento", key="rec_id")
        cta_enc = MP.buscar_cuenta_vendedor(ident) if ident.strip() else None
        if cta_enc:
            st.info(f"✅ Cuenta encontrada: **{cta_enc['Nombre_Tienda']}** ({MP.enmascarar_correo(cta_enc['Correo'])})")
            mail_conf = st.text_input("Paso 2: Confirma el correo completo", key="rec_mail_c")
            if st.button("📧 Enviar código OTP", type="primary"):
                if mail_conf.strip().lower() == cta_enc["Correo"].strip().lower():
                    ok, _ = MP.enviar_codigo_recuperacion(cta_enc)
                    if ok:
                        st.success("📨 ¡Código enviado a tu correo!")
                else:
                    st.error("El correo no coincide.")
        otp_d = st.session_state.get("mk_otp_data")
        if otp_d:
            with st.form("form_otp_reset"):
                c_in = st.text_input("Paso 3: Código de 6 dígitos")
                np1 = st.text_input("Nueva contraseña", type="password")
                np2 = st.text_input("Repite contraseña", type="password")
                if st.form_submit_button("RESTABLECER CONTRASEÑA", type="primary"):
                    if c_in.strip() == otp_d["codigo"] and len(np1) >= 6 and np1 == np2:
                        MP.restablecer_password_vendedor(otp_d["id_vendedor"], np1)
                        st.session_state.pop("mk_otp_data", None)
                        st.success("✅ ¡Contraseña actualizada! Ya puedes iniciar sesión.")
                    else:
                        st.error("Verifica el código o las contraseñas.")


def _render_estudio_vendedor():
    vend = st.session_state.get("vendedor_auth")
    if not vend:
        _render_acceso_cuenta()
        return
    st.markdown(f"#### 🏪 Mi Tienda: **{vend['Nombre_Tienda']}** · 📍 {vend.get('Ciudad', '')}, {vend.get('Pais', '')}")
    st_v1, st_v2, st_v3, st_v4 = st.tabs(["➕ Publicar producto", "🖼️ Mis publicaciones", "📦 Mis ventas y envíos", "💳 Pagos y Facturas"])
    with st_v1:
        p_fotos = st.file_uploader("1. Selecciona fotos (vista previa compacta)", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True, key="vm_fotos_prev")
        if p_fotos:
            pcols = st.columns(min(4, len(p_fotos)))
            for idx_f, f_up in enumerate(p_fotos[:4]):
                pcols[idx_f].image(f_up, width=150)
        mon_v = MP.GEOGRAFIA_MONEDA.get(vend.get("Pais", "Colombia"), MP.GEOGRAFIA_MONEDA["Colombia"])["moneda"]
        with st.form("vm_form_pub", clear_on_submit=True):
            a, b = st.columns(2)
            p_nom = a.text_input("Título de la publicación")
            p_cat = b.selectbox("Categoría", ["Pañales", "Movilidad", "Salud", "Aseo", "Alimentación", "Otro"])
            p_desc = st.text_area("Descripción detallada (sin teléfonos ni correos)", height=85)
            c, d = st.columns(2)
            p_pre = c.number_input(f"Precio ({mon_v})", min_value=1.0, step=100.0)
            p_stk = d.number_input("Stock disponible", min_value=1, step=1, value=10)
            e, f_e = st.columns(2)
            p_env = e.checkbox("Cobrar envío adicional")
            p_cenv = f_e.number_input(f"Costo envío ({mon_v})", min_value=0.0, step=100.0)
            if st.form_submit_button("PUBLICAR EN VITALMARKET", type="primary"):
                if not (p_nom.strip() and p_desc.strip() and p_fotos):
                    st.error("Título, descripción y al menos 1 foto son obligatorios.")
                else:
                    try:
                        with st.spinner("Subiendo fotos a Drive..."):
                            primera = next(iter(p_fotos))
                            b_img, mime = MP.optimizar_imagen(primera)
                            f_url = MP.subir_archivo_drive(b_img, f"PROD_{vend['ID']}_{primera.name}", mime, subcarpeta="Productos")
                        pid = MP.publicar_producto_vendedor(vend, p_nom, p_cat, p_desc, p_pre, p_stk, f_url, p_env, p_cenv)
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
                        c2.markdown(f"<div style='text-align:right;font-weight:800;color:#059669;'>Tu ganancia: {ganancia}</div>", unsafe_allow_html=True)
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


def render_marketplace_publico():
    _inyectar_tema_vitalmarket()
    LT, GT = chr(60), chr(62)
    modo = st.session_state.setdefault("vm_modo", "comprar")
    usr = st.session_state.get("vendedor_auth")

    # Barra superior estilo GitHub / Mi Claro con botones y perfil arriba a la derecha
    c_logo, c_n1, c_n2, c_n3, c_n4, c_usr = st.columns([1.75, 0.9, 1.0, 0.9, 0.9, 1.35])
    c_logo.markdown(f"{LT}div class='vm-brand'{GT}VitalMarket{LT}/div{GT}{LT}div class='vm-sub'{GT}POWERED BY GERIATRÍA OS{LT}/div{GT}", unsafe_allow_html=True)
    if c_n1.button("✨ Explorar", type="primary" if modo == "comprar" else "secondary", use_container_width=True):
        st.session_state["vm_modo"] = "comprar"
        st.rerun()
    if c_n2.button("📦 Mis Compras", type="primary" if modo == "ordenes" else "secondary", use_container_width=True):
        st.session_state["vm_modo"] = "ordenes"
        st.rerun()
    if c_n3.button("🏪 Mi Tienda", type="primary" if modo == "vendedor" else "secondary", use_container_width=True):
        st.session_state["vm_modo"] = "vendedor"
        st.rerun()
    if c_n4.button("📞 Soporte", type="primary" if modo == "soporte" else "secondary", use_container_width=True):
        st.session_state["vm_modo"] = "soporte"
        st.rerun()

    if not usr:
        if c_usr.button("👤 Entrar / Crear cuenta", type="primary" if modo == "cuenta" else "secondary", use_container_width=True):
            st.session_state["vm_modo"] = "cuenta"
            st.rerun()
    else:
        av_uri = MP.obtener_data_uri_drive(usr.get("Doc_Verif_URL", ""))
        ini = escape((usr.get("Titular") or usr.get("Nombre_Tienda") or "U")[:1].upper())
        av_html = f"{LT}img src='{av_uri}' class='vm-avatar'{GT}" if av_uri.startswith("data:") else f"{LT}span class='vm-avatar'{GT}{ini}{LT}/span{GT}"
        c_usr.markdown(f"{LT}div class='vm-user-pill'{GT}{av_html}{escape((usr.get('Titular') or usr.get('Nombre_Tienda'))[:14])}{LT}/div{GT}", unsafe_allow_html=True)
        if c_usr.button("Salir", key="vm_logout_top", use_container_width=True):
            st.session_state.pop("vendedor_auth", None)
            st.session_state["vm_modo"] = "comprar"
            st.rerun()

    st.markdown("---")
    if modo == "comprar":
        _render_vista_comprador()
    elif modo == "ordenes":
        _render_mis_ordenes()
    elif modo == "cuenta":
        _render_acceso_cuenta()
    elif modo == "soporte":
        st.markdown("#### 📞 Soporte, Dudas y PQRS · VitalMarket by Geriatría OS")
        st.info("¿Tienes dudas sobre una compra en custodia, un envío o tu tienda? Contáctanos o habla con nuestro **Asistente IA flotante** abajo a la derecha.")
        s1, s2 = st.columns(2)
        s1.markdown("**📲 WhatsApp Soporte:** [311 377 5432](https://wa.me)")
        s2.markdown("**📧 Correo oficial:** `geriatriaos0@gmail.com`")
        with st.form("vm_pqrs_form", clear_on_submit=True):
            pq_nom = st.text_input("Tu nombre y correo")
            pq_ord = st.text_input("Código de orden (opcional)")
            pq_msg = st.text_area("Describe tu duda, queja o reclamo", height=100)
            if st.form_submit_button("ENVIAR SOLICITUD DE SOPORTE", type="primary") and pq_nom.strip() and pq_msg.strip():
                import notificaciones as NT
                N.log("SOPORTE_VM", "PQRS_VITALMARKET", f"{pq_nom} | Orden:{pq_ord} | {pq_msg[:220]}")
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
    render_marketplace_publico()
