# -*- coding: utf-8 -*-
"""portal_familia.py · Portal Exclusivo de Familias y Acudientes (Geriatría OS)."""
from html import escape
from urllib.parse import quote
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Portal de Familias · Geriatría OS", page_icon="🫀", layout="wide")

import nucleo as N
import nucleo_extra as X
import ui as U
import notificaciones as NT

try:
    import shell
    shell.inyectar_tema()
except Exception:
    pass

URL_MARKET = "https://" + "geriatriaos-market.streamlit.app"

st.markdown("""<style>
.pf-hero{background:linear-gradient(135deg,#0F172A,#0D9488);color:#FFF;padding:22px 26px;border-radius:18px;margin-bottom:16px;box-shadow:0 10px 25px rgba(13,148,136,.18)}
.pf-card{background:#FFF;border:1px solid #E2E8F0;border-radius:16px;padding:16px 18px;margin-bottom:12px;box-shadow:0 4px 12px rgba(15,23,42,.04)}
</style>""", unsafe_allow_html=True)

if "fam" not in st.session_state:
    _, c_mid, _ = st.columns([1, 1.4, 1])
    with c_mid:
        st.markdown("<div class='pf-hero' style='text-align:center'><div style='font-size:2rem'>🫀</div><h2 style='margin:4px 0;color:#FFF'>Portal de Familias</h2><p style='margin:0;opacity:.9;font-size:.9rem'>Acompaña el bienestar diario de tu ser querido en tiempo real</p></div>", unsafe_allow_html=True)
        with st.form("login_fam"):
            cod = st.text_input("Código del hogar geriátrico", placeholder="Ej: HOGAR01")
            usr = st.text_input("Usuario familiar")
            pw = st.text_input("Contraseña", type="password")
            if st.form_submit_button("Ingresar al portal →", type="primary", use_container_width=True):
                cfg = U.cfg()
                N.conectar(cfg)
                cli = N.buscar_cliente(cod)
                ok = bool(cli) and N.estado_servicio(cli)[0] and N.abrir_tenant(cfg, cli)
                if ok:
                    N.usar_tenant(cli["Codigo"])
                    reg = X.autenticar_familia(usr, pw)
                    if reg:
                        st.session_state.fam = {"tid": cli["Codigo"], "cedula": reg["Cedula"], "usuario": reg["Usuario"], "nombre_geri": cli["Nombre"]}
                        st.rerun()
                st.error("❌ Código de hogar, usuario o contraseña incorrectos.")
    st.stop()

fam = st.session_state.fam
N.conectar(U.cfg())
cli = N.buscar_cliente(fam["tid"])
N.abrir_tenant(U.cfg(), cli)
N.usar_tenant(fam["tid"])
X.purga_diaria_si_toca()

res = N.leer("residentes")
r_df = res[res["Cedula"].astype(str) == str(fam["cedula"])] if not res.empty else res
r_row = r_df.iloc[0].to_dict() if not r_df.empty else {}
nombre = r_row.get("Nombre", "Su familiar")
hab = r_row.get("Habitacion", "Asignada")
alergias = r_row.get("Alergias", "Ninguna registrada")
cfg_h = N.config_hogar() if hasattr(N, "config_hogar") else {}
dir_hogar = str(cfg_h.get("Direccion") or cli.get("Ciudad") or "").strip()
ciu_hogar = str(cfg_h.get("Ciudad") or cli.get("Ciudad") or "Colombia").strip()
wa_hogar = str(cfg_h.get("WhatsApp") or cli.get("WhatsApp") or "").strip()

c_h1, c_h2 = st.columns([4.5, 1])
c_h1.markdown(
    f"<div class='pf-hero'><div><span style='font-size:.82rem;opacity:.85'>🏥 {escape(fam['nombre_geri'])} · 📍 {escape(ciu_hogar)}</span>"
    f"<h2 style='margin:2px 0;color:#FFF'>👴 {escape(nombre)}</h2>"
    f"<span style='font-size:.85rem'>🛏️ Habitación: <b>{escape(str(hab))}</b> · ⚠️ Alergias: <b>{escape(str(alergias))}</b></span></div></div>", unsafe_allow_html=True)
if c_h2.button("🚪 Cerrar sesión", use_container_width=True):
    st.session_state.pop("fam", None)
    st.rerun()
if wa_hogar:
    st.link_button("📲 Contactar a Enfermería / Administración por WhatsApp", NT.wa_link(wa_hogar, f"Hola {fam['nombre_geri']}, soy familiar de {nombre}."), use_container_width=True)

t1, t2, t3, t4 = st.tabs(["❤️ Bienestar y Salud Hoy", "📸 Bitácora Visual", "🛒 Reposición de Insumos", "💳 Pagos y Solicitudes"])

with t1:
    st.markdown("#### 🩺 Monitoreo de Signos Vitales")
    vit = N.leer("vitales")
    vr = vit[vit["Cedula"].astype(str) == str(fam["cedula"])].iloc[::-1] if not vit.empty and "Cedula" in vit.columns else pd.DataFrame()
    if vr.empty:
        st.info("Aún no hay toma de signos vitales registrada hoy.")
    else:
        u_v = vr.iloc[0].to_dict()
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Presión Arterial", u_v.get("Presion", "—"), "Estable")
        k2.metric("Frecuencia Cardíaca", f"{u_v.get('Pulso', '—')} lpm")
        k3.metric("Temperatura", f"{u_v.get('Temperatura', '—')} °C")
        k4.metric("Saturación O2", f"{u_v.get('Saturacion', '—')}%")
        st.caption(f"🕒 Último control registrado: **{u_v.get('Fecha_Hora', '')}**")
        with st.expander("📊 Ver historial de controles recientes (últimos 7 registros)"):
            cols_v = [c for c in ("Fecha_Hora", "Presion", "Pulso", "Temperatura", "Saturacion", "Glucometria") if c in vr.columns]
            st.dataframe(vr[cols_v].head(7), use_container_width=True, hide_index=True)
            try:
                v_num = vr.head(10).iloc[::-1].copy()
                for col_n in ("Pulso", "Saturacion"):
                    if col_n in v_num.columns:
                        v_num[col_n] = pd.to_numeric(v_num[col_n], errors="coerce")
                c_plot = [c for c in ("Pulso", "Saturacion") if c in v_num.columns]
                if c_plot and "Fecha_Hora" in v_num.columns:
                    st.line_chart(v_num.set_index("Fecha_Hora")[c_plot], height=210)
            except Exception:
                pass

    st.divider()
    c_med, c_nov = st.columns(2)
    with c_med:
        st.markdown("#### 💊 Medicación Programada Hoy")
        dosis = N.dosis_de_hoy(fam["cedula"]) if hasattr(N, "dosis_de_hoy") else []
        if not dosis:
            st.info("Sin dosis programadas para hoy.")
        else:
            dadas = sum(1 for d in dosis if d.get("Estado") == "Dado")
            st.success(f"✅ **{dadas} de {len(dosis)}** dosis administradas hoy según horario médico.")
            for d in dosis:
                st.write(f"{'✅' if d.get('Estado') == 'Dado' else '⏰'} **{d.get('Hora', '')}** · {d.get('Medicamento', '')} ({d.get('Dosis', '')})")
    with c_nov:
        st.markdown("#### 🌞 Actividades y Cuidados del Día")
        novs = N.leer("novedades")
        nr = novs[novs["Cedula"].astype(str) == str(fam["cedula"])].iloc[::-1] if not novs.empty and "Cedula" in novs.columns else pd.DataFrame()
        if nr.empty:
            st.info("Sin novedades adicionales reportadas hoy.")
        else:
            for n_it in nr.head(5).to_dict("records"):
                st.markdown(f"<div class='pf-card'><b>{escape(str(n_it.get('Tipo', 'Cuidado')))}</b> · <span style='color:#64748B;font-size:.8rem'>{escape(str(n_it.get('Fecha_Hora', '')))}</span><br>{escape(str(n_it.get('Detalle', '')))}</div>", unsafe_allow_html=True)

with t2:
    st.markdown("#### 📸 Momentos y Evidencias Fotográficas de Hoy")
    st.caption("Por privacidad y protección de datos, las fotografías se eliminan automáticamente a las 12:00 a. m.")
    ev = X.evidencias_de_hoy(fam["cedula"])
    if not ev:
        st.info("Aún no se han compartido fotografías de actividades o alimentación hoy.")
    else:
        gcols = st.columns(2)
        for idx_e, e in enumerate(sorted(ev, key=lambda x: x["Fecha_Hora"], reverse=True)):
            with gcols[idx_e % 2]:
                with st.container(border=True):
                    st.markdown(f"**{escape(str(e['Tipo']))}** · 🕒 `{str(e['Fecha_Hora'])[11:16]}`")
                    img = X.bytes_evidencia(e["Archivo_ID"])
                    if img:
                        st.image(img, use_container_width=True)
                    if e.get("Descripcion"):
                        st.write(e["Descripcion"])
    st.divider()
    st.markdown("##### 📅 Agendar Visita Presencial o Videollamada")
    with st.form("pf_visita_form", clear_on_submit=True):
        v1, v2, v3 = st.columns(3)
        mod_v = v1.selectbox("Modalidad", ["Visita Presencial", "Videollamada WhatsApp"])
        fec_v = v2.date_input("Fecha deseada")
        hor_v = v3.time_input("Hora aproximada")
        if st.form_submit_button("Solicitar agenda al hogar", type="primary"):
            N.agregar("novedades", {"ID": N.nueva_id("NV"), "Fecha_Hora": N.fmt_fh(), "Cedula": fam["cedula"], "Residente": nombre, "Tipo": f"Agenda: {mod_v}", "Detalle": f"Solicitada para {fec_v} a las {str(hor_v)[:5]}", "Registrado_Por": f"Familiar ({fam['usuario']})"})
            st.success("✅ Solicitud de visita/videollamada registrada. Enfermería confirmará el espacio.")

with t3:
    st.markdown("#### 🛒 Botiquín Personal e Insumos (Reposición en 1 Clic)")
    st.info(f"🚚 **Entrega directa garantizada:** Cualquier pedido que hagas desde aquí llegará a **{fam['nombre_geri']}** (`{dir_hogar or ciu_hogar}`) a nombre de **{nombre}** sin que tengas que escribir direcciones.")
    stk = N.stock_meds(fam["cedula"])
    if stk.empty:
        st.write("Aún no hay medicamentos registrados en el inventario personal del residente.")
    else:
        for item in stk.to_dict("records"):
            med = item["Medicamento"]
            niv = item.get("Nivel", "ok")
            dias_r = item.get("Dias")
            link_vm = f"{URL_MARKET}/?sec=parati&q={quote(med)}&hogar={quote(fam['nombre_geri'])}&ciudad={quote(ciu_hogar)}&dir={quote(dir_hogar)}&res={quote(nombre)}"
            c_m1, c_m2 = st.columns([2.5, 1.3], vertical_alignment="center")
            if niv in ("crit", "warn"):
                c_m1.warning(f"{'🔴' if niv=='crit' else '🟡'} **{med}** · Quedan **{item['Stock']:g} uds** ({f'{dias_r:g} días' if dias_r is not None else 'Reponer pronto'})")
                c_m2.link_button(f"🛒 Reponer {med}", link_vm, type="primary", use_container_width=True)
            else:
                c_m1.success(f"🟢 **{med}** · Stock óptimo: **{item['Stock']:g} uds** ({f'{dias_r:g} días' if dias_r is not None else 'Al día'})")
                c_m2.link_button("Pedir extra", link_vm, use_container_width=True)

    st.divider()
    st.markdown("##### 🛍️ Accesos Rápidos en VitalMarket (Envío directo al hogar)")
    q_cols = st.columns(4)
    accesos = [("🩲 Pañales & Tena", "Pañales"), ("🥗 Suplementos Ensure", "Ensure"), ("🧴 Cremas & Piel", "Crema"), ("👩‍⚕️ Fisioterapia / Cuidador", "Fisioterapia")]
    for qc, (lbl_a, q_a) in zip(q_cols, accesos):
        u_a = f"{URL_MARKET}/?sec=parati&q={quote(q_a)}&hogar={quote(fam['nombre_geri'])}&ciudad={quote(ciu_hogar)}&dir={quote(dir_hogar)}&res={quote(nombre)}"
        qc.link_button(lbl_a, u_a, use_container_width=True)

with t4:
    c_p1, c_p2 = st.columns([1.2, 1])
    with c_p1:
        st.markdown("#### 🧾 Estado de Cuenta y Mensualidades")
        pagos = N.leer("pagos")
        pr_fam = pagos[pagos["Cedula"].astype(str) == str(fam["cedula"])].iloc[::-1] if not pagos.empty and "Cedula" in pagos.columns else pd.DataFrame()
        if pr_fam.empty:
            st.info("No hay movimientos de facturación registrados aún.")
        else:
            cols_p = [c for c in ("Fecha", "Concepto", "Mes", "Monto", "Estado", "Metodo") if c in pr_fam.columns]
            st.dataframe(pr_fam[cols_p], use_container_width=True, hide_index=True)

        st.markdown("#### ✉️ Enviar Solicitud o Autorización al Hogar")
        with st.form("pf_buzon_form", clear_on_submit=True):
            asunto_f = st.selectbox("Tipo de solicitud", ["Autorización de salida / visita", "Consulta sobre medicación o dieta", "Envío de insumos / encomienda", "Solicitud administrativa"])
            msg_f = st.text_area("Escribe tu mensaje para la dirección del hogar", height=90)
            if st.form_submit_button("Enviar mensaje al hogar", type="primary") and msg_f.strip():
                N.agregar("novedades", {"ID": N.nueva_id("NV"), "Fecha_Hora": N.fmt_fh(), "Cedula": fam["cedula"], "Residente": nombre, "Tipo": f"Familia: {asunto_f}", "Detalle": msg_f.strip(), "Registrado_Por": f"Familiar ({fam['usuario']})"})
                st.success("✅ Mensaje entregado al equipo del hogar.")

    with c_p2:
        st.markdown("#### 💳 Medios de Pago Oficiales")
        cu = N.leer("cuentas_pago")
        cu = cu[cu["Activa"].str.upper() != "NO"] if not cu.empty and "Activa" in cu.columns else cu
        if cu.empty:
            st.info("Consulta directamente con administración los datos bancarios.")
        else:
            for c in cu.to_dict("records"):
                with st.container(border=True):
                    st.write(f"**{c['Tipo']}** · {c['Titular']}")
                    st.code(str(c["Numero"]))
                    if c.get("QR_Archivo_ID"):
                        q_img = X.bytes_evidencia(c["QR_Archivo_ID"])
                        if q_img:
                            st.image(q_img, width=190)
                    if c.get("WhatsApp"):
                        st.link_button("📲 Enviar comprobante por WhatsApp", NT.wa_link(c["WhatsApp"], f"Hola, envío comprobante de pago de {nombre} ({fam['nombre_geri']})."), use_container_width=True)
