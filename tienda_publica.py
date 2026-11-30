import pandas as pd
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
        raw_img = MP.obtener_bytes_drive(p.get("Foto_URL", ""))
        if raw_img:
            st.image(raw_img, use_container_width=True)
        else:
            st.markdown(f"{LT}div style='height:240px;background:#F4F4F5;border-radius:18px;display:flex;align-items:center;justify-content:center;font-size:4rem;'{GT}🩺{LT}/div{GT}", unsafe_allow_html=True)
        ubic = f"{p.get('Ciudad', '')}, {p.get('Pais', 'Colombia')}".strip(", ")
        st.caption(f"📍 **Ubicación:** {ubic} · **Tienda:** {p.get('Vendedor', '')} ({'✅ Verificado' if es_verif else '⭐ Nuevo'})")
    with c_info:
        st.markdown(f"### {p['Nombre']}")
        precio = MP.formatear_precio_pais(N._num(p.get("Precio", 0)), p.get("Pais", "Colombia"))
        envio = N._num(p.get("Costo_Envio", 0)) if str(p.get("Cobra_Envio", "")).upper() == "SI" else 0
        st.markdown(f"## :red[{precio}]")
        st.caption(f"Stock: **{int(N._num(p.get('Stock', 1)))} uds** · " + (f"Envío: {MP.formatear_precio_pais(envio, p.get("Pais", "Colombia"))}" if envio else "Envío incluido / coordinado"))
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
    pid = p["ID"]
    foto_uri = MP.obtener_data_uri_drive(p.get("Foto_URL", ""))
    img_h = f"{LT}img src='{foto_uri}'{GT}" if foto_uri.startswith("data:") else f"{LT}span style='font-size:3rem;'{GT}🩺{LT}/span{GT}"
    badge = f"{LT}span class='vm-verif'{GT}✅ Verificado{LT}/span{GT}" if es_verif else f"{LT}span class='vm-loc'{GT}⭐ Nuevo{LT}/span{GT}"
    ubic = f"{p.get('Ciudad', '')}, {p.get('Pais', 'Colombia')}".strip(", ")
    precio = MP.formatear_precio_pais(N._num(p.get("Precio", 0)), p.get("Pais", "Colombia"))
    st.markdown(
        f"{LT}a href='?vista=tienda&vm_open={pid}' target='_self' style='text-decoration:none;color:inherit;display:block;'{GT}"
        f"{LT}div class='vm-card' style='cursor:pointer;'{GT}{LT}div class='vm-img'{GT}{img_h}{LT}/div{GT}"
        f"{LT}div class='vm-body'{GT}"
        f"{LT}div style='display:flex;justify-content:space-between;align-items:center;'{GT}{LT}span class='vm-loc'{GT}📍 {escape(ubic)}{LT}/span{GT}{badge}{LT}/div{GT}"
        f"{LT}div class='vm-title'{GT}{escape(p['Nombre'])}{LT}/div{GT}"
        f"{LT}div class='vm-price'{GT}{precio}{LT}/div{GT}{LT}/div{GT}{LT}/div{GT}{LT}/a{GT}",
        unsafe_allow_html=True,
    )


def _render_vista_comprador():
    LT, GT = chr(60), chr(62)
    if "orden_creada_mk" in st.session_state:
        oc = st.session_state["orden_creada_mk"]
        rec = MP.cuentas_recaudo()
        st.success(f"✅ Orden **{oc['id']}** generada por **{MP.formato_cop(oc['total'])}** ({oc['producto']}).")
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

    c1, c2, c3, c4 = st.columns([2.1, 1.1, 1.1, 1.1])
    q_busq = c1.text_input("🔍 Buscar en VitalMarket", value=st.session_state.get("vm_q_val", ""), placeholder="Ej: Pañales, silla de ruedas, Ensure...", key="vm_q_in")
    st.session_state["vm_q_val"] = q_busq
    paises_lista = ["Todos"] + list(MP.GEOGRAFIA_MONEDA.keys())
    q_pais = c2.selectbox("🌎 País", paises_lista, key="vm_pais")
    q_ubi = c3.text_input("📍 Municipio / Ciudad", placeholder="Ej: Bogotá, Medellín...", key="vm_ubi")
    q_cat = c4.selectbox("🏷️ Categoría", ["Todas", "Pañales", "Movilidad", "Salud", "Aseo", "Alimentación", "Otro"], key="vm_cat")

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
    if q_pais != "Todos":
        df_f = df_f[df_f.get("Pais", pd.Series("Colombia", index=df_f.index)).str.lower() == q_pais.lower()]
    if q_ubi.strip():
        u = q_ubi.strip()
        df_f = df_f[df_f.get("Ciudad", df_f["Nombre"]).str.contains(u, case=False, na=False)]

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





def _render_mis_ordenes():
    st.markdown("#### 📦 Rastrear, Pagar o Confirmar mi Orden")
    oid_in = st.text_input("Escribe el código de tu orden (ej: OR-2026...)", key="vm_ord_q").strip().upper()
    if not oid_in:
        return
    od = N.leer("ordenes")
    f = od[od["ID"].str.upper() == oid_in] if not od.empty else od
    if f.empty:
        st.error("No encontramos ninguna orden con ese código.")
        return
    o = next(iter(f.to_dict("records")))
    st.info(f"**Orden:** `{o['ID']}` · **Tienda:** {o['Vendedor']} · **Total:** {MP.formato_cop(N._num(o['Total']))} · **Pago:** `{o['Estado_Pago']}` · **Envío:** `{o['Estado_Envio']}`")
    if o.get("Guia"):
        st.success(f"🚚 **Transportadora:** {o.get('Transportadora', '')} · **Guía:** `{o['Guia']}`")
    if o["Estado_Pago"] == "Pendiente comprobante":
        comp = st.file_uploader("Sube la foto o captura de tu pago", type=["png", "jpg", "jpeg", "webp"], key="vm_up_c")
        if st.button("📤 Enviar comprobante a custodia", type="primary") and comp:
            with st.spinner("Guardando comprobante en la nube..."):
                b_img, mime = MP.optimizar_imagen(comp)
                url_c = MP.subir_archivo_drive(b_img, f"COMP_{o['ID']}.jpg", mime, subcarpeta="Comprobantes")
                MP.actualizar_orden_campo(o["ID"], {"Estado_Pago": "En verificacion", "Comprobante_URL": url_c})
            st.success("✅ Comprobante recibido.")
            st.rerun()
    if o["Estado_Envio"] == "Despachado":
        if st.button("✅ Ya recibí mi pedido en buen estado", type="primary"):
            MP.actualizar_orden_campo(o["ID"], {"Estado_Envio": "Entregado - Liberar pago"})
            st.success("🎉 ¡Gracias! Entrega confirmada y pago liberado al vendedor.")
            st.rerun()


def _render_estudio_vendedor():
    vend = st.session_state.get("vendedor_auth")
    if not vend:
        st.markdown("#### 🏪 Estudio VitalMarket · Portal de Vendedores")
        m_v = st.radio("Opción", ["🔑 Iniciar sesión", "🆕 Crear cuenta de vendedor", "🔐 Recuperar contraseña"], horizontal=True, label_visibility="collapsed")
        if m_v == "🔑 Iniciar sesión":
            with st.form("vm_v_login"):
                c_mail = st.text_input("Correo electrónico")
                c_pwd = st.text_input("Contraseña", type="password")
                if st.form_submit_button("ENTRAR A MI ESTUDIO", type="primary"):
                    v_ok = MP.autenticar_vendedor(c_mail, c_pwd)
                    if v_ok:
                        st.session_state["vendedor_auth"] = v_ok
                        st.rerun()
                    else:
                        st.error("Correo o contraseña incorrectos.")
        elif m_v == "🆕 Crear cuenta de vendedor":
            st.markdown("##### Paso 1: Verifica tu correo electrónico real")
            c_v1, c_v2 = st.columns([2.2, 1])
            mail_pre = c_v1.text_input("Correo electrónico real (sin espacios)", key="reg_mail_pre")
            if c_v2.button("📧 Enviar código", type="primary", use_container_width=True, key="btn_otp_reg"):
                if not MP.correo_valido(mail_pre):
                    st.error("❌ El correo está mal escrito o tiene espacios. Ej válido: tunombre@gmail.com")
                else:
                    import notificaciones as NT, secrets as _s
                    cod_r = "".join(_s.choice("0123456789") for _ in range(6))
                    ok_m = NT.enviar_correo(U.cfg(), mail_pre.strip().lower(), "Verifica tu correo · VitalMarket by Geriatría OS", f"Tu código para crear tu cuenta de vendedor en VitalMarket es: {cod_r}")
                    if ok_m:
                        st.session_state["reg_otp_ok"] = {"mail": mail_pre.strip().lower(), "cod": cod_r}
                        st.success("📨 ¡Código enviado! Revisa tu bandeja de entrada (o Spam).")
                    else:
                        st.error(f"❌ No se pudo enviar el correo ({st.session_state.get('_smtp_err', 'revisa SMTP')}).")
            otp_reg = st.session_state.get("reg_otp_ok")
            if not otp_reg:
                st.info("👆 Primero verifica tu correo arriba para habilitar el formulario de registro.")
                return
            with st.form("vm_v_reg", clear_on_submit=True):
                cod_ing = st.text_input(f"Código de 6 dígitos enviado a {otp_reg['mail']}")
                mail = otp_reg["mail"]
                a, b = st.columns(2)
                n_t = a.text_input("Nombre de tu tienda o marca")
                tit = b.text_input("Nombre completo del representante")
                p_sel = st.selectbox("País de operación (define automáticamente la moneda de tu tienda)", list(MP.GEOGRAFIA_MONEDA.keys()), key="reg_pais_sel")
                info_p = MP.GEOGRAFIA_MONEDA[p_sel]
                st.caption(f"💱 Moneda configurada automáticamente para **{p_sel}**: **{info_p['moneda']} ({info_p['simbolo']})**")
                c, d = st.columns(2)
                dep_sel = c.selectbox("Departamento / Estado", list(info_p["regiones"].keys()), key="reg_dep_sel")
                mun_sel = d.selectbox("Ciudad / Municipio", info_p["regiones"][dep_sel], key="reg_mun_sel")
                e, f_c = st.columns(2)
                doc = e.text_input("NIT, Cédula o ID fiscal")
                wa = f_c.text_input("WhatsApp (con indicativo)")
                pais = p_sel
                ciu = f"{mun_sel} ({dep_sel})"
                g, h_c = st.columns(2)
                g.text_input("Correo verificado", value=mail, disabled=True)
                cta = h_c.text_input("Cuenta para recibir ganancias (Nequi / Banco / PayPal)")
                p1, p2 = st.columns(2)
                pwd1 = p1.text_input("Crea contraseña (mínimo 6 caracteres)", type="password")
                pwd2 = p2.text_input("Confirma tu contraseña", type="password")
                doc_file = st.file_uploader("Opcional: RUT, Cámara de Comercio o Cédula (sello ✅ Verificado)", type=["png", "jpg", "jpeg", "pdf"])
                if st.form_submit_button("CREAR MI CUENTA GRATIS", type="primary"):
                    if cod_ing.strip() != otp_reg["cod"]:
                        st.error("❌ El código de verificación del correo es incorrecto.")
                    elif not MP.correo_valido(mail):
                        st.error("Ingresa un correo electrónico real válido (ej: nombre@gmail.com).")
                    elif len(pwd1) < 6 or pwd1 != pwd2:
                        st.error("Las contraseñas deben coincidir y tener mínimo 6 caracteres.")
                    elif not (n_t.strip() and tit.strip() and doc.strip() and ciu.strip() and cta.strip()):
                        st.error("Completa todos los campos obligatorios.")
                    else:
                        try:
                            doc_url = MP.subir_archivo_drive(doc_file.getvalue(), f"KYC_{doc.strip()}_{doc_file.name}", doc_file.type or "application/octet-stream", subcarpeta="Verificacion_Vendedores") if doc_file else ""
                            vid, niv = MP.registrar_vendedor(n_t, tit, doc, pais, ciu, mail, wa, cta, pwd1, doc_url)
                            st.session_state.pop("reg_otp_ok", None)
                            st.success(f"🎉 ¡Cuenta creada ({vid})! Nivel: **{niv}**. Entra en **🔑 Iniciar sesión**.")
                        except Exception as ex:
                            st.error(str(ex))
        else:
            st.markdown("##### 🔐 Recuperación segura de cuenta")
            ident = st.text_input("Paso 1: Digita el nombre de tu tienda, tu correo o tu NIT/Cédula", key="rec_id")
            cta_enc = MP.buscar_cuenta_vendedor(ident) if ident.strip() else None
            if ident.strip() and not cta_enc:
                st.warning("No encontramos ninguna cuenta asociada a ese dato.")
            elif cta_enc:
                st.info(f"✅ Encontramos **{cta_enc['Nombre_Tienda']}** asociada al correo **{MP.enmascarar_correo(cta_enc['Correo'])}**.")
                mail_conf = st.text_input("Paso 2: Digita el correo completo por seguridad", key="rec_mail_c")
                if st.button("📧 Enviar código de verificación", type="primary"):
                    if mail_conf.strip().lower() != cta_enc["Correo"].strip().lower():
                        st.error("El correo no coincide.")
                    else:
                        ok, cod = MP.enviar_codigo_recuperacion(cta_enc)
                        if ok:
                            st.success("📨 ¡Listo! Te enviamos un código de 6 dígitos a tu correo. Revisa también Spam.")
                        else:
                            st.error("No se pudo enviar el correo (verifica smtp_usuario y smtp_clave en Secrets de esta app).")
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
        return

    c_top1, c_top2 = st.columns([3, 1])
    c_top1.success(f"🏪 **{vend['Nombre_Tienda']}** · Nivel: **{vend.get('Nivel_Verificacion', 'Basico')}** · 📍 {vend.get('Ciudad', '')}, {vend.get('Pais', '')}")
    if c_top2.button("Cerrar sesión", use_container_width=True):
        st.session_state.pop("vendedor_auth")
        st.rerun()

    st_v1, st_v2, st_v3 = st.tabs(["➕ Publicar producto", "🖼️ Mis publicaciones", "📦 Órdenes y envíos"])
    with st_v1:
        p_fotos = st.file_uploader("1. Selecciona fotos (vista previa abajo)", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True, key="vm_fotos_prev")
        if p_fotos:
            pcols = st.columns(min(4, len(p_fotos)))
            for idx_f, f_up in enumerate(p_fotos[:4]):
                pcols[idx_f].image(f_up, width=150)
        with st.form("vm_form_pub", clear_on_submit=True):
            a, b = st.columns(2)
            p_nom = a.text_input("Título de la publicación")
            p_cat = b.selectbox("Categoría", ["Pañales", "Movilidad", "Salud", "Aseo", "Alimentación", "Otro"])
            p_desc = st.text_area("Descripción detallada (sin teléfonos ni correos)", height=85)
            c, d = st.columns(2)
            mon_v = MP.GEOGRAFIA_MONEDA.get(vend.get("Pais", "Colombia"), MP.GEOGRAFIA_MONEDA["Colombia"])["moneda"]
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
        pr = N.leer("productos")
        mios = pr[(pr.get("ID_Vendedor", "") == vend["ID"]) | (pr.get("Vendedor", "") == vend["Nombre_Tienda"])] if not pr.empty else pr.iloc[0:0]
        if mios.empty:
            st.info("Aún no tienes publicaciones activas.")
        else:
            mcols = st.columns(3)
            for idx_m, item in enumerate(mios.to_dict("records")):
                with mcols[idx_m % 3]:
                    if item.get("Foto_URL"):
                        st.image(MP.obtener_data_uri_drive(item["Foto_URL"]), use_container_width=True)
                    st.markdown(f"**{item['Nombre']}** · {MP.formatear_precio_pais(N._num(item["Precio"]), item.get("Pais", "Colombia"))} · Stock: {item['Stock']}")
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
    open_pid = str(st.query_params.get("vm_open", "")).strip()
    if open_pid:
        try:
            del st.query_params["vm_open"]
        except Exception:
            pass
        pr_all = N.leer("productos")
        if not pr_all.empty and open_pid in pr_all["ID"].values:
            item_open = next(iter(pr_all[pr_all["ID"] == open_pid].to_dict("records")))
            vdf_o = N.leer("vendedores")
            verif_ids = set(vdf_o[vdf_o["Nivel_Verificacion"] == "Verificado"]["ID"].tolist()) if not vdf_o.empty and "Nivel_Verificacion" in vdf_o.columns else set()
            _modal_producto(item_open, item_open.get("ID_Vendedor") in verif_ids)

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
