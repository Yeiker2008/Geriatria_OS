# -*- coding: utf-8 -*-
"""tienda_publica.py · Tienda abierta al público (cualquiera compra, sin cuenta).
Se despliega como app aparte en Streamlit Cloud:  Main file path = tienda_publica.py
Pago GRATIS y manual: el comprador paga por Nequi/Bancolombia/QR de la plataforma y envía el comprobante
por WhatsApp; el propietario confirma el pago en el panel (Marketplace → Órdenes)."""
import streamlit as st

st.set_page_config(page_title="Tienda · Geriatría OS", page_icon="🛍", layout="wide")

import nucleo as N
import nucleo_extra as X
import notificaciones as NT
import ui as U

try:
    import shell
    shell.inyectar_tema()
except Exception:
    pass

cfg = U.cfg()
N.conectar(cfg)

WA_PLATAFORMA = cfg.get("whatsapp_plataforma", "")
PAGO_TXT = cfg.get("pago_instrucciones", "Pregunte por los datos de pago por WhatsApp.")

st.title("🛍 Tienda de cuidado y bienestar")
st.caption("Pañales, aseo, movilidad y más para el cuidado del adulto mayor.")

pr = N.leer("productos")
pr = pr[(pr["Activo"].str.upper() != "NO") & (pr["Stock"].map(N._num) > 0)] if not pr.empty else pr
if pr.empty:
    st.info("Pronto tendremos productos disponibles.")
    st.stop()

cats = ["Todas"] + sorted(pr["Categoria"].unique().tolist())
a, b = st.columns([1, 2])
cat = a.selectbox("Categoría", cats)
txt = b.text_input("Buscar producto")
if cat != "Todas":
    pr = pr[pr["Categoria"] == cat]
if txt.strip():
    pr = pr[pr["Nombre"].str.contains(txt.strip(), case=False, na=False)]

if "ultima_orden" in st.session_state:
    o = st.session_state["ultima_orden"]
    st.success(f"✅ Pedido {o['id']} registrado por {N.cop(o['total'])}.")
    st.markdown("##### 💳 Cómo pagar")
    st.write(PAGO_TXT)
    st.write("Cuando pague, envíe el comprobante por WhatsApp para confirmar y despachar su pedido.")
    link = NT.wa_link(WA_PLATAFORMA, f"Hola, hice el pedido {o['id']} por {N.cop(o['total'])}. Adjunto mi comprobante de pago.")
    if link:
        st.markdown(f"[📲 Enviar comprobante por WhatsApp]({link})")
    if st.button("Seguir comprando"):
        st.session_state.pop("ultima_orden")
        st.rerun()
    st.stop()

cols = st.columns(3)
for i, p in enumerate(pr.to_dict("records")):
    with cols[i % 3].container(border=True):
        if p["Foto_URL"]:
            try:
                st.image(p["Foto_URL"], use_container_width=True)
            except Exception:
                pass
        st.markdown(f"**{p['Nombre']}**")
        st.caption(f"{p['Categoria']} · Vendedor: {p['Vendedor']}")
        envio = N._num(p["Costo_Envio"]) if str(p["Cobra_Envio"]).upper() == "SI" else 0
        st.markdown(f"### {N.cop(N._num(p['Precio']))}")
        if envio:
            st.caption(f"+ envío {N.cop(envio)}")
        with st.form(f"f_{p['ID']}"):
            cant = st.number_input("Cantidad", min_value=1, max_value=max(1, int(N._num(p["Stock"]))), step=1, key=f"c_{p['ID']}")
            nom = st.text_input("Su nombre", key=f"n_{p['ID']}")
            tel = st.text_input("Su WhatsApp", key=f"t_{p['ID']}")
            dire = st.text_input("Ciudad y dirección de envío", key=f"d_{p['ID']}")
            if st.form_submit_button("COMPRAR", type="primary"):
                if not (nom.strip() and NT.solo_digitos(tel) and dire.strip()):
                    st.error("Escriba su nombre, WhatsApp y dirección.")
                else:
                    try:
                        oid = X.crear_orden(p["ID"], f"{nom.strip()} · {NT.solo_digitos(tel)} · {dire.strip()}", int(cant))
                        total = N._num(p["Precio"]) * int(cant) + envio
                        NT.enviar_correo(cfg, cfg.get("correo_propietario", ""), f"Nueva orden {oid}",
                                         NT.msg_orden_vendedor(oid, p["Nombre"], int(cant), nom.strip(), total))
                        st.session_state["ultima_orden"] = {"id": oid, "total": total}
                        st.rerun()
                    except ValueError as e:
                        st.error(str(e))
