# -*- coding: utf-8 -*-
"""vistas_extra.py · Pantallas nuevas de Geriatría OS (mismo estilo que vistas_owner.py).

Geriátrico : pagina_protocolos
Propietario: pagina_directorio, pagina_marketplace, pagina_referidos
Requiere nucleo_extra importado antes (registra las tablas)."""
import pandas as pd
import streamlit as st

import nucleo as N
import nucleo_extra as X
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
    U.banner("Admin", "Protocolos y emergencias", "Protocolos según su ciudad o la entidad de salud que los exija, y números de emergencia.")
    a, b = st.columns(2)
    ciudad = a.text_input("Ciudad", value=st.session_state.get("ciudad_geri", "Bogotá"), key="pe_ciudad")
    entidad = b.text_input("Entidad que lo exige (EPS, Secretaría de Salud…) — opcional", key="pe_entidad")
    st.session_state["ciudad_geri"] = ciudad.strip()
    t1, t2 = st.tabs(["📋 Protocolos", "🚨 Números de emergencia"])

    with t1:
        cats = ["General", "Caídas", "Úlceras por presión", "Emergencia médica", "Evacuación", "Medicamentos", "Infecciones", "Otro"]
        cat = st.selectbox("Categoría", ["Todas"] + cats, key="pe_cat")
        lista = X.protocolos_para(ciudad.strip(), entidad.strip(), "" if cat == "Todas" else cat)
        if not lista:
            U.vacio("Sin protocolos", "Aún no hay protocolos para esta ciudad/entidad.") if hasattr(U, "vacio") else st.info("Sin protocolos para este filtro.")
        for p in lista:
            with st.expander(f"{p['Titulo']} · {p['Categoria']}" + (f" · {p['Entidad']}" if p["Entidad"] else "")):
                st.markdown(p["Contenido"])
                st.caption(f"Versión {p['Version']} · {p['Autor']} · {p['Fecha_Hora']}")
        if _es_admin():
            v = U.ver("pe_proto")
            with st.form(f"form_proto_{v}"):
                st.markdown("##### ➕ Añadir protocolo")
                tit = st.text_input("Título", key=f"pp_t_{v}")
                c1, c2, c3 = st.columns(3)
                cat_n = c1.selectbox("Categoría", cats, key=f"pp_c_{v}")
                ciu_n = c2.text_input("Ciudad (vacío = todas)", value=ciudad.strip(), key=f"pp_ci_{v}")
                ent_n = c3.text_input("Entidad (vacío = todas)", value=entidad.strip(), key=f"pp_e_{v}")
                txt = st.text_area("Contenido (admite Markdown)", height=220, key=f"pp_x_{v}")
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
        em = X.emergencias_de(ciudad.strip())
        if not em:
            st.info("No hay números cargados para esta ciudad.")
            if _es_admin() and st.button("Cargar números base", key="pe_seed"):
                X.sembrar_emergencias(ciudad.strip())
                st.rerun()
        for e in em:
            st.markdown(f"🚨 **{h(e['Servicio'])}** — [{h(e['Telefono'])}](tel:{h(e['Telefono'])})" + (f" · {h(e['Notas'])}" if e["Notas"] else ""),
                        unsafe_allow_html=True)
        st.caption("Verifique siempre los números vigentes con su Secretaría de Salud local.")
        if _es_admin():
            v = U.ver("pe_em")
            with st.form(f"form_em_{v}"):
                st.markdown("##### ➕ Añadir número")
                a, b = st.columns(2)
                sv = a.text_input("Servicio (ej: Ambulancia clínica X)", key=f"em_s_{v}")
                tl = b.text_input("Teléfono", key=f"em_t_{v}")
                nt = st.text_input("Notas (opcional)", key=f"em_n_{v}")
                if st.form_submit_button("GUARDAR NÚMERO", type="primary", **KW):
                    if not sv.strip() or not tl.strip():
                        st.error("Servicio y teléfono son obligatorios.")
                    else:
                        N.agregar("emergencias", {"ID": N.nueva_id("EM"), "Ciudad": ciudad.strip(), "Servicio": sv.strip(), "Telefono": tl.strip(),
                                                  "Notas": nt.strip(), "Orden": len(em), "Activo": "SI"})
                        U.flash("ok", "✅ Número añadido.")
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
    _exigir_owner()
    U.banner("Owner", "Marketplace", f"Vendedores y compradores conectados. Comisión actual: {N.cop(X.COMISION_FIJA_COP)} por venta.")
    t1, t2 = st.tabs(["🛍 Productos", "📦 Órdenes"])

    with t1:
        pr = N.leer("productos")
        if not pr.empty:
            U.tabla(pr.drop(columns=["Foto_URL"]))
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
            env = st.checkbox("El vendedor cobra envío", key=f"mk_e_{v}")
            cen = st.number_input("Costo de envío (COP)", min_value=0.0, step=1000.0, key=f"mk_ce_{v}")
            if st.form_submit_button("PUBLICAR", type="primary", **KW):
                if not ven.strip() or not nom.strip() or pre <= 0:
                    st.error("Vendedor, producto y precio son obligatorios.")
                else:
                    com, neto = X.calcular_comision(pre)
                    N.agregar("productos", {"ID": N.nueva_id("PD"), "Vendedor": ven.strip(), "Nombre": nom.strip(), "Categoria": cat, "Precio": pre,
                                            "Stock": stk, "Foto_URL": "", "Cobra_Envio": "SI" if env else "NO", "Costo_Envio": cen, "Activo": "SI"})
                    U.flash("ok", f"✅ Publicado. Si se vende a {N.cop(pre)}, el vendedor recibe {N.cop(neto)} y la plataforma {N.cop(com)}.")
                    U.nueva_version("mk_new")
                    st.rerun()

    with t2:
        od = N.leer("ordenes").sort_values("Fecha_Hora", ascending=False)
        if od.empty:
            st.info("Aún no hay órdenes.")
            return
        st.markdown(U.kpi(N.cop(sum(N._num(x) for x in od["Comision"])), "Comisiones acumuladas"), unsafe_allow_html=True)
        U.tabla(od)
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
                N.actualizar("ordenes", "ID", sel, {"Estado_Pago": pago, "Estado_Envio": envio, "Guia": guia.strip(), "Transportadora": trans.strip()})
                N.log_control(st.session_state.usuario, "ORDEN", f"{sel} · {pago} · {envio}")
                U.flash("ok", "✅ Orden actualizada. Envíe la guía al comprador por WhatsApp.")
                U.nueva_version("mk_ord_f")
                st.rerun()


# ══════════════════════════════════════════════════════════════
# PROPIETARIO · Referidos
# ══════════════════════════════════════════════════════════════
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


# Mapa clave -> función, para que app.py enrute con una sola línea
PAGINAS = {
    "Protocolos": pagina_protocolos,
    "Actividades": pagina_actividades,
    "PortalFamilia": pagina_portal_admin,
    "Directorio": pagina_directorio,
    "Marketplace": pagina_marketplace,
    "Referidos": pagina_referidos,
}
PAGINAS_OWNER = [("Directorio", "🏘", "Directorio de hogares"), ("Marketplace", "🛍", "Marketplace"), ("Referidos", "🎁", "Referidos")]
