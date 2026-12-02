# -*- coding: utf-8 -*-
"""portal_familia.py · Portal exclusivo para familiares y acudientes (4 ventanas + reposición 1 clic)."""
from urllib.parse import quote
import streamlit as st

st.set_page_config(page_title="Portal de Familias · Geriatría OS", page_icon="🫀", layout="centered")

import nucleo as N
import nucleo_extra as X
import ui as U

try:
    import shell
    shell.inyectar_tema()
except Exception:
    pass

URL_MARKET = "https://streamlit.app"

st.title("🫀 Portal de Familias")

if "fam" not in st.session_state:
    with st.form("login_fam"):
        cod = st.text_input("Código del geriátrico")
        usr = st.text_input("Usuario familiar")
        pw = st.text_input("Contraseña", type="password")
        if st.form_submit_button("Ingresar al portal", type="primary", use_container_width=True):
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
            st.error("Datos incorrectos o servicio no disponible.")
    st.stop()

fam = st.session_state.fam
N.conectar(U.cfg())
cli = N.buscar_cliente(fam["tid"])
N.abrir_tenant(U.cfg(), cli)
N.usar_tenant(fam["tid"])
X.purga_diaria_si_toca()

res = N.leer("residentes")
r = res[res["Cedula"] == fam["cedula"]]
nombre = r.iloc[0]["Nombre"] if not r.empty else "su familiar"
cfg_h = N.config_hogar() if hasattr(N, "config_hogar") else {}
dir_hogar = str(cfg_h.get("Direccion") or cli.get("Ciudad") or "").strip()
ciu_hogar = str(cfg_h.get("Ciudad") or cli.get("Ciudad") or "Colombia").strip()

c_top1, c_top2 = st.columns([4, 1])
c_top1.subheader(f"👴 {nombre} · {fam['nombre_geri']}")
if c_top2.button("🚪 Salir", use_container_width=True):
    st.session_state.pop("fam", None)
    st.rerun()

t1, t2, t3, t4 = st.tabs(["❤️ Bienestar Hoy", "📸 Bitácora Visual", "🛒 Reposición Insumos", "💳 Pagos"])

with t1:
    st.markdown("##### 🩺 Signos Vitales Recientes")
    vit = N.leer("vitales")
    vr = vit[vit["Cedula"] == fam["cedula"]].iloc[::-1] if not vit.empty and "Cedula" in vit.columns else vit
    if vr.empty:
        st.info("Aún no hay toma de signos vitales registrada hoy.")
    else:
        u_v = vr.iloc[0].to_dict()
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Presión", u_v.get("Presion", "—"))
        k2.metric("Pulso", f"{u_v.get('Pulso', '—')} lpm")
        k3.metric("Temp.", f"{u_v.get('Temperatura', '—')} °C")
        k4.metric("SatO2", f"{u_v.get('Saturacion', '—')}%")
        st.caption(f"Último control registrado: {u_v.get('Fecha_Hora', '')}")

with t2:
    st.caption("Evidencias y momentos de hoy. Las imágenes se eliminan automáticamente a las 12:00 a. m.")
    ev = X.evidencias_de_hoy(fam["cedula"])
    if not ev:
        st.info("Aún no hay novedades fotográficas publicadas hoy.")
    for e in sorted(ev, key=lambda x: x["Fecha_Hora"], reverse=True):
        st.markdown(f"**{e['Tipo']}** · {e['Fecha_Hora'][11:16]}")
        img = X.bytes_evidencia(e["Archivo_ID"])
        if img:
            st.image(img, use_container_width=True)
        if e["Descripcion"]:
            st.write(e["Descripcion"])
        st.divider()

with t3:
    st.markdown("##### 🛒 Reposición Inteligente de Medicamentos e Insumos")
    st.caption(f"Al pulsar comprar, se abrirá **VitalMarket** con la dirección de entrega de **{fam['nombre_geri']}** autocompletada.")
    stk = N.stock_meds(fam["cedula"])
    bajos = [s for s in stk.to_dict("records") if s.get("Nivel") in ("crit", "warn")] if not stk.empty else []
    if not bajos:
        st.success("✅ ¡Todo el botiquín e insumos personales de tu familiar están al día!")
    for item in bajos:
        med = item["Medicamento"]
        link_vm = f"{URL_MARKET}/?sec=parati&q={quote(med)}&hogar={quote(fam['nombre_geri'])}&ciudad={quote(ciu_hogar)}&dir={quote(dir_hogar)}&res={quote(nombre)}"
        st.warning(f"⚠️ **{med}** · Quedan **{item['Stock']:g} unidades** ({item.get('Dias', 0):g} días aprox.)")
        st.link_button(f"🛒 Comprar {med} en VitalMarket y enviar al hogar", link_vm, type="primary", use_container_width=True)
    link_gen = f"{URL_MARKET}/?sec=parati&hogar={quote(fam['nombre_geri'])}&ciudad={quote(ciu_hogar)}&dir={quote(dir_hogar)}&res={quote(nombre)}"
    st.link_button("🛍️ Explorar pañales, suplementos y cuidados en VitalMarket", link_gen, use_container_width=True)

with t4:
    cu = N.leer("cuentas_pago")
    cu = cu[cu["Activa"].str.upper() != "NO"] if not cu.empty else cu
    if cu.empty:
        st.info("Consulta directamente con la administración del hogar los medios de pago vigentes.")
    else:
        st.markdown("##### 💳 Medios de pago del hogar")
        for c in cu.to_dict("records"):
            st.write(f"**{c['Tipo']}** · {c['Titular']} · `{c['Numero']}`")
            if c.get("QR_Archivo_ID"):
                q = X.bytes_evidencia(c["QR_Archivo_ID"])
                if q:
                    st.image(q, width=200)
            if c.get("WhatsApp"):
                tel_w = "".join(ch for ch in str(c["WhatsApp"]) if ch.isdigit())[-10:]
                st.markdown(f"[📲 Enviar comprobante por WhatsApp](https://wa.me{tel_w})")
