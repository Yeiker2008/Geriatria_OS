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
    html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif !important; }
    .vm-nav {
        background: #FFFFFF; border-radius: 22px; padding: 14px 20px; margin-bottom: 16px;
        border: 1px solid rgba(99, 102, 241, 0.14); box-shadow: 0 6px 24px rgba(15, 23, 42, 0.05);
        display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;
    }
    .vm-brand { font-size: 1.45rem; font-weight: 800; background: linear-gradient(135deg, #FF385C 0%, #6366F1 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; letter-spacing: -0.03em; }
    .vm-sub { font-size: 0.72rem; font-weight: 700; color: #64748B; letter-spacing: 0.03em; }
    .vm-hero {
        background: linear-gradient(125deg, #1E1B4B 0%, #4338CA 52%, #FF385C 100%);
        color: #FFFFFF; padding: 24px 26px; border-radius: 26px; margin-bottom: 18px;
        box-shadow: 0 14px 36px rgba(99, 102, 241, 0.22);
    }
    .vm-card {
        background: #FFFFFF; border-radius: 22px; overflow: hidden;
        border: 1px solid rgba(15, 23, 42, 0.07); box-shadow: 0 4px 18px rgba(15, 23, 42, 0.05);
        transition: transform 0.22s ease, box-shadow 0.22s ease; margin-bottom: 10px;
    }
    .vm-card:hover { transform: translateY(-5px); box-shadow: 0 16px 32px rgba(255, 56, 92, 0.14); }
    .vm-img { width: 100%; height: 215px; background: #F8FAFC; overflow: hidden; display: flex; align-items: center; justify-content: center; }
    .vm-img img { width: 100%; height: 100%; object-fit: cover; transition: transform 0.3s ease; }
    .vm-card:hover .vm-img img { transform: scale(1.04); }
    .vm-body { padding: 14px 16px; }
    .vm-loc { font-size: 0.75rem; color: #64748B; font-weight: 600; }
    .vm-verif { background: #ECFDF5; color: #059669; font-size: 0.7rem; font-weight: 700; padding: 3px 9px; border-radius: 999px; }
    .vm-title { font-size: 1.02rem; font-weight: 700; color: #0F172A; margin: 5px 0 4px; line-height: 1.25; }
    .vm-price { font-size: 1.2rem; font-weight: 800; color: #FF385C; }
    .vm-cmt { background: #F8FAFC; border-radius: 14px; padding: 10px 12px; margin-bottom: 8px; border: 1px solid #E2E8F0; }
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
            st.markdown(f"{LT}div style='height:240px;background:#F1F5F9;border-radius:18px;display:flex;align-items:center;justify-content:center;font-size:4rem;'{GT}🩺{LT}/div{GT}", unsafe_allow_html=True)
        ubic = f"{p.get('Ciudad', '')}, {p.get('Pais', 'Colombia')}".strip(", ")
        badge = "✅ Comercio Verificado" if es_verif else "⭐ Vendedor Registrado"
        st.caption(f"📍 **Ubicación:** {ubic} · **Tienda:** {p.get('Vendedor', '')} ({badge})")

    with c_info:
        st.markdown(f"### {p['Nombre']}")
        precio = N.cop(N._num(p.get("Precio", 0)))
        envio = N._num(p.get("Costo_Envio", 0)) if str(p.get("Cobra_Envio", "")).upper() == "SI" else 0
        st.markdown(f"## :red[{precio}]")
        st.caption(f"Stock disponible: **{int(N._num(p.get('Stock', 1)))} uds** · " + (f"Envío: {N.cop(envio)}" if envio else "Envío incluido / coordinado"))
        st.write(p.get("Descripcion", "Producto certificado con compra protegida en custodia."))

        with st.form(f"modal_buy_{pid}", clear_on_submit=True):
            st.markdown("##### 🛡️ Comprar con Custodia VitalMarket")
            cant = st.number_input("Cantidad", min_value=1, max_value=max(1, int(N._num(p.get("Stock", 1)))), step=1)
            nom = st.text_input("Tu nombre completo")
            wa = st.text_input("Tu WhatsApp (con indicativo)")
            a, b = st.columns(2)
            pais_c = a.text_input("País", value="Colombia")
            ciu_c = b.text_input("Ciudad")
            dire_c = st.text_input("Dirección exacta de entrega")
            if st.form_submit_button("GENERAR ORDEN PROTEGIDA", type="primary", use_container_width=True):
                if not (nom.strip() and wa.strip() and ciu_c.strip() and dire_c.strip()):
                    st.error("Completa todos los campos de envío.")
                else:
                    try:
                        oid, tot, _, _ = MP.crear_orden_custodia(pid, nom, wa, pais_c, ciu_c, dire_c, cant)
                        st.session_state["orden_creada_mk"] = {"id": oid, "total": tot, "producto": p["Nombre"]}
                        st.rerun()
                    except Exception as ex:
                        st.error(str(ex))

    st.divider()
    st.markdown("##### 💬 Preguntas y comentarios de la publicación")
    with st.form(f"modal_cmt_{pid}", clear_on_submit=True):
        ca, cb = st.columns([1, 2.5])
        c_aut = ca.text_input("Tu nombre", placeholder="Ej: Laura M.")
        c_txt = cb.text_input("Escribe una pregunta sobre el producto...", placeholder="¿Tienen disponibilidad inmediata? (No incluir teléfonos)")
        if st.form_submit_button("Publicar comentario"):
            if c_aut.strip() and c_txt.strip():
                try:
                    MP.agregar_comentario_producto(pid, c_aut, c_txt)
                    st.success("✅ Comentario publicado.")
                except Exception as ex:
                    st.error(str(ex))
    cmts = MP.obtener_comentarios_producto(pid)
    if not cmts:
        st.caption("Aún no hay preguntas en esta publicación. ¡Sé el primero en comentar!")
    else:
        for cm in cmts[:8]:
            st.markdown(f"{LT}div class='vm-cmt'{GT}{LT}b{GT}{escape(cm['Autor'])}{LT}/b{GT} · {LT}span style='font-size:0.72rem;color:#94A3B8;'{GT}{escape(cm['Fecha_Hora'])}{LT}/span{GT}{LT}br{GT}{escape(cm['Comentario'])}{LT}/div{GT}", unsafe_allow_html=True)
    st_v1, st_v2, st_v3 = st.tabs(["➕ Publicar producto", "🖼️ Mis publicaciones", "📦 Órdenes y envíos"])
    with st_v1:
        p_fotos = st.file_uploader("1. Selecciona fotos (vista previa abajo)", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True, key="vm_fotos_prev")
        if p_fotos:
            pcols = st.columns(min(4, len(p_fotos)))
            for idx_f, f_up in enumerate(p_fotos[:4]):
                pcols[idx_f].image(f_up, caption=f_up.name, use_container_width=True)
        with st.form("vm_form_pub", clear_on_submit=True):
            a, b = st.columns(2)
            p_nom = a.text_input("Título de la publicación")
            p_cat = b.selectbox("Categoría", ["Pañales", "Movilidad", "Salud", "Aseo", "Alimentación", "Otro"])
            p_desc = st.text_area("Descripción detallada (sin teléfonos ni correos)", height=85)
            c, d = st.columns(2)
            p_pre = c.number_input("Precio (COP)", min_value=1000.0, step=1000.0)
            p_stk = d.number_input("Stock disponible", min_value=1, step=1, value=10)
            e, f_e = st.columns(2)
            p_env = e.checkbox("Cobrar envío adicional")
            p_cenv = f_e.number_input("Costo envío (COP)", min_value=0.0, step=1000.0)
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
        pr = N.leer("productos")
        mios = pr[pr["ID_Vendedor"] == vend["ID"]] if not pr.empty and "ID_Vendedor" in pr.columns else pr.iloc[0:0]
        if mios.empty:
            st.info("Aún no tienes publicaciones activas.")
        else:
            mcols = st.columns(3)
            for idx_m, item in enumerate(mios.to_dict("records")):
                with mcols[idx_m % 3]:
                    if item.get("Foto_URL"):
                        st.image(item["Foto_URL"], use_container_width=True)
                    st.markdown(f"**{item['Nombre']}** · {N.cop(N._num(item['Precio']))} · Stock: {item['Stock']}")
    with st_v3:
        od = N.leer("ordenes")
        mis_od = od[od["ID_Vendedor"] == vend["ID"]] if not od.empty and "ID_Vendedor" in od.columns else od.iloc[0:0]
        if mis_od.empty:
            st.info("Aún no tienes ventas registradas.")
        else:
            U.tabla(mis_od[["ID", "Cantidad", "Total", "Comision", "Neto_Vendedor", "Estado_Pago", "Estado_Envio", "Guia"]])
            sel_o = st.selectbox("Orden a despachar", mis_od["ID"].tolist())
            with st.form("vm_desp"):
                tr = st.text_input("Transportadora")
                gu = st.text_input("Número de guía")
                if st.form_submit_button("GUARDAR GUÍA", type="primary") and tr.strip() and gu.strip():
                    MP.actualizar_orden_campo(sel_o, {"Transportadora": tr.strip(), "Guia": gu.strip(), "Estado_Envio": "Despachado"})
                    st.success("✅ Guía guardada.")
                    st.rerun()


def render_marketplace_publico():
    _inyectar_tema_vitalmarket()
    LT, GT = chr(60), chr(62)
    modo = st.session_state.setdefault("vm_modo", "comprar")
    c_logo, c_b1, c_b2, c_b3 = st.columns([2.4, 1, 1, 1.1])
    c_logo.markdown(f"{LT}div class='vm-brand'{GT}VitalMarket{LT}/div{GT}{LT}div class='vm-sub'{GT}POWERED BY GERIATRÍA OS · COMPRA PROTEGIDA{LT}/div{GT}", unsafe_allow_html=True)
    if c_b1.button("✨ Explorar", type="primary" if modo == "comprar" else "secondary", use_container_width=True):
        st.session_state["vm_modo"] = "comprar"
        st.rerun()
    if c_b2.button("📦 Mis Órdenes", type="primary" if modo == "ordenes" else "secondary", use_container_width=True):
        st.session_state["vm_modo"] = "ordenes"
        st.rerun()
    if c_b3.button("🏪 Soy Vendedor", type="primary" if modo == "vendedor" else "secondary", use_container_width=True):
        st.session_state["vm_modo"] = "vendedor"
        st.rerun()
    st.markdown("---")
    if modo == "comprar":
        _render_vista_comprador()
    elif modo == "ordenes":
        _render_mis_ordenes()
    else:
        _render_estudio_vendedor()


if __name__ == "__main__":
    st.set_page_config(page_title="VitalMarket · by Geriatría OS", page_icon="🛍️", layout="wide")
    cfg = U.cfg()
    N.conectar(cfg)
    render_marketplace_publico()
