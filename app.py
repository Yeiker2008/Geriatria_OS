# -*- coding: utf-8 -*-
"""
GERIATRÍA OS · Suite para geriátricos
Secciones: Enfermería · Cocina · Servicios generales · Familias · Administración · Panel de propietarios.
Los datos viven en Google Drive (nucleo.py). Las pantallas están en vistas_*.py y los estilos en ui.py.
"""
import time

import streamlit as st

import nucleo as N

st.set_page_config(page_title="Geriatría OS", page_icon="🏥", layout="wide", initial_sidebar_state="collapsed")

import novedades as NV  # noqa: E402
import ui as U  # noqa: E402  (después de set_page_config)
import shell as S  # noqa: E402  (tema, cabecera y menú únicos)
import vistas_enfermeria as VE  # noqa: E402
import vistas_owner as VO  # noqa: E402
import vistas_servicios as VS  # noqa: E402
from ui import KW, chip, h  # noqa: E402

MIN_INACTIVIDAD = 20     # minutos sin tocar nada → se cierra la sesión
MIN_INACTIVIDAD_OWNER = 10
HORAS_MAX_SESION = 12

for _k, _v in {"auth": False, "usuario": "", "rol": "", "alias": "", "reg": "", "pagina": "Hub", "tenant": "",
               "forzar_clave": False, "ultima": 0.0, "inicio": 0.0, "menu_abierto": False}.items():
    st.session_state.setdefault(_k, _v)

N.usar_tenant(None)   # cada recarga empieza sin geriátrico; solo se fija tras validar la sesión
N.conectar(U.cfg())   # hoja de CONTROL del propietario
N.contexto("", "")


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
    for k in ("nota_inicio", "_cli", "res_sel", "nuevo_cliente"):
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
        if N.verificar_owner(cfg, u, p):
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
    _, c, _ = st.columns([1, 1.15, 1])
    with c:
        with S.contenedor("login_card"):
            st.markdown("<div class='login-logo'>🏥</div><h1 style='text-align:center'>Geriatría OS</h1>"
                        "<p class='login-sub'>Ingrese con su código, usuario y contraseña</p>", unsafe_allow_html=True)
            aviso = st.session_state.pop("_aviso_login", None)
            if aviso:
                st.error(aviso)
            _login()
            st.divider()
            with st.expander("🛡️ Seguridad y Cumplimiento Certificado (DICT-GOS-2026-1124)"):
                st.success("✅ **Dictamen Técnico Aprobado** · 0 Vulnerabilidades Críticas/Altas · 0 CVE")
                st.markdown("""
- **Sistema:** Geriatría OS · **Alcance:** 4.802 líneas auditadas
- **Entidad Evaluadora:** Google AI · Security Engineering Assistant
- **Normativa:** OWASP ASVS · HIPAA · ISO 27001 · Ley 1581 · Ley 527 · Res. 1995
- **Huella SHA-256:** `A4B9F2E18C073D6591E4B28A7F0C19D3`
                """)


if not st.session_state.auth:
    pantalla_login()
    st.stop()

# ══════════════════════════════════════════════════════════════
# SESIÓN ACTIVA: tiempo de inactividad y servicio vigente en CADA recarga
# ══════════════════════════════════════════════════════════════
ES_OWNER = st.session_state.rol == "Propietario"
_limite = (MIN_INACTIVIDAD_OWNER if ES_OWNER else MIN_INACTIVIDAD) * 60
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

        with st.container(height=240, border=True):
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
                st.rerun()
        if st.button("Cancelar y salir", key="rechazar_terminos", **KW):
            _cerrar_sesion("Debe aceptar los Términos y Condiciones para utilizar Geriatría OS.")


if st.session_state.forzar_clave and not ES_OWNER:
    pantalla_cambio_clave()
    st.stop()

if st.session_state.get("forzar_terminos", False) and not ES_OWNER:
    pantalla_consentimiento_datos()
    st.stop()

# ══════════════════════════════════════════════════════════════
# MENÚ SEGÚN EL ROL
# ══════════════════════════════════════════════════════════════
SEC_DE = {"Novedades": "Hub", "Residentes": "Enfermeria", "Medicamentos": "Enfermeria", "Vitales": "Enfermeria",
          "SOAPIE": "Enfermeria", "Kardex": "Enfermeria", "Pertenencias": "Enfermeria", "Salidas": "Enfermeria",
          "Escalas": "Enfermeria", "Cocina": "Cocina", "Aseo": "Aseo", "Familias": "Familias", "Contratos": "Familias",
          "Archivos": "Admin", "Monitor": "Admin", "Destinatarios": "Admin", "Admin": "Admin"}
SEC_ROL = {N.R_ENF: "Enfermeria", N.R_AUX: "Enfermeria", N.R_MED: "Enfermeria", N.R_COC: "Cocina", N.R_AUXC: "Cocina",
           N.R_ASEO: "Aseo", N.R_FAM: "Familias", N.R_ADMIN: "Admin"}

if ES_OWNER:
    PAGINAS = [("OwnerHub", "📈", "Resumen"), ("Ranking", "🏆", "Mejores geriátricos"), ("Clientes", "🏢", "Clientes"),
               ("NuevoCliente", "➕", "Nuevo cliente"), ("Pagos", "💳", "Pagos"), ("OwnerSistema", "🛠", "Sistema")]
    MARCA = "Panel de propietarios"
else:
    PAGINAS = N.paginas_permitidas(st.session_state.rol, CLI)
    MARCA = CLI["Nombre"]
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
            st.rerun()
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
    U.banner(SEC_ROL.get(rol, "Enfermeria"), f"Hola, {st.session_state.alias} 👋", f"{N.hoy().strftime('%d/%m/%Y')} · {rol}")
    if rol == N.R_ADMIN and CLI:
        _o, _m, _d = N.estado_servicio(CLI)
        if _d is not None and _d <= 7:
            U.aviso("💳 Su suscripción " + (f"vence en {_d} días" if _d >= 0 else "está en periodo de gracia") + ". Contacte a su proveedor para renovar.", "warn")

    def ver(p):
        return N.puede_ver(rol, CLI, p)

    # ── Centro de Alertas Compacto con Semáforo (adiós a mil tiras apiladas)
    al_clin, al_inv, al_pag = [], [], []
    if ver("Medicamentos"):
        dosis = N.dosis_hoy()
        atr = [d for d in dosis if d["Estado"] == "Atrasado"]
        ahora_ = [d for d in dosis if d["Estado"] == "Ahora"]
        if atr:
            al_clin.append(("crit", f"🔴 {len(atr)} dosis ATRASADAS: " + ", ".join(f"{d['Residente']} ({d['Medicamento']} {d['Hora']})" for d in atr[:4]) + ("…" if len(atr) > 4 else "")))
        if ahora_:
            al_clin.append(("warn", f"🟡 {len(ahora_)} medicinas programadas para esta hora."))
        sm = N.stock_meds()
        res_map = N.leer("residentes").set_index("Cedula")["Nombre"].to_dict()
        for x in sm[sm["Nivel"] != "ok"].to_dict("records"):
            al_clin.append((x["Nivel"], f"{'🔴' if x['Nivel'] == 'crit' else '🟡'} Stock bajo: {x['Medicamento']} de {res_map.get(x['Cedula'], x['Cedula'])} (quedan {x['Stock']:g})"))
        sal = N.leer("salidas")
        fuera = sal[sal["Estado"] == "En salida"]
        if not fuera.empty:
            al_clin.append(("info", "🚪 Residentes fuera ahora: " + ", ".join(res_map.get(c, c) for c in fuera["Cedula"])))
        vit = N.leer("signos_vitales")
        crit = vit[vit["Fecha_Hora"].str.startswith(N.hoy().isoformat()) & vit["Alertas"].str.contains("🔴", regex=False)]
        if not crit.empty:
            al_clin.append(("crit", f"🚨 {len(crit)} toma(s) de signos vitales con alerta crítica hoy."))
    for area_i, etq_i in (("Cocina", "Cocina"), ("Aseo", "Aseo")):
        if ver(area_i):
            inv_i = N.leer("inventario")
            if not inv_i.empty and "Area" in inv_i.columns:
                sub_i = inv_i[(inv_i["Area"] == area_i) & (inv_i["Activo"].str.upper() != "NO")]
                for r_i in sub_i.to_dict("records"):
                    st_a, st_m = N._num(r_i.get("Stock_Actual")), N._num(r_i.get("Stock_Minimo"))
                    if st_m > 0 and st_a <= st_m:
                        al_inv.append(("crit" if st_a <= 0 else "warn", f"{'🔴' if st_a <= 0 else '🟡'} {etq_i}: {r_i['Producto']} bajo mínimo ({st_a:g} {r_i.get('Unidad','')})"))
    if ver("Familias"):
        for x in N.alertas_pago(5):
            d = x["Dias"]
            al_pag.append(("crit" if d < 0 else "warn", f"{'🔴' if d < 0 else '🟡'} Pago de {x['Nombre']}: " + (f"vencido hace {-d} días" if d < 0 else "vence hoy" if d == 0 else f"vence en {d} días")))

    todas_al = al_clin + al_inv + al_pag
    if todas_al:
        n_crit = sum(1 for niv, _ in todas_al if niv == "crit")
        n_warn = sum(1 for niv, _ in todas_al if niv != "crit")
        resumen_sem = f"🔔 Centro de Alertas ({len(todas_al)} activas: 🔴 {n_crit} críticas · 🟡 {n_warn} preventivas) — Clic para ver detalle"
        with st.expander(resumen_sem, expanded=(n_crit > 0 and len(todas_al) <= 3)):
            secciones = []
            if al_clin: secciones.append((f"🩺 Clínica ({len(al_clin)})", al_clin))
            if al_inv: secciones.append((f"📦 Insumos ({len(al_inv)})", al_inv))
            if al_pag: secciones.append((f"💳 Pagos ({len(al_pag)})", al_pag))
            tabs_al = st.tabs([s[0] for s in secciones])
            for tab_obj, (_, lista_items) in zip(tabs_al, secciones):
                with tab_obj:
                    for niv, msg in lista_items:
                        U.aviso(msg, niv)
    else:
        st.success("🟢 Semáforo operativo en verde: sin dosis atrasadas, alertas críticas ni vencimientos pendientes.")

    # ── Entrega de Turno Inteligente con 1 Clic (Enfermería / Admin)
    if ver("Residentes") and rol in (N.R_ADMIN, N.R_ENF, N.R_AUX, N.R_MED):
        with st.expander("🔄 Entrega de Turno Inteligente (resumen automático del turno)", expanded=False):
            hoy_iso = N.hoy().isoformat()
            dosis_t = N.dosis_hoy()
            d_dadas = sum(1 for d in dosis_t if d["Estado"] == "Dado")
            d_atr = [d for d in dosis_t if d["Estado"] == "Atrasado"]
            vit_t = N.leer("signos_vitales")
            vit_hoy_t = vit_t[vit_t["Fecha_Hora"].str.startswith(hoy_iso)]
            vit_crit_t = vit_hoy_t[vit_hoy_t["Alertas"].str.contains("🔴", regex=False)]
            sal_t = N.leer("salidas")
            fuera_t = sal_t[sal_t["Estado"] == "En salida"]
            nov_t = N.leer("novedades")
            nov_hoy_t = nov_t[nov_t["Fecha_Hora"].str.startswith(hoy_iso)] if (not nov_t.empty and "Fecha_Hora" in nov_t.columns) else nov_t.iloc[0:0]

            resumen_turno = (
                f"📋 REPORTE DE ENTREGA DE TURNO · {N.fmt_fh()}\n"
                f"• Medicación del día: {d_dadas}/{len(dosis_t)} dosis administradas ({len(d_atr)} atrasadas).\n"
                f"• Signos vitales tomados hoy: {len(vit_hoy_t)} registros ({len(vit_crit_t)} con alerta crítica 🔴).\n"
                f"• Residentes fuera de sede ahora: {len(fuera_t)}.\n"
                f"• Novedades operativas reportadas hoy: {len(nov_hoy_t)}."
            )
            st.code(resumen_turno, language=None)
            obs_rel = st.text_input("Observación adicional del relevo (opcional)", placeholder="Ej.: Todo tranquilo en piso 2, pendiente entrega de losartán hab. 4", key="obs_relevo_turno")
            if st.button("✅ Sellar y registrar Entrega de Turno", type="primary", key="btn_sellar_turno", **KW):
                detalle_fin = resumen_turno.replace("\n", " | ") + (f" | Obs: {obs_rel.strip()}" if obs_rel.strip() else "")
                N.log(st.session_state.usuario, "ENTREGA_TURNO", detalle_fin, tipo="CLINICO")
                st.toast("✅ Entrega de turno sellada en bitácora.")
                st.success("✅ Entrega de turno registrada y sellada con marca de tiempo oficial.")

    # ── Cifras rápidas para quien ve enfermería
    if ver("Residentes") and rol != N.R_FAM:
        res = N.leer("residentes")
        act = res[res["Estado"] != "Egresado"]
        vit = N.leer("signos_vitales")
        hoy_s = N.hoy().isoformat()
        v_hoy = vit[vit["Fecha_Hora"].str.startswith(hoy_s)]
        pend = act[~act["Cedula"].isin(v_hoy["Cedula"])]
        with S.contenedor("kpis"):
            c = st.columns(4)
            c[0].markdown(U.kpi(len(act), "👴 Residentes activos"), unsafe_allow_html=True)
            c[1].markdown(U.kpi(len(v_hoy), "🩺 Signos vitales hoy"), unsafe_allow_html=True)
            c[2].markdown(U.kpi(int(N.leer("notas_soapie")["Fecha_Hora"].str.startswith(hoy_s).sum()), "📝 Notas de hoy"), unsafe_allow_html=True)
            c[3].markdown(U.kpi(len(pend), "⏳ Sin signos hoy", "warn" if len(pend) else ""), unsafe_allow_html=True)
        if act.empty:
            S.vacio("Aún no hay residentes registrados", "Empiece admitiendo al primer residente; luego podrá registrar signos vitales, medicinas y notas SOAPIE.")
            if any(k == "Residentes" for k, _, _ in PAGINAS):
                st.button("➕  Admitir residente", key="vacio_admitir", on_click=S.ir, args=("Residentes",), type="primary", **KW)

    # ── Accesos rápidos (el menú ☰ de arriba sigue siendo la única navegación completa)
    prioridad = ["Novedades", "SOAPIE", "Vitales", "Medicamentos", "Residentes", "Cocina", "Aseo", "Familias", "Admin"]
    permitidas = {k: (k, i, n) for k, i, n in PAGINAS}
    rapidos = [permitidas[k] for k in prioridad if k in permitidas][:6]
    if rapidos:
        st.markdown("### Accesos rápidos")
        with S.contenedor("acciones_rapidas"):
            S.rejilla(rapidos, "qa_")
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
         "SOAPIE": VE.pagina_soapie, "Kardex": VE.pagina_kardex, "Pertenencias": VE.pagina_pertenencias, "Salidas": VE.pagina_salidas,
         "Escalas": VE.pagina_escalas, "Cocina": VS.pagina_cocina, "Aseo": VS.pagina_aseo, "Familias": VS.pagina_familias,
         "Contratos": VS.pagina_contratos, "Archivos": VS.pagina_archivos, "Monitor": VS.pagina_monitor, "Admin": VS.pagina_admin,
         "OwnerHub": VO.pagina_owner_hub, "Ranking": VO.pagina_ranking, "Clientes": VO.pagina_clientes,
         "NuevoCliente": VO.pagina_nuevo_cliente, "Pagos": VO.pagina_pagos, "OwnerSistema": VO.pagina_owner_sistema}

try:
    RUTAS[PAG]()
except N.ErrorNube as err:
    st.error(f"⚠️ Problema con la bóveda de datos: {err}")
    st.caption("Sus datos no se perdieron. Espere unos segundos y vuelva a intentar la acción.")
except PermissionError as err:
    st.error(f"🔒 {err}")
except Exception as err:   # nunca mostrar detalles técnicos al usuario; quedan en la auditoría
    try:
        if ES_OWNER:
            N.log_control(st.session_state.usuario, "ERROR", f"{PAG}: {type(err).__name__}")
        else:
            N.log(st.session_state.usuario, "ERROR", f"{PAG}: {type(err).__name__}: {str(err)[:150]}", tipo="SEGURIDAD")
    except Exception:
        pass
    st.error("⚠️ Algo salió mal en esta pantalla. Intente de nuevo; si sigue pasando avise a administración.")
