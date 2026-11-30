# -*- coding: utf-8 -*-
"""directorio_publico.py · Buscador público de hogares geriátricos (estilo seniior.co).
App aparte:  Main file path = directorio_publico.py   (la familia busca sin crear cuenta)."""
import streamlit as st

st.set_page_config(page_title="Encuentre un hogar geriátrico", page_icon="🏘", layout="wide")

import nucleo as N
import nucleo_extra as X
import notificaciones as NT
import ui as U

try:
    import shell
    shell.inyectar_tema()
except Exception:
    pass

N.conectar(U.cfg())
st.title("🏘 Encuentre el hogar ideal para su familiar")
st.caption("Compare hogares por ciudad, presupuesto y servicios. Escríbales directo por WhatsApp.")

df = N.leer("directorio_hogares")
df = df[df["Activo"].str.upper() != "NO"] if not df.empty else df
if df.empty:
    st.info("Pronto tendremos hogares disponibles.")
    st.stop()

a, b, c = st.columns(3)
ciudades = ["Todas"] + sorted({x for x in df["Ciudad"].tolist() if x})
ciudad = a.selectbox("Ciudad", ciudades)
presu = b.number_input("Presupuesto mensual máximo (COP, 0 = sin límite)", min_value=0.0, step=100000.0)
todos = sorted({s.strip() for fila in df["Servicios"].tolist() for s in str(fila).split(",") if s.strip()})
serv = c.multiselect("Servicios que necesita", todos)

lista = X.recomendar_hogares("" if ciudad == "Todas" else ciudad, presu or None, tuple(serv), top=30)
st.markdown(f"**{len(lista)} hogares** ordenados por lo que mejor se ajusta a su necesidad.")
cols = st.columns(3)
for i, h in enumerate(lista):
    with cols[i % 3].container(border=True):
        if h["Foto_URL"]:
            try:
                st.image(h["Foto_URL"], use_container_width=True)
            except Exception:
                pass
        st.markdown(f"**{h['Nombre']}**" + ("  ⭐ Destacado" if str(h["Destacado"]).upper() == "SI" else ""))
        st.caption(f"{h['Ciudad']} · {h['Barrio']}")
        st.write(f"Desde **{N.cop(N._num(h['Tarifa_Desde']))}** / mes")
        st.write(f"Servicios: {h['Servicios'] or '—'}")
        cupos = int(N._num(h["Cupos"]))
        st.write(f"Cupos: {cupos if cupos > 0 else 'sin cupos por ahora'}")
        wa = NT.wa_link(h["WhatsApp"] or h["Telefono"], f"Hola, vi {h['Nombre']} en el directorio y quisiera información sobre cupos y tarifas.")
        if wa:
            st.markdown(f"[📲 Escribir por WhatsApp]({wa})")
