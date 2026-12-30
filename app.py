# -*- coding: utf-8 -*-
"""
GERIATRÍA OS · Suite para geriátricos
Secciones: Enfermería · Cocina · Servicios generales · Familias · Administración · Panel de propietarios.
Los datos viven en Google Drive (nucleo.py). Las pantallas están en vistas_*.py y los estilos en ui.py.
"""
from html import escape as _esc
import time

import streamlit as st

import nucleo as N
import nucleo_extra  # noqa: F401  (registra tablas y páginas nuevas; debe ir antes de conectar)

st.set_page_config(page_title="Geriatría OS", page_icon="🏥", layout="wide", initial_sidebar_state="collapsed")

import novedades as NV  # noqa: E402
import ui as U  # noqa: E402  (después de set_page_config)
import shell as S  # noqa: E402  (tema, cabecera y menú únicos)
import vistas_enfermeria as VE
import modulos_socio as MS  # noqa: E402
import vistas_owner as VO  # noqa: E402
import vistas_servicios as VS  # noqa: E402
import vistas_extra as VX  # noqa: E402
import chatbot as CB  # noqa: E402
import tutorial as TUT  # noqa: E402
import owners_admin as OA  # noqa: E402
from ui import KW, chip, h  # noqa: E402

MIN_INACTIVIDAD = 20     # minutos sin tocar nada → se cierra la sesión
MIN_INACTIVIDAD_OWNER = 10
MIN_INACTIVIDAD_REDACCION = 90  # gracia extendida mientras haya nota clinica en redaccion/borrador
HORAS_MAX_SESION = 12

for _k, _v in {"auth": False, "usuario": "", "rol": "", "alias": "", "reg": "", "pagina": "Hub", "tenant": "",
               "forzar_clave": False, "ultima": 0.0, "inicio": 0.0, "menu_abierto": False}.items():
    st.session_state.setdefault(_k, _v)

N.usar_tenant(None)   # cada recarga empieza sin geriátrico; solo se fija tras validar la sesión
N.conectar(U.cfg())   # hoja de CONTROL del propietario
N.contexto("", "")

# Vistas públicas dentro de la misma app (sin iniciar sesión): ?vista=tienda | directorio | familia
_vista_pub = st.query_params.get("vista", "")
if _vista_pub in ("tienda", "directorio", "familia"):
    import vistas_publicas as VPUB
    VPUB.mostrar(_vista_pub)
    st.stop()


# ══════════════════════════════════════════════════════════════
# REGISTRO DE CADA BOTÓN QUE SE TOCA (para el monitor de actividad)
# ══════════════════════════════════════════════════════════════
def _instalar_registro_de_clics():
    if getattr(st, "_geri_clics", False):
        return
    for nombre in ("button", "form_submit_button", "download_button"):
        orig = getattr(st, nombre)

        def envoltura(label, *a, _orig=orig, _n=nombre, **kw):
            r = _orig(label, *a, **kw)
            if r and st.session_state.get("auth"):
                try:
                    etiqueta = f"{_n.replace('_', ' ')}: {str(label)[:80]}"
                    if st.session_state.get("rol") == "Propietario":
                        N.log_control(st.session_state.usuario, "CLIC", etiqueta)
                    else:
                        N.log(st.session_state.usuario, "CLIC", etiqueta, tipo="CLIC")
                except Exception:
                    pass
            return r
        setattr(st, nombre, envoltura)
    st._geri_clics = True


_instalar_registro_de_clics()


def _cerrar_sesion(aviso=None):
    st.session_state.update(auth=False, usuario="", rol="", alias="", reg="", tenant="", forzar_clave=False, pagina="Hub", ultima=0.0,
                            menu_abierto=False)
    for k in ("nota_inicio", "nota_borrador_soapie", "nota_bloqueo_soapie", "_cli", "res_sel", "nuevo_cliente"):
        st.session_state.pop(k, None)
    if aviso:
        st.session_state["_aviso_login"] = aviso
    st.rerun()


# ══════════════════════════════════════════════════════════════
# LOGIN ÚNICO (el propietario entra por el mismo formulario con su código)
# ══════════════════════════════════════════════════════════════
def _bloqueado(cod, u):
    s = max(N.segundos_bloqueo(cod, u), N.segundos_bloqueo("codigo", cod))
    if s:
        st.error(f"🔒 Demasiados intentos. Espere {max(1, s // 60)} minuto(s) e intente de nuevo.")
        return True
    return False


def _fallo(cod, u, tenant_ok=False):
    n = N.registrar_fallo(cod, u)
    N.registrar_fallo("codigo", cod, umbral=15)
    if tenant_ok:
        N.log(u or "?", "LOGIN_FALLIDO", f"intento {n}", tipo="SEGURIDAD")
        if n % 5 == 0:
            N.log(u or "?", "BLOQUEO_TEMPORAL", f"{n} intentos fallidos", tipo="SEGURIDAD")
    st.error("Código, usuario o contraseña incorrectos.")


def _login():
    cfg = U.cfg()
    if N.hay_credenciales(cfg) and not N.estado_control()["conectado"]:
        st.error("No hay conexión con la bóveda de datos en este momento. Intente de nuevo en un minuto.")
        if st.button("🔄 Reintentar", key="reint_login", **KW):
            N.conectar(cfg, forzar=True)
            st.rerun()
        return
    if not N.hay_credenciales(cfg):
        st.info("🧪 Modo demostración local · código `OWNER` · usuario `owner` · contraseña `owner123`")
    with st.form("login"):
        cod = st.text_input("🏥 Código", placeholder="GER-XXXXXX")
        u = st.text_input("👤 Usuario")
        p = st.text_input("🔑 Contraseña", type="password")
        ok = st.form_submit_button("ENTRAR", type="primary", **KW)
    if not ok:
        return
    cod, u = cod.strip().upper(), u.strip().lower()
    if _bloqueado(cod, u):
        return
    # ── propietario
    if N.es_codigo_owner(cfg, cod):
        if not N.owner_configurado(cfg) and N.hay_credenciales(cfg):
            st.error("El acceso de propietario aún no está configurado en Secrets (owners / owner_password_hash).")
            return
        if OA.verificar_owner_ampliado(cfg, u, p):
            N.limpiar_fallos(cod, u)
            st.session_state.update(auth=True, tenant="", usuario=u, rol="Propietario", alias=u.title(), reg="", pagina="OwnerHub",
                                    forzar_clave=False, ultima=time.time(), inicio=time.time())
            N.log_control(u, "LOGIN_PROPIETARIO")
            st.rerun()
        N.log_control(u or "?", "LOGIN_FALLIDO_PROPIETARIO")
        _fallo(cod, u)
        return
    # ── geriátrico
    try:
        cli = N.buscar_cliente(cod)
        if cli is None:
            _fallo(cod, u)
            return
        acceso, motivo, _ = N.estado_servicio(cli)
        if not acceso:
            st.error(f"⛔ {motivo} Comuníquese con su proveedor para reactivar el servicio.")
            return
        if not N.abrir_tenant(cfg, cli):
            st.error("No se pudo abrir la bóveda de este geriátrico. Intente de nuevo o avise a su proveedor.")
            return
        N.usar_tenant(cli["Codigo"])
        r = N.autenticar(u, p)
        if r is None:
            _fallo(cod, u, tenant_ok=True)
            return
    except N.ErrorNube as e:
        st.error(f"Problema con la bóveda de datos: {e}")
        return
    N.limpiar_fallos(cod, u)
    st.session_state.update(auth=True, tenant=cli["Codigo"], usuario=r["Usuario"], rol=r["Rol"], alias=r["Alias"] or r["Usuario"],
                            reg=r["Reg_Profesional"], pagina="Hub", ultima=time.time(), inicio=time.time(),
                            forzar_clave=str(r.get("Cambiar_Clave", "")).upper() == "SI",
                            forzar_terminos=not bool(str(r.get("Terminos_Aceptados", "")).strip()))
    N.contexto(r["Rol"], "Login")
    N.log(r["Usuario"], "LOGIN", tipo="SEGURIDAD")
    st.rerun()


def pantalla_login():
    U.inyectar_css("Admin")
    S.inyectar_tema()
    LT, GT = chr(60), chr(62)

    # Barra superior limpia con accesos directos independientes
    _, top_c, _ = st.columns([0.5, 1.4, 0.5])
    with top_c:
        nav_html = (
            f"{LT}div style='display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:8px 0 18px;'{GT}"
            f"{LT}a href='https://geriatriaos-market.streamlit.app' target='_blank' style='background:#FFFFFF;border:1px solid rgba(0,122,255,0.2);border-radius:16px;padding:12px 8px;text-align:center;text-decoration:none;color:#007AFF;font-weight:700;font-size:0.84rem;box-shadow:0 3px 12px rgba(0,0,0,0.04);'{GT}🛍️ Marketplace{LT}br{GT}{LT}span style='font-weight:500;font-size:0.7rem;color:#64748B;'{GT}Comprar o vender{LT}/span{GT}{LT}/a{GT}"
            f"{LT}a href='https://geriatriaos-directorio.streamlit.app' target='_blank' style='background:#FFFFFF;border:1px solid rgba(15,157,122,0.22);border-radius:16px;padding:12px 8px;text-align:center;text-decoration:none;color:#0F9D7A;font-weight:700;font-size:0.84rem;box-shadow:0 3px 12px rgba(0,0,0,0.04);'{GT}🏥 Directorio{LT}br{GT}{LT}span style='font-weight:500;font-size:0.7rem;color:#64748B;'{GT}Hogares geriátricos{LT}/span{GT}{LT}/a{GT}"
            f"{LT}a href='?vista=familia' target='_self' style='background:#FFFFFF;border:1px solid rgba(142,91,217,0.22);border-radius:16px;padding:12px 8px;text-align:center;text-decoration:none;color:#7C3AED;font-weight:700;font-size:0.84rem;box-shadow:0 3px 12px rgba(0,0,0,0.04);'{GT}👨‍👩‍👧 Familias{LT}br{GT}{LT}span style='font-weight:500;font-size:0.7rem;color:#64748B;'{GT}Portal acudientes{LT}/span{GT}{LT}/a{GT}"
            f"{LT}/div{GT}"
        )
        st.markdown(nav_html, unsafe_allow_html=True)

    # Tarjeta de Login 100% centrada y limpia
    _, col_c, _ = st.columns([0.65, 1.1, 0.65])
    with col_c:
        st.markdown(
            f"{LT}div class='login-panel'{GT}"
            f"{LT}h2 style='margin:0 0 4px;color:#0F172A;font-size:1.5rem;text-align:center;'{GT}Geriatría OS{LT}/h2{GT}"
            f"{LT}p style='color:#64748B;font-size:0.88rem;margin:0 0 16px;text-align:center;'{GT}Acceso institucional para sedes y equipo clínico{LT}/p{GT}",
            unsafe_allow_html=True,
        )
        aviso = st.session_state.pop("_aviso_login", None)
        if aviso:
            st.error(aviso)
        _login()
        st.markdown(
            f"{LT}div style='margin-top:14px;font-size:0.74rem;color:#94A3B8;text-align:center;'{GT}"
            f"🔒 Conexión cifrada · Ley 1581 / Res. 1995{LT}/div{GT}{LT}/div{GT}",
            unsafe_allow_html=True,
        )


if not st.session_state.auth:
    pantalla_login()
    CB.widget_flotante("Inicio")
    st.stop()

# ══════════════════════════════════════════════════════════════
# SESIÓN ACTIVA: tiempo de inactividad y servicio vigente en CADA recarga
# ══════════════════════════════════════════════════════════════
ES_OWNER = st.session_state.rol == "Propietario"
_borradores = st.session_state.get("nota_borrador_soapie") or {}
_inicios_n = st.session_state.get("nota_inicio") or {}
_redaccion_activa = (not ES_OWNER) and (bool(_inicios_n) or any(
    any(str(v).strip() for v in (b or {}).values() if isinstance(v, str))
    for b in _borradores.values()
))
_min_efectivo = MIN_INACTIVIDAD_REDACCION if _redaccion_activa else (MIN_INACTIVIDAD_OWNER if ES_OWNER else MIN_INACTIVIDAD)
_limite = _min_efectivo * 60
_ahora = time.time()
if (_ahora - st.session_state.ultima > _limite) or (_ahora - st.session_state.inicio > HORAS_MAX_SESION * 3600):
    try:
        if not ES_OWNER:
            N.usar_tenant(st.session_state.tenant)
            N.log(st.session_state.usuario, "SESION_EXPIRADA", tipo="SEGURIDAD")
    except Exception:
        pass
    _cerrar_sesion("🔒 Su sesión se cerró por inactividad. Ingrese de nuevo.")
st.session_state.ultima = _ahora

CLI = None
if not ES_OWNER:
    try:
        CLI = N.buscar_cliente(st.session_state.tenant)
        _ok, _motivo, _dias = N.estado_servicio(CLI) if CLI else (False, "Cuenta no encontrada.", None)
        if not _ok:
            _cerrar_sesion(f"⛔ {_motivo} Comuníquese con su proveedor para reactivar el servicio.")
        if not N.abrir_tenant(U.cfg(), CLI):
            st.error("No se pudo abrir la bóveda de datos de este geriátrico. Intente de nuevo en unos segundos.")
            st.stop()
        N.usar_tenant(CLI["Codigo"])
        st.session_state["_cli"] = CLI
        nucleo_extra.purga_diaria_si_toca()   # borrado diario de evidencias de familias (gratis, sin cron)
    except N.ErrorNube as e:
        st.error(f"⚠️ Problema con la bóveda de datos: {e}")
        st.stop()


def pantalla_cambio_clave():
    U.inyectar_css("Admin")
    S.inyectar_tema()
    _, c, _ = st.columns([1, 1.15, 1])
    estricta = st.session_state.rol == N.R_ADMIN
    with c:
        st.markdown("<div class='login-logo'>🔐</div><h2 style='text-align:center'>Cree su contraseña personal</h2>"
                    "<p class='login-sub'>Por seguridad debe cambiar la clave temporal antes de continuar.</p>", unsafe_allow_html=True)
        with st.form("form_pw_forzado"):
            n1 = st.text_input(f"Nueva contraseña ({'12' if estricta else '8'}+ caracteres con letras y números)", type="password")
            n2 = st.text_input("Repetir contraseña", type="password")
            ok = st.form_submit_button("GUARDAR Y CONTINUAR", type="primary", **KW)
        if ok:
            problema = N.validar_clave(n1, estricta)
            if problema:
                st.error(problema)
            elif n1 != n2:
                st.error("Las dos contraseñas deben ser iguales.")
            else:
                N.actualizar("usuarios", "Usuario", st.session_state.usuario, {"Password": N.hash_pw(n1), "Cambiar_Clave": "NO"})
                N.log(st.session_state.usuario, "CAMBIO_CLAVE", tipo="SEGURIDAD")
                st.session_state.forzar_clave = False
                st.rerun()
        if st.button("Cancelar y salir", key="salir_forzado", **KW):
            _cerrar_sesion()


def pantalla_consentimiento_datos():
    import hashlib, hmac
    import documentos as D
    U.inyectar_css("Admin")
    S.inyectar_tema()
    es_admin = st.session_state.rol == N.R_ADMIN
    _, c, _ = st.columns([0.55, 1.9, 0.55])
    with c:
        st.markdown("<div class='login-logo'>🏥</div><h2 style='text-align:center'>Términos, Condiciones y Privacidad</h2>"
                    f"<p class='login-sub'>{'Aceptación institucional y condiciones SaaS (Administrador)' if es_admin else 'Compromiso de confidencialidad, privacidad y uso de cuenta'}</p>", unsafe_allow_html=True)

        texto_legal = """#### 1. Naturaleza del Servicio y Alcance Asistencial
**Geriatría OS** es una plataforma tecnológica de gestión administrativa y registro operativo (SaaS). **No constituye un dispositivo médico, no realiza diagnósticos, no prescribe tratamientos ni sustituye el criterio clínico de médicos, enfermeros o cuidadores.** Los titulares y desarrolladores del software no asumen responsabilidad civil, penal, ética ni patrimonial por decisiones asistenciales, errores de formulación, dosificación o administración de medicamentos, omisiones en el cuidado o eventos adversos ocurridos en la institución. Cada usuario responde por la veracidad y oportunidad de sus registros.

#### 2. Protección de Datos Personales (Ley 1581 de 2012 · Decreto 1377 de 2013 · GDPR)
La **Institución Geriátrica actúa como Responsable del Tratamiento** y **Geriatría OS actúa estrictamente como Encargado del Tratamiento**. La institución garantiza contar con las autorizaciones previas, expresas e informadas de los residentes, familiares o representantes legales antes de ingresar información sensible en la plataforma, eximiendo al proveedor frente a cualquier reclamación derivada de la ausencia de dichas autorizaciones. Como usuario, autorizo el tratamiento de mis datos identificativos y trazabilidad operativa para control de acceso y auditoría, conservando mis derechos legales de conocer, actualizar y rectificar.

#### 3. Reserva Legal e Inalterabilidad de Historia Clínica (Res. 1995 de 1999 · HIPAA)
Toda información clínica, signos vitales, medicación y notas de enfermería (SOAPIE) goza de estricta reserva legal. **Las notas clínicas y bitácoras son inalterables: una vez guardadas no pueden ser editadas, ocultadas ni eliminadas**, conservando marca de tiempo de inicio y cierre con sello criptográfico **HMAC-SHA256**. Ante cualquier requerimiento judicial, sanitario o legal, la institución y el proveedor están obligados a entregar la totalidad íntegra de las notas y trazas registradas. Queda prohibido divulgar, fotografiar, capturar pantalla o compartir información de residentes con terceros no autorizados.

#### 4. Custodia de Credenciales, Indemnidad y Limitación de Responsabilidad (Ley 527 de 1999 · Decreto 2364 de 2012)
Las credenciales asignadas son personales e intransferibles y constituyen firma electrónica vinculante. El proveedor no responde por accesos indebidos originados en claves compartidas o sesiones dejadas abiertas. La institución contratante y sus usuarios mantendrán indemne a los titulares de **Geriatría OS** frente a reclamaciones, demandas o sanciones administrativas derivadas del uso del sistema o incumplimientos asistenciales. El servicio se provee *"tal cual"* (*AS IS*); la responsabilidad máxima acumulada por fallas técnicas comprobadas atribuibles al software no excederá el valor pagado por suscripción en los **últimos tres (3) meses**, excluyendo lucro cesante, daño indirecto o fallas de proveedores externos (Google Cloud, Streamlit, internet o fuerza mayor).

#### 5. Propiedad Intelectual, Portabilidad en Mora y Ley Aplicable
El código fuente, diseño y arquitectura de **Geriatría OS** son propiedad exclusiva de sus creadores; se prohíbe su copia o ingeniería inversa. La institución es propietaria exclusiva de sus datos: **incluso en caso de suspensión por mora o terminación del contrato, se garantiza la entrega y exportación íntegra de toda la información de su bóveda sin retenciones** para cumplir con los plazos legales de custodia clínica. Este acuerdo se rige por las leyes de la República de Colombia."""

        st.info("📌 **Resumen:** Geriatría OS es una herramienta administrativa (no reemplaza criterio médico), tus datos son propiedad de la institución y las notas clínicas quedan firmadas e inalterables bajo la Ley 1581 de 2012 y Res. 1995 de 1999.")
        with st.expander("📄 Leer términos y condiciones completos", expanded=False):
            st.markdown(texto_legal)

        with st.form("form_consentimiento_datos"):
            st.markdown("##### ✍️ Identificación del firmante (Firma Electrónica · Decreto 2364 de 2012)")
            a, b = st.columns(2)
            alias_ini = "" if str(st.session_state.get("alias", "")).lower() in ("", "administrador", st.session_state.usuario.lower()) else str(st.session_state.get("alias", ""))
            nom_real = a.text_input("Nombre completo y apellidos *", value=alias_ini, placeholder="Ej: María Fernanda Gómez")
            cedula_f = b.text_input("Número de Cédula (CC) *", placeholder="Ej: 1020304050")
            reg_prof = st.text_input("Registro / Tarjeta Profesional (opcional)", value=str(st.session_state.get("reg") or ""),
                                     placeholder="Solo médicos o enfermería (dejar vacío si no aplica)")
            etq_chk = ("Declaro actuar con autorización de la institución y acepto los Términos, Condiciones SaaS y Política de Datos."
                       if es_admin else "He leído y acepto los Términos de Uso, Reserva Clínica y Política de Tratamiento de Datos.")
            acepto = st.checkbox(etq_chk)
            enviar = st.form_submit_button("FIRMAR ELECTRÓNICAMENTE Y CONTINUAR", type="primary", **KW)

        if enviar:
            u_act = st.session_state.usuario
            if len(nom_real.strip().split()) < 2:
                st.error("Por favor escriba su nombre completo y apellidos.")
            elif not cedula_f.strip().isdigit() or len(cedula_f.strip()) < 5:
                st.error("Ingrese un número de cédula válido (solo dígitos).")
            elif not acepto:
                st.error("Debe marcar la casilla de aceptación para continuar.")
            else:
                fh = N.fmt_fh()
                cli_act = st.session_state.get("_cli") or {}
                cod_cli = cli_act.get("Codigo", st.session_state.get("tenant", ""))
                nom_cli = cli_act.get("Nombre", cod_cli)
                hdrs = dict(getattr(st, "context", None).headers) if getattr(st, "context", None) else {}
                ip_cli = hdrs.get("X-Forwarded-For", hdrs.get("Remote-Addr", "No expuesta por proxy")).split(",")[0].strip()
                ua_cli = hdrs.get("User-Agent", "Navegador Web")
                hash_doc = hashlib.sha256(texto_legal.encode("utf-8")).hexdigest()[:16].upper()
                base_sello = f"{cod_cli}|{u_act}|{cedula_f.strip()}|{nom_real.strip()}|V4.1|{fh}|{hash_doc}"
                clave_s = N._clave_sello()
                sello = ("H$" + hmac.new(clave_s, base_sello.encode("utf-8"), hashlib.sha256).hexdigest()[:20].upper()) if clave_s else hashlib.sha256(base_sello.encode("utf-8")).hexdigest()[:20].upper()
                reg_final = reg_prof.strip() or "No aplica (Rol operativo/administrativo)"
                datos_cert = {
                    "geriatrico": nom_cli, "codigo": cod_cli, "usuario": u_act,
                    "nombre_completo": nom_real.strip(), "cedula": cedula_f.strip(),
                    "alias": nom_real.strip(), "rol": st.session_state.rol,
                    "reg": reg_final, "fecha_hora": fh, "ip": ip_cli,
                    "dispositivo": ua_cli, "hash_texto": hash_doc,
                    "version": "V4.1", "sello": sello,
                }
                pdf_bytes = D.pdf_certificado_legal(datos_cert)
                nom_pdf = f"Certificado_Firma_{u_act}_{cedula_f.strip()}_{fh[:10]}.pdf"
                N.guardar_archivo(U.cfg(), "", nom_cli, "Certificaciones_Legales", nom_pdf, pdf_bytes, "application/pdf", u_act)
                cambios_u = {
                    "Alias": nom_real.strip(),
                    "Terminos_Aceptados": f"V4.1 · CC {cedula_f.strip()} · {fh} · {sello}",
                }
                if reg_prof.strip():
                    cambios_u["Reg_Profesional"] = reg_prof.strip()
                N.actualizar("usuarios", "Usuario", u_act, cambios_u)
                st.session_state.alias = nom_real.strip()
                if reg_prof.strip():
                    st.session_state.reg = reg_prof.strip()
                N.log(u_act, "FIRMA_TERMINOS", f"V4.1 · {nom_real.strip()} · CC {cedula_f.strip()} · IP {ip_cli} · {sello}", tipo="SEGURIDAD")
                st.session_state.forzar_terminos = False
                st.session_state.forzar_optin_correo = True
                st.rerun()
        if st.button("Cancelar y salir", key="rechazar_terminos", **KW):
            _cerrar_sesion("Debe aceptar los Términos y Condiciones para utilizar Geriatría OS.")


if st.session_state.forzar_clave and not ES_OWNER:
    pantalla_cambio_clave()
    st.stop()

def pantalla_optin_post_tyc():
    import nucleo_extra as X
    U.inyectar_css("Admin")
    S.inyectar_tema()
    _, c, _ = st.columns([1, 1.2, 1])
    u_act = st.session_state.get("usuario", "")
    rol_act = st.session_state.get("rol", "") or "Usuario"
    alias_act = st.session_state.get("alias", "") or u_act
    ciudad_act = str((st.session_state.get("_cli") or {}).get("Ciudad", "") or "")
    with c:
        st.markdown("<div class='login-logo'>✉️</div><h2 style='text-align:center'>Preferencias de correo · VitalMarket & Geriatría OS</h2>"
                    "<p class='login-sub'>Justo después de aceptar los Términos y Condiciones, indícanos si deseas recibir correos.</p>", unsafe_allow_html=True)
        st.info("Podrás recibir oportunidades de turnos y citas, novedades de la plataforma, ofertas, alertas y comunicaciones de VitalMarket / Geriatría OS.")
        correo_in = st.text_input("Correo electrónico para comunicaciones", key="optin_mail_input", placeholder="tu.correo@ejemplo.com")
        zona_in = st.text_input("Localidad / zona o municipio (opcional)", key="optin_zona_input", placeholder="Ej: Puente Aranda, Suba o municipio")
        col_a, col_r = st.columns(2)
        acepta = col_a.button("✅ Sí, deseo recibir correos", type="primary", key="btn_optin_si", **KW)
        rechaza = col_r.button("No, gracias por ahora", key="btn_optin_no", **KW)
        if acepta or rechaza:
            try:
                X.registrar_optin_correo(
                    correo=correo_in,
                    aceptado=bool(acepta),
                    usuario=u_act,
                    nombre=alias_act,
                    rol=rol_act,
                    ciudad=ciudad_act,
                    zona=zona_in,
                    origen="post_tyc",
                )
                st.session_state.forzar_optin_correo = False
                U.flash("ok", "Preferencia de correo guardada correctamente.")
                st.rerun()
            except ValueError as e_val:
                st.error(str(e_val))
            except Exception as e_err:
                st.error(f"No se pudo guardar su preferencia de correo: {e_err}")


if st.session_state.get("forzar_terminos", False) and not ES_OWNER:
    pantalla_consentimiento_datos()
    st.stop()

if st.session_state.get("forzar_optin_correo", False) and not ES_OWNER:
    pantalla_optin_post_tyc()
    st.stop()

# ══════════════════════════════════════════════════════════════
# MENÚ SEGÚN EL ROL
# ══════════════════════════════════════════════════════════════
SEC_DE = {"Novedades": "Hub", "Residentes": "Enfermeria", "Medicamentos": "Enfermeria", "Vitales": "Enfermeria",
          "SOAPIE": "Enfermeria", "Kardex": "Enfermeria", "Pertenencias": "Enfermeria", "CentroHogar": "Enfermeria", "Salidas": "Enfermeria",
          "Escalas": "Enfermeria", "Cocina": "Cocina", "Aseo": "Aseo", "Familias": "Familias", "Contratos": "Familias",
          "Archivos": "Admin", "Monitor": "Admin", "Destinatarios": "Admin", "Admin": "Admin",
          "Protocolos": "Enfermeria", "Actividades": "Enfermeria", "PortalFamilia": "Familias", "Chatbot": "Hub",
          "Turnos": "Enfermeria", "PagosFamilia": "Familias", "Paquetes": "Admin"}
SEC_ROL = {N.R_ENF: "Enfermeria", N.R_AUX: "Enfermeria", N.R_MED: "Enfermeria", N.R_COC: "Cocina", N.R_AUXC: "Cocina",
           N.R_ASEO: "Aseo", N.R_FAM: "Familias", N.R_ADMIN: "Admin"}

if ES_OWNER:
    PAGINAS = [("OwnerHub", "📈", "Resumen"), ("Ranking", "🏆", "Mejores geriátricos"), ("Clientes", "🏢", "Clientes"),
               ("NuevoCliente", "➕", "Nuevo cliente"), ("Pagos", "💳", "Pagos"), ("OwnerSistema", "🛠", "Sistema")] + VX.PAGINAS_OWNER
    MARCA = "Panel de propietarios"
else:
    PAGINAS = N.paginas_permitidas(st.session_state.rol, CLI)
    MARCA = CLI["Nombre"]
if st.query_params.get("salir") == "1":
    st.query_params.clear()
    _cerrar_sesion()
_qp = st.query_params.get("p")
if _qp and _qp in [p[0] for p in PAGINAS]:
    st.session_state.pagina = _qp
if st.session_state.pagina not in [p[0] for p in PAGINAS]:
    if st.session_state.pagina not in ("Hub", "OwnerHub"):
        try:
            N.log(st.session_state.usuario, "ACCESO_DENEGADO", st.session_state.pagina, tipo="SEGURIDAD") if not ES_OWNER else None
        except Exception:
            pass
    st.session_state.pagina = PAGINAS[0][0]
PAG = st.session_state.pagina
_seccion = "Owner" if ES_OWNER else SEC_DE.get(PAG, SEC_ROL.get(st.session_state.rol, "Enfermeria"))
U.inyectar_css(_seccion)
N.contexto(st.session_state.rol, PAG)

if st.session_state.get("_ult_pag") != PAG:
    st.session_state["_ult_pag"] = PAG
    try:
        if ES_OWNER:
            N.log_control(st.session_state.usuario, "PANTALLA", PAG)
        else:
            N.log(st.session_state.usuario, "ABRE_PANTALLA", PAG, tipo="PANTALLA")
    except Exception:
        pass

# ══════════════════════════════════════════════════════════════
# NAVEGACIÓN ÚNICA: cabecera ligera + panel de menú (sin barra lateral)
# ══════════════════════════════════════════════════════════════
S.inyectar_tema()
_e = N.estado_control() if ES_OWNER else N.estado_nube()
_nombre_pag = next((f"{i} {n}" for k, i, n in PAGINAS if k == PAG), "")
S.cabecera(_nombre_pag, MARCA, st.session_state.alias, st.session_state.rol, _e["conectado"])
if ES_OWNER:
    _g1 = {"OwnerHub", "Clientes", "NuevoCliente", "Pagos"}
    _g2 = {"Marketplace", "ServiciosPro", "Referidos", "PaquetesOwner"}
    _secs = {
        "Clientes": [p for p in PAGINAS if next(iter(p)) in _g1],
        "Ecosistema": [p for p in PAGINAS if next(iter(p)) in _g2],
        "Sistema": [p for p in PAGINAS if next(iter(p)) not in _g1 and next(iter(p)) not in _g2],
    }
else:
    _secs = N.secciones_permitidas(st.session_state.rol, CLI)
S.barra_navegacion_3d(_secs, PAG)
if S.panel_menu(PAGINAS, PAG, SEC_DE, ES_OWNER):
    if ES_OWNER:
        N.log_control(st.session_state.usuario, "LOGOUT_PROPIETARIO")
    else:
        N.log(st.session_state.usuario, "LOGOUT", tipo="SEGURIDAD")
    _cerrar_sesion()

if hasattr(st, "fragment"):
    @st.fragment(run_every=60)
    def _vigilante():   # cierra la sesión por inactividad aunque no se toque nada
        if time.time() - st.session_state.get("ultima", 0) > _limite:
            st.rerun(scope="app")
    _vigilante()

U.mostrar_flash()
if not ES_OWNER and not N.estado_nube()["conectado"]:
    st.warning("💾 **Modo demostración local.** Los datos se guardan solo en este servidor y pueden perderse al reiniciar la app.")


# ══════════════════════════════════════════════════════════════
# INICIO (cada rol ve lo suyo)
# ══════════════════════════════════════════════════════════════
def _cambiar_clave():
    estricta = st.session_state.rol == N.R_ADMIN
    with st.expander("🔑 Cambiar mi contraseña"):
        v = U.ver("pw")
        with st.form(f"form_pw_{v}"):
            actual = st.text_input("Contraseña actual", type="password", key=f"pw_a_{v}")
            nueva = st.text_input(f"Nueva contraseña ({'12' if estricta else '8'}+ caracteres con letras y números)", type="password", key=f"pw_n_{v}")
            conf = st.text_input("Repetir nueva contraseña", type="password", key=f"pw_c_{v}")
            if st.form_submit_button("ACTUALIZAR CONTRASEÑA", type="primary"):
                problema = N.validar_clave(nueva, estricta)
                if N.autenticar(st.session_state.usuario, actual) is None:
                    st.error("La contraseña actual no es correcta.")
                elif problema:
                    st.error(problema)
                elif nueva != conf:
                    st.error("Las dos contraseñas nuevas deben ser iguales.")
                else:
                    N.actualizar("usuarios", "Usuario", st.session_state.usuario, {"Password": N.hash_pw(nueva), "Cambiar_Clave": "NO"})
                    N.log(st.session_state.usuario, "CAMBIO_CLAVE", tipo="SEGURIDAD")
                    U.flash("ok", "✅ Contraseña actualizada.")
                    U.nueva_version("pw")
                    st.rerun()


def pagina_hub():
    rol = st.session_state.rol
    def ver(p):
        return N.puede_ver(rol, CLI, p)

    v_hoy = N.leer("signos_vitales").iloc[0:0]
    if rol != N.R_FAM:
        res = N.leer("residentes")
        act = res[res["Estado"] != "Egresado"]
        vit = N.leer("signos_vitales")
        hoy_s = N.hoy().isoformat()
        v_hoy = vit[vit["Fecha_Hora"].str.startswith(hoy_s)]
        pend = act[~act["Cedula"].isin(v_hoy["Cedula"])]
        dosis_h = N.dosis_hoy()
        d_dadas = sum(1 for d in dosis_h if d["Estado"] == "Dado")

        c1, c2, c3, c4 = st.columns(4)
        c1.markdown(f"<div class='bento-kpi'><div class='bk-lbl'>👴 Residentes</div><div class='bk-val'>{len(act)}</div><div class='bk-sub'>Activos en sede</div></div>", unsafe_allow_html=True)
        c2.markdown(f"<div class='bento-kpi'><div class='bk-lbl'>💊 Medicación</div><div class='bk-val'>{d_dadas}/{len(dosis_h)}</div><div class='bk-sub'>Dosis dadas hoy</div></div>", unsafe_allow_html=True)
        c3.markdown(f"<div class='bento-kpi'><div class='bk-lbl'>💓 Vitales</div><div class='bk-val'>{len(v_hoy)}</div><div class='bk-sub'>Registros hoy</div></div>", unsafe_allow_html=True)
        c4.markdown(f"<div class='bento-kpi'><div class='bk-lbl'>⏳ Pendientes</div><div class='bk-val'>{len(pend)}</div><div class='bk-sub'>Faltan signos hoy</div></div>", unsafe_allow_html=True)
        st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    col_l, col_r = st.columns([1.65, 1], gap="large")
    with col_l:
        if rol != N.R_FAM:
            st.markdown("<div class='bento-box'><div class='bento-hdr'>🩺 Radar Clínico en Tiempo Real</div>", unsafe_allow_html=True)
            if act.empty:
                S.vacio("Aún no hay residentes activos", "Ingrese al primer residente en Directorio Clínico.")
            else:
                con_signos = set(v_hoy["Cedula"].tolist())
                for r_item in act.head(8).to_dict("records"):
                    cc_r = r_item["Cedula"]
                    nom_r = r_item["Nombre"]
                    ini = "".join(p[:1] for p in nom_r.split()[:2]).upper()
                    tiene_s = cc_r in con_signos
                    badge_s = "<span style='background:#ECFDF5;color:#047857;padding:4px 10px;border-radius:999px;font-size:.74rem;font-weight:800'>✓ Signos al día</span>" if tiene_s else "<span style='background:#FEF3C7;color:#B45309;padding:4px 10px;border-radius:999px;font-size:.74rem;font-weight:800'>⏳ Pendiente</span>"
                    st.markdown(
                        f"<div class='res-row'><div style='display:flex;align-items:center;gap:12px'>"
                        f"<div class='res-av'>{_esc(ini)}</div><div><div style='font-weight:800;color:#0B132B;font-size:.95rem'>{_esc(nom_r)}</div>"
                        f"<div style='font-size:.78rem;color:#64748B'>Hab. {_esc(r_item.get('Habitacion') or '—')} · EPS {_esc(r_item.get('EPS') or '—')}</div></div></div>"
                        f"<div>{badge_s}</div></div>", unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='bento-box'><div class='bento-hdr'>⚡ Accesos Directos</div>", unsafe_allow_html=True)
        prioridad = ["Medicamentos", "Vitales", "SOAPIE", "Kardex", "Novedades", "Residentes", "Cocina", "Aseo", "Familias"]
        permitidas = {k: (k, i, n) for k, i, n in PAGINAS}
        rapidos = [permitidas[k] for k in prioridad if k in permitidas][:6]
        if rapidos:
            S.rejilla(rapidos, "qa_", columnas=3)
        st.markdown("</div>", unsafe_allow_html=True)

    with col_r:
        st.markdown("<div class='bento-box'><div class='bento-hdr'>🔔 Semáforo de Alertas</div>", unsafe_allow_html=True)
        al_list = []
        if ver("Medicamentos"):
            dosis = N.dosis_hoy()
            atr = [d for d in dosis if d["Estado"] == "Atrasado"]
            if atr:
                al_list.append(("crit", f"🔴 {len(atr)} dosis atrasadas hoy."))
            sm = N.stock_meds()
            for x in sm[sm["Nivel"] != "ok"].head(4).to_dict("records"):
                al_list.append((x["Nivel"], f"{'🔴' if x['Nivel']=='crit' else '🟡'} Stock bajo: {x['Medicamento']} ({x['Stock']:g})"))
        if ver("Familias"):
            for x in N.alertas_pago(5)[:3]:
                al_list.append(("warn", f"💳 Pago: {x['Nombre']}"))
        if not al_list:
            st.success("🟢 Operación estable: sin alertas críticas.")
        else:
            for niv, txt in al_list:
                U.aviso(txt, niv)
        st.markdown("</div>", unsafe_allow_html=True)

        if ver("Residentes") and rol in (N.R_ADMIN, N.R_ENF, N.R_AUX, N.R_MED):
            st.markdown("<div class='bento-box'><div class='bento-hdr'>🔄 Relevo de Turno (1 Clic)</div>", unsafe_allow_html=True)
            dosis_t = N.dosis_hoy()
            d_ok = sum(1 for d in dosis_t if d["Estado"] == "Dado")
            resumen_t = f"Corte {N.fmt_fh()} · Dosis: {d_ok}/{len(dosis_t)} · Signos: {len(v_hoy)}"
            st.caption(resumen_t)
            obs_t = st.text_input("Nota de entrega", placeholder="Sin novedades relevantes...", key="obs_relevo_turno")
            if st.button("✅ Sellar Relevo de Turno", type="primary", key="btn_sellar_turno", **KW):
                N.log(st.session_state.usuario, "ENTREGA_TURNO", f"{resumen_t} | {obs_t.strip()}", tipo="CLINICO")
                st.toast("✅ Relevo de turno sellado.")
                st.success("Relevo registrado.")
            st.markdown("</div>", unsafe_allow_html=True)
        _cambiar_clave()


def _render_novedades():
    NV.render_novedades(
        st.session_state.get("usuario", ""),
        st.session_state.get("alias", ""),
        st.session_state.get("rol", ""),
        (CLI or {}).get("Nombre", ""),
    )


def _render_destinatarios():
    NV.panel_destinatarios(
        st.session_state.get("usuario", ""),
        st.session_state.get("rol", ""),
    )


RUTAS = {"Hub": pagina_hub, "Novedades": _render_novedades, "Destinatarios": _render_destinatarios,
         "Residentes": VE.pagina_residentes, "Medicamentos": VE.pagina_medicamentos, "Vitales": VE.pagina_vitales,
         "SOAPIE": VE.pagina_soapie, "Kardex": VE.pagina_kardex, "Pertenencias": VE.pagina_pertenencias, "CentroHogar": MS.pagina_centro_hogar, "Salidas": VE.pagina_salidas,
         "Escalas": VE.pagina_escalas, "Cocina": VS.pagina_cocina, "Aseo": VS.pagina_aseo, "Familias": VS.pagina_familias,
         "Contratos": VS.pagina_contratos, "Archivos": VS.pagina_archivos, "Monitor": VS.pagina_monitor, "Admin": VS.pagina_admin,
         "OwnerHub": VO.pagina_owner_hub, "Ranking": VO.pagina_ranking, "Clientes": VO.pagina_clientes,
         "NuevoCliente": VO.pagina_nuevo_cliente, "Pagos": VO.pagina_pagos, "OwnerSistema": VO.pagina_owner_sistema}
RUTAS.update(VX.PAGINAS)
RUTAS["Chatbot"] = CB.pagina_chatbot

try:
    if ES_OWNER and OA.pantalla_cambio_clave_owner(st.session_state.get('usuario', '')):
        st.stop()
    RUTAS[PAG]()
    if PAG == 'OwnerSistema':
        st.divider()
        OA.panel_equipo_owner(st.session_state.get('usuario', 'owner'))
    CB.widget_flotante(PAG)
    TUT.render_tutorial(PAG, usuario=st.session_state.get("usuario", "anon"))
    TUT.boton_repetir(PAG, key_suffix="app")
except N.ErrorNube as err:
    st.error(f"⚠️ Problema con la bóveda de datos: {err}")
    st.caption("Sus datos no se perdieron. Espere unos segundos y vuelva a intentar la acción.")
except PermissionError as err:
    st.error(f"🔒 {err}")
except Exception as err:   # nunca mostrar detalles técnicos al usuario; quedan en la auditoría
    if type(err).__name__ in ("RerunException", "StopException"):
        raise
    try:
        if ES_OWNER:
            N.log_control(st.session_state.usuario, "ERROR", f"{PAG}: {type(err).__name__}")
        else:
            N.log(st.session_state.usuario, "ERROR", f"{PAG}: {type(err).__name__}: {str(err)[:150]}", tipo="SEGURIDAD")
    except Exception:
        pass
    import uuid
    _cod_g = f"ERR-GER-{uuid.uuid4().hex[:6].upper()}"
    st.error(f"⚠️ Algo salió mal en esta pantalla (Código: **{_cod_g}** · `{type(err).__name__}`). Intente de nuevo o repórtelo a soporte.")
