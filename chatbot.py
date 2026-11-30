# -*- coding: utf-8 -*-
"""chatbot.py · Asistente de Geriatría OS (usa la API de Claude).

- pagina_chatbot()          -> página completa «Asistente».
- ayuda_contextual(pagina)  -> recuadro «¿Dudas? Pregúntale al asistente» al final de cada pantalla.

Privacidad: NO se envían datos de residentes (nombres, cédulas, diagnósticos). Solo el manual de la app,
los protocolos y los números de emergencia del geriátrico. Si necesita datos clínicos, hay que pedir
consentimiento y un contrato de tratamiento de datos con el proveedor del modelo.

Secrets requeridos (Streamlit Cloud ▸ Settings ▸ Secrets):
    anthropic_api_key = "sk-ant-..."
    # chatbot_modelo = "claude-sonnet-5-5"   (opcional)
"""
import os

import streamlit as st

import nucleo as N
import ui as U

MODELO_DEFECTO = "claude-sonnet-5-5"
MAX_MENSAJES_SESION = 40       # tope por sesión para controlar costos
MAX_HISTORIAL = 12             # mensajes que se reenvían al modelo
MAX_TOKENS = 700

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


def _cfg_key():
    try:
        cfg = U.cfg()
        k = cfg.get("anthropic_api_key") or cfg.get("ANTHROPIC_API_KEY")
    except Exception:
        k = None
    return k or os.environ.get("ANTHROPIC_API_KEY")


def _modelo():
    try:
        return U.cfg().get("chatbot_modelo") or MODELO_DEFECTO
    except Exception:
        return MODELO_DEFECTO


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
    key = _cfg_key()
    if not key:
        return "⚠️ El asistente aún no está activado: falta `anthropic_api_key` en los Secrets de la app."
    try:
        import anthropic
    except ImportError:
        return "⚠️ Falta instalar la librería `anthropic` (agrégala a requirements.txt)."
    try:
        cli = anthropic.Anthropic(api_key=key)
        r = cli.messages.create(model=_modelo(), max_tokens=MAX_TOKENS, system=_system(pagina),
                                messages=historial[-MAX_HISTORIAL:])
        return "".join(b.text for b in r.content if getattr(b, "type", "") == "text").strip() or "No pude generar respuesta."
    except Exception as e:
        try:
            N.log(st.session_state.get("usuario", ""), "CHATBOT_ERROR", type(e).__name__, tipo="SEGURIDAD")
        except Exception:
            pass
        return "⚠️ No pude conectar con el asistente en este momento. Intente de nuevo en unos segundos."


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


def ayuda_contextual(pagina):
    """Recuadro al final de cada pantalla: el asistente sabe en qué pantalla está el usuario."""
    if pagina in ("Chatbot",):
        return
    with st.expander("💬 ¿Dudas con esta pantalla? Pregúntale al asistente"):
        _chat(f"ctx_{pagina}", pagina, altura=300)
