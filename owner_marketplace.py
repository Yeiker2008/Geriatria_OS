# -*- coding: utf-8 -*-
import streamlit as st
import marketplace_pro as MP
import nucleo as N
import ui as U


def _filtrar_periodo(df, key_pref):
    df_e = MP.enriquecer_fechas_df(df)
    if df_e.empty or "_Anio" not in df_e.columns:
        return df_e
    c1, c2, c3, c4 = st.columns(4)
    a_sel = c1.selectbox("📅 Año", ["Todos"] + sorted(df_e["_Anio"].unique().tolist(), reverse=True), key=f"{key_pref}_a")
    d1 = df_e if a_sel == "Todos" else df_e[df_e["_Anio"] == a_sel]
    m_sel = c2.selectbox("🗓️ Mes", ["Todos"] + sorted(d1["_Mes"].unique().tolist(), reverse=True), key=f"{key_pref}_m")
    d2 = d1 if m_sel == "Todos" else d1[d1["_Mes"] == m_sel]
    s_sel = c3.selectbox("📆 Semana", ["Todas"] + sorted(d2["_Semana"].unique().tolist(), reverse=True), key=f"{key_pref}_s")
    d3 = d2 if s_sel == "Todas" else d2[d2["_Semana"] == s_sel]
    d_sel = c4.selectbox("🕒 Día", ["Todos"] + sorted(d3["_Dia"].unique().tolist(), reverse=True), key=f"{key_pref}_d")
    return d3 if d_sel == "Todos" else d3[d3["_Dia"] == d_sel]


def render_owner_mk():
    st.subheader("🛍️ Marketplace · Control y Regulación")
    t1, t2, t3 = st.tabs(["📦 Órdenes y Custodia", "🏪 Regular Vendedores", "🛡️ Moderar Catálogo"])
    with t1:
        od = MP.leer_tabla_cache("ordenes")
        if od.empty:
            st.info("Aún no hay órdenes en VitalMarket.")
            return
        od_p = _filtrar_periodo(od.iloc[::-1], "own_per")
        k1, k2, k3 = st.columns(3)
        k1.metric("📦 Órdenes del período", len(od_p))
        k2.metric("💰 Volumen del período", N.cop(sum(N._num(x) for x in od_p["Total"])))
        k3.metric("🏆 Comisiones del período", N.cop(sum(N._num(x) for x in od_p["Comision"])))
        ep_s, ee_s = od_p["Estado_Pago"].astype(str), od_p["Estado_Envio"].astype(str)
        df_verif = od_p[ep_s.str.contains("Pendiente|verificacion", case=False, na=False)]
        df_liq_ok = od_p[ep_s.str.contains("Liquidado", case=False, na=False)]
        df_por_pagar = od_p[(~ep_s.str.contains("Pendiente|verificacion|Liquidado", case=False, na=False)) & (ee_s.str.contains("Entregado", case=False, na=False))]
        df_camino = od_p[(~ep_s.str.contains("Pendiente|verificacion|Liquidado", case=False, na=False)) & (~ee_s.str.contains("Entregado", case=False, na=False))]
        sec = st.radio("Sección", [f"🟡 Por verificar ({len(df_verif)})", f"🔵 En camino ({len(df_camino)})", f"🟠 Por pagar ({len(df_por_pagar)})", f"🟢 Pagadas ({len(df_liq_ok)})"], horizontal=True)
        df_act = df_verif if sec.startswith("🟡") else (df_camino if sec.startswith("🔵") else (df_por_pagar if sec.startswith("🟠") else df_liq_ok))
        if df_act.empty:
            st.info("No hay órdenes en esta sección.")
        else:
            etq = {r["ID"]: f"{r['ID']} · {r['Vendedor']} · {N.cop(N._num(r['Total']))} ({r['Estado_Pago']})" for r in df_act.to_dict("records")}
            sel = st.selectbox("Selecciona una orden", list(etq.keys()), format_func=lambda x: etq.get(x, x))
            o = next(iter(df_act[df_act["ID"] == sel].to_dict("records")))
            vd = MP.leer_tabla_cache("vendedores")
            v_row = next(iter(vd[(vd.get("ID", "") == o.get("ID_Vendedor", "")) | (vd.get("Nombre_Tienda", "") == o.get("Vendedor", ""))].to_dict("records")), {}) if not vd.empty else {}
            cta_v = next(iter(str(v_row.get("Cuenta_Pago", "Ver pestaña Regular Vendedores")).split("|"))).strip()
            with st.container(border=True):
                c1, c2, c3 = st.columns(3)
                c1.metric("💵 Pagó el comprador", N.cop(N._num(o.get("Total", 0))))
                c2.metric("💸 Pagar al vendedor", N.cop(N._num(o.get("Neto_Vendedor", 0))))
                c3.metric("🏆 Comisión plataforma", N.cop(N._num(o.get("Comision", 0))))
                st.markdown(f"**👤 Comprador:** {o.get('Comprador', '')} · **💳 Pago:** `{o.get('Estado_Pago', '')}` · **🚚 Envío:** `{o.get('Estado_Envio', '')}`")
                st.info(f"🏦 **Cuenta del vendedor ({o.get('Vendedor', '')}):** `{cta_v}`")
                pdf_own = MP.generar_factura_liquidacion_vendedor_pdf(o, v_row, v_row.get("Pais", "Colombia"))
                st.download_button("📄 Descargar Comprobante / Liquidación Oficial (PDF)", data=pdf_own, file_name=f"Liquidacion_{sel}.pdf", mime="application/pdf", key=f"pdf_own_{sel}")
                raw_c = MP.buscar_comprobante_orden(sel, o.get("Comprobante_URL", ""))
                if raw_c:
                    st.image(raw_c, caption=f"Comprobante orden {sel}", width=340)
                if "Liquidado" not in str(o.get("Estado_Pago", "")):
                    b1, b2 = st.columns(2)
                    if "Pendiente" in str(o.get("Estado_Pago", "")) or "verificacion" in str(o.get("Estado_Pago", "")).lower():
                        if b1.button("✅ Confirmar pago recibido", type="primary", use_container_width=True):
                            MP.actualizar_orden_campo(sel, {"Estado_Pago": "Pagado en custodia", "Estado_Envio": "Listo para despachar"})
                            U.flash("ok", "✅ Pago confirmado.")
                            st.rerun()
                    elif "Entregado" not in str(o.get("Estado_Envio", "")):
                        if b1.button("📦 Marcar entregado (por rastreo)", type="primary", use_container_width=True):
                            MP.actualizar_orden_campo(sel, {"Estado_Envio": "Entregado (Verificado por guía)"})
                            U.flash("ok", "📦 Marcada como entregada.")
                            st.rerun()
                    with b2.expander("💸 Adjudicar pago al vendedor y subir comprobante"):
                        sop = st.file_uploader("Captura de transferencia al vendedor", type=["png", "jpg", "jpeg", "webp"])
                        if st.button("📤 Adjudicar pago y enviar comprobante", type="primary"):
                            u_s = ""
                            if sop:
                                bi, mm = MP.optimizar_imagen(sop)
                                u_s = MP.subir_archivo_drive(bi, f"LIQ_{sel}.jpg", mm, subcarpeta="Liquidaciones")
                            MP.actualizar_orden_campo(sel, {"Estado_Pago": "Liquidado al vendedor", "Comprobante_URL": u_s or o.get("Comprobante_URL", "")})
                            U.flash("ok", "💸 Pago adjudicado al vendedor.")
                            st.rerun()
    with t2:
        vd = MP.leer_tabla_cache("vendedores")
        if not vd.empty:
            U.tabla(vd[[c for c in ("ID", "Nombre_Tienda", "Titular", "Pais", "Ciudad", "Correo", "Cuenta_Pago", "Nivel_Verificacion", "Activo") if c in vd.columns]])
            sv = st.selectbox("Regular tienda", vd["ID"].tolist())
            row_v = vd[vd["ID"] == sv].iloc[0].to_dict()
            if row_v.get("Nota_Auditoria"):
                st.info(f"🔎 Pre-análisis interno: {row_v['Nota_Auditoria']}")
            c_img1, c_img2 = st.columns(2)
            b_av = MP.obtener_bytes_drive(row_v.get("Doc_Verif_URL", ""))
            b_sp = MP.obtener_bytes_drive(row_v.get("Soporte_Verif_URL", ""))
            if b_av: c_img1.image(b_av, caption="Foto de perfil (Rostro)", width=180)
            if b_sp: c_img2.image(b_sp, caption=f"Soporte ({row_v.get('Especialidad', 'General')})", width=260)
            ca, cb = st.columns(2)
            if ca.button("✅ Aprobar Sello Verificado", type="primary"):
                N.actualizar("vendedores", "ID", sv, {"Nivel_Verificacion": "Verificado", "Activo": "SI"})
                MP.limpiar_cache_mk()
                U.flash("ok", "✅ Tienda verificada.")
                st.rerun()
            if cb.button("⏸️ Suspender tienda"):
                N.actualizar("vendedores", "ID", sv, {"Activo": "NO"})
                MP.limpiar_cache_mk()
                U.flash("ok", "⏸️ Tienda suspendida.")
                st.rerun()
    with t3:
        pr = MP.leer_tabla_cache("productos")
        if not pr.empty:
            U.tabla(pr[[c for c in ("ID", "Vendedor", "Nombre", "Categoria", "Precio", "Stock", "Pais", "Activo") if c in pr.columns]])
            sp = st.selectbox("Publicación a moderar", pr["ID"].tolist())
            if st.button("🚫 Retirar publicación por incumplimiento"):
                N.actualizar("productos", "ID", sp, {"Activo": "NO"})
                MP.limpiar_cache_mk()
                U.flash("ok", "🚫 Publicación retirada.")
                st.rerun()
