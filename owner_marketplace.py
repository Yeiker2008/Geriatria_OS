# -*- coding: utf-8 -*-
import streamlit as st
import marketplace_pro as MP
import nucleo as N
import ui as U


def render_owner_mk():
    U.cabecera("Marketplace · Control y Regulación", "Verificación de pagos en custodia, liquidación a vendedores y regulación de tiendas.")
    t1, t2, t3 = st.tabs(["📦 Órdenes y Custodia", "🏪 Regular Vendedores", "🛡️ Moderar Catálogo"])

    with t1:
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

            sec = st.radio("Sección", [f"🟡 Por verificar pago ({len(df_verif)})", f"🔵 En camino ({len(df_camino)})", f"🟠 Listas para pagar al vendedor ({len(df_por_pagar)})", f"🟢 Historial ya pagado ({len(df_liq_ok)})"], horizontal=True)
            df_act = df_verif if sec.startswith("🟡") else (df_camino if sec.startswith("🔵") else (df_por_pagar if sec.startswith("🟠") else df_liq_ok))
            if df_act.empty:
                st.info("No hay órdenes en esta sección.")
            else:
                etq = {r["ID"]: f"{r['ID']} · {r['Vendedor']} · {N.cop(N._num(r['Total']))} ({r['Estado_Pago']})" for r in df_act.to_dict("records")}
                sel = st.selectbox("Selecciona una orden para auditar o pagar", list(etq.keys()), format_func=lambda x: etq.get(x, x))
                o = next(iter(df_act[df_act["ID"] == sel].to_dict("records")))
                vd = MP.leer_tabla_cache("vendedores")
                cta_v = "Ver pestaña Regular Vendedores"
                if not vd.empty:
                    fv = vd[(vd.get("ID", "") == o.get("ID_Vendedor", "")) | (vd.get("Nombre_Tienda", "") == o.get("Vendedor", ""))]
                    if not fv.empty:
                        cta_v = str(next(iter(fv.to_dict("records"))).get("Cuenta_Pago", cta_v)).split("|").strip()

                with st.container(border=True):
                    c1, c2, c3 = st.columns(3)
                    c1.metric("💵 Pagó el comprador", N.cop(N._num(o.get("Total", 0))))
                    c2.metric("💸 Pagar al vendedor", N.cop(N._num(o.get("Neto_Vendedor", 0))))
                    c3.metric("🏆 Comisión plataforma", N.cop(N._num(o.get("Comision", 0))))
                    st.markdown(f"**👤 Comprador y entrega:** {o.get('Comprador', '')}")
                    st.markdown(f"**💳 Estado pago:** `{o.get('Estado_Pago', '')}` · **🚚 Envío (vendedor):** `{o.get('Estado_Envio', '')}` ({o.get('Transportadora', '')} {o.get('Guia', '')})")
                    st.info(f"🏦 **Cuenta del vendedor ({o.get('Vendedor', '')}):** `{cta_v}`")
                    raw_c = MP.buscar_comprobante_orden(sel, o.get("Comprobante_URL", ""))
                    if raw_c:
                        st.markdown("**📸 Comprobante adjunto:**")
                        st.image(raw_c, caption=f"Comprobante orden {sel}", width=340)
                    else:
                        st.caption("ℹ️ Aún no hay imagen de comprobante adjunta.")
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
                                U.flash("ok", "📦 Orden marcada como entregada.")
                                st.rerun()
                        with b2.expander("💸 Adjudicar pago al vendedor y subir comprobante"):
                            sop = st.file_uploader("Captura de transferencia al vendedor", type=["png", "jpg", "jpeg", "webp"])
                            if st.button("📤 Adjudicar pago y enviar comprobante", type="primary"):
                                u_s = ""
                                if sop:
                                    bi, mm = MP.optimizar_imagen(sop)
                                    u_s = MP.subir_archivo_drive(bi, f"LIQ_{sel}.jpg", mm, subcarpeta="Liquidaciones")
                                MP.actualizar_orden_campo(sel, {"Estado_Pago": "Liquidado al vendedor", "Comprobante_URL": u_s or o.get("Comprobante_URL", "")})
                                U.flash("ok", "💸 Pago adjudicado y comprobante disponible para el vendedor.")
                                st.rerun()

    with t2:
        vd = MP.leer_tabla_cache("vendedores")
        if vd.empty:
            st.info("Sin vendedores aún.")
        else:
            U.tabla(vd[[c for c in ("ID", "Nombre_Tienda", "Titular", "Pais", "Ciudad", "Correo", "Cuenta_Pago", "Nivel_Verificacion", "Activo") if c in vd.columns]])
            sv = st.selectbox("Regular tienda", vd["ID"].tolist())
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
        if pr.empty:
            st.info("Sin publicaciones en catálogo.")
        else:
            U.tabla(pr[[c for c in ("ID", "Vendedor", "Nombre", "Categoria", "Precio", "Stock", "Pais", "Activo") if c in pr.columns]])
            sp = st.selectbox("Publicación a moderar", pr["ID"].tolist())
            if st.button("🚫 Retirar publicación por incumplimiento"):
                N.actualizar("productos", "ID", sp, {"Activo": "NO"})
                MP.limpiar_cache_mk()
                U.flash("ok", "🚫 Publicación retirada.")
                st.rerun()
