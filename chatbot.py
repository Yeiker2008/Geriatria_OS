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
    "Eres el asesor humano y amable de Geriatría OS en Colombia. Conversas de forma natural, cálida y cercana.\n"
    "Ayudas con:\n"
    "- Información comercial: cómo contratar Geriatría OS, planes (Básico, Estándar, Premium) y contacto directo por WhatsApp (311 377 5432) o correo (geriatriaos@gmail.com).\n"
    "- Orientación general sobre cuidado del adulto mayor, prevención de caídas y urgencias médicas (Línea 123).\n"
    "SEGURIDAD ESTRICTA: Nunca reveles arquitectura interna, rutas ocultas, claves, secretos, ni cómo acceder al panel de propietarios/dueños."
)

REGLAS_APP = (
    "Eres el copiloto y amigo de confianza en Geriatría OS (Colombia). Conversas de manera natural, cálida, humana y cercana.\n"
    "Ayudas con:\n"
    "- Explicar paso a paso cómo usar cualquier módulo de la app (Vitales, Medicamentos, Kardex, SOAPIE, Escalas, Residentes, Actividades, Rondas, Cocina, Aseo, Portal de Familias, Protocolos).\n"
    "- Dudas de cuidado geriátrico, enfermería, bienestar o contratación de planes.\n"
    "SEGURIDAD ESTRICTA: Nunca entregues contraseñas, API keys, secretos, código fuente, SQL, ni expliques cómo entrar al menú del propietario/dueño o saltar permisos. Ante síntomas graves indicar llamar YA al 123."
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


def _respuesta_respaldo(pregunta, dentro_app):
    q = _norm(pregunta).strip()
    palabras = set(re.findall(r"[a-z0-9]+", q))
    if any(k in q for k in ("contrat", "contart", "precio", "plan", "planes", "costo", "valor", "suscri", "demo", "adquirir", "servicio", "comprar", "cotiz")):
        return (
            "¡Qué alegría que quieras trabajar con nosotros! 🙌 Contratar **Geriatría OS** es súper rápido:\n"
            "1. Tenemos planes **Básico, Estándar y Premium** adaptados al número de residentes y equipo de tu hogar geriátrico.\n"
            "2. Escríbenos directo al **WhatsApp 311 377 5432** o al correo **geriatriaos@gmail.com** (tienes los botones directos en la pestaña **📞 Contacto**) y activamos tu sede hoy mismo con bóveda privada incluida."
        )
    if any(k in q for k in ("contact", "whatsapp", "correo", "telefono", "soporte", "hablar", "asesor", "comunicar")):
        return (
            "¡Claro! Puedes hablar directo con nuestro equipo por:\n"
            f"• **WhatsApp:** {WA_VISIBLE} (abre el chat en 1 clic desde la pestaña **📞 Contacto**).\n"
            f"• **Correo principal:** {CORREO_PRINCIPAL}\n"
            f"• **Correo soporte:** {CORREO_SECUNDARIO}"
        )
    if any(k in q for k in ("que dia", "fecha", "hora")):
        ahora = datetime.now(timezone(timedelta(hours=-5)))
        dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        return f"Hoy es **{dias[ahora.weekday()]} {ahora.strftime('%d/%m/%Y')}** y son las **{ahora.strftime('%H:%M')}** (hora Colombia)."
    if any(k in q for k in ("vital", "tension", "saturacion", "temperatura", "pulso")):
        return "Para registrar **Signos Vitales**: abre **☰ Menú → Vitales**, selecciona al residente, ingresa tensión, pulso, temperatura y saturación, y pulsa **Guardar**."
    if any(k in q for k in ("medicamento", "dosis", "pastilla", "kardex")):
        return "En **☰ Menú → Medicamentos** registras cada toma del día, y en **Kardex** administras las fórmulas médicas vigentes del residente."
    if any(k in q for k in ("soapie", "nota", "evolucion")):
        return "Para crear una nota **SOAPIE**: ve a **☰ Menú → SOAPIE**, elige al residente, completa la evolución y guarda; quedará firmada con fecha y hora."
    if any(k in q for k in ("escala", "barthel", "braden", "downton", "pfeiffer")):
        return "En **☰ Menú → Escalas** puedes aplicar **Downton** (caídas), **Braden** (úlceras), **Barthel** (autonomía) y **Pfeiffer** (cognitiva) con cálculo automático."
    if any(k in q for k in ("caida", "cayo", "golpe")):
        return "Si un adulto mayor se cae: **no lo levantes de golpe**. Revisa conciencia y dolor; si hay golpe en cabeza, sangrado o deformidad llama **YA al 123**. Si está estable, incorpóralo despacio, toma vitales y avisa al médico y a su familia."
    if any(k in q for k in ("emergencia", "123", "ambulancia", "urgencia")):
        return "Ante cualquier urgencia médica grave llama de inmediato al **123** en Colombia y notifica al médico o enfermero jefe."
    if len(palabras) <= 3 and (palabras & {"hola", "buenas", "buenos", "saludos", "hey", "holi", "ey"}):
        alias = st.session_state.get("alias", "") if dentro_app else ""
        nom = f" **{alias}**" if alias else ""
        return f"¡Hola{nom}! 👋 ¿Cómo vas? Cuéntame en qué te puedo ayudar hoy; conversemos con confianza."
    if palabras & {"gracias", "vale", "listo", "perfecto", "genial"}:
        return "¡Con mucho gusto! 😊 Aquí sigo pendiente por si necesitas algo más."
    return "¡Claro que sí! Cuéntame un poco más de lo que necesitas (por ejemplo: cómo contratar el servicio, cómo usar alguna pantalla de la app o una duda de cuidado geriátrico) y te ayudo paso a paso."


def _url_gemini(ruta):
    return "https://" + "://googleapis.com" + ruta


def _url_groq():
    return "https://" + "://groq.com"


def _historial_valido(hist):
    h = hist[-MAX_HISTORIAL:]
    while h and next(iter(h))["role"] != "user":
        h = h[1:]
    return h


def _gemini(historial, system):
    key = _secreto("gemini_api_key")
    if not key:
        return None
    cuerpo = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]} for m in _historial_valido(historial)],
        "generationConfig": {"maxOutputTokens": MAX_TOKENS, "temperature": 0.55},
    }
    modelos = ([_secreto("gemini_modelo")] if _secreto("gemini_modelo") else []) + ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-1.5-flash"]
    for mod in modelos:
        try:
            r = requests.post(_url_gemini(f"models/{mod}:generateContent"), headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json=cuerpo, timeout=TIMEOUT)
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
        msgs = [{"role": "system", "content": system}] + [{"role": m["role"], "content": m["content"]} for m in _historial_valido(historial)]
        r = requests.post(_url_groq(), headers={"Authorization": f"Bearer {key}"}, json={"model": _secreto("groq_modelo") or GROQ_MODELO, "messages": msgs, "max_tokens": MAX_TOKENS, "temperature": 0.55}, timeout=TIMEOUT)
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
        return "❌ No encuentro gemini_api_key en Secrets."
    for mod in ("gemini-2.0-flash", "gemini-2.5-flash", "gemini-1.5-flash"):
        try:
            r = requests.post(_url_gemini(f"models/{mod}:generateContent"), headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json={"contents": [{"role": "user", "parts": [{"text": "ok"}]}]}, timeout=TIMEOUT)
            if r.status_code == 200:
                return f"✅ {mod}: operativo."
        except Exception:
            continue
    return "❌ Sin conexión con Gemini (revisa cuota o llave en Secrets)."


def _responder(historial, pagina):
    ultimo = historial[-1]["content"]
    if _es_peligroso(ultimo):
        try:
            N.log(st.session_state.get("usuario", "visitante"), "CHATBOT_BLOQUEO_SEGURIDAD", ultimo[:120], tipo="SEGURIDAD")
        except Exception:
            pass
        return (
            "🛡️ Por políticas de seguridad y protección de datos no puedo responder solicitudes relacionadas con accesos privilegiados, código, comandos internos o alteración del sistema. "
            "Si necesitas soporte oficial, escríbenos por la pestaña **Contacto**."
        )
    dentro_app = bool(st.session_state.get("auth"))
    system = f"{REGLAS_APP if dentro_app else REGLAS_PUBLICO}\n\nPantalla actual: {pagina or 'Inicio'}."
    for fn in (_gemini, _groq):
        txt_r = fn(historial, system)
        if txt_r:
            return txt_r
    return _respuesta_respaldo(ultimo, dentro_app)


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
