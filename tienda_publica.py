# -*- coding: utf-8 -*-
# tienda_publica.py - Marketplace Geriatrico Multi-Vendedor estilo Airbnb con Custodia Escrow.
from html import escape
import streamlit as st

import marketplace_pro as MP
import nucleo as N
import nucleo_extra as X
import ui as U


def _inyectar_css_airbnb():
    LT, GT = chr(60), chr(62)
    css = """
    .ab-hero {
        background: linear-gradient(135deg, #0F172A 0%, #16325C 55%, #007AFF 100%);
        color: #FFFFFF; padding: 22px 24px; border-radius: 24px; margin-bottom: 16px;
        box-shadow: 0 12px 32px rgba(15, 23, 42, 0.14);
    }
    .ab-hero-t { font-size: 1.55rem; font-weight: 800; letter-spacing: -0.02em; margin: 0; color: #FFFFFF; }
    .ab-hero-s { font-size: 0.9rem; color: #CBD5E1; margin-top: 4px; }
    .ab-pill {
        display: inline-block; background: rgba(15, 157, 122, 0.25); color: #6EE7B7;
        border: 1px solid rgba(110, 231, 183, 0.4); font-size: 0.74rem; font-weight: 700;
        padding: 3px 10px; border-radius: 999px; margin-bottom: 8px;
    }
    .ab-card {
        background: #FFFFFF; border-radius: 20px; overflow: hidden;
        border: 1px solid rgba(60, 60, 67, 0.08); box-shadow: 0 4px 16px rgba(0, 0, 0, 0.04);
        margin-bottom: 8px;
    }
    .ab-img-wrap { width: 100%; height: 210px; background: #F1F5F9; overflow: hidden; display: flex; align-items: center; justify-content: center; }
    .ab-img-wrap img { width: 100%; height: 100%; object-fit: cover; }
    .ab-body { padding: 12px 14px; }
    .ab-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-bottom: 4px; }
    .ab-loc { font-size: 0.76rem; color: #64748B; font-weight: 600; }
    .ab-badge-v { background: #ECFDF5; color: #059669; font-size: 0.7rem; font-weight: 700; padding: 2px 8px; border-radius: 999px; }
    .ab-title { font-size: 1rem; font-weight: 700; color: #0F172A; line-height: 1.25; margin-bottom: 4px; }
    .ab-desc { font-size: 0.8rem; color: #64748B; line-height: 1.35; margin-bottom: 8px; }
    .ab-price { font-size: 1.15rem; font-weight: 800; color: #007AFF; }
    .ab-subprice { font-size: 0.74rem; color: #8E8E93; }
    """
    st.markdown(f"{LT}style{GT}{css}{LT}/style{GT}", unsafe_allow_html=True)


def _tarjeta_producto_airbnb(p, vends_verif, key_pref="cat"):
    LT, GT = chr(60), chr(62)
    pid = p["ID"]
    foto = str(p.get("Foto_URL", "")).strip()
    img_html = (
        f"{LT}img src='{escape(foto)}' alt='{escape(p['Nombre'])}'{GT}"
        if foto else f"{LT}span style='font-size:3rem;'{GT}🩺{LT}/span{GT}"
    )
    es_verif = p.get("ID_Vendedor") in vends_verif or str(p.get("Destacado", "")).upper() == "SI"
    badge = f"{LT}span class='ab-badge-v'{GT}✅ Verificado{LT}/span{GT}" if es_verif else f"{LT}span class='ab-loc'{GT}⭐ Nuevo{LT}/span{GT}"
    ubic = f"{p.get('Ciudad', '')}, {p.get('Pais', 'Colombia')}".strip(", ")
    desc = escape(str(p.get("Descripcion", ""))[:95])
    precio = N.cop(N._num(p.get("Precio", 0)))
    envio = N._num(p.get("Costo_Envio", 0)) if str(p.get("Cobra_Envio", "")).upper() == "SI" else 0
    env_txt = f"+ envío {N.cop(envio)}" if envio > 0 else "Envío incluido / coordinado"

    card = (
        f"{LT}div class='ab-card'{GT}"
        f"{LT}div class='ab-img-wrap'{GT}{img_html}{LT}/div{GT}"
        f"{LT}div class='ab-body'{GT}"
        f"{LT}div class='ab-top'{GT}{LT}span class='ab-loc'{GT}📍 {escape(ubic or 'Colombia')} · {escape(p.get('Categoria', 'Salud'))}{LT}/span{GT}{badge}{LT}/div{GT}"
        f"{LT}div class='ab-title'{GT}{escape(p['Nombre'])}{LT}/div{GT}"
        f"{LT}div class='ab-desc'{GT}{desc or 'Insumo geriátrico certificado con compra protegida.'}{LT}/div{GT}"
        f"{LT}div{GT}{LT}span class='ab-price'{GT}{precio}{LT}/span{GT} {LT}span class='ab-subprice'{GT}· {env_txt}{LT}/span{GT}{LT}/div{GT}"
        f"{LT}/div{GT}{LT}/div{GT}"
    )
    st.markdown(card, unsafe_allow_html=True)

    with st.expander(f"🛒 Comprar · {p['Nombre']}", expanded=False):
        st.caption(f"🛡️ **Compra Protegida Geriatría OS:** Tu dinero queda en custodia hasta que recibas el pedido. Vendedor: **{p.get('Vendedor', '')}**.")
        with st.form(f"buy_{key_pref}_{pid}"):
            c1, c2 = st.columns([1, 2])
            cant = c1.number_input("Cantidad", min_value=1, max_value=max(1, int(N._num(p.get("Stock", 1)))), step=1)
            nom = c2.text_input("Tu nombre completo")
            c3, c4 = st.columns(2)
            wa = c3.text_input("Tu WhatsApp (con indicativo)")
            pais_c = c4.text_input("País", value="Colombia")
            c5, c6 = st.columns(2)
            ciu_c = c5.text_input("Ciudad")
            dire_c = c6.text_input("Dirección de entrega")
            if st.form_submit_button("GENERAR ORDEN PROTEGIDA", type="primary", use_container_width=True):
                if not (nom.strip() and wa.strip() and ciu_c.strip() and dire_c.strip()):
                    st.error("Completa nombre, WhatsApp, ciudad y dirección.")
            with tab_ven:
        vend = st.session_state.get("vendedor_auth")
        if not vend:
            st.markdown("##### 🏪 Abre tu tienda gratis o inicia sesión como vendedor")
            t_in, t_reg = st.tabs(["🔑 Entrar a mi tienda", "🆕 Crear cuenta de vendedor"])
            with t_in:
                with st.form("form_ven_login"):
                    c_mail = st.text_input("Correo registrado")
                    c_pwd = st.text_input("Contraseña", type="password")
                    if st.form_submit_button("ENTRAR AL PANEL VENDEDOR", type="primary"):
                        v_ok = MP.autenticar_vendedor(c_mail, c_pwd)
                        if v_ok:
                            st.session_state["vendedor_auth"] = v_ok
                            st.rerun()
                        else:
                            st.error("Correo o contraseña incorrectos.")
            with t_reg:
                with st.form("form_ven_reg"):
                    a, b = st.columns(2)
                    n_t = a.text_input("Nombre de tu tienda o empresa")
                    tit = b.text_input("Nombre del representante")
                    c, d = st.columns(2)
                    doc = c.text_input("NIT, Cédula o ID fiscal")
                    pais = d.text_input("País", value="Colombia")
                    e, f_c = st.columns(2)
                    ciu = e.text_input("Ciudad principal")
                    wa = f_c.text_input("WhatsApp (con indicativo)")
                    g, h_c = st.columns(2)
                    mail = g.text_input("Correo electrónico")
                    cta = h_c.text_input("Cuenta donde recibirás tus ganancias (Nequi / Banco / PayPal)")
                    pwd = st.text_input("Crea una contraseña", type="password")
                    doc_file = st.file_uploader("Opcional: Sube RUT, Cámara de Comercio o Cédula para obtener insignia ✅ Verificado", type=["png", "jpg", "jpeg", "pdf"])
                    if st.form_submit_button("CREAR CUENTA DE VENDEDOR GRATIS", type="primary"):
                        if not (n_t.strip() and tit.strip() and doc.strip() and ciu.strip() and mail.strip() and cta.strip() and len(pwd) >= 5):
                            st.error("Completa todos los campos obligatorios (contraseña mínimo 5 caracteres).")
                        else:
                            try:
                                doc_url = ""
                                if doc_file:
                                    with st.spinner("Subiendo documento a Drive..."):
                                        doc_url = MP.subir_archivo_drive(doc_file.getvalue(), f"KYC_{doc.strip()}_{doc_file.name}", doc_file.type or "application/octet-stream", subcarpeta="Verificacion_Vendedores")
                                vid, niv = MP.registrar_vendedor(n_t, tit, doc, pais, ciu, mail, wa, cta, pwd, doc_url)
                                st.success(f"✅ ¡Cuenta creada ({vid})! Nivel: **{niv}**. Ya puedes iniciar sesión.")
                            except Exception as ex:
                                st.error(str(ex))
        else:
            st.success(f"🏪 Panel de **{vend['Nombre_Tienda']}** · Nivel: **{vend.get('Nivel_Verificacion', 'Basico')}** · 📍 {vend.get('Ciudad', '')}, {vend.get('Pais', '')}")
            if st.button("Cerrar sesión vendedor"):
                st.session_state.pop("vendedor_auth")
                st.rerun()

            vt1, vt2 = st.tabs(["➕ Subir Producto (500 GB Drive)", "📦 Mis Órdenes y Guías"])
            with vt1:
                with st.form("form_vendedor_prod", clear_on_submit=True):
                    a, b = st.columns(2)
                    p_nom = a.text_input("Nombre del producto o servicio")
                    p_cat = b.selectbox("Categoría", ["Pañales", "Movilidad", "Salud", "Aseo", "Alimentación", "Otro"])
                    p_desc = st.text_area("Descripción clara (sin teléfonos ni correos; protegemos tu venta)", height=90)
                    c, d = st.columns(2)
                    p_pre = c.number_input("Precio unitario (COP)", min_value=1000.0, step=1000.0)
                    p_stk = d.number_input("Unidades disponibles (Stock)", min_value=1, step=1, value=10)
                    p_foto = st.file_uploader("Foto del producto (se guarda en Google Drive)", type=["png", "jpg", "jpeg", "webp"])
                    e, f_e = st.columns(2)
                    p_env = e.checkbox("Cobrar envío adicional")
                    p_cenv = f_e.number_input("Valor envío (COP)", min_value=0.0, step=1000.0)
                    if st.form_submit_button("PUBLICAR EN MARKETPLACE", type="primary"):
                        if not (p_nom.strip() and p_desc.strip() and p_foto):
                            st.error("Nombre, descripción y foto son obligatorios.")
                        else:
                            try:
                                with st.spinner("Optimizando y subiendo foto a Google Drive..."):
                                    b_img, mime = MP.optimizar_imagen(p_foto)
                                    f_url = MP.subir_archivo_drive(b_img, f"PROD_{vend['ID']}_{p_foto.name}", mime, subcarpeta="Productos")
                                pid = MP.publicar_producto_vendedor(vend, p_nom, p_cat, p_desc, p_pre, p_stk, f_url, p_env, p_cenv)
                                st.success(f"🎉 ¡Producto publicado con éxito ({pid})!")
                            except Exception as ex:
                                st.error(str(ex))
            with vt2:
                od = N.leer("ordenes")
                mis_od = od[od["ID_Vendedor"] == vend["ID"]] if not od.empty and "ID_Vendedor" in od.columns else od.iloc[0:0]
                if mis_od.empty:
                    st.info("Aún no tienes órdenes registradas.")
                else:
                    U.tabla(mis_od[["ID", "Cantidad", "Total", "Comision", "Neto_Vendedor", "Estado_Pago", "Estado_Envio", "Guia", "Comprador"]])
                    sel_o = st.selectbox("Actualizar despacho de orden", mis_od["ID"].tolist())
                    with st.form("form_despacho_ven"):
                        tr = st.text_input("Transportadora (Servientrega, Coordinadora, Interrapidísimo, DHL...)")
                        gu = st.text_input("Número de guía")
                        if st.form_submit_button("GUARDAR GUÍA DE DESPACHO", type="primary"):
                            if tr.strip() and gu.strip():
                                MP.actualizar_orden_campo(sel_o, {"Transportadora": tr.strip(), "Guia": gu.strip(), "Estado_Envio": "Despachado"})
                                st.success("✅ Guía registrada.")
                                st.rerun()


if __name__ == "__main__":
    st.set_page_config(page_title="Marketplace · Geriatría OS", page_icon="🛍", layout="wide")
    cfg = U.cfg()
    N.conectar(cfg)
    render_marketplace_publico()
