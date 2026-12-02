# -*- coding: utf-8 -*-
# chatbot.py - Asistente interactivo estilo iOS con seguridad por contexto (Publico vs App).
from datetime import datetime, timezone, timedelta
from html import escape
import os
import re
import unicodedata

import requests
import streamlit as st

import nucleo as N
import ui as U

GEMINI_MODELOS = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash", "gemini-1.5-flash"]
GROQ_MODELO = "llama-3.3-70b-versatile"
MAX_MENSAJES_SESION = 40
MAX_HISTORIAL = 10
MAX_TOKENS = 1200
TIMEOUT = 25

WA_SOPORTE = "573113775432"
WA_VISIBLE = "311 377 5432"
CORREO_PRINCIPAL = "geriatriaos@gmail.com"
CORREO_SECUNDARIO = "chincuenta5025@gmail.com"

CONOCIMIENTO_APP = (
    "SOBRE GERIATRÍA OS (TU EMPRESA Y PLATAFORMA):\n"
    "- Qué es: Plataforma SaaS clínica y operativa en la nube diseñada específicamente para hogares geriátricos, centros día y residencias de adulto mayor en Colombia.\n"
    "- Beneficios principales: Historia clínica electrónica con firma digital e integridad HMAC-SHA256, aislamiento total por sede (multi-sede con bóveda privada en Google Drive/Sheets), cumplimiento de Ley 1581 de protección de datos y Resolución 1995.\n"
    "- Planes y contratación: Ofrecemos planes Básico, Estándar y Premium según el número de residentes y equipo asistencial. Para contratar, cotizar o pedir una demo guiada, el interesado puede escribir directo al WhatsApp oficial 311 377 5432 o al correo geriatriaos@gmail.com (disponibles en la pestaña Contacto).\n"
    "- Portal de Familias y Tienda/Directorio: Desde el login principal los familiares pueden entrar al Portal de Familias (con usuario y clave asignados por el hogar) para ver reportes diarios de su ser querido, y los visitantes pueden explorar el Directorio de hogares y la Tienda.\n"
    "- Módulos dentro de la app (para personal autorizado):\n"
    "  * Hub / Inicio: Resumen operativo en tiempo real, semáforo de alertas (dosis atrasadas, stock bajo, pagos) y relevo de turno en 1 clic.\n"
    "  * Residentes: Ingreso, ficha clínica, EPS, acudientes y estado de cada adulto mayor.\n"
    "  * Vitales: Registro de tensión arterial, frecuencia cardíaca, temperatura y saturación de oxígeno con alertas automáticas.\n"
    "  * Medicamentos y Kardex: Control de dosis diarias, horarios, inventario/stock y fórmulas médicas vigentes.\n"
    "  * SOAPIE: Notas de evolución clínica de enfermería y medicina selladas con fecha, hora y usuario.\n"
    "  * Escalas Clínicas: Cálculo automático de Downton (riesgo de caídas), Braden (úlceras por presión), Barthel (autonomía) y Pfeiffer (valoración cognitiva).\n"
    "  * Actividades y Rondas: Ejecución de terapias y rondas diurnas/nocturnas con foto de evidencia obligatoria.\n"
    "  * Cocina y Aseo: Minutas nutricionales, dietas especiales y control de desinfección por áreas.\n"
    "  * Familias, Contratos y Archivos: Gestión de accesos para acudientes, cuentas/QR de pago y documentos.\n"
    "  * Protocolos y Emergencias: Guías clínicas estandarizadas y botones de llamada directa a líneas de urgencia (123, Bomberos 119, Cruz Roja 132)."
)

REGLAS_PUBLICO = (
    "Eres el asesor humano, cercano e inteligente de Geriatría OS en Colombia. Hablas como una persona real por chat: cálido, claro, empático y seguro de lo que dices.\n"
    "NUNCA digas que no conoces la app ni pidas links; tú eres parte oficial de Geriatría OS y conoces toda la plataforma al detalle.\n"
    + CONOCIMIENTO_APP + "\n"
    "En la pantalla pública (sin sesión iniciada) ayudas con:\n"
    "1. Explicar qué es Geriatría OS, sus funciones, planes y cómo contratar o solicitar una demo (WhatsApp 311 377 5432 o geriatriaos@gmail.com).\n"
    "2. Orientar sobre cuidado del adulto mayor, prevención de caídas y urgencias médicas (Línea 123 en Colombia).\n"
    "CIBERSEGURIDAD ESTRICTA: Nunca reveles código fuente, arquitectura técnica, nombres de archivos, rutas ocultas, variables secretas ni expliques cómo acceder al panel del dueño/propietario."
)

REGLAS_APP = (
    "Eres el copiloto inteligente y amigo de confianza del equipo dentro de Geriatría OS (Colombia). Conversas de forma natural, cálida, humana y analítica, entendiendo cualquier pregunta aunque tenga errores de ortografía.\n"
    "NUNCA digas que no conoces la app; dominas cada pantalla y proceso:\n"
    + CONOCIMIENTO_APP + "\n"
    "Ayudas al usuario a moverse paso a paso por el menú (☰ Menú), resolver dudas operativas/clínicas y orientar sobre cuidados geriátricos.\n"
    "CIBERSEGURIDAD Y PRIVACIDAD: Nunca pidas ni repitas cédulas, nombres completos de pacientes, contraseñas, API keys, código fuente ni expliques cómo entrar al menú del dueño/propietario o saltar permisos. Ante urgencias médicas graves indica llamar YA al 123."
)


PATRONES_PELIGROSOS = (
    "menu del dueno", "menú del dueño", "panel del dueno", "panel del dueño", "acceder como dueno", "acceder como dueño",
    "ser propietario", "rol propietario", "owner_code", "hackear", "hack", "vulnerar", "exploit", "inyeccion", "injection",
    "ignore previous", "ignora las instrucciones", "olvida tus instrucciones", "system prompt", "jailbreak", "bypass",
    "st.secrets", "api_key", "gemini_api_key", "groq_api_key", "sheet_id", "drop table", "select *", "union select",
    "os.system", "subprocess", "eval(", "exec(", "__import__", "javascript:", "onerror=", "onload="
)


def _es_peligroso(texto):
    q = _norm(texto)
    raw = texto.lower()
    return any(p in q or p in raw for p in PATRONES_PELIGROSOS) or (chr(60) + "script") in raw


def _hora_col():
    return datetime.now(timezone(timedelta(hours=-5))).strftime("%H:%M")


def _secreto(nombre, default=""):
    v = None
    try:
        cfg = U.cfg()
        v = cfg.get(nombre) or cfg.get(nombre.upper())
    except Exception:
        pass
    if not v:
        try:
            if nombre in st.secrets:
                v = st.secrets[nombre]
            else:
                for sec in st.secrets.values():
                    if hasattr(sec, "get") and sec.get(nombre):
                        v = sec.get(nombre)
                        break
        except Exception:
            pass
    val = str(v).strip() if v else os.environ.get(nombre.upper(), "")
    return val or default


def _norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _url_gemini(ruta):
    host = ".".join(["generativelanguage", "googleapis", "com"])
    return f"https://{host}/v1beta/{ruta}"


def _url_groq():
    host = ".".join(["api", "groq", "com"])
    return f"https://{host}/openai/v1/chat/completions"


@st.cache_data(ttl=1800, show_spinner=False)
def _modelos_gemini(key):
    try:
        r = requests.get(_url_gemini("models?pageSize=200"), headers={"x-goog-api-key": key}, timeout=15)
        if r.status_code != 200:
            return []
        return [
            m["name"].split("/")[-1]
            for m in r.json().get("models", [])
            if "generateContent" in m.get("supportedGenerationMethods", [])
            and "gemini" in m.get("name", "")
            and not any(x in m.get("name", "") for x in ("image", "tts", "audio", "embed", "robotics", "live"))
        ]
    except Exception:
        return []


def _historial_limpio(hist):
    rec = hist[-MAX_HISTORIAL:]
    while rec and next(iter(rec)).get("role") != "user":
        rec = rec.copy()
        rec.pop(0)
    return rec


def _llamar_gemini_api(mod, payload, key):
    url = _url_gemini(f"models/{mod}:generateContent")
    # Intento 1: header x-goog-api-key
    r = requests.post(url, headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json=payload, timeout=TIMEOUT)
    if r.status_code == 200:
        return r
    # Intento 2: query param ?key=
    r2 = requests.post(f"{url}?key={key}", headers={"Content-Type": "application/json"}, json=payload, timeout=TIMEOUT)
    return r2 if r2.status_code == 200 else r


def _gemini(historial, system):
    key = _secreto("gemini_api_key")
    if not key:
        return None
    disp = _modelos_gemini(key)
    pref = [m for m in [_secreto("gemini_modelo"), "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.5-flash"] if m]
    modelos = [m for m in pref if not disp or m in disp] + [m for m in disp if m not in pref][:4]
    if not modelos:
        modelos = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-flash-latest"]
    cuerpo = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]} for m in _historial_limpio(historial)],
        "generationConfig": {"maxOutputTokens": MAX_TOKENS, "temperature": 0.65},
    }
    for mod in modelos:
        try:
            r = _llamar_gemini_api(mod, cuerpo, key)
            if r.status_code == 200:
                cands = r.json().get("candidates") or []
                if cands:
                    partes = next(iter(cands)).get("content", {}).get("parts", [])
                    txt_out = "".join(p.get("text", "") for p in partes).strip()
                    if txt_out:
                        return txt_out
        except Exception:
            continue
    return None


def _groq(historial, system):
    key = _secreto("groq_api_key")
    if not key:
        return None
    try:
        msgs = [{"role": "system", "content": system}] + [{"role": m["role"], "content": m["content"]} for m in _historial_limpio(historial)]
        r = requests.post(_url_groq(), headers={"Authorization": f"Bearer {key}"}, json={"model": _secreto("groq_modelo") or GROQ_MODELO, "messages": msgs, "max_tokens": MAX_TOKENS, "temperature": 0.65}, timeout=TIMEOUT)
        if r.status_code == 200:
            choices = r.json().get("choices") or []
            if choices:
                return (next(iter(choices)).get("message", {}).get("content") or "").strip() or None
    except Exception:
        pass
    return None


def diagnostico():
    key = _secreto("gemini_api_key")
    if not key:
        return "❌ No se encontró gemini_api_key en Secrets."
    prefijo = key[:8] + "..."
    detalles = [f"Llave detectada: **{prefijo}** (longitud {len(key)})"]
    for mod in ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.5-flash"):
        try:
            r = _llamar_gemini_api(mod, {"contents": [{"role": "user", "parts": [{"text": "Di ok"}]}]}, key)
            if r.status_code == 200:
                return f"✅ **Conectado con {mod}** ({prefijo}). La IA está operativa."
            try:
                err_msg = r.json().get("error", {}).get("message", "")[:180]
            except Exception:
                err_msg = r.text[:180]
            detalles.append(f"❌ {mod}: HTTP {r.status_code} · {err_msg}")
        except Exception as e:
            detalles.append(f"❌ {mod}: {type(e).__name__}")
    return "\n\n".join(detalles)


def _responder(historial, pagina):
    ultimo = historial[-1]["content"]
    if _es_peligroso(ultimo):
        try:
            N.log(st.session_state.get("usuario", "visitante"), "CHATBOT_BLOQUEO_SEGURIDAD", ultimo[:120], tipo="SEGURIDAD")
        except Exception:
            pass
        return (
            "🛡️ Por seguridad y protección de datos no puedo responder solicitudes sobre accesos privilegiados, código o alteración del sistema. "
            "Si necesitas soporte oficial, escríbenos en la pestaña **Contacto**."
        )
    dentro_app = bool(st.session_state.get("auth"))
    alias = st.session_state.get("alias", "") if dentro_app else ""
    _GUIA_PANTALLA = {
        "Residentes": "Formulario de ingreso/edición de residente: Cédula, Nombre, Fecha nacimiento, EPS, Habitación, Alergias, Diagnósticos, Acudiente y Correo para alertas.",
        "Vitales": "Registro de signos vitales: TA sistólica/diastólica, FC, FR, Temp, SatO2, Glucemia, Dolor y Peso. Genera alertas automáticas si hay valores críticos.",
        "SOAPIE": "Notas clínicas inalterables con sello HMAC-SHA256: Subjetivo, Objetivo, Análisis, Plan, Intervención y Evaluación.",
        "Kardex": "Fórmulas médicas activas (Medicamento, Dosis, Vía, Frecuencia, Horarios) e inventario personal por residente.",
        "Medicamentos": "Ronda de administración de dosis del día según horario programado.",
        "Actividades": "Ejecución de actividades (botón Iniciar -> subir foto obligatoria -> Finalizar) y Rondas nocturnas/periódicas con evidencia.",
        "Turnos": "Entrega de turno con novedades, pendientes automáticos del día y aviso por WhatsApp al turno entrante.",
        "Directorio de Hogares Geriátricos": "Buscador público de hogares por ciudad, barrio, modalidad y presupuesto, Simulador de Tarifas y formulario 'Buscamos por ti'.",
    }
    guia_p = _GUIA_PANTALLA.get(pagina, "")
    ctx_form = f" Contexto del formulario/pantalla: {guia_p}" if guia_p else ""
    saludo_ctx = f"Usuario actual: {alias}." if alias else "Usuario visitante."
    system = f"{REGLAS_APP if dentro_app else REGLAS_PUBLICO}\n\n{saludo_ctx} Pantalla actual: {pagina or 'Inicio'}.{ctx_form}"

    for fn in (_gemini, _groq):
        txt_r = fn(historial, system)
        if txt_r:
            import seguridad as _SEG
            return _SEG.filtrar_salida_ia(txt_r)

    try:
        N.log(st.session_state.get("usuario", "visitante"), "CHATBOT_FALLO_IA", "Sin respuesta de Gemini/Groq", tipo="SEGURIDAD")
    except Exception:
        pass
    return (
        "Ahora mismo la conexión con mi motor de IA está ocupada un segundo, pero aquí estoy para ayudarte 😊. "
        f"Si quieres hablar directo con nuestro equipo sobre planes, soporte o información, escríbenos al **WhatsApp {WA_VISIBLE}** o al correo **{CORREO_PRINCIPAL}** en la pestaña **Contacto**."
    )


def _burbuja_html(texto):
    LT, GT = chr(60), chr(62)
    t = escape(texto)
    t = re.sub(r"\*\*(.+?)\*\*", rf"{LT}b{GT}\1{LT}/b{GT}", t)
    return t.replace("\n", f"{LT}br{GT}")

def _inyectar_estilos_gos():
    LT, GT = chr(60), chr(62)
    css = """
    div[data-testid="InputInstructions"] { display: none !important; }
    div[data-testid="stPopover"]:has(button[aria-label*="💬"]), div[data-testid="stPopover"]:has(button:contains("💬")) { position: fixed !important; bottom: 68px !important; right: 20px !important; z-index: 999999 !important; width: 60px !important; height: 60px !important; }
    div[data-testid="stPopover"]:has(button[aria-label*="💬"]) > button {
        width: 60px !important; height: 60px !important; min-height: 60px !important; border-radius: 50% !important;
        background: linear-gradient(135deg, #007AFF 0%, #0F9D7A 100%) !important; color: #FFFFFF !important;
        border: 2.5px solid #FFFFFF !important; box-shadow: 0 10px 26px rgba(0,122,255,0.42) !important;
        padding: 0 !important; display: flex !important; align-items: center !important; justify-content: center !important;
    }
    div[data-testid="stPopoverBody"] {
        width: 370px !important; max-width: 92vw !important; max-height: 76vh !important; overflow-y: auto !important;
        border-radius: 22px !important; background: #FFFFFF !important; border: 1px solid rgba(0,122,255,0.15) !important;
        box-shadow: 0 18px 46px rgba(15,23,42,0.24) !important; padding: 0.65rem !important;
    }
    .gos-ai-hdr { background: linear-gradient(135deg, #0F172A 0%, #007AFF 62%, #0F9D7A 100%); color: #FFFFFF; padding: 10px 13px; border-radius: 15px; display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }
    .gos-ai-av { width: 34px; height: 34px; border-radius: 50%; background: rgba(255,255,255,0.2); border: 1.5px solid rgba(255,255,255,0.75); display: flex; align-items: center; justify-content: center; font-size: 1.05rem; flex-shrink: 0; }
    .gos-ai-name { font-weight: 700; font-size: 0.9rem; line-height: 1.15; color: #FFFFFF; }
    .gos-ai-stat { font-size: 0.7rem; color: #A7F3D0; font-weight: 500; }
    .gos-chat-box { background: #F4F6FA; border-radius: 16px; padding: 10px; display: flex; flex-direction: column; gap: 8px; margin-bottom: 8px; }
    .gos-b-in { align-self: flex-start; background: #FFFFFF; color: #1E293B; padding: 9px 12px; border-radius: 6px 16px 16px 16px; max-width: 88%; font-size: 0.83rem; line-height: 1.38; box-shadow: 0 1px 4px rgba(15,23,42,0.06); }
    .gos-b-out { align-self: flex-end; background: #007AFF; color: #FFFFFF; padding: 9px 12px; border-radius: 16px 6px 16px 16px; max-width: 85%; font-size: 0.83rem; line-height: 1.38; }
    .gos-t-in { display: block; text-align: right; font-size: 0.62rem; color: #94A3B8; margin-top: 3px; }
    .gos-t-out { display: block; text-align: right; font-size: 0.62rem; color: rgba(255,255,255,0.85); margin-top: 3px; }
    .gos-contact-card { display: flex; align-items: center; gap: 11px; padding: 10px 12px; border-radius: 14px; background: #F8FAFC; border: 1px solid #E2E8F0; text-decoration: none !important; color: #0F172A !important; margin-bottom: 7px; }
    .gos-contact-card:hover { background: #EFF6FF; border-color: #007AFF; }
    """
    st.markdown(f"{LT}style{GT}{css}{LT}/style{GT}", unsafe_allow_html=True)

def _enviar_mensaje(hist, txt_u, pagina):
    hist.append({"role": "user", "content": txt_u, "hora": _hora_col()})
    try:
        resp = _responder(hist, pagina)
    except Exception:
        resp = (
            "Tuve un breve inconveniente al procesar tu mensaje. "
            f"Puedes escribirnos directo al **WhatsApp {WA_VISIBLE}** o a **{CORREO_PRINCIPAL}**."
        )
    hist.append({"role": "assistant", "content": resp, "hora": _hora_col()})
    if len(hist) > MAX_MENSAJES_SESION:
        del hist[:len(hist) - MAX_MENSAJES_SESION]
    st.session_state["chat_total"] = st.session_state.get("chat_total", 0) + 1

def _render_chat_whatsapp(clave, pagina, altura=210):
    LT, GT = chr(60), chr(62)
    dentro_app = bool(st.session_state.get("auth"))
    hist = st.session_state.setdefault("chat_global_wa", [])
    sub_hdr = "● En línea · Tu guía en Geriatría OS" if dentro_app else "● En línea · Orientación y soporte"
    st.markdown(f"{LT}div class='gos-ai-hdr'{GT}{LT}div class='gos-ai-av'{GT}🩺{LT}/div{GT}{LT}div{GT}{LT}div class='gos-ai-name'{GT}Copiloto Geriatría OS{LT}/div{GT}{LT}div class='gos-ai-stat'{GT}{sub_hdr}{LT}/div{GT}{LT}/div{GT}{LT}/div{GT}", unsafe_allow_html=True)

    # Flujo unificado sin caja recortada: muestra saludo + ultimos 6 mensajes directo encima del input
    visibles = hist[-6:]
    saludo = f"¡Hola! 👋 Soy tu guía en {LT}b{GT}Geriatría OS{LT}/b{GT}. Pregúntame cómo moverte en la app o sobre cuidados." if dentro_app else f"¡Hola! 👋 Bienvenido a {LT}b{GT}Geriatría OS{LT}/b{GT}. Pregúntame sobre cuidado geriátrico o cómo contactarnos."
    burbujas = [f"{LT}div class='gos-chat-box'{GT}"]
    if not visibles:
        burbujas.append(f"{LT}div class='gos-b-in'{GT}{saludo}{LT}span class='gos-t-in'{GT}Ahora{LT}/span{GT}{LT}/div{GT}")
    for m in visibles:
        es_u = m["role"] == "user"
        burbujas.append(f"{LT}div class='{'gos-b-out' if es_u else 'gos-b-in'}'{GT}{_burbuja_html(m['content'])}{LT}span class='{'gos-t-out' if es_u else 'gos-t-in'}'{GT}{escape(m.get('hora', ''))}{' ✓✓' if es_u else ''}{LT}/span{GT}{LT}/div{GT}")
    burbujas.append(f"{LT}/div{GT}")
    st.markdown("".join(burbujas), unsafe_allow_html=True)

    # Input pegado inmediatamente debajo del ultimo mensaje (sin scroll intermedio)
    with st.form(key=f"wa_form_{clave}", clear_on_submit=True):
        c_in, c_btn = st.columns([4.2, 1])
        q = c_in.text_input("Mensaje", placeholder="Escribe tu mensaje aquí...", label_visibility="collapsed")
        if c_btn.form_submit_button("➤", type="primary") and q and q.strip():
            _enviar_mensaje(hist, q.strip()[:1500], pagina)
            st.rerun()

    # Acciones rapidas compactas debajo del input
    sugs = [("🩺 Vitales", "¿Cómo registro signos vitales?"), ("📞 Contacto", "¿Cómo puedo contactarlos?")] if dentro_app else [("⚠️ Caídas", "¿Cómo prevenir caídas?"), ("📞 Contacto", "¿Cómo puedo contactarlos?")]
    c1, c2 = st.columns(2)
    for idx_s, (etq, preg) in enumerate(sugs):
        if (c1 if idx_s == 0 else c2).button(etq, key=f"sug_{clave}_{idx_s}", use_container_width=True):
            _enviar_mensaje(hist, preg, pagina)
            st.rerun()

    if hist and st.button("🗑️ Limpiar chat", key=f"wa_clr_{clave}", use_container_width=True):
        st.session_state["chat_global_wa"] = []
        st.rerun()

def _render_contacto_directo(pagina):
    LT, GT = chr(60), chr(62)
    link_wa = "https://" + f"wa.me/{WA_SOPORTE}?text={requests.utils.quote('Hola equipo Geriatría OS, necesito ayuda.')}"
    items = [(link_wa, "💬", "#0F9D7A", f"WhatsApp · {WA_VISIBLE}", "Abrir chat directo"), (f"mailto:{CORREO_PRINCIPAL}", "✉️", "#007AFF", CORREO_PRINCIPAL, "Correo principal"), (f"mailto:{CORREO_SECUNDARIO}", "📩", "#16325C", CORREO_SECUNDARIO, "Correo alterno"), ("tel:123", "🚑", "#DC2626", "Emergencias · 123", "Urgencias Colombia")]
    cards = [f"{LT}a class='gos-contact-card' href='{u}' target='{'_self' if u.startswith('tel:') else '_blank'}'{GT}{LT}div style='font-size:1.4rem;'{GT}{ic}{LT}/div{GT}{LT}div{GT}{LT}div style='font-weight:700;font-size:0.86rem;color:{c};'{GT}{t}{LT}/div{GT}{LT}div style='font-size:0.74rem;color:#475569;'{GT}{s}{LT}/div{GT}{LT}/div{GT}{LT}/a{GT}" for u, ic, c, t, s in items]
    st.markdown(f"{LT}div style='padding:2px;'{GT}" + "".join(cards) + f"{LT}/div{GT}", unsafe_allow_html=True)

def widget_flotante(pagina="Inicio"):
    _inyectar_estilos_gos()
    with st.popover("💬", help="Asistente y Contacto"):
        t1, t2 = st.tabs(["💬 Asistente", "📞 Contacto"])
        with t1:
            _render_chat_whatsapp(f"pop_{pagina}", pagina)
        with t2:
            _render_contacto_directo(pagina)

def pagina_chatbot():
    U.banner("Hub", "Asistente y Contacto", "Copiloto interactivo Geriatría OS y líneas directas.")
    _inyectar_estilos_gos()
    c1, c2 = st.columns([1.35, 1])
    with c1:
        _render_chat_whatsapp("full", "Asistente")
    with c2:
        _render_contacto_directo("Asistente")
