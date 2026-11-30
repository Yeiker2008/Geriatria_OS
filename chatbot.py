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

REGLAS_PUBLICO = (
    "Eres el asistente virtual de Geriatría OS en Colombia. Hablas como un amigo cálido, respetuoso y cercano.\n"
    "Estás en la pantalla pública (usuario sin iniciar sesión). Responde únicamente:\n"
    "1. Orientación general sobre cuidado del adulto mayor, prevención de caídas, bienestar y urgencias (123).\n"
    "2. Si preguntan por precios, demos o soporte, invítalos a la pestaña Contacto (WhatsApp 311 377 5432 o geriatriaos@gmail.com).\n"
    "SEGURIDAD ESTRICTA: No reveles funciones internas, menús, rutas, roles ni arquitectura de la plataforma."
)

REGLAS_APP = (
    "Eres el copiloto y amigo de confianza del equipo en Geriatría OS (Colombia). Hablas en español colombiano cálido, cercano, motivador y muy claro.\n"
    "Tu misión es ayudar al usuario a moverse fácil por la app y resolver dudas de cuidado geriátrico:\n"
    "1. Guía paso a paso cómo usar cada pantalla de Geriatría OS: Vitales, Medicamentos, Kardex, Notas SOAPIE, Escalas (Barthel, Braden, Downton, Pfeiffer), Residentes, Actividades y Rondas (con foto obligatoria), Cocina, Aseo, Portal de Familias y Protocolos.\n"
    "2. Orienta en buenas prácticas de cuidado geriátrico y primeros auxilios básicos (ante urgencia grave indicar llamar YA al 123).\n"
    "SEGURIDAD Y PRIVACIDAD: Nunca pidas ni repitas cédulas, nombres completos de pacientes, contraseñas, tokens ni detalles técnicos del servidor. Respuestas prácticas de máximo ~130 palabras."
)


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


GUIA_APP = [
    (("vital", "tension", "saturacion", "temperatura", "pulso", "signo"),
     "¡Súper fácil! Para registrar **Signos Vitales**:\n1. Abre el botón **☰ Menú** arriba a la izquierda y entra a **Vitales** (o toca *Monitoreo Vital* en el inicio).\n2. Elige al residente en la lista.\n3. Escribe tensión arterial, pulso, temperatura y saturación.\n4. Dale a **Guardar** y listo, queda firmado en su historial."),
    (("medicamento", "dosis", "pastilla", "kardex", "farmacia"),
     "Para gestionar **Medicamentos y Kardex**:\n1. Ve a **☰ Menú → Medicamentos** para registrar una toma del día (o marca *Dado* en el control de dosis).\n2. Si necesitas ver o ajustar el esquema médico formulado, entra a **Kardex**.\n3. Recuerda siempre verificar los 10 correctos antes de administrar."),
    (("soapie", "nota", "evolucion", "novedad", "turno"),
     "Para escribir una nota **SOAPIE**:\n1. Entra a **☰ Menú → SOAPIE**.\n2. Selecciona el residente.\n3. Llena cada campo (Subjetivo, Objetivo, Análisis, Plan, Intervención y Evaluación).\n4. Al guardar, queda sellada con fecha, hora y tu firma."),
    (("escala", "barthel", "braden", "downton", "pfeiffer"),
     "Para aplicar una **Escala clínica**:\n1. Abre **☰ Menú → Escalas**.\n2. Escoge el residente y la escala que necesitas (**Downton** para caídas, **Braden** para piel, **Barthel** para autonomía o **Pfeiffer** cognitiva).\n3. Responde las preguntas y guarda; la app calcula el puntaje automático."),
    (("actividad", "ronda", "foto", "evidencia"),
     "Para **Actividades y Rondas**:\n1. Entra a **☰ Menú → Actividades y rondas**.\n2. Pulsa **Iniciar** al comenzar.\n3. Al terminar, sube la **foto de evidencia** (es obligatoria) y pulsa **Finalizar**."),
    (("residente", "abuelo", "ingresar", "nuevo residente"),
     "Para registrar un **Residente nuevo**:\n1. Ve a **☰ Menú → Residentes**.\n2. Completa sus datos básicos, EPS y contacto familiar.\n3. Guarda y de inmediato aparecerá en el radar clínico."),
    (("familia", "familiar", "portal", "pago", "qr"),
     "Sobre el **Portal de Familias**:\n1. En **☰ Menú → Familias**, el administrador crea el usuario del acudiente (la clave se muestra una sola vez para enviársela).\n2. Allí mismo puedes cargar los datos de cuenta/QR para mensualidades."),
    (("protocolo", "emergencia", "123", "ambulancia"),
     "En **☰ Menú → Protocolos y emergencias** tienes todas las guías clínicas listas y los botones directos de llamada (**123**, Bomberos, Cruz Roja). Ante cualquier urgencia grave, llama **YA al 123**."),
    (("caida", "cayo", "golpe"),
     "Si un residente se cae:\n1. Mantén la calma y **no lo levantes de golpe**.\n2. Si hay golpe en cabeza, sangrado, deformidad o confusión: llama **YA al 123**.\n3. Si está estable, incorpóralo despacio, toma **Vitales**, anota en **SOAPIE** y avisa a su familia."),
    (("mover", "usar", "ayuda", "menu", "pantalla", "funciona", "como hago"),
     "¡Claro que sí, cuenta conmigo! 🙌 Usa el botón **☰ Menú** arriba a la izquierda para moverte entre áreas:\n• **Clínica:** Residentes, Vitales, Medicamentos, Kardex, SOAPIE y Escalas.\n• **Operación:** Actividades, Rondas, Cocina y Aseo.\n• **Gestión:** Familias y Protocolos.\nDime qué tarea quieres hacer y te guío paso a paso."),
]


def _respuesta_inteligente(pregunta, dentro_app):
    q = _norm(pregunta).strip()
    palabras = set(re.findall(r"[a-z0-9]+", q))
    if palabras & {"hola", "buenas", "buenos", "saludos", "hey", "holi", "ey"}:
        if dentro_app:
            alias = st.session_state.get("alias", "")
            saludo_nom = f" **{alias}**" if alias else ""
            return f"¡Hola{saludo_nom}! 👋 Qué alegría saludarte. Soy tu copiloto en **Geriatría OS**. Dime qué necesitas hacer hoy (vitales, medicamentos, notas SOAPIE, escalas o cuidados) y te ayudo al instante."
        return "¡Hola! 👋 Bienvenido a **Geriatría OS**. Pregúntame sobre cuidado del adulto mayor, prevención de caídas o escríbenos directo en la pestaña **Contacto**."
    if any(k in q for k in ("que dia", "fecha", "hora")):
        ahora = datetime.now(timezone(timedelta(hours=-5)))
        dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        return f"Hoy es **{dias[ahora.weekday()]} {ahora.strftime('%d/%m/%Y')}** y son las **{ahora.strftime('%H:%M')}** (hora Colombia)."
    if palabras & {"gracias", "vale", "listo", "perfecto", "genial", "super"}:
        return "¡Para eso estamos! 😊 Cuando necesites otra mano, aquí sigo pendiente."
    if dentro_app:
        for claves, resp in GUIA_APP:
            if any(_norm(c) in q for c in claves):
                return resp
        return "¡Con gusto te ayudo! 🙌 Cuéntame qué quieres hacer en la app (por ejemplo: *registrar vitales, dar un medicamento, hacer nota SOAPIE, aplicar una escala o crear un residente*) o qué duda de cuidado tienes."
    for claves, resp in GUIA_APP[-2:]:
        if any(_norm(c) in q for c in claves):
            return resp
    if any(k in q for k in ("contact", "whatsapp", "correo", "telefono", "soporte", "hablar", "asesor", "comunicar")):
        return (
            "¡Claro! Puedes comunicarte directo con nuestro equipo por cualquiera de estos canales:\n"
            f"• **WhatsApp:** {WA_VISIBLE} (toca la pestaña **📞 Contacto** arriba para abrir el chat en 1 clic).\n"
            f"• **Correo principal:** {CORREO_PRINCIPAL}\n"
            f"• **Correo soporte:** {CORREO_SECUNDARIO}"
        )
    return "Puedo orientarte sobre **prevención de caídas, signos de alarma (123) y cuidado del adulto mayor**. Si buscas información comercial o soporte, abre la pestaña **Contacto**."


def _url_gemini(ruta):
    return "https://" + "://googleapis.com" + ruta

def _url_groq():
    return "https://" + "://groq.com"

def _historial_valido(hist):
    h = hist[-MAX_HISTORIAL:]
    while h and h[0]["role"] != "user":
        h = h[1:]
    return h

def _gemini(historial, system):
    key = _secreto("gemini_api_key")
    if not key:
        return None
    cuerpo = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]} for m in _historial_valido(historial)],
        "generationConfig": {"maxOutputTokens": MAX_TOKENS, "temperature": 0.45},
    }
    for mod in ([_secreto("gemini_modelo")] if _secreto("gemini_modelo") else []) + GEMINI_MODELOS:
        try:
            r = requests.post(_url_gemini(f"models/{mod}:generateContent"), headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json=cuerpo, timeout=TIMEOUT)
            if r.status_code == 200:
                txt = "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"]).strip()
                if txt:
                    return txt
        except Exception:
            continue
    return None

def _groq(historial, system):
    key = _secreto("groq_api_key")
    if not key:
        return None
    try:
        msgs = [{"role": "system", "content": system}] + [{"role": m["role"], "content": m["content"]} for m in _historial_valido(historial)]
        r = requests.post(_url_groq(), headers={"Authorization": f"Bearer {key}"}, json={"model": _secreto("groq_modelo") or GROQ_MODELO, "messages": msgs, "max_tokens": MAX_TOKENS, "temperature": 0.45}, timeout=TIMEOUT)
        if r.status_code == 200:
            return (r.json()["choices"][0]["message"]["content"] or "").strip() or None
    except Exception:
        pass
    return None

def diagnostico():
    key = _secreto("gemini_api_key")
    if not key:
        return "❌ No encuentro `gemini_api_key` en Secrets."
    for mod in GEMINI_MODELOS[:3]:
        try:
            r = requests.post(_url_gemini(f"models/{mod}:generateContent"), headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json={"contents": [{"role": "user", "parts": [{"text": "ok"}]}]}, timeout=TIMEOUT)
            if r.status_code == 200:
                return f"✅ {mod}: operativo."
        except Exception:
            continue
    return "❌ Sin conexión con Gemini."

def _responder(historial, pagina):
    dentro_app = bool(st.session_state.get("auth"))
    system = f"{REGLAS_APP if dentro_app else REGLAS_PUBLICO}\n\nPantalla actual: {pagina or 'Inicio'}."
    for fn in (_gemini, _groq):
        txt_r = fn(historial, system)
        if txt_r:
            return txt_r
    return _respuesta_inteligente(historial[-1]["content"], dentro_app)


def _burbuja_html(texto):
    LT, GT = chr(60), chr(62)
    t = escape(texto)
    t = re.sub(r"\*\*(.+?)\*\*", rf"{LT}b{GT}\1{LT}/b{GT}", t)
    return t.replace("\n", f"{LT}br{GT}")

def _inyectar_estilos_gos():
    LT, GT = chr(60), chr(62)
    css = """
    div[data-testid="InputInstructions"] { display: none !important; }
    div[data-testid="stPopover"] { position: fixed !important; bottom: 68px !important; right: 20px !important; z-index: 999999 !important; width: 60px !important; height: 60px !important; }
    div[data-testid="stPopover"] > button, div[data-testid="stPopover"] button[data-testid="stPopoverButton"] {
        width: 60px !important; height: 60px !important; min-height: 60px !important; border-radius: 50% !important;
        background: linear-gradient(135deg, #007AFF 0%, #0F9D7A 100%) !important; color: #FFFFFF !important;
        border: 2.5px solid #FFFFFF !important; box-shadow: 0 10px 26px rgba(0,122,255,0.42) !important;
        padding: 0 !important; display: flex !important; align-items: center !important; justify-content: center !important;
    }
    div[data-testid="stPopover"] > button p, div[data-testid="stPopover"] button[data-testid="stPopoverButton"] p { font-size: 1.6rem !important; line-height: 1 !important; margin: 0 !important; color: #FFFFFF !important; }
    div[data-testid="stPopover"] > button svg, div[data-testid="stPopover"] button[data-testid="stPopoverButton"] svg { display: none !important; }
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
        resp = _respuesta_inteligente(txt_u, bool(st.session_state.get("auth")))
    hist.append({"role": "assistant", "content": resp, "hora": _hora_col()})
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
