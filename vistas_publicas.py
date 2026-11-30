import tienda_publica as TP
# -*- coding: utf-8 -*-
"""vistas_publicas.py · Tienda, directorio de hogares y portal de familias DENTRO de la app principal.
Se abren con enlaces: ?vista=tienda  ·  ?vista=directorio  ·  ?vista=familia
(no hace falta desplegar apps aparte)."""
import streamlit as st

import nucleo as N
import nucleo_extra as X
import notificaciones as NT
import ui as U

VOLVER = "<a href='?' target='_self' style='text-decoration:none'>← Volver al inicio</a>"


def _cabecera():
    try:
        import shell
        shell.inyectar_tema()
    except Exception:
        pass
    st.markdown(VOLVER, unsafe_allow_html=True)


def render_tienda():
    _cabecera()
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

def render_directorio():
    _cabecera()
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

def render_familia():
    _cabecera()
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

VISTAS = {"tienda": render_tienda, "directorio": render_directorio, "familia": render_familia}


def mostrar(nombre):
    VISTAS[nombre]()
