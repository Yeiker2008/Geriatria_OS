# -*- coding: utf-8 -*-
# tienda_publica.py - VitalMarket by Geriatria OS (Identidad propia estilo Facebook Marketplace + Airbnb).
from html import escape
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
    .stButton > button { border-radius: 999px !important; font-weight: 700 !important; transition: all 0.2s ease !important; border: 1px solid #E4E4E7 !important; }
    .stButton > button[kind="primary"] { background: linear-gradient(135deg, #FF385C 0%, #E11D48 100%) !important; color: #FFFFFF !important; border: none !important; box-shadow: 0 6px 18px rgba(225, 29, 72, 0.28) !important; }
    .stButton > button[kind="primary"]:hover { transform: translateY(-2px) !important; box-shadow: 0 10px 24px rgba(225, 29, 72, 0.38) !important; }
    .vm-brand { font-family: 'Outfit', sans-serif !important; font-size: 1.75rem; font-weight: 800; background: linear-gradient(135deg, #FF385C 0%, #F97316 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; letter-spacing: -0.03em; line-height: 1.1; }
    .vm-sub { font-size: 0.72rem; font-weight: 700; color: #71717A; letter-spacing: 0.05em; }
    .vm-hero { background: linear-gradient(125deg, #18181B 0%, #27272A 48%, #BE123C 100%); color: #FFFFFF; padding: 28px 30px; border-radius: 28px; margin-bottom: 20px; box-shadow: 0 16px 40px rgba(24, 24, 27, 0.16); }
    .vm-card { background: #FFFFFF; border-radius: 24px; overflow: hidden; border: 1px solid #F4F4F5; box-shadow: 0 6px 20px rgba(24, 24, 27, 0.05); transition: transform 0.22s ease, box-shadow 0.22s ease; margin-bottom: 10px; }
    .vm-card:hover { transform: translateY(-6px); box-shadow: 0 18px 34px rgba(255, 56, 92, 0.15); }
    .vm-img { width: 100%; height: 220px; background: #F4F4F5; overflow: hidden; display: flex; align-items: center; justify-content: center; }
    .vm-img img { width: 100%; height: 100%; object-fit: cover; transition: transform 0.35s ease; }
    .vm-card:hover .vm-img img { transform: scale(1.05); }
    .vm-body { padding: 15px 17px; }
    .vm-loc { font-size: 0.75rem; color: #71717A; font-weight: 600; }
    .vm-verif { background: #ECFDF5; color: #059669; font-size: 0.7rem; font-weight: 700; padding: 3px 10px; border-radius: 999px; }
    .vm-title { font-family: 'Outfit', sans-serif !important; font-size: 1.06rem; font-weight: 700; color: #18181B; margin: 6px 0 4px; }
    .vm-price { font-family: 'Outfit', sans-serif !important; font-size: 1.28rem; font-weight: 800; color: #E11D48; }
    .vm-cmt { background: #F4F4F5; border-radius: 14px; padding: 10px 12px; margin-bottom: 8px; }
    """
    st.markdown(f"{LT}style{GT}{css}{LT}/style{GT}", unsafe_allow_html=True)


@st.dialog("Detalle de Publicación · VitalMarket", width="large")
def _modal_producto(p, es_verif):
    LT, GT = chr(60), chr(62)
    pid = p["ID"]
    c_img, c_info = st.columns([1.15, 1])
    with c_img:
        foto = str(p.get("Foto_URL", "")).strip()
        if foto:
            st.image(foto, use_container_width=True)
        else:
            st.markdown(f"{LT}div style='height:240px;background:#F4F4F5;border-radius:18px;display:flex;align-items:center;justify-content:center;font-size:4rem;'{GT}🩺{LT}/div{GT}", unsafe_allow_html=True)
        ubic = f"{p.get('Ciudad', '')}, {p.get('Pais', 'Colombia')}".strip(", ")
        st.caption(f"📍 **Ubicación:** {ubic} · **Tienda:** {p.get('Vendedor', '')} ({'✅ Verificado' if es_verif else '⭐ Nuevo'})")
    with c_info:
        st.markdown(f"### {p['Nombre']}")
        precio = N.cop(N._num(p.get("Precio", 0)))
        envio = N._num(p.get("Costo_Envio", 0)) if str(p.get("Cobra_Envio", "")).upper() == "SI" else 0
        st.markdown(f"## :red[{precio}]")
        st.caption(f"Stock: **{int(N._num(p.get('Stock', 1)))} uds** · " + (f"Envío: {N.cop(envio)}" if envio else "Envío incluido / coordinado"))
        st.write(p.get("Descripcion", "Producto certificado con compra protegida."))
        with st.form(f"modal_buy_{pid}", clear_on_submit=True):
            st.markdown("##### 🛡️ Comprar con Custodia VitalMarket")
            cant = st.number_input("Cantidad", min_value=1, max_value=max(1, int(N._num(p.get("Stock", 1)))), step=1)
            nom = st.text_input("Tu nombre completo")
            wa = st.text_input("Tu WhatsApp (con indicativo)")
            a, b = st.columns(2)
            pais_c = a.text_input("País", value="Colombia")
            ciu_c = b.text_input("Ciudad")
            dire_c = st.text_input("Dirección de entrega")
            if st.form_submit_button("GENERAR ORDEN PROTEGIDA", type="primary", use_container_width=True):
                if not (nom.strip() and wa.strip() and ciu_c.strip() and dire_c.strip()):
                    st.error("Completa todos los campos.")
                else:
                    try:
                        oid, tot, _, _ = MP.crear_orden_custodia(pid, nom, wa, pais_c, ciu_c, dire_c, cant)
                        st.session_state["orden_creada_mk"] = {"id": oid, "total": tot, "producto": p["Nombre"]}
                        st.rerun()
                    except Exception as ex:
                        st.error(str(ex))
    st.divider()
    st.markdown("##### 💬 Preguntas y comentarios")
    with st.form(f"modal_cmt_{pid}", clear_on_submit=True):
        ca, cb = st.columns([1, 2.5])
        c_aut = ca.text_input("Tu nombre", placeholder="Ej: Laura M.")
        c_txt = cb.text_input("Haz una pregunta sobre esta publicación...", placeholder="Sin teléfonos ni correos")
        if st.form_submit_button("Comentar") and c_aut.strip() and c_txt.strip():
            try:
                MP.agregar_comentario_producto(pid, c_aut, c_txt)
                st.success("✅ Comentario publicado.")
            except Exception as ex:
                st.error(str(ex))
    cmts = MP.obtener_comentarios_producto(pid)
    if not cmts:
        st.caption("Sé el primero en comentar esta publicación.")
    for cm in cmts[:8]:
        st.markdown(f"{LT}div class='vm-cmt'{GT}{LT}b{GT}{escape(cm['Autor'])}{LT}/b{GT} · {LT}span style='font-size:0.72rem;color:#71717A;'{GT}{escape(cm['Fecha_Hora'])}{LT}/span{GT}{LT}br{GT}{escape(cm['Comentario'])}{LT}/div{GT}", unsafe_allow_html=True)


def _pintar_card_vm(p, es_verif, pref):
    LT, GT = chr(60), chr(62)
    foto = str(p.get("Foto_URL", "")).strip()
    img_h = f"{LT}img src='{escape(foto)}'{GT}" if foto else f"{LT}span style='font-size:3rem;'{GT}🩺{LT}/span{GT}"
    badge = f"{LT}span class='vm-verif'{GT}✅ Verificado{LT}/span{GT}" if es_verif else f"{LT}span class='vm-loc'{GT}⭐ Nuevo{LT}/span{GT}"
    ubic = f"{p.get('Ciudad', '')}, {p.get('Pais', 'Colombia')}".strip(", ")
    precio = N.cop(N._num(p.get("Precio", 0)))
    st.markdown(
        f"{LT}div class='vm-card'{GT}{LT}div class='vm-img'{GT}{img_h}{LT}/div{GT}"
        f"{LT}div class='vm-body'{GT}"
        f"{LT}div style='display:flex;justify-content:space-between;align-items:center;'{GT}{LT}span class='vm-loc'{GT}📍 {escape(ubic)}{LT}/span{GT}{badge}{LT}/div{GT}"
        f"{LT}div class='vm-title'{GT}{escape(p['Nombre'])}{LT}/div{GT}"
        f"{LT}div class='vm-price'{GT}{precio}{LT}/div{GT}{LT}/div{GT}{LT}/div{GT}",
        unsafe_allow_html=True,
    )
    if st.button("Ver publicación y comprar", key=f"open_{pref}_{p['ID']}", use_container_width=True):
        _modal_producto(p, es_verif)


def _render_vista_comprador():
    LT, GT = chr(60), chr(62)
    if "orden_creada_mk" in st.session_state:
        oc = st.session_state["orden_creada_mk"]
        rec = MP.cuentas_recaudo()
        st.success(f"✅ Orden **{oc['id']}** generada por **{N.cop(oc['total'])}** ({oc['producto']}).")
        st.info(f"**Pago en Custodia VitalMarket:** Transfiere a Nequi: **{rec['colombia_nequi']}** · Banco: **{rec['colombia_banco']}** · Int: **{rec['internacional']}** y sube tu comprobante en **📦 Mis Órdenes** con el código **`{oc['id']}`**.")
        if st.button("Seguir explorando VitalMarket", type="primary"):
            st.session_state.pop("orden_creada_mk")
            st.rerun()

    st.markdown(
        f"{LT}div class='vm-hero'{GT}"
        f"{LT}div style='font-size:0.75rem;font-weight:800;letter-spacing:0.08em;opacity:0.9;margin-bottom:6px;'{GT}VITALMARKET · POWERED BY GERIATRÍA OS{LT}/div{GT}"
        f"{LT}div style='font-size:1.65rem;font-weight:800;line-height:1.18;'{GT}Todo para el cuidado, movilidad y bienestar en un solo lugar{LT}/div{GT}"
        f"{LT}div style='font-size:0.88rem;opacity:0.88;margin-top:6px;'{GT}Compra protegida en custodia: tu dinero está seguro hasta recibir tu pedido.{LT}/div{GT}"
        f"{LT}/div{GT}",
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns([2.3, 1.3, 1.2])
    q_busq = c1.text_input("🔍 Buscar en VitalMarket", value=st.session_state.get("vm_q_val", ""), placeholder="Ej: Pañales, silla de ruedas, Ensure...", key="vm_q_in")
    st.session_state["vm_q_val"] = q_busq
    q_ubi = c2.text_input("📍 País o Ciudad", placeholder="Ej: Colombia, Bogotá...", key="vm_ubi")
    q_cat = c3.selectbox("🏷️ Categoría", ["Todas", "Pañales", "Movilidad", "Salud", "Aseo", "Alimentación", "Otro"], key="vm_cat")

    sugs = MP.sugerencias_busqueda(q_busq)
    if sugs:
        scols = st.columns(len(sugs))
        for i, sg in enumerate(sugs):
            if scols[i].button(f"🔎 {sg}", key=f"vm_sg_{i}", use_container_width=True):
                st.session_state["vm_q_val"] = sg
                st.rerun()

    pr = N.leer("productos")
    pr = pr[(pr["Activo"].str.upper() != "NO") & (pr["Stock"].map(N._num) > 0)] if not pr.empty else pr
    vdf = N.leer("vendedores")
    vends_verif = set(vdf[vdf["Nivel_Verificacion"] == "Verificado"]["ID"].tolist()) if not vdf.empty and "Nivel_Verificacion" in vdf.columns else set()

    if pr.empty:
        st.info("Aún no hay productos publicados en VitalMarket. Si eres proveedor, entra en **🏪 Soy Vendedor** arriba a la derecha.")
        return

    df_f = pr.copy()
    if q_cat != "Todas":
        df_f = df_f[df_f["Categoria"] == q_cat]
    if q_busq.strip():
        b = q_busq.strip()
        df_f = df_f[df_f["Nombre"].str.contains(b, case=False, na=False) | df_f.get("Descripcion", df_f["Nombre"]).str.contains(b, case=False, na=False)]
    if q_ubi.strip():
        u = q_ubi.strip()
        df_f = df_f[df_f.get("Ciudad", df_f["Nombre"]).str.contains(u, case=False, na=False) | df_f.get("Pais", df_f["Nombre"]).str.contains(u, case=False, na=False)]

    if not q_busq.strip() and not q_ubi.strip() and q_cat == "Todas":
        st.markdown("#### ✨ Para ti · Recomendados y Verificados")
        pt_cols = st.columns(3)
        for idx, item in enumerate(df_f.head(3).to_dict("records")):
            with pt_cols[idx % 3]:
                _pintar_card_vm(item, item.get("ID_Vendedor") in vends_verif, "pt")
        st.markdown("#### 🛍️ Explorar publicaciones")

    if df_f.empty:
        st.warning("No hay publicaciones con ese filtro.")
    else:
        cols = st.columns(3)
        for idx, item in enumerate(df_f.to_dict("records")):
            with cols[idx % 3]:
                _pintar_card_vm(item, item.get("ID_Vendedor") in vends_verif, "all")



