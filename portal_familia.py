# -*- coding: utf-8 -*-
"""portal_familia.py · Vínculo Familiar by Geriatría OS."""
from html import escape
import secrets as _sec
from urllib.parse import quote
import pandas as pd
import streamlit as st
import streamlit.components.v1 as _cmp

if __name__ == "__main__":
    st.set_page_config(page_title="Vínculo Familiar · by Geriatría OS", page_icon="🏡", layout="wide")

import nucleo as N
import nucleo_extra as X
import seguridad as SEG
import ui as U
import notificaciones as NT

try:
    import shell
    shell.inyectar_tema()
except Exception:
    pass

URL_MARKET = "https://" + "geriatriaos-market.streamlit.app"

def render_vinculo_familiar():
    st.markdown("""<style>
    @keyframes otpPop{0%{transform:scale(.85);opacity:.4}100%{transform:scale(1);opacity:1}}
    .vf-hero{background:linear-gradient(135deg,#1E3A8A,#0D9488);color:#FFF;padding:22px 26px;border-radius:20px;margin-bottom:16px;box-shadow:0 12px 28px rgba(30,58,138,.2)}
    .vf-card{background:#FFF;border:1px solid #DBEAFE;border-radius:16px;padding:16px 18px;margin-bottom:12px;box-shadow:0 4px 14px rgba(30,58,138,.05)}
    div[data-testid='stTextInput'] input[maxlength='1']{text-align:center!important;font-size:1.35rem!important;font-weight:900!important;border:2px solid #2563EB!important;border-radius:12px!important;box-shadow:0 4px 0 #BFDBFE!important;animation:otpPop .25s ease!important}
    </style>""", unsafe_allow_html=True)

    def _otp_6_vf(pref):
        cols = st.columns(6)
        val = "".join(c.text_input(f"D{i+1}", max_chars=1, label_visibility="collapsed", key=f"{pref}_d{i}") for i, c in enumerate(cols))
        _cmp.html("<script>const ins=[...window.parent.document.querySelectorAll('input[maxlength=\"1\"]')];ins.forEach((el,i)=>{el.oninput=()=>{if(el.value&&ins[i+1])ins[i+1].focus();};el.onkeydown=(e)=>{if(e.key==='Backspace'&&!el.value&&ins[i-1])ins[i-1].focus();};});</script>", height=0)
        return val

    if "fam" not in st.session_state:
        _, c_mid, _ = st.columns([1, 1.35, 1])
        with c_mid:
            st.markdown("<div class='vf-hero' style='text-align:center'><div style='font-size:2.1rem'>🏡</div><h2 style='margin:4px 0;color:#FFF'>Vínculo Familiar</h2><p style='margin:0;opacity:.92;font-size:.9rem'>by <b>Geriatría OS</b> · El puente diario con tu ser querido</p></div>", unsafe_allow_html=True)
            modo_l = st.segmented_control("Acceso", ["🔑 Iniciar sesión", "🔐 Olvidé mi contraseña"], default="🔑 Iniciar sesión", label_visibility="collapsed", key="vf_seg_l") or "🔑 Iniciar sesión"
            if modo_l == "🔑 Iniciar sesión":
                with st.form("login_fam"):
                    cod = st.text_input("Código del hogar geriátrico", placeholder="Ej: HOGAR01")
                    usr = st.text_input("Usuario o correo familiar")
                    pw = st.text_input("Contraseña", type="password")
                    if st.form_submit_button("Ingresar a Vínculo Familiar →", type="primary", use_container_width=True):
                        cfg = U.cfg(); N.conectar(cfg); cli = N.buscar_cliente(cod)
                        if bool(cli) and N.estado_servicio(cli)[0] and N.abrir_tenant(cfg, cli):
                            N.usar_tenant(cli["Codigo"])
                            reg = X.autenticar_familia(usr, pw)
                            if not reg:
                                df_f = N.leer("acceso_familia")
                                if not df_f.empty and "Correo" in df_f.columns:
                                    m_f = df_f[df_f["Correo"].str.lower() == usr.strip().lower()]
                                    if not m_f.empty:
                                        reg = X.autenticar_familia(m_f.iloc[0]["Usuario"], pw)
                            if reg:
                                st.session_state.fam = {"tid": cli["Codigo"], "cedula": reg["Cedula"], "usuario": reg["Usuario"], "correo": reg.get("Correo", ""), "nombre_geri": cli["Nombre"]}
                                st.rerun()
                        st.error("❌ Código de hogar, usuario o contraseña incorrectos.")
            else:
                with st.container(border=True):
                    r_cod = st.text_input("1. Código del hogar geriátrico", placeholder="Ej: HOGAR01", key="vf_rcod")
                    r_id = st.text_input("2. Tu usuario o correo registrado", placeholder="familiar@gmail.com", key="vf_rid")
                    if st.button("📧 Enviar código de recuperación a mi correo", type="primary", use_container_width=True):
                        cfg = U.cfg(); N.conectar(cfg); cli = N.buscar_cliente(r_cod)
                        if bool(cli) and N.abrir_tenant(cfg, cli):
                            N.usar_tenant(cli["Codigo"])
                            df_f = N.leer("acceso_familia")
                            q_id = r_id.strip().lower()
                            if not df_f.empty and "Usuario" in df_f.columns:
                                m_u = df_f["Usuario"].astype(str).str.strip().str.lower() == q_id
                                m_c = (df_f["Correo"].astype(str).str.strip().str.lower() == q_id) if "Correo" in df_f.columns else False
                                hit = df_f[m_u | m_c]
                            else:
                                hit = pd.DataFrame()
                            if hit.empty:
                                st.error("❌ No encontramos ese usuario o correo en este hogar geriátrico.")
                            else:
                                row_f = hit.iloc[0].to_dict()
                                mail_reg = str(row_f.get("Correo", "")).strip()
                                if mail_reg and "@" in mail_reg:
                                    c_otp = "".join(_sec.choice("0123456789") for _ in range(6))
                                    if NT.enviar_correo(cfg, mail_reg, f"Código de acceso · Vínculo Familiar ({cli['Nombre']})", f"Tu código es: {c_otp}", html=NT.html_otp_vinculo_familiar(row_f["Usuario"], cli["Nombre"], c_otp)):
                                        st.session_state["vf_otp"] = SEG.crear_otp_payload(c_otp, ttl_seg=SEG.OTP_TTL_SEG, tid=cli["Codigo"], usr=row_f["Usuario"])
                                        st.success(f"📨 ¡Código de 6 dígitos enviado a **{mail_reg[:2]}***@{mail_reg.split('@')[-1]}** (válido por 10 min)!")
                                else:
                                    wa_adm = str(cli.get("Telefono") or cli.get("WhatsApp") or "").strip()
                                    st.info("ℹ️ Este perfil fue creado sin correo electrónico asociado. Solicita al administrador del hogar que te asigne una clave temporal o ingresa con tu clave actual y vincula tu correo en «Mi Cuenta».")
                                    if wa_adm:
                                        st.link_button("📲 Pedir clave temporal al Hogar por WhatsApp", NT.wa_link(wa_adm, f"Hola {cli['Nombre']}, necesito recuperar la clave de mi usuario familiar ({row_f['Usuario']}) en Vínculo Familiar."), use_container_width=True)
                    otp_vf = st.session_state.get("vf_otp")
                    if otp_vf and not SEG.otp_vigente(otp_vf):
                        st.session_state.pop("vf_otp", None)
                        otp_vf = None
                        st.warning("⏰ El código OTP expiró (10 minutos). Solicita uno nuevo.")
                    if otp_vf:
                        st.caption("Ingresa el código de 6 dígitos enviado a tu correo (válido por 10 min):")
                        c_ing = _otp_6_vf("vf_rst")
                        np1 = st.text_input("Nueva contraseña (mín. 6)", type="password", key="vf_np1")
                        np2 = st.text_input("Confirma nueva contraseña", type="password", key="vf_np2")
                        if st.button("✅ Actualizar mi contraseña", type="primary", use_container_width=True):
                            ok_o, est_o = SEG.verificar_otp_payload(otp_vf, c_ing, max_intentos=5)
                            if est_o == "EXPIRADO":
                                st.session_state.pop("vf_otp", None)
                                st.error("⏰ El código expiró. Solicita un código nuevo.")
                            elif est_o == "BLOQUEADO":
                                st.session_state.pop("vf_otp", None)
                                st.error("🔒 Demasiados intentos fallidos. Solicita un código nuevo.")
                            elif ok_o and len(np1) >= 6 and np1 == np2:
                                cfg = U.cfg(); N.conectar(cfg); cli = N.buscar_cliente(otp_vf["tid"]); N.abrir_tenant(cfg, cli); N.usar_tenant(cli["Codigo"])
                                X.actualizar_credenciales_familia(otp_vf["usr"], nueva_clave=np1)
                                st.session_state.pop("vf_otp", None)
                                st.success("🎉 ¡Contraseña actualizada! Ya puedes iniciar sesión.")
                            else:
                                st.error("❌ Código incorrecto o contraseñas no coinciden.")
        return

    fam = st.session_state.fam
    N.conectar(U.cfg()); cli = N.buscar_cliente(fam["tid"]); N.abrir_tenant(U.cfg(), cli); N.usar_tenant(fam["tid"])
    try:
        X.purga_diaria_si_toca()
    except Exception:
        pass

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
        f"<div class='vf-hero'><span style='font-size:.82rem;opacity:.88'>🏡 <b>Vínculo Familiar</b> · {escape(fam['nombre_geri'])} ({escape(ciu_hogar)})</span>"
        f"<h2 style='margin:3px 0;color:#FFF'>👴 {escape(nombre)}</h2>"
        f"<span style='font-size:.86rem'>🛏️ Habitación: <b>{escape(str(hab))}</b> · ⚠️ Alergias: <b>{escape(str(alergias))}</b> · 👤 Cuenta: <code>{escape(fam['usuario'])}</code></span></div>", unsafe_allow_html=True)
    if c_h2.button("🚪 Salir", use_container_width=True):
        st.session_state.pop("fam", None); st.rerun()
    if wa_hogar:
        st.link_button("📲 Hablar con Enfermería / Administración del Hogar por WhatsApp", NT.wa_link(wa_hogar, f"Hola {fam['nombre_geri']}, soy familiar de {nombre}."), use_container_width=True)

    t1, t2, t3, t4 = st.tabs(["❤️ Salud y Sangre", "📸 Momentos del Día", "🛒 Botiquín y Reposición", "💳 Pagos y Mi Cuenta"])

    with t1:
        st.markdown("#### 🩺 Controles Clínicos, Signos y Glucosa en Sangre")
        vit = N.leer("signos_vitales")
        vr = vit[vit["Cedula"].astype(str) == str(fam["cedula"])].iloc[::-1] if not vit.empty and "Cedula" in vit.columns else pd.DataFrame()
        if vr.empty:
            st.info("Aún no hay toma de signos vitales o glucometría registrada hoy.")
        else:
            u_v = vr.iloc[0].to_dict()
            k1, k2, k3, k4, k5 = st.columns(5)
            k1.metric("Presión Arterial", f"{u_v.get('TA_Sis', '—')}/{u_v.get('TA_Dia', '—')}", "mmHg")
            k2.metric("Frecuencia Cardíaca", f"{u_v.get('FC', '—')} lpm")
            k3.metric("Temperatura", f"{u_v.get('Temp', '—')} °C")
            k4.metric("Saturación O₂", f"{u_v.get('SatO2', '—')}%")
            k5.metric("Glucosa / Sangre", f"{u_v.get('Glucemia') or '—'}", "mg/dL")
            st.caption(f"🕒 Último control registrado: **{u_v.get('Fecha_Hora', '')}**")
            cols_v = [c for c in ("Fecha_Hora", "TA_Sis", "TA_Dia", "FC", "Temp", "SatO2", "Glucemia", "Peso") if c in vr.columns]
            st.dataframe(vr[cols_v].head(7), use_container_width=True, hide_index=True)

        st.divider()
        c_med, c_nov = st.columns(2)
        with c_med:
            st.markdown("#### 💊 Medicación Programada Hoy")
            dosis = [d for d in (N.dosis_hoy() if hasattr(N, "dosis_hoy") else []) if str(d.get("Cedula", "")) == str(fam["cedula"])]
            if not dosis:
                st.info("Sin dosis programadas para hoy.")
            else:
                dadas = sum(1 for d in dosis if d.get("Estado") == "Dado")
                st.success(f"✅ **{dadas} de {len(dosis)}** dosis administradas hoy según horario médico.")
                for d in dosis:
                    st.write(f"{'✅' if d.get('Estado') == 'Dado' else '⏰'} **{d.get('Hora', '')}** · {d.get('Medicamento', '')} ({d.get('Dosis', '')})")
        with c_nov:
            st.markdown("#### 🌞 Cuidados y Bitácora del Día")
            novs = N.leer("comunicaciones")
            nr = novs[novs["Cedula"].astype(str) == str(fam["cedula"])].iloc[::-1] if (not novs.empty and "Cedula" in novs.columns) else pd.DataFrame()
            if nr.empty:
                st.info("Sin novedades adicionales reportadas hoy.")
            else:
                for n_it in nr.head(5).to_dict("records"):
                    st.markdown(f"<div class='vf-card'><b>{escape(str(n_it.get('Tipo', 'Cuidado')))}</b> · <span style='color:#64748B;font-size:.8rem'>{escape(str(n_it.get('Fecha_Hora', '')))}</span><br>{escape(str(n_it.get('Mensaje', '')))}</div>", unsafe_allow_html=True)

    with t2:
        st.markdown("#### 📸 Evidencias Fotográficas de Hoy")
        st.caption("Por privacidad, las fotografías se eliminan automáticamente a las 12:00 a. m.")
        try:
            ev = X.evidencias_de_hoy(fam["cedula"])
        except Exception:
            ev = []
        if not ev:
            st.info("Aún no se han publicado fotografías hoy.")
        else:
            gcols = st.columns(2)
            for idx_e, e in enumerate(sorted(ev, key=lambda x: x["Fecha_Hora"], reverse=True)):
                with gcols[idx_e % 2]:
                    with st.container(border=True):
                        etq_grp = " · 👥 Grupal" if str(e.get("Cedula", "")) == "TODOS" else " · 👤 Individual"
                        st.markdown(f"**{escape(str(e['Tipo']))}** · 🕒 `{str(e['Fecha_Hora'])[11:16]}`{etq_grp}")
                        aid_e = str(e.get("Archivo_ID", ""))
                        if aid_e.startswith("VID:"):
                            vid = X.bytes_video_familia(aid_e)
                            if vid: st.video(vid)
                        else:
                            img = X.bytes_evidencia(aid_e)
                            if img: st.image(img, use_container_width=True)
                        if e.get("Descripcion"): st.write(e["Descripcion"])

    with t3:
        st.markdown("#### 🛒 Botiquín Personal e Insumos (Reposición en 1 Clic)")
        st.info(f"🚚 **Entrega directa en el hogar:** Los pedidos realizados desde aquí llevan prellenada la dirección de **{fam['nombre_geri']}** (`{dir_hogar or ciu_hogar}`) a nombre de **{nombre}**.")
        try:
            stk_all = N.stock_meds()
            stk = stk_all[stk_all["Cedula"].astype(str) == str(fam["cedula"])] if (not stk_all.empty and "Cedula" in stk_all.columns) else pd.DataFrame()
        except Exception:
            stk = pd.DataFrame()
        if stk.empty:
            st.write("Aún no hay medicamentos registrados en el inventario personal del residente.")
        else:
            for item in stk.to_dict("records"):
                med = item["Medicamento"]; niv = item.get("Nivel", "ok"); dias_r = item.get("Dias")
                link_vm = f"{URL_MARKET}/?sec=parati&q={quote(med)}&hogar={quote(fam['nombre_geri'])}&ciudad={quote(ciu_hogar)}&dir={quote(dir_hogar)}&res={quote(nombre)}"
                c_m1, c_m2 = st.columns([2.5, 1.3], vertical_alignment="center")
                if niv in ("crit", "warn"):
                    c_m1.warning(f"{'🔴' if niv=='crit' else '🟡'} **{med}** · Quedan **{item['Stock']:g} uds** ({f'{dias_r:g} días' if dias_r is not None else 'Reponer pronto'})")
                    c_m2.link_button(f"🛒 Reponer {med}", link_vm, type="primary", use_container_width=True)
                else:
                    c_m1.success(f"🟢 **{med}** · Stock óptimo: **{item['Stock']:g} uds** ({f'{dias_r:g} días' if dias_r is not None else 'Al día'})")
                    c_m2.link_button("Pedir extra", link_vm, use_container_width=True)
        st.divider()
        q_cols = st.columns(4)
        for qc, (lbl_a, q_a) in zip(q_cols, [("🩲 Pañales & Tena", "Pañales"), ("🥗 Suplementos Ensure", "Ensure"), ("🧴 Cremas & Piel", "Crema"), ("👩‍⚕️ Fisioterapia / Cuidador", "Fisioterapia")]):
            qc.link_button(lbl_a, f"{URL_MARKET}/?sec=parati&q={quote(q_a)}&hogar={quote(fam['nombre_geri'])}&ciudad={quote(ciu_hogar)}&dir={quote(dir_hogar)}&res={quote(nombre)}", use_container_width=True)

    with t4:
        c_p1, c_p2 = st.columns([1.2, 1])
        with c_p1:
            st.markdown("#### 🔑 Personalizar mi Usuario y Contraseña")
            with st.form("vf_cred_form", clear_on_submit=True):
                nu_usr = st.text_input("Nuevo nombre de usuario", value=fam["usuario"])
                nu_pwd1 = st.text_input("Nueva contraseña personal (mín. 6 caracteres)", type="password")
                nu_pwd2 = st.text_input("Repite tu nueva contraseña", type="password")
                if st.form_submit_button("💾 Guardar mi usuario y contraseña", type="primary", use_container_width=True):
                    if nu_pwd1 and nu_pwd1 != nu_pwd2:
                        st.error("❌ Las contraseñas no coinciden.")
                    else:
                        try:
                            u_fin = X.actualizar_credenciales_familia(fam["usuario"], nuevo_usuario=nu_usr, nueva_clave=nu_pwd1)
                            st.session_state.fam["usuario"] = u_fin
                            st.success(f"✅ Credenciales actualizadas. Tu usuario es: **{u_fin}**")
                        except Exception as ex:
                            st.error(str(ex))

            st.markdown("#### 📧 Correo de Recuperación y Alertas")
            mail_act = str(fam.get("correo") or "").strip()
            if mail_act and "@" in mail_act:
                st.success(f"✅ Correo vinculado: **{mail_act}**")
            else:
                st.warning("⚠️ Aún no tienes un correo vinculado. Agrégalo y verifícalo con código para poder recuperar tu contraseña.")
            with st.container(border=True):
                c_m1, c_m2 = st.columns([2.2, 1])
                nuevo_m = c_m1.text_input("Correo electrónico a vincular o actualizar", placeholder="tu.correo@gmail.com", key="vf_new_mail")
                c_m2.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
                if c_m2.button("📨 Enviar código", use_container_width=True, key="vf_btn_m_otp"):
                    if "@" in nuevo_m and "." in nuevo_m.split("@")[-1]:
                        c_m_otp = "".join(_sec.choice("0123456789") for _ in range(6))
                        if NT.enviar_correo(U.cfg(), nuevo_m.strip(), f"Verifica tu correo · Vínculo Familiar ({fam['nombre_geri']})", f"Tu código es: {c_m_otp}", html=NT.html_otp_vinculo_familiar(fam["usuario"], fam["nombre_geri"], c_m_otp)):
                            st.session_state["vf_mail_otp"] = SEG.crear_otp_payload(c_m_otp, ttl_seg=SEG.OTP_TTL_SEG, mail=nuevo_m.strip().lower())
                            st.success("Código enviado a tu correo (válido por 10 min).")
                    else:
                        st.error("Ingresa un correo válido.")
                m_otp_d = st.session_state.get("vf_mail_otp")
                if m_otp_d and not SEG.otp_vigente(m_otp_d):
                    st.session_state.pop("vf_mail_otp", None)
                    m_otp_d = None
                    st.warning("⏰ El código de verificación expiró (10 minutos). Solicita uno nuevo.")
                if m_otp_d:
                    st.caption(f"Ingresa el código de 6 dígitos enviado a **{m_otp_d['mail']}** (válido por 10 min):")
                    c_m_ing = _otp_6_vf("vf_m_v")
                    if st.button("✅ Confirmar y guardar correo", type="primary", use_container_width=True, key="vf_btn_m_conf"):
                        ok_o, est_o = SEG.verificar_otp_payload(m_otp_d, c_m_ing, max_intentos=5)
                        if est_o == "EXPIRADO":
                            st.session_state.pop("vf_mail_otp", None)
                            st.error("⏰ El código expiró. Solicita un nuevo código.")
                        elif est_o == "BLOQUEADO":
                            st.session_state.pop("vf_mail_otp", None)
                            st.error("🔒 Demasiados intentos fallidos. Solicita un nuevo código.")
                        elif ok_o:
                            X.actualizar_credenciales_familia(fam["usuario"], nuevo_correo=m_otp_d["mail"])
                            st.session_state.fam["correo"] = m_otp_d["mail"]
                            st.session_state.pop("vf_mail_otp", None)
                            st.success("🎉 ¡Correo verificado y guardado exitosamente!")
                            st.rerun()
                        else:
                            st.error("❌ Código incorrecto.")

            st.markdown("#### 🧾 Estado de Cuenta y Mensualidades")
            pagos = N.leer("pagos_familia")
            pr_fam = pagos[pagos["Cedula"].astype(str) == str(fam["cedula"])].iloc[::-1] if not pagos.empty and "Cedula" in pagos.columns else pd.DataFrame()
            if pr_fam.empty:
                st.info("No hay movimientos de facturación registrados aún.")
            else:
                cols_p = [c for c in ("Fecha", "Monto", "Metodo", "Pagado_Hasta", "Dias_Atraso") if c in pr_fam.columns]
                st.dataframe(pr_fam[cols_p], use_container_width=True, hide_index=True)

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
                            if q_img: st.image(q_img, width=190)
                        if c.get("WhatsApp"):
                            st.link_button("📲 Enviar comprobante por WhatsApp", NT.wa_link(c["WhatsApp"], f"Hola, envío comprobante de pago de {nombre} ({fam['nombre_geri']})."), use_container_width=True)

if __name__ == "__main__":
    try:
        render_vinculo_familiar()
    except Exception as _ex:
        if type(_ex).__name__ in ("RerunException", "StopException"):
            raise
        import uuid, traceback
        _cv = f"ERR-VF-{uuid.uuid4().hex[:6].upper()}"
        print(f"[{_cv}] {traceback.format_exc()}")
        st.warning(f"⚠️ Tuvimos un inconveniente temporal en Vínculo Familiar ({type(_ex).__name__}). Código: **{_cv}**")
