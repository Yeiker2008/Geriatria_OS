# -*- coding: utf-8 -*-
"""chatbot.py · Asistente de Geriatría OS — 100 % GRATIS.

Cómo responde (en este orden, sin que usted haga nada):
  1) Google Gemini (plan gratuito de Google AI Studio, sin tarjeta). Llave en Secrets: gemini_api_key
  2) Groq (plan gratuito, opcional como respaldo). Llave en Secrets: groq_api_key
  3) Modo SIN LLAVE / SIN CUPO: respuestas guardadas dentro de la app (siempre funciona, cuesta $0).

- pagina_chatbot()          -> página completa «Asistente».
- ayuda_contextual(pagina)  -> recuadro «¿Dudas con esta pantalla?» al final de cada pantalla.

Privacidad: NO se envían datos de residentes (nombres, cédulas, diagnósticos). Solo el manual de la app,
los protocolos y los números de emergencia del geriátrico. En los planes gratuitos de las IA el proveedor
puede usar lo que recibe para mejorar sus productos; por eso nunca se les manda información de pacientes.
"""
import os
import unicodedata

import requests
import streamlit as st

import nucleo as N
import ui as U

# Se prueban en orden; si uno falla (404, cupo agotado, saturado) pasa al siguiente. Cada modelo tiene su propio cupo gratis.
# Cambie el primero con Secrets: gemini_modelo
GEMINI_MODELOS = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.5-flash"]
GROQ_MODELO = "llama-3.3-70b-versatile"                        # cambie con Secrets: groq_modelo
MAX_MENSAJES_SESION = 40
MAX_HISTORIAL = 10
MAX_TOKENS = 1500   # algunos modelos cuentan aquí también su "pensamiento"; la respuesta se pide corta en las reglas
TIMEOUT = 25

REGLAS = """Eres el asistente de Geriatría OS, una app para administrar hogares geriátricos en Colombia.
Hablas en español colombiano, claro, amable y breve. El usuario puede no ser técnico.
Tu trabajo:
1. Explicar cómo usar la app (qué hace cada pantalla y cómo llenar cada formulario, paso a paso).
2. Responder dudas generales de cuidado del adulto mayor (higiene, movilidad, caídas, alimentación, úlceras por presión, escalas Barthel/Braden/Downton/Pfeiffer).
3. Orientar sobre los protocolos y números de emergencia que aparecen abajo, si existen.
Límites estrictos:
- No eres médico: no diagnostiques, no formules ni cambies dosis de medicamentos. Ante síntomas graves (dolor en el pecho, dificultad para respirar, confusión súbita, caída con golpe, fiebre alta, saturación baja) di que llamen YA a la línea de emergencias y avisen al médico/enfermero a cargo.
- No tienes acceso a los datos de los residentes y no debes pedirlos. Si te los dan, no los repitas ni los guardes.
- Si no sabes algo de la app o del geriátrico, dilo; no inventes pantallas ni números de teléfono.
- Respuestas de máximo ~150 palabras, con pasos numerados cuando expliques un proceso."""


def _secreto(nombre):
    """Busca la llave en U.cfg(), luego directo en st.secrets (también dentro de secciones) y en variables de entorno."""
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
    return str(v).strip() if v else os.environ.get(nombre.upper())


def _norm(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


FAQ = [
    (("caida", "cayo", "se cae", "golpe"),
     "Si un abuelo se cae:\n1. No lo levante de golpe; revise si está consciente y si hay dolor, deformidad o sangrado.\n2. Si hay golpe en la cabeza, dolor fuerte, no mueve una pierna o está confuso: llame YA a emergencias y avise al médico/enfermero.\n3. Tome signos vitales y regístrelos en **Vitales**.\n4. Anote lo ocurrido en **SOAPIE** y avise a la familia.\n5. Revise el riesgo con la escala **Downton** en **Escalas**."),
    (("signos vitales", "vitales", "tension", "saturacion", "temperatura"),
     "Para registrar signos vitales: 1) Menú **Vitales**. 2) Elija el residente. 3) Escriba tensión, pulso, temperatura y saturación. 4) Guarde. Si algo sale muy alterado (saturación baja, fiebre alta, dolor de pecho) llame a emergencias y avise al médico."),
    (("emergencia", "ambulancia", "123", "urgencia"),
     "En una emergencia grave llame de inmediato a la línea de emergencias (en casi toda Colombia es el **123**; en **Protocolos y emergencias** están los números de su ciudad). Mientras llega la ayuda, mantenga tranquilo al residente y avise al enfermero/médico a cargo."),
    (("protocolo",),
     "Los protocolos están en **Protocolos y emergencias**. Allí filtra por ciudad o por la entidad que los exija (EPS, Secretaría de Salud). El administrador crea y edita los de su geriátrico."),
    (("actividad", "iniciar", "finalizar", "evidencia", "foto"),
     "Para una actividad: 1) Menú **Actividades y rondas**. 2) Elija la actividad y pulse **Iniciar**. 3) Al terminar, suba al menos una foto. 4) Pulse **Finalizar**. Sin foto no deja finalizar."),
    (("ronda", "nocturna"),
     "Para registrar una ronda: **Actividades y rondas** → pestaña Rondas → elija tipo y turno, escriba el hallazgo y suba la foto (obligatoria)."),
    (("familia", "familiar", "portal"),
     "El administrador crea el acceso de cada familiar en **Portal de familias (admin)**: marca el consentimiento y la app muestra usuario y clave **una sola vez** (anótelos). La familia entra al portal aparte y solo ve lo de hoy de su familiar."),
    (("pago", "pagar", "mensualidad", "qr", "cuenta"),
     "Las cuentas y el QR para que la familia pague se cargan en **Portal de familias (admin)**. La familia los ve en su portal y puede mandar el comprobante por WhatsApp."),
    (("medicamento", "dosis", "pastilla"),
     "Los medicamentos se registran en **Medicamentos** y el **Kardex**. Yo no puedo indicar ni cambiar dosis: consulte siempre al médico o al enfermero jefe."),
    (("ulcera", "escara", "braden", "presion"),
     "Para prevenir úlceras por presión: cambios de posición cada 2 horas en personas encamadas, piel limpia y seca, hidratación, buena nutrición y revisar talones, sacro y caderas. Evalúe el riesgo con la escala **Braden** en **Escalas** y avise al enfermero si ve enrojecimiento que no se quita."),
    (("barthel", "pfeiffer", "downton", "escala"),
     "En **Escalas** están Barthel (qué tanto se vale por sí mismo), Braden (úlceras), Downton (caídas) y Pfeiffer (estado mental). Elija el residente, responda y guarde."),
    (("residente", "ingresar", "registrar abuelo"),
     "Para registrar un residente: menú **Residentes** → complete el formulario y guarde. Después podrá registrar vitales, medicamentos y notas."),
]


def _faq(pregunta):
    q = _norm(pregunta)
    for claves, resp in FAQ:
        if any(_norm(c) in q for c in claves):
            return resp + "\n\n_(Respuesta guardada en la app; la IA gratuita no está disponible ahora.)_"
    return ("Ahora mismo no tengo conexión con la IA gratuita. Puedo ayudarle con: caídas, signos vitales, emergencias, "
            "protocolos, actividades, rondas, portal de familias, pagos, medicamentos, úlceras y escalas. "
            "Escriba una de esas palabras o intente de nuevo en un minuto.")


def _historial_valido(hist):
    h = hist[-MAX_HISTORIAL:]
    while h and h[0]["role"] != "user":
        h = h[1:]
    return h


@st.cache_data(ttl=3600, show_spinner=False)
def _modelos_disponibles(key):
    """Pregunta a Google qué modelos de texto existen hoy para esta llave. [] si no se pudo."""
    try:
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
                         headers={"x-goog-api-key": key}, timeout=15)
        if r.status_code != 200:
            return []
        return [m["name"].split("/")[-1] for m in r.json().get("models", [])
                if "generateContent" in m.get("supportedGenerationMethods", [])]
    except Exception:
        return []


def _candidatos(key):
    """Modelos a probar: el elegido por el usuario, la lista preferida que exista, y otros 'flash' que Google ofrezca."""
    disp = _modelos_disponibles(key)
    pref = [m for m in [_secreto("gemini_modelo")] + GEMINI_MODELOS if m]
    if disp:
        pref = [m for m in pref if m in disp]
        extra = sorted((m for m in disp if m.startswith("gemini-") and "flash" in m and m not in pref
                        and not any(x in m for x in ("image", "tts", "live", "audio", "embed", "robotics", "computer"))),
                       reverse=True)
        pref += extra[:3]
    return pref or GEMINI_MODELOS


def _gemini(historial, system):
    key = _secreto("gemini_api_key")
    if not key:
        return None
    modelos = _candidatos(key)
    cuerpo = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user" if m["role"] == "user" else "model", "parts": [{"text": m["content"]}]}
                     for m in _historial_valido(historial)],
        "generationConfig": {"maxOutputTokens": MAX_TOKENS, "temperature": 0.4},
    }
    for mod in modelos:
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{mod}:generateContent",
                              headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                              json=cuerpo, timeout=TIMEOUT)
            if r.status_code != 200:
                continue
            partes = r.json()["candidates"][0]["content"]["parts"]
            txt = "".join(p.get("text", "") for p in partes).strip()
            if txt:
                return txt
        except Exception:
            continue
    return None


def diagnostico():
    """Dice por qué no responde la IA (sin mostrar la llave)."""
    key = _secreto("gemini_api_key")
    if not key:
        return "❌ No encuentro `gemini_api_key` en los Secrets. Revise que esté escrita exactamente así, entre comillas, y guarde."
    cand = _candidatos(key)
    disp = _modelos_disponibles(key)
    lineas = [f"Modelos que Google ofrece con esta llave: {', '.join(disp[:12]) or 'no pude consultarlos'}."]
    for mod in cand[:6]:
        try:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{mod}:generateContent",
                              headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                              json={"contents": [{"role": "user", "parts": [{"text": "Responde solo: ok"}]}]}, timeout=TIMEOUT)
        except Exception as e:
            lineas.append(f"❌ {mod}: no pude conectarme ({type(e).__name__})")
            continue
        if r.status_code == 200:
            lineas.append(f"✅ {mod}: funciona.")
            break
        try:
            msg = r.json().get("error", {}).get("message", "")[:160]
        except Exception:
            msg = r.text[:160]
        lineas.append(f"❌ {mod}: error {r.status_code} · {msg}")
    return "\n\n".join(lineas)


def _groq(historial, system):
    key = _secreto("groq_api_key")
    if not key:
        return None
    try:
        msgs = [{"role": "system", "content": system}] + [
            {"role": m["role"], "content": m["content"]} for m in _historial_valido(historial)]
        r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                          headers={"Authorization": f"Bearer {key}"},
                          json={"model": _secreto("groq_modelo") or GROQ_MODELO, "messages": msgs,
                                "max_tokens": MAX_TOKENS, "temperature": 0.4}, timeout=TIMEOUT)
        if r.status_code == 200:
            return (r.json()["choices"][0]["message"]["content"] or "").strip() or None
    except Exception:
        pass
    return None


def _manual():
    """Lista de pantallas que el rol actual puede ver, tomada del menú real."""
    try:
        cli = N.buscar_cliente(N.tenant_actual()) if N.tenant_actual() else None
        pags = N.paginas_permitidas(st.session_state.get("rol", ""), cli)
        return "\n".join(f"- {i} {n}" for _, i, n in pags)
    except Exception:
        return "(no disponible)"


def _contexto_geriatrico():
    partes = []
    try:
        em = N.leer("emergencias")
        if not em.empty:
            em = em[em["Activo"].str.upper() != "NO"]
            partes.append("Números de emergencia del geriátrico:\n" + "\n".join(
                f"- {r.Ciudad} · {r.Servicio}: {r.Telefono}" for r in em.itertuples()))
        pr = N.leer("protocolos")
        if not pr.empty:
            pr = pr[pr["Activo"].str.upper() != "NO"]
            txt = "\n\n".join(f"## {r.Titulo} ({r.Categoria}{' · ' + r.Entidad if r.Entidad else ''})\n{r.Contenido}" for r in pr.itertuples())
            partes.append("Protocolos del geriátrico:\n" + txt[:6000])
    except Exception:
        pass
    return "\n\n".join(partes) or "(el geriátrico aún no ha cargado protocolos ni números de emergencia)"


def _system(pagina):
    return (f"{REGLAS}\n\nRol del usuario: {st.session_state.get('rol', '')}.\n"
            f"Pantalla en la que está ahora: {pagina or 'Asistente'}.\n\n"
            f"Pantallas disponibles para este usuario:\n{_manual()}\n\n{_contexto_geriatrico()}")


def _responder(historial, pagina):
    system = _system(pagina)
    for proveedor in (_gemini, _groq):
        txt = proveedor(historial, system)
        if txt:
            return txt
    try:
        N.log(st.session_state.get("usuario", ""), "CHATBOT_OFFLINE", "respuesta de respaldo", tipo="SEGURIDAD")
    except Exception:
        pass
    return _faq(historial[-1]["content"])


def _chat(clave, pagina, altura=420):
    hist = st.session_state.setdefault(f"chat_{clave}", [])
    usados = st.session_state.get("chat_total", 0)
    caja = st.container(height=altura)
    with caja:
        if not hist:
            st.caption("Pregúntame, por ejemplo: «¿cómo registro unos signos vitales?» o «¿qué hago si un abuelo se cae?»")
        for m in hist:
            with st.chat_message("user" if m["role"] == "user" else "assistant"):
                st.markdown(m["content"])
    if usados >= MAX_MENSAJES_SESION:
        st.warning("Llegaste al límite de preguntas de esta sesión. Cierra sesión y vuelve a entrar para seguir.")
        return
    q = st.chat_input("Escriba su duda…", key=f"ci_{clave}")
    if q and q.strip():
        hist.append({"role": "user", "content": q.strip()[:1500]})
        with st.spinner("Pensando…"):
            a = _responder(hist, pagina)
        hist.append({"role": "assistant", "content": a})
        st.session_state["chat_total"] = usados + 1
        try:
            N.log(st.session_state.get("usuario", ""), "CHATBOT", f"{pagina} · pregunta de {len(q)} caracteres", tipo="PANTALLA")
        except Exception:
            pass
        st.rerun()
    if hist and st.button("🧹 Borrar conversación", key=f"cl_{clave}"):
        st.session_state[f"chat_{clave}"] = []
        st.rerun()


def pagina_chatbot():
    U.banner("Hub", "Asistente", "Pregunte cómo usar la app o dudas de cuidado. No reemplaza al médico ni a los protocolos.")
    _chat("pagina", "Asistente", altura=480)
    with st.expander("🔧 ¿No responde la IA? Probar conexión"):
        if st.button("Probar ahora", key="diag_ia"):
            st.write(diagnostico())


def ayuda_contextual(pagina):
    """Recuadro al final de cada pantalla: el asistente sabe en qué pantalla está el usuario."""
    if pagina in ("Chatbot",):
        return
    with st.expander("💬 ¿Dudas con esta pantalla? Pregúntale al asistente"):
        _chat(f"ctx_{pagina}", pagina, altura=300)
