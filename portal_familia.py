# -*- coding: utf-8 -*-
"""portal_familia.py · Página ALTERNA para familiares (solo lectura).
Se despliega como una app aparte:  streamlit run portal_familia.py
Muestra únicamente las evidencias de HOY del residente vinculado al usuario."""
import streamlit as st

st.set_page_config(page_title="Portal de familias · Geriatría OS", page_icon="🫀", layout="centered")

import nucleo as N
import nucleo_extra as X
import ui as U

try:
    import shell
    shell.inyectar_tema()
except Exception:
    pass

st.title("🫀 Portal de familias")

if "fam" not in st.session_state:
    with st.form("login_fam"):
        cod = st.text_input("Código del geriátrico")
        usr = st.text_input("Usuario")
        pw = st.text_input("Clave", type="password")
        if st.form_submit_button("Entrar", type="primary"):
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
st.subheader(f"{nombre} · {fam['nombre_geri']}")
st.caption("Solo se muestra lo de hoy. Las imágenes se eliminan automáticamente a las 12:00 a. m.")

ev = X.evidencias_de_hoy(fam["cedula"])
if not ev:
    st.info("Aún no hay novedades publicadas hoy.")
for e in sorted(ev, key=lambda x: x["Fecha_Hora"], reverse=True):
    st.markdown(f"**{e['Tipo']}** · {e['Fecha_Hora'][11:16]}")
    img = X.bytes_evidencia(e["Archivo_ID"])
    if img:
        st.image(img, use_container_width=True)
    if e["Descripcion"]:
        st.write(e["Descripcion"])
    st.divider()

cu = N.leer("cuentas_pago")
cu = cu[cu["Activa"].str.upper() != "NO"] if not cu.empty else cu
if not cu.empty:
    st.markdown("##### 💳 Cómo pagar la mensualidad")
    for c in cu.to_dict("records"):
        st.write(f"**{c['Tipo']}** · {c['Titular']} · {c['Numero']}")
        if c["QR_Archivo_ID"]:
            q = X.bytes_evidencia(c["QR_Archivo_ID"])
            if q:
                st.image(q, width=200)
        if c["WhatsApp"]:
            st.markdown(f"[📲 Enviar comprobante por WhatsApp](https://wa.me/57{''.join(ch for ch in c['WhatsApp'] if ch.isdigit())[-10:]})")

if st.button("Salir"):
    st.session_state.pop("fam")
    st.rerun()
