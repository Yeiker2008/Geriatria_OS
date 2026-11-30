# -*- coding: utf-8 -*-
"""vistas_extra.py · Pantallas nuevas de Geriatría OS (mismo estilo que vistas_owner.py).

Geriátrico : pagina_protocolos
Propietario: pagina_directorio, pagina_marketplace, pagina_referidos
Requiere nucleo_extra importado antes (registra las tablas)."""
import pandas as pd
import streamlit as st

import nucleo as N
import nucleo_extra as X
import protocolos_base as PB
import notificaciones as NT
import ui as U
from ui import KW, chip, h


def _exigir_owner():
    if st.session_state.get("rol") != "Propietario":
        st.error("⛔ Acceso restringido exclusivamente a propietarios.")
        st.stop()


def _es_admin():
    return st.session_state.get("rol") == N.R_ADMIN


# ══════════════════════════════════════════════════════════════
# GERIÁTRICO · Protocolos y emergencias
# ══════════════════════════════════════════════════════════════
def pagina_protocolos():
    LT, GT = chr(60), chr(62)
    U.banner("Admin", "Protocolos y emergencias", "Guías clínicas estandarizadas y líneas de respuesta inmediata.")
    a, b = st.columns(2)
    ciudad = a.text_input("Ciudad", value=st.session_state.get("ciudad_geri", "Bogotá"), key="pe_ciudad")
    entidad = b.text_input("Entidad reguladora (EPS, Secretaría de Salud…) — opcional", key="pe_entidad")
    st.session_state["ciudad_geri"] = ciudad.strip()
    t1, t2 = st.tabs(["📋 Protocolos Clínicos", "🚨 Líneas de Emergencia"])

    colores_cat = {
        "Emergencia médica": ("#DC2626", "#FEE2E2", "🚑"),
        "Caídas": ("#EA580C", "#FFEDD5", "⚠️"),
        "Úlceras por presión": ("#007AFF", "#E6F0FE", "🩹"),
        "Medicamentos": ("#0F9D7A", "#E3F6EF", "💊"),
        "Evacuación": ("#D97706", "#FEF3C7", "🧯"),
        "Infecciones": ("#7C3AED", "#EDE9FE", "🛡️"),
        "General": ("#16325C", "#E8EEF7", "📘"),
    }

    with t1:
        cats = ["General", "Caídas", "Úlceras por presión", "Emergencia médica", "Evacuación", "Medicamentos", "Infecciones", "Otro"]
        cat = st.selectbox("Filtrar por especialidad o área", ["Todas"] + cats, key="pe_cat")
        lista = PB.protocolos_con_base(ciudad.strip(), entidad.strip(), "" if cat == "Todas" else cat)

        if any(p.get("_es_plantilla") for p in lista):
            c_info, c_btn = st.columns([3, 1.4])
            c_info.info("📚 Visualizando los **protocolos base estándar** de Geriatría OS.")
            if _es_admin() and c_btn.button("📥 Adoptar en mi sede", type="primary", key="pe_seed_proto", **KW):
                n_creados = PB.sembrar_protocolos_base(st.session_state.usuario, ciudad.strip())
                U.flash("ok", f"✅ Se guardaron {n_creados} protocolos en su sede.")
                st.rerun()

        if not lista:
            st.info("No hay protocolos registrados para este filtro.")
        else:
            for p in lista:
                col_p, bg_p, ico_p = colores_cat.get(p.get("Categoria", "General"), ("#007AFF", "#E6F0FE", "📋"))
                ent_txt = f" · {h(p['Entidad'])}" if p.get("Entidad") else ""
                base_badge = " · Estándar OS" if p.get("_es_plantilla") else f" · v{h(str(p.get('Version', '1')))}"
                card_hdr = (
                    f"{LT}div style='background:#FFFFFF;border-radius:18px;padding:16px 18px;margin-bottom:10px;"
                    f"border-left:5px solid {col_p};box-shadow:0 3px 14px rgba(0,0,0,0.04);'{GT}"
                    f"{LT}div style='display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:6px;'{GT}"
                    f"{LT}span style='background:{bg_p};color:{col_p};font-weight:700;font-size:0.75rem;padding:4px 10px;border-radius:999px;'{GT}"
                    f"{ico_p} {h(p.get('Categoria', 'General'))}{ent_txt}{LT}/span{GT}"
                    f"{LT}span style='font-size:0.74rem;color:#8E8E93;font-weight:600;'{GT}{h(p.get('Ciudad', 'Todas'))}{base_badge}{LT}/span{GT}"
                    f"{LT}/div{GT}"
                    f"{LT}div style='font-size:1.05rem;font-weight:700;color:#1C1C1E;letter-spacing:-0.01em;'{GT}{h(p['Titulo'])}{LT}/div{GT}"
                    f"{LT}/div{GT}"
                )
                st.markdown(card_hdr, unsafe_allow_html=True)
                st.markdown(p["Contenido"])
                st.markdown(f"{LT}hr style='border:none;border-top:1px solid rgba(60,60,67,0.08);margin:8px 0 16px;'{GT}", unsafe_allow_html=True)

        if _es_admin():
            v = U.ver("pe_proto")
            with st.form(f"form_proto_{v}"):
                st.markdown("##### ➕ Crear nuevo protocolo institucional")
                tit = st.text_input("Título del protocolo", key=f"pp_t_{v}")
                c1, c2, c3 = st.columns(3)
                cat_n = c1.selectbox("Categoría", cats, key=f"pp_c_{v}")
                ciu_n = c2.text_input("Ciudad (vacío = todas)", value=ciudad.strip(), key=f"pp_ci_{v}")
                ent_n = c3.text_input("Entidad (vacío = todas)", value=entidad.strip(), key=f"pp_e_{v}")
                txt = st.text_area("Pasos y contenido clínico", height=180, key=f"pp_x_{v}")
                if st.form_submit_button("GUARDAR PROTOCOLO", type="primary", **KW):
                    if not tit.strip() or not txt.strip():
                        st.error("Título y contenido son obligatorios.")
                    else:
                        X.guardar_protocolo(tit.strip(), txt.strip(), st.session_state.usuario, cat_n, ciu_n.strip(), ent_n.strip())
                        N.log(st.session_state.usuario, "PROTOCOLO", tit.strip())
                        U.flash("ok", "✅ Protocolo guardado.")
                        U.nueva_version("pe_proto")
                        st.rerun()

    with t2:
        em = PB.emergencias_con_base(ciudad.strip())
        if not em:
            st.info("No hay números cargados para esta ciudad.")
        else:
            for i in range(0, len(em), 2):
                cols = st.columns(2)
                for col, e in zip(cols, em[i:i+2]):
                    tel_clean = "".join(c for c in str(e["Telefono"]) if c.isdigit() or c == "+")
                    es_crit = str(e["Telefono"]).strip() in ("123", "119", "132")
                    accent = "#DC2626" if es_crit else "#007AFF"
                    badge_bg = "#FEE2E2" if es_crit else "#E6F0FE"
                    nota = h(e.get("Notas", "")) or "Atención inmediata"
                    card_em = (
                        f"{LT}div style='background:#FFFFFF;border-radius:18px;padding:16px;margin-bottom:12px;"
                        f"border:1px solid rgba(60,60,67,0.1);box-shadow:0 3px 12px rgba(0,0,0,0.04);'{GT}"
                        f"{LT}div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;'{GT}"
                        f"{LT}span style='background:{badge_bg};color:{accent};font-size:0.72rem;font-weight:700;padding:3px 9px;border-radius:999px;'{GT}"
                        f"📍 {h(e.get('Ciudad', 'Nacional'))}{LT}/span{GT}"
                        f"{LT}span style='font-size:1.35rem;font-weight:800;color:{accent};'{GT}{h(e['Telefono'])}{LT}/span{GT}"
                        f"{LT}/div{GT}"
                        f"{LT}div style='font-weight:700;font-size:0.96rem;color:#1C1C1E;margin-bottom:3px;'{GT}{h(e['Servicio'])}{LT}/div{GT}"
                        f"{LT}div style='font-size:0.78rem;color:#8E8E93;margin-bottom:12px;'{GT}{nota}{LT}/div{GT}"
                        f"{LT}a href='tel:{tel_clean}' style='display:block;text-align:center;background:{accent};color:#FFFFFF;"
                        f"font-weight:700;font-size:0.88rem;padding:10px 12px;border-radius:12px;text-decoration:none;'{GT}"
                        f"📞 Llamar ahora · {h(e['Telefono'])}{LT}/a{GT}"
                        f"{LT}/div{GT}"
                    )
                    col.markdown(card_em, unsafe_allow_html=True)

        st.caption("Verifique siempre las líneas locales vigentes con su Secretaría de Salud.")
        if _es_admin():
            v = U.ver("pe_em")
            with st.form(f"form_em_{v}"):
                st.markdown("##### ➕ Añadir línea de emergencia")
                a, b = st.columns(2)
                sv = a.text_input("Entidad o servicio (ej: Ambulancia EPS)", key=f"em_s_{v}")
                tl = b.text_input("Teléfono", key=f"em_t_{v}")
                nt = st.text_input("Detalle o cobertura (opcional)", key=f"em_n_{v}")
                if st.form_submit_button("GUARDAR LÍNEA", type="primary", **KW):
                    if not sv.strip() or not tl.strip():
                        st.error("Servicio y teléfono son obligatorios.")
                    else:
                        N.agregar("emergencias", {"ID": N.nueva_id("EM"), "Ciudad": ciudad.strip(), "Servicio": sv.strip(), "Telefono": tl.strip(),
                                                  "Notas": nt.strip(), "Orden": len(em), "Activo": "SI"})
                        U.flash("ok", "✅ Línea añadida.")
                        U.nueva_version("pe_em")
                        st.rerun()


# ══════════════════════════════════════════════════════════════
# PROPIETARIO · Directorio de hogares (estilo seniior.co)
# ══════════════════════════════════════════════════════════════
def pagina_directorio():
    _exigir_owner()
    U.banner("Owner", "Directorio de hogares geriátricos", "Catálogo propio con recomendación según lo que necesita cada familia.")
    t1, t2 = st.tabs(["⭐ Recomendar", "🗂 Gestionar hogares"])

    with t1:
        a, b = st.columns(2)
        ciudad = a.text_input("Ciudad", key="dir_ciudad")
        presup = b.number_input("Presupuesto mensual máximo (COP, 0 = sin límite)", min_value=0.0, step=100000.0, key="dir_pres")
        servs = st.text_input("Servicios que necesita (separados por coma: Alzheimer, fisioterapia, 24 horas)", key="dir_serv")
        req = [x.strip() for x in servs.split(",") if x.strip()]
        res = X.recomendar_hogares(ciudad.strip(), presup or None, req, top=10)
        if not res:
            st.info("No hay hogares para estos filtros. Añádalos en **Gestionar hogares**.")
        for i, r in enumerate(res, 1):
            wa = U.wa_link(r["WhatsApp"] or r["Telefono"], f"Hola, vi {r['Nombre']} en Geriatría OS y quiero información.")
            dest = chip("Destacado", "ok") if str(r["Destacado"]).upper() == "SI" else ""
            st.markdown(U.bloque(f"<div class='ficha'><div class='avatar'>{i}</div><div><div class='nom'>{h(r['Nombre'])} {dest}</div>"
                                 f"<div class='sub2'>{h(r['Ciudad'])} · {h(r['Barrio'])} · desde {N.cop(r['Tarifa_Desde'])}/mes · cupos: {h(r['Cupos'])}</div>"
                                 f"<div class='sub2'>{h(r['Servicios'])}</div></div></div>"), unsafe_allow_html=True)
            if wa:
                st.markdown(f"[💬 Contactar por WhatsApp]({wa})")
        st.caption("Orden = destacados + puntaje interno + puntualidad de pago + ajuste a lo que busca la familia (presupuesto, servicios, cupos).")

    with t2:
        df = N.leer("directorio_hogares")
        if not df.empty:
            U.tabla(df.drop(columns=["Foto_URL"]))
        v = U.ver("dir_new")
        with st.form(f"form_dir_{v}"):
            st.markdown("##### ➕ Añadir hogar")
            a, b, c = st.columns(3)
            nom = a.text_input("Nombre", key=f"d_n_{v}")
            ciu = b.text_input("Ciudad", key=f"d_c_{v}")
            bar = c.text_input("Barrio", key=f"d_b_{v}")
            a, b, c = st.columns(3)
            tar = a.number_input("Tarifa desde (COP/mes)", min_value=0.0, step=100000.0, key=f"d_t_{v}")
            cup = b.number_input("Cupos disponibles", min_value=0, step=1, key=f"d_cu_{v}")
            pun = c.number_input("Puntaje interno (0-100)", min_value=0.0, max_value=100.0, value=50.0, key=f"d_p_{v}")
            sv = st.text_input("Servicios (separados por coma)", key=f"d_s_{v}")
            a, b, c = st.columns(3)
            tel = a.text_input("Teléfono", key=f"d_tl_{v}")
            wa = b.text_input("WhatsApp", key=f"d_w_{v}")
            dest = c.checkbox("Destacado (pagó por aparecer primero)", key=f"d_d_{v}")
            if st.form_submit_button("GUARDAR HOGAR", type="primary", **KW):
                if not nom.strip():
                    st.error("El nombre es obligatorio.")
                else:
                    N.agregar("directorio_hogares", {"Codigo": N.nueva_id("HG"), "Nombre": nom.strip(), "Ciudad": ciu.strip(), "Barrio": bar.strip(),
                                                     "Tarifa_Desde": tar, "Servicios": sv.strip(), "Cupos": cup, "Destacado": "SI" if dest else "NO",
                                                     "Puntaje_Interno": pun, "Telefono": tel.strip(), "WhatsApp": wa.strip(), "Foto_URL": "", "Activo": "SI"})
                    N.log_control(st.session_state.usuario, "DIRECTORIO_ALTA", nom.strip())
                    U.flash("ok", "✅ Hogar añadido.")
                    U.nueva_version("dir_new")
                    st.rerun()
        if not df.empty:
            sel = st.selectbox("Activar / desactivar un hogar", df["Codigo"].tolist(), format_func=lambda c: df[df["Codigo"] == c].iloc[0]["Nombre"], key="dir_tog")
            fila = df[df["Codigo"] == sel].iloc[0]
            if st.button("Desactivar" if fila["Activo"] != "NO" else "Activar", key="dir_tog_b"):
                N.actualizar("directorio_hogares", "Codigo", sel, {"Activo": "NO" if fila["Activo"] != "NO" else "SI"})
                st.rerun()


# ══════════════════════════════════════════════════════════════
# PROPIETARIO · Marketplace (productos, órdenes, comisión)
# ══════════════════════════════════════════════════════════════
def pagina_marketplace():
    import owner_marketplace as OM
    OM.render_owner_mk()


def pagina_directorio():
    _exigir_owner()
    U.banner("Owner", "Directorio de hogares geriátricos", "Catálogo propio con recomendación según lo que necesita cada familia.")
    t1, t2 = st.tabs(["⭐ Recomendar", "🗂 Gestionar hogares"])

    with t1:
        a, b = st.columns(2)
        ciudad = a.text_input("Ciudad", key="dir_ciudad")
        presup = b.number_input("Presupuesto mensual máximo (COP, 0 = sin límite)", min_value=0.0, step=100000.0, key="dir_pres")
        servs = st.text_input("Servicios que necesita (separados por coma: Alzheimer, fisioterapia, 24 horas)", key="dir_serv")
        req = [x.strip() for x in servs.split(",") if x.strip()]
        res = X.recomendar_hogares(ciudad.strip(), presup or None, req, top=10)
        if not res:
            st.info("No hay hogares para estos filtros. Añádalos en **Gestionar hogares**.")
        for i, r in enumerate(res, 1):
            wa = U.wa_link(r["WhatsApp"] or r["Telefono"], f"Hola, vi {r['Nombre']} en Geriatría OS y quiero información.")
            dest = chip("Destacado", "ok") if str(r["Destacado"]).upper() == "SI" else ""
            st.markdown(U.bloque(f"<div class='ficha'><div class='avatar'>{i}</div><div><div class='nom'>{h(r['Nombre'])} {dest}</div>"
                                 f"<div class='sub2'>{h(r['Ciudad'])} · {h(r['Barrio'])} · desde {N.cop(r['Tarifa_Desde'])}/mes · cupos: {h(r['Cupos'])}</div>"
                                 f"<div class='sub2'>{h(r['Servicios'])}</div></div></div>"), unsafe_allow_html=True)
            if wa:
                st.markdown(f"[💬 Contactar por WhatsApp]({wa})")
        st.caption("Orden = destacados + puntaje interno + puntualidad de pago + ajuste a lo que busca la familia (presupuesto, servicios, cupos).")

    with t2:
        df = N.leer("directorio_hogares")
        if not df.empty:
            U.tabla(df.drop(columns=["Foto_URL"]))
        v = U.ver("dir_new")
        with st.form(f"form_dir_{v}"):
            st.markdown("##### ➕ Añadir hogar")
            a, b, c = st.columns(3)
            nom = a.text_input("Nombre", key=f"d_n_{v}")
            ciu = b.text_input("Ciudad", key=f"d_c_{v}")
            bar = c.text_input("Barrio", key=f"d_b_{v}")
            a, b, c = st.columns(3)
            tar = a.number_input("Tarifa desde (COP/mes)", min_value=0.0, step=100000.0, key=f"d_t_{v}")
            cup = b.number_input("Cupos disponibles", min_value=0, step=1, key=f"d_cu_{v}")
            pun = c.number_input("Puntaje interno (0-100)", min_value=0.0, max_value=100.0, value=50.0, key=f"d_p_{v}")
            sv = st.text_input("Servicios (separados por coma)", key=f"d_s_{v}")
            a, b, c = st.columns(3)
            tel = a.text_input("Teléfono", key=f"d_tl_{v}")
            wa = b.text_input("WhatsApp", key=f"d_w_{v}")
            dest = c.checkbox("Destacado (pagó por aparecer primero)", key=f"d_d_{v}")
            if st.form_submit_button("GUARDAR HOGAR", type="primary", **KW):
                if not nom.strip():
                    st.error("El nombre es obligatorio.")
                else:
                    N.agregar("directorio_hogares", {"Codigo": N.nueva_id("HG"), "Nombre": nom.strip(), "Ciudad": ciu.strip(), "Barrio": bar.strip(),
                                                     "Tarifa_Desde": tar, "Servicios": sv.strip(), "Cupos": cup, "Destacado": "SI" if dest else "NO",
                                                     "Puntaje_Interno": pun, "Telefono": tel.strip(), "WhatsApp": wa.strip(), "Foto_URL": "", "Activo": "SI"})
                    N.log_control(st.session_state.usuario, "DIRECTORIO_ALTA", nom.strip())
                    U.flash("ok", "✅ Hogar añadido.")
                    U.nueva_version("dir_new")
                    st.rerun()
        if not df.empty:
            sel = st.selectbox("Activar / desactivar un hogar", df["Codigo"].tolist(), format_func=lambda c: df[df["Codigo"] == c].iloc[0]["Nombre"], key="dir_tog")
            fila = df[df["Codigo"] == sel].iloc[0]
            if st.button("Desactivar" if fila["Activo"] != "NO" else "Activar", key="dir_tog_b"):
                N.actualizar("directorio_hogares", "Codigo", sel, {"Activo": "NO" if fila["Activo"] != "NO" else "SI"})
                st.rerun()


# ══════════════════════════════════════════════════════════════
# PROPIETARIO · Marketplace (productos, órdenes, comisión)
# ══════════════════════════════════════════════════════════════
def pagina_marketplace():
    import marketplace_pro as MP
    U.cabecera("Marketplace", "Gestión de compras protegidas, comprobantes y liquidación a vendedores.")
    t1, t2, t3 = st.tabs(["🛍 Productos", "📦 Órdenes y Custodia", "🏪 Vendedores"])
    with t1:
        pr = MP.leer_tabla_cache("productos")
        if pr.empty:
            st.info("Sin productos en catálogo.")
        else:
            U.tabla(pr[[c for c in ("ID", "Vendedor", "Nombre", "Categoria", "Precio", "Stock", "Pais", "Ciudad", "Activo") if c in pr.columns]])

    with t2:
        od = MP.leer_tabla_cache("ordenes")
        if od.empty:
            st.info("Aún no hay órdenes en VitalMarket.")
        else:
            od = od.iloc[::-1]
            k1, k2, k3 = st.columns(3)
            k1.metric("📦 Órdenes totales", len(od))
            k2.metric("💰 Volumen total", N.cop(sum(N._num(x) for x in od["Total"])))
            k3.metric("🏆 Comisiones socios", N.cop(sum(N._num(x) for x in od["Comision"])))

            ep_s = od["Estado_Pago"].astype(str)
            ee_s = od["Estado_Envio"].astype(str)
            df_verif = od[ep_s.str.contains("Pendiente|verificacion", case=False, na=False)]
            df_liq_ok = od[ep_s.str.contains("Liquidado", case=False, na=False)]
            df_por_pagar = od[(~ep_s.str.contains("Pendiente|verificacion|Liquidado", case=False, na=False)) & (ee_s.str.contains("Entregado", case=False, na=False))]
            df_camino = od[(~ep_s.str.contains("Pendiente|verificacion|Liquidado", case=False, na=False)) & (~ee_s.str.contains("Entregado", case=False, na=False))]

            sec = st.radio(
                "Sección",
                [
                    f"🟡 Por verificar pago ({len(df_verif)})",
                    f"🔵 En camino / Por entregar ({len(df_camino)})",
                    f"🟠 Listas para pagar al vendedor ({len(df_por_pagar)})",
                    f"🟢 Historial ya pagado ({len(df_liq_ok)})",
                ],
                horizontal=True,
                key="own_sec_ord",
            )
            df_act = df_verif if sec.startswith("🟡") else (df_camino if sec.startswith("🔵") else (df_por_pagar if sec.startswith("🟠") else df_liq_ok))

            if df_act.empty:
                st.info("No hay órdenes en esta sección.")
            else:
                etq_o = {r["ID"]: f"{r['ID']} · {r['Vendedor']} · {N.cop(N._num(r['Total']))} ({r['Estado_Pago']})" for r in df_act.to_dict("records")}
                sel = st.selectbox("Selecciona una orden", list(etq_o.keys()), format_func=lambda x: etq_o.get(x, x), key="mk_ord_sec")
                o_sel = next(iter(df_act[df_act["ID"] == sel].to_dict("records")))
                vd_all = MP.leer_tabla_cache("vendedores")
                cta_v = "Ver pestaña Vendedores"
                if not vd_all.empty:
                    fv = vd_all[(vd_all.get("ID", "") == o_sel.get("ID_Vendedor", "")) | (vd_all.get("Nombre_Tienda", "") == o_sel.get("Vendedor", ""))]
                    if not fv.empty:
                        cta_v = str(next(iter(fv.to_dict("records"))).get("Cuenta_Pago", cta_v)).split("|").strip()

                with st.container(border=True):
                    c1, c2, c3 = st.columns(3)
                    c1.metric("💵 Pagó el comprador", N.cop(N._num(o_sel.get("Total", 0))))
                    c2.metric("💸 Dar al vendedor", N.cop(N._num(o_sel.get("Neto_Vendedor", 0))))
                    c3.metric("🏆 Ganancia socios", N.cop(N._num(o_sel.get("Comision", 0))))
                    st.markdown(f"**👤 Comprador y destino:** {o_sel.get('Comprador', '')}")
                    st.markdown(f"**💳 Pago reportado:** `{o_sel.get('Estado_Pago', '')}`")
                    st.markdown(f"**🚚 Envío (gestionado por el vendedor):** `{o_sel.get('Estado_Envio', '')}` · Guía: `{o_sel.get('Transportadora', '')} {o_sel.get('Guia', '')}`")
                    st.info(f"🏦 **Cuenta donde pagar al vendedor ({o_sel.get('Vendedor', '')}):** `{cta_v}`")

                    raw_c = MP.buscar_comprobante_orden(sel, o_sel.get("Comprobante_URL", ""))
                    if raw_c:
                        st.markdown("**📸 Comprobante / Soporte adjunto:**")
                        st.image(raw_c, caption=f"Comprobante orden {sel}", width=340)
                    else:
                        st.caption("ℹ️ Aún no hay imagen de comprobante adjunta.")

                    if "Liquidado" not in str(o_sel.get("Estado_Pago", "")):
                        b1, b2 = st.columns(2)
                        if "Pendiente" in str(o_sel.get("Estado_Pago", "")) or "verificacion" in str(o_sel.get("Estado_Pago", "")).lower():
                            if b1.button("✅ Confirmar pago recibido", type="primary", use_container_width=True, key="own_ok_p"):
                                MP.actualizar_orden_campo(sel, {"Estado_Pago": "Pagado en custodia", "Estado_Envio": "Listo para despachar"})
                                U.flash("ok", "✅ Pago confirmado.")
                                st.rerun()
                        elif "Entregado" not in str(o_sel.get("Estado_Envio", "")):
                            if b1.button("📦 Marcar entregado (por rastreo)", type="primary", use_container_width=True, key="own_ent_g"):
                                MP.actualizar_orden_campo(sel, {"Estado_Envio": "Entregado (Verificado por guía)"})
                                U.flash("ok", "📦 Orden marcada como entregada.")
                                st.rerun()
                        with b2.expander("💸 Adjudicar pago al vendedor y subir comprobante"):
                            sop_v = st.file_uploader("Captura de transferencia al vendedor", type=["png", "jpg", "jpeg", "webp"], key="own_sop_v2")
                            if st.button("📤 Adjudicar pago y enviar comprobante al vendedor", type="primary", key="own_liq_v2"):
                                url_sop = ""
                                if sop_v:
                                    bi, mm = MP.optimizar_imagen(sop_v)
                                    url_sop = MP.subir_archivo_drive(bi, f"LIQ_{sel}.jpg", mm, subcarpeta="Liquidaciones")
                                MP.actualizar_orden_campo(sel, {"Estado_Pago": "Liquidado al vendedor", "Comprobante_URL": url_sop or o_sel.get("Comprobante_URL", "")})
                                U.flash("ok", "💸 Pago adjudicado y comprobante visible para el vendedor.")
                                st.rerun()

    with t3:
        vd = MP.leer_tabla_cache("vendedores")
        if vd.empty:
            st.info("Sin vendedores aún.")
        else:
            U.tabla(vd[[c for c in ("ID", "Nombre_Tienda", "Titular", "Pais", "Ciudad", "Correo", "Cuenta_Pago", "Nivel_Verificacion", "Activo") if c in vd.columns]])
            sel_v = st.selectbox("Gestionar vendedor", vd["ID"].tolist(), key="own_sel_vd")
            if st.button("✅ Aprobar Sello Verificado", type="primary", key="own_ok_vd"):
                N.actualizar("vendedores", "ID", sel_v, {"Nivel_Verificacion": "Verificado", "Activo": "SI"})
                MP.limpiar_cache_mk()
                U.flash("ok", "✅ Vendedor verificado.")
                st.rerun()


def pagina_directorio():
    _exigir_owner()
    U.banner("Owner", "Directorio de hogares geriátricos", "Catálogo propio con recomendación según lo que necesita cada familia.")
    t1, t2 = st.tabs(["⭐ Recomendar", "🗂 Gestionar hogares"])

    with t1:
        a, b = st.columns(2)
        ciudad = a.text_input("Ciudad", key="dir_ciudad")
        presup = b.number_input("Presupuesto mensual máximo (COP, 0 = sin límite)", min_value=0.0, step=100000.0, key="dir_pres")
        servs = st.text_input("Servicios que necesita (separados por coma: Alzheimer, fisioterapia, 24 horas)", key="dir_serv")
        req = [x.strip() for x in servs.split(",") if x.strip()]
        res = X.recomendar_hogares(ciudad.strip(), presup or None, req, top=10)
        if not res:
            st.info("No hay hogares para estos filtros. Añádalos en **Gestionar hogares**.")
        for i, r in enumerate(res, 1):
            wa = U.wa_link(r["WhatsApp"] or r["Telefono"], f"Hola, vi {r['Nombre']} en Geriatría OS y quiero información.")
            dest = chip("Destacado", "ok") if str(r["Destacado"]).upper() == "SI" else ""
            st.markdown(U.bloque(f"<div class='ficha'><div class='avatar'>{i}</div><div><div class='nom'>{h(r['Nombre'])} {dest}</div>"
                                 f"<div class='sub2'>{h(r['Ciudad'])} · {h(r['Barrio'])} · desde {N.cop(r['Tarifa_Desde'])}/mes · cupos: {h(r['Cupos'])}</div>"
                                 f"<div class='sub2'>{h(r['Servicios'])}</div></div></div>"), unsafe_allow_html=True)
            if wa:
                st.markdown(f"[💬 Contactar por WhatsApp]({wa})")
        st.caption("Orden = destacados + puntaje interno + puntualidad de pago + ajuste a lo que busca la familia (presupuesto, servicios, cupos).")

    with t2:
        df = N.leer("directorio_hogares")
        if not df.empty:
            U.tabla(df.drop(columns=["Foto_URL"]))
        v = U.ver("dir_new")
        with st.form(f"form_dir_{v}"):
            st.markdown("##### ➕ Añadir hogar")
            a, b, c = st.columns(3)
            nom = a.text_input("Nombre", key=f"d_n_{v}")
            ciu = b.text_input("Ciudad", key=f"d_c_{v}")
            bar = c.text_input("Barrio", key=f"d_b_{v}")
            a, b, c = st.columns(3)
            tar = a.number_input("Tarifa desde (COP/mes)", min_value=0.0, step=100000.0, key=f"d_t_{v}")
            cup = b.number_input("Cupos disponibles", min_value=0, step=1, key=f"d_cu_{v}")
            pun = c.number_input("Puntaje interno (0-100)", min_value=0.0, max_value=100.0, value=50.0, key=f"d_p_{v}")
            sv = st.text_input("Servicios (separados por coma)", key=f"d_s_{v}")
            a, b, c = st.columns(3)
            tel = a.text_input("Teléfono", key=f"d_tl_{v}")
            wa = b.text_input("WhatsApp", key=f"d_w_{v}")
            dest = c.checkbox("Destacado (pagó por aparecer primero)", key=f"d_d_{v}")
            if st.form_submit_button("GUARDAR HOGAR", type="primary", **KW):
                if not nom.strip():
                    st.error("El nombre es obligatorio.")
                else:
                    N.agregar("directorio_hogares", {"Codigo": N.nueva_id("HG"), "Nombre": nom.strip(), "Ciudad": ciu.strip(), "Barrio": bar.strip(),
                                                     "Tarifa_Desde": tar, "Servicios": sv.strip(), "Cupos": cup, "Destacado": "SI" if dest else "NO",
                                                     "Puntaje_Interno": pun, "Telefono": tel.strip(), "WhatsApp": wa.strip(), "Foto_URL": "", "Activo": "SI"})
                    N.log_control(st.session_state.usuario, "DIRECTORIO_ALTA", nom.strip())
                    U.flash("ok", "✅ Hogar añadido.")
                    U.nueva_version("dir_new")
                    st.rerun()
        if not df.empty:
            sel = st.selectbox("Activar / desactivar un hogar", df["Codigo"].tolist(), format_func=lambda c: df[df["Codigo"] == c].iloc[0]["Nombre"], key="dir_tog")
            fila = df[df["Codigo"] == sel].iloc[0]
            if st.button("Desactivar" if fila["Activo"] != "NO" else "Activar", key="dir_tog_b"):
                N.actualizar("directorio_hogares", "Codigo", sel, {"Activo": "NO" if fila["Activo"] != "NO" else "SI"})
                st.rerun()


# ══════════════════════════════════════════════════════════════
# PROPIETARIO · Marketplace (productos, órdenes, comisión)
# ══════════════════════════════════════════════════════════════
def pagina_marketplace():
    import marketplace_pro as MP
    _exigir_owner()
    U.banner("Owner", "Marketplace", f"Vendedores y compradores conectados. Comisión actual: {N.cop(X.COMISION_FIJA_COP)} por venta.")
    t1, t2, t3 = st.tabs(["🛍 Productos", "📦 Órdenes y Custodia", "🏪 Vendedores"])

    with t1:
        pr = MP.leer_tabla_cache("productos")
        if not pr.empty:
            U.tabla(pr.drop(columns=["Foto_URL"]))
            st.caption("Cualquier persona puede comprar en la tienda: agregue /?vista=tienda a la dirección de su app.")
        v = U.ver("mk_new")
        with st.form(f"form_prod_{v}"):
            st.markdown("##### ➕ Publicar producto")
            a, b = st.columns(2)
            ven = a.text_input("Vendedor", key=f"mk_v_{v}")
            nom = b.text_input("Producto", key=f"mk_n_{v}")
            a, b, c = st.columns(3)
            cat = a.selectbox("Categoría", ["Pañales", "Aseo", "Movilidad", "Salud", "Alimentación", "Otro"], key=f"mk_c_{v}")
            pre = b.number_input("Precio (COP)", min_value=0.0, step=1000.0, key=f"mk_p_{v}")
            stk = c.number_input("Stock", min_value=0, step=1, key=f"mk_s_{v}")
            foto = st.text_input("Enlace de la foto del producto (opcional, pegue un link de imagen)", key=f"mk_f_{v}")
            env = st.checkbox("El vendedor cobra envío", key=f"mk_e_{v}")
            cen = st.number_input("Costo de envío (COP)", min_value=0.0, step=1000.0, key=f"mk_ce_{v}")
            if st.form_submit_button("PUBLICAR", type="primary", **KW):
                if not ven.strip() or not nom.strip() or pre <= 0:
                    st.error("Vendedor, producto y precio son obligatorios.")
                else:
                    com, neto = X.calcular_comision(pre)
                    N.agregar("productos", {"ID": N.nueva_id("PD"), "Vendedor": ven.strip(), "Nombre": nom.strip(), "Categoria": cat, "Precio": pre,
                                            "Stock": stk, "Foto_URL": foto.strip(), "Cobra_Envio": "SI" if env else "NO", "Costo_Envio": cen, "Activo": "SI"})
                    U.flash("ok", f"✅ Publicado. Si se vende a {N.cop(pre)}, el vendedor recibe {N.cop(neto)} y la plataforma {N.cop(com)}.")
                    U.nueva_version("mk_new")
                    st.rerun()

    with t2:
        import marketplace_pro as MP
        od = MP.leer_tabla_cache("ordenes")
        if od.empty:
            st.info("Aún no hay órdenes en VitalMarket.")
        else:
            od = od.iloc[::-1]
            k1, k2, k3 = st.columns(3)
            k1.metric("📦 Órdenes totales", len(od))
            k2.metric("💰 Volumen total", N.cop(sum(N._num(x) for x in od["Total"])))
            k3.metric("🏆 Comisiones socios", N.cop(sum(N._num(x) for x in od["Comision"])))

            ep_s = od["Estado_Pago"].astype(str)
            ee_s = od["Estado_Envio"].astype(str)
            df_verif = od[ep_s.str.contains("Pendiente|verificacion", case=False, na=False)]
            df_liq_ok = od[ep_s.str.contains("Liquidado", case=False, na=False)]
            df_por_pagar = od[(~ep_s.str.contains("Pendiente|verificacion|Liquidado", case=False, na=False)) & (ee_s.str.contains("Entregado", case=False, na=False))]
            df_camino = od[(~ep_s.str.contains("Pendiente|verificacion|Liquidado", case=False, na=False)) & (~ee_s.str.contains("Entregado", case=False, na=False))]

            sec = st.radio(
                "Sección",
                [
                    f"🟡 Por verificar pago ({len(df_verif)})",
                    f"🔵 En camino / Por entregar ({len(df_camino)})",
                    f"🟠 Listas para pagar al vendedor ({len(df_por_pagar)})",
                    f"🟢 Historial ya pagado ({len(df_liq_ok)})",
                ],
                horizontal=True,
                key="own_sec_ord",
            )
            df_act = df_verif if sec.startswith("🟡") else (df_camino if sec.startswith("🔵") else (df_por_pagar if sec.startswith("🟠") else df_liq_ok))

            if df_act.empty:
                st.info("No hay órdenes en esta sección.")
            else:
                etq_o = {r["ID"]: f"{r['ID']} · {r['Vendedor']} · {N.cop(N._num(r['Total']))} ({r['Estado_Pago']})" for r in df_act.to_dict("records")}
                sel = st.selectbox("Selecciona una orden", list(etq_o.keys()), format_func=lambda x: etq_o.get(x, x), key="mk_ord_sec")
                o_sel = next(iter(df_act[df_act["ID"] == sel].to_dict("records")))
                vd_all = MP.leer_tabla_cache("vendedores")
                cta_v = "Ver pestaña Vendedores"
                if not vd_all.empty:
                    fv = vd_all[(vd_all.get("ID", "") == o_sel.get("ID_Vendedor", "")) | (vd_all.get("Nombre_Tienda", "") == o_sel.get("Vendedor", ""))]
                    if not fv.empty:
                        cta_v = str(next(iter(fv.to_dict("records"))).get("Cuenta_Pago", cta_v)).split("|").strip()

                with st.container(border=True):
                    c1, c2, c3 = st.columns(3)
                    c1.metric("💵 Pagó el comprador", N.cop(N._num(o_sel.get("Total", 0))))
                    c2.metric("💸 Dar al vendedor", N.cop(N._num(o_sel.get("Neto_Vendedor", 0))))
                    c3.metric("🏆 Ganancia socios", N.cop(N._num(o_sel.get("Comision", 0))))
                    st.markdown(f"**👤 Comprador:** {o_sel.get('Comprador', '')} · **💳 Pago:** `{o_sel.get('Estado_Pago', '')}`")
                    st.markdown(f"**🚚 Envío:** `{o_sel.get('Estado_Envio', '')}` · Guía: `{o_sel.get('Transportadora', '')} {o_sel.get('Guia', '')}`")
                    st.info(f"🏦 **Cuenta del vendedor ({o_sel.get('Vendedor', '')}):** `{cta_v}`")

                    raw_c = MP.buscar_comprobante_orden(sel, o_sel.get("Comprobante_URL", ""))
                    if raw_c:
                        st.markdown("**📸 Soporte / Comprobante adjunto:**")
                        st.image(raw_c, caption=f"Comprobante orden {sel}", width=340)
                    else:
                        st.caption("ℹ️ Aún no hay imagen de comprobante adjunta.")

                    if "Liquidado" not in str(o_sel.get("Estado_Pago", "")):
                        b1, b2 = st.columns(2)
                        if "Pendiente" in str(o_sel.get("Estado_Pago", "")) or "verificacion" in str(o_sel.get("Estado_Pago", "")).lower():
                            if b1.button("✅ Confirmar pago recibido", type="primary", use_container_width=True, key="own_ok_p"):
                                MP.actualizar_orden_campo(sel, {"Estado_Pago": "Pagado en custodia", "Estado_Envio": "Listo para despachar"})
                                U.flash("ok", "✅ Pago confirmado.")
                                st.rerun()
                        elif "Entregado" not in str(o_sel.get("Estado_Envio", "")):
                            if b1.button("📦 Marcar entregado (por rastreo de guía)", type="primary", use_container_width=True, key="own_ent_guia"):
                                MP.actualizar_orden_campo(sel, {"Estado_Envio": "Entregado (Verificado por guía)"})
                                U.flash("ok", "📦 Orden marcada como entregada y lista para pagar al vendedor.")
                                st.rerun()
                        with b2.expander("💸 Adjudicar pago al vendedor y subir soporte"):
                            sop_v = st.file_uploader("Captura de transferencia al vendedor", type=["png", "jpg", "jpeg", "webp"], key="own_sop_v2")
                            if st.button("📤 Adjudicar pago y enviar factura al vendedor", type="primary", key="own_liq_v2"):
                                url_sop = ""
                                if sop_v:
                                    bi, mm = MP.optimizar_imagen(sop_v)
                                    url_sop = MP.subir_archivo_drive(bi, f"LIQ_{sel}.jpg", mm, subcarpeta="Liquidaciones")
                                MP.actualizar_orden_campo(sel, {"Estado_Pago": "Liquidado al vendedor", "Comprobante_URL": url_sop or o_sel.get("Comprobante_URL", "")})
                                U.flash("ok", "💸 Pago adjudicado al vendedor.")
                                st.rerun()

    with t3:
        vd = MP.leer_tabla_cache("vendedores")
        if vd.empty:
            st.info("Sin vendedores aún.")
        else:
            U.tabla(vd[[c for c in ("ID", "Nombre_Tienda", "Titular", "Pais", "Ciudad", "Correo", "Cuenta_Pago", "Nivel_Verificacion", "Activo") if c in vd.columns]])
            sel_v = st.selectbox("Gestionar vendedor", vd["ID"].tolist(), key="own_sel_vd")
            if st.button("✅ Aprobar Sello Verificado", type="primary", key="own_ok_vd"):
                N.actualizar("vendedores", "ID", sel_v, {"Nivel_Verificacion": "Verificado", "Activo": "SI"})
                U.flash("ok", "✅ Vendedor verificado.")
                st.rerun()


def pagina_directorio():
    _exigir_owner()
    U.banner("Owner", "Directorio de hogares geriátricos", "Catálogo propio con recomendación según lo que necesita cada familia.")
    t1, t2 = st.tabs(["⭐ Recomendar", "🗂 Gestionar hogares"])

    with t1:
        a, b = st.columns(2)
        ciudad = a.text_input("Ciudad", key="dir_ciudad")
        presup = b.number_input("Presupuesto mensual máximo (COP, 0 = sin límite)", min_value=0.0, step=100000.0, key="dir_pres")
        servs = st.text_input("Servicios que necesita (separados por coma: Alzheimer, fisioterapia, 24 horas)", key="dir_serv")
        req = [x.strip() for x in servs.split(",") if x.strip()]
        res = X.recomendar_hogares(ciudad.strip(), presup or None, req, top=10)
        if not res:
            st.info("No hay hogares para estos filtros. Añádalos en **Gestionar hogares**.")
        for i, r in enumerate(res, 1):
            wa = U.wa_link(r["WhatsApp"] or r["Telefono"], f"Hola, vi {r['Nombre']} en Geriatría OS y quiero información.")
            dest = chip("Destacado", "ok") if str(r["Destacado"]).upper() == "SI" else ""
            st.markdown(U.bloque(f"<div class='ficha'><div class='avatar'>{i}</div><div><div class='nom'>{h(r['Nombre'])} {dest}</div>"
                                 f"<div class='sub2'>{h(r['Ciudad'])} · {h(r['Barrio'])} · desde {N.cop(r['Tarifa_Desde'])}/mes · cupos: {h(r['Cupos'])}</div>"
                                 f"<div class='sub2'>{h(r['Servicios'])}</div></div></div>"), unsafe_allow_html=True)
            if wa:
                st.markdown(f"[💬 Contactar por WhatsApp]({wa})")
        st.caption("Orden = destacados + puntaje interno + puntualidad de pago + ajuste a lo que busca la familia (presupuesto, servicios, cupos).")

    with t2:
        df = N.leer("directorio_hogares")
        if not df.empty:
            U.tabla(df.drop(columns=["Foto_URL"]))
        v = U.ver("dir_new")
        with st.form(f"form_dir_{v}"):
            st.markdown("##### ➕ Añadir hogar")
            a, b, c = st.columns(3)
            nom = a.text_input("Nombre", key=f"d_n_{v}")
            ciu = b.text_input("Ciudad", key=f"d_c_{v}")
            bar = c.text_input("Barrio", key=f"d_b_{v}")
            a, b, c = st.columns(3)
            tar = a.number_input("Tarifa desde (COP/mes)", min_value=0.0, step=100000.0, key=f"d_t_{v}")
            cup = b.number_input("Cupos disponibles", min_value=0, step=1, key=f"d_cu_{v}")
            pun = c.number_input("Puntaje interno (0-100)", min_value=0.0, max_value=100.0, value=50.0, key=f"d_p_{v}")
            sv = st.text_input("Servicios (separados por coma)", key=f"d_s_{v}")
            a, b, c = st.columns(3)
            tel = a.text_input("Teléfono", key=f"d_tl_{v}")
            wa = b.text_input("WhatsApp", key=f"d_w_{v}")
            dest = c.checkbox("Destacado (pagó por aparecer primero)", key=f"d_d_{v}")
            if st.form_submit_button("GUARDAR HOGAR", type="primary", **KW):
                if not nom.strip():
                    st.error("El nombre es obligatorio.")
                else:
                    N.agregar("directorio_hogares", {"Codigo": N.nueva_id("HG"), "Nombre": nom.strip(), "Ciudad": ciu.strip(), "Barrio": bar.strip(),
                                                     "Tarifa_Desde": tar, "Servicios": sv.strip(), "Cupos": cup, "Destacado": "SI" if dest else "NO",
                                                     "Puntaje_Interno": pun, "Telefono": tel.strip(), "WhatsApp": wa.strip(), "Foto_URL": "", "Activo": "SI"})
                    N.log_control(st.session_state.usuario, "DIRECTORIO_ALTA", nom.strip())
                    U.flash("ok", "✅ Hogar añadido.")
                    U.nueva_version("dir_new")
                    st.rerun()
        if not df.empty:
            sel = st.selectbox("Activar / desactivar un hogar", df["Codigo"].tolist(), format_func=lambda c: df[df["Codigo"] == c].iloc[0]["Nombre"], key="dir_tog")
            fila = df[df["Codigo"] == sel].iloc[0]
            if st.button("Desactivar" if fila["Activo"] != "NO" else "Activar", key="dir_tog_b"):
                N.actualizar("directorio_hogares", "Codigo", sel, {"Activo": "NO" if fila["Activo"] != "NO" else "SI"})
                st.rerun()


# ══════════════════════════════════════════════════════════════
# PROPIETARIO · Marketplace (productos, órdenes, comisión)
# ══════════════════════════════════════════════════════════════
def pagina_marketplace():
    import marketplace_pro as MP
    _exigir_owner()
    U.banner("Owner", "Marketplace", f"Vendedores y compradores conectados. Comisión actual: {N.cop(X.COMISION_FIJA_COP)} por venta.")
    t1, t2, t3 = st.tabs(["🛍 Productos", "📦 Órdenes y Custodia", "🏪 Vendedores"])

    with t1:
        pr = MP.leer_tabla_cache("productos")
        if not pr.empty:
            U.tabla(pr.drop(columns=["Foto_URL"]))
            st.caption("Cualquier persona puede comprar en la tienda: agregue /?vista=tienda a la dirección de su app.")
        v = U.ver("mk_new")
        with st.form(f"form_prod_{v}"):
            st.markdown("##### ➕ Publicar producto")
            a, b = st.columns(2)
            ven = a.text_input("Vendedor", key=f"mk_v_{v}")
            nom = b.text_input("Producto", key=f"mk_n_{v}")
            a, b, c = st.columns(3)
            cat = a.selectbox("Categoría", ["Pañales", "Aseo", "Movilidad", "Salud", "Alimentación", "Otro"], key=f"mk_c_{v}")
            pre = b.number_input("Precio (COP)", min_value=0.0, step=1000.0, key=f"mk_p_{v}")
            stk = c.number_input("Stock", min_value=0, step=1, key=f"mk_s_{v}")
            foto = st.text_input("Enlace de la foto del producto (opcional, pegue un link de imagen)", key=f"mk_f_{v}")
            env = st.checkbox("El vendedor cobra envío", key=f"mk_e_{v}")
            cen = st.number_input("Costo de envío (COP)", min_value=0.0, step=1000.0, key=f"mk_ce_{v}")
            if st.form_submit_button("PUBLICAR", type="primary", **KW):
                if not ven.strip() or not nom.strip() or pre <= 0:
                    st.error("Vendedor, producto y precio son obligatorios.")
                else:
                    com, neto = X.calcular_comision(pre)
                    N.agregar("productos", {"ID": N.nueva_id("PD"), "Vendedor": ven.strip(), "Nombre": nom.strip(), "Categoria": cat, "Precio": pre,
                                            "Stock": stk, "Foto_URL": foto.strip(), "Cobra_Envio": "SI" if env else "NO", "Costo_Envio": cen, "Activo": "SI"})
                    U.flash("ok", f"✅ Publicado. Si se vende a {N.cop(pre)}, el vendedor recibe {N.cop(neto)} y la plataforma {N.cop(com)}.")
                    U.nueva_version("mk_new")
                    st.rerun()

    with t2:
        import marketplace_pro as MP
        od = MP.leer_tabla_cache("ordenes")
        if od.empty:
            st.info("Aún no hay órdenes en VitalMarket.")
        else:
            od = od.iloc[::-1]
            k1, k2, k3 = st.columns(3)
            k1.metric("📦 Órdenes totales", len(od))
            k2.metric("💰 Volumen total", N.cop(sum(N._num(x) for x in od["Total"])))
            k3.metric("🏆 Comisiones socios", N.cop(sum(N._num(x) for x in od["Comision"])))

            ep_s = od["Estado_Pago"].astype(str)
            ee_s = od["Estado_Envio"].astype(str)
            df_verif = od[ep_s.str.contains("Pendiente|verificacion", case=False, na=False)]
            df_liq_ok = od[ep_s.str.contains("Liquidado", case=False, na=False)]
            df_por_pagar = od[(~ep_s.str.contains("Pendiente|verificacion|Liquidado", case=False, na=False)) & (ee_s.str.contains("Entregado", case=False, na=False))]
            df_camino = od[(~ep_s.str.contains("Pendiente|verificacion|Liquidado", case=False, na=False)) & (~ee_s.str.contains("Entregado", case=False, na=False))]

            sec = st.radio(
                "Sección",
                [
                    f"🟡 Por verificar pago ({len(df_verif)})",
                    f"🔵 En camino / Por entregar ({len(df_camino)})",
                    f"🟠 Listas para pagar al vendedor ({len(df_por_pagar)})",
                    f"🟢 Historial ya pagado ({len(df_liq_ok)})",
                ],
                horizontal=True,
                key="own_sec_ord",
            )
            df_act = df_verif if sec.startswith("🟡") else (df_camino if sec.startswith("🔵") else (df_por_pagar if sec.startswith("🟠") else df_liq_ok))

            if df_act.empty:
                st.info("No hay órdenes en esta sección.")
            else:
                etq_o = {r["ID"]: f"{r['ID']} · {r['Vendedor']} · {N.cop(N._num(r['Total']))} ({r['Estado_Pago']})" for r in df_act.to_dict("records")}
                sel = st.selectbox("Selecciona una orden", list(etq_o.keys()), format_func=lambda x: etq_o.get(x, x), key="mk_ord_sec")
                o_sel = next(iter(df_act[df_act["ID"] == sel].to_dict("records")))
                vd_all = MP.leer_tabla_cache("vendedores")
                cta_v = "Ver pestaña Vendedores"
                if not vd_all.empty:
                    fv = vd_all[(vd_all.get("ID", "") == o_sel.get("ID_Vendedor", "")) | (vd_all.get("Nombre_Tienda", "") == o_sel.get("Vendedor", ""))]
                    if not fv.empty:
                        cta_v = str(next(iter(fv.to_dict("records"))).get("Cuenta_Pago", cta_v)).split("|").strip()

                with st.container(border=True):
                    c1, c2, c3 = st.columns(3)
                    c1.metric("💵 Pagó el comprador", N.cop(N._num(o_sel.get("Total", 0))))
                    c2.metric("💸 Dar al vendedor", N.cop(N._num(o_sel.get("Neto_Vendedor", 0))))
                    c3.metric("🏆 Ganancia socios", N.cop(N._num(o_sel.get("Comision", 0))))
                    st.markdown(f"**👤 Comprador:** {o_sel.get('Comprador', '')} · **💳 Pago:** `{o_sel.get('Estado_Pago', '')}`")
                    st.markdown(f"**🚚 Envío:** `{o_sel.get('Estado_Envio', '')}` · Guía: `{o_sel.get('Transportadora', '')} {o_sel.get('Guia', '')}`")
                    st.info(f"🏦 **Cuenta del vendedor ({o_sel.get('Vendedor', '')}):** `{cta_v}`")

                    raw_c = MP.buscar_comprobante_orden(sel, o_sel.get("Comprobante_URL", ""))
                    if raw_c:
                        st.markdown("**📸 Soporte / Comprobante adjunto:**")
                        st.image(raw_c, caption=f"Comprobante orden {sel}", width=340)
                    else:
                        st.caption("ℹ️ Aún no hay imagen de comprobante adjunta para esta orden.")

                    if "Liquidado" not in str(o_sel.get("Estado_Pago", "")):
                        b1, b2 = st.columns(2)
                        if b1.button("✅ Confirmar pago recibido en custodia", type="primary", use_container_width=True, key="own_ok_p"):
                            MP.actualizar_orden_campo(sel, {"Estado_Pago": "Pagado en custodia", "Estado_Envio": "Listo para despachar"})
                            U.flash("ok", "✅ Pago confirmado.")
                            st.rerun()
                        with b2.expander("💸 Adjudicar pago al vendedor y subir soporte"):
                            sop_v = st.file_uploader("Captura de transferencia al vendedor", type=["png", "jpg", "jpeg", "webp"], key="own_sop_v2")
                            if st.button("📤 Adjudicar pago y enviar factura al vendedor", type="primary", key="own_liq_v2"):
                                url_sop = ""
                                if sop_v:
                                    bi, mm = MP.optimizar_imagen(sop_v)
                                    url_sop = MP.subir_archivo_drive(bi, f"LIQ_{sel}.jpg", mm, subcarpeta="Liquidaciones")
                                MP.actualizar_orden_campo(sel, {"Estado_Pago": "Liquidado al vendedor", "Comprobante_URL": url_sop or o_sel.get("Comprobante_URL", "")})
                                U.flash("ok", "💸 Pago adjudicado al vendedor.")
                                st.rerun()

    with t3:
        vd = MP.leer_tabla_cache("vendedores")
        if vd.empty:
            st.info("Sin vendedores aún.")
        else:
            U.tabla(vd[[c for c in ("ID", "Nombre_Tienda", "Titular", "Pais", "Ciudad", "Correo", "Cuenta_Pago", "Nivel_Verificacion", "Activo") if c in vd.columns]])
            sel_v = st.selectbox("Gestionar vendedor", vd["ID"].tolist(), key="own_sel_vd")
            if st.button("✅ Aprobar Sello Verificado", type="primary", key="own_ok_vd"):
                N.actualizar("vendedores", "ID", sel_v, {"Nivel_Verificacion": "Verificado", "Activo": "SI"})
                U.flash("ok", "✅ Vendedor verificado.")
                st.rerun()


def pagina_directorio():
    _exigir_owner()
    U.banner("Owner", "Directorio de hogares geriátricos", "Catálogo propio con recomendación según lo que necesita cada familia.")
    t1, t2 = st.tabs(["⭐ Recomendar", "🗂 Gestionar hogares"])

    with t1:
        a, b = st.columns(2)
        ciudad = a.text_input("Ciudad", key="dir_ciudad")
        presup = b.number_input("Presupuesto mensual máximo (COP, 0 = sin límite)", min_value=0.0, step=100000.0, key="dir_pres")
        servs = st.text_input("Servicios que necesita (separados por coma: Alzheimer, fisioterapia, 24 horas)", key="dir_serv")
        req = [x.strip() for x in servs.split(",") if x.strip()]
        res = X.recomendar_hogares(ciudad.strip(), presup or None, req, top=10)
        if not res:
            st.info("No hay hogares para estos filtros. Añádalos en **Gestionar hogares**.")
        for i, r in enumerate(res, 1):
            wa = U.wa_link(r["WhatsApp"] or r["Telefono"], f"Hola, vi {r['Nombre']} en Geriatría OS y quiero información.")
            dest = chip("Destacado", "ok") if str(r["Destacado"]).upper() == "SI" else ""
            st.markdown(U.bloque(f"<div class='ficha'><div class='avatar'>{i}</div><div><div class='nom'>{h(r['Nombre'])} {dest}</div>"
                                 f"<div class='sub2'>{h(r['Ciudad'])} · {h(r['Barrio'])} · desde {N.cop(r['Tarifa_Desde'])}/mes · cupos: {h(r['Cupos'])}</div>"
                                 f"<div class='sub2'>{h(r['Servicios'])}</div></div></div>"), unsafe_allow_html=True)
            if wa:
                st.markdown(f"[💬 Contactar por WhatsApp]({wa})")
        st.caption("Orden = destacados + puntaje interno + puntualidad de pago + ajuste a lo que busca la familia (presupuesto, servicios, cupos).")

    with t2:
        df = N.leer("directorio_hogares")
        if not df.empty:
            U.tabla(df.drop(columns=["Foto_URL"]))
        v = U.ver("dir_new")
        with st.form(f"form_dir_{v}"):
            st.markdown("##### ➕ Añadir hogar")
            a, b, c = st.columns(3)
            nom = a.text_input("Nombre", key=f"d_n_{v}")
            ciu = b.text_input("Ciudad", key=f"d_c_{v}")
            bar = c.text_input("Barrio", key=f"d_b_{v}")
            a, b, c = st.columns(3)
            tar = a.number_input("Tarifa desde (COP/mes)", min_value=0.0, step=100000.0, key=f"d_t_{v}")
            cup = b.number_input("Cupos disponibles", min_value=0, step=1, key=f"d_cu_{v}")
            pun = c.number_input("Puntaje interno (0-100)", min_value=0.0, max_value=100.0, value=50.0, key=f"d_p_{v}")
            sv = st.text_input("Servicios (separados por coma)", key=f"d_s_{v}")
            a, b, c = st.columns(3)
            tel = a.text_input("Teléfono", key=f"d_tl_{v}")
            wa = b.text_input("WhatsApp", key=f"d_w_{v}")
            dest = c.checkbox("Destacado (pagó por aparecer primero)", key=f"d_d_{v}")
            if st.form_submit_button("GUARDAR HOGAR", type="primary", **KW):
                if not nom.strip():
                    st.error("El nombre es obligatorio.")
                else:
                    N.agregar("directorio_hogares", {"Codigo": N.nueva_id("HG"), "Nombre": nom.strip(), "Ciudad": ciu.strip(), "Barrio": bar.strip(),
                                                     "Tarifa_Desde": tar, "Servicios": sv.strip(), "Cupos": cup, "Destacado": "SI" if dest else "NO",
                                                     "Puntaje_Interno": pun, "Telefono": tel.strip(), "WhatsApp": wa.strip(), "Foto_URL": "", "Activo": "SI"})
                    N.log_control(st.session_state.usuario, "DIRECTORIO_ALTA", nom.strip())
                    U.flash("ok", "✅ Hogar añadido.")
                    U.nueva_version("dir_new")
                    st.rerun()
        if not df.empty:
            sel = st.selectbox("Activar / desactivar un hogar", df["Codigo"].tolist(), format_func=lambda c: df[df["Codigo"] == c].iloc[0]["Nombre"], key="dir_tog")
            fila = df[df["Codigo"] == sel].iloc[0]
            if st.button("Desactivar" if fila["Activo"] != "NO" else "Activar", key="dir_tog_b"):
                N.actualizar("directorio_hogares", "Codigo", sel, {"Activo": "NO" if fila["Activo"] != "NO" else "SI"})
                st.rerun()


# ══════════════════════════════════════════════════════════════
# PROPIETARIO · Marketplace (productos, órdenes, comisión)
# ══════════════════════════════════════════════════════════════
def pagina_marketplace():
    import marketplace_pro as MP
    _exigir_owner()
    U.banner("Owner", "Marketplace", f"Vendedores y compradores conectados. Comisión actual: {N.cop(X.COMISION_FIJA_COP)} por venta.")
    t1, t2, t3 = st.tabs(["🛍 Productos", "📦 Órdenes y Custodia", "🏪 Vendedores"])

    with t1:
        pr = MP.leer_tabla_cache("productos")
        if not pr.empty:
            U.tabla(pr.drop(columns=["Foto_URL"]))
            st.caption("Cualquier persona puede comprar en la tienda: agregue /?vista=tienda a la dirección de su app.")
        v = U.ver("mk_new")
        with st.form(f"form_prod_{v}"):
            st.markdown("##### ➕ Publicar producto")
            a, b = st.columns(2)
            ven = a.text_input("Vendedor", key=f"mk_v_{v}")
            nom = b.text_input("Producto", key=f"mk_n_{v}")
            a, b, c = st.columns(3)
            cat = a.selectbox("Categoría", ["Pañales", "Aseo", "Movilidad", "Salud", "Alimentación", "Otro"], key=f"mk_c_{v}")
            pre = b.number_input("Precio (COP)", min_value=0.0, step=1000.0, key=f"mk_p_{v}")
            stk = c.number_input("Stock", min_value=0, step=1, key=f"mk_s_{v}")
            foto = st.text_input("Enlace de la foto del producto (opcional, pegue un link de imagen)", key=f"mk_f_{v}")
            env = st.checkbox("El vendedor cobra envío", key=f"mk_e_{v}")
            cen = st.number_input("Costo de envío (COP)", min_value=0.0, step=1000.0, key=f"mk_ce_{v}")
            if st.form_submit_button("PUBLICAR", type="primary", **KW):
                if not ven.strip() or not nom.strip() or pre <= 0:
                    st.error("Vendedor, producto y precio son obligatorios.")
                else:
                    com, neto = X.calcular_comision(pre)
                    N.agregar("productos", {"ID": N.nueva_id("PD"), "Vendedor": ven.strip(), "Nombre": nom.strip(), "Categoria": cat, "Precio": pre,
                                            "Stock": stk, "Foto_URL": foto.strip(), "Cobra_Envio": "SI" if env else "NO", "Costo_Envio": cen, "Activo": "SI"})
                    U.flash("ok", f"✅ Publicado. Si se vende a {N.cop(pre)}, el vendedor recibe {N.cop(neto)} y la plataforma {N.cop(com)}.")
                    U.nueva_version("mk_new")
                    st.rerun()

    with t2:
        od = MP.leer_tabla_cache("ordenes").sort_values("Fecha_Hora", ascending=False)
        if od.empty:
            st.info("Aún no hay órdenes.")
            return
        st.markdown(U.kpi(N.cop(sum(N._num(x) for x in od["Comision"])), "Comisiones acumuladas"), unsafe_allow_html=True)
        U.tabla(od)
        if st.session_state.get("_wa_guia"):
            st.markdown(f"[📲 Enviar la guía al comprador por WhatsApp]({st.session_state.pop('_wa_guia')})")
        sel = st.selectbox("Gestionar orden", od["ID"].tolist(), key="mk_ord")
        v = U.ver("mk_ord_f")
        with st.form(f"form_ord_{v}"):
            a, b = st.columns(2)
            pago = a.selectbox("Estado del pago", ["Pendiente", "Pagado", "Reembolsado"], key=f"o_p_{v}")
            envio = b.selectbox("Estado del envío", ["Por despachar", "Despachado", "Entregado"], key=f"o_e_{v}")
            a, b = st.columns(2)
            guia = a.text_input("Número de guía", key=f"o_g_{v}")
            trans = b.text_input("Transportadora", key=f"o_t_{v}")
            if st.form_submit_button("ACTUALIZAR ORDEN", type="primary", **KW):
                MP.actualizar_orden_campo(sel, {"Estado_Pago": pago, "Estado_Envio": envio, "Guia": guia.strip(), "Transportadora": trans.strip()})
                N.log_control(st.session_state.usuario, "ORDEN", f"{sel} · {pago} · {envio}")
                U.flash("ok", "✅ Orden actualizada. Envíe la guía al comprador por WhatsApp.")
                _cmp = str(od[od["ID"] == sel].iloc[0]["Comprador"]).split("·")
                if guia.strip() and len(_cmp) > 1:
                    _l = NT.wa_link(_cmp[1], NT.msg_guia_comprador(sel, trans.strip(), guia.strip()))
                    if _l:
                        st.session_state["_wa_guia"] = _l
                U.nueva_version("mk_ord_f")
                st.rerun()


# ══════════════════════════════════════════════════════════════
# PROPIETARIO · Referidos
# ══════════════════════════════════════════════════════════════
    with t3:
        st.markdown("##### 🏪 Vendedores registrados en VitalMarket")
        vd = MP.leer_tabla_cache("vendedores")
        if vd.empty:
            st.info("Aún no hay vendedores registrados.")
        else:
            cols_ver = [c for c in ("ID", "Nombre_Tienda", "Titular", "Documento", "Pais", "Ciudad", "Correo", "WhatsApp", "Cuenta_Pago", "Nivel_Verificacion", "Activo") if c in vd.columns]
            U.tabla(vd[cols_ver])
            sel_v = st.selectbox("Gestionar vendedor", vd["ID"].tolist(), key="own_sel_vd")
            c_a, c_b, c_c = st.columns(3)
            if c_a.button("✅ Aprobar Sello Verificado", type="primary", key="own_ok_vd"):
                i = next(iter(vd.index[vd["ID"] == sel_v].tolist()))
                vd.at[i, "Nivel_Verificacion"] = "Verificado"
                vd.at[i, "Activo"] = "SI"
                N.guardar("vendedores", vd)
                U.flash("ok", "✅ Vendedor verificado.")
                st.rerun()
            if c_b.button("⏸️ Pausar cuenta", key="own_off_vd"):
                i = next(iter(vd.index[vd["ID"] == sel_v].tolist()))
                vd.at[i, "Activo"] = "NO"
                N.guardar("vendedores", vd)
                U.flash("ok", "⏸️ Cuenta pausada.")
                st.rerun()

def pagina_referidos():
    _exigir_owner()
    U.banner("Owner", "Referidos", "Cada cliente tiene un código; quien lo use genera una recompensa a su dueño.")
    v = U.ver("ref_new")
    with st.form(f"form_ref_{v}"):
        a, b, c = st.columns(3)
        dueno = a.text_input("Dueño del código (geriátrico o persona)", key=f"r_d_{v}")
        tipo = b.selectbox("Recompensa", ["descuento_%", "dinero_COP", "mes_gratis"], key=f"r_t_{v}")
        val = c.number_input("Valor", min_value=0.0, value=10.0, key=f"r_v_{v}")
        if st.form_submit_button("GENERAR CÓDIGO", type="primary", **KW):
            if not dueno.strip():
                st.error("Indique el dueño.")
            else:
                cod = X.generar_codigo_ref(dueno.strip(), tipo, val)
                U.flash("ok", f"✅ Código generado: {cod}")
                U.nueva_version("ref_new")
                st.rerun()
    st.markdown("##### Códigos")
    U.tabla(N.leer("codigos_ref"))
    st.markdown("##### Referidos registrados")
    U.tabla(N.leer("referidos"))


# ══════════════════════════════════════════════════════════════
# GERIÁTRICO · Actividades y rondas (inicio -> evidencia -> fin)
# ══════════════════════════════════════════════════════════════
def pagina_actividades():
    U.banner("Enfermeria", "Actividades y rondas", "Inicie la actividad, suba la evidencia y finalice. Las fotos solo las ve el propietario del geriátrico.")
    user = st.session_state.usuario
    t1, t2, t3 = st.tabs(["🎯 Actividades", "🌙 Rondas", "⚙️ Programar (admin)"])

    with t1:
        act = N.leer("actividades")
        act = act[act["Activa"].str.upper() != "NO"] if not act.empty else act
        if act.empty:
            st.info("No hay actividades programadas.")
        ej = N.leer("act_ejecucion")
        hoy = N.hoy().isoformat()
        for a in act.to_dict("records"):
            mias = ej[(ej["ID_Actividad"] == a["ID"]) & (ej["Fecha"] == hoy)] if not ej.empty else ej
            fin = mias[mias["Estado"] == "Finalizada"] if not mias.empty else mias
            ini = mias[mias["Estado"] == "En curso"] if not mias.empty else mias
            en_curso = [r for r in ini.to_dict("records") if r["ID"] + "-FIN" not in set(fin["ID"])] if not ini.empty else []
            with st.expander(f"{'✅' if not fin.empty else ('▶️' if en_curso else '⏳')} {a['Titulo']} · {a['Frecuencia']} · {a['Turno']}"):
                st.write(a["Descripcion"])
                if not fin.empty:
                    st.success(f"Finalizada {fin.iloc[0]['Hora_Fin']}")
                elif en_curso:
                    r = en_curso[0]
                    st.info(f"En curso desde {r['Hora_Inicio']} ({r['Responsable']})")
                    fotos = st.file_uploader("Evidencia (foto)", type=["jpg", "jpeg", "png"], accept_multiple_files=True, key=f"ev_{r['ID']}")
                    nota = st.text_input("Nota", key=f"nt_{r['ID']}")
                    if st.button("🏁 Finalizar actividad", key=f"fin_{r['ID']}", type="primary", **KW):
                        if not fotos:
                            st.error("Suba al menos una foto para finalizar.")
                        else:
                            ids = [X.guardar_evidencia(f.getvalue(), f.name, "", "Actividad", user) for f in fotos]
                            X.finalizar_actividad(r["ID"], ids, nota)
                            N.log(user, "ACTIVIDAD_FIN", a["Titulo"])
                            U.flash("ok", "✅ Actividad finalizada.")
                            st.rerun()
                else:
                    if st.button("▶️ Iniciar actividad", key=f"ini_{a['ID']}", type="primary", **KW):
                        X.iniciar_actividad(a["ID"], user)
                        N.log(user, "ACTIVIDAD_INI", a["Titulo"])
                        st.rerun()

    with t2:
        res = N.leer("residentes")
        res = res[res["Estado"].str.lower().isin(["activo", ""])] if not res.empty else res
        pend = X.rondas_pendientes(2)
        if pend:
            st.warning("Rondas pendientes hoy (cada 2 h): " + ", ".join(pend))
        if res.empty:
            st.info("No hay residentes activos.")
        else:
            v = U.ver("ronda")
            with st.form(f"form_ronda_{v}"):
                ced = st.selectbox("Residente", res["Cedula"].tolist(), format_func=lambda c: res[res["Cedula"] == c].iloc[0]["Nombre"], key=f"rd_r_{v}")
                a, b = st.columns(2)
                tipo = a.selectbox("Tipo", ["Nocturna", "Cada hora", "Cada 2 horas", "Diaria"], key=f"rd_t_{v}")
                turno = b.selectbox("Turno", ["Mañana", "Tarde", "Noche"], key=f"rd_u_{v}")
                hall = st.text_area("Hallazgo / estado del residente", key=f"rd_h_{v}")
                foto = st.file_uploader("Evidencia (foto)", type=["jpg", "jpeg", "png"], key=f"rd_f_{v}")
                if st.form_submit_button("REGISTRAR RONDA", type="primary", **KW):
                    if not foto:
                        st.error("La ronda requiere foto de evidencia.")
                    else:
                        aid = X.guardar_evidencia(foto.getvalue(), foto.name, ced, "Ronda", user)
                        X.registrar_ronda(tipo, turno, user, ced, hall.strip(), aid)
                        U.flash("ok", "✅ Ronda registrada.")
                        U.nueva_version("ronda")
                        st.rerun()
        rd = N.leer("rondas")
        if not rd.empty:
            U.tabla(rd.sort_values("Fecha_Hora", ascending=False).head(50))

    with t3:
        if not _es_admin():
            st.info("Solo el administrador programa actividades.")
        else:
            v = U.ver("act_new")
            with st.form(f"form_act_{v}"):
                tit = st.text_input("Título", key=f"ac_t_{v}")
                desc = st.text_area("Descripción", key=f"ac_d_{v}")
                a, b, c = st.columns(3)
                fr = a.selectbox("Frecuencia", ["Diaria", "Semanal", "Mensual"], key=f"ac_f_{v}")
                tu = b.selectbox("Turno", ["Mañana", "Tarde", "Noche", "Cualquiera"], key=f"ac_u_{v}")
                ro = c.selectbox("Rol responsable", [N.R_ENF, N.R_AUX, N.R_FAM], key=f"ac_r_{v}")
                if st.form_submit_button("GUARDAR ACTIVIDAD", type="primary", **KW):
                    if not tit.strip():
                        st.error("El título es obligatorio.")
                    else:
                        N.agregar("actividades", {"ID": N.nueva_id("AC"), "Titulo": tit.strip(), "Descripcion": desc.strip(), "Frecuencia": fr,
                                                  "Turno": tu, "Rol_Responsable": ro, "Origen": "Propia", "Activa": "SI"})
                        U.flash("ok", "✅ Actividad programada.")
                        U.nueva_version("act_new")
                        st.rerun()


# ══════════════════════════════════════════════════════════════
# GERIÁTRICO · Administración del portal de familias y cuentas de pago
# ══════════════════════════════════════════════════════════════
def pagina_portal_admin():
    U.banner("Familias", "Portal de familias", "Cree accesos, publique evidencias del día (se borran a las 12 de la noche) y configure sus cuentas de pago.")
    user = st.session_state.usuario
    res = N.leer("residentes")
    t1, t2, t3 = st.tabs(["🔑 Accesos", "📸 Publicar evidencia", "💳 Cuentas de pago"])

    with t1:
        if res.empty:
            st.info("No hay residentes.")
        else:
            v = U.ver("fam_acc")
            with st.form(f"form_fam_{v}"):
                ced = st.selectbox("Residente", res["Cedula"].tolist(), format_func=lambda c: res[res["Cedula"] == c].iloc[0]["Nombre"], key=f"fa_r_{v}")
                par = st.text_input("Parentesco (hijo/a, nieto/a…)", key=f"fa_p_{v}")
                st.caption(X.TEXTO_CONSENTIMIENTO)
                cons = st.checkbox("El acudiente aceptó por escrito el tratamiento de datos y el uso de fotos (Ley 1581 de 2012)", key=f"fa_c_{v}")
                if st.form_submit_button("CREAR ACCESO", type="primary", **KW):
                    try:
                        u, c = X.crear_acceso_familia(ced, par.strip(), cons)
                        st.session_state["acceso_fam_nuevo"] = (u, c)
                        N.log(user, "ACCESO_FAMILIA", ced)
                        U.nueva_version("fam_acc")
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))
            nuevo = st.session_state.pop("acceso_fam_nuevo", None)
            if nuevo:
                st.success("Entregue estos datos a la familia. La clave solo se muestra ahora.")
                cod = (N.buscar_cliente(N.tenant_actual()) or {}).get("Codigo", N.tenant_actual())
                st.code(f"Portal de familias · Geriatría OS\nCódigo del geriátrico: {cod}\nUsuario: {nuevo[0]}\nClave: {nuevo[1]}", language="text")
            ac = N.leer("acceso_familia")
            if not ac.empty:
                U.tabla(ac.drop(columns=["Password"]))

    with t2:
        if res.empty:
            st.info("No hay residentes.")
        else:
            v = U.ver("fam_ev")
            with st.form(f"form_fev_{v}"):
                ced = st.selectbox("Residente", res["Cedula"].tolist(), format_func=lambda c: res[res["Cedula"] == c].iloc[0]["Nombre"], key=f"fe_r_{v}")
                tipo = st.selectbox("Qué muestra", ["Almuerzo", "Desayuno", "Cena", "Actividad", "Paseo", "Otro"], key=f"fe_t_{v}")
                dsc = st.text_input("Descripción", key=f"fe_d_{v}")
                foto = st.file_uploader("Foto", type=["jpg", "jpeg", "png"], key=f"fe_f_{v}")
                if st.form_submit_button("PUBLICAR A LA FAMILIA", type="primary", **KW):
                    if not foto:
                        st.error("Suba una foto.")
                    else:
                        aid = X.guardar_evidencia(foto.getvalue(), foto.name, ced, "Familia", user)
                        X.publicar_a_familia(ced, tipo, dsc.strip(), aid, user)
                        U.flash("ok", "✅ Publicado. Se borrará a las 12 de la noche.")
                        U.nueva_version("fam_ev")
                        st.rerun()
            if _es_admin() and st.button("🧹 Purgar evidencias de días anteriores ahora", key="purga_ahora"):
                n = X.purgar_evidencia_familia(X.borrar_archivo_local)
                st.success(f"{n} evidencia(s) eliminada(s).")

    with t3:
        cu = N.leer("cuentas_pago")
        if not cu.empty:
            U.tabla(cu.drop(columns=["QR_Archivo_ID"]))
        if _es_admin():
            v = U.ver("cta_new")
            with st.form(f"form_cta_{v}"):
                a, b = st.columns(2)
                tipo = a.selectbox("Tipo", ["Nequi", "Daviplata", "Bancolombia", "Llave Bre-B", "Otro"], key=f"ct_t_{v}")
                tit = b.text_input("Titular", key=f"ct_h_{v}")
                num = st.text_input("Número de cuenta / teléfono", key=f"ct_n_{v}")
                wa = st.text_input("WhatsApp para recibir comprobantes", key=f"ct_w_{v}")
                qr = st.file_uploader("Código QR (opcional)", type=["png", "jpg", "jpeg"], key=f"ct_q_{v}")
                if st.form_submit_button("GUARDAR CUENTA", type="primary", **KW):
                    qid = X.guardar_evidencia(qr.getvalue(), qr.name, "", "QR_Pago", user) if qr else ""
                    N.agregar("cuentas_pago", {"ID": N.nueva_id("CP"), "Tipo": tipo, "Titular": tit.strip(), "Numero": num.strip(),
                                               "QR_Archivo_ID": qid, "WhatsApp": wa.strip(), "Activa": "SI"})
                    U.flash("ok", "✅ Cuenta guardada.")
                    U.nueva_version("cta_new")
                    st.rerun()


# ══════════════════════════════════════════════════════════════
# PROPIETARIO · Servicios de profesionales (estilo Doctoralia, pago manual gratis)
# ══════════════════════════════════════════════════════════════
def pagina_servicios_pro():
    _exigir_owner()
    U.banner("Owner", "Servicios de profesionales", f"Profesionales que ofrecen sus servicios. Comisión por servicio: {N.cop(X.COMISION_FIJA_COP)}.")
    t1, t2, t3 = st.tabs(["🩺 Profesionales", "📅 Reservas", "💵 Liquidar"])

    with t1:
        sv = N.leer("servicios_pro")
        if not sv.empty:
            U.tabla(sv)
        v = U.ver("sp_new")
        with st.form(f"form_sp_{v}"):
            st.markdown("##### ➕ Publicar profesional")
            a, b = st.columns(2)
            nom = a.text_input("Nombre del profesional", key=f"sp_n_{v}")
            prof = b.text_input("Profesión (médico, fisioterapeuta…)", key=f"sp_p_{v}")
            cv = st.text_area("Resumen de la hoja de vida", key=f"sp_c_{v}")
            a, b, c = st.columns(3)
            tar = a.number_input("Tarifa por servicio (COP)", min_value=0.0, step=5000.0, key=f"sp_t_{v}")
            dis = b.text_input("Disponibilidad (ej. Lun-Vie 8-12)", key=f"sp_d_{v}")
            ciu = c.text_input("Ciudad", key=f"sp_ci_{v}")
            if st.form_submit_button("PUBLICAR", type="primary", **KW):
                if not nom.strip() or not prof.strip() or tar <= 0:
                    st.error("Nombre, profesión y tarifa son obligatorios.")
                else:
                    com, neto = X.calcular_comision(tar)
                    N.agregar("servicios_pro", {"ID": N.nueva_id("SP"), "Profesional": nom.strip(), "Profesion": prof.strip(),
                                                "Resumen_CV": cv.strip(), "Tarifa": tar, "Disponibilidad": dis.strip(),
                                                "Ciudad": ciu.strip(), "Activo": "SI"})
                    U.flash("ok", f"✅ Publicado. Por cada servicio de {N.cop(tar)} el profesional recibe {N.cop(neto)} y la plataforma {N.cop(com)}.")
                    U.nueva_version("sp_new")
                    st.rerun()

    with t2:
        sv = N.leer("servicios_pro")
        if sv.empty:
            st.info("Primero publique un profesional.")
        else:
            v = U.ver("sp_res")
            with st.form(f"form_res_{v}"):
                st.markdown("##### ➕ Registrar reserva")
                opciones = {f"{r['Profesional']} · {r['Profesion']} · {N.cop(N._num(r['Tarifa']))}": r["ID"] for r in sv.to_dict("records")}
                sel = st.selectbox("Servicio", list(opciones), key=f"rs_s_{v}")
                a, b = st.columns(2)
                cli = a.text_input("Cliente (nombre y WhatsApp)", key=f"rs_c_{v}")
                fec = b.text_input("Fecha y hora acordada", key=f"rs_f_{v}")
                if st.form_submit_button("RESERVAR", type="primary", **KW):
                    if not cli.strip() or not fec.strip():
                        st.error("Cliente y fecha son obligatorios.")
                    else:
                        X.reservar_servicio(opciones[sel], cli.strip(), fec.strip())
                        U.flash("ok", "✅ Reserva creada. Cuando el cliente pague, márquela como pagada abajo.")
                        U.nueva_version("sp_res")
                        st.rerun()
        rs = N.leer("reservas_pro")
        if not rs.empty:
            U.tabla(rs)
            ids = rs["ID"].tolist()
            sel = st.selectbox("Gestionar reserva", ids, key="rs_g")
            a, b = st.columns(2)
            pago = a.selectbox("Estado del pago", ["Pendiente", "Pagado", "Reembolsado"], key="rs_pg")
            est = b.selectbox("Estado del servicio", ["Programado", "Realizado", "Cancelado"], key="rs_es")
            if st.button("ACTUALIZAR RESERVA", type="primary", key="rs_btn"):
                N.actualizar("reservas_pro", "ID", sel, {"Estado_Pago": pago, "Estado_Servicio": est})
                N.log_control(st.session_state.usuario, "RESERVA", f"{sel} · {pago} · {est}")
                st.rerun()

    with t3:
        rs = N.leer("reservas_pro")
        if rs.empty:
            st.info("Aún no hay reservas.")
            return
        pend = rs[(rs["Estado_Pago"] == "Pagado") & (rs["Estado_Servicio"] == "Realizado") & (rs["Liquidado"].str.upper() != "SI")]
        if pend.empty:
            st.info("No hay servicios pendientes de liquidar (deben estar pagados y realizados).")
            return
        sv = N.leer("servicios_pro").set_index("ID")
        pend = pend.assign(Profesional=pend["ID_Servicio"].map(lambda i: sv["Profesional"].get(i, "")))
        res = pend.groupby("Profesional")["Neto_Profesional"].apply(lambda x: sum(N._num(y) for y in x))
        for nombre, total in res.items():
            st.markdown(f"**{nombre}** → pagarle **{N.cop(total)}** (ya descontada su comisión)")
        if st.button("MARCAR TODO COMO LIQUIDADO (ya les transferí)", type="primary", key="liq_btn"):
            for rid in pend["ID"]:
                N.actualizar("reservas_pro", "ID", rid, {"Liquidado": "SI"})
            N.log_control(st.session_state.usuario, "LIQUIDACION", f"{len(pend)} reservas")
            st.rerun()


# ══════════════════════════════════════════════════════════════
# GERIÁTRICO · Cambio de turno
# ══════════════════════════════════════════════════════════════
def pagina_turnos():
    U.banner("Enfermeria", "Cambio de turno", "Entregue el turno con las novedades y lo pendiente. Queda registrado y no se puede editar.")
    user = st.session_state.usuario
    pend = X.pendientes_del_dia()
    if pend:
        st.warning("Pendiente para el turno que entra: " + pend)
    v = U.ver("turno")
    with st.form(f"form_turno_{v}"):
        a, b = st.columns(2)
        ts = a.selectbox("Turno que sale", ["Mañana", "Tarde", "Noche"], key=f"tu_s_{v}")
        te = b.selectbox("Turno que entra", ["Tarde", "Noche", "Mañana"], key=f"tu_e_{v}")
        a, b = st.columns(2)
        rs = a.text_input("Quien entrega", value=user, key=f"tu_rs_{v}")
        re_ = b.text_input("Quien recibe", key=f"tu_re_{v}")
        nov = st.text_area("Novedades del turno (caídas, ánimo, familia, medicamentos…)", key=f"tu_n_{v}")
        pen = st.text_area("Pendientes para el turno que entra", value=pend, key=f"tu_p_{v}")
        if st.form_submit_button("ENTREGAR TURNO", type="primary", **KW):
            if not re_.strip():
                st.error("Escriba quién recibe el turno.")
            else:
                try:
                    X.registrar_entrega_turno(ts, rs.strip(), te, re_.strip(), nov, pen)
                    N.log(user, "ENTREGA_TURNO", f"{ts} -> {te}")
                    U.flash("ok", "✅ Turno entregado.")
                    U.nueva_version("turno")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
    tel = st.text_input("WhatsApp de quien recibe (para avisarle lo pendiente)", key="tu_wa")
    if tel.strip() and pend:
        st.markdown(f"[📲 Avisar al turno entrante por WhatsApp]({NT.wa_link(tel, NT.msg_turno(pend))})")
    hist = N.leer("turnos_entrega")
    if not hist.empty:
        st.markdown("##### Últimas entregas")
        U.tabla(hist.sort_values("Fecha_Hora", ascending=False).head(15))


# ══════════════════════════════════════════════════════════════
# GERIÁTRICO · Pagos de familias y constancia por residente
# ══════════════════════════════════════════════════════════════
def pagina_pagos_familia():
    U.banner("Familias", "Pagos y certificados", "Registre el pago de cada residente y descargue la constancia para la familia.")
    user = st.session_state.usuario
    res = N.leer("residentes")
    if res.empty:
        st.info("No hay residentes registrados.")
        return
    nombres = {r["Cedula"]: r["Nombre"] for r in res.to_dict("records")}
    v = U.ver("pago_fam")
    with st.form(f"form_pf_{v}"):
        ced = st.selectbox("Residente", list(nombres), format_func=lambda c: nombres[c], key=f"pf_r_{v}")
        a, b, c = st.columns(3)
        mes = a.text_input("Mes que paga (ej. Diciembre 2026)", key=f"pf_m_{v}")
        monto = b.number_input("Monto (COP)", min_value=0.0, step=10000.0, key=f"pf_v_{v}")
        ref = c.text_input("Referencia / comprobante", key=f"pf_x_{v}")
        if st.form_submit_button("REGISTRAR PAGO", type="primary", **KW):
            if not mes.strip():
                st.error("Escriba el mes que se paga.")
            else:
                try:
                    X.registrar_pago_familia(ced, mes.strip(), monto, ref.strip(), user)
                    N.log(user, "PAGO_FAMILIA", f"{ced} · {mes}")
                    U.flash("ok", "✅ Pago registrado.")
                    U.nueva_version("pago_fam")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
    pg = N.leer("pagos_familia")
    if pg.empty:
        return
    pg = pg.assign(Residente=pg["Cedula"].map(lambda c: nombres.get(c, c))).sort_values("Fecha_Hora", ascending=False)
    U.tabla(pg)
    sel = st.selectbox("Constancia de pago", pg["ID"].tolist(),
                       format_func=lambda i: f"{i} · {pg[pg['ID'] == i].iloc[0]['Residente']} · {pg[pg['ID'] == i].iloc[0]['Mes']}", key="pf_sel")
    nombre_geri = (st.session_state.get("_cli") or {}).get("Nombre", "Hogar geriátrico")
    fila = pg[pg["ID"] == sel].iloc[0]
    html = X.certificado_pago_html(sel, nombre_geri, fila["Residente"])
    st.download_button("⬇️ Descargar constancia (abrir e imprimir o guardar como PDF)", html.encode("utf-8"),
                       file_name=f"constancia_{sel}.html", mime="text/html", key="pf_dl")
    cuentas = N.leer("cuentas_pago")
    if st.text_input("WhatsApp del acudiente (para avisar que recibimos el pago)", key="pf_wa").strip():
        st.markdown(f"[📲 Avisar pago recibido]({NT.wa_link(st.session_state['pf_wa'], NT.msg_pago_recibido(fila['Residente'], N._num(fila['Monto']), fila['Mes']))})")


# ══════════════════════════════════════════════════════════════
# GERIÁTRICO · Comprar paquetes de actividades
# ══════════════════════════════════════════════════════════════
def pagina_paquetes():
    U.banner("Admin", "Paquetes de actividades", "Compre paquetes listos de actividades para sus residentes. Al pagarlos se instalan en su geriátrico.")
    tid = N.tenant_actual()
    pq = N.leer("paquetes_actividades")
    pq = pq[pq["Activo"].str.upper() != "NO"] if not pq.empty else pq
    if pq.empty:
        st.info("Aún no hay paquetes disponibles.")
    for p in pq.to_dict("records"):
        with st.expander(f"📦 {p['Nombre']} · {N.cop(N._num(p['Precio']))} · {p['Frecuencia']}"):
            st.write(p["Descripcion"])
            st.markdown("**Incluye:**\n" + "\n".join(f"- {l.split('|')[0].strip()}" for l in str(p["Actividades"]).splitlines()))
            cod = st.text_input("Código de referido (opcional)", key=f"pq_c_{p['ID']}")
            if st.button("Solicitar este paquete", key=f"pq_b_{p['ID']}", type="primary", **KW):
                try:
                    cid, final = X.solicitar_paquete(p["ID"], tid, cod)
                    st.session_state["pq_ok"] = (cid, final)
                    st.rerun()
                except (KeyError, ValueError) as e:
                    st.error(str(e.args[0]))
    if "pq_ok" in st.session_state:
        cid, final = st.session_state.pop("pq_ok")
        st.success(f"Solicitud {cid} creada por {N.cop(final)}. Pague y envíe el comprobante al propietario; cuando lo confirme, vuelva aquí y pulse «Instalar».")
    cp = N.leer("compras_paquetes")
    mias = cp[cp["Geriatrico"] == tid] if not cp.empty else cp
    if not mias.empty:
        st.markdown("##### Mis compras")
        U.tabla(mias)
        for c in mias.to_dict("records"):
            if c["Estado_Pago"] == "Pagado" and str(c["Instalado"]).upper() != "SI":
                if st.button(f"⬇️ Instalar actividades de {c['ID']}", key=f"pq_i_{c['ID']}", type="primary", **KW):
                    try:
                        n = X.instalar_paquete(c["ID"], tid)
                        N.log(st.session_state.usuario, "PAQUETE_INSTALADO", c["ID"])
                        U.flash("ok", f"✅ Se instalaron {n} actividades. Ya aparecen en «Actividades y rondas».")
                        st.rerun()
                    except (KeyError, ValueError) as e:
                        st.error(str(e.args[0]))


# ══════════════════════════════════════════════════════════════
# PROPIETARIO · Vender paquetes de actividades
# ══════════════════════════════════════════════════════════════
def pagina_paquetes_owner():
    _exigir_owner()
    U.banner("Owner", "Paquetes de actividades", "Cree paquetes de actividades para vender a los geriátricos y confirme los pagos.")
    t1, t2 = st.tabs(["📦 Paquetes", "🧾 Compras"])
    with t1:
        pq = N.leer("paquetes_actividades")
        if not pq.empty:
            U.tabla(pq)
        v = U.ver("pq_new")
        with st.form(f"form_pq_{v}"):
            a, b, c = st.columns(3)
            nom = a.text_input("Nombre del paquete", key=f"pq_n_{v}")
            pre = b.number_input("Precio (COP)", min_value=0.0, step=10000.0, key=f"pq_p_{v}")
            fre = c.selectbox("Frecuencia", ["Diaria", "Semanal", "Mensual"], key=f"pq_f_{v}")
            des = st.text_area("Descripción", key=f"pq_d_{v}")
            acts = st.text_area("Actividades (una por línea: Título | Descripción | Turno)",
                                placeholder="Estimulación cognitiva | Juegos de memoria 30 min | Mañana\nCaminata asistida | Paseo por el jardín | Tarde",
                                key=f"pq_a_{v}")
            if st.form_submit_button("CREAR PAQUETE", type="primary", **KW):
                try:
                    X.crear_paquete(nom, des, pre, fre, acts)
                    U.flash("ok", "✅ Paquete creado.")
                    U.nueva_version("pq_new")
                    st.rerun()
                except ValueError as e:
                    st.error(str(e))
    with t2:
        cp = N.leer("compras_paquetes")
        if cp.empty:
            st.info("Aún no hay compras.")
            return
        U.tabla(cp.sort_values("Fecha_Hora", ascending=False))
        sel = st.selectbox("Compra", cp["ID"].tolist(), key="cpq_sel")
        est = st.selectbox("Estado del pago", ["Pendiente", "Pagado", "Reembolsado"], key="cpq_est")
        if st.button("ACTUALIZAR PAGO", type="primary", key="cpq_btn"):
            N.actualizar("compras_paquetes", "ID", sel, {"Estado_Pago": est})
            N.log_control(st.session_state.usuario, "COMPRA_PAQUETE", f"{sel} · {est}")
            st.rerun()


# Mapa clave -> función, para que app.py enrute con una sola línea
PAGINAS = {
    "Protocolos": pagina_protocolos,
    "Actividades": pagina_actividades,
    "PortalFamilia": pagina_portal_admin,
    "Directorio": pagina_directorio,
    "Marketplace": pagina_marketplace,
    "Referidos": pagina_referidos,
    "ServiciosPro": pagina_servicios_pro,
    "Turnos": pagina_turnos,
    "PagosFamilia": pagina_pagos_familia,
    "Paquetes": pagina_paquetes,
    "PaquetesOwner": pagina_paquetes_owner,
}
PAGINAS_OWNER = [("Directorio", "🏘", "Directorio de hogares"), ("Marketplace", "🛍", "Marketplace"), ("Referidos", "🎁", "Referidos"), ("ServiciosPro", "🩺", "Servicios de profesionales"), ("PaquetesOwner", "📦", "Paquetes de actividades")]
