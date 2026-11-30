# -*- coding: utf-8 -*-
"""notificaciones.py · Avisos GRATIS (sin WhatsApp Business de pago).

1) Enlaces de WhatsApp (wa.me): abren el chat con el mensaje ya escrito; solo toca pulsar «Enviar». $0.
2) Correo con Gmail (opcional, gratis): llene en Secrets  smtp_usuario  y  smtp_clave  (contraseña de aplicación).
   Si no están, simplemente no se envía correo y todo lo demás sigue funcionando.
"""
import smtplib
from email.message import EmailMessage
from urllib.parse import quote


def solo_digitos(t):
    return "".join(c for c in str(t or "") if c.isdigit())


def wa_link(telefono, mensaje):
    tel = solo_digitos(telefono)
    if len(tel) == 10:
        tel = "57" + tel
    return f"https://wa.me/{tel}?text={quote(mensaje)}" if tel else ""


def msg_orden_vendedor(oid, producto, cantidad, comprador, total):
    return (f"🛍 Nueva orden {oid}: {cantidad} x {producto}. Comprador: {comprador}. "
            f"Total: ${int(total):,}".replace(",", ".") + ". Despachar cuando el pago esté confirmado.")


def msg_guia_comprador(oid, transportadora, guia):
    return f"Hola 👋 Su pedido {oid} ya fue despachado por {transportadora}. Número de guía: {guia}. ¡Gracias por su compra!"


def msg_turno(actividad, hora=""):
    return f"📋 Recordatorio de turno: toca la actividad «{actividad}»{' a las ' + hora if hora else ''}. Recuerde iniciar, subir la foto y finalizar."


def msg_pago_recibido(residente, monto, mes):
    return f"✅ Hemos recibido el pago de {mes} de {residente} por ${int(monto):,}".replace(",", ".") + ". ¡Gracias!"


def enviar_correo(secretos, destino, asunto, cuerpo):
    """Envía un correo con Gmail leyendo U.cfg() y st.secrets (incluyendo [smtp])."""
    import streamlit as _st
    sec = secretos or {}
    sub = sec.get("smtp")
    if sub is None:
        try:
            sub = _st.secrets.get("smtp")
        except Exception:
            sub = None
    usr = sec.get("smtp_usuario") or (sub.get("user") if hasattr(sub, "get") else "")
    clave = sec.get("smtp_clave") or (sub.get("password") if hasattr(sub, "get") else "")
    if not (usr and clave and destino):
        _st.session_state["_smtp_err"] = "Falta smtp.user o smtp.password en Secrets."
        return False
    try:
        m = EmailMessage()
        m["From"], m["To"], m["Subject"] = str(usr).strip(), str(destino).strip(), asunto
        m.set_content(cuerpo)
        with smtplib.SMTP_SSL(".".join(["smtp", "gmail", "com"]), 465, timeout=20) as s:
            s.login(str(usr).strip(), str(clave).strip())
            s.send_message(m)
        _st.session_state.pop("_smtp_err", None)
        return True
    except Exception as e:
        _st.session_state["_smtp_err"] = f"{type(e).__name__}: {e}"
        return False
